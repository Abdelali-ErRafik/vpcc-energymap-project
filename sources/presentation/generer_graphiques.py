#!/usr/bin/env python3
"""Figures de la soutenance : redessinées en grand (texte lisible à l'écran), en français, depuis les CSV de l'article.

    python sources/presentation/generer_graphiques.py <racine du dépôt> <dossier de sortie>

Mêmes calculs que analysis/article_figures.py ; seule la mise en page change (1664 px de large, polices >= 11 pt à 200 dpi).
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

RACINE = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
ART = RACINE / "results" / "article"
DPI = 200
BG, INK, SOFT, GRID, AXIS = "#FFFFFF", "#1A2233", "#46506A", "#DDDAD0", "#A8A79F"
STAGE = {"patch": "#2A78D6", "geo": "#EB6834", "att": "#1BAF7A", "other": "#B9B8B0"}
SEQS = ["longdress", "loot", "redandblack", "soldier"]
SEQ_COLOR = dict(zip(SEQS, ["#4A3AA7", "#EDA100", "#E87BA4", "#008300"]))
SEQ_MARK = dict(zip(SEQS, ["o", "s", "^", "D"]))
TEXTE_SUR = {"patch": "white", "geo": INK, "att": INK}

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 12, "axes.labelsize": 12.5, "axes.titlesize": 13.5, "xtick.labelsize": 11.5, "ytick.labelsize": 12,
    "legend.fontsize": 12, "axes.edgecolor": AXIS, "axes.linewidth": 0.9, "axes.labelcolor": INK,
    "xtick.color": SOFT, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "figure.facecolor": BG, "axes.facecolor": BG, "grid.color": GRID, "grid.linewidth": 0.8,
    "legend.frameon": False, "patch.linewidth": 0.0, "axes.unicode_minus": True,
})


def fr(x, d=1, signe=False):
    s = f"{x:+.{d}f}" if signe else f"{x:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def fmt_axe(ax, which="x"):
    f = FuncFormatter(lambda v, p: fr(v, 0 if abs(v - round(v)) < 1e-9 else 1))
    (ax.xaxis if which == "x" else ax.yaxis).set_major_formatter(f)


def fig_px(w, h, *a, **kw):
    return plt.subplots(*a, figsize=(w / DPI, h / DPI), layout="constrained", **kw)


def sauver(fig, nom):
    fig.savefig(OUT / f"{nom}.png", dpi=DPI, facecolor=BG)
    plt.close(fig)
    print("écrit", nom)


def ic95(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan


def bornes(*series, pas=5):
    v = np.concatenate([np.ravel(np.asarray(s, float)) for s in series])
    v = v[np.isfinite(v)]
    return [float(pas * np.floor(v.min() / pas)), float(pas * np.ceil(v.max() / pas))]


# ------------------------------------------------------------------------------------------------ 1. carte énergie / temps
STAGES_TOUS = ["patch_generation", "patch_packing", "occupancy_map_generation", "occupancy_video_generation",
               "geometry_video_generation", "attribute_video_generation", "occupancy_video_encoding",
               "geometry_video_encoding_d0", "attribute_video_encoding_t0", "point_cloud_reconstruction"]
GROUPES = [("Génération patches", ["patch_generation"], "patch"),
           ("HM géométrie", ["geometry_video_encoding_d0"], "geo"),
           ("HM attributs", ["attribute_video_encoding_t0"], "att"),
           ("Autres (7 étapes)", [s for s in STAGES_TOUS if s not in
                                  ("patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0")], "other")]


def f_carte(runs):
    d = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    fig, axes = fig_px(1664, 600, 1, 2, sharey=True)
    for ax, (pref, unite, lab, titre) in zip(axes, [("E_", "J", "énergie par encodage (J)", "(a) Énergie"),
                                                    ("T_", "s", "temps par encodage (s)", "(b) Temps")]):
        ax.grid(axis="x", zorder=0)
        ax.set_axisbelow(True)
        mx = 0
        for i, q in enumerate(SEQS):
            g = d[d.sequence == q]
            tot = g[[pref + s for s in STAGES_TOUS]].sum(axis=1).mean()
            gauche = 0.0
            for nom, etapes, cle in GROUPES:
                v = g[[pref + s for s in etapes]].sum(axis=1).mean()
                ax.barh(i, v, left=gauche, height=0.66, color=STAGE[cle], edgecolor=BG, linewidth=1.6, zorder=3)
                if v / tot > 0.10:
                    ax.text(gauche + v / 2, i, f"{100 * v / tot:.0f} %", ha="center", va="center", fontsize=13,
                            fontweight="bold", color=TEXTE_SUR.get(cle, INK), zorder=4)
                gauche += v
            ax.text(gauche, i, f"  {tot:.0f} {unite}", va="center", ha="left", fontsize=12.5, color=SOFT)
            mx = max(mx, gauche)
        ax.set_xlim(0, mx * 1.2)
        ax.set_yticks(range(4))
        ax.set_yticklabels(SEQS)
        ax.set_xlabel(lab)
        ax.set_title(titre, loc="left", fontweight="bold")
        fmt_axe(ax)
    axes[0].invert_yaxis()
    fig.legend([Patch(facecolor=STAGE[c], edgecolor="none") for _, _, c in GROUPES], [n for n, _, _ in GROUPES],
               loc="outside upper center", ncol=4, fontsize=13)
    sauver(fig, "carte_energie_temps")


# ------------------------------------------------------------------------------------------------ 2. sous-étapes
def f_sous_etapes():
    s = pd.read_csv(RACINE / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
    s = s[s.is_reference == 1]

    def parts(parent):
        enf = s[s.stage_name.str.startswith(parent + ".")].copy()
        enf["enfant"] = enf.stage_name.str.split(".").str[1]
        enf["part"] = 100 * enf.raw_stage_energy_j / enf.groupby("run_id").raw_stage_energy_j.transform("sum")
        return enf, enf.groupby(["enfant", "sequence"]).part.mean().unstack()

    enf_p, m_p = parts("patch_generation")
    _, m_g = parts("geometry_video_encoding_d0")
    _, m_a = parts("attribute_video_encoding_t0")
    m_h = (m_g + m_a) / 2
    noms_p = {"segmentation_refinement": "raffinement de la segmentation", "normal_estimation": "estimation des normales",
              "patch_construction_finalization": "construction des patches", "spatial_preparation": "préparation spatiale",
              "connected_components": "composantes connexes"}
    noms_h = {"prediction_mode_decisions": "décision de mode", "transform_quantization_reconstruction": "transformée + quantification",
              "preparation_finalization": "préparation", "reconstruction_filtering": "filtre en boucle",
              "final_entropy_coding": "codage entropique"}
    courts = set(enf_p[enf_p.measurement_status == "short_intervals_unreliable"].enfant)
    fig, axes = fig_px(1664, 540, 1, 2)
    for ax, m, noms, couleur, titre in [(axes[0], m_p, noms_p, STAGE["patch"], "(a) Patches : mesurée (RAPL)"),
                                        (axes[1], m_h, noms_h, STAGE["geo"], "(b) Encodage HM : estimée (temps)")]:
        ax.grid(axis="x", zorder=0)
        ax.set_axisbelow(True)
        m = m.loc[m.mean(axis=1).sort_values(ascending=False).index]
        y = np.arange(len(m))
        court = np.array([e in courts for e in m.index])
        vals = m.mean(axis=1).to_numpy()
        ax.barh(y[~court], vals[~court], height=0.64, color=to_rgba(couleur, 0.85), zorder=2)
        if court.any():
            ax.barh(y[court], vals[court], height=0.64, color=to_rgba(couleur, 0.35), hatch="////", edgecolor=BG,
                    linewidth=0, zorder=2)
        for j, q in enumerate(SEQS):
            ax.scatter(m[q], y + (j - 1.5) * 0.15, s=46, marker=SEQ_MARK[q], color=SEQ_COLOR[q], edgecolor=BG,
                       linewidth=0.6, zorder=4)
        ax.set_yticks(y)
        ax.set_yticklabels([noms[e] for e in m.index])
        ax.invert_yaxis()
        ax.set_xlim(0, 72)
        ax.set_xlabel("part de l’étape (%)")
        ax.set_title(titre, loc="left", fontweight="bold", fontsize=13)
        fmt_axe(ax)
    fig.canvas.draw()                       # le titre commence au bord gauche des étiquettes, pas à celui de l'axe
    for ax, titre in zip(axes, ["(a) Patches : mesurée (RAPL)", "(b) Encodage HM : estimée (temps)"]):
        x0 = min(tl.get_window_extent().x0 for tl in ax.get_yticklabels())
        pos = ax.get_window_extent()
        ax.set_title(titre, loc="left", x=(x0 - pos.x0) / pos.width, fontweight="bold", fontsize=13)
    haut = [Line2D([], [], marker=SEQ_MARK[q], color=SEQ_COLOR[q], linestyle="", markersize=9) for q in SEQS]
    haut.append(Patch(facecolor=to_rgba(STAGE["patch"], 0.35), hatch="////", edgecolor=BG))
    fig.legend(haut, SEQS + ["hachuré : lecture indicative"], loc="outside upper center", ncol=5, fontsize=12)
    sauver(fig, "sous_etapes")


# ------------------------------------------------------------------------------------------------ 3. sensibilité
def f_sensibilite():
    s = pd.read_csv(ART / "modele_sensibilite.csv")
    ordre = [("attributeQP", "QP attribut", "de −12 à 48", STAGE["att"], True),
             ("geometryQP", "QP géométrie", "de −12 à 38", STAGE["geo"], True),
             ("nnNormalEstimation", "voisins k", "de 5 à 64", STAGE["patch"], True),
             ("iterationCountRefineSegmentation", "itérations de raffinement", "de 1 à 50", STAGE["patch"], False)]
    fig, ax = fig_px(960, 580)
    ax.grid(axis="x", zorder=0)
    ax.set_axisbelow(True)
    etiq = []
    for i, (p, nom, dom, coul, plein) in enumerate(ordre):
        g = s[s.parametre == p]
        lo, hi = g.min_pct.mean(), g.max_pct.mean()
        ax.barh(i, hi - lo, left=lo, height=0.5, color=coul if plein else BG, edgecolor=coul, linewidth=2.2, zorder=3)
        ax.plot([g.min_pct.min(), g.max_pct.max()], [i, i], color=INK, lw=1.2, zorder=4)
        for v in (g.min_pct.min(), g.max_pct.max()):
            ax.plot([v, v], [i - 0.15, i + 0.15], color=INK, lw=1.2, zorder=4)
        ax.text(g.max_pct.max() + 1.8, i, f"{g.etendue_pct.mean():.0f} %", va="center", fontsize=15, fontweight="bold", color=INK)
        etiq.append(f"{nom}\n{dom}")
    ax.axvline(0, color=AXIS, lw=1.2, zorder=2)
    ax.set_yticks(range(4))
    ax.set_yticklabels(etiq, fontsize=12.5)
    ax.invert_yaxis()
    ax.set_xlim(-14, 82)
    ax.set_xlabel("variation de l’énergie (%)")
    fmt_axe(ax)
    sauver(fig, "sensibilite")


# ------------------------------------------------------------------------------------------------ 4. threads
def f_threads():
    t = pd.read_csv(ART / "threads_effets.csv")
    fig, axes = fig_px(1664, 480, 1, 3, sharex=True)
    for ax, (cle, titre) in zip(axes, [("temps", "(a) Temps"), ("energie", "(b) Énergie"), ("puissance", "(c) Puissance")]):
        ax.grid(axis="y", zorder=0)
        ax.set_axisbelow(True)
        for q in SEQS:
            g = t[t.sequence == q].sort_values("nbThread")
            ax.errorbar(g.nbThread, g[f"d_{cle}_pct"], yerr=g[f"d_{cle}_ic"], fmt="-" + SEQ_MARK[q], ms=7.5, lw=2.0,
                        capsize=3, elinewidth=1.0, color=SEQ_COLOR[q], mec=BG, mew=0.8, zorder=3)
        ax.axhline(0, color=AXIS, lw=1.1, zorder=2)
        ax.set_xticks([1, 2, 4, 6])
        ax.set_xlabel("threads d’encodage")
        ax.set_title(titre, loc="left", fontweight="bold")
        fmt_axe(ax, "y")
    axes[0].set_ylabel("écart à 1 thread (%)")
    fig.legend([Line2D([], [], marker=SEQ_MARK[q], color=SEQ_COLOR[q], lw=2.0, markersize=8) for q in SEQS], SEQS,
               loc="outside upper center", ncol=4, fontsize=12.5)
    sauver(fig, "threads")


# ------------------------------------------------------------------------------------------------ 5. modèle de coût
def f_modele():
    r = pd.read_csv(ART / "modele_loso.csv")
    r = r[r.cible == "E_enc_j"]
    modeles = [("M0", "M0 naïf", "#B9B8B0"), ("M1", "M1 linéaire", "#EDA100"), ("M2", "M2 par étape", "#4A3AA7"),
               ("M3", "M3 boosting", "#E87BA4"), ("M4", "M4 calibré (a posteriori)", STAGE["patch"])]
    fig, ax = fig_px(1000, 580)
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)
    larg = 0.16
    for k, (m, nom, c) in enumerate(modeles):
        v = r[r.modele == m].set_index("sequence_test").loc[SEQS].mape.to_numpy()
        barres = ax.bar(np.arange(4) + (k - 2) * larg, v, width=larg * 0.92, color=c, zorder=3, label=nom,
                        hatch="////" if m == "M4" else None, edgecolor=BG if m == "M4" else c, linewidth=0)
        if m == "M4":
            for b, val in zip(barres, v):
                ax.text(b.get_x() + b.get_width() / 2, val + 0.9, fr(val, 1), ha="center", va="bottom", fontsize=13,
                        fontweight="bold", color=INK)
    ax.axhline(25, color=SOFT, lw=1.3, ls=(0, (4, 3)), zorder=2)
    ax.text(-0.44, 24.2, "seuil de 25 % fixé à l’avance (H2)", fontsize=12, color=SOFT, ha="left", va="top")
    ax.set_xticks(range(4))
    ax.set_xticklabels(SEQS)
    ax.set_ylim(0, 52)
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylabel("erreur relative moyenne\n(MAPE, %)")
    ax.legend(loc="upper left", fontsize=11.5, frameon=True, facecolor=BG, edgecolor="none", framealpha=1.0)   # cadre uni : la grille ne barre plus les libellés
    fmt_axe(ax, "y")
    sauver(fig, "modele_mape")


# ------------------------------------------------------------------------------------------------ 6. ablation de M4
def f_ablation():
    a = pd.read_csv(ART / "ablation_m4.csv")
    variantes = [("M4 complet", STAGE["patch"]), ("sans effets relatifs", "#8A93A8"), ("sans calibration", STAGE["geo"])]
    fig, ax = fig_px(1000, 580)
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)
    larg = 0.25
    for k, (v, c) in enumerate(variantes):
        val = a[a.variante == v].set_index("sequence_test").loc[SEQS].mape.to_numpy()
        barres = ax.bar(np.arange(4) + (k - 1) * larg, val, width=larg * 0.92, color=c, zorder=3, label=v,
                        hatch="////" if k == 0 else None, edgecolor=BG if k == 0 else c, linewidth=0)
        for b, x in zip(barres, val):
            ax.text(b.get_x() + b.get_width() / 2, x + 0.35, fr(x, 1), ha="center", va="bottom", fontsize=11.5,
                    fontweight="bold" if k == 0 else "normal", color=INK)
    ax.set_xticks(range(4))
    ax.set_xticklabels(SEQS)
    ax.set_ylim(0, 21)
    ax.set_xlim(-0.55, 3.55)
    ax.set_ylabel("erreur relative moyenne\n(MAPE, %)")
    ax.legend(loc="upper center", fontsize=11.5, frameon=True, facecolor=BG, edgecolor="none", framealpha=1.0)
    fmt_axe(ax, "y")
    sauver(fig, "ablation")


if __name__ == "__main__":
    runs = pd.read_csv(ART / "runs.csv")
    f_carte(runs)
    f_sous_etapes()
    f_sensibilite()
    f_threads()
    f_modele()
    f_ablation()
