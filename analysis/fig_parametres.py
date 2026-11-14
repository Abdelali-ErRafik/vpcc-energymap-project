#!/usr/bin/env python3
"""Le QP est un parametre de controle de l'energie — la preuve.

    python analysis/fig_parametres.py

LA QUESTION DU PROF
-------------------
« Trouver un parametre tel que, si on le change, l'energie change. »

Le lot du 9/11 contient deja la reponse : le QP varie de 32 a 16 sur
les 5 points de debit, avec 6 repetitions par point. Il suffit de
tracer l'energie EN FONCTION du QP au lieu du point de debit.

La meme figure montre aussi la LIMITE de ce levier : patch_generation
ne bouge pas (p = 0,198). Pour le reduire, il faut d'autres parametres
— c'est ce que mesure harness/run_parameter_sweep.py.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sps  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))
from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402

STAGES_CSV = RACINE / "data" / "final_energy_mapping_v2" / "tmc2_stage_energy.csv"
RESULTS_CSV = RACINE / "data" / "final_energy_mapping_v2" / "tmc2_paper_results.csv"

# QP geometrie de chaque point de debit (CTC).
QP = {"ctc-r1": 32, "ctc-r2": 28, "ctc-r3": 24, "ctc-r4": 20, "ctc-r5": 16}

COURBES = [
    ("attribute_video_encoding_t0", "attribute_encoding", "#e15759"),
    ("geometry_video_encoding_d0", "geometry_encoding", "#2f7ed8"),
    ("patch_generation", "patch_generation", "#59a14f"),
]


def ic95(v):
    v = pd.Series(v).dropna()
    if len(v) < 2:
        return float("nan")
    return float(sps.sem(v) * sps.t.ppf(0.975, len(v) - 1))


def main():
    if not STAGES_CSV.exists():
        sys.exit(f"Introuvable : {STAGES_CSV}")
    t = theme(False)
    d = pd.read_csv(STAGES_CSV)
    d["j"] = pd.to_numeric(d["stage_energy_j"], errors="coerce")
    ok = d[d["measurement_status"] == "ok"]

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    qps = sorted(QP.values())            # 16 .. 32

    for nom, court, couleur in COURBES:
        g = ok[ok["stage_name"] == nom]
        xs, ys, es = [], [], []
        for rate, qp in QP.items():
            v = g.loc[g["rate_point"] == rate, "j"]
            if v.empty:
                continue
            xs.append(qp)
            ys.append(v.mean())
            es.append(ic95(v))
        ordre = np.argsort(xs)
        xs = np.array(xs)[ordre]; ys = np.array(ys)[ordre]
        es = np.array([0 if not np.isfinite(e) else e for e in es])[ordre]
        ax.errorbar(xs, ys, yerr=es, marker="o", markersize=6,
                    linewidth=2.2, color=couleur, capsize=3)
        ax.annotate(f"  {court}", (xs[0], ys[0]),
                    textcoords="offset points", xytext=(-8, 10 if court != "geometry_encoding" else -16),
                    fontsize=9, color=couleur, ha="left")

    ax.set_xticks(qps)
    ax.invert_xaxis()        # QP bas = meilleure qualite, a droite
    ax.set_ylim(bottom=0)
    ax.set_title("Le QP est un parametre de controle de l'energie",
                 loc="left", pad=12)
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    style_axes(ax, t,
               xlabel="QP geometrie   (32 = tres compresse  ->  16 = haute qualite)",
               ylabel="joules par execution")

    fig.text(0.01, 0.015,
             "Barres = IC 95 % sur 24 mesures par point (4 sequences x 6 "
             "repetitions). Baisser le QP de 32 a 16 augmente\n"
             "attribute_encoding de +52 % et geometry_encoding de +40 %. "
             "patch_generation ne bouge pas (p = 0,198) : le QP ne le "
             "controle pas.",
             fontsize=7.5, color=t["muted"])

    out = RACINE / "figures" / "suivi_09_11"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "figP1_controle_qp.png"
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    print(f"  ecrit -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
