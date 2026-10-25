"""Figure de controle de plausibilite : notre pilote vs Liu et al. 2019.

REGLE RESPECTEE : comparaison au niveau de l'EXECUTION ENTIERE uniquement,
jamais par etape -- Liu ne publie aucune decomposition par etape (voir
docs/D2_VERIFICATION_REFERENCES.md). Ce graphique ne doit jamais etre lu
comme "notre etape X contre son etape X".

Usage :
    python analysis/fig_compare_liu.py
    python analysis/fig_compare_liu.py --runs data/incoming/energymap_runs_20frames.csv --out figures/mesure_20frames

La mesure affichee est LUE dans le CSV large de Mohamed (colonnes elapsed_s,
frame_count, sequence, run_status) : plus aucune valeur codee en dur.
"""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
from palette import theme  # noqa: E402

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "sans-serif"],
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.titleweight": "600",
    "figure.dpi": 130,
})


def style_axes(ax, t):
    ax.set_facecolor(t["surface"])
    ax.figure.set_facecolor(t["surface"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(t["axis"])
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=t["muted"], length=3, labelsize=8.5)
    ax.yaxis.label.set_color(t["ink_soft"])
    ax.title.set_color(t["ink"])


def load_runs(path):
    """Duree totale (elapsed_s) des executions reussies, lue dans le CSV de Mohamed."""
    d = pd.read_csv(path)
    d = d[(d["run_status"] == "success") & (d["exit_code"] == 0)]
    if d.empty:
        raise SystemExit(f"Aucune execution reussie dans {path}")
    for col in ("sequence", "frame_count"):
        if d[col].nunique() != 1:
            raise SystemExit(f"{path} melange plusieurs valeurs de {col} : "
                             f"filtrer avant de tracer ce controle.")
    return d["sequence"].iloc[0], int(d["frame_count"].iloc[0]), d["elapsed_s"].astype(float)


def make_figure(dark, out_path, runs_path):
    t = theme(dark)
    colors = t["series"]

    sequence, n_frames, elapsed = load_runs(runs_path)
    n_runs = len(elapsed)
    our_mean_s = float(elapsed.mean())
    our_std_s = float(elapsed.std(ddof=1)) if n_runs > 1 else 0.0
    our_label = (f"Notre mesure\n({sequence}, {n_frames} frames,\n"
                 f"Fedora, moyenne n={n_runs})")

    # Liu et al. 2019 : UNE frame, longdress_vox10_1300, i7-8700K (Tables II/VIII).
    liu_case1_1frame = 177.87   # sans perte
    liu_case3_1frame = 159.19   # avec perte -- condition la plus proche de la notre
    liu_label_1f = "Liu 2019\n(longdress, 1 frame,\ni7-8700K, avec perte)"

    # Extrapolation NAIVE : 10x le temps d'1 frame. Sert a montrer que
    # l'amortissement inter-frames rend ce calcul trop pessimiste -- ce
    # n'est PAS une prediction qu'on defend, juste un repere affiche a part.
    naive_nx = liu_case3_1frame * n_frames

    labels = [our_label, liu_label_1f, f"Extrapolation naïve\n{n_frames} × 1 frame\n(non défendue)"]
    values = [our_mean_s, liu_case3_1frame, naive_nx]
    bar_colors = [colors[0], colors[2], t["muted"]]

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    y = np.arange(len(labels))
    ax.barh(y, values, height=0.55, color=bar_colors)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=t["ink_soft"], fontsize=8.8)
    ax.invert_yaxis()
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)

    span = max(values)
    for yi, v in enumerate(values):
        ax.text(v + span * 0.015, yi, f"{v:,.0f} s", va="center",
                fontsize=9, color=t["ink"], fontweight="600")
    ax.set_xlim(0, span * 1.22)
    ax.set_xlabel("secondes (temps total de l'exécution)", color=t["ink_soft"])

    ax.set_title("Contrôle de plausibilité — exécution entière, PAS par étape",
                 loc="left", pad=14)
    fig.text(0.01, 0.085,
             f"Notre mesure ({our_mean_s:,.1f} s ± {our_std_s:.1f} pour {n_frames} frames) reste sous "
             f"l'extrapolation naïve\n({n_frames} × 1 frame) — cohérent : l'encodage multi-frames "
             f"amortit le coût HEVC.",
             fontsize=8, color=t["muted"])
    fig.text(0.01, 0.01,
             "Liu et al. 2019 ne publie qu'un temps par exécution, jamais par étape : cette\n"
             "figure ne compare PAS nos étapes individuelles à la littérature.",
             fontsize=7.6, color=t["muted"], style="italic")

    style_axes(ax, t)
    fig.subplots_adjust(left=0.30, right=0.96, top=0.86, bottom=0.27)
    fig.savefig(out_path, facecolor=t["surface"])
    print(f"ecrit -> {out_path}")
    print(f"  notre moyenne ({n_runs} runs) : {our_mean_s:.1f} s  (ecart-type {our_std_s:.1f}, "
          f"{our_mean_s / n_frames:.1f} s/frame)")
    print(f"  Liu 1 frame (sans perte) : {liu_case1_1frame} s")
    print(f"  Liu 1 frame (avec perte) : {liu_case3_1frame} s")
    print(f"  extrapolation naive {n_frames}x : {naive_nx:.1f} s  "
          f"(notre mesure = {100 * our_mean_s / naive_nx:.0f} % de ce repere)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("Usage")[0])
    ap.add_argument("--runs", default=str(ROOT / "data" / "incoming" / "energymap_runs_20frames.csv"),
                    help="CSV large de Mohamed (une ligne par execution)")
    ap.add_argument("--out", default=str(ROOT / "figures" / "mesure_20frames"),
                    help="dossier de sortie")
    ap.add_argument("--dark", action="store_true")
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    make_figure(dark=args.dark, out_path=out_dir / "fig5_plausibilite_vs_liu2019.png",
                runs_path=args.runs)
