
#!/usr/bin/env python3
"""Run TMC2 and record whole-run plus per-stage measurements."""

import argparse
import csv
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
import uuid

from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DOMAIN = Path("/sys/class/powercap/intel-rapl:0")

# This tuple must list every stage instrumented with
# energyMapProfileStage() in PCCEncoder.cpp. A stage that is probed in
# C++ but missing here is parsed, then dropped -- its measurement is
# lost with no warning. Keep the two in step.
STAGES = (
    "patch_generation",
    "patch_packing",
    "occupancy_map_generation",
    "occupancy_video_generation",
    "occupancy_video_encoding",
    "geometry_video_generation",
    "geometry_video_encoding_d0",
    "geometry_video_encoding_d1",
    "point_cloud_reconstruction",
    "attribute_video_generation",
    "attribute_video_encoding_t0",
    # Auxiliary geometry path: raw ("missed") points that projection
    # cannot represent. Guarded in PCCEncoder.cpp by
    #   asps.getRawPatchEnabledFlag() && asps.getAuxiliaryVideoEnabledFlag()
    # so these stay silent in the lossy CTC runs -- but raw patches are
    # how lossless coding carries the points projection drops, so expect
    # them to fire in the lossless batch. They were instrumented in C++
    # and absent here, which silently discarded them.
    "aux_geometry_tile_placement",
    "aux_geometry_video_generation",
    "aux_geometry_video_encoding",
)

# Maximum expected calls for this experiment.
# Increase this if a configuration produces more calls.
MAX_CALLS = {"point_cloud_reconstruction": 20}

# A short interval can still be recorded, but its energy estimate
# must be treated as unreliable.
MIN_RELIABLE_INTERVAL_S = 0.25

MARKER = re.compile(
    r"ENERGYMAP_STAGE\|([^|]+)\|"
    r"(START|END\|([-+0-9.eE]+)\|([-+0-9.eE]+))"
)


def read_value(path):
    """Read a sysfs value, using the existing sudo fallback if needed."""
    try:
        return path.read_text().strip()
    except PermissionError:
        result = subprocess.run(
            ["sudo", "-n", "cat", str(path)],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()


def read_energy(domain):
    """Return counter value in microjoules, maximum range and domain name."""
    energy = int(read_value(domain / "energy_uj"))
    maximum = int(read_value(domain / "max_energy_range_uj"))
    name = read_value(domain / "name")
    return energy, maximum, name


def energy_delta_uj(before, after, maximum):
    """Calculate counter delta, allowing one counter wrap."""
    delta = after - before
    if delta < 0:
        delta += maximum
    if delta < 0 or delta > maximum:
        raise ValueError("Invalid energy-counter delta.")
    return delta


def stage_columns():
    """Build columns for timings and stage-interval energy estimates."""
    columns = []

    for stage in STAGES:
        maximum_calls = MAX_CALLS.get(stage, 1)

        for call_number in range(1, maximum_calls + 1):
            suffix = (
                f"_call{call_number}"
                if maximum_calls > 1 else ""
            )
            prefix = f"stage_{stage}{suffix}"

            columns.extend([
                f"{prefix}_wall_ms",
                f"{prefix}_cpu_ms",
                f"{prefix}_package_energy_est_j",
                f"{prefix}_energy_sample_interval_s",
                f"{prefix}_energy_quality",
            ])

    return columns


BASE_COLUMNS = [
    "run_id",
    "started_at_utc",
    "finished_at_utc",
    "platform",
    "sequence",
    "config_id",
    "start_frame",
    "frame_count",
    "threads_label",
    "repeat",
    "hostname",
    "cpu",
    "os",
    "tmc2_commit",
    "energy_domain",
    "energy_domain_path",
    "energy_before_uj",
    "energy_after_uj",
    "energy_delta_uj",
    "package_energy_j",
    "elapsed_s",
    "average_package_power_w",
    "exit_code",
    "run_status",
    "command",
    "working_directory",
    "log_path",
]

COLUMNS = BASE_COLUMNS + stage_columns()


def prepare_csv(path):
    """
    Create the CSV, or expand an older schema without losing existing rows.
    A .bak copy is created before changing an existing file.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists() or path.stat().st_size == 0:
        with path.open("w", newline="", encoding="utf-8") as file:
            csv.DictWriter(file, fieldnames=COLUMNS).writeheader()
        return

    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        old_columns = reader.fieldnames or []
        old_rows = list(reader)

    if old_columns == COLUMNS:
        return

    if not old_columns:
        raise ValueError(f"Cannot identify the existing CSV schema: {path}")

    # Preserve the original file before schema migration.
    backup = path.with_suffix(path.suffix + ".bak")
    if not backup.exists():
        shutil.copy2(path, backup)

    # Preserve all old columns and values; new columns start blank.
    merged_columns = list(old_columns)
    for column in COLUMNS:
        if column not in merged_columns:
            merged_columns.append(column)

    temporary = path.with_suffix(path.suffix + ".tmp")

    with temporary.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=merged_columns)
        writer.writeheader()

        for old_row in old_rows:
            writer.writerow({
                column: old_row.get(column, "")
                for column in merged_columns
            })

    os.replace(temporary, path)

    print(f"Expanded CSV schema; backup preserved at: {backup}")


def append_row(path, row):
    """Append exactly one row, respecting the existing CSV header."""
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        existing_columns = reader.fieldnames or []

    missing = [column for column in COLUMNS
               if column not in existing_columns]
    if missing:
        raise ValueError(
            f"CSV schema is missing columns: {missing}"
        )

    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=existing_columns,
            extrasaction="ignore",
        )
        writer.writerow(row)


def run_and_sample(command, cwd, log_path, domain, expected_range):
    """
    Run TMC2 while sampling the package-energy counter at every C++ marker.

    C++ markers provide the stage's wall/CPU time. Counter samples occur
    shortly after Python receives each flushed marker, so energy intervals
    are approximate and include sampling latency.
    """
    stages = {}
    opened = {}
    sampling_errors = []

    start_energy, start_range, _ = read_energy(domain)
    if start_range != expected_range:
        raise ValueError("Energy counter range changed before execution.")

    run_start = time.monotonic()

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        assert process.stdout is not None

        try:
            for line_number, line in enumerate(
                process.stdout, start=1
            ):
                print(line, end="", flush=True)
                log.write(line)
                log.flush()

                match = MARKER.search(line)
                if not match:
                    continue

                name, event, wall_ms, cpu_ms = match.groups()

                if name not in STAGES:
                    # Warn once per unknown stage rather than dropping it
                    # in silence. A probe added in C++ but not listed in
                    # STAGES would otherwise vanish without trace, and the
                    # missing time would never be noticed.
                    if name not in unknown_stages:
                        unknown_stages.add(name)
                        print(
                            f"[WARN] stage '{name}' is probed in "
                            f"PCCEncoder.cpp but missing from STAGES in "
                            f"{Path(__file__).name} -- its measurements "
                            f"are NOT recorded. Add it to STAGES.",
                            file=sys.stderr,
                        )
                    continue

                try:
                    energy_uj, maximum, _ = read_energy(domain)
                    sample_time = time.monotonic()

                    if maximum != expected_range:
                        raise ValueError(
                            "Energy counter range changed during run."
                        )
                except (OSError, ValueError,
                        subprocess.CalledProcessError) as exc:
                    sampling_errors.append(
                        f"Line {line_number}: {exc}"
                    )
                    continue

                if event == "START":
                    if name in opened:
                        sampling_errors.append(
                            f"Repeated START for {name} at line "
                            f"{line_number}"
                        )
                        continue

                    opened[name] = {
                        "energy_uj": energy_uj,
                        "sample_time": sample_time,
                        "start_line": line_number,
                    }
                    continue

                if name not in opened:
                    sampling_errors.append(
                        f"END without START for {name} at line "
                        f"{line_number}"
                    )
                    continue

                begin = opened.pop(name)
                interval_s = sample_time - begin["sample_time"]
                delta_uj = energy_delta_uj(
                    begin["energy_uj"], energy_uj, expected_range
                )

                quality = (
                    "short_interval_unreliable"
                    if interval_s < MIN_RELIABLE_INTERVAL_S
                    else "approximate_package_interval"
                )

                stages.setdefault(name, []).append({
                    "wall_ms": float(wall_ms),
                    "cpu_ms": float(cpu_ms),
                    "energy_j": delta_uj / 1_000_000,
                    "energy_interval_s": interval_s,
                    "energy_quality": quality,
                    "start_line": begin["start_line"],
                    "end_line": line_number,
                })

        except BaseException:
            process.terminate()
            process.wait()
            raise

        exit_code = process.wait()

    elapsed_s = time.monotonic() - run_start

    end_energy, end_range, _ = read_energy(domain)
    if end_range != expected_range:
        raise ValueError("Energy counter range changed at run end.")

    total_energy_uj = energy_delta_uj(
        start_energy, end_energy, expected_range
    )

    if opened:
        sampling_errors.append(
            f"Stages missing END markers: {list(opened)}"
        )

    if not stages:
        sampling_errors.append("No recognized stage markers were captured.")

    return {
        "exit_code": exit_code,
        "elapsed_s": elapsed_s,
        "energy_before_uj": start_energy,
        "energy_after_uj": end_energy,
        "energy_delta_uj": total_energy_uj,
        "stages": stages,
        "sampling_errors": sampling_errors,
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Run TMC2 and record whole-run plus per-stage "
            "EnergyMap measurements."
        )
    )

    parser.add_argument("--cwd", type=Path, required=True)
    parser.add_argument("--sequence", required=True)
    parser.add_argument("--config-id", required=True)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--frame-count", type=int, required=True)
    parser.add_argument(
        "--threads",
        default="configured-default",
        help="Metadata label only; does not alter TMC2 settings.",
    )
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--domain", type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("results/energymap_runs.csv"),
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=Path("data/raw/logs"),
    )
    parser.add_argument("--tmc2-root", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)

    args = parser.parse_args()
    command = args.command

    if command and command[0] == "--":
        command = command[1:]

    if not command:
        parser.error("Supply the encoder command after --")

    args.cwd = args.cwd.resolve()
    args.domain = args.domain.resolve()
    args.csv = args.csv.resolve()
    args.log_dir = args.log_dir.resolve()
    args.tmc2_root = args.tmc2_root.resolve()

    if not args.cwd.is_dir():
        parser.error(f"Working directory not found: {args.cwd}")
    if not args.tmc2_root.is_dir():
        parser.error(f"TMC2 root not found: {args.tmc2_root}")
    if args.frame_count <= 0 or args.repeat <= 0:
        parser.error("frame-count and repeat must be positive")
    if not (args.domain / "energy_uj").exists():
        parser.error(f"No energy counter found at {args.domain}")

    try:
        subprocess.run(["sudo", "-v"], check=True)
        energy_before, maximum, domain_name = read_energy(args.domain)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Cannot access energy counter: {exc}")

    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc).isoformat()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    args.log_dir.mkdir(parents=True, exist_ok=True)
    log_path = args.log_dir / (
        f"{args.sequence}_{stamp}_{run_id[:8]}.log"
    )

    try:
        commit = subprocess.run(
            ["git", "-C", str(args.tmc2_root),
             "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = ""

    print(f"Run ID: {run_id}")
    print(f"Log: {log_path}")
    print(f"Energy domain: {domain_name}")
    print(f"Starting: {' '.join(command)}", flush=True)

    try:
        measurement = run_and_sample(
            command=command,
            cwd=args.cwd,
            log_path=log_path,
            domain=args.domain,
            expected_range=maximum,
        )
    except (OSError, ValueError,
            subprocess.CalledProcessError) as exc:
        sys.exit(
            f"Measurement failed: {exc}\n"
            f"Inspect the preserved log if it exists: {log_path}"
        )

    finished_at = datetime.now(timezone.utc).isoformat()

    elapsed_s = measurement["elapsed_s"]
    total_energy_j = measurement["energy_delta_uj"] / 1_000_000
    average_power = (
        total_energy_j / elapsed_s if elapsed_s > 0 else None
    )

    try:
        stages = measurement["stages"]
        errors = measurement["sampling_errors"]

        # Reject unrecognized or unmatched markers instead of silently
        # appending a misleading measurement.
        if errors:
            raise ValueError("; ".join(errors))

        for stage, calls in stages.items():
            maximum_calls = MAX_CALLS.get(stage, 1)
            if len(calls) > maximum_calls:
                raise ValueError(
                    f"{stage} had {len(calls)} calls; "
                    f"CSV supports {maximum_calls}. "
                    "Increase MAX_CALLS before recording this run."
                )

        if measurement["exit_code"] != 0:
            raise ValueError(
                f"Encoder exited with {measurement['exit_code']}."
            )

        if "patch_generation" not in stages:
            raise ValueError(
                "Patch-generation markers were not found."
            )

        prepare_csv(args.csv)

        row = {column: "" for column in COLUMNS}
        row.update({
            "run_id": run_id,
            "started_at_utc": started_at,
            "finished_at_utc": finished_at,
            "platform": "fedora",
            "sequence": args.sequence,
            "config_id": args.config_id,
            "start_frame": args.start_frame,
            "frame_count": args.frame_count,
            "threads_label": args.threads,
            "repeat": args.repeat,
            "hostname": socket.gethostname(),
            "cpu": platform.processor() or platform.machine(),
            "os": platform.platform(),
            "tmc2_commit": commit,
            "energy_domain": domain_name,
            "energy_domain_path": str(args.domain),
            "energy_before_uj": measurement["energy_before_uj"],
            "energy_after_uj": measurement["energy_after_uj"],
            "energy_delta_uj": measurement["energy_delta_uj"],
            "package_energy_j": round(total_energy_j, 6),
            "elapsed_s": round(elapsed_s, 6),
            "average_package_power_w": (
                round(average_power, 6)
                if average_power is not None else ""
            ),
            "exit_code": measurement["exit_code"],
            "run_status": "success",
            "command": " ".join(command),
            "working_directory": str(args.cwd),
            "log_path": str(log_path),
        })

        for stage, calls in stages.items():
            for index, call in enumerate(calls, start=1):
                suffix = (
                    f"_call{index}"
                    if MAX_CALLS.get(stage, 1) > 1 else ""
                )
                prefix = f"stage_{stage}{suffix}"

                row[f"{prefix}_wall_ms"] = round(
                    call["wall_ms"], 6
                )
                row[f"{prefix}_cpu_ms"] = round(
                    call["cpu_ms"], 6
                )
                row[f"{prefix}_package_energy_est_j"] = round(
                    call["energy_j"], 6
                )
                row[f"{prefix}_energy_sample_interval_s"] = round(
                    call["energy_interval_s"], 6
                )
                row[f"{prefix}_energy_quality"] = (
                    call["energy_quality"]
                )

        append_row(args.csv, row)

    except (OSError, ValueError) as exc:
        sys.exit(
            f"Measurement validation failed: {exc}\n"
            f"Log preserved at {log_path}; no new row was appended."
        )

    print("\n--- EnergyMap result ---")
    print(f"Run status: {row['run_status']}")
    print(f"Elapsed: {elapsed_s:.3f} s")
    print(f"Whole-run package energy: {total_energy_j:.3f} J")
    print(f"Average package power: {average_power:.3f} W")
    print(f"Stage types captured: {len(stages)}")
    print(
        "Stage calls captured: "
        f"{sum(len(calls) for calls in stages.values())}"
    )
    print(f"Master CSV: {args.csv}")
    print(f"Log: {log_path}")
    print(
        "Reminder: stage energy values are approximate package-"
        "interval estimates, not isolated stage energy."
    )


if __name__ == "__main__":
    main()
