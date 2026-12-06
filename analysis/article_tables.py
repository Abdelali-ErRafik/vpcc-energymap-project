#!/usr/bin/env python3
"""Tableaux LaTeX de l'article, générés depuis results/article/*.csv (aucun chiffre tapé à la main).

    python analysis/article_tables.py      ->  paper/tables/*.tex
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "results" / "article"
SORTIE = RACINE / "paper" / "tables"
SEQS = ["longdress", "loot", "redandblack", "soldier"]


def ic(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def ecrire(nom, texte):
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / nom).write_text(texte, encoding="utf-8")
    print("écrit", SORTIE / nom)


def table_etapes(runs):
    """Énergie et temps des trois étapes dominantes et du total, par séquence (lot A, référence)."""
    a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    cols = [("patch_generation", "Patch generation"), ("geometry_video_encoding_d0", "Geometry video enc."),
            ("attribute_video_encoding_t0", "Attribute video enc.")]
    lignes = []
    for c, nom in cols + [("enc", "Encoder (7 stages)"), ("run", "Whole process")]:
        e = "E_enc_j" if c == "enc" else "E_run_j" if c == "run" else f"E_{c}"
        t = "T_enc_s" if c == "enc" else "T_run_s" if c == "run" else f"T_{c}"
        cel = []
        for q in SEQS:
            g = a[a.sequence == q]
            cel.append(f"{g[e].mean():.1f}$\\pm${ic(g[e]):.1f} & {g[t].mean():.1f}")
        lignes.append(f"{nom} & " + " & ".join(cel) + r" \\")
    corps = "\n".join(lignes[:3]) + "\n\\midrule\n" + "\n".join(lignes[3:])
    ecrire("tab_stages.tex", r"""\begin{table*}[t]
\centering\tabfont
\caption{Energy (J, mean $\pm$ 95\,\% CI) and time (s, mean) of the dominant stages, reference configuration, lot A (20 encodings per sequence). Medians and raw values: supplementary material.}
\label{tab:stages}
\begin{tabular*}{\linewidth}{@{}l@{\extracolsep{\fill}}cccccccc@{}}
\toprule
 & \multicolumn{2}{c}{longdress} & \multicolumn{2}{c}{loot} & \multicolumn{2}{c}{redandblack} & \multicolumn{2}{c}{soldier} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}
Stage & $E$ & $T$ & $E$ & $T$ & $E$ & $T$ & $E$ & $T$ \\
\midrule
""" + corps + r"""
\bottomrule
\end{tabular*}
\end{table*}
""")


def table_puissance():
    p = pd.read_csv(DOSSIER / "modele_puissance.csv").set_index("etape")
    noms = [("patch_generation", "Patch generation"), ("geometry_video_encoding_d0", "Geometry video enc."),
            ("attribute_video_encoding_t0", "Attribute video enc."), ("attribute_video_generation", "Attribute image gen."),
            ("enc", "Encoder (7 stages)"), ("run", "Whole process")]
    corps = "\n".join(f"{n} & {p.loc[k, 'energie_moy_j']:.1f} & {p.loc[k, 'puissance_moy_w']:.2f}$\\pm${p.loc[k, 'puissance_ic95']:.2f} "
                      f"& {p.loc[k, 'r2']:.3f} \\\\" for k, n in noms)
    ecrire("tab_power.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{Mean stage energy, average power (95\,\% CI) and R$^2$ of the fit $E_s=a+P\,T_s$ over the 480 encodings of lot C.}
\label{tab:power}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}ccc@{}}
\toprule
Stage & $\bar E_s$ (J) & $\bar P_s$ (W) & R$^2$ \\
\midrule
""" + corps + r"""
\bottomrule
\end{tabular*}
\end{table}
""")


def table_modele():
    r = pd.read_csv(DOSSIER / "modele_loso.csv")
    e = r[r.cible == "E_enc_j"].pivot(index="sequence_test", columns="modele", values="mape")
    t = r[r.cible == "T_enc_s"].pivot(index="sequence_test", columns="modele", values="mape")
    lignes = []
    for q in SEQS:
        cel = []
        for m in ["M0", "M1", "M2", "M3", "M4"]:
            v = f"{e.loc[q, m]:.1f}"
            if m in t.columns and not np.isnan(t.loc[q, m]):
                v += f" ({t.loc[q, m]:.1f})"
            best = min(e.loc[q, ["M0", "M1", "M2", "M3"]])
            if m != "M4" and e.loc[q, m] == best:
                v = r"\textbf{" + v + "}"
            cel.append(v)
        lignes.append(f"{q} & " + " & ".join(cel) + r" \\")
    ecrire("tab_model.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{MAPE (\%) on the held-out sequence for the encoder energy (time in brackets). Bold: best pre-registered model per fold.}
\label{tab:model}
\setlength{\tabcolsep}{2.6pt}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}ccccc@{}}
\toprule
Held out & M0 & M1 & M2 & M3 & M4$^\ast$ \\
\midrule
""" + "\n".join(lignes) + r"""
\bottomrule
\multicolumn{6}{@{}l}{\footnotesize $^\ast$ post hoc (Sec.~\ref{sec:m4}); M2 is defined for energy only.}
\end{tabular*}
\end{table}
""")


def table_ablation():
    a = pd.read_csv(DOSSIER / "ablation_m4.csv").pivot(index="variante", columns="sequence_test", values="mape")
    ordre = [("M4 complet", "M4 (full)"), ("sans effets relatifs", "without relative effects"),
             ("sans calibration", "without calibration"), ("effets appris sur 1 séquence", "effects from 1 sequence"),
             ("calibration sur une autre configuration", "calibration on another config.")]
    corps = "\n".join(f"{n} & " + " & ".join(f"{a.loc[k, q]:.1f}" for q in SEQS) + r" \\" for k, n in ordre)
    ecrire("tab_ablation.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{Ablation of M4: MAPE (\%) of the encoder energy on the held-out sequence.}
\label{tab:abl}
\setlength{\tabcolsep}{3pt}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}cccc@{}}
\toprule
Variant & longd. & loot & redand. & soldier \\
\midrule
""" + corps + r"""
\bottomrule
\end{tabular*}
\end{table}
""")


def main():
    runs = pd.read_csv(DOSSIER / "runs.csv")
    table_etapes(runs)
    table_puissance()
    table_modele()
    table_ablation()


if __name__ == "__main__":
    main()
