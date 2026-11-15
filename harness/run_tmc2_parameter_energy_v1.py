#!/usr/bin/env python3
"""One-factor TMC2 energy sweep. Python 3.9+, Linux, GNU time; no third-party packages.
Derived from the supplied stage-energy runner. No encoder source modifications.
Stage energy is package-level, marker-delayed, and approximate.
C++ std::clock stage CPU time may exclude external codec processes.
"""
import argparse
import csv
import random
import re
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAPL_ROOT = Path('/sys/class/powercap')
DEFAULT_TIME_BINARY = Path('/usr/bin/time')
TIME_MARKER = '__TMC2_RESOURCE_USAGE__'
TIME_PATTERN = re.compile(re.escape(TIME_MARKER) + '([0-9.]+);([0-9.]+)')
STAGE_PREFIX = 'ENERGYMAP_STAGE|'
MIN_RELIABLE_STAGE_MS = 250.0
MAX_PLAUSIBLE_WATTS = 120.0
PLANCHER_MESURE_J = 0.904
MAX_PART_PLANCHER = 0.5
SEQUENCES = {'longdress': {'frame': 1300, 'cfg': 'longdress_vox10', 'paper_time_s': 177.87, 'frame_format': '{}'}, 'loot': {'frame': 1200, 'cfg': 'loot_vox10', 'paper_time_s': 159.74, 'frame_format': '{}'}, 'redandblack': {'frame': 1550, 'cfg': 'redandblack_vox10', 'paper_time_s': 161.09, 'frame_format': '{}'}, 'soldier': {'frame': 690, 'cfg': 'soldier_vox10', 'paper_time_s': 219.87, 'frame_format': '{:04d}'}}
COMMON_CFG = 'ctc-common.cfg'
CASE1_CONDITION_CFG = 'ctc-all-intra-lossless-geometry-attribute.cfg'
CASE1_RATE_CFG = 'ctc-r5-lossless.cfg'
CASE3_CONDITION_CFG = 'ctc-all-intra.cfg'
CASE3_RATES = ['ctc-r1', 'ctc-r2', 'ctc-r3', 'ctc-r4', 'ctc-r5']
CASE3_QP = {'ctc-r1': {'geometry_qp': 32, 'attribute_qp': 42, 'occupancy_precision': 4}, 'ctc-r2': {'geometry_qp': 28, 'attribute_qp': 37, 'occupancy_precision': 4}, 'ctc-r3': {'geometry_qp': 24, 'attribute_qp': 32, 'occupancy_precision': 4}, 'ctc-r4': {'geometry_qp': 20, 'attribute_qp': 27, 'occupancy_precision': 4}, 'ctc-r5': {'geometry_qp': 16, 'attribute_qp': 22, 'occupancy_precision': 2}}
PLY_POINTS_RE = re.compile(b'element\\s+vertex\\s+(\\d+)', re.IGNORECASE)
PSNR_PATTERNS = {'psnr_p2point': re.compile('PSNR\\s*\\(p2point\\)\\s*:\\s*([-+0-9.eE]+|inf)', re.IGNORECASE), 'psnr_p2plane': re.compile('PSNR\\s*\\(p2plane\\)\\s*:\\s*([-+0-9.eE]+|inf)', re.IGNORECASE), 'psnr_y': re.compile('c\\s*\\[\\s*0\\s*\\]\\s*,\\s*PSNR\\S*\\s*:\\s*([-+0-9.eE]+|inf)', re.IGNORECASE), 'psnr_u': re.compile('c\\s*\\[\\s*1\\s*\\]\\s*,\\s*PSNR\\S*\\s*:\\s*([-+0-9.eE]+|inf)', re.IGNORECASE), 'psnr_v': re.compile('c\\s*\\[\\s*2\\s*\\]\\s*,\\s*PSNR\\S*\\s*:\\s*([-+0-9.eE]+|inf)', re.IGNORECASE)}
COMPONENT_PATTERNS = {'occupancy_bytes': re.compile('V3CUnitSize\\s*\\[\\s*V3C_OVD\\s*\\]\\s*[:=]\\s*(\\d+)', re.IGNORECASE), 'geometry_bytes': re.compile('V3CUnitSize\\s*\\[\\s*V3C_GVD\\s*\\]\\s*[:=]\\s*(\\d+)', re.IGNORECASE), 'attribute_bytes': re.compile('V3CUnitSize\\s*\\[\\s*V3C_AVD\\s*\\]\\s*[:=]\\s*(\\d+)', re.IGNORECASE)}
RESULT_FIELDS = ['run_id', 'timestamp_utc', 'case', 'sequence', 'frame', 'rate_point', 'geometry_qp', 'attribute_qp', 'occupancy_precision', 'return_code', 'status', 'process_wall_s_including_metrics', 'cpu_user_s', 'cpu_system_s', 'cpu_total_s', 'rapl_package_energy_j', 'input_points', 'bitstream_bytes', 'occupancy_bytes_from_log', 'geometry_bytes_from_log', 'attribute_bytes_from_log', 'occupancy_bpp', 'geometry_bpp', 'attribute_bpp', 'total_bpp', 'psnr_p2point', 'psnr_p2plane', 'psnr_y', 'psnr_u', 'psnr_v', 'log_file', 'bitstream_file']
STAGE_FIELDS = ['run_id', 'timestamp_utc', 'case', 'sequence', 'frame', 'rate_point', 'stage_name', 'stage_wall_ms', 'stage_cpu_ms', 'energy_before_uj', 'energy_after_uj', 'sample_interval_s', 'overhead_share', 'stage_energy_j', 'measurement_status']

def format_value(value, digits=6):
    if value is None:
        return ''
    if value == float('inf'):
        return 'inf'
    if value == float('-inf'):
        return '-inf'
    if isinstance(value, float):
        return round(value, digits)
    return value

def append_csv(csv_path, row, fields):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    exists = csv_path.exists()
    with open(csv_path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        if not exists:
            writer.writeheader()
        writer.writerow(row)

def get_frame_filename(sequence, frame):
    info = SEQUENCES[sequence]
    formatted_frame = info['frame_format'].format(frame)
    return f"{info['cfg']}_{formatted_frame}.ply"

def get_input_ply(dataset_root, sequence, frame):
    filename = get_frame_filename(sequence, frame)
    return Path(dataset_root) / sequence / sequence / 'Ply' / filename

def get_point_count(ply_path):
    try:
        with open(ply_path, 'rb') as f:
            header = f.read(65536)
        match = PLY_POINTS_RE.search(header)
        if match:
            return int(match.group(1))
    except OSError:
        pass
    return None

def parse_metric(pattern, log_text):
    matches = pattern.findall(log_text)
    if not matches:
        return None
    value = matches[-1]
    if value.lower() == 'inf':
        return float('inf')
    try:
        return float(value)
    except ValueError:
        return None

def extract_metrics(log_text):
    return {name: parse_metric(pattern, log_text) for name, pattern in PSNR_PATTERNS.items()}

def extract_component_sizes(log_text):
    results = {}
    for name, pattern in COMPONENT_PATTERNS.items():
        matches = pattern.findall(log_text)
        results[name] = int(matches[-1]) if matches else None
    return results

def calculate_bpp(byte_size, point_count):
    if byte_size is None:
        return None
    if point_count is None or point_count <= 0:
        return None
    return byte_size * 8 / point_count

def discover_rapl_packages(rapl_root):
    rapl_root = Path(rapl_root)
    packages = {}
    if not rapl_root.exists():
        return packages
    for domain_path in rapl_root.glob('intel-rapl:*'):
        if domain_path.name.count(':') != 1:
            continue
        energy_path = domain_path / 'energy_uj'
        max_energy_path = domain_path / 'max_energy_range_uj'
        name_path = domain_path / 'name'
        if not energy_path.is_file():
            continue
        if not max_energy_path.is_file():
            continue
        try:
            domain_name = name_path.read_text().strip() if name_path.exists() else domain_path.name
            packages[domain_name] = {'energy_path': energy_path, 'max_energy_path': max_energy_path}
        except OSError:
            continue
    return packages

def read_rapl_energy(rapl_root):
    packages = discover_rapl_packages(rapl_root)
    readings = {}
    for domain, paths in packages.items():
        try:
            result = subprocess.run(['sudo', '-n', 'cat', str(paths['energy_path'])], capture_output=True, text=True, check=True)
            energy_uj = int(result.stdout.strip())
            max_energy_uj = int(paths['max_energy_path'].read_text().strip())
            if max_energy_uj <= 0:
                continue
            readings[domain] = {'energy_uj': energy_uj, 'max_energy_uj': max_energy_uj}
        except (OSError, ValueError, subprocess.CalledProcessError):
            continue
    return readings

def calculate_rapl_energy(before, after):
    if not before or not after:
        return None
    if set(before) != set(after):
        return None
    total_energy_uj = 0
    for domain in before:
        start = before[domain]['energy_uj']
        end = after[domain]['energy_uj']
        maximum = before[domain]['max_energy_uj']
        maximum_after = after[domain]['max_energy_uj']
        if maximum != maximum_after:
            return None
        if end >= start:
            difference = end - start
        else:
            difference = maximum - start + end
        total_energy_uj += difference
    return total_energy_uj / 1000000.0

def get_package_energy_value(readings):
    if not readings:
        return None
    return sum((item['energy_uj'] for item in readings.values()))

def build_timed_command(command, time_binary):
    time_format = TIME_MARKER + '%U;%S'
    return [str(time_binary), '-f', time_format, '--', *command]

def extract_cpu_times(log_text):
    matches = TIME_PATTERN.findall(log_text)
    if not matches:
        return {'cpu_user_s': None, 'cpu_system_s': None, 'cpu_total_s': None}
    user, system = matches[-1]
    user = float(user)
    system = float(system)
    return {'cpu_user_s': user, 'cpu_system_s': system, 'cpu_total_s': user + system}

def clean_timing_marker(log_text):
    return TIME_PATTERN.sub('', log_text).strip()

def parse_stage_marker(line):
    line = line.strip()
    if not line.startswith(STAGE_PREFIX):
        return None
    parts = line.split('|')
    if len(parts) < 3:
        return None
    stage_name = parts[1]
    event = parts[2]
    if event == 'START' and len(parts) == 3:
        return ('START', stage_name, None, None)
    if event == 'END' and len(parts) >= 5:
        try:
            wall_ms = float(parts[3])
            cpu_ms = float(parts[4])
            return ('END', stage_name, wall_ms, cpu_ms)
        except ValueError:
            return None
    return None

def qualify_stage_energy(wall_ms, energy_j, status, sample_interval_s=None):
    if energy_j is None or status != 'ok':
        return (energy_j, status)
    if wall_ms is None:
        return (None, 'missing_wall_time')
    if energy_j < 0:
        return (None, 'negative_energy')
    if energy_j == 0:
        return (None, 'zero_delta_unreliable')
    if sample_interval_s is not None and sample_interval_s > 0:
        duree_ms = sample_interval_s * 1000.0
    else:
        duree_ms = wall_ms
    if duree_ms < MIN_RELIABLE_STAGE_MS:
        return (None, 'short_interval_unreliable')
    if sample_interval_s is not None and energy_j > 0 and (PLANCHER_MESURE_J / energy_j > MAX_PART_PLANCHER):
        return (None, 'overhead_dominated')
    seconds = duree_ms / 1000.0
    if seconds > 0:
        watts = energy_j / seconds
        if watts > MAX_PLAUSIBLE_WATTS:
            return (None, 'implausible_power')
    return (energy_j, status)

def make_stage_row(job, stage_name, wall_ms, cpu_ms, energy_before, energy_after, energy_j, status, sample_interval_s=None):
    energy_j, status = qualify_stage_energy(wall_ms, energy_j, status, sample_interval_s)
    return {'run_id': job['run_id'], 'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'case': job['case'], 'sequence': job['sequence'], 'frame': job['frame'], 'rate_point': job['rate_point'], 'stage_name': stage_name, 'stage_wall_ms': format_value(wall_ms, 3), 'stage_cpu_ms': format_value(cpu_ms, 3), 'energy_before_uj': energy_before if energy_before is not None else '', 'sample_interval_s': format_value(sample_interval_s, 4), 'overhead_share': format_value(min(1.0, PLANCHER_MESURE_J / energy_j), 3) if energy_j not in (None, 0) and energy_j > 0 else '', 'energy_after_uj': energy_after if energy_after is not None else '', 'stage_energy_j': format_value(energy_j, 6), 'measurement_status': status}

def build_tmc2_command(dataset_root, sequence, frame, condition_cfg, rate_cfg, bitstream_path, reconstruction_pattern, compute_metrics):
    info = SEQUENCES[sequence]
    dataset_root = str(Path(dataset_root).resolve()).replace('\\\\', '/')
    frame_format = info['frame_format']
    frame_pattern = frame_format.replace('{}', '%i').replace('{:04d}', '%04i')
    input_pattern = f"{dataset_root}/{sequence}/{sequence}/Ply/{info['cfg']}_{frame_pattern}.ply"
    command = ['../bin/PccAppEncoder', '--configurationFolder=../cfg/', f'--config=../cfg/common/{COMMON_CFG}', f'--config=../cfg/condition/{condition_cfg}', f"--config=../cfg/sequence/{info['cfg']}.cfg", f'--config=../cfg/rate/{rate_cfg}', f'--uncompressedDataPath={input_pattern}', f'--startFrameNumber={frame}', '--frameCount=1', '--compressedStreamPath=' + str(bitstream_path.resolve()).replace('\\\\', '/')]
    if compute_metrics:
        command.extend(['--reconstructedDataPath=' + str(reconstruction_pattern.resolve()).replace('\\\\', '/'), '--computeMetrics=1'])
    return command

def run_one(build_dir, dataset_root, sequence, case_name, rate_point, frame, run_id, output_dir, log_dir, compute_metrics, rapl_root, time_binary, stage_csv_path):
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    if case_name == 'case1_lossless':
        condition_cfg = CASE1_CONDITION_CFG
        rate_cfg = CASE1_RATE_CFG
    else:
        condition_cfg = CASE3_CONDITION_CFG
        rate_cfg = f'{rate_point}.cfg'
    bitstream_path = output_dir / f'{run_id}_{sequence}_{case_name}_{rate_point}.bin'
    reconstruction_pattern = output_dir / f'{run_id}_{sequence}_{case_name}_{rate_point}_%i.ply'
    log_path = log_dir / f'{run_id}_{sequence}_{case_name}_{rate_point}.log'
    command = build_tmc2_command(dataset_root=dataset_root, sequence=sequence, frame=frame, condition_cfg=condition_cfg, rate_cfg=rate_cfg, bitstream_path=bitstream_path, reconstruction_pattern=reconstruction_pattern, compute_metrics=compute_metrics)
    timed_command = build_timed_command(command, time_binary)
    print('  Launching PccAppEncoder...')
    whole_energy_before = read_rapl_energy(rapl_root)
    start_time = time.perf_counter()
    raw_log_lines = []
    active_stages = defaultdict(list)
    stage_count = 0
    return_code = -1
    try:
        process = subprocess.Popen(timed_command, cwd=build_dir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, start_new_session=True)
        for line in process.stdout:
            raw_log_lines.append(line)
            marker = parse_stage_marker(line)
            if marker is None:
                continue
            event, stage_name, wall_ms, cpu_ms = marker
            if event == 'START':
                print(f'    [START] {stage_name}')
                sample_before = time.monotonic()
                energy_before = read_rapl_energy(rapl_root)
                active_stages[stage_name].append({'energy_readings': energy_before, 'sample_before': sample_before, 'energy_before_uj': get_package_energy_value(energy_before)})
            elif event == 'END':
                print(f'    [END]   {stage_name}')
                if not active_stages[stage_name]:
                    stage_row = make_stage_row(job={'run_id': run_id, 'case': case_name, 'sequence': sequence, 'frame': frame, 'rate_point': rate_point}, stage_name=stage_name, wall_ms=wall_ms, cpu_ms=cpu_ms, energy_before=None, energy_after=None, energy_j=None, status='missing_start_marker')
                else:
                    start_record = active_stages[stage_name].pop()
                    energy_after = read_rapl_energy(rapl_root)
                    sample_interval_s = time.monotonic() - start_record['sample_before']
                    energy_before = start_record['energy_readings']
                    energy_j = calculate_rapl_energy(energy_before, energy_after)
                    energy_after_uj = get_package_energy_value(energy_after)
                    if not energy_before or not energy_after:
                        measurement_status = 'rapl_read_failed'
                    elif energy_j is None:
                        measurement_status = 'rapl_delta_unavailable'
                    else:
                        measurement_status = 'ok'
                    stage_row = make_stage_row(job={'run_id': run_id, 'case': case_name, 'sequence': sequence, 'frame': frame, 'rate_point': rate_point}, stage_name=stage_name, wall_ms=wall_ms, cpu_ms=cpu_ms, energy_before=start_record['energy_before_uj'], energy_after=energy_after_uj, energy_j=energy_j, status=measurement_status, sample_interval_s=sample_interval_s)
                append_csv(stage_csv_path, stage_row, STAGE_FIELDS)
                stage_count += 1
                print('      Wall:', format_value(wall_ms, 3), 'ms | CPU:', format_value(cpu_ms, 3), 'ms | Energy:', stage_row['stage_energy_j'], 'J |', stage_row['measurement_status'])
        return_code = process.wait()
    except KeyboardInterrupt:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
        raise
    except OSError as exc:
        raw_log_lines.append(str(exc) + '\n')
        return_code = -1
    elapsed = time.perf_counter() - start_time
    whole_energy_after = read_rapl_energy(rapl_root)
    whole_energy_j = calculate_rapl_energy(whole_energy_before, whole_energy_after)
    raw_log_text = ''.join(raw_log_lines)
    for stage_name, records in active_stages.items():
        for record in records:
            stage_row = make_stage_row(job={'run_id': run_id, 'case': case_name, 'sequence': sequence, 'frame': frame, 'rate_point': rate_point}, stage_name=stage_name, wall_ms=None, cpu_ms=None, energy_before=record['energy_before_uj'], energy_after=None, energy_j=None, status='missing_end_marker')
            append_csv(stage_csv_path, stage_row, STAGE_FIELDS)
            stage_count += 1
    cpu_times = extract_cpu_times(raw_log_text)
    log_text = clean_timing_marker(raw_log_text)
    log_path.write_text(log_text, encoding='utf-8', errors='replace')
    ply_path = get_input_ply(dataset_root, sequence, frame)
    point_count = get_point_count(ply_path)
    bitstream_bytes = bitstream_path.stat().st_size if bitstream_path.exists() else None
    component_sizes = extract_component_sizes(log_text)
    metrics = extract_metrics(log_text)
    occupancy_bpp = calculate_bpp(component_sizes['occupancy_bytes'], point_count)
    geometry_bpp = calculate_bpp(component_sizes['geometry_bytes'], point_count)
    attribute_bpp = calculate_bpp(component_sizes['attribute_bytes'], point_count)
    total_bpp = calculate_bpp(bitstream_bytes, point_count)
    row = {'run_id': run_id, 'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'case': case_name, 'sequence': sequence, 'frame': frame, 'rate_point': rate_point, 'geometry_qp': '', 'attribute_qp': '', 'occupancy_precision': '', 'return_code': return_code, 'status': 'success' if return_code == 0 else 'failed', 'process_wall_s_including_metrics': format_value(elapsed, 3), 'cpu_user_s': format_value(cpu_times['cpu_user_s'], 3), 'cpu_system_s': format_value(cpu_times['cpu_system_s'], 3), 'cpu_total_s': format_value(cpu_times['cpu_total_s'], 3), 'rapl_package_energy_j': format_value(whole_energy_j, 6), 'input_points': point_count if point_count is not None else '', 'bitstream_bytes': bitstream_bytes if bitstream_bytes is not None else '', 'occupancy_bytes_from_log': component_sizes['occupancy_bytes'] if component_sizes['occupancy_bytes'] is not None else '', 'geometry_bytes_from_log': component_sizes['geometry_bytes'] if component_sizes['geometry_bytes'] is not None else '', 'attribute_bytes_from_log': component_sizes['attribute_bytes'] if component_sizes['attribute_bytes'] is not None else '', 'occupancy_bpp': format_value(occupancy_bpp), 'geometry_bpp': format_value(geometry_bpp), 'attribute_bpp': format_value(attribute_bpp), 'total_bpp': format_value(total_bpp), 'psnr_p2point': format_value(metrics['psnr_p2point'], 4), 'psnr_p2plane': format_value(metrics['psnr_p2plane'], 4), 'psnr_y': format_value(metrics['psnr_y'], 4), 'psnr_u': format_value(metrics['psnr_u'], 4), 'psnr_v': format_value(metrics['psnr_v'], 4), 'log_file': str(log_path), 'bitstream_file': str(bitstream_path)}
    if case_name == 'case3_lossy':
        qp = CASE3_QP[rate_point]
        row['geometry_qp'] = qp['geometry_qp']
        row['attribute_qp'] = qp['attribute_qp']
        row['occupancy_precision'] = qp['occupancy_precision']
    if stage_count == 0:
        print('  WARNING: no ENERGYMAP_STAGE markers were detected. Check that the instrumented encoder binary is being used.')
    return row

# ---------------- Parameter sweep (one factor at a time) ----------------
import hashlib
import json
import math
import os
import shlex
import shutil
import signal
import threading

BASELINE = {
    'iterationCountRefineSegmentation': 10,
    'nnNormalEstimation': 16,
    'geometryQP': 24,
    'attributeQP': 32,
}
SWEEPS = {
    'iterationCountRefineSegmentation': [5, 10, 20],
    'nnNormalEstimation': [8, 16, 32],
    'geometryQP': [16, 24, 32],
    'attributeQP': [22, 32, 42],
}
META_FIELDS = ['parameter', 'parameter_value', 'is_reference', 'repetition',
               *BASELINE, 'nbThread', 'rapl_read_mode']
CURRENT = {}
SAMPLER = None
_ORIGINAL_COMMAND = build_tmc2_command
_ORIGINAL_APPEND = append_csv
_ORIGINAL_STAGE = make_stage_row


def build_tmc2_command(*args, **kwargs):
    command = _ORIGINAL_COMMAND(*args, **kwargs)
    # All overrides follow ALL config files, including per-sequence and rate files.
    settings = {k: CURRENT[k] for k in BASELINE}
    settings.update(occupancyPrecision=4, nbThread=CURRENT.get('nbThread', 1),
                    deltaQPD0=0, deltaQPD1=0, deltaQPT0=0, deltaQPT1=0)
    command.extend(f'--{k}={v}' for k, v in settings.items())
    if '--computeMetrics=1' not in command:
        command.append('--computeMetrics=0')
    return command


def append_csv(path, row, fields):
    row = dict(row)
    row.update({k: CURRENT.get(k, '') for k in META_FIELDS})
    if 'geometry_qp' in row:
        row.update(geometry_qp=CURRENT['geometryQP'],
                   attribute_qp=CURRENT['attributeQP'], occupancy_precision=4)
    fields = list(dict.fromkeys([*fields, *META_FIELDS]))
    if 'stage_name' in row:
        fields += ['raw_stage_energy_j', 'stage_average_power_w']
    _ORIGINAL_APPEND(path, row, fields)


def make_stage_row(*args, **kwargs):
    row = _ORIGINAL_STAGE(*args, **kwargs)
    row['raw_stage_energy_j'] = format_value(kwargs.get('energy_j'))
    energy, interval = row['stage_energy_j'], row['sample_interval_s']
    row['stage_average_power_w'] = (
        float(energy) / float(interval) if energy != '' and interval else '')
    return row


class PackageSampler:
    """Unwrap counters periodically, including during long external codec calls.

    Marker snapshots also sample synchronously. A conservative power bound detects
    gaps in which a full wrap could have been missed. Failed samples invalidate
    energy for the current and subsequent runs; time/quality data remain available.
    """
    def __init__(self, root, mode, power_bound):
        self.packages = discover_rapl_packages(root)
        if not self.packages:
            raise RuntimeError(f'No package RAPL counters found under {root}')
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.error = None
        self.mode = mode
        self.bound = power_bound
        self.state = {}
        for domain, paths in self.packages.items():
            maximum = int(paths['max_energy_path'].read_text())
            if maximum <= 0:
                raise RuntimeError('Invalid RAPL counter range')
            self.state[domain] = {'maximum': maximum, 'last': None,
                                  'total': 0, 'time': None}
        if mode == 'auto':
            try:
                for paths in self.packages.values():
                    int(paths['energy_path'].read_text())
                self.mode = 'direct'
            except OSError:
                self.mode = 'sudo'
        self.interval = min(1.0, min(s['maximum'] / 1e6 / power_bound / 4
                                    for s in self.state.values()))
        if self.interval < 0.1:
            raise RuntimeError('Counter range too small for this polling scheme')
        self.snapshot()
        if self.error:
            raise RuntimeError(self.error)
        self.thread = threading.Thread(target=self._poll, daemon=True)
        self.thread.start()

    def _raw(self, path):
        if self.mode == 'direct':
            return int(path.read_text())
        result = subprocess.run(['sudo', '-n', 'cat', str(path)],
                                capture_output=True, text=True, check=True, timeout=5)
        return int(result.stdout.strip())

    def snapshot(self):
        with self.lock:
            if self.error:
                return {}
            try:
                for domain, paths in self.packages.items():
                    raw = self._raw(paths['energy_path'])
                    now = time.monotonic()
                    state = self.state[domain]
                    if not 0 <= raw < state['maximum']:
                        raise RuntimeError('RAPL value outside counter range')
                    if state['last'] is not None:
                        gap = now - state['time']
                        if gap * self.bound * 1e6 >= state['maximum']:
                            raise RuntimeError('RAPL sampling gap risks missed counter wraps')
                        state['total'] += (raw - state['last']) % state['maximum']
                    state.update(last=raw, time=now)
                # Virtual unwrapped counters; original delta helper remains usable.
                return {k: {'energy_uj': s['total'], 'max_energy_uj': 10**30}
                        for k, s in self.state.items()}
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                self.error = str(exc)
                print(f'RAPL measurement invalidated: {exc}', file=sys.stderr)
                return {}

    def _poll(self):
        while not self.stop_event.wait(self.interval):
            self.snapshot()

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=6)


def read_rapl_energy(root):
    return SAMPLER.snapshot() if SAMPLER else {}


def build_sweep_jobs(seed, repetitions=1):
    jobs = []
    for parameter, values in SWEEPS.items():
        for value in values:
            settings = dict(BASELINE, **{parameter: value})
            for sequence, info in SEQUENCES.items():
                for rep in range(1, max(1, repetitions) + 1):
                    jobs.append(dict(settings, parameter=parameter, parameter_value=value,
                                     is_reference=int(value == BASELINE[parameter]),
                                     repetition=rep, sequence=sequence, frame=info['frame'],
                                     case='case3_lossy', rate_point='ctc-r3'))
    random.Random(seed).shuffle(jobs)
    for i, job in enumerate(jobs, 1):
        job['run_id'] = (f'sweep_{i:03d}_{job["parameter"]}_'
                         f'{job["parameter_value"]}_r{job["repetition"]}')
    return jobs


def write_comparisons(out):
    """Within each parameter sweep, compare each sequence to its reference run.

    Stage energies are not summed: missing/short stages must not become zeros.
    Every stage occurrence is retained, including optional d1/t1 stages.
    """
    rows = []
    for filename, stage in [('results.csv', False), ('stage_energy.csv', True)]:
        path = out / filename
        if not path.exists():
            continue
        with path.open(newline='') as f:
            records = list(csv.DictReader(f))
        occurrences = {}
        references = {}
        for r in records:
            key = (r['run_id'], r.get('stage_name', 'whole_process'))
            occurrences[key] = occurrences.get(key, 0) + 1
            r['_occurrence'] = occurrences[key]
            if r['is_reference'] == '1':
                references[(r['parameter'], r['sequence'],
                            r.get('stage_name', 'whole_process'), r['_occurrence'])] = r
        ef = 'stage_energy_j' if stage else 'rapl_package_energy_j'
        tf = 'stage_wall_ms' if stage else 'process_wall_s_including_metrics'
        def usable(r):
            return r.get('measurement_status') == 'ok' if stage else r.get('status') == 'success'
        for r in records:
            name = r.get('stage_name', 'whole_process')
            ref = references.get((r['parameter'], r['sequence'], name, r['_occurrence']))
            if not ref:
                continue
            result = {k: r[k] for k in ['run_id', 'parameter', 'parameter_value', 'sequence']}
            result.update(stage_name=name, occurrence=r['_occurrence'], reference_run_id=ref['run_id'])
            for field, label in [(ef, 'energy'), (tf, 'time')]:
                result[label + '_change_pct'] = ''
                if usable(r) and usable(ref) and r[field] and ref[field]:
                    a, b = float(r[field]), float(ref[field])
                    if b > 0 and math.isfinite(a) and math.isfinite(b):
                        result[label + '_change_pct'] = round(100 * (a / b - 1), 4)
            rows.append(result)
    if rows:
        path = out / 'comparisons.csv'
        with path.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main():
    global SAMPLER, CURRENT, PLANCHER_MESURE_J, MAX_PLAUSIBLE_WATTS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tmc2-root', type=Path)
    parser.add_argument('--dataset-root', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--seed', type=int, default=20261114)
    # Repetitions par configuration. Le lot du 14/11 tournait a 1 :
    # les seules repetitions venaient des 4 references dupliquees,
    # ce qui donne le bruit machine (+/- 0,79 %) mais aucun IC sur
    # les variantes elles-memes. 3 rend chaque effet publiable.
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--cooldown', type=float, default=120)
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--no-metrics', action='store_true')
    parser.add_argument('--rapl-root', type=Path, default=DEFAULT_RAPL_ROOT)
    parser.add_argument('--time-binary', type=Path, default=DEFAULT_TIME_BINARY)
    parser.add_argument('--rapl-read-mode', choices=['auto', 'direct', 'sudo'], default='auto')
    parser.add_argument('--power-bound-w', type=float, default=120,
                        help='Conservative maximum watts PER package for wrap safety')
    parser.add_argument('--sudo-overhead-j', type=float, default=0.904,
                        help='Inherited empirical reliability floor, not subtracted; recalibrate per machine')
    args = parser.parse_args()
    if (not math.isfinite(args.cooldown) or args.cooldown < 0 or args.threads < 1
            or not math.isfinite(args.power_bound_w) or args.power_bound_w <= 0
            or not math.isfinite(args.sudo_overhead_j) or args.sudo_overhead_j < 0):
        parser.error('Invalid cooldown, threads, power bound, or overhead')
    out = args.output_dir.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error('Use a new or empty output directory to prevent mixing runs')
    out.mkdir(parents=True, exist_ok=True)
    jobs = build_sweep_jobs(args.seed, args.repetitions)
    print('Parameters:', json.dumps(SWEEPS))
    print('Reference:', json.dumps(BASELINE), '; occupancyPrecision=4; QP offsets=0')
    print(f'{len(jobs)} executions; one frame, {args.repetitions} repetition(s) '
          f'per sequence/value; no warm-up encodes.')
    print('Dry run:', args.dry_run)
    with (out / 'plan.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(jobs[0]))
        writer.writeheader()
        writer.writerows(jobs)
    if args.dry_run:
        return 0
    if args.tmc2_root is None or args.dataset_root is None:
        parser.error('--tmc2-root and --dataset-root are required for execution')
    root, dataset = args.tmc2_root.resolve(), args.dataset_root.resolve()
    encoder, build = root / 'bin/PccAppEncoder', root / 'build'
    if not encoder.is_file() or not build.is_dir() or not args.time_binary.is_file():
        parser.error('Expected bin/PccAppEncoder, build/, and GNU time executable')
    # Check the actual binary, not merely the source tree.
    binary = encoder.read_bytes()
    if b'ENERGYMAP_STAGE|' not in binary:
        parser.error('Encoder binary does not contain the required stage markers')
    help_run = subprocess.run([str(encoder), '--help'], cwd=build,
                              capture_output=True, text=True, errors='replace', timeout=30)
    help_text = help_run.stdout + help_run.stderr
    required = [*BASELINE, 'occupancyPrecision', 'nbThread',
                'deltaQPD0', 'deltaQPD1', 'deltaQPT0', 'deltaQPT1']
    missing = [k for k in required if k not in help_text]
    if missing:
        parser.error(f'Options not exposed by this encoder: {missing}')
    (out / 'encoder_help.txt').write_text(help_text)
    configs = [root/'cfg/common'/COMMON_CFG, root/'cfg/condition'/CASE3_CONDITION_CFG,
               root/'cfg/rate/ctc-r3.cfg']
    configs += [root/'cfg/sequence'/f'{v["cfg"]}.cfg' for v in SEQUENCES.values()]
    for path in configs:
        if not path.is_file():
            parser.error(f'Missing configuration: {path}')
    for seq, info in SEQUENCES.items():
        ply = get_input_ply(dataset, seq, info['frame'])
        if not ply.is_file():
            parser.error(f'Missing input: {ply}')
    # Snapshot nested backend configs too; no configuration files are edited.
    shutil.copytree(root/'cfg', out/'config_snapshot')
    SAMPLER = PackageSampler(args.rapl_root, args.rapl_read_mode, args.power_bound_w)
    PLANCHER_MESURE_J = args.sudo_overhead_j if SAMPLER.mode == 'sudo' else 0.0
    MAX_PLAUSIBLE_WATTS = args.power_bound_w * len(SAMPLER.packages)
    manifest = {'baseline': BASELINE, 'sweeps': SWEEPS, 'occupancyPrecision': 4,
                'qp_offsets': 0, 'threads': args.threads, 'repetitions': 1,
                'encoder_sha256': hashlib.sha256(binary).hexdigest(),
                'args': {k: str(v) if isinstance(v, Path) else v for k,v in vars(args).items()},
                'rapl_read_mode': SAMPLER.mode, 'rapl_poll_interval_s': SAMPLER.interval,
                'sudo_reliability_floor_j': PLANCHER_MESURE_J,
                'stage_energy_note': 'Approximate package energy; asynchronous flushed markers.',
                'stage_cpu_note': 'C++ std::clock may exclude external video codec CPU time.'}
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))
    failures = 0
    try:
        for index, job in enumerate(jobs):
            CURRENT = dict(job, nbThread=args.threads, rapl_read_mode=SAMPLER.mode)
            print(f'\n[{index+1}/{len(jobs)}] {job["sequence"]}: '
                  f'{job["parameter"]}={job["parameter_value"]} '
                  f'r{job["repetition"]}')
            # Save the exact command before execution, independent of encoder logs.
            command = build_tmc2_command(dataset, job['sequence'], job['frame'],
                        CASE3_CONDITION_CFG, 'ctc-r3.cfg',
                        out/'bitstreams'/f'{job["run_id"]}_{job["sequence"]}_case3_lossy_ctc-r3.bin',
                        out/'bitstreams'/f'{job["run_id"]}_{job["sequence"]}_case3_lossy_ctc-r3_%i.ply',
                        not args.no_metrics)
            with (out/'commands.jsonl').open('a') as f:
                f.write(json.dumps({'run_id':job['run_id'], 'cwd':str(build), 'argv':command})+'\n')
            row = run_one(build, dataset, job['sequence'], 'case3_lossy', 'ctc-r3',
                          job['frame'], job['run_id'], out/'bitstreams', out/'logs',
                          not args.no_metrics, args.rapl_root, args.time_binary.resolve(),
                          out/'stage_energy.csv')
            append_csv(out/'results.csv', row, RESULT_FIELDS)
            stage_path = out/'stage_energy.csv'
            if stage_path.exists():
                with stage_path.open(newline='') as f:
                    seen = {r['stage_name'] for r in csv.DictReader(f)
                            if r['run_id'] == job['run_id']}
            else:
                seen = set()
            required_stages = {'patch_generation', 'geometry_video_encoding_d0',
                               'attribute_video_encoding_t0'}
            if row['return_code'] == 0 and not required_stages.issubset(seen):
                raise RuntimeError(f'Missing required stage markers: {required_stages-seen}')
            failures += row['return_code'] != 0
            write_comparisons(out)
            if SAMPLER.error:
                raise RuntimeError(f'Energy sampling failed: {SAMPLER.error}')
            if row['return_code'] != 0:
                raise RuntimeError(f'Encoder failed; inspect {row["log_file"]}. Stopping, without retries.')
            if index + 1 < len(jobs):
                # Responsive cooldown; no additional encoder executions.
                deadline = time.monotonic() + args.cooldown
                while time.monotonic() < deadline:
                    time.sleep(min(1, max(0, deadline-time.monotonic())))
    finally:
        SAMPLER.close()
    print(f'Finished: {len(jobs)} runs, {failures} failures. Results: {out}')
    return int(bool(failures))


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1)
