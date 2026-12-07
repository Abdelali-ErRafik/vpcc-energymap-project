#!/usr/bin/env python3
"""Measure whole-run time, RAPL energy and quality at 1, 2, 4 and 6 threads.

Four sequences at the lossy r3 reference, three randomized blocks, 48 encodings.
Native stage probes are disabled. The external RAPL sampler is active for all runs.
"""

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import run_tmc2_k_bdrate_campaign as checks
import run_tmc2_native_four_sequences as native
import run_tmc2_repeated_energy_ci as base

THREAD_COUNTS = (1, 2, 4, 6)
REPETITIONS = 3
COOLDOWN_S = 120
RATE_POINT = 'ctc-r3'
METRICS = ('wall_s', 'energy_j', 'power_w')


def build_plan(seed):
    rng = random.Random(seed)
    jobs = []
    for block in range(1, REPETITIONS + 1):
        sequences = list(native.SEQUENCES)
        rng.shuffle(sequences)
        for sequence in sequences:
            threads = list(THREAD_COUNTS)
            rng.shuffle(threads)
            for count in threads:
                jobs.append(dict(
                    native.BASELINE,
                    run_id=f'threads_{sequence}_b{block}_t{count}',
                    sequence=sequence,
                    frame=native.SEQUENCES[sequence]['frame'],
                    rate_point=RATE_POINT,
                    block_id=block,
                    nbThread=count,
                ))
    return jobs


def encode(job, args, sampler):
    out = args.output_dir
    run_id = job['run_id']
    stream = out / 'bitstreams' / f'{run_id}.bin'
    log_path = out / 'logs' / f'{run_id}.log'
    base.CURRENT = job
    command = base.build_tmc2_command(
        args.dataset_root, job['sequence'], job['frame'],
        base.CASE3_CONDITION_CFG, f'{RATE_POINT}.cfg', stream,
        stream.with_name(f'{run_id}_%i.ply'), compute_metrics=True,
    )
    command[0] = str(args.tmc2_root / 'bin' / 'PccAppEncoder')
    command.extend(f'--videoEncoder{component}CodecId=HMLIB'
                   for component in ('Geometry', 'Attribute', 'Occupancy'))
    env = dict(os.environ, ENERGYMAP_NATIVE='0')
    with (out / 'commands.jsonl').open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(dict(run_id=run_id, cwd=str(args.build_dir),
                                     argv=command, energy_map_native=0)) + '\n')

    before = sampler.snapshot()
    if sampler.error:
        raise RuntimeError(sampler.error)
    start = time.monotonic()
    with log_path.open('w', encoding='utf-8') as log:
        process = subprocess.Popen(base.build_timed_command(command, args.time_binary),
                                   cwd=args.build_dir, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = process.wait(timeout=1800)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            raise
    wall = time.monotonic() - start
    energy = base.calculate_rapl_energy(before, sampler.snapshot())
    text = log_path.read_text(errors='replace')
    # The first nbThread in the log belongs to the encoder, before the metrics block.
    mismatches = []
    for name in (*native.BASELINE, 'nbThread'):
        actual = re.search(rf'^\s*{re.escape(name)}\s+([+-]?\d+)\s*$', text, re.MULTILINE)
        if actual is None or int(actual[1]) != job[name]:
            mismatches.append(name)
    if 'ENERGYMAP_NATIVE|' in text:
        mismatches.append('ENERGYMAP_NATIVE')
    points = base.get_point_count(base.get_input_ply(args.dataset_root, job['sequence'], job['frame']))
    size = stream.stat().st_size if stream.is_file() else 0
    metrics = base.extract_metrics(text)
    failures = checks.raisons_d_echec(code, mismatches, size, points, metrics, True, energy)
    if sampler.error:
        failures.append(sampler.error)
    return dict(
        job,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        return_code=code, status='failed' if failures else 'success',
        status_detail='; '.join(failures),
        parameter_validation=','.join(mismatches) if mismatches else 'ok',
        wall_s=wall, energy_j=energy, power_w=energy / wall if energy is not None else None,
        **base.extract_cpu_times(text), **metrics,
        total_bpp=base.calculate_bpp(size, points), bitstream_bytes=size,
        bitstream_sha256=hashlib.sha256(stream.read_bytes()).hexdigest() if size else '',
        log_file=str(log_path),
    )


def summarize(results):
    successful = {(r['sequence'], r['block_id'], r['nbThread']): r
                  for r in results if r['status'] == 'success'}
    summaries = []
    for sequence in native.SEQUENCES:
        for count in THREAD_COUNTS:
            matched = []
            for block in range(1, REPETITIONS + 1):
                reference = successful.get((sequence, block, 1))
                variant = successful.get((sequence, block, count))
                if reference and variant:
                    matched.append((reference, variant))
            if not matched:
                continue
            row = dict(sequence=sequence, nbThread=count, valid_pairs=len(matched),
                       identical_streams=sum(ref['bitstream_sha256'] == run['bitstream_sha256']
                                             for ref, run in matched))
            for metric in METRICS:
                row[f'mean_{metric}'] = statistics.mean(run[metric] for _, run in matched)
                changes = [100 * (run[metric] / ref[metric] - 1) for ref, run in matched]
                mean = statistics.mean(changes)
                margin = native.ci_margin_95(changes)
                row[f'{metric}_change_pct'] = mean
                row[f'{metric}_change_pct_ci95_low'] = mean - margin if margin is not None else ''
                row[f'{metric}_change_pct_ci95_high'] = mean + margin if margin is not None else ''
            for metric in ('total_bpp', 'psnr_p2point', 'psnr_y'):
                row[f'mean_{metric}'] = statistics.mean(run[metric] for _, run in matched)
            summaries.append(row)
    return summaries


def run_campaign(args, jobs, sampler):
    rapl_error = checks.verifier_rapl(sampler)
    if rapl_error:
        raise RuntimeError(rapl_error)
    out = args.output_dir
    (out / 'logs').mkdir()
    (out / 'bitstreams').mkdir()
    shutil.copytree(args.tmc2_root / 'cfg', out / 'config_snapshot')
    native.write_csv(out / 'plan.csv', jobs)
    encoder = args.tmc2_root / 'bin' / 'PccAppEncoder'
    manifest = dict(seed=args.seed, encoder_sha256=hashlib.sha256(encoder.read_bytes()).hexdigest(),
                    baseline=native.BASELINE, threads=THREAD_COUNTS, repetitions=REPETITIONS,
                    cooldown_s=COOLDOWN_S, dataset_root=str(args.dataset_root),
                    rapl_root=str(args.rapl_root), native_probes_enabled=False,
                    energy_scope='RAPL package during whole process, including metrics')
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    results = []
    for index, job in enumerate(jobs, start=1):
        print(f'[{index}/{len(jobs)}] {job["run_id"]}', flush=True)
        row = encode(job, args, sampler)
        results.append(row)
        native.write_csv(out / 'results.csv', results)
        if row['status'] != 'success':
            raise RuntimeError(f'{row["status_detail"]}. See {row["log_file"]}')
        native.write_csv(out / 'thread_summary.csv', summarize(results))
        print(f'  {row["wall_s"]:.2f} s, {row["energy_j"]:.2f} J', flush=True)
        if index < len(jobs):
            time.sleep(COOLDOWN_S)
    print(f'Summary: {out / "thread_summary.csv"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tmc2-root', type=Path, default=native.ROOT / 'mpeg-pcc-tmc2-clean_copy')
    parser.add_argument('--dataset-root', type=Path, default=native.ROOT.parent / 'datasets')
    parser.add_argument('--output-dir', type=Path, default=native.ROOT / 'data' / 'tmc2_threads_v1')
    parser.add_argument('--rapl-root', type=Path, default=Path('/sys/class/powercap'))
    parser.add_argument('--time-binary', type=Path, default=Path('/usr/bin/time'))
    parser.add_argument('--seed', type=int, default=20261207)
    parser.add_argument('--dry-run', action='store_true', help='Print the plan without encoding')
    args = parser.parse_args()
    for name in ('tmc2_root', 'dataset_root', 'output_dir', 'rapl_root', 'time_binary'):
        setattr(args, name, getattr(args, name).resolve())
    args.build_dir = args.tmc2_root / 'build-native'
    args.native = False
    args.keep_reconstructions = True

    jobs = build_plan(args.seed)
    print(f'{len(jobs)} encodings, {COOLDOWN_S} s between encodings', flush=True)
    if args.dry_run:
        for job in jobs:
            print(job['run_id'])
        return

    out = args.output_dir
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error('Use a new or empty output directory')
    out.mkdir(parents=True, exist_ok=True)
    problems = checks.preflight(args, jobs)
    if problems:
        raise RuntimeError('\n'.join(problems))
    sampler = base.PackageSampler(args.rapl_root, 'direct', 120)
    try:
        run_campaign(args, jobs, sampler)
    finally:
        sampler.close()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f'ERROR: {exc}')
