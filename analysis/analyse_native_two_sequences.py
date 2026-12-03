#!/usr/bin/env python3
"""Reproduce the parameter analysis and stage/sub-stage energy/time figures.

Requires Matplotlib; calculations otherwise use Python's standard library.
All means and paired changes are recalculated from results.csv, not copied
from existing summaries. Input experiment files are read-only.
"""
import csv
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics as stats

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/native_substage_two_sequences_v1'
FIGURES = ROOT / 'figures/native_substage_two_sequences_v1_analysis'
REPORT = ROOT / 'docs/ANALYSIS_NATIVE_SUBSTAGE_TWO_SEQUENCES_V1.md'
SUMMARY = ROOT / 'results/native_substage_two_sequences_v1_analysis_summary.csv'
STAGE_SUMMARY = ROOT / 'results/native_substage_two_sequences_v1_stage_analysis.csv'
STAGE_SECTION_START = '<!-- native-stage-analysis:start -->'
STAGE_SECTION_END = '<!-- native-stage-analysis:end -->'
PARAMETERS = {
    'iterationCountRefineSegmentation': 'Refinement iterations',
    'nnNormalEstimation': 'Normal-estimation neighbours (k)',
    'geometryQP': 'Geometry QP',
    'attributeQP': 'Attribute QP',
}
SEQUENCES = ['longdress', 'soldier']
METRICS = ['rapl_package_energy_j', 'psnr_p2point', 'psnr_y', 'psnr_u', 'psnr_v',
           'total_bpp', 'process_wall_s_including_metrics']
# Every cell contains exactly three repetitions: Student t(0.975, df=2).
T95_DF2 = 4.302652729911275
STAGE_LABELS = {
    'patch_generation': 'Patch generation',
    'patch_packing': 'Patch packing',
    'occupancy_map_generation': 'Occupancy-map generation',
    'occupancy_video_generation': 'Occupancy-video generation',
    'occupancy_video_encoding': 'Occupancy encoding',
    'geometry_video_generation': 'Geometry-image generation',
    'geometry_video_encoding_d0': 'Geometry encoding',
    'point_cloud_reconstruction': 'Point-cloud reconstruction',
    'attribute_video_generation': 'Attribute-image generation',
    'attribute_video_encoding_t0': 'Attribute encoding',
}
CHILD_LABELS = {
    'patch_generation': {
        'spatial_preparation': 'Spatial preparation',
        'normal_estimation': 'Normal estimation',
        'segmentation_refinement': 'Segmentation + refinement',
        'connected_components': 'Connected components',
        'patch_construction_finalization': 'Patch construction + finalization',
    },
    'geometry_video_encoding_d0': {
        'preparation_finalization': 'Preparation + finalization',
        'prediction_mode_decisions': 'Prediction + mode decisions',
        'transform_quantization_reconstruction': 'Transform + quantization + reconstruction',
        'final_entropy_coding': 'Final entropy coding',
        'reconstruction_filtering': 'Reconstruction filtering',
    },
    'attribute_video_encoding_t0': {
        'preparation_finalization': 'Preparation + finalization',
        'prediction_mode_decisions': 'Prediction + mode decisions',
        'transform_quantization_reconstruction': 'Transform + quantization + reconstruction',
        'final_entropy_coding': 'Final entropy coding',
        'reconstruction_filtering': 'Reconstruction filtering',
    },
}


def stage_groups():
    return [('stages', 'Pipeline stages', STAGE_LABELS)] + [
        (parent, STAGE_LABELS[parent] + ': sub-stages',
         {parent + '.' + child: label for child, label in children.items()})
        for parent, children in CHILD_LABELS.items()]


def calculate_stages(runs, stages):
    """Summarise each homogeneous cell; never average only accepted survivors."""
    by_id = {r['run_id']: r for r in runs}
    grouped = defaultdict(list)
    seen = set()
    for r in stages:
        if r['run_id'] not in by_id:
            raise ValueError('Orphan native stage record')
        key = (r['run_id'], r['stage_name'])
        if key in seen:
            raise ValueError('Repeated stage occurrence needs per-run aggregation first')
        seen.add(key)
        run = by_id[r['run_id']]
        for field in ['parameter', 'parameter_value', 'sequence', 'block_id']:
            if r[field] != run[field]:
                raise ValueError('Stage metadata differs from run metadata')
        grouped[(r['parameter'], r['sequence'], int(r['parameter_value']), r['stage_name'])].append(r)
    expected_names = set(STAGE_LABELS) | {'whole_process_including_metrics'}
    expected_names |= {parent + '.' + name for parent, children in CHILD_LABELS.items() for name in children}
    for run in runs:
        if {name for run_id, name in seen if run_id == run['run_id']} != expected_names:
            raise ValueError('Incomplete stage hierarchy')
    result = []
    for (parameter, sequence, value, name), records in grouped.items():
        if len(records) != 3:
            raise ValueError('Stage cell must contain all three repetitions')
        methods = {r['energy_method'] for r in records}
        if len(methods) != 1:
            raise ValueError('Mixed energy measurement methods')
        valid = [r for r in records if r['stage_energy_j'] and r['measurement_status'] in ('ok', 'estimated')]
        wall, wall_ci = mean_ci([float(r['stage_wall_ms']) / 1000 for r in records])
        energy, energy_ci = mean_ci([float(r['stage_energy_j']) for r in valid]) if len(valid) == 3 else ('', '')
        method = next(iter(methods))
        result.append(dict(parameter=parameter, sequence=sequence, parameter_value=value,
            stage_name=name, parent_stage=records[0]['parent_stage'], energy_method=method,
            n_runs=3, n_valid_energy=len(valid), mean_wall_s=wall, ci95_wall_s=wall_ci,
            mean_energy_j=energy, ci95_energy_j=energy_ci,
            energy_status='estimated' if len(valid) == 3 and method == 'sampled_time_attribution' else
                          'direct' if len(valid) == 3 else 'unavailable' if not valid else 'partial_not_plotted',
            raw_status_counts=json.dumps(dict(Counter(r['measurement_status'] for r in records)), sort_keys=True)))
    return sorted(result, key=lambda r: (r['parameter'], r['sequence'], r['parameter_value'], r['stage_name']))


def stage_figures(summary, manifest):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    colours = ['#2563eb', '#d97706', '#16825d', '#9333ea', '#dc2626',
               '#0891b2', '#92400e', '#64748b', '#be185d', '#4d7c0f']
    reference_parameter = 'nnNormalEstimation'
    reference_value = manifest['baseline'][reference_parameter]
    reference = [r for r in summary if r['parameter'] == reference_parameter
                 and r['parameter_value'] == reference_value]
    for sequence in SEQUENCES:
        ref = {r['stage_name']: r for r in reference if r['sequence'] == sequence}
        for group, title, labels in stage_groups():
            names = list(labels)
            fig, axes = plt.subplots(1, 2, figsize=(14, 2.4 + len(names) * .49))
            for ax, metric, ci, unit in [(axes[0], 'mean_energy_j', 'ci95_energy_j', 'Energy (J)'),
                                         (axes[1], 'mean_wall_s', 'ci95_wall_s', 'Wall time (s)')]:
                finite = [ref[n][metric] + ref[n][ci] for n in names if ref[n][metric] != '']
                limit = max(finite, default=1) * 1.48
                for i, name in enumerate(names):
                    r = ref[name]
                    if r[metric] == '':
                        ax.text(limit * .02, i, f'Unavailable ({r["n_valid_energy"]}/3 accepted)',
                                va='center', fontsize=9, color='#64748b')
                        continue
                    estimated = metric == 'mean_energy_j' and r['energy_status'] == 'estimated'
                    ax.barh(i, r[metric], color=colours[i], alpha=.82,
                            hatch='///' if estimated else None, edgecolor='white', height=.64)
                    ax.errorbar(r[metric], i, xerr=r[ci], fmt='none', ecolor='#334155', capsize=3)
                    digits = 4 if metric == 'mean_wall_s' and r[metric] < .01 else 3
                    value = f'{r[metric]:.{digits}f}' + (' (est.)' if estimated else '')
                    ax.text(r[metric] + r[ci] + limit * .015, i, value, va='center', fontsize=9)
                ax.set_yticks(range(len(names)), [labels[n] for n in names])
                ax.set_ylim(len(names) - .6, -.6)
                ax.set_xlim(0, limit)
                ax.set_xlabel(unit)
                ax.grid(axis='x', alpha=.2)
                ax.set_axisbelow(True)
                ax.spines[['top', 'right']].set_visible(False)
            if group in CHILD_LABELS:
                parent = ref[group]
                context = f'Parent: {parent["mean_energy_j"]:.2f} J; {parent["mean_wall_s"]:.3f} s'
            else:
                parent = ref['whole_process_including_metrics']
                context = f'Whole process: {parent["mean_energy_j"]:.2f} J; {parent["mean_wall_s"]:.3f} s (includes work outside stage probes)'
            fig.suptitle(f'{sequence} | {title}\nReference k=16, iterations=10, geometry QP=24, attribute QP=32\n{context}', fontsize=12)
            fig.text(.5, .012, '3 reference runs from the k sweep; error bars = 95% CI. Hatched energy = estimate. Missing energy is not zero.',
                     ha='center', fontsize=9, color='#475569')
            fig.tight_layout(rect=(0, .055, 1, 1))
            fig.savefig(FIGURES / f'reference_{sequence}_{group}_energy_time.png', dpi=160)
            plt.close(fig)

        for parameter, title in PARAMETERS.items():
            fig, axes = plt.subplots(4, 2, figsize=(15, 19))
            for row_index, (group, group_title, labels) in enumerate(stage_groups()):
                available = [r for r in summary if r['sequence'] == sequence and r['parameter'] == parameter]
                values = sorted(manifest['sweeps'][parameter])
                xs = list(range(len(values)))
                ref_x = values.index(manifest['baseline'][parameter])
                for ax, metric, ylabel in [(axes[row_index, 0], 'mean_energy_j', 'Energy (J, logarithmic scale)'),
                                           (axes[row_index, 1], 'mean_wall_s', 'Wall time (s, logarithmic scale)')]:
                    handles = []
                    for i, (name, label) in enumerate(labels.items()):
                        records = {r['parameter_value']: r for r in available if r['stage_name'] == name}
                        ys = [records[v][metric] if records[v][metric] != '' else math.nan for v in values]
                        estimated = metric == 'mean_energy_j' and any(records[v]['energy_status'] == 'estimated' for v in values)
                        ax.plot(xs, ys, marker='o', markersize=3, linewidth=1.6, color=colours[i],
                                linestyle='--' if estimated else '-')
                        missing = all(math.isnan(y) for y in ys)
                        handles.append(Line2D([], [], color=colours[i],
                            linestyle=':' if missing else '--' if estimated else '-', marker=None if missing else 'o',
                            markersize=3, label=label + (' [unavailable]' if missing else ' [est.]' if estimated else '')))
                    ax.set_yscale('log')
                    ax.set_xticks(xs, values)
                    ax.set_xlabel(title + ' (equally spaced tested levels)')
                    ax.set_ylabel(ylabel)
                    ax.set_title(group_title)
                    ax.axvline(ref_x, color='#64748b', linestyle=':', linewidth=1)
                    ax.grid(axis='y', which='both', alpha=.18)
                    ax.margins(x=.06, y=.14)
                    ax.spines[['top', 'right']].set_visible(False)
                    if metric == 'mean_energy_j':
                        ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(.5, -.24),
                                  ncol=2, fontsize=7.5, frameon=False)
            fig.suptitle(f'{sequence} | {title}\nEnergy and time of each stage/sub-stage across all 9 tested values', fontsize=15)
            fig.text(.5, .012, 'Means of 3 runs per value; no CI bars here (see CSV and reference plots). Dashed energy curves are estimates; unavailable energy is not plotted.',
                     ha='center', fontsize=9, color='#475569')
            fig.subplots_adjust(left=.08, right=.98, top=.94, bottom=.10, wspace=.26, hspace=.88)
            fig.savefig(FIGURES / f'{sequence}_{parameter}_stage_energy_time.png', dpi=160)
            plt.close(fig)


def stage_section(summary, manifest):
    def interval(r, metric, ci):
        digits = 6 if metric == 'mean_wall_s' and r[metric] < .01 else 4
        return f'{r[metric]:.{digits}f} ± {r[ci]:.{digits}f}' if r[metric] != '' else 'Unavailable'

    lines = [STAGE_SECTION_START, '## Energy and time by stage and sub-stage', '',
        'This section adds **16 figures** to the original 16 energy/PSNR figures: '
        '**8 reference breakdowns** (four hierarchy groups × two sequences), plus '
        '**8 parameter-dependent hierarchy figures** (four parameters × two sequences). '
        'Every new figure includes both energy and wall-clock time.', '',
        '**Reference selection:** the breakdowns use only the three k = 16 reference runs '
        'from the `nnNormalEstimation` sweep for each sequence. All have 10 refinement iterations, '
        'geometry QP 24 and attribute QP 32. References from other sweeps are not pooled. '
        'The parameter-dependent figures use all 216 runs, grouped into homogeneous cells of three repetitions.', '',
        '**Measurement interpretation:** solid energy bars/curves are accepted direct RAPL measurements. '
        'Hatched energy bars and dashed energy curves are HM estimates. Unreliable or partially accepted '
        'energy cells are left unavailable; they are never replaced by zero or by their raw rejected energy. '
        'Timing remains visible for every stage. The time plotted is elapsed wall time, not CPU time.', '',
        'Reference error bars and table ± values are exploratory 95% Student-t intervals across three runs. '
        'Parameter-dependent hierarchy plots show means without CI bars to keep the lines readable; '
        'all CI half-widths and accepted sample counts are in the '
        '[stage-analysis CSV](../results/native_substage_two_sequences_v1_stage_analysis.csv). '
        'Their vertical axes are logarithmic so millisecond operations and long stages remain visible. '
        'Their horizontal axes use equal spacing for the nine tested values.', '',
        '**Avoid double counting:** the pipeline overview contains the ten native parent measurements, '
        'including the separate geometry, attribute and occupancy encoding operations. '
        'The three detailed breakdowns are children inside their parents; do not add both levels. '
        'Uninstrumented work, such as metric calculation, explains part of the difference between '
        'the parent-stage total and the separately measured whole process.', '']
    for sequence in SEQUENCES:
        refs = {r['stage_name']: r for r in summary if r['sequence'] == sequence and
                r['parameter'] == 'nnNormalEstimation' and r['parameter_value'] == manifest['baseline']['nnNormalEstimation']}
        lines += [f'### {sequence}: reference breakdowns', '']
        for group, title, labels in stage_groups():
            lines += [f'#### {title}', '',
                f'![{sequence}: {title}, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_{sequence}_{group}_energy_time.png)', '',
                '| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |',
                '|---|---:|---:|---|']
            for name, label in labels.items():
                r = refs[name]
                method = 'HM estimate' if r['energy_status'] == 'estimated' else 'Direct RAPL' if r['energy_status'] == 'direct' else 'Unreliable interval(s)'
                lines.append(f'| {label} | {interval(r,"mean_energy_j","ci95_energy_j")} '
                    f'| {interval(r,"mean_wall_s","ci95_wall_s")} | {method}; {r["n_valid_energy"]}/3 |')
            lines.append('')
            if group in CHILD_LABELS:
                parent = refs[group]
                child_time = sum(refs[n]['mean_wall_s'] for n in labels)
                lines += [f'Parent measured separately: **{parent["mean_energy_j"]:.3f} J** and '
                    f'**{parent["mean_wall_s"]:.4f} s**. Child wall times sum to **{child_time:.4f} s**.', '']
                if group == 'patch_generation':
                    lines += ['Three child energy values remain unavailable because their accumulated '
                        'work contains short individual intervals. A long total duration does not by itself '
                        'make those individual energy differences reliable.', '']
                else:
                    lines += ['HM child energy sums to the parent by the allocation method. '
                        'That agreement is not an independent validation of function-level energy.', '']
        lines += [f'### {sequence}: stage responses to each parameter', '',
            'In each figure, the top row shows the ten native parent stages. The next rows show '
            'the five children of patch generation, geometry encoding and attribute encoding, respectively. '
            'Colours identify matching operations in the energy and time columns; dotted vertical lines mark references.', '']
        for parameter, title in PARAMETERS.items():
            lines += [f'#### {title}', '',
                f'![{sequence}: stage and sub-stage energy/time versus {parameter}](../figures/native_substage_two_sequences_v1_analysis/{sequence}_{parameter}_stage_energy_time.png)', '']
    lines += [STAGE_SECTION_END, '']
    return '\n'.join(lines)


def update_stage_section(text, section):
    """Preserve all existing report prose/graphs outside our generated section."""
    text = text.replace('**16 figures**: 2 features', '**16 parameter energy/PSNR figures**: 2 features', 1)
    text = text.replace('The figures use direct **whole-process** energy',
                        'The parameter energy/PSNR figures use direct **whole-process** energy', 1)
    if STAGE_SECTION_START in text:
        start = text.index(STAGE_SECTION_START)
        end = text.index(STAGE_SECTION_END, start) + len(STAGE_SECTION_END)
        return text[:start] + section.rstrip() + text[end:]
    anchor = '## Power and measurement credibility'
    if anchor in text:
        return text.replace(anchor, section.rstrip() + '\n\n' + anchor, 1)
    return text.rstrip() + '\n\n' + section


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def mean_ci(values):
    if len(values) != 3:
        raise ValueError('The report requires three complete repetitions per cell')
    return stats.mean(values), T95_DF2 * stats.stdev(values) / math.sqrt(3)


def load():
    manifest = json.loads((DATA / 'manifest.json').read_text())
    runs = read_csv(DATA / 'results.csv')
    plan = read_csv(DATA / 'plan.csv')
    stages = read_csv(DATA / 'stage_energy.csv')
    if len(runs) != 216 or len({r['run_id'] for r in runs}) != 216:
        raise ValueError('Expected 216 unique encodings')
    if {r['run_id'] for r in runs} != {r['run_id'] for r in plan}:
        raise ValueError('Executed run IDs differ from the saved plan')
    if any(r['status'] != 'success' or r['return_code'] != '0' or
           r['parameter_validation'] != 'ok' or r['energy_available'] != '1' or
           r['profile_enabled'] != '1' for r in runs):
        raise ValueError('Failed, unaudited, unprofiled or energy-unavailable run')
    baseline = manifest['baseline']
    expected = {(p, v, s, b) for p in PARAMETERS for v in manifest['sweeps'][p]
                for s in SEQUENCES for b in (1, 2, 3)}
    actual = {(r['parameter'], int(r['parameter_value']), r['sequence'], int(r['block_id'])) for r in runs}
    if actual != expected:
        raise ValueError('Incomplete parameter/value/sequence/block grid')
    for r in runs:
        p, value = r['parameter'], int(r['parameter_value'])
        if bool(int(r['is_reference'])) != (value == baseline[p]):
            raise ValueError('Incorrect reference label')
        if r['nbThread'] != '1' or r['occupancy_precision'] != '4':
            raise ValueError('Unexpected thread count or occupancy precision')
        for controlled, reference in baseline.items():
            if int(r[controlled]) != (value if controlled == p else reference):
                raise ValueError('Multiple parameters changed in one run')
        for metric in METRICS:
            if not r[metric] or not math.isfinite(float(r[metric])):
                raise ValueError(f'Missing/nonfinite {metric}')
        if float(r['rapl_package_energy_j']) <= 0 or float(r['process_wall_s_including_metrics']) <= 0:
            raise ValueError('Nonpositive energy or duration')
    return runs, stages, manifest


def calculate(runs, manifest):
    cells = defaultdict(list)
    for r in runs:
        cells[(r['parameter'], r['sequence'], int(r['parameter_value']))].append(r)
    summaries = []
    for parameter in PARAMETERS:
        reference = manifest['baseline'][parameter]
        for sequence in SEQUENCES:
            refs = {r['block_id']: r for r in cells[(parameter, sequence, reference)]}
            for value in sorted(manifest['sweeps'][parameter]):
                group = cells[(parameter, sequence, value)]
                result = dict(parameter=parameter, sequence=sequence, parameter_value=value,
                              is_reference=int(value == reference), n_runs=len(group))
                for metric in METRICS:
                    values = [float(r[metric]) for r in group]
                    result['mean_' + metric], result['ci95_' + metric] = mean_ci(values)
                    result['spread_' + metric] = max(values) - min(values)
                changes = [100 * (float(r['rapl_package_energy_j']) /
                                  float(refs[r['block_id']]['rapl_package_energy_j']) - 1) for r in group]
                result['energy_change_pct'], result['ci95_energy_change_pct'] = mean_ci(changes)
                result['energy_change_ci_low'] = result['energy_change_pct'] - result['ci95_energy_change_pct']
                result['energy_change_ci_high'] = result['energy_change_pct'] + result['ci95_energy_change_pct']
                for metric in ['psnr_p2point', 'psnr_y', 'psnr_u', 'psnr_v', 'total_bpp']:
                    differences = [float(r[metric]) - float(refs[r['block_id']][metric]) for r in group]
                    result['change_' + metric] = stats.mean(differences)
                result['bitrate_change_pct'] = stats.mean(100 * (float(r['total_bpp']) /
                    float(refs[r['block_id']]['total_bpp']) - 1) for r in group)
                powers = [float(r['rapl_package_energy_j']) / float(r['process_wall_s_including_metrics']) for r in group]
                result['mean_run_power_w'] = stats.mean(powers)
                summaries.append(result)
    return summaries


def figures(summaries, manifest):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    plt.rcParams.update({'font.size': 10, 'axes.titlesize': 12, 'axes.labelsize': 10,
                         'figure.facecolor': 'white', 'savefig.facecolor': 'white'})
    FIGURES.mkdir(parents=True, exist_ok=True)
    for sequence in SEQUENCES:
        all_rows = [r for r in summaries if r['sequence'] == sequence]
        geom = [r['mean_psnr_p2point'] for r in all_rows]
        colours = [r['mean_' + m] for r in all_rows for m in ['psnr_y', 'psnr_u', 'psnr_v']]
        geom_limits = (math.floor(min(geom)) - 1, math.ceil(max(geom)) + 1)
        colour_limits = (math.floor(min(colours)) - 2, math.ceil(max(colours)) + 2)
        energy_limit = max(r['mean_rapl_package_energy_j'] + r['ci95_rapl_package_energy_j'] for r in all_rows) * 1.15
        for parameter, label in PARAMETERS.items():
            rows = [r for r in all_rows if r['parameter'] == parameter]
            values = [r['parameter_value'] for r in rows]
            xs = list(range(len(rows)))
            ref_index = values.index(manifest['baseline'][parameter])

            def axes_style(ax, ylabel):
                ax.set_xticks(xs, values)
                ax.set_xlabel(label + ' (tested values)')
                ax.set_ylabel(ylabel)
                ax.axvline(ref_index, color='#64748b', linestyle=':', linewidth=1.3)
                ax.grid(axis='y', alpha=.22)
                ax.set_axisbelow(True)
                ax.spines[['top', 'right']].set_visible(False)
                ax.margins(x=.08)

            fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.1))
            for ax, mean_key, ci_key, colour, ylabel in [
                (axes[0], 'mean_rapl_package_energy_j', 'ci95_rapl_package_energy_j', '#2563eb', 'Whole-process package energy (J)'),
                (axes[1], 'energy_change_pct', 'ci95_energy_change_pct', '#d97706', 'Paired energy change from reference (%)')]:
                ys = [r[mean_key] for r in rows]
                margins = [r[ci_key] for r in rows]
                ax.errorbar(xs, ys, yerr=margins, fmt='o-', linewidth=2, color=colour,
                            capsize=3, markersize=5)
                for x, y, error in zip(xs, ys, margins):
                    text = f'{y:.1f}' if ax is axes[0] else f'{y:+.1f}'
                    ax.annotate(text, (x, y + error), xytext=(0, 5), textcoords='offset points',
                                ha='center', fontsize=8)
                axes_style(ax, ylabel)
            axes[0].set_ylim(0, energy_limit)
            axes[1].axhline(0, color='#94a3b8', linewidth=1)
            lows = [r['energy_change_ci_low'] for r in rows]
            highs = [r['energy_change_ci_high'] for r in rows]
            pad = max(2, (max(highs) - min(lows)) * .18)
            axes[1].set_ylim(min(lows) - pad, max(highs) + pad)
            fig.suptitle(f'{sequence} | {label} | ENERGY', fontsize=14)
            fig.text(.5, .015, 'Mean of 3 runs; bars = unadjusted 95% Student-t CI. Dotted line = reference. Tested levels are equally spaced.',
                     ha='center', fontsize=9, color='#475569')
            fig.tight_layout(rect=(0, .065, 1, .94))
            fig.savefig(FIGURES / f'{sequence}_{parameter}_energy.png', dpi=160)
            plt.close(fig)

            fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.1))
            geometry = [r['mean_psnr_p2point'] for r in rows]
            geometry_ci = [r['ci95_psnr_p2point'] for r in rows]
            axes[0].errorbar(xs, geometry, yerr=geometry_ci, fmt='o-', color='#2563eb', linewidth=2, capsize=3, markersize=5)
            for x, y in zip(xs, geometry):
                axes[0].annotate(f'{y:.3f}', (x, y), xytext=(0, 8), textcoords='offset points', ha='center', fontsize=8)
            axes[0].set_title('Geometry: point-to-point PSNR')
            axes[0].set_ylim(*geom_limits)
            for metric, channel, colour in [('psnr_y', 'Y (luminance)', '#2563eb'),
                                             ('psnr_u', 'U (chroma)', '#d97706'),
                                             ('psnr_v', 'V (chroma)', '#16825d')]:
                ys = [r['mean_' + metric] for r in rows]
                axes[1].errorbar(xs, ys, yerr=[r['ci95_' + metric] for r in rows], fmt='o-',
                                color=colour, label=channel, linewidth=2, capsize=3, markersize=5)
                if metric == 'psnr_y':
                    for x, y in zip(xs, ys):
                        axes[1].annotate(f'{y:.2f}', (x, y), xytext=(0, 8), textcoords='offset points',
                                         ha='center', fontsize=8, color=colour)
            axes[1].set_title('Colour: separate Y, U and V PSNR')
            axes[1].set_ylim(*colour_limits)
            axes[1].legend(loc='lower left', fontsize=8)
            for ax in axes:
                axes_style(ax, 'PSNR (dB); higher = better')
            fig.suptitle(f'{sequence} | {label} | PSNR', fontsize=14)
            fig.text(.5, .015, 'Mean of 3 identical quality results: CI width is zero. Fixed scales across parameters within each sequence; levels equally spaced.',
                     ha='center', fontsize=9, color='#475569')
            fig.tight_layout(rect=(0, .065, 1, .94))
            fig.savefig(FIGURES / f'{sequence}_{parameter}_psnr.png', dpi=160)
            plt.close(fig)


def report(runs, stages, manifest, summaries):
    def cell(parameter, sequence, value):
        return next(r for r in summaries if (r['parameter'], r['sequence'], r['parameter_value']) == (parameter, sequence, value))

    def change_text(r):
        return (f"{r['energy_change_pct']:+.2f}% "
                f"[{r['energy_change_ci_low']:+.2f}; {r['energy_change_ci_high']:+.2f}]")

    end = max(datetime.fromisoformat(r['timestamp_utc']) for r in runs)
    start = min(datetime.fromisoformat(r['timestamp_utc']) for r in runs)
    status_counts = Counter(r['measurement_status'] for r in stages)
    quality_spread = max(r['spread_' + m] for r in summaries for m in ['psnr_p2point', 'psnr_y', 'psnr_u', 'psnr_v'])
    if quality_spread != 0:
        raise ValueError('Quality is not deterministic; change figure captions before publishing')
    lines = [
        '# Native V-PCC sweep: energy and PSNR for longdress and soldier', '',
        'Analysis of **`data/native_substage_two_sequences_v1/`**. '
        '**16 parameter energy/PSNR figures**: 2 features × 4 parameters × 2 sequences. Each curve contains all **9 tested values**. '
        'Sequences are analysed separately; no averaging between longdress and soldier.', '',
        '## Dataset and verification', '',
        '- **216/216 successful encodings**, 216 unique run IDs, matching the saved plan.',
        '- **72 parameter/value/sequence combinations**, each measured in three blocks: '
        '4 parameters × 9 values × 2 sequences × 3 repetitions.',
        '- All 216 rows report successful parameter validation, hardware energy available, profiling enabled, '
        'and one encoder thread. The one-parameter-at-a-time settings were independently checked from the run table.',
        '- Fixed frames: **longdress 1300** and **soldier 690**. These are single-frame experiments, not full-sequence encodings.',
        '- Lossy r3-based reference: **10 refinement iterations, k = 16, geometry QP = 24, attribute QP = 32**, '
        'occupancy precision 4. Other controlled parameters remain at this reference when one parameter changes.',
        f'- Result completion timestamps: **{start:%Y-%m-%d %H:%M:%S} to {end:%Y-%m-%d %H:%M:%S} UTC** '
        f'({(end-start).total_seconds()/3600:.2f} hours between first and last completion; '
        'this excludes the first encoding before its completion timestamp). Configured cooldown: **120 s**.',
        '- Calculations below are recomputed from `results.csv`; input experiment files are not modified.', '',
        '## Reading the plots and tables', '',
        '- **Energy:** whole-process CPU-package RAPL energy (`rapl_package_energy_j`), '
        'including metric calculation and profiling overhead. It is not wall-plug energy. '
        'Parent and child stage energies are not added together.',
        '- Each energy figure shows the **mean joules ± 95% CI** on the left and the '
        '**paired percentage change ± 95% CI** on the right. Negative change means less energy.',
        '- Every variant is paired with the **same parameter, sequence and block** reference. '
        '`change (%) = 100 × (variant energy / reference energy − 1)`, then the three changes are averaged. '
        'This is not necessarily the percentage difference between the two plotted mean joule values.',
        '- Confidence intervals use **Student t with 2 degrees of freedom**: '
        '`mean ± 4.30265273 × sample standard deviation / sqrt(3)`. '
        'They are exploratory, unadjusted intervals; the many comparisons have no multiplicity correction. '
        'An interval crossing zero does not establish an energy change. An interval excluding zero is not a '
        'family-wise significance claim.',
        '- **PSNR:** each PSNR figure has geometry point-to-point PSNR on the left and separate '
        'Y/U/V colour PSNR on the right. Higher is better. All repeated quality results within a cell '
        'are identical, so repetition-based PSNR intervals have zero width. This does not imply zero '
        'uncertainty for other frames or sequences.',
        '- `psnr_p2plane` is zero in every run and is not treated as a usable quality result.',
        '- The x-axis displays all nine tested levels with **equal categorical spacing**. '
        'Horizontal distances do not represent numerical parameter distances. Dotted vertical lines mark references. '
        'PSNR scales are fixed across the four parameter plots within each sequence; geometry and colour use separate scales.',
        '- Tables report energy as **mean ± CI half-width**, paired energy change as '
        '**mean [CI lower; CI upper]**, and PSNR as mean dB. U/V values are in the downloadable summary CSV. '
        'Bitrate change is supplied to help interpret energy/quality tradeoffs.', '',
        '## Main findings', '',
        '| Comparison with its own reference | longdress: paired energy change, 95% CI | soldier: paired energy change, 95% CI | Interpretation |',
        '|---|---:|---:|---|',
    ]
    comparisons = [
        ('nnNormalEstimation', 6, 'k = 6', 'Lower mean energy with little geometry/Y PSNR change; the soldier interval crosses zero.'),
        ('nnNormalEstimation', 64, 'k = 64', 'Clear energy increase in both sequences, without a corresponding mean geometry/Y quality improvement.'),
        ('iterationCountRefineSegmentation', 50, '50 refinement iterations', 'Small total-energy increase; the longdress interval crosses zero.'),
        ('geometryQP', 38, 'Geometry QP = 38', 'Lower energy in both sequences, accompanied by substantial geometry quality loss.'),
        ('attributeQP', 48, 'Attribute QP = 48', 'Large colour quality loss; the soldier energy interval crosses zero.'),
    ]
    for p, v, title, meaning in comparisons:
        lines.append(f'| {title} | {change_text(cell(p,"longdress",v))} | {change_text(cell(p,"soldier",v))} | {meaning} |')
    lines += ['',
        '**Neighbour count is the most promising place for further fixed-quality investigation.** '
        'k = 5–8 has lower mean energy than k = 16 in both sequences, but several intervals are wide. '
        'For k = 6, geometry/Y changes are small, while U/V can move more; inspect all colour components '
        'before declaring quality unchanged. This dataset alone does not establish a universal optimal k.', '',
        '**QP changes trade quality for energy.** A lower QP generally raises quality and costs energy. '
        'At high attribute QP, soldier loses considerable colour quality with little demonstrated energy benefit. '
        'Energy curves are not perfectly monotonic; small reversals can fall within repetition variability.', '',
        '**Refinement iterations have a weaker effect on whole-process energy.** '
        'The modest energy changes and wide intervals do not support choosing a universally best iteration count.', '',
    ]
    descriptions = {
        'iterationCountRefineSegmentation': 'The mean energy curve changes much less than those for k or QP. '
            'Do not treat the lowest individual point as an established optimum. Quality changes are modest but are not exactly zero.',
        'nnNormalEstimation': 'Increasing k beyond 16 raises mean energy strongly. '
            'The lower-k settings are candidates for further investigation, with repetition variability and all Y/U/V components considered.',
        'geometryQP': 'Higher geometry QP lowers geometric PSNR clearly. The largest QP levels reduce energy, '
            'but represent a different reconstruction-quality operating point.',
        'attributeQP': 'Geometry PSNR is unchanged throughout this sweep. Colour PSNR decreases as attribute QP increases. '
            'Energy savings at the highest QPs must be weighed against the colour-quality loss.',
    }
    for parameter, label in PARAMETERS.items():
        reference = manifest['baseline'][parameter]
        lines += [f'## {label}', '', f'Parameter: `{parameter}`. Reference: **{reference}**. '
                  'Each point is the mean of three executions for the named sequence.', '']
        for sequence in SEQUENCES:
            rows = [r for r in summaries if r['parameter'] == parameter and r['sequence'] == sequence]
            stem = f'{sequence}_{parameter}'
            lines += [f'### {sequence}', '',
                f'![{sequence}: energy versus {parameter}](../figures/native_substage_two_sequences_v1_analysis/{stem}_energy.png)', '',
                f'![{sequence}: PSNR versus {parameter}](../figures/native_substage_two_sequences_v1_analysis/{stem}_psnr.png)', '',
                '| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |',
                '|---:|---:|---:|---:|---:|---:|---:|---:|']
            for r in rows:
                value = str(r['parameter_value']) + (' (ref.)' if r['is_reference'] else '')
                lines.append(f"| {value} | {r['mean_rapl_package_energy_j']:.2f} ± {r['ci95_rapl_package_energy_j']:.2f} "
                    f"| {change_text(r)} | {r['mean_psnr_p2point']:.3f} | {r['change_psnr_p2point']:+.3f} "
                    f"| {r['mean_psnr_y']:.3f} | {r['change_psnr_y']:+.3f} | {r['bitrate_change_pct']:+.2f} |")
            lower, upper = rows[0], rows[-1]
            lines += ['', descriptions[parameter], '',
                f"Endpoint comparison to the reference: value **{lower['parameter_value']}** gives "
                f"{lower['energy_change_pct']:+.2f}% energy, {lower['change_psnr_p2point']:+.3f} dB geometry "
                f"and {lower['change_psnr_y']:+.3f} dB Y. Value **{upper['parameter_value']}** gives "
                f"{upper['energy_change_pct']:+.2f}% energy, {upper['change_psnr_p2point']:+.3f} dB geometry "
                f"and {upper['change_psnr_y']:+.3f} dB Y. Consult the intervals above before interpreting small energy changes.", '']
    lines += ['## Power and measurement credibility', '',
              'Average whole-process power was independently recalculated as energy divided by wall-clock seconds:', '',
              '| Sequence | Minimum (W) | Median (W) | Maximum (W) |', '|---|---:|---:|---:|']
    for sequence in SEQUENCES:
        powers = [float(r['rapl_package_energy_j'])/float(r['process_wall_s_including_metrics']) for r in runs if r['sequence']==sequence]
        lines.append(f'| {sequence} | {min(powers):.2f} | {stats.median(powers):.2f} | {max(powers):.2f} |')
    lines += ['',
        'These ranges are physically plausible for this one-thread laptop-CPU experiment, but plausibility '
        'alone does not validate absolute energy accuracy. Energy variation remains visible in the confidence '
        'intervals. There is no independent wattmeter validation in these files, and no per-run environmental '
        'telemetry in this campaign to identify thermal or background-load effects.', '',
        'The saved native stage records have the following statuses:', '',
        '| Status | Records | Interpretation |', '|---|---:|---|']
    meanings = {'ok':'Accepted direct package-energy interval.',
                'estimated':'HM child energy and CPU allocated using sampled timing; not independent direct function measurements.',
                'short_intervals_unreliable':'One or more constituent patch-child intervals are below the reliability threshold; accepted energy is empty.',
                'short_interval_unreliable':'Individual parent interval is below the reliability threshold; accepted energy is empty.'}
    for status, count in sorted(status_counts.items()):
        lines.append(f'| `{status}` | {count} | {meanings.get(status,"Inspect the raw record.")} |')
    lines += ['',
        'The parameter energy/PSNR figures use direct **whole-process** energy, so they do not depend on accepting unreliable '
        'short-stage values or summing estimated children. HM children summing to their parent is true '
        'by allocation and does not independently verify their energy attribution. All parent/child raw records remain in the source folder.', '',
        '## Scope of conclusions', '',
        '- Two fixed frames, one machine, three repetitions: no claim of generalisation to all content or hardware.',
        '- Values within a parameter sweep change one factor at a time; this does not test interactions between parameters.',
        '- Each sweep uses its own block-matched reference. Do not merge references from different sweeps or '
        'mix these absolute joules with older campaigns.',
        '- Narrow or zero PSNR intervals reflect deterministic reconstruction for a fixed input, not universal quality certainty.',
        '- With three energy samples, a single unusual run can widen an interval substantially. '
        'No run was removed as an outlier and no values were clipped or rescaled.', '',
        '## Sources and reproduction', '',
        '- [Raw per-run results](../data/native_substage_two_sequences_v1/results.csv)',
        '- [Native parent/sub-stage results](../data/native_substage_two_sequences_v1/stage_energy.csv)',
        '- [Plan](../data/native_substage_two_sequences_v1/plan.csv) and [manifest](../data/native_substage_two_sequences_v1/manifest.json)',
        '- [Recomputed means, confidence intervals, PSNR Y/U/V and paired changes](../results/native_substage_two_sequences_v1_analysis_summary.csv)',
        '- [Generator](../analysis/analyse_native_two_sequences.py)', '',
        'With Matplotlib installed:', '', '```sh', 'python analysis/analyse_native_two_sequences.py', '```', '',
        'Input provenance (SHA-256 of raw run results):', '',
        '`' + hashlib.sha256((DATA/'results.csv').read_bytes()).hexdigest() + '`', '']
    REPORT.write_text('\n'.join(lines), encoding='utf-8')


def main():
    previous_report = REPORT.read_text(encoding='utf-8') if REPORT.exists() else None
    runs, stages, manifest = load()
    summaries = calculate(runs, manifest)
    stage_summary = calculate_stages(runs, stages)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)
    with STAGE_SUMMARY.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(stage_summary[0]))
        writer.writeheader(); writer.writerows(stage_summary)
    figures(summaries, manifest)
    stage_figures(stage_summary, manifest)
    if previous_report is None:
        report(runs, stages, manifest, summaries)
        previous_report = REPORT.read_text(encoding='utf-8')
    REPORT.write_text(update_stage_section(previous_report, stage_section(stage_summary, manifest)), encoding='utf-8')
    print(f'Validated {len(runs)} runs and {len(summaries)} complete cells.')
    print(f'Generated 16 parameter PNGs and 16 stage PNGs, two summary CSVs, and updated {REPORT.relative_to(ROOT)}.')


if __name__ == '__main__':
    main()
