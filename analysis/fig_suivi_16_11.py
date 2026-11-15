#!/usr/bin/env python3
"""Figures et chiffres du suivi du 16/11/2026 — lot repeated_energy_ci_v1.

    python analysis/fig_suivi_16_11.py

SOURCE
------
Le lot de Mohamed du 15/11 : 240 executions, 5 blocs x 48 configurations,
lecture RAPL directe, meme binaire encodeur que le lot du 14/11 (sha256).

CE QUE CE SCRIPT AJOUTE A SES FICHIERS
--------------------------------------
Mohamed fournit des IC apparies PAR SEQUENCE (n = 5 paires). Ici on
ajoute ce qu'il faut pour REPONDRE aux trois questions du prof :

  - l'energie de l'ENCODEUR seul (7 sous-modules toujours valides), qui
    n'est pas diluee par la part hors sondes (19 %, lecture .ply,
    ecriture du bitstream, decodage + PSNR) ;
  - deux niveaux d'inference, a ne jamais confondre :
        (a) bruit machine     : 20 paires, t(19)
        (b) generalisation    : 4 moyennes par sequence, t(3)
  - la correction de Holm sur les tests simultanes ;
  - la qualite PAR SEQUENCE : l'encodeur est deterministe, PSNR et debit
    sont identiques d'une repetition a l'autre. Il n'y a donc que 4
    valeurs independantes par configuration, pas 20 — un IC calcule sur
    20 paires serait trop etroit.

CONVENTION DE SIGNE
-------------------
Partout : variation d'energie par rapport a la reference, en %.
NEGATIF = ECONOMIE.

Les chiffres sont ecrits dans results/suivi_16_11_*.csv : le document et
les tests lisent CES fichiers, jamais une valeur recopiee a la main.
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

DATA = RACINE / "data" / "repeated_energy_ci_v1"
ANCIEN = RACINE / "data" / "final_energy_mapping" / "tmc2_stage_energy.csv"
FIGS = RACINE / "figures" / "suivi_16_11"
RESULTATS = RACINE / "results"

BASE = {"iterationCountRefineSegmentation": 10, "nnNormalEstimation": 16,
        "geometryQP": 24, "attributeQP": 32}

# Les 7 sous-modules mesures dans les 240 executions : leur somme est
# l'energie de l'encodeur, comparable entre toutes les configurations.
# patch_packing (181/240) est exclu de la somme : sa mesure manque pour
# longdress, la somme ne serait pas comparable d'une sequence a l'autre.
ENC7 = ["patch_generation", "geometry_video_generation",
        "attribute_video_generation", "geometry_video_encoding_d0",
        "attribute_video_encoding_t0", "occupancy_video_encoding",
        "point_cloud_reconstruction"]

# Ordre du pipeline pour la carte de controle.
COLONNES = [
    ("patch_generation", "patch_generation"),
    ("patch_packing", "patch_packing*"),
    ("occupancy_map_generation", "occupancy_map"),
    ("occupancy_video_generation", "occupancy_video"),
    ("geometry_video_generation", "geometry_image"),
    ("attribute_video_generation", "attribute_image"),
    ("geometry_video_encoding_d0", "geometry_enc"),
    ("attribute_video_encoding_t0", "attribute_enc"),
    ("occupancy_video_encoding", "occupancy_enc"),
    ("point_cloud_reconstruction", "reconstruction"),
]

# (parametre, valeur, etiquette) — les 8 variantes, groupees par parametre.
VARIANTES = [
    ("nnNormalEstimation", 8, "voisins k = 8"),
    ("nnNormalEstimation", 32, "voisins k = 32"),
    ("geometryQP", 16, "QP geometrie = 16"),
    ("geometryQP", 32, "QP geometrie = 32"),
    ("attributeQP", 22, "QP attribut = 22"),
    ("attributeQP", 42, "QP attribut = 42"),
    ("iterationCountRefineSegmentation", 5, "iterations = 5"),
    ("iterationCountRefineSegmentation", 20, "iterations = 20"),
]

COULEUR_PARAM = {"nnNormalEstimation": "#2f7ed8",
                 "geometryQP": "#e15759",
                 "attributeQP": "#f28e2b",
                 "iterationCountRefineSegmentation": "#7f7f7f"}


def fr(x, nd=1, signe=False):
    """Nombre au format francais (virgule decimale)."""
    s = f"{x:+.{nd}f}" if signe else f"{x:.{nd}f}"
    return s.replace(".", ",")


# =====================================================================
# Donnees
# =====================================================================
def charger(data=DATA):
    r = pd.read_csv(data / "results.csv")
    s = pd.read_csv(data / "stage_energy.csv")
    ok = s[(s.measurement_status == "ok") & (s.stage_name.isin(ENC7))]
    comptes = ok.groupby("run_id").size()
    # Garde-fou : la somme n'a de sens que si les 7 sous-modules sont la.
    manquants = set(r.run_id) - set(comptes[comptes == len(ENC7)].index)
    if manquants:
        raise ValueError(f"{len(manquants)} execution(s) sans les 7 "
                         f"sous-modules valides : la somme encodeur ne "
                         f"serait pas comparable")
    r = r.set_index("run_id")
    r["enc_j"] = ok.groupby("run_id").stage_energy_j.sum()
    r["hors_sondes_j"] = r.rapl_package_energy_j - r.enc_j
    return r.reset_index(), s


def holm(pvals):
    """p-valeurs ajustees de Holm (controle du risque global)."""
    p = np.asarray(pvals, float)
    ordre = np.argsort(p)
    m = len(p)
    aj = np.empty(m)
    courant = 0.0
    for rang, i in enumerate(ordre):
        courant = max(courant, (m - rang) * p[i])
        aj[i] = min(1.0, courant)
    return aj


def variations_par_run(r, col):
    """Variation % de `col` pour chaque candidat, appariee par bloc.

    Le partenaire d'un candidat est la reference du MEME (parametre,
    sequence, bloc) : executee quelques minutes plus tot ou plus tard,
    donc soumise au meme etat thermique.
    """
    ref = (r[r.is_reference == 1]
           .set_index(["parameter", "sequence", "block_id"])[col])
    c = r[r.is_reference == 0].copy()
    c["ref"] = [ref[(p, s, b)] for p, s, b in
                zip(c.parameter, c.sequence, c.block_id)]
    c["pct"] = 100.0 * (c[col] / c["ref"] - 1.0)
    return c


def stats_effet(pct_par_run):
    """(moyenne, demi-IC bruit n=20, demi-IC sequences n=4, p).

    (a) bruit machine : les 20 paires, Student t(19). Repond a « l'effet
        depasse-t-il le bruit de MESURE sur ces 4 sequences ? ».
    (b) generalisation : 4 moyennes par sequence, Student t(3). Repond a
        « l'effet se retrouve-t-il d'une sequence a l'autre ? ». Plus
        large, et c'est le niveau qu'un relecteur attaquera.
    """
    v = pct_par_run.pct.to_numpy(float)
    n = len(v)
    moy = v.mean()
    ha = sps.sem(v) * sps.t.ppf(0.975, n - 1)
    seq = pct_par_run.groupby("sequence").pct.mean().to_numpy(float)
    hb = sps.sem(seq) * sps.t.ppf(0.975, len(seq) - 1)
    p = sps.ttest_1samp(v, 0.0).pvalue
    return moy, ha, hb, p, n


def effets_encodeur(r):
    """Une ligne par variante : energie de l'encodeur seul."""
    c = variations_par_run(r, "enc_j")
    lignes = []
    for param, val, etiq in VARIANTES:
        g = c[(c.parameter == param) & (c.parameter_value == val)]
        moy, ha, hb, p, n = stats_effet(g)
        lignes.append(dict(parametre=param, valeur=val, etiquette=etiq,
                           n_paires=n, variation_pct=moy,
                           ic95_bruit=ha, ic95_sequences=hb, p=p))
    d = pd.DataFrame(lignes)
    d["p_holm"] = holm(d.p)
    d["signif_holm"] = d.p_holm < 0.05
    return d


def effets_par_etape(r, s):
    """variation % d'energie par (variante x sous-module), apparie."""
    ok = s[s.measurement_status == "ok"]
    ref = (ok[ok.is_reference == 1]
           .set_index(["parameter", "sequence", "block_id", "stage_name"])
           .stage_energy_j)
    lignes = []
    for param, val, etiq in VARIANTES:
        for nom, _ in COLONNES:
            g = ok[(ok.parameter == param) & (ok.parameter_value == val)
                   & (ok.stage_name == nom) & (ok.is_reference == 0)]
            pct = []
            for _, x in g.iterrows():
                k = (x.parameter, x.sequence, x.block_id, x.stage_name)
                if k in ref.index:
                    pct.append(100.0 * (x.stage_energy_j / ref[k] - 1.0))
            if len(pct) >= 5:
                v = np.array(pct)
                lignes.append(dict(
                    parametre=param, valeur=val, sous_module=nom,
                    n_paires=len(v), variation_pct=v.mean(),
                    ic95=sps.sem(v) * sps.t.ppf(0.975, len(v) - 1),
                    p=sps.ttest_1samp(v, 0.0).pvalue))
    d = pd.DataFrame(lignes)
    d["p_holm"] = holm(d.p)
    d["signif_holm"] = d.p_holm < 0.05
    return d


def qualite_par_sequence(r):
    """Deltas de qualite — DETERMINISTES : une valeur par (config, sequence)."""
    q = (r.groupby(["parameter", "parameter_value", "sequence"])
          .agg(bpp=("total_bpp", "first"), pg=("psnr_p2point", "first"),
               py=("psnr_y", "first"))
          .reset_index())
    lignes = []
    for param, val, _ in VARIANTES:
        for seq in sorted(q.sequence.unique()):
            a = q[(q.parameter == param) & (q.parameter_value == BASE[param])
                  & (q.sequence == seq)].iloc[0]
            b = q[(q.parameter == param) & (q.parameter_value == val)
                  & (q.sequence == seq)].iloc[0]
            lignes.append(dict(parametre=param, valeur=val, sequence=seq,
                               d_psnr_geo=b.pg - a.pg, d_psnr_col=b.py - a.py,
                               d_bpp_pct=100 * (b.bpp / a.bpp - 1)))
    return pd.DataFrame(lignes)


def periode_compteur(s, stage="occupancy_video_generation"):
    """Periode de mise a jour du compteur RAPL, ajustee sur les lectures nulles.

    Si le compteur avance toutes les tau ms, une fenetre de duree T ne
    voit AUCUNE mise a jour avec la probabilite 1 - T/tau (T < tau). On
    ajuste tau par maximum de vraisemblance sur les lectures de l'etape
    la plus courte, et on en deduit un IC par rapport de vraisemblance.
    """
    g = s[s.stage_name == stage]
    T = (g.sample_interval_s * 1000.0).to_numpy(float)
    z = ((g.energy_after_uj - g.energy_before_uj) == 0).to_numpy(float)
    grille = np.linspace(0.6, 2.5, 381)
    eps = 1e-3

    def ll(tau):
        p = np.clip(1.0 - T / tau, eps, 1.0 - eps)
        return float(np.sum(z * np.log(p) + (1 - z) * np.log(1 - p)))

    vals = np.array([ll(t) for t in grille])
    i = int(np.argmax(vals))
    dans = grille[vals >= vals[i] - 1.92]       # chi2(1)/2 pour 95 %
    return grille[i], dans.min(), dans.max(), T, z


# =====================================================================
# Figures
# =====================================================================
def fig_carte_controle(par_etape, enc, t):
    """Q1 — qui controle quoi : variation d'energie par sous-module."""
    lignes = [(p, v, e) for p, v, e in VARIANTES]
    n_c = len(COLONNES) + 1                          # + colonne ENCODEUR
    fig, ax = plt.subplots(figsize=(12.4, 5.0))

    cmap = plt.get_cmap("RdBu_r")
    vmax = 15.0
    for i, (p, v, e) in enumerate(lignes):
        for j, (nom, court) in enumerate(COLONNES):
            g = par_etape[(par_etape.parametre == p) & (par_etape.valeur == v)
                          & (par_etape.sous_module == nom)]
            x0, y0 = j, len(lignes) - 1 - i
            if g.empty:
                ax.add_patch(plt.Rectangle((x0, y0), 1, 1, facecolor="#eceae5",
                                           edgecolor="white", hatch="///",
                                           linewidth=1.2))
                continue
            row = g.iloc[0]
            val = row.variation_pct
            ax.add_patch(plt.Rectangle(
                (x0, y0), 1, 1, facecolor=cmap(0.5 + 0.5 * np.clip(val / vmax, -1, 1)),
                edgecolor="white", linewidth=1.2))
            etoile = "*" if row.signif_holm else ""
            fort = abs(val) > 9
            ax.text(x0 + 0.5, y0 + 0.5, f"{fr(val, 1, True)}{etoile}",
                    ha="center", va="center", fontsize=8.3,
                    color="white" if fort else t["ink"],
                    weight="bold" if row.signif_holm else "normal")
        # colonne encodeur (somme des 7 sous-modules)
        e_row = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
        x0, y0 = len(COLONNES) + 0.25, len(lignes) - 1 - i
        ax.add_patch(plt.Rectangle(
            (x0, y0), 1, 1,
            facecolor=cmap(0.5 + 0.5 * np.clip(e_row.variation_pct / vmax, -1, 1)),
            edgecolor=t["ink"], linewidth=1.6))
        ax.text(x0 + 0.5, y0 + 0.5,
                f"{fr(e_row.variation_pct, 1, True)}{'*' if e_row.signif_holm else ''}",
                ha="center", va="center", fontsize=8.8, weight="bold",
                color="white" if abs(e_row.variation_pct) > 9 else t["ink"])

    # separateurs entre parametres
    for k in (2, 4, 6):
        ax.axhline(len(lignes) - k, color=t["ink_soft"], linewidth=1.2)

    ax.set_xlim(0, n_c + 0.25)
    ax.set_ylim(0, len(lignes))
    ax.set_xticks([j + 0.5 for j in range(len(COLONNES))] + [len(COLONNES) + 0.75])
    ax.set_xticklabels([c for _, c in COLONNES] + ["ENCODEUR\n(7 sous-modules)"],
                       rotation=32, ha="right", fontsize=8.6, color=t["ink_soft"])
    ax.set_yticks([len(lignes) - 1 - i + 0.5 for i in range(len(lignes))])
    ax.set_yticklabels([e for _, _, e in lignes], fontsize=9, color=t["ink_soft"])
    ax.tick_params(length=0)
    for sp_ in ax.spines.values():
        sp_.set_visible(False)
    ax.set_title("Qui controle quoi ?  Variation d'energie par sous-module (%)",
                 loc="left", pad=12)

    fig.text(0.01, 0.012,
             "BLEU = economie, ROUGE = surcout.  Gras + * = significatif apres "
             "correction de Holm sur toutes les cellules.  Hachure = non "
             "mesurable (etape sous la periode du compteur, ~1 ms).\n"
             "* patch_packing : mesure pour 3 sequences sur 4 (longdress, 9 ms, "
             "sous le seuil de 10 ms).  Chaque cellule : 20 paires "
             "candidat/reference du meme bloc (15 pour patch_packing).",
             fontsize=7.4, color=t["muted"])
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    p = FIGS / "figQ1a_carte_controle.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def fig_dose_reponse(r, enc, t):
    """Q1 — l'energie change quand le parametre change : une courbe par parametre."""
    c = variations_par_run(r, "enc_j")
    params = [("nnNormalEstimation", "voisins pour les normales (k)", [8, 16, 32]),
              ("geometryQP", "QP geometrie", [16, 24, 32]),
              ("attributeQP", "QP attribut", [22, 32, 42]),
              ("iterationCountRefineSegmentation", "iterations de raffinement",
               [5, 10, 20])]
    fig, axes = plt.subplots(1, 4, figsize=(12.6, 3.9), sharey=True)
    for ax, (p, titre, niveaux) in zip(axes, params):
        pos = list(range(len(niveaux)))          # axe CATEGORIEL : 3 niveaux
        ys, hs = [], []
        for k, val in enumerate(niveaux):
            if val == BASE[p]:
                ys.append(0.0); hs.append(0.0)   # la reference, par definition
                continue
            g = c[(c.parameter == p) & (c.parameter_value == val)]
            moy, ha, _, _, _ = stats_effet(g)
            ys.append(moy); hs.append(ha)
            # moyenne de chaque sequence : l'heterogeneite reste visible
            for _, gs in g.groupby("sequence"):
                ax.plot(k, gs.pct.mean(), "o", color=COULEUR_PARAM[p],
                        alpha=0.30, markersize=5, zorder=2)
        ax.errorbar(pos, ys, yerr=hs, marker="o", markersize=7, linewidth=2.2,
                    color=COULEUR_PARAM[p], capsize=4, zorder=3)
        for k, yy in enumerate(ys):
            ax.annotate(fr(yy, 1, True) + " %", (k, yy), textcoords="offset points",
                        xytext=(0, 11 if yy >= 0 else -17), ha="center",
                        fontsize=8.6, color=t["ink"])
        ax.axhline(0, color=t["ink_soft"], linewidth=1.0, linestyle="--")
        ax.set_xticks(pos)
        ax.set_xticklabels([str(v) + ("\n(ref.)" if v == BASE[p] else "")
                            for v in niveaux], color=t["ink_soft"])
        ax.set_xlim(-0.5, len(niveaux) - 0.5)
        ax.set_title(titre, loc="left", pad=8, fontsize=9.6)
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t)
    axes[0].set_ylabel("variation d'energie de l'encodeur (%)",
                       color=t["ink_soft"])
    axes[0].set_ylim(-15, 18)
    fig.suptitle("L'energie suit le parametre : une courbe par bouton",
                 x=0.01, ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.012,
             "Barre = IC 95 % sur 20 paires (bruit de mesure).  Points clairs = "
             "moyenne de chacune des 4 sequences.  Negatif = economie.\n"
             "Les 2 QP et le nombre de voisins agissent ; le nombre d'iterations "
             "n'a aucun effet mesurable (IC contient 0).",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.09, 1, 0.92))
    p = FIGS / "figQ1b_dose_reponse.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def fig_plancher(s, t):
    """Q2 — le plancher de mesure a disparu ; la limite restante est le compteur."""
    ok = s[s.measurement_status == "ok"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.2, 4.5),
                                 gridspec_kw={"width_ratios": [1.55, 1]})

    # --- gauche : puissance apparente vs duree, ancien lot contre nouveau
    if ANCIEN.exists():
        old = pd.read_csv(ANCIEN)
        old = old.assign(ms=pd.to_numeric(old.stage_wall_ms, errors="coerce"),
                         j=pd.to_numeric(old.stage_energy_j, errors="coerce"))
        old = old[(old.ms > 0) & (old.j > 0)]
        a1.scatter(old.ms, old.j / (old.ms / 1000.0), s=11, color="#e15759",
                   alpha=0.45, linewidths=0,
                   label=f"lot du 08/11 : lecture sudo ({len(old)} mesures)")
    a1.scatter(ok.stage_wall_ms, ok.stage_energy_j / ok.sample_interval_s,
               s=8, color="#2f7ed8", alpha=0.30, linewidths=0,
               label=f"lot du 15/11 : lecture directe ({len(ok)} mesures)")
    a1.axhline(120, color=t["ink_soft"], linestyle=":", linewidth=1.2)
    a1.text(1.3e4, 128, "120 W : plafond de plausibilite", fontsize=7.6,
            color=t["ink_soft"], ha="right")
    a1.axvline(10, color=t["ink_soft"], linestyle="--", linewidth=1.0)
    a1.text(10.8, 2300, "seuil 10 ms", fontsize=7.8, color=t["ink_soft"])
    a1.axhspan(35, 54, color="#59a14f", alpha=0.10)
    a1.text(1.3e4, 40, "TDP du 5600H : 45 W (35-54 W)", fontsize=7.4,
            color="#3b7a33", ha="right")
    a1.set_xscale("log"); a1.set_yscale("log")
    a1.set_xlim(0.5, 3.5e4); a1.set_ylim(2, 3000)
    a1.set_title("Le plancher de mesure a disparu", loc="left", pad=10)
    a1.legend(loc="upper right", fontsize=8, frameon=False,
              labelcolor=t["ink_soft"])
    style_axes(a1, t, xlabel="duree de l'etape (ms, echelle log)",
               ylabel="puissance apparente = joules / duree (W)")
    a1.grid(True, color=t["grid"], linewidth=0.6, which="both", alpha=0.6)

    # --- droite : la periode du compteur, mesuree sur ses lectures nulles
    tau, lo, hi, T, z = periode_compteur(s)
    # Classes assez larges pour que chaque point repose sur >= 30 lectures
    # (la derniere regroupe les fenetres > 0,9 ms, tres peu nombreuses).
    # Chaque point porte son intervalle de Wilson a 95 % : on juge
    # l'accord du modele contre l'incertitude REELLE, pas a l'oeil.
    bornes = [0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.3]
    centres, fracs, bas, haut = [], [], [], []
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
        centres.append(T[m].mean()); fracs.append(100 * p_)
        bas.append(100 * (p_ - (ctr - dem))); haut.append(100 * ((ctr + dem) - p_))
    xs = np.linspace(0.3, 1.3, 100)
    a2.plot(xs, 100 * np.clip(1 - xs / tau, 0, 1), color="#2f7ed8", linewidth=2.2,
            label=f"modele : 1 - T/tau,  tau = {fr(tau, 2)} ms", zorder=2)
    a2.errorbar(centres, fracs, yerr=[bas, haut], fmt="o", color="#e15759",
                markersize=7, capsize=3, linewidth=1.4, zorder=3,
                label="observe (occupancy_video_gen), IC 95 %")
    a2.set_title("Ce qui reste : la periode du compteur", loc="left", pad=10)
    a2.legend(loc="upper right", fontsize=8, frameon=False,
              labelcolor=t["ink_soft"])
    a2.set_ylim(-3, 100); a2.set_xlim(0.3, 1.3)
    style_axes(a2, t, xlabel="duree de la fenetre (ms)",
               ylabel="lectures a ZERO (%)")
    a2.yaxis.grid(True, color=t["grid"], linewidth=0.7)
    a2.set_axisbelow(True)

    fig.text(0.01, 0.012,
             "Gauche : en lecture sudo chaque lecture prend ~37 ms, les marqueurs s'empilent et les fenetres se decalent "
             "(surestimation aux etapes courtes, sous-estimation vers 300 ms) ;\n"
             "en lecture directe la puissance reste a ~10-11 W de 10 ms a 25 s.\n"
             f"Droite : une fenetre plus courte que la periode du compteur ne voit parfois aucune mise a jour "
             f"(IC 95 % de tau : {fr(lo, 2)}-{fr(hi, 2)} ms). Sous ~1 ms, aucune mesure n'est possible.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    p = FIGS / "figQ2_plancher.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p, (tau, lo, hi)


def verdict(e, q):
    """Verdict d'un reglage, par regle explicite (pas a l'oeil).

    - sans effet : l'energie ne bouge pas (non significatif apres Holm)
    - surcout    : l'energie MONTE
    - economie quasi gratuite : energie en baisse ET |dPSNR| <= 0,1 dB sur
      CHAQUE sequence, geometrie comme couleur
    - economie payante : energie en baisse mais la qualite baisse
    """
    pg = float(q.d_psnr_geo.abs().max())
    pc = float(q.d_psnr_col.abs().max())
    if not bool(e.signif_holm):
        return "sans effet", "#7f7f7f"
    if e.variation_pct > 0:
        return "surcout", "#c0392b"
    if pg <= 0.1 and pc <= 0.1:
        return "economie\nquasi gratuite", "#2e7d32"
    return "economie payante\n(qualite en baisse)", "#b9770e"


def fig_compromis(enc, qual, t):
    """Q3 — pour chaque reglage : energie, qualite, debit, et le verdict.

    Une ligne par reglage, un panneau par grandeur, chacun a SA echelle :
    les ecarts de PSNR vont de 0,005 dB (k=8) a 4,6 dB (QP attribut), un
    axe unique rendait le premier invisible. Aucune etiquette ne peut se
    chevaucher puisque chaque valeur a sa propre case.
    """
    n = len(enc)
    colonnes = [
        ("Energie encodeur (%)", "variation_pct", (-14, 14), 1),
        ("PSNR geometrie (dB)", "d_psnr_geo", (-5.0, 3.9), 3),
        ("PSNR couleur (dB)", "d_psnr_col", (-6.9, 6.7), 3),
        ("Debit (%)", "d_bpp_pct", (-85, 262), 1),
    ]
    fig = plt.figure(figsize=(13.2, 5.4))
    gs = fig.add_gridspec(1, 5, width_ratios=[1, 1, 1, 1, 0.78], wspace=0.10)
    axes = [fig.add_subplot(gs[0, k]) for k in range(5)]
    ys = np.arange(n)[::-1]

    for k, (titre, col, xlim, nd) in enumerate(colonnes):
        ax = axes[k]
        for i, (_, e) in enumerate(enc.iterrows()):
            q = qual[(qual.parametre == e.parametre) & (qual.valeur == e.valeur)]
            c = COULEUR_PARAM[e.parametre]
            y = ys[i]
            if col == "variation_pct":
                val = float(e.variation_pct)
                ax.barh(y, val, height=0.62, color=c, alpha=0.9)
                ax.errorbar(val, y, xerr=e.ic95_bruit, fmt="none",
                            ecolor=t["ink"], capsize=3, linewidth=1.3)
                bout = val + (e.ic95_bruit if val >= 0 else -e.ic95_bruit)
            else:
                val = float(q[col].mean())
                lo, hi = float(q[col].min()), float(q[col].max())
                ax.barh(y, val, height=0.62, color=c, alpha=0.9)
                ax.plot([lo, hi], [y, y], color=t["ink"], linewidth=1.3)
                for xx in (lo, hi):
                    ax.plot([xx, xx], [y - 0.14, y + 0.14], color=t["ink"],
                            linewidth=1.3)
                bout = hi if val >= 0 else lo
            txt = fr(val, nd if abs(val) >= 0.1 or col == "variation_pct"
                     or col == "d_bpp_pct" else 3, True)
            marge = 0.02 * (xlim[1] - xlim[0])
            ax.text(bout + (marge if val >= 0 else -marge), y, txt,
                    va="center", ha="left" if val >= 0 else "right",
                    fontsize=8.4, color=t["ink"])
        ax.axvline(0, color=t["ink_soft"], linewidth=1.0)
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.6, n - 0.4)
        ax.set_title(titre, loc="left", pad=8, fontsize=9.6)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t)
        ax.tick_params(axis="x", labelsize=8)
        ax.set_yticks(ys)
        if k == 0:
            ax.set_yticklabels(enc.etiquette.tolist(), fontsize=9,
                               color=t["ink_soft"])
        else:
            ax.set_yticklabels([])
        for sep in (n - 2 - 0.5, n - 4 - 0.5, n - 6 - 0.5):
            ax.axhline(sep, color=t["ink_soft"], linewidth=0.8, alpha=0.6)

    # colonne verdict
    av = axes[4]
    av.set_xlim(0, 1); av.set_ylim(-0.6, n - 0.4)
    av.set_title("Verdict", loc="left", pad=8, fontsize=9.6)
    for i, (_, e) in enumerate(enc.iterrows()):
        q = qual[(qual.parametre == e.parametre) & (qual.valeur == e.valeur)]
        v, c = verdict(e, q)
        av.text(0.04, ys[i], v, va="center", ha="left", fontsize=8.8,
                weight="bold", color=c, linespacing=1.15)
    av.set_xticks([]); av.set_yticks([])
    for sp_ in av.spines.values():
        sp_.set_visible(False)

    fig.suptitle("Minimiser l'energie : combien gagne-t-on, et a quel prix ?",
                 x=0.01, ha="left", fontsize=11.8, color=t["ink"])
    fig.text(0.01, 0.012,
             "Energie : barre = moyenne, trait = IC 95 % (20 paires). Qualite et debit : barre = moyenne des 4 sequences, "
             "trait = min-max (l'encodeur est deterministe : pas de bruit de mesure).\n"
             "« quasi gratuite » = energie en baisse significative (Holm) ET |dPSNR| <= 0,1 dB sur chaque sequence, "
             "geometrie comme couleur. Le debit k=8 monte de ~1 % : c'est le prix reel.",
             fontsize=7.6, color=t["muted"])
    fig.subplots_adjust(left=0.115, right=0.985, top=0.86, bottom=0.14)
    p = FIGS / "figQ3_compromis.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p



def fig_mecanisme(s, t):
    """Pourquoi : la decomposition de patch_generation."""
    ok = s[(s.measurement_status == "ok") & (s.stage_name == "patch_generation")].copy()
    ok["t"] = ok.stage_wall_ms / 1000.0
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), sharey=True)
    modeles = {}
    for ax, (p, niveaux, titre, unite, fac) in zip(axes, [
            ("nnNormalEstimation", [8, 16, 32], "voisins pour les normales (k)", "voisin", 1),
            ("iterationCountRefineSegmentation", [5, 10, 20], "iterations de raffinement", "iteration", 1)]):
        c = COULEUR_PARAM[p]
        for seq, gs in ok[ok.parameter == p].groupby("sequence"):
            m = [gs[gs.parameter_value == v].t.mean() for v in niveaux]
            ax.plot(niveaux, m, "-", color="#b9b9b9", linewidth=1.2, zorder=1)
            # loot et redandblack se superposent presque : on les ecarte
            # d'une fraction de seconde pour que les deux noms se lisent.
            decal = {"loot": 0.55, "redandblack": -0.55}.get(seq, 0.0)
            ax.text(niveaux[-1] + 0.4 * (niveaux[-1] - niveaux[0]) / 20,
                    m[-1] + decal, seq, fontsize=7, color="#8a8a8a",
                    va="center")
        moy = [ok[(ok.parameter == p) & (ok.parameter_value == v)].t.mean() for v in niveaux]
        ax.plot(niveaux, moy, "o-", color=c, linewidth=2.6, markersize=8, zorder=3)
        b, a = np.polyfit(niveaux, moy, 1)
        part = b * BASE[p] / np.mean([moy[k] for k, v in enumerate(niveaux) if v == BASE[p]])
        modeles[p] = (a, b, part)
        xs = np.linspace(niveaux[0], niveaux[-1], 50)
        ax.plot(xs, a + b * xs, "--", color=c, linewidth=1.2, alpha=0.7, zorder=2)
        # Dans le coin libre en haut a gauche, jamais sur les courbes.
        ax.text(0.04, 0.96,
                f"{fr(a, 1)} s fixes + {fr(1000 * b, 0)} ms par {unite}\n"
                f"partie proportionnelle : {fr(100 * part, 0)} % de patch_generation",
                transform=ax.transAxes, va="top", ha="left", fontsize=8.6,
                color=t["ink"], linespacing=1.4)
        ax.set_xticks(niveaux)
        ax.set_title(titre, loc="left", pad=10, fontsize=10)
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="valeur du parametre",
                   ylabel="duree de patch_generation (s)" if ax is axes[0] else None)
    axes[0].set_ylim(5, 28)
    fig.suptitle("Pourquoi nnNormalEstimation agit et pas les iterations", x=0.01,
                 ha="left", fontsize=11.5, color=t["ink"])
    fig.text(0.01, 0.012,
             "Gris = chaque sequence (moyenne de 5 repetitions) ; couleur = moyenne des 4. Le cout est lineaire en k "
             "(recherche des k plus proches voisins),\n"
             "alors que la boucle de raffinement coute ~65 ms par iteration : la retirer entierement "
             "ne depasse pas 5 % de patch_generation.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.09, 1, 0.92))
    p = FIGS / "figQ3b_mecanisme.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p, modeles


# =====================================================================
def main():
    FIGS.mkdir(parents=True, exist_ok=True)
    RESULTATS.mkdir(parents=True, exist_ok=True)
    t = theme(False)
    r, s = charger()
    enc = effets_encodeur(r)
    par_etape = effets_par_etape(r, s)
    qual = qualite_par_sequence(r)

    enc.to_csv(RESULTATS / "suivi_16_11_effets.csv", index=False)
    par_etape.to_csv(RESULTATS / "suivi_16_11_etapes.csv", index=False)
    qual.to_csv(RESULTATS / "suivi_16_11_qualite.csv", index=False)

    ecrits = [fig_carte_controle(par_etape, enc, t),
              fig_dose_reponse(r, enc, t)]
    p2, tau = fig_plancher(s, t)
    ecrits.append(p2)
    ecrits.append(fig_compromis(enc, qual, t))
    p4, modeles = fig_mecanisme(s, t)
    ecrits.append(p4)

    ref = r[r.is_reference == 1]
    # Meme effet sur le RUN COMPLET : dilue par la part hors sondes (19 %).
    run = variations_par_run(r, "rapl_package_energy_j")
    k8 = run[(run.parameter == "nnNormalEstimation") & (run.parameter_value == 8)]
    k8_moy, k8_ha, _, _, _ = stats_effet(k8)
    divers = pd.DataFrame([
        dict(cle="k8_run_complet_pct", valeur=k8_moy),
        dict(cle="k8_run_complet_ic95", valeur=k8_ha),
        dict(cle="n_executions", valeur=len(r)),
        dict(cle="energie_run_ref_j", valeur=ref.rapl_package_energy_j.mean()),
        dict(cle="energie_encodeur_ref_j", valeur=ref.enc_j.mean()),
        dict(cle="part_encodeur_pct", valeur=100 * ref.enc_j.mean() / ref.rapl_package_energy_j.mean()),
        dict(cle="tau_compteur_ms", valeur=tau[0]),
        dict(cle="tau_ic_bas_ms", valeur=tau[1]),
        dict(cle="tau_ic_haut_ms", valeur=tau[2]),
        dict(cle="nn_cout_par_voisin_ms", valeur=1000 * modeles["nnNormalEstimation"][1]),
        dict(cle="nn_part_patchgen_pct", valeur=100 * modeles["nnNormalEstimation"][2]),
        dict(cle="iter_cout_par_iteration_ms", valeur=1000 * modeles["iterationCountRefineSegmentation"][1]),
        dict(cle="iter_part_patchgen_pct", valeur=100 * modeles["iterationCountRefineSegmentation"][2]),
    ])
    divers.to_csv(RESULTATS / "suivi_16_11_divers.csv", index=False)

    for p in ecrits:
        print(f"  ecrit -> {p}")
    print(f"  ecrit -> {RESULTATS / 'suivi_16_11_effets.csv'} (+ etapes, qualite, divers)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
