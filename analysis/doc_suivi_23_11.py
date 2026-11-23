#!/usr/bin/env python3
"""Genere docs/SUIVI_23_11_2026.md : les trois questions posees apres le 16/11.

    python analysis/fig_suivi_23_11.py     # figures + CSV
    python analysis/doc_suivi_23_11.py     # ce document
    python analysis/doc_suivi_23_11.py --pdf

Aucun chiffre n'est recopie a la main : tout vient de results/suivi_23_11_*.csv.
Les phrases qualitatives (« seuls les QP changent la qualite », « la decision de
mode coute les deux tiers », « la preparation spatiale a un palier ») sont
protegees par des ASSERTIONS : si les donnees changent et contredisent la
phrase, la generation echoue au lieu de publier une affirmation devenue fausse.
"""

import glob
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd
from scipy import stats as sps

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "analysis"))
import fig_suivi_23_11 as F  # noqa: E402

RES = os.path.join(RACINE, "results")
SORTIE = os.path.join(RACINE, "docs", "SUIVI_23_11_2026.md")
SORTIE_ANNEXES = os.path.join(RACINE, "docs", "ANNEXES_23_11_2026.md")
NBSP = " "
fr = F.fr


def lire(nom):
    return pd.read_csv(os.path.join(RES, f"suivi_23_11_{nom}.csv"))


def un(df, **cond):
    m = np.ones(len(df), bool)
    for k, v in cond.items():
        m &= (df[k] == v).to_numpy()
    r = df[m]
    assert len(r) == 1, (cond, len(r))
    return r.iloc[0]


def sg(x, nd=1):
    """Nombre signe : +12,3 / −4,5."""
    s = "+" if x >= 0 else "−"
    return f"{s}{fr(abs(x), nd)}"


def borne(m, h, nd=1):
    return f"[{sg(m - h, nd)}{NBSP};{NBSP}{sg(m + h, nd)}]"


def sgdb(x, nd=2):
    """Ecart en dB : jamais « −0,00 » (un ecart qui s'arrondit a zero n'a pas de signe)."""
    return "0,00" if round(x, nd) == 0 else sg(x, nd)


def paire(a, b, nd=0, signe=False):
    """« +33 % sur les deux sequences » quand les deux valeurs s'arrondissent pareil."""
    f = (lambda x: sg(x, nd)) if signe else (lambda x: fr(x, nd))
    if round(a, nd) == round(b, nd):
        return f"{f(a)} % sur les deux séquences"
    return f"{f(a)} % (longdress) et {f(b)} % (soldier)"


def pluriel(n, mot):
    n = int(round(n))
    return f"{n} {mot}{'s' if n > 1 else ''}"


def coherent(texte):
    """Verifie que chaque moyenne annoncee tombe DANS l'intervalle imprime juste apres.

    Une moyenne arrondie a 0 decimale a cote d'un intervalle a 1 decimale peut
    sortir de ses propres bornes (« 55 % [-61,5 ; -48,4] » se lit mal). On
    refuse de publier ce cas plutot que de le laisser passer a la relecture.
    """
    motif = re.compile(r"([0-9][0-9  ]*,?[0-9]*)\s*%\s*\[([+−-][^;]+);\s*([+−-][^\]]+)\]")
    mauvais = []
    for m in motif.finditer(texte):
        def nb(s):
            return float(s.strip().replace("−", "-").replace(" ", "")
                         .replace(" ", "").replace(",", "."))
        val, lo, hi = nb(m.group(1)), nb(m.group(2)), nb(m.group(3))
        # la valeur est ecrite sans signe quand la phrase dit deja « baisser de »
        if not (lo - 0.05 <= val <= hi + 0.05 or lo - 0.05 <= -val <= hi + 0.05):
            mauvais.append(m.group(0))
    assert not mauvais, "moyenne hors de son intervalle : " + " | ".join(mauvais)


def tableau(entetes, lignes, aligns=None):
    aligns = aligns or ["---"] * len(entetes)
    out = ["| " + " | ".join(entetes) + " |", "| " + " | ".join(aligns) + " |"]
    for l in lignes:
        out.append("| " + " | ".join(str(c) for c in l) + " |")
    return "\n".join(out)


class Numeros:
    """Numerotation automatique des figures et tableaux (plus de numero tape a la main)."""

    def __init__(self, images=True):
        self.fig = {}
        self.tab = 0
        self.images = images      # False : annexes (legende seule, la figure est dans le suivi)

    def figure(self, nom, legende):
        """Image + legende, SANS doublon de legende dans le PDF.

        Un texte alternatif non vide fait generer a pandoc une legende « Figure N »
        en plus de la notre : la legende apparaissait deux fois. On laisse donc le
        texte alternatif vide et on ecrit la legende nous-memes, en italique, pour
        qu'elle soit identique dans l'apercu markdown et dans le PDF.
        """
        self.fig[nom] = len(self.fig) + 1
        ital = legende.replace("*k*", "k")   # pas de `*` imbrique dans l'italique
        if not self.images:
            return f"*Figure {self.fig[nom]} — {ital} (image : voir le suivi)*"
        return f"![](../figures/vingt_trois/{nom})\n\n*Figure {self.fig[nom]} — {ital}*"

    def titre_tableau(self, titre):
        self.tab += 1
        return f"**Tableau {self.tab} — {titre}**"


# =====================================================================
def construire():
    N = Numeros(images=False)   # texte detaille = annexes
    dom = lire("domaine")
    rac = lire("racines")
    sous = lire("sous_etapes")
    eff = lire("effets")
    pred = lire("prediction")
    qual = lire("qualite")
    deb = lire("debit")
    qpe = lire("qp_enfants")
    sp = lire("spatial")
    spo = lire("spatial_ordre")
    fia = lire("fiabilite")
    lots = lire("lots")
    gf = lire("garde_fous")
    pentes = lire("pentes")
    r = pd.read_csv(os.path.join(F.LOT, "results.csv"))

    # ================= verifications qui protegent le texte =================
    assert len(r) == 216 and (r.status == "success").all(), "le lot n'est plus 216/216"
    assert set(r.sequence.unique()) == {"longdress", "soldier"}
    n_rep = int(r.groupby(["parameter", "parameter_value", "sequence"]).size().max())
    assert n_rep == 3, n_rep
    points = {q: int(r[r.sequence == q].input_points.iloc[0]) for q in F.SEQS}

    # --- Q1 : bornes ---
    assert not dom.teste_jusqu_a_la_borne.any(), "un parametre atteint desormais sa borne"
    qp_dom = dom[dom.parametre.str.endswith("QP")]
    assert (qp_dom.min_code == -12).all() and (qp_dom.max_code == 51).all()
    assert (qp_dom.bits_internes_geometrie.astype(str) == "10").all()
    assert (qp_dom.bits_internes_attribut.astype(str) == "10").all()
    assert (qp_dom.bits_internes_occupation.astype(str) == "8").all()
    assert (dom.appels_hm_par_log.astype(str) == "1").all(), "plus 1 appel HM par flux et par log"

    # --- Q2 : trois etapes, enfants, HM estime ---
    trois = ["patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0"]
    for q in F.SEQS:
        g = rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")]
        assert set(g.nlargest(3, "part_energie_pct").etape) == set(trois), q
    part_trois = {q: rac[(rac.sequence == q) & (rac.etape.isin(trois))].part_energie_pct.sum()
                  for q in F.SEQS}
    assert min(part_trois.values()) > 75, part_trois
    hors = {q: 100 - rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")
                         ].part_energie_pct.sum() for q in F.SEQS}
    hors_duree = {q: 100 - rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")
                               ].part_duree_pct.sum() for q in F.SEQS}

    HM = ["geometry_video_encoding_d0", "attribute_video_encoding_t0"]
    for q in F.SEQS:
        for p in HM:
            g = sous[(sous.sequence == q) & (sous.parent == p) & (sous.enfant != "[total]")]
            assert g.nlargest(1, "part_energie_pct").enfant.iloc[0] == "prediction_mode_decisions"
            assert g.energie_estimee.all(), "les enfants HM ne sont plus estimes"
    md = [un(sous, sequence=q, parent=p, enfant="prediction_mode_decisions").part_energie_pct
          for q in F.SEQS for p in HM]
    md_min, md_max = min(md), max(md)
    assert 60 < md_min and md_max < 70, (md_min, md_max)
    # part cumulee des 3 sous-etapes autres que decision de mode et transformee
    autres_hm = [sous[(sous.sequence == q) & (sous.parent == p) & (sous.enfant != "[total]")
                      & ~sous.enfant.isin(["prediction_mode_decisions",
                                           "transform_quantization_reconstruction"])
                      ].part_energie_pct.sum() for q in F.SEQS for p in HM]
    autres_hm_max = max(autres_hm)
    assert autres_hm_max < 4, autres_hm_max

    pg = sous[(sous.parent == "patch_generation") & (sous.enfant != "[total]")]
    assert sorted(pg[pg.statut == "ok"].enfant.unique()) == ["normal_estimation",
                                                              "segmentation_refinement"]
    non_fiables = sorted(pg[pg.statut != "ok"].enfant.unique())
    assert len(non_fiables) == 3, non_fiables

    # fiabilite : puissance impliquee
    def puiss(q, code):
        return float(un(fia, sequence=q, enfant=code).puissance_w)
    fiables_w = [puiss(q, c) for q in F.SEQS for c in ["normal_estimation", "segmentation_refinement"]]
    run_w = {q: puiss(q, "run_complet") for q in F.SEQS}
    assert 9 < min(fiables_w) and max(fiables_w) < 11.5, fiables_w
    cc_w = [puiss(q, "connected_components") for q in F.SEQS]
    assert max(cc_w) / min(cc_w) > 1.5, cc_w                       # non physique : 2 sequences, 2x
    assert all(puiss(q, "spatial_preparation") > run_w[q] for q in F.SEQS)

    # Holm
    n_cells = len(eff)
    assert n_cells == 64, n_cells
    nc_run, nc_et = int(eff.run_detecte.sum()), int(eff.etape_detectee.sum())
    ho_run, ho_et = int(eff.run_holm.sum()), int(eff.etape_holm.sum())
    assert nc_et > nc_run and ho_et > ho_run, (nc_run, nc_et, ho_run, ho_et)
    assert ho_et < nc_et / 2, "Holm ne coupe plus les detections : le texte « sévère » est faux"
    ic_run, ic_et = float(eff.run_ic95.mean()), float(eff.etape_ic95.mean())
    assert ic_et > ic_run, "le texte dit que l'IC de la sous-etape est PLUS LARGE"
    ge = eff[eff.parametre == "nnNormalEstimation"]
    amp = (ge.etape_pct.abs() / ge.run_pct.abs()).replace([np.inf, -np.inf], np.nan).dropna()

    # prediction
    n_pred = int(pred.dans_ic.sum())
    pente, ordonnee, rv, _, _ = sps.linregress(pred.predit_pct, pred.run_pct)
    assert n_pred >= 55 and 0.9 < pente < 1.15 and rv ** 2 > 0.95, (n_pred, pente, rv ** 2)
    pente_par = {p: float(np.polyfit(pred[pred.parametre == p].predit_pct,
                                     pred[pred.parametre == p].run_pct, 1)[0])
                 for p in F.SWEEPS}
    assert pente_par["geometryQP"] > 1.1, pente_par

    # QP -> enfants
    chute = {}
    for p in F.PARENT_QP:
        for q in F.SEQS:
            g = qpe[(qpe.parametre == p) & (qpe.sequence == q)].sort_values("valeur")
            tq = 100 * (g.tq_j.iloc[-1] / g.tq_j.iloc[0] - 1)
            mdj = 100 * (g.md_j.iloc[-1] / g.md_j.iloc[0] - 1)
            chute[(p, q)] = (tq, mdj)
            assert tq < mdj < 0, (p, q, tq, mdj)     # la transformee baisse plus vite
    tq_min = min(-v[0] for v in chute.values())
    tq_max = max(-v[0] for v in chute.values())
    md_min_c = min(-v[1] for v in chute.values())
    md_max_c = max(-v[1] for v in chute.values())
    plateau = {}
    for q in F.SEQS:
        g = qpe[(qpe.parametre == "attributeQP") & (qpe.sequence == q) & (qpe.valeur >= 42)]
        plateau[q] = 100 * (g.parent_j.max() / g.parent_j.min() - 1)
        assert plateau[q] < 8, plateau
    couleur_perdue = {q: float(qpe[(qpe.parametre == "attributeQP") & (qpe.sequence == q)
                                   & (qpe.valeur == 42)].psnr_y.iloc[0]
                               - qpe[(qpe.parametre == "attributeQP") & (qpe.sequence == q)
                                     & (qpe.valeur == 48)].psnr_y.iloc[0]) for q in F.SEQS}
    assert min(couleur_perdue.values()) > 2, couleur_perdue

    # spatial_preparation
    ld = sp[sp.sequence == "longdress"]
    so = sp[sp.sequence == "soldier"]
    e_bas, e_haut = ld[ld.groupe == "bas"].energie_j.mean(), ld[ld.groupe == "haut"].energie_j.mean()
    d_bas, d_haut = ld[ld.groupe == "bas"].duree_ms.mean(), ld[ld.groupe == "haut"].duree_ms.mean()
    palier_e = 100 * (e_bas / e_haut - 1)
    palier_d = 100 * (d_bas / d_haut - 1)
    assert palier_e < -20 and abs(palier_d) < 5, (palier_e, palier_d)
    assert ld[ld.groupe == "bas"].max_bloc_j.max() < ld[ld.groupe == "haut"].min_bloc_j.min(), \
        "les blocs ne separent plus nettement k bas et k haut"
    so_e = 100 * (so[so.groupe == "bas"].energie_j.mean() / so[so.groupe == "haut"].energie_j.mean() - 1)
    assert abs(so_e) < 5, so_e
    assert spo.entrelace.all(), "k bas et k haut ne sont plus melanges dans le temps"
    w_bas = e_bas / (d_bas / 1000)
    w_haut = e_haut / (d_haut / 1000)

    # --- Q3 : qualite et debit ---
    for q in F.SEQS:
        gq = un(qual, parametre="geometryQP", sequence=q)
        aq = un(qual, parametre="attributeQP", sequence=q)
        k = un(qual, parametre="nnNormalEstimation", sequence=q)
        it = un(qual, parametre="iterationCountRefineSegmentation", sequence=q)
        assert gq.etendue_geo_db > 9, gq.etendue_geo_db
        assert aq.etendue_y_db > 12, aq.etendue_y_db
        assert aq.etendue_geo_db == 0.0, aq.etendue_geo_db   # QP attribut : geometrie intacte
        assert max(k.etendue_geo_db, k.etendue_y_db, k.etendue_u_db, k.etendue_v_db) < 0.25, \
            "k deplace la qualite (geometrie, Y, U ou V) de plus de 0,25 dB"
        assert max(it.etendue_geo_db, it.etendue_y_db, it.etendue_u_db, it.etendue_v_db) < 0.4
        assert k.etendue_energie_pct > 30, k.etendue_energie_pct   # l'energie, elle, bouge
    qcols = ["etendue_geo_db", "etendue_y_db", "etendue_u_db", "etendue_v_db"]
    k_q_max = float(qual[qual.parametre == "nnNormalEstimation"][qcols].max().max())
    it_q_max = float(qual[qual.parametre == "iterationCountRefineSegmentation"][qcols].max().max())
    assert k_q_max > 0.2, "k deplace desormais la qualite de moins de 0,2 dB : ecrire « moins de 0,2 dB » serait permis"
    assert r.groupby(["parameter", "parameter_value", "sequence"]).bitstream_sha256.nunique().max() == 1
    for q in F.SEQS:   # controle : le QP attribut ne touche NI la geometrie NI l'occupation
        g = r[(r.parameter == "attributeQP") & (r.sequence == q)]
        assert g.psnr_p2point.nunique() == 1 and g.geometry_bpp.nunique() == 1
        assert g.occupancy_bpp.nunique() == 1

    def dk(p, q, v):
        return un(deb, parametre=p, sequence=q, valeur=v)
    K, IT = "nnNormalEstimation", "iterationCountRefineSegmentation"
    k_min, k_max = min(F.SWEEPS[K]), max(F.SWEEPS[K])
    it_min, it_max = min(F.SWEEPS[IT]), max(F.SWEEPS[IT])
    rho = {}
    for q in F.SEQS:
        g = deb[(deb.parametre == K) & (deb.sequence == q)]
        rho[q] = sps.spearmanr(np.log(g.valeur), g.debit_pct)
        assert rho[q][0] < -0.7 and rho[q][1] < 0.05, rho[q]
        assert dk(K, q, k_min).debit_pct > 1.5 and dk(K, q, k_max).debit_pct < 0, q
        assert abs(g.debit_pct).max() < 5 and abs(g.meta_pct).max() < 5
        gi = deb[(deb.parametre == IT) & (deb.sequence == q)]
        assert dk(IT, q, it_min).meta_pct > 25 and dk(IT, q, it_max).meta_pct < 0, \
            f"les iterations ne changent plus les metadonnees des patches ({q})"
        assert dk(IT, q, it_min).debit_pct > 5 and dk(IT, q, it_max).debit_pct < 0, \
            f"les iterations ne changent plus le debit ({q})"
        assert abs(gi.meta_pct).max() > 5 * abs(g.meta_pct).max(), "iterations << k sur les metadonnees ?"

    # echange qualite/debit du QP geometrie : dB gagnes par % de debit
    def pente_qp(q):
        a = un(qpe, parametre="geometryQP", sequence=q, valeur=16)
        return (a.psnr_geo - un(qpe, parametre="geometryQP", sequence=q, valeur=24).psnr_geo) / a.debit_pct
    db_par_pct_qp = [pente_qp(q) for q in F.SEQS]
    # Meme grandeur pour les iterations (1 iteration contre la reference), SEQUENCE PAR SEQUENCE :
    # on ne compare jamais la pente d'une sequence a celle de l'autre.
    it_db_par_pct = [dk(IT, q, it_min).d_psnr_geo_db / dk(IT, q, it_min).debit_pct for q in F.SEQS]
    for q_i in range(2):
        assert it_db_par_pct[q_i] < db_par_pct_qp[q_i] / 2.5, (it_db_par_pct, db_par_pct_qp)

    # ====================== Q4 : la reponse du 16/11 est-elle confirmee ? ======================
    rep = lire("q4_replication")
    flux = lire("q4_flux")
    mec = lire("q4_mecanisme")
    kf = lire("q4_k_fin")
    e16 = pd.read_csv(os.path.join(RES, "suivi_16_11_effets.csv"))
    q16 = pd.read_csv(os.path.join(RES, "suivi_16_11_qualite.csv"))

    # (a) la reponse du 16/11 elle-meme (lue dans SES CSV, jamais retapee)
    h16 = e16[(e16.parametre == K) & (e16.valeur == 8)].iloc[0]
    assert abs(h16.variation_pct - (-3.76)) < 0.01 and abs(h16.ic95_sequences - 1.97) < 0.01, \
        "la reponse du 16/11 (k = 8 : -3,76 % [-5,73 ; -1,79]) n'est plus celle des CSV du 16/11"
    q8 = q16[(q16.parametre == K) & (q16.valeur == 8)]
    psnr16 = float(max(q8.d_psnr_geo.abs().max(), q8.d_psnr_col.abs().max()))
    bpp16 = float(q8.d_bpp_pct.mean())
    q8c = q8[q8.sequence.isin(F.SEQS)]
    psnr16_communes = float(max(q8c.d_psnr_geo.abs().max(), q8c.d_psnr_col.abs().max()))
    seq16 = e16.n_paires.iloc[0]

    # (b) les 8 reglages, deux lots
    assert len(rep) == 16 and set(rep.sequence) == set(F.SEQS)
    assert rep.meme_signe.all(), "un des 16 effets change de signe entre les deux lots"
    net15 = rep[rep.ic15_exclut_zero]
    assert len(net15) >= 10 and net15.meme_signe.all()
    assert rep.compatible.all(), "des intervalles ne se recouvrent plus entre les deux lots"
    n_dans15 = int(rep.dans_ic15.sum())
    assert n_dans15 >= 13, n_dans15
    reg = sps.linregress(rep.enc15_pct, rep.enc21_pct)
    assert 0.8 < reg.slope < 1.0 and reg.rvalue ** 2 > 0.9, (reg.slope, reg.rvalue ** 2)
    n_ic21 = int(rep.ic21_exclut_zero.sum())
    assert n_ic21 < len(rep), "si tous les IC du 21/11 excluaient zero, le texte « pas isolement » serait faux"
    run_sig = int((np.sign(rep.run15_pct) == np.sign(rep.run21_pct)).sum())
    run_cmp = int(((rep.run15_pct - rep.run21_pct).abs() <= rep.run15_ic + rep.run21_ic).sum())
    assert run_cmp >= 14 and run_sig >= 14, (run_sig, run_cmp)
    r8c = {q: un(rep, parametre=K, valeur=8, sequence=q) for q in F.SEQS}
    for q in F.SEQS:
        assert abs(r8c[q].duree21_pct - r8c[q].duree15_pct) < 0.3, "la duree a k = 8 ne se retrouve plus"
        assert r8c[q].enc15_pct < 0 and r8c[q].enc21_pct < 0
    moy_com15 = float(np.mean([r8c[q].enc15_pct for q in F.SEQS]))
    moy_com21 = float(np.mean([r8c[q].enc21_pct for q in F.SEQS]))
    corr_te = float(np.corrcoef(rep.enc21_pct, rep.duree21_pct)[0, 1])
    assert corr_te > 0.95, corr_te

    # (c) qualite et debit : memes octets ?
    assert len(flux) == 24 and flux.un_seul_flux_par_lot.all()
    assert flux.octets_identiques.all(), "un flux binaire differe entre les deux lots"
    assert flux.ecart_psnr_geo_db.abs().max() < 1e-3 and flux.ecart_psnr_y_db.abs().max() < 1e-3
    assert flux.ecart_debit_pct.abs().max() < 1e-2

    # (d) mecanisme
    mk = {q: un(mec, parametre=K, sequence=q) for q in F.SEQS}
    mi = {q: un(mec, parametre=IT, sequence=q) for q in F.SEQS}
    ecart_k = max(abs(mk[q].ms_par_unite_mesure_21 / mk[q].ms_par_unite_deduit_15 - 1) for q in F.SEQS)
    assert ecart_k < 0.05, f"le cout par voisin deduit au 15/11 ne se retrouve plus par la mesure directe ({ecart_k:.3f})"
    assert all(abs(mk[q].part_totale_sous_etape_21_pct - mk[q].part_deduite_15_pct) < 4 for q in F.SEQS)
    assert abs(mk["longdress"].moyenne_4_sequences_15_ms - 324) < 1 and \
        abs(mi["longdress"].moyenne_4_sequences_15_ms - 65) < 1, "les chiffres du 16/11 (324 et 65 ms) ont change"
    rap_it_mes = mi["soldier"].ms_par_unite_mesure_21 / mi["longdress"].ms_par_unite_mesure_21
    rap_it_ded = mi["soldier"].ms_par_unite_deduit_15 / mi["longdress"].ms_par_unite_deduit_15
    assert rap_it_mes > 5 and rap_it_mes > 2 * rap_it_ded, (rap_it_mes, rap_it_ded)
    moy_it_mes = float(np.mean([mi[q].ms_par_unite_mesure_21 for q in F.SEQS]))

    # (e) jusqu'ou descendre sous k = 8 ?
    assert kf.dans_ic.all(), "la prediction par les normales sort de l'IC mesure"
    kfs = {q: kf[kf.sequence == q].set_index("k") for q in F.SEQS}
    dose = {}
    for q in F.SEQS:
        g_ = kfs[q]
        assert g_.loc[5, "enc_predit_pct"] < g_.loc[8, "enc_predit_pct"] < 0
        assert g_.loc[5, "debit_pct"] > g_.loc[8, "debit_pct"] > 0
        assert (g_.loc[[5, 6, 7, 8], "enc_mesure_pct"] < 0).all()
        d1 = abs(g_.loc[8, "enc_predit_pct"]) / g_.loc[8, "debit_pct"]
        d2 = (abs(g_.loc[5, "enc_predit_pct"] - g_.loc[8, "enc_predit_pct"])
              / (g_.loc[5, "debit_pct"] - g_.loc[8, "debit_pct"]))
        dose[q] = (d1, d2, d1 / d2)
        assert d1 / d2 > 2, "la 2e dose rapporte-t-elle autant que la 1re ?"
    facteur_min = min(v[2] for v in dose.values())
    facteur_max = max(v[2] for v in dose.values())
    kf_mes = kf[kf.k.isin([5, 6, 7, 8])]
    assert kf_mes.enc_ic95.max() > 10 and kf_mes.enc_ic95.min() > 1
    kf_qual = max(kf_mes.d_psnr_geo_db.abs().max(), kf_mes.d_psnr_y_db.abs().max(),
                  kf_mes.d_psnr_u_db.abs().max(), kf_mes.d_psnr_v_db.abs().max())
    assert kf_qual < 0.2
    deb_k = {q: {v: float(kfs[q].loc[v, "debit_pct"]) for v in (5, 6, 7, 8)} for q in F.SEQS}
    assert all(deb_k[q][6] > 1.5 * deb_k[q][7] for q in F.SEQS), \
        "le debit n'augmente plus nettement entre k = 7 et k = 6"
    d78 = {q: (abs(kfs[q].loc[7, "enc_predit_pct"] - kfs[q].loc[8, "enc_predit_pct"]),
               deb_k[q][7] - deb_k[q][8]) for q in F.SEQS}
    assert all(d78[q][0] < 1.0 and abs(d78[q][1]) < 0.5 for q in F.SEQS), \
        "k = 7 et k = 8 ne sont plus indiscernables"

    # (f) ce qui reste a faire
    assert set(r.nbThread.unique()) == {1}, "le lot n'est plus mono-fil : la question des threads change"
    assert 4 not in F.SWEEPS[K] and 12 not in F.SWEEPS[K]

    # ====================== Q5 : pourquoi TMC2 ne prend pas k = 8 comme reference ? ======================
    def ligne_de(chemin, motif):
        assert os.path.exists(chemin), f"fichier absent : {chemin} (la Q5 cite sa ligne)"
        with open(chemin, encoding="utf-8", errors="replace") as fh:
            for i_, l_ in enumerate(fh, 1):
                if re.search(motif, l_):
                    return i_
        raise AssertionError(f"motif introuvable dans {chemin} : {motif}")
    tmc2 = os.path.join(F.RACINE, "mpeg-pcc-tmc2-clean")
    l_code = ligne_de(os.path.join(tmc2, "source", "lib", "PccLibEncoder", "source", "PCCEncoderParameters.cpp"),
                      r"nnNormalEstimation_\s*=\s*16;")
    l_cfg = ligne_de(os.path.join(tmc2, "cfg", "common", "ctc-common.cfg"), r"^nnNormalEstimation:\s+16\b")
    assert "Number of points used for normal estimation" in open(
        os.path.join(tmc2, "doc", "README.options.md"), encoding="utf-8", errors="replace").read()
    # Liu et al. 2019 decrit bien le mecanisme (PCA sur les voisins, puis 6 plans) : on le LIT dans le PDF.
    import pymupdf
    liu_page = None
    with pymupdf.open(os.path.join(F.RACINE, "docs", "articles", "liu2019_comprehensive_study_mpeg_pcc.pdf")) as pdf_liu:
        for i_, pg_ in enumerate(pdf_liu, 1):
            tx_ = " ".join(pg_.get_text().split()).replace("ﬁ", "fi")
            if "six predefined planes" in tx_ and "principal component analysis" in tx_:
                liu_page = i_
                break
    assert liu_page is not None, "le passage de Liu et al. 2019 sur les six plans est introuvable"
    # Perimetre REEL de nos mesures : avec perte, point r3, 6 plans.
    assert set(r.case.unique()) == {"case3_lossy"} and all("r3" in x_ for x_ in r.rate_point.unique())
    modes_plans = set()
    for f_ in glob.glob(os.path.join(F.LOT, "logs", "*.log")):
        with open(f_, encoding="utf-8", errors="replace") as fh:
            modes_plans.update(re.findall(r"additionalProjectionPlaneMode\s+(\d+)", fh.read()))
    assert modes_plans == {"0"}, modes_plans
    run_k = {(q, v): (0.0 if v == 16 else float(un(eff, parametre=K, sequence=q, valeur=v).run_pct))
             for q in F.SEQS for v in F.SWEEPS[K]}
    deb_k5 = {(q, v): float(un(deb, parametre=K, sequence=q, valeur=v).debit_pct)
              for q in F.SEQS for v in F.SWEEPS[K]}
    d4 = q16[q16.parametre == K]
    bit4_8 = float(d4[d4.valeur == 8].d_bpp_pct.mean())
    bit4_32 = float(d4[d4.valeur == 32].d_bpp_pct.mean())
    assert 0.5 < bit4_8 < 1.5 and -1.5 < bit4_32 < -0.5, (bit4_8, bit4_32)
    plat64 = max(abs(deb_k5[(q, 64)] - deb_k5[(q, 32)]) for q in F.SEQS)
    assert plat64 < 0.6, "le debit n'est plus plat au-dela de k = 32"
    assert all(deb_k5[(q, 8)] > 0 > deb_k5[(q, 32)] for q in F.SEQS), "le debit n'est plus croissant quand k baisse"
    assert all(run_k[(q, 8)] < 0 < run_k[(q, 32)] for q in F.SEQS)
    assert abs(bit4_32) > 0.5 * bit4_8, "16 devient un coude net : la phrase « pas un coude net » serait fausse"
    q5_qual8 = max(max(abs(dk(K, q, 8).d_psnr_geo_db), abs(dk(K, q, 8).d_psnr_y_db)) for q in F.SEQS)
    assert q5_qual8 < 0.05, q5_qual8
    # Memes 2 sequences pour le debit ET l'energie de k = 8, dans l'ordre croissant.
    e8v = sorted(abs(run_k[(q, 8)]) for q in F.SEQS)
    b8v = sorted(deb_k5[(q, 8)] for q in F.SEQS)

    # lots
    assert lots.d_energie_pct.between(15, 30).all(), lots.d_energie_pct.tolist()
    assert lots.d_duree_pct.between(0, 10).all(), lots.d_duree_pct.tolist()
    # Meme definition de l'energie des DEUX cotes (somme des 7 etapes) : table Q4.
    n_rep_ok, n_rep_tot = int(rep.meme_signe.sum()), len(rep)
    assert n_rep_tot == 16 and n_rep_ok == n_rep_tot, (n_rep_ok, n_rep_tot)
    surc = gf[gf.type == "surcout"].sort_values("pct")
    assert surc.flux_identique.all()
    stab = gf[gf.type == "stabilite"]
    cv_max = float(stab.cv_puissance_pct.max())
    seuil = float(stab.seuil_pct.iloc[0])
    assert cv_max > seuil and not stab.reussi.iloc[0]

    # ----------------------- chiffres utilises dans le texte -----------------------
    k_pente = {q: un(pentes, parametre=K, sequence=q) for q in F.SEQS}
    it_pente = {q: un(pentes, parametre=IT, sequence=q) for q in F.SEQS}
    r2_min = min(float(p.r2_energie) for p in list(k_pente.values()) + list(it_pente.values()))
    k_bas = {q: un(eff, parametre=K, sequence=q, valeur=k_min) for q in F.SEQS}
    k_haut = {q: un(eff, parametre=K, sequence=q, valeur=k_max) for q in F.SEQS}
    it_haut = {q: un(eff, parametre=IT, sequence=q, valeur=it_max) for q in F.SEQS}
    it_bas = {q: un(eff, parametre=IT, sequence=q, valeur=it_min) for q in F.SEQS}
    k5_pred = {q: un(pred, parametre=K, sequence=q, valeur=k_min).predit_pct for q in F.SEQS}
    ns = {q: un(sous, sequence=q, parent="patch_generation", enfant="normal_estimation") for q in F.SEQS}
    sr = {q: un(sous, sequence=q, parent="patch_generation", enfant="segmentation_refinement")
          for q in F.SEQS}

    T = []
    A = T.append

    A("# Annexes du suivi du 23 novembre 2026 — version détaillée")
    A("")
    A("**Groupe G9** — Abdelaali ER-RAFIK, Mohamed MOUSSAAIF · projet *V-PCC EnergyMap*")
    A("")
    A("*Ce fichier garde le détail (tableaux, preuves dans le code, explications, limites). Le suivi court, "
      "avec toutes les figures, est `SUIVI_23_11_2026.md` ; les numéros de figures sont les mêmes.*")
    A("")
    A("Après le suivi du 16/11, vous nous avez demandé trois choses. Ce document "
      "répond aux trois, dans l'ordre, avec des graphes à chaque réponse. Nous y reprenons "
      "aussi, en quatrième question, celle de la semaine dernière (« comment minimiser "
      "l'énergie ? »), pour vérifier si le nouveau lot de mesures **confirme** notre réponse, et, "
      "en cinquième, une question posée à l'oral : pourquoi TMC2 ne prend pas *k* = 8 comme référence ?")
    A("")
    A("1. **Q1** — donner le domaine de définition (minimum, maximum) de chaque paramètre ;")
    A("2. **Q2** — découper la génération des patches, l'encodage géométrie et l'encodage "
      "attribut en sous-étapes ;")
    A("3. **Q3** — expliquer pourquoi la qualité ne change pas quand on modifie *k* ;")
    A("4. **Q4** — la réponse du 16/11 à « comment minimiser l'énergie ? » (passer *k* de 16 "
      "à 8) est-elle confirmée par ce nouveau lot ?")
    A("5. **Q5** — si *k* = 8 marche aussi bien, pourquoi la référence de TMC2 n'est-elle pas *k* = 8 ?")
    A("")

    # ---------------- Comment lire ----------------
    A("## Comment lire ce document")
    A("")
    A(f"Les chiffres viennent d'un nouveau lot de **{len(r)} encodages** mesuré par Mohamed "
      f"le 21/11 (`data/native_substage_two_sequences_v1/`). Par rapport au lot du 15/11, "
      f"il apporte une chose nouvelle : l'encodeur a été **instrumenté à l'intérieur**, "
      f"donc il publie maintenant le détail des sous-étapes. C'est ce qui permet de "
      f"répondre à la Q2.")
    A("")
    A(tableau(
        ["Ce qu'il faut savoir", "Détail"],
        [["Séquences", f"longdress (1 image, {fr(points['longdress'], 0)} points) et soldier "
                       f"(1 image, {fr(points['soldier'], 0)} points)"],
         ["Plan", f"4 paramètres × 9 valeurs × 2 séquences × {n_rep} blocs = {len(r)} encodages, "
                  f"tous réussis"],
         ["Un seul changement à la fois", "quand un paramètre bouge, les trois autres restent au réglage de référence"],
         ["Référence", "k = 16, 10 itérations, QP géométrie 24, QP attribut 32"],
         ["Énergie", "compteur RAPL du processeur (paquet), pas une prise murale"],
         ["Incertitude", f"intervalle de confiance (IC) à 95 % (Student *t*) sur {n_rep} répétitions "
                         f"appariées par bloc ; **non corrigé** des comparaisons multiples, sauf "
                         f"quand nous le disons (correction de Holm)"],
         ["Comparaisons", "chaque variante est comparée à la référence **du même bloc**, "
                          "jamais à une moyenne générale"]],
        ["---", "---"]))
    A("")
    A(f"> **Trois précautions à garder en tête.** (1) Les joules de ce lot sont "
      f"{fr(lots.d_energie_pct.min(), 0)} à {fr(lots.d_energie_pct.max(), 0)} % plus élevés que "
      f"ceux du 15/11 (runs de référence des deux lots) : le binaire, l'instrumentation et le mode "
      f"de lecture du compteur (`{lots.mode_15.iloc[0]}` au 15/11, `{lots.mode_21.iloc[0]}` ici) ont "
      f"changé, sans que nous sachions isoler la part de chacun. **On ne mélange donc pas les joules "
      f"absolus des deux lots.** Les *variations relatives*, elles, se répliquent : "
      f"les {n_rep_tot} effets des 8 réglages du 16/11 ont le même signe dans ce lot (Q4). "
      f"(2) Avec seulement {n_rep} répétitions, les intervalles sont larges : un intervalle qui "
      f"contient zéro ne prouve pas l'absence d'effet, il signifie que nous ne pouvons pas conclure. "
      f"(3) La correction de Holm, que nous appliquions au 16/11, est très sévère avec {n_rep} "
      f"répétitions : nous donnons les deux comptes, avant et après correction (§2.4).")
    A("")

    # ---------------- En résumé ----------------
    A("## En résumé")
    A("")
    A(tableau(
        ["Question", "Réponse courte"],
        [["**Q1** — domaine de définition",
          f"Fait, bornes lues dans le code. *k* : au moins 3 pour être utile, aucun maximum. "
          f"Itérations : à partir de 0, où 0 se comporte exactement comme 1 ; aucun maximum. "
          f"QP : de **−12 à 51**, vérifié par l'encodeur vidéo HM pour la profondeur interne de "
          f"10 bits que nous utilisons. Nos essais n'atteignent **aucune** borne : c'est le "
          f"travail qui reste."],
         ["**Q2** — découpage",
          f"Fait. Les trois étapes demandées pèsent plus de {fr(min(part_trois.values()), 0)} % de "
          f"l'énergie. Le poids des deux sous-étapes dominantes de la génération des patches "
          f"**s'inverse selon le contenu** ; la décision de mode coûte {fr(md_min, 0)} à "
          f"{fr(md_max, 0)} % des encodages vidéo ; quand le QP monte, la transformée et la "
          f"quantification fondent le plus vite. Le découpage est cohérent (la sous-étape prédit "
          f"l'effet sur le run complet : {n_pred} cellules sur {n_cells}), mais avec {n_rep} "
          f"répétitions seules {ho_et} cellules sur {n_cells} résistent à Holm (contre {ho_run} "
          f"sur le run complet)."],
         ["**Q3** — qualité inchangée",
          f"Explication étayée par le code et les données ; **la mesure directe reste à faire**. "
          f"*k* ne sert qu'à orienter une normale, qui ne décide que du choix d'un plan parmi 6. "
          f"Changer *k* d'un facteur {fr(k_max / k_min, 1)} déplace la géométrie et la couleur (Y, U, V) de "
          f"{fr(k_q_max, 2)} dB au plus, le QP de près de 10 dB. Les itérations changent beaucoup les patches (à {it_min} "
          f"itération, les métadonnées grossissent de "
          f"{paire(dk(IT, 'longdress', it_min).meta_pct, dk(IT, 'soldier', it_min).meta_pct, 0, True)}) "
          f"sans changer la qualité. Attention : baisser *k* n'est pas gratuit "
          f"(+{fr(dk(K, 'longdress', k_min).debit_pct, 1)} % et +{fr(dk(K, 'soldier', k_min).debit_pct, 1)} % "
          f"de débit à *k* = {k_min})."],
         ["**Q4** — minimiser l'énergie (reprise du 16/11)",
          f"**Confirmée** sur les 2 séquences que les deux lots ont en commun : les {len(rep)} effets "
          f"mesurés sur les 8 réglages ont le même signe, les flux binaires sont **identiques à "
          f"l'octet** (donc qualité et débit inchangés) et le coût par voisin est retrouvé puis mesuré "
          f"directement. Réserves : 2 séquences sur 4 seulement, {n_rep} comparaisons par cellule, et "
          f"descendre sous *k* = 8 rapporte {fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins "
          f"d'énergie par point de débit."],
         ["**Q5** — pourquoi pas *k* = 8 comme référence ?",
          f"**Nous ne le savons pas** : 16 est le défaut du code et des conditions de test MPEG, sans "
          f"justification écrite dans ce que nous avons lu. Mesuré : *k* = 16 donne un flux "
          f"{fr(b8v[0], 1)} à {fr(b8v[1], 1)} % plus petit que *k* = 8 pour {fr(e8v[0], 1)} à "
          f"{fr(e8v[1], 1)} % d'énergie en plus. *k* = 8 n'est démontré sûr que dans notre "
          f"configuration (avec perte, point r3, 6 plans)."]],
        ["---", "---"]))
    A("")

    # =================================================================
    # Q1
    # =================================================================
    A("## Q1 — Quel est le domaine de définition de chaque paramètre ?")
    A("")
    A("Nous avons cherché les bornes **dans le code source de TMC2 et de son encodeur vidéo HM**, "
      "et non en devinant. Résultat important : **TMC2 ne vérifie lui-même aucun des quatre "
      "paramètres**. Les bornes viennent soit de la mathématique du calcul (*k* et itérations), "
      "soit de HM, qui contrôle les deux QP.")
    A("")
    A(N.figure("q1_domaine.png",
               "Pour chaque paramètre : le domaine autorisé par le code (gris), "
               "la plage que nous avons testée (bleu) et les 9 valeurs testées (points)."))
    A("")
    A(N.titre_tableau("Le domaine de chaque paramètre, avec l'endroit du code qui le prouve."))
    A("")
    lignes = []
    for _, d in dom.iterrows():
        maxi = (f"{int(d.max_code)}" if pd.notna(d.max_code) else "aucun maximum")
        lignes.append([f"**{d.nom_param}** — `{d.parametre}`",
                       d.type_code.replace("entier ", ""),
                       fr(d.min_code, 0), maxi,
                       f"{int(d.min_teste)} à {int(d.max_teste)}", int(d.defaut_tmc2)])
    A(tableau(["Paramètre (nom dans le code)", "Type", "Minimum", "Maximum",
               "Testé par nous", "Défaut TMC2"], lignes,
              ["---", "---", "--:", "---", "---", "--:"]))
    A("")
    A("**Pourquoi ces bornes, et où on les lit :**")
    A("")
    for _, d in dom.iterrows():
        A(f"- **{d.nom_param}.** {d.borne}  ")
        A(f"  *Preuve :* {d.preuve}")
    A("")
    A("**Pourquoi −12 et pas 0 pour les QP.** Avec une profondeur interne de 8 bits, HM "
      "n'accepterait que 0 à 51. Nous avons vérifié dans les journaux des 216 encodages que "
      "l'encodage de la **géométrie et celui de l'attribut utilisent 10 bits** (l'occupation, "
      "elle, 8 bits, avec un QP fixé à 8), et qu'il y a exactement un appel à HM par flux. "
      "Un QP négatif est donc légal ici ; il devrait donner un encodage de très haute qualité, "
      "donc coûteux (nous ne l'avons pas essayé).")
    A("")
    A(f"**Ce qui manque encore.** Nous n'avons testé aucun paramètre jusqu'à sa borne : nos QP "
      f"vont de {int(dom[dom.parametre == 'geometryQP'].min_teste.iloc[0])} à "
      f"{int(dom[dom.parametre == 'geometryQP'].max_teste.iloc[0])} (géométrie) et de "
      f"{int(dom[dom.parametre == 'attributeQP'].min_teste.iloc[0])} à "
      f"{int(dom[dom.parametre == 'attributeQP'].max_teste.iloc[0])} (attribut). Les essais aux "
      f"bornes sont rapides et nous les proposons pour la semaine prochaine : *k* = 1, 2 et 3 "
      f"(la normale nulle ne doit pas faire planter l'encodeur) ; itérations = 0 (doit donner le "
      f"même flux que 1) ; QP = −12, 0 et 51 aux extrémités, et QP = −13 et 52, que HM doit "
      f"**refuser**. Environ 14 encodages sur une séquence, dont 4 refusés d'avance.")
    A("")

    # ---------------- Q1 bis : la forme des courbes sur tout le domaine teste ----------------
    def rc(p, q, v):
        return float(un(eff, parametre=p, sequence=q, valeur=v).run_pct)
    kb = {q: [rc(K, q, v) for v in (5, 6, 7, 8)] for q in F.SEQS}
    kh = {q: [rc(K, q, v) for v in (32, 40, 48, 64)] for q in F.SEQS}
    assert all(x < 0 for v in kb.values() for x in v), "l'energie n'est plus en baisse pour k de 5 a 8"
    assert all(h_ == sorted(h_) and h_[0] > 0 for h_ in kh.values()), "l'energie ne monte plus regulierement avec k"
    gcourbe = {}
    for q in F.SEQS:
        vs = sorted(F.SWEEPS["geometryQP"])
        ys = [0.0 if v == F.BASE["geometryQP"] else rc("geometryQP", q, v) for v in vs]
        gcourbe[q] = (float(sps.spearmanr(vs, ys)[0]), ys)
        assert gcourbe[q][0] < -0.9, gcourbe[q][0]
    assert any(ys[i] < ys[i + 1] for _, ys in gcourbe.values() for i in range(len(ys) - 1)), \
        "plus aucune inversion : la phrase sur les petites inversions serait fausse"
    plat = {q: [rc("attributeQP", q, v) for v in (42, 44, 46, 48)] for q in F.SEQS}
    ecart_plat = max(max(v) - min(v) for v in plat.values())
    assert ecart_plat < 3, ecart_plat
    it_cells = [(rc(IT, q, v), q, v) for q in F.SEQS for v in F.SWEEPS[IT] if v != F.BASE[IT]]
    it_pire = max(it_cells, key=lambda c: abs(c[0]))
    assert abs(it_pire[0]) < 5 and min(max(abs(x) for x in kh[q]) for q in F.SEQS) > 12, \
        "les iterations ne sont plus un levier faible devant k et les QP"
    a16 = {q: rc("attributeQP", q, 16) for q in F.SEQS}

    A("### 1.1 Ce que fait l'énergie sur tout le domaine testé")
    A("")
    A("Les bornes disent jusqu'où l'on peut aller ; la figure suivante montre ce qui se passe à "
      "l'intérieur de la plage que nous avons testée : 9 valeurs par paramètre, énergie du run "
      "complet, et la **même échelle verticale** pour les quatre paramètres, ce qui permet de "
      "comparer directement les leviers.")
    A("")
    A(N.figure("q1_courbes_energie.png",
               "Variation de l'énergie du run complet sur les 9 valeurs testées de chaque paramètre, "
               "pour les deux séquences."))
    A("")
    A(f"- **Voisins *k*.** De 5 à 8, l'énergie est plate : de {fr(max(max(v) for v in kb.values()), 1)} % à "
      f"{fr(min(min(v) for v in kb.values()), 1)} % selon la valeur et la séquence. Au-dessus de 16, elle monte "
      f"régulièrement avec *k* : à 32, {sg(kh['longdress'][0], 1)} % (longdress) et {sg(kh['soldier'][0], 1)} % "
      f"(soldier) ; à 64, {sg(kh['longdress'][-1], 1)} % et {sg(kh['soldier'][-1], 1)} %.")
    rho_g = (f"{fr(gcourbe['longdress'][0], 2)} sur les deux séquences"
             if round(gcourbe['longdress'][0], 2) == round(gcourbe['soldier'][0], 2)
             else f"{fr(gcourbe['longdress'][0], 2)} et {fr(gcourbe['soldier'][0], 2)}")
    A(f"- **QP géométrie.** L'énergie baisse quand le QP monte (corrélation de rang de "
      f"{rho_g}), avec de petites inversions "
      f"dans la marge d'erreur : de {sg(rc('geometryQP', 'longdress', 10), 1)} % et "
      f"{sg(rc('geometryQP', 'soldier', 10), 1)} % à QP 10 jusqu'à {sg(rc('geometryQP', 'longdress', 38), 1)} % "
      f"et {sg(rc('geometryQP', 'soldier', 38), 1)} % à QP 38.")
    A(f"- **QP attribut.** L'énergie baisse jusqu'à QP 42 (de {sg(a16['longdress'], 1)} % et "
      f"{sg(a16['soldier'], 1)} % à QP 16), puis **reste plate** : de QP 42 à QP 48, elle ne varie que de "
      f"{fr(ecart_plat, 1)} point au plus. C'est le plateau déjà vu sur l'étape d'encodage attribut (§2.3).")
    A(f"- **Itérations.** Le levier est faible : sur tout le domaine, l'énergie reste dans ±"
      f"{fr(abs(it_pire[0]), 1)} %, l'écart le plus grand étant {sg(it_pire[0], 1)} % à {it_pire[2]} "
      f"itérations sur {it_pire[1]}.")
    A("")
    A("Les joules absolus et les PSNR valeur par valeur sont dans l'analyse de Mohamed "
      "(`docs/ANALYSIS_NATIVE_SUBSTAGE_TWO_SEQUENCES_V1.md`, 16 figures) ; nous n'en reprenons ici que "
      "les variations, comparables d'un paramètre à l'autre.")
    A("")

    # =================================================================
    # Q2
    # =================================================================
    A("## Q2 — Découper la génération des patches et les deux encodages vidéo")
    A("")
    A("### 2.1 Pourquoi ces trois étapes, et pas les autres")
    A("")
    A(f"Les trois étapes que vous nous avez demandé de découper sont exactement les trois "
      f"plus coûteuses : ensemble elles pèsent {fr(part_trois['longdress'], 0)} % de "
      f"l'énergie sur longdress et {fr(part_trois['soldier'], 0)} % sur soldier.")
    A("")
    A(N.figure("q2_racines.png",
               "Les 10 étapes mesurées de l'encodeur. En bleu, les trois que nous découpons."))
    A("")
    A(f"Les parts ne font pas 100 % : environ {fr(float(np.mean(list(hors.values()))), 0)} % de "
      f"l'énergie du processus (et {fr(float(np.mean(list(hors_duree.values()))), 0)} % de son "
      f"temps) se passe en dehors des 10 étapes instrumentées (lecture des fichiers, écriture du "
      f"flux, calcul des métriques de qualité).")
    A("")

    A("### 2.2 La génération des patches, découpée en 5")
    A("")
    A("Cette étape est mesurée **directement** par le compteur d'énergie, sous-étape par "
      "sous-étape. Deux des cinq sous-étapes portent presque toute la consommation, et "
      "laquelle des deux domine **dépend du contenu** :")
    A("")
    A(N.figure("q2_patch_generation.png",
               "La génération des patches, découpée. Les barres hachurées sont "
               "mesurées sur des intervalles trop courts pour être garanties."))
    A("")
    lignes = []
    for code in ["normal_estimation", "segmentation_refinement", "spatial_preparation",
                 "patch_construction_finalization", "connected_components"]:
        l = [f"**{F.NOM_ENFANT[code]}** — `{code}`"]
        for q in F.SEQS:
            x = un(sous, sequence=q, parent="patch_generation", enfant=code)
            l.append(f"{fr(x.energie_j, 1)} J ({fr(x.part_energie_pct, 1)} %)")
        x = un(sous, sequence="longdress", parent="patch_generation", enfant=code)
        l.append("mesurée" if x.statut == "ok" else "brute, intervalles courts")
        lignes.append(l)
    tot = [un(sous, sequence=q, parent="patch_generation", enfant="[total]") for q in F.SEQS]
    lignes.append(["**Total de l'étape** — `patch_generation`",
                   f"**{fr(tot[0].energie_j, 1)} J**", f"**{fr(tot[1].energie_j, 1)} J**",
                   "mesurée"])
    A(N.titre_tableau("Énergie de chaque sous-étape, au réglage de référence."))
    A("")
    A(tableau(["Sous-étape (nom dans le code)", "longdress", "soldier", "Mesure"],
              lignes, ["---", "--:", "--:", "---"]))
    A("")
    A(f"**Ce que ça apprend.** Sur longdress, le calcul des normales domine "
      f"({fr(ns['longdress'].part_energie_pct, 0)} % contre {fr(sr['longdress'].part_energie_pct, 0)} % "
      f"pour le raffinement). Sur soldier, c'est l'inverse : le raffinement passe à "
      f"{fr(sr['soldier'].part_energie_pct, 0)} % et les normales tombent à "
      f"{fr(ns['soldier'].part_energie_pct, 0)} %. Autrement dit, **le levier le plus utile n'est "
      f"pas le même selon le nuage de points**. C'est une information que l'énergie "
      f"totale, seule, ne pouvait pas donner.")
    A("")
    assert ns["longdress"].part_energie_pct > sr["longdress"].part_energie_pct
    assert sr["soldier"].part_energie_pct > ns["soldier"].part_energie_pct
    A("**Fiabilité des trois sous-étapes hachurées.** Ces trois sous-étapes sont appelées "
      "plusieurs fois par encodage ; certains de ces appels sont si courts que le compteur ne "
      "les garantit pas. Leur énergie brute existe, mais on peut tester si elle est crédible "
      "en calculant la puissance qu'elle implique (énergie divisée par durée) :")
    A("")
    lignes = []
    for code in ["normal_estimation", "segmentation_refinement", "spatial_preparation",
                 "patch_construction_finalization", "connected_components"]:
        a, b = un(fia, sequence="longdress", enfant=code), un(fia, sequence="soldier", enfant=code)
        lignes.append([f"**{F.NOM_ENFANT[code]}**",
                       f"{fr(a.appels, 0)} (dont {pluriel(a.courts, 'court')})",
                       f"{fr(a.duree_ms, 0)} / {fr(b.duree_ms, 0)} ms",
                       f"{fr(a.puissance_w, 1)} / {fr(b.puissance_w, 1)} W",
                       "fiable" if a.statut == "ok" else "à lire avec prudence"])
    a, b = un(fia, sequence="longdress", enfant="run_complet"), un(fia, sequence="soldier", enfant="run_complet")
    lignes.append(["**run complet** (repère)", "1", f"{fr(a.duree_ms, 0)} / {fr(b.duree_ms, 0)} ms",
                   f"{fr(a.puissance_w, 1)} / {fr(b.puissance_w, 1)} W", "repère"])
    A(N.titre_tableau("Puissance impliquée par l'énergie brute de chaque sous-étape (moyenne des 216 "
                      "encodages ; longdress / soldier)."))
    A("")
    A(tableau(["Sous-étape", "Appels par encodage", "Durée moyenne", "Puissance impliquée", "Verdict"],
              lignes, ["---", "---", "--:", "--:", "---"]))
    A("")
    A(f"Les deux sous-étapes fiables tirent {fr(min(fiables_w), 1)} à {fr(max(fiables_w), 1)} W et le "
      f"run complet {fr(min(run_w.values()), 1)} à {fr(max(run_w.values()), 1)} W. Pour les "
      f"composantes connexes, la puissance implicite est de {fr(cc_w[0], 1)} W sur longdress contre "
      f"{fr(cc_w[1], 1)} W sur soldier : le double pour la même opération, ce qui n'est pas "
      f"physique, c'est du bruit de mesure (heureusement, cette sous-étape pèse moins de 1 %). La "
      f"préparation spatiale n'a qu'un appel court sur cinq, mais sa puissance implicite "
      f"({fr(puiss('longdress', 'spatial_preparation'), 1)} et {fr(puiss('soldier', 'spatial_preparation'), 1)} W) "
      f"dépasse celle du run entier : son énergie est plutôt **surestimée**. Nous lisons donc ces "
      f"trois parts comme des ordres de grandeur, sans en tirer de conclusion fine.")
    A("")

    A("### 2.3 Les deux encodages vidéo, découpés en 5")
    A("")
    A("Ici il faut être précis sur **ce qui est mesuré et ce qui ne l'est pas**. L'énergie "
      "de l'étape entière est mesurée par le compteur. L'énergie de chaque sous-étape, "
      "elle, est **estimée** : l'instrumentation mesure le *temps* passé dans chaque "
      "sous-étape (échantillonnage toutes les 5 ms), puis répartit l'énergie du parent "
      "proportionnellement à ce temps. Ce n'est donc pas une mesure indépendante, et la "
      "somme des enfants retombe exactement sur le parent **par construction**, ce qui ne "
      "valide rien.")
    A("")
    A(N.figure("q2_encodages_video.png",
               "Les deux encodages vidéo, découpés. L'énergie des sous-étapes est "
               "estimée à partir du temps, pas mesurée."))
    A("")
    A(f"**Ce que ça apprend.** Le classement est net et identique sur les deux séquences "
      f"et les deux encodages : la **décision de mode** (l'encodeur HEVC essaie plusieurs "
      f"façons de prédire chaque bloc et garde la meilleure) prend {fr(md_min, 0)} à "
      f"{fr(md_max, 0)} % de l'étape, et la **transformée et quantification** environ un "
      f"tiers. Les trois autres sous-étapes réunies pèsent au plus {fr(autres_hm_max, 1)} % "
      f"(le maximum est atteint par l'encodage attribut de longdress). Si l'on veut "
      f"économiser sur l'encodage vidéo, c'est donc du côté des réglages de recherche de "
      f"mode de HM qu'il faut aller, pas du côté du codage entropique.")
    A("")
    A("**Et quand on change le QP ?** C'est la vraie raison de découper ces deux encodages : "
      "le QP est le paramètre qui les pilote. La hauteur totale de chaque barre ci-dessous est "
      "l'énergie mesurée de l'étape ; son découpage interne reste estimé.")
    A("")
    A(N.figure("q2_qp_enfants.png",
               "Énergie des encodages vidéo selon le QP, avec le découpage estimé en transformée "
               "et quantification, décision de mode et autres sous-étapes."))
    A("")
    A(f"Entre le QP le plus bas et le plus haut que nous avons testés, la **transformée et la "
      f"quantification perdent {fr(tq_min, 0)} à {fr(tq_max, 0)} % de leur énergie estimée**, contre "
      f"{fr(md_min_c, 0)} à {fr(md_max_c, 0)} % pour la décision de mode. Une explication "
      f"plausible, que nous n'avons pas vérifiée : plus le QP est grand, moins il reste de "
      f"coefficients non nuls à transformer et à coder, alors que la recherche de mode doit "
      f"toujours essayer ses prédictions. En tout cas, la décision de mode pèse de plus en plus "
      f"lourd dans l'étape quand le QP monte ({fr(un(qpe, parametre='geometryQP', sequence='longdress', valeur=10).part_md_pct, 0)} % "
      f"à QP 10, {fr(un(qpe, parametre='geometryQP', sequence='longdress', valeur=38).part_md_pct, 0)} % "
      f"à QP 38 pour la géométrie de longdress).")
    A("")
    A(f"**Un plateau à connaître pour le QP attribut.** Au-delà de QP 42, l'énergie de "
      f"l'encodage attribut ne baisse plus : elle varie de seulement "
      f"{fr(plateau['longdress'], 0)} % (longdress) et {fr(plateau['soldier'], 0)} % (soldier) entre "
      f"QP 42 et QP 48. Pendant ce temps, la qualité couleur (PSNR Y) continue de chuter de "
      f"{fr(couleur_perdue['longdress'], 1)} dB et {fr(couleur_perdue['soldier'], 1)} dB. Monter "
      f"au-delà de 42 fait donc perdre de la qualité pour une économie négligeable "
      f"(au plus {fr(max(plateau.values()), 0)} %).")
    A("")

    A("### 2.4 Ce que le découpage apporte vraiment")
    A("")
    A("Le découpage n'est pas qu'une description : il **rend visibles des effets que "
      "l'énergie totale noie**. Chaque paramètre agit sur une sous-étape précise, et "
      "l'effet y est bien plus grand que sur le run complet.")
    A("")
    A(N.figure("q2_gain_visibilite.png",
               "Le même changement de *k*, vu sur le run complet (carrés creux) "
               "et sur la sous-étape qu'il pilote (ronds pleins)."))
    A("")
    A(f"Pour *k*, l'effet mesuré sur la sous-étape est {fr(amp.min(), 0)} à {fr(amp.max(), 0)} fois "
      f"plus grand que sur le run complet. Il faut le dire clairement : ce gain ne vient **pas** "
      f"d'un intervalle plus étroit. L'IC moyen est même plus large sur la sous-étape "
      f"({fr(ic_et, 1)} points de pourcentage contre {fr(ic_run, 1)} sur le run complet) ; "
      f"c'est le **signal** qui grandit plus vite que l'incertitude.")
    A("")
    A(N.titre_tableau(f"Combien de cellules (sur {n_cells}) montrent un effet, avant et après "
                      f"correction de Holm."))
    A("")
    A(tableau(["Ce qu'on mesure", "IC 95 % sans zéro (non corrigé)", "Après correction de Holm",
               "IC moyen (points de %)"],
              [["Énergie du run complet", f"{nc_run} sur {n_cells}", f"{ho_run} sur {n_cells}",
                fr(ic_run, 1)],
               ["Énergie de la sous-étape ciblée", f"{nc_et} sur {n_cells}", f"{ho_et} sur {n_cells}",
                fr(ic_et, 1)]],
              ["---", "--:", "--:", "--:"]))
    A("")
    A(f"Avec {n_rep} répétitions, la correction de Holm sur {n_cells} comparaisons est très "
      f"sévère : elle ne laisse passer que {ho_et} cellules sur la sous-étape et {ho_run} sur le "
      f"run complet. Le découpage aide donc réellement ({nc_et} contre {nc_run} avant correction, "
      f"{ho_et} contre {ho_run} après), mais **la plupart de nos effets restent exploratoires** : "
      f"il faudrait plus de répétitions pour les confirmer individuellement.")
    A("")
    A("Y a-t-il au moins une cohérence entre les deux niveaux ? Oui : si le découpage est juste, "
      "l'effet sur le run complet doit se **déduire** de celui de la sous-étape (sa part dans le "
      "run multipliée par sa variation).")
    A("")
    A(N.figure("q2_prediction.png",
               "Variation prédite à partir de la sous-étape contre variation mesurée sur le run "
               "complet, pour les 64 cellules."))
    A("")
    A(f"Pour {n_pred} cellules sur {n_cells}, la prédiction tombe dans l'intervalle de confiance "
      f"du run complet (pente {fr(pente, 2)}, R² {fr(rv ** 2, 2)}). Le QP géométrie fait exception "
      f"à la marge : sa pente est de {fr(pente_par['geometryQP'], 2)}, c'est-à-dire que le run "
      f"baisse plus que ne le prédit son seul encodage de géométrie, parce que d'autres étapes "
      f"bougent aussi avec ce QP. Pour *k*, la sous-étape prédit {sg(k5_pred['longdress'], 1)} % "
      f"(longdress) et {sg(k5_pred['soldier'], 1)} % (soldier) à *k* = {k_min}, contre "
      f"{sg(k_bas['longdress'].run_pct, 1)} % et {sg(k_bas['soldier'].run_pct, 1)} % mesurés.")
    A("")
    A("Les deux sous-étapes de la génération des patches mesurées directement répondent de "
      "façon proportionnelle à leur paramètre, ce qui donne un coût unitaire utilisable :")
    A("")
    A(N.figure("q2_cout_unitaire.png",
               "Le coût d'un voisin supplémentaire et d'une itération supplémentaire."))
    A("")
    lignes = []
    for q in F.SEQS:
        k_, i_ = k_pente[q], it_pente[q]
        lignes.append([q, f"{fr(k_.j_par_unite, 2)} J par voisin", f"{fr(k_.r2_energie, 3)}",
                       f"{fr(i_.j_par_unite, 2)} J par itération", f"{fr(i_.r2_energie, 3)}"])
    A(N.titre_tableau("Coût unitaire mesuré sur la sous-étape concernée."))
    A("")
    A(tableau(["Séquence", "Calcul des normales", "R²", "Raffinement", "R²"],
              lignes, ["---", "--:", "--:", "--:", "--:"]))
    A("")
    A(f"La proportionnalité est franche (R² d'au moins {fr(r2_min, 3)} sur les quatre "
      f"ajustements). Concrètement : passer de *k* = 16 à *k* = {k_min} fait baisser le calcul des "
      f"normales de {fr(abs(k_bas['longdress'].etape_pct), 1)} % "
      f"{borne(k_bas['longdress'].etape_pct, k_bas['longdress'].etape_ic95)} sur longdress "
      f"et de {fr(abs(k_bas['soldier'].etape_pct), 1)} % "
      f"{borne(k_bas['soldier'].etape_pct, k_bas['soldier'].etape_ic95)} sur soldier ; "
      f"monter à *k* = {k_max} le fait exploser de "
      f"{sg(k_haut['longdress'].etape_pct, 0)} % "
      f"{borne(k_haut['longdress'].etape_pct, k_haut['longdress'].etape_ic95, 0)} et "
      f"{sg(k_haut['soldier'].etape_pct, 0)} % "
      f"{borne(k_haut['soldier'].etape_pct, k_haut['soldier'].etape_ic95, 0)}.")
    A("")
    A(f"Le raffinement, lui, était le point faible du suivi du 16/11 : nous ne pouvions "
      f"pas conclure. Le découpage tranche : à {it_max} itérations, sa consommation monte "
      f"de {sg(it_haut['longdress'].etape_pct, 1)} % "
      f"{borne(it_haut['longdress'].etape_pct, it_haut['longdress'].etape_ic95)} sur "
      f"longdress et {sg(it_haut['soldier'].etape_pct, 1)} % "
      f"{borne(it_haut['soldier'].etape_pct, it_haut['soldier'].etape_ic95)} sur soldier. "
      f"**Les itérations sont donc un vrai levier sur leur sous-étape**, même si leur "
      f"effet sur l'encodage entier reste petit.")
    A("")

    A("### 2.5 Un point que nous n'expliquons pas : la préparation spatiale")
    A("")
    A(f"En parcourant les sous-étapes, nous avons trouvé une anomalie que nous ne savons pas "
      f"expliquer. Sur longdress, l'énergie brute de la **préparation spatiale** tombe de "
      f"{fr(e_haut, 1)} J (*k* de 16 à 64) à {fr(e_bas, 1)} J (*k* de 5 à 8), soit "
      f"{fr(palier_e, 0)} %, alors que sa durée ne change que de {fr(palier_d, 0)} %. Autrement "
      f"dit, la **puissance** implicite passe de {fr(w_haut, 1)} W à {fr(w_bas, 1)} W.")
    A("")
    A(N.figure("q2_spatial.png",
               "Énergie et durée de la préparation spatiale selon *k*. Un palier d'énergie "
               "sans palier de durée, sur longdress seulement."))
    A("")
    A(f"Ce que nous avons vérifié : (1) le palier est **net** — pour chacun des trois blocs, "
      f"toutes les valeurs de *k* de 5 à 8 sont sous toutes celles de *k* de 16 à 64 ; (2) il "
      f"n'est **pas lié à l'ordre d'exécution** : dans chaque bloc, les encodages à *k* bas et à "
      f"*k* haut sont mélangés dans le temps ; (3) il est **absent sur soldier** "
      f"({sg(so_e, 1)} %). Or cette étape est censée précéder le calcul des normales (c'est ce que "
      f"suggèrent son nom et l'ordre du code de segmentation, sans que nous puissions le "
      f"confirmer) : *k* ne devrait donc pas l'influencer. Pistes : une frontière de mesure de "
      f"l'instrumentation (le code "
      f"instrumenté n'est pas dans notre dépôt, nous ne pouvons pas la vérifier), l'effet d'un "
      f"seul appel court sur cinq, ou un effet de cache. **Rien de tout cela n'est démontré.** "
      f"Nous proposons de relancer *k* = 8 et *k* = 16 en alternance sur longdress, avec plus "
      f"de blocs.")
    A("")

    # =================================================================
    # Q3
    # =================================================================
    A("## Q3 — Pourquoi la qualité ne change-t-elle pas quand on change *k* ?")
    A("")
    A("C'est la question la plus intéressante des trois, parce que la réponse n'est pas "
      "« la mesure est mauvaise » : la qualité est parfaitement reproductible (au même "
      "réglage, le flux binaire produit est identique au bit près). La qualité ne bouge "
      "pas **parce que le mécanisme interne ne lui laisse presque aucune place pour bouger**. "
      "Précision importante : « la qualité ne change pas » ne veut pas dire « rien ne change », "
      "comme le montre le débit.")
    A("")

    A("### 3.1 Le constat : seuls les QP déplacent la qualité")
    A("")
    A(N.figure("q3_qualite.png",
               "Écart de qualité entre le meilleur et le pire réglage, pour chacun "
               "des 4 paramètres, sur tout le domaine testé."))
    A("")
    lignes = []
    for p in [K, IT, "geometryQP", "attributeQP"]:
        for q in F.SEQS:
            x = un(qual, parametre=p, sequence=q)
            lignes.append([f"**{F.NOM_PARAM[p]}**", q, f"{fr(x.etendue_geo_db, 2)} dB",
                           f"{fr(x.etendue_y_db, 2)} dB", f"{fr(x.etendue_u_db, 2)} dB",
                           f"{fr(x.etendue_v_db, 2)} dB", f"{fr(x.etendue_debit_pct, 0)} %",
                           f"{fr(x.etendue_energie_pct, 0)} %"])
    A(N.titre_tableau("Ce que chaque paramètre déplace, sur tout son domaine testé."))
    A("")
    A(tableau(["Paramètre", "Séquence", "Géométrie", "Couleur Y", "Couleur U", "Couleur V", "Débit",
               "Énergie"], lignes, ["---", "---", "--:", "--:", "--:", "--:", "--:", "--:"]))
    A("")
    kq = un(qual, parametre=K, sequence="longdress")
    gq = un(qual, parametre="geometryQP", sequence="longdress")
    itq = un(qual, parametre=IT, sequence="longdress")
    A(f"Le contraste est frappant : faire varier *k* d'un facteur {fr(k_max / k_min, 1)} "
      f"change la géométrie de {fr(kq.etendue_geo_db, 2)} dB — une quantité invisible — "
      f"mais change l'énergie de {fr(kq.etendue_energie_pct, 0)} %. Le QP géométrie, lui, "
      f"déplace la qualité de {fr(gq.etendue_geo_db, 1)} dB. **Un paramètre coûte sans "
      f"rien rapporter ; l'autre fait un vrai échange.** Les itérations, elles, ne changent la "
      f"qualité que de {fr(it_q_max, 2)} dB au plus (géométrie, Y, U ou V), mais **le débit de "
      f"{fr(itq.etendue_debit_pct, 0)} %** "
      f"(contre {fr(kq.etendue_debit_pct, 0)} % pour *k*) : nous y revenons au §3.3.")
    A("")
    A(N.figure("q3_arbitrage.png",
               "Qualité en fonction de l'énergie dépensée. À gauche le QP : la "
               "courbe monte. À droite *k* : elle est plate."))
    A("")

    A("### 3.2 L'explication pour *k*, lue dans le code")
    A("")
    A("Voici la chaîne complète, de *k* jusqu'à la qualité :")
    A("")
    A("1. ***k* sert à calculer une normale.** Pour chaque point, TMC2 prend ses *k* "
      "voisins les plus proches et en déduit la direction perpendiculaire à la surface "
      "locale (une analyse en composantes principales). Plus *k* est grand, plus ce "
      "calcul est long — d'où le coût en énergie, bien réel.")
    A("2. **Cette normale ne sert qu'à choisir un plan de projection.** C'est le point "
      "décisif. La normale n'est pas stockée dans le flux ; elle sert à une seule "
      "décision : parmi **6 directions possibles**, laquelle est la plus proche de la "
      f"normale (c'est aussi ce que décrivent Liu et al., 2019, page {liu_page}). Le code prend "
      f"simplement le maximum :")
    A("")
    A("   ```cpp")
    A("   // PCCPatchSegmenter.cpp — initialSegmentation")
    A("   double bestScore = normal * orientations[0];")
    A("   for (size_t j = 1; j < orientationCount; ++j) {   // orientationCount = 6")
    A("     const double score = normal * orientations[j] * weightValue[j];")
    A("     if (score > bestScore) { bestScore = score; clusterIndex = j; }")
    A("   }")
    A("   partition[i] = clusterIndex;   // le point est rangé dans un des 6 groupes")
    A("   ```")
    A("")
    A("3. **Une petite rotation de la normale ne change presque jamais le gagnant.** "
      "Les 6 directions sont les trois axes et leurs opposés : "
      "(±1, 0, 0), (0, ±1, 0), (0, 0, ±1). Deux directions voisines font donc 90° "
      "entre elles, et la frontière qui sépare deux groupes se trouve à 45° de "
      "chacune. Pour qu'un point change de groupe, il faut que sa normale franchisse "
      "cette frontière à 45°. Or passer de *k* = 8 à *k* = 16 ne fait que lisser la "
      "normale de quelques degrés : la grande majorité des points devrait donc rester du même "
      "côté. (Nous ne l'avons pas mesuré directement ; la figure suivante en donne une preuve "
      "indirecte.)")
    A("4. **Donc les patches changent très peu, et le flux aussi.**")
    A("")
    A(N.figure("q3_debit.png",
               "Débit total et métadonnées des patches selon *k* (à gauche) et selon les "
               "itérations (à droite), même échelle sur chaque ligne."))
    A("")
    A(f"La colonne de gauche de la figure {N.fig['q3_debit.png']} est la vérification de ce "
      f"raisonnement. Si les patches changeaient beaucoup, la taille du flux bougerait beaucoup. "
      f"Or, sur un facteur {fr(k_max / k_min, 1)} en *k*, le débit total ne varie que de "
      f"{fr(min(deb[deb.parametre == K].debit_pct), 1)} % à "
      f"{sg(max(deb[deb.parametre == K].debit_pct), 1)} %. Il faut cependant être exact : "
      f"**il y a une petite tendance**, et elle est nette. Le débit diminue quand *k* augmente "
      f"(corrélation de rang de {fr(rho['longdress'][0], 2)} sur longdress et "
      f"{fr(rho['soldier'][0], 2)} sur soldier avec log *k*) ; à *k* = {k_min}, le flux est "
      f"plus gros de {fr(dk(K, 'longdress', k_min).debit_pct, 1)} % (longdress) et de "
      f"{fr(dk(K, 'soldier', k_min).debit_pct, 1)} % (soldier) qu'à *k* = 16. Cela "
      f"confirme l'explication plutôt que de la contredire : les patches changent un peu, "
      f"donc le flux change un peu ; ils ne changent pas assez pour déplacer la qualité.")
    A("")
    A("**Une vérification de contrôle, qui ferme la démonstration côté géométrie.** Le QP attribut "
      "change uniquement la compression des couleurs. Si notre explication est juste, il ne doit "
      "**rien** changer à la géométrie. C'est exactement ce qu'on observe : sur les deux "
      "séquences et les 9 valeurs de QP attribut, le PSNR de géométrie est identique à "
      "**0,00 dB près**, et le débit géométrie comme celui de l'occupation ne bougent pas d'un "
      "octet. La chaîne géométrie et la chaîne couleur sont bien indépendantes.")
    A("")

    A("### 3.3 Et les itérations ? Le même constat, un mécanisme différent")
    A("")
    a_l, a_s = dk(IT, "longdress", it_min), dk(IT, "soldier", it_min)
    A(f"Le raffinement de la segmentation lisse le découpage en groupes : plus il y a "
      f"d'itérations, moins il reste de petits morceaux isolés. Avec {it_min} seule itération, "
      f"les **métadonnées qui décrivent les patches grossissent de "
      f"{paire(a_l.meta_pct, a_s.meta_pct, 0, True)}**, et le flux d'occupation de "
      f"{paire(a_l.occupation_pct, a_s.occupation_pct, 0, True)} ; avec {it_max} itérations, "
      f"les métadonnées rétrécissent de "
      f"{paire(abs(dk(IT, 'longdress', it_max).meta_pct), abs(dk(IT, 'soldier', it_max).meta_pct), 0)}. "
      f"Contrairement à *k* (colonne de gauche "
      f"de la figure {N.fig['q3_debit.png']}), les itérations **changent donc fortement les "
      f"patches** : on le voit à l'échelle commune des deux colonnes. Nous n'avons pas compté les "
      f"patches eux-mêmes ; leur nombre est une interprétation de la hausse des métadonnées.")
    A("")
    A(f"Pourquoi la qualité ne suit-elle pas ? Parce que la qualité est fixée par la "
      f"quantification (le QP), pas par la façon de découper la surface : le découpage change "
      f"**combien d'octets décrivent la forme**, pas **la finesse** avec laquelle chaque patch est "
      f"codé. Les chiffres le confirment : avec {it_min} itération, le débit monte de "
      f"{sg(a_l.debit_pct, 1)} % et {sg(a_s.debit_pct, 1)} %, et la qualité ne gagne que "
      f"{fr(a_l.d_psnr_geo_db, 2)} dB et {fr(a_s.d_psnr_geo_db, 2)} dB en géométrie. Pour comparer, le QP "
      f"géométrie rapporte {fr(db_par_pct_qp[0], 3)} dB (longdress) et {fr(db_par_pct_qp[1], 3)} dB (soldier) "
      f"par pour cent de débit supplémentaire ; les itérations n'en rapportent que "
      f"{fr(it_db_par_pct[0], 3)} et {fr(it_db_par_pct[1], 3)}, soit {fr(db_par_pct_qp[0] / it_db_par_pct[0], 1)} "
      f"et {fr(db_par_pct_qp[1] / it_db_par_pct[1], 1)} fois moins. Les octets ajoutés par un raffinement "
      f"insuffisant sont donc surtout de la description de patches, pas de la qualité. C'est notre "
      f"lecture ; elle reste à confirmer par un comptage des patches.")
    A("")

    A("### 3.4 Bilan : que faire de ces trois paramètres ?")
    A("")

    def qp_ligne(p, v, q):
        e = un(eff, parametre=p, sequence=q, valeur=v)
        c = un(qpe, parametre=p, sequence=q, valeur=v)
        ref = un(qpe, parametre=p, sequence=q, valeur=F.BASE[p])
        return e, c, ref
    lignes = []
    for q in F.SEQS:
        e = k_bas[q]
        d = dk(K, q, k_min)
        lignes.append([f"*k* = {k_min} ({q})",
                       f"{sg(e.run_pct, 1)} % {borne(e.run_pct, e.run_ic95)}",
                       f"{sgdb(d.d_psnr_geo_db)} dB / {sgdb(d.d_psnr_y_db)} dB",
                       f"{sg(d.debit_pct, 1)} %"])
    for q in F.SEQS:
        e = it_bas[q]
        d = dk(IT, q, it_min)
        lignes.append([f"{it_min} itération ({q})",
                       f"{sg(e.run_pct, 1)} % {borne(e.run_pct, e.run_ic95)}",
                       f"{sgdb(d.d_psnr_geo_db)} dB / {sgdb(d.d_psnr_y_db)} dB",
                       f"{sg(d.debit_pct, 1)} %"])
    for q in F.SEQS:
        e, c, ref = qp_ligne("geometryQP", 38, q)
        lignes.append([f"QP géométrie 38 ({q})",
                       f"{sg(e.run_pct, 1)} % {borne(e.run_pct, e.run_ic95)}",
                       f"{sgdb(c.psnr_geo - ref.psnr_geo)} dB / {sgdb(c.psnr_y - ref.psnr_y)} dB",
                       f"{sg(c.debit_pct, 1)} %"])
    A(N.titre_tableau("Effet d'un réglage extrême sur l'énergie, la qualité (géométrie / couleur) "
                      "et le débit, par rapport à la référence."))
    A("")
    A(tableau(["Réglage", "Énergie du run complet", "Qualité (géométrie / Y)", "Débit"],
              lignes, ["---", "--:", "--:", "--:"]))
    A("")
    # Garde-fous de ce que le verdict affirme.
    for q in F.SEQS:
        assert abs(k_bas[q].run_pct) < k_bas[q].run_ic95, "l'IC de k=5 ne contient plus zero"
        assert abs(it_bas[q].run_pct) < it_bas[q].run_ic95, "l'IC de 1 iteration ne contient plus zero"
        assert un(pred, parametre=K, sequence=q, valeur=k_min).dans_ic, "prediction hors IC (k=5)"
        assert abs(dk(K, q, k_min).d_psnr_geo_db) < 0.05 and abs(dk(K, q, k_min).d_psnr_y_db) < 0.1
        assert k_bas[q].etape_pct < -40 and np.sign(k5_pred[q]) == np.sign(k_bas[q].run_pct)
    eco_k = [abs(k_bas[q].run_pct) for q in F.SEQS]
    debit_k = [dk(K, q, k_min).debit_pct for q in F.SEQS]
    gain_it50 = [abs(dk(IT, q, it_max).debit_pct) for q in F.SEQS]
    assert max(gain_it50) < 1.5
    A(f"- **Le nombre de voisins *k*** est le seul candidat à une économie sans perte de qualité "
      f"visible : à *k* = {k_min}, la qualité bouge d'au plus "
      f"{fr(max(abs(dk(K, q, k_min).d_psnr_geo_db) for q in F.SEQS), 2)} dB en géométrie et "
      f"{fr(max(abs(dk(K, q, k_min).d_psnr_y_db) for q in F.SEQS), 2)} dB en couleur (Y). Mais "
      f"**ce n'est pas gratuit** : le débit augmente de {fr(debit_k[0], 1)} % et {fr(debit_k[1], 1)} %. "
      f"Et l'économie d'énergie sur le run complet ({sg(k_bas['longdress'].run_pct, 1)} % et "
      f"{sg(k_bas['soldier'].run_pct, 1)} %) a un IC qui contient zéro dans les deux cas : prise "
      f"isolément, elle n'est pas conclue. Trois éléments la rendent crédible : (i) la sous-étape "
      f"qu'elle pilote baisse nettement ({fr(abs(k_bas['longdress'].etape_pct), 0)} % et "
      f"{fr(abs(k_bas['soldier'].etape_pct), 0)} %), (ii) cette baisse prédit une économie du même "
      f"ordre sur le run ({sg(k5_pred['longdress'], 1)} % et {sg(k5_pred['soldier'], 1)} %, dans "
      f"l'IC mesuré), (iii) les effets de ce lot recoupent ceux du 15/11 ({n_rep_ok} sur "
      f"{n_rep_tot} de même signe, voir la Q4). Verdict : **une économie modeste, d'environ "
      f"{fr(min(eco_k), 0)} à {fr(max(eco_k), 0)} %, quasiment sans perte de qualité, mais avec "
      f"{fr(min(debit_k), 0)} à {fr(max(debit_k), 0)} % de débit en plus.**")
    A(f"- **Les itérations** ne sont pas intéressantes à réduire : l'économie sur le run complet "
      f"est petite ({sg(it_bas['longdress'].run_pct, 1)} % et {sg(it_bas['soldier'].run_pct, 1)} %, IC "
      f"contenant zéro) pour un débit de {sg(dk(IT, 'longdress', it_min).debit_pct, 1)} % à "
      f"{sg(dk(IT, 'soldier', it_min).debit_pct, 1)} %. Les augmenter jusqu'à {it_max} ne fait "
      f"gagner que {fr(gain_it50[0], 1)} % et {fr(gain_it50[1], 1)} % de débit, au prix de "
      f"{sg(it_haut['longdress'].etape_pct, 0)} % et {sg(it_haut['soldier'].etape_pct, 0)} % d'énergie "
      f"sur leur sous-étape.")
    A("- **Les deux QP** sont les seuls vrais leviers de l'échange énergie/qualité. Le QP "
      "géométrie à 38 économise de l'énergie avec une vraie perte de qualité ; le QP attribut "
      "plafonne au-delà de 42 (§2.3).")
    A("")
    A("**Ce qui manque encore pour la Q3.** Nous n'avons mesuré ni *la part de points qui "
      "changent réellement de plan* entre deux valeurs de *k*, ni le *nombre de patches*. C'est "
      "la mesure qui transformerait notre explication en preuve directe : il suffit de comparer "
      "le tableau `partition[]` et le nombre de patches entre deux encodages.")
    A("")

    # =================================================================
    # Q4 : la reponse du 16/11 est-elle confirmee ?
    # =================================================================
    def cel(x, nd=1):
        """« −4,7 % [−7,0 ; −2,4] » pour le lot du 15/11 (colonnes enc15_*)."""
        return f"{sg(x.enc15_pct, nd)} % {borne(x.enc15_pct, x.enc15_ic, nd)}"

    def cel21(x, nd=1):
        return f"{sg(x.enc21_pct, nd)} % {borne(x.enc21_pct, x.enc21_ic, nd)}"
    assert psnr16_communes < psnr16, "les 0,065 dB ne viennent plus d'une autre sequence"
    assert abs(mk["longdress"].part_4_sequences_15_pct - 39) < 1 and \
        abs(mi["longdress"].part_4_sequences_15_pct - 5) < 1, "les 39 % et 5 % du 16/11 ont change"
    it_rows = rep[rep.parametre == IT]
    it15 = it_rows[it_rows.ic15_exclut_zero]
    assert not it_rows.ic21_exclut_zero.any(), "un effet d'iterations a maintenant un IC sans zero au 21/11"
    assert len(it15) == 1, "le texte parle d'UN seul effet d'iterations net au 15/11"
    assert not e16[e16.parametre == IT].signif_holm.any(), "Holm retient maintenant un effet d'iterations"
    it15_txt = f"{it15.iloc[0].etiquette}, {it15.iloc[0].sequence} : {cel(it15.iloc[0])}"
    exceptions = [f"{e.etiquette}, {e.sequence}" for _, e in rep[~rep.dans_ic15].iterrows()]
    exc_txt = f" (les exceptions : {' et '.join(exceptions)})" if exceptions else ""
    # Part des deux encodages video dans l'energie du run, par sequence (somme, pas moyenne).
    part_hm = [sum(un(rac, sequence=q, etape=e).part_energie_pct for e in HM) for q in F.SEQS]

    A("## Q4 — Comment minimiser l'énergie ? (question du 16/11, reprise)")
    A("")
    A(f"Au 16/11, notre réponse était : **passer *k* de 16 à 8**. L'énergie de l'encodeur baissait de "
      f"{sg(h16.variation_pct, 2)} % {borne(h16.variation_pct, h16.ic95_sequences, 2)} (IC entre séquences), "
      f"sans effet notable sur la qualité (au plus {fr(psnr16, 3)} dB), pour {sg(bpp16, 1)} % de débit. Cette "
      f"réponse reposait sur 240 encodages : 4 séquences, {int(seq16)} comparaisons au total, soit "
      f"{int(rep.n15.iloc[0])} par séquence.")
    A("")
    A("Le lot de Mohamed du 21/11 est un **second jeu de mesures** : autre binaire, autre jour, même "
      "machine, mêmes images, mêmes réglages. Il couvre 2 des 4 séquences (longdress et soldier). C'est "
      "l'occasion de vérifier si la réponse tient. Pour comparer sans ambiguïté, nous reprenons la "
      "**même définition de l'énergie qu'au 16/11** : la somme des 7 étapes toujours valides de "
      "l'encodeur, sans la lecture du fichier ni le calcul du PSNR. Nous avons vérifié que notre calcul "
      "retrouve la table publiée du 16/11 à l'identique, sur les 64 cellules.")
    A("")
    A(f"> **Réponse : oui, la réponse du 16/11 est confirmée sur les deux séquences communes.** "
      f"Les {len(rep)} effets mesurés sur les 8 réglages ont le même signe dans les deux lots, les flux "
      f"binaires sont identiques à l'octet, et le coût par voisin est retrouvé. Trois réserves, dites "
      f"plus bas : 2 séquences sur 4 seulement, {n_rep} comparaisons par cellule, et un gain "
      f"d'énergie qui ne vaut plus son débit sous *k* = 7.")
    A("")

    A("### 4.1 Ce que nous affirmions le 16/11, et ce que le lot du 21/11 en dit")
    A("")
    A(N.titre_tableau("Les affirmations du 16/11, une par une."))
    A("")
    deb8 = {q: kfs[q].loc[8, "debit_pct"] for q in F.SEQS}
    lignes = [
        [f"Passer *k* de 16 à 8 baisse l'énergie de l'encodeur de {fr(abs(h16.variation_pct), 2)} % "
         f"(4 séquences)",
         "**Confirmé** (2 séquences sur 4)",
         f"longdress : {cel(r8c['longdress'])} au 15/11, {cel21(r8c['longdress'])} au 21/11. "
         f"soldier : {cel(r8c['soldier'])} et {cel21(r8c['soldier'])}. Moyenne des deux : "
         f"{sg(moy_com15, 1)} % au 15/11, {sg(moy_com21, 1)} % au 21/11."],
        [f"Sans effet notable sur la qualité (au plus {fr(psnr16, 3)} dB)",
         "**Confirmé exactement**",
         f"Les flux binaires des deux lots sont identiques octet pour octet dans les {len(flux)} cellules "
         f"comparées. Les {fr(psnr16, 3)} dB viennent d'une autre séquence ; pour longdress et soldier "
         f"l'écart maximal est de {fr(psnr16_communes, 3)} dB."],
        [f"{sg(bpp16, 1)} % de débit",
         "**Confirmé exactement**",
         f"Même raison : à *k* = 8, le débit monte de {fr(deb8['longdress'], 2)} % (longdress) et de "
         f"{fr(deb8['soldier'], 2)} % (soldier)."],
        [f"Chaque voisin coûte {fr(mk['longdress'].moyenne_4_sequences_15_ms, 0)} ms ; la recherche des "
         f"voisins fait {fr(mk['longdress'].part_4_sequences_15_pct, 0)} % de la génération des patches",
         "**Confirmé, et maintenant mesuré**",
         f"Le coût déduit est retrouvé, puis mesuré directement sur la sous-étape à "
         f"{fr(100 * ecart_k, 0)} % près (§4.4)."],
        ["Les itérations : effet « non détecté »",
         "**Confirmé** sur l'encodeur, **nuancé** sur leur sous-étape",
         f"Aux réglages 5 et 20, aucun des 4 effets n'a d'intervalle sans zéro au 21/11 ; un seul en a un "
         f"au 15/11 ({it15_txt}), que la correction de Holm du 16/11 n'avait pas retenu. Mais à "
         f"{it_max} itérations, la sous-étape consomme {sg(it_haut['longdress'].etape_pct, 0)} % et "
         f"{sg(it_haut['soldier'].etape_pct, 0)} % de plus (§2.4), et leur coût par itération dépend du "
         f"contenu (§4.4)."],
        ["Les QP : économies payantes ou surcoûts",
         "**Confirmé**",
         f"Les 8 effets des deux QP ont le même signe dans les deux lots. La qualité, elle, est "
         f"identique (ligne 2)."],
        [f"L'énergie suit le temps de calcul (*k* = 8 : durée {sg(r8c['longdress'].duree15_pct, 1)} % et "
         f"{sg(r8c['soldier'].duree15_pct, 1)} % au 15/11)",
         "**Confirmé**",
         f"Au 21/11, la durée de l'encodeur à *k* = 8 baisse de {fr(abs(r8c['longdress'].duree21_pct), 1)} % "
         f"et {fr(abs(r8c['soldier'].duree21_pct), 1)} %, presque identique. Sur les 16 cellules, la "
         f"corrélation entre variation d'énergie et de durée est de {fr(corr_te, 2)}."],
        ["Loot et redandblack ; les joules absolus ; chaque effet pris isolément",
         "**Non couvert**",
         "Le lot du 21/11 n'a que 2 séquences, ses joules ne sont pas comparables à ceux du 15/11, et "
         f"avec {n_rep} comparaisons ses intervalles sont larges (§4.2)."]]
    A(tableau(["Affirmation du 16/11", "Verdict", "Ce que montre le lot du 21/11"], lignes,
              ["---", "---", "---"]))
    A("")

    A("### 4.2 Les 8 réglages, mesurés deux fois")
    A("")
    A("Pour chacun des 8 réglages du 16/11, la figure ci-dessous met côte à côte l'effet mesuré au 15/11 "
      "(5 comparaisons) et au 21/11 (3 comparaisons) sur l'énergie de l'encodeur.")
    A("")
    A(N.figure("q4_replication.png",
               "Les 8 réglages du 16/11 mesurés deux fois, sur les deux séquences communes. "
               "Carré creux : lot du 15/11. Rond plein : lot du 21/11."))
    A("")
    lignes = []
    for p, v, etiq in F.VARIANTES_16_11:
        a, b = un(rep, parametre=p, valeur=v, sequence="longdress"), un(rep, parametre=p, valeur=v, sequence="soldier")
        lignes.append([f"**{etiq}**", cel(a), cel21(a), cel(b), cel21(b)])
    A(N.titre_tableau("Énergie de l'encodeur, variation par rapport à la référence (IC 95 %)."))
    A("")
    A(tableau(["Réglage", "longdress, 15/11", "longdress, 21/11", "soldier, 15/11", "soldier, 21/11"],
              lignes, ["---", "--:", "--:", "--:", "--:"]))
    A("")
    A(f"**Ce qui est confirmé.** Les {len(rep)} effets ont le même signe dans les deux lots. Sur les "
      f"{len(net15)} cellules où l'effet du 15/11 était net (intervalle sans zéro), les {len(net15)} gardent "
      f"le même signe. La valeur du 21/11 tombe dans l'intervalle du 15/11 pour {n_dans15} cellules sur "
      f"{len(rep)}{exc_txt}, et les deux intervalles se recouvrent "
      f"dans les {int(rep.compatible.sum())}. La droite qui relie les deux lots a une pente de "
      f"{fr(reg.slope, 2)} et un R² de {fr(reg.rvalue ** 2, 2)} : les effets se retrouvent aussi en "
      f"**grandeur**. Sur le run complet (qui inclut le travail hors encodeur), {run_sig} cellules sur "
      f"{len(rep)} ont le même signe et {run_cmp} ont des intervalles qui se recouvrent.")
    A("")
    A(f"**Ce qui ne l'est pas.** Les intervalles du 21/11 sont plus larges (3 comparaisons contre 5) : "
      f"seuls {n_ic21} effets sur {len(rep)} ont, à eux seuls, un intervalle sans zéro. Le lot du 21/11 "
      f"ne démontre donc pas chaque effet isolément. Il montre que **deux jeux de mesures donnent les mêmes "
      f"signes et les mêmes ordres de grandeur**, ce qui renforce la réponse du 16/11 sans la rendre "
      f"définitive. Pour les itérations (4 cellules), l'accord de signe a peu de poids : aucun de ces "
      f"effets ne résiste à la correction de Holm.")
    A("")

    A("### 4.3 La qualité et le débit sont strictement identiques")
    A("")
    A(f"Nous avons comparé les {len(flux)} cellules communes aux deux lots (les 8 réglages et les 4 "
      f"références, sur les 2 séquences). **Dans chacune, le flux binaire fait exactement le même nombre "
      f"d'octets.** L'écart de PSNR est au plus de {fr(float(max(flux.ecart_psnr_geo_db.abs().max(), flux.ecart_psnr_y_db.abs().max())), 5)} dB, "
      f"en géométrie comme en couleur, et l'écart de débit de "
      f"{fr(float(flux.ecart_debit_pct.abs().max()), 4)} % : de simples arrondis d'affichage. C'est ce qu'on "
      f"attend d'un encodeur déterministe dont l'instrumentation ne touche pas au calcul. Les chiffres de "
      f"qualité et de débit du 16/11 sont donc **exacts pour ces deux séquences**, et non seulement "
      f"« compatibles ».")
    A("")

    A("### 4.4 Le mécanisme : déduit au 16/11, mesuré au 21/11")
    A("")
    A("Au 16/11, nous avions **déduit** le coût d'un voisin et d'une itération de la durée de la génération "
      "des patches entière, sans pouvoir la découper. Le lot du 21/11 la découpe : on peut maintenant "
      "**mesurer** ce coût directement sur la sous-étape concernée.")
    A("")
    A(N.figure("q4_mecanisme.png",
               "Coût d'un voisin (à gauche) et d'une itération (à droite) : déduit au 15/11, déduit "
               "au 21/11 par la même méthode, et mesuré directement sur la sous-étape."))
    A("")
    A(f"**Pour *k*, la déduction était juste.** Elle donnait {fr(mk['longdress'].ms_par_unite_deduit_15, 0)} ms par "
      f"voisin sur longdress et {fr(mk['soldier'].ms_par_unite_deduit_15, 0)} ms sur soldier (moyenne des 4 "
      f"séquences : {fr(mk['longdress'].moyenne_4_sequences_15_ms, 0)} ms, le chiffre du 16/11). La mesure "
      f"directe donne {fr(mk['longdress'].ms_par_unite_mesure_21, 0)} et {fr(mk['soldier'].ms_par_unite_mesure_21, 0)} ms : "
      f"un écart d'au plus {fr(100 * ecart_k, 0)} %. De même, la recherche des voisins occupe "
      f"{fr(mk['longdress'].part_totale_sous_etape_21_pct, 1)} % (longdress) et "
      f"{fr(mk['soldier'].part_totale_sous_etape_21_pct, 1)} % (soldier) du temps de la génération des patches, "
      f"là où la déduction annonçait {fr(mk['longdress'].part_deduite_15_pct, 1)} % et "
      f"{fr(mk['soldier'].part_deduite_15_pct, 1)} %. Le « {fr(mk['longdress'].part_4_sequences_15_pct, 0)} % » du "
      f"16/11 était la moyenne de 4 séquences ; il cachait cette différence de contenu.")
    A("")
    A(f"**Pour les itérations, l'ordre de grandeur tenait, pas le détail.** La déduction donnait "
      f"{fr(mi['longdress'].ms_par_unite_deduit_15, 0)} et {fr(mi['soldier'].ms_par_unite_deduit_15, 0)} ms par "
      f"itération (moyenne des 4 séquences : {fr(mi['longdress'].moyenne_4_sequences_15_ms, 0)} ms). La "
      f"mesure directe donne {fr(mi['longdress'].ms_par_unite_mesure_21, 0)} et "
      f"{fr(mi['soldier'].ms_par_unite_mesure_21, 0)} ms (moyenne : {fr(moy_it_mes, 0)} ms) : le coût d'une "
      f"itération est **{fr(rap_it_mes, 1)} fois plus grand sur soldier que sur longdress**, alors que la "
      f"déduction n'y voyait qu'un facteur {fr(rap_it_ded, 1)}. Les 10 itérations de la référence pèsent donc "
      f"{fr(mi['longdress'].part_proportionnelle_mesuree_21_pct, 1)} % de l'étape sur longdress et "
      f"{fr(mi['soldier'].part_proportionnelle_mesuree_21_pct, 1)} % sur soldier (le 16/11 disait "
      f"{fr(mi['longdress'].part_4_sequences_15_pct, 0)} % en moyenne). La déduction à partir de l'étape "
      f"entière était trop bruitée pour un effet aussi petit ; la phrase du 16/11 « retirer toute la boucle "
      f"ne ferait gagner que cela » est de plus à corriger : le minimum est **1 itération** (0 se comporte "
      f"comme 1, voir la Q1), pas zéro.")
    A("")

    A("### 4.5 Peut-on descendre sous *k* = 8 ?")
    A("")
    A("C'était la première mesure proposée le 16/11 : trouver où le gain d'énergie commence à coûter de "
      "la qualité. Le lot du 21/11 a mesuré *k* = 5, 6, 7 et 8.")
    A("")
    A(N.figure("q4_k_fin.png",
               "Descendre sous *k* = 8 : énergie de l'encodeur (mesurée et prédite) et débit, "
               "pour *k* = 5, 6, 7, 8 et 16."))
    A("")
    g5, g8 = {q: kfs[q].loc[5] for q in F.SEQS}, {q: kfs[q].loc[8] for q in F.SEQS}
    A(f"**La qualité ne bouge toujours pas** : entre *k* = 5 et *k* = 8, l'écart de PSNR reste au plus de "
      f"{fr(kf_qual, 2)} dB, en géométrie comme sur chacune des trois composantes de couleur (Y, U, V). "
      f"**L'énergie mesurée est plate, mais incertaine** : "
      f"de {sg(kfs['longdress'].loc[[5, 6, 7, 8], 'enc_mesure_pct'].max(), 1)} à "
      f"{sg(kfs['longdress'].loc[[5, 6, 7, 8], 'enc_mesure_pct'].min(), 1)} % sur longdress et de "
      f"{sg(kfs['soldier'].loc[[5, 6, 7, 8], 'enc_mesure_pct'].max(), 1)} à "
      f"{sg(kfs['soldier'].loc[[5, 6, 7, 8], 'enc_mesure_pct'].min(), 1)} % sur soldier, avec des intervalles "
      f"de ±{fr(float(kf_mes.enc_ic95.min()), 1)} à ±{fr(float(kf_mes.enc_ic95.max()), 1)} points : "
      f"3 comparaisons ne séparent pas *k* = 5 de *k* = 8.")
    A("")
    A(f"On peut en revanche **prédire** l'énergie à partir de la sous-étape des normales, qui, elle, baisse "
      f"nettement et régulièrement (part des normales dans l'encodeur × sa variation). La prédiction tombe dans "
      f"l'intervalle mesuré pour les {len(kf[~kf.est_reference])} cellules. Elle annonce, de *k* = 8 à *k* = 5, "
      f"{fr(abs(g5['longdress'].enc_predit_pct - g8['longdress'].enc_predit_pct), 1)} points d'énergie de plus "
      f"sur longdress et {fr(abs(g5['soldier'].enc_predit_pct - g8['soldier'].enc_predit_pct), 1)} sur soldier, "
      f"pour {fr(g5['longdress'].debit_pct - g8['longdress'].debit_pct, 1)} et "
      f"{fr(g5['soldier'].debit_pct - g8['soldier'].debit_pct, 1)} points de débit de plus. Rapporté au débit, "
      f"la première dose (de 16 à 8) rapporte {fr(dose['longdress'][0], 1)} et {fr(dose['soldier'][0], 1)} points "
      f"d'énergie par point de débit ; la seconde (de 8 à 5) n'en rapporte que {fr(dose['longdress'][1], 1)} "
      f"et {fr(dose['soldier'][1], 1)}, soit **{fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins**.")
    A("")
    rat67 = [deb_k[q][6] / deb_k[q][7] for q in F.SEQS]
    A(f"**Conclusion.** Le débit est **multiplié par {fr(min(rat67), 1)} à {fr(max(rat67), 1)}** entre "
      f"*k* = 7 ({fr(deb_k['longdress'][7], 1)} % sur longdress, "
      f"{fr(deb_k['soldier'][7], 1)} % sur soldier) et *k* = 6 ({fr(deb_k['longdress'][6], 1)} % et "
      f"{fr(deb_k['soldier'][6], 1)} %). *k* = 8 et *k* = 7 sont donc les compromis raisonnables : leur "
      f"différence ({fr(d78['longdress'][0], 1)} et {fr(d78['soldier'][0], 1)} point d'énergie prédit, "
      f"{fr(d78['longdress'][1], 1)} et {fr(d78['soldier'][1], 1)} point de débit) est sous la précision de nos "
      f"mesures, et nous ne les départageons pas. En dessous de 7, l'énergie qu'on gagne encore ne "
      f"compense plus le débit, mais c'est un choix qui dépend de ce qui compte le plus pour l'article (voir "
      f"les questions plus bas). Cette prédiction n'est pas une mesure ; *k* = 4 et *k* = 12 n'ont pas été "
      f"essayés.")
    A("")
    run8 = {q: un(eff, parametre=K, sequence=q, valeur=8) for q in F.SEQS}
    A(f"Sur le run complet, qui inclut le travail hors encodeur, le même passage de 16 à 8 donne "
      f"{sg(run8['longdress'].run_pct, 1)} % et {sg(run8['soldier'].run_pct, 1)} % (§3.4 pour *k* = 5, "
      f"1 itération et QP géométrie 38).")
    A("")

    A("### 4.6 Où en sont les quatre mesures proposées le 16/11")
    A("")
    lignes = [
        ["1", "*k* = 4, 6, 8, 12, 16", "**Faite en partie**",
         f"*k* = 5, 6, 7, 8 mesurés (§4.5). Restent *k* = 4 et *k* = 12."],
        ["2", "nombre de threads : 1, 2, 4, 6, 12", "**Pas faite**",
         "Les 216 encodages du lot du 21/11 tournent sur un seul fil : ils ne disent rien des threads."],
        ["3", "réglages de l'encodeur vidéo HM", "**Pas faite**",
         f"La Q2 désigne la cible : la décision de mode pèse {fr(md_min, 0)} à {fr(md_max, 0)} % des deux "
         f"encodages vidéo, qui pèsent eux-mêmes ensemble {fr(min(part_hm), 0)} à {fr(max(part_hm), 0)} % de "
         f"l'énergie du run selon la séquence."],
        ["4", "itérations 5, 10, 20 et 50, plus de répétitions", "**Faite**",
         f"1 à {it_max} itérations mesurées ({n_rep} répétitions). Sur leur sous-étape, l'effet est réel "
         f"({sg(it_haut['longdress'].etape_pct, 0)} % et {sg(it_haut['soldier'].etape_pct, 0)} % à {it_max}) ; sur le "
         f"run complet il reste petit ({sg(it_haut['longdress'].run_pct, 1)} % et {sg(it_haut['soldier'].run_pct, 1)} %) "
         f"pour un gain de débit d'au plus {fr(max(gain_it50), 1)} %. Réduire les itérations coûte du débit "
         f"({sg(dk(IT, 'longdress', it_min).debit_pct, 1)} % à {sg(dk(IT, 'soldier', it_min).debit_pct, 1)} % avec 1 seule)."]]
    A(tableau(["", "Mesure proposée", "Statut", "Ce que le lot du 21/11 en dit"], lignes,
              ["--:", "---", "---", "---"]))
    A("")
    A("**À décider avec vous :**")
    A("")
    A(f"1. Le gain de *k* = 8 (de l'ordre de {fr(abs(moy_com15), 0)} à {fr(abs(moy_com21), 0)} % d'énergie de "
      f"l'encodeur, qualité inchangée, {fr(min(deb8.values()), 1)} à {fr(max(deb8.values()), 1)} % de débit) "
      f"suffit-il, ou faut-il descendre "
      f"(*k* = 5 : un peu plus d'énergie, mais un débit {fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins "
      f"rentable) ou chercher d'autres leviers (réglages HM) ?")
    A("2. Faut-il tester le nombre de threads, que ce lot n'explore pas ?")
    A("3. Des comparaisons relatives sur une seule machine, sans wattmètre externe, suffisent-elles "
      "pour l'article ?")
    A("")

    A("### 4.7 Ce que cette confirmation ne couvre pas")
    A("")
    A("- **Deux séquences sur quatre.** Le « −3,76 % » du 16/11 repose sur 4 séquences ; loot et "
      "redandblack n'ont pas été remesurées. Sur les 2 séquences communes, la moyenne passe de "
      f"{sg(moy_com15, 1)} % (15/11) à {sg(moy_com21, 1)} % (21/11).")
    A(f"- **{n_rep} comparaisons par cellule** au 21/11 : les intervalles sont larges, et la "
      f"correction de Holm (famille de {n_cells} comparaisons du lot) ne confirme individuellement que "
      f"{ho_run} cellules sur le run complet. La "
      f"confirmation tient à l'accord d'ensemble entre deux lots, pas à la force de chaque cellule.")
    A("- **Des effets relatifs seulement.** Les joules des deux lots ne sont pas comparables (§ « Comment "
      "lire ce document »).")
    A("- **Un seul fil.** L'énergie peut se séparer du temps de calcul avec plusieurs threads ; rien ici "
      "ne le teste.")
    A("")

    # =================================================================
    # =================================================================
    # Q5 : pourquoi TMC2 ne prend pas k = 8 comme reference ?
    # =================================================================
    A("## Q5 — Pourquoi TMC2 ne prend-il pas *k* = 8 comme référence ?")
    A("")
    A("La question vient de la discussion de la semaine dernière : si *k* = 8 marche aussi bien que "
      "*k* = 16, pourquoi la référence de TMC2 n'est-elle pas *k* = 8 ?")
    A("")
    A("### 5.1 Réponse courte")
    A("")
    A("**Nous ne le savons pas.** Le choix de 16 n'est expliqué ni dans le code ni dans les articles dont nous "
      "disposons, et nous n'avons consulté ni les documents MPEG ni l'historique du dépôt officiel de TMC2. Ce que "
      "nous pouvons montrer, c'est le **compromis que ce choix fait** (§5.3).")
    A("")
    A("### 5.2 Ce que nous avons cherché")
    A("")
    A(f"- **Le code et la configuration de test de MPEG.** 16 est la valeur par défaut "
      f"(`PCCEncoderParameters.cpp`, ligne {l_code}) et celle des conditions de test (`ctc-common.cfg`, ligne "
      f"{l_cfg}, ainsi que ses variantes sans perte). Notre référence est donc celle du standard.")
    A("- **La documentation des options** (`README.options.md`) dit seulement « nombre de points utilisés pour "
      "l'estimation des normales », sans justification.")
    A(f"- **Les articles du dépôt.** Le seul passage trouvé chez Liu et al. (2019, page {liu_page}) décrit le même "
      f"mécanisme que notre Q3 (normale par analyse en composantes principales sur les voisins, puis projection sur "
      f"six plans prédéfinis par produit scalaire maximal) et ne dit rien du choix de 16. Aucun passage n'a été "
      f"trouvé chez Graziosi et al. (2020). Alexiou et al. (2019) citent 12 voisins avec PCL dans leur protocole "
      f"d'évaluation (page 12), sans lien avec le réglage de TMC2.")
    A("- **Non consultés :** les documents d'entrée MPEG et l'historique du dépôt officiel de TMC2, où se trouverait "
      "la vraie raison.")
    A("")
    A("### 5.3 Le compromis, mesuré")
    A("")
    A(N.figure("q5_compromis_k.png", "Énergie du run complet et débit pour chaque valeur de *k* (variation par "
                                     "rapport à *k* = 16)."))
    A("")
    lignes = []
    for v in F.SWEEPS[K]:
        l = [f"*k* = {v}" + (" (référence)" if v == 16 else "")]
        for q in F.SEQS:
            if v == 16:
                l += ["0", "0"]
            else:
                e = un(eff, parametre=K, sequence=q, valeur=v)
                l += [f"{sg(e.run_pct, 1)} % {borne(e.run_pct, e.run_ic95)}", f"{sg(deb_k5[(q, v)], 2)} %"]
        lignes.append(l)
    A(N.titre_tableau("Énergie du run complet et débit selon *k*, par rapport à *k* = 16."))
    A("")
    A(tableau(["", "longdress : énergie", "longdress : débit", "soldier : énergie", "soldier : débit"], lignes,
              ["---", "--:", "--:", "--:", "--:"]))
    A("")
    A(f"**À *k* = 8**, l'énergie du run baisse de {fr(abs(run_k[('longdress', 8)]), 1)} % et "
      f"{fr(abs(run_k[('soldier', 8)]), 1)} %, le débit monte de {fr(deb_k5[('longdress', 8)], 2)} % et "
      f"{fr(deb_k5[('soldier', 8)], 2)} % à QP identique, et la qualité reste à {fr(q5_qual8, 3)} dB près. "
      f"**De 16 à 32**, c'est l'inverse : le débit baisse de {fr(abs(deb_k5[('longdress', 32)]), 2)} % et "
      f"{fr(abs(deb_k5[('soldier', 32)]), 2)} % pour {sg(run_k[('longdress', 32)], 1)} % et "
      f"{sg(run_k[('soldier', 32)], 1)} % d'énergie. Au-delà de 32, le débit ne bouge plus (de {fr(plat64, 1)} "
      f"point au plus jusqu'à 64) alors que l'énergie continue de monter.")
    A("")
    A(f"Sur les 4 séquences du lot du 15/11, le flux est {sg(bit4_8, 1)} % à *k* = 8 et {sg(bit4_32, 2)} % à "
      f"*k* = 32 : il rétrécit d'environ 1 % par doublement de *k* jusqu'à 32. 16 n'est donc **pas un coude "
      f"net**. Une référence pensée pour compresser peut accepter ce petit gain de débit en échange d'un temps de "
      f"calcul que personne ne comptait en énergie : c'est une **hypothèse**, que nos mesures ne démontrent pas.")
    A("")
    A("### 5.4 Ce que nous n'avons pas testé")
    A("")
    A("Tous nos encodages sont des **cas avec perte, au point de débit r3, avec 6 plans de projection** "
      "(`additionalProjectionPlaneMode` = 0, vérifié dans les 216 journaux), sur 2 séquences denses et une seule "
      "image chacune. Rien ne dit que *k* = 8 reste sans effet sur la qualité dans les cas suivants :")
    A("")
    A("- les autres points de débit (r1 à r5) et le codage sans perte ;")
    A("- 10 ou 18 plans de projection (modes 1 à 4) : les plans sont plus rapprochés, la frontière entre deux "
      "groupes est plus proche, donc la normale compte davantage (raisonnement, non testé) ;")
    A("- les nuages bruités ou clairsemés, et d'autres images (séquences dynamiques).")
    A("")
    A("### 5.5 Comment trancher")
    A("")
    A("1. Chercher la raison dans les documents d'entrée MPEG et dans l'historique du dépôt officiel de TMC2.")
    A("2. Mesurer *k* = 8 contre 16 pour les modes de plans 0 à 4, puis pour les points de débit r1 à r5, sur "
      "2 séquences et 3 blocs : environ 60 encodages chacun (à vérifier que le script de Mohamed permet ces "
      "changements de configuration).")
    A("")

    A("## Ce que nous proposons pour la semaine prochaine")
    A("")
    reps_prop = (len(F.SWEEPS[K]) + len(F.SWEEPS[IT])) * len(F.SEQS) * 5
    A(tableau(
        ["Ce qu'on ferait", "Pourquoi", "Coût"],
        [["Essais aux bornes : *k* = 1, 2, 3 ; itérations = 0 ; QP = −12, 0, 51 ; QP = −13 et 52 (refus attendu)",
          "finir la Q1 : vérifier que les bornes lues dans le code se comportent "
          "comme prévu (notamment la normale nulle à *k* = 1)", "environ 14 encodages"],
         ["Comparer `partition[]` et compter les patches pour *k* = 8 contre *k* = 16, et pour "
          "1 contre 10 itérations",
          "transformer les explications de la Q3 en mesures directes", "4 encodages instrumentés"],
         ["Relancer *k* = 8 et *k* = 16 en alternance sur longdress, plus de blocs",
          "comprendre le palier de la préparation spatiale (§2.5)",
          "40 encodages (2 valeurs × 20 blocs)"],
         [f"5 répétitions de *k* et des itérations sur les deux séquences",
          f"que ces effets résistent à la correction de Holm (aujourd'hui {ho_et} cellules sur {n_cells})",
          f"{reps_prop} encodages"],
         [f"*k* = 4 et *k* = 12, sur les deux séquences, {n_rep} blocs",
          "finir la mesure fine de *k* demandée le 16/11 (Q4) : savoir où le gain d'énergie s'arrête",
          f"{2 * len(F.SEQS) * n_rep} encodages"],
         ["Rejouer les deux séquences manquantes (loot, redandblack)",
          "le plan de 432 encodages est déjà écrit ; il n'en a été exécuté que la moitié, "
          "donc nos conclusions reposent sur 2 contenus seulement, et la confirmation de la Q4 "
          "ne couvre que 2 des 4 séquences du 16/11", "216 encodages"],
         ["*k* = 8 contre 16 sous d'autres conditions : modes de plans 0 à 4, points de débit r1 à r5, sans perte",
          "répondre à la Q5 : le défaut 16 protège-t-il des cas que nous n'avons pas testés ?",
          "environ 60 encodages chacun"],
         ["Chercher la raison du défaut 16 dans les documents MPEG et l'historique de TMC2",
          "répondre à la Q5 à la source", "aucun encodage"],
         ["Faire varier les réglages de recherche de mode de HM",
          "la Q2 montre que la décision de mode pèse les deux tiers de l'encodage "
          "vidéo : c'est là qu'il y a de l'énergie à récupérer", "à chiffrer"]],
        ["---", "---", "---"]))
    A("")
    A("## Limites de ce lot, dites franchement")
    A("")
    pil = [f"{fr(x, 1)} %" for x in surc.pct]
    A(f"- **Deux séquences, une image chacune, {n_rep} répétitions.** Les intervalles sont "
      f"larges et nous ne généralisons pas à d'autres contenus. Après correction de Holm, "
      f"{ho_et} cellules sur {n_cells} seulement sont individuellement confirmées.")
    A("- **Énergie des sous-étapes vidéo : estimée, pas mesurée.** Elle suit la part de "
      "temps. Nous ne la présentons jamais comme une mesure.")
    A(f"- **Trois sous-étapes de la génération des patches** reposent sur des intervalles trop "
      f"courts pour que le compteur les garantisse : la puissance qu'elles impliquent va de "
      f"{fr(min(cc_w + [puiss(q, c) for q in F.SEQS for c in ['spatial_preparation', 'patch_construction_finalization']]), 1)} W à "
      f"{fr(max(cc_w + [puiss(q, c) for q in F.SEQS for c in ['spatial_preparation', 'patch_construction_finalization']]), 1)} W "
      f"(contre {fr(min(fiables_w), 1)} à {fr(max(fiables_w), 1)} W pour les sous-étapes fiables). "
      f"Nous les lisons comme des ordres de grandeur.")
    A(f"- **Le test de stabilité de la machine a échoué** avant ce lot : la puissance de l'encodage "
      f"attribut varie de {fr(cv_max, 2)} % d'un encodage à l'autre pour un seuil de {fr(seuil, 0)} %. "
      f"Mohamed ne l'a pas caché ; c'est une raison de plus de se fier aux comparaisons "
      f"appariées plutôt qu'aux joules absolus.")
    A(f"- **L'instrumentation a un coût.** Trois pilotes avec et sans instrumentation (une paire "
      f"chacun) donnent {pil[0]}, {pil[1]} et {pil[2]} de temps en plus ; le plus élevé, celui du "
      f"pilote « initial_overhead », n'est pas expliqué. Entre les runs de référence des lots du "
      f"15/11 et du 21/11, la "
      f"durée augmente de {fr(lots.d_duree_pct.min(), 0)} à {fr(lots.d_duree_pct.max(), 0)} % et "
      f"l'énergie de {fr(lots.d_energie_pct.min(), 0)} à {fr(lots.d_energie_pct.max(), 0)} %. En "
      f"revanche, **le flux produit au réglage de référence est identique avec et sans "
      f"instrumentation** sur les trois pilotes : mesurer ne modifie pas la qualité.")
    A("")
    A("## Où sont les fichiers")
    A("")
    A(tableau(["Quoi", "Où"],
              [["Données brutes (216 encodages)", "`data/native_substage_two_sequences_v1/`"],
               ["Sous-étapes natives", "`data/native_substage_two_sequences_v1/stage_energy.csv`"],
               ["Script de mesure", "`harness/run_tmc2_native_substages.py`"],
               ["Analyse de Mohamed", "`docs/ANALYSIS_NATIVE_SUBSTAGE_TWO_SEQUENCES_V1.md`"],
               ["Figures de ce document", "`analysis/fig_suivi_23_11.py` → `figures/vingt_trois/`"],
               ["Ce document", "`analysis/doc_suivi_23_11.py`"],
               ["Tableaux recalculés", "`results/suivi_23_11_*.csv`"]],
              ["---", "---"]))
    A("")
    annexes = "\n".join(T) + "\n"
    coherent(annexes)

    # =====================================================================
    # LE SUIVI COURT : figures d'abord, quelques lignes par figure. Tous les chiffres
    # viennent des memes variables garanties par les assertions ci-dessus.
    # =====================================================================
    NP = Numeros()
    P = []
    a = P.append
    a("# Suivi du 23 novembre 2026 — réponses aux cinq questions")
    a("")
    a("**Groupe G9** — Abdelaali ER-RAFIK, Mohamed MOUSSAAIF · projet *V-PCC EnergyMap*")
    a("")
    a(f"Nouveau lot de **{len(r)} encodages** (Mohamed, 21/11) : 2 séquences, 4 paramètres × 9 valeurs × "
      f"{n_rep} blocs, avec un encodeur instrumenté qui publie les sous-étapes. Les tableaux, les preuves "
      f"(fichier et ligne du code) et les explications détaillées sont dans `ANNEXES_23_11_2026.md`.")
    a("")
    a("1. **Q1** — domaine de définition (minimum, maximum) de chaque paramètre ;")
    a("2. **Q2** — découpage de la génération des patches et des deux encodages vidéo ;")
    a("3. **Q3** — pourquoi la qualité ne change pas quand on change *k* ;")
    a("4. **Q4** — la réponse du 16/11 (« minimiser l'énergie » : *k* de 16 à 8) est-elle confirmée ?")
    a("5. **Q5** — si *k* = 8 marche aussi bien, pourquoi la référence de TMC2 n'est-elle pas *k* = 8 ?")
    a("")
    a(f"> **À garder en tête.** Les joules de ce lot sont {fr(lots.d_energie_pct.min(), 0)} à "
      f"{fr(lots.d_energie_pct.max(), 0)} % plus élevés que ceux du 15/11. **On ne mélange donc pas les joules "
      f"absolus des deux lots**, seulement les variations relatives. Intervalles de confiance à 95 %, non "
      f"corrigés des comparaisons multiples : avec {n_rep} répétitions ils sont larges, et la correction de "
      f"Holm est très sévère ({ho_run} cellules sur {n_cells} pour le run complet, {ho_et} pour une "
      f"sous-étape). L'énergie des sous-étapes vidéo est **estimée** (part de temps).")
    a("")

    a("## En résumé")
    a("")
    a(tableau(["", "Réponse courte"], [
        ["**Q1**", f"Bornes lues dans le code : *k* au moins 3, aucun maximum ; itérations à partir de 0 (0 se "
                   f"comporte comme 1), aucun maximum ; QP de **−12 à 51** (vérifié par HM, 10 bits). "
                   f"Aucune borne n'est atteinte par nos essais."],
        ["**Q2**", f"Les trois étapes pèsent plus de {fr(min(part_trois.values()), 0)} % de l'énergie. La "
                   f"décision de mode coûte {fr(md_min, 0)} à {fr(md_max, 0)} % des encodages vidéo. Le poids "
                   f"normales/raffinement **s'inverse selon le contenu**. Le découpage prédit le run complet "
                   f"({n_pred} cellules sur {n_cells})."],
        ["**Q3**", f"*k* ne sert qu'à orienter une normale, qui ne choisit qu'un plan parmi 6 : pour un facteur "
                   f"{fr(k_max / k_min, 1)} sur *k*, la qualité bouge de {fr(k_q_max, 2)} dB au plus (contre près "
                   f"de 10 dB pour les QP). Explication étayée ; la mesure directe reste à faire."],
        ["**Q4**", f"**Confirmée** sur longdress et soldier : {len(rep)} effets sur {len(rep)} de même signe, flux "
                   f"identiques à l'octet. Réserves : 2 séquences sur 4, {n_rep} comparaisons par cellule, et sous "
                   f"*k* = 8 un point de débit rapporte {fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins "
                   f"d'énergie."],
        ["**Q5**", f"**Nous ne savons pas** pourquoi 16 : le code et les articles lus ne l'expliquent pas. Mesuré : "
                   f"16 donne un flux {fr(b8v[0], 1)} à {fr(b8v[1], 1)} % plus petit que 8 pour {fr(e8v[0], 1)} "
                   f"à {fr(e8v[1], 1)} % d'énergie en plus. *k* = 8 n'est sûr que dans notre "
                   f"configuration (avec perte, r3, 6 plans)."]], ["---", "---"]))
    a("")

    # ------------------------------- Q1 -------------------------------
    a("## Q1 — Domaine de définition de chaque paramètre")
    a("")
    a(NP.figure("q1_domaine.png", "Domaine autorisé par le code (gris), plage testée (bleu) et les 9 valeurs "
                                  "testées (points)."))
    a("")
    lignes = []
    for _, d in dom.iterrows():
        lignes.append([f"**{d.nom_param}** (`{d.parametre}`)", fr(d.min_code, 0),
                       f"{int(d.max_code)}" if pd.notna(d.max_code) else "aucun",
                       f"{int(d.min_teste)} à {int(d.max_teste)}", int(d.defaut_tmc2)])
    a(tableau(["Paramètre", "Minimum", "Maximum", "Testé", "Défaut TMC2"], lignes,
              ["---", "--:", "--:", "--:", "--:"]))
    a("")
    a("TMC2 ne vérifie lui-même aucun paramètre ; HM vérifie les deux QP. Le minimum **−12** vient de la "
      "profondeur interne de 10 bits (0 en 8 bits), relevée dans les 216 journaux. *k* = 1 donne une normale nulle. "
      "Preuves (fichier et ligne) en annexe.")
    a("")
    a(NP.figure("q1_courbes_energie.png", "Énergie du run complet sur les 9 valeurs testées de chaque "
                                          "paramètre (même échelle verticale)."))
    a("")
    a(f"*k* est plat de 5 à 8 puis monte (jusqu'à {sg(kh['longdress'][-1], 1)} % et {sg(kh['soldier'][-1], 1)} % à 64) ; "
      f"le QP géométrie fait baisser l'énergie ; le QP attribut n'en fait plus gagner à partir de 42 ; les "
      f"itérations restent dans ±{fr(abs(it_pire[0]), 1)} %.")
    a("")
    a("**Reste à faire :** aucune borne n'a été atteinte par nos essais. Environ 14 encodages suffisent : "
      "*k* = 1, 2, 3 ; itérations = 0 ; QP −12, 0, 51, et −13, 52 que HM doit refuser.")
    a("")

    # ------------------------------- Q2 -------------------------------
    a("## Q2 — Découper la génération des patches et les deux encodages vidéo")
    a("")
    a(NP.figure("q2_racines.png", "Les 10 étapes de l'encodeur ; en bleu, les trois qu'on découpe."))
    a("")
    a(f"Ces trois étapes pèsent {fr(part_trois['longdress'], 0)} % (longdress) et {fr(part_trois['soldier'], 0)} % "
      f"(soldier) de l'énergie.")
    a("")
    a(NP.figure("q2_patch_generation.png", "Génération des patches, en 5 sous-étapes (hachuré : énergie brute, "
                                           "à lire avec prudence)."))
    a("")
    a(f"Deux sous-étapes dominent, mais **laquelle dépend du contenu** : normales {fr(ns['longdress'].part_energie_pct, 0)} % "
      f"et raffinement {fr(sr['longdress'].part_energie_pct, 0)} % sur longdress, "
      f"{fr(ns['soldier'].part_energie_pct, 0)} % et {fr(sr['soldier'].part_energie_pct, 0)} % sur soldier.")
    a("")
    a(NP.figure("q2_encodages_video.png", "Encodages géométrie et attribut, en 5 sous-étapes (énergie estimée "
                                          "à partir du temps)."))
    a("")
    a(f"La décision de mode pèse {fr(md_min, 0)} à {fr(md_max, 0)} % des deux encodages vidéo.")
    a("")
    a(NP.figure("q2_qp_enfants.png", "Énergie des encodages vidéo selon le QP (hauteur = énergie mesurée de "
                                     "l'étape ; découpage interne estimé)."))
    a("")
    a(f"Quand le QP monte, la transformée et la quantification perdent {fr(tq_min, 0)} à {fr(tq_max, 0)} % de leur "
      f"énergie estimée, la décision de mode {fr(md_min_c, 0)} à {fr(md_max_c, 0)} %. Au-delà de QP 42, le QP attribut "
      f"ne fait plus rien gagner (au plus {fr(max(plateau.values()), 0)} %) alors que la couleur perd encore "
      f"{fr(min(couleur_perdue.values()), 1)} dB.")
    a("")
    a(NP.figure("q2_gain_visibilite.png", "Effet de *k* sur le run complet (carrés creux) et sur la sous-étape "
                                          "qu'il pilote (ronds pleins)."))
    a("")
    a(f"Sur la sous-étape, l'effet de *k* est {fr(amp.min(), 0)} à {fr(amp.max(), 0)} fois plus grand que sur le run "
      f"complet. Mais avec {n_rep} répétitions, seules {ho_et} cellules sur {n_cells} résistent à Holm (contre "
      f"{ho_run} pour le run complet).")
    a("")
    a(NP.figure("q2_prediction.png", "Variation prédite à partir de la sous-étape contre variation mesurée sur "
                                     "le run complet (64 cellules)."))
    a("")
    a(f"La sous-étape prédit le run complet pour {n_pred} cellules sur {n_cells} (pente {fr(pente, 2)}, "
      f"R² {fr(rv ** 2, 2)}) : le découpage est cohérent.")
    a("")
    a(NP.figure("q2_cout_unitaire.png", "Coût d'un voisin et d'une itération supplémentaires, mesuré sur la "
                                        "sous-étape."))
    a("")
    a(f"Coût mesuré : {fr(k_pente['longdress'].j_par_unite, 2)} et {fr(k_pente['soldier'].j_par_unite, 2)} J par voisin ; "
      f"{fr(it_pente['longdress'].j_par_unite, 2)} et {fr(it_pente['soldier'].j_par_unite, 2)} J par itération "
      f"(longdress, soldier). À {it_max} itérations la sous-étape consomme {sg(it_haut['longdress'].etape_pct, 0)} % et "
      f"{sg(it_haut['soldier'].etape_pct, 0)} % de plus : un vrai levier sur elle, mais petit sur l'ensemble.")
    a("")
    a(NP.figure("q2_spatial.png", "Énergie et durée de la préparation spatiale selon *k*."))
    a("")
    a(f"**Anomalie non expliquée.** Sur longdress, l'énergie de la préparation spatiale baisse de "
      f"{fr(abs(palier_e), 0)} % pour *k* de 5 à 8, alors que sa durée ne baisse que de {fr(abs(palier_d), 0)} % ; "
      f"absente sur soldier. À relancer en alternant *k* = 8 et 16.")
    a("")

    # ------------------------------- Q3 -------------------------------
    a("## Q3 — Pourquoi la qualité ne change-t-elle pas quand on change *k* ?")
    a("")
    a(NP.figure("q3_qualite.png", "Écart de qualité sur tout le domaine testé : géométrie et couleur Y, U, V."))
    a("")
    a(f"Seuls les QP déplacent la qualité (près de 10 dB). Pour un facteur {fr(k_max / k_min, 1)} sur *k*, la "
      f"géométrie et la couleur ne bougent que de {fr(k_q_max, 2)} dB au plus ; pour les itérations, de "
      f"{fr(it_q_max, 2)} dB au plus. Le QP attribut laisse la géométrie **exactement** inchangée (0,00 dB).")
    a("")
    a(NP.figure("q3_arbitrage.png", "Qualité en fonction de l'énergie dépensée : QP géométrie (gauche), "
                                    "*k* (droite)."))
    a("")
    a("Le QP échange de la qualité contre de l'énergie (la courbe monte) ; *k* ne change que l'énergie (la "
      "courbe est plate).")
    a("")
    a("**Pourquoi.** *k* sert à calculer une normale, et cette normale ne sert qu'à choisir **un plan de "
      "projection parmi 6** (les trois axes et leurs opposés ; un `argmax` dans `PCCPatchSegmenter.cpp`). Deux plans "
      "voisins sont à 90°, la frontière est à 45° : lisser la normale de quelques degrés change rarement le choix, "
      f"donc les patches, et la qualité, bougent très peu. Liu et al. (2019, page {liu_page}) décrivent le même "
      f"mécanisme.")
    a("")
    a(NP.figure("q3_debit.png", "Débit total et métadonnées des patches selon *k* (gauche) et selon les "
                                "itérations (droite)."))
    a("")
    a(f"**Preuve :** sur un facteur {fr(k_max / k_min, 1)} en *k*, le débit ne varie que de "
      f"{fr(min(deb[deb.parametre == K].debit_pct), 1)} à {sg(max(deb[deb.parametre == K].debit_pct), 1)} % (petite "
      f"tendance : *k* petit, flux plus gros). Les itérations, elles, changent beaucoup les patches "
      f"(à {it_min} itération, leurs métadonnées grossissent de "
      f"{paire(dk(IT, 'longdress', it_min).meta_pct, dk(IT, 'soldier', it_min).meta_pct, 0, True)}) pour{sg(dk(IT, 'longdress', it_min).debit_pct, 1)} % à "
      f"{sg(dk(IT, 'soldier', it_min).debit_pct, 1)} % de débit, sans changer la qualité.")
    a("")
    a("**Reste à faire :** compter les patches et la part des points qui changent de plan. L'explication est "
      "étayée par le code et les données, pas démontrée.")
    a("")

    # ------------------------------- Q4 -------------------------------
    a("## Q4 — Comment minimiser l'énergie ? (reprise du 16/11)")
    a("")
    a(f"> **Passer *k* de 16 à 8 reste notre réponse, et elle est confirmée** sur longdress et soldier : "
      f"{len(rep)} effets sur {len(rep)} de même signe sur les 8 réglages du 16/11, flux binaires identiques à l'octet, "
      f"coût par voisin retrouvé. Réserves : 2 séquences sur 4 ; {n_rep} comparaisons par cellule ; sous *k* = 8, un "
      f"point de débit rapporte {fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins d'énergie.")
    a("")
    lignes = [
        [f"*k* de 16 à 8 : {sg(h16.variation_pct, 2)} % (4 séquences)", "**Confirmé** (2 séquences sur 4)",
         f"longdress {sg(r8c['longdress'].enc15_pct, 1)} % puis {sg(r8c['longdress'].enc21_pct, 1)} % ; soldier "
         f"{sg(r8c['soldier'].enc15_pct, 1)} % puis {sg(r8c['soldier'].enc21_pct, 1)} % (15/11, puis 21/11)"],
        [f"Qualité inchangée, {sg(bpp16, 1)} % de débit", "**Confirmé exactement**",
         f"flux identiques à l'octet dans {len(flux)} cellules ; débit à *k* = 8 : {fr(deb8['longdress'], 2)} % et "
         f"{fr(deb8['soldier'], 2)} %"],
        [f"Un voisin coûte {fr(mk['longdress'].moyenne_4_sequences_15_ms, 0)} ms", "**Confirmé, mesuré**",
         f"{fr(mk['longdress'].ms_par_unite_mesure_21, 0)} et {fr(mk['soldier'].ms_par_unite_mesure_21, 0)} ms "
         f"mesurés (écart au plus {fr(100 * ecart_k, 0)} %)"],
        ["Itérations : effet « non détecté »", "**Confirmé**, nuancé",
         f"coût par itération {fr(rap_it_mes, 1)} fois plus grand sur soldier ; {sg(it_haut['longdress'].etape_pct, 0)} % "
         f"et {sg(it_haut['soldier'].etape_pct, 0)} % sur leur sous-étape à {it_max}"],
        ["QP : économies payantes ou surcoûts", "**Confirmé**", "les 8 effets des QP ont le même signe"],
        ["loot, redandblack ; chaque effet isolé", "**Non couvert**",
         f"2 séquences ; {n_rep} comparaisons (seuls {n_ic21} effets sur {len(rep)} ont un IC sans zéro)"]]
    a(tableau(["Affirmation du 16/11", "Verdict", "Lot du 21/11"], lignes, ["---", "---", "---"]))
    a("")
    a(NP.figure("q4_replication.png", "Les 8 réglages du 16/11 mesurés deux fois (carré creux : 15/11 ; rond "
                                      "plein : 21/11)."))
    a("")
    a(f"La valeur du 21/11 tombe dans l'intervalle du 15/11 pour {n_dans15} cellules sur {len(rep)}{exc_txt}. Le 21/11 "
      f"seul ne démontre pas chaque effet : la confirmation, c'est l'accord d'ensemble des deux lots.")
    a("")
    a(NP.figure("q4_mecanisme.png", "Coût d'un voisin et d'une itération : déduit en 15/11, déduit en 21/11, "
                                    "mesuré directement."))
    a("")
    a(f"Le coût d'un voisin déduit au 16/11 ({fr(mk['longdress'].ms_par_unite_deduit_15, 0)} et "
      f"{fr(mk['soldier'].ms_par_unite_deduit_15, 0)} ms) est retrouvé par la mesure directe. Celui d'une itération "
      f"dépend du contenu : {fr(mi['longdress'].ms_par_unite_mesure_21, 0)} contre "
      f"{fr(mi['soldier'].ms_par_unite_mesure_21, 0)} ms.")
    a("")
    a(NP.figure("q4_k_fin.png", "Descendre sous *k* = 8 : énergie de l'encodeur (mesurée et prédite) et débit."))
    a("")
    a(f"Sous *k* = 8, la qualité ne bouge pas (au plus {fr(kf_qual, 2)} dB) mais le débit est multiplié par "
      f"{fr(min(rat67), 1)} à {fr(max(rat67), 1)} entre *k* = 7 et *k* = 6, et un point de débit rapporte "
      f"{fr(facteur_min, 0)} à {fr(facteur_max, 0)} fois moins d'énergie (énergie **prédite**, pas mesurée). "
      f"*k* = 8 et *k* = 7 sont indiscernables à notre précision.")
    a("")
    a("**À décider avec vous :**")
    a("")
    a(f"1. Le gain de *k* = 8 (de l'ordre de {fr(abs(moy_com15), 0)} à {fr(abs(moy_com21), 0)} % d'énergie de "
      f"l'encodeur, qualité inchangée, {fr(min(deb8.values()), 1)} à {fr(max(deb8.values()), 1)} % de débit) suffit-il, "
      f"ou faut-il chercher d'autres leviers (réglages de l'encodeur vidéo HM) ?")
    a("2. Faut-il tester le nombre de threads, que ce lot (un seul fil) n'explore pas ?")
    a("3. Des comparaisons relatives sur une seule machine, sans wattmètre externe, suffisent-elles pour l'article ?")
    a("")

    # ------------------------------- Q5 -------------------------------
    a("## Q5 — Pourquoi TMC2 ne prend-il pas *k* = 8 comme référence ?")
    a("")
    a("> **Nous ne le savons pas** : le choix de 16 n'est expliqué ni dans le code ni dans les articles lus (documents "
      "MPEG et historique de TMC2 non consultés). Nos mesures montrent le **compromis** qu'il fait.")
    a("")
    a(f"16 est le défaut du code (`PCCEncoderParameters.cpp`, ligne {l_code}) et des conditions de test de MPEG "
      f"(`ctc-common.cfg`, ligne {l_cfg}).")
    a("")
    a(NP.figure("q5_compromis_k.png", "Énergie du run complet et débit pour chaque valeur de *k* (variation par "
                                      "rapport à *k* = 16)."))
    a("")
    a(f"- **À *k* = 8** : énergie {sg(run_k[('longdress', 8)], 1)} % et {sg(run_k[('soldier', 8)], 1)} %, débit "
      f"{sg(deb_k5[('longdress', 8)], 1)} % et {sg(deb_k5[('soldier', 8)], 1)} %, qualité à {fr(q5_qual8, 3)} dB près.")
    a(f"- **De 16 à 32** : débit {sg(deb_k5[('longdress', 32)], 2)} % et {sg(deb_k5[('soldier', 32)], 2)} % pour "
      f"{sg(run_k[('longdress', 32)], 1)} % et {sg(run_k[('soldier', 32)], 1)} % d'énergie ; au-delà de 32, il ne "
      f"bouge plus. 16 n'est donc **pas un coude net**.")
    a("- **Hypothèse, non démontrée** : une référence pensée pour compresser accepte ce petit gain de débit sans "
      "compter l'énergie.")
    a("")
    a("**Non testé :** autres points de débit, codage sans perte, 10 ou 18 plans de projection, nuages bruités ou "
      "clairsemés. *k* = 8 n'est sûr que dans notre configuration (avec perte, point r3, 6 plans). **Pour "
      "trancher :** documents MPEG et historique de TMC2 ; *k* = 8 contre 16 pour les modes de plans 0 à 4 et les "
      "points de débit r1 à r5 (environ 60 encodages chacun).")
    a("")

    # ---------------------- prochaines mesures et limites ----------------------
    a("## Prochaines mesures")
    a("")
    a(tableau(["Mesure", "Pourquoi", "Coût"], [
        ["Essais aux bornes : *k* = 1, 2, 3 ; itérations = 0 ; QP −13, −12, 0, 51, 52", "finir la Q1",
         "environ 14 encodages"],
        ["Comparer `partition[]` et compter les patches (*k* = 8 contre 16 ; 1 contre 10 itérations)",
         "démontrer la Q3", "4 encodages"],
        ["*k* = 4 et 12 ; *k* = 8 et 16 en alternance sur longdress", "finir la mesure fine de *k* ; comprendre "
         "l'anomalie", f"{2 * len(F.SEQS) * n_rep} + 40 encodages"],
        ["Les deux séquences manquantes (loot, redandblack)", "confirmer la Q4 sur les 4 séquences", "216 encodages"],
        [f"5 répétitions de *k* et des itérations", f"résister à Holm (aujourd'hui {ho_et} cellules sur {n_cells})",
         f"{reps_prop} encodages"],
        ["*k* = 8 contre 16 : modes de plans 0 à 4, points de débit r1 à r5, sans perte", "répondre à la Q5",
         "environ 60 encodages chacun"],
        ["Réglages de l'encodeur vidéo HM ; nombre de threads", "plus gros levier connu ; non testé", "à chiffrer"]],
        ["---", "---", "---"]))
    a("")
    a("## Limites")
    a("")
    a(f"- **Deux séquences, une image chacune, {n_rep} répétitions** ; qualité mesurée par PSNR sur un seul point "
      f"de débit (avec perte). Pas de généralisation à d'autres contenus.")
    a(f"- **Trois sous-étapes de la génération des patches** reposent sur des intervalles trop courts : puissance "
      f"implicite de {fr(min(cc_w + [puiss(q, c) for q in F.SEQS for c in ['spatial_preparation', 'patch_construction_finalization']]), 1)} "
      f"à {fr(max(cc_w + [puiss(q, c) for q in F.SEQS for c in ['spatial_preparation', 'patch_construction_finalization']]), 1)} W, "
      f"contre {fr(min(fiables_w), 1)} à {fr(max(fiables_w), 1)} W pour les sous-étapes fiables.")
    a(f"- **Machine et instrumentation :** le test de stabilité a échoué ({fr(cv_max, 2)} % pour un seuil de "
      f"{fr(seuil, 0)} %) ; l'instrumentation ajoute {pil[0]} à {pil[1]} de temps sur deux pilotes (un troisième à "
      f"{pil[2]}, inexpliqué). Le flux de référence est identique avec et sans instrumentation.")
    a("")
    principal = "\n".join(P) + "\n"
    coherent(principal)
    return principal, annexes


def main():
    principal, annexes = construire()
    os.makedirs(os.path.dirname(SORTIE), exist_ok=True)
    for chemin, texte in [(SORTIE, principal), (SORTIE_ANNEXES, annexes)]:
        with open(chemin, "w", encoding="utf-8") as f:
            f.write(texte)
        print("écrit", os.path.relpath(chemin, RACINE), f"({len(texte.splitlines())} lignes, "
                                                        f"{len(texte.split())} mots)")
    if "--pdf" in sys.argv:
        # Les chemins d'images sont relatifs au document (`../figures/...`) :
        # pandoc doit donc tourner depuis docs/, sinon il ne les trouve pas et
        # remplace silencieusement chaque figure par sa legende.
        docs = os.path.join(RACINE, "docs")
        for chemin in (SORTIE, SORTIE_ANNEXES):
            pdf = chemin.replace(".md", ".pdf")
            cmd = ["pandoc", os.path.basename(chemin), "-o", os.path.basename(pdf),
                   "--pdf-engine=xelatex", "--include-in-header=pdf_header.tex",
                   "-V", "geometry:margin=2.2cm", "-V", "fontsize=11pt"]
            res = subprocess.run(cmd, cwd=docs, capture_output=True, text=True)
            if res.returncode != 0:
                print(res.stderr[-2000:])
                raise SystemExit("pandoc a echoue")
            # Une figure absente est une erreur, pas un avertissement a ignorer.
            manquantes = [l for l in res.stderr.splitlines() if "Could not fetch resource" in l]
            assert not manquantes, "figures absentes du PDF :\n" + "\n".join(manquantes)
            absents = [l for l in res.stderr.splitlines() if "Missing character" in l]
            assert not absents, "glyphes absents de la police :\n" + "\n".join(absents[:6])
            print("écrit", os.path.relpath(pdf, RACINE))


if __name__ == "__main__":
    main()
