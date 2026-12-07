#!/usr/bin/env python3
"""Tableaux LaTeX de l'article, générés depuis results/article/*.csv (aucun chiffre tapé à la main).

    python analysis/article_tables.py            ->  paper/tables/*.tex      (anglais)
    python analysis/article_tables.py --lang fr  ->  paper/tables_fr/*.tex   (français, virgule décimale)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from article_lang import LANG, SUFFIXE, T, nb, verifier  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "results" / "article"
SORTIE = RACINE / "paper" / ("tables" + SUFFIXE)
SEQS = ["longdress", "loot", "redandblack", "soldier"]


def ic(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


def ecrire(nom, texte):
    SORTIE.mkdir(parents=True, exist_ok=True)
    (SORTIE / nom).write_text(texte, encoding="utf-8")
    print("écrit", SORTIE / nom)


def signe(x, d=1):
    """Nombre signé pour un tableau LaTeX : vrai signe moins, virgule décimale en français."""
    return nb(x, d, signe=True).replace("-", "$-$")


def table_etapes(runs):
    """Énergie et temps des trois étapes dominantes et du total, par séquence (lot A, référence)."""
    a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    cols = [("patch_generation", T("Patch generation")), ("geometry_video_encoding_d0", T("Geometry video enc.")),
            ("attribute_video_encoding_t0", T("Attribute video enc."))]
    lignes = []
    for c, nom in cols + [("enc", T("Encoder (7 stages)")), ("run", T("Whole process"))]:
        e = "E_enc_j" if c == "enc" else "E_run_j" if c == "run" else f"E_{c}"
        t = "T_enc_s" if c == "enc" else "T_run_s" if c == "run" else f"T_{c}"
        cel = []
        for q in SEQS:
            g = a[a.sequence == q]
            cel.append(f"{nb(g[e].mean())}$\\pm${nb(ic(g[e]))} & {nb(g[t].mean())}")
        lignes.append(f"{nom} & " + " & ".join(cel) + r" \\")
    corps = "\n".join(lignes[:3]) + "\n\\midrule\n" + "\n".join(lignes[3:])
    legende = T(r"Energy (J, mean $\pm$ 95\,\% CI) and time (s, mean) of the dominant stages, reference configuration, "
                r"lot A (20 encodings per sequence). Medians and raw values: supplementary material.")
    ecrire("tab_stages.tex", r"""\begin{table*}[t]
\centering\tabfont
\caption{""" + legende + r"""}
\label{tab:stages}
\begin{tabular*}{\linewidth}{@{}l@{\extracolsep{\fill}}cccccccc@{}}
\toprule
 & \multicolumn{2}{c}{longdress} & \multicolumn{2}{c}{loot} & \multicolumn{2}{c}{redandblack} & \multicolumn{2}{c}{soldier} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}
""" + T("Stage") + r""" & $E$ & $T$ & $E$ & $T$ & $E$ & $T$ & $E$ & $T$ \\
\midrule
""" + corps + r"""
\bottomrule
\end{tabular*}
\end{table*}
""")


def table_puissance():
    p = pd.read_csv(DOSSIER / "modele_puissance.csv").set_index("etape")
    noms = [("patch_generation", T("Patch generation")), ("geometry_video_encoding_d0", T("Geometry video enc.")),
            ("attribute_video_encoding_t0", T("Attribute video enc.")), ("attribute_video_generation", T("Attribute image gen.")),
            ("enc", T("Encoder (7 stages)")), ("run", T("Whole process"))]
    corps = "\n".join(f"{n} & {nb(p.loc[k, 'energie_moy_j'])} & {nb(p.loc[k, 'puissance_moy_w'], 2)}$\\pm${nb(p.loc[k, 'puissance_ic95'], 2)} "
                      f"& {nb(p.loc[k, 'r2'], 3)} \\\\" for k, n in noms)
    legende = T(r"Mean stage energy, average power (95\,\% CI) and R$^2$ of the fit $E_s=a+P\,T_s$ over the 480 encodings of lot C.")
    ecrire("tab_power.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{""" + legende + r"""}
\label{tab:power}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}ccc@{}}
\toprule
""" + T("Stage") + r""" & $\bar E_s$ (J) & $\bar P_s$ (W) & R$^2$ \\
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
            v = nb(e.loc[q, m])
            if m in t.columns and not np.isnan(t.loc[q, m]):
                v += f" ({nb(t.loc[q, m])})"
            best = min(e.loc[q, ["M0", "M1", "M2", "M3"]])
            if m != "M4" and e.loc[q, m] == best:
                v = r"\textbf{" + v + "}"
            cel.append(v)
        lignes.append(f"{q} & " + " & ".join(cel) + r" \\")
    legende = T(r"MAPE (\%) on the held-out sequence for the encoder energy (time in brackets). "
                r"Bold: best pre-registered model per fold.")
    note = T(r"$^\ast$ post hoc (Sec.~\ref{sec:m4}); M2 is defined for energy only.")
    ecrire("tab_model.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{""" + legende + r"""}
\label{tab:model}
\setlength{\tabcolsep}{2.6pt}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}ccccc@{}}
\toprule
""" + T("Held out") + r""" & M0 & M1 & M2 & M3 & M4$^\ast$ \\
\midrule
""" + "\n".join(lignes) + r"""
\bottomrule
\multicolumn{6}{@{}l}{\footnotesize """ + note + r"""}
\end{tabular*}
\end{table}
""")


def table_ablation():
    a = pd.read_csv(DOSSIER / "ablation_m4.csv").pivot(index="variante", columns="sequence_test", values="mape")
    ordre = [("M4 complet", T("M4 (full)")), ("sans effets relatifs", T("without relative effects")),
             ("sans calibration", T("without calibration")), ("effets appris sur 1 séquence", T("effects from 1 sequence")),
             ("calibration sur une autre configuration", T("calibration on another config."))]
    corps = "\n".join(f"{n} & " + " & ".join(nb(a.loc[k, q]) for q in SEQS) + r" \\" for k, n in ordre)
    legende = T(r"Ablation of M4: MAPE (\%) of the encoder energy on the held-out sequence.")
    ecrire("tab_ablation.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{""" + legende + r"""}
\label{tab:abl}
\setlength{\tabcolsep}{3pt}
\begin{tabular*}{\tabw}{@{}l@{\extracolsep{\fill}}cccc@{}}
\toprule
""" + T("Variant") + " & " + " & ".join(T(x) for x in ["longd.", "loot", "redand.", "soldier"]) + r""" \\
\midrule
""" + corps + r"""
\bottomrule
\end{tabular*}
\end{table}
""")


def table_surcout():
    """Lot E : coût des sondes natives (temps et énergie du processus entier, sondes actives contre inactives)."""
    r = pd.read_csv(DOSSIER / "surcout_resume.csv")
    sep = r",\," if LANG == "en" else r"\,;\,"

    def cellule(m, c):
        if np.isnan(c):
            return signe(m)
        return f"{signe(m)}\\,[{signe(m - c)}{sep}{signe(m + c)}]"
    lignes = []
    for _, x in r.iterrows():
        nom = x.sequence if x.sequence != "moyenne" else T("Mean of four")
        ligne = f"{nom} & {cellule(x.d_temps_pct, x.d_temps_ic)} & {cellule(x.d_energie_pct, x.d_energie_ic)} \\\\"
        lignes.append(("\\midrule\n" if x.sequence == "moyenne" else "") + ligne)
    legende = T(r"Cost of the native probes: change of the whole-process time and energy when the probes are on rather than "
                r"off (paired by block; mean and 95\,\% CI over three blocks; the last row is the mean of the four sequences).")
    ecrire("tab_overhead.tex", r"""\begin{table}[t]
\centering\tabfont
\caption{""" + legende + r"""}
\label{tab:overhead}
\setlength{\tabcolsep}{3pt}
\begin{tabular*}{\linewidth}{@{}l@{\extracolsep{\fill}}cc@{}}
\toprule
""" + T("Sequence") + " & " + T("Time (%)").replace("%", r"\%") + " & " + T("Energy (%)").replace("%", r"\%") + r""" \\
\midrule
""" + "\n".join(lignes) + r"""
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
    table_surcout()
    verifier()


if __name__ == "__main__":
    main()
