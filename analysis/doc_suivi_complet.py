#!/usr/bin/env python3
"""Genere docs/SUIVI_COMPLET_16_11_2026.md (les 3 questions du prof) et
docs/ANNEXES_16_11_2026.md (le reste) depuis les CSV de results/.

    python analysis/fig_suivi_16_11.py      # CSV du suivi court
    python analysis/fig_suivi_complet.py    # CSV et figures du suivi complet
    python analysis/doc_suivi_complet.py    # ce document

Aucun chiffre n'est recopie a la main : tout vient de results/*.csv. Les
phrases qualitatives (« meme signe sur les 4 sequences », « les deux lots
different ») sont protegees par des assertions : si les donnees changent et
contredisent la phrase, la generation echoue au lieu de publier une
affirmation fausse.
"""

import ast
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "analysis"))
import fig_suivi_16_11 as B  # noqa: E402
import fig_suivi_complet as C  # noqa: E402
import fig_courbes_parametres as FCP  # noqa: E402
import fig_lisibles as FL  # noqa: E402

fr = B.fr


def etiq_etape(code):
    """Nom francais de l'etape, comme sur les graphes, suivi du nom du code."""
    return f"{FL.NOM_ETAPE[code]} (`{code}`)"
RES = B.RESULTATS
SORTIE = B.RACINE / "docs" / "SUIVI_COMPLET_16_11_2026.md"
SORTIE_ANNEXES = B.RACINE / "docs" / "ANNEXES_16_11_2026.md"


# =====================================================================
# Outils de formatage
# =====================================================================
def lire(nom):
    return pd.read_csv(RES / f"{nom}.csv")


def un(df, **cond):
    m = np.ones(len(df), bool)
    for k, v in cond.items():
        m &= (df[k] == v).to_numpy()
    r = df[m]
    assert len(r) == 1, (cond, len(r))
    return r.iloc[0]


def pm(m, h, nd=1, signe=False):
    return f"{fr(m, nd, signe)} ± {fr(h, nd)}"


NBSP = " "


def borne(m, h, nd=1):
    """Intervalle [bas ; haut] qui ne se coupe pas en fin de ligne."""
    return f"[{fr(m - h, nd, True)}{NBSP};{NBSP}{fr(m + h, nd, True)}]"


def acc(txt):
    return (txt.replace("geometrie", "géométrie").replace("iterations", "itérations")
            .replace("voisins k", "voisins *k*"))


def pfmt(p):
    return f"p{NBSP}<{NBSP}0,0001" if p < 1e-4 else f"p{NBSP}={NBSP}{fr(p, 4)}"


def fz(x, nd=2, signe=True):
    """fr() sans « -0,00 » : une valeur qui s'arrondit a zero s'ecrit 0,00."""
    if abs(x) < 0.5 * 10 ** (-nd):
        return fr(0.0, nd)
    return fr(x, nd, signe)


def tableau(entetes, lignes):
    sortie = ["| " + " | ".join(entetes) + " |",
              "|" + "|".join("---" for _ in entetes) + "|"]
    sortie += ["| " + " | ".join(str(c) for c in l) + " |" for l in lignes]
    return "\n".join(sortie)


def verdict_txt(e, q):
    v, _ = B.verdict(e, q)
    return {"sans effet": "non détecté",
            "surcout": "surcoût",
            "economie\nquasi gratuite": "économie quasi gratuite",
            "economie payante\n(qualite en baisse)": "économie payante (qualité en baisse)"}[v]


NOM_PARAM = {"nnNormalEstimation": "voisins *k*", "geometryQP": "QP géométrie",
             "attributeQP": "QP attribut",
             "iterationCountRefineSegmentation": "itérations"}


NOM_REGLAGE_TXT = {
    ("nnNormalEstimation", 8): "voisins *k* = 8", ("nnNormalEstimation", 32): "voisins *k* = 32",
    ("geometryQP", 16): "QP géométrie 16", ("geometryQP", 32): "QP géométrie 32",
    ("attributeQP", 22): "QP attribut 22", ("attributeQP", 42): "QP attribut 42",
    ("iterationCountRefineSegmentation", 5): "itérations 5",
    ("iterationCountRefineSegmentation", 20): "itérations 20",
}


def etiq_cfg(param, val):
    if param == "reference":
        return "**référence** (*k* = 16, QP 24 / 32, 10 itérations)"
    return f"{NOM_PARAM[param]} = {int(val)}"


# =====================================================================
def construire():
    r, s = C.charger_complet()
    ref = lire("suivi_complet_reference")
    enc = lire("suivi_16_11_effets")
    dur = lire("suivi_complet_duree")
    eseq = lire("suivi_complet_effets_sequences")
    etapes = lire("suivi_16_11_etapes")
    qual = lire("suivi_16_11_qualite")
    cfg = lire("suivi_complet_configs")
    lots = lire("suivi_complet_lots")
    sem1 = lire("suivi_complet_semaine1")
    couv = lire("suivi_complet_couverture")
    esp = lire("suivi_complet_espacement")
    anc = lire("suivi_complet_ancien_lot_config")
    d16 = lire("suivi_16_11_divers").set_index("cle").valeur
    dv = lire("suivi_complet_divers").set_index("cle").valeur
    man = json.load(open(B.DATA / "manifest.json", encoding="utf-8"))
    n_cfg_fichiers = len([f for f in glob.glob(str(B.DATA / "config_snapshot" / "**" / "*"),
                                               recursive=True) if os.path.isfile(f)])

    # ---------------- valeurs derivees (et garde-fous) ----------------
    par_seq = ref.pivot(index="sequence", columns="sous_module", values="energie_j")
    part3 = np.mean([100 * (par_seq.loc[q, "patch_generation"]
                            + par_seq.loc[q, "geometry_video_encoding_d0"]
                            + par_seq.loc[q, "attribute_video_encoding_t0"])
                     / par_seq.loc[q, "_encodeur7"] for q in C.SEQS])
    part_hm = np.mean([100 * (par_seq.loc[q, "geometry_video_encoding_d0"]
                              + par_seq.loc[q, "attribute_video_encoding_t0"])
                       / par_seq.loc[q, "_encodeur7"] for q in C.SEQS])
    part_hors = np.mean([100 * par_seq.loc[q, "_hors_sondes"] / par_seq.loc[q, "_run_complet"]
                         for q in C.SEQS])
    p_pg = np.mean([un(ref, sequence=q, sous_module="patch_generation").puissance_w
                    for q in C.SEQS])
    p_enc = np.mean([un(ref, sequence=q, sous_module="_encodeur7").puissance_w
                     for q in C.SEQS])
    p_reste = np.mean([
        (un(ref, sequence=q, sous_module="_encodeur7").energie_j
         - un(ref, sequence=q, sous_module="patch_generation").energie_j)
        / (un(ref, sequence=q, sous_module="_encodeur7").duree_s
           - un(ref, sequence=q, sous_module="patch_generation").duree_s)
        for q in C.SEQS])
    assert p_pg < p_reste, "patch_generation n'est plus le sous-module le moins gourmand"

    assert dv.logs_lus == 240 and dv.logs_ecarts_total == 0, "logs non conformes au plan"
    assert all(r.rapl_read_mode == "direct"), "lecture RAPL non directe"
    assert dv.reglages_meme_signe == dv.reglages_actifs, "le signe change selon la sequence"
    assert (lots.sequences_ecart_positif.isin([0, 3])).all(), "ecart de signe incoherent"
    assert lots.ecart_duree_pct.abs().max() < 5, "les durees des deux lots ne concordent pas"
    assert (np.abs(lots.ecart_energie_pct) > lots.ic95_energie).sum() >= 3, \
        "l'ecart d'energie entre lots n'est plus net"
    assert anc[anc.sequence == "longdress"].iterations.eq("[50]").all(), \
        "longdress ne tourne plus a 50 iterations dans le lot du 09/11"
    assert anc[anc.sequence != "longdress"].iterations.eq("[10]").all()
    assert qual[qual.parametre == "attributeQP"].d_psnr_geo.abs().max() < 1e-9, \
        "attributeQP modifie le PSNR geometrie"

    # Borne haute de l'energie des sous-modules sans mesure : duree moyenne
    # mesuree x puissance maximale observee, rapportee au run complet.
    def borne_pct(noms):
        t_s = sum(un(couv, sous_module=n).duree_moy_ms for n in noms) / 1000.0
        e = t_s * dv.puissance_max_w
        return e, 100 * e / d16.energie_run_ref_j
    e_vides, p_vides = borne_pct(["occupancy_map_generation", "occupancy_video_generation"])
    e_trois, p_trois = borne_pct(["patch_packing", "occupancy_map_generation",
                                  "occupancy_video_generation"])

    k8 = un(enc, parametre="nnNormalEstimation", valeur=8)
    k32 = un(enc, parametre="nnNormalEstimation", valeur=32)
    k8d = un(dur, parametre="nnNormalEstimation", valeur=8)
    pg8 = un(etapes, parametre="nnNormalEstimation", valeur=8, sous_module="patch_generation")
    pg32 = un(etapes, parametre="nnNormalEstimation", valeur=32, sous_module="patch_generation")
    ge16 = un(etapes, parametre="geometryQP", valeur=16, sous_module="geometry_video_encoding_d0")
    ge32 = un(etapes, parametre="geometryQP", valeur=32, sous_module="geometry_video_encoding_d0")
    ae22 = un(etapes, parametre="attributeQP", valeur=22, sous_module="attribute_video_encoding_t0")
    ae42 = un(etapes, parametre="attributeQP", valeur=42, sous_module="attribute_video_encoding_t0")
    bpp_k8 = qual[(qual.parametre == "nnNormalEstimation") & (qual.valeur == 8)]
    dpsnr_k8 = max(bpp_k8.d_psnr_geo.abs().max(), bpp_k8.d_psnr_col.abs().max())
    qa22 = qual[(qual.parametre == "attributeQP") & (qual.valeur == 22)]
    qa42 = qual[(qual.parametre == "attributeQP") & (qual.valeur == 42)]
    it20 = un(dur, parametre="iterationCountRefineSegmentation", valeur=20)
    it20e = un(enc, parametre="iterationCountRefineSegmentation", valeur=20)
    assert it20.duree_pct - it20.ic95_duree > 0, "l'effet des iterations sur la duree n'est plus net"
    assert not bool(it20e.signif_holm), "les iterations ont maintenant un effet d'energie"
    # attributeQP = 42 : meme signe partout, mais IC « sequences » contenant 0
    a42 = un(enc, parametre="attributeQP", valeur=42)
    assert a42.variation_pct + a42.ic95_sequences > 0, "QP attribut 42 se generalise desormais"
    # Verdicts cites dans le texte : on les VERIFIE, on ne les suppose pas.
    def qv(e):
        return qual[(qual.parametre == e.parametre) & (qual.valeur == e.valeur)]
    assert verdict_txt(k8, qv(k8)) == "économie quasi gratuite"
    assert verdict_txt(un(enc, parametre="geometryQP", valeur=32),
                       qv(un(enc, parametre="geometryQP", valeur=32))) == \
        "économie payante (qualité en baisse)"
    assert verdict_txt(a42, qv(a42)) == "économie payante (qualité en baisse)"
    n_complets = int((couv.n_valides == couv.n_total).sum())
    assert n_complets == 7, "le nombre de sous-modules entierement mesures a change"
    t_enc_moy = float(np.mean([un(ref, sequence=q, sous_module="_encodeur7").duree_s
                               for q in C.SEQS]))
    packing_ms_longdress = 1000 * un(ref, sequence="longdress", sous_module="patch_packing").duree_s
    assert un(ref, sequence="longdress", sous_module="patch_packing").n_valides == 0
    e_packing = float(np.nanmean([un(ref, sequence=q, sous_module="patch_packing").energie_j
                                  for q in C.SEQS]))
    pk5 = un(etapes, parametre="iterationCountRefineSegmentation", valeur=5,
             sous_module="patch_packing")
    assert bool(pk5.signif_holm)
    # ---- courbes par parametre (cahier des charges de Mohamed) ----
    sy = {p: FCP.serie(r, p, "psnr_y") for p, _ in FCP.BALAYAGES}
    se = {p: FCP.serie(r, p, "energie") for p, _ in FCP.BALAYAGES}
    assert all((s.n == 5).all() and (s.ic95 == 0).all() for s in sy.values()), \
        "le PSNR Y n'est plus deterministe : le texte sur les barres nulles est faux"
    assert all((s.n == 5).all() and (s.ic95 > 0).all() for s in se.values())

    def amplitude_psnr(p):
        s, niv = sy[p], sorted(sy[p].valeur.unique())
        d = [s[(s.sequence == q) & (s.valeur == niv[-1])].moyenne.iloc[0]
             - s[(s.sequence == q) & (s.valeur == niv[0])].moyenne.iloc[0] for q in C.SEQS]
        return min(d), max(d), max(abs(x) for x in d)
    amp = {p: amplitude_psnr(p) for p, _ in FCP.BALAYAGES}
    assert (amp["attributeQP"][2] > amp["geometryQP"][2]
            > max(amp["nnNormalEstimation"][2], amp["iterationCountRefineSegmentation"][2])), \
        "l'ordre des parametres selon leur effet sur le PSNR Y a change"
    # Ecart entre la reference d'un balayage (5 executions) et la reference
    # mise en commun de l'annexe A (20 executions), en joules.
    ecart_ref_j = max(
        abs(un(se[p], sequence=q, valeur=B.BASE[p]).moyenne
            - un(cfg, parametre="reference", sequence=q).energie_enc_j)
        for p, _ in FCP.BALAYAGES for q in C.SEQS)
    d_y_k, d_g_k, d_b_k = FCP.ecart_k_iterations(cfg)
    PSNR_FIG = {p: f"../figures/courbes/psnr_y/psnr_y_{p}.png" for p, _ in FCP.BALAYAGES}
    ENER_FIG = {p: f"../figures/courbes/energie/energie_{p}.png" for p, _ in FCP.BALAYAGES}
    g32 = un(enc, parametre="geometryQP", valeur=32)
    qg32 = qual[(qual.parametre == "geometryQP") & (qual.valeur == 32)]
    PLANCHER_08_11_J = 0.904      # harness/run_tmc2_energy_modules_v2.py : PLANCHER_MESURE_J
    k32d = un(dur, parametre="nnNormalEstimation", valeur=32)
    ecart_qp_max = max(abs(un(enc, parametre=p, valeur=v).variation_pct
                           - un(dur, parametre=p, valeur=v).duree_pct)
                       for p, v in [("geometryQP", 16), ("geometryQP", 32),
                                    ("attributeQP", 22), ("attributeQP", 42)])
    assert ecart_qp_max < 1.0, "energie et duree divergent maintenant pour les QP"
    assert abs(k8.variation_pct) < abs(k8d.duree_pct) and abs(k32.variation_pct) < abs(k32d.duree_pct), \
        "l'energie ne bouge plus moins que le temps pour k"
    # Le binaire du lot du 14/11 : meme sha256 ? (affirme dans le texte)
    man14 = json.load(open(B.RACINE / "data" / "parameter_energy_sweep" / "manifest.json",
                           encoding="utf-8"))
    assert man14["encoder_sha256"] == man["encoder_sha256"], "le binaire a change entre les lots"
    assert dv.ic_mohamed_ecart_max < 1e-6, "nos IC ne reproduisent plus ceux de Mohamed"

    # ---------------- valeurs propres au texte simplifie ----------------
    ancien = pd.read_csv(C.ANCIEN_STAGE)
    ancien = ancien.assign(ms=ancien.stage_wall_ms,
                           j=(ancien.energy_after_uj - ancien.energy_before_uj) / 1e6)
    court_old = ancien[(ancien.ms > 0) & (ancien.ms < 20) & (ancien.j > 0)]
    med_court_old = float(np.median(court_old.j / (court_old.ms / 1000.0)))
    assert med_court_old > 120, "les etapes courtes du lot 09/11 ne depassent plus le plafond de 120 W"
    esp_sudo_min = float(esp[esp.lot != "15/11"].ecart_ms.min())
    esp_sudo_max = float(esp[esp.lot != "15/11"].ecart_ms.max())
    assert esp_sudo_min > 40
    gain_run_pct, gain_run_ic = d16.k8_run_complet_pct, d16.k8_run_complet_ic95
    bpp_min, bpp_max = bpp_k8.d_bpp_pct.min(), bpp_k8.d_bpp_pct.max()
    assert bpp_min > 0, "le debit baisse maintenant pour k = 8 : 'prix' a reformuler"
    re_pg = float(np.mean([un(ref, sequence=q, sous_module="patch_generation").energie_j
                           / un(ref, sequence=q, sous_module="_encodeur7").energie_j for q in C.SEQS]))
    SEC = "../figures/seizieme/"
    CRB = "../figures/courbes/"

    # ---- avant / maintenant : part des mesures d'energie valides, par etape ----
    avant = ancien[(ancien.case == "case3_lossy") & (ancien.rate_point == "ctc-r3")]
    part_avant = {st: 100.0 * float((g.measurement_status == "ok").mean())
                  for st, g in avant.groupby("stage_name")}
    assert set(part_avant) == set(couv.sous_module), "les etapes des deux lots ne correspondent plus"
    n_avant_ok = int(sum(1 for v in part_avant.values() if v >= 90))
    assert n_avant_ok == 4, "le nombre d'etapes entierement mesurees le 09/11 a change"
    # La limite affichee : le lot du 15/11 ne couvre QUE r3 ; celui du 09/11 couvrait sans perte et r1..r5.
    assert set(r.rate_point) == {"ctc-r3"}, "le lot du 15/11 couvre maintenant d'autres debits : limite a revoir"
    assert {"ctc-r1", "ctc-r2", "ctc-r3", "ctc-r4", "ctc-r5"} <= set(ancien.rate_point), \
        "le lot du 09/11 n'a plus les 5 debits"

    # ---- les 3 etapes les plus courtes : moyenne sur 60 a 240 encodages ----
    courtes = lire("suivi_complet_courtes")
    assert len(courtes) == 6 and (courtes.n >= 60).all()
    ecart_puissance = (courtes.puissance_w / dv.puissance_mediane_w - 1).abs()
    assert (ecart_puissance < 0.15).all(), \
        "la moyenne des etapes courtes implique une puissance eloignee de celle des etapes longues"
    assert courtes[courtes.sous_module == "occupancy_video_generation"].lectures_nulles_pct.iloc[0] > 20, \
        "l'etape de 1 ms n'a plus de lectures a zero : le texte sur le compteur est faux"
    ecart_max_pct = 100 * float(ecart_puissance.max())
    # Duree maximale d'une etape « courte » (patch_packing de soldier) : le texte cite 1 a CETTE valeur.
    plage_courtes_ms = float(courtes.duree_ms.max())
    assert 20 < plage_courtes_ms < 30 and courtes.duree_ms.min() < 1.5

    def courte(st, seq="toutes"):
        return un(courtes, sous_module=st, sequence=seq)

    def etat_maintenant(c):
        if c.n_valides == c.n_total:
            return "**mesurée**"
        if c.sous_module == "patch_packing":
            return (f"**partielle** par encodage (manque pour longdress, {fr(packing_ms_longdress, 1)} ms, sous le seuil de "
                    "10 ms) ; **moyenne** pour les 4 séquences, §2.4")
        x = courte(c.sous_module)
        return f"**moyenne seulement** : {fr(x.energie_j, 3)} ± {fr(x.ic95_j, 3)} J, §2.4"

    # ---- le 4e parametre (iterations) : effet sur SA propre etape ----
    it5s = un(etapes, parametre="iterationCountRefineSegmentation", valeur=5, sous_module="patch_generation")
    it20s = un(etapes, parametre="iterationCountRefineSegmentation", valeur=20, sous_module="patch_generation")
    it5e = un(enc, parametre="iterationCountRefineSegmentation", valeur=5)
    cout_it_s = d16.iter_cout_par_iteration_ms / 1000.0
    pg_duree = float(np.mean([un(ref, sequence=q, sous_module="patch_generation").duree_s for q in C.SEQS]))
    pred_it5 = -100 * 5 * cout_it_s / pg_duree           # -5 iterations
    pred_it20 = 100 * 10 * cout_it_s / pg_duree          # +10 iterations
    attendu_total20 = 100 * 10 * cout_it_s / t_enc_moy
    assert it5s.variation_pct < 0 < it20s.variation_pct, "les iterations ne vont plus dans le sens attendu"
    assert it5s.variation_pct + it5s.ic95 < 0 and it20s.variation_pct - it20s.ic95 > 0, \
        "l'IC non corrige des iterations contient maintenant 0 : texte a revoir"
    assert not it5s.signif_holm and not it20s.signif_holm, "les iterations sont maintenant certaines (Holm)"
    assert it5s.variation_pct - it5s.ic95 <= pred_it5 <= it5s.variation_pct + it5s.ic95, \
        "la prediction du modele sort de l'IC mesure (5 iterations)"
    assert it20s.variation_pct - it20s.ic95 <= pred_it20 <= it20s.variation_pct + it20s.ic95, \
        "la prediction du modele sort de l'IC mesure (20 iterations)"
    NIVEAUX = dict(FCP.BALAYAGES)

    # =================================================================
    # DOCUMENT PRINCIPAL : les trois questions du prof, rien d'autre
    # =================================================================
    P = []
    ajouter = P.append

    ajouter(f"""# Suivi du lundi 16 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

Ce suivi répond aux **trois questions du prof** :

1. **Q1** — Quel paramètre contrôle l'énergie ?
2. **Q2** — Comment réparer les graphes d'énergie vides (« Énergie non mesurable ») ?
3. **Q3** — Comment minimiser l'énergie ?

Données : **{len(r)} encodages** mesurés par Mohamed le 15/11 sur un AMD Ryzen 5 5600H (dossier
`data/repeated_energy_ci_v1/`).

## Comment lire ce document

- **Joule (J)** : l'énergie. Plus c'est bas, mieux c'est.
- **Référence** : les réglages normaux du codec (*k* = 16, QP géométrie 24, QP attribut 32, 10 itérations).
- **−5 %** : le réglage consomme 5 % **de moins** que la référence. **+5 %** : 5 % de plus.
- **IC 95 %** (la « marge d'erreur », écrite aussi ± ou entre crochets) : la vraie valeur est dans cet
  intervalle, avec 95 % de confiance. Si l'intervalle contient 0, on ne peut pas affirmer qu'il y a un effet.
- **Effet certain** (ou « net ») : la variation dépasse le bruit de mesure, après un test statistique corrigé
  pour les comparaisons multiples (test de Holm).
- **Chaque comparaison utilise la référence mesurée dans le même bloc**, quelques minutes avant ou après :
  l'ordinateur chauffe au fil des heures, et cela évite que la chauffe fausse le résultat.
- **Lot** : une série de mesures. Le « lot du 15/11 » est celui de ce suivi (les 240 encodages de Mohamed) ; le
  « lot du 09/11 » est celui de la semaine précédente.
- **PSNR** (en dB) : la qualité de l'image reconstruite, plus c'est haut mieux c'est.
  **Débit** : la taille du fichier compressé, en bits par point.

## En résumé

{tableau(["", "question du prof", "réponse", "chiffre clé"], [
        ["**Q1**", "Quel paramètre contrôle l'énergie ?",
         "Sur les **4 paramètres testés**, **3 contrôlent l'énergie** : le nombre de voisins **k**, le "
         "**QP géométrie** et le **QP attribut**. Chacun ne change qu'une seule étape du codec. "
         "Le 4e, les itérations, agit dans le bon sens mais trop peu pour être confirmé.",
         f"*k* = 32 : **{fr(pg32.variation_pct, 1, True)} %** sur la génération des patches"],
        ["**Q2**", "Comment réparer les graphes vides ?",
         "Le défaut venait de l'outil de mesure, pas du codec. Avec la lecture directe du compteur, "
         f"**{n_complets} étapes sur 10** sont mesurées à chaque encodage. Les 3 plus courtes (1 à {fr(plage_courtes_ms, 0)} ms) ont "
         "une énergie **moyenne** fiable sur 240 encodages : les 10 étapes ont maintenant une valeur.",
         f"coût fixe de la mesure : ~0,9 J avant, **{pm(dv.plancher_j, dv.plancher_ic95, 3, True)} J** maintenant"],
        ["**Q3**", "Comment minimiser l'énergie ?",
         "Passer **k de 16 à 8** : sans effet notable sur la qualité.",
         f"**{fr(k8.variation_pct, 2, True)} %** d'énergie, IC 95 % entre séquences **{borne(k8.variation_pct, k8.ic95_sequences, 2)}** ; "
         f"débit {fr(bpp_k8.d_bpp_pct.mean(), 1, True)} %"],
    ])}

---

## Q1 — Quel paramètre contrôle l'énergie ?

**Réponse : sur les 4 paramètres testés, 3 contrôlent l'énergie.** Le nombre de voisins **k**
(`nnNormalEstimation`), le **QP géométrie** (`geometryQP`) et le **QP attribut** (`attributeQP`). Chacun ne
change l'énergie que d'**une seule étape** du codec : c'est ce qui prouve qu'il la contrôle. Le 4e paramètre, le
nombre d'itérations de raffinement (`iterationCountRefineSegmentation`), agit dans le bon sens mais
**trop peu pour être confirmé** (§1.5).

Les quatre paramètres testés (choisis par Mohamed) :

{tableau(["paramètre", "valeurs testées", "référence", "étape visée", "contrôle l'énergie ?"], [
        ["`iterationCountRefineSegmentation` (itérations de raffinement)", ", ".join(str(v) for v in NIVEAUX["iterationCountRefineSegmentation"]),
         B.BASE["iterationCountRefineSegmentation"], "génération des patches",
         f"**faiblement** : {fr(it5s.variation_pct, 1, True)} % / {fr(it20s.variation_pct, 1, True)} % sur son étape, non confirmé"],
        ["`nnNormalEstimation` (voisins *k*)", ", ".join(str(v) for v in NIVEAUX["nnNormalEstimation"]),
         B.BASE["nnNormalEstimation"], "génération des patches",
         f"**oui** : {fr(pg8.variation_pct, 1, True)} % / {fr(pg32.variation_pct, 1, True)} % sur son étape"],
        ["`geometryQP`", ", ".join(str(v) for v in NIVEAUX["geometryQP"]), B.BASE["geometryQP"],
         "encodage de la géométrie",
         f"**oui** : {fr(ge16.variation_pct, 1, True)} % / {fr(ge32.variation_pct, 1, True)} % sur son étape"],
        ["`attributeQP`", ", ".join(str(v) for v in NIVEAUX["attributeQP"]), B.BASE["attributeQP"],
         "encodage de l'attribut (la couleur)",
         f"**oui** : {fr(ae22.variation_pct, 1, True)} % / {fr(ae42.variation_pct, 1, True)} % sur son étape"],
    ])}

### 1.1 Quel réglage change quelle étape ?

![Chaque réglage ne change que son étape]({SEC}q1_carte.png)

Chaque ligne est un réglage testé, chaque colonne une étape du codec. Le chiffre est la variation
d'énergie de l'étape, en %. Un **cadre noir** marque un effet certain. **Une case sans cadre ne veut pas
dire « zéro »** : l'effet est trop petit pour être confirmé.

{tableau(["réglage", "étape qui réagit", "variation d'énergie de l'étape (IC 95 %)"], [
        ["voisins *k*", "génération des patches",
         f"k = 8 : **{fr(pg8.variation_pct, 1, True)} %** {borne(pg8.variation_pct, pg8.ic95)} · "
         f"k = 32 : **{fr(pg32.variation_pct, 1, True)} %** {borne(pg32.variation_pct, pg32.ic95)}"],
        ["QP géométrie", "encodage de la géométrie",
         f"QP 16 : **{fr(ge16.variation_pct, 1, True)} %** {borne(ge16.variation_pct, ge16.ic95)} · "
         f"QP 32 : **{fr(ge32.variation_pct, 1, True)} %** {borne(ge32.variation_pct, ge32.ic95)}"],
        ["QP attribut", "encodage de l'attribut (la couleur)",
         f"QP 22 : **{fr(ae22.variation_pct, 1, True)} %** {borne(ae22.variation_pct, ae22.ic95)} · "
         f"QP 42 : **{fr(ae42.variation_pct, 1, True)} %** {borne(ae42.variation_pct, ae42.ic95)}"],
        ["itérations", "génération des patches (sens attendu)",
         f"5 : **{fr(it5s.variation_pct, 1, True)} %** {borne(it5s.variation_pct, it5s.ic95)} · "
         f"20 : **{fr(it20s.variation_pct, 1, True)} %** {borne(it20s.variation_pct, it20s.ic95)} "
         "(pas de cadre : non confirmé, voir §1.5)"],
    ])}

La reconstruction réagit aussi au QP géométrie 32 ({fr(un(etapes, parametre='geometryQP', valeur=32, sous_module='point_cloud_reconstruction').variation_pct, 1, True)} %).
Les autres cases sont trop petites pour être confirmées. (Le placement des patches, `patch_packing`, bouge de {fr(pk5.variation_pct, 1, True)} % à 5 itérations, mais il ne
consomme que {fr(e_packing, 2)} J : sans importance.)

### 1.2 Plus on tourne le bouton, plus l'énergie change

![L'énergie suit le réglage]({SEC}q1_dose.png)

Ici c'est l'énergie **totale** de l'encodeur (toutes les étapes ensemble). Elle varie moins que l'étape qui réagit
(§1.1), car chaque étape n'est qu'une partie du total : par exemple k = 8 donne {fr(pg8.variation_pct, 1, True)} % sur la génération
des patches, mais {fr(k8.variation_pct, 1, True)} % sur le total.

- **Voisins *k* :** plus de voisins, plus d'énergie ({fr(k32.variation_pct, 1, True)} % à k = 32, {fr(k8.variation_pct, 1, True)} % à k = 8).
- **QP :** un QP plus petit donne une image plus fine et coûte plus d'énergie. QP géométrie 16 : {fr(un(enc, parametre='geometryQP', valeur=16).variation_pct, 1, True)} % ;
  QP attribut 22 : {fr(un(enc, parametre='attributeQP', valeur=22).variation_pct, 1, True)} %.
- **Itérations :** la courbe est presque plate sur l'énergie totale ({fr(it5e.variation_pct, 1, True)} % à 5,
  {fr(it20e.variation_pct, 1, True)} % à 20, dans la marge d'erreur). L'effet existe sur leur étape : voir §1.5.

### 1.3 Même sens sur chaque séquence

![Effet sur chacune des 4 séquences]({SEC}q1_par_sequence.png)

**Lecture :** chaque forme est une séquence (rond : longdress, carré : loot, triangle : redandblack, losange :
soldier). Le **nombre** à côté d'une forme est la variation d'énergie de cette séquence, en %. La barre est sa marge
d'erreur. La **moyenne des 4** est écrite sous le nom du réglage. Si les 4 formes sont du même côté du pointillé (0),
l'effet va dans le même sens sur toutes les séquences.

Sur les 4 séquences, les **{dv.reglages_actifs:.0f} réglages actifs vont tous dans le même sens** ({dv.reglages_meme_signe:.0f} sur
{dv.reglages_actifs:.0f}) ; seule l'ampleur change. Pris séquence par séquence, avec 5 comparaisons seulement, {dv.cellules_seq_hors_zero:.0f} cas
sur {dv.cellules_seq_total:.0f} sont nets : c'est le prix de la petite taille d'échantillon, pas une absence d'effet.

**Une réserve :** QP attribut 42 ({fr(a42.variation_pct, 1, True)} %) dépasse le bruit de mesure, mais pas la différence
entre séquences (son IC sur les 4 séquences, {borne(a42.variation_pct, a42.ic95_sequences, 2)}, contient 0).

### 1.4 L'énergie en joules, réglage par réglage

Une courbe par séquence. Chaque point porte sa valeur en joules ; la barre est la marge d'erreur
(IC 95 %, 5 encodages par point). Chaque courbe n'utilise que les encodages où **seul ce réglage change**.

![Énergie de l'encodeur selon le nombre de voisins k]({CRB}energie/energie_nnNormalEstimation.png)

![Énergie de l'encodeur selon le QP géométrie]({CRB}energie/energie_geometryQP.png)

![Énergie de l'encodeur selon le QP attribut]({CRB}energie/energie_attributeQP.png)

![Énergie de l'encodeur selon le nombre d'itérations]({CRB}energie/energie_iterationCountRefineSegmentation.png)

### 1.5 Le quatrième paramètre : les itérations de raffinement

Les itérations **agissent sur la bonne étape, dans le bon sens, mais faiblement** :

- **Sur la génération des patches :** {fr(it5s.variation_pct, 1, True)} % à 5 itérations (IC {borne(it5s.variation_pct, it5s.ic95)}) et
  {fr(it20s.variation_pct, 1, True)} % à 20 itérations (IC {borne(it20s.variation_pct, it20s.ic95)}). Les deux intervalles excluent 0.
- **C'est ce que prévoit le coût mesuré :** une itération coûte {fr(d16.iter_cout_par_iteration_ms, 0)} ms, ce qui donne
  {fr(pred_it5, 1, True)} % à 5 itérations et {fr(pred_it20, 1, True)} % à 20. Les mesures tombent dans ces prévisions.
- **Mais ce n'est pas « certain » au sens strict :** le test corrigé pour les {len(etapes)} comparaisons ne le confirme pas
  ({pfmt(it5s.p_holm)} et {pfmt(it20s.p_holm)}). Ce test est volontairement très prudent.
- **Sur l'énergie totale de l'encodeur**, l'effet est dilué (cette étape pèse {fr(100 * re_pg, 0)} % de l'encodeur) : environ
  {fr(attendu_total20, 1, True)} % à 20 itérations, sous la marge d'erreur de la mesure (±{fr(it20e.ic95_bruit, 1)} %). On ne le voit pas.
- **Le temps de calcul, lui, le voit :** {fr(it20.duree_pct, 1, True)} % à 20 itérations (IC {borne(it20.duree_pct, it20.ic95_duree)}).

**Conclusion :** les itérations sont un bouton **faible** : au plus quelques % de leur étape, 1 à 2 % du total.
Pour le confirmer, il faut plus de répétitions ou une valeur plus éloignée (la valeur CTC est 50).

### 1.6 Les deux QP sont deux boutons séparés

![PSNR de la géométrie selon le QP attribut]({CRB}psnr_geo/psnr_geo_attributeQP.png)

Quand on change le QP attribut, le PSNR de la **géométrie** ne bouge pas du tout (0,000 dB d'écart sur les
4 séquences), alors que le PSNR de la **couleur** change de {fz(qa22.d_psnr_col.min())} à {fz(qa22.d_psnr_col.max())} dB (QP 22) et de
{fz(qa42.d_psnr_col.min())} à {fz(qa42.d_psnr_col.max())} dB (QP 42). Le QP attribut n'agit donc que sur la couleur : ce sont bien deux leviers
indépendants.

---

## Q2 — Comment réparer les graphes d'énergie vides ?

**Réponse : le défaut venait de l'outil de mesure, pas du codec, et il est réparé pour la configuration
mesurée (avec perte, r3).** Avec la lecture
directe du compteur, **{n_complets} étapes sur 10 sont mesurées à chaque encodage**. Les 3 autres sont trop courtes
(1 à {fr(plage_courtes_ms, 0)} ms) pour qu'une lecture isolée soit fiable : on en donne la **moyenne sur 240 encodages**, qui, elle, est
fiable (§2.4). Les 10 étapes ont donc une valeur d'énergie. Ces 3 étapes pèsent **ensemble au plus {fr(p_trois, 3)} %**
de l'énergie totale.

### 2.1 Pourquoi les graphes étaient vides

Pour lire l'énergie, l'ancien script interrogeait le compteur du processeur (RAPL) avec la commande
`sudo cat`. **Chaque lecture prenait de {fr(esp_sudo_min / 2, 0)} à {fr(esp_sudo_max / 2, 0)} ms** (deux lectures par étape).
Or les étapes courtes durent de 1 à {fr(plage_courtes_ms, 0)} ms : les lectures
s'empilaient, et chaque étape recevait environ 1 joule d'instrument au lieu de sa vraie énergie. Les valeurs
étaient absurdes (en médiane **{fr(med_court_old, 0)} W** pour les étapes de moins de 20 ms, sur un processeur de 45 W),
donc le script les écartait. D'où les cases « Énergie non mesurable ».

![Avant : énergie fausse sur les étapes courtes. Après : environ 10 W]({SEC}q2_plancher.png)

**Un test simple le prouve :** l'écart de temps entre deux lignes consécutives d'un encodage. Avec la lecture
directe, il est égal à la durée de l'étape. Avec `sudo`, il vaut toujours {fr(esp_sudo_min, 0)} à {fr(esp_sudo_max, 0)} ms, quelle que soit l'étape.

{tableau(["étape", "durée réelle", "écart entre lignes, 08/11 (sudo)", "09/11 (sudo)", "15/11 (lecture directe)"],
         [[n_fr,
           f"{fr(un(esp, lot='15/11', sous_module=n).duree_ms, 1)} ms",
           f"{fr(un(esp, lot='08/11', sous_module=n).ecart_ms, 1)} ms",
           f"{fr(un(esp, lot='09/11', sous_module=n).ecart_ms, 1)} ms",
           f"**{fr(un(esp, lot='15/11', sous_module=n).ecart_ms, 1)} ms**"]
          for n, n_fr in [(c_, etiq_etape(c_)) for c_ in ("patch_packing", "occupancy_map_generation",
                                                            "occupancy_video_generation")]])}

### 2.2 Ce qu'on a changé

- **Lecture directe** du fichier du compteur (sans `sudo`), par un thread qui lit en continu.
- **240 encodages en 5 blocs, dans un ordre aléatoire**, avec {man['args']['cooldown']:.0f} s de refroidissement entre deux encodages.
- **Chaque variante est comparée à la référence de son bloc.**
- **Contrôles :** les {dv.logs_lus:.0f} journaux de l'encodeur contiennent exactement les réglages prévus ({dv.logs_ecarts_total:.0f} écart) ;
  nous avons recalculé les {dv.ic_mohamed_cellules:.0f} intervalles de confiance de Mohamed par une autre voie : ils sont exacts.

**Le test de réussite :** on trace l'énergie mesurée en fonction de la durée de l'étape. Si la mesure est juste, la
droite passe par zéro : une étape de durée nulle consomme zéro. Sur les {dv.plancher_n:.0f} mesures de moins de 100 ms,
elle passe à **{pm(dv.plancher_j, dv.plancher_ic95, 3, True)} J**, c'est-à-dire zéro. L'ancien lot avait un coût fixe
d'environ 0,9 J par étape : il a disparu.

### 2.3 Résultat : les panneaux sont remplis (avec perte, r3)

![Où va l'énergie, étape par étape, pour chaque séquence]({SEC}q2_ou_va_energie.png)

Le graphique montre **les 10 étapes**, avec les mêmes noms que le tableau ci-dessous. Les 3 étapes marquées d'une étoile
(placement des patches, carte d'occupation, image d'occupation) sont hachurées : elles sont si courtes que leur barre est
invisible à cette échelle (0,01 à 0,3 J contre plus de 100 J), on lit donc leur valeur à côté.

**Avant / maintenant, étape par étape** (même configuration : avec perte, r3). La colonne « valides » est la part des
mesures d'énergie utilisables :

{tableau(["étape", "durée moyenne", "avant (09/11) : valides", "maintenant (15/11) : valides", "état maintenant"],
         [[etiq_etape(c.sous_module),
           (fr(c.duree_moy_ms / 1000, 2) + " s") if c.duree_moy_ms >= 1000 else (fr(c.duree_moy_ms, 1) + " ms"),
           f"{fr(part_avant[c.sous_module], 0)} %",
           f"**{fr(100 * c.n_valides / c.n_total, 0)} %** ({c.n_valides}/{c.n_total})",
           etat_maintenant(c)]
          for _, c in couv.iterrows()])}

Avant : **{n_avant_ok} étapes sur 10** avaient une énergie. Maintenant : **{n_complets} sur 10 par encodage**, et les
3 autres **en moyenne** : les 10 étapes ont une valeur.

**Une limite :** seule la configuration **avec perte r3** a été re-mesurée avec la lecture directe. Les autres panneaux
du 09/11 (sans perte, débits r1, r2, r4, r5) sont encore à refaire avec le même script.

### 2.4 Les 3 étapes les plus courtes : on mesure leur moyenne

![Le compteur d'énergie n'avance que toutes les 0,96 ms]({SEC}q2_compteur.png)

**Comment lire ce graphique :** le compteur ressemble à un compteur de taxi qui ne se met à jour qu'une fois toutes les
{fr(d16.tau_compteur_ms, 2)} ms. La **ligne bleue** est la prédiction : plus la fenêtre de mesure est courte, plus le compteur a de
chances de n'avoir pas bougé. Une fenêtre de {fr(d16.tau_compteur_ms / 2, 2)} ms (la moitié de la période) donne environ 50 % de lectures à zéro ;
à partir de {fr(d16.tau_compteur_ms, 2)} ms, il n'y en a plus. Les **points rouges** sont nos mesures (n = nombre de lectures) : ils
suivent la ligne, ce qui confirme la période.

Le compteur ne se met à jour que toutes les **{fr(d16.tau_compteur_ms, 2)} ms** (IC 95 % : de {fr(d16.tau_ic_bas_ms, 2)} à {fr(d16.tau_ic_haut_ms, 2)} ms).
Une étape de 1 ms voit donc parfois zéro mise à jour : {fr(courte('occupancy_video_generation').lectures_nulles_pct, 0)} % de ses lectures valent exactement 0.
Ce n'est pas un défaut du script : c'est la résolution du matériel.

**Une lecture isolée n'est donc pas fiable, mais la moyenne de nombreuses lectures l'est.** L'arrondi du compteur se
compense d'un encodage à l'autre, à condition de **garder les zéros**. Le contrôle : la puissance que cette moyenne
implique doit être celle des étapes longues ({fr(dv.puissance_mediane_w, 1)} W).

{tableau(["étape", "durée", "lectures à zéro", "énergie moyenne ± IC 95 %", "puissance impliquée"],
         [[(f"{etiq_etape(c.sous_module)}, {c.sequence}" if c.sous_module == "patch_packing"
            else etiq_etape(c.sous_module)),
           f"{fr(c.duree_ms, 1)} ms", f"{fr(c.lectures_nulles_pct, 0)} %",
           f"**{fr(c.energie_j, 3)} ± {fr(c.ic95_j, 3)} J** ({c.n:.0f} encodages)",
           f"{fr(c.puissance_w, 1)} W ({fr(100 * (c.puissance_w / dv.puissance_mediane_w - 1), 0, True)} %)"]
          for _, c in courtes.iterrows()])}

**À retenir :** ces 3 valeurs sont des **moyennes sur 60 à 240 encodages**, pas des mesures encodage par encodage. Elles
sont à environ ±{fr(ecart_max_pct, 0)} % près de la puissance des étapes longues (`occupancy_map` est la plus éloignée).
Ces 3 étapes pèsent au plus {fr(p_trois, 3)} % du total : aucune conclusion ne dépend d'elles.

### 2.5 Les anciennes mesures ne sont plus comparables en joules

![Mêmes réglages, mêmes durées, énergies différentes entre les deux lots]({SEC}q2_deux_lots.png)

Sur la même configuration, **les durées concordent** (écart d'au plus {fr(lots.ecart_duree_pct.abs().max(), 1)} %) mais
**l'énergie du lot du 09/11 s'écarte de celle du 15/11 de {fr(lots.ecart_energie_pct.min(), 0, True)} % à {fr(lots.ecart_energie_pct.max(), 0, True)} %**
selon l'étape. La cause n'est pas établie. **Règle :** les joules viennent du seul lot du 15/11 ; les conclusions
relatives du 09/11 (quelle étape pèse le plus) restent valables.

---

## Q3 — Comment minimiser l'énergie ?

**Réponse : passer *k* de 16 à 8.** L'énergie de l'encodeur baisse de **{fr(-k8.variation_pct, 2)} %** (IC 95 %
entre séquences {borne(k8.variation_pct, k8.ic95_sequences, 2)}) sans effet notable sur la qualité : au plus {fr(dpsnr_k8, 3)} dB d'écart de PSNR. **Le prix :**
{fr(bpp_k8.d_bpp_pct.mean(), 1, True)} % de débit en plus (de {fr(bpp_min, 2, True)} à {fr(bpp_max, 2, True)} % selon la séquence). Sur un encodage complet, qui
inclut {fr(part_hors, 0)} % de travail non mesuré (lecture du fichier, calcul du PSNR), le gain est de
{fr(-gain_run_pct, 2)} % ± {fr(gain_run_ic, 2)}.

### 3.1 Les 8 réglages testés

![Variation d'énergie de chaque réglage, colorée par verdict]({SEC}q3_economie.png)

{tableau(["réglage", "énergie", "PSNR géométrie (dB)", "PSNR couleur (dB)", "débit", "verdict"],
         [[NOM_REGLAGE_TXT[(e.parametre, int(e.valeur))], f"{fr(e.variation_pct, 2, True)} %",
           fz(qv(e).d_psnr_geo.mean()), fz(qv(e).d_psnr_col.mean()),
           f"{fr(qv(e).d_bpp_pct.mean(), 1, True)} %",
           "**" + verdict_txt(e, qv(e)) + "**"]
          for _, e in enc.iterrows()])}

- **Économie quasi gratuite :** l'énergie baisse et le PSNR ne bouge pas de plus de 0,1 dB sur aucune séquence.
- **Économie payante :** l'énergie baisse mais la qualité aussi. Les QP ne sont pas des optimisations : ils
  déplacent le point le long de la courbe débit-qualité.
- **Surcoût :** l'énergie monte. **Non détecté :** l'écart sur l'énergie totale reste dans la marge d'erreur
  (c'est le cas des itérations, dont l'effet sur leur propre étape est décrit au §1.5).

### 3.2 Pourquoi *k* marche, et pas les itérations

![Durée de la génération des patches selon k]({SEC}q3_mecanisme_k.png)

![Durée de la génération des patches selon les itérations]({SEC}q3_mecanisme_iterations.png)

- **Chaque voisin coûte {fr(d16.nn_cout_par_voisin_ms, 0)} ms** à la génération des patches : à k = 16, la recherche des voisins fait
  {fr(d16.nn_part_patchgen_pct, 0)} % de l'étape, et cette étape pèse {fr(100 * re_pg, 0)} % de l'encodeur. Passer à k = 8 retire la moitié de ce travail.
- **Chaque itération ne coûte que {fr(d16.iter_cout_par_iteration_ms, 0)} ms** : les 10 itérations de la référence font {fr(d16.iter_part_patchgen_pct, 0)} % de l'étape. C'est trop peu
  pour que l'énergie bouge de façon visible. Le **temps** le voit pourtant : {fr(it20.duree_pct, 1, True)} % à 20 itérations
  (IC {borne(it20.duree_pct, it20.ic95_duree)}), car il est mesuré {fr(dv.bruit_enc_pct / dv.bruit_temps_pct, 0)} fois plus précisément que l'énergie.
- **L'énergie suit le temps de calcul.** Pour k = 8, la durée baisse de {fr(-k8d.duree_pct, 1)} % et l'énergie de {fr(-k8.variation_pct, 1)} % :
  les deux varient dans le même sens, mais la puissance n'est pas parfaitement constante.

### 3.3 La qualité ne bouge pas quand on baisse k

Quatre courbes du **PSNR Y** (la luminosité de l'image), une par paramètre, une courbe par séquence. Chaque
point porte sa valeur. **Les barres d'erreur sont de largeur nulle** : l'encodeur donne exactement le même
résultat à chaque répétition (on dit qu'il est *déterministe*), il n'y a donc rien à moyenner.

![PSNR Y selon le nombre de voisins k]({CRB}psnr_y/psnr_y_nnNormalEstimation.png)

![PSNR Y selon le QP géométrie]({CRB}psnr_y/psnr_y_geometryQP.png)

![PSNR Y selon le QP attribut]({CRB}psnr_y/psnr_y_attributeQP.png)

![PSNR Y selon le nombre d'itérations]({CRB}psnr_y/psnr_y_iterationCountRefineSegmentation.png)

{tableau(["paramètre", "valeurs", "variation du PSNR Y, de la plus petite à la plus grande valeur"],
         [[f"`{p}`", " → ".join(str(v) for v in niv),
           f"**{fz(amp[p][0])} à {fz(amp[p][1])} dB** selon la séquence"]
          for p, niv in FCP.BALAYAGES])}

Le QP attribut est le bouton de la couleur (de {fz(amp['attributeQP'][0])} à {fz(amp['attributeQP'][1])} dB), puis le QP géométrie.
Attention : le QP géométrie agit surtout sur le PSNR de la **géométrie** ({fz(qg32.d_psnr_geo.mean())} dB à QP 32, voir le
tableau du §3.1), pas sur le PSNR Y qui mesure la luminosité.
**Le nombre de voisins *k* et les itérations ne déplacent presque pas la qualité** : passer à k = 8 est quasi
gratuit en qualité (il coûte seulement {fr(bpp_k8.d_bpp_pct.mean(), 1)} % de débit).

### 3.4 Et ensuite ? Pour minimiser davantage

Quatre mesures à faire **avec les scripts de Mohamed**, par simple changement de configuration :

{tableau(["", "mesure", "pourquoi", "coût"], [
        ["1", "*k* = 4, 6, 8, 12, 16", "trouver où le gain d'énergie commence à coûter de la qualité", "environ 100 encodages, 4,5 h"],
        ["2", "nombre de threads (fils d'exécution) : 1, 2, 4, 6, 12", "le seul levier qui peut séparer l'énergie du temps de calcul", "environ 100 encodages, 4,5 h"],
        ["3", "réglages de l'encodeur vidéo HM (`RDOQ`, `MaxPartitionDepth`, `SAO`, `TransformSkip`)",
         f"les deux encodeurs HM pèsent **{fr(part_hm, 0)} %** de l'énergie de l'encodeur et aucun de leurs réglages n'a été testé",
         "environ 100 à 150 encodages"],
        ["4", "itérations : 5, 10, 20 et 50 (valeur CTC), avec plus de répétitions",
         "confirmer ou écarter le 4e paramètre, aujourd'hui seulement probable", "environ 40 à 80 encodages"],
    ])}

**À décider avec le prof :**

1. Le gain de {fr(k8.variation_pct, 1, True)} % sans perte de qualité suffit-il, ou faut-il chercher plus loin (*k* < 8, réglages HM) ?
2. Faut-il tester le nombre de threads ?
3. Des comparaisons relatives sur une seule machine, sans wattmètre externe, suffisent-elles pour l'article ?

### 3.5 Pourquoi on peut se fier à ces chiffres

- **{len(r)} encodages**, 20 par séquence pour la référence ; chaque variante est comparée à la référence de son bloc.
- **Deux sortes d'intervalles :** le premier (20 comparaisons) dit si l'effet dépasse le bruit de mesure ; le second (4
  séquences) dit si l'effet se retrouve d'une séquence à l'autre. Pour *k* = 8, les deux excluent 0.
- **La chauffe de l'ordinateur est contrôlée :** dérive mesurée de {fr(dv.derive_run_pct_h, 2, True)} %/h ± {fr(dv.derive_run_ic95, 2)} sur {fr(dv.duree_lot_h, 1)} h (non significative).
- **Ce n'est pas une mesure absolue :** il n'y a pas de wattmètre externe. Ce sont des comparaisons *relatives*
  entre réglages sur une machine, une image par séquence. Les classements se généralisent, pas les joules exacts.
""")

    # =================================================================
    # ANNEXES : tout ce qui n'est pas une question du prof
    # =================================================================
    A = []
    annexe = A.append
    annexe(f"""# Annexes du suivi du 16 novembre 2026

Ce fichier contient ce qui **n'est pas** une des trois questions du prof : tableaux de valeurs,
rappel de la semaine précédente, détails statistiques, limites. Le suivi lui-même est
`SUIVI_COMPLET_16_11_2026`.

## A. Valeurs absolues de toutes les configurations

Énergie de l'encodeur en joules, moyenne ± IC 95 % (20 exécutions pour la référence, 5 sinon).

{tabs_cfg(cfg, "energie_enc_j", "ic95_j", 0, True)}

PSNR géométrie / PSNR couleur Y (dB), identiques d'une répétition à l'autre.

{tabs_cfg(cfg, "psnr", None, 2, False)}

Débit (bits par point), identique d'une répétition à l'autre.

{tabs_cfg(cfg, "bpp", None, 3, False)}

## B. Effet de chaque réglage séquence par séquence

Variation d'énergie de l'encodeur (%), IC 95 % sur 5 paires. **Gras** : l'IC exclut 0.

{tableau(["réglage"] + C.SEQS,
         [[acc(et)] + [
             (lambda x: ("**" if (x.energie_pct - x.ic95_energie > 0 or x.energie_pct + x.ic95_energie < 0) else "")
              + f"{fr(x.energie_pct, 1, True)} ± {fr(x.ic95_energie, 1)}"
              + ("**" if (x.energie_pct - x.ic95_energie > 0 or x.energie_pct + x.ic95_energie < 0) else ""))(
                 un(eseq, etiquette=et, sequence=q)) for q in C.SEQS]
          for et in list(dict.fromkeys(eseq.etiquette))])}

## C. Énergie et durée de l'encodeur, réglage par réglage

{tableau(["réglage", "énergie encodeur", "durée encodeur", "IC 95 % séquences (énergie)", "Holm"],
         [[acc(e.etiquette),
           f"**{fr(e.variation_pct, 2, True)} %** {borne(e.variation_pct, e.ic95_bruit, 2)}",
           f"{fr(un(dur, parametre=e.parametre, valeur=e.valeur).duree_pct, 2, True)} % "
           f"{borne(un(dur, parametre=e.parametre, valeur=e.valeur).duree_pct, un(dur, parametre=e.parametre, valeur=e.valeur).ic95_duree, 2)}",
           borne(e.variation_pct, e.ic95_sequences, 2),
           ("significatif" if e.signif_holm else "non significatif") + f" ({pfmt(e.p_holm)})"]
          for _, e in enc.iterrows()])}

Holm : correction pour les tests multiples ; {int(enc.signif_holm.sum())} réglages sur 8 restent significatifs.
L'énergie d'une étape varie de la même façon que son temps, mais le temps est {fr(dv.bruit_enc_pct / dv.bruit_temps_pct, 0)} fois plus précis
(bruit {fr(dv.bruit_temps_pct, 2)} % contre {fr(dv.bruit_enc_pct, 1)} %).

## D. Comparaison détaillée des deux lots (09/11 et 15/11)

{tableau(["étape", "durée 09/11 → 15/11", "écart de durée", "énergie 09/11 → 15/11", "écart d'énergie (IC 95 % séquences)", "puissance 09/11 → 15/11"],
         [[f"`{l.sous_module}`",
           f"{fr(l.duree_09_s, 2)} → {fr(l.duree_15_s, 2)} s",
           f"{fr(l.ecart_duree_pct, 1, True)} %",
           f"{fr(l.energie_09_j, 1)} → {fr(l.energie_15_j, 1)} J",
           f"**{fr(l.ecart_energie_pct, 1, True)} %** {borne(l.ecart_energie_pct, l.ic95_energie)}",
           f"{fr(l.puissance_09_w, 1)} → {fr(l.puissance_15_w, 1)} W"]
          for _, l in lots.iterrows()])}

Trois séquences à configuration identique. Le signe de l'écart change selon l'étape : ce n'est pas un simple
décalage de puissance. Le coût d'instrument d'une lecture sudo (~0,9 J) ne l'explique pas
({fr(PLANCHER_08_11_J / lots.energie_15_j.iloc[0] * 100, 1)} % de la génération des patches). Pistes : état thermique ou gouverneur de fréquence, binaire
différent (aucun sha256 enregistré pour le 09/11), activité de fond. Dans le lot du 09/11, `longdress` tournait
à **50 itérations** (valeur de son cfg CTC), les trois autres à 10 ; c'est pourquoi la comparaison exclut longdress.
Le binaire du 15/11 est identique à celui du 14/11 (même sha256 : `{man['encoder_sha256'][:12]}…`).

## E. Rappel de la semaine du 09/11

Recalculé depuis `data/final_energy_mapping_v2/`. Chaque exécution y est enregistrée deux fois : {int(sem1.n_executions.iloc[0])} exécutions
sans perte donnent {int(sem1.n_mesures.iloc[0])} mesures, {int(sem1.n_executions.iloc[3])} exécutions avec perte donnent {int(sem1.n_mesures.iloc[3])} mesures. Les IC sont calculés sur
les mesures et sont donc un peu trop étroits.

{tableau(["mode", "étape", "durée", "énergie ± IC 95 %", "n"],
         [[x["mode"], f"`{x.sous_module}`", f"{fr(x.duree_s, 2)} s", f"{pm(x.energie_j, x.ic95_j)} J", int(x.n_mesures)]
          for _, x in sem1.iterrows()])}

Conclusions relatives qui restent valables : de sans perte à avec perte, l'énergie de `attribute_encoding` varie de
**{fr(100 * (un(sem1, mode='avec perte', sous_module='attribute_video_encoding_t0').energie_j / un(sem1, mode='sans perte', sous_module='attribute_video_encoding_t0').energie_j - 1), 0, True)} %** et celle de
`geometry_encoding` de **{fr(100 * (un(sem1, mode='avec perte', sous_module='geometry_video_encoding_d0').energie_j / un(sem1, mode='sans perte', sous_module='geometry_video_encoding_d0').energie_j - 1), 0, True)} %** ;
`patch_generation` a la même durée dans les deux modes et devient le premier poste en avec perte.

## F. Fiabilité statistique, en détail

- **Bruit d'exécution à exécution :** {fr(dv.bruit_run_pct, 1)} % sur l'énergie du run, {fr(dv.bruit_enc_pct, 1)} % sur celle de l'encodeur,
  **{fr(dv.bruit_temps_pct, 2)} % sur le temps**.
- **Dérive sur {fr(dv.duree_lot_h, 1)} h :** énergie du run {fr(dv.derive_run_pct_h, 2, True)} %/h ± {fr(dv.derive_run_ic95, 2)} ({pfmt(dv.derive_run_p)}) ;
  le temps montre une très légère dérive ({fr(dv.derive_temps_pct_h, 3, True)} %/h ± {fr(dv.derive_temps_ic95, 3)}, {pfmt(dv.derive_temps_p)}), sans
  conséquence pour des comparaisons appariées.
- **Qualité déterministe :** vérifié sur les {len(cfg)} lignes de `suivi_complet_configs.csv`.
- **Énergie et temps :** sur toutes les mesures valides, R² = {fr(dv.r2_energie_duree, 2)} entre énergie et durée.
- **Correction du 14/11 :** le lot à 1 répétition annonçait −4,0 % pour k = 8 ; avec 5 répétitions et la somme de
  l'encodeur : **{fr(k8.variation_pct, 2, True)} %**, avec un IC.
- **Cartes et tests :** {len(etapes)} cases étape × réglage testées, {int(etapes.signif_holm.sum())} significatives après correction de Holm.

## G. Limites

1. Une machine, une frame par séquence, 4 séquences.
2. RAPL AMD n'est pas validé contre un wattmètre externe : ce sont des comparaisons relatives.
3. L'énergie suit le temps à 1 thread : seul `nbThread` peut dissocier les deux (non testé).
4. L'encodeur instrumenté représente {fr(d16.part_encodeur_pct, 1)} % du run ; {fr(part_hors, 0)} % est hors sondes.
5. Le coude de *k* n'est pas localisé : on a testé 8, 16, 32.
6. La référence n'est pas la configuration CTC de `longdress` (10 itérations forcées, son cfg en fixe 50).
7. Les réglages HM ne sont pas explorés.
8. La provenance du code TMC2 de Mohamed (`mpeg-pcc-tmc2-clean`) n'a pas de commit MPEG identifié.

## H. Figures non intégrées au suivi (fichiers)

- Fiches par paramètre (énergie, débit, PSNR géométrie, PSNR couleur) : `figures/suivi_complet/figF1…F4`.
- Débit-distorsion et énergie contre débit : `figures/courbes/debit_distorsion.png`, `energie_debit.png`.
- Courbes du débit : `figures/courbes/bpp/`. PSNR géométrie : `figures/courbes/psnr_geo/`.
- Anciennes versions des figures du suivi : `figures/suivi_16_11/`, `figures/suivi_complet/`.

## I. Fichiers

{tableau(["", ""], [
        ["mesures", "`data/repeated_energy_ci_v1/` : `results.csv` (240 lignes), `stage_energy.csv` (2 400), `stage_totals.csv`, `plan.csv`, `paired_savings.csv`, `mean_energy_ci.csv`, `confidence_intervals.csv`, `commands.jsonl`, `manifest.json`, `logs/` (240), `config_snapshot/` (170 cfg)"],
        ["figures du suivi", "`python analysis/fig_lisibles.py` → `figures/seizieme/` (10) ; `python analysis/fig_courbes_parametres.py` → `figures/courbes/`"],
        ["chiffres", "`python analysis/fig_suivi_16_11.py`, `python analysis/fig_suivi_complet.py` → `results/suivi_*.csv`"],
        ["documents", "`python analysis/doc_suivi_complet.py --pdf` → ce fichier et `SUIVI_COMPLET_16_11_2026`"],
        ["tests", "`tests/test_suivi_16_11.py`, `tests/test_suivi_complet.py`, `tests/test_courbes_parametres.py`, `tests/test_figures_lisibles.py`"],
        ["sources", "Zen 3 / TDP 45 W : [Notebookcheck](https://www.notebookcheck.net/AMD-Ryzen-5-5600H-Processor-Benchmarks-and-Specs.512758.0.html), [WikiChip](https://en.wikichip.org/wiki/amd/ryzen_5/5600h)"],
    ])}
""")
    return "\n".join(P) + "\n", "\n".join(A) + "\n"


def tabs_cfg(cfg, col, ic, nd, avec_ic):
    """Tableau 9 configurations x 4 sequences, une valeur ou une paire par cellule."""
    ordre = [("reference", 0)]
    for p, _, _, niv, _ in C.PARAMS:
        ordre += [(p, v) for v in niv if v != B.BASE[p]]
    lignes = []
    for p, v in ordre:
        cellules = []
        for q in C.SEQS:
            x = un(cfg, parametre=p, valeur=v, sequence=q)
            if col == "psnr":
                cellules.append(f"{fr(x.psnr_geo, 2)} / {fr(x.psnr_col, 2)}")
            elif avec_ic:
                cellules.append(f"{fr(x[col], nd)} ± {fr(x[ic], nd)}")
            else:
                cellules.append(fr(x[col], nd))
        lignes.append([etiq_cfg(p, v)] + cellules)
    return tableau(["configuration"] + C.SEQS, lignes)


def construire_pdf(fichier):
    """PDF via pandoc + xelatex ; echoue si un glyphe manque a la police."""
    import subprocess
    cmd = ["pandoc", fichier.name, "-o", fichier.with_suffix(".pdf").name,
           "--pdf-engine=xelatex", "-V", "geometry:margin=2cm", "-V", "fontsize=10pt",
           "-V", "lang=fr", "-V", "colorlinks=true",
           "--include-in-header=pdf_header.tex", "--verbose"]
    p = subprocess.run(cmd, cwd=str(fichier.parent), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    manquants = [l for l in (p.stdout + p.stderr).splitlines() if "Missing character" in l]
    if p.returncode != 0 or manquants:
        print(p.stderr[-1500:])
        raise SystemExit(f"PDF {fichier.name} : echec ({len(manquants)} glyphe(s) manquant(s))")
    print(f"  ecrit -> {fichier.with_suffix('.pdf')}")


def main():
    principal, annexes = construire()
    SORTIE.write_text(principal, encoding="utf-8")
    SORTIE_ANNEXES.write_text(annexes, encoding="utf-8")
    print(f"  ecrit -> {SORTIE}  ({len(principal.split())} mots)")
    print(f"  ecrit -> {SORTIE_ANNEXES}  ({len(annexes.split())} mots)")
    if "--pdf" in sys.argv:
        construire_pdf(SORTIE)
        construire_pdf(SORTIE_ANNEXES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
