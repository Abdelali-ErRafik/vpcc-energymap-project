#!/usr/bin/env python3
"""Figures du suivi du 16/11, redessinees pour etre LISIBLES dans un apercu markdown.

    python analysis/fig_lisibles.py

POURQUOI CE MODULE
------------------
Les premieres figures faisaient 1 300 a 1 700 px de large avec des polices de
8 pt : un apercu markdown (~900 px) les reduisait de moitie et le texte
devenait illisible. Ici, toutes les figures :

  - font 9,0 pouces a 105 dpi = 945 px : elles s'affichent a taille naturelle ;
  - ont des polices de 10 a 14 pt (le pied de page, 9,2 pt, est le plus petit) ;
  - n'ont qu'UN panneau quand c'est possible (au plus 2 x 2) ;
  - ont un titre qui enonce le resultat, en francais simple.

Les chiffres viennent des memes CSV que le document ; aucun n'est recopie.
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sps  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "analysis"))
import fig_suivi_16_11 as B  # noqa: E402
import fig_suivi_complet as C  # noqa: E402
import fig_courbes_parametres as FCP  # noqa: E402
from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

fr = B.fr
FIGS = B.RACINE / "figures" / "seizieme"
LARGEUR, DPI, POLICE = FCP.LARGEUR, FCP.DPI, FCP.POLICE

# Colonnes de la carte : les sous-modules mesures, en mots simples.
COLONNES = [
    ("patch_generation", "génération\ndes patches"),
    ("geometry_video_generation", "image\ngéométrie"),
    ("attribute_video_generation", "image\nattribut"),
    ("geometry_video_encoding_d0", "encodage\ngéométrie"),
    ("attribute_video_encoding_t0", "encodage\nattribut"),
    ("occupancy_video_encoding", "encodage\noccupation"),
    ("point_cloud_reconstruction", "recons-\ntruction"),
]
# Noms FRANCAIS des 10 etapes : les memes dans les graphes et dans les tableaux du suivi
# (le tableau ajoute le nom du code entre parentheses, pour qu'on retrouve l'etape).
NOM_ETAPE = {
    "patch_generation": "génération des patches",
    "patch_packing": "placement des patches",
    "occupancy_map_generation": "carte d'occupation",
    "occupancy_video_generation": "image d'occupation",
    "geometry_video_generation": "image géométrie",
    "attribute_video_generation": "image attribut",
    "geometry_video_encoding_d0": "encodage géométrie",
    "attribute_video_encoding_t0": "encodage attribut",
    "occupancy_video_encoding": "encodage occupation",
    "point_cloud_reconstruction": "reconstruction",
}
NOM_REGLAGE = {
    ("nnNormalEstimation", 8): "voisins k = 8", ("nnNormalEstimation", 32): "voisins k = 32",
    ("geometryQP", 16): "QP géométrie 16", ("geometryQP", 32): "QP géométrie 32",
    ("attributeQP", 22): "QP attribut 22", ("attributeQP", 42): "QP attribut 42",
    ("iterationCountRefineSegmentation", 5): "itérations 5",
    ("iterationCountRefineSegmentation", 20): "itérations 20",
}
VERDICTS = {  # texte du verdict de B.verdict -> (libelle simple, couleur)
    "sans effet": ("non détecté", "#7f7f7f"),
    "surcout": ("surcoût", "#c0392b"),
    "economie\nquasi gratuite": ("économie quasi gratuite", "#2e7d32"),
    "economie payante\n(qualite en baisse)": ("économie payante : la qualité baisse", "#b9770e"),
}


# =====================================================================
# Outils communs
# =====================================================================
def nouvelle(hauteur, nrows=1, ncols=1, **kw):
    return plt.subplots(nrows, ncols, figsize=(LARGEUR, hauteur), dpi=DPI, **kw)


def titre(fig, texte, t):
    fig.suptitle(texte, x=0.012, y=0.988, ha="left", va="top", fontsize=POLICE["titre"],
                 color=t["ink"], fontweight="bold")


def pied(fig, texte, t):
    fig.text(0.012, 0.012, texte, fontsize=POLICE["pied"], color=t["muted"],
             linespacing=1.4, va="bottom")


def axes_lisibles(ax, t, xlabel=None, ylabel=None):
    style_axes(ax, t)
    ax.tick_params(labelsize=POLICE["tick"], labelcolor=t["ink_soft"])
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=POLICE["axe"], color=t["ink_soft"])
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=POLICE["axe"], color=t["ink_soft"])


def sauver(fig, nom, t):
    FIGS.mkdir(parents=True, exist_ok=True)
    p = FIGS / nom
    fig.savefig(p, dpi=DPI, facecolor=t["surface"])
    return p


# =====================================================================
# Q1
# =====================================================================
def fig_carte(etapes, enc, t):
    """Quel reglage change quelle etape ? Une ligne par reglage, une colonne par etape."""
    n_l, n_c = len(B.VARIANTES), len(COLONNES) + 1
    M = np.full((n_l, n_c), np.nan)
    S = np.zeros((n_l, n_c), bool)
    for i, (p, v, _) in enumerate(B.VARIANTES):
        for j, (nom, _) in enumerate(COLONNES):
            x = etapes[(etapes.parametre == p) & (etapes.valeur == v) & (etapes.sous_module == nom)]
            if len(x):
                M[i, j], S[i, j] = x.iloc[0].variation_pct, bool(x.iloc[0].signif_holm)
        e = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
        M[i, n_c - 1], S[i, n_c - 1] = e.variation_pct, bool(e.signif_holm)
    fig, ax = nouvelle(6.4)
    ax.imshow(np.ma.masked_invalid(M), cmap="RdBu_r", vmin=-35, vmax=35, aspect="auto")
    for i in range(n_l):
        for j in range(n_c):
            v = M[i, j]
            if np.isnan(v):
                continue
            fort = abs(v) >= 18
            ax.text(j, i, fr(v, 1, True), ha="center", va="center",
                    fontsize=POLICE["tick"] if S[i, j] else POLICE["note"],
                    fontweight="bold" if S[i, j] else "normal",
                    color="white" if fort else ("#111111" if S[i, j] else "#666666"))
            if S[i, j]:
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                       edgecolor="black", linewidth=2.8, zorder=5))
    for y in (1.5, 3.5, 5.5):
        ax.axhline(y, color=t["surface"], linewidth=5)
    ax.axvline(n_c - 1.5, color=t["surface"], linewidth=7)
    ax.set_yticks(range(n_l))
    ax.set_yticklabels([NOM_REGLAGE[(p, v)] for p, v, _ in B.VARIANTES], fontsize=POLICE["tick"],
                       color=t["ink"])
    ax.set_xticks(range(n_c))
    ax.set_xticklabels([c for _, c in COLONNES] + ["TOTAL\nencodeur"],
                       fontsize=POLICE["note"] - 0.5)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    titre(fig, "Chaque réglage ne change que « son » étape (variation d'énergie, en %)", t)
    pied(fig, "Rouge : l'étape consomme plus. Bleu : elle consomme moins. Cadre noir : effet certain "
              "(test de Holm).\nSans cadre : trop petit pour être confirmé (pas forcément nul). Les étapes trop "
              "courtes pour le compteur ne sont pas affichées.", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, M


def fig_dose(r, enc, t):
    """Plus on tourne le bouton, plus l'energie change : un panneau par parametre."""
    c = B.variations_par_run(r, "enc_j")
    params = [("nnNormalEstimation", "voisins k", [8, 16, 32]),
              ("geometryQP", "QP géométrie", [16, 24, 32]),
              ("attributeQP", "QP attribut", [22, 32, 42]),
              ("iterationCountRefineSegmentation", "itérations", [5, 10, 20])]
    fig, axes = nouvelle(7.0, 2, 2, sharey=True)
    valeurs = {}
    for ax, (p, nom, niveaux) in zip(axes.ravel(), params):
        ys, hs = [], []
        for k, val in enumerate(niveaux):
            if val == B.BASE[p]:
                ys.append(0.0)
                hs.append(0.0)
                continue
            g = c[(c.parameter == p) & (c.parameter_value == val)]
            moy, ha, _, _, _ = B.stats_effet(g)
            ys.append(moy)
            hs.append(ha)
            for _, gs in g.groupby("sequence"):
                ax.plot(k, gs.pct.mean(), "o", color=B.COULEUR_PARAM[p], alpha=0.30, markersize=8,
                        zorder=2)
        valeurs[p] = (ys, hs)
        ax.errorbar(range(3), ys, yerr=hs, marker="o", markersize=10, linewidth=2.6,
                    color=B.COULEUR_PARAM[p], capsize=5, zorder=3)
        for k, yy in enumerate(ys):
            ax.annotate(("0" if yy == 0 else fr(yy, 1, True) + " %"), (k, yy),
                        textcoords="offset points", xytext=(0, 14 if yy >= 0 else -22),
                        ha="center", fontsize=POLICE["note"] + 0.5, color=t["ink"],
                        fontweight="bold", zorder=8,
                        bbox=dict(boxstyle="round,pad=0.15", fc=t["surface"], ec="none", alpha=0.9))
        ax.axhline(0, color=t["ink_soft"], linewidth=1.1, linestyle="--")
        ax.set_xticks(range(3))
        ax.set_xticklabels([f"{v}\n(référence)" if v == B.BASE[p] else str(v) for v in niveaux])
        ax.set_xlim(-0.5, 2.5)
        ax.set_title(nom, loc="left", fontsize=POLICE["axe"], fontweight="bold", pad=8)
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.8)
        ax.set_axisbelow(True)
        axes_lisibles(ax, t)
    for ax in axes[:, 0]:
        ax.set_ylabel("variation d'énergie (%)", fontsize=POLICE["axe"], color=t["ink_soft"])
    axes[0, 0].set_ylim(-14, 21)
    titre(fig, "L'énergie suit le réglage : plus on s'éloigne de la référence, plus elle change", t)
    pied(fig, "Point = moyenne des 20 comparaisons, barre = marge d'erreur (IC 95 %). Points clairs : chacune "
              "des 4 séquences.\nNégatif = économie. Itérations : l'écart sur l'énergie totale reste dans la marge d'erreur.", t)
    fig.tight_layout(rect=(0, 0.075, 1, 0.94))
    return fig, valeurs


def fig_par_sequence(eff_seq, enc, t):
    """L'effet va-t-il dans le meme sens sur chacune des 4 sequences ?

    Le graphe a formes et barres, avec le NOMBRE ecrit sur chaque point : une forme par
    sequence, le nombre est la variation d'energie de l'encodeur (%), la barre est la marge
    d'erreur (IC 95 %, 5 comparaisons). La moyenne des 4 est sous le nom du reglage.
    Les nombres sont poses apres le bout de chaque barre et ecartes jusqu'a ne plus se
    chevaucher (ni entre eux, ni sur un marqueur).
    """
    fig, ax = nouvelle(9.2)
    ypos, y, ordre = {}, 0.0, []
    for param in ["nnNormalEstimation", "geometryQP", "attributeQP",
                  "iterationCountRefineSegmentation"]:
        for p, v, _ in [(p, v, e) for p, v, e in B.VARIANTES if p == param]:
            ypos[(p, v)] = y
            ordre.append((p, v))
            y -= 1.1
        y -= 0.4
    dec = {"longdress": -0.33, "loot": -0.11, "redandblack": 0.11, "soldier": 0.33}
    lignes, points, ci_data = [], [], []
    for p, v in ordre:
        yy, col = ypos[(p, v)], B.COULEUR_PARAM[p]
        for seq in C.SEQS:
            x = eff_seq[(eff_seq.parametre == p) & (eff_seq.valeur == v)
                        & (eff_seq.sequence == seq)].iloc[0]
            yp = yy + dec[seq]
            ax.errorbar(x.energie_pct, yp, xerr=x.ic95_energie, fmt="none", ecolor=col, alpha=0.45,
                        linewidth=1.8, capsize=3, zorder=2)
            ax.plot(x.energie_pct, yp, C.MARQUEUR[seq], color=col, markersize=9,
                    markeredgecolor="white", markeredgewidth=0.7, zorder=3)
            lignes.append(dict(parametre=p, valeur=v, sequence=seq, pct=x.energie_pct,
                               ic=x.ic95_energie, y=yp))
            points.append((x.energie_pct, yp, fr(x.energie_pct, 1, True), col))
            ci_data.append(x.ic95_energie)
    ax.axvline(0, color=t["ink_soft"], linewidth=1.2, linestyle="--", zorder=1)
    ax.set_yticks([ypos[k] for k in ordre])
    etiquettes = []
    for p, v in ordre:
        m = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
        etiquettes.append(f"{NOM_REGLAGE[(p, v)]}\nmoyenne {fr(m.variation_pct, 1, True)} %")
    ax.set_yticklabels(etiquettes, fontsize=POLICE["note"] + 0.5, color=t["ink"], linespacing=1.3)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlim(-24, 34)
    ax.set_ylim(min(ypos.values()) - 0.75, max(ypos.values()) + 0.75)
    axes_lisibles(ax, t, xlabel="variation d'énergie de l'encodeur (%) — négatif = économie")
    ax.tick_params(axis="y", labelsize=POLICE["note"] + 0.5, labelcolor=t["ink"])
    meme, n_reg, hors0, n_cel = C.coherence_signes(eff_seq)
    titre(fig, f"Même sens sur les 4 séquences pour {meme} réglages actifs sur {n_reg}", t)
    fig.legend(handles=[Line2D([0], [0], marker=C.MARQUEUR[s_], color="none", markerfacecolor=t["ink_soft"],
                               markeredgecolor="white", markersize=10, label=s_) for s_ in C.SEQS],
               loc="upper right", ncol=4, frameon=False, fontsize=POLICE["legende"] - 0.5,
               title="une forme = une séquence", title_fontsize=POLICE["legende"] - 0.5,
               bbox_to_anchor=(0.995, 0.965))
    pied(fig, "Le nombre à côté d'un point est la variation d'énergie (%) de cette séquence ; la barre est la marge\n"
              "d'erreur (IC 95 %, 5 comparaisons). La moyenne des 4 séquences est écrite sous le nom du réglage.\n"
              "Une barre qui touche 0 : trop peu de mesures pour conclure sur cette séquence seule "
              f"({hors0} cas sur {n_cel} sont nets).", t)
    fig.tight_layout(rect=(0, 0.095, 1, 0.9))
    fig.canvas.draw()
    # Depart de chaque nombre : juste apres le bout de la barre d'erreur.
    dpi = fig.dpi
    decalages = []
    for (x, yp, _, _), ci in zip(points, ci_data):
        largeur_px = ax.transData.transform((x + ci, yp))[0] - ax.transData.transform((x, yp))[0]
        decalages.append(((largeur_px + 7) * 72.0 / dpi, -3))
    textes = FCP.etiqueter(fig, ax, points, fontsize=POLICE["note"], decalages=decalages)
    return fig, dict(points=pd.DataFrame(lignes), textes=textes)


# =====================================================================
# Q2
# =====================================================================
def fig_plancher(s, t):
    """Avant : l'energie des etapes courtes etait fausse. Apres : ~10 W a toutes les durees."""
    ancien = pd.read_csv(C.ANCIEN_STAGE)
    ancien = ancien.assign(
        ms=pd.to_numeric(ancien.stage_wall_ms, errors="coerce"),
        j=(ancien.energy_after_uj - ancien.energy_before_uj) / 1e6)
    old = ancien[(ancien.ms > 0) & (ancien.j > 0)]
    puiss_old = old.j / (old.ms / 1000.0)
    ok = s[s.measurement_status == "ok"]
    puiss_new = ok.stage_energy_j / ok.sample_interval_s
    fig, ax = nouvelle(5.8)
    ax.scatter(old.ms, puiss_old, s=22, color="#e15759", alpha=0.45, linewidths=0, zorder=2,
               label=f"lot du 09/11, lecture sudo ({len(old)} mesures)")
    ax.scatter(ok.stage_wall_ms, puiss_new, s=14, color="#2f7ed8", alpha=0.35, linewidths=0,
               zorder=3, label=f"lot du 15/11, lecture directe ({len(ok)} mesures valides)")
    ax.axhline(120, color=t["ink_soft"], linestyle=":", linewidth=1.5, zorder=1)
    ax.text(2.6e4, 135, "120 W : au-delà, c'est une erreur", ha="right", fontsize=POLICE["note"],
            color=t["ink_soft"])
    court = old[old.ms < 20]
    med_court = float(np.median(court.j / (court.ms / 1000.0)))
    med_new = float(np.median(puiss_new))
    ax.annotate(f"09/11 : les étapes courtes\naffichent {fr(med_court, 0)} W en médiane\n(le même ~1 J à chaque lecture)",
                xy=(5, med_court), xytext=(22, 480), fontsize=POLICE["note"] + 0.5, color="#b03a3c",
                arrowprops=dict(arrowstyle="->", color="#b03a3c", lw=1.4), ha="left", va="center")
    ax.annotate(f"15/11 : {fr(med_new, 1)} W en médiane,\nde 10 ms à 25 s",
                xy=(4000, med_new * 1.15), xytext=(450, 40), fontsize=POLICE["note"] + 0.5, color="#1f5fa8",
                arrowprops=dict(arrowstyle="->", color="#1f5fa8", lw=1.4), ha="left", va="center")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.5, 3.5e4)
    ax.set_ylim(2, 3500)
    ax.grid(True, color=t["grid"], linewidth=0.7, which="both", alpha=0.6)
    ax.legend(loc="upper right", fontsize=POLICE["legende"] - 1, frameon=True, framealpha=0.95,
              edgecolor="none")
    axes_lisibles(ax, t, xlabel="durée de l'étape (ms, échelle log)",
                  ylabel="puissance apparente = joules ÷ durée (W, log)")
    titre(fig, "Avant : l'énergie des étapes courtes était fausse. Après : ~10 W partout", t)
    pied(fig, "Un processeur de portable ne consomme pas 1 000 W. Avec « sudo cat », chaque lecture prenait 25 à 38 ms :\n"
              "les mesures s'empilaient et chaque étape courte recevait ~1 J d'instrument. Lecture directe : plus de décalage.", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, (med_court, med_new)


def fig_compteur(s, t):
    """Ce qui reste : le compteur n'avance que toutes les ~1 ms."""
    tau, lo, hi, T, z = B.periode_compteur(s)
    bornes = [0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.3]
    centres, fracs, bas, haut, ns = [], [], [], [], []
    for b0, b1 in zip(bornes[:-1], bornes[1:]):
        m = (T > b0) & (T <= b1)
        n_, k_ = int(m.sum()), int(z[m].sum())
        if n_ < 3:
            continue
        p_ = k_ / n_
        zz = 1.96
        den = 1 + zz ** 2 / n_
        ctr = (p_ + zz ** 2 / (2 * n_)) / den
        dem = zz * np.sqrt(p_ * (1 - p_) / n_ + zz ** 2 / (4 * n_ ** 2)) / den
        centres.append(T[m].mean())
        fracs.append(100 * p_)
        bas.append(100 * (p_ - (ctr - dem)))
        haut.append(100 * ((ctr + dem) - p_))
        ns.append(n_)
    fig, ax = nouvelle(5.2)
    xs = np.linspace(0.3, 1.3, 100)
    ax.plot(xs, 100 * np.clip(1 - xs / tau, 0, 1), color="#2f7ed8", linewidth=2.8,
            label=f"modèle : le compteur avance toutes les {fr(tau, 2)} ms", zorder=2)
    ax.errorbar(centres, fracs, yerr=[bas, haut], fmt="o", color="#e15759", markersize=9,
                capsize=4, linewidth=1.8, zorder=3, label="mesuré (étape de 1 ms), IC 95 %")
    ax.set_ylim(-3, 100)
    ax.set_xlim(0.3, 1.3)
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=POLICE["legende"], frameon=False)
    axes_lisibles(ax, t, xlabel="durée de la fenêtre de mesure (ms)",
                  ylabel="lectures qui valent exactement 0 (%)")
    titre(fig, f"Limite physique : le compteur avance toutes les {fr(tau, 2)} ms", t)
    demi = tau / 2
    pied(fig, f"Exemple : une fenêtre de {fr(demi, 2)} ms (la moitié de la période) donne environ 50 % de lectures à zéro ; "
              f"dès {fr(tau, 2)} ms, plus aucune.\n"
              f"Point rouge : pourcentage mesuré (n = nombre de lectures). Période estimée {fr(tau, 2)} ms "
              f"(IC 95 % : {fr(lo, 2)} à {fr(hi, 2)} ms).\n"
              "Sous ~10 ms une lecture isolée n'est pas fiable, mais la moyenne de nombreuses lectures l'est. "
              "C'est la résolution du matériel.", t)
    ax.axvline(tau, color="#2f7ed8", linestyle=":", linewidth=1.3, zorder=1)
    ax.plot([demi, tau], [50.0, 0.0], "o", color="#2f7ed8", markersize=8, zorder=4)
    fig.tight_layout(rect=(0, 0.17, 1, 0.94))
    # Les nombres : pourcentage et effectif de chaque point rouge, deux valeurs cles du modele.
    pts = [(c, f_, f"{fr(f_, 0)} % (n = {n_})", "#e15759") for c, f_, n_ in zip(centres, fracs, ns)]
    pts.append((demi, 50.0, f"50 % à {fr(demi, 2)} ms", "#2f7ed8"))
    pts.append((tau, 0.0, f"0 % dès {fr(tau, 2)} ms", "#2f7ed8"))
    fig.canvas.draw()
    textes = FCP.etiqueter(fig, ax, pts, fontsize=POLICE["note"])
    return fig, (tau, lo, hi, dict(textes=textes, bins=list(zip(centres, fracs, ns))))


def fig_ou_va_energie(ref, courtes_seq, borne_pct, t):
    """Les 10 etapes, par sequence : 7 mesurees a chaque encodage, 3 en moyenne (hachurees, *).

    Les 3 etapes les plus courtes pesent 0,01 a 0,3 J sur ~400 J : leur barre est invisible a
    cette echelle, on lit donc leur valeur a cote (hachure + etoile).
    """
    couleur = {"patch_generation": B.COULEUR_PARAM["nnNormalEstimation"],
               "geometry_video_encoding_d0": B.COULEUR_PARAM["geometryQP"],
               "attribute_video_encoding_t0": B.COULEUR_PARAM["attributeQP"]}
    ordre = [n for n, _ in B.COLONNES]                         # les 10 etapes, dans l'ordre du codec
    trois = list(couleur)
    part3 = []
    fig, axes = nouvelle(8.9, 2, 2, sharex=True)
    for ax, seq in zip(axes.ravel(), C.SEQS):
        g = ref[ref.sequence == seq].set_index("sous_module")
        cs = courtes_seq[courtes_seq.sequence == seq].set_index("sous_module")
        enc, run = g.loc["_encodeur7"], g.loc["_run_complet"]
        part3.append(100 * g.loc[trois, "energie_j"].sum() / enc.energie_j)
        y = np.arange(len(ordre))[::-1]
        for yy, nom in zip(y, ordre):
            if nom in cs.index:                                # etape courte : moyenne seulement
                e, h = cs.loc[nom, "energie_j"], cs.loc[nom, "ic95_j"]
                ax.barh(yy, e, color="white", edgecolor="#8a8a8a", hatch="////", height=0.64, zorder=2)
                ax.plot(e, yy, "o", markerfacecolor="white", markeredgecolor="#555555", markersize=6, zorder=4)
                ax.text(e + 6, yy, f"{fr(e, 3 if e < 0.1 else 2)} J *", va="center", fontsize=POLICE["note"],
                        color="#555555", style="italic")
            else:
                e, h = g.loc[nom, "energie_j"], g.loc[nom, "ic95_j"]
                ax.barh(yy, e, color=couleur.get(nom, "#b9b9b9"), height=0.64, zorder=2)
                ax.errorbar(e, yy, xerr=h, color=t["ink"], capsize=3, linewidth=1.3, zorder=3)
                ax.text(e + h + 5, yy, f"{fr(e, 1)} J", va="center", fontsize=POLICE["note"], color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([NOM_ETAPE[n] + (" *" if n in cs.index else "") for n in ordre],
                           fontsize=POLICE["note"], color=t["ink"])
        ax.set_title(f"{seq} : {fr(enc.energie_j, 0)} J", loc="left", fontsize=POLICE["axe"],
                     fontweight="bold", pad=6)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.8)
        ax.set_axisbelow(True)
        axes_lisibles(ax, t)
        ax.tick_params(axis="y", labelsize=POLICE["note"])
    axes[0, 0].set_xlim(0, 260)
    for ax in axes[1]:
        ax.set_xlabel("énergie (J)", fontsize=POLICE["axe"], color=t["ink_soft"])
    titre(fig, f"Où va l'énergie : 3 étapes sur 10 consomment {fr(np.mean(part3), 0)} % de l'encodeur", t)
    pied(fig, "Moyenne de 20 encodages par séquence, barre noire = marge d'erreur (IC 95 %). Couleur = le réglage qui "
              "commande l'étape\n(bleu : k, rouge : QP géométrie, orange : QP attribut).\n"
              "* Étape trop courte pour une mesure par encodage : moyenne sur 60 encodages (hachuré, barre invisible à cette "
              f"échelle).\nCes 3 étapes pèsent au plus {fr(borne_pct, 2)} % du total.", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, np.mean(part3)


def fig_deux_lots(lots, t):
    """Meme duree, energie differente entre le lot du 09/11 et celui du 15/11."""
    noms = {"patch_generation": "génération\ndes patches", "attribute_video_generation": "image\nattribut",
            "geometry_video_encoding_d0": "encodage\ngéométrie", "attribute_video_encoding_t0": "encodage\nattribut"}
    fig, ax = nouvelle(5.2)
    x = np.arange(len(lots))
    larg = 0.36
    for k, (col, ic, lab, c) in enumerate([("ecart_duree_pct", "ic95_duree", "durée", "#b9b9b9"),
                                           ("ecart_energie_pct", "ic95_energie", "énergie", "#d1495b")]):
        dec = (k - 0.5) * larg
        ax.bar(x + dec, lots[col], larg, yerr=lots[ic], color=c, capsize=5, label=lab, zorder=2,
               error_kw=dict(ecolor=t["ink"], linewidth=1.4))
        for xi, v, h in zip(x + dec, lots[col], lots[ic]):
            haut = v >= 0
            ax.text(xi, v + (h + 1.2 if haut else -h - 1.2), fr(v, 1, True) + " %", ha="center",
                    va="bottom" if haut else "top", fontsize=POLICE["note"] + 0.5, fontweight="bold",
                    color=t["ink"])
    ax.axhline(0, color=t["ink_soft"], linewidth=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels([noms[s_] for s_ in lots.sous_module], fontsize=POLICE["tick"])
    ax.set_ylim(min(-26, lots.ecart_energie_pct.min() - lots.ic95_energie.max() - 6),
                lots.ecart_energie_pct.max() + lots.ic95_energie.max() + 8)
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=POLICE["legende"], loc="upper right")
    axes_lisibles(ax, t, ylabel="écart du lot du 09/11 au lot du 15/11 (%)")
    titre(fig, "Même durée, énergie différente : les deux lots ne s'accordent pas en joules", t)
    pied(fig, "Mêmes images, mêmes réglages (avec perte r3, 10 itérations, 16 voisins), 3 séquences. Barre = marge "
              "d'erreur entre séquences.\n"
              f"Les durées concordent (écart d'au plus {fr(lots.ecart_duree_pct.abs().max(), 1)} %), pas l'énergie : "
              "seules les mesures du 15/11 servent pour les joules.", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, None


# =====================================================================
# Q3
# =====================================================================
def fig_economie(enc, qual, t):
    """Variation d'energie de chaque reglage, coloree par verdict."""
    fig, ax = nouvelle(5.8)
    y, ypos = 0.0, {}
    for i, (p, v, _) in enumerate(B.VARIANTES):
        ypos[(p, v)] = y
        y -= 1.0
        if i % 2 == 1:
            y -= 0.45
    vus = {}
    for _, e in enc.iterrows():
        q = qual[(qual.parametre == e.parametre) & (qual.valeur == e.valeur)]
        txt, col = B.verdict(e, q)
        lib, col = VERDICTS[txt]
        vus[lib] = col
        yy = ypos[(e.parametre, int(e.valeur))]
        ax.barh(yy, e.variation_pct, color=col, height=0.62, zorder=2)
        ax.errorbar(e.variation_pct, yy, xerr=e.ic95_bruit, fmt="none", ecolor="#222222", capsize=5,
                    linewidth=1.5, zorder=3)
        bout = e.variation_pct + np.sign(e.variation_pct) * (e.ic95_bruit + 0.5)
        ax.text(bout, yy, fr(e.variation_pct, 2, True) + " %", va="center",
                ha="left" if e.variation_pct >= 0 else "right", fontsize=POLICE["tick"],
                fontweight="bold", color=t["ink"])
    ax.axvline(0, color=t["ink_soft"], linewidth=1.2)
    ax.set_yticks([ypos[(p, v)] for p, v, _ in B.VARIANTES])
    ax.set_yticklabels([NOM_REGLAGE[(p, v)] for p, v, _ in B.VARIANTES], fontsize=POLICE["tick"],
                       color=t["ink"])
    ax.set_xlim(-11, 16)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    axes_lisibles(ax, t, xlabel="variation d'énergie de l'encodeur (%) — négatif = économie")
    ordre = ["économie quasi gratuite", "économie payante : la qualité baisse", "surcoût", "non détecté"]
    ax.legend(handles=[Patch(color=vus[o], label=o) for o in ordre if o in vus], loc="lower right",
              fontsize=POLICE["legende"] - 0.5, frameon=True, framealpha=0.92, edgecolor="none")
    titre(fig, "Un seul réglage économise sans abîmer la qualité : k = 8", t)
    pied(fig, "Barre noire : marge d'erreur (IC 95 %, 20 comparaisons). « Quasi gratuit » : le PSNR ne bouge pas de plus de "
              "0,1 dB,\nsur aucune séquence, en géométrie comme en couleur. Les QP économisent mais coûtent en qualité.", t)
    fig.tight_layout(rect=(0, 0.09, 1, 0.94))
    return fig, vus


def modele_patch_generation(s, parametre, niveaux):
    """Duree moyenne de patch_generation par valeur, et droite d'ajustement."""
    ok = s[(s.measurement_status == "ok") & (s.stage_name == "patch_generation")
           & (s.parameter == parametre)].copy()
    ok["t"] = ok.stage_wall_ms / 1000.0
    moy = [ok[ok.parameter_value == v].t.mean() for v in niveaux]
    b, a = np.polyfit(niveaux, moy, 1)
    return ok, moy, a, b


def fig_mecanisme(s, parametre, niveaux, nom, unite, t):
    """Duree de patch_generation selon un parametre : proportionnelle a k, plate pour les iterations."""
    ok, moy, a, b = modele_patch_generation(s, parametre, niveaux)
    col = B.COULEUR_PARAM[parametre]
    fig, ax = nouvelle(5.2)
    for seq, gs in ok.groupby("sequence"):
        m = [gs[gs.parameter_value == v].t.mean() for v in niveaux]
        ax.plot(niveaux, m, "-", color="#c9c9c9", linewidth=1.6, zorder=1)
    ax.plot(niveaux, moy, "o-", color=col, linewidth=3.0, markersize=10, zorder=3)
    for v, m_ in zip(niveaux, moy):
        ax.annotate(f"{fr(m_, 1)} s", (v, m_), textcoords="offset points", xytext=(0, 14),
                    ha="center", fontsize=POLICE["note"] + 0.5, fontweight="bold", color=t["ink"])
    xs = np.linspace(niveaux[0], niveaux[-1], 50)
    ax.plot(xs, a + b * xs, "--", color=col, linewidth=1.5, alpha=0.7, zorder=2)
    part = b * B.BASE[parametre] / np.mean([m_ for v, m_ in zip(niveaux, moy) if v == B.BASE[parametre]])
    ax.set_xticks(niveaux)
    ax.set_ylim(4, 29)
    ax.set_xlim(niveaux[0] - 0.08 * (niveaux[-1] - niveaux[0]), niveaux[-1] + 0.08 * (niveaux[-1] - niveaux[0]))
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(handles=[Line2D([0], [0], color=col, marker="o", linewidth=3, markersize=9, label="moyenne des 4 séquences"),
                       Line2D([0], [0], color="#c9c9c9", linewidth=2, label="chaque séquence")],
              loc="upper left", frameon=False, fontsize=POLICE["legende"])
    axes_lisibles(ax, t, xlabel=nom, ylabel="durée de patch_generation (s)")
    return fig, ax, (a, b, part), ok, moy


def fig_mecanisme_k(s, t):
    fig, ax, (a, b, part), _, _ = fig_mecanisme(s, "nnNormalEstimation", [8, 16, 32],
                                                "nombre de voisins k", "voisin", t)
    titre(fig, f"Pourquoi k agit : chaque voisin coûte {fr(1000 * b, 0)} ms à patch_generation", t)
    pied(fig, f"Droite : {fr(a, 1)} s de travail fixe + {fr(1000 * b, 0)} ms par voisin. À k = 16, la recherche des voisins "
              f"représente {fr(100 * part, 0)} % de l'étape.\nC'est ce travail-là qu'on retire en passant à k = 8.", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, (a, b, part)


def fig_mecanisme_iter(s, t):
    fig, ax, (a, b, part), _, _ = fig_mecanisme(s, "iterationCountRefineSegmentation", [5, 10, 20],
                                                "nombre d'itérations de raffinement", "itération", t)
    titre(fig, f"Les itérations coûtent peu : {fr(1000 * b, 0)} ms chacune, {fr(100 * part, 0)} % de l'étape", t)
    pied(fig, f"Droite : {fr(a, 1)} s fixes + {fr(1000 * b, 0)} ms par itération. Les 10 itérations de la référence ne pèsent que "
              f"{fr(100 * part, 0)} % de l'étape :\nretirer toute la boucle ne ferait gagner que cela, "
              "trop peu pour être vu dans l'énergie (bruit ±2 %).", t)
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    return fig, (a, b, part)


# =====================================================================
def toutes(r, s):
    """Construit toutes les figures ; retourne {nom_de_fichier: (fig, extra)}."""
    t = theme(False)
    enc = pd.read_csv(B.RESULTATS / "suivi_16_11_effets.csv")
    etapes = pd.read_csv(B.RESULTATS / "suivi_16_11_etapes.csv")
    qual = pd.read_csv(B.RESULTATS / "suivi_16_11_qualite.csv")
    ref = pd.read_csv(B.RESULTATS / "suivi_complet_reference.csv")
    eseq = pd.read_csv(B.RESULTATS / "suivi_complet_effets_sequences.csv")
    lots = pd.read_csv(B.RESULTATS / "suivi_complet_lots.csv")
    divers = pd.read_csv(B.RESULTATS / "suivi_complet_divers.csv").set_index("cle").valeur
    couv = pd.read_csv(B.RESULTATS / "suivi_complet_couverture.csv")
    t3 = couv[couv.sous_module.isin(["patch_packing", "occupancy_map_generation",
                                     "occupancy_video_generation"])].duree_moy_ms.sum() / 1000
    borne_pct = 100 * t3 * divers["puissance_max_w"] / r[r.is_reference == 1].rapl_package_energy_j.mean()
    return {
        "q1_carte.png": fig_carte(etapes, enc, t),
        "q1_dose.png": fig_dose(r, enc, t),
        "q1_par_sequence.png": fig_par_sequence(eseq, enc, t),
        "q2_plancher.png": fig_plancher(s, t),
        "q2_compteur.png": fig_compteur(s, t),
        "q2_ou_va_energie.png": fig_ou_va_energie(
            ref, pd.read_csv(B.RESULTATS / "suivi_complet_courtes_sequences.csv"), borne_pct, t),
        "q2_deux_lots.png": fig_deux_lots(lots, t),
        "q3_economie.png": fig_economie(enc, qual, t),
        "q3_mecanisme_k.png": fig_mecanisme_k(s, t),
        "q3_mecanisme_iterations.png": fig_mecanisme_iter(s, t),
    }


def main():
    t = theme(False)
    r, s = C.charger_complet()
    for nom, (fig, _) in toutes(r, s).items():
        print(f"  ecrit -> {sauver(fig, nom, t)}")
        plt.close(fig)
    return 0


if __name__ == "__main__":
    sys.exit(main())
