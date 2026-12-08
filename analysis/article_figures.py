#!/usr/bin/env python3
"""Figures de l'article, générées depuis results/article/*.csv avec le style de article_style.py.

    python analysis/article_donnees.py && python analysis/article_modele_cout.py
    python analysis/article_ablations.py
    python analysis/article_figures.py            # toutes les figures (PDF vectoriel + aperçu PNG)
    python analysis/article_figures.py fig0 fig3  # seulement celles-ci

Chaque figure est dessinée à sa taille FINALE (6,4 ou 3,4 pouces de large) avec une mise en page
contrainte : LaTeX les inclut à l'échelle 1:1, donc le texte fait la même taille dans toutes.
Aucun titre dans l'image : c'est la légende LaTeX.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch
from matplotlib.path import Path as TPath
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import article_style as S  # noqa: E402
from article_lang import nbm, verifier  # noqa: E402
from article_style import (AXIS, DOSSIER, INK, L, MUTED, PARAM, RACINE, SEQ_COLOR, SEQ_MARK, SEQS,  # noqa: E402
                           SOFT, STAGE, SURF, T, T_LABEL, T_NOTE, T_TICK, W1, W2, axe, nb, panneau, pc, plt)

STAGES_TOUS = ["patch_generation", "patch_packing", "occupancy_map_generation", "occupancy_video_generation",
               "geometry_video_generation", "attribute_video_generation", "occupancy_video_encoding",
               "geometry_video_encoding_d0", "attribute_video_encoding_t0", "point_cloud_reconstruction"]
GROUPES = [(T("Patch generation"), ["patch_generation"], "patch"),
           (T("Geometry video encoding (HM)"), ["geometry_video_encoding_d0"], "geo"),
           (T("Attribute video encoding (HM)"), ["attribute_video_encoding_t0"], "att"),
           (T("Other (7 stages)"), [s for s in STAGES_TOUS if s not in
                                    ("patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0")], "other")]
PAD = dict(w_pad=2 / 72, h_pad=2 / 72)


def ic95(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def teinte(couleur, k=0.22):
    """Mélange avec le blanc : fond clair des boîtes du schéma (le texte reste en encre)."""
    return tuple(1 - k * (1 - rgb(couleur)))


def nom_param(p):
    n = PARAM[p][0]
    return n if S.USETEX else n.replace("$", "")


def limites_englobantes(*bornes, pas=5):
    """Limites communes aux deux axes (arrondies au multiple de `pas`) qui contiennent TOUS les points et TOUTES
    les extrémités des barres d'incertitude : le cadre ne coupe aucun intervalle de confiance."""
    v = np.concatenate([np.ravel(np.asarray(b, float)) for b in bornes])
    v = v[np.isfinite(v)]
    return [float(pas * np.floor(v.min() / pas)), float(pas * np.ceil(v.max() / pas))]


def figure(largeur, hauteur, *args, **kw):
    """plt.subplots avec mise en page contrainte (marges calculées pour remplir exactement la taille)."""
    fig, axes = plt.subplots(*args, figsize=(largeur, hauteur), layout="constrained", **kw)
    fig.get_layout_engine().set(**PAD)
    return fig, axes


# ======================================================================================= fig0
def fig0_pipeline(runs):
    a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    tot = a[["E_" + s for s in STAGES_TOUS]].sum(axis=1)
    part = {s: float((a["E_" + s] / tot).mean() * 100) for s in STAGES_TOUS}

    def pct(*etapes):
        v = sum(part[e] for e in etapes)
        if v < 0.1:
            return ("$<$" + nb(0.1) + " \\%") if S.USETEX else ("<" + nb(0.1) + " %")
        return pc(v, 1)

    H, BH = 2.15, 0.62
    fig = plt.figure(figsize=(W2, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W2)
    ax.set_ylim(0, H)
    ax.axis("off")
    cols = {1: (0.00, 0.64), 2: (0.85, 1.25), 3: (2.30, 0.66), 4: (3.17, 1.02), 5: (4.40, 1.02), 6: (5.62, 0.78)}
    rows = {"top": 1.80, "mid": 1.075, "bot": 0.35}
    boites = {   # cle: (colonne, ligne, [lignes du nom], [lignes du sous-titre], pourcentage, couleur)
        "in": (1, "mid", [T("Input")], [T("point cloud")], None, None),
        "pg": (2, "mid", [T("Patch generation")], [T("normals, segmentation,"), T("refinement, patches")],
               pct("patch_generation"), "patch"),
        "pk": (3, "mid", [T("Patch"), T("packing")], [], pct("patch_packing"), "other"),
        "om": (4, "top", [T("Occupancy map")], [T("and image")],
               pct("occupancy_map_generation", "occupancy_video_generation"), "other"),
        "gi": (4, "bot", [T("Geometry and")], [T("attribute images")],
               pct("geometry_video_generation", "attribute_video_generation"), "other"),
        "ho": (5, "top", [T("HM: occupancy")], [T("video")], pct("occupancy_video_encoding"), "other"),
        "hg": (5, "mid", [T("HM: geometry")], [T("video")], pct("geometry_video_encoding_d0"), "geo"),
        "ha": (5, "bot", [T("HM: attribute")], [T("video")], pct("attribute_video_encoding_t0"), "att"),
        "bs": (6, "mid", [T("Bitstream")], [T("and reconstruction")], pct("point_cloud_reconstruction"), "other"),
    }
    geom = {}
    for k, (c, r, nom, sous, pc_, cle) in boites.items():
        x, w = cols[c]
        y = rows[r]
        geom[k] = (x, y, w)
        couleur = STAGE[cle] if cle else MUTED
        ax.add_patch(FancyBboxPatch((x, y - BH / 2), w, BH, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc=teinte(couleur) if cle else SURF, ec=couleur, lw=0.9, zorder=2))
        if S.USETEX:
            lignes = [f"\\textbf{{{n}}}" for n in nom]
            lignes += ["{\\fontsize{6}{7}\\selectfont\\color[HTML]{52514E} " + t + "}" for t in sous]
            if pc_:
                lignes.append(f"\\textbf{{{pc_}}}")
            texte = "\\begin{tabular}{c}" + "\\\\[-1pt]".join(lignes) + "\\end{tabular}"
        else:
            texte = "\n".join(nom + sous + ([pc_] if pc_ else []))
        ax.text(x + w / 2, y, texte, ha="center", va="center", fontsize=T_LABEL - 0.5, color=INK, zorder=3,
                linespacing=1.15)

    def fleche(a_, b_, ya=0.0, yb=0.0, coude=False):
        xa, ya_ = geom[a_][0] + geom[a_][2], geom[a_][1] + ya
        xb, yb_ = geom[b_][0], geom[b_][1] + yb
        if coude and abs(ya_ - yb_) > 1e-6:
            xm = (xa + xb) / 2
            chemin = TPath([(xa, ya_), (xm, ya_), (xm, yb_), (xb, yb_)],
                           [TPath.MOVETO, TPath.LINETO, TPath.LINETO, TPath.LINETO])
            ax.add_patch(FancyArrowPatch(path=chemin, arrowstyle="-|>", mutation_scale=6, lw=0.8, color=SOFT,
                                         shrinkA=0, shrinkB=0, zorder=1))
        else:
            ax.add_patch(FancyArrowPatch((xa, ya_), (xb, yb_), arrowstyle="-|>", mutation_scale=6, lw=0.8, color=SOFT,
                                         shrinkA=0, shrinkB=0, zorder=1))

    fleche("in", "pg")
    fleche("pg", "pk")
    fleche("pk", "om", coude=True)
    fleche("pk", "gi", coude=True)
    fleche("om", "ho")
    fleche("gi", "hg", coude=True)
    fleche("gi", "ha")
    fleche("ho", "bs", yb=0.17, coude=True)
    fleche("hg", "bs")
    fleche("ha", "bs", yb=-0.17, coude=True)
    S.sauver(fig, "fig0_pipeline", W2)


# ======================================================================================= fig1
def fig1_etapes(runs):
    d = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    fig, axes = figure(W2, 1.95, 1, 2, sharey=True)
    for ax, (pref, unite, lab, lettre) in zip(axes, [("E_", "J", T("energy per encoding (J)"), "a"),
                                                     ("T_", "s", T("time per encoding (s)"), "b")]):
        axe(ax, "x")
        total_max = 0
        for i, q in enumerate(SEQS):
            g = d[d.sequence == q]
            tot = g[[pref + s for s in STAGES_TOUS]].sum(axis=1).mean()
            gauche = 0.0
            for nom, etapes, cle in GROUPES:
                v = g[[pref + s for s in etapes]].sum(axis=1).mean()
                ax.barh(i, v, left=gauche, height=0.62, color=STAGE[cle], edgecolor=SURF, linewidth=0.8, zorder=3)
                if v / tot > 0.10:
                    ax.text(gauche + v / 2, i, L(f"{100 * v / tot:.0f} %"), ha="center", va="center",
                            fontsize=T_TICK, color=INK, zorder=4)
                gauche += v
            ax.text(gauche, i, f"  {tot:.0f} {unite}", va="center", ha="left", fontsize=T_TICK, color=SOFT)
            total_max = max(total_max, gauche)
        ax.set_xlim(0, total_max * 1.2)
        ax.set_yticks(range(4))
        ax.set_yticklabels(SEQS)
        ax.set_xlabel(L(lab))
        panneau(ax, lettre)
    axes[0].invert_yaxis()
    S.legende_haut(fig, [Patch(facecolor=STAGE[c], edgecolor="none") for _, _, c in GROUPES],
                   [n for n, _, _ in GROUPES], ncol=4)
    S.sauver(fig, "fig1_energy_time_by_stage", W2)


# ======================================================================================= fig2
def fig2_sous_etapes():
    s = pd.read_csv(RACINE / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
    s = s[s.is_reference == 1]
    parents = [("patch_generation", T("Patch generation"), T("measured, direct RAPL")),
               ("geometry_video_encoding_d0", T("Geometry video (HM)"), T("estimated from time")),
               ("attribute_video_encoding_t0", T("Attribute video (HM)"), T("estimated from time"))]
    noms = {"normal_estimation": T("normal estimation"), "segmentation_refinement": T("refinement"),
            "spatial_preparation": T("spatial prep."), "patch_construction_finalization": T("patch construction"),
            "connected_components": T("connected comp."), "prediction_mode_decisions": T("mode decision"),
            "transform_quantization_reconstruction": T("transform + quant."),
            "final_entropy_coding": T("entropy coding"), "reconstruction_filtering": T("in-loop filter"),
            "preparation_finalization": T("preparation")}
    fig, axes = figure(W2, 2.05, 1, 3)
    for ax, lettre, (p, titre, mode) in zip(axes, "abc", parents):
        axe(ax, "x")
        enf = s[s.stage_name.str.startswith(p + ".")].copy()
        enf["enfant"] = enf.stage_name.str.split(".").str[1]
        enf["part"] = 100 * enf.raw_stage_energy_j / enf.groupby("run_id").raw_stage_energy_j.transform("sum")
        m = enf.groupby(["enfant", "sequence"]).part.mean().unstack()
        m = m.loc[m.mean(axis=1).sort_values(ascending=False).index]
        y = np.arange(len(m))
        # sous-étapes que le protocole marque « intervalles trop courts » : lecture brute, donnée à titre indicatif
        courts = set(enf[enf.measurement_status == "short_intervals_unreliable"].enfant)
        court = np.array([e in courts for e in m.index])
        gris = to_rgba(STAGE["other"], 0.55)
        vals = m.mean(axis=1).to_numpy()
        ax.barh(y[~court], vals[~court], height=0.62, color=gris, zorder=2)
        if court.any():
            ax.barh(y[court], vals[court], height=0.62, color=gris, hatch="////", edgecolor=SURF, linewidth=0, zorder=2)
            ax.legend(handles=[Patch(facecolor=gris, hatch="////", edgecolor=SURF, linewidth=0)],
                      labels=[T("short intervals:\nindicative")], loc="lower right", fontsize=T_NOTE)
        for j, q in enumerate(SEQS):
            ax.scatter(m[q], y + (j - 1.5) * 0.15, s=11, marker=SEQ_MARK[q], color=SEQ_COLOR[q], edgecolor=SURF,
                       linewidth=0.3, zorder=4)
        ax.set_yticks(y)
        ax.set_yticklabels([noms[e] for e in m.index], fontsize=T_TICK)
        ax.invert_yaxis()
        ax.set_xlim(0, 72)
        ax.set_xlabel(L(T("share of the stage (%)")))
        panneau(ax, lettre, titre, note=mode)
    h, lab = S.poignees_points_sequences()
    S.legende_haut(fig, h, lab, ncol=4)
    S.sauver(fig, "fig2_substage_shares", W2)


# ======================================================================================= fig3
def fig3_puissance():
    p = pd.read_csv(DOSSIER / "modele_puissance.csv").set_index("etape")
    lignes = [("patch_generation", T("Patch generation"), "patch"), ("geometry_video_encoding_d0", T("Geometry video enc."), "geo"),
              ("attribute_video_encoding_t0", T("Attribute video enc."), "att"),
              ("attribute_video_generation", T("Attribute image gen."), "other"),
              ("geometry_video_generation", T("Geometry image gen."), "other"),
              ("point_cloud_reconstruction", T("Reconstruction"), "other"),
              ("occupancy_video_encoding", T("Occupancy video enc."), "other"),
              ("enc", T("Encoder (7 stages)"), None), ("run", T("Whole process"), None)]
    fig, ax = figure(W1, 2.4)
    axe(ax, "x")
    for i, (k, nom, cle) in enumerate(lignes):
        r = p.loc[k]
        coul = STAGE[cle] if cle else INK
        ax.errorbar(r.puissance_moy_w, i, xerr=r.puissance_ic95, fmt="o" if cle else "D", ms=4.2, color=coul,
                    mfc=coul if cle else SURF, mec=coul, mew=0.8, elinewidth=0.8, capsize=1.6, zorder=3)
        ax.text(r.puissance_moy_w + 0.13, i, nb(r.puissance_moy_w, 2), va="center", fontsize=T_NOTE + 0.5, color=SOFT)
    ax.axhline(6.5, color=AXIS, lw=0.5, ls=(0, (2, 2)))
    ax.set_yticks(range(len(lignes)))
    ax.set_yticklabels([n for _, n, _ in lignes], fontsize=T_TICK)
    ax.invert_yaxis()
    ax.set_xlim(9.4, 12.3)
    ax.set_xticks([9.5, 10, 10.5, 11, 11.5, 12])
    ax.set_xlabel(T("average package power (W)"))
    S.sauver(fig, "fig3_power_per_stage", W1 + 0.05)


# ======================================================================================= fig4
def fig4_importance():
    s = pd.read_csv(DOSSIER / "modele_sensibilite.csv")
    ordre = ["attributeQP", "geometryQP", "nnNormalEstimation", "iterationCountRefineSegmentation"]
    domaines = {"attributeQP": T("-12 to 48"), "geometryQP": T("-12 to 38"), "nnNormalEstimation": T("5 to 64"),
                "iterationCountRefineSegmentation": T("1 to 50")}
    fig, ax = figure(W1, 2.0)
    axe(ax, "x")
    etiquettes = []
    for i, p in enumerate(ordre):
        g = s[s.parametre == p]
        nom, coul, plein = PARAM[p]
        lo, hi = g.min_pct.mean(), g.max_pct.mean()
        ax.barh(i, hi - lo, left=lo, height=0.5, color=coul if plein else "white", edgecolor=coul, linewidth=1.0, zorder=3)
        ax.plot([g.min_pct.min(), g.max_pct.max()], [i, i], color=INK, lw=0.7, zorder=4)
        for v in (g.min_pct.min(), g.max_pct.max()):
            ax.plot([v, v], [i - 0.14, i + 0.14], color=INK, lw=0.7, zorder=4)
        ax.text(g.max_pct.max() + 1.5, i, L(f"{g.etendue_pct.mean():.0f} %"), va="center", fontsize=T_TICK, color=INK)
        dom = domaines[p].replace("-", "$-$") if S.USETEX else domaines[p]
        if S.USETEX:
            etiquettes.append("\\begin{tabular}{r}" + PARAM[p][0] + "\\\\[-1pt]{\\fontsize{6}{7}\\selectfont "
                              + dom + "}\\end{tabular}")
        else:
            etiquettes.append(nom_param(p) + "\n(" + dom + ")")
    ax.axvline(0, color=AXIS, lw=0.8, zorder=2)
    ax.set_yticks(range(4))
    ax.set_yticklabels(etiquettes, fontsize=T_TICK)
    ax.invert_yaxis()
    ax.set_xlim(-14, 76)
    ax.set_xlabel(L(T("change in encoder energy (% of reference)")))
    S.sauver(fig, "fig4_factor_importance", W1 + 0.05)


# ======================================================================================= fig5
def fig5_modeles():
    r = pd.read_csv(DOSSIER / "modele_loso.csv")
    r = r[r.cible == "E_enc_j"]
    modeles = [("M0", T("M0 naive"), STAGE["other"]), ("M1", T("M1 linear"), "#eda100"), ("M2", T("M2 per stage"), "#4a3aa7"),
               ("M3", T("M3 boosting"), "#e87ba4"),
               ("M4", T("M4 calibrated"), STAGE["patch"])]
    fig, (ax, ax2) = figure(W2, 1.98, 1, 2, width_ratios=[2.2, 1])
    axe(ax, "y")
    larg = 0.155
    for k, (m, nom, c) in enumerate(modeles):
        v = r[r.modele == m].set_index("sequence_test").loc[SEQS].mape.to_numpy()
        barres = ax.bar(np.arange(4) + (k - 2) * larg, v, width=larg * 0.9, color=c, zorder=3, label=nom,
                        hatch="////" if m == "M4" else None, edgecolor=SURF if m == "M4" else c, linewidth=0)
        if m == "M4":
            for b, val in zip(barres, v):
                ax.text(b.get_x() + b.get_width() / 2, val + 0.7, nb(val, 1), ha="center", va="bottom",
                        fontsize=T_NOTE, color=INK)
    ax.axhline(25, color=SOFT, lw=0.7, ls=(0, (3, 2)), zorder=2)
    # l'étiquette passe entre les groupes loot et redandblack, où aucune barre ne monte à 25 %
    ax.text(1.5, 25.8, L(T("25 % bar (H2)")), fontsize=T_NOTE, color=SOFT, va="bottom", ha="center")
    # M4 ne reçoit pas la même information que M0 à M3 : on le dit dans la figure, pas seulement dans la légende
    ax.text(1.0, 50.5, T("M4 (hatched): post hoc, calibrated\non four reference encodings of\nthe held-out sequence (M0 to M3\nnever see it)."),
            fontsize=T_NOTE, color=SOFT, va="top", ha="left", linespacing=1.25)
    ax.set_xticks(range(4))
    ax.set_xticklabels(SEQS)
    ax.set_ylim(0, 52)
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylabel(L(T("MAPE on the held-out sequence (%)")))
    ax.legend(loc="upper left", ncol=1, fontsize=T_NOTE + 0.3, bbox_to_anchor=(0.0, 1.0))
    panneau(ax, "a")
    p = pd.read_csv(DOSSIER / "modele_predictions.csv")
    axe(ax2, "both")
    for q in SEQS:
        g = p[(p.modele == "M4") & (p.sequence == q) & (~p.calibration)]
        ax2.scatter(g.mesure, g.prediction, s=7, marker=SEQ_MARK[q], color=SEQ_COLOR[q], alpha=0.85, edgecolor="none",
                    zorder=3, label=q)
    lim = [p.mesure.min() * 0.95, p.mesure.max() * 1.03]
    ax2.plot(lim, lim, color=SOFT, lw=0.7, zorder=2)
    ax2.set_xlim(lim)
    ax2.set_ylim(lim)
    ax2.set_box_aspect(1)
    ax2.set_xlabel(T("measured encoder energy (J)"))
    ax2.set_ylabel(T("predicted by M4 (J)"))
    ax2.legend(loc="upper left", fontsize=T_NOTE + 0.3, markerscale=1.3)
    panneau(ax2, "b")
    S.sauver(fig, "fig5_prediction_error", W2)


# ======================================================================================= fig6
def fig6_replication(runs):
    def effets(lot):
        d = runs[runs.lot == lot]
        out = {}
        for (q, p), g in d.groupby(["sequence", "parameter"]):
            ref = g[g.is_reference == 1].groupby("block_id").E_enc_j.mean()
            for v, gv in g[g.is_reference == 0].groupby("parameter_value"):
                x = gv.groupby("block_id").E_enc_j.mean()
                rel = 100 * (x / ref.loc[x.index] - 1)
                out[(q, p, v)] = (rel.mean(), ic95(rel))
        return out
    a, b = effets("15/11"), effets("04/12")
    com = sorted(set(a) & set(b))
    fig, ax = figure(W1, 3.0)
    axe(ax, "both")
    # limites calculées sur les barres d'incertitude (pas seulement sur les points) : aucune barre n'est coupée
    lim = limites_englobantes(*[[a[c][0] + s * a[c][1] for c in com] for s in (-1, 1)],
                              *[[b[c][0] + s * b[c][1] for c in com] for s in (-1, 1)])
    ax.plot(lim, lim, color=SOFT, lw=0.7, zorder=2)
    for q in SEQS:
        ks = [c for c in com if c[0] == q]
        ax.errorbar([a[c][0] for c in ks], [b[c][0] for c in ks], xerr=[a[c][1] for c in ks], yerr=[b[c][1] for c in ks],
                    fmt=SEQ_MARK[q], ms=3.6, color=SEQ_COLOR[q], mec=SURF, mew=0.3, elinewidth=0.5, capsize=0, zorder=3,
                    label=q)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_box_aspect(1)
    x = np.array([a[c][0] for c in com])
    y = np.array([b[c][0] for c in com])
    meme = int((np.sign(x) == np.sign(y)).sum())
    r_ = np.corrcoef(x, y)[0, 1]
    ax.text(0.04, 0.96, f"{meme}/{len(com)} {T('same sign')}\n$r={nbm(r_)}$" if S.USETEX else
            f"{meme}/{len(com)} {T('same sign')}\nr = {nb(r_, 2)}", transform=ax.transAxes, va="top", fontsize=T_TICK, color=INK)
    ax.set_xlabel(L(T("effect in lot A (%)")))
    ax.set_ylabel(L(T("effect in lot C (%)")))
    ax.legend(loc="lower right", fontsize=T_NOTE + 0.3, markerscale=1.3)
    S.sauver(fig, "fig6_replication_across_lots", W1 + 0.05)
    return len(com), meme, float(r_)


# ======================================================================================= fig7
def fig7_compromis(runs):
    d = runs[runs.lot == "04/12"]
    fig, axes = figure(W2, 2.05, 1, 2, sharey=True)
    for ax, lettre, (p, nom) in zip(axes, "ab", [("geometryQP", T("varying geometry QP")),
                                                  ("nnNormalEstimation", T("varying neighbours $k$"))]):
        axe(ax, "both")
        for q in SEQS:
            g = d[(d.sequence == q) & (d.parameter == p)]
            ref = g[g.is_reference == 1]
            m = g.groupby("parameter_value")[["E_enc_j", "psnr_p2point"]].mean()
            x = 100 * (m.E_enc_j / ref.E_enc_j.mean() - 1)
            y = m.psnr_p2point - ref.psnr_p2point.mean()
            ax.plot(x, y, "-" + SEQ_MARK[q], ms=3.4, lw=0.9, color=SEQ_COLOR[q], mec=SURF, mew=0.3, zorder=3)
            if q == "longdress":
                for v in (m.index.min(), m.index.max()):
                    droite = x.loc[v] > 0
                    if p == "nnNormalEstimation":      # courbe plate : l'étiquette passe au-dessus
                        pos, ha, va = (0, 7), "center", "bottom"
                    else:
                        pos, ha, va = ((4, 0), "left", "center") if droite else ((-4, 0), "right", "center")
                    ax.annotate(f"{v:g}".replace("-", "$-$") if S.USETEX else f"{v:g}", (x.loc[v], y.loc[v]),
                                xytext=pos, textcoords="offset points", fontsize=T_NOTE, color=SOFT, va=va, ha=ha)
        ax.axhline(0, color=AXIS, lw=0.6, zorder=2)
        ax.axvline(0, color=AXIS, lw=0.6, zorder=2)
        ax.margins(x=0.09)
        ax.set_xlabel(L(T("change in encoder energy (%)")))
        panneau(ax, lettre, nom if S.USETEX else nom.replace("$", ""))
    axes[0].set_ylabel(T("change in geometry PSNR (dB)"))
    h, lab = S.poignees_sequences()
    S.legende_haut(fig, h, lab, ncol=4)
    S.sauver(fig, "fig7_energy_quality_tradeoff", W2)


# ======================================================================================= fig8
def fig8_courbes(runs):
    d = runs[runs.lot == "04/12"]
    jeux = [("nnNormalEstimation", T("neighbours $k$"), 16),
            ("iterationCountRefineSegmentation", T("refinement iterations"), 10),
            ("geometryQP", T("geometry QP"), 24), ("attributeQP", T("attribute QP"), 32)]
    fig, axes = figure(W2, 3.7, 2, 2)
    for ax, lettre, (p, titre, ref_v) in zip(axes.ravel(), "abcd", jeux):
        axe(ax, "both")
        for q in SEQS:
            g = d[(d.sequence == q) & (d.parameter == p)]
            ref = g[g.is_reference == 1].set_index("block_id").E_enc_j
            xs, ms, cs = [], [], []
            for v, gv in g.groupby("parameter_value"):
                rel = 100 * (gv.set_index("block_id").E_enc_j / ref - 1)
                xs.append(v)
                ms.append(rel.mean())
                cs.append(ic95(rel) if rel.std() > 0 else 0)
            ax.errorbar(xs, ms, yerr=cs, fmt="-" + SEQ_MARK[q], ms=3.3, lw=0.9, capsize=1.3, elinewidth=0.5,
                        color=SEQ_COLOR[q], mec=SURF, mew=0.3, zorder=3)
        ax.axhline(0, color=AXIS, lw=0.6, zorder=2)
        ax.axvline(ref_v, color=AXIS, lw=0.6, ls=(0, (2, 2)), zorder=2)
        panneau(ax, lettre, titre if S.USETEX else titre.replace("$", ""))
    # étiquette française longue : sur deux lignes, sinon elle déborde sur la rangée voisine
    ylab = T("change in encoder energy (%)") if S.LANG == "en" else T("change in encoder energy (%)\n(2 lines)")
    for ax in axes[:, 0]:
        ax.set_ylabel(L(ylab))
    for ax in axes[1]:
        ax.set_xlabel(T("parameter value"))
    h, lab = S.poignees_sequences()
    S.legende_haut(fig, h, lab, ncol=4)
    S.sauver(fig, "fig8_sensitivity_curves", W2)


# ======================================================================================= fig9
def fig9_derive(runs):
    fig, axes = figure(W2, 1.95, 1, 2, sharey=True)
    resultat = {}
    for ax, lettre, (lot, dossier, nom) in zip(axes, "ab", [("15/11", "repeated_energy_ci_v1", "lot A"),
                                                            ("04/12", "native_substage_four_sequences_v1", "lot C")]):
        axe(ax, "both")
        brut = pd.read_csv(RACINE / "data" / dossier / "results.csv", parse_dates=["timestamp_utc"])
        r = runs[runs.lot == lot].merge(brut[["run_id", "timestamp_utc"]], on="run_id")
        ref = r[r.is_reference == 1].copy()
        ref["h"] = (ref.timestamp_utc - r.timestamp_utc.min()).dt.total_seconds() / 3600
        ref["ecart"] = 100 * (ref.E_enc_j / ref.groupby("sequence").E_enc_j.transform("mean") - 1)
        for q in SEQS:
            g = ref[ref.sequence == q]
            ax.scatter(g.h, g.ecart, s=9, marker=SEQ_MARK[q], color=SEQ_COLOR[q], edgecolor="none", alpha=0.9, zorder=3)
        pente, ord_, *_ = stats.linregress(ref.h, ref.ecart)
        xs = np.array([ref.h.min(), ref.h.max()])
        ax.plot(xs, ord_ + pente * xs, color=INK, lw=0.9, zorder=4)
        rho, pval = stats.spearmanr(ref.h, ref.ecart)
        resultat[lot] = (round(float(rho), 3), round(float(pval), 3), len(ref), round(float(pente), 3))
        ax.axhline(0, color=AXIS, lw=0.6, zorder=2)
        ax.set_xlabel(T("hours since the start of the lot"))
        ax.text(0.97, 0.05, f"$\\rho={nbm(rho)}$, $p={nbm(pval)}$" if S.USETEX else f"rho = {nb(rho, 2)}, p = {nb(pval, 2)}",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=T_TICK, color=INK)
        panneau(ax, lettre, T(nom))
    axes[0].set_ylabel(T("deviation from the sequence\nmean (\\%)") if S.USETEX else T("deviation from the sequence\nmean (%)"))
    h, lab = S.poignees_points_sequences()
    S.legende_haut(fig, h, lab, ncol=4)
    S.sauver(fig, "fig9_drift", W2)
    return resultat


# ======================================================================================= fig10
def fig10_validation_sous_etapes():
    p = pd.read_csv(RACINE / "results" / "suivi_23_11_prediction.csv")
    fig, ax = figure(W1, 3.0)
    axe(ax, "both")
    marq = {"nnNormalEstimation": "o", "iterationCountRefineSegmentation": "o", "geometryQP": "s", "attributeQP": "^"}
    for par, (nom, coul, plein) in PARAM.items():
        g = p[p.parametre == par]
        ax.errorbar(g.predit_pct, g.run_pct, yerr=g.run_ic95, fmt=marq[par], ms=3.8, color=coul,
                    mfc=coul if plein else SURF, mec=coul, mew=0.8, elinewidth=0.5, capsize=0, zorder=3, label=nom_param(par))
    # limites calculées sur les barres d'incertitude (pas seulement sur les points) : aucune barre n'est coupée
    lim = limites_englobantes(p.run_pct - p.run_ic95, p.run_pct + p.run_ic95, p.predit_pct)
    ax.plot(lim, lim, color=SOFT, lw=0.7, ls=(0, (3, 2)), zorder=2)
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_box_aspect(1)
    ax.set_xlabel(L(T("predicted from the targeted sub-stage (%)")))
    ax.set_ylabel(L(T("measured on the whole run (%)")))
    pente, _, r, _, _ = stats.linregress(p.predit_pct, p.run_pct)
    dans_ic = T("within the 95\\% CI") if S.USETEX else T("within the 95% CI")
    pente_txt = T("slope")
    ax.text(0.04, 0.96, (f"{int(p.dans_ic.sum())}/{len(p)} {dans_ic}\n{pente_txt} {nb(pente, 2)}, $R^2={nbm(r ** 2)}$"
                         if S.USETEX else
                         f"{int(p.dans_ic.sum())}/{len(p)} {dans_ic}\n{pente_txt} {nb(pente, 2)}, R2 = {nb(r ** 2, 2)}"),
            transform=ax.transAxes, va="top", fontsize=T_TICK, color=INK)
    ax.legend(loc="lower right", fontsize=T_NOTE + 0.3)
    S.sauver(fig, "fig10_substage_validation", W1 + 0.05)


# ======================================================================================= fig11
def fig11_threads():
    """Lot D : variation du temps, de l'énergie et de la puissance quand le nombre de threads passe de 1 à 6."""
    t = pd.read_csv(DOSSIER / "threads_effets.csv")
    fig, axes = figure(W2, 1.95, 1, 3, sharex=True)
    for ax, lettre, (cle, titre) in zip(axes, "abc", [("temps", T("time")), ("energie", T("energy")), ("puissance", T("power"))]):
        axe(ax, "both")
        for q in SEQS:
            g = t[t.sequence == q].sort_values("nbThread")
            ax.errorbar(g.nbThread, g[f"d_{cle}_pct"], yerr=g[f"d_{cle}_ic"], fmt="-" + SEQ_MARK[q], ms=3.3, lw=0.9, capsize=1.3,
                        elinewidth=0.5, color=SEQ_COLOR[q], mec=SURF, mew=0.3, zorder=3)
        ax.axhline(0, color=AXIS, lw=0.6, zorder=2)
        ax.set_xticks([1, 2, 4, 6])
        ax.set_xlabel(T("encoding threads"))
        panneau(ax, lettre, titre)
    axes[0].set_ylabel(L(T("change against 1 thread (%)")))
    h, lab = S.poignees_sequences()
    S.legende_haut(fig, h, lab, ncol=4)
    S.sauver(fig, "fig11_threads", W2)


FIGURES = {
    "fig0": lambda runs: fig0_pipeline(runs), "fig1": lambda runs: fig1_etapes(runs),
    "fig2": lambda runs: fig2_sous_etapes(), "fig3": lambda runs: fig3_puissance(),
    "fig4": lambda runs: fig4_importance(), "fig5": lambda runs: fig5_modeles(),
    "fig6": lambda runs: print("réplication : %d cellules, %d même signe, r = %.3f" % fig6_replication(runs)),
    "fig7": lambda runs: fig7_compromis(runs), "fig8": lambda runs: fig8_courbes(runs),
    "fig9": lambda runs: print("dérive :", fig9_derive(runs)), "fig10": lambda runs: fig10_validation_sous_etapes(),
    "fig11": lambda runs: fig11_threads(),
}


def main():
    runs = pd.read_csv(DOSSIER / "runs.csv")
    for nom in sys.argv[1:] or list(FIGURES):
        FIGURES[nom](runs)
    verifier()                    # en français : échoue si un texte visible n'est pas traduit


if __name__ == "__main__":
    main()
