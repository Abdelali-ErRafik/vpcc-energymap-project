#!/usr/bin/env python3
"""Figures EnergyMap — tache B4.

    python analysis/figures.py
    python analysis/figures.py --dark --out figures/

Produit :
  fig1_time_by_stage      temps moyen par etape, avec IC 95 %
  fig2_energy_by_stage    energie par etape — UNIQUEMENT si attribuable
  fig3_variability        dispersion entre executions (boite a moustaches)

Comparaison 2-plateformes (Fedora vs Windows) abandonnee le 24/10 : RAPL est
bloque sur Windows sans droits admin, et ce n'etait utile qu'a cette
comparaison. Voir docs/A_REGLER_AVEC_MOHAMED.md.

Regles appliquees (voir le skill dataviz) :
  - une seule echelle par figure, jamais deux axes y
  - etiquettes directes sur chaque barre : la couleur ne porte jamais
    seule l'information
  - grille et axes en retrait
  - unites, nombre d'observations et perimetre de mesure toujours affiches
"""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import STAGES, DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402
from palette import theme, stage_colors  # noqa: E402
from stats import load, per_run_totals, summarise  # noqa: E402
from incertitude import barres_erreur  # noqa: E402

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "sans-serif"],
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.titleweight": "600",
    "figure.dpi": 130,
})


def style_axes(ax, t, xlabel=None, ylabel=None):
    ax.set_facecolor(t["surface"])
    ax.figure.set_facecolor(t["surface"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(t["axis"])
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=t["muted"], length=3, labelsize=8.5)
    ax.xaxis.label.set_color(t["ink_soft"])
    ax.yaxis.label.set_color(t["ink_soft"])
    ax.title.set_color(t["ink"])
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)


def fig_time_by_stage(stages, out, dark, platform=None):
    t, colors = theme(dark), stage_colors(dark)
    df = stages if platform is None else stages[stages["platform"] == platform]
    if df.empty:
        return None
    summary = summarise(df, "wall_ms")
    if platform:
        summary = summary[summary["platform"] == platform]
    summary = summary.sort_values("mean")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(summary))
    vals = summary["mean"] / 1000.0           # secondes : plus lisible
    # fillna(0) seul dessinerait une barre nulle = "mesure precisement".
    # Ici l'absence est signalee par un asterisque sur l'etiquette.
    err_brut, sans_ic, _ = barres_erreur(summary["ci95_half"])
    err = err_brut / 1000.0

    ax.barh(y, vals, height=0.62, color=[colors[s] for s in summary["stage"]],
            xerr=err, error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.1, "capsize": 3})
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{nom} *" if manque else nom
         for nom, manque in zip(summary["stage"], sans_ic)],
        color=t["ink_soft"])
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)

    # Etiquette directe : l'information ne repose jamais sur la couleur seule.
    span = float(vals.max()) if len(vals) else 1.0
    for yi, (v, e, share) in enumerate(zip(vals, err, summary["share_pct"])):
        ax.text(v + e + span * 0.02, yi, f"{v:,.1f} s  ({share:.0f} %)",
                va="center", fontsize=8.5, color=t["ink"])
    ax.set_xlim(0, span * 1.30)

    n = int(summary["n_runs"].max())
    label = platform or "toutes plateformes"
    ax.set_title(f"Temps par etape — {label}", loc="left", pad=12)
    note = (f"Moyenne sur {n} executions, barres = IC 95 %. "
            f"Temps horloge (wall-clock).")
    if sans_ic.any():
        # Une barre absente n'est pas une barre nulle : il faut l'ecrire.
        note += (f"  * = {int(sans_ic.sum())} etape(s) a n<2 : "
                 f"incertitude INCONNUE, pas nulle.")
    fig.text(0.01, 0.015, note, fontsize=7.5, color=t["muted"])
    style_axes(ax, t, xlabel="secondes")
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    p = out / f"fig1_time_by_stage{'_' + platform if platform else ''}.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_energy_by_stage(stages, out, dark):
    """Energie par etape — seulement la ou l'attribution est valide.

    Les lignes sans mesure sont EXCLUES, jamais comptees comme zero.
    Si aucune plateforme n'a de mesure, la figure n'est pas produite :
    mieux vaut pas de figure qu'une figure trompeuse.
    """
    t, colors = theme(dark), stage_colors(dark)
    have = stages[stages["energy_j"].notna()]
    if have.empty:
        print("  fig2 : aucune mesure d'energie — figure NON produite (c'est volontaire).")
        return None

    plats = sorted(have["platform"].unique())
    summary = summarise(have, "energy_j")
    summary = summary.sort_values("mean")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    y = np.arange(len(summary))
    vals = summary["mean"]
    err_brut, sans_ic, _ = barres_erreur(summary["ci95_half"])
    err = err_brut

    ax.barh(y, vals, height=0.62, color=[colors[s] for s in summary["stage"]],
            xerr=err, error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.1, "capsize": 3})
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{nom} *" if manque else nom
         for nom, manque in zip(summary["stage"], sans_ic)],
        color=t["ink_soft"])
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)

    span = float(vals.max()) if len(vals) else 1.0
    for yi, (v, e, share) in enumerate(zip(vals, err, summary["share_pct"])):
        ax.text(v + e + span * 0.02, yi, f"{v:,.0f} J  ({share:.0f} %)",
                va="center", fontsize=8.5, color=t["ink"])
    ax.set_xlim(0, span * 1.30)

    dom = sorted(have["energy_domain"].dropna().unique())
    ax.set_title(f"Energie par etape — {', '.join(plats)}", loc="left", pad=12)
    fig.text(0.01, 0.015,
             f"Perimetre : domaine RAPL {'/'.join(dom)} — exclut ecran, SSD, Wi-Fi, DRAM, "
             f"GPU discret (TMC2 ne l'utilise pas : 0 code CUDA/OpenCL, parallelisme TBB). "
             f"Plateformes sans mesure exclues, jamais comptees comme zero."
             + (f"  * = {int(sans_ic.sum())} etape(s) a n<2 : incertitude "
                f"INCONNUE, pas nulle." if sans_ic.any() else ""),
             fontsize=7.5, color=t["muted"])
    style_axes(ax, t, xlabel="joules")
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    p = out / "fig2_energy_by_stage.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_variability(stages, out, dark, platform=None):
    """Dispersion entre executions : distinguer un vrai ecart du bruit."""
    t, colors = theme(dark), stage_colors(dark)
    df = stages if platform is None else stages[stages["platform"] == platform]
    totals = per_run_totals(df, "wall_ms")
    data, labels, cols = [], [], []
    for s in STAGES:
        v = (totals[totals["stage"] == s]["wall_ms"] / 1000.0).dropna().tolist()
        if len(v) >= 2:
            data.append(v)
            labels.append(s)
            cols.append(colors[s])
    if not data:
        return None

    fig, ax = plt.subplots(figsize=(8, 4.2))
    bp = ax.boxplot(data, vert=False, patch_artist=True, widths=0.55,
                    medianprops={"color": t["ink"], "linewidth": 1.4},
                    whiskerprops={"color": t["axis"]},
                    capprops={"color": t["axis"]},
                    flierprops={"marker": "o", "markersize": 3.5,
                                "markerfacecolor": t["muted"],
                                "markeredgecolor": "none"})
    for patch, c in zip(bp["boxes"], cols):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)
        patch.set_edgecolor(t["surface"])
        patch.set_linewidth(1.5)

    ax.set_yticklabels(labels, color=t["ink_soft"])
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    label = platform or "toutes plateformes"
    ax.set_title(f"Variabilite entre executions — {label}", loc="left", pad=12)
    fig.text(0.01, 0.015,
             "Une boite large signifie que l'ecart observe peut etre du bruit, pas un effet.",
             fontsize=7.5, color=t["muted"])
    style_axes(ax, t, xlabel="secondes par execution")
    fig.tight_layout(rect=(0, 0.04, 1, 1))

    p = out / f"fig3_variability{'_' + platform if platform else ''}.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--out", default="figures")
    ap.add_argument("--dark", action="store_true")
    args = ap.parse_args()

    stages, _ = load(args.stages, args.metadata)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("Generation des figures...")
    produced = [
        fig_time_by_stage(stages, out, args.dark, platform="fedora"),
        fig_energy_by_stage(stages, out, args.dark),
        fig_variability(stages, out, args.dark, platform="fedora"),
    ]
    for p in produced:
        if p:
            print(f"  ecrit -> {p}")
    print(f"\n{sum(1 for p in produced if p)} figure(s) produite(s).")


if __name__ == "__main__":
    main()
