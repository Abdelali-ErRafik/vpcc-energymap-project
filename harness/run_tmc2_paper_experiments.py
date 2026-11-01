#!/usr/bin/env python3

"""
TMC2-only experimental runner inspired by Liu et al.

CASE 1:
    Lossless geometry + attribute configuration.
    Uses the four reference frames and five repetitions by default.

CASE 3:
    Lossy geometry + attribute configuration.
    Uses ctc-r1 through ctc-r5.

This script:
    - Calls PccAppEncoder directly.
    - Does NOT use run_energymap.py.
    - Does NOT measure RAPL energy.
    - Enables reconstruction and PSNR calculation.
    - Extracts bitstream sizes and PSNR values from encoder logs.
    - Calculates bitrate in bits per input point (bpp).
    - Saves one CSV row per execution.
    - Keeps finite PSNR values in Case 1.

IMPORTANT:
    process_wall_s includes encoding, reconstruction and metrics
    when --computeMetrics=1. It is not pure encoding time.
"""

import argparse
import csv
import random
import re
import subprocess
import sys
import time

from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent


# ============================================================
# EXPERIMENTAL SEQUENCES
# ============================================================

SEQUENCES = {
    "longdress": {
        "frame": 1300,
        "cfg": "longdress_vox10",
        "paper_time_s": 177.87,
        "frame_format": "{}",
    },

    "loot": {
        "frame": 1200,
        "cfg": "loot_vox10",
        "paper_time_s": 159.74,
        "frame_format": "{}",
    },

    "redandblack": {
        "frame": 1550,
        "cfg": "redandblack_vox10",
        "paper_time_s": 161.09,
        "frame_format": "{}",
    },

    "soldier": {
        "frame": 690,
        "cfg": "soldier_vox10",
        "paper_time_s": 219.87,
        "frame_format": "{:04d}",
    },
}


# ============================================================
# TMC2 CONFIGURATIONS
# ============================================================

COMMON_CFG = "ctc-common.cfg"

CASE1_CONDITION_CFG = (
    "ctc-all-intra-lossless-geometry-attribute.cfg"
)

CASE1_RATE_CFG = "ctc-r5-lossless.cfg"

CASE3_CONDITION_CFG = "ctc-all-intra.cfg"

CASE3_RATES = [
    "ctc-r1",
    "ctc-r2",
    "ctc-r3",
    "ctc-r4",
    "ctc-r5",
]


# QP values extracted from your actual TMC2 configuration files.
CASE3_QP = {
    "ctc-r1": {
        "geometry_qp": 32,
        "attribute_qp": 42,
        "occupancy_precision": 4,
    },
    "ctc-r2": {
        "geometry_qp": 28,
        "attribute_qp": 37,
        "occupancy_precision": 4,
    },
    "ctc-r3": {
        "geometry_qp": 24,
        "attribute_qp": 32,
        "occupancy_precision": 4,
    },
    "ctc-r4": {
        "geometry_qp": 20,
        "attribute_qp": 27,
        "occupancy_precision": 4,
    },
    "ctc-r5": {
        "geometry_qp": 16,
        "attribute_qp": 22,
        "occupancy_precision": 2,
    },
}


# ============================================================
# REGULAR EXPRESSIONS
# ============================================================

PLY_POINTS_RE = re.compile(
    rb"element\s+vertex\s+(\d+)",
    re.IGNORECASE
)


PSNR_PATTERNS = {
    "psnr_p2point": re.compile(
        r"PSNR\s*\(p2point\)\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),

    "psnr_p2plane": re.compile(
        r"PSNR\s*\(p2plane\)\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),

    "psnr_y": re.compile(
        r"c\s*\[\s*0\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),

    "psnr_u": re.compile(
        r"c\s*\[\s*1\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),

    "psnr_v": re.compile(
        r"c\s*\[\s*2\s*\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)",
        re.IGNORECASE
    ),
}


# TMC2 V3C component-size patterns.
# The full .bin size is recorded independently and is used
# for total bitrate.

COMPONENT_PATTERNS = {
    "occupancy_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_OVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),

    "geometry_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_GVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),

    "attribute_bytes": re.compile(
        r"V3CUnitSize\s*\[\s*V3C_AVD\s*\]\s*[:=]\s*(\d+)",
        re.IGNORECASE
    ),
}


# ============================================================
# PLY HELPERS
# ============================================================

def get_frame_filename(sequence, frame):

    info = SEQUENCES[sequence]

    formatted_frame = info["frame_format"].format(frame)

    return (
        f"{info['cfg']}_{formatted_frame}.ply"
    )


def get_input_ply(dataset_root, sequence, frame):

    filename = get_frame_filename(sequence, frame)

    return (
        Path(dataset_root)
        / sequence
        / sequence
        / "Ply"
        / filename
    )


def get_point_count(ply_path):

    """
    Read the number of vertices from a PLY header.

    Works with ASCII and binary PLY files because the
    vertex count is stored in the header.
    """

    try:

        with open(ply_path, "rb") as f:
            header = f.read(65536)

        match = PLY_POINTS_RE.search(header)

        if match:
            return int(match.group(1))

    except OSError:
        pass

    return None


# ============================================================
# METRIC HELPERS
# ============================================================

def parse_metric(pattern, log_text):

    matches = pattern.findall(log_text)

    if not matches:
        return None

    value = matches[-1]

    if value.lower() == "inf":
        return float("inf")

    try:
        return float(value)
    except ValueError:
        return None


def extract_metrics(log_text):

    results = {}

    for name, pattern in PSNR_PATTERNS.items():

        results[name] = parse_metric(
            pattern,
            log_text
        )

    return results


def extract_component_sizes(log_text):

    results = {}

    for name, pattern in COMPONENT_PATTERNS.items():

        matches = pattern.findall(log_text)

        if matches:
            results[name] = int(matches[-1])
        else:
            results[name] = None

    return results


def calculate_bpp(byte_size, point_count):

    """
    Bits per input point:

        bpp = (bytes * 8) / input_points
    """

    if byte_size is None:
        return None

    if point_count is None or point_count <= 0:
        return None

    return (byte_size * 8) / point_count


def format_value(value, digits=6):

    if value is None:
        return ""

    if value == float("inf"):
        return "inf"

    if value == float("-inf"):
        return "-inf"

    if isinstance(value, float):
        return round(value, digits)

    return value


# ============================================================
# TMC2 COMMAND
# ============================================================

def build_tmc2_command(
    dataset_root,
    sequence,
    frame,
    condition_cfg,
    rate_cfg,
    bitstream_path,
    reconstruction_pattern,
    compute_metrics,
):

    """
    Build PccAppEncoder command.

    The command is executed from the TMC2 build/ directory.

    Configuration order:
        common -> condition -> sequence -> rate

    This follows the configuration order used by your
    existing validation scripts.
    """

    info = SEQUENCES[sequence]

    dataset_root = str(
        Path(dataset_root).resolve()
    ).replace("\\", "/")

    frame_format = info["frame_format"]

    # Input PLY pattern.
    input_pattern = (
        f"{dataset_root}/{sequence}/{sequence}/Ply/"
        f"{info['cfg']}_{frame_format.replace('{}', '%i').replace('{:04d}', '%04i')}"
        ".ply"
    )

    command = [

        "../bin/PccAppEncoder",

        "--configurationFolder=../cfg/",

        f"--config=../cfg/common/{COMMON_CFG}",

        f"--config=../cfg/condition/{condition_cfg}",

        f"--config=../cfg/sequence/{info['cfg']}.cfg",

        f"--config=../cfg/rate/{rate_cfg}",

        f"--uncompressedDataPath={input_pattern}",

        f"--startFrameNumber={frame}",

        "--frameCount=1",

        (
            "--compressedStreamPath="
            + str(bitstream_path.resolve()).replace("\\", "/")
        ),
    ]

    if compute_metrics:

        command.extend([

            (
                "--reconstructedDataPath="
                + str(reconstruction_pattern.resolve()).replace("\\", "/")
            ),

            "--computeMetrics=1",
        ])

    return command


# ============================================================
# CSV
# ============================================================

CSV_FIELDS = [

    "run_id",
    "timestamp_utc",

    "case",
    "sequence",
    "frame",
    "rate_point",

    "geometry_qp",
    "attribute_qp",
    "occupancy_precision",

    "return_code",
    "status",

    "process_wall_s_including_metrics",

    "input_points",

    "bitstream_bytes",

    "occupancy_bytes_from_log",
    "geometry_bytes_from_log",
    "attribute_bytes_from_log",

    "occupancy_bpp",
    "geometry_bpp",
    "attribute_bpp",
    "total_bpp",

    "psnr_p2point",
    "psnr_p2plane",

    "psnr_y",
    "psnr_u",
    "psnr_v",

    "log_file",
    "bitstream_file",
]


def append_csv(csv_path, row):

    csv_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file_exists = csv_path.exists()

    with open(
        csv_path,
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=CSV_FIELDS,
            extrasaction="ignore"
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)


# ============================================================
# SINGLE EXECUTION
# ============================================================

def run_one(
    build_dir,
    dataset_root,
    sequence,
    case_name,
    rate_point,
    frame,
    run_id,
    output_dir,
    log_dir,
    compute_metrics,
):

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    log_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    if case_name == "case1_lossless":

        condition_cfg = CASE1_CONDITION_CFG
        rate_cfg = CASE1_RATE_CFG

    else:

        condition_cfg = CASE3_CONDITION_CFG
        rate_cfg = f"{rate_point}.cfg"

    bitstream_path = (
        output_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}.bin"
    )

    reconstruction_pattern = (
        output_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}_%i.ply"
    )

    log_path = (
        log_dir
        / f"{run_id}_{sequence}_{case_name}_{rate_point}.log"
    )

    command = build_tmc2_command(
        dataset_root=dataset_root,
        sequence=sequence,
        frame=frame,
        condition_cfg=condition_cfg,
        rate_cfg=rate_cfg,
        bitstream_path=bitstream_path,
        reconstruction_pattern=reconstruction_pattern,
        compute_metrics=compute_metrics,
    )

    print("  Launching PccAppEncoder...")

    start = time.perf_counter()

    try:

        process = subprocess.run(
            command,
            cwd=build_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            check=False,
        )

        elapsed = time.perf_counter() - start

        log_text = process.stdout or ""

        return_code = process.returncode

    except OSError as exc:

        elapsed = time.perf_counter() - start

        log_text = str(exc)

        return_code = -1

    # Preserve the complete log.
    log_path.write_text(
        log_text,
        encoding="utf-8",
        errors="replace"
    )

    # Input point count.
    ply_path = get_input_ply(
        dataset_root,
        sequence,
        frame
    )

    point_count = get_point_count(ply_path)

    # Complete bitstream size.
    bitstream_bytes = (
        bitstream_path.stat().st_size
        if bitstream_path.exists()
        else None
    )

    # Component sizes extracted from the log.
    component_sizes = extract_component_sizes(log_text)

    # PSNR values.
    metrics = extract_metrics(log_text)

    # Calculate component bitrates.
    occupancy_bpp = calculate_bpp(
        component_sizes["occupancy_bytes"],
        point_count
    )

    geometry_bpp = calculate_bpp(
        component_sizes["geometry_bytes"],
        point_count
    )

    attribute_bpp = calculate_bpp(
        component_sizes["attribute_bytes"],
        point_count
    )

    # Total bitrate uses the actual complete .bin file.
    total_bpp = calculate_bpp(
        bitstream_bytes,
        point_count
    )

    row = {

        "run_id": run_id,

        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "case": case_name,

        "sequence": sequence,

        "frame": frame,

        "rate_point": rate_point,

        "geometry_qp": "",

        "attribute_qp": "",

        "occupancy_precision": "",

        "return_code": return_code,

        "status": (
            "success"
            if return_code == 0
            else "failed"
        ),

        "process_wall_s_including_metrics": format_value(
            elapsed,
            3
        ),

        "input_points": (
            point_count
            if point_count is not None
            else ""
        ),

        "bitstream_bytes": (
            bitstream_bytes
            if bitstream_bytes is not None
            else ""
        ),

        "occupancy_bytes_from_log": (
            component_sizes["occupancy_bytes"]
            if component_sizes["occupancy_bytes"] is not None
            else ""
        ),

        "geometry_bytes_from_log": (
            component_sizes["geometry_bytes"]
            if component_sizes["geometry_bytes"] is not None
            else ""
        ),

        "attribute_bytes_from_log": (
            component_sizes["attribute_bytes"]
            if component_sizes["attribute_bytes"] is not None
            else ""
        ),

        "occupancy_bpp": format_value(occupancy_bpp),

        "geometry_bpp": format_value(geometry_bpp),

        "attribute_bpp": format_value(attribute_bpp),

        "total_bpp": format_value(total_bpp),

        "psnr_p2point": format_value(
            metrics["psnr_p2point"],
            4
        ),

        "psnr_p2plane": format_value(
            metrics["psnr_p2plane"],
            4
        ),

        "psnr_y": format_value(
            metrics["psnr_y"],
            4
        ),

        "psnr_u": format_value(
            metrics["psnr_u"],
            4
        ),

        "psnr_v": format_value(
            metrics["psnr_v"],
            4
        ),

        "log_file": str(log_path),

        "bitstream_file": str(bitstream_path),
    }

    # Add the actual QP values for Case 3.
    if case_name == "case3_lossy":

        qp = CASE3_QP[rate_point]

        row["geometry_qp"] = qp["geometry_qp"]

        row["attribute_qp"] = qp["attribute_qp"]

        row["occupancy_precision"] = qp["occupancy_precision"]

    return row


# ============================================================
# EXPERIMENT PLAN
# ============================================================

def build_jobs(args):

    jobs = []

    for sequence in args.sequences:

        frame = SEQUENCES[sequence]["frame"]

        # CASE 1
        if not args.case3_only:

            for repetition in range(
                1,
                args.case1_repetitions + 1
            ):

                jobs.append({

                    "case": "case1_lossless",

                    "sequence": sequence,

                    "frame": frame,

                    "rate_point": "ctc-r5-lossless",

                    "repeat": repetition,
                })

        # CASE 3
        if not args.case1_only:

            for rate in args.rates:

                for repetition in range(
                    1,
                    args.case3_repetitions + 1
                ):

                    jobs.append({

                        "case": "case3_lossy",

                        "sequence": sequence,

                        "frame": frame,

                        "rate_point": rate,

                        "repeat": repetition,
                    })

    random.Random(args.seed).shuffle(jobs)

    for index, job in enumerate(
        jobs,
        start=1
    ):

        job["run_id"] = f"V{index:03d}"

    return jobs


def print_plan(jobs, args):

    print("\n" + "=" * 75)

    print("TMC2-ONLY PAPER EXPERIMENTS")

    print("=" * 75)

    print("Sequences:", ", ".join(args.sequences))

    if not args.case3_only:

        print(
            "Case 1: Lossless configuration | "
            f"{args.case1_repetitions} repetitions"
        )

    if not args.case1_only:

        print(
            "Case 3: Lossy configuration | "
            f"Rates: {', '.join(args.rates)} | "
            f"{args.case3_repetitions} repetitions per rate"
        )

    print("Total executions:", len(jobs))

    print("Random seed:", args.seed)

    print("Metrics enabled:", not args.no_metrics)

    print("\nExecution plan:")

    for job in jobs[:20]:

        print(
            f"{job['run_id']} | "
            f"{job['case']} | "
            f"{job['sequence']} | "
            f"frame={job['frame']} | "
            f"{job['rate_point']} | "
            f"rep={job['repeat']}"
        )

    if len(jobs) > 20:

        print(
            f"... {len(jobs) - 20} additional executions"
        )

    print("=" * 75)


def write_plan(path, jobs):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fields = [
        "run_id",
        "case",
        "sequence",
        "frame",
        "rate_point",
        "repeat",
    ]

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fields
        )

        writer.writeheader()

        writer.writerows(jobs)


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="TMC2-only Case 1 and Case 3 experiments."
    )

    parser.add_argument(
        "--tmc2-root",
        type=Path,
        help="TMC2 repository root."
    )

    parser.add_argument(
        "--dataset-root",
        type=Path,
        help="Dataset directory containing longdress/, loot/, etc."
    )

    parser.add_argument(
        "--sequences",
        nargs="+",
        default=sorted(SEQUENCES),
        choices=sorted(SEQUENCES)
    )

    parser.add_argument(
        "--rates",
        nargs="+",
        default=CASE3_RATES,
        choices=CASE3_RATES
    )

    parser.add_argument(
        "--case1-repetitions",
        type=int,
        default=5
    )

    parser.add_argument(
        "--case3-repetitions",
        type=int,
        default=1
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20261101
    )

    parser.add_argument(
        "--cooldown",
        type=int,
        default=30
    )

    parser.add_argument(
        "--no-warmup",
        action="store_true"
    )

    parser.add_argument(
        "--no-metrics",
        action="store_true",
        help="Disable reconstruction and PSNR calculation."
    )

    parser.add_argument(
        "--case1-only",
        action="store_true"
    )

    parser.add_argument(
        "--case3-only",
        action="store_true"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true"
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "paper_experiments"
    )

    args = parser.parse_args()

    if args.case1_only and args.case3_only:

        parser.error(
            "Cannot use --case1-only and --case3-only together."
        )

    if args.case1_repetitions < 1:

        parser.error(
            "--case1-repetitions must be >= 1"
        )

    if args.case3_repetitions < 1:

        parser.error(
            "--case3-repetitions must be >= 1"
        )

    if args.cooldown < 0:

        parser.error(
            "--cooldown must be >= 0"
        )

    jobs = build_jobs(args)

    output_dir = args.output_dir.resolve()

    csv_path = (
        output_dir
        / "tmc2_paper_results.csv"
    )

    plan_path = (
        output_dir
        / "tmc2_paper_run_plan.csv"
    )

    logs_dir = output_dir / "logs"

    bitstreams_dir = output_dir / "bitstreams"

    print_plan(jobs, args)

    write_plan(
        plan_path,
        jobs
    )

    print("\nPlan written to:", plan_path)

    if args.dry_run:

        print("\nDry run: no encoding was performed.")

        return 0

    if args.tmc2_root is None:

        parser.error(
            "--tmc2-root is required."
        )

    if args.dataset_root is None:

        parser.error(
            "--dataset-root is required."
        )

    tmc2_root = args.tmc2_root.resolve()

    dataset_root = args.dataset_root.resolve()

    build_dir = tmc2_root / "build"

    encoder = tmc2_root / "bin" / "PccAppEncoder"

    if not build_dir.is_dir():

        parser.error(
            f"TMC2 build directory not found: {build_dir}"
        )

    if not encoder.is_file():

        parser.error(
            f"PccAppEncoder not found: {encoder}"
        )

    # Validate all input PLY files before starting.
    for sequence in args.sequences:

        frame = SEQUENCES[sequence]["frame"]

        ply = get_input_ply(
            dataset_root,
            sequence,
            frame
        )

        if not ply.is_file():

            parser.error(
                f"Input PLY not found: {ply}"
            )

    # Avoid accidentally mixing old and new measurements.
    if csv_path.exists():

        parser.error(
            f"CSV already exists: {csv_path}\n"
            "Move or rename it before starting a new experiment."
        )

    logs_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    bitstreams_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # WARM-UP
    # --------------------------------------------------------

    if not args.no_warmup and jobs:

        first = jobs[0]

        print("\nWarm-up execution (discarded)...")

        if first["case"] == "case1_lossless":

            condition_cfg = CASE1_CONDITION_CFG

            rate_cfg = CASE1_RATE_CFG

        else:

            condition_cfg = CASE3_CONDITION_CFG

            rate_cfg = f"{first['rate_point']}.cfg"

        warmup_bin = bitstreams_dir / "warmup.bin"

        warmup_rec = bitstreams_dir / "warmup_%i.ply"

        warmup_cmd = build_tmc2_command(
            dataset_root,
            first["sequence"],
            first["frame"],
            condition_cfg,
            rate_cfg,
            warmup_bin,
            warmup_rec,
            not args.no_metrics,
        )

        warmup = subprocess.run(
            warmup_cmd,
            cwd=build_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )

        print(
            "Warm-up return code:",
            warmup.returncode
        )

        if args.cooldown:

            time.sleep(args.cooldown)

    # --------------------------------------------------------
    # EXPERIMENT EXECUTION
    # --------------------------------------------------------

    failed = 0

    for index, job in enumerate(
        jobs,
        start=1
    ):

        print(
            f"\n[{index}/{len(jobs)}] "
            f"{job['run_id']} | "
            f"{job['case']} | "
            f"{job['sequence']} | "
            f"{job['rate_point']} | "
            f"repeat={job['repeat']}"
        )

        row = run_one(
            build_dir=build_dir,
            dataset_root=dataset_root,
            sequence=job["sequence"],
            case_name=job["case"],
            rate_point=job["rate_point"],
            frame=job["frame"],
            run_id=job["run_id"],
            output_dir=bitstreams_dir,
            log_dir=logs_dir,
            compute_metrics=not args.no_metrics,
        )

        append_csv(
            csv_path,
            row
        )

        print("  Status:", row["status"])

        print(
            "  Process wall time:",
            row["process_wall_s_including_metrics"],
            "seconds"
        )

        print(
            "  Bitstream:",
            row["bitstream_bytes"],
            "bytes"
        )

        print(
            "  Total bitrate:",
            row["total_bpp"],
            "bpp"
        )

        print(
            "  Y-PSNR:",
            row["psnr_y"],
            "dB"
        )

        if not row["occupancy_bytes_from_log"]:

            print(
                "  WARNING: occupancy size not parsed. "
                "Inspect the log."
            )

        if not row["geometry_bytes_from_log"]:

            print(
                "  WARNING: geometry size not parsed. "
                "Inspect the log."
            )

        if not row["attribute_bytes_from_log"]:

            print(
                "  WARNING: attribute size not parsed. "
                "Inspect the log."
            )

        if row["status"] != "success":

            failed += 1

        if index < len(jobs) and args.cooldown:

            print(
                f"  Cooldown: {args.cooldown} seconds"
            )

            time.sleep(args.cooldown)

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    print("\n" + "=" * 75)

    print("EXPERIMENTS FINISHED")

    print("=" * 75)

    print(
        f"Successful executions: {len(jobs) - failed}/{len(jobs)}"
    )

    print("Failed executions:", failed)

    print("CSV:", csv_path)

    print("Logs:", logs_dir)

    print("Bitstreams and reconstructions:", bitstreams_dir)

    print()
    print(
        "NOTE: process_wall_s_including_metrics includes "
        "reconstruction and metric calculation."
    )

    print(
        "Finite Case 1 PSNR values are retained as measured."
    )

    print("=" * 75)

    return 1 if failed else 0


if __name__ == "__main__":

    raise SystemExit(main())