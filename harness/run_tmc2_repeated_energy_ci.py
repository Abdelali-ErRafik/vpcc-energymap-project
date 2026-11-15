#!/usr/bin/env python3
"""Repeated single-frame TMC2 energy sweep with confidence intervals. Python 3.9+, Linux, GNU time; no third-party packages.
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
PLANCHER_MESURE_J = 0.0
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
                sample_before = time.monotonic()
                energy_before = read_rapl_energy(rapl_root)
                active_stages[stage_name].append({'energy_readings': energy_before, 'sample_before': sample_before, 'energy_before_uj': get_package_energy_value(energy_before)})
            elif event == 'END':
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
        if mode != 'direct':
            raise RuntimeError('Only direct RAPL reading is allowed')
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
        try:
            return int(path.read_text())
        except PermissionError as exc:
            raise RuntimeError(f'Cannot read {path} directly. Grant read access before running; no sudo fallback.') from exc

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


# Repeated single-frame protocol. No 32-frame phase.
import statistics
META_FIELDS += ['phase', 'block_id', 'frame_count']

def qualify_stage_energy(wall_ms, energy_j, status, sample_interval_s=None):
    if status != 'ok' or energy_j is None:
        return None, status
    if wall_ms is None or not math.isfinite(wall_ms):
        return None, 'missing_wall_time'
    if wall_ms < MIN_RELIABLE_STAGE_MS:
        return None, 'short_interval_unreliable'
    if not math.isfinite(energy_j) or energy_j <= 0:
        return None, 'invalid_energy'
    if not sample_interval_s or sample_interval_s <= 0:
        return None, 'invalid_sample_interval'
    if abs(sample_interval_s-wall_ms/1000) > max(.02, wall_ms/1000*.1):
        return None, 'marker_window_mismatch'
    if energy_j/sample_interval_s > MAX_PLAUSIBLE_WATTS:
        return None, 'implausible_power'
    return energy_j, 'ok'

def repeated_plan(repetitions, seed):
    rng = random.Random(seed)
    jobs = []
    groups = [(p, seq) for p in SWEEPS for seq in SEQUENCES]
    for block in range(1, repetitions + 1):
        rng.shuffle(groups)
        for parameter, seq in groups:
            values = list(SWEEPS[parameter]); rng.shuffle(values)
            for value in values:
                jobs.append(dict(BASELINE, **{parameter: value}, parameter=parameter,
                    parameter_value=value, is_reference=int(value == BASELINE[parameter]),
                    repetition=block, block_id=block, phase='sweep', sequence=seq,
                    frame=SEQUENCES[seq]['frame'], frame_count=1))
    for i, job in enumerate(jobs, 1):
        job['run_id'] = f'{i:04d}_{job["sequence"]}_{job["parameter"]}_{job["parameter_value"]}_b{job["block_id"]}'
    return jobs


def read_csv(path):
    if not path.exists(): return []
    with path.open(newline='') as f: return list(csv.DictReader(f))

def save_table(path, rows):
    if not rows:return
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def summarize(out, confidence):
    from scipy.stats import t
    runs=read_csv(out/'results.csv'); stages=read_csv(out/'stage_energy.csv')
    successful={r['run_id'] for r in runs if r['status']=='success'}
    groups=defaultdict(list)
    for r in stages:groups[(r['run_id'],r['stage_name'])].append(r)
    measurements=[]
    for r in runs:
        if r['run_id'] in successful and r['rapl_package_energy_j']:
            measurements.append(dict(r,stage_name='whole_process_including_metrics',
                                     energy=float(r['rapl_package_energy_j'])))
    aggregates=[]
    for (run_id,name), records in groups.items():
        r=records[0]
        valid=run_id in successful and all(x['measurement_status']=='ok' and x['stage_energy_j'] for x in records)
        energy=sum(float(x['stage_energy_j']) for x in records) if valid else None
        aggregates.append(dict(run_id=run_id,phase=r['phase'],sequence=r['sequence'],
            stage_name=name,occurrences=len(records),valid=int(valid),
            stage_energy_j=energy if valid else '',
            joules_per_input_frame=energy/int(r['frame_count']) if valid else ''))
        if valid:measurements.append(dict(r,energy=energy))
    save_table(out/'stage_totals.csv',aggregates)
    mean_groups=defaultdict(list)
    for r in measurements:
        mean_groups[(r['parameter'],r['parameter_value'],r['sequence'],r['stage_name'])].append(r['energy'])
    means=[]
    for key,values in mean_groups.items():
        n=len(values); avg=statistics.mean(values)
        margin=float(t.ppf((1+confidence)/2,n-1))*statistics.stdev(values)/math.sqrt(n) if n>=2 else None
        means.append(dict(zip(['parameter','parameter_value','sequence','stage_name'],key),
            valid_runs=n,mean_energy_j=avg,confidence_level=confidence,
            ci_low_j=avg-margin if margin is not None else '',
            ci_high_j=avg+margin if margin is not None else '',
            ci_status='ok' if n>=2 else 'insufficient_runs'))
    save_table(out/'mean_energy_ci.csv',means)
    refs={ (r['parameter'],r['sequence'],r['stage_name'],r['block_id']):r
          for r in measurements if r['phase']=='sweep' and r['is_reference']=='1'}
    pairs=[]; grouped=defaultdict(list)
    for r in measurements:
        if r['phase']!='sweep' or r['is_reference']=='1':continue
        ref=refs.get((r['parameter'],r['sequence'],r['stage_name'],r['block_id']))
        if not ref or ref['energy']<=0:continue
        diff=ref['energy']-r['energy']
        p=dict(parameter=r['parameter'],parameter_value=r['parameter_value'],sequence=r['sequence'],
               stage_name=r['stage_name'],block_id=r['block_id'],candidate_run_id=r['run_id'],
               reference_run_id=ref['run_id'],saving_j=diff,saving_pct=100*diff/ref['energy'])
        pairs.append(p);grouped[(r['parameter'],r['parameter_value'],r['sequence'],r['stage_name'])].append(p)
    save_table(out/'paired_savings.csv',pairs)
    summary=[]
    for key,values in grouped.items():
        row=dict(zip(['parameter','parameter_value','sequence','stage_name'],key))
        n=len(values);row.update(valid_pairs=n,confidence_level=confidence,ci_status='ok' if n>=2 else 'insufficient_pairs')
        for metric in ['saving_j','saving_pct']:
            data=[v[metric] for v in values];mean=statistics.mean(data)
            margin=float(t.ppf((1+confidence)/2,n-1))*statistics.stdev(data)/math.sqrt(n) if n>=2 else None
            row.update({f'mean_{metric}':mean,f'{metric}_ci_low':mean-margin if margin is not None else '',
                        f'{metric}_ci_high':mean+margin if margin is not None else ''})
        summary.append(row)
    save_table(out/'confidence_intervals.csv',summary)

def main():
    global CURRENT,SAMPLER,MIN_RELIABLE_STAGE_MS,MAX_PLAUSIBLE_WATTS,PLANCHER_MESURE_J
    p=argparse.ArgumentParser(description='Repeat the original 48 single-frame configurations; direct RAPL only; paired confidence intervals.')
    p.add_argument('--tmc2-root',type=Path);p.add_argument('--dataset-root',type=Path)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--repetitions',type=int,default=5)
    p.add_argument('--confidence-level',type=float,default=.95)
    p.add_argument('--cooldown',type=float,default=120)
    p.add_argument('--threads',type=int,default=1);p.add_argument('--seed',type=int,default=20261115)
    p.add_argument('--rapl-root',type=Path,default=DEFAULT_RAPL_ROOT)
    p.add_argument('--time-binary',type=Path,default=DEFAULT_TIME_BINARY)
    p.add_argument('--min-stage-ms',type=float,default=10,
                   help='Conservative screening floor; not a guarantee of accuracy')
    p.add_argument('--power-bound-w',type=float,default=120)
    p.add_argument('--dry-run',action='store_true');p.add_argument('--analyze-only',action='store_true')
    a=p.parse_args();out=a.output_dir.resolve()
    if not 0<a.confidence_level<1 or a.repetitions<2 or a.threads<1:
        p.error('Require repetitions>=2, threads>=1 and 0<confidence<1')
    if any(not math.isfinite(v) for v in [a.cooldown,a.min_stage_ms,a.power_bound_w]) or a.cooldown<0 or a.min_stage_ms<=0 or a.power_bound_w<=0:p.error('Invalid numeric setting')
    if a.analyze_only:summarize(out,a.confidence_level);return 0
    if out.exists() and any(out.iterdir()):p.error('Use a new/empty output directory')
    jobs=repeated_plan(a.repetitions,a.seed)
    if not a.dry_run:
        from scipy.stats import t
        if not a.tmc2_root or not a.dataset_root:p.error('Supply both input roots')
        root=a.tmc2_root.resolve();data=a.dataset_root.resolve();build=root/'build';encoder=root/'bin/PccAppEncoder'
        if not build.is_dir() or not encoder.is_file() or not a.time_binary.is_file():p.error('Missing build directory, encoder or GNU time')
        if b'ENERGYMAP_STAGE|' not in encoder.read_bytes():p.error('Encoder must contain existing stage markers')
        help_run=subprocess.run([str(encoder),'--help'],cwd=build,capture_output=True,text=True,timeout=30)
        help_text=help_run.stdout+help_run.stderr
        required=[*BASELINE,'occupancyPrecision','nbThread','groupOfFramesSize','deltaQPD0','deltaQPD1','deltaQPT0','deltaQPT1']
        if any(k not in help_text for k in required):p.error('Required options missing from encoder --help')
        for j in jobs:
            total=0
            for frame in range(j['frame'],j['frame']+j['frame_count']):
                path=get_input_ply(data,j['sequence'],frame)
                points=get_point_count(path)
                if not points:p.error(f'Missing/unreadable PLY header: {path}')
                total+=points
            j['total_input_points']=total
        SAMPLER=PackageSampler(a.rapl_root,'direct',a.power_bound_w)
        before = SAMPLER.snapshot()
        time.sleep(.05)
        after = SAMPLER.snapshot()
        if SAMPLER.error or not before or not after or calculate_rapl_energy(before,after) <= 0:
            SAMPLER.close()
            raise RuntimeError('RAPL counters failed or did not advance; no experiments started')
        PLANCHER_MESURE_J=0
        costs=[]
        for _ in range(100):
            start=time.perf_counter();SAMPLER.snapshot();costs.append((time.perf_counter()-start)*1000)
        MIN_RELIABLE_STAGE_MS=max(a.min_stage_ms,20*sorted(costs)[94])
        if SAMPLER.error: raise RuntimeError(SAMPLER.error)
        MAX_PLAUSIBLE_WATTS=a.power_bound_w*len(SAMPLER.packages)
        print(f'[CALIBRATION] lecture directe; read p95={sorted(costs)[94]:.4f} ms; screening floor={MIN_RELIABLE_STAGE_MS:.3f} ms')
    out.mkdir(parents=True,exist_ok=True);save_table(out/'plan.csv',jobs)
    print(f"{len(jobs)} executions = 48 x {a.repetitions} repetitions; one frame per run; no warm-up.")
    if a.dry_run:return 0
    shutil.copytree(root/'cfg',out/'config_snapshot')
    (out/'manifest.json').write_text(json.dumps(dict(args={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
        baseline=BASELINE,sweeps=SWEEPS,occupancyPrecision=4,qp_offsets=0,
        rapl_read_mode='direct',min_stage_ms=MIN_RELIABLE_STAGE_MS,
        encoder_sha256=hashlib.sha256(encoder.read_bytes()).hexdigest(),
        note='CIs are paired Student t, unadjusted exploratory intervals. Calibration measures read latency, not total stage accuracy.'),indent=2))
    try:
        for index,j in enumerate(jobs):
            CURRENT=dict(j,nbThread=a.threads,rapl_read_mode='direct')
            print(f'[{index+1}/{len(jobs)}] {j["run_id"]}',flush=True)
            command=build_tmc2_command(data,j['sequence'],j['frame'],CASE3_CONDITION_CFG,'ctc-r3.cfg',
              out/'bitstreams'/f'{j["run_id"]}_{j["sequence"]}_case3_lossy_ctc-r3.bin',
              out/'bitstreams'/f'{j["run_id"]}_{j["sequence"]}_case3_lossy_ctc-r3_%i.ply',True)
            with (out/'commands.jsonl').open('a') as f:f.write(json.dumps(dict(run_id=j['run_id'],cwd=str(build),argv=command))+'\n')
            row=run_one(build,data,j['sequence'],'case3_lossy','ctc-r3',j['frame'],j['run_id'],out/'bitstreams',out/'logs',True,a.rapl_root,a.time_binary.resolve(),out/'stage_energy.csv')
            append_csv(out/'results.csv',row,RESULT_FIELDS)
            seen={r['stage_name'] for r in read_csv(out/'stage_energy.csv') if r['run_id']==j['run_id']}
            if row['return_code']!=0 or not {'patch_generation','geometry_video_encoding_d0','attribute_video_encoding_t0'}<=seen:raise RuntimeError('Encoder failure or missing markers; inspect logs')
            if SAMPLER.error:raise RuntimeError(SAMPLER.error)
            summarize(out,a.confidence_level)
            if index+1<len(jobs):
                deadline=time.monotonic()+a.cooldown
                while time.monotonic()<deadline:
                    time.sleep(min(1,max(0,deadline-time.monotonic())))
    finally:
        SAMPLER.close();summarize(out,a.confidence_level)
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (RuntimeError,OSError,subprocess.SubprocessError,ImportError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr);raise SystemExit(1)
