#!/usr/bin/env python3
"""Native RAPL parents/patch children and explicitly ESTIMATED HM children.

Default: exactly three pilot encodings (profiled baseline, unprofiled baseline,
profiled k=8). Full mode: 216 runs on longdress and soldier, three blocks/repetitions, original values
plus the six requested additions for each parameter. Python stdlib only for
execution; optional SciPy supplies Student-t confidence intervals in summaries.
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import signal
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tmc2_repeated_energy_ci as base

ROOT = Path(__file__).resolve().parents[1]
BASELINE = dict(base.BASELINE)
SEQUENCES = {name: base.SEQUENCES[name] for name in ('longdress', 'soldier')}
SWEEPS = {
    'iterationCountRefineSegmentation': [1, 2, 4, 5, 10, 20, 25, 35, 50],
    'nnNormalEstimation': [5, 6, 7, 8, 16, 32, 40, 48, 64],
    'geometryQP': [10, 12, 14, 16, 24, 32, 34, 36, 38],
    'attributeQP': [16, 18, 20, 22, 32, 42, 44, 46, 48],
}
PARENTS = {'patch_generation', 'geometry_video_encoding_d0', 'attribute_video_encoding_t0'}
NATIVE_FIELDS = ['stage_name', 'parent_stage', 'stage_wall_ms', 'stage_cpu_ms',
                 'raw_stage_energy_j', 'stage_energy_j', 'energy_method',
                 'measurement_status', 'occurrences', 'short_intervals']
META = ['parameter', 'parameter_value', 'is_reference', 'repetition', 'block_id',
        'sequence', 'frame', 'profile_enabled', *BASELINE]


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def parse_native(text):
    records = []
    for line in text.splitlines():
        if not line.startswith('ENERGYMAP_NATIVE|'):
            continue
        parts = line.split('|')[1:]
        if len(parts) != len(NATIVE_FIELDS):
            raise RuntimeError(f'Malformed native record: {line}')
        record = dict(zip(NATIVE_FIELDS, parts))
        for field in ['stage_wall_ms', 'stage_cpu_ms', 'raw_stage_energy_j', 'stage_energy_j']:
            if record[field] and not math.isfinite(float(record[field])):
                raise RuntimeError(f'Nonfinite native metric: {line}')
        record['cpu_method'] = ('sampled_time_attribution' if record['energy_method']=='sampled_time_attribution'
                                else 'process_clock_delta')
        records.append(record)
    return records


def parameter_mismatches(text, job):
    mismatches=[]
    for parameter in [*BASELINE, 'nbThread']:
        # The encoder prints its configuration first; the metric calculator
        # later prints its own nbThread (usually 0). Audit the encoder block.
        actual=re.findall(r'^\s*'+re.escape(parameter)+r'\s+(\d+)\s*$',text,re.MULTILINE)
        expected=1 if parameter=='nbThread' else job[parameter]
        if not actual or int(actual[0])!=expected:mismatches.append(parameter)
    return mismatches


def plan(mode, repetitions, seed, sweeps, pilot_sequence):
    jobs = []
    if mode == 'pilot':
        if pilot_sequence not in SEQUENCES:
            raise ValueError('Pilot sequence must be longdress or soldier')
        for enabled, param, value in [(1, 'nnNormalEstimation', 16),
                                       (0, 'nnNormalEstimation', 16),
                                       (1, 'nnNormalEstimation', 8)]:
            jobs.append(dict(BASELINE, **{param: value}, parameter=param,
                parameter_value=value, is_reference=int(value == BASELINE[param]),
                repetition=1, block_id=1, sequence=pilot_sequence,
                frame=SEQUENCES[pilot_sequence]['frame'], profile_enabled=enabled))
    else:
        rng = random.Random(seed)
        for block in range(1, repetitions + 1):
            groups = [(p, s) for p in sweeps for s in SEQUENCES]
            rng.shuffle(groups)
            for param, sequence in groups:
                values = list(sweeps[param]); rng.shuffle(values)
                for value in values:
                    jobs.append(dict(BASELINE, **{param: value}, parameter=param,
                        parameter_value=value, is_reference=int(value == BASELINE[param]),
                        repetition=block, block_id=block, sequence=sequence,
                        frame=SEQUENCES[sequence]['frame'], profile_enabled=1))
    for i, job in enumerate(jobs, 1):
        job['run_id'] = f'native_{i:04d}_{job["sequence"]}_{job["parameter"]}_{job["parameter_value"]}_b{job["block_id"]}'
    return jobs


def summarize(out):
    runs = base.read_csv(out/'results.csv')
    stages = base.read_csv(out/'stage_energy.csv')
    parents={(r['run_id'],r['stage_name']):r for r in stages if not r.get('parent_stage')}
    for r in stages:
        energy=float(r['stage_energy_j']) if r['stage_energy_j'] else None
        wall=float(r['stage_wall_ms']) if r['stage_wall_ms'] else 0
        r['stage_average_power_w']=energy/(wall/1000) if energy is not None and wall>0 else ''
        r['energy_is_estimate']=int(r['energy_method']=='sampled_time_attribution')
        parent=parents.get((r['run_id'],r.get('parent_stage','')))
        pe=float(parent['stage_energy_j']) if parent and parent['stage_energy_j'] else 0
        r['parent_energy_share_pct']=100*energy/pe if energy is not None and pe>0 else ''
    write_csv(out/'stage_energy.csv',stages)
    good = {r['run_id'] for r in runs if r['status'] == 'success'}
    grouped = defaultdict(list)
    for row in stages:
        if row['run_id'] in good and row['profile_enabled'] == '1':
            grouped[(row['parameter'], row['parameter_value'], row['sequence'],
                     row['stage_name'], row['energy_method'])].append(row)
    try:
        from scipy.stats import t
    except ImportError:
        t = None
    summaries = []
    for key, rows in grouped.items():
        result = dict(zip(['parameter','parameter_value','sequence','stage_name','energy_method'], key))
        result['n_records'] = len(rows)
        for metric in ['stage_energy_j', 'stage_wall_ms', 'stage_cpu_ms']:
            values = [float(r[metric]) for r in rows if r[metric]]
            n = len(values)
            avg = statistics.mean(values) if values else None
            margin = float(t.ppf(.975,n-1))*statistics.stdev(values)/math.sqrt(n) if n >= 2 and t else None
            result.update({f'n_{metric}':n, f'mean_{metric}':avg if avg is not None else '',
                           f'{metric}_ci_low':avg-margin if margin is not None else '',
                           f'{metric}_ci_high':avg+margin if margin is not None else ''})
        result['ci_note'] = 'Student t, unadjusted; estimated energy remains estimated' if t else 'SciPy unavailable: means only, no CI'
        summaries.append(result)
    write_csv(out/'substage_summary.csv', summaries)
    quality = defaultdict(list)
    for r in runs:
        if r['status'] == 'success' and r['profile_enabled'] == '1':
            quality[(r['parameter'], r['parameter_value'], r['sequence'])].append(r)
    means = []
    for key, group in quality.items():
        r = dict(zip(['parameter', 'parameter_value', 'sequence'], key)); r['n_runs'] = len(group)
        for metric in ['rapl_package_energy_j','process_wall_s_including_metrics',
                       'psnr_p2point','psnr_p2plane','psnr_y','psnr_u','psnr_v','total_bpp']:
            values = [float(x[metric]) for x in group if x.get(metric) not in ('', None)]
            r['mean_'+metric] = statistics.mean(values) if values else ''
        means.append(r)
    write_csv(out/'run_summary.csv', means)
    across = defaultdict(list)
    for r in means:across[(r['parameter'],r['parameter_value'])].append(r)
    sequence_means=[]
    for key, group in across.items():
        r=dict(zip(['parameter','parameter_value'],key));r['n_sequences']=len(group)
        for metric in [k for k in group[0] if k.startswith('mean_')]:
            values=[float(x[metric]) for x in group if x[metric]!='']
            r[metric]=statistics.mean(values) if values else ''
        sequence_means.append(r)
    write_csv(out/'sequence_means.csv',sequence_means)
    refs = {(r['parameter'],r['sequence'],r['block_id'],r['stage_name'],r['energy_method']):r
            for r in stages if r['run_id'] in good and r['is_reference']=='1' and r['stage_energy_j']}
    pairs = []
    for r in stages:
        if r['run_id'] not in good or r['is_reference']=='1' or not r['stage_energy_j']:
            continue
        ref = refs.get((r['parameter'],r['sequence'],r['block_id'],r['stage_name'],r['energy_method']))
        if ref and float(ref['stage_energy_j']) > 0:
            saving = float(ref['stage_energy_j'])-float(r['stage_energy_j'])
            pairs.append(dict(parameter=r['parameter'],parameter_value=r['parameter_value'],
                sequence=r['sequence'],block_id=r['block_id'],stage_name=r['stage_name'],
                energy_method=r['energy_method'],run_id=r['run_id'],reference_run_id=ref['run_id'],
                saving_j=saving,saving_pct=100*saving/float(ref['stage_energy_j'])))
    write_csv(out/'paired_savings.csv', pairs)
    paired=defaultdict(list)
    for r in pairs:
        paired[(r['parameter'],r['parameter_value'],r['sequence'],r['stage_name'],r['energy_method'])].append(r)
    intervals=[]
    for key, group in paired.items():
        r=dict(zip(['parameter','parameter_value','sequence','stage_name','energy_method'],key))
        r['valid_pairs']=len(group)
        for metric in ['saving_j','saving_pct']:
            values=[x[metric] for x in group];avg=statistics.mean(values)
            margin=float(t.ppf(.975,len(values)-1))*statistics.stdev(values)/math.sqrt(len(values)) if t and len(values)>1 else None
            r['mean_'+metric]=avg
            r[metric+'_ci_low']=avg-margin if margin is not None else ''
            r[metric+'_ci_high']=avg+margin if margin is not None else ''
        r['ci_status']='ok' if t and len(group)>1 else 'insufficient_pairs_or_no_scipy'
        intervals.append(r)
    write_csv(out/'confidence_intervals.csv',intervals)


def execute(job, args, out, sampler):
    base.CURRENT = dict(job, nbThread=1, rapl_read_mode='native_direct')
    stream = out/'bitstreams'/f'{job["run_id"]}.bin'
    reconstruction = out/'bitstreams'/f'{job["run_id"]}_%i.ply'
    command = base.build_tmc2_command(args.dataset_root, job['sequence'], job['frame'],
                base.CASE3_CONDITION_CFG, 'ctc-r3.cfg', stream, reconstruction, True)
    command[0] = str(args.tmc2_root/'bin/PccAppEncoder')
    command.extend(['--videoEncoderGeometryCodecId=HMLIB','--videoEncoderAttributeCodecId=HMLIB',
                    '--videoEncoderOccupancyCodecId=HMLIB'])
    env = dict(os.environ, ENERGYMAP_NATIVE=str(job['profile_enabled']),
               ENERGYMAP_RAPL_ROOT=str(args.rapl_root), ENERGYMAP_MIN_STAGE_MS=str(args.min_stage_ms),
               ENERGYMAP_SAMPLE_MS=str(args.sample_ms), ENERGYMAP_POWER_BOUND_W=str(args.power_bound_w))
    log_path = out/'logs'/f'{job["run_id"]}.log'
    with (out/'commands.jsonl').open('a') as f:
        f.write(json.dumps(dict(run_id=job['run_id'],cwd=str(args.tmc2_root/'build-native'),argv=command,
                   profiler_env={k:v for k,v in env.items() if k.startswith('ENERGYMAP_')}))+'\n')
    before = sampler.snapshot() if sampler else None
    start = time.monotonic()
    with log_path.open('w') as log:
        proc = subprocess.Popen(base.build_timed_command(command, args.time_binary),
                cwd=args.tmc2_root/'build-native', env=env, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True)
        try:
            code = proc.wait(timeout=args.run_timeout)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            os.killpg(proc.pid, signal.SIGTERM)
            try: proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL); proc.wait()
            raise
    wall = time.monotonic()-start
    after = sampler.snapshot() if sampler else None
    if sampler and sampler.error:
        raise RuntimeError(sampler.error)
    text = log_path.read_text(errors='replace')
    mismatches = parameter_mismatches(text,job)
    native = parse_native(text)
    meta = {k:job[k] for k in META}; meta['run_id'] = job['run_id']
    checks = []
    for parent in sorted(PARENTS):
        records = [r for r in native if r['stage_name']==parent]
        children = [r for r in native if r['parent_stage']==parent]
        checks.append(dict(run_id=job['run_id'],parent_stage=parent,
            parent_records=len(records),child_records=len(children),
            parent_energy_j=records[0]['raw_stage_energy_j'] if len(records)==1 else '',
            child_raw_energy_sum_j=sum(float(c['raw_stage_energy_j']) for c in children if c['raw_stage_energy_j']),
            child_wall_sum_ms=sum(float(c['stage_wall_ms']) for c in children),
            parent_wall_ms=records[0]['stage_wall_ms'] if len(records)==1 else '',
            note='HM energy closure follows from allocation; it does not validate attribution'))
    structurally_valid = not job['profile_enabled'] or all(c['parent_records']==1 and c['child_records']==5 for c in checks)
    energy_valid = (not sampler or not job['profile_enabled'] or all(
        next(r for r in native if r['stage_name']==p)['measurement_status']=='ok' for p in PARENTS
    )) if structurally_valid else False
    points = base.get_point_count(base.get_input_ply(args.dataset_root,job['sequence'],job['frame']))
    sizes = base.extract_component_sizes(text)
    cpu = base.extract_cpu_times(text)
    row = {k:'' for k in base.RESULT_FIELDS}
    row.update(meta, timestamp_utc=datetime.now(timezone.utc).isoformat(),case='case3_lossy',
        rate_point='r3_reference_with_parameter_override',geometry_qp=job['geometryQP'],
        attribute_qp=job['attributeQP'],occupancy_precision=4,return_code=code,
        status='success' if code==0 and structurally_valid and energy_valid and not mismatches and stream.exists() else 'failed',
        process_wall_s_including_metrics=wall,rapl_package_energy_j=base.calculate_rapl_energy(before,after) if sampler else '',
        input_points=points,bitstream_bytes=stream.stat().st_size if stream.exists() else '',
        log_file=str(log_path),bitstream_file=str(stream),nbThread=1,rapl_read_mode='native_direct' if sampler else 'unavailable_timing_only',
        cpu_user_s=cpu['cpu_user_s'],cpu_system_s=cpu['cpu_system_s'],cpu_total_s=cpu['cpu_total_s'])
    row.update(base.extract_metrics(text))
    for name in ['occupancy','geometry','attribute']:
        row[name+'_bytes_from_log']=sizes[name+'_bytes']
        row[name+'_bpp']=base.calculate_bpp(sizes[name+'_bytes'],points)
    row['total_bpp']=base.calculate_bpp(row['bitstream_bytes'] if stream.exists() else None,points)
    row['bitstream_sha256']=hashlib.sha256(stream.read_bytes()).hexdigest() if stream.exists() else ''
    row['energy_available']=int(sampler is not None)
    row['parameter_validation']='ok' if not mismatches else ','.join(mismatches)
    whole = dict(zip(NATIVE_FIELDS, ['whole_process_including_metrics','',wall*1000,
        cpu['cpu_total_s']*1000 if cpu['cpu_total_s'] is not None else '',
        row['rapl_package_energy_j'],row['rapl_package_energy_j'],'direct_rapl_external',
        'ok' if sampler else 'rapl_unavailable',1,0]))
    whole['cpu_method']='GNU_time_process_cpu'
    native.append(whole)
    return row, [dict(meta, **r) for r in native], checks


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tmc2-root',type=Path,default=ROOT/'mpeg-pcc-tmc2-clean_copy')
    p.add_argument('--dataset-root',type=Path,default=ROOT.parent/'datasets')
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--mode',choices=['pilot','full'],default='pilot')
    p.add_argument('--repetitions',type=int,default=3)
    p.add_argument('--pilot-sequence',choices=list(SEQUENCES),default='longdress')
    p.add_argument('--seed',type=int,default=20261120)
    p.add_argument('--cooldown',type=float,default=120)
    p.add_argument('--sample-ms',type=float,default=5)
    p.add_argument('--min-stage-ms',type=float,default=10)
    p.add_argument('--power-bound-w',type=float,default=120)
    p.add_argument('--run-timeout',type=float,default=1800)
    p.add_argument('--rapl-root',type=Path,default=Path('/sys/class/powercap'))
    p.add_argument('--time-binary',type=Path,default=Path('/usr/bin/time'))
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--analyze-only',action='store_true')
    p.add_argument('--allow-no-rapl',action='store_true',help='Pilot-only diagnostic: record timing/quality with energy explicitly unavailable')
    for flag, name in [('iterations','iterationCountRefineSegmentation'),('neighbors','nnNormalEstimation'),
                       ('geometry-qps','geometryQP'),('attribute-qps','attributeQP')]:
        p.add_argument('--'+flag, dest=name, help='Override comma-separated values; must include the reference')
    a=p.parse_args()
    for name in ['tmc2_root','dataset_root','output_dir','rapl_root','time_binary']:
        setattr(a,name,getattr(a,name).resolve())
    if a.analyze_only:
        summarize(a.output_dir);return 0
    if a.repetitions<1 or any(not math.isfinite(v) or v<=0 for v in [a.sample_ms,a.min_stage_ms,a.power_bound_w,a.run_timeout]) or not math.isfinite(a.cooldown) or a.cooldown<0:
        p.error('Invalid repetition count, interval, bound, timeout or cooldown')
    if a.mode=='full' and a.allow_no_rapl:
        p.error('Full energy experiments require readable RAPL counters')
    sweeps = {}
    for name, defaults in SWEEPS.items():
        try: values=sorted(set(map(int,getattr(a,name).split(',')))) if getattr(a,name) else defaults
        except ValueError: p.error(f'Invalid integer list: {name}')
        if BASELINE[name] not in values or any(v<0 if name.endswith('QP') else v<1 for v in values) or (name.endswith('QP') and max(values)>51):
            p.error(f'{name}: require valid values including reference {BASELINE[name]}')
        sweeps[name]=values
    jobs=plan(a.mode,a.repetitions,a.seed,sweeps,a.pilot_sequence)
    out=a.output_dir
    if out.exists() and any(out.iterdir()): p.error('Use a new/empty output directory')
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'plan.csv',jobs)
    print(f'{a.mode}: {len(jobs)} encodings; full experiment repetitions = {a.repetitions}',flush=True)
    manifest=dict(args={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
        baseline=BASELINE,sweeps=sweeps,sequences=SEQUENCES,planned_encodings=len(jobs),
        native_parent_method='direct_rapl',patch_child_method='direct_rapl_screened_per_interval',
        hm_child_method='sampled_time_attribution_ESTIMATED',threads=1,
        note='Parent/child energy must not be added together. HM closure is by construction. One pilot baseline is unprofiled for overhead/bitstream checks.')
    if a.dry_run:
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2));return 0
    encoder=a.tmc2_root/'bin/PccAppEncoder'
    if not encoder.is_file() or not (a.tmc2_root/'build-native').is_dir():
        p.error('Build the clean_copy encoder in build-native first')
    if b'ENERGYMAP_NATIVE|' not in encoder.read_bytes(): p.error('Binary lacks native profiling; rebuild it')
    for j in jobs:
        path=base.get_input_ply(a.dataset_root,j['sequence'],j['frame'])
        if not base.get_point_count(path): p.error(f'Missing/unreadable input: {path}')
    sampler=None
    try:
        sampler=base.PackageSampler(a.rapl_root,'direct',a.power_bound_w)
        before=sampler.snapshot();time.sleep(.05);after=sampler.snapshot()
        if sampler.error or not before or not after or base.calculate_rapl_energy(before,after)<=0:
            raise RuntimeError('Counter did not advance or failed')
        costs=[]
        for _ in range(100):
            start=time.perf_counter();sampler.snapshot();costs.append((time.perf_counter()-start)*1000)
        if sampler.error:raise RuntimeError(sampler.error)
        manifest['rapl_read_p95_ms']=sorted(costs)[94]
        a.min_stage_ms=max(a.min_stage_ms,20*manifest['rapl_read_p95_ms'])
        manifest['effective_min_stage_ms']=a.min_stage_ms
    except (OSError,RuntimeError) as exc:
        if sampler: sampler.close();sampler=None
        manifest['rapl_unavailable_reason']=str(exc)
        if not a.allow_no_rapl:
            manifest['preflight_error']=str(exc)
            (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
            raise RuntimeError(f'RAPL preflight failed before any encoding: {exc}') from exc
        print(f'TIMING-ONLY diagnostic: RAPL unavailable: {exc}',flush=True)
    manifest['energy_available']=sampler is not None
    manifest['encoder_sha256']=hashlib.sha256(encoder.read_bytes()).hexdigest()
    source_paths=[*a.tmc2_root.glob('instrumentation/*'),
        a.tmc2_root/'source/lib/PccLibEncoder/source/PCCEncoder.cpp',
        a.tmc2_root/'source/lib/PccLibEncoder/source/PCCPatchSegmenter.cpp',
        *a.tmc2_root.glob('dependencies/HM-*/source/Lib/TLibEncoder/TEnc*.cpp'),
        *a.tmc2_root.glob('dependencies/HM-*/source/Lib/TLibCommon/TComTrQuant.cpp'),
        *a.tmc2_root.glob('dependencies/HM-*/source/Lib/TLibCommon/TComLoopFilter.cpp')]
    manifest['source_sha256']={str(f.relative_to(a.tmc2_root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in source_paths if f.is_file()}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    import shutil
    shutil.copytree(a.tmc2_root/'cfg',out/'config_snapshot')
    for folder in ['logs','bitstreams']: (out/folder).mkdir()
    results=[];stages=[];checks=[]
    try:
        for i,job in enumerate(jobs):
            print(f'[{i+1}/{len(jobs)}] {job["run_id"]}; native={job["profile_enabled"]}',flush=True)
            row, records, validation=execute(job,a,out,sampler)
            results.append(row);stages.extend(records);checks.extend(validation)
            write_csv(out/'results.csv',results);write_csv(out/'stage_energy.csv',stages)
            write_csv(out/'parent_child_checks.csv',checks);summarize(out)
            print(f'  {row["status"]}; wall={row["process_wall_s_including_metrics"]:.2f}s; energy={row["rapl_package_energy_j"]}',flush=True)
            if row['status']!='success': raise RuntimeError(f'Encoding/profiling failed: inspect {row["log_file"]}')
            if i+1<len(jobs):time.sleep(a.cooldown)
    finally:
        if sampler:sampler.close()
    if a.mode=='pilot':
        same=results[0]['bitstream_sha256']==results[1]['bitstream_sha256']
        report=dict(baseline_bitstream_identical=same,
            profile_on_wall_s=results[0]['process_wall_s_including_metrics'],
            profile_off_wall_s=results[1]['process_wall_s_including_metrics'],
            observed_wall_change_pct=100*(results[0]['process_wall_s_including_metrics']/results[1]['process_wall_s_including_metrics']-1),
            note='One pair only: not a precise overhead estimate. Timing-only runs do not validate energy.')
        (out/'pilot_checks.json').write_text(json.dumps(report,indent=2))
        if not same:raise RuntimeError('Profiling changed baseline bitstream: do not start full sweep')
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (RuntimeError,OSError,subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);raise SystemExit(1)
