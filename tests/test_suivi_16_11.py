#!/usr/bin/env python3
"""Tests du suivi du 16/11 : les chiffres, les gardes, et l'honnetete des cellules.

    pytest tests/test_suivi_16_11.py -v

CE QUE CES TESTS VERROUILLENT
-----------------------------
1. L'appariement : un candidat n'est compare qu'a la reference de SON
   bloc. Compare a la moyenne des references, la derive thermique
   s'ajouterait au bruit.
2. La somme « encodeur » n'a de sens que si les 7 sous-modules sont la.
3. Holm : plusieurs tests simultanes, un risque global a controler.
4. La qualite est DETERMINISTE : si un jour elle ne l'est plus, le calcul
   « par sequence » devient faux et le test doit le dire.
5. Les chiffres du document viennent des fichiers de resultats, et ceux-ci
   se recalculent par un chemin independant.
6. Aucune cellule inventee : une etape non mesurable n'a pas de ligne.
7. Le lot est lu EN TEMPS REEL (l'ecart entre deux lignes = la duree de
   l'etape). C'est la propriete qui a fait defaut au lot du 08/11.
"""

import importlib.util
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "analysis" / "fig_suivi_16_11.py"
LOT = RACINE / "data" / "repeated_energy_ci_v1"
ANCIEN = RACINE / "data" / "final_energy_mapping" / "tmc2_stage_energy.csv"
DOC = RACINE / "docs" / "SUIVI_LUNDI_16_11_2026.md"
if not DOC.exists():                       # l'utilisateur a range les anciens suivis dans docs/History
    DOC = RACINE / "docs" / "History" / "SUIVI_LUNDI_16_11_2026.md"
EFFETS = RACINE / "results" / "suivi_16_11_effets.csv"
ETAPES = RACINE / "results" / "suivi_16_11_etapes.csv"
DIVERS = RACINE / "results" / "suivi_16_11_divers.csv"

pytestmark = pytest.mark.skipif(
    not (SCRIPT.exists() and LOT.exists()),
    reason="script ou lot repeated_energy_ci_v1 absent")


def charger_module():
    spec = importlib.util.spec_from_file_location("suivi16", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fr(x, nd=2):
    return f"{x:.{nd}f}".replace(".", ",")


# =====================================================================
# 1. Appariement par bloc
# =====================================================================
def test_appariement_par_bloc_et_non_par_moyenne():
    """Le partenaire d'un candidat est la reference de SON bloc.

    Deux blocs, deux references differentes (100 puis 120, derive
    thermique). Candidat bloc 1 = 90, bloc 2 = 108 : dans chaque bloc
    l'economie est EXACTEMENT -10 %. Contre la moyenne des references
    (110), on lirait -18,2 % et -1,8 % : la derive deviendrait de
    l'effet.
    """
    m = charger_module()
    r = pd.DataFrame([
        dict(parameter="p", parameter_value=1, sequence="s", block_id=1,
             is_reference=1, e=100.0),
        dict(parameter="p", parameter_value=2, sequence="s", block_id=1,
             is_reference=0, e=90.0),
        dict(parameter="p", parameter_value=1, sequence="s", block_id=2,
             is_reference=1, e=120.0),
        dict(parameter="p", parameter_value=2, sequence="s", block_id=2,
             is_reference=0, e=108.0),
    ])
    c = m.variations_par_run(r, "e")
    assert list(c.pct.round(9)) == [-10.0, -10.0], (
        "appariement incorrect : la derive thermique pollue l'effet")


# =====================================================================
# 2. La somme encodeur
# =====================================================================
def test_somme_encodeur_refuse_un_run_incomplet(tmp_path):
    """Une execution sans l'un des 7 sous-modules ferait une somme plus
    petite, donc un faux « gain ». Le chargement doit refuser.
    """
    m = charger_module()
    shutil.copy(LOT / "results.csv", tmp_path / "results.csv")
    s = pd.read_csv(LOT / "stage_energy.csv")
    # On retire UN sous-module d'UNE execution.
    victime = s[s.stage_name == "patch_generation"].run_id.iloc[0]
    s = s[~((s.run_id == victime) & (s.stage_name == "patch_generation"))]
    s.to_csv(tmp_path / "stage_energy.csv", index=False)
    with pytest.raises(ValueError, match="sous-modules"):
        m.charger(tmp_path)


def test_somme_encodeur_complete_sur_le_vrai_lot():
    m = charger_module()
    r, _ = m.charger()
    assert len(r) == 240
    assert r.enc_j.notna().all()
    assert (r.enc_j < r.rapl_package_energy_j).all(), (
        "l'encodeur ne peut pas depasser le run entier")


# =====================================================================
# 3. Holm
# =====================================================================
def test_holm_valeurs_connues():
    """p = (0,01 ; 0,04 ; 0,03) -> ajustees (0,03 ; 0,06 ; 0,06)."""
    m = charger_module()
    aj = m.holm([0.01, 0.04, 0.03])
    assert np.allclose(aj, [0.03, 0.06, 0.06])


def test_holm_ne_depasse_jamais_un_et_reste_monotone():
    m = charger_module()
    rng = np.random.default_rng(1)
    p = rng.uniform(0, 1, 30)
    aj = m.holm(p)
    assert (aj >= p - 1e-12).all() and (aj <= 1.0).all()
    ordre = np.argsort(p)
    assert (np.diff(aj[ordre]) >= -1e-12).all(), "Holm doit etre monotone"


# =====================================================================
# 4. Deux niveaux d'inference
# =====================================================================
def test_le_niveau_sequences_est_plus_large_quand_l_effet_varie():
    """Un effet different d'une sequence a l'autre : l'IC « generalisation »
    (4 moyennes, t(3)) doit etre PLUS LARGE que l'IC « bruit » (20 paires).
    """
    m = charger_module()
    lignes = []
    for seq, eff in zip("abcd", (-1.0, -3.0, -5.0, -7.0)):
        for k in range(5):
            lignes.append(dict(sequence=seq, pct=eff + 0.01 * k))
    moy, ha, hb, p, n = m.stats_effet(pd.DataFrame(lignes))
    assert n == 20
    assert moy == pytest.approx(-4.0, abs=0.05)
    assert hb > ha, "generalisation aux sequences : IC non elargi"


# =====================================================================
# 5. La qualite est deterministe
# =====================================================================
def test_la_qualite_est_deterministe():
    """Debit et PSNR identiques d'une repetition a l'autre.

    Si ce test echoue, `qualite_par_sequence` (une valeur par sequence)
    n'est plus valide : il faudrait un IC sur les repetitions.
    """
    r = pd.read_csv(LOT / "results.csv")
    g = r.groupby(["parameter", "parameter_value", "sequence"])
    for col in ("total_bpp", "psnr_p2point", "psnr_y", "bitstream_bytes"):
        assert (g[col].nunique() == 1).all(), (
            f"{col} varie entre repetitions : encodeur non deterministe ?")
    # ... alors que l'energie, elle, varie bien (c'est du bruit de mesure).
    assert (g["rapl_package_energy_j"].nunique() > 1).all()


def test_attributeqp_ne_touche_pas_la_geometrie():
    """H1 : attributeQP agit sur la couleur et PAS sur la geometrie.

    Le PSNR geometrie doit etre STRICTEMENT identique a la reference.
    """
    m = charger_module()
    r, _ = m.charger()
    q = m.qualite_par_sequence(r)
    a = q[q.parametre == "attributeQP"]
    assert (a.d_psnr_geo.abs() < 1e-12).all(), "attributeQP modifie la geometrie"
    assert (a.d_psnr_col.abs() > 1.0).all(), "attributeQP devrait agir sur la couleur"


# =====================================================================
# 6. Les chiffres : recalcul par un chemin independant
# =====================================================================
def test_effet_k8_recalcule_independamment():
    """Boucle explicite, sans pandas : l'economie de k=8 sur l'encodeur."""
    s = pd.read_csv(LOT / "stage_energy.csv")
    r = pd.read_csv(LOT / "results.csv")
    sept = ["patch_generation", "geometry_video_generation",
            "attribute_video_generation", "geometry_video_encoding_d0",
            "attribute_video_encoding_t0", "occupancy_video_encoding",
            "point_cloud_reconstruction"]
    ok = s[(s.measurement_status == "ok") & (s.stage_name.isin(sept))]
    somme = {}
    for rid, x in zip(ok.run_id, ok.stage_energy_j):
        somme[rid] = somme.get(rid, 0.0) + x
    ref = {}
    for _, x in r[r.is_reference == 1].iterrows():
        ref[(x.parameter, x.sequence, x.block_id)] = somme[x.run_id]
    pct = []
    for _, x in r[(r.parameter == "nnNormalEstimation")
                  & (r.parameter_value == 8)].iterrows():
        pct.append(100.0 * (somme[x.run_id] / ref[(x.parameter, x.sequence,
                                                   x.block_id)] - 1.0))
    attendu = sum(pct) / len(pct)
    assert len(pct) == 20
    e = pd.read_csv(EFFETS)
    lu = float(e[e.etiquette == "voisins k = 8"].variation_pct.iloc[0])
    assert lu == pytest.approx(attendu, abs=1e-9)
    assert -4.5 < lu < -3.0


@pytest.mark.skipif(not DOC.exists(), reason="document du 16/11 pas encore ecrit")
def test_le_document_contient_les_chiffres_des_fichiers():
    """Le document ne doit jamais citer un chiffre qui ne vient pas des
    fichiers de resultats : on cherche chaque valeur cle, formatee.
    """
    txt = DOC.read_text(encoding="utf-8")
    e = pd.read_csv(EFFETS).set_index("etiquette")
    d = pd.read_csv(DIVERS).set_index("cle").valeur
    attendus = {
        "k=8 energie": fr(e.loc["voisins k = 8", "variation_pct"], 2),
        "k=32 energie": fr(e.loc["voisins k = 32", "variation_pct"], 2),
        "QP geo 32": fr(e.loc["QP geometrie = 32", "variation_pct"], 2),
        "QP att 22": fr(e.loc["QP attribut = 22", "variation_pct"], 2),
        "tau": fr(d["tau_compteur_ms"], 2),
        "cout par voisin": fr(d["nn_cout_par_voisin_ms"], 0),
        "part patchgen k": fr(d["nn_part_patchgen_pct"], 0),
        "cout par iteration": fr(d["iter_cout_par_iteration_ms"], 0),
        "part encodeur": fr(d["part_encodeur_pct"], 1),
    }
    manquants = {k: v for k, v in attendus.items() if v not in txt}
    assert not manquants, f"chiffres absents du document : {manquants}"


# =====================================================================
# 7. Aucune cellule inventee
# =====================================================================
def test_les_etapes_non_mesurables_n_ont_aucune_ligne():
    """occupancy_map_gen (2,7 ms) et occupancy_video_gen (0,7 ms) restent
    VIDES : pas de ligne, pas de zero, pas d'estimation deguisee.
    """
    m = charger_module()
    r, s = m.charger()
    d = m.effets_par_etape(r, s)
    assert not d.sous_module.isin(
        ["occupancy_map_generation", "occupancy_video_generation"]).any()
    assert (d.n_paires >= 5).all()
    # patch_packing : 3 sequences sur 4 seulement (longdress sous le seuil)
    pack = d[d.sous_module == "patch_packing"]
    assert (pack.n_paires <= 15).all(), "packing compte longdress a tort"


def test_aucune_energie_nulle_ou_negative_dans_les_lignes_valides():
    s = pd.read_csv(LOT / "stage_energy.csv")
    ok = s[s.measurement_status == "ok"]
    assert (ok.stage_energy_j > 0).all()
    assert ((ok.stage_energy_j / ok.sample_interval_s) < 120).all()


# =====================================================================
# 8. La lecture est faite en temps reel
# =====================================================================
def ecart_ligne_vs_duree(chemin, etapes):
    d = pd.read_csv(chemin)
    d["t"] = pd.to_datetime(d.timestamp_utc)
    d["wall"] = pd.to_numeric(d.stage_wall_ms, errors="coerce")
    lignes = []
    for _, g in d.groupby("run_id"):
        g = g.sort_values("t")
        dt = g.t.diff().dt.total_seconds() * 1000.0
        lignes.append(pd.DataFrame({"stage": g.stage_name, "dt": dt,
                                    "wall": g.wall}))
    o = pd.concat(lignes).dropna()
    o = o[o.stage.isin(etapes)]
    return float((o.dt - o.wall).median())


COURTES = ["patch_packing", "occupancy_map_generation",
           "occupancy_video_generation"]


def test_lot_direct_lu_en_temps_reel():
    """Ecart entre deux lignes consecutives = duree de l'etape (a 2 ms pres).

    En lecture directe, les marqueurs ne s'empilent pas. C'est ce qui
    garantit que la fenetre d'energie est alignee sur l'etape.
    """
    assert abs(ecart_ligne_vs_duree(LOT / "stage_energy.csv", COURTES)) <= 2.0


@pytest.mark.skipif(not ANCIEN.exists(), reason="lot du 08/11 absent")
def test_lot_sudo_n_etait_pas_lu_en_temps_reel():
    """Le contre-exemple : en lecture sudo, chaque ligne apparait ~75 ms
    apres la precedente quelle que soit la duree de l'etape (deux
    `sudo cat` de ~37 ms). Documente POURQUOI le lot du 08/11 etait faux,
    et sert de temoin : si ce test passait au vert avec un ecart < 50 ms,
    notre test « temps reel » ne mesurerait plus rien.
    """
    assert ecart_ligne_vs_duree(ANCIEN, COURTES) > 50.0
