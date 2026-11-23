#!/usr/bin/env python3
"""Figures et tableaux du suivi du 23/11 : lot natif a sous-etapes (Mohamed, 21/11).

    python analysis/fig_suivi_23_11.py

POURQUOI CE MODULE
------------------
Le suivi du 23/11 repond aux TROIS questions posees par l'enseignant apres
le suivi du 16/11 :

  Q1  domaine de definition (min, max) de chaque parametre ;
  Q2  decouper `patch_generation`, l'encodage geometrie et l'encodage
      attribut en sous-etapes ;
  Q3  pourquoi la qualite ne change pas quand on change k ;
  Q4  « comment minimiser l'energie ? » : la reponse du 16/11 (k de 16 a 8)
      est-elle CONFIRMEE par le lot du 21/11 ? (meme definition de l'energie
      de l'encodeur, memes reglages, 2 sequences communes sur 4).

Les donnees viennent d'un lot de Mohamed du 21/11 :
`data/native_substage_two_sequences_v1/` (216 encodages, 2 sequences,
4 parametres x 9 valeurs x 3 blocs), produit par un binaire TMC2
instrumente qui publie les sous-etapes.

REGLES DE LECTURE QUI NE DOIVENT PAS ETRE OUBLIEES
--------------------------------------------------
1. L'energie des 5 enfants HM (`prediction_mode_decisions`, etc.) est
   ESTIMEE : part de temps echantillonnee (5 ms) x energie du parent. Elle
   n'est pas mesuree. Toute figure qui l'affiche doit le dire.
2. L'energie des enfants de `patch_generation` est mesuree en RAPL direct,
   mais 3 des 5 enfants sont marques `short_intervals_unreliable` : leur
   energie ACCEPTEE est vide, seule l'energie BRUTE existe. On utilise la
   brute, en le signalant (hachures).
3. Les joules de ce lot sont ~+22 % par rapport au lot du 15/11 (binaire,
   instrumentation et mode de lecture du compteur differents) : on ne melange
   pas les joules absolus des deux lots. Les variations relatives, elles,
   se repliquent.
4. Toutes les figures font 9,0 po a 105 dpi = 945 px, et AUCUN texte ne doit
   descendre sous 9 pt : `_fin` mesure les polices REELLES de chaque figure
   (`AUDIT`), le test lit ce registre.
5. Aucun chiffre du document n'est tape a la main : tout sort des CSV ecrits
   ici dans results/suivi_23_11_*.csv.
"""

import json
import os
import re
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.text import Text  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sps  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "analysis"))
from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402
import fig_courbes_parametres as FCP  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOT = os.path.join(RACINE, "data", "native_substage_two_sequences_v1")
ANCIEN = os.path.join(RACINE, "data", "repeated_energy_ci_v1")
FIGS = os.path.join(RACINE, "figures", "vingt_trois")
RES = os.path.join(RACINE, "results")
LARGEUR, DPI, POLICE = FCP.LARGEUR, FCP.DPI, FCP.POLICE
TAILLE_MIN_PT = 9.0

# Registre des textes de figure sous TAILLE_MIN_PT, rempli par _fin().
# Un test exige qu'il soit vide : la regle est verifiee sur le rendu reel,
# pas sur des constantes.
AUDIT = {}

SEQS = ["longdress", "soldier"]
COUL_SEQ = ["#2a78d6", "#eb6834"]
BASE = {"nnNormalEstimation": 16, "iterationCountRefineSegmentation": 10,
        "geometryQP": 24, "attributeQP": 32}
SWEEPS = {"iterationCountRefineSegmentation": [1, 2, 4, 5, 10, 20, 25, 35, 50],
          "nnNormalEstimation": [5, 6, 7, 8, 16, 32, 40, 48, 64],
          "geometryQP": [10, 12, 14, 16, 24, 32, 34, 36, 38],
          "attributeQP": [16, 18, 20, 22, 32, 42, 44, 46, 48]}

# Noms francais : les MEMES dans les figures et dans les tableaux du suivi.
NOM_PARAM = {
    "nnNormalEstimation": "voisins k (normales)",
    "iterationCountRefineSegmentation": "itérations de raffinement",
    "geometryQP": "QP géométrie",
    "attributeQP": "QP attribut",
}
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
NOM_ENFANT = {
    "spatial_preparation": "préparation spatiale",
    "normal_estimation": "calcul des normales",
    "segmentation_refinement": "raffinement de la segmentation",
    "connected_components": "composantes connexes",
    "patch_construction_finalization": "construction des patches",
    "prediction_mode_decisions": "décisions de mode (prédiction)",
    "transform_quantization_reconstruction": "transformée, quantification",
    "preparation_finalization": "préparation, finalisation",
    "reconstruction_filtering": "filtrage de reconstruction",
    "final_entropy_coding": "codage entropique final",
}
# L'etape que CHAQUE parametre est censee piloter (le lien parametre -> sous-etape).
CIBLE = {
    "nnNormalEstimation": "patch_generation.normal_estimation",
    "iterationCountRefineSegmentation": "patch_generation.segmentation_refinement",
    "geometryQP": "geometry_video_encoding_d0",
    "attributeQP": "attribute_video_encoding_t0",
}
PARENT_QP = {"geometryQP": "geometry_video_encoding_d0",
             "attributeQP": "attribute_video_encoding_t0"}


def fr(x, n=1):
    """Nombre en francais : virgule decimale, vrai signe moins."""
    if x is None or (isinstance(x, (float, np.floating)) and not np.isfinite(x)):
        return "n. d."
    s = f"{x:,.{n}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


# --------------------------------------------------------------------------
# LECTURE DES DONNEES
# --------------------------------------------------------------------------

def charger():
    r = pd.read_csv(os.path.join(LOT, "results.csv"))
    s = pd.read_csv(os.path.join(LOT, "stage_energy.csv"))
    for c in ["psnr_p2point", "psnr_y", "psnr_u", "psnr_v", "total_bpp",
              "rapl_package_energy_j", "geometry_bpp", "occupancy_bpp"]:
        r[c] = pd.to_numeric(r[c], errors="coerce")
    return r, s


_LIGNE_HM = re.compile(r"^HMEncoder .*$", re.M)


def analyser_logs(r):
    """Lit les 216 logs : octets de metadonnees des patches et profondeur interne de HM.

    Retourne (liste des TotalMetadata dans l'ordre de r, dict flux -> {profondeurs},
    dict flux -> {nombre d'appels HM par log}).
    """
    meta = []
    bits = {"occupancy": set(), "geometry": set(), "attribute": set()}
    appels = {"occupancy": set(), "geometry": set(), "attribute": set()}
    for rid in r.run_id:
        with open(os.path.join(LOT, "logs", f"{rid}.log"), encoding="utf-8",
                  errors="replace") as f:
            txt = f.read()
        m = re.search(r"TotalMetadata:\s+(\d+) B", txt)
        meta.append(int(m.group(1)) if m else np.nan)
        n = {"occupancy": 0, "geometry": 0, "attribute": 0}
        for ligne in _LIGNE_HM.findall(txt):
            # On ancre sur la fin du nom (`..._GOF0_geometry.bin`) : le debut contient
            # l'identifiant du run, qui peut citer « attributeQP » ou « geometryQP ».
            flux = re.search(r"--BitstreamFile=\S*_GOF\d+_(occupancy|geometry|attribute)\.bin", ligne)
            prof = re.search(r"--InternalBitDepth=(\d+)", ligne)
            if flux and prof:
                bits[flux.group(1)].add(int(prof.group(1)))
                n[flux.group(1)] += 1
        for k_ in n:
            appels[k_].add(n[k_])
    return meta, bits, appels


def moy_ic(v):
    """Moyenne et demi-largeur de l'IC 95 % (Student t)."""
    v = np.asarray([x for x in np.asarray(v, float) if np.isfinite(x)])
    if len(v) == 0:
        return np.nan, np.nan
    if len(v) < 2:
        return float(v.mean()), 0.0
    return float(v.mean()), float(sps.sem(v) * sps.t.ppf(0.975, len(v) - 1))


def pct_apparie(df, col, p, v, q, stage=None):
    """Variations % de la valeur v contre la reference DU MEME BLOC (un par bloc)."""
    d = df[(df.parameter == p) & (df.sequence == q)]
    if stage is not None:
        d = d[d.stage_name == stage]
    ref = d[d.is_reference == 1].set_index("block_id")[col]
    cand = d[(d.parameter_value == v) & (d.is_reference == 0)]
    return np.array([100 * (x[col] / ref[x.block_id] - 1)
                     for _, x in cand.iterrows() if np.isfinite(x[col])])


def effet(df, col, p, v, q, stage=None):
    """(moyenne %, demi-IC 95 %, n)."""
    pct = pct_apparie(df, col, p, v, q, stage)
    m, h = moy_ic(pct)
    return m, h, len(pct)


def p_zero(pct):
    """p-value du test t a un echantillon : la variation moyenne est-elle nulle ?"""
    pct = np.asarray(pct, float)
    if len(pct) < 2:
        return np.nan
    if np.allclose(pct, pct[0]):
        return 1.0 if abs(pct[0]) < 1e-12 else 0.0
    return float(sps.ttest_1samp(pct, 0.0).pvalue)


def holm(p):
    """Correction de Holm-Bonferroni (valeurs ajustees)."""
    p = np.asarray(p, float)
    ordre = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    cumul = 0.0
    for rang, i in enumerate(ordre):
        cumul = max(cumul, (m - rang) * p[i])
        adj[i] = min(1.0, cumul)
    return adj


def _csv(df, nom):
    df.to_csv(os.path.join(RES, f"suivi_23_11_{nom}.csv"), index=False)
    return df


# --------------------------------------------------------------------------
# TABLEAUX (CSV) : tout chiffre du document vient d'ici.
# --------------------------------------------------------------------------

def table_racines(s):
    """Part de chaque etape racine dans le run complet (reference, par sequence)."""
    racines = [x for x in s[s.parent_stage.isna()].stage_name.unique()
               if x != "whole_process_including_metrics"]
    rows = []
    for q in SEQS:
        tot = s[(s.sequence == q) & (s.stage_name == "whole_process_including_metrics")
                & (s.is_reference == 1)]
        tj, td = tot.raw_stage_energy_j.mean(), tot.stage_wall_ms.mean()
        for st in racines:
            g = s[(s.sequence == q) & (s.stage_name == st) & (s.is_reference == 1)]
            m, h = moy_ic(g.raw_stage_energy_j.values)
            md, _ = moy_ic(g.stage_wall_ms.values)
            rows.append(dict(sequence=q, etape=st, nom=NOM_ETAPE[st], n=len(g),
                             energie_j=m, ic95_j=h, duree_ms=md,
                             part_energie_pct=100 * m / tj,
                             part_duree_pct=100 * md / td,
                             statut=g.measurement_status.iloc[0]))
        rows.append(dict(sequence=q, etape="whole_process_including_metrics",
                         nom="run complet (avec métriques)", n=len(tot),
                         energie_j=tj, ic95_j=moy_ic(tot.raw_stage_energy_j.values)[1],
                         duree_ms=td, part_energie_pct=100.0, part_duree_pct=100.0,
                         statut="ok"))
    return _csv(pd.DataFrame(rows), "racines")


def table_sous_etapes(s):
    """Decoupage des 3 parents en sous-etapes (reference, par sequence)."""
    rows = []
    for q in SEQS:
        for parent in ["patch_generation", "geometry_video_encoding_d0",
                       "attribute_video_encoding_t0"]:
            pg = s[(s.sequence == q) & (s.stage_name == parent) & (s.is_reference == 1)]
            pj, pd_ = pg.raw_stage_energy_j.mean(), pg.stage_wall_ms.mean()
            for st in sorted(s[s.parent_stage == parent].stage_name.unique()):
                g = s[(s.sequence == q) & (s.stage_name == st) & (s.is_reference == 1)]
                code = st.split(".", 1)[1]
                m, h = moy_ic(g.raw_stage_energy_j.values)
                md, _ = moy_ic(g.stage_wall_ms.values)
                rows.append(dict(
                    sequence=q, parent=parent, parent_nom=NOM_ETAPE[parent],
                    enfant=code, nom=NOM_ENFANT[code], n=len(g),
                    energie_j=m, ic95_j=h, part_energie_pct=100 * m / pj,
                    duree_ms=md, part_duree_pct=100 * md / pd_,
                    energie_estimee=bool(g.energy_is_estimate.iloc[0]),
                    statut=g.measurement_status.iloc[0],
                    energie_acceptee_vide=int(g.stage_energy_j.isna().sum()),
                    occurrences=g.occurrences.mean(),
                    intervalles_courts=g.short_intervals.mean()))
            rows.append(dict(sequence=q, parent=parent, parent_nom=NOM_ETAPE[parent],
                             enfant="[total]", nom="total du parent (mesuré)", n=len(pg),
                             energie_j=pj, ic95_j=moy_ic(pg.raw_stage_energy_j.values)[1],
                             part_energie_pct=100.0, duree_ms=pd_, part_duree_pct=100.0,
                             energie_estimee=False, statut="ok",
                             energie_acceptee_vide=0, occurrences=1.0,
                             intervalles_courts=0.0))
    return _csv(pd.DataFrame(rows), "sous_etapes")


def table_effets(r, s):
    """Pour chaque parametre : effet sur le run complet ET sur sa sous-etape ciblee.

    `run_detecte` / `etape_detectee` : IC 95 % sans zero, NON corrige.
    `run_holm` / `etape_holm`       : p < 0,05 apres Holm sur les 64 cellules
                                      (meme famille que le suivi du 16/11).
    """
    rows = []
    for p, cible in CIBLE.items():
        for q in SEQS:
            for v in SWEEPS[p]:
                if v == BASE[p]:
                    continue
                a = pct_apparie(r, "rapl_package_energy_j", p, v, q)
                b = pct_apparie(s, "raw_stage_energy_j", p, v, q, cible)
                mt, ht = moy_ic(a)
                ms, hs = moy_ic(b)
                rows.append(dict(parametre=p, nom_param=NOM_PARAM[p], sequence=q,
                                 valeur=v, reference=BASE[p], etape_ciblee=cible,
                                 run_pct=mt, run_ic95=ht, etape_pct=ms, etape_ic95=hs,
                                 n=len(a),
                                 run_detecte=bool(abs(mt) > ht),
                                 etape_detectee=bool(abs(ms) > hs),
                                 p_run=p_zero(a), p_etape=p_zero(b)))
    t = pd.DataFrame(rows)
    t["holm_run"] = holm(t.p_run.values)
    t["holm_etape"] = holm(t.p_etape.values)
    t["run_holm"] = t.holm_run < 0.05
    t["etape_holm"] = t.holm_etape < 0.05
    return _csv(t, "effets")


def table_prediction(r, s, eff):
    """Le run complet se deduit-il de la sous-etape ? predit = part x effet sous-etape."""
    rows = []
    for _, e in eff.iterrows():
        p, q = e.parametre, e.sequence
        ref_st = s[(s.parameter == p) & (s.sequence == q) & (s.stage_name == e.etape_ciblee)
                   & (s.is_reference == 1)].raw_stage_energy_j.mean()
        ref_tot = r[(r.parameter == p) & (r.sequence == q)
                    & (r.is_reference == 1)].rapl_package_energy_j.mean()
        part = 100 * ref_st / ref_tot
        pred = part / 100 * e.etape_pct
        rows.append(dict(parametre=p, nom_param=NOM_PARAM[p], sequence=q, valeur=e.valeur,
                         part_etape_pct=part, etape_pct=e.etape_pct, predit_pct=pred,
                         run_pct=e.run_pct, run_ic95=e.run_ic95,
                         dans_ic=bool(abs(pred - e.run_pct) <= e.run_ic95)))
    return _csv(pd.DataFrame(rows), "prediction")


def table_qualite(r):
    """Q3 : etendue de la qualite et du debit sur TOUT le domaine teste."""
    rows = []
    for p in SWEEPS:
        for q in SEQS:
            g = (r[(r.parameter == p) & (r.sequence == q)]
                 .groupby("parameter_value")[["psnr_p2point", "psnr_y", "psnr_u",
                                              "psnr_v", "total_bpp",
                                              "rapl_package_energy_j"]].mean())
            ref = g.loc[BASE[p]]
            rows.append(dict(
                parametre=p, nom_param=NOM_PARAM[p], sequence=q,
                domaine=f"{int(g.index.min())}..{int(g.index.max())}",
                facteur=g.index.max() / g.index.min(),
                geo_min=g.psnr_p2point.min(), geo_max=g.psnr_p2point.max(),
                etendue_geo_db=g.psnr_p2point.max() - g.psnr_p2point.min(),
                etendue_y_db=g.psnr_y.max() - g.psnr_y.min(),
                etendue_u_db=g.psnr_u.max() - g.psnr_u.min(),
                etendue_v_db=g.psnr_v.max() - g.psnr_v.min(),
                pire_ecart_geo_db=(g.psnr_p2point - ref.psnr_p2point).abs().max(),
                pire_ecart_y_db=(g.psnr_y - ref.psnr_y).abs().max(),
                etendue_debit_pct=100 * (g.total_bpp.max() / g.total_bpp.min() - 1),
                etendue_energie_pct=100 * (g.rapl_package_energy_j.max()
                                           / g.rapl_package_energy_j.min() - 1)))
    return _csv(pd.DataFrame(rows), "qualite")


def table_debit(r):
    """Debit, metadonnees des patches et qualite selon k et les iterations (vs reference)."""
    rows = []
    for p in ["nnNormalEstimation", "iterationCountRefineSegmentation"]:
        for q in SEQS:
            g = (r[(r.parameter == p) & (r.sequence == q)]
                 .groupby("parameter_value")[["total_bpp", "meta_octets", "bitstream_bytes",
                                              "occupancy_bytes_from_log",
                                              "geometry_bytes_from_log",
                                              "attribute_bytes_from_log",
                                              "psnr_p2point", "psnr_y"]].mean())
            ref = g.loc[BASE[p]]
            for v, x in g.iterrows():
                rows.append(dict(
                    parametre=p, nom_param=NOM_PARAM[p], sequence=q, valeur=int(v),
                    est_reference=bool(v == BASE[p]),
                    debit_pct=100 * (x.total_bpp / ref.total_bpp - 1),
                    meta_pct=100 * (x.meta_octets / ref.meta_octets - 1),
                    occupation_pct=100 * (x.occupancy_bytes_from_log
                                          / ref.occupancy_bytes_from_log - 1),
                    geometrie_pct=100 * (x.geometry_bytes_from_log
                                         / ref.geometry_bytes_from_log - 1),
                    attribut_pct=100 * (x.attribute_bytes_from_log
                                        / ref.attribute_bytes_from_log - 1),
                    flux_pct=100 * (x.bitstream_bytes / ref.bitstream_bytes - 1),
                    d_psnr_geo_db=x.psnr_p2point - ref.psnr_p2point,
                    d_psnr_y_db=x.psnr_y - ref.psnr_y))
    return _csv(pd.DataFrame(rows), "debit")


def table_qp_enfants(r, s):
    """QP -> energie de chaque sous-etape des encodages video (ESTIMEE) selon le QP."""
    rows = []
    for p, parent in PARENT_QP.items():
        for q in SEQS:
            for v in SWEEPS[p]:
                base = (s.parameter == p) & (s.sequence == q) & (s.parameter_value == v)
                par = s[base & (s.stage_name == parent)].raw_stage_energy_j.values
                md = s[base & (s.stage_name == parent + ".prediction_mode_decisions")
                       ].raw_stage_energy_j.mean()
                tq = s[base & (s.stage_name == parent + ".transform_quantization_reconstruction")
                       ].raw_stage_energy_j.mean()
                pm_ = par.mean()
                rr = r[(r.parameter == p) & (r.sequence == q) & (r.parameter_value == v)]
                ref = r[(r.parameter == p) & (r.sequence == q) & (r.parameter_value == BASE[p])]
                rows.append(dict(parametre=p, nom_param=NOM_PARAM[p], sequence=q, valeur=v,
                                 est_reference=bool(v == BASE[p]),
                                 parent_j=pm_, parent_ic95=moy_ic(par)[1],
                                 md_j=md, tq_j=tq, autres_j=pm_ - md - tq,
                                 part_md_pct=100 * md / pm_, part_tq_pct=100 * tq / pm_,
                                 psnr_geo=rr.psnr_p2point.mean(), psnr_y=rr.psnr_y.mean(),
                                 debit_pct=100 * (rr.total_bpp.mean() / ref.total_bpp.mean() - 1),
                                 run_j=rr.rapl_package_energy_j.mean()))
    return _csv(pd.DataFrame(rows), "qp_enfants")


def table_spatial(r, s):
    """Le palier inexplique de `spatial_preparation` (longdress, k <= 8)."""
    sp = s[s.stage_name == "patch_generation.spatial_preparation"]
    rows = []
    for q in SEQS:
        for v in SWEEPS["nnNormalEstimation"]:
            g = sp[(sp.parameter == "nnNormalEstimation") & (sp.sequence == q)
                   & (sp.parameter_value == v)]
            m, h = moy_ic(g.raw_stage_energy_j.values)
            d = g.stage_wall_ms.mean()
            rows.append(dict(sequence=q, k=v, energie_j=m, ic95_j=h, duree_ms=d,
                             puissance_w=m / (d / 1000),
                             groupe="bas" if v <= 8 else "haut",
                             min_bloc_j=g.raw_stage_energy_j.min(),
                             max_bloc_j=g.raw_stage_energy_j.max()))
    t = _csv(pd.DataFrame(rows), "spatial")
    # Les runs k bas et k haut sont-ils entrelaces dans le temps (pas de derive) ?
    o = r.sort_values("timestamp_utc").reset_index(drop=True)
    o["rang"] = o.index
    lig = []
    for q in SEQS:
        g = o[(o.parameter == "nnNormalEstimation") & (o.sequence == q)]
        for b, gb in g.groupby("block_id"):
            bas = gb[gb.parameter_value <= 8].rang
            haut = gb[gb.parameter_value >= 16].rang
            lig.append(dict(sequence=q, block_id=int(b),
                            rang_bas_min=int(bas.min()), rang_bas_max=int(bas.max()),
                            rang_haut_min=int(haut.min()), rang_haut_max=int(haut.max()),
                            entrelace=bool(not (bas.max() < haut.min() or haut.max() < bas.min()))))
    _csv(pd.DataFrame(lig), "spatial_ordre")
    return t


def table_fiabilite(r, s):
    """Les 5 enfants de patch_generation : appels, intervalles courts, puissance impliquee."""
    rows = []
    for q in SEQS:
        for code in ["normal_estimation", "segmentation_refinement", "spatial_preparation",
                     "patch_construction_finalization", "connected_components"]:
            g = s[(s.sequence == q) & (s.stage_name == f"patch_generation.{code}")]
            e, d = g.raw_stage_energy_j.mean(), g.stage_wall_ms.mean()
            rows.append(dict(sequence=q, enfant=code, nom=NOM_ENFANT[code],
                             statut=g.measurement_status.iloc[0],
                             appels=g.occurrences.mean(), courts=g.short_intervals.mean(),
                             duree_ms=d, energie_j=e, puissance_w=e / (d / 1000)))
        h = r[r.sequence == q]
        rows.append(dict(sequence=q, enfant="run_complet", nom="run complet", statut="ok",
                         appels=1.0, courts=0.0,
                         duree_ms=1000 * h.process_wall_s_including_metrics.mean(),
                         energie_j=h.rapl_package_energy_j.mean(),
                         puissance_w=(h.rapl_package_energy_j
                                      / h.process_wall_s_including_metrics).mean()))
    return _csv(pd.DataFrame(rows), "fiabilite")


def table_lots(r):
    """Lot du 15/11 contre lot du 21/11 : duree et joules des runs de reference.

    La replication des EFFETS est dans table_q4_replication (meme definition de l'energie des
    deux cotes). L'ancienne comparaison « energie de l'encodeur du 15/11 contre run complet du
    21/11 » melangeait deux grandeurs : elle a ete supprimee.
    """
    old = pd.read_csv(os.path.join(ANCIEN, "results.csv"))
    rows = []
    for q in SEQS:
        a = old[(old.is_reference == 1) & (old.sequence == q) & (old.status == "success")]
        b = r[(r.is_reference == 1) & (r.sequence == q)]
        da, db = a.process_wall_s_including_metrics.mean(), b.process_wall_s_including_metrics.mean()
        ea, eb = a.rapl_package_energy_j.mean(), b.rapl_package_energy_j.mean()
        rows.append(dict(sequence=q, n_15=len(a), n_21=len(b), duree_15_s=da, duree_21_s=db,
                         d_duree_pct=100 * (db / da - 1), energie_15_j=ea, energie_21_j=eb,
                         d_energie_pct=100 * (eb / ea - 1),
                         mode_15=a.rapl_read_mode.iloc[0], mode_21=b.rapl_read_mode.iloc[0]))
    return _csv(pd.DataFrame(rows), "lots")


def table_garde_fous():
    """Surcout d'instrumentation (3 pilotes) et test de stabilite, lus dans les JSON de Mohamed."""
    rows = []
    for dossier in ["native_substage_pilot_20261120_initial_overhead",
                    "native_substage_pilot_20261120_timing",
                    "native_substage_pilot_energy"]:
        with open(os.path.join(RACINE, "data", dossier, "pilot_checks.json"),
                  encoding="utf-8") as f:
            j = json.load(f)
        rows.append(dict(type="surcout", source=dossier, avec_s=j["profile_on_wall_s"],
                         sans_s=j["profile_off_wall_s"], pct=j["observed_wall_change_pct"],
                         flux_identique=bool(j["baseline_bitstream_identical"])))
    with open(os.path.join(RACINE, "data", "native_substage_stability_20261120",
                           "stability_checks.json"), encoding="utf-8") as f:
        st = json.load(f)
    for c in st["checks"]:
        rows.append(dict(type="stabilite", source=c["stage_name"],
                         cv_puissance_pct=c["cv_pct_power_w"], cv_energie_pct=c["cv_pct_energy_j"],
                         seuil_pct=st["max_cv_pct"], reussi=bool(st["passed"])))
    return _csv(pd.DataFrame(rows), "garde_fous")


def table_domaine(r, bits, appels):
    """Q1 : domaine teste vs domaine du code, avec la preuve (fichier et ligne)."""
    PREUVES = {
        "nnNormalEstimation": dict(
            min_code=3, max_code=None, type_code="entier non signé (`size_t`)", defaut=16,
            borne="Avec *k* = 1, la normale est nulle (le calcul n'a lieu que si le voisinage "
                  "compte plus d'un point). Avec *k* = 2, la covariance est de rang 1. À partir "
                  "de *k* = 3, l'analyse en composantes principales est utilisable. Il n'y a pas "
                  "de maximum dans le code. Si *k* dépassait le nombre de points du nuage, la "
                  "recherche renverrait moins de voisins que demandé, ce que le code suppose "
                  "impossible (un `assert` désactivé en version optimisée) : le comportement "
                  "serait indéfini. Cela ne nous concerne pas, car nos nuages ont plus de "
                  "800 000 points.",
            preuve="`PCCNormalsGenerator.cpp`, lignes 83 et 101 : le calcul n'a lieu que si "
                   "`count > 1`, et la covariance est divisée par `count - 1`. "
                   "`PCCKdTree.cpp`, lignes 61 à 65 : `knnSearch` puis `assert(retSize == results.size())`."),
        "iterationCountRefineSegmentation": dict(
            min_code=0, max_code=None, type_code="entier non signé (`size_t`)", defaut=10,
            borne="0 donne le même résultat que 1 : le raffinement par grille est une boucle "
                  "`do … while`, donc elle s'exécute au moins une fois. Il n'y a pas de maximum : "
                  "seul le temps de calcul limite.",
            preuve="`PCCPatchSegmenter.cpp`, lignes 1510 à 1560 : la boucle s'écrit "
                   "`do { … } while (++iter < iterationCount)`."),
        "geometryQP": dict(
            min_code=-12, max_code=51, type_code="entier signé (`int`)", defaut=28,
            borne="TMC2 ne contrôle pas le QP : il le transmet tel quel (c'est un `int`) à "
                  "l'encodeur vidéo HM, et c'est HM qui le vérifie. HM exige que le QP soit "
                  "compris entre −6 × (profondeur interne − 8) et 51. Les encodages de géométrie "
                  "et d'attribut utilisent une profondeur interne de 10 bits (lue dans les "
                  "journaux des 216 encodages) : le minimum est donc **−12** (il serait 0 en 8 "
                  "bits) et le maximum 51. Au-delà, HM s'arrête avec « QP exceeds supported "
                  "range ». Le décalage `deltaQPD1 = +2` ne concerne qu'une deuxième couche, "
                  "non encodée ici (`multipleStreams = 0`).",
            preuve="`PCCHMVideoEncoderCfg.cpp`, ligne 2437 : `QP < -6 * (profondeur - 8) || QP > 51`. "
                   "`PCCEncoder.cpp`, ligne 255 : la valeur transmise est `geometryQP_ + deltaQPD0_` "
                   "(`int`, avec `deltaQPD0_ = 0`)."),
        "attributeQP": dict(
            min_code=-12, max_code=51, type_code="entier signé (`int`)", defaut=43,
            borne="Même règle que le QP géométrie : entre −12 (profondeur interne de 10 bits) et "
                  "51, vérifié par HM. `deltaQPT1 = +2` ne concerne que la deuxième couche, "
                  "non encodée ici.",
            preuve="`PCCHMVideoEncoderCfg.cpp`, ligne 2437 (même contrôle). `PCCEncoder.cpp`, "
                   "ligne 526 : la valeur transmise est `attributeQP_ + deltaQPT0_` "
                   "(`int`, avec `deltaQPT0_ = 0`)."),
    }
    rows = []
    for p, d in PREUVES.items():
        vals = sorted(r[r.parameter == p].parameter_value.unique().tolist())
        rows.append(dict(
            parametre=p, nom_param=NOM_PARAM[p], type_code=d["type_code"],
            defaut_tmc2=d["defaut"], reference_lot=BASE[p],
            min_teste=int(min(vals)), max_teste=int(max(vals)),
            n_valeurs_testees=len(vals),
            valeurs_testees=" ".join(str(int(v)) for v in vals),
            min_code=d["min_code"], max_code=d["max_code"],
            borne=d["borne"], preuve=d["preuve"],
            bits_internes_geometrie=" ".join(str(b) for b in sorted(bits["geometry"])),
            bits_internes_attribut=" ".join(str(b) for b in sorted(bits["attribute"])),
            bits_internes_occupation=" ".join(str(b) for b in sorted(bits["occupancy"])),
            appels_hm_par_log=" ".join(str(n) for n in sorted(
                {x for v in appels.values() for x in v})),
            teste_jusqu_a_la_borne=bool(
                (d["max_code"] is not None and max(vals) >= d["max_code"])
                or (d["min_code"] is not None and p.endswith("QP") and min(vals) <= d["min_code"]))))
    return _csv(pd.DataFrame(rows), "domaine")


def table_pentes(s):
    """Q2 : cout unitaire d'un voisin et d'une iteration (regression lineaire)."""
    rows = []
    for p, st in [("nnNormalEstimation", "patch_generation.normal_estimation"),
                  ("iterationCountRefineSegmentation",
                   "patch_generation.segmentation_refinement")]:
        for q in SEQS:
            g = s[(s.parameter == p) & (s.sequence == q) & (s.stage_name == st)]
            m = g.groupby("parameter_value")[["stage_wall_ms", "raw_stage_energy_j"]].mean()
            x = m.index.values.astype(float)
            at, bt = np.polyfit(x, m.stage_wall_ms.values, 1)
            ae, be = np.polyfit(x, m.raw_stage_energy_j.values, 1)
            rows.append(dict(
                parametre=p, nom_param=NOM_PARAM[p], sequence=q, etape=st,
                nom_etape=NOM_ENFANT[st.split(".", 1)[1]],
                ms_par_unite=at, ordonnee_s=bt / 1000,
                j_par_unite=ae, ordonnee_j=be,
                r2_duree=np.corrcoef(x, m.stage_wall_ms.values)[0, 1] ** 2,
                r2_energie=np.corrcoef(x, m.raw_stage_energy_j.values)[0, 1] ** 2,
                j_min=m.raw_stage_energy_j.min(), j_max=m.raw_stage_energy_j.max()))
    return _csv(pd.DataFrame(rows), "pentes")


# --------------------------------------------------------------------------
# FIGURES
# --------------------------------------------------------------------------

def _ax(ax, t):
    """Style commun ; les graduations ne descendent jamais sous la taille minimale."""
    style_axes(ax, t)
    ax.tick_params(labelsize=POLICE["pied"])


def _fin(fig, nom, pied=None):
    t = theme(False)
    if pied:
        # Une legende de pied trop longue sortait de la figure : on la replie.
        pied = "\n".join(textwrap.wrap(pied, width=140))
        fig.text(0.012, 0.010, pied, fontsize=POLICE["pied"], color=t["ink_soft"], va="bottom",
                 linespacing=1.35)
    fig.canvas.draw()      # instancie les graduations avant de mesurer les polices
    AUDIT[nom] = sorted({(x.get_text()[:40], round(x.get_fontsize(), 1))
                         for x in fig.findobj(Text)
                         if x.get_visible() and x.get_text().strip()
                         and x.get_fontsize() < TAILLE_MIN_PT})
    os.makedirs(FIGS, exist_ok=True)
    chemin = os.path.join(FIGS, nom)
    fig.savefig(chemin, dpi=DPI, facecolor=t["surface"])
    plt.close(fig)
    return chemin


def _neg(x):
    return f"{int(x)}".replace("-", "−")


def fig_q1_domaine(dom):
    """Q1 : ce qu'on a teste, compare au domaine autorise par le code."""
    t = theme(False)
    fig, axes = plt.subplots(4, 1, figsize=(LARGEUR, 6.9), dpi=DPI, sharex=False)
    fig.subplots_adjust(left=0.235, right=0.975, top=0.838, bottom=0.10, hspace=1.05)
    for ax, (_, d) in zip(axes, dom.iterrows()):
        _ax(ax, t)
        lo_c = d.min_code
        borne = pd.notna(d.max_code)
        # Sans borne haute, la barre grise sort du cadre : elle ne doit pas
        # suggerer une limite a l'endroit ou le dessin s'arrete.
        hi_c = d.max_code if borne else d.max_teste * 1.55
        ax.barh([0], [hi_c - lo_c], left=lo_c, height=0.52,
                color="#e7e6df", edgecolor=t["axis"] if borne else "none",
                linewidth=0.9, zorder=2)
        if not borne:
            ax.annotate("", xy=(hi_c * 1.012, 0), xytext=(hi_c * 0.90, 0),
                        arrowprops=dict(arrowstyle="-|>", color=t["axis"], lw=1.1), zorder=3)
        ax.barh([0], [d.max_teste - d.min_teste], left=d.min_teste, height=0.26,
                color="#2a78d6", edgecolor="none", zorder=3)
        vals = [int(v) for v in d.valeurs_testees.split()]
        ax.plot(vals, [0] * len(vals), "o", ms=5.6, mfc="#2a78d6",
                mec=t["surface"], mew=1.0, zorder=4)
        ax.plot([d.reference_lot], [0], "D", ms=7.4, mfc="#eda100",
                mec="#6b4a00", mew=1.0, zorder=5)
        ax.annotate(f"testé : {int(d.min_teste)} à {int(d.max_teste)}",
                    (d.min_teste, 0), xytext=(0, 12), textcoords="offset points",
                    fontsize=POLICE["pied"], color="#1f4f8f", ha="left", va="bottom")
        borne_txt = (f"borne haute du code : {int(d.max_code)}" if borne
                     else "pas de borne haute dans le code")
        ax.annotate(borne_txt, (hi_c, 0), xytext=(-2, 12), textcoords="offset points",
                    fontsize=POLICE["pied"], color=t["ink_soft"], ha="right", va="bottom")
        ax.annotate(f"minimum : {_neg(lo_c)}", (lo_c, 0), xytext=(0, -12),
                    textcoords="offset points",
                    fontsize=POLICE["pied"], color=t["ink_soft"], ha="left", va="top")
        ax.set_yticks([])
        ax.set_ylim(-0.75, 0.75)
        marge = max(1.0, 0.03 * (hi_c - lo_c))
        ax.set_xlim(min(lo_c, d.min_teste) - marge, hi_c + marge)
        ax.set_title(NOM_PARAM[d.parametre], fontsize=POLICE["note"],
                     loc="left", pad=14, color=t["ink"])
    fig.suptitle("Q1 — Nous avons testé une large plage, mais pas jusqu'aux bornes du code",
                 fontsize=POLICE["titre"], y=0.983)
    fig.legend(handles=[
        Patch(facecolor="#e7e6df", edgecolor=t["axis"], label="domaine autorisé par le code"),
        Patch(facecolor="#2a78d6", label="plage testée (9 valeurs, points)"),
        Line2D([], [], marker="D", ls="", mfc="#eda100", mec="#6b4a00",
               ms=7, label="réglage de référence")],
        loc="upper center", bbox_to_anchor=(0.56, 0.955), frameon=False,
        fontsize=POLICE["pied"], ncol=3)
    return _fin(fig, "q1_domaine.png",
                "Bornes lues dans le code TMC2 (fichier et ligne dans le tableau 1). Les QP vont de −12 "
                "à 51 : HM l'exige pour une profondeur interne de 10 bits.")


def fig_q1_courbes_energie(eff):
    """Q1 : que fait l'energie du run complet sur TOUT le domaine teste ? (9 valeurs par parametre)."""
    t = theme(False)
    fig, axes = plt.subplots(2, 2, figsize=(LARGEUR, 7.7), dpi=DPI, sharey=True)
    fig.subplots_adjust(left=0.105, right=0.985, top=0.865, bottom=0.145, wspace=0.07, hspace=0.42)
    ordre = ["nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]
    # Meme echelle verticale pour les 4 parametres : on compare directement les leviers.
    bas = float(min((eff.run_pct - eff.run_ic95).min(), 0.0)) - 3.0
    haut = float(max((eff.run_pct + eff.run_ic95).max(), 0.0)) + 5.0
    for k_, (ax, p) in enumerate(zip(axes.flat, ordre)):
        _ax(ax, t)
        vals = SWEEPS[p]
        x = np.arange(len(vals))
        pts = []
        for i, q in enumerate(SEQS):
            g = eff[(eff.parametre == p) & (eff.sequence == q)].set_index("valeur")
            m = [0.0 if v == BASE[p] else float(g.loc[v, "run_pct"]) for v in vals]
            h = [0.0 if v == BASE[p] else float(g.loc[v, "run_ic95"]) for v in vals]
            c = COUL_SEQ[i]
            ax.errorbar(x, m, yerr=h, fmt="o-", color=c, mfc=c, mec=t["surface"], mew=0.8, ms=5.6,
                        lw=1.5, capsize=2.6, label=q, zorder=4)
            pts += [(xi, mi, fr(mi, 1), c) for xi, mi, v in zip(x, m, vals) if v != BASE[p]]
        ax.set_ylim(bas, haut)
        ax.set_xlim(-0.55, len(vals) - 1 + 1.0)
        FCP.etiqueter(fig, ax, pts, fontsize=POLICE["pied"], marge=1.2)
        ax.axvline(vals.index(BASE[p]), color=t["muted"], ls=":", lw=1.1, zorder=1)
        ax.axhline(0, color=t["axis"], lw=1.0, zorder=2)
        ax.set_xticks(x)
        ax.set_xticklabels([str(v) for v in vals], fontsize=POLICE["pied"])
        ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(NOM_PARAM[p], fontsize=POLICE["note"], loc="left", color=t["ink"], pad=8)
        if k_ % 2 == 0:
            ax.set_ylabel("variation de l'énergie vs référence (%)", fontsize=POLICE["pied"])
    h_, l_ = axes[0][0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="upper center", bbox_to_anchor=(0.56, 0.935), frameon=False,
               fontsize=POLICE["pied"], ncol=2)
    fig.suptitle("Q1 — Sur tout le domaine testé, k et les QP déplacent l'énergie ; les itérations à peine",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q1_courbes_energie.png",
                "Énergie du run complet, variation moyenne de 3 encodages appariés par bloc ; barre = IC 95 % non "
                "corrigé. Pointillés : réglage de référence (0 par définition). Valeurs testées à espacement égal ; "
                "même échelle verticale pour les quatre paramètres.")


def fig_q2_racines(rac):
    """Q2 : ou part l'energie dans un encodage complet (les 10 etapes)."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 5.3), dpi=DPI, sharex=True)
    fig.subplots_adjust(left=0.265, right=0.985, top=0.855, bottom=0.185, wspace=0.07)
    ordre = (rac[(rac.sequence == "soldier") & (rac.etape != "whole_process_including_metrics")]
             .sort_values("part_energie_pct").etape.tolist())
    for ax, q in zip(axes, SEQS):
        _ax(ax, t)
        g = rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")]
        g = g.set_index("etape").loc[ordre]
        y = np.arange(len(g))
        trois = ["patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0"]
        couleurs = ["#2a78d6" if e in trois else "#b9b8b0" for e in g.index]
        ax.barh(y, g.part_energie_pct.values, color=couleurs, height=0.68, zorder=3)
        for i, (e, row) in enumerate(g.iterrows()):
            txt = f"{fr(row.part_energie_pct)} %"
            if row.part_energie_pct < 0.05:
                txt = "< 0,05 %"
            ax.annotate(txt, (row.part_energie_pct, i), xytext=(4, 0),
                        textcoords="offset points", va="center", ha="left",
                        fontsize=POLICE["pied"], color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([NOM_ETAPE[e] for e in g.index] if q == SEQS[0] else [],
                           fontsize=POLICE["pied"])
        ax.set_xlabel("part de l'énergie du run complet (%)", fontsize=POLICE["pied"])
        ax.set_xlim(0, 39)
        ax.set_title(q, fontsize=POLICE["note"], loc="left", color=t["ink"])
        ax.grid(axis="x", color=t["grid"], lw=0.7, zorder=0)
    fig.suptitle("Q2 — Trois étapes consomment plus de 75 % de l'énergie : ce sont celles qu'on découpe",
                 fontsize=POLICE["titre"], y=0.965)
    fig.legend(handles=[Patch(facecolor="#2a78d6", label="étape découpée en sous-étapes (Q2)"),
                        Patch(facecolor="#b9b8b0", label="autre étape")],
               loc="lower center", bbox_to_anchor=(0.62, 0.055), frameon=False,
               fontsize=POLICE["pied"], ncol=2)
    hors = [100 - rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")
                      ].part_energie_pct.sum() for q in SEQS]
    return _fin(fig, "q2_racines.png",
                f"Réglage de référence uniquement, 12 encodages par séquence. Les parts ne somment pas "
                f"à 100 % : environ {fr(float(np.mean(hors)), 0)} % de l'énergie du run est hors de ces étapes.")


def fig_q2_patch(sous):
    """Q2 : decoupage de patch_generation (energie MESUREE en RAPL direct)."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 4.9), dpi=DPI, sharex=True)
    fig.subplots_adjust(left=0.30, right=0.985, top=0.845, bottom=0.215, wspace=0.07)
    g0 = sous[(sous.parent == "patch_generation") & (sous.sequence == "soldier")
              & (sous.enfant != "[total]")]
    ordre = g0.sort_values("part_energie_pct").enfant.tolist()
    for ax, q in zip(axes, SEQS):
        _ax(ax, t)
        g = sous[(sous.parent == "patch_generation") & (sous.sequence == q)
                 & (sous.enfant != "[total]")].set_index("enfant").loc[ordre]
        y = np.arange(len(g))
        for i, (code, row) in enumerate(g.iterrows()):
            fiable = row.statut == "ok"
            ax.barh([i], [row.part_energie_pct], height=0.66,
                    color="#1baf7a" if fiable else "#e7e6df",
                    hatch=None if fiable else "///",
                    edgecolor="none" if fiable else "#7f7f7f",
                    linewidth=0.0 if fiable else 0.9, zorder=3)
            ax.annotate(f"{fr(row.part_energie_pct)} %" + ("" if fiable else " *"),
                        (row.part_energie_pct, i), xytext=(4, 0),
                        textcoords="offset points", va="center", ha="left",
                        fontsize=POLICE["pied"], color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([NOM_ENFANT[c] for c in g.index] if q == SEQS[0] else [],
                           fontsize=POLICE["pied"])
        ax.set_xlabel("part de l'énergie de la génération des patches (%)",
                      fontsize=POLICE["pied"])
        ax.set_xlim(0, 72)
        ax.set_title(q, fontsize=POLICE["note"], loc="left", color=t["ink"])
        ax.grid(axis="x", color=t["grid"], lw=0.7, zorder=0)
    fig.suptitle("Q2 — La génération des patches, découpée : deux sous-étapes font presque tout",
                 fontsize=POLICE["titre"], y=0.965)
    fig.legend(handles=[
        Patch(facecolor="#1baf7a", label="énergie mesurée (RAPL direct)"),
        Patch(facecolor="#e7e6df", hatch="///", edgecolor="#7f7f7f",
              label="* intervalles trop courts : énergie brute, à lire avec prudence")],
        loc="lower center", bbox_to_anchor=(0.62, 0.052), frameon=False,
        fontsize=POLICE["pied"], ncol=2)
    pg = sous[(sous.parent == "patch_generation")]

    def part(q, code):
        return pg[(pg.sequence == q) & (pg.enfant == code)].part_energie_pct.iloc[0]
    return _fin(fig, "q2_patch_generation.png",
                f"Réglage de référence, 12 encodages par séquence. Le poids du raffinement dépend du "
                f"contenu : {fr(part('longdress', 'segmentation_refinement'), 0)} % sur longdress, "
                f"{fr(part('soldier', 'segmentation_refinement'), 0)} % sur soldier.")


def fig_q2_hm(sous):
    """Q2 : decoupage des deux encodages video (energie ESTIMEE : part de temps)."""
    t = theme(False)
    fig, axes = plt.subplots(2, 2, figsize=(LARGEUR, 6.0), dpi=DPI, sharex=True)
    fig.subplots_adjust(left=0.265, right=0.985, top=0.868, bottom=0.175,
                        wspace=0.07, hspace=0.42)
    parents = ["geometry_video_encoding_d0", "attribute_video_encoding_t0"]
    g0 = sous[(sous.parent == parents[0]) & (sous.sequence == "soldier")
              & (sous.enfant != "[total]")]
    ordre = g0.sort_values("part_energie_pct").enfant.tolist()
    for li, parent in enumerate(parents):
        for co, q in enumerate(SEQS):
            ax = axes[li][co]
            _ax(ax, t)
            g = sous[(sous.parent == parent) & (sous.sequence == q)
                     & (sous.enfant != "[total]")].set_index("enfant").loc[ordre]
            y = np.arange(len(g))
            ax.barh(y, g.part_energie_pct.values, height=0.66, color="#eb6834",
                    hatch="..", edgecolor="#8c3a16", linewidth=0.8, zorder=3)
            for i, (_, row) in enumerate(g.iterrows()):
                v = row.part_energie_pct
                ax.annotate(f"{fr(v, 2 if v < 1 else 1)} %", (v, i), xytext=(4, 0),
                            textcoords="offset points", va="center", ha="left",
                            fontsize=POLICE["pied"], color=t["ink"])
            ax.set_yticks(y)
            ax.set_yticklabels([NOM_ENFANT[c] for c in g.index] if co == 0 else [],
                               fontsize=POLICE["pied"])
            ax.set_xlim(0, 86)
            ax.set_title(f"{NOM_ETAPE[parent]} — {q}", fontsize=POLICE["pied"],
                         loc="left", color=t["ink"])
            ax.grid(axis="x", color=t["grid"], lw=0.7, zorder=0)
            if li == 1:
                ax.set_xlabel("part de l'énergie de l'étape parente (%)",
                              fontsize=POLICE["pied"])
    fig.suptitle("Q2 — Les deux encodages vidéo : la décision de mode coûte les deux tiers",
                 fontsize=POLICE["titre"], y=0.975)
    fig.legend(handles=[Patch(facecolor="#eb6834", hatch="..", edgecolor="#8c3a16",
                              label="énergie ESTIMÉE : part de temps mesurée × énergie du parent")],
               loc="lower center", bbox_to_anchor=(0.62, 0.055), frameon=False,
               fontsize=POLICE["pied"])
    return _fin(fig, "q2_encodages_video.png",
                "Ces cinq sous-étapes ne sont pas mesurées une par une : seul leur TEMPS l'est, "
                "au pas de 5 ms. L'énergie du parent, elle, est mesurée.")


def fig_q2_qp_enfants(qpe):
    """Q2 : que devient le decoupage quand le QP monte ? (energie des enfants ESTIMEE)."""
    t = theme(False)
    fig, axes = plt.subplots(2, 2, figsize=(LARGEUR, 7.0), dpi=DPI)
    fig.subplots_adjust(left=0.088, right=0.985, top=0.865, bottom=0.145,
                        wspace=0.19, hspace=0.52)
    for li, p in enumerate(["geometryQP", "attributeQP"]):
        for co, q in enumerate(SEQS):
            ax = axes[li][co]
            _ax(ax, t)
            g = qpe[(qpe.parametre == p) & (qpe.sequence == q)].sort_values("valeur")
            x = np.arange(len(g))
            kw = dict(width=0.80, hatch="..", linewidth=0.6, zorder=3)
            ax.bar(x, g.tq_j.values, color="#eda100", edgecolor="#7a5600", **kw)
            ax.bar(x, g.md_j.values, bottom=g.tq_j.values, color="#eb6834",
                   edgecolor="#8c3a16", **kw)
            ax.bar(x, g.autres_j.values, bottom=(g.tq_j + g.md_j).values,
                   color="#b9b8b0", edgecolor="#6f6e68", **kw)
            boite = dict(boxstyle="round,pad=0.12", fc=t["surface"], ec="none", alpha=0.9)
            for xi, (_, row) in zip(x, g.iterrows()):
                if row.tq_j >= 26:
                    ax.annotate(fr(row.tq_j, 0), (xi, row.tq_j / 2), ha="center", va="center",
                                fontsize=POLICE["pied"], color=t["ink"], bbox=boite, zorder=6)
                if row.md_j >= 26:
                    ax.annotate(fr(row.md_j, 0), (xi, row.tq_j + row.md_j / 2), ha="center",
                                va="center", fontsize=POLICE["pied"], color=t["ink"],
                                bbox=boite, zorder=6)
                ax.annotate(fr(row.parent_j, 0), (xi, row.parent_j), xytext=(0, 3),
                            textcoords="offset points", ha="center", va="bottom",
                            fontsize=POLICE["pied"], color=t["ink"], fontweight="bold")
            ax.set_xticks(x)
            ax.set_xticklabels([str(int(v)) for v in g.valeur], fontsize=POLICE["pied"])
            ref = int(np.where(g.valeur.values == BASE[p])[0][0])
            ax.annotate("réf.", (ref, 0), xytext=(0, -24), textcoords="offset points",
                        ha="center", va="top", fontsize=POLICE["pied"], color="#6b4a00")
            ax.set_ylim(0, g.parent_j.max() * 1.16)
            ax.set_title(f"{NOM_PARAM[p]} — {q}", fontsize=POLICE["note"],
                         loc="left", color=t["ink"])
            if co == 0:
                ax.set_ylabel("énergie (J)", fontsize=POLICE["pied"])
            ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
    fig.suptitle("Q2 — Quand le QP monte, la transformée et la quantification fondent plus vite",
                 fontsize=POLICE["titre"], y=0.975)
    fig.legend(handles=[
        Patch(facecolor="#eda100", hatch="..", edgecolor="#7a5600", label="transformée, quantification"),
        Patch(facecolor="#eb6834", hatch="..", edgecolor="#8c3a16", label="décision de mode"),
        Patch(facecolor="#b9b8b0", hatch="..", edgecolor="#6f6e68", label="autres sous-étapes")],
        loc="upper center", bbox_to_anchor=(0.54, 0.945), frameon=False,
        fontsize=POLICE["pied"], ncol=3)
    return _fin(fig, "q2_qp_enfants.png",
                "Hauteur totale (en gras) = énergie MESURÉE de l'étape. Le découpage interne est ESTIMÉ "
                "à partir du temps (hachures). Valeur sous chaque barre : le QP.")


def fig_q2_cout_unitaire(s, pentes):
    """Q2 : ce que coute un voisin de plus, et une iteration de plus."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 4.8), dpi=DPI)
    fig.subplots_adjust(left=0.088, right=0.985, top=0.80, bottom=0.19, wspace=0.235)
    jeux = [("nnNormalEstimation", "patch_generation.normal_estimation", "nombre de voisins k"),
            ("iterationCountRefineSegmentation",
             "patch_generation.segmentation_refinement", "nombre d'itérations")]
    for ax, (p, st, xl) in zip(axes, jeux):
        _ax(ax, t)
        points = []
        for i, q in enumerate(SEQS):
            g = s[(s.parameter == p) & (s.sequence == q) & (s.stage_name == st)]
            m = g.groupby("parameter_value").raw_stage_energy_j.agg(["mean", "count"])
            ic = [moy_ic(g[g.parameter_value == v].raw_stage_energy_j.values)[1] for v in m.index]
            col = COUL_SEQ[i]
            ax.errorbar(m.index.values, m["mean"].values, yerr=ic, fmt="o-",
                        color=col, mfc=col, mec=t["surface"], mew=0.9, ms=6.0,
                        lw=1.7, capsize=3.0, label=q, zorder=4)
            d = pentes[(pentes.parametre == p) & (pentes.sequence == q)].iloc[0]
            xx = np.array([m.index.min(), m.index.max()], float)
            ax.plot(xx, d.ordonnee_j + d.j_par_unite * xx, ls="--", lw=1.1,
                    color=col, alpha=0.65, zorder=3)
            for v, j in zip(m.index.values, m["mean"].values):
                points.append((v, j, fr(j, 0 if j >= 100 else 1), col))
        FCP.etiqueter(fig, ax, points, fontsize=POLICE["pied"], marge=1.6)
        ax.set_xlabel(xl, fontsize=POLICE["pied"])
        ax.set_ylabel("énergie de la sous-étape (J)", fontsize=POLICE["pied"])
        ax.grid(color=t["grid"], lw=0.7, zorder=0)
        nom = NOM_ENFANT[st.split(".", 1)[1]]
        d_l = pentes[(pentes.parametre == p) & (pentes.sequence == "longdress")].iloc[0]
        d_s = pentes[(pentes.parametre == p) & (pentes.sequence == "soldier")].iloc[0]
        ax.set_title(f"{nom}\n+{fr(d_l.j_par_unite, 2)} J et +{fr(d_s.j_par_unite, 2)} J "
                     f"par unité (R² d'au moins {fr(min(d_l.r2_energie, d_s.r2_energie), 3)})",
                     fontsize=POLICE["pied"] + 0.6, loc="left", color=t["ink"])
        ax.legend(frameon=False, fontsize=POLICE["pied"], loc="upper left")
    fig.suptitle("Q2 — Le coût d'un voisin et d'une itération est proportionnel, et il est mesuré",
                 fontsize=POLICE["titre"], y=0.965)
    return _fin(fig, "q2_cout_unitaire.png",
                "Chaque point : moyenne de 3 encodages, barre = IC 95 %. Pointillés : droite ajustée. "
                "Énergie mesurée en RAPL direct (statut « ok »), pas estimée.")


def fig_q2_gain_visibilite(eff):
    """Q2 : pourquoi decouper sert — l'effet est bien plus net sur la sous-etape."""
    t = theme(False)
    fig, ax = plt.subplots(figsize=(LARGEUR, 4.8), dpi=DPI)
    fig.subplots_adjust(left=0.095, right=0.98, top=0.83, bottom=0.185)
    _ax(ax, t)
    g = eff[eff.parametre == "nnNormalEstimation"].copy()
    vals = [v for v in SWEEPS["nnNormalEstimation"] if v != BASE["nnNormalEstimation"]]
    x = np.arange(len(vals))
    for i, q in enumerate(SEQS):
        d = g[g.sequence == q].set_index("valeur").loc[vals]
        dec = -0.16 if i == 0 else 0.16
        col = COUL_SEQ[i]
        ax.errorbar(x + dec, d.run_pct.values, yerr=d.run_ic95.values, fmt="s",
                    ms=5.4, color=col, mfc="none", mew=1.4, lw=1.3, capsize=3.0,
                    label=f"{q} — run complet", zorder=4)
        ax.errorbar(x + dec, d.etape_pct.values, yerr=d.etape_ic95.values, fmt="o",
                    ms=6.2, color=col, mfc=col, mec=t["surface"], mew=0.9, lw=1.3,
                    capsize=3.0, label=f"{q} — calcul des normales", zorder=5)
    ax.axhline(0, color=t["axis"], lw=1.0, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels([f"k = {v}" for v in vals], fontsize=POLICE["pied"])
    ax.set_ylabel("variation d'énergie vs k = 16 (%)", fontsize=POLICE["pied"])
    ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
    ax.legend(frameon=False, fontsize=POLICE["pied"], ncol=2, loc="upper left")
    ax.set_title("Sur le run complet, l'effet de k semble faible ; sur la sous-étape visée, il est massif",
                 fontsize=POLICE["note"], loc="left", color=t["ink_soft"], pad=8)
    fig.suptitle("Q2 — Découper rend visible ce que l'énergie totale cache",
                 fontsize=POLICE["titre"], y=0.975)
    rap = (g.etape_pct.abs() / g.run_pct.abs()).replace([np.inf, -np.inf], np.nan).dropna()
    return _fin(fig, "q2_gain_visibilite.png",
                f"Barres = IC 95 % sur 3 encodages appariés par bloc, non corrigés. L'effet sur la "
                f"sous-étape est {fr(rap.min(), 0)} à {fr(rap.max(), 0)} fois plus grand, mais "
                f"son intervalle reste large (3 répétitions).")


def fig_q2_prediction(pred):
    """Q2 : le run complet se deduit de la sous-etape (coherence du decoupage)."""
    t = theme(False)
    fig, ax = plt.subplots(figsize=(LARGEUR, 5.6), dpi=DPI)
    fig.subplots_adjust(left=0.105, right=0.98, top=0.86, bottom=0.165)
    _ax(ax, t)
    marq = {"nnNormalEstimation": ("o", "#2a78d6"), "iterationCountRefineSegmentation": ("s", "#1baf7a"),
            "geometryQP": ("^", "#eb6834"), "attributeQP": ("D", "#e87ba4")}
    # Echelle commune aux deux axes (la diagonale doit etre a 45 degres), ajustee aux donnees.
    bas = float(min(pred.predit_pct.min(), (pred.run_pct - pred.run_ic95).min())) - 2.0
    haut = float(max(pred.predit_pct.max(), (pred.run_pct + pred.run_ic95).max())) + 2.0
    ax.plot([bas, haut], [bas, haut], ls="--", lw=1.2, color=t["muted"], zorder=2,
            label="prédiction parfaite")
    ax.axhline(0, color=t["axis"], lw=0.8, zorder=1)
    ax.axvline(0, color=t["axis"], lw=0.8, zorder=1)
    for p, (mk, col) in marq.items():
        g = pred[pred.parametre == p]
        ax.errorbar(g.predit_pct.values, g.run_pct.values, yerr=g.run_ic95.values, fmt=mk,
                    ms=6.2, color=col, mfc=col, mec=t["surface"], mew=0.8, lw=0.9,
                    capsize=2.2, alpha=0.95, label=NOM_PARAM[p], zorder=4)
    n_ok = int(pred.dans_ic.sum())
    pente, ordonnee, rv, _, _ = sps.linregress(pred.predit_pct, pred.run_pct)
    ax.set_xlim(bas, haut)
    ax.set_ylim(bas, haut)
    ax.set_xlabel("variation prédite sur le run complet, à partir de la sous-étape (%)",
                  fontsize=POLICE["pied"])
    ax.set_ylabel("variation mesurée sur le run complet (%)", fontsize=POLICE["pied"])
    ax.grid(color=t["grid"], lw=0.7, zorder=0)
    ax.legend(frameon=False, fontsize=POLICE["pied"], loc="upper left", ncol=1)
    ax.annotate(f"{n_ok} cellules sur {len(pred)} : la prédiction tombe dans l'IC mesuré\n"
                f"pente {fr(pente, 2)} · R² {fr(rv ** 2, 2)}", (0.985, 0.04),
                xycoords="axes fraction", ha="right", va="bottom", fontsize=POLICE["pied"] + 0.6,
                color=t["ink"], bbox=dict(boxstyle="round,pad=0.35", fc=t["surface"],
                                          ec=t["axis"], lw=0.8))
    fig.suptitle("Q2 — Le découpage est cohérent : la sous-étape prédit l'effet sur le run complet",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q2_prediction.png",
                "Chaque point = 1 des 64 cellules. Prédit = part de la sous-étape dans le run × "
                "variation mesurée de la sous-étape. Barre = IC 95 % du run complet (3 répétitions).")


def fig_q2_spatial(sp):
    """Q2 : le palier d'energie sans palier de duree de `spatial_preparation`."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 4.9), dpi=DPI)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.80, bottom=0.215, wspace=0.235)
    # Les pourcentages du titre sont CALCULES (longdress : k bas contre k haut).
    ld = sp[sp.sequence == "longdress"]
    chute_e = 100 * (ld[ld.groupe == "bas"].energie_j.mean() / ld[ld.groupe == "haut"].energie_j.mean() - 1)
    chute_d = 100 * (ld[ld.groupe == "bas"].duree_ms.mean() / ld[ld.groupe == "haut"].duree_ms.mean() - 1)
    for ax, (col, ic, yl, tit) in zip(axes, [
            ("energie_j", "ic95_j", "énergie brute (J)",
             f"énergie : {fr(chute_e, 0)} % pour k de 5 à 8 (longdress)"),
            ("duree_ms", None, "durée moyenne (ms)",
             f"durée : seulement {fr(chute_d, 0)} % (longdress)")]):
        _ax(ax, t)
        points = []
        for i, q in enumerate(SEQS):
            g = sp[sp.sequence == q].sort_values("k")
            x = np.arange(len(g))
            c = COUL_SEQ[i]
            if ic:
                ax.errorbar(x, g[col].values, yerr=g[ic].values, fmt="o-", color=c, mfc=c,
                            mec=t["surface"], mew=0.9, ms=6.0, lw=1.6, capsize=3.0,
                            label=q, zorder=4)
            else:
                ax.plot(x, g[col].values, "o-", color=c, mfc=c, mec=t["surface"], mew=0.9,
                        ms=6.0, lw=1.6, label=q, zorder=4)
            for xi, v in zip(x, g[col].values):
                points.append((xi, v, fr(v, 1 if col == "energie_j" else 0), c))
        ks = sorted(sp.k.unique())
        ax.set_xlim(-0.55, len(ks) - 1 + 1.15)
        ax.margins(y=0.14)
        FCP.etiqueter(fig, ax, points, fontsize=POLICE["pied"], marge=1.4)
        ax.axvline(3.5, color=t["axis"], ls=":", lw=1.2, zorder=1)
        ax.set_xticks(range(len(ks)))
        ax.set_xticklabels([str(int(k_)) for k_ in ks], fontsize=POLICE["pied"])
        ax.set_xlabel("nombre de voisins k", fontsize=POLICE["pied"])
        ax.set_ylabel(yl, fontsize=POLICE["pied"])
        ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(tit, fontsize=POLICE["note"], loc="left", color=t["ink"])
        ax.legend(frameon=False, fontsize=POLICE["pied"],
                  loc="lower right" if col == "energie_j" else "center left")
    fig.suptitle("Q2 — Un point que nous n'expliquons pas : la préparation spatiale sur longdress",
                 fontsize=POLICE["titre"], y=0.965)
    return _fin(fig, "q2_spatial.png",
                "Énergie brute (intervalle court, non fiable) de `spatial_preparation`. Chaque point : "
                "moyenne de 3 encodages, barre = IC 95 %. Pointillés : frontière entre k = 8 et k = 16.")


def fig_q3_qualite(qual):
    """Q3 : seuls les QP changent la qualite ; k et les iterations, presque pas (geometrie, Y, U ET V)."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 6.3), dpi=DPI)
    fig.subplots_adjust(left=0.175, right=0.985, top=0.835, bottom=0.145, wspace=0.075)
    ordre = ["nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]
    comp = [("etendue_geo_db", "PSNR géométrie", "#2a78d6"), ("etendue_y_db", "PSNR couleur Y", "#eda100"),
            ("etendue_u_db", "PSNR couleur U", "#e87ba4"), ("etendue_v_db", "PSNR couleur V", "#1baf7a")]
    h = 0.2
    for ax, q in zip(axes, SEQS):
        _ax(ax, t)
        g = qual[qual.sequence == q].set_index("parametre").loc[ordre]
        y = np.arange(len(ordre))
        for j, (col, lab, c) in enumerate(comp):
            off = (j - 1.5) * h * 1.04
            ax.barh(y + off, g[col].values, height=h, color=c, label=lab, zorder=3)
            for i, v in enumerate(g[col].values):
                txt = f"{fr(v, 2)} dB" if v >= 0.005 else "0,00 dB"
                ax.annotate(txt, (v, i + off), xytext=(4, 0), textcoords="offset points",
                            va="center", ha="left", fontsize=POLICE["pied"], color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([NOM_PARAM[p] for p in ordre] if q == SEQS[0] else [],
                           fontsize=POLICE["pied"])
        ax.set_xlabel("écart de qualité sur tout le domaine testé (dB)", fontsize=POLICE["pied"])
        ax.set_xlim(0, 19.5)
        ax.grid(axis="x", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(q, fontsize=POLICE["note"], loc="left", color=t["ink"])
    h_, l_ = axes[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="upper center", bbox_to_anchor=(0.58, 0.935), frameon=False,
               fontsize=POLICE["pied"], ncol=4)
    fig.suptitle("Q3 — Seuls les QP déplacent la qualité ; k et les itérations ne la changent presque pas",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q3_qualite.png",
                "Écart entre la meilleure et la pire valeur de qualité sur les 9 réglages testés, pour la géométrie "
                "et pour chacune des trois composantes de couleur. Le QP attribut laisse la géométrie EXACTEMENT "
                "identique (0,00 dB).")


def fig_q3_debit(deb):
    """Q3 : si la qualite ne bouge pas, ou va le changement ? dans le debit et les patches."""
    t = theme(False)
    fig, axes = plt.subplots(2, 2, figsize=(LARGEUR, 7.4), dpi=DPI, sharey="row")
    fig.subplots_adjust(left=0.095, right=0.985, top=0.885, bottom=0.135,
                        wspace=0.085, hspace=0.46)
    colonnes = [("nnNormalEstimation", "nombre de voisins k"),
                ("iterationCountRefineSegmentation", "nombre d'itérations")]
    lignes = [("debit_pct", "débit total (%)"),
              ("meta_pct", "métadonnées des patches (%)")]
    for li, (col, yl) in enumerate(lignes):
        for co, (p, xl) in enumerate(colonnes):
            ax = axes[li][co]
            _ax(ax, t)
            points = []
            for i, q in enumerate(SEQS):
                g = deb[(deb.parametre == p) & (deb.sequence == q)].sort_values("valeur")
                x = np.arange(len(g))
                c = COUL_SEQ[i]
                ax.plot(x, g[col].values, "o-", color=c, mfc=c, mec=t["surface"], mew=0.9,
                        ms=5.8, lw=1.6, label=q, zorder=4)
                for xi, v in zip(x, g[col].values):
                    points.append((xi, v, fr(v, 1), c))
            # De la place pour les etiquettes : a droite (dernier point) et en haut (titre).
            ax.set_xlim(-0.55, len(SWEEPS[p]) - 1 + 1.05)
            ax.margins(y=0.2)
            FCP.etiqueter(fig, ax, points, fontsize=POLICE["pied"], marge=1.2)
            ref = [v for v in SWEEPS[p]].index(BASE[p])
            ax.axhline(0, color=t["axis"], lw=1.0, zorder=2)
            ax.axvline(ref, color=t["muted"], ls=":", lw=1.1, zorder=1)
            ax.set_xticks(range(len(SWEEPS[p])))
            ax.set_xticklabels([str(v) for v in SWEEPS[p]], fontsize=POLICE["pied"])
            ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
            if li == 1:
                ax.set_xlabel(xl, fontsize=POLICE["pied"])
            if co == 0:
                ax.set_ylabel(f"variation de {yl} vs référence", fontsize=POLICE["pied"])
                ax.legend(frameon=False, fontsize=POLICE["pied"], loc="upper right")
            ax.set_title(f"{NOM_PARAM[p]} — {yl}", fontsize=POLICE["pied"] + 0.5,
                         loc="left", color=t["ink"], pad=10)
    fig.suptitle("Q3 — Les itérations changent le nombre de patches ; k ne le change presque pas",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q3_debit.png",
                "Variation par rapport au réglage de référence (pointillés). Même échelle sur chaque ligne : "
                "on compare directement k et les itérations. Flux déterministes : IC nuls.")


def fig_q3_arbitrage(r):
    """Q3 : la qualite s'achete avec le QP, pas avec k."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 4.9), dpi=DPI)
    fig.subplots_adjust(left=0.095, right=0.985, top=0.82, bottom=0.19, wspace=0.225)
    jeux = [("geometryQP", "psnr_p2point", "PSNR géométrie (dB)", "QP géométrie"),
            ("nnNormalEstimation", "psnr_p2point", "PSNR géométrie (dB)", "voisins k")]
    for ax, (p, col, yl, nm) in zip(axes, jeux):
        _ax(ax, t)
        points = []
        for i, q in enumerate(SEQS):
            g = (r[(r.parameter == p) & (r.sequence == q)]
                 .groupby("parameter_value")[[col, "rapl_package_energy_j"]].mean())
            c = COUL_SEQ[i]
            ax.plot(g.rapl_package_energy_j.values, g[col].values, "o-", color=c,
                    mfc=c, mec=t["surface"], mew=0.9, ms=6.0, lw=1.6, label=q, zorder=4)
            for e, y_, v in zip(g.rapl_package_energy_j.values, g[col].values, g.index):
                points.append((e, y_, str(int(v)), c))
        FCP.etiqueter(fig, ax, points, fontsize=POLICE["pied"], marge=1.5)
        ax.set_xlabel("énergie du run complet (J)", fontsize=POLICE["pied"])
        ax.set_ylabel(yl, fontsize=POLICE["pied"])
        ax.grid(color=t["grid"], lw=0.7, zorder=0)
        ax.legend(frameon=False, fontsize=POLICE["pied"], loc="best")
        ax.set_title(nm, fontsize=POLICE["note"], loc="left", color=t["ink"])
    fig.suptitle("Q3 — Le QP échange de la qualité contre de l'énergie ; k ne change que l'énergie",
                 fontsize=POLICE["titre"], y=0.965)
    return _fin(fig, "q3_arbitrage.png",
                "Chaque point porte la valeur du réglage. À gauche la courbe monte : on achète de la "
                "qualité. À droite elle reste plate : on dépense sans rien gagner.")


# --------------------------------------------------------------------------
# Q4 : « Comment minimiser l'energie ? » (Q3 du 16/11) — le lot du 21/11 la confirme-t-il ?
# --------------------------------------------------------------------------
# Les 8 reglages testes au 16/11 (parametre, valeur, etiquette), dans l'ordre du 16/11.
VARIANTES_16_11 = [
    ("nnNormalEstimation", 8, "voisins k = 8"),
    ("nnNormalEstimation", 32, "voisins k = 32"),
    ("geometryQP", 16, "QP géométrie 16"),
    ("geometryQP", 32, "QP géométrie 32"),
    ("attributeQP", 22, "QP attribut 22"),
    ("attributeQP", 42, "QP attribut 42"),
    ("iterationCountRefineSegmentation", 5, "itérations 5"),
    ("iterationCountRefineSegmentation", 20, "itérations 20"),
]
# Les 7 etapes toujours valides : leur somme est l'« energie de l'encodeur » du 16/11.
ENC7 = ["patch_generation", "geometry_video_generation", "attribute_video_generation",
        "geometry_video_encoding_d0", "attribute_video_encoding_t0", "occupancy_video_encoding",
        "point_cloud_reconstruction"]
K_FIN = [5, 6, 7, 8, 16]


def _avec_enc7(r, s):
    """Ajoute `enc_j` et `enc_ms` : somme des 7 etapes valides (definition du 16/11)."""
    ok = s[(s.stage_name.isin(ENC7)) & (s.measurement_status == "ok")]
    n = ok.groupby("run_id").size()
    assert set(n.index) == set(r.run_id) and (n == len(ENC7)).all(), \
        "une execution n'a pas les 7 etapes valides : la somme encodeur ne serait pas comparable"
    r = r.copy().set_index("run_id")
    r["enc_j"] = ok.groupby("run_id").stage_energy_j.sum()
    r["enc_ms"] = ok.groupby("run_id").stage_wall_ms.sum()
    r = r.reset_index()
    for c in ["psnr_p2point", "psnr_y", "psnr_u", "psnr_v", "total_bpp", "rapl_package_energy_j"]:
        r[c] = pd.to_numeric(r[c], errors="coerce")
    return r


def charger_ancien():
    """Lot du 15/11 (repeated_energy_ci_v1) avec l'energie de l'encodeur, comme au 16/11."""
    o = pd.read_csv(os.path.join(ANCIEN, "results.csv"))
    os_ = pd.read_csv(os.path.join(ANCIEN, "stage_energy.csv"))
    return _avec_enc7(o, os_), os_


def table_q4_replication(r, s):
    """Les 8 reglages du 16/11 : meme effet dans les deux lots ? (2 sequences communes)."""
    old, _ = charger_ancien()
    new = _avec_enc7(r, s)
    eff15 = pd.read_csv(os.path.join(RES, "suivi_complet_effets_sequences.csv"))
    rows = []
    for p, v, etiq in VARIANTES_16_11:
        for q in SEQS:
            a15 = pct_apparie(old, "enc_j", p, v, q)
            a21 = pct_apparie(new, "enc_j", p, v, q)
            m15, h15 = moy_ic(a15)
            m21, h21 = moy_ic(a21)
            # La definition doit etre CELLE DU 16/11 : on retrouve sa table publiee a l'identique.
            pub = eff15[(eff15.parametre == p) & (eff15.valeur == v) & (eff15.sequence == q)].iloc[0]
            assert abs(m15 - pub.energie_pct) < 1e-6 and len(a15) == pub.n_paires, \
                "l'energie de l'encodeur du 15/11 ne se retrouve plus : definition changee"
            d15 = moy_ic(pct_apparie(old, "enc_ms", p, v, q))[0]
            d21 = moy_ic(pct_apparie(new, "enc_ms", p, v, q))[0]
            rr15, rh15 = moy_ic(pct_apparie(old, "rapl_package_energy_j", p, v, q))
            rr21, rh21 = moy_ic(pct_apparie(new, "rapl_package_energy_j", p, v, q))
            rows.append(dict(
                parametre=p, nom_param=NOM_PARAM[p], valeur=v, etiquette=etiq, sequence=q,
                n15=len(a15), n21=len(a21),
                enc15_pct=m15, enc15_ic=h15, enc21_pct=m21, enc21_ic=h21,
                meme_signe=bool(np.sign(m15) == np.sign(m21)),
                compatible=bool(abs(m15 - m21) <= h15 + h21),
                dans_ic15=bool(abs(m15 - m21) <= h15),
                ic15_exclut_zero=bool(abs(m15) > h15), ic21_exclut_zero=bool(abs(m21) > h21),
                duree15_pct=d15, duree21_pct=d21,
                run15_pct=rr15, run15_ic=rh15, run21_pct=rr21, run21_ic=rh21))
    return _csv(pd.DataFrame(rows), "q4_replication")


def table_q4_flux(r):
    """Qualite et debit : memes octets dans les deux lots ? (les 8 reglages + les 4 references)."""
    old, _ = charger_ancien()
    new = _avec_enc7(r, pd.read_csv(os.path.join(LOT, "stage_energy.csv")))
    cellules = [(p, v) for p, v, _ in VARIANTES_16_11] + [(p, BASE[p]) for p in BASE]
    rows = []
    for p, v in cellules:
        for q in SEQS:
            a = old[(old.parameter == p) & (old.sequence == q) & (old.parameter_value == v)]
            b = new[(new.parameter == p) & (new.sequence == q) & (new.parameter_value == v)]
            rows.append(dict(
                parametre=p, valeur=v, sequence=q, n15=len(a), n21=len(b),
                octets15=a.bitstream_bytes.iloc[0], octets21=b.bitstream_bytes.iloc[0],
                un_seul_flux_par_lot=bool(a.bitstream_bytes.nunique() == 1 and b.bitstream_bytes.nunique() == 1),
                octets_identiques=bool(a.bitstream_bytes.iloc[0] == b.bitstream_bytes.iloc[0]),
                ecart_psnr_geo_db=float(b.psnr_p2point.mean() - a.psnr_p2point.mean()),
                ecart_psnr_y_db=float(b.psnr_y.mean() - a.psnr_y.mean()),
                ecart_debit_pct=float(100 * (b.total_bpp.mean() / a.total_bpp.mean() - 1))))
    return _csv(pd.DataFrame(rows), "q4_flux")


def table_q4_mecanisme(s):
    """Cout d'un voisin / d'une iteration : deduit du 16/11, refait au 21/11, MESURE directement."""
    olds = pd.read_csv(os.path.join(ANCIEN, "stage_energy.csv"))

    def pente(df, stage, p, niv, q):
        g = df[(df.stage_name == stage) & (df.parameter == p) & (df.sequence == q)
               & (df.parameter_value.isin(niv)) & (df.measurement_status == "ok")]
        m = g.groupby("parameter_value").stage_wall_ms.mean()
        return float(np.polyfit(m.index.values.astype(float), m.values, 1)[0])

    def duree_ref(df, stage, p, q):
        g = df[(df.stage_name == stage) & (df.parameter == p) & (df.sequence == q)
               & (df.is_reference == 1)]
        return float(g.stage_wall_ms.mean())

    rows = []
    for p, niv, sous in [("nnNormalEstimation", [8, 16, 32], "normal_estimation"),
                         ("iterationCountRefineSegmentation", [5, 10, 20], "segmentation_refinement")]:
        for q in SEQS:
            b15 = pente(olds, "patch_generation", p, niv, q)
            b21 = pente(s, "patch_generation", p, niv, q)
            bsub = pente(s, f"patch_generation.{sous}", p, niv, q)
            d15 = duree_ref(olds, "patch_generation", p, q)
            d21 = duree_ref(s, "patch_generation", p, q)
            dsub = duree_ref(s, f"patch_generation.{sous}", p, q)
            rows.append(dict(
                parametre=p, nom_param=NOM_PARAM[p], sequence=q, sous_etape=sous,
                ms_par_unite_deduit_15=b15, ms_par_unite_deduit_21=b21, ms_par_unite_mesure_21=bsub,
                part_deduite_15_pct=100 * b15 * BASE[p] / d15,
                part_deduite_21_pct=100 * b21 * BASE[p] / d21,
                part_proportionnelle_mesuree_21_pct=100 * bsub * BASE[p] / d21,
                part_totale_sous_etape_21_pct=100 * dsub / d21))
    # Moyenne des 4 sequences au 15/11 (les chiffres « 324 ms » et « 65 ms » du 16/11).
    quatre, part4 = {}, {}
    toutes_seq = ["longdress", "loot", "redandblack", "soldier"]
    for p, niv in [("nnNormalEstimation", [8, 16, 32]), ("iterationCountRefineSegmentation", [5, 10, 20])]:
        quatre[p] = float(np.mean([pente(olds, "patch_generation", p, niv, q) for q in toutes_seq]))
        d16 = float(np.mean([duree_ref(olds, "patch_generation", p, q) for q in toutes_seq]))
        part4[p] = 100 * quatre[p] * BASE[p] / d16
    t = pd.DataFrame(rows)
    t["moyenne_4_sequences_15_ms"] = t.parametre.map(quatre)
    t["part_4_sequences_15_pct"] = t.parametre.map(part4)
    return _csv(t, "q4_mecanisme")


def table_q4_k_fin(r, s):
    """Jusqu'ou descendre sous k = 8 ? energie de l'encodeur (mesuree et predite), debit, qualite."""
    new = _avec_enc7(r, s)
    old, _ = charger_ancien()
    p = "nnNormalEstimation"
    sub = "patch_generation.normal_estimation"
    rows = []
    for q in SEQS:
        ne_ref = s[(s.parameter == p) & (s.sequence == q) & (s.stage_name == sub)
                   & (s.is_reference == 1)].raw_stage_energy_j.mean()
        enc_ref = new[(new.parameter == p) & (new.sequence == q) & (new.is_reference == 1)].enc_j.mean()
        part = ne_ref / enc_ref
        flux = (new[(new.parameter == p) & (new.sequence == q)]
                .groupby("parameter_value")[["total_bpp", "psnr_p2point", "psnr_y", "psnr_u", "psnr_v"]].mean())
        for v in K_FIN:
            if v == BASE[p]:
                m, h, pred, sub_pct = 0.0, 0.0, 0.0, 0.0
            else:
                m, h = moy_ic(pct_apparie(new, "enc_j", p, v, q))
                sub_pct = moy_ic(pct_apparie(s, "raw_stage_energy_j", p, v, q, sub))[0]
                pred = part * sub_pct
            m15 = h15 = np.nan
            if v == 8:
                m15, h15 = moy_ic(pct_apparie(old, "enc_j", p, v, q))
            rows.append(dict(
                sequence=q, k=v, est_reference=bool(v == BASE[p]),
                enc_mesure_pct=m, enc_ic95=h, enc_predit_pct=pred, sous_etape_pct=sub_pct,
                part_sous_etape_dans_enc_pct=100 * part,
                dans_ic=bool(abs(pred - m) <= h) if v != BASE[p] else True,
                enc15_pct=m15, enc15_ic=h15,
                debit_pct=100 * (flux.loc[v, "total_bpp"] / flux.loc[16, "total_bpp"] - 1),
                d_psnr_geo_db=flux.loc[v, "psnr_p2point"] - flux.loc[16, "psnr_p2point"],
                d_psnr_y_db=flux.loc[v, "psnr_y"] - flux.loc[16, "psnr_y"],
                d_psnr_u_db=flux.loc[v, "psnr_u"] - flux.loc[16, "psnr_u"],
                d_psnr_v_db=flux.loc[v, "psnr_v"] - flux.loc[16, "psnr_v"]))
    return _csv(pd.DataFrame(rows), "q4_k_fin")


def fig_q4_replication(rep):
    """Q4 : les 8 reglages du 16/11, mesures de nouveau au 21/11 (2 sequences communes)."""
    t = theme(False)
    # Pas de sharey : `set_yticklabels([])` sur le 2e panneau effacait AUSSI les noms du 1er.
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 7.6), dpi=DPI)
    fig.subplots_adjust(left=0.195, right=0.985, top=0.855, bottom=0.165, wspace=0.05)
    bas = float(min((rep.enc15_pct - rep.enc15_ic).min(), (rep.enc21_pct - rep.enc21_ic).min())) - 1.5
    haut = float(max((rep.enc15_pct + rep.enc15_ic).max(), (rep.enc21_pct + rep.enc21_ic).max())) + 7.0
    n = len(VARIANTES_16_11)
    for ax, q in zip(axes, SEQS):
        _ax(ax, t)
        g = rep[rep.sequence == q].reset_index(drop=True)
        for i, row in g.iterrows():
            y0 = (n - 1 - i) * 3.0
            ya, yb = y0 + 0.6, y0 - 0.6
            ax.errorbar(row.enc15_pct, ya, xerr=row.enc15_ic, fmt="s", ms=6.5, mfc=t["surface"],
                        mec="#52514e", mew=1.4, color="#52514e", capsize=3, lw=1.3, zorder=4)
            ax.errorbar(row.enc21_pct, yb, xerr=row.enc21_ic, fmt="o", ms=6.5, color="#2a78d6",
                        mfc="#2a78d6", mec=t["surface"], mew=0.8, capsize=3, lw=1.3, zorder=4)
            ax.annotate(fr(row.enc15_pct, 1), (row.enc15_pct + row.enc15_ic, ya), xytext=(5, 0),
                        textcoords="offset points", va="center", fontsize=POLICE["pied"], color="#3a3a38")
            ax.annotate(fr(row.enc21_pct, 1), (row.enc21_pct + row.enc21_ic, yb), xytext=(5, 0),
                        textcoords="offset points", va="center", fontsize=POLICE["pied"], color="#1f4f8f")
            if i > 0 and g.parametre.iloc[i] != g.parametre.iloc[i - 1]:
                ax.axhline(y0 + 1.5, color=t["grid"], lw=1.0, zorder=1)
        ax.axvline(0, color=t["axis"], lw=1.0, zorder=2)
        ax.set_yticks([(n - 1 - i) * 3.0 for i in range(n)])
        ax.set_yticklabels([e for _, _, e in VARIANTES_16_11], fontsize=POLICE["pied"])
        if q != SEQS[0]:
            ax.tick_params(labelleft=False)
        ax.set_xlim(bas, haut)
        ax.set_ylim(-1.9, (n - 1) * 3.0 + 1.9)
        ax.set_xlabel("variation de l'énergie de l'encodeur (%)", fontsize=POLICE["pied"])
        ax.grid(axis="x", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(q, fontsize=POLICE["note"], loc="left", color=t["ink"])
    s_ok, c_ok = int(rep.meme_signe.sum()), int(rep.compatible.sum())
    fig.suptitle(f"Q4 — Le lot du 21/11 redonne l'effet des 8 réglages : {s_ok} cellules sur {len(rep)} "
                 f"de même signe", fontsize=POLICE["titre"], y=0.975)
    fig.legend(handles=[
        Line2D([], [], marker="s", ls="", mfc=t["surface"], mec="#52514e", mew=1.4, ms=7,
               label="lot du 15/11 (5 comparaisons)"),
        Line2D([], [], marker="o", ls="", mfc="#2a78d6", mec=t["surface"], ms=7,
               label="lot du 21/11 (3 comparaisons)")],
        loc="upper center", bbox_to_anchor=(0.58, 0.935), frameon=False,
        fontsize=POLICE["pied"], ncol=2)
    return _fin(fig, "q4_replication.png",
                f"Barre = IC 95 %. Même définition de l'énergie de l'encodeur (somme de 7 étapes) dans les deux "
                f"lots, mêmes réglages, mêmes images. Les intervalles se recouvrent dans {c_ok} cellules sur {len(rep)}.")


def fig_q4_k_fin(kf):
    """Q4 : jusqu'ou descendre sous k = 8 ? l'energie baisse encore, le debit monte plus vite."""
    t = theme(False)
    fig, axes = plt.subplots(2, 2, figsize=(LARGEUR, 7.5), dpi=DPI, sharey="row")
    fig.subplots_adjust(left=0.105, right=0.985, top=0.865, bottom=0.185, wspace=0.07, hspace=0.42)
    x_lab = [str(v) for v in K_FIN]
    # Rendement marginal (CALCULE) : energie predite gagnee par point de debit, 1re dose (16 -> 8)
    # contre 2e dose (8 -> 5). Le titre ne ment donc pas si les donnees changent.
    facteurs = []
    for q_ in SEQS:
        g_ = kf[kf.sequence == q_].set_index("k")
        dose1 = abs(g_.loc[8, "enc_predit_pct"]) / g_.loc[8, "debit_pct"]
        dose2 = abs(g_.loc[5, "enc_predit_pct"] - g_.loc[8, "enc_predit_pct"]) / (
            g_.loc[5, "debit_pct"] - g_.loc[8, "debit_pct"])
        facteurs.append(dose1 / dose2)
    for co, q in enumerate(SEQS):
        g = kf[kf.sequence == q].sort_values("k").reset_index(drop=True)
        x = np.arange(len(g))
        # ligne 1 : energie de l'encodeur
        ax = axes[0][co]
        _ax(ax, t)
        ax.errorbar(x, g.enc_mesure_pct.values, yerr=g.enc_ic95.values, fmt="o", ms=6.5,
                    color="#2a78d6", mfc="#2a78d6", mec=t["surface"], mew=0.8, capsize=3, lw=1.3,
                    zorder=4, label="mesurée (3 comparaisons)")
        ax.plot(x, g.enc_predit_pct.values, "D--", ms=5.6, color="#eb6834", mfc="#eb6834",
                mec=t["surface"], mew=0.8, lw=1.4, zorder=3, label="prédite à partir des normales")
        i8 = int(np.where(g.k.values == 8)[0][0])
        ax.errorbar([i8 + 0.18], [g.enc15_pct.iloc[i8]], yerr=[g.enc15_ic.iloc[i8]], fmt="s", ms=6.5,
                    mfc=t["surface"], mec="#52514e", mew=1.4, color="#52514e", capsize=3, lw=1.3,
                    zorder=5, label="mesurée au 15/11 (k = 8)")
        pts = [(xi, v, fr(v, 1), "#2a78d6") for xi, v in zip(x, g.enc_mesure_pct.values)]
        pts += [(xi, v, fr(v, 1), "#eb6834") for xi, v in zip(x, g.enc_predit_pct.values)
                if not bool(g.est_reference.iloc[list(x).index(xi)])]
        ax.set_xlim(-0.5, len(g) - 1 + 0.75)
        ax.margins(y=0.22)
        FCP.etiqueter(fig, ax, pts, fontsize=POLICE["pied"], marge=1.3)
        ax.axhline(0, color=t["axis"], lw=1.0, zorder=2)
        ax.set_xticks(x)
        ax.set_xticklabels(x_lab, fontsize=POLICE["pied"])
        ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(f"{q} — énergie de l'encodeur", fontsize=POLICE["pied"] + 0.5, loc="left",
                     color=t["ink"], pad=10)
        if co == 0:
            ax.set_ylabel("variation vs k = 16 (%)", fontsize=POLICE["pied"])
        # ligne 2 : debit
        ax = axes[1][co]
        _ax(ax, t)
        ax.bar(x, g.debit_pct.values, width=0.62, color="#eda100", edgecolor="#7a5600", lw=0.7, zorder=3)
        for xi, v in zip(x, g.debit_pct.values):
            ax.annotate(fr(v, 1) if abs(v) > 0.04 else "0,0", (xi, v), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=POLICE["pied"], color=t["ink"])
        ax.set_xticks(x)
        ax.set_xticklabels(x_lab, fontsize=POLICE["pied"])
        ax.set_xlabel("nombre de voisins k", fontsize=POLICE["pied"])
        ax.set_ylim(0, float(kf.debit_pct.max()) * 1.2)
        ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(f"{q} — débit", fontsize=POLICE["pied"] + 0.5, loc="left", color=t["ink"], pad=10)
        if co == 0:
            ax.set_ylabel("variation du débit vs k = 16 (%)", fontsize=POLICE["pied"])
    h, lab = axes[0][0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", bbox_to_anchor=(0.54, 0.075), frameon=False,
               fontsize=POLICE["pied"], ncol=3)
    fig.suptitle(f"Q4 — Sous k = 8, un point de débit rapporte {fr(min(facteurs), 0)} à "
                 f"{fr(max(facteurs), 0)} fois moins d'énergie",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q4_k_fin.png",
                "Énergie de l'encodeur. Prédite = part des normales dans l'encodeur × variation mesurée des normales : "
                "à 3 comparaisons, les intervalles mesurés sont trop larges pour séparer k = 5 de k = 8.")


def fig_q4_mecanisme(mec):
    """Q4 : ce que le 16/11 avait DEDUIT est maintenant MESURE directement."""
    t = theme(False)
    fig, axes = plt.subplots(1, 2, figsize=(LARGEUR, 5.1), dpi=DPI)
    fig.subplots_adjust(left=0.095, right=0.985, top=0.80, bottom=0.265, wspace=0.2)
    series = [("ms_par_unite_deduit_15", "déduit au 15/11", "#b9b8b0", "//", "#6f6e68"),
              ("ms_par_unite_deduit_21", "déduit au 21/11 (même méthode)", "#9fbfe8", "//", "#1f4f8f"),
              ("ms_par_unite_mesure_21", "mesuré directement au 21/11", "#2a78d6", None, "#1f4f8f")]
    for ax, (p, unite) in zip(axes, [("nnNormalEstimation", "voisin"),
                                     ("iterationCountRefineSegmentation", "itération")]):
        _ax(ax, t)
        g = mec[mec.parametre == p].set_index("sequence").loc[SEQS]
        x = np.arange(len(SEQS))
        w = 0.26
        ymax = float(max(g[c].max() for c, *_ in series))
        for j, (col, lab, fc, ha, ec) in enumerate(series):
            xs = x + (j - 1) * w
            ax.bar(xs, g[col].values, width=w * 0.92, color=fc, hatch=ha, edgecolor=ec, lw=0.8,
                   label=lab, zorder=3)
            for xi, v in zip(xs, g[col].values):
                ax.annotate(fr(v, 0), (xi, v), xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=POLICE["pied"], color=t["ink"])
        ax.set_xticks(x)
        ax.set_xticklabels(SEQS, fontsize=POLICE["pied"])
        ax.set_ylim(0, ymax * 1.2)
        ax.set_ylabel(f"ms par {unite} supplémentaire", fontsize=POLICE["pied"])
        ax.grid(axis="y", color=t["grid"], lw=0.7, zorder=0)
        ax.set_title(NOM_PARAM[p], fontsize=POLICE["note"], loc="left", color=t["ink"])
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", bbox_to_anchor=(0.54, 0.105), frameon=False,
               fontsize=POLICE["pied"], ncol=3)
    fig.suptitle("Q4 — Le coût d'un voisin déduit au 16/11 est confirmé ; celui d'une itération dépend du contenu",
                 fontsize=POLICE["titre"] - 0.5, y=0.965)
    return _fin(fig, "q4_mecanisme.png",
                "« Déduit » = pente de la durée de la génération des patches sur 3 niveaux (méthode du 16/11). "
                "« Mesuré » = pente de la durée de la sous-étape concernée, sur les mêmes 3 niveaux.")


def fig_q5_compromis_k(eff, deb):
    """Q5 : le compromis que fait le defaut k = 16 — energie du run contre debit, pour chaque valeur de k."""
    t = theme(False)
    fig, ax = plt.subplots(figsize=(LARGEUR, 5.8), dpi=DPI)
    fig.subplots_adjust(left=0.105, right=0.975, top=0.865, bottom=0.185)
    _ax(ax, t)
    p = "nnNormalEstimation"
    vals = SWEEPS[p]
    pts, tx, ty = [], [], []
    for i, q in enumerate(SEQS):
        xs, ys, hs = [], [], []
        for v in vals:
            if v == BASE[p]:
                e, h = 0.0, 0.0
            else:
                row = eff[(eff.parametre == p) & (eff.sequence == q) & (eff.valeur == v)].iloc[0]
                e, h = float(row.run_pct), float(row.run_ic95)
            d = float(deb[(deb.parametre == p) & (deb.sequence == q) & (deb.valeur == v)].debit_pct.iloc[0])
            xs.append(e)
            ys.append(d)
            hs.append(h)
        c = COUL_SEQ[i]
        ax.errorbar(xs, ys, xerr=hs, fmt="o-", color=c, mfc=c, mec=t["surface"], mew=0.8, ms=6.2, lw=1.4,
                    elinewidth=0.9, capsize=2.6, label=q, zorder=4)
        pts += [(x, y, str(v), c) for x, y, v in zip(xs, ys, vals) if v != BASE[p]]
        tx += [x - h for x, h in zip(xs, hs)] + [x + h for x, h in zip(xs, hs)]
        ty += ys
    ax.set_xlim(min(tx) - 2.0, max(tx) + 4.0)
    ax.set_ylim(min(ty + [0.0]) - 0.7, max(ty + [0.0]) + 0.9)
    FCP.etiqueter(fig, ax, pts, fontsize=POLICE["pied"], marge=1.4)
    ax.axhline(0, color=t["axis"], lw=1.0, zorder=2)
    ax.axvline(0, color=t["axis"], lw=1.0, zorder=2)
    ax.plot([0], [0], "D", ms=8.5, mfc="#eda100", mec="#6b4a00", mew=1.0, zorder=6, label="référence k = 16")
    ax.annotate("moins d'énergie, flux plus gros", (0.015, 0.965), xycoords="axes fraction", ha="left",
                va="top", fontsize=POLICE["pied"], color=t["ink_soft"])
    ax.annotate("plus d'énergie, flux plus petit", (0.985, 0.04), xycoords="axes fraction", ha="right",
                va="bottom", fontsize=POLICE["pied"], color=t["ink_soft"])
    ax.set_xlabel("variation de l'énergie du run complet vs k = 16 (%)", fontsize=POLICE["pied"])
    ax.set_ylabel("variation du débit vs k = 16 (%)", fontsize=POLICE["pied"])
    ax.grid(color=t["grid"], lw=0.7, zorder=0)
    ax.legend(frameon=False, fontsize=POLICE["pied"], loc="upper right")
    fig.suptitle("Q5 — Le défaut k = 16 échange un flux un peu plus petit contre plus d'énergie",
                 fontsize=POLICE["titre"], y=0.975)
    return _fin(fig, "q5_compromis_k.png",
                "Chaque point porte la valeur de k. Énergie : variation du run complet (barre = IC 95 %, 3 encodages). "
                "Débit : variation à QP identique, flux déterministe donc sans incertitude. La qualité (PSNR) reste à "
                "moins de 0,2 dB près pour tous les k.")


def toutes():
    r, s = charger()
    os.makedirs(RES, exist_ok=True)
    meta, bits, appels = analyser_logs(r)
    r["meta_octets"] = meta
    AUDIT.clear()
    rac = table_racines(s)
    sous = table_sous_etapes(s)
    eff = table_effets(r, s)
    pred = table_prediction(r, s, eff)
    qual = table_qualite(r)
    deb = table_debit(r)
    qpe = table_qp_enfants(r, s)
    sp = table_spatial(r, s)
    fia = table_fiabilite(r, s)
    lots = table_lots(r)
    gf = table_garde_fous()
    pentes = table_pentes(s)
    dom = table_domaine(r, bits, appels)
    q4_rep = table_q4_replication(r, s)
    q4_flux = table_q4_flux(r)
    q4_mec = table_q4_mecanisme(s)
    q4_k = table_q4_k_fin(r, s)
    sorties = [
        fig_q1_domaine(dom),
        fig_q1_courbes_energie(eff),
        fig_q2_racines(rac),
        fig_q2_patch(sous),
        fig_q2_hm(sous),
        fig_q2_qp_enfants(qpe),
        fig_q2_gain_visibilite(eff),
        fig_q2_prediction(pred),
        fig_q2_cout_unitaire(s, pentes),
        fig_q2_spatial(sp),
        fig_q3_qualite(qual),
        fig_q3_arbitrage(r),
        fig_q3_debit(deb),
        fig_q4_replication(q4_rep),
        fig_q4_mecanisme(q4_mec),
        fig_q4_k_fin(q4_k),
        fig_q5_compromis_k(eff, deb),
    ]
    return dict(racines=rac, sous=sous, effets=eff, prediction=pred, qualite=qual,
                debit=deb, qp_enfants=qpe, spatial=sp, fiabilite=fia, lots=lots,
                garde_fous=gf, pentes=pentes, domaine=dom, q4_replication=q4_rep,
                q4_flux=q4_flux, q4_mecanisme=q4_mec, q4_k_fin=q4_k,
                figures=sorties, audit=dict(AUDIT))


if __name__ == "__main__":
    out = toutes()
    for f in out["figures"]:
        print("ecrit", os.path.relpath(f, RACINE))
    petits = {k: v for k, v in out["audit"].items() if v}
    print(f"{len(out['figures'])} figures ; textes sous {TAILLE_MIN_PT} pt :",
          petits if petits else "aucun")
