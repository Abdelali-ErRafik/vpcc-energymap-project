# Measurements

Raw output of every measurement campaign, as written by the runners in [`../harness/`](../harness/README.md). Nothing here is edited by hand; analysis reads it and writes to [`../results/`](../results/README.md).

## The five lots of the article

| Lot | Folder | Date | Runner | Encodings | Used for |
|---|---|---|---|---|---|
| **A** | [`repeated_energy_ci_v1/`](repeated_energy_ci_v1) | 15 Nov | `run_tmc2_repeated_energy_ci.py` | 240 | absolute energy and time map, replication |
| **B** | [`native_substage_two_sequences_v1/`](native_substage_two_sequences_v1) | 21 Nov | `run_tmc2_native_substages.py` | 216 | sub-stage validation, drift |
| **C** | [`native_substage_four_sequences_v1/`](native_substage_four_sequences_v1) | 4 Dec | `run_tmc2_native_four_sequences.py` | 480 | sub-stages, power model, sensitivity, cost model |
| **D** | `tmc2_threads_v1/` | 7 Dec | `run_tmc2_threads.py` | 48 | 1, 2, 4 and 6 threads, whole-process time, energy, power (native probes off) |
| **E** | `native_instrumentation_overhead_v1/` | 7 Dec | `run_tmc2_instrumentation_overhead.py` | 24 | cost of the native probes (off against on, paired by block) |

Lots D and E were measured by Mohamed on 7 December with the same encoder binary as lot C. They are analysed by `analysis/article_surcout_threads.py`, which stops if an encoding failed, the grid is incomplete, a bitstream differs between conditions or from lot C's reference, or the binary is not lot C's.

Absolute joules **differ between lots** (same binary, identical bitstreams, different days), so the article only compares joules within a lot and compares relative effects across lots.

Files inside a native lot (B, C): `results.csv` (one row per encoding: whole-process energy, times, bitrate, PSNR, bitstream SHA-256), `stage_energy.csv` (one row per encoding and stage or sub-stage), `paired_savings.csv` and `confidence_intervals.csv` (within-block effects with 95 % intervals), `manifest.json` (parameters, source and binary hashes, measurement methods), `plan.csv` (randomized order), `config_snapshot/` (exact encoder configuration of each run), `logs/`.

## Other folders

| Folder | What it is |
|---|---|
| `native_substage_pilot_*`, `native_substage_stability_*`, `native_substage_full_plan_*` | Pilots and checks of the native instrumentation (20–21 Nov). Kept on purpose, including the ones that exposed errors (`*_config_error`, `*_validation_error`). `full_plan_*` hold the plan only. |
| `paper_experiments`, `paper_experiments_full` | Earlier campaigns (1–2 Nov) from `run_tmc2_paper_experiments.py`, including decoder validation. |
| `final_energy_mapping`, `final_energy_mapping_v2` | Earlier energy-mapping runs (8–9 Nov). Their absolute joules do not match lot A and are not used. |
| `parameter_energy_sweep` | One-factor parameter sweep (14 Nov). |
| `incoming`, `raw`, `raw_v2`, `processed` | The first deliveries (24 Oct onward) and their conversion to the CSV contract of the early pipeline. |
| `reference/` | Coding times and rate-distortion points digitised from Liu et al. (2019), for plausibility checks. |
| `synthetic/` | Fake measurements used to develop and test the analysis. |
| `run_plan*.csv` | Randomized run orders of the early campaigns. |
| `legacy_root_logs/` | Two console logs (`repeated_energy_ci_v1.log`, `v2.log`) that used to sit at the repository root. |
| `board-state.json` | Task status shared between the two authors (read by [`../web/`](../web/README.md)). |

## Notes for readers of the files

- `energy_j` empty means *not measured*, never zero. Stages shorter than 10 ms are flagged: single readings are unreliable, but their mean over hundreds of runs is valid when zero readings are kept.
- Energy of the sub-stages **inside HM is estimated** from time shares (`sampled_time_attribution`); energy of the parent stages and of the five patch-generation sub-stages is read directly.
- Absolute paths in logs and manifests (for example `/home/<user>/…`) are those of the measuring machine.
- The point clouds themselves are not stored here.
