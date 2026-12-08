# Analysis

Python code that turns the measurements in [`../data/`](../data/README.md) into the models, figures and tables of the article, plus the scripts of the earlier weekly follow-ups. Run everything from the repository root. Comments and docstrings are mostly in French.

## The article pipeline (run in this order)

| Step | Script | Reads → writes |
|---|---|---|
| 1 | [`article_donnees.py`](article_donnees.py) | the three lots (`LOTS` at the top of the file) → `results/article/runs.csv` (one row per encoding), `stages.csv` (one row per encoding and stage). Stops if a stage or an encoder total is missing. |
| 1b | [`article_surcout_threads.py`](article_surcout_threads.py) | lots D (threads) and E (cost of the probes) → `results/article/threads_effets.csv`, `surcout_paires.csv`, `surcout_resume.csv`. `--threads-dir` and `--overhead-dir` point at other folders. Stops on any failed encoding, incomplete grid, differing bitstream or foreign binary. |
| 2 | [`article_modele_cout.py`](article_modele_cout.py) | cost models M0–M4, leave-one-sequence-out → `results/article/modele_*.csv` |
| 3 | [`article_ablations.py`](article_ablations.py) | ablations and error analysis of M4 → `results/article/ablation_*.csv`, `erreurs_m4.csv` |
| 4 | [`article_figures.py`](article_figures.py) | `results/article/*.csv` → `figures/article/pdf/*.pdf` and `figures/article/apercu/*.png` (`python analysis/article_figures.py fig5` redraws one figure) |
| 5 | [`article_tables.py`](article_tables.py) | `results/article/*.csv` → `paper/tables/*.tex` |

Steps 4 and 5 take `--lang fr` and then write the French figures to `figures/article/pdf_fr/` and the French tables to `paper/tables_fr/`. [`article_lang.py`](article_lang.py) holds every French string of the figures and tables and refuses to finish if a visible English text has no translation. [`article_style.py`](article_style.py) is imported by the figure script: figure widths (3.4 in and 6.4 in, drawn at their final size and included at 1:1), fonts, and the three colour palettes (stages, sequences, parameters).

The cost-model protocol (success criteria C1–C4, written before the models were run) is in [`../paper/PROTOCOLE_MODELE_COUT.md`](../paper/PROTOCOLE_MODELE_COUT.md).

**Only the six `article_*.py` scripts above are the reproduction chain.** Everything below is kept as a record of the weekly follow-ups and of the first pipeline. Several of these scripts read earlier pilot data or write follow-up documents that are not published in this repository, so they do not all run from a clean clone.

## Follow-up reports (16 and 23 November)

| Script | Produces |
|---|---|
| `fig_suivi_16_11.py`, `fig_suivi_complet.py`, `fig_lisibles.py`, `doc_suivi_complet.py` | figures and the 16 November follow-up document (not published), from lot A |
| `fig_suivi_23_11.py`, `doc_suivi_23_11.py` | figures and the 23 November follow-up document (not published), from lot B. The document quotes line numbers of TMC2's source, so regenerating it needs upstream TMC2 (commit `d47e6ce`) checked out as `mpeg-pcc-tmc2-clean/` in the repository root. |
| `analyse_native_two_sequences.py` | parameter analysis and stage/sub-stage figures of lot B |
| `bdrate_k.py` | BD-rate of `k` = 8 against 16 (for the campaign still to run) |

## Other figure and analysis scripts

`fig_courbes_parametres.py` (a metric against each parameter), `fig_etapes_vpcc.py` (seven stages split into sub-modules), `fig_parametres.py` (QP controls energy), `fig_rate_cost.py` (cost against bitrate), `fig_validation.py` (validation figures for review).

## Comparison with Liu et al. (2019)

`compare_liu2019.py`, `tables_liu.py`, `fig_compare_liu.py`: plausibility check of our configuration against a published study.

## Early pipeline (October, CSV contract)

The first version of the analysis, built around a fixed CSV contract between the two authors.

| Script | Role |
|---|---|
| `schema.py` | the contract (columns, closed list of stage names) |
| `validate.py` | validator of the measurement files; the pipeline stops if it fails |
| `stats.py`, `stats_detailed.py` | means, 95 % intervals, ranking per stage; detail inside the seven stages |
| `figures.py`, `palette.py`, `incertitude.py` | the first figures; validated palette; rule for drawing absent uncertainty |
| `pipeline.py` | runs validation → consolidation → tables → figures in one command |
