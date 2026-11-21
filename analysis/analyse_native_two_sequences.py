#!/usr/bin/env python3
"""Reproduce the two-sequence Markdown analysis and exactly 16 PNG figures.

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
        '**16 figures**: 2 features × 4 parameters × 2 sequences. Each curve contains all **9 tested values**. '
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
        'The figures use direct **whole-process** energy, so they do not depend on accepting unreliable '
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
    runs, stages, manifest = load()
    summaries = calculate(runs, manifest)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    with SUMMARY.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)
    figures(summaries, manifest)
    report(runs, stages, manifest, summaries)
    print(f'Validated {len(runs)} runs and {len(summaries)} complete cells.')
    print(f'Generated 16 PNG figures, {SUMMARY.relative_to(ROOT)} and {REPORT.relative_to(ROOT)}.')


if __name__ == '__main__':
    main()
