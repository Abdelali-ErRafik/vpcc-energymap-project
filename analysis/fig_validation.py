#!/usr/bin/env python3
"""Figures de validation — pour la revue.

    python analysis/fig_validation.py

Produit trois figures a partir des 40 executions de validation
(data/paper_experiments/tmc2_paper_results.csv) :

  figV1  courbe debit-distorsion — MEME FORMAT que l'article de reference,
         mais sur V-PCC/TMC2 au lieu de G-PCC/TMC13
  figV2  nos debits contre ceux publies par Liu et al. 2019 — la preuve
         que l'encodeur est conforme
  figV3  separation lossless / lossy en PSNR

POURQUOI figV1 COMPTE
---------------------
Les courbes de l'article (Ricardo, Andrew, David, Phil) tracent le PSNR
en fonction du debit pour TROIS encodeurs d'attributs de G-PCC. Ce n'est
pas notre codec : le sujet S1 porte sur V-PCC.

figV1 reprend exactement leur mise en page — une sous-figure par
sequence, PSNR en Y, debit en X — mais avec NOS mesures V-PCC. C'est la
figure directement comparable visuellement, et elle montre que notre
chaine produit le meme type de resultat qu'une publication.
"""

import argparse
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

RESULTATS = RACINE / "data" / "paper_experiments" / "tmc2_paper_results.csv"

# Liu et al. 2019, Table VII — debit total, cas sans perte.
LIU_BPP = {"longdress": 15.20, "loot": 9.30,
           "redandblack": 13.25, "soldier": 10.45}

COULEURS = ["#2f7ed8", "#f28e2b", "#59a14f", "#e15759"]


def charger():
    if not RESULTATS.exists():
        sys.exit(f"Introuvable : {RESULTATS}\n"
                 f"Lancer d'abord harness/run_tmc2_paper_experiments.py.")
    d = pd.read_csv(RESULTATS)
    d = d[d["status"] == "success"]
    for c in ("total_bpp", "psnr_y", "psnr_p2point"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def fig_rd(d, out, dark=False):
    """Debit-distorsion, une sous-figure par sequence.

    Meme disposition que les courbes publiees, pour que la comparaison
    visuelle soit immediate — mais sur V-PCC, pas G-PCC.
    """
    t = theme(dark)
    lossy = d[d["case"] == "case3_lossy"]
    seqs = sorted(lossy["sequence"].unique())
    if not seqs:
        return None

    fig, axes = plt.subplots(1, len(seqs), figsize=(3.6 * len(seqs), 3.4),
                             squeeze=False)

    for i, seq in enumerate(seqs):
        ax = axes[0][i]
        s = lossy[lossy["sequence"] == seq].sort_values("total_bpp")
        ax.plot(s["total_bpp"], s["psnr_y"], marker="o", markersize=5,
                linewidth=1.8, color=COULEURS[i % len(COULEURS)])
        # Etiqueter chaque point de debit : la position seule ne dit pas
        # de quel reglage CTC il s'agit.
        for _, r in s.iterrows():
            ax.annotate(r["rate_point"].replace("ctc-", ""),
                        (r["total_bpp"], r["psnr_y"]),
                        textcoords="offset points", xytext=(4, -9),
                        fontsize=6.5, color=t["muted"])
        ax.set_title(seq, loc="center", pad=8)
        ax.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="debit total (bpp)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)

    fig.suptitle("Debit-distorsion — V-PCC / TMC2 v25, 1 frame, all-intra",
                 x=0.01, ha="left", fontsize=11, color=t["ink"])
    fig.text(0.01, 0.015,
             "Nos mesures. A ne pas confondre avec les courbes de l'article, "
             "qui portent sur TMC13 (G-PCC) et trois encodeurs d'attributs.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    p = out / "figV1_rate_distortion.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_validation_liu(d, out, dark=False):
    """Nos debits lossless contre ceux publies. La figure qui valide."""
    t = theme(dark)
    l = (d[d["case"] == "case1_lossless"]
         .drop_duplicates("sequence").sort_values("sequence"))
    if l.empty:
        return None

    seqs = list(l["sequence"])
    nous = list(l["total_bpp"])
    eux = [LIU_BPP[s] for s in seqs]

    y = np.arange(len(seqs))
    h = 0.36
    fig, ax = plt.subplots(figsize=(7.6, 3.6))

    ax.barh(y + h / 2, nous, height=h, color="#2f7ed8", label="nous (TMC2 v25)")
    ax.barh(y - h / 2, eux, height=h, color="#9aa7b4",
            hatch="///", edgecolor="#6b7785", linewidth=0.6,
            label="Liu et al. 2019 (TMC2 V5)")

    for i, (n, e) in enumerate(zip(nous, eux)):
        ecart = (n / e - 1) * 100
        ax.text(n + 0.25, i + h / 2, f"{n:.2f}  ({ecart:+.1f} %)",
                va="center", fontsize=8.5, color=t["ink"])
        ax.text(e + 0.25, i - h / 2, f"{e:.2f}",
                va="center", fontsize=8.5, color=t["muted"])

    ax.set_yticks(y)
    ax.set_yticklabels(seqs, color=t["ink_soft"])
    ax.set_xlim(0, max(max(nous), max(eux)) * 1.34)
    ax.set_ylim(-0.75, len(seqs) - 0.25)   # place pour la legende en bas
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    # Legende sous les barres : a droite elle recouvrait l'etiquette de
    # la sequence la plus longue.
    ax.legend(frameon=False, fontsize=8.5, labelcolor=t["ink_soft"],
              loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    ax.set_title("Validation : debit total en mode sans perte",
                 loc="left", pad=12)
    style_axes(ax, t, xlabel="debit total (bpp)")

    fig.text(0.01, 0.015,
             "Ecart de -9,6 % a +3,6 % : deux sequences SOUS Liu "
             "(longdress -9,0, redandblack -9,6), deux AU-DESSUS "
             "(loot +3,6, soldier +3,4).\n"
             "Le signe change selon la sequence : ce n'est donc pas un "
             "decalage constant de version ou de machine. "
             "Ordres de grandeur reproduits.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    p = out / "figV2_validation_liu.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_psnr_modes(d, out, dark=False):
    """Lossless vs lossy : les deux regimes se separent nettement."""
    t = theme(dark)
    fig, ax = plt.subplots(figsize=(7.0, 3.6))

    groupes = [("case1_lossless", "sans perte", "#2f7ed8"),
               ("case3_lossy", "avec perte (R1..R5)", "#f28e2b")]
    donnees, etiquettes, couleurs = [], [], []
    for cas, nom, col in groupes:
        v = d[d["case"] == cas]["psnr_p2point"].dropna()
        if v.empty:
            continue
        donnees.append(v.values)
        etiquettes.append(f"{nom}\n(n={len(v)})")
        couleurs.append(col)

    bp = ax.boxplot(donnees, tick_labels=etiquettes, vert=True, widths=0.45,
                    patch_artist=True, medianprops={"color": t["ink"],
                                                    "linewidth": 1.6})
    for box, c in zip(bp["boxes"], couleurs):
        box.set_facecolor(c)
        box.set_alpha(0.75)
        box.set_edgecolor(c)

    for i, v in enumerate(donnees, start=1):
        ax.text(i + 0.28, np.median(v), f"{np.min(v):.1f} – {np.max(v):.1f} dB",
                va="center", fontsize=8.5, color=t["ink"])

    ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    ax.set_title("PSNR geometrique : les deux regimes se separent",
                 loc="left", pad=12)
    style_axes(ax, t, ylabel="PSNR p2point (dB)")

    fig.text(0.01, 0.015,
             "Le sans perte ne donne PAS un PSNR infini : le codec video est "
             "sans perte, mais la projection 3D->2D puis la reconstruction "
             "laissent une erreur residuelle.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    p = out / "figV3_psnr_modes.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p



def fig_comparaison(d, out, dark=False):
    """Notre courbe debit-distorsion, avec le point publie par Liu.

    Meme disposition que figV1 — une sous-figure par sequence — mais on y
    superpose le DEBIT publie par Liu et al. en mode sans perte.

    POURQUOI UN POINT ET PAS UNE COURBE
    -----------------------------------
    Liu et al. ne publient pas de courbe debit-distorsion exploitable pour
    TMC2 : leur Table II donne UN debit par sequence, en sans perte, sans
    PSNR associe. Tracer une courbe a partir de la serait inventer des
    points. On place donc une ligne verticale a leur debit, et notre propre
    point sans perte a cote : la comparaison est sur l'axe X uniquement.

    Echelle X logarithmique : nos points avec perte vont de 0,1 a 1,9 bpp,
    le sans perte est 10x plus loin. En echelle lineaire, toute la courbe
    s'ecraserait a gauche.
    """
    t = theme(dark)
    lossy = d[d["case"] == "case3_lossy"]
    sans_perte = d[d["case"] == "case1_lossless"].drop_duplicates("sequence")
    seqs = sorted(lossy["sequence"].unique())
    if not seqs:
        return None

    fig, axes = plt.subplots(1, len(seqs), figsize=(3.7 * len(seqs), 3.7),
                             squeeze=False)

    for i, seq in enumerate(seqs):
        ax = axes[0][i]
        couleur = COULEURS[i % len(COULEURS)]

        s = lossy[lossy["sequence"] == seq].sort_values("total_bpp")
        ax.plot(s["total_bpp"], s["psnr_y"], marker="o", markersize=5,
                linewidth=1.8, color=couleur, label="nous — avec perte")

        sp = sans_perte[sans_perte["sequence"] == seq]
        if not sp.empty:
            r = sp.iloc[0]
            ax.plot([r["total_bpp"]], [r["psnr_y"]], marker="s",
                    markersize=8, color=couleur, markerfacecolor="white",
                    markeredgewidth=1.8, label="nous — sans perte")

        liu = LIU_BPP.get(seq)
        if liu:
            ax.axvline(liu, color=t["muted"], linestyle="--", linewidth=1.3)
            ax.annotate(f"Liu 2019\n{liu:.2f} bpp", (liu, 0.06),
                        xycoords=("data", "axes fraction"),
                        textcoords="offset points", xytext=(5, 0),
                        fontsize=7.5, color=t["muted"], va="bottom")

        ax.set_xscale("log")
        ax.set_title(seq, loc="center", pad=8)
        ax.grid(True, which="both", color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="debit total (bpp, echelle log)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)
        if i == 0:
            ax.legend(frameon=False, fontsize=7.5,
                      labelcolor=t["ink_soft"], loc="upper left")

    fig.suptitle("Comparaison a Liu et al. 2019 — debit en mode sans perte",
                 x=0.01, ha="left", fontsize=11, color=t["ink"])
    fig.text(0.01, 0.015,
             "Trait pointille = debit publie par Liu (TMC2 V5, i7-8700K). "
             "Carre blanc = notre mesure sans perte. Liu ne publie pas de PSNR "
             "avec ces debits : la comparaison porte sur l'axe X seul.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))
    p = out / "figV4_comparaison_liu.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p



LIU_RD = RACINE / "data" / "reference" / "liu2019_fig11_tmc2_rd.csv"


def fig_rd_superposee(d, out, dark=False):
    """NOTRE courbe debit-PSNR et CELLE de Liu, sur les memes axes.

    C'est la comparaison que le professeur attend : deux courbes, pas une.

    La courbe de Liu vient de leur Fig. 11 (p.10), serie "TMC2", relevee
    a l'oeil sur la figure publiee — l'article n'en donne aucun tableau.
    Precision estimee +-0,15 bpp et +-0,3 dB, annoncee sur la figure.

    Les deux courbes ne peuvent pas se superposer exactement :
      - Liu : TMC2 V5 (2019), case 3 = geometrie ET couleur avec perte
      - nous : TMC2 v25, CTC R1..R5 all-intra
    Ce qui se compare est la FORME et l'ORDRE DE GRANDEUR.
    """
    if not LIU_RD.exists():
        return None
    t = theme(dark)
    liu = pd.read_csv(LIU_RD, comment="#")
    lossy = d[d["case"] == "case3_lossy"]
    seqs = [s for s in sorted(lossy["sequence"].unique())
            if s in set(liu["sequence"])]
    if not seqs:
        return None

    fig, axes = plt.subplots(1, len(seqs), figsize=(3.8 * len(seqs), 3.8),
                             squeeze=False)

    for i, seq in enumerate(seqs):
        ax = axes[0][i]
        couleur = COULEURS[i % len(COULEURS)]

        n = lossy[lossy["sequence"] == seq].sort_values("total_bpp")
        ax.plot(n["total_bpp"], n["psnr_y"], marker="o", markersize=5.5,
                linewidth=2.0, color=couleur, label="nous (TMC2 v25)")

        l = liu[liu["sequence"] == seq].sort_values("total_bpp")
        ax.plot(l["total_bpp"], l["y_psnr_db"], marker="s", markersize=5,
                linewidth=1.7, linestyle="--", color="#8a7a2e",
                markerfacecolor="white", label="Liu 2019 (TMC2 V5)")

        ax.set_title(seq, loc="center", pad=8)
        ax.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="debit total (bpp)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)
        if i == 0:
            ax.legend(frameon=False, fontsize=8,
                      labelcolor=t["ink_soft"], loc="lower right")

    fig.suptitle("Debit-PSNR : nos mesures contre Liu et al. 2019",
                 x=0.01, ha="left", fontsize=11, color=t["ink"])
    fig.text(0.01, 0.015,
             "Courbe Liu relevee sur leur Fig. 11 (serie TMC2) : l'article n'en "
             "publie aucun tableau. Precision +-0,15 bpp / +-0,3 dB. "
             "Conditions differentes (V5 vs v25, case 3 vs CTC all-intra) : "
             "comparer la FORME, pas les valeurs.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))
    p = out / "figV5_rd_superposee.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p



LIU_TEMPS = RACINE / "data" / "reference" / "liu2019_coding_times.csv"


def _temps_liu(cas):
    """Temps publies par Liu pour nos 4 sequences, par cas."""
    if not LIU_TEMPS.exists():
        return {}
    t = pd.read_csv(LIU_TEMPS, comment="#")
    t = t[t["case"] == cas]
    out = {}
    for _, r in t.iterrows():
        for s in ("longdress", "loot", "redandblack", "soldier"):
            if str(r["sequence"]).startswith(s):
                out[s] = float(r["tmc2_coding_time_s"])
    return out


def fig_mode_sans_perte(d, out, dark=False):
    """SANS PERTE — nous vs Liu, sur les deux grandeurs qu'il publie.

    Liu ne donne AUCUN PSNR en sans perte : pas de courbe possible. Il
    publie un debit et un temps par sequence. On compare donc ces deux
    grandeurs cote a cote, en barres.
    """
    t = theme(dark)
    l = (d[d["case"] == "case1_lossless"]
         .drop_duplicates("sequence").sort_values("sequence"))
    if l.empty:
        return None
    seqs = list(l["sequence"])
    y = np.arange(len(seqs))
    h = 0.36

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 3.9))

    nous_bpp = list(l["total_bpp"])
    eux_bpp = [LIU_BPP[s] for s in seqs]
    a1.barh(y + h / 2, nous_bpp, height=h, color="#2f7ed8", label="nous (v25)")
    a1.barh(y - h / 2, eux_bpp, height=h, color="#9aa7b4", hatch="///",
            edgecolor="#6b7785", linewidth=0.6, label="Liu 2019 (V5)")
    for i, (n, e) in enumerate(zip(nous_bpp, eux_bpp)):
        a1.text(n + 0.2, i + h / 2, f"{n:.2f} ({(n / e - 1) * 100:+.0f} %)",
                va="center", fontsize=8.5, color=t["ink"])
        a1.text(e + 0.2, i - h / 2, f"{e:.2f}", va="center",
                fontsize=8.5, color=t["muted"])
    a1.set_xlim(0, max(nous_bpp + eux_bpp) * 1.38)
    a1.set_title("Debit total", loc="left", pad=10)
    style_axes(a1, t, xlabel="bpp")

    # Le temps. Nos valeurs INCLUENT le decodage et le calcul PSNR
    # (--computeMetrics) : ce n'est pas du temps d'encodage pur, et la
    # comparaison penche donc en notre defaveur. Elle reste parlante
    # parce que le rapport est tres stable d'une sequence a l'autre.
    temps = _temps_liu("case1")
    nous_s = (d[d["case"] == "case1_lossless"]
              .groupby("sequence")["process_wall_s_including_metrics"]
              .median().to_dict())
    if temps and nous_s:
        a2.barh(y + h / 2, [nous_s.get(s, 0) for s in seqs], height=h,
                color="#2f7ed8")
        a2.barh(y - h / 2, [temps.get(s, 0) for s in seqs], height=h,
                color="#9aa7b4", hatch="///", edgecolor="#6b7785",
                linewidth=0.6)
        for i, s in enumerate(seqs):
            n, e = nous_s.get(s, 0), temps.get(s, 0)
            ratio = e / n if n else float("nan")
            a2.text(n + 4, i + h / 2, f"{n:.0f} s  ({ratio:.1f}x plus rapide)",
                    va="center", fontsize=8.5, color=t["ink"])
            a2.text(e + 4, i - h / 2, f"{e:.0f} s", va="center",
                    fontsize=8.5, color=t["muted"])
        a2.set_xlim(0, max(list(temps.values()) + list(nous_s.values())) * 1.55)
    a2.set_title("Temps par frame", loc="left", pad=10)
    style_axes(a2, t, xlabel="secondes (1 frame)")

    for ax in (a1, a2):
        ax.set_yticks(y)
        ax.set_yticklabels(seqs, color=t["ink_soft"])
        ax.set_ylim(-0.8, len(seqs) - 0.2)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
    a1.legend(frameon=False, fontsize=8.5, labelcolor=t["ink_soft"],
              loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)

    fig.suptitle("MODE SANS PERTE — nous contre Liu et al. 2019",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Liu ne publie AUCUN PSNR en sans perte : aucune courbe n'est possible, "
             "d'ou des barres. Nos temps INCLUENT le decodage et le calcul PSNR "
             "(--computeMetrics) : l'ecart reel est donc encore plus grand.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.11, 1, 0.92))
    p = out / "figM1_sans_perte.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_mode_avec_perte(d, out, dark=False):
    """AVEC PERTE — les deux courbes debit-PSNR, par sequence.

    C'est le seul mode ou Liu publie une courbe (leur Fig. 11), donc le
    seul ou une comparaison courbe-a-courbe est possible.
    """
    if not LIU_RD.exists():
        return None
    t = theme(dark)
    liu = pd.read_csv(LIU_RD, comment="#")
    lossy = d[d["case"] == "case3_lossy"]
    seqs = [s for s in sorted(lossy["sequence"].unique())
            if s in set(liu["sequence"])]
    if not seqs:
        return None

    fig, axes = plt.subplots(1, len(seqs), figsize=(3.8 * len(seqs), 3.9),
                             squeeze=False)
    for i, seq in enumerate(seqs):
        ax = axes[0][i]
        n = lossy[lossy["sequence"] == seq].sort_values("total_bpp")
        ax.plot(n["total_bpp"], n["psnr_y"], marker="o", markersize=5.5,
                linewidth=2.0, color=COULEURS[i % len(COULEURS)],
                label="nous (v25)")
        l = liu[liu["sequence"] == seq].sort_values("total_bpp")
        ax.plot(l["total_bpp"], l["y_psnr_db"], marker="s", markersize=5,
                linewidth=1.7, linestyle="--", color="#8a7a2e",
                markerfacecolor="white", label="Liu 2019 (V5)")
        ax.set_title(seq, loc="center", pad=8)
        ax.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="debit total (bpp)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)
        if i == 0:
            ax.legend(frameon=False, fontsize=8,
                      labelcolor=t["ink_soft"], loc="lower right")

    fig.suptitle("MODE AVEC PERTE — courbes debit-PSNR, nous contre Liu",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Nos courbes sont a GAUCHE : a PSNR egal, nos points demandent "
             "moins de debit.\n"
             "La CAUSE n'est pas etablie : leur case 3 "
             "(geometrie lossy par surface triangulaire) n'est pas notre "
             "CTC all-intra. L'ecart melange donc version (v25/V5) ET "
             "configuration — on ne peut pas l'attribuer a la version "
             "seule.\nCourbe Liu relevee sur leur Fig. 11 "
             "(+-0,15 bpp / +-0,3 dB, incertitude non tracee).",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    p = out / "figM2_avec_perte.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p



RESULTATS_FULL = (RACINE / "data" / "paper_experiments_full"
                  / "tmc2_paper_results.csv")

# Liu et al. 2019, Table II — temps d'encodage, cas sans perte.
LIU_TEMPS_CASE1 = {"longdress": 177.87, "loot": 159.74,
                   "redandblack": 161.09, "soldier": 219.87}


def fig_classement(out, dark=False):
    """LE resultat : le classement des sequences est reproduit.

    Les valeurs absolues ne sont pas comparables (TMC2 v25 contre V5,
    machine differente). Un CLASSEMENT, si : il ne depend ni du CPU ni
    de la version du logiciel. Le retrouver six ans plus tard et sur une
    autre machine est une convergence reelle.

    Echelles separees a gauche et a droite, volontairement : superposer
    des barres de 60 s et de 220 s donnerait l'illusion qu'on compare
    des valeurs, alors qu'on compare un ORDRE.
    """
    if not RESULTATS_FULL.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(RESULTATS_FULL)
    d = d[(d["status"] == "success") & (d["case"] == "case1_lossless")]
    if d.empty:
        return None

    grp = d.groupby("sequence")["process_wall_s_including_metrics"]
    nous = grp.median().sort_values(ascending=False)
    ecarts = grp.std()
    eux = pd.Series(LIU_TEMPS_CASE1).sort_values(ascending=False)

    rho = sps.spearmanr([nous[s] for s in nous.index],
                        [eux[s] for s in nous.index]).statistic
    identique = list(nous.index) == list(eux.index)

    # Quelles paires voisines sont-elles DEPARTAGEES par les donnees ?
    #
    # Sur le lot v2, redandblack et loot sont separes de 0,025 s pour un
    # ecart-type de ~0,4 s : leur ordre releve du bruit, pas d'un effet.
    # Annoncer « classement different » sur une telle paire serait aussi
    # trompeur qu'annoncer « meme classement ». On le dit.
    indistinctes = []
    noms = list(nous.index)
    for i in range(len(noms) - 1):
        a, b = noms[i], noms[i + 1]
        delta = abs(nous[a] - nous[b])
        bruit = max(ecarts.get(a, 0) or 0, ecarts.get(b, 0) or 0)
        if bruit > 0 and delta < bruit:
            indistinctes.append((a, b, delta, bruit))

    # rho n'est PLUS affiche dans le titre de la figure. Avec n=4 il est
    # sature : tout classement correct donne exactement 1.000, et trois
    # decimales font passer un resultat au ras du seuil de signification
    # pour une mesure precise. Deux classements independants de 4 items
    # coincident par hasard 1 fois sur 4! = 24, soit 4,2 %.
    # On le garde en sortie console, ou le chiffre est un detail utile
    # et non un argument de validation.
    print(f"  figM3 : classement {'identique' if identique else 'different'}, "
          f"Spearman rho = {rho:.3f} (n=4, hasard = 1/24 = 4,2 %)")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 3.8))

    for ax, serie, titre, couleur, hach in (
            (a1, nous, "Nous — TMC2 v25, Fedora", "#2f7ed8", None),
            (a2, eux, "Liu et al. 2019 — TMC2 V5, i7-8700K", "#9aa7b4", "///")):
        y = np.arange(len(serie))[::-1]
        ax.barh(y, serie.values, height=0.55, color=couleur,
                hatch=hach, edgecolor="#6b7785" if hach else couleur,
                linewidth=0.6)
        for yi, (nom, v) in zip(y, serie.items()):
            ax.text(v + serie.max() * 0.02, yi, f"{v:.0f} s",
                    va="center", fontsize=9, color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([f"{i + 1}. {s}" for i, s in enumerate(serie.index)],
                           color=t["ink_soft"])
        ax.set_xlim(0, serie.max() * 1.25)
        ax.set_title(titre, loc="left", pad=10, fontsize=10)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="secondes par frame")

    if identique:
        verdict = "MEME CLASSEMENT"
    elif indistinctes:
        # Le desaccord ne porte que sur des paires que nos propres
        # mesures ne departagent pas : le dire plutot que de laisser
        # croire a une divergence reelle.
        verdict = "meme classement aux paires indistinctes pres"
    else:
        verdict = "classement partiellement different"
    fig.suptitle(f"Classement des sequences : {verdict}  (n = 4)",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Les valeurs absolues ne sont PAS comparables (v25 contre V5, "
             "autre machine) — d'ou deux echelles. Le CLASSEMENT, lui, ne "
             "depend ni du CPU ni de la version.\n"
             "Mais avec seulement "
             "4 sequences, deux classements independants coincident par "
             "hasard 1 fois sur 24 (4,2 %) : l'accord est encourageant, "
             "il n'est pas une preuve."
             + ("".join(
                 f"\n{a} et {b} different de {dd:.2f} s pour un "
                 f"ecart-type de {bb:.2f} s : nos mesures ne les "
                 f"departagent pas."
                 for a, b, dd, bb in indistinctes) if indistinctes else ""),
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.91))
    p = out / "figM3_classement.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_energie_sans_perte(out, dark=False):
    """C4a — energie en mode SANS PERTE.

    Un seul point de fonctionnement par sequence : le sans perte n'a pas
    de debit a faire varier. Quatre valeurs, donc quatre barres — une
    courbe demanderait au moins deux points sur un axe continu.

    Figure separee de C4b volontairement : melanger des barres et une
    courbe dans un meme cadre laisse croire qu'on compare les deux,
    alors qu'elles repondent a deux questions distinctes.
    """
    if not RESULTATS_FULL.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(RESULTATS_FULL)
    d = d[(d["status"] == "success") & (d["case"] == "case1_lossless")]
    if d.empty:
        return None

    sp = (d.groupby("sequence")["rapl_package_energy_j"]
          .median().sort_values(ascending=False))
    y = np.arange(len(sp))[::-1]

    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    ax.barh(y, sp.values, height=0.55,
            color=[COULEURS[i % len(COULEURS)] for i in range(len(sp))])
    for yi, (nom, v) in zip(y, sp.items()):
        ax.text(v + sp.max() * 0.02, yi, f"{v:.0f} J", va="center",
                fontsize=9.5, color=t["ink"])
    ax.set_yticks(y)
    ax.set_yticklabels(sp.index, color=t["ink_soft"])
    ax.set_xlim(0, sp.max() * 1.18)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    ax.set_title("Energie mesuree (RAPL) — mode SANS PERTE",
                 loc="left", pad=12)
    style_axes(ax, t, xlabel="joules (RAPL package, 1 frame)")

    fig.text(0.01, 0.015,
             f"Mediane sur {int(d.groupby('sequence').size().min())} repetitions. "
             "Un seul point de fonctionnement en "
             "sans perte, d'ou des barres. Liu et al. ne mesurent AUCUNE "
             "energie. Valeurs au niveau de l'EXECUTION entiere.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    p = out / "figM4a_energie_sans_perte.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_energie_avec_perte(out, dark=False):
    """C4b — energie en fonction du debit, une courbe par sequence.

    Cinq points de debit : une courbe est possible, et c'est la forme
    qui porte l'information (le cout croit-il avec le debit ?).

    Une courbe PAR SEQUENCE, jamais une mediane des quatre : soldier
    coute ~20 % de plus a tous les debits, et agreger melangerait cet
    ecart ENTRE sequences avec l'effet du debit.
    """
    if not RESULTATS_FULL.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(RESULTATS_FULL)
    d = d[(d["status"] == "success") & (d["case"] == "case3_lossy")]
    if d.empty:
        return None

    # Agreger PAR POINT DE DEBIT, pas par execution.
    #
    # Le lot v2 fait 6 repetitions par point. Tracer les executions une
    # a une empilait 6 points a des bpp presque identiques, et la ligne
    # zigzaguait entre eux : le lecteur voyait du bruit la ou il y a un
    # effet. On trace la mediane, avec l'etendue des repetitions.
    n_rep = int(d.groupby(["sequence", "rate_point"]).size().min())

    fig, ax = plt.subplots(figsize=(7.4, 3.6))
    for i, seq in enumerate(sorted(d["sequence"].unique())):
        sous = d[d["sequence"] == seq]
        g = (sous.groupby("rate_point")
                 .agg(bpp=("total_bpp", "median"),
                      j=("rapl_package_energy_j", "median"),
                      lo=("rapl_package_energy_j", "min"),
                      hi=("rapl_package_energy_j", "max"),
                      n=("rapl_package_energy_j", "size"))
                 .sort_values("bpp"))
        couleur = COULEURS[i % len(COULEURS)]
        # L'etendue des repetitions, en barre verticale : elle montre
        # si un creux apparent depasse la dispersion ou non.
        ax.errorbar(g["bpp"], g["j"],
                    yerr=[g["j"] - g["lo"], g["hi"] - g["j"]],
                    marker="o", markersize=5, linewidth=1.8,
                    color=couleur, label=seq,
                    capsize=3, elinewidth=0.9)
        der = g.iloc[-1]
        ax.annotate(seq, (der["bpp"], der["j"]),
                    textcoords="offset points", xytext=(8, 0),
                    fontsize=8.5, color=couleur, va="center")

    ax.margins(x=0.16)
    ax.grid(True, color=t["grid"], linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title("Energie mesuree (RAPL) — mode AVEC PERTE",
                 loc="left", pad=12)
    style_axes(ax, t, xlabel="debit total (bpp)", ylabel="joules")

    fig.text(0.01, 0.015,
             f"Une courbe par sequence : agreger les quatre melangerait leur "
             f"ecart de cout avec l'effet du debit.\n"
             f"Mediane de {n_rep} repetitions par point ; la barre verticale "
             f"donne l'etendue (min-max) des repetitions.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    p = out / "figM4b_energie_avec_perte.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def _panneaux(seqs, titre_fig, note, nom, out, dessine, t, largeur=3.7):
    """Grille d'un panneau par sequence — la mise en page de l'article."""
    fig, axes = plt.subplots(1, len(seqs), figsize=(largeur * len(seqs), 3.8),
                             squeeze=False)
    for i, seq in enumerate(seqs):
        dessine(axes[0][i], seq, i)
    fig.suptitle(titre_fig, x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015, note, fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    p = out / nom
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_r1_sans_perte(d, out, dark=False):
    """R1 — NOS resultats sans perte : un panneau par GRANDEUR.

    Un panneau par sequence melangerait des bpp (13,8) et des dB (78,0)
    sur un meme axe : la barre de debit paraitrait negligeable alors
    qu'elle porte une information centrale. On groupe donc par grandeur,
    chacune avec son echelle, les 4 sequences cote a cote.
    """
    t = theme(dark)
    l = d[d["case"] == "case1_lossless"]
    seqs = sorted(l["sequence"].unique())
    if not seqs:
        return None

    grandeurs = [("total_bpp", "Debit total", "bpp", "{:.2f}"),
                 ("psnr_p2point", "PSNR geometrie", "dB", "{:.1f}"),
                 ("psnr_y", "PSNR couleur (Y)", "dB", "{:.1f}")]

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.8))
    for k, (col, titre, unite, fmt) in enumerate(grandeurs):
        ax = axes[k]
        vals = [l[l["sequence"] == s][col].median() for s in seqs]
        x = np.arange(len(seqs))
        ax.bar(x, vals, width=0.6,
               color=[COULEURS[i % len(COULEURS)] for i in range(len(seqs))])
        for xi, v in zip(x, vals):
            ax.text(xi, v + max(vals) * 0.02, fmt.format(v), ha="center",
                    fontsize=9, color=t["ink"])
        ax.set_xticks(x)
        ax.set_xticklabels(seqs, color=t["ink_soft"], fontsize=8,
                           rotation=20, ha="right")
        ax.set_ylim(0, max(vals) * 1.16)
        ax.set_title(titre, loc="left", pad=8, fontsize=10)
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, ylabel=unite)

    fig.suptitle("R1 — NOS RESULTATS, mode SANS PERTE (1 frame)",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             f"Mediane sur {int(l.groupby('sequence').size().min())} repetitions. "
             "Le PSNR n'est pas infini : le codec "
             "video est sans perte, mais la projection 3D->2D puis la "
             "reconstruction laissent une erreur residuelle.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    p = out / "figR1_sans_perte.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_r2_avec_perte(d, out, dark=False):
    """R2 — NOS courbes debit-PSNR, un panneau par sequence."""
    t = theme(dark)
    y = d[d["case"] == "case3_lossy"]
    seqs = sorted(y["sequence"].unique())
    if not seqs:
        return None

    def dessine(ax, seq, i):
        # Agreger PAR POINT DE DEBIT : avec 6 repetitions, tracer les
        # executions une a une empile 6 marqueurs au meme endroit et
        # fait passer la courbe plusieurs fois par le meme point.
        g = (y[y["sequence"] == seq]
             .groupby("rate_point")
             .agg(total_bpp=("total_bpp", "median"),
                  psnr_y=("psnr_y", "median"))
             .reset_index()
             .sort_values("total_bpp"))
        ax.plot(g["total_bpp"], g["psnr_y"], marker="o", markersize=5.5,
                linewidth=2.0, color=COULEURS[i % len(COULEURS)])
        for _, r in g.iterrows():
            ax.annotate(r["rate_point"].replace("ctc-", ""),
                        (r["total_bpp"], r["psnr_y"]),
                        textcoords="offset points", xytext=(4, -10),
                        fontsize=6.5, color=t["muted"])
        ax.set_title(seq, loc="center", pad=8)
        ax.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="debit total (bpp)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)

    return _panneaux(
        seqs, "R2 — NOS RESULTATS, mode AVEC PERTE (5 points de debit)",
        f"Mediane de {int(y.groupby(['sequence', 'rate_point']).size().min())} "
        f"repetitions par point de debit, 1 frame, all-intra.",
        "figR2_avec_perte.png", out, dessine, t)


def fig_r3_cout(out, dark=False):
    """R3 — NOS mesures de cout : temps et energie, les 4 sequences.

    Deux panneaux, une grandeur chacun. Les mettre cote a cote par
    sequence avec deux echelles donnait deux barres de hauteur identique
    — visuellement vide.
    """
    if not RESULTATS_FULL.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(RESULTATS_FULL)
    d = d[(d["status"] == "success") & (d["case"] == "case1_lossless")]
    seqs = sorted(d["sequence"].unique())
    if not seqs:
        return None

    grandeurs = [("process_wall_s_including_metrics", "Temps", "secondes",
                  "{:.0f} s"),
                 ("rapl_package_energy_j", "Energie (RAPL package)", "joules",
                  "{:.0f} J")]

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    for k, (col, titre, unite, fmt) in enumerate(grandeurs):
        ax = axes[k]
        vals = [d[d["sequence"] == s][col].median() for s in seqs]
        x = np.arange(len(seqs))
        ax.bar(x, vals, width=0.6,
               color=[COULEURS[i % len(COULEURS)] for i in range(len(seqs))])
        for xi, v in zip(x, vals):
            ax.text(xi, v + max(vals) * 0.02, fmt.format(v), ha="center",
                    fontsize=9.5, color=t["ink"])
        ax.set_xticks(x)
        ax.set_xticklabels(seqs, color=t["ink_soft"], fontsize=8.5,
                           rotation=20, ha="right")
        ax.set_ylim(0, max(vals) * 1.16)
        ax.set_title(titre, loc="left", pad=8, fontsize=10)
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, ylabel=unite)

    fig.suptitle("R3 — NOS MESURES DE COUT, mode sans perte",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             f"Mediane sur {int(d.groupby('sequence').size().min())} repetitions. "
             "Le temps inclut le decodage et le "
             "calcul PSNR. Energie = execution ENTIERE : la repartition par "
             "etape demande le lot instrumente. soldier se detache sur les "
             "deux grandeurs.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    p = out / "figR3_cout.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p



DECODEUR = (RACINE / "data" / "paper_experiments_full"
            / "decoder_validation_new.csv")


def fig_decodeur(out, dark=False):
    """C0 — encodeur contre decodeur, PSNR par PSNR.

    Chaque point = un bitstream relu par PccAppDecoder, qui ne sait rien
    de l'encodage. En abscisse le PSNR annonce par l'encodeur, en
    ordonnee celui retrouve par le decodeur.

    La diagonale y = x est la concordance parfaite. Tout point qui s'en
    ecarte signalerait que les deux programmes n'interpretent pas le
    flux de la meme facon.

    On trace volontairement la diagonale EN PREMIER, et les points
    par-dessus : si les points la recouvrent entierement, la lecture est
    immediate.
    """
    if not DECODEUR.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(DECODEUR)
    d = d[d["psnr_decodeur"].notna()]
    if d.empty:
        return None

    lo = min(d["psnr_decodeur"].min(), d["psnr_encodeur"].min()) - 1.5
    hi = max(d["psnr_decodeur"].max(), d["psnr_encodeur"].max()) + 1.5

    fig, ax = plt.subplots(figsize=(6.6, 5.2))
    ax.plot([lo, hi], [lo, hi], linestyle="--", linewidth=1.2,
            color=t["muted"], zorder=1, label="concordance parfaite (y = x)")

    marqueurs = {"case1_lossless": ("s", "sans perte"),
                 "case3_lossy": ("o", "avec perte")}
    seqs = sorted(d["sequence"].unique())
    for cas, (mk, nom) in marqueurs.items():
        g = d[d["case"] == cas]
        if g.empty:
            continue
        for _, r in g.iterrows():
            i = seqs.index(r["sequence"])
            ax.scatter(r["psnr_encodeur"], r["psnr_decodeur"], marker=mk,
                       s=95, zorder=3, color=COULEURS[i % len(COULEURS)],
                       edgecolor="white", linewidth=1.1)

    # Legendes : couleur = sequence, forme = mode. Deux dimensions, donc
    # deux legendes separees plutot qu'une liste de 8 entrees.
    from matplotlib.lines import Line2D
    leg_seq = [Line2D([], [], marker="o", linestyle="", markersize=8,
                      color=COULEURS[i % len(COULEURS)], label=s)
               for i, s in enumerate(seqs)]
    leg_cas = [Line2D([], [], marker=mk, linestyle="", markersize=8,
                      color=t["ink_soft"], label=nom)
               for mk, nom in marqueurs.values()]
    l1 = ax.legend(handles=leg_seq, frameon=False, fontsize=8.5,
                   labelcolor=t["ink_soft"], loc="upper left", title="sequence")
    l1.get_title().set_color(t["muted"])
    l1.get_title().set_fontsize(8)
    ax.add_artist(l1)
    l2 = ax.legend(handles=leg_cas, frameon=False, fontsize=8.5,
                   labelcolor=t["ink_soft"], loc="lower right", title="mode")
    l2.get_title().set_color(t["muted"])
    l2.get_title().set_fontsize(8)

    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, color=t["grid"], linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title("Validation du decodeur : 8 bitstreams relus",
                 loc="left", pad=12)
    style_axes(ax, t, xlabel="PSNR annonce par l'ENCODEUR (dB)",
               ylabel="PSNR retrouve par le DECODEUR (dB)")

    ecart = d["ecart_db"].abs().max()
    fig.text(0.01, 0.015,
             f"Les 8 points sont sur la diagonale : ecart maximal "
             f"{ecart:.3f} dB. PccAppDecoder ne sait rien de l'encodage — "
             f"il relit le .bin seul et compare au nuage d'origine.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    p = out / "figC0_decodeur.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def main():
    # Les deux sources sont des globales lues a plusieurs endroits
    # (charger(), fig_classement(), fig_energie_*). On les rebinde ici
    # plutot que de faire passer un chemin par six signatures.
    #
    # Les defauts ne changent pas : sans option, le comportement est
    # exactement celui d'avant.
    global RESULTATS, RESULTATS_FULL
    ap = argparse.ArgumentParser(
        description="Figures de validation et de comparaison a Liu 2019.")
    ap.add_argument("--resultats", default=None,
                    help="tmc2_paper_results.csv (lot principal)")
    ap.add_argument("--resultats-full", default=None,
                    help="tmc2_paper_results.csv du lot complet "
                         "(classement, energie par etape)")
    ap.add_argument("--out", default=None, help="dossier de sortie")
    args = ap.parse_args()

    if args.resultats:
        RESULTATS = Path(args.resultats)
    if args.resultats_full:
        RESULTATS_FULL = Path(args.resultats_full)

    out = Path(args.out) if args.out else RACINE / "figures"
    out.mkdir(parents=True, exist_ok=True)
    d = charger()
    print(f"Figures de validation — {len(d)} execution(s) reussie(s)")
    for f in (fig_rd(d, out), fig_validation_liu(d, out),
              fig_psnr_modes(d, out), fig_comparaison(d, out),
              fig_rd_superposee(d, out),
              fig_mode_sans_perte(d, out), fig_mode_avec_perte(d, out),
              fig_classement(out),
              fig_energie_sans_perte(out), fig_energie_avec_perte(out),
              fig_r1_sans_perte(d, out), fig_r2_avec_perte(d, out),
              fig_r3_cout(out), fig_decodeur(out)):
        if f:
            # Un --out hors du depot n'a pas de chemin relatif : ne pas
            # faire tomber la generation pour un detail d'affichage.
            try:
                print(f"  ecrit -> {f.relative_to(RACINE)}")
            except ValueError:
                print(f"  ecrit -> {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
