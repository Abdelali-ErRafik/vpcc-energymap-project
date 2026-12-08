# Tests

```bash
pip install -r requirements.txt
pytest tests -q          # 415 tests with a TMC2 tree present, under a minute
```

The suite checks the analysis code, the numbers and figures of the article, and the runners' logic, not TMC2 itself. In a clean clone (no TMC2 tree, no compiler) 329 tests pass, 93 skip themselves and none fails.

| Group | Files |
|---|---|
| numbers in the article | `test_article_chiffres.py`: recomputes the numbers typed in the English text from `results/article/*.csv` and the raw data, and requires them word for word in the text. Writing it exposed six inaccuracies in the text, now corrected. |
| article, two languages | `test_article_langues.py`: the French text must equal the English one on every number, reference, label, figure and table, and no English word may remain in the French prose. |
| figures of the article | `test_article_figures.py`: no error bar cut by the frame, the sub-stages with unreliable short intervals hatched, M4 declared post hoc and calibrated on four encodings. It builds the figures without drawing them. |
| statistics and uncertainty | `test_stats.py`, `test_incertitude.py`, `test_mesure_fine.py`, `test_courbes_parametres.py` |
| data contract | `test_validate.py`, `test_pipeline.py`, `test_stage_energy_filter.py` |
| runners and campaigns | `test_native_substages.py`, `test_parameter_sweep.py`, `test_bdrate_k.py`, `test_campagne_bdrate_reprise.py`, `test_robustesse_runners.py`, `test_chemins_ply.py` |
| instrumentation | `test_instrumentation_files.py` (patch application and hash checks) |

The tests of the weekly follow-up reports and of the early format converters are not published: they need data folders and documents that are not in this repository.

## Tests that skip themselves

A test that needs something this machine does not have is skipped, not failed:

- `test_native_substages.py` compiles the C++ counter probe and needs `g++`.
- `test_campagne_bdrate_reprise.py` (86 tests) reads TMC2's own configuration files, so it needs a TMC2 tree in the repository root.
- Five tests of `test_instrumentation_files.py` use real upstream trees: three replay the instrumentation, one checks that TMC2 writes the atlas bitstream after the encoder proper, one that the encoder sources contain no GPU code. `TMC2_UPSTREAM` is a clone of `MPEGGroup/mpeg-pcc-tmc2` at commit `d47e6ce`. `HM_PRISTINE_RDO` is a clone of HM at tag `HM-16.20+SCM-8.8` with TMC2's `dependencies` patch for `with_RDO` applied.

Run `pytest tests -q -rs` to see which were skipped and why.

## Side effects

`test_pipeline.py` writes into the real `results/` and `data/` folders: it rewrites the date line of `results/run_report.md` and creates `data/processed/`. Discard both before committing.

## Why the validator is tested

The validator of the measurement files is an error detector, and a broken detector does not complain: it prints "valid" on wrong data. Its tests each build a tiny CSV with a single violation and check that it is rejected, plus the opposite checks (clean data is accepted).
