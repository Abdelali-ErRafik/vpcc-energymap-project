# Paper / Article

**Français (version recommandée par l'enseignant) :** *Où va l'énergie dans V-PCC ? Une carte de l'énergie et du temps de l'encodeur MPEG TMC2, par étape et par sous-étape.*
**English:** *Where Does the Energy Go in V-PCC? A Stage- and Sub-Stage-Level Energy Map of the MPEG TMC2 Encoder.*

The article exists in two languages, each in two layouts. The two languages say the same thing: a test checks that every number, reference, figure and table of the French text equals the English one.

| File | Language, layout |
|---|---|
| [`preprint-fr.pdf`](preprint-fr.pdf) | **français**, modern layout (18 pages) |
| [`main-fr.pdf`](main-fr.pdf) | **français**, IEEE conference layout (11 pages) |
| [`preprint.pdf`](preprint.pdf) | English, modern layout (17 pages): serif text, sans-serif headings, captions and tables, captions beside one-column figures |
| [`main.pdf`](main.pdf) | English, IEEE conference layout (11 pages), for submission |

## Sources

| File | What it is |
|---|---|
| [`sections/body.fr.tex`](sections/body.fr.tex), [`sections/abstract.fr.tex`](sections/abstract.fr.tex) | the French text |
| [`sections/body.tex`](sections/body.tex), [`sections/abstract.tex`](sections/abstract.tex) | the English text |
| [`preprint-fr.tex`](preprint-fr.tex), [`preprint.tex`](preprint.tex), [`energymap-preprint.sty`](energymap-preprint.sty) | wrappers and style of the modern layout (`\usepackage[french]{energymap-preprint}` switches babel, running head and labels) |
| [`main-fr.tex`](main-fr.tex), [`main.tex`](main.tex) | wrappers of the IEEE layout (`IEEEtran`) |
| [`refs.bib`](refs.bib) | bibliography (17 entries; four are only checked at abstract level). Titles stay in their original language, and the bibliography style prints English labels (`pp.`, `vol.`) in the French versions |
| [`tables/`](tables), [`tables_fr/`](tables_fr) | `tab_*.tex`, **generated** by `analysis/article_tables.py` (`--lang fr` for French); do not edit |

Figures are not in this folder: they are read from [`../figures/article/pdf/`](../figures/article/README.md) (English) and `pdf_fr/` (French), and are generated too.

## Build

```sh
cd paper
pdflatex preprint-fr && bibtex preprint-fr && pdflatex preprint-fr && pdflatex preprint-fr
pdflatex main-fr     && bibtex main-fr     && pdflatex main-fr     && pdflatex main-fr
pdflatex preprint    && bibtex preprint    && pdflatex preprint    && pdflatex preprint
pdflatex main        && bibtex main        && pdflatex main        && pdflatex main
```

If a number changes, regenerate the figures and tables in both languages first (commands in the [root README](../README.md#reproduce-the-article-from-the-data)), edit **both** `body.tex` and `body.fr.tex`, and run `pytest tests/test_article_langues.py`: it fails if the two texts disagree on a number, a reference, a label, a figure or a table, or if an English word is left in the French prose. Auxiliary files (`*.aux`, `*.log`, …) are git-ignored.

## Conventions in the text

- `\pending{…}` (red; *EN ATTENTE* in French) marks a result that waits for a measurement campaign not yet run or for a detail only the measuring machine can give; `\toverify{…}` (orange) marks a reference not yet checked against its full text. Both must be empty before submission.
- Statements are tagged *Observation*, *Inference* or *Speculation* (*Inférence*, *Spéculation*) where the difference matters.
- Effects are always computed within blocks (paired); intervals are 95 % Student-t; multiple comparisons use Holm's correction.
- The cost-model success criteria were written before the models were run ([`PROTOCOLE_MODELE_COUT.md`](PROTOCOLE_MODELE_COUT.md), dated 6 December 2026). The file was committed together with the code and the first results, so the repository cannot prove the order: it rests on the authors' statement. The calibrated model M4 was added afterwards and is labelled *post hoc* (*a posteriori*) everywhere.
- French typography: decimal comma, non-breaking space before `:` `;` `?` `!` and `%` (handled by `babel`), « all-intra », « frame », « threads » kept as in the field's usage.
