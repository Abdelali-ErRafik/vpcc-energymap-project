# Paper

*Where Does the Energy Go in V-PCC? A Stage- and Sub-Stage-Level Energy Map of the MPEG TMC2 Encoder.*

| File | What it is |
|---|---|
| [`preprint.pdf`](preprint.pdf) | **modern layout** (15 pages): serif text, sans-serif headings, captions and tables, captions beside one-column figures |
| [`main.pdf`](main.pdf) | **IEEE conference layout** (9 pages), for submission |
| [`sections/body.tex`](sections/body.tex) | the whole text, shared by both versions |
| [`sections/abstract.tex`](sections/abstract.tex) | the abstract, shared |
| [`preprint.tex`](preprint.tex), [`energymap-preprint.sty`](energymap-preprint.sty) | wrapper and style of the modern version |
| [`main.tex`](main.tex) | wrapper of the IEEE version (`IEEEtran`) |
| [`refs.bib`](refs.bib) | bibliography (17 entries; four are only checked at abstract level) |
| [`tables/`](tables) | `tab_*.tex`, **generated** by `analysis/article_tables.py`; do not edit |

Figures are not in this folder: they are read from [`../figures/article/pdf/`](../figures/article/README.md) and are generated too.

## Build

```sh
cd paper
pdflatex preprint && bibtex preprint && pdflatex preprint && pdflatex preprint
pdflatex main     && bibtex main     && pdflatex main     && pdflatex main
```

If a number changes, regenerate figures and tables first (commands in the [root README](../README.md#reproduce-the-article-from-the-data)), then rebuild. Auxiliary files (`*.aux`, `*.log`, …) are git-ignored.

## Conventions in the text

- `\pending{…}` (red) marks a result that waits for a measurement campaign not yet run; `\toverify{…}` (orange) marks a reference not yet checked against its full text. Both must be empty before submission.
- Statements are tagged *Observation*, *Inference* or *Speculation* where the difference matters.
- Effects are always computed within blocks (paired); intervals are 95 % Student-t; multiple comparisons use Holm's correction.
- The cost-model success criteria were fixed before the models were run ([`../docs/article/PROTOCOLE_MODELE_COUT.md`](../docs/article/PROTOCOLE_MODELE_COUT.md)); the calibrated model M4 was added afterwards and is labelled *post hoc* everywhere.
