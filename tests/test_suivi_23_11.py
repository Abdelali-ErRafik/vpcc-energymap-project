#!/usr/bin/env python3
"""Exactitude et lisibilite du suivi du 23/11 (les 3 questions du prof).

    pytest tests/test_suivi_23_11.py -v

CE QUE CES TESTS VERROUILLENT
-----------------------------
Le document affirme des choses a un enseignant. Chaque affirmation doit
etre (a) recalculable depuis les donnees brutes par un chemin INDEPENDANT de
celui du generateur, et (b) fausse si les donnees changent.

  1. integrite du lot : 216 encodages, un seul parametre varie a la fois ;
  2. Q1 : les bornes annoncees correspondent au code REELLEMENT present
     (controle de QP de l'encodeur HM, type `int`, profondeur interne lue
     dans les 216 journaux) ;
  3. Q2 : parts des sous-etapes, Holm, prediction, palier de la preparation
     spatiale, comparaison des deux lots : tous recalcules a la main ;
  4. Q3 : qualite deterministe, QP attribut sans effet sur la geometrie,
     debit et metadonnees des patches recalcules depuis les journaux ;
  5. Q4 : la reponse du 16/11 est-elle CONFIRMEE ? energie de l'encodeur des deux
     lots recalculee par deux chemins, flux binaires identiques, cout par voisin
     deduit puis mesure, rendement marginal de k < 8 ;
  6. lisibilite : largeur de 880 a 1 000 px et AUCUN texte sous 9 pt, mesure
     sur le RENDU REEL des figures (pas sur des constantes) ;
  7. document : pas de moyenne hors de son intervalle, renvois (§) et numeros
     de figures corrects, aucune phrase retiree pour cause d'erreur ne revient.

Les tests de SABOTAGE verifient que les garde-fous se declenchent : on
injecte une donnee fausse et on exige que la generation echoue.
"""

import re
import struct
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from scipy import stats as sps  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

LOT = RACINE / "data" / "native_substage_two_sequences_v1"
ANCIEN = RACINE / "data" / "repeated_energy_ci_v1"
DOC = RACINE / "docs" / "SUIVI_23_11_2026.md"
ANNEXES = RACINE / "docs" / "ANNEXES_23_11_2026.md"
PDF = RACINE / "docs" / "SUIVI_23_11_2026.pdf"
RES = RACINE / "results"
FIGS = RACINE / "figures" / "vingt_trois"
TMC2 = RACINE / "mpeg-pcc-tmc2-clean"
SEQS = ["longdress", "soldier"]

pytestmark = pytest.mark.skipif(
    not (LOT.exists() and (RES / "suivi_23_11_domaine.csv").exists()),
    reason="lot ou CSV du 23/11 absents")

import fig_suivi_23_11 as F  # noqa: E402
import doc_suivi_23_11 as D  # noqa: E402


# ---------------------------------------------------------------- fixtures
@pytest.fixture(scope="module")
def brut():
    return pd.read_csv(LOT / "results.csv")


@pytest.fixture(scope="module")
def etapes():
    return pd.read_csv(LOT / "stage_energy.csv")


@pytest.fixture(scope="module")
def doc():
    if not DOC.exists():
        pytest.skip("document non genere")
    return DOC.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def annexes():
    if not ANNEXES.exists():
        pytest.skip("annexes non generees")
    return ANNEXES.read_text(encoding="utf-8")


@pytest.fixture(params=["suivi", "annexes"])
def texte(request, doc, annexes):
    """Les deux documents : les garde-fous de fond s'appliquent a l'un comme a l'autre."""
    return doc if request.param == "suivi" else annexes


@pytest.fixture(scope="module")
def rendu():
    """Regenere toutes les figures : l'audit des polices lit le rendu reel."""
    return F.toutes()


def csv(nom):
    return pd.read_csv(RES / f"suivi_23_11_{nom}.csv")


def source(*parties):
    p = TMC2.joinpath(*parties)
    if not p.exists():
        pytest.skip(f"source TMC2 absente : {p.name}")
    return p.read_text(errors="replace")


# ---------------------------------------------------------------- 1. integrite
def test_lot_complet(brut):
    assert len(brut) == 216
    assert (brut.status == "success").all()
    assert brut.run_id.nunique() == 216
    assert set(brut.sequence.unique()) == set(SEQS)


def test_un_seul_parametre_varie(brut):
    """Chaque ligne ne doit differer de la reference que par SON parametre."""
    base = {"iterationCountRefineSegmentation": 10, "nnNormalEstimation": 16,
            "geometryQP": 24, "attributeQP": 32}
    fautes = 0
    for _, x in brut.iterrows():
        for p, v in base.items():
            attendu = x.parameter_value if x.parameter == p else v
            if int(x[p]) != int(attendu):
                fautes += 1
    assert fautes == 0


def test_trois_repetitions_par_cellule(brut):
    n = brut.groupby(["parameter", "parameter_value", "sequence"]).size()
    assert set(n.unique()) == {3}
    assert len(n) == 72


# ---------------------------------------------------------------- 2. Q1
def test_q1_qp_borne_de_l_encodeur_hm():
    """Le minimum -12 vient du controle de HM, pas du decodeur : on lit CE controle."""
    src = source("source", "lib", "PccLibVideoEncoder", "source", "PCCHMVideoEncoderCfg.cpp")
    assert re.search(r"m_iQP\s*<\s*-6\s*\*\s*\(\s*m_internalBitDepth\[CHANNEL_TYPE_LUMA\]\s*-\s*8\s*\)"
                     r"\s*\|\|\s*m_iQP\s*>\s*51", src), "le controle de QP de HM a change"
    assert "QP exceeds supported range" in src
    dom = csv("domaine")
    for p in ["geometryQP", "attributeQP"]:
        d = dom[dom.parametre == p].iloc[0]
        assert int(d.min_code) == -6 * (10 - 8) and int(d.max_code) == 51


def test_q1_qp_est_un_int_dans_toute_la_chaine():
    """Un QP negatif ne peut passer que si TMC2 le garde signe jusqu'a HM."""
    h = source("source", "lib", "PccLibEncoder", "include", "PCCEncoderParameters.h")
    assert re.search(r"\bint\s+geometryQP_\s*;", h) and re.search(r"\bint\s+attributeQP_\s*;", h)
    v = source("source", "lib", "PccLibEncoder", "include", "PCCVideoEncoder.h")
    assert re.search(r"const\s+int\s+qp\b", v)


def test_q1_profondeur_interne_lue_dans_les_216_journaux(brut):
    """Chemin independant du generateur : on compte les profondeurs dans chaque journal."""
    dix, huit = 0, 0
    for rid in brut.run_id:
        txt = (LOT / "logs" / f"{rid}.log").read_text(errors="replace")
        lignes = [l for l in txt.splitlines() if l.startswith("HMEncoder ")]
        assert len(lignes) == 3, (rid, len(lignes))     # occupation, geometrie, attribut
        for l in lignes:
            b = int(re.search(r"--InternalBitDepth=(\d+)", l).group(1))
            flux = re.search(r"_GOF\d+_(occupancy|geometry|attribute)\.bin", l).group(1)
            assert b == (8 if flux == "occupancy" else 10), (rid, flux, b)
            dix += b == 10
            huit += b == 8
    assert (dix, huit) == (432, 216)


def test_q1_iterations_boucle_do_while():
    """« 0 se comporte comme 1 » n'est vrai que si la boucle est un do-while."""
    src = source("source", "lib", "PccLibEncoder", "source", "PCCPatchSegmenter.cpp")
    assert re.search(r"\}\s*while\s*\(\s*\+\+iter\s*<\s*iterationCount\s*\)", src)
    dom = csv("domaine")
    d = dom[dom.parametre == "iterationCountRefineSegmentation"].iloc[0]
    assert int(d.min_code) == 0 and pd.isna(d.max_code)


def test_q1_normales_k_minimum():
    """k >= 3 annonce : le code doit exiger count > 1 et diviser par count - 1."""
    src = source("source", "lib", "PccLibEncoder", "source", "PCCNormalsGenerator.cpp")
    assert "count() > 1" in src
    assert re.search(r"covMat\s*/=\s*\(\s*nNResult\.count\(\)\s*-\s*1", src)
    assert int(csv("domaine").query("parametre == 'nnNormalEstimation'").min_code.iloc[0]) == 3


def test_q1_kdtree_ne_plafonne_pas_k():
    """Le document dit que k > nb de points est un comportement INDEFINI (et pas « plafonne »)."""
    src = source("source", "lib", "PccLibCommon", "source", "PCCKdTree.cpp")
    m = re.search(r"void PCCKdTree::search\(.*?\n\}", src, re.S)
    assert m and "knnSearch" in m.group(0) and "assert( retSize == results.size() )" in m.group(0)
    assert "std::min" not in m.group(0), "k serait plafonne : le texte du suivi serait faux"


def test_q1_aucun_parametre_pousse_jusqu_a_sa_borne():
    dom = csv("domaine")
    assert not dom.teste_jusqu_a_la_borne.any()
    qp = dom[dom.parametre.str.contains("QP")]
    assert (qp.max_teste < 51).all() and (qp.min_teste > -12).all()


def test_q1_six_directions_de_projection():
    h = source("source", "lib", "PccLibEncoder", "include", "PCCPatchSegmenter.h")
    assert re.search(r"orientationCount6\s*=\s*6", h) and re.search(r"orientations6\[6\]", h)


# ---------------------------------------------------------------- 3. Q2
def test_q2_parts_sous_etapes_recalculees(etapes):
    sous = csv("sous_etapes")
    for q in SEQS:
        for parent in ["patch_generation", "geometry_video_encoding_d0",
                       "attribute_video_encoding_t0"]:
            pj = etapes[(etapes.sequence == q) & (etapes.stage_name == parent)
                        & (etapes.is_reference == 1)].raw_stage_energy_j.mean()
            for _, row in sous[(sous.sequence == q) & (sous.parent == parent)
                               & (sous.enfant != "[total]")].iterrows():
                nom = f"{parent}.{row.enfant}"
                attendu = etapes[(etapes.sequence == q) & (etapes.stage_name == nom)
                                 & (etapes.is_reference == 1)].raw_stage_energy_j.mean()
                assert abs(row.energie_j - attendu) < 1e-6
                assert abs(row.part_energie_pct - 100 * attendu / pj) < 1e-6


def test_q2_enfants_hm_marques_estimes(etapes):
    hm = etapes[etapes.parent_stage.isin(["geometry_video_encoding_d0",
                                          "attribute_video_encoding_t0"])]
    assert (hm.energy_method == "sampled_time_attribution").all()
    assert (hm.measurement_status == "estimated").all() and hm.energy_is_estimate.all()
    sous = csv("sous_etapes")
    assert sous[(sous.parent != "patch_generation") & (sous.enfant != "[total]")].energie_estimee.all()
    assert (etapes[etapes.parent_stage == "patch_generation"].energy_method == "direct_rapl").all()


def test_q2_patch_generation_deux_enfants_fiables():
    sous = csv("sous_etapes")
    pg = sous[(sous.parent == "patch_generation") & (sous.enfant != "[total]")]
    assert sorted(pg[pg.statut == "ok"].enfant.unique()) == ["normal_estimation",
                                                              "segmentation_refinement"]
    assert len(pg[pg.statut != "ok"].enfant.unique()) == 3


def test_q2_decision_de_mode_domine():
    sous = csv("sous_etapes")
    for q in SEQS:
        for p in ["geometry_video_encoding_d0", "attribute_video_encoding_t0"]:
            g = sous[(sous.sequence == q) & (sous.parent == p) & (sous.enfant != "[total]")]
            top = g.nlargest(1, "part_energie_pct").iloc[0]
            assert top.enfant == "prediction_mode_decisions" and 60 < top.part_energie_pct < 70


def test_q2_les_trois_autres_sous_etapes_hm_au_plus_quatre_pour_cent():
    """Corrige une erreur du premier jet : « sous 3 % » etait faux (3,01 %)."""
    sous = csv("sous_etapes")
    pire = 0.0
    for q in SEQS:
        for p in ["geometry_video_encoding_d0", "attribute_video_encoding_t0"]:
            g = sous[(sous.sequence == q) & (sous.parent == p) & (sous.enfant != "[total]")
                     & ~sous.enfant.isin(["prediction_mode_decisions",
                                          "transform_quantization_reconstruction"])]
            pire = max(pire, g.part_energie_pct.sum())
    assert 3.0 < pire < 4.0, pire          # le maximum DEPASSE 3 % : on ne doit plus ecrire « sous 3 % »


def test_q2_trois_etapes_majoritaires():
    rac = csv("racines")
    trois = ["patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0"]
    for q in SEQS:
        g = rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")]
        assert set(g.nlargest(3, "part_energie_pct").etape) == set(trois)
        assert g[g.etape.isin(trois)].part_energie_pct.sum() > 75


def test_q2_part_hors_etapes_en_energie_et_en_duree():
    """Corrige « 19 % du temps » : c'est ~18 % de l'ENERGIE, ~15 % du TEMPS."""
    rac = csv("racines")
    for q in SEQS:
        g = rac[(rac.sequence == q) & (rac.etape != "whole_process_including_metrics")]
        assert 17 < 100 - g.part_energie_pct.sum() < 19.5
        assert 14 < 100 - g.part_duree_pct.sum() < 16.5


def test_q2_effet_apparie_recalcule(etapes):
    eff = csv("effets")
    for q in SEQS:
        d = etapes[(etapes.parameter == "nnNormalEstimation") & (etapes.sequence == q)
                   & (etapes.stage_name == "patch_generation.normal_estimation")]
        ref = d[d.is_reference == 1].set_index("block_id").raw_stage_energy_j
        cand = d[(d.parameter_value == 64) & (d.is_reference == 0)]
        pct = np.array([100 * (x.raw_stage_energy_j / ref[x.block_id] - 1) for _, x in cand.iterrows()])
        ligne = eff[(eff.parametre == "nnNormalEstimation") & (eff.sequence == q)
                    & (eff.valeur == 64)].iloc[0]
        assert abs(ligne.etape_pct - pct.mean()) < 1e-6


def test_q2_holm_recalcule_independamment(brut, etapes):
    """p-values refaites a la main (t = moyenne / erreur-type) et Holm re-ecrit."""
    eff = csv("effets")
    assert len(eff) == 64
    for idx in [0, 17, 33, 50]:
        e = eff.iloc[idx]
        d = brut[(brut.parameter == e.parametre) & (brut.sequence == e.sequence)]
        ref = d[d.is_reference == 1].set_index("block_id").rapl_package_energy_j
        c = d[(d.parameter_value == e.valeur) & (d.is_reference == 0)]
        pct = np.array([100 * (x.rapl_package_energy_j / ref[x.block_id] - 1) for _, x in c.iterrows()])
        t = pct.mean() / (pct.std(ddof=1) / np.sqrt(len(pct)))
        assert abs(e.p_run - 2 * sps.t.sf(abs(t), len(pct) - 1)) < 1e-9

    def holm_a_la_main(p):
        ordre = sorted(range(len(p)), key=lambda i: p[i])
        m, sortie, prec = len(p), [0.0] * len(p), 0.0
        for rang, i in enumerate(ordre):
            prec = max(prec, min(1.0, (m - rang) * p[i]))
            sortie[i] = prec
        return sortie
    assert np.allclose(eff.holm_run, holm_a_la_main(eff.p_run.tolist()))
    assert np.allclose(eff.holm_etape, holm_a_la_main(eff.p_etape.tolist()))
    # invariants : Holm ne peut que durcir, et « IC sans zero » equivaut a p < 0,05
    assert (eff.holm_run >= eff.p_run - 1e-12).all()
    assert (eff.run_detecte == (eff.p_run < 0.05)).all()
    assert (eff.etape_detectee == (eff.p_etape < 0.05)).all()
    assert eff.run_holm.sum() < eff.run_detecte.sum() and eff.etape_holm.sum() < eff.etape_detectee.sum()


def test_q2_prediction_recalculee(etapes, brut):
    pred = csv("prediction")
    assert len(pred) == 64
    p, q, v = "nnNormalEstimation", "longdress", 5
    st = "patch_generation.normal_estimation"
    ref_st = etapes[(etapes.parameter == p) & (etapes.sequence == q) & (etapes.stage_name == st)
                    & (etapes.is_reference == 1)].raw_stage_energy_j.mean()
    ref_tot = brut[(brut.parameter == p) & (brut.sequence == q) & (brut.is_reference == 1)
                   ].rapl_package_energy_j.mean()
    e = csv("effets").query("parametre == @p and sequence == @q and valeur == @v").iloc[0]
    ligne = pred.query("parametre == @p and sequence == @q and valeur == @v").iloc[0]
    assert abs(ligne.predit_pct - ref_st / ref_tot * e.etape_pct) < 1e-9
    assert pred.dans_ic.sum() >= 55
    pente = np.polyfit(pred.predit_pct, pred.run_pct, 1)[0]
    assert 0.9 < pente < 1.15


def test_q2_qp_transformee_baisse_plus_vite_que_decision_de_mode():
    qpe = csv("qp_enfants")
    for p in ["geometryQP", "attributeQP"]:
        for q in SEQS:
            g = qpe[(qpe.parametre == p) & (qpe.sequence == q)].sort_values("valeur")
            tq = g.tq_j.iloc[-1] / g.tq_j.iloc[0] - 1
            md = g.md_j.iloc[-1] / g.md_j.iloc[0] - 1
            assert tq < md < 0
            assert np.allclose(g.tq_j + g.md_j + g.autres_j, g.parent_j)      # cloture exacte


def test_q2_plateau_qp_attribut():
    qpe = csv("qp_enfants")
    for q in SEQS:
        g = qpe[(qpe.parametre == "attributeQP") & (qpe.sequence == q) & (qpe.valeur >= 42)]
        assert 100 * (g.parent_j.max() / g.parent_j.min() - 1) < 8
        a, b = (qpe[(qpe.parametre == "attributeQP") & (qpe.sequence == q) & (qpe.valeur == v)].psnr_y.iloc[0]
                for v in (42, 48))
        assert a - b > 2


def test_q2_palier_spatial_recalcule(etapes, brut):
    st = "patch_generation.spatial_preparation"
    g = etapes[(etapes.parameter == "nnNormalEstimation") & (etapes.stage_name == st)]
    ld = g[g.sequence == "longdress"]
    bas = ld[ld.parameter_value <= 8].raw_stage_energy_j
    haut = ld[ld.parameter_value >= 16].raw_stage_energy_j
    assert bas.max() < haut.min(), "les 3 blocs ne separent plus k bas et k haut"
    assert 100 * (bas.mean() / haut.mean() - 1) < -20
    d_bas = ld[ld.parameter_value <= 8].stage_wall_ms.mean()
    d_haut = ld[ld.parameter_value >= 16].stage_wall_ms.mean()
    assert abs(100 * (d_bas / d_haut - 1)) < 5
    so = g[g.sequence == "soldier"]
    assert abs(100 * (so[so.parameter_value <= 8].raw_stage_energy_j.mean()
                      / so[so.parameter_value >= 16].raw_stage_energy_j.mean() - 1)) < 5
    assert csv("spatial_ordre").entrelace.all()


def test_q2_fiabilite_puissance_implicite():
    fia = csv("fiabilite")

    def w(q, c):
        return float(fia[(fia.sequence == q) & (fia.enfant == c)].puissance_w.iloc[0])
    for q in SEQS:
        for c in ["normal_estimation", "segmentation_refinement"]:
            assert 9 < w(q, c) < 11.5
        assert w(q, "spatial_preparation") > w(q, "run_complet")
    assert max(w(q, "connected_components") for q in SEQS) / min(w(q, "connected_components") for q in SEQS) > 1.5


def test_q2_cout_unitaire_positif_et_lineaire():
    p = csv("pentes")
    assert (p.j_par_unite > 0).all() and (p.r2_energie > 0.98).all()


def test_lots_comparaison_recalculee(brut):
    """Joules et duree des deux lots, recalcules sans passer par le generateur."""
    old = pd.read_csv(ANCIEN / "results.csv")
    lots = csv("lots")
    for q in SEQS:
        a = old[(old.is_reference == 1) & (old.sequence == q) & (old.status == "success")]
        b = brut[(brut.is_reference == 1) & (brut.sequence == q)]
        ligne = lots[lots.sequence == q].iloc[0]
        assert abs(ligne.d_energie_pct - 100 * (b.rapl_package_energy_j.mean() / a.rapl_package_energy_j.mean() - 1)) < 1e-9
        assert 15 < ligne.d_energie_pct < 30 and 0 < ligne.d_duree_pct < 10


def test_garde_fous_lus_dans_les_json_de_mohamed():
    gf = csv("garde_fous")
    assert gf[gf.type == "surcout"].flux_identique.all()
    assert len(gf[gf.type == "surcout"]) == 3
    st = gf[gf.type == "stabilite"]
    assert st.cv_puissance_pct.max() > st.seuil_pct.iloc[0]        # le test a bien echoue
    assert abs(st.cv_puissance_pct.max() - 5.66) < 0.01


# ---------------------------------------------------------------- 4. Q3
def test_q3_qualite_deterministe(brut):
    g = brut.groupby(["parameter", "parameter_value", "sequence"])
    assert g.bitstream_sha256.nunique().max() == 1
    assert g.psnr_y.nunique().max() == 1 and g.psnr_p2point.nunique().max() == 1


def test_q3_qp_attribut_laisse_la_geometrie_intacte(brut):
    for q in SEQS:
        g = brut[(brut.parameter == "attributeQP") & (brut.sequence == q)]
        assert g.psnr_p2point.nunique() == 1 and g.geometry_bpp.nunique() == 1
        assert g.occupancy_bpp.nunique() == 1
    qual = csv("qualite")
    assert (qual[qual.parametre == "attributeQP"].etendue_geo_db == 0.0).all()


def test_q3_k_ne_change_pas_la_qualite_mais_change_l_energie():
    qual = csv("qualite")
    k = qual[qual.parametre == "nnNormalEstimation"]
    for col in ["etendue_geo_db", "etendue_y_db", "etendue_u_db", "etendue_v_db"]:
        assert (k[col] < 0.25).all(), col           # geometrie ET les 3 composantes de couleur
    assert (k.etendue_energie_pct > 30).all()


def test_q3_qp_change_vraiment_la_qualite():
    qual = csv("qualite")
    gq = qual[qual.parametre == "geometryQP"]
    aq = qual[qual.parametre == "attributeQP"]
    assert (gq.etendue_geo_db > 9).all() and (aq.etendue_y_db > 12).all()
    k = qual[qual.parametre == "nnNormalEstimation"].etendue_geo_db.max()
    assert gq.etendue_geo_db.min() / k > 50


def meta_octets(rid):
    txt = (LOT / "logs" / f"{rid}.log").read_text(errors="replace")
    return int(re.search(r"TotalMetadata:\s+(\d+) B", txt).group(1))


def test_q3_debit_et_metadonnees_recalcules_depuis_les_journaux(brut):
    """Chemin independant : on relit les journaux au lieu d'utiliser la colonne du generateur."""
    deb = csv("debit")
    for p, v in [("nnNormalEstimation", 5), ("iterationCountRefineSegmentation", 1)]:
        for q in SEQS:
            g = brut[(brut.parameter == p) & (brut.sequence == q)]
            ref = g[g.is_reference == 1]
            var = g[g.parameter_value == v]
            ligne = deb[(deb.parametre == p) & (deb.sequence == q) & (deb.valeur == v)].iloc[0]
            assert abs(ligne.debit_pct - 100 * (var.total_bpp.mean() / ref.total_bpp.mean() - 1)) < 1e-9
            m_var = np.mean([meta_octets(r) for r in var.run_id])
            m_ref = np.mean([meta_octets(r) for r in ref.run_id])
            assert abs(ligne.meta_pct - 100 * (m_var / m_ref - 1)) < 1e-9


def test_q3_k_a_une_petite_tendance_de_debit():
    """Corrige « sans tendance nette » (Fig. 9 du premier jet) : la tendance EXISTE."""
    deb = csv("debit")
    for q in SEQS:
        g = deb[(deb.parametre == "nnNormalEstimation") & (deb.sequence == q)]
        rho, p = sps.spearmanr(np.log(g.valeur), g.debit_pct)
        assert rho < -0.7 and p < 0.05
        assert g[g.valeur == 5].debit_pct.iloc[0] > 1.5          # petit k : flux plus gros
        assert g.debit_pct.abs().max() < 5


def test_q3_iterations_changent_les_patches_pas_k():
    deb = csv("debit")
    for q in SEQS:
        it = deb[(deb.parametre == "iterationCountRefineSegmentation") & (deb.sequence == q)]
        k = deb[(deb.parametre == "nnNormalEstimation") & (deb.sequence == q)]
        assert it[it.valeur == 1].meta_pct.iloc[0] > 25
        assert it.meta_pct.abs().max() > 5 * k.meta_pct.abs().max()
        assert it.debit_pct.abs().max() > 2 * k.debit_pct.abs().max()
    # ... pour une qualite qui, elle, bouge de moins de 0,4 dB
    qual = csv("qualite")
    it = qual[qual.parametre == "iterationCountRefineSegmentation"]
    assert (it.etendue_geo_db < 0.3).all() and (it.etendue_y_db < 0.4).all()


def test_q3_k5_economie_non_gratuite_et_ic_contenant_zero():
    """Verdict du document : IC qui contient zero + debit en hausse ; ne pas ecrire « gratuit »."""
    eff = csv("effets")
    deb = csv("debit")
    for q in SEQS:
        e = eff[(eff.parametre == "nnNormalEstimation") & (eff.sequence == q) & (eff.valeur == 5)].iloc[0]
        assert abs(e.run_pct) < e.run_ic95
        assert e.etape_pct < -40
        d = deb[(deb.parametre == "nnNormalEstimation") & (deb.sequence == q) & (deb.valeur == 5)].iloc[0]
        assert d.debit_pct > 1.5 and abs(d.d_psnr_geo_db) < 0.05


def test_q3_u_et_v_recalcules_depuis_les_donnees_brutes(brut):
    """U et V (composantes de couleur) : la plage de k atteint 0,22 dB sur soldier, donc « < 0,2 dB » est faux."""
    qual = csv("qualite")
    for col in ["psnr_u", "psnr_v"]:
        brut[col] = pd.to_numeric(brut[col], errors="coerce")
    for p in ["nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]:
        for q in SEQS:
            g = brut[(brut.parameter == p) & (brut.sequence == q)].groupby("parameter_value")[["psnr_u", "psnr_v"]].mean()
            ligne = qual[(qual.parametre == p) & (qual.sequence == q)].iloc[0]
            assert abs(ligne.etendue_u_db - (g.psnr_u.max() - g.psnr_u.min())) < 1e-9
            assert abs(ligne.etendue_v_db - (g.psnr_v.max() - g.psnr_v.min())) < 1e-9
    k = qual[qual.parametre == "nnNormalEstimation"]
    pire = max(k.etendue_geo_db.max(), k.etendue_y_db.max(), k.etendue_u_db.max(), k.etendue_v_db.max())
    assert 0.2 < pire < 0.25, pire        # le document ecrit « au plus 0,22 dB », pas « moins de 0,2 dB »


def test_q4_u_et_v_sous_k_8_recalcules(brut):
    kf = csv("q4_k_fin")
    for col in ["psnr_u", "psnr_v"]:
        brut[col] = pd.to_numeric(brut[col], errors="coerce")
    for q in SEQS:
        g = brut[(brut.parameter == "nnNormalEstimation") & (brut.sequence == q)].groupby("parameter_value")[["psnr_u", "psnr_v"]].mean()
        for v in (5, 6, 7, 8):
            x = kf[(kf.sequence == q) & (kf.k == v)].iloc[0]
            assert abs(x.d_psnr_u_db - (g.psnr_u[v] - g.psnr_u[16])) < 1e-9
            assert abs(x.d_psnr_v_db - (g.psnr_v[v] - g.psnr_v[16])) < 1e-9


def test_q1_courbes_formes_recalculees(brut):
    """Les formes decrites dans « 1.1 » (plateau k <= 8, hausse au-dessus de 16, plateau QP attribut >= 42)."""
    eff = csv("effets")

    def run(p, q, v):
        d = brut[(brut.parameter == p) & (brut.sequence == q)]
        ref = dict(zip(d[d.is_reference == 1].block_id, d[d.is_reference == 1].rapl_package_energy_j))
        c = d[(d.parameter_value == v) & (d.is_reference == 0)]
        return np.mean([100 * (x.rapl_package_energy_j / ref[x.block_id] - 1) for _, x in c.iterrows()])
    for q in SEQS:
        for v in (5, 6, 7, 8):
            assert run("nnNormalEstimation", q, v) < 0
        hauts = [run("nnNormalEstimation", q, v) for v in (32, 40, 48, 64)]
        assert hauts == sorted(hauts) and hauts[0] > 0
        plat = [run("attributeQP", q, v) for v in (42, 44, 46, 48)]
        assert max(plat) - min(plat) < 3
        it = [abs(run("iterationCountRefineSegmentation", q, v)) for v in (1, 2, 4, 5, 20, 25, 35, 50)]
        assert max(it) < 5
        # la table du document porte les memes valeurs
        e = eff[(eff.parametre == "nnNormalEstimation") & (eff.sequence == q) & (eff.valeur == 64)].iloc[0]
        assert abs(e.run_pct - hauts[-1]) < 1e-9


def test_q1_section_courbes_dans_le_document(annexes):
    assert re.search(r"^### 1\.1 Ce que fait l'énergie sur tout le domaine testé", annexes, re.M)
    assert annexes.index("### 1.1 ") < annexes.index("## Q2 —")
    assert "même échelle verticale" in annexes and "analyse de Mohamed" in annexes


# ---------------------------------------------------------------- 4 bis. Q4
ENC7 = ["patch_generation", "geometry_video_generation", "attribute_video_generation",
        "geometry_video_encoding_d0", "attribute_video_encoding_t0", "occupancy_video_encoding",
        "point_cloud_reconstruction"]
K = "nnNormalEstimation"
IT = "iterationCountRefineSegmentation"


def enc7_independant(dossier):
    """Energie de l'encodeur par run, refaite SANS les fonctions du generateur."""
    r = pd.read_csv(dossier / "results.csv")
    st = pd.read_csv(dossier / "stage_energy.csv")
    st = st[st.stage_name.isin(ENC7) & (st.measurement_status == "ok")]
    somme = st.groupby("run_id").stage_energy_j.sum()
    assert (st.groupby("run_id").size() == 7).all() and set(somme.index) == set(r.run_id)
    r["enc"] = r.run_id.map(somme)
    return r


def effet_independant(r, p, v, q):
    d = r[(r.parameter == p) & (r.sequence == q)]
    ref = dict(zip(d[d.is_reference == 1].block_id, d[d.is_reference == 1].enc))
    return np.array([100 * (x.enc / ref[x.block_id] - 1) for _, x in d[(d.parameter_value == v)
                                                                   & (d.is_reference == 0)].iterrows()])


def test_q4_energie_encodeur_des_deux_lots_recalculee(brut):
    """Les 16 cellules, par un chemin independant ; et la table publiee du 16/11 est retrouvee."""
    old = enc7_independant(ANCIEN)
    new = enc7_independant(LOT)
    rep = csv("q4_replication")
    publie = pd.read_csv(RES / "suivi_complet_effets_sequences.csv")
    assert len(rep) == 16
    for _, x in rep.iterrows():
        a = effet_independant(old, x.parametre, x.valeur, x.sequence)
        b = effet_independant(new, x.parametre, x.valeur, x.sequence)
        assert len(a) == 5 and len(b) == 3
        assert abs(x.enc15_pct - a.mean()) < 1e-9 and abs(x.enc21_pct - b.mean()) < 1e-9
        pub = publie[(publie.parametre == x.parametre) & (publie.valeur == x.valeur)
                     & (publie.sequence == x.sequence)].iloc[0]
        assert abs(pub.energie_pct - a.mean()) < 1e-9, "la definition n'est plus celle du 16/11"
        t15 = sps.t.ppf(0.975, 4) * a.std(ddof=1) / np.sqrt(5)
        t21 = sps.t.ppf(0.975, 2) * b.std(ddof=1) / np.sqrt(3)
        assert abs(x.enc15_ic - t15) < 1e-9 and abs(x.enc21_ic - t21) < 1e-9


def test_q4_signes_recouvrements_et_pente():
    rep = csv("q4_replication")
    assert rep.meme_signe.all() and rep.compatible.all()
    net = rep[rep.ic15_exclut_zero]
    assert len(net) >= 10 and net.meme_signe.all()
    assert rep.dans_ic15.sum() >= 13
    pente = np.polyfit(rep.enc15_pct, rep.enc21_pct, 1)[0]
    assert 0.8 < pente < 1.0
    assert rep.ic21_exclut_zero.sum() < 16            # le 21/11 ne demontre pas chaque effet isolement
    it = rep[rep.parametre == IT]
    assert not it.ic21_exclut_zero.any() and it.ic15_exclut_zero.sum() == 1


def test_q4_la_reponse_du_16_11_est_celle_des_csv_du_16_11():
    e16 = pd.read_csv(RES / "suivi_16_11_effets.csv")
    h = e16[(e16.parametre == K) & (e16.valeur == 8)].iloc[0]
    assert abs(h.variation_pct + 3.76) < 0.01 and abs(h.ic95_sequences - 1.97) < 0.01
    assert not e16[e16.parametre == IT].signif_holm.any()


def test_q4_flux_binaires_identiques_entre_les_deux_lots(brut):
    old = pd.read_csv(ANCIEN / "results.csv")
    flux = csv("q4_flux")
    assert len(flux) == 24 and flux.octets_identiques.all() and flux.un_seul_flux_par_lot.all()
    for _, x in flux.iterrows():
        a = old[(old.parameter == x.parametre) & (old.sequence == x.sequence)
                & (old.parameter_value == x.valeur)].bitstream_bytes
        b = brut[(brut.parameter == x.parametre) & (brut.sequence == x.sequence)
                 & (brut.parameter_value == x.valeur)].bitstream_bytes
        assert a.nunique() == 1 and b.nunique() == 1 and a.iloc[0] == b.iloc[0]
    assert flux.ecart_psnr_geo_db.abs().max() < 1e-3 and flux.ecart_debit_pct.abs().max() < 1e-2


def test_q4_cout_par_voisin_deduit_puis_mesure():
    """Pente refaite a la main sur 3 niveaux ; les 324 ms et 65 ms du 16/11 sont retrouves."""
    olds = pd.read_csv(ANCIEN / "stage_energy.csv")
    news = pd.read_csv(LOT / "stage_energy.csv")

    def pente(df, stage, p, niv, q):
        g = df[(df.stage_name == stage) & (df.parameter == p) & (df.sequence == q)
               & (df.parameter_value.isin(niv)) & (df.measurement_status == "ok")]
        m = g.groupby("parameter_value").stage_wall_ms.mean()
        return np.polyfit(m.index.astype(float), m.values, 1)[0]
    mec = csv("q4_mecanisme")
    for q in SEQS:
        x = mec[(mec.parametre == K) & (mec.sequence == q)].iloc[0]
        assert abs(x.ms_par_unite_deduit_15 - pente(olds, "patch_generation", K, [8, 16, 32], q)) < 1e-6
        assert abs(x.ms_par_unite_mesure_21 - pente(news, "patch_generation.normal_estimation", K, [8, 16, 32], q)) < 1e-6
        assert abs(x.ms_par_unite_mesure_21 / x.ms_par_unite_deduit_15 - 1) < 0.05
    quatre = np.mean([pente(olds, "patch_generation", K, [8, 16, 32], q)
                      for q in ["longdress", "loot", "redandblack", "soldier"]])
    assert abs(quatre - 324) < 1
    quatre_it = np.mean([pente(olds, "patch_generation", IT, [5, 10, 20], q)
                         for q in ["longdress", "loot", "redandblack", "soldier"]])
    assert abs(quatre_it - 65) < 1
    pi = {q: mec[(mec.parametre == IT) & (mec.sequence == q)].iloc[0] for q in SEQS}
    assert pi["soldier"].ms_par_unite_mesure_21 / pi["longdress"].ms_par_unite_mesure_21 > 5
    assert abs(mec[mec.parametre == K].part_4_sequences_15_pct.iloc[0] - 39) < 1


def test_q4_k_fin_recalcule_et_rendement_decroissant(brut, etapes):
    kf = csv("q4_k_fin")
    new = enc7_independant(LOT)
    for q in SEQS:
        ne_ref = etapes[(etapes.parameter == K) & (etapes.sequence == q)
                        & (etapes.stage_name == "patch_generation.normal_estimation")
                        & (etapes.is_reference == 1)].raw_stage_energy_j.mean()
        enc_ref = new[(new.parameter == K) & (new.sequence == q) & (new.is_reference == 1)].enc.mean()
        g = etapes[(etapes.parameter == K) & (etapes.sequence == q)
                   & (etapes.stage_name == "patch_generation.normal_estimation")]
        ref = dict(zip(g[g.is_reference == 1].block_id, g[g.is_reference == 1].raw_stage_energy_j))
        c = g[(g.parameter_value == 5) & (g.is_reference == 0)]
        sous = np.mean([100 * (x.raw_stage_energy_j / ref[x.block_id] - 1) for _, x in c.iterrows()])
        ligne = kf[(kf.sequence == q) & (kf.k == 5)].iloc[0]
        assert abs(ligne.enc_predit_pct - ne_ref / enc_ref * sous) < 1e-9
        b = brut[(brut.parameter == K) & (brut.sequence == q)].groupby("parameter_value").total_bpp.mean()
        assert abs(ligne.debit_pct - 100 * (b[5] / b[16] - 1)) < 1e-9
        g_ = kf[kf.sequence == q].set_index("k")
        assert g_.loc[6, "debit_pct"] > 1.5 * g_.loc[7, "debit_pct"]
        d1 = abs(g_.loc[8, "enc_predit_pct"]) / g_.loc[8, "debit_pct"]
        d2 = abs(g_.loc[5, "enc_predit_pct"] - g_.loc[8, "enc_predit_pct"]) / (g_.loc[5, "debit_pct"] - g_.loc[8, "debit_pct"])
        assert d1 / d2 > 2
    assert kf.dans_ic.all()


def test_q4_le_lot_du_21_11_est_mono_fil_donc_muet_sur_les_threads(brut):
    assert set(brut.nbThread.unique()) == {1}
    assert 4 not in F.SWEEPS[K] and 12 not in F.SWEEPS[K]


def test_q4_document(annexes):
    assert "## Q4 —" in annexes
    for h in ["4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7"]:
        assert re.search(rf"^### {re.escape(h)} ", annexes, re.M), h
    assert "2 des 4 séquences" in annexes and "Deux séquences sur quatre" in annexes
    assert "**Non couvert**" in annexes and "**Pas faite**" in annexes
    # la section Q4 vient APRES la Q3 et AVANT les propositions
    assert annexes.index("## Q3 —") < annexes.index("## Q4 —") < annexes.index("## Ce que nous proposons")


# ---------------------------------------------------------------- 5. lisibilite
def png_px(p):
    d = p.read_bytes()
    assert d[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", d[16:24])


NOMS = ["q1_domaine.png", "q2_racines.png", "q2_patch_generation.png", "q2_encodages_video.png",
        "q2_qp_enfants.png", "q2_gain_visibilite.png", "q2_prediction.png", "q2_cout_unitaire.png",
        "q2_spatial.png", "q3_qualite.png", "q3_arbitrage.png", "q3_debit.png",
        "q4_replication.png", "q4_mecanisme.png", "q4_k_fin.png", "q1_courbes_energie.png",
        "q5_compromis_k.png"]


@pytest.mark.parametrize("nom", NOMS)
def test_figure_largeur_lisible(nom):
    p = FIGS / nom
    if not p.exists():
        pytest.skip("figure non generee")
    w, h = png_px(p)
    assert 880 <= w <= 1000, (nom, w)
    assert h <= 1100, (nom, h)


def test_aucun_texte_sous_9_pt_sur_le_rendu_reel(rendu):
    """Lit les polices REELLES (etiquettes, graduations, legendes) de chacune des 17 figures."""
    assert set(rendu["audit"]) == set(NOMS)
    petits = {k: v for k, v in rendu["audit"].items() if v}
    assert not petits, petits


def test_l_audit_des_polices_detecte_un_texte_trop_petit(tmp_path, monkeypatch):
    """Sabotage de l'audit lui-meme : un texte a 8 pt doit etre signale."""
    monkeypatch.setattr(F, "FIGS", str(tmp_path))
    fig, ax = plt.subplots(figsize=(9, 3), dpi=105)
    ax.plot([0, 1], [0, 1])
    ax.annotate("trop petit", (0.5, 0.5), fontsize=8.0)
    ax.set_xlabel("axe", fontsize=12)
    F._fin(fig, "test_sabotage.png")
    assert F.AUDIT["test_sabotage.png"] and F.AUDIT["test_sabotage.png"][0][1] == 8.0
    F.AUDIT.pop("test_sabotage.png")


def test_les_graduations_ne_sont_plus_a_8_5_pt(rendu):
    """Cause racine du defaut du premier jet : style_axes() fixait les graduations a 8,5 pt."""
    t = F.theme(False)
    fig, ax = plt.subplots()
    F._ax(ax, t)
    assert ax.xaxis.get_ticklabels()[0].get_fontsize() >= F.TAILLE_MIN_PT
    plt.close(fig)


def test_toutes_les_figures_du_document_existent(doc):
    refs = re.findall(r"\(\.\./figures/vingt_trois/([^)]+)\)", doc)
    assert len(refs) == len(NOMS) and set(refs) == set(NOMS)
    for ref in refs:
        assert (FIGS / ref).exists(), ref


def test_pdf_contient_toutes_les_figures():
    fitz = pytest.importorskip("pymupdf")
    if not PDF.exists():
        pytest.skip("PDF non genere")
    d = fitz.open(str(PDF))
    assert sum(len(p.get_images(full=True)) for p in d) == len(NOMS)


# ---------------------------------------------------------------- 6. document
def test_document_coherent_moyennes_et_intervalles(texte):
    D.coherent(texte)


def test_document_repond_aux_trois_questions(doc):
    for titre in ["## Q1 —", "## Q2 —", "## Q3 —"]:
        assert titre in doc
    assert "ESTIMÉE" in doc or "estimée" in doc
    assert "0,00 dB" in doc


def test_document_ne_melange_pas_les_lots(doc):
    assert "On ne mélange donc pas les joules absolus des deux lots" in doc


def test_document_sans_residu_de_generation(texte):
    # Hors blocs et extraits de code : `++iter` est legitime dans un extrait C++.
    sans_code = re.sub(r"```.*?```", "", texte, flags=re.S)
    sans_code = re.sub(r"`[^`]*`", "", sans_code)
    for motif in [r"\bnan\b", r"\bNaN\b", r"\bNone\b", r"\bnone\b", r"\binf\b",
                  r"bound method", r"\[\+0,0\s*;\s*\+0,0\]", r"<[a-z_]+ object at",
                  r"−0,00", r"\+\+", r"% %"]:
        assert not re.search(motif, sans_code), motif
    assert not re.search(r"±\s*(?![0-9])", sans_code)


def test_document_ne_reaffirme_pas_les_erreurs_corrigees(texte):
    """Chaque phrase retiree pour cause de FAUSSETE ne doit pas revenir."""
    interdits = [
        "QP de 0 à 51", "QP de **0 à 51**", "de 0 à 51",              # le minimum est -12
        "restent sous 3 %",                                            # 3,01 % dans un cas
        "sans tendance nette",                                         # la tendance existe
        "économie gratuite", "Expliqué, preuve",                       # trop fort
        "plafonné par le nombre de points",                            # faux : comportement indefini
        "du temps du processus",                                       # c'etait de l'ENERGIE
        "Trois paramètres",                                            # il y en a 4
        "se répliquent ceux du 15/11", "prédit presque exactement",
        "+2,1 % (longdress) et +3,0 % (soldier) plus gros",
        # Q4
        "12 effets sur 12", "20 comparaisons par séquence",
        "indiscernables de zéro dans les deux lots", "s'essouffle",
        "Le débit **double**", "meilleur compromis que nous connaissions",
        "confirmée sur les quatre séquences", "confirmée sur les 4 séquences",
        # U et V : « moins de 0,2 dB » etait faux (U de soldier : 0,22 dB sur tout le domaine de k)
        "déplace la qualité de moins de 0,2 dB", "en géométrie comme en couleur."]
    for phrase in interdits:
        assert phrase not in texte, phrase


def test_document_renvois_vers_les_bonnes_sections(annexes):
    titres = set(re.findall(r"^### (\d+\.\d+) ", annexes, re.M))
    for ref in set(re.findall(r"§(\d+\.\d+)", annexes)):
        assert ref in titres, f"renvoi vers une section inexistante : §{ref}"
    # La phrase sur Holm doit renvoyer a la section qui CONTIENT le tableau Holm.
    ref = re.search(r"avant et après correction \(§(\d+\.\d+)\)", annexes).group(1)
    section = re.split(r"^### ", annexes, flags=re.M)
    cible = [s for s in section if s.startswith(ref + " ")][0]
    assert "Holm" in cible and "Combien de cellules" in cible
    ref2 = re.search(r"palier de la préparation spatiale \(§(\d+\.\d+)\)", annexes).group(1)
    assert "préparation spatiale" in [s for s in section if s.startswith(ref2 + " ")][0]


def test_numerotation_des_figures_et_des_tableaux(doc, annexes):
    # Memes numeros de figures dans le suivi et dans les annexes.
    for texte in (doc, annexes):
        figs = [int(n) for n in re.findall(r"^\*Figure (\d+) — ", texte, re.M)]
        assert figs == list(range(1, len(NOMS) + 1))
    tabs = [int(n) for n in re.findall(r"^\*\*Tableau (\d+) — ", annexes, re.M)]
    assert tabs == list(range(1, len(tabs) + 1)) and len(tabs) >= 6
    # chaque « la figure N » du texte designe la bonne figure (celle du debit)
    for texte in (doc, annexes):
        for n in re.findall(r"la figure (\d+)", texte):
            assert re.search(rf"^\*Figure {n} — Débit total", texte, re.M)


def test_q5_defaut_16_lu_dans_les_fichiers_et_documente_avec_sa_ligne(doc, annexes):
    """Les numeros de ligne cites sont ceux des fichiers (verification independante)."""
    src = source("source", "lib", "PccLibEncoder", "source", "PCCEncoderParameters.cpp").splitlines()
    cfg = source("cfg", "common", "ctc-common.cfg").splitlines()
    l_code = next(i for i, l in enumerate(src, 1) if re.search(r"nnNormalEstimation_\s*=\s*16;", l))
    l_cfg = next(i for i, l in enumerate(cfg, 1) if re.match(r"nnNormalEstimation:\s+16\b", l))
    for texte in (doc, annexes):
        assert f"`PCCEncoderParameters.cpp`, ligne {l_code}" in texte
        assert f"`ctc-common.cfg`, ligne {l_cfg}" in texte


def test_q5_aucune_justification_n_est_inventee(doc, annexes):
    """On ne doit jamais affirmer connaitre la raison du choix de 16."""
    for texte in (doc, annexes):
        assert "Nous ne le savons pas" in texte or "Nous ne savons pas" in texte
        for phrase in ["MPEG a choisi 16 pour", "16 a été choisi pour", "la raison est que",
                       "16 est un coude", "16 est le meilleur"]:
            assert phrase not in texte, phrase
    assert "pas un coude net" in doc and "pas un coude net" in annexes
    assert "non consultés" in annexes.lower()      # ce qui n'a PAS ete lu est dit


def test_q5_debit_selon_k_recalcule_a_la_main(brut):
    deb = csv("debit")
    for q in SEQS:
        g = brut[(brut.parameter == K) & (brut.sequence == q)].groupby("parameter_value").total_bpp.mean()
        for v in (8, 32, 64):
            x = deb[(deb.parametre == K) & (deb.sequence == q) & (deb.valeur == v)].iloc[0]
            assert abs(x.debit_pct - 100 * (g[v] / g[16] - 1)) < 1e-9
        assert g[8] > g[16] > g[32]                 # le flux rétrécit quand k grandit jusqu'a 32
        assert abs(100 * (g[64] / g[16] - 1) - 100 * (g[32] / g[16] - 1)) < 0.6     # puis il est plat


def test_q5_quatre_sequences_du_15_11_debit_k8_et_k32():
    q16 = pd.read_csv(RES / "suivi_16_11_qualite.csv")
    k = q16[q16.parametre == K]
    assert 0.5 < k[k.valeur == 8].d_bpp_pct.mean() < 1.5
    assert -1.5 < k[k.valeur == 32].d_bpp_pct.mean() < -0.5
    # « pas un coude net » : le gain de 16 a 32 est du meme ordre que celui de 8 a 16
    assert abs(k[k.valeur == 32].d_bpp_pct.mean()) > 0.5 * k[k.valeur == 8].d_bpp_pct.mean()


def test_q5_perimetre_des_mesures_avec_perte_r3_six_plans(brut):
    """Ce que le texte dit n'avoir PAS teste doit etre vrai : un seul cas, un seul mode de plans."""
    assert set(brut.case.unique()) == {"case3_lossy"}
    assert all("r3" in x for x in brut.rate_point.unique())
    modes = set()
    for rid in brut.run_id:
        txt = (LOT / "logs" / f"{rid}.log").read_text(errors="replace")
        modes.update(re.findall(r"additionalProjectionPlaneMode\s+(\d+)", txt))
    assert modes == {"0"}


def test_q5_liu_2019_decrit_bien_le_mecanisme_cite():
    pymupdf = pytest.importorskip("pymupdf")
    pdf = RACINE / "docs" / "articles" / "liu2019_comprehensive_study_mpeg_pcc.pdf"
    if not pdf.exists():
        pytest.skip("article absent")
    with pymupdf.open(str(pdf)) as d:
        pages = [i for i, pg in enumerate(d, 1)
                 if "six predefined planes" in " ".join(pg.get_text().split()).replace("ﬁ", "fi")
                 and "principal component analysis" in " ".join(pg.get_text().split())]
    assert pages, "le passage cite n'existe plus"
    txt = DOC.read_text(encoding="utf-8")
    assert f"Liu et al. (2019, page {pages[0]})" in txt


def test_q5_dans_les_annexes(annexes):
    for h in ["5.1", "5.2", "5.3", "5.4", "5.5"]:
        assert re.search(rf"^### {re.escape(h)} ", annexes, re.M), h
    assert annexes.index("## Q4 —") < annexes.index("## Q5 —") < annexes.index("## Ce que nous proposons")
    assert "(`additionalProjectionPlaneMode` = 0, vérifié dans les 216 journaux)" in annexes


def nb_tableaux(texte):
    return len(re.findall(r"^\| ?(?:---|--:|:--)", texte, re.M))


def test_suivi_court_est_court_et_garde_toutes_les_images(doc):
    """Consigne du 22/11 : texte minimal, AUCUNE image supprimee."""
    mots = len(doc.split())
    assert mots <= 2600, f"le suivi redevient trop long : {mots} mots"
    images = re.findall(r"^!\[\]\(\.\./figures/vingt_trois/([^)]+)\)", doc, re.M)
    assert sorted(images) == sorted(NOMS) and len(images) == len(NOMS)
    # chaque image est suivie de sa legende numerotee
    for n, nom in enumerate(images, 1):
        assert re.search(rf"!\[\]\(\.\./figures/vingt_trois/{re.escape(nom)}\)\n\n\*Figure {n} — ", doc)
    assert nb_tableaux(doc) <= 6, nb_tableaux(doc)


def test_suivi_court_renvoie_aux_annexes_sans_renvois_internes(doc):
    assert "ANNEXES_23_11_2026.md" in doc
    assert "§" not in doc, "un renvoi de section subsiste dans le suivi court"
    for titre in ["## En résumé", "## Q1 —", "## Q2 —", "## Q3 —", "## Q4 —", "## Q5 —",
                  "## Prochaines mesures", "## Limites"]:
        assert titre in doc, titre
    assert doc.index("## Q3 —") < doc.index("## Q4 —") < doc.index("## Q5 —") < doc.index("## Prochaines mesures")


def test_suivi_court_dit_ce_qui_n_est_pas_prouve(doc):
    """Le raccourcissement ne doit pas faire disparaitre les reserves."""
    for phrase in ["**Non couvert**", "2 séquences sur 4", "étayée par le code et les données, pas démontrée",
                   "énergie **prédite**, pas mesurée", "Holm", "estimée", "On ne mélange donc pas les joules",
                   "−12", "Anomalie non expliquée", "un seul point de débit", "Nous ne le savons pas",
                   "Hypothèse, non démontrée", "**Non testé :**"]:
        assert phrase in doc, phrase


def test_annexes_gardent_le_detail_sans_image(annexes):
    """Rien n'est supprime : le detail est en annexe, sans figure (elles sont dans le suivi)."""
    assert "![](" not in annexes
    assert len(annexes.split()) > 6000
    assert nb_tableaux(annexes) >= 12        # 14 au 22/11 ; le suivi court n'en garde que 4
    for titre in ["### 1.1 ", "### 2.4 ", "### 3.3 ", "### 4.1 ", "### 4.7 ", "## Limites de ce lot",
                  "## Où sont les fichiers"]:
        assert titre in annexes, titre
    assert annexes.count("(image : voir le suivi)") == len(NOMS)


def test_les_chiffres_du_resume_sont_aussi_dans_les_annexes(doc, annexes):
    """Les deux documents sortent des memes variables : un chiffre cle du suivi doit se retrouver."""
    for chiffre in ["16 effets", "61 cellules sur 64", "−12", "0,22 dB", "3 à 5 fois moins",
                    "7 cellules sur 64"]:
        assert chiffre in doc, chiffre
        assert chiffre in annexes, chiffre


def test_domaine_du_document_correspond_au_csv(doc):
    dom = csv("domaine")
    for _, d in dom.iterrows():
        assert d.parametre in doc
    assert "| −12 | 51 |" in doc.replace("**", "") or doc.count("| −12 |") == 2


# ---------------------------------------------------------------- 7. SABOTAGE
def _sabote(monkeypatch, nom, fonction, match=None):
    """Injecte une donnee fausse ; la generation doit echouer, et sur LE bon garde-fou si `match`."""
    if not (TMC2 / "source").is_dir():
        # sans les sources TMC2 la generation s'arrete plus tot (elle cite des lignes de code) :
        # le test passerait ou echouerait pour la mauvaise raison
        pytest.skip("source TMC2 absente : la generation du suivi s'arrete avant ce garde-fou")
    vrai = D.lire

    def faux(n):
        t = vrai(n)
        if n == nom:
            t = fonction(t.copy())
        return t
    monkeypatch.setattr(D, "lire", faux)
    with pytest.raises(AssertionError, match=match):
        D.construire()


def test_sabotage_qualite_qp_attribut(monkeypatch):
    def f(t):
        t.loc[t.parametre == "attributeQP", "etendue_geo_db"] = 3.0
        return t
    _sabote(monkeypatch, "qualite", f)


def test_sabotage_enfants_hm_presentes_comme_mesures(monkeypatch):
    def f(t):
        t.loc[t.parent != "patch_generation", "energie_estimee"] = False
        return t
    _sabote(monkeypatch, "sous_etapes", f, match='estimes')


def test_sabotage_bornes_atteintes(monkeypatch):
    def f(t):
        t.loc[:, "teste_jusqu_a_la_borne"] = True
        return t
    _sabote(monkeypatch, "domaine", f, match='sa borne')


def test_sabotage_minimum_qp_redevient_zero(monkeypatch):
    """Si le CSV disait de nouveau « QP 0..51 », la generation doit refuser."""
    def f(t):
        t.loc[t.parametre.str.endswith("QP"), "min_code"] = 0
        return t
    _sabote(monkeypatch, "domaine", f)


def test_sabotage_profondeur_interne_8_bits(monkeypatch):
    def f(t):
        t.loc[:, "bits_internes_geometrie"] = 8     # la colonne est numerique : pas de chaine
        return t
    _sabote(monkeypatch, "domaine", f)


def test_sabotage_trois_etapes_ne_dominent_plus(monkeypatch):
    def f(t):
        t.loc[t.etape == "patch_generation", "part_energie_pct"] = 0.01
        return t
    _sabote(monkeypatch, "racines", f)


def test_sabotage_decision_de_mode_ne_domine_plus(monkeypatch):
    def f(t):
        t.loc[t.enfant == "prediction_mode_decisions", "part_energie_pct"] = 5.0
        return t
    _sabote(monkeypatch, "sous_etapes", f)


def test_sabotage_k_deviendrait_un_levier_de_qualite(monkeypatch):
    def f(t):
        t.loc[t.parametre == "nnNormalEstimation", "etendue_geo_db"] = 4.0
        return t
    _sabote(monkeypatch, "qualite", f)


def test_sabotage_holm_ne_durcit_plus(monkeypatch):
    def f(t):
        t["run_holm"] = t.run_detecte
        t["etape_holm"] = t.etape_detectee
        return t
    _sabote(monkeypatch, "effets", f, match='Holm')


def test_sabotage_prediction_s_effondre(monkeypatch):
    def f(t):
        t.loc[:, "dans_ic"] = False      # la prediction ne tombe plus dans l'IC mesure
        return t
    _sabote(monkeypatch, "prediction", f)


def test_sabotage_palier_spatial_aussi_en_duree(monkeypatch):
    def f(t):
        t.loc[(t.sequence == "longdress") & (t.groupe == "bas"), "duree_ms"] *= 0.7
        return t
    _sabote(monkeypatch, "spatial", f)


def test_sabotage_palier_spatial_present_sur_soldier(monkeypatch):
    def f(t):
        t.loc[(t.sequence == "soldier") & (t.groupe == "bas"), "energie_j"] *= 0.7
        return t
    _sabote(monkeypatch, "spatial", f)


def test_sabotage_runs_non_entrelaces(monkeypatch):
    def f(t):
        t.loc[:, "entrelace"] = False
        return t
    _sabote(monkeypatch, "spatial_ordre", f, match='melanges')


def test_sabotage_tendance_de_debit_de_k_disparait(monkeypatch):
    def f(t):
        t.loc[t.parametre == "nnNormalEstimation", "debit_pct"] = 0.0
        return t
    _sabote(monkeypatch, "debit", f)


def test_sabotage_iterations_ne_changent_plus_les_patches(monkeypatch):
    def f(t):
        t.loc[t.parametre == "iterationCountRefineSegmentation", "meta_pct"] = 0.5
        return t
    _sabote(monkeypatch, "debit", f, match='meta')


def test_sabotage_transformee_ne_baisse_plus_plus_vite(monkeypatch):
    def f(t):
        t["tq_j"] = t.groupby(["parametre", "sequence"]).tq_j.transform("first")
        return t
    _sabote(monkeypatch, "qp_enfants", f)


def test_sabotage_plateau_qp_attribut_disparait(monkeypatch):
    def f(t):
        m = (t.parametre == "attributeQP") & (t.valeur >= 42)
        t.loc[m, "parent_j"] = np.linspace(200, 100, int(m.sum()))
        return t
    _sabote(monkeypatch, "qp_enfants", f)


def test_sabotage_k_deplace_la_qualite_de_plus_de_0_25_db_en_u(monkeypatch):
    def f(t):
        t.loc[t.parametre == "nnNormalEstimation", "etendue_u_db"] = 0.5
        return t
    _sabote(monkeypatch, "qualite", f, match="0,25 dB")


def test_sabotage_k_redevient_sous_0_2_db_sur_toutes_les_composantes(monkeypatch):
    """Si U et V repassaient sous 0,2 dB, la phrase « au plus X dB » devrait etre reecrite."""
    def f(t):
        m = t.parametre == "nnNormalEstimation"
        for c in ["etendue_geo_db", "etendue_y_db", "etendue_u_db", "etendue_v_db"]:
            t.loc[m, c] = 0.1
        return t
    _sabote(monkeypatch, "qualite", f, match="moins de 0,2 dB")


def test_sabotage_k_ne_monte_plus_regulierement(monkeypatch):
    def f(t):
        m = (t.parametre == "nnNormalEstimation") & (t.valeur == 48)
        t.loc[m, "run_pct"] = -30.0
        return t
    _sabote(monkeypatch, "effets", f, match="regulierement")


def test_sabotage_plateau_qp_attribut_au_niveau_du_run(monkeypatch):
    def f(t):
        m = (t.parametre == "attributeQP") & (t.valeur == 48)
        t.loc[m, "run_pct"] = -25.0
        return t
    _sabote(monkeypatch, "effets", f)


def test_sabotage_iterations_deviennent_un_levier_fort(monkeypatch):
    def f(t):
        m = (t.parametre == "iterationCountRefineSegmentation") & (t.valeur == 50)
        t.loc[m, "run_pct"] = 15.0
        return t
    _sabote(monkeypatch, "effets", f, match="iterations")


def test_sabotage_q4_un_effet_change_de_signe(monkeypatch):
    def f(t):
        t.loc[t.index[0], "meme_signe"] = False
        return t
    _sabote(monkeypatch, "q4_replication", f, match="signe")


def test_sabotage_q4_intervalles_qui_ne_se_recouvrent_plus(monkeypatch):
    def f(t):
        t.loc[t.index[0], "compatible"] = False
        return t
    _sabote(monkeypatch, "q4_replication", f, match="recouvrent")


def test_sabotage_q4_un_flux_binaire_differe(monkeypatch):
    def f(t):
        t.loc[t.index[3], "octets_identiques"] = False
        return t
    _sabote(monkeypatch, "q4_flux", f, match="flux binaire")


def test_sabotage_q4_cout_par_voisin_non_retrouve(monkeypatch):
    def f(t):
        t.loc[t.parametre == "nnNormalEstimation", "ms_par_unite_mesure_21"] *= 2.0
        return t
    _sabote(monkeypatch, "q4_mecanisme", f, match="cout par voisin")


def test_sabotage_q4_iterations_plus_de_dependance_au_contenu(monkeypatch):
    def f(t):
        m = t.parametre == "iterationCountRefineSegmentation"
        t.loc[m, "ms_par_unite_mesure_21"] = 50.0
        return t
    _sabote(monkeypatch, "q4_mecanisme", f)


def test_sabotage_q4_la_prediction_sort_de_l_ic(monkeypatch):
    def f(t):
        t.loc[t.index[1], "dans_ic"] = False
        return t
    _sabote(monkeypatch, "q4_k_fin", f, match="prediction")


def test_sabotage_q4_le_debit_n_augmente_plus_sous_k_7(monkeypatch):
    def f(t):
        t.loc[t.k == 6, "debit_pct"] = t.loc[t.k == 7, "debit_pct"].values.tolist() * 1
        return t
    _sabote(monkeypatch, "q4_k_fin", f, match="n'augmente plus")


def test_sabotage_q4_un_effet_d_iterations_devient_net_au_21_11(monkeypatch):
    def f(t):
        i = t[t.parametre == "iterationCountRefineSegmentation"].index[0]
        t.loc[i, "ic21_exclut_zero"] = True
        return t
    _sabote(monkeypatch, "q4_replication", f, match="iterations")


def test_sabotage_test_de_stabilite_reussit(monkeypatch):
    def f(t):
        t.loc[t.type == "stabilite", "cv_puissance_pct"] = 1.0
        return t
    _sabote(monkeypatch, "garde_fous", f)


def test_sabotage_instrumentation_modifie_le_flux(monkeypatch):
    def f(t):
        t.loc[t.type == "surcout", "flux_identique"] = False
        return t
    _sabote(monkeypatch, "garde_fous", f)


def test_sabotage_composantes_connexes_deviennent_plausibles(monkeypatch):
    def f(t):
        t.loc[t.enfant == "connected_components", "puissance_w"] = 12.0
        return t
    _sabote(monkeypatch, "fiabilite", f)


def test_sabotage_q5_le_debit_n_est_plus_decroissant_avec_k(monkeypatch):
    def f(t):
        m = (t.parametre == "nnNormalEstimation") & (t.valeur == 32)
        t.loc[m, "debit_pct"] = 1.0
        return t
    _sabote(monkeypatch, "debit", f)


def test_sabotage_q5_le_debit_continue_de_baisser_apres_32(monkeypatch):
    def f(t):
        m = (t.parametre == "nnNormalEstimation") & (t.valeur == 64)
        t.loc[m, "debit_pct"] = -4.0
        return t
    _sabote(monkeypatch, "debit", f, match="plat")


def test_sabotage_q5_k8_deplace_la_qualite_de_plus_de_0_05_db(monkeypatch):
    def f(t):
        m = (t.parametre == "nnNormalEstimation") & (t.valeur == 8)
        t.loc[m, "d_psnr_geo_db"] = 0.3
        return t
    _sabote(monkeypatch, "debit", f)


def test_le_garde_fou_de_coherence_rejette_une_moyenne_hors_intervalle():
    D.coherent("baisse de 55,0 % [-61,5 ; -48,4] sur longdress")
    with pytest.raises(AssertionError):
        D.coherent("baisse de 12,0 % [-61,5 ; -48,4] sur longdress")
    with pytest.raises(AssertionError):
        D.coherent("monte de +86,0 % [+32,6 ; +48,5] sur soldier")
