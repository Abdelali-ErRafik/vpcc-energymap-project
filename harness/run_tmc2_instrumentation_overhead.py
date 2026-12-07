#!/usr/bin/env python3
"""Compare the cost of native TMC2 probes at the lossy r3 reference.

Four sequences, one frame each, three paired repetitions, 24 encodings.
ON and OFF use the same executable and external package RAPL sampler.
OFF disables ENERGYMAP_NATIVE. Both modes still emit ENERGYMAP_STAGE markers.
"""

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

import run_tmc2_native_four_sequences as native
import run_tmc2_repeated_energy_ci as base

REPETITIONS = 3
COOLDOWN_S = 120
METRICS = {
    'wall_s': 'process_wall_s_including_metrics',
    'energy_j': 'rapl_package_energy_j',
}


def build_plan(seed):
    rng = random.Random(seed)
    sequences = list(native.SEQUENCES)
    rng.shuffle(sequences)
    on_first = set(sequences[:len(sequences) // 2])
    jobs = []
    for block in range(1, REPETITIONS + 1):
        rng.shuffle(sequences)
        for sequence in sequences:
            first = int((sequence in on_first) == (block % 2 == 1))
            for position, enabled in enumerate((first, 1 - first), start=1):
                mode = 'on' if enabled else 'off'
                jobs.append(dict(
                    native.BASELINE,
                    run_id=f'overhead_{sequence}_b{block}_{mode}',
                    sequence=sequence,
                    frame=native.SEQUENCES[sequence]['frame'],
                    block_id=block,
                    repetition=block,
                    pair_position=position,
                    profile_enabled=enabled,
                    parameter='instrumentation',
                    parameter_value=enabled,
                    is_reference=int(not enabled),
                ))
    return jobs


def compare_pair(first, second):
    off, on = sorted((first, second), key=lambda row: row['profile_enabled'])
    pair = dict(sequence=on['sequence'], block_id=on['block_id'],
                off_run_id=off['run_id'], on_run_id=on['run_id'],
                first_mode='on' if first['profile_enabled'] else 'off',
                bitstream_identical=int(on['bitstream_sha256'] == off['bitstream_sha256']))
    for metric, field in METRICS.items():
        pair[f'off_{metric}'] = off[field]
        pair[f'on_{metric}'] = on[field]
        pair[f'delta_{metric}'] = on[field] - off[field]
        pair[f'delta_{metric}_pct'] = 100 * pair[f'delta_{metric}'] / off[field]
    return pair


def summarize(pairs):
    summary = []
    for sequence in native.SEQUENCES:
        matched = [p for p in pairs if p['sequence'] == sequence and p['bitstream_identical']]
        if not matched:
            continue
        row = dict(sequence=sequence, valid_pairs=len(matched), planned_pairs=REPETITIONS)
        for metric in METRICS:
            for mode in ('off', 'on'):
                row[f'mean_{mode}_{metric}'] = statistics.mean(p[f'{mode}_{metric}'] for p in matched)
            for field in (f'delta_{metric}', f'delta_{metric}_pct'):
                values = [p[field] for p in matched]
                mean = statistics.mean(values)
                margin = native.ci_margin_95(values)
                row[f'mean_{field}'] = mean
                row[f'{field}_ci95_low'] = mean - margin if margin is not None else ''
                row[f'{field}_ci95_high'] = mean + margin if margin is not None else ''
        summary.append(row)
    return summary


def check_inputs(args):
    encoder = args.tmc2_root / 'bin' / 'PccAppEncoder'
    for executable in (encoder, args.time_binary):
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise RuntimeError(f'Missing or non-executable file: {executable}')
    binary = encoder.read_bytes()
    if b'ENERGYMAP_NATIVE|' not in binary:
        raise RuntimeError(f'Encoder does not contain native profiling: {encoder}')
    if not (args.tmc2_root / 'build-native').is_dir():
        raise RuntimeError(f'Missing encoder working directory: {args.tmc2_root / "build-native"}')
    configs = [f'common/{base.COMMON_CFG}', f'condition/{base.CASE3_CONDITION_CFG}', 'rate/ctc-r3.cfg']
    for sequence, info in native.SEQUENCES.items():
        configs.append(f'sequence/{info["cfg"]}.cfg')
        path = base.get_input_ply(args.dataset_root, sequence, info['frame'])
        if not base.get_point_count(path):
            raise RuntimeError(f'Missing or unreadable input: {path}')
    for config in configs:
        path = args.tmc2_root / 'cfg' / config
        if not path.is_file():
            raise RuntimeError(f'Missing configuration: {path}')
    return hashlib.sha256(binary).hexdigest()


def run_campaign(args, jobs, encoder_sha256, sampler):
    before = sampler.snapshot()
    time.sleep(0.05)
    energy = base.calculate_rapl_energy(before, sampler.snapshot())
    if sampler.error or energy is None or energy <= 0:
        raise RuntimeError(sampler.error or 'RAPL counter did not advance')
    read_times_ms = []
    for _ in range(100):
        start = time.perf_counter()
        sampler.snapshot()
        read_times_ms.append(1000 * (time.perf_counter() - start))
    if sampler.error:
        raise RuntimeError(sampler.error)
    rapl_read_p95_ms = sorted(read_times_ms)[94]
    args.min_stage_ms = max(args.min_stage_ms, 20 * rapl_read_p95_ms)

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / 'logs').mkdir()
    (out / 'bitstreams').mkdir()
    shutil.copytree(args.tmc2_root / 'cfg', out / 'config_snapshot')
    native.write_csv(out / 'plan.csv', jobs)
    manifest = dict(
        args=vars(args), encoder_sha256=encoder_sha256, baseline=native.BASELINE,
        rate_point='ctc-r3', repetitions=REPETITIONS, cooldown_s=COOLDOWN_S,
        planned_encodings=len(jobs), rapl_read_p95_ms=rapl_read_p95_ms,
        energy_scope='RAPL package during whole process including metrics',
        note='ENERGYMAP_STAGE markers run in both modes. ENERGYMAP_NATIVE is the treatment.',
    )
    (out / 'manifest.json').write_text(json.dumps(manifest, default=str, indent=2) + '\n')

    results, stage_rows, pairs = [], [], []
    for index, job in enumerate(jobs, start=1):
        print(f'[{index}/{len(jobs)}] {job["run_id"]}', flush=True)
        row, records, _ = native.execute(job, args, out, sampler)
        row['pair_position'] = job['pair_position']
        energy = row['rapl_package_energy_j']
        if row['status'] != 'success':
            failure = 'Encoder, parameter or native measurement validation failed'
        elif not row['bitstream_bytes']:
            failure = 'Empty bitstream'
        elif energy is None or not math.isfinite(energy) or energy <= 0:
            failure = 'Missing or invalid package energy'
        elif not job['profile_enabled'] and len(records) != 1:
            failure = 'Native probe records found with ENERGYMAP_NATIVE=0'
        else:
            failure = ''
        row['status_detail'] = failure
        if failure:
            row['status'] = 'failed'
        results.append(row)
        stage_rows.extend(records)
        native.write_csv(out / 'results.csv', results)
        native.write_csv(out / 'stage_energy.csv', stage_rows)
        if failure:
            raise RuntimeError(f'{failure}. See {row["log_file"]}')
        print(f'  {row[METRICS["wall_s"]]:.2f} s, {energy:.2f} J', flush=True)

        if job['pair_position'] == 2:
            pair = compare_pair(*results[-2:])
            pairs.append(pair)
            native.write_csv(out / 'paired_overhead.csv', pairs)
            if not pair['bitstream_identical']:
                raise RuntimeError(f'ON/OFF bitstreams differ for {job["sequence"]}, block {job["block_id"]}')
            native.write_csv(out / 'overhead_summary.csv', summarize(pairs))
        if index < len(jobs):
            time.sleep(COOLDOWN_S)

    print(f'Completed {len(pairs)} pairs. Summary: {out / "overhead_summary.csv"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tmc2-root', type=Path, default=native.ROOT / 'mpeg-pcc-tmc2-clean_copy')
    parser.add_argument('--dataset-root', type=Path, default=native.ROOT.parent / 'datasets')
    parser.add_argument('--output-dir', type=Path, default=native.ROOT / 'data' / 'native_instrumentation_overhead_v1')
    parser.add_argument('--rapl-root', type=Path, default=Path('/sys/class/powercap'))
    parser.add_argument('--time-binary', type=Path, default=Path('/usr/bin/time'))
    parser.add_argument('--seed', type=int, default=20261207)
    parser.add_argument('--dry-run', action='store_true', help='Print the plan without running TMC2')
    parser.set_defaults(sample_ms=5, min_stage_ms=10, power_bound_w=120, run_timeout=1800)
    args = parser.parse_args()
    for name in ('tmc2_root', 'dataset_root', 'output_dir', 'rapl_root', 'time_binary'):
        setattr(args, name, getattr(args, name).resolve())

    jobs = build_plan(args.seed)
    print(f'{len(jobs)} encodings in {REPETITIONS} blocks, {COOLDOWN_S} s between encodings', flush=True)
    if args.dry_run:
        for job in jobs:
            print(job['run_id'])
        return

    if args.output_dir.exists() and (not args.output_dir.is_dir() or any(args.output_dir.iterdir())):
        parser.error('Use a new or empty output directory')
    encoder_sha256 = check_inputs(args)
    sampler = base.PackageSampler(args.rapl_root, 'direct', args.power_bound_w)
    try:
        run_campaign(args, jobs, encoder_sha256, sampler)
    finally:
        sampler.close()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f'ERROR: {exc}')
