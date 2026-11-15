#!/usr/bin/env python3
"""Courbes d'une metrique en fonction de chaque parametre, une figure par parametre.

    python analysis/fig_courbes_parametres.py

CAHIER DES CHARGES (demande de Mohamed pour le PSNR Y, applique a toutes les
metriques) :

  - EXACTEMENT quatre figures separees : iterationCountRefineSegmentation
    {5, 10, 20}, nnNormalEstimation {8, 16, 32}, geometryQP {16, 24, 32},
    attributeQP {22, 32, 42} ;
  - une courbe par sequence, memes couleurs et memes marqueurs sur les
    quatre figures, legende ;
  - moyenne des repetitions valides, CHAQUE point annote de sa valeur,
    annotations qui ne se chevauchent pas ;
  - IC 95 % de Student t(n-1) des que n >= 2 ; un IC de largeur nulle est
    CONSERVE quand les valeurs repetees sont identiques ;
  - axe X : seulement les valeurs testees, triees ; echelle numerique ;
  - executions REUSSIES uniquement ; chaque balayage est identifie par la
    colonne `parameter`, sans melanger les references des autres balayages ;
  - jamais de zero pour une valeur absente, jamais de variation inventee sur
    une courbe plate (l'axe Y a une etendue minimale).

Metriques : psnr_y, psnr_geo, bpp, energie (energie de l'encodeur, 7 sous-modules).
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sps  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "analysis"))
import fig_suivi_16_11 as B  # noqa: E402
import fig_suivi_complet as C  # noqa: E402
from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

fr = B.fr
DOSSIER = B.RACINE / "figures" / "courbes"

# LISIBILITE DANS LE MARKDOWN : un apercu montre ~900 px de large. Une figure de
# 9,0 pouces a 105 dpi fait 945 px : elle s'affiche a sa taille naturelle et
# garde ses polices (10 a 13 pt) lisibles, au lieu d'etre reduite de moitie.
LARGEUR, DPI = 9.0, 105
POLICE = dict(titre=14, axe=12.5, tick=11.5, note=10.5, legende=11, pied=9.2)

# Les quatre balayages, dans l'ordre demande.
BALAYAGES = [
    ("iterationCountRefineSegmentation", [5, 10, 20]),
    ("nnNormalEstimation", [8, 16, 32]),
    ("geometryQP", [16, 24, 32]),
    ("attributeQP", [22, 32, 42]),
]

# col : colonne de results ; etendue_min : etendue minimale de l'axe Y, pour
# qu'une courbe plate ne soit pas grossie en variation.
METRIQUES = {
    "psnr_y": dict(col="psnr_y", label="PSNR Y (dB)", nd=2, etendue_min=1.0, nom="PSNR Y"),
    "psnr_geo": dict(col="psnr_p2point", label="PSNR géométrie (dB)", nd=2,
                     etendue_min=1.0, nom="PSNR géométrie"),
    "bpp": dict(col="total_bpp", label="débit (bits par point)", nd=3,
                etendue_min=0.1, nom="débit"),
    "energie": dict(col="enc_j", label="énergie de l'encodeur (J)", nd=1,
                    etendue_min=0.0, nom="énergie de l'encodeur"),
}


# =====================================================================
# Donnees
# =====================================================================
def serie(r, parametre, metrique):
    """Moyenne et IC95 % par (sequence, valeur testee) pour UN balayage.

    N'utilise que les executions REUSSIES dont la colonne `parameter` est ce
    balayage : la reference d'un autre balayage, meme identique, n'est pas
    melangee. Une valeur sans execution valide n'a pas de ligne (jamais 0).
    """
    col = METRIQUES[metrique]["col"]
    g = r[(r.status == "success") & (r.parameter == parametre)]
    g = g.dropna(subset=[col])
    lignes = []
    for (seq, val), x in g.groupby(["sequence", "parameter_value"]):
        v = x[col].to_numpy(float)
        n = len(v)
        if n < 2:
            ic = np.nan                     # une seule repetition : pas d'IC
        elif np.ptp(v) == 0:
            ic = 0.0                        # valeurs identiques : IC de largeur nulle, conserve
        else:
            ic = float(sps.sem(v) * sps.t.ppf(0.975, n - 1))
        lignes.append(dict(sequence=seq, valeur=int(val), n=n,
                           moyenne=float(v.mean()), ic95=ic))
    return pd.DataFrame(lignes, columns=["sequence", "valeur", "n", "moyenne", "ic95"])


# =====================================================================
# Annotations sans chevauchement
# =====================================================================
def etiqueter(fig, ax, points, fontsize=8.4, marge=2.0, decalages=None):
    """Annote chaque point ; deplace les etiquettes jusqu'a ce qu'aucune ne
    recouvre une autre etiquette ni un autre marqueur.

    points : liste de (x, y, texte, couleur). Retourne les objets Text.
    """
    surface = ax.get_facecolor()
    dpi = fig.dpi
    textes = []
    for k_, (x, y, txt, c) in enumerate(points):
        # Cadre de la couleur de la serie : on voit a quelle courbe appartient
        # chaque valeur, sans que le texte perde son contraste.
        # position de depart : (7, 7) points en haut a droite, ou celle demandee par l'appelant
        t = ax.annotate(txt, (x, y), xytext=decalages[k_] if decalages else (7, 7),
                        textcoords="offset points",
                        fontsize=fontsize, color="#1f1f1f", ha="left", va="bottom",
                        zorder=7,
                        bbox=dict(boxstyle="round,pad=0.16", fc=surface, ec=c, lw=1.1,
                                  alpha=0.95))
        textes.append(t)
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    ancres = np.array([ax.transData.transform((x, y)) for x, y, _, _ in points])
    boites = np.array([[b.x0, b.y0, b.x1, b.y1] for b in
                       (t.get_window_extent(rend) for t in textes)], float)
    depart = boites.copy()
    rayon = 6.0                       # demi-taille d'un marqueur en pixels
    for _ in range(400):
        bouge = False
        for i in range(len(textes)):
            for j in range(len(textes)):
                if i == j:
                    continue
                # etiquette i contre etiquette j
                bi, bj = boites[i], boites[j]
                ox = min(bi[2], bj[2]) - max(bi[0], bj[0])
                oy = min(bi[3], bj[3]) - max(bi[1], bj[1])
                if ox > -marge and oy > -marge and i < j:
                    pas = (oy + marge) / 2 + 0.5
                    haut_i = (bi[1] + bi[3]) >= (bj[1] + bj[3])
                    boites[i, [1, 3]] += pas if haut_i else -pas
                    boites[j, [1, 3]] += -pas if haut_i else pas
                    bouge = True
            for j in range(len(textes)):
                if i == j:
                    continue
                # etiquette i contre le marqueur du point j
                cx, cy = ancres[j]
                bi = boites[i]
                if (bi[0] < cx + rayon + marge and bi[2] > cx - rayon - marge
                        and bi[1] < cy + rayon + marge and bi[3] > cy - rayon - marge):
                    haut = ((bi[1] + bi[3]) / 2) >= cy
                    pas = (rayon + marge + (bi[3] - bi[1]) / 2) - abs((bi[1] + bi[3]) / 2 - cy)
                    pas = max(pas, 1.0)
                    boites[i, [1, 3]] += pas if haut else -pas
                    bouge = True
        if not bouge:
            break
    # Applique les decalages finaux (pixels -> points) et trace un fil si deplace.
    for t, (x, y, _, _), a, b0, b1 in zip(textes, points, ancres, depart, boites):
        dx_pt = (b1[0] - a[0]) * 72.0 / dpi
        dy_pt = (b1[1] - a[1]) * 72.0 / dpi
        t.xyann = (dx_pt, dy_pt)
        if abs(b1[1] - b0[1]) > 9:
            ax.annotate("", xy=(x, y), xytext=(dx_pt, dy_pt), textcoords="offset points",
                        arrowprops=dict(arrowstyle="-", lw=0.6, color="#8c8c8c",
                                        shrinkA=2, shrinkB=3), zorder=6)
    fig.canvas.draw()
    return textes


def boites_pixels(fig, textes):
    rend = fig.canvas.get_renderer()
    return [t.get_window_extent(rend) for t in textes]


# =====================================================================
# Figures
# =====================================================================
def couleurs_sequences(t):
    """Une couleur et un marqueur par sequence, identiques sur toutes les figures."""
    return {q: (t["series"][i], C.MARQUEUR[q]) for i, q in enumerate(C.SEQS)}


def construire_figure(r, parametre, valeurs, metrique, t):
    """Une figure : la metrique en fonction d'un parametre, 4 sequences.

    Retourne (fig, ax, textes, df) ; ne sauvegarde pas.
    """
    m = METRIQUES[metrique]
    df = serie(r, parametre, metrique)
    style = couleurs_sequences(t)
    fig, ax = plt.subplots(figsize=(LARGEUR, 5.5), dpi=DPI)
    for q in C.SEQS:
        d = df[df.sequence == q].sort_values("valeur")
        if d.empty:
            continue
        col, mk = style[q]
        yerr = np.where(np.isnan(d.ic95), 0.0, d.ic95) if d.ic95.notna().any() else None
        ax.errorbar(d.valeur, d.moyenne, yerr=yerr, marker=mk, markersize=9, linewidth=2.4,
                    color=col, capsize=5, elinewidth=1.6, markeredgecolor="white",
                    markeredgewidth=0.7, label=q, zorder=3)
    ax.set_xticks(valeurs)
    ax.set_xticklabels([str(v) for v in valeurs])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    pas = (max(valeurs) - min(valeurs))
    ax.set_xlim(min(valeurs) - 0.12 * pas, max(valeurs) + 0.22 * pas)
    # Etendue Y : au moins `etendue_min`, centree sur les donnees.
    lo = float((df.moyenne - df.ic95.fillna(0)).min())
    hi = float((df.moyenne + df.ic95.fillna(0)).max())
    marge = 0.08 * (hi - lo) if hi > lo else 0.05
    lo, hi = lo - marge, hi + marge
    if hi - lo < m["etendue_min"]:
        mid = (lo + hi) / 2
        lo, hi = mid - m["etendue_min"] / 2, mid + m["etendue_min"] / 2
    ax.set_ylim(lo, hi)
    ax.set_xlabel(f"{parametre}", color=t["ink_soft"], fontsize=POLICE["axe"])
    ax.set_ylabel(m["label"], color=t["ink_soft"], fontsize=POLICE["axe"])
    ax.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    style_axes(ax, t)
    ax.tick_params(labelsize=POLICE["tick"], labelcolor=t["ink_soft"])
    # Legende hors de la zone de trace : aucune etiquette ne peut passer dessous.
    fig.legend(handles=[Line2D([0], [0], marker=style[q][1], color=style[q][0], linewidth=2.2,
                                markersize=8.5, markeredgecolor="white", label=q) for q in C.SEQS],
               loc="upper right", ncol=4, frameon=False, fontsize=POLICE["legende"],
               bbox_to_anchor=(0.995, 0.997))
    n_min, n_max = int(df.n.min()), int(df.n.max())
    nul = bool((df.ic95.dropna() == 0).all()) if df.ic95.notna().any() else False
    ax.set_title(f"{m['nom']} en fonction de {parametre}", loc="left", fontsize=POLICE["titre"],
                 color=t["ink"], pad=12)
    fig.tight_layout(rect=(0, 0.15, 1, 0.93))
    n_txt = n_min if n_min == n_max else f"{n_min} à {n_max}"
    fig.text(0.012, 0.012,
             f"Moyenne de {n_txt} répétitions réussies par point ; balayage « {parametre} » seul.\n"
             "Les références des autres balayages ne sont pas mélangées.\n"
             f"Barres d'erreur : IC 95 % de Student t({n_min - 1})"
             + (", de largeur nulle : les répétitions sont identiques (encodeur déterministe)."
                if nul else "."),
             fontsize=POLICE["pied"], color=t["muted"], linespacing=1.35)
    points = []
    for q in C.SEQS:
        for _, x in df[df.sequence == q].iterrows():
            points.append((x.valeur, x.moyenne, fr(x.moyenne, m["nd"]), style[q][0]))
    fig.canvas.draw()
    textes = etiqueter(fig, ax, points, fontsize=POLICE["note"])
    return fig, ax, textes, df


def figures_metrique(r, metrique, t, dossier=None):
    """Exactement quatre figures separees pour une metrique."""
    dossier = dossier or (DOSSIER / metrique)
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = []
    for parametre, valeurs in BALAYAGES:
        fig, _, _, _ = construire_figure(r, parametre, valeurs, metrique, t)
        p = dossier / f"{metrique}_{parametre}.png"
        fig.savefig(p, facecolor=t["surface"], dpi=DPI)
        plt.close(fig)
        chemins.append(p)
    return chemins


def ecart_k_iterations(cfg):
    """Plus grand ecart a la reference de k et des iterations (toutes sequences).

    Retourne (PSNR Y en dB, PSNR geometrie en dB, debit en %), en valeur absolue.
    """
    dk = cfg[cfg.parametre.isin(["nnNormalEstimation", "iterationCountRefineSegmentation"])]
    ref = cfg[cfg.parametre == "reference"].set_index("sequence")
    d_y = max(abs(x.psnr_col - ref.loc[x.sequence, "psnr_col"]) for _, x in dk.iterrows())
    d_g = max(abs(x.psnr_geo - ref.loc[x.sequence, "psnr_geo"]) for _, x in dk.iterrows())
    d_b = max(abs(100 * (x.bpp / ref.loc[x.sequence, "bpp"] - 1)) for _, x in dk.iterrows())
    return d_y, d_g, d_b


def fig_debit_distorsion(cfg, t, dossier=None):
    """Debit-distorsion : les QP deplacent le point le long de la courbe.

    Un point par (configuration, sequence). Les QP sont relies a travers la
    reference ; k et les iterations restent des points isoles.
    """
    dossier = dossier or DOSSIER
    dossier.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.8))
    for ax, col, ylab in ((axes[0], "psnr_col", "PSNR Y (dB)"),
                          (axes[1], "psnr_geo", "PSNR géométrie (dB)")):
        for q in C.SEQS:
            for p in ("geometryQP", "attributeQP"):
                niv = next(n for k_, n in BALAYAGES if k_ == p)
                pts = []
                for v in niv:
                    if v == B.BASE[p]:
                        x = cfg[(cfg.parametre == "reference") & (cfg.sequence == q)].iloc[0]
                    else:
                        x = cfg[(cfg.parametre == p) & (cfg.valeur == v) & (cfg.sequence == q)].iloc[0]
                    pts.append((x.bpp, x[col]))
                ax.plot(*zip(*pts), "-", color=B.COULEUR_PARAM[p], linewidth=1.4, alpha=0.7, zorder=2)
            # La reference est un anneau creux : les points de k et des
            # iterations, qui restent a l'interieur, doivent rester visibles.
            x = cfg[(cfg.parametre == "reference") & (cfg.sequence == q)].iloc[0]
            ax.plot(x.bpp, x[col], C.MARQUEUR[q], markerfacecolor="none", markeredgecolor="black",
                    markeredgewidth=1.5, markersize=12, zorder=5)
            for p in ("geometryQP", "attributeQP"):
                for _, x in cfg[(cfg.parametre == p) & (cfg.sequence == q)].iterrows():
                    ax.plot(x.bpp, x[col], C.MARQUEUR[q], color=B.COULEUR_PARAM[p],
                            markersize=6.5, markeredgecolor="white", markeredgewidth=0.5, zorder=4)
            for p in ("nnNormalEstimation", "iterationCountRefineSegmentation"):
                for _, x in cfg[(cfg.parametre == p) & (cfg.sequence == q)].iterrows():
                    ax.plot(x.bpp, x[col], C.MARQUEUR[q], color=B.COULEUR_PARAM[p],
                            markersize=5.0, markeredgecolor="white", markeredgewidth=0.4, zorder=6)
        ax.set_xscale("log")
        ax.set_xticks([0.15, 0.25, 0.4, 0.6, 1.0, 1.8])
        ax.set_xticklabels(["0,15", "0,25", "0,4", "0,6", "1,0", "1,8"])
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.set_xlabel("débit (bits par point, échelle log)", color=t["ink_soft"])
        ax.set_ylabel(ylab, color=t["ink_soft"])
        ax.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t)
    leg = [Line2D([0], [0], color=B.COULEUR_PARAM[p], marker="o", linewidth=1.6, markersize=6, label=n)
           for p, n in (("geometryQP", "QP géométrie"), ("attributeQP", "QP attribut"),
                        ("nnNormalEstimation", "voisins k"),
                        ("iterationCountRefineSegmentation", "itérations"))]
    leg.append(Line2D([0], [0], markerfacecolor="none", markeredgecolor="black", marker="o",
                      linestyle="none", markersize=9, markeredgewidth=1.5, label="référence"))
    leg += [Line2D([0], [0], color="#6b6b6b", marker=C.MARQUEUR[q], linestyle="none",
                   markersize=6.5, label=q) for q in C.SEQS]
    fig.legend(handles=leg, loc="upper center", ncol=9, frameon=False, fontsize=8.3,
               bbox_to_anchor=(0.5, 0.995))
    d_y, d_g, d_b = ecart_k_iterations(cfg)
    fig.suptitle("Débit-distorsion : les QP déplacent le point le long de la courbe, k et les "
                 "itérations le laissent en place", x=0.01, y=0.9, ha="left", fontsize=11,
                 color=t["ink"])
    fig.text(0.01, 0.012,
             f"Un point par configuration et par séquence. Voisins k et itérations : au plus {fr(d_y, 2)} dB "
             f"sur le PSNR Y, {fr(d_g, 2)} dB sur le PSNR géométrie et {fr(d_b, 1)} % sur le débit "
             f"par rapport à la référence.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.04, 1, 0.86))
    p = dossier / "debit_distorsion.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p, (d_y, d_g, d_b)


def fig_energie_debit(cfg, k8_pct, t, dossier=None):
    """Energie contre debit : le compromis du Q3 dans le plan classique.

    `k8_pct` : effet APPARIE de k = 8 sur l'energie (suivi_16_11_effets.csv).
    Les points du trace sont des moyennes non appariees ; le titre cite la
    valeur appariee pour qu'un meme effet n'ait qu'un seul chiffre.
    """
    dossier = dossier or DOSSIER
    dossier.mkdir(parents=True, exist_ok=True)
    court = {("nnNormalEstimation", 8): "k=8", ("nnNormalEstimation", 32): "k=32",
             ("geometryQP", 16): "QP g 16", ("geometryQP", 32): "QP g 32",
             ("attributeQP", 22): "QP a 22", ("attributeQP", 42): "QP a 42",
             ("iterationCountRefineSegmentation", 5): "it 5",
             ("iterationCountRefineSegmentation", 20): "it 20"}
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8.2))
    k8_gain = []
    for ax, q in zip(axes.ravel(), C.SEQS):
        ref = cfg[(cfg.parametre == "reference") & (cfg.sequence == q)].iloc[0]
        pts = []
        for p in ("geometryQP", "attributeQP"):
            niv = next(n for k_, n in BALAYAGES if k_ == p)
            ligne = []
            for v in niv:
                x = ref if v == B.BASE[p] else cfg[(cfg.parametre == p) & (cfg.valeur == v)
                                                   & (cfg.sequence == q)].iloc[0]
                ligne.append((x.bpp, x.energie_enc_j))
            ax.plot(*zip(*ligne), "-", color=B.COULEUR_PARAM[p], linewidth=1.5, alpha=0.7, zorder=2)
        for _, x in cfg[(cfg.parametre != "reference") & (cfg.sequence == q)].iterrows():
            c = B.COULEUR_PARAM[x.parametre]
            ax.errorbar(x.bpp, x.energie_enc_j, yerr=x.ic95_j, fmt="o", color=c, markersize=6.5,
                        capsize=3, elinewidth=1.1, markeredgecolor="white", zorder=4)
            pts.append((x.bpp, x.energie_enc_j, court[(x.parametre, int(x.valeur))], c))
        ax.errorbar(ref.bpp, ref.energie_enc_j, yerr=ref.ic95_j, fmt="o", color="black",
                    markersize=7.5, capsize=3, elinewidth=1.1, markeredgecolor="white", zorder=5)
        pts.append((ref.bpp, ref.energie_enc_j, "réf.", "black"))
        ax.set_xscale("log")
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.set_title(q, loc="left", fontsize=10.5, color=t["ink"], pad=6)
        ax.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="débit (bits par point, échelle log)",
                   ylabel="énergie de l'encodeur (J)")
        xs = [p_[0] for p_ in pts]
        ax.set_xlim(min(xs) / 1.25, max(xs) * 1.35)
        ax.set_xticks([x_ for x_ in (0.15, 0.25, 0.4, 0.6, 1.0, 1.8) if min(xs) / 1.25 < x_ < max(xs) * 1.35])
        ax.set_xticklabels([fr(x_, 2) if x_ < 1 else fr(x_, 1) for x_ in ax.get_xticks()])
        fig.canvas.draw()
        etiqueter(fig, ax, pts, fontsize=7.8)
        k8 = cfg[(cfg.parametre == "nnNormalEstimation") & (cfg.valeur == 8) & (cfg.sequence == q)].iloc[0]
        k8_gain.append((100 * (k8.energie_enc_j / ref.energie_enc_j - 1),
                        100 * (k8.bpp / ref.bpp - 1)))
    db = np.mean([g[1] for g in k8_gain])
    de = k8_pct
    leg = [Line2D([0], [0], color=B.COULEUR_PARAM[p], marker="o", linewidth=1.6, markersize=6, label=n)
           for p, n in (("geometryQP", "QP géométrie"), ("attributeQP", "QP attribut"),
                        ("nnNormalEstimation", "voisins k"),
                        ("iterationCountRefineSegmentation", "itérations"))]
    leg.append(Line2D([0], [0], color="black", marker="o", linestyle="none", markersize=7, label="référence"))
    fig.legend(handles=leg, loc="upper center", ncol=5, frameon=False, fontsize=8.8,
               bbox_to_anchor=(0.5, 0.995))
    fig.suptitle(f"Énergie contre débit : k = 8 baisse l'énergie de {fr(-de, 2)} % pour {fr(db, 1, True)} % de débit ; "
                 "les QP se paient en débit ou en qualité",
                 x=0.01, y=0.945, ha="left", fontsize=11, color=t["ink"])
    fig.text(0.01, 0.01,
             "Points : énergie moyenne ± IC 95 % (20 exécutions pour la référence, 5 sinon), non appariée ; "
             f"le chiffre du titre ({fr(de, 2, True)} %) est l'effet apparié par bloc.\n"
             "Débit : déterministe. Lignes : QP géométrie et QP attribut reliés à travers la référence.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    p = dossier / "energie_debit.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p, (de, db)


# =====================================================================
def main():
    t = theme(False)
    r, _ = C.charger_complet()
    cfg = pd.read_csv(B.RESULTATS / "suivi_complet_configs.csv")
    ecrits = []
    for metrique in METRIQUES:
        ecrits += figures_metrique(r, metrique, t)
    ecrits.append(fig_debit_distorsion(cfg, t)[0])
    enc = pd.read_csv(B.RESULTATS / "suivi_16_11_effets.csv")
    k8 = enc[(enc.parametre == "nnNormalEstimation") & (enc.valeur == 8)].iloc[0].variation_pct
    ecrits.append(fig_energie_debit(cfg, k8, t)[0])
    for p in ecrits:
        print(f"  ecrit -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
