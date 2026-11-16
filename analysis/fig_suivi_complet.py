#!/usr/bin/env python3
"""Suivi COMPLET du 16/11/2026 : tous les resultats du lot des 240 executions.

    python analysis/fig_suivi_complet.py

Ce module COMPLETE analysis/fig_suivi_16_11.py (qui repond aux trois
questions du prof) : il en reutilise le chargeur, l'appariement par bloc et
les deux niveaux d'inference, et ajoute ce qui manquait pour un bilan complet :

  - le bilan ABSOLU de la configuration de reference (joules, secondes,
    watts) pour chaque sequence, 20 executions par sequence ;
  - l'effet de chaque variante SEQUENCE PAR SEQUENCE (5 paires, t(4)) ;
  - une fiche par parametre : energie, PSNR geometrie, PSNR couleur, debit ;
  - la comparaison entre le lot du 09/11 (lecture sudo) et celui du 15/11
    (lecture directe), sur les sequences de configuration identique ;
  - la verification que les 240 logs de l'encodeur portent bien les
    parametres du plan ;
  - la derive thermique et le bruit d'execution a execution.

Tous les chiffres vont dans results/suivi_complet_*.csv : le document et les
tests lisent CES fichiers.

CONVENTION DE SIGNE : variation par rapport a la reference, NEGATIF = ECONOMIE.
"""

import glob
import os
import re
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
from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

fr = B.fr
FIGS = B.RACINE / "figures" / "suivi_complet"
RESULTATS = B.RESULTATS
ANCIEN_STAGE = B.RACINE / "data" / "final_energy_mapping_v2" / "tmc2_stage_energy.csv"
ANCIEN_LOGS = B.RACINE / "data" / "final_energy_mapping_v2" / "logs"

SEQS = ["longdress", "loot", "redandblack", "soldier"]
# Sequences dont la configuration est IDENTIQUE dans les deux lots : dans le
# lot du 09/11, longdress tournait avec 50 iterations (valeur de son cfg
# CTC), les trois autres avec 10 ; le lot du 15/11 force 10 partout.
SEQS_COMPARABLES = ["loot", "redandblack", "soldier"]
GRIS = "#b9b9b9"
MARQUEUR = {"longdress": "o", "loot": "s", "redandblack": "^", "soldier": "D"}

PARAMS = [
    # (cle, titre court, fichier, niveaux, unite)
    ("nnNormalEstimation", "voisins pour les normales (k)", "figF1_voisins_k.png",
     [8, 16, 32], "voisins"),
    ("geometryQP", "QP géométrie", "figF2_qp_geometrie.png", [16, 24, 32], "QP"),
    ("attributeQP", "QP attribut", "figF3_qp_attribut.png", [22, 32, 42], "QP"),
    ("iterationCountRefineSegmentation", "itérations de raffinement",
     "figF4_iterations.png", [5, 10, 20], "itérations"),
]

# Parametres lus dans les logs de l'encodeur, a comparer au plan.
CLES_LOG = ["nnNormalEstimation", "iterationCountRefineSegmentation",
            "geometryQP", "attributeQP", "nbThread", "frameCount",
            "occupancyPrecision", "startFrameNumber"]


# =====================================================================
# Donnees
# =====================================================================
def charger_complet(data=B.DATA):
    """Comme B.charger, plus la duree de l'encodeur (somme des 7 sous-modules)."""
    r, s = B.charger(data)
    ok = s[(s.measurement_status == "ok") & (s.stage_name.isin(B.ENC7))]
    r = r.set_index("run_id")
    r["enc_s"] = ok.groupby("run_id").stage_wall_ms.sum() / 1000.0
    return r.reset_index(), s


def moy_ic(v):
    """(moyenne, demi-IC 95 % Student t(n-1), n)."""
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    n = len(v)
    if n < 2:
        return (float(v.mean()) if n else np.nan), np.nan, n
    return float(v.mean()), float(sps.sem(v) * sps.t.ppf(0.975, n - 1)), n


# =====================================================================
# 1. Bilan absolu de la reference
# =====================================================================
def reference_par_sequence(r, s, part_min=0.75):
    """Duree, energie, puissance de chaque sous-module, config de reference.

    20 executions de reference par sequence (la meme configuration, repetee
    dans les 4 triplets de chacun des 5 blocs). L'energie n'est publiee que
    si au moins `part_min` des executions ont une mesure valide ; sinon la
    moyenne des seules mesures valides serait biaisee (les etapes les plus
    longues passent le seuil, les plus courtes non).
    """
    ref = r[r.is_reference == 1]
    lignes = []
    for seq in SEQS:
        ids = set(ref[ref.sequence == seq].run_id)
        sr = s[s.run_id.isin(ids)]
        for nom, _ in B.COLONNES:
            g = sr[sr.stage_name == nom]
            ok = g[g.measurement_status == "ok"].stage_energy_j
            duree = g.stage_wall_ms.mean() / 1000.0
            if len(ok) >= part_min * len(g):
                e, h, n = moy_ic(ok)
            else:
                e, h, n = np.nan, np.nan, len(ok)
            lignes.append(dict(sequence=seq, sous_module=nom, n_runs=len(g),
                               n_valides=n, duree_s=duree, energie_j=e,
                               ic95_j=h,
                               puissance_w=(e / duree) if not np.isnan(e) else np.nan))
        x = ref[ref.sequence == seq]
        for nom, e_col, d_col in (("_encodeur7", "enc_j", "enc_s"),
                                  ("_hors_sondes", "hors_sondes_j", None),
                                  ("_run_complet", "rapl_package_energy_j",
                                   "process_wall_s_including_metrics")):
            e, h, n = moy_ic(x[e_col])
            d = x[d_col].mean() if d_col else np.nan
            lignes.append(dict(sequence=seq, sous_module=nom, n_runs=len(x),
                               n_valides=n, duree_s=d, energie_j=e, ic95_j=h,
                               puissance_w=(e / d) if d_col else np.nan))
    return pd.DataFrame(lignes)


# =====================================================================
# 2. Effets sequence par sequence + duree
# =====================================================================
def effets_par_sequence(r):
    """Une ligne par (variante, sequence) : 5 paires, IC t(4).

    Energie ET duree de l'encodeur : l'energie suit le temps a 1 thread, on
    le montre au lieu de l'affirmer.
    """
    ce = B.variations_par_run(r, "enc_j")
    cd = B.variations_par_run(r, "enc_s")
    lignes = []
    for param, val, etiq in B.VARIANTES:
        for seq in SEQS:
            ge = ce[(ce.parameter == param) & (ce.parameter_value == val)
                    & (ce.sequence == seq)]
            gd = cd[(cd.parameter == param) & (cd.parameter_value == val)
                    & (cd.sequence == seq)]
            me, he, n = moy_ic(ge.pct)
            md, hd, _ = moy_ic(gd.pct)
            lignes.append(dict(parametre=param, valeur=val, etiquette=etiq,
                               sequence=seq, n_paires=n, energie_pct=me,
                               ic95_energie=he, duree_pct=md, ic95_duree=hd))
    return pd.DataFrame(lignes)


def effets_duree(r):
    """Duree de l'encodeur, 8 variantes, 20 paires : meme IC « bruit » que l'energie."""
    c = B.variations_par_run(r, "enc_s")
    lignes = []
    for param, val, etiq in B.VARIANTES:
        g = c[(c.parameter == param) & (c.parameter_value == val)]
        moy, ha, _, _, n = B.stats_effet(g)
        lignes.append(dict(parametre=param, valeur=val, etiquette=etiq,
                           n_paires=n, duree_pct=moy, ic95_duree=ha))
    return pd.DataFrame(lignes)


# =====================================================================
# 3. Valeurs absolues de toutes les configurations
# =====================================================================
def configs_absolues(r):
    """Energie et qualite absolues : 1 reference + 8 variantes, par sequence.

    La reference est la MEME configuration dans les quatre triplets : ses 20
    executions par sequence sont poolees. La qualite est deterministe (une
    valeur par configuration et sequence).
    """
    lignes = []
    for param, titre, _, niveaux, _ in PARAMS:
        for val in niveaux:
            est_ref = val == B.BASE[param]
            if est_ref:
                g = r[r.is_reference == 1]
            else:
                g = r[(r.parameter == param) & (r.parameter_value == val)
                      & (r.is_reference == 0)]
            for seq in SEQS:
                x = g[g.sequence == seq]
                e, h, n = moy_ic(x.enc_j)
                lignes.append(dict(
                    parametre=param, valeur=val, est_reference=est_ref,
                    sequence=seq, n=n, energie_enc_j=e, ic95_j=h,
                    duree_enc_s=x.enc_s.mean(),
                    psnr_geo=x.psnr_p2point.iloc[0], psnr_col=x.psnr_y.iloc[0],
                    bpp=x.total_bpp.iloc[0],
                    qualite_deterministe=bool(
                        x[["psnr_p2point", "psnr_y", "total_bpp"]].nunique().max() == 1)))
    d = pd.DataFrame(lignes)
    # La reference apparait une fois par parametre : on la dedoublonne.
    ref = d[d.est_reference].drop_duplicates(subset=["sequence"]).copy()
    ref["parametre"] = "reference"
    ref["valeur"] = 0
    return pd.concat([ref, d[~d.est_reference]], ignore_index=True)


# =====================================================================
# 4. Deux lots : 09/11 (sudo) contre 15/11 (lecture directe)
# =====================================================================
LOTS_ETAPES = ["patch_generation", "attribute_video_generation",
               "geometry_video_encoding_d0", "attribute_video_encoding_t0"]


def deux_lots(s, ancien=None):
    """Meme configuration (avec perte, r3, memes frames), deux sessions.

    Compare les trois sequences de configuration identique. Pour chaque
    sequence on calcule le rapport ancien/nouveau ; la moyenne des trois
    rapports et son IC t(2) disent si l'ecart est systematique.
    """
    if ancien is None:
        ancien = pd.read_csv(ANCIEN_STAGE)
    a = ancien[(ancien.case == "case3_lossy") & (ancien.rate_point == "ctc-r3")]
    b = s[(s.is_reference == 1)]
    lignes = []
    for st in LOTS_ETAPES:
        rd, re_, signes = [], [], 0
        e09, e15, d09, d15 = [], [], [], []
        for seq in SEQS_COMPARABLES:
            ao = a[(a.stage_name == st) & (a.sequence == seq)]
            bo = b[(b.stage_name == st) & (b.sequence == seq)]
            ao_ok = ao[ao.measurement_status == "ok"]
            bo_ok = bo[bo.measurement_status == "ok"]
            if len(ao_ok) < 4 or len(bo_ok) < 10:
                continue
            rd.append(100 * (ao.stage_wall_ms.mean() / bo.stage_wall_ms.mean() - 1))
            re_.append(100 * (ao_ok.stage_energy_j.mean() / bo_ok.stage_energy_j.mean() - 1))
            signes += int(re_[-1] > 0)
            e09.append(ao_ok.stage_energy_j.mean())
            e15.append(bo_ok.stage_energy_j.mean())
            d09.append(ao.stage_wall_ms.mean() / 1000)
            d15.append(bo.stage_wall_ms.mean() / 1000)
        if len(re_) != len(SEQS_COMPARABLES):
            continue
        t2 = sps.t.ppf(0.975, len(re_) - 1)
        lignes.append(dict(
            sous_module=st, n_sequences=len(re_),
            duree_09_s=np.mean(d09), duree_15_s=np.mean(d15),
            ecart_duree_pct=np.mean(rd), ic95_duree=sps.sem(rd) * t2,
            energie_09_j=np.mean(e09), energie_15_j=np.mean(e15),
            ecart_energie_pct=np.mean(re_), ic95_energie=sps.sem(re_) * t2,
            sequences_ecart_positif=signes,
            puissance_09_w=np.mean(e09) / np.mean(d09),
            puissance_15_w=np.mean(e15) / np.mean(d15)))
    return pd.DataFrame(lignes)


def recalcul_ic_mohamed(r, data=None):
    """Recalcule, depuis results.csv, les IC apparies de confidence_intervals.csv.

    Pour chacune des 32 cellules (8 variantes x 4 sequences) sur l'energie du
    run complet : economie en J et en %, par paire (candidat contre
    reference du meme bloc), moyenne et IC Student t(n-1). Retourne
    (nombre de cellules, ecart absolu maximal avec ses colonnes).
    """
    data = data or B.DATA
    ci = pd.read_csv(data / "confidence_intervals.csv")
    ci = ci[ci.stage_name == "whole_process_including_metrics"]
    ref = (r[r.is_reference == 1].set_index(["parameter", "sequence", "block_id"])
           .rapl_package_energy_j)
    ecart = 0.0
    for _, x in ci.iterrows():
        g = r[(r.parameter == x.parameter) & (r.parameter_value == x.parameter_value)
              & (r.sequence == x.sequence) & (r.is_reference == 0)]
        base = np.array([ref[(p, q, b)] for p, q, b in
                         zip(g.parameter, g.sequence, g.block_id)])
        j = base - g.rapl_package_energy_j.to_numpy()
        pct = 100.0 * j / base
        n = len(j)
        assert n == x.valid_pairs, (x.parameter, x.parameter_value, x.sequence, n)
        t = sps.t.ppf(0.975, n - 1)
        for v, moy, bas, haut in ((pct, x.mean_saving_pct, x.saving_pct_ci_low,
                                   x.saving_pct_ci_high),
                                  (j, x.mean_saving_j, x.saving_j_ci_low,
                                   x.saving_j_ci_high)):
            h = sps.sem(v) * t
            ecart = max(ecart, abs(v.mean() - moy), abs(v.mean() - h - bas),
                        abs(v.mean() + h - haut))
    return len(ci), ecart


def plancher_et_puissance(s):
    """Ordonnee a l'origine de la droite energie-duree sur les etapes < 100 ms,
    puissance mediane et plage, R2 energie~duree.

    Regresseur : la fenetre REELLEMENT echantillonnee (sample_interval_s),
    celle pendant laquelle le compteur a accumule l'energie. Une ordonnee
    proche de 0 signifie qu'il ne reste pas de cout fixe de mesure (l'ancien
    lot en avait un de ~0,9 J).
    """
    ok = s[s.measurement_status == "ok"]
    c = ok[ok.stage_wall_ms < 100]
    reg = sps.linregress(c.sample_interval_s, c.stage_energy_j)
    n = len(c)
    p = ok.stage_energy_j / ok.sample_interval_s
    tous = sps.linregress(ok.sample_interval_s, ok.stage_energy_j)
    return dict(plancher_j=reg.intercept,
                plancher_ic95=sps.t.ppf(0.975, n - 2) * reg.intercept_stderr,
                plancher_n=n, plancher_pente_w=reg.slope,
                puissance_mediane_w=float(p.median()), puissance_min_w=float(p.min()),
                puissance_max_w=float(p.max()), r2_energie_duree=tous.rvalue ** 2,
                mesures_valides=len(ok), mesures_total=len(s))


def coherence_signes(eff_seq):
    """Le sens de l'effet est-il le meme sur les 4 sequences ? (6 reglages actifs)

    Retourne (reglages au meme signe sur les 4 sequences, nombre de reglages,
    cellules dont l'IC a 5 paires exclut 0, nombre de cellules).
    Les deux variantes d'iterations sont exclues : elles n'ont pas d'effet
    detectable, leur signe n'a pas de sens.
    """
    a = eff_seq[eff_seq.parametre != "iterationCountRefineSegmentation"]
    meme, cellules_hors_zero = 0, 0
    reglages = a.groupby(["parametre", "valeur"])
    for _, g in reglages:
        meme += int(bool((g.energie_pct > 0).all() or (g.energie_pct < 0).all()))
    cellules_hors_zero = int(((a.energie_pct - a.ic95_energie > 0)
                              | (a.energie_pct + a.ic95_energie < 0)).sum())
    return meme, reglages.ngroups, cellules_hors_zero, len(a)


def espacement_lignes():
    """Ecart entre deux lignes consecutives d'un meme run, pour les etapes courtes.

    En lecture directe l'ecart egale la duree de l'etape. En lecture `sudo
    cat` (~35 ms par lecture) les marqueurs s'empilent : l'ecart ne depend
    plus de l'etape. C'est le test qui dit quel lot a ete lu comment.
    """
    lots = [("08/11", B.ANCIEN), ("09/11", ANCIEN_STAGE),
            ("15/11", B.DATA / "stage_energy.csv")]
    lignes = []
    for nom, chemin in lots:
        a = pd.read_csv(chemin)
        a["ts"] = pd.to_datetime(a.timestamp_utc, format="ISO8601")
        a = a.sort_values(["run_id", "ts"])
        a["ecart_ms"] = a.groupby("run_id").ts.diff().dt.total_seconds() * 1000.0
        for st in ["patch_packing", "occupancy_map_generation",
                   "occupancy_video_generation"]:
            g = a[a.stage_name == st]
            lignes.append(dict(lot=nom, sous_module=st,
                               duree_ms=g.stage_wall_ms.median(),
                               ecart_ms=g.ecart_ms.median()))
    return pd.DataFrame(lignes)


def semaine1(ancien=None):
    """Chiffres de la semaine du 09/11, recalcules depuis les donnees brutes.

    n = lignes de mesure (chaque execution du lot est enregistree deux fois),
    pas executions : le nombre d'executions est donne a part.
    """
    if ancien is None:
        ancien = pd.read_csv(ANCIEN_STAGE)
    ok = ancien[ancien.measurement_status == "ok"]
    lignes = []
    for mode, case in (("sans perte", "case1_lossless"), ("avec perte", "case3_lossy")):
        for st in ["patch_generation", "geometry_video_encoding_d0",
                   "attribute_video_encoding_t0"]:
            g = ok[(ok.case == case) & (ok.stage_name == st)]
            e, h, n = moy_ic(g.stage_energy_j)
            lignes.append(dict(
                mode=mode, sous_module=st, n_mesures=n,
                n_executions=ancien[ancien.case == case].run_id.nunique(),
                duree_s=g.stage_wall_ms.mean() / 1000.0, energie_j=e, ic95_j=h))
    return pd.DataFrame(lignes)


# =====================================================================
# 5. Couverture, derive, logs
# =====================================================================
COURTES = ["patch_packing", "occupancy_map_generation", "occupancy_video_generation"]


def etapes_courtes(s, par_sequence=False):
    """Energie MOYENNE des etapes trop courtes pour une lecture isolee fiable.

    Une lecture isolee est bruitee : le compteur n'avance que toutes les ~1 ms,
    donc l'etape de 1 ms donne ~30 % de lectures a ZERO. Mais la MOYENNE de
    nombreuses lectures est juste, A CONDITION DE GARDER LES ZEROS : la phase du
    compteur est aleatoire d'un encodage a l'autre, l'erreur d'arrondi se
    compense. Controle : la puissance que la moyenne implique doit etre celle
    des etapes longues (~10,6 W).

    `patch_packing` est donne par sequence (9 a 26 ms selon la sequence) ; les deux
    etapes d'occupation ont la meme duree partout : une ligne « toutes ».
    Les lectures brutes sont energy_after_uj - energy_before_uj, sans filtre.
    """
    s = s.assign(raw_j=(s.energy_after_uj - s.energy_before_uj) / 1e6)
    lignes = []
    for st in COURTES:
        g = s[s.stage_name == st]
        groupes = ([(q, g[g.sequence == q]) for q in SEQS] if (st == "patch_packing" or par_sequence)
                   else [("toutes", g)])
        for nom, x in groupes:
            m, h, n = moy_ic(x.raw_j)
            wall = x.stage_wall_ms.mean()
            lignes.append(dict(sous_module=st, sequence=nom, n=n, duree_ms=wall,
                               lectures_nulles_pct=100.0 * float((x.raw_j == 0).mean()),
                               energie_j=m, ic95_j=h, puissance_w=m / (wall / 1000.0)))
    return pd.DataFrame(lignes)


def couverture(s):
    lignes = []
    for nom, etiq in B.COLONNES:
        g = s[s.stage_name == nom]
        lignes.append(dict(sous_module=nom, etiquette=etiq.rstrip("*"),
                           n_total=len(g),
                           n_valides=int((g.measurement_status == "ok").sum()),
                           duree_moy_ms=g.stage_wall_ms.mean(),
                           duree_min_ms=g.stage_wall_ms.min(),
                           duree_max_ms=g.stage_wall_ms.max()))
    return pd.DataFrame(lignes)


def derive_et_bruit(r):
    """Derive thermique (pente sur le temps) et bruit, sur les executions de reference."""
    t0 = pd.to_datetime(r.timestamp_utc).min()
    ref = r[r.is_reference == 1].copy()
    ref["t_h"] = (pd.to_datetime(ref.timestamp_utc) - t0).dt.total_seconds() / 3600.0
    sortie = {"duree_lot_h": (pd.to_datetime(r.timestamp_utc).max() - t0).total_seconds() / 3600.0}
    for nom, col in (("run", "rapl_package_energy_j"), ("enc", "enc_j"),
                     ("temps", "process_wall_s_including_metrics")):
        y = ref.groupby("sequence")[col].transform(lambda v: 100 * (v / v.mean() - 1))
        n = len(ref)
        reg = sps.linregress(ref.t_h, y)
        sortie[f"derive_{nom}_pct_h"] = reg.slope
        sortie[f"derive_{nom}_ic95"] = reg.stderr * sps.t.ppf(0.975, n - 2)
        sortie[f"derive_{nom}_p"] = reg.pvalue
        sortie[f"bruit_{nom}_pct"] = float(y.std(ddof=1))
    return sortie


def parse_log(path):
    d = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            m = re.match(r"^\s+([A-Za-z0-9_]+)\s+(\S+)\s*$", ligne.rstrip("\n"))
            if m and m.group(1) in CLES_LOG and m.group(1) not in d:
                d[m.group(1)] = m.group(2)
            if len(d) == len(CLES_LOG):
                break
    return d


def verifier_logs(r, dossier=None):
    """Compare les parametres imprimes par l'encodeur a ceux du plan.

    Un ecart signifierait que l'etiquette d'une execution ment : toutes les
    conclusions par parametre reposeraient sur des lignes mal attribuees.
    """
    dossier = dossier or (B.DATA / "logs")
    cles = ["nnNormalEstimation", "iterationCountRefineSegmentation",
            "geometryQP", "attributeQP", "nbThread"]
    ecarts = {k: 0 for k in cles + ["frame"]}
    lus = 0
    for _, x in r.iterrows():
        p = os.path.join(dossier, os.path.basename(str(x.log_file).replace(chr(92), "/")))
        if not os.path.exists(p):
            continue
        d = parse_log(p)
        if not d:
            continue
        lus += 1
        for k in cles:
            if k not in d or float(d[k]) != float(x[k]):
                ecarts[k] += 1
        # une seule frame, la bonne
        if d.get("frameCount") != "1" or float(d.get("startFrameNumber", -1)) != x.frame:
            ecarts["frame"] += 1
    return lus, ecarts


def config_ancien_lot(dossier=None):
    """Iterations / voisins / threads effectivement utilises dans le lot du 09/11."""
    dossier = dossier or ANCIEN_LOGS
    lignes = []
    for p in sorted(glob.glob(os.path.join(str(dossier), "*.log"))):
        d = parse_log(p)
        b = os.path.basename(p)
        lignes.append(dict(sequence=b.split("_")[1],
                           mode="sans perte" if "lossless" in b else "avec perte",
                           iterations=int(d["iterationCountRefineSegmentation"]),
                           voisins=int(d["nnNormalEstimation"]),
                           threads=int(d["nbThread"])))
    return pd.DataFrame(lignes)


# =====================================================================
# Figures
# =====================================================================
def fig_ou_va_energie(ref, t, borne_pct):
    """Ou va l'energie : 7 sous-modules, 4 sequences, joules +- IC95.

    `borne_pct` : part maximale du run (en %) des 3 sous-modules non traces.
    """
    couleur = {"patch_generation": B.COULEUR_PARAM["nnNormalEstimation"],
               "geometry_video_encoding_d0": B.COULEUR_PARAM["geometryQP"],
               "attribute_video_encoding_t0": B.COULEUR_PARAM["attributeQP"]}
    etiq = dict(B.COLONNES)
    trois = list(couleur)
    part3 = []
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 6.4), sharex=True)
    for ax, seq in zip(axes.ravel(), SEQS):
        g = ref[ref.sequence == seq].set_index("sous_module")
        enc, run = g.loc["_encodeur7"], g.loc["_run_complet"]
        part3.append(100 * g.loc[trois, "energie_j"].sum() / enc.energie_j)
        y = np.arange(len(B.ENC7))[::-1]
        for yy, nom in zip(y, B.ENC7):
            e, h, d = g.loc[nom, "energie_j"], g.loc[nom, "ic95_j"], g.loc[nom, "duree_s"]
            ax.barh(yy, e, color=couleur.get(nom, GRIS), height=0.62, zorder=2)
            ax.errorbar(e, yy, xerr=h, color=t["ink"], capsize=3, linewidth=1.1, zorder=3)
            ax.text(e + h + 4, yy, f"{fr(e, 1)} ± {fr(h, 1)} J · {fr(d, 2 if d < 1 else 1)} s",
                    va="center", fontsize=7.8, color=t["ink"])
        ax.set_yticks(y)
        ax.set_yticklabels([etiq[n] for n in B.ENC7], fontsize=8.3)
        ax.set_title(f"{seq} — encodeur {fr(enc.energie_j, 0)} J sur {fr(run.energie_j, 0)} J "
                     f"({fr(100 * enc.energie_j / run.energie_j, 0)} % du run)",
                     loc="left", fontsize=9.6, pad=7)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t)
    axes[0, 0].set_xlim(0, 275)
    for ax in axes[1]:
        ax.set_xlabel("énergie (J), moyenne de 20 exécutions ± IC 95 %", color=t["ink_soft"])
    fig.suptitle(f"Où va l'énergie : 3 sous-modules sur 7 font {fr(np.mean(part3), 0)} % "
                 f"de l'encodeur", x=0.01, ha="left", fontsize=11.8, color=t["ink"])
    fig.text(0.01, 0.012,
             "Couleur = le bouton qui commande ce sous-module (bleu : k · rouge : QP géométrie · "
             "orange : QP attribut). Gris : sous-modules que rien ne commande.\n"
             "Les 3 sous-modules trop courts (patch_packing, occupancy_map, occupancy_video) "
             f"pèsent au plus {fr(borne_pct, 2)} % du run (durée × puissance maximale) : non tracés.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    p = FIGS / "figC1_ou_va_energie.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def fig_par_sequence(eff_seq, enc, t):
    """Chaque effet sequence par sequence : l'effet est-il le meme partout ?"""
    fig, ax = plt.subplots(figsize=(10.4, 6.6))
    ypos, y = {}, 0.0
    ordre = []
    for param in ["nnNormalEstimation", "geometryQP", "attributeQP",
                  "iterationCountRefineSegmentation"]:
        niv = [(p, v, e) for p, v, e in B.VARIANTES if p == param]
        for p, v, e in niv:
            ypos[(p, v)] = y
            ordre.append((p, v, e))
            y -= 1.0
        y -= 0.45
    dec = {"longdress": -0.27, "loot": -0.09, "redandblack": 0.09, "soldier": 0.27}
    for p, v, e in ordre:
        yy = ypos[(p, v)]
        c = B.COULEUR_PARAM[p]
        for seq in SEQS:
            x = eff_seq[(eff_seq.parametre == p) & (eff_seq.valeur == v)
                        & (eff_seq.sequence == seq)].iloc[0]
            ax.errorbar(x.energie_pct, yy + dec[seq], xerr=x.ic95_energie, fmt="none",
                        ecolor=c, alpha=0.38, linewidth=1.3, capsize=2, zorder=2)
            ax.plot(x.energie_pct, yy + dec[seq], MARQUEUR[seq], color=c, markersize=6.2,
                    markeredgecolor="white", markeredgewidth=0.6, zorder=3)
        m = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
        ax.text(1.0, yy, f"{fr(m.variation_pct, 1, True)} %", transform=ax.get_yaxis_transform(),
                va="center", ha="right", fontsize=9, color=t["ink"], fontweight="bold")
    ax.axvline(0, color=t["ink_soft"], linewidth=1.0, linestyle="--", zorder=1)
    ax.set_yticks([ypos[(p, v)] for p, v, _ in ordre])
    ax.set_yticklabels([e.replace("geometrie", "géométrie").replace("iterations", "itérations")
                        for _, _, e in ordre], fontsize=9.2)
    ax.set_xlabel("variation d'énergie de l'encodeur (%) · négatif = économie",
                  color=t["ink_soft"])
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    lim = max(abs(eff_seq.energie_pct) .max() + eff_seq.ic95_energie.max(), 10)
    ax.set_xlim(-min(lim, 30), min(lim, 30) * 1.0)
    style_axes(ax, t)
    leg = [Line2D([0], [0], marker=MARQUEUR[s_], color="none", markerfacecolor=t["ink_soft"],
                  markeredgecolor="white", markersize=7, label=s_) for s_ in SEQS]
    ax.legend(handles=leg, loc="lower left", fontsize=8.6, frameon=False, ncol=2,
              title="séquence (5 paires chacune)", title_fontsize=8.4)
    meme, n_reg, hors0, n_cel = coherence_signes(eff_seq)
    fig.suptitle(f"Le sens de l'effet est le même sur les 4 séquences pour {meme} réglages "
                 f"actifs sur {n_reg} ; seule l'ampleur varie",
                 x=0.01, ha="left", fontsize=11.2, color=t["ink"])
    fig.text(0.01, 0.012,
             "Chaque point = une séquence, barre = IC 95 % sur 5 paires (t(4)). "
             "Chiffre en gras à droite = moyenne des 20 paires.\n"
             f"Une séquence seule, avec 5 paires, exclut 0 dans {hors0} cas sur {n_cel} : "
             "la barre franchit 0 quand l'effet est faible devant la variabilité.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    p = FIGS / "figC2_par_sequence.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def fig_fiche(param, titre, fichier, niveaux, cfg, enc, qual, t):
    """Une fiche par parametre : energie absolue, PSNR geometrie, PSNR couleur, debit."""
    couleurs = t["series"][:4]
    fig, axes = plt.subplots(2, 2, figsize=(10.4, 6.5))
    panneaux = [
        (axes[0, 0], "energie_enc_j", "énergie de l'encodeur (J)", "ic95_j"),
        (axes[0, 1], "bpp", "débit (bits par point)", None),
        (axes[1, 0], "psnr_geo", "PSNR géométrie (dB)", None),
        (axes[1, 1], "psnr_col", "PSNR couleur Y (dB)", None),
    ]
    pos = list(range(len(niveaux)))
    for ax, col, ylabel, ic in panneaux:
        for seq, c in zip(SEQS, couleurs):
            ys, hs = [], []
            for val in niveaux:
                if val == B.BASE[param]:
                    x = cfg[(cfg.parametre == "reference") & (cfg.sequence == seq)].iloc[0]
                else:
                    x = cfg[(cfg.parametre == param) & (cfg.valeur == val)
                            & (cfg.sequence == seq)].iloc[0]
                ys.append(x[col])
                hs.append(x[ic] if ic else 0.0)
            ax.errorbar(pos, ys, yerr=hs if ic else None, marker=MARQUEUR[seq], markersize=6,
                        linewidth=1.8, color=c, capsize=3 if ic else 0, label=seq, zorder=3)
        ax.set_xticks(pos)
        ax.set_xticklabels([str(v) + ("\n(réf.)" if v == B.BASE[param] else "")
                            for v in niveaux], color=t["ink_soft"])
        ax.set_xlim(-0.35, len(niveaux) - 0.65)
        ax.set_ylabel(ylabel, color=t["ink_soft"])
        ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        if col.startswith("psnr"):
            # Echelle d'au moins 1 dB : un ecart de 0,07 dB doit RESSEMBLER
            # a un ecart de 0,07 dB, pas remplir le panneau.
            lo, hi = ax.get_ylim()
            if hi - lo < 1.0:
                mid = (lo + hi) / 2
                ax.set_ylim(mid - 0.5, mid + 0.5)
        style_axes(ax, t)
    fig.legend(handles=[Line2D([0], [0], marker=MARQUEUR[s_], color=c_, linewidth=1.8,
                                markersize=6, label=s_) for s_, c_ in zip(SEQS, couleurs)],
               loc="upper right", ncol=4, frameon=False, fontsize=8.6,
               bbox_to_anchor=(0.995, 0.995))
    ex = enc[enc.parametre == param].sort_values("valeur")
    q = qual[qual.parametre == param]
    morceaux = [f"valeur {int(r_.valeur)} : {fr(r_.variation_pct, 1, True)} %"
                for _, r_ in ex.iterrows()]
    fig.suptitle(f"Fiche — {titre} : énergie de l'encodeur " + " · ".join(morceaux),
                 x=0.01, y=0.985, ha="left", va="top", fontsize=10.8, color=t["ink"])
    dpsnr = max(q.d_psnr_col.abs().max(), q.d_psnr_geo.abs().max())
    fig.text(0.01, 0.012,
             f"Énergie : moyenne ± IC 95 % (20 exécutions pour la référence, 5 sinon). "
             f"Qualité et débit : déterministes, une valeur par séquence. "
             f"Échelle PSNR : au moins 1 dB.\n"
             f"Plus grand écart de PSNR à la référence, toutes séquences : {fr(dpsnr, 2)} dB.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    p = FIGS / fichier
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def fig_deux_lots(lots, t):
    """Meme duree, energie differente entre le lot du 09/11 et celui du 15/11."""
    fig, ax = plt.subplots(figsize=(10.2, 4.7))
    noms = {"patch_generation": "patch_generation", "attribute_video_generation":
            "attribute_image", "geometry_video_encoding_d0": "geometry_enc",
            "attribute_video_encoding_t0": "attribute_enc"}
    x = np.arange(len(lots))
    larg = 0.34
    for k, (col, ic, lab, c) in enumerate([
            ("ecart_duree_pct", "ic95_duree", "durée", GRIS),
            ("ecart_energie_pct", "ic95_energie", "énergie", "#d1495b")]):
        dec = (k - 0.5) * larg
        ax.bar(x + dec, lots[col], larg, yerr=lots[ic], color=c, capsize=4,
               label=lab, zorder=2, error_kw=dict(ecolor=t["ink"], linewidth=1.1))
        for xi, v, h in zip(x + dec, lots[col], lots[ic]):
            haut = v >= 0
            ax.text(xi, v + (h + 0.9 if haut else -h - 0.9), fr(v, 1, True) + " %",
                    ha="center", va="bottom" if haut else "top", fontsize=8.6,
                    color=t["ink"])
    ax.axhline(0, color=t["ink_soft"], linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels([noms[s_] for s_ in lots.sous_module], fontsize=9.2)
    ax.set_ylabel("écart du lot du 09/11 au lot du 15/11 (%)", color=t["ink_soft"])
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    style_axes(ax, t)
    ax.set_ylim(min(-24, lots.ecart_energie_pct.min() - lots.ic95_energie.max() - 4),
                lots.ecart_energie_pct.max() + lots.ic95_energie.max() + 6)
    fig.suptitle("Même durée, énergie différente : les deux lots ne s'accordent pas en joules",
                 x=0.01, ha="left", fontsize=11.2, color=t["ink"])
    fig.text(0.01, 0.012,
             "Mêmes frames, même configuration (avec perte r3, 10 itérations, 16 voisins), "
             "3 séquences. Barre = IC 95 % entre séquences (t(2)).\n"
             f"Les durées se superposent (écart ≤ {fr(lots.ecart_duree_pct.abs().max(), 1)} %) ; "
             "l'énergie du lot du 09/11 (lecture sudo) est plus haute sur patch_generation et sur "
             "les encodeurs, plus basse sur attribute_image.",
             fontsize=7.6, color=t["muted"])
    fig.tight_layout(rect=(0, 0.08, 1, 0.92))
    p = FIGS / "figC3_deux_lots.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


# =====================================================================
def main():
    FIGS.mkdir(parents=True, exist_ok=True)
    RESULTATS.mkdir(parents=True, exist_ok=True)
    t = theme(False)
    r, s = charger_complet()
    enc = B.effets_encodeur(r)
    qual = B.qualite_par_sequence(r)

    ref = reference_par_sequence(r, s)
    eff_seq = effets_par_sequence(r)
    dur = effets_duree(r)
    cfg = configs_absolues(r)
    lots = deux_lots(s)
    sem1 = semaine1()
    couv = couverture(s)
    ancien_cfg = config_ancien_lot()

    ref.to_csv(RESULTATS / "suivi_complet_reference.csv", index=False)
    eff_seq.to_csv(RESULTATS / "suivi_complet_effets_sequences.csv", index=False)
    dur.to_csv(RESULTATS / "suivi_complet_duree.csv", index=False)
    cfg.to_csv(RESULTATS / "suivi_complet_configs.csv", index=False)
    lots.to_csv(RESULTATS / "suivi_complet_lots.csv", index=False)
    sem1.to_csv(RESULTATS / "suivi_complet_semaine1.csv", index=False)
    couv.to_csv(RESULTATS / "suivi_complet_couverture.csv", index=False)
    etapes_courtes(s).to_csv(RESULTATS / "suivi_complet_courtes.csv", index=False)
    # Meme calcul, une ligne par sequence pour les 3 etapes : c'est ce que trace la figure « ou va l'energie ».
    etapes_courtes(s, par_sequence=True).to_csv(RESULTATS / "suivi_complet_courtes_sequences.csv", index=False)
    ancien_cfg.groupby(["sequence", "mode"]).agg(
        iterations=("iterations", lambda v: sorted(set(v))),
        voisins=("voisins", lambda v: sorted(set(v))),
        threads=("threads", lambda v: sorted(set(v))),
        logs=("iterations", "size")).reset_index().to_csv(
        RESULTATS / "suivi_complet_ancien_lot_config.csv", index=False)

    esp = espacement_lignes()
    esp.to_csv(RESULTATS / "suivi_complet_espacement.csv", index=False)

    lus, ecarts = verifier_logs(r)
    divers = derive_et_bruit(r)
    meme, n_reg, hors0, n_cel = coherence_signes(eff_seq)
    divers.update(reglages_meme_signe=meme, reglages_actifs=n_reg,
                  cellules_seq_hors_zero=hors0, cellules_seq_total=n_cel)
    divers.update(plancher_et_puissance(s))
    n_ci, ecart_ci = recalcul_ic_mohamed(r)
    divers.update(ic_mohamed_cellules=n_ci, ic_mohamed_ecart_max=ecart_ci)
    divers["logs_lus"] = lus
    divers["logs_ecarts_total"] = sum(ecarts.values())
    for k, v in ecarts.items():
        divers[f"logs_ecarts_{k}"] = v
    # Pente de la duree de patch_generation par iteration, par sequence.
    pg = s[(s.stage_name == "patch_generation")
           & (s.parameter == "iterationCountRefineSegmentation")]
    for seq in SEQS:
        m = pg[pg.sequence == seq].groupby("parameter_value").stage_wall_ms.mean()
        divers[f"iter_ms_par_iteration_{seq}"] = np.polyfit(m.index.values, m.values, 1)[0]
    pd.DataFrame(sorted(divers.items()), columns=["cle", "valeur"]).to_csv(
        RESULTATS / "suivi_complet_divers.csv", index=False)

    # Borne haute des 3 sous-modules non traces : duree moyenne x puissance
    # maximale observee, rapportee a l'energie du run de reference.
    t3 = couv[couv.sous_module.isin(["patch_packing", "occupancy_map_generation",
                                     "occupancy_video_generation"])].duree_moy_ms.sum() / 1000
    run_ref = r[r.is_reference == 1].rapl_package_energy_j.mean()
    borne_pct = 100 * t3 * divers["puissance_max_w"] / run_ref
    ecrits = [fig_ou_va_energie(ref, t, borne_pct), fig_par_sequence(eff_seq, enc, t)]
    for param, titre, fichier, niveaux, _ in PARAMS:
        ecrits.append(fig_fiche(param, titre, fichier, niveaux, cfg, enc, qual, t))
    ecrits.append(fig_deux_lots(lots, t))
    for p in ecrits:
        print(f"  ecrit -> {p}")
    print(f"  ecrit -> {RESULTATS}/suivi_complet_*.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
