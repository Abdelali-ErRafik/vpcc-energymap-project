# V-PCC EnergyMap

**Where does the energy go in V-PCC?** A stage- and sub-stage-level energy and time map of the MPEG TMC2 encoder, with a cost model validated on a held-out sequence.

*Résumé : cartographie de l'énergie et du temps de l'encodeur V-PCC (TMC2) par étape et sous-étape, avec modèle de coût validé sur une séquence tenue à l'écart.*

Master S3, *Traitement de Données Multimédia Avancé* (subject S1, group G9) · **Abdelaali ER-RAFIK** (analysis, statistics, figures, article) and **Mohamed MOUSSAAIF** (instrumentation, measurements).

📄 **Read the article:** [`paper/preprint.pdf`](paper/preprint.pdf) (modern layout) · [`paper/main.pdf`](paper/main.pdf) (IEEE conference layout). Both are built from the same text, [`paper/sections/body.tex`](paper/sections/body.tex).

---

## What we found

Measured with the CPU package energy counter (RAPL) on one laptop, four MPEG sequences, one all-intra frame each, 936 randomized and repeated encodings, 95 % confidence intervals.

- **Three stages carry 94–96 % of the energy of the ten measured stages:** patch generation (24–39 %), geometry video encoding (30–36 %) and attribute video encoding (25–34 %).
- **Inside the HM video encoder, mode decision takes about two thirds of the energy** (64–67 %, estimated from time shares). Summed over the two HM encodings it exceeds patch generation as a whole.
- **Patch generation depends on the content.** Normal estimation dominates on one sequence, segmentation refinement on the three others.
- **A nearly free lever:** lowering the neighbour count `k` from 16 to 8 cuts the encoder energy by 3.7 % for +0.6–1.6 % bitrate, while over the whole tested range of `k` the PSNR moves by at most 0.27 dB (whether it pays off at equal quality needs the BD-rate campaign, see *Status*).
- **A cost model needs one calibration encoding.** Models built from point count and parameters fail on a new sequence; one reference encoding of the new sequence plus relative effects learned elsewhere predicts the other configurations within 1.6–2.9 % (declared *post hoc*, not yet confirmed on an unseen sequence).

---

## Where to look

| I want to… | Go to |
|---|---|
| read the result | [`paper/`](paper/README.md) |
| see the raw measurements | [`data/`](data/README.md): lots A, B, C are the three used in the article |
| regenerate the figures and tables | [`analysis/`](analysis/README.md), commands below |
| see how the measurements were taken | [`instrumentation/`](instrumentation/README.md) (patch for TMC2 and HM) and [`harness/`](harness/README.md) (runners) |
| check the code is tested | [`tests/`](tests/README.md): `pytest tests -q` |
| follow how the project went | [`docs/`](docs/README.md): weekly follow-ups, protocol, history |

## Repository map

```
vpcc-energymap-project/
├── paper/              the article: LaTeX sources, two PDFs, bibliography, generated tables
├── analysis/           Python: data → models → figures → tables of the article (+ earlier follow-up scripts)
├── instrumentation/    our changes to TMC2 and HM (patch + probes) and the tool that applies and verifies them
├── harness/            runners that drive TMC2 and read RAPL (one per measurement campaign)
├── data/               raw measurements of every campaign (CSV, manifests, logs)
├── results/            tables computed from data/ (results/article/ feeds the article)
├── figures/            figures (figures/article/ = the article's, drawn at final size)
├── tests/              pytest suite
├── scripts/            small utilities (format converters, synthetic data, board server)
├── docs/               follow-ups, pre-registered protocol, research notes, archived team documents
├── web/                project board and pipeline explorer (static pages)
├── notes/              the authors' personal working notes (not part of the deliverable)
├── configs/            reserved (empty): each run's exact configuration is stored with its results
├── requirements.txt    Python dependencies
├── CITATION.cff        how to cite
└── LICENSE             MIT (code and our measurements; third-party notices below)
```

Every folder except `notes/` has its own `README.md` that says what is inside and which file to open first.

---

## Reproduce the article from the data

Needs Python 3.10 or newer (developed on 3.12) and, for the PDFs, a full TeX Live installation (`pdflatex`, `bibtex`). Figures use LaTeX for their text when it is available and fall back to a built-in font otherwise.

```bash
git clone https://github.com/Abdelali-ErRafik/vpcc-energymap-project.git
cd vpcc-energymap-project
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python analysis/article_donnees.py       # lots A/B/C  ->  results/article/runs.csv, stages.csv
python analysis/article_modele_cout.py   # leave-one-sequence-out cost models
python analysis/article_ablations.py     # ablations of the calibrated model
python analysis/article_figures.py       # figures/article/pdf/*.pdf
python analysis/article_tables.py        # paper/tables/*.tex

cd paper
pdflatex preprint && bibtex preprint && pdflatex preprint && pdflatex preprint
pdflatex main     && bibtex main     && pdflatex main     && pdflatex main
```

No number in the article is typed by hand: every figure and table is generated from `results/article/*.csv`, which are themselves computed from `data/`.

```bash
pytest tests -q          # about 600 tests; the ones that need TMC2 or g++ skip themselves when absent
```

## Re-measure on your own machine

The measurements need Linux, a readable RAPL energy counter and a built TMC2, so they run on the measuring machine, not in the analysis environment.

1. Build the instrumented encoder: [`instrumentation/README.md`](instrumentation/README.md) (upstream TMC2 at commit `d47e6ce`, our patch, then HM).
2. Run a campaign from [`harness/`](harness/README.md), for example `harness/run_tmc2_native_four_sequences.py` (lot C, 480 encodings, about 23 h).
3. Add the new output folder to `LOTS` at the top of `analysis/article_donnees.py`, then rerun the chain above.

The 8i point clouds are **not** in this repository (see *Licences*); the runners expect them under a path you give on the command line.

---

## Status

The article is a preprint. What is still open, in the same words as the red `[PENDING]` markers of the PDF:

- **Cost of the instrumentation itself** (instrumentation off vs. on): campaign not yet run.
- **Thread count** (1, 2, 4, 6 threads): campaign not yet run.
- **BD-rate of `k` = 8 vs 16** at equal quality over five rate points: package delivered to the measuring machine, not yet run.
- **HM probes:** the 5 TMC2 files and 2 new files of the instrumentation are verified against the lot C build, but the 16 instrumented HM files are still on the measuring machine; `python instrumentation/instrumentation_files.py export-hm` copies and checks them. Until they are in `instrumentation/hm/`, the HM sub-stage figures cannot be rebuilt from this repository alone.
- **Machine details** (RAM, kernel, governor, power profile, idle power).
- **Limits of the study:** one laptop, four sequences, one frame each, all-intra, one thread. On AMD processors the RAPL counter is modelled rather than measured, so absolute joules are less reliable than relative effects, and we never compare joules across lots.

## Licences and third-party material

- **Our code and measurements:** MIT, see [`LICENSE`](LICENSE).
- **TMC2 and HM:** not redistributed here. `instrumentation/` contains only our changes and two new files; the upstream projects keep their own licences ([MPEGGroup/mpeg-pcc-tmc2](https://github.com/MPEGGroup/mpeg-pcc-tmc2)).
- **Point clouds:** the 8i Voxelized Full Bodies sequences (longdress, loot, redandblack, soldier) are not included; obtain them from their owners under their licence.
- **Cited papers:** not redistributed; see `paper/refs.bib`.

## Cite

See [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button).

## Earlier team documents

The October 2026 team guide (branches, board, CSV contract, pitfalls found in the TMC2 source) is kept in [`docs/History/README_team_2026-10.md`](docs/History/README_team_2026-10.md).
