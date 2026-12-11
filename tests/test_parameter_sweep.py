#!/usr/bin/env python3
"""Tests du balayage des parametres de controle.

    pytest tests/test_parameter_sweep.py -v

CE QUE CE SCRIPT DOIT GARANTIR
-------------------------------
1. Les surcharges TMC2 arrivent EN DERNIER sur la ligne de commande :
   avant les --config, elles seraient ecrasees par les fichiers CTC et
   le balayage mesurerait 84 fois la MEME configuration — 4 h perdues
   sans aucune erreur visible.
2. Un facteur a la fois : chaque job non-reference ne porte QU'UNE
   surcharge.
3. La reference CTC est partagee entre les deux balayages, pas
   dupliquee.
4. Le plan survit a une interruption (reecrit apres chaque job).
"""

import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "harness" / "run_parameter_sweep.py"

pytestmark = pytest.mark.skipif(not SCRIPT.is_file(), reason=f"{SCRIPT.name} archivé")


def charger():
    spec = importlib.util.spec_from_file_location("sweep", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# =====================================================================
# 1. Les surcharges doivent gagner contre les fichiers CTC
# =====================================================================
def test_surcharges_en_dernier_dans_la_commande():
    """PccAppEncoder applique les options dans l'ordre : la derniere
    gagne. Une surcharge placee avant les --config serait ecrasee, et
    le lot entier mesurerait la configuration par defaut.
    """
    m = charger()
    c = m.v2.build_tmc2_command(
        "/d", "longdress", 1300, "cond.cfg", "rate.cfg",
        Path("/tmp/x.bin"), Path("/tmp/r_%i.ply"), True,
        extra_params=["--iterationCountRefineSegmentation=2"])
    i_param = c.index("--iterationCountRefineSegmentation=2")
    derniers_config = max(j for j, x in enumerate(c) if "--config" in x)
    assert i_param > derniers_config, (
        "surcharge AVANT les --config : elle serait ecrasee par la CTC")


def test_sans_surcharge_la_commande_est_inchangee():
    """extra_params=None ne doit rien changer : la reference reste la
    configuration CTC exacte du lot du 9/11, donc comparable avec lui.
    """
    m = charger()
    kw = dict(dataset_root="/d", sequence="longdress", frame=1300,
              condition_cfg="cond.cfg", rate_cfg="rate.cfg",
              bitstream_path=Path("/tmp/x.bin"),
              reconstruction_pattern=Path("/tmp/r_%i.ply"),
              compute_metrics=True)
    assert (m.v2.build_tmc2_command(**kw)
            == m.v2.build_tmc2_command(**kw, extra_params=None))


# =====================================================================
# 2. Un facteur a la fois
# =====================================================================
def test_un_seul_parametre_par_job():
    """L'interpretation repose dessus : si un job changeait DEUX
    parametres, impossible d'attribuer l'effet a l'un ou l'autre.
    """
    m = charger()
    jobs = m.construire_jobs(["longdress"], 1, 1)
    for j in jobs:
        extra = m.extra_params_de(j)
        if j["is_baseline"]:
            assert extra is None, "la reference ne doit rien surcharger"
        else:
            assert len(extra) == 1, f"plusieurs surcharges : {extra}"
            assert extra[0].startswith(f"--{j['sweep_parameter']}=")


def test_reference_partagee_pas_dupliquee():
    """La valeur CTC (10 iter / 1 thread / QP 24-32) est la MEME
    execution pour les QUATRE balayages : 1 + 3 + 4 + 2 + 2 = 12
    configs, pas 16. La dupliquer gaspillerait ~1 h de mesures.
    """
    m = charger()
    jobs = m.construire_jobs(["longdress", "soldier"], 3, 1)
    base = [j for j in jobs if j["is_baseline"]]
    assert len(base) == 2 * 3, "la reference doit etre 1 config x seq x rep"
    assert len(jobs) == 2 * 12 * 3


def test_plan_complet_et_ids_uniques():
    m = charger()
    jobs = m.construire_jobs(["longdress", "loot", "redandblack",
                              "soldier"], 3, 20261114)
    assert len(jobs) == 144
    ids = [j["run_id"] for j in jobs]
    assert len(set(ids)) == 144, "run_id dupliques"


def test_ordre_aleatoire_mais_reproductible():
    """Meme graine = meme ordre (reprise d'un lot interrompu) ;
    graine differente = ordre different (sinon le shuffle ne fait rien).
    """
    m = charger()
    a = [j["run_id"] + j["sequence"] + str(j["sweep_value"])
         for j in m.construire_jobs(["longdress", "soldier"], 2, 42)]
    b = [j["run_id"] + j["sequence"] + str(j["sweep_value"])
         for j in m.construire_jobs(["longdress", "soldier"], 2, 42)]
    c = [j["run_id"] + j["sequence"] + str(j["sweep_value"])
         for j in m.construire_jobs(["longdress", "soldier"], 2, 43)]
    assert a == b
    assert a != c


def test_niveaux_threads_adaptes_au_5600h():
    """La machine de mesure est un Ryzen 5 5600H : 6 coeurs / 12 threads.

    Le balayage DOIT contenir 6 (tous les coeurs physiques) et 12
    (SMT complet) : ce sont les deux points ou la reponse energetique
    change de regime. Un balayage {2,4,8} les manquerait tous les deux.
    """
    m = charger()
    niveaux = dict((p, v) for p, v, _ in m.BALAYAGES)["nbThread"]
    assert 6 in niveaux, "6 = coeurs physiques du 5600H, point cle absent"
    assert 12 in niveaux, "12 = SMT complet du 5600H, point cle absent"


def test_qp_isoles_couvrent_l_etendue_ctc():
    """Les QP isoles doivent couvrir l'etendue de l'echelle CTC
    (attributeQP 22..42, geometryQP 16..32) : tester +/-1 autour de la
    reference ne separerait rien du bruit.
    """
    m = charger()
    b = dict((p, (v, d)) for p, v, d in m.BALAYAGES)
    va, da = b["attributeQP"]; vg, dg = b["geometryQP"]
    assert min(va) == 22 and max(va) == 42 and da == 32
    assert min(vg) == 16 and max(vg) == 32 and dg == 24


# =====================================================================
# 3. Robustesse : les lecons des lots precedents
# =====================================================================
def test_le_plan_est_sauve_apres_chaque_job():
    """Meme garde-fou que run_rate_sweep : une interruption au job 70
    ne doit pas perdre les 69 precedents.
    """
    src = SCRIPT.read_text(encoding="utf-8", errors="replace")
    boucle = src[src.index("for i, job in enumerate(jobs"):]
    assert "ecrire_plan(" in boucle.split("def ")[0], (
        "le plan n'est ecrit qu'a la fin : une coupure perd tout")


def test_verification_instrumentation_presente():
    """Un TMC2 sans sondes = 4 h pour des colonnes vides."""
    src = SCRIPT.read_text(encoding="utf-8", errors="replace")
    assert "verifier_instrumentation(" in src


def test_metriques_qualite_conservees():
    """Minimiser l'energie sans relever le PSNR n'aurait aucun sens :
    couper des iterations degrade peut-etre la qualite, et c'est LA
    donnee qui arbitre.
    """
    src = SCRIPT.read_text(encoding="utf-8", errors="replace")
    boucle = src[src.index("for i, job in enumerate(jobs"):]
    assert "compute_metrics=True" in boucle
