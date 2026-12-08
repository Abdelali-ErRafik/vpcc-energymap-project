# Native V-PCC sweep: energy and PSNR for longdress and soldier

Analysis of **`data/native_substage_two_sequences_v1/`**. **16 parameter energy/PSNR figures**: 2 features × 4 parameters × 2 sequences. Each curve contains all **9 tested values**. Sequences are analysed separately; no averaging between longdress and soldier.

## Dataset and verification

- **216/216 successful encodings**, 216 unique run IDs, matching the saved plan.
- **72 parameter/value/sequence combinations**, each measured in three blocks: 4 parameters × 9 values × 2 sequences × 3 repetitions.
- All 216 rows report successful parameter validation, hardware energy available, profiling enabled, and one encoder thread. The one-parameter-at-a-time settings were independently checked from the run table.
- Fixed frames: **longdress 1300** and **soldier 690**. These are single-frame experiments, not full-sequence encodings.
- Lossy r3-based reference: **10 refinement iterations, k = 16, geometry QP = 24, attribute QP = 32**, occupancy precision 4. Other controlled parameters remain at this reference when one parameter changes.
- Result completion timestamps: **2026-11-21 00:19:37 to 2026-11-21 10:25:54 UTC** (10.10 hours between first and last completion; this excludes the first encoding before its completion timestamp). Configured cooldown: **120 s**.
- Calculations below are recomputed from `results.csv`; input experiment files are not modified.

## Reading the plots and tables

- **Energy:** whole-process CPU-package RAPL energy (`rapl_package_energy_j`), including metric calculation and profiling overhead. It is not wall-plug energy. Parent and child stage energies are not added together.
- Each energy figure shows the **mean joules ± 95% CI** on the left and the **paired percentage change ± 95% CI** on the right. Negative change means less energy.
- Every variant is paired with the **same parameter, sequence and block** reference. `change (%) = 100 × (variant energy / reference energy − 1)`, then the three changes are averaged. This is not necessarily the percentage difference between the two plotted mean joule values.
- Confidence intervals use **Student t with 2 degrees of freedom**: `mean ± 4.30265273 × sample standard deviation / sqrt(3)`. They are exploratory, unadjusted intervals; the many comparisons have no multiplicity correction. An interval crossing zero does not establish an energy change. An interval excluding zero is not a family-wise significance claim.
- **PSNR:** each PSNR figure has geometry point-to-point PSNR on the left and separate Y/U/V colour PSNR on the right. Higher is better. All repeated quality results within a cell are identical, so repetition-based PSNR intervals have zero width. This does not imply zero uncertainty for other frames or sequences.
- `psnr_p2plane` is zero in every run and is not treated as a usable quality result.
- The x-axis displays all nine tested levels with **equal categorical spacing**. Horizontal distances do not represent numerical parameter distances. Dotted vertical lines mark references. PSNR scales are fixed across the four parameter plots within each sequence; geometry and colour use separate scales.
- Tables report energy as **mean ± CI half-width**, paired energy change as **mean [CI lower; CI upper]**, and PSNR as mean dB. U/V values are in the downloadable summary CSV. Bitrate change is supplied to help interpret energy/quality tradeoffs.

## Main findings

| Comparison with its own reference | longdress: paired energy change, 95% CI | soldier: paired energy change, 95% CI | Interpretation |
|---|---:|---:|---|
| k = 6 | -5.38% [-6.58; -4.18] | -3.83% [-10.36; +2.70] | Lower mean energy with little geometry/Y PSNR change; the soldier interval crosses zero. |
| k = 64 | +24.39% [+13.28; +35.50] | +27.43% [+21.17; +33.69] | Clear energy increase in both sequences, without a corresponding mean geometry/Y quality improvement. |
| 50 refinement iterations | +1.46% [-2.29; +5.20] | +4.13% [+0.89; +7.37] | Small total-energy increase; the longdress interval crosses zero. |
| Geometry QP = 38 | -12.17% [-14.80; -9.53] | -11.27% [-12.47; -10.08] | Lower energy in both sequences, accompanied by substantial geometry quality loss. |
| Attribute QP = 48 | -4.22% [-7.75; -0.69] | -1.42% [-8.01; +5.17] | Large colour quality loss; the soldier energy interval crosses zero. |

**Neighbour count is the most promising place for further fixed-quality investigation.** k = 5–8 has lower mean energy than k = 16 in both sequences, but several intervals are wide. For k = 6, geometry/Y changes are small, while U/V can move more; inspect all colour components before declaring quality unchanged. This dataset alone does not establish a universal optimal k.

**QP changes trade quality for energy.** A lower QP generally raises quality and costs energy. At high attribute QP, soldier loses considerable colour quality with little demonstrated energy benefit. Energy curves are not perfectly monotonic; small reversals can fall within repetition variability.

**Refinement iterations have a weaker effect on whole-process energy.** The modest energy changes and wide intervals do not support choosing a universally best iteration count.

## Refinement iterations

Parameter: `iterationCountRefineSegmentation`. Reference: **10**. Each point is the mean of three executions for the named sequence.

### longdress

![longdress: energy versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/longdress_iterationCountRefineSegmentation_energy.png)

![longdress: PSNR versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/longdress_iterationCountRefineSegmentation_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 508.70 ± 31.07 | -2.09% [-6.05; +1.88] | 69.537 | +0.146 | 32.180 | +0.111 | +6.25 |
| 2 | 508.02 ± 18.31 | -2.20% [-6.28; +1.88] | 69.478 | +0.086 | 32.110 | +0.042 | +2.61 |
| 4 | 522.66 ± 18.14 | +0.62% [-3.58; +4.81] | 69.450 | +0.059 | 32.125 | +0.057 | +1.48 |
| 5 | 517.91 ± 15.85 | -0.31% [-2.12; +1.51] | 69.415 | +0.024 | 32.074 | +0.005 | +0.90 |
| 10 (ref.) | 519.49 ± 10.88 | +0.00% [+0.00; +0.00] | 69.391 | +0.000 | 32.069 | +0.000 | +0.00 |
| 20 | 517.62 ± 20.08 | -0.36% [-2.43; +1.71] | 69.380 | -0.011 | 32.030 | -0.038 | -0.82 |
| 25 | 519.91 ± 7.67 | +0.08% [-0.55; +0.71] | 69.360 | -0.032 | 32.047 | -0.022 | -0.76 |
| 35 | 524.73 ± 20.31 | +1.01% [-1.80; +3.82] | 69.402 | +0.011 | 32.051 | -0.018 | -0.43 |
| 50 | 527.04 ± 19.40 | +1.46% [-2.29; +5.20] | 69.368 | -0.023 | 32.027 | -0.042 | -0.88 |

The mean energy curve changes much less than those for k or QP. Do not treat the lowest individual point as an established optimum. Quality changes are modest but are not exactly zero.

Endpoint comparison to the reference: value **1** gives -2.09% energy, +0.146 dB geometry and +0.111 dB Y. Value **50** gives +1.46% energy, -0.023 dB geometry and -0.042 dB Y. Consult the intervals above before interpreting small energy changes.

### soldier

![soldier: energy versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/soldier_iterationCountRefineSegmentation_energy.png)

![soldier: PSNR versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/soldier_iterationCountRefineSegmentation_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 662.55 ± 71.94 | -1.66% [-3.74; +0.42] | 69.355 | +0.187 | 34.988 | +0.284 | +8.95 |
| 2 | 651.54 ± 30.51 | -3.24% [-7.64; +1.16] | 69.245 | +0.077 | 34.900 | +0.196 | +4.72 |
| 4 | 656.19 ± 30.41 | -2.55% [-6.62; +1.52] | 69.187 | +0.019 | 34.792 | +0.089 | +1.03 |
| 5 | 668.61 ± 49.42 | -0.73% [-3.56; +2.10] | 69.182 | +0.014 | 34.764 | +0.060 | +1.07 |
| 10 (ref.) | 673.63 ± 59.84 | +0.00% [+0.00; +0.00] | 69.168 | +0.000 | 34.704 | +0.000 | +0.00 |
| 20 | 671.55 ± 37.08 | -0.28% [-3.63; +3.07] | 69.140 | -0.028 | 34.676 | -0.028 | -0.75 |
| 25 | 689.11 ± 75.78 | +2.28% [-0.12; +4.68] | 69.152 | -0.016 | 34.672 | -0.032 | -0.99 |
| 35 | 691.58 ± 34.27 | +2.71% [-1.94; +7.36] | 69.090 | -0.078 | 34.645 | -0.059 | -1.39 |
| 50 | 701.64 ± 83.50 | +4.13% [+0.89; +7.37] | 69.154 | -0.014 | 34.630 | -0.074 | -1.33 |

The mean energy curve changes much less than those for k or QP. Do not treat the lowest individual point as an established optimum. Quality changes are modest but are not exactly zero.

Endpoint comparison to the reference: value **1** gives -1.66% energy, +0.187 dB geometry and +0.284 dB Y. Value **50** gives +4.13% energy, -0.014 dB geometry and -0.074 dB Y. Consult the intervals above before interpreting small energy changes.

## Normal-estimation neighbours (k)

Parameter: `nnNormalEstimation`. Reference: **16**. Each point is the mean of three executions for the named sequence.

### longdress

![longdress: energy versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/longdress_nnNormalEstimation_energy.png)

![longdress: PSNR versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/longdress_nnNormalEstimation_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 498.40 ± 22.62 | -5.87% [-13.04; +1.31] | 69.402 | +0.011 | 32.123 | +0.054 | +2.07 |
| 6 | 501.32 ± 47.76 | -5.38% [-6.58; -4.18] | 69.433 | +0.041 | 32.145 | +0.076 | +2.22 |
| 7 | 497.65 ± 20.05 | -5.93% [-19.52; +7.66] | 69.365 | -0.026 | 32.091 | +0.023 | +0.96 |
| 8 | 498.77 ± 9.66 | -5.78% [-14.11; +2.55] | 69.389 | -0.003 | 32.066 | -0.003 | +0.73 |
| 16 (ref.) | 529.90 ± 57.10 | +0.00% [+0.00; +0.00] | 69.391 | +0.000 | 32.069 | +0.000 | +0.00 |
| 32 | 559.12 ± 19.81 | +5.62% [-3.63; +14.87] | 69.387 | -0.004 | 32.053 | -0.015 | -0.65 |
| 40 | 586.19 ± 10.61 | +10.76% [-1.56; +23.08] | 69.358 | -0.033 | 32.087 | +0.019 | -0.17 |
| 48 | 600.35 ± 21.74 | +13.48% [-2.58; +29.54] | 69.348 | -0.043 | 32.053 | -0.016 | -0.61 |
| 64 | 658.47 ± 18.35 | +24.39% [+13.28; +35.50] | 69.329 | -0.062 | 32.038 | -0.031 | -0.35 |

Increasing k beyond 16 raises mean energy strongly. The lower-k settings are candidates for further investigation, with repetition variability and all Y/U/V components considered.

Endpoint comparison to the reference: value **5** gives -5.87% energy, +0.011 dB geometry and +0.054 dB Y. Value **64** gives +24.39% energy, -0.062 dB geometry and -0.031 dB Y. Consult the intervals above before interpreting small energy changes.

### soldier

![soldier: energy versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/soldier_nnNormalEstimation_energy.png)

![soldier: PSNR versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/soldier_nnNormalEstimation_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 625.90 ± 12.98 | -3.93% [-7.98; +0.13] | 69.164 | -0.003 | 34.737 | +0.033 | +2.96 |
| 6 | 626.41 ± 14.00 | -3.83% [-10.36; +2.70] | 69.285 | +0.118 | 34.796 | +0.092 | +2.12 |
| 7 | 629.76 ± 21.79 | -3.32% [-10.65; +4.02] | 69.173 | +0.005 | 34.727 | +0.023 | +1.24 |
| 8 | 626.29 ± 11.20 | -3.87% [-7.28; -0.45] | 69.160 | -0.008 | 34.669 | -0.035 | +1.15 |
| 16 (ref.) | 651.60 ± 30.50 | +0.00% [+0.00; +0.00] | 69.168 | +0.000 | 34.704 | +0.000 | +0.00 |
| 32 | 704.05 ± 29.16 | +8.05% [+6.98; +9.12] | 69.102 | -0.065 | 34.676 | -0.028 | -0.66 |
| 40 | 731.18 ± 32.69 | +12.26% [+2.87; +21.64] | 69.132 | -0.036 | 34.693 | -0.011 | -0.60 |
| 48 | 767.56 ± 34.25 | +17.82% [+11.42; +24.21] | 69.142 | -0.026 | 34.687 | -0.017 | -0.96 |
| 64 | 830.31 ± 51.70 | +27.43% [+21.17; +33.69] | 69.129 | -0.039 | 34.690 | -0.014 | -0.33 |

Increasing k beyond 16 raises mean energy strongly. The lower-k settings are candidates for further investigation, with repetition variability and all Y/U/V components considered.

Endpoint comparison to the reference: value **5** gives -3.93% energy, -0.003 dB geometry and +0.033 dB Y. Value **64** gives +27.43% energy, -0.039 dB geometry and -0.014 dB Y. Consult the intervals above before interpreting small energy changes.

## Geometry QP

Parameter: `geometryQP`. Reference: **24**. Each point is the mean of three executions for the named sequence.

### longdress

![longdress: energy versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/longdress_geometryQP_energy.png)

![longdress: PSNR versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/longdress_geometryQP_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 566.12 ± 11.64 | +8.02% [+5.75; +10.28] | 72.607 | +3.216 | 32.654 | +0.586 | +49.02 |
| 12 | 563.74 ± 11.36 | +7.57% [+3.60; +11.54] | 72.215 | +2.823 | 32.595 | +0.526 | +36.48 |
| 14 | 543.28 ± 19.49 | +3.66% [-1.16; +8.49] | 71.732 | +2.341 | 32.520 | +0.451 | +23.22 |
| 16 | 549.38 ± 15.06 | +4.82% [+1.35; +8.30] | 71.478 | +2.087 | 32.507 | +0.438 | +17.64 |
| 24 (ref.) | 524.12 ± 10.00 | +0.00% [+0.00; +0.00] | 69.391 | +0.000 | 32.069 | +0.000 | +0.00 |
| 32 | 497.69 ± 8.50 | -5.04% [-8.35; -1.73] | 66.262 | -3.130 | 31.415 | -0.653 | -8.12 |
| 34 | 489.71 ± 5.47 | -6.56% [-8.57; -4.55] | 65.405 | -3.987 | 31.199 | -0.870 | -9.96 |
| 36 | 485.92 ± 12.30 | -7.28% [-11.38; -3.18] | 64.393 | -4.999 | 30.946 | -1.123 | -11.05 |
| 38 | 460.33 ± 6.76 | -12.17% [-14.80; -9.53] | 62.910 | -6.481 | 30.720 | -1.349 | -12.67 |

Higher geometry QP lowers geometric PSNR clearly. The largest QP levels reduce energy, but represent a different reconstruction-quality operating point.

Endpoint comparison to the reference: value **10** gives +8.02% energy, +3.216 dB geometry and +0.586 dB Y. Value **38** gives -12.17% energy, -6.481 dB geometry and -1.349 dB Y. Consult the intervals above before interpreting small energy changes.

### soldier

![soldier: energy versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/soldier_geometryQP_energy.png)

![soldier: PSNR versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/soldier_geometryQP_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | 736.70 ± 76.66 | +12.41% [+3.41; +21.41] | 72.491 | +3.323 | 34.977 | +0.273 | +93.00 |
| 12 | 711.88 ± 48.14 | +8.63% [+4.06; +13.21] | 72.064 | +2.896 | 34.959 | +0.255 | +70.52 |
| 14 | 694.34 ± 52.04 | +5.96% [+0.53; +11.38] | 71.608 | +2.440 | 34.921 | +0.217 | +44.24 |
| 16 | 709.90 ± 90.22 | +8.31% [-2.65; +19.28] | 71.281 | +2.113 | 34.924 | +0.220 | +34.25 |
| 24 (ref.) | 655.23 ± 16.73 | +0.00% [+0.00; +0.00] | 69.168 | +0.000 | 34.704 | +0.000 | +0.00 |
| 32 | 640.16 ± 67.41 | -2.32% [-10.46; +5.83] | 65.960 | -3.208 | 34.254 | -0.450 | -13.28 |
| 34 | 628.84 ± 74.92 | -4.05% [-13.10; +5.00] | 65.057 | -4.111 | 34.048 | -0.656 | -14.98 |
| 36 | 604.49 ± 41.46 | -7.75% [-12.26; -3.24] | 63.813 | -5.354 | 33.855 | -0.849 | -16.64 |
| 38 | 581.34 ± 9.75 | -11.27% [-12.47; -10.08] | 62.496 | -6.672 | 33.604 | -1.099 | -18.57 |

Higher geometry QP lowers geometric PSNR clearly. The largest QP levels reduce energy, but represent a different reconstruction-quality operating point.

Endpoint comparison to the reference: value **10** gives +12.41% energy, +3.323 dB geometry and +0.273 dB Y. Value **38** gives -11.27% energy, -6.672 dB geometry and -1.099 dB Y. Consult the intervals above before interpreting small energy changes.

## Attribute QP

Parameter: `attributeQP`. Reference: **32**. Each point is the mean of three executions for the named sequence.

### longdress

![longdress: energy versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/longdress_attributeQP_energy.png)

![longdress: PSNR versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/longdress_attributeQP_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 632.33 ± 14.56 | +20.50% [+15.81; +25.19] | 69.391 | +0.000 | 37.266 | +5.198 | +436.90 |
| 18 | 615.13 ± 17.70 | +17.22% [+12.00; +22.45] | 69.391 | +0.000 | 37.007 | +4.939 | +353.56 |
| 20 | 602.41 ± 16.97 | +14.79% [+13.60; +15.98] | 69.391 | +0.000 | 36.628 | +4.560 | +274.90 |
| 22 | 584.24 ± 6.03 | +11.34% [+8.27; +14.40] | 69.391 | +0.000 | 36.151 | +4.082 | +207.88 |
| 32 (ref.) | 524.78 ± 9.46 | +0.00% [+0.00; +0.00] | 69.391 | +0.000 | 32.069 | +0.000 | +0.00 |
| 42 | 499.64 ± 13.90 | -4.78% [-9.04; -0.53] | 69.391 | +0.000 | 27.289 | -4.780 | -59.87 |
| 44 | 496.21 ± 5.89 | -5.44% [-8.00; -2.88] | 69.391 | +0.000 | 26.350 | -5.719 | -65.21 |
| 46 | 504.04 ± 18.58 | -3.95% [-7.67; -0.23] | 69.391 | +0.000 | 25.510 | -6.558 | -69.96 |
| 48 | 502.62 ± 10.17 | -4.22% [-7.75; -0.69] | 69.391 | +0.000 | 24.627 | -7.441 | -73.69 |

Geometry PSNR is unchanged throughout this sweep. Colour PSNR decreases as attribute QP increases. Energy savings at the highest QPs must be weighed against the colour-quality loss.

Endpoint comparison to the reference: value **16** gives +20.50% energy, +0.000 dB geometry and +5.198 dB Y. Value **48** gives -4.22% energy, +0.000 dB geometry and -7.441 dB Y. Consult the intervals above before interpreting small energy changes.

### soldier

![soldier: energy versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/soldier_attributeQP_energy.png)

![soldier: PSNR versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/soldier_attributeQP_psnr.png)

| Value | Energy (J), mean ± 95% CI | Paired energy change (%), mean [95% CI] | Geometry PSNR (dB) | Δ geometry (dB) | Y PSNR (dB) | Δ Y (dB) | Bitrate change (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 16 | 751.84 ± 30.42 | +14.55% [+4.97; +24.13] | 69.168 | +0.000 | 40.996 | +6.292 | +394.16 |
| 18 | 727.53 ± 20.67 | +10.85% [+2.02; +19.68] | 69.168 | +0.000 | 40.516 | +5.812 | +303.68 |
| 20 | 725.29 ± 23.00 | +10.48% [+6.25; +14.71] | 69.168 | +0.000 | 39.907 | +5.203 | +223.94 |
| 22 | 701.99 ± 6.58 | +6.94% [+1.20; +12.68] | 69.168 | +0.000 | 39.196 | +4.492 | +161.03 |
| 32 (ref.) | 656.67 ± 41.56 | +0.00% [+0.00; +0.00] | 69.168 | +0.000 | 34.704 | +0.000 | +0.00 |
| 42 | 649.82 ± 14.24 | -0.99% [-8.47; +6.48] | 69.168 | +0.000 | 29.786 | -4.918 | -49.26 |
| 44 | 644.37 ± 20.91 | -1.83% [-9.54; +5.89] | 69.168 | +0.000 | 28.884 | -5.820 | -53.67 |
| 46 | 643.20 ± 28.36 | -2.04% [-4.87; +0.79] | 69.168 | +0.000 | 28.043 | -6.661 | -56.88 |
| 48 | 647.05 ± 3.16 | -1.42% [-8.01; +5.17] | 69.168 | +0.000 | 27.221 | -7.483 | -59.42 |

Geometry PSNR is unchanged throughout this sweep. Colour PSNR decreases as attribute QP increases. Energy savings at the highest QPs must be weighed against the colour-quality loss.

Endpoint comparison to the reference: value **16** gives +14.55% energy, +0.000 dB geometry and +6.292 dB Y. Value **48** gives -1.42% energy, +0.000 dB geometry and -7.483 dB Y. Consult the intervals above before interpreting small energy changes.

<!-- native-stage-analysis:start -->
## Energy and time by stage and sub-stage

This section adds **16 figures** to the original 16 energy/PSNR figures: **8 reference breakdowns** (four hierarchy groups × two sequences), plus **8 parameter-dependent hierarchy figures** (four parameters × two sequences). Every new figure includes both energy and wall-clock time.

**Reference selection:** the breakdowns use only the three k = 16 reference runs from the `nnNormalEstimation` sweep for each sequence. All have 10 refinement iterations, geometry QP 24 and attribute QP 32. References from other sweeps are not pooled. The parameter-dependent figures use all 216 runs, grouped into homogeneous cells of three repetitions.

**Measurement interpretation:** solid energy bars/curves are accepted direct RAPL measurements. Hatched energy bars and dashed energy curves are HM estimates. Unreliable or partially accepted energy cells are left unavailable; they are never replaced by zero or by their raw rejected energy. Timing remains visible for every stage. The time plotted is elapsed wall time, not CPU time.

Reference error bars and table ± values are exploratory 95% Student-t intervals across three runs. Parameter-dependent hierarchy plots show means without CI bars to keep the lines readable; all CI half-widths and accepted sample counts are in the [stage-analysis CSV](../results/native_substage_two_sequences_v1_stage_analysis.csv). Their vertical axes are logarithmic so millisecond operations and long stages remain visible. Their horizontal axes use equal spacing for the nine tested values.

**Avoid double counting:** the pipeline overview contains the ten native parent measurements, including the separate geometry, attribute and occupancy encoding operations. The three detailed breakdowns are children inside their parents; do not add both levels. Uninstrumented work, such as metric calculation, explains part of the difference between the parent-stage total and the separately measured whole process.

### longdress: reference breakdowns

#### Pipeline stages

![longdress: Pipeline stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_longdress_stages_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Patch generation | 100.8241 ± 19.7629 | 8.6923 ± 0.3947 | Direct RAPL; 3/3 |
| Patch packing | Unavailable | 0.009450 ± 0.000095 | Unreliable interval(s); 0/3 |
| Occupancy-map generation | Unavailable | 0.002887 ± 0.000088 | Unreliable interval(s); 0/3 |
| Occupancy-video generation | Unavailable | 0.000893 ± 0.000014 | Unreliable interval(s); 0/3 |
| Occupancy encoding | 1.8471 ± 0.1136 | 0.1557 ± 0.0019 | Direct RAPL; 3/3 |
| Geometry-image generation | 3.4695 ± 0.7296 | 0.2958 ± 0.0073 | Direct RAPL; 3/3 |
| Geometry encoding | 161.3153 ± 10.6284 | 12.4697 ± 0.0214 | Direct RAPL; 3/3 |
| Point-cloud reconstruction | 0.7858 ± 0.1156 | 0.0659 ± 0.0012 | Direct RAPL; 3/3 |
| Attribute-image generation | 14.2702 ± 1.1824 | 1.2094 ± 0.0182 | Direct RAPL; 3/3 |
| Attribute encoding | 149.0172 ± 16.2665 | 11.9564 ± 0.0267 | Direct RAPL; 3/3 |

#### Patch generation: sub-stages

![longdress: Patch generation: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_longdress_patch_generation_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Spatial preparation | Unavailable | 1.2214 ± 0.0191 | Unreliable interval(s); 0/3 |
| Normal estimation | 53.2056 ± 13.5371 | 4.9211 ± 0.3136 | Direct RAPL; 3/3 |
| Segmentation + refinement | 10.9799 ± 2.0766 | 1.0943 ± 0.0276 | Direct RAPL; 3/3 |
| Connected components | Unavailable | 0.0748 ± 0.0019 | Unreliable interval(s); 0/3 |
| Patch construction + finalization | Unavailable | 1.3807 ± 0.0371 | Unreliable interval(s); 0/3 |

Parent measured separately: **100.824 J** and **8.6923 s**. Child wall times sum to **8.6923 s**.

Three child energy values remain unavailable because their accumulated work contains short individual intervals. A long total duration does not by itself make those individual energy differences reliable.

#### Geometry encoding: sub-stages

![longdress: Geometry encoding: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_longdress_geometry_video_encoding_d0_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Preparation + finalization | 0.8316 ± 0.0463 | 0.0823 ± 0.0013 | HM estimate; 3/3 |
| Prediction + mode decisions | 103.8483 ± 7.2790 | 8.0421 ± 0.0459 | HM estimate; 3/3 |
| Transform + quantization + reconstruction | 56.0032 ± 3.3728 | 4.2899 ± 0.0674 | HM estimate; 3/3 |
| Final entropy coding | 0.0307 ± 0.0023 | 0.002961 ± 0.000082 | HM estimate; 3/3 |
| Reconstruction filtering | 0.6014 ± 0.0494 | 0.0525 ± 0.0005 | HM estimate; 3/3 |

Parent measured separately: **161.315 J** and **12.4697 s**. Child wall times sum to **12.4697 s**.

HM child energy sums to the parent by the allocation method. That agreement is not an independent validation of function-level energy.

#### Attribute encoding: sub-stages

![longdress: Attribute encoding: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_longdress_attribute_video_encoding_t0_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Preparation + finalization | 3.4845 ± 1.8530 | 0.2483 ± 0.0239 | HM estimate; 3/3 |
| Prediction + mode decisions | 95.1756 ± 11.8626 | 7.6545 ± 0.0263 | HM estimate; 3/3 |
| Transform + quantization + reconstruction | 49.1805 ± 5.3889 | 3.9813 ± 0.0413 | HM estimate; 3/3 |
| Final entropy coding | 0.1438 ± 0.1676 | 0.009732 ± 0.001393 | HM estimate; 3/3 |
| Reconstruction filtering | 1.0329 ± 1.5410 | 0.0626 ± 0.0162 | HM estimate; 3/3 |

Parent measured separately: **149.017 J** and **11.9564 s**. Child wall times sum to **11.9564 s**.

HM child energy sums to the parent by the allocation method. That agreement is not an independent validation of function-level energy.

### longdress: stage responses to each parameter

In each figure, the top row shows the ten native parent stages. The next rows show the five children of patch generation, geometry encoding and attribute encoding, respectively. Colours identify matching operations in the energy and time columns; dotted vertical lines mark references.

#### Refinement iterations

![longdress: stage and sub-stage energy/time versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/longdress_iterationCountRefineSegmentation_stage_energy_time.png)

#### Normal-estimation neighbours (k)

![longdress: stage and sub-stage energy/time versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/longdress_nnNormalEstimation_stage_energy_time.png)

#### Geometry QP

![longdress: stage and sub-stage energy/time versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/longdress_geometryQP_stage_energy_time.png)

#### Attribute QP

![longdress: stage and sub-stage energy/time versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/longdress_attributeQP_stage_energy_time.png)

### soldier: reference breakdowns

#### Pipeline stages

![soldier: Pipeline stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_soldier_stages_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Patch generation | 197.3210 ± 9.5426 | 18.3260 ± 0.0934 | Direct RAPL; 3/3 |
| Patch packing | 0.3068 ± 0.0193 | 0.0262 ± 0.0008 | Direct RAPL; 3/3 |
| Occupancy-map generation | Unavailable | 0.003606 ± 0.000031 | Unreliable interval(s); 0/3 |
| Occupancy-video generation | Unavailable | 0.000866 ± 0.000036 | Unreliable interval(s); 0/3 |
| Occupancy encoding | 1.8499 ± 0.1912 | 0.1627 ± 0.0016 | Direct RAPL; 3/3 |
| Geometry-image generation | 4.3487 ± 0.1967 | 0.3846 ± 0.0027 | Direct RAPL; 3/3 |
| Geometry encoding | 166.1184 ± 7.1394 | 13.1421 ± 0.1644 | Direct RAPL; 3/3 |
| Point-cloud reconstruction | 1.0729 ± 0.0873 | 0.0891 ± 0.0029 | Direct RAPL; 3/3 |
| Attribute-image generation | 21.9382 ± 0.9239 | 1.5820 ± 0.0082 | Direct RAPL; 3/3 |
| Attribute encoding | 139.2866 ± 10.1138 | 11.2752 ± 0.0667 | Direct RAPL; 3/3 |

#### Patch generation: sub-stages

![soldier: Patch generation: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_soldier_patch_generation_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Spatial preparation | Unavailable | 1.4776 ± 0.0093 | Unreliable interval(s); 0/3 |
| Normal estimation | 63.0429 ± 10.5934 | 6.4202 ± 0.1268 | Direct RAPL; 3/3 |
| Segmentation + refinement | 93.6361 ± 1.9354 | 9.0032 ± 0.0365 | Direct RAPL; 3/3 |
| Connected components | Unavailable | 0.0935 ± 0.0060 | Unreliable interval(s); 0/3 |
| Patch construction + finalization | Unavailable | 1.3315 ± 0.0336 | Unreliable interval(s); 0/3 |

Parent measured separately: **197.321 J** and **18.3260 s**. Child wall times sum to **18.3260 s**.

Three child energy values remain unavailable because their accumulated work contains short individual intervals. A long total duration does not by itself make those individual energy differences reliable.

#### Geometry encoding: sub-stages

![soldier: Geometry encoding: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_soldier_geometry_video_encoding_d0_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Preparation + finalization | 0.5998 ± 0.0584 | 0.0581 ± 0.0013 | HM estimate; 3/3 |
| Prediction + mode decisions | 105.3010 ± 4.6937 | 8.3421 ± 0.0983 | HM estimate; 3/3 |
| Transform + quantization + reconstruction | 59.5971 ± 2.3747 | 4.6855 ± 0.0655 | HM estimate; 3/3 |
| Final entropy coding | 0.0376 ± 0.0019 | 0.003678 ± 0.000105 | HM estimate; 3/3 |
| Reconstruction filtering | 0.5829 ± 0.0284 | 0.0527 ± 0.0010 | HM estimate; 3/3 |

Parent measured separately: **166.118 J** and **13.1421 s**. Child wall times sum to **13.1421 s**.

HM child energy sums to the parent by the allocation method. That agreement is not an independent validation of function-level energy.

#### Attribute encoding: sub-stages

![soldier: Attribute encoding: sub-stages, reference energy and time](../figures/native_substage_two_sequences_v1_analysis/reference_soldier_attribute_video_encoding_t0_energy_time.png)

| Stage / sub-stage | Energy (J), mean ± 95% CI | Wall time (s), mean ± 95% CI | Energy method / accepted runs |
|---|---:|---:|---|
| Preparation + finalization | 2.4697 ± 0.0808 | 0.2126 ± 0.0024 | HM estimate; 3/3 |
| Prediction + mode decisions | 91.4485 ± 6.2465 | 7.3808 ± 0.0666 | HM estimate; 3/3 |
| Transform + quantization + reconstruction | 44.6845 ± 3.8457 | 3.6192 ± 0.0125 | HM estimate; 3/3 |
| Final entropy coding | 0.0642 ± 0.0014 | 0.006321 ± 0.000169 | HM estimate; 3/3 |
| Reconstruction filtering | 0.6197 ± 0.0513 | 0.0563 ± 0.0020 | HM estimate; 3/3 |

Parent measured separately: **139.287 J** and **11.2752 s**. Child wall times sum to **11.2752 s**.

HM child energy sums to the parent by the allocation method. That agreement is not an independent validation of function-level energy.

### soldier: stage responses to each parameter

In each figure, the top row shows the ten native parent stages. The next rows show the five children of patch generation, geometry encoding and attribute encoding, respectively. Colours identify matching operations in the energy and time columns; dotted vertical lines mark references.

#### Refinement iterations

![soldier: stage and sub-stage energy/time versus iterationCountRefineSegmentation](../figures/native_substage_two_sequences_v1_analysis/soldier_iterationCountRefineSegmentation_stage_energy_time.png)

#### Normal-estimation neighbours (k)

![soldier: stage and sub-stage energy/time versus nnNormalEstimation](../figures/native_substage_two_sequences_v1_analysis/soldier_nnNormalEstimation_stage_energy_time.png)

#### Geometry QP

![soldier: stage and sub-stage energy/time versus geometryQP](../figures/native_substage_two_sequences_v1_analysis/soldier_geometryQP_stage_energy_time.png)

#### Attribute QP

![soldier: stage and sub-stage energy/time versus attributeQP](../figures/native_substage_two_sequences_v1_analysis/soldier_attributeQP_stage_energy_time.png)

<!-- native-stage-analysis:end -->

## Power and measurement credibility

Average whole-process power was independently recalculated as energy divided by wall-clock seconds:

| Sequence | Minimum (W) | Median (W) | Maximum (W) |
|---|---:|---:|---:|
| longdress | 10.93 | 12.68 | 13.72 |
| soldier | 10.46 | 12.38 | 13.21 |

These ranges are physically plausible for this one-thread laptop-CPU experiment, but plausibility alone does not validate absolute energy accuracy. Energy variation remains visible in the confidence intervals. There is no independent wattmeter validation in these files, and no per-run environmental telemetry in this campaign to identify thermal or background-load effects.

The saved native stage records have the following statuses:

| Status | Records | Interpretation |
|---|---:|---|
| `estimated` | 2160 | HM child energy and CPU allocated using sampled timing; not independent direct function measurements. |
| `ok` | 2278 | Accepted direct package-energy interval. |
| `short_interval_unreliable` | 530 | Individual parent interval is below the reliability threshold; accepted energy is empty. |
| `short_intervals_unreliable` | 648 | One or more constituent patch-child intervals are below the reliability threshold; accepted energy is empty. |

The parameter energy/PSNR figures use direct **whole-process** energy, so they do not depend on accepting unreliable short-stage values or summing estimated children. HM children summing to their parent is true by allocation and does not independently verify their energy attribution. All parent/child raw records remain in the source folder.

## Scope of conclusions

- Two fixed frames, one machine, three repetitions: no claim of generalisation to all content or hardware.
- Values within a parameter sweep change one factor at a time; this does not test interactions between parameters.
- Each sweep uses its own block-matched reference. Do not merge references from different sweeps or mix these absolute joules with older campaigns.
- Narrow or zero PSNR intervals reflect deterministic reconstruction for a fixed input, not universal quality certainty.
- With three energy samples, a single unusual run can widen an interval substantially. No run was removed as an outlier and no values were clipped or rescaled.

## Sources and reproduction

- [Raw per-run results](../data/native_substage_two_sequences_v1/results.csv)
- [Native parent/sub-stage results](../data/native_substage_two_sequences_v1/stage_energy.csv)
- [Plan](../data/native_substage_two_sequences_v1/plan.csv) and [manifest](../data/native_substage_two_sequences_v1/manifest.json)
- [Recomputed means, confidence intervals, PSNR Y/U/V and paired changes](../results/native_substage_two_sequences_v1_analysis_summary.csv)
- [Generator](../analysis/analyse_native_two_sequences.py)

With Matplotlib installed:

```sh
python analysis/analyse_native_two_sequences.py
```

Input provenance (SHA-256 of raw run results):

`298dfca3de05fe856605c83af4c11b5d43182ee7e953d08596a3843720019554`
