#!/usr/bin/env python3
"""Tests du filtre de fiabilité RAPL — lot énergie v2.

    pytest tests/test_stage_energy_filter.py -v

LE PROBLÈME QUE CE FILTRE CORRIGE
----------------------------------
Le lot du 08/11 attribuait une énergie à TOUTES les étapes, y compris
celles qui durent 1 ms. Résultat, des puissances impossibles :

    occupancy_video_generation   1,0 ms -> 0,98 J -> 968 W
    occupancy_map_generation     3,3 ms -> 0,95 J -> 287 W

Un CPU de portable dissipe 15-45 W. Ces valeurs ne mesurent pas
l'étape : elles mesurent la latence de lecture du compteur RAPL.

Le filtre laisse ces cellules **vides** plutôt que de publier un
chiffre faux — c'est la règle n°1 gelée en B1 : une absence ne doit
jamais se déguiser en valeur.

Ces tests verrouillent les deux sens : rejeter ce qui n'est pas
mesurable, ET garder ce qui l'est. Un filtre qui rejetterait tout
serait aussi inutile qu'un filtre qui accepte tout.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "harness" / "run_tmc2_energy_modules_v2.py"


def charger():
    """Charge le script par son chemin : il n'est pas importable."""
    spec = importlib.util.spec_from_file_location("energy_v2", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pytestmark = pytest.mark.skipif(
    not SCRIPT.exists(), reason="run_tmc2_energy_modules_v2.py absent")


# =====================================================================
# Ce que le filtre doit REJETER
# =====================================================================
@pytest.mark.parametrize("nom,ms,joules", [
    ("occupancy_video_generation", 1.02, 0.98),    # 968 W
    ("occupancy_map_generation", 3.26, 0.95),      # 287 W
    ("patch_packing", 13.95, 0.93),                # 69 W
    ("point_cloud_reconstruction", 69.86, 0.78),   # 11 W mais < 250 ms
])
def test_etape_trop_courte_est_rejetee(nom, ms, joules):
    """Sous 250 ms, RAPL ne résout pas l'intervalle.

    Valeurs réelles relevées sur le lot du 08/11.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(ms, joules, "ok")
    assert energie is None, f"{nom} : énergie conservée à tort"
    assert statut == "short_interval_unreliable"


def test_puissance_impossible_est_rejetee():
    """Garde-fou physique, même au-dessus du seuil de durée.

    1 s pour 500 J = 500 W : aucun CPU de portable ne fait ça.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(1000.0, 500.0, "ok")
    assert energie is None
    assert statut == "implausible_power"


def test_jamais_zero_en_remplacement():
    """Une mesure rejetée vaut None, JAMAIS 0.

    Un zéro affirmerait « mesuré, et l'étape n'a rien consommé » —
    ce qui est faux, et fausserait toutes les moyennes en aval.
    """
    m = charger()
    energie, _ = m.qualify_stage_energy(1.0, 0.98, "ok")
    assert energie is None
    assert energie != 0


# =====================================================================
# Ce que le filtre doit GARDER — sans quoi il ne servirait à rien
# =====================================================================
# NOTE 08/11 — deux cas RETIRES de cette liste.
#
# `occupancy_video_encoding` (1,01 J) et `geometry_video_generation`
# (1,12 J) y figuraient comme « a conserver », sur la foi de leur
# puissance apparente de 3,5 W. L'audit a montre que ce 3,5 W n'etait
# pas une mesure : ~0,9 J de ces valeurs est le cout fixe des deux
# lectures RAPL (89 % et 81 %).
#
# 3,5 W est d'ailleurs INVRAISEMBLABLE pour un CPU qui travaille —
# les quatre etapes reellement mesurees tombent entre 9 et 13 W.
# J'avais pris la signature du biais pour une mesure sobre.
#
# Ils sont desormais couverts par test_plancher_dominant_est_rejete.
@pytest.mark.parametrize("nom,ms,joules,watts", [
    ("attribute_video_generation", 1171.91, 10.05, 8.6),
    ("patch_generation", 13236.35, 129.13, 9.8),
    ("geometry_video_encoding_d0", 15181.0, 186.58, 12.3),
    ("attribute_video_encoding_t0", 19047.9, 208.36, 10.9),
])
def test_etape_longue_est_conservee(nom, ms, joules, watts):
    """Les étapes qui portent le résultat doivent passer.

    Valeurs réelles du lot du 08/11 : toutes entre 3 et 13 W,
    parfaitement plausibles pour un CPU de portable.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(ms, joules, "ok")
    assert energie == joules, f"{nom} : énergie perdue à tort"
    assert statut == "ok"


def test_le_resultat_principal_survit_au_filtre():
    """Les 3 étapes dominantes passent toutes.

    C'est le test qui compte : si le filtre les écartait, il
    détruirait le résultat du projet au lieu de le fiabiliser.
    """
    m = charger()
    dominantes = [(19047.9, 208.36), (15181.0, 186.58), (13236.35, 129.13)]
    for ms, joules in dominantes:
        energie, statut = m.qualify_stage_energy(ms, joules, "ok")
        assert statut == "ok"
        assert energie == joules


# =====================================================================
# Cas limites
# =====================================================================
def test_statut_deja_en_echec_est_laisse_tel_quel():
    """Le filtre ne doit pas masquer une erreur amont.

    Si RAPL a échoué, le statut d'origine est plus informatif que
    `short_interval_unreliable`.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(1.0, None, "rapl_read_failed")
    assert statut == "rapl_read_failed"
    assert energie is None


def test_duree_manquante_est_signalee():
    """Sans durée, impossible de juger la plausibilité."""
    m = charger()
    energie, statut = m.qualify_stage_energy(None, 5.0, "ok")
    assert energie is None
    assert statut == "missing_wall_time"


def test_seuil_exact():
    """Juste sous le seuil : rejeté. Juste au-dessus : gardé."""
    m = charger()
    seuil = m.MIN_RELIABLE_STAGE_MS

    e1, s1 = m.qualify_stage_energy(seuil - 0.1, 1.0, "ok")
    assert e1 is None and s1 == "short_interval_unreliable"

    e2, s2 = m.qualify_stage_energy(seuil + 0.1, 1.0, "ok")
    assert e2 == 1.0 and s2 == "ok"


# =====================================================================
# Les réglages du lot v2
# =====================================================================
def test_defauts_du_lot_v2():
    """3 répétitions en mode avec perte, et 120 s de cooldown.

    Le lot du 08/11 n'avait qu'UNE exécution par point de débit :
    aucun intervalle de confiance n'était calculable.
    """
    src = SCRIPT.read_text(encoding="utf-8", errors="replace")

    i = src.index('"--case3-repetitions"')
    assert "default=3" in src[i:i + 400], "répétitions case 3 != 3"

    i = src.index('"--cooldown"')
    assert "default=120" in src[i:i + 400], "cooldown != 120 s"

    # Le lot v2 ne doit pas écraser celui du 08/11.
    assert "final_energy_mapping_v2" in src


# =====================================================================
# Energie physiquement impossible (ajoute le 08/11 apres audit)
# =====================================================================
def test_energie_negative_est_rejetee():
    """Un joule negatif ne mesure rien : c'est un debordement RAPL.

    Le compteur `energy_uj` boucle a 262 144 J. Si le rattrapage de
    boucle manque, ou si deux lectures arrivent dans le desordre, le
    delta sort negatif. Le publier ferait BAISSER le total d'une
    etape -- une energie negative n'existe pas.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(5000.0, -3.0, "ok")
    assert energie is None, "energie negative conservee"
    assert statut == "negative_energy"


def test_delta_nul_est_rejete():
    """0 J sur 5 s veut dire que le compteur n'a pas bouge.

    C'est une lecture ratee, pas une etape gratuite : un CPU qui
    travaille 5 s consomme forcement. Laisser passer le zero
    violerait la regle n1 -- un zero affirme << mesure, et l'etape
    n'a rien consomme >>.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(5000.0, 0.0, "ok")
    assert energie is None, "zero conserve comme mesure"
    assert statut == "zero_delta_unreliable"


def test_tres_petite_energie_positive_passe():
    """Le pendant : 1 mJ sur une etape longue reste une mesure.

    Le filtre rejette le zero exact, pas les petites valeurs. Sans ce
    test, remplacer `== 0` par `< 0.01` passerait inapercu.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(5000.0, 0.001, "ok")
    assert energie == 0.001
    assert statut == "ok"


# =====================================================================
# La fenetre d'integration reelle (audit du 08/11, finding critique)
# =====================================================================
def test_juge_sur_la_fenetre_reelle_pas_sur_wall_ms():
    """`sample_interval_s` prime sur `wall_ms` quand il est fourni.

    wall_ms vient du chronometre C++ pose DANS function(). La fenetre
    RAPL est plus large : elle englobe les deux `sudo cat`. Juger avec
    wall_ms divise une energie integree sur la grande fenetre par la
    duree de la petite.

    Ici : wall_ms annonce 300 ms (au-dessus du seuil) mais la fenetre
    reelle n'a dure que 60 ms. C'est la fenetre reelle qui decide.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(300.0, 50.0, "ok",
                                             sample_interval_s=0.060)
    assert energie is None, "wall_ms a prime sur la fenetre reelle"
    assert statut == "short_interval_unreliable"


def test_plancher_dominant_est_rejete():
    """Une energie faite surtout de cout de mesure n'est pas une mesure.

    Cas REEL du lot du 08/11 : occupancy_video_encoding, 1,01 J sur
    ~280 ms. Le plancher de mesure vaut ~0,904 J, soit 89 % de la
    valeur. Publier 1,01 J decrirait les deux `sudo cat`, pas l'etape.

    L'ancien filtre laissait passer cette ligne avec le statut « ok ».
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(280.65, 1.01, "ok",
                                             sample_interval_s=0.350)
    assert energie is None, "ligne dominee par le cout de mesure publiee"
    assert statut == "overhead_dominated"


@pytest.mark.parametrize("nom,ms,j,interv", [
    ("attribute_video_generation", 1171.91, 10.05, 1.242),
    ("patch_generation", 13236.35, 129.13, 13.31),
    ("geometry_video_encoding_d0", 15181.0, 186.58, 15.25),
    ("attribute_video_encoding_t0", 19047.9, 208.36, 19.12),
])
def test_les_etapes_qui_portent_le_resultat_survivent(nom, ms, j, interv):
    """Contre-test indispensable.

    Le plancher ne pese que 0,4 a 9 % sur ces etapes : elles doivent
    passer. Un filtre qui les ecarterait detruirait le resultat du
    projet au lieu de le fiabiliser.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(ms, j, "ok",
                                             sample_interval_s=interv)
    assert statut == "ok", f"{nom} rejete a tort"
    assert energie == j


def test_sans_intervalle_le_comportement_reste_celui_d_avant():
    """Compatibilite : les lots anciens n'ont pas la colonne.

    Sans `sample_interval_s`, on retombe sur wall_ms. C'est moins
    juste, mais c'est tout ce dont on dispose pour un lot deja
    produit — et ca ne doit pas planter.
    """
    m = charger()
    energie, statut = m.qualify_stage_energy(13236.35, 129.13, "ok")
    assert energie == 129.13
    assert statut == "ok"


def test_la_colonne_intervalle_existe_dans_le_csv():
    """L'ecart doit etre VERIFIABLE, pas seulement corrige.

    Consigner la fenetre reelle et la part du plancher permet de
    refaire le calcul apres coup, au lieu de devoir me croire.
    """
    src = SCRIPT.read_text(encoding="utf-8", errors="replace")
    assert '"sample_interval_s"' in src, "fenetre reelle non consignee"
    assert '"overhead_share"' in src, "part du plancher non consignee"


# =====================================================================
# Le filtre est-il BRANCHE ? (audit du 08/11)
# =====================================================================
# Tous les tests ci-dessus appellent qualify_stage_energy() en direct.
# Ils verifient son ARITHMETIQUE, pas qu'elle soit appliquee aux lignes
# ecrites dans le CSV.
#
# L'audit l'a prouve : en remplacant l'appel dans make_stage_row() par
# `pass`, le filtre etait totalement debranche -- et la suite restait
# verte. Un refactor pourrait donc le supprimer sans qu'aucun test ne
# bronche, et le lot suivant republierait les 968 W.
#
# Ces tests passent par make_stage_row(), le SEUL endroit ou le filtre
# est cable sur le chemin des donnees.
def _ligne(m, wall_ms, energy_j, statut="ok", interval=None):
    return m.make_stage_row(
        job={"run_id": "R1", "case": "case1_lossless", "sequence": "loot",
             "frame": 1200, "rate_point": "ctc-r5-lossless"},
        stage_name="occupancy_video_generation",
        wall_ms=wall_ms, cpu_ms=wall_ms,
        energy_before=1000, energy_after=2000,
        energy_j=energy_j, status=statut,
        sample_interval_s=interval,
    )


def test_le_filtre_est_bien_cable_sur_le_chemin_des_donnees():
    """La ligne ECRITE doit etre filtree, pas seulement la fonction pure.

    Cas reel du 08/11 : 1,02 ms pour 0,98 J = 968 W. Si ce test passe
    alors que make_stage_row ne filtre plus, c'est qu'il ne teste rien.
    """
    m = charger()
    ligne = _ligne(m, 1.02, 0.98)
    assert ligne["stage_energy_j"] in ("", None), \
        "968 W ecrit dans le CSV : le filtre n'est pas cable"
    assert ligne["measurement_status"] == "short_interval_unreliable"


def test_la_ligne_ecrite_garde_son_temps():
    """Le filtre ne touche QUE l'energie : le temps reste valide."""
    m = charger()
    ligne = _ligne(m, 1.02, 0.98)
    assert str(ligne["stage_wall_ms"]).startswith("1.02"), \
        "le temps a ete perdu avec l'energie"


def test_la_ligne_ecrite_conserve_une_mesure_valide():
    """Contre-test : make_stage_row ne doit pas tout vider."""
    m = charger()
    ligne = _ligne(m, 13236.35, 129.13)
    assert float(ligne["stage_energy_j"]) == pytest.approx(129.13)
    assert ligne["measurement_status"] == "ok"


def test_zero_et_negatif_sont_filtres_a_l_ecriture():
    """Les deux garde-fous du 08/11, verifies sur la ligne ecrite."""
    m = charger()
    assert _ligne(m, 5000.0, 0.0)["stage_energy_j"] in ("", None)
    assert _ligne(m, 5000.0, -3.0)["stage_energy_j"] in ("", None)


def test_le_plancher_est_filtre_a_l_ecriture():
    """Cas occupancy_video_encoding : 89 % de cout de mesure."""
    m = charger()
    ligne = _ligne(m, 280.65, 1.01, interval=0.350)
    assert ligne["stage_energy_j"] in ("", None), \
        "ligne dominee par le cout de mesure ecrite comme une mesure"
    assert ligne["measurement_status"] == "overhead_dominated"
