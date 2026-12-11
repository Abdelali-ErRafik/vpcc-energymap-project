#!/usr/bin/env python3
"""Tests de la mesure fine : lecture directe, calibration, 32 frames.

    pytest tests/test_mesure_fine.py -v

LE PROBLEME QUE CES AJOUTS RESOLVENT
-------------------------------------
4 etapes sur 7 affichaient « Energie non mesurable » dans le suivi du
9/11. Le plancher de ~0,9 J n'etait PAS une limite de RAPL : c'etait le
cout de nos deux sous-processus `sudo cat`. Deux leviers le corrigent :

    1. lecture DIRECTE du compteur (apres `sudo chmod a+r`), et le
       seuil de fiabilite se RECALIBRE sur le plancher reellement
       mesure au lieu du 250 ms code en dur ;
    2. accumulation sur 32 frames : chaque fenetre d'etape dure x32.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
V2 = RACINE / "harness" / "run_tmc2_energy_modules_v2.py"
COURT = RACINE / "harness" / "run_short_stages.py"
BALAYAGE = RACINE / "harness" / "run_parameter_sweep.py"


def charger(script):
    """Execution fraiche : les globals modifies ne fuient pas entre tests."""
    spec = importlib.util.spec_from_file_location(script.stem, script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def faux_rapl(module, racine, energie_uj=1_000_000):
    """Compteur powercap simule, lisible (= le cas apres `chmod a+r`).

    Windows interdit `:` dans un nom de dossier, donc impossible de
    recreer litteralement `intel-rapl:0` ici. On injecte directement le
    cache de decouverte : c'est la couche QUE NOUS AVONS MODIFIEE
    (lecture + calibration) qui est testee ; la decouverte par glob,
    inchangee, ne tourne que sous Linux.
    """
    racine.mkdir(parents=True, exist_ok=True)
    e = racine / "energy_uj"
    e.write_text(str(energie_uj))
    mx = racine / "max_energy_range_uj"
    mx.write_text("262143328850")
    module._CACHE_PAQUETS = {
        "package-0": {"energy_path": e, "max_energy_path": mx}}
    return racine


pytestmark = pytest.mark.skipif(not V2.exists(), reason="harness v2 absent")


# =====================================================================
# 1. Lecture directe
# =====================================================================
def test_lecture_directe_sans_sous_processus(tmp_path):
    """Un compteur lisible doit etre lu EN DIRECT, pas via `sudo cat`.

    C'est toute la correction du plancher : le sous-processus coutait
    ~0,45 J par lecture, la lecture directe quelques microjoules.
    """
    m = charger(V2)
    r = m.read_rapl_energy(faux_rapl(m, tmp_path))
    assert "package-0" in r
    assert r["package-0"]["energy_uj"] == 1_000_000
    assert m._LECTURE_DIRECTE is True, (
        "compteur lisible mais lecture passee par sudo cat")


def test_decouverte_mise_en_cache(tmp_path):
    """La decouverte des domaines ne doit se faire qu'UNE fois.

    La refaire a chaque lecture ajoutait son propre cout a l'interieur
    de la fenetre de mesure.
    """
    m = charger(V2)
    m.read_rapl_energy(faux_rapl(m, tmp_path))
    assert m._CACHE_PAQUETS is not None
    avant = id(m._CACHE_PAQUETS)
    m.read_rapl_energy(tmp_path)
    assert id(m._CACHE_PAQUETS) == avant, "decouverte refaite a chaque lecture"


# =====================================================================
# 2. Calibration
# =====================================================================
def test_calibration_abaisse_le_seuil_en_lecture_directe(tmp_path):
    """Compteur fige entre deux lectures -> plancher quasi nul ->
    le seuil descend a sa borne basse de 20 ms.

    (20 ms, pas 0 : la granularite de mise a jour du compteur RAPL
    n'a pas pu etre verifiee, on ne la sous-estime pas.)
    """
    m = charger(V2)
    assert m.MIN_RELIABLE_STAGE_MS == 250.0, "defaut attendu avant calibration"
    res = m.calibrer_mesure(faux_rapl(m, tmp_path))
    assert res is not None
    assert res["mode"] == "directe"
    assert m.MIN_RELIABLE_STAGE_MS == 20.0, (
        f"seuil {m.MIN_RELIABLE_STAGE_MS} au lieu de 20 ms")
    assert m.PLANCHER_MESURE_J < 0.01


def test_calibration_reproduit_le_reglage_historique():
    """La regle 280 ms/J doit redonner EXACTEMENT 250 ms pour le
    plancher du lot du 9/11 (0,904 J) : la calibration ne change rien
    aux lots passes, elle ne fait que s'adapter aux machines futures.
    """
    assert min(250.0, max(20.0, 280.0 * 0.904)) == 250.0
    # Et un plancher deja moyen donne un seuil intermediaire :
    assert min(250.0, max(20.0, 280.0 * 0.30)) == pytest.approx(84.0)


def test_calibration_sans_compteur_garde_les_defauts(tmp_path):
    """Pas de RAPL (ou illisible) -> on NE TOUCHE PAS aux seuils.

    Garder 250 ms par defaut est l'option sure : un seuil abaisse a
    tort publierait des valeurs dominees par le cout de mesure.
    """
    m = charger(V2)
    res = m.calibrer_mesure(tmp_path / "vide")
    assert res is None
    assert m.MIN_RELIABLE_STAGE_MS == 250.0
    assert m.PLANCHER_MESURE_J == 0.904


def test_le_filtre_suit_la_calibration(tmp_path):
    """Apres calibration directe, une etape de 35 ms (occupancy_video_gen
    sur 32 frames) doit devenir MESURABLE. C'est le but de tout ca.
    """
    m = charger(V2)
    # Avant : rejetee.
    e, s = m.qualify_stage_energy(35.0, 0.35, "ok", sample_interval_s=0.035)
    assert e is None and s == "short_interval_unreliable"
    # Apres calibration (seuil 20 ms, plancher ~1e-4 J) : acceptee.
    m.calibrer_mesure(faux_rapl(m, tmp_path))
    e, s = m.qualify_stage_energy(35.0, 0.35, "ok", sample_interval_s=0.035)
    assert s == "ok" and e == 0.35, (
        "35 ms toujours rejetee apres calibration directe")


# =====================================================================
# 3. Accumulation 32 frames
# =====================================================================
def test_la_surcharge_framecount_gagne(tmp_path):
    """--frameCount=32 doit venir APRES le --frameCount=1 du harness :
    PccAppEncoder applique la DERNIERE valeur. Dans l'autre sens, le
    lot de 5 h encoderait une seule frame par run sans aucune erreur.
    """
    m = charger(V2)
    c = m.build_tmc2_command(
        "/d", "longdress", 1051, "cond.cfg", "rate.cfg",
        Path("/tmp/x.bin"), Path("/tmp/r_%i.ply"), False,
        extra_params=["--frameCount=32"])
    i1 = c.index("--frameCount=1")
    i32 = c.index("--frameCount=32")
    assert i32 > i1, "la surcharge serait ecrasee par le defaut"


@pytest.mark.skipif(not COURT.is_file(), reason=f"{COURT.name} archivé")
def test_plan_court_complet():
    m = charger(COURT)
    jobs = m.construire_jobs(m.SEQ_TOUTES, 3, 20261116)
    assert len(jobs) == 12
    assert len({j["run_id"] for j in jobs}) == 12
    for j in jobs:
        assert j["start_frame"] == m.FRAME_DEPART[j["sequence"]]
        assert j["frame_count"] == 32


@pytest.mark.skipif(not COURT.is_file(), reason=f"{COURT.name} archivé")
def test_plan_court_sauve_apres_chaque_job():
    src = COURT.read_text(encoding="utf-8", errors="replace")
    boucle = src[src.index("for i, job in enumerate(jobs"):]
    assert "ecrire_plan(" in boucle, "une coupure perdrait tout le lot"


@pytest.mark.parametrize("script", [COURT, BALAYAGE], ids=lambda script: script.stem)
def test_calibration_appelee_par_le_lot(script):
    """Sans calibration, le seuil resterait a 250 ms et l'accumulation
    x32 ne suffirait pas pour occupancy_map_gen (105 ms) ni
    occupancy_video_gen (35 ms)."""
    if not script.is_file():
        pytest.skip(f"{script.name} archivé")
    src = script.read_text(encoding="utf-8", errors="replace")
    assert "calibrer_mesure(" in src, f"{script.name} ne calibre pas"
