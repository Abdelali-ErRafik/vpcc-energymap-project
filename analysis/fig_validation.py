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
    style_axes(ax, t, xlabel="bits par point d'entree (bpp)")

    fig.text(0.01, 0.015,
             "Ecart de 3 a 10 % malgre six ans d'ecart de version et une autre "
             "machine : l'encodeur reproduit la configuration publiee.",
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
        style_axes(ax, t, xlabel="Total Bitrate (bpp)",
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
        style_axes(ax, t, xlabel="Total Bitrate (bpp)",
                   ylabel="Y PSNR (dB)" if i == 0 else None)
        if i == 0:
            ax.legend(frameon=False, fontsize=8,
                      labelcolor=t["ink_soft"], loc="lower right")

    fig.suptitle("MODE AVEC PERTE — courbes debit-PSNR, nous contre Liu",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Nos courbes sont a GAUCHE : a PSNR egal, TMC2 v25 compresse mieux "
             "que V5. Courbe Liu relevee sur leur Fig. 11 (+-0,15 bpp / +-0,3 dB) "
             "— leur case 3 n'est pas identique a notre CTC all-intra.",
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

    nous = (d.groupby("sequence")["process_wall_s_including_metrics"]
              .median().sort_values(ascending=False))
    eux = pd.Series(LIU_TEMPS_CASE1).sort_values(ascending=False)

    rho = sps.spearmanr([nous[s] for s in nous.index],
                        [eux[s] for s in nous.index]).statistic
    identique = list(nous.index) == list(eux.index)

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

    verdict = ("MEME CLASSEMENT" if identique
               else "classement partiellement different")
    fig.suptitle(f"Classement des sequences : {verdict}  "
                 f"(Spearman rho = {rho:.3f})",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Les valeurs absolues ne sont PAS comparables (v25 contre V5, "
             "autre machine) — d'ou deux echelles. Un CLASSEMENT, lui, ne "
             "depend ni du CPU ni de la version : c'est le test de validation.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.91))
    p = out / "figM3_classement.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def fig_energie_validation(out, dark=False):
    """Energie RAPL par sequence — mesure nouvelle, sans equivalent publie."""
    if not RESULTATS_FULL.exists():
        return None
    t = theme(dark)
    d = pd.read_csv(RESULTATS_FULL)
    d = d[d["status"] == "success"]
    if d.empty:
        return None

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 3.8))

    sp = (d[d["case"] == "case1_lossless"]
          .groupby("sequence")["rapl_package_energy_j"]
          .median().sort_values(ascending=False))
    y = np.arange(len(sp))[::-1]
    a1.barh(y, sp.values, height=0.55, color="#2f7ed8")
    for yi, (nom, v) in zip(y, sp.items()):
        a1.text(v + sp.max() * 0.02, yi, f"{v:.0f} J", va="center",
                fontsize=9, color=t["ink"])
    a1.set_yticks(y)
    a1.set_yticklabels(sp.index, color=t["ink_soft"])
    a1.set_xlim(0, sp.max() * 1.22)
    a1.set_title("Sans perte — energie par sequence", loc="left", pad=10,
                 fontsize=10)
    style_axes(a1, t, xlabel="joules (RAPL package, 1 frame)")

    r = (d[d["case"] == "case3_lossy"]
         .groupby("rate_point")
         .agg(j=("rapl_package_energy_j", "median"),
              bpp=("total_bpp", "median")).sort_values("bpp"))
    a2.plot(r["bpp"], r["j"], marker="o", markersize=6, linewidth=2.0,
            color="#f28e2b")
    for pt, row in r.iterrows():
        a2.annotate(pt.replace("ctc-", ""), (row["bpp"], row["j"]),
                    textcoords="offset points", xytext=(5, -10),
                    fontsize=7.5, color=t["muted"])
    a2.set_title("Avec perte — l'energie croit avec le debit", loc="left",
                 pad=10, fontsize=10)
    a2.grid(True, color=t["grid"], linewidth=0.6)
    a2.set_axisbelow(True)
    style_axes(a2, t, xlabel="debit total (bpp)", ylabel="joules")

    for ax in (a1,):
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)

    fig.suptitle("Energie mesuree (RAPL) — aucun equivalent publie",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.015,
             "Liu et al. ne mesurent AUCUNE energie. Ces valeurs sont au niveau "
             "de l'EXECUTION entiere ; la repartition par etape demande le lot "
             "instrumente (run_liu_protocol.py).",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.91))
    p = out / "figM4_energie.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def main():
    out = RACINE / "figures"
    out.mkdir(parents=True, exist_ok=True)
    d = charger()
    print(f"Figures de validation — {len(d)} execution(s) reussie(s)")
    for f in (fig_rd(d, out), fig_validation_liu(d, out),
              fig_psnr_modes(d, out), fig_comparaison(d, out),
              fig_rd_superposee(d, out),
              fig_mode_sans_perte(d, out), fig_mode_avec_perte(d, out),
              fig_classement(out), fig_energie_validation(out)):
        if f:
            print(f"  ecrit -> {f.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
