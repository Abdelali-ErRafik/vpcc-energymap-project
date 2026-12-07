# Tests

```bash
pip install -r requirements.txt
pytest tests -q          # about 600 tests, about a minute
```

The suite checks the analysis code and the runners' logic, not TMC2 itself.

| Group | Files |
|---|---|
| article and follow-up reports | `test_suivi_16_11.py`, `test_suivi_23_11.py`, `test_suivi_complet.py`, `test_courbes_parametres.py`, `test_figures_lisibles.py` |
| statistics and uncertainty | `test_stats.py`, `test_stats_detailed_denominateur.py`, `test_incertitude.py`, `test_mesure_fine.py` |
| data contract and conversion | `test_validate.py`, `test_pipeline.py`, `test_convert_mohamed_format.py`, `test_adapt_stage_energy.py`, `test_stage_energy_filter.py` |
| runners and campaigns | `test_native_substages.py`, `test_parameter_sweep.py`, `test_bdrate_k.py`, `test_campagne_bdrate_reprise.py`, `test_robustesse_runners.py`, `test_probe_parity.py`, `test_chemins_ply.py` |
| instrumentation | `test_instrumentation_files.py` (patch application and hash checks) |
| article, two languages | `test_article_langues.py`: the French text must equal the English one on every number, reference, label, figure and table, and no English word may remain in the French prose |

## Tests that skip themselves

A test that needs something this machine does not have is skipped, not failed:

- `test_native_substages.py` compiles the C++ counter probe and needs `g++`.
- `test_campagne_bdrate_reprise.py` and `test_probe_parity.py` read TMC2's own configuration files and sources, so they need a TMC2 tree in the repository root.
- `test_suivi_23_11.py` needs the lot B data and `results/` tables.
- One test of `test_instrumentation_files.py` applies the patch to a real upstream checkout: set `TMC2_UPSTREAM` to a clone of `MPEGGroup/mpeg-pcc-tmc2` at commit `d47e6ce` to run it.

In a clone without any TMC2 tree (checked on 6 Dec 2026) the suite gives 470 passed, 135 skipped and no failure. With the TMC2 trees present, nothing is skipped except the `g++` test on a machine without a compiler.

Running the suite rewrites `results/run_report.md` (the date line), because `test_pipeline.py` writes into the real `results/` folder; discard that change before committing.

Run `pytest tests -q -rs` to see which were skipped and why.

## Why the validator is tested

The validator of the measurement files is an error detector, and a broken detector does not complain: it prints "valid" on wrong data. Its tests each build a tiny CSV with a single violation and check that it is rejected, plus the opposite checks (clean data is accepted, an empty energy is not zero). The original guide to those tests, with the list of the nine checks, is kept in [`../docs/History/TESTS_B2_B3_validateur_2026-10.md`](../docs/History/TESTS_B2_B3_validateur_2026-10.md).
