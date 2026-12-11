#!/usr/bin/env python3
"""Garde-fous qui evitent de perdre des heures de calcul.

    pytest tests/test_robustesse_runners.py -v

Ces lots tournent 4 a 7 h sans surveillance. Les defauts verrouilles
ici ne produisent pas de faux resultats : ils detruisent le travail.

    1. TMC2 non instrumente  -> 4 h pour un fichier vide
    2. plan sauve a la fin   -> une interruption jette 51 mesures
    3. `if taille`           -> un .bin de 0 octet devient "non mesure"
"""

import importlib.util
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
BALAYAGE_DEBIT = RACINE / "harness" / "run_rate_sweep.py"


def charger(nom):
    chemin = RACINE / "harness" / nom
    if not chemin.exists():
        pytest.skip(f"{nom} absent")
    spec = importlib.util.spec_from_file_location(nom[:-3], chemin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def faux_tmc2(racine, n_sondes):
    """Cree une arborescence TMC2 minimale avec N sondes."""
    src = racine / "source" / "lib" / "PccLibEncoder" / "source"
    src.mkdir(parents=True, exist_ok=True)
    (src / "PCCEncoder.cpp").write_text(
        "energyMapProfileStage " * n_sondes, encoding="utf-8")
    return racine


# =====================================================================
# 1. Le TMC2 non instrumente doit ARRETER le lot
# =====================================================================
def test_tmc2_sans_sonde_arrete_le_lot(tmp_path):
    """Mohamed a deux copies ; viser la mauvaise coutait 4 h.

    Le guide demandait un `grep` a la main. Un garde-fou qui depend
    de l'operateur n'en est pas un : sur un lot lance le soir,
    l'avertissement defile et personne ne le voit.
    """
    m = charger("run_tmc2_energy_modules_v2.py")
    with pytest.raises(SystemExit):
        m.verifier_instrumentation(faux_tmc2(tmp_path, 0))


def test_tmc2_instrumente_laisse_passer(tmp_path):
    """Contre-test : un garde-fou qui bloque tout serait inutile."""
    m = charger("run_tmc2_energy_modules_v2.py")
    assert m.verifier_instrumentation(faux_tmc2(tmp_path, 15)) == 15


def test_pccencoder_absent_arrete_le_lot(tmp_path):
    """Sous-module non initialise : echouer tot, pas apres 4 h."""
    m = charger("run_tmc2_energy_modules_v2.py")
    with pytest.raises(SystemExit):
        m.verifier_instrumentation(tmp_path)


def test_le_controle_est_bien_appele_dans_main():
    """Le verrou doit etre SUR LE CHEMIN, pas juste defini.

    Meme lecon que pour le filtre d'energie : une fonction correcte
    mais jamais appelee ne protege rien.
    """
    src = (RACINE / "harness" / "run_tmc2_energy_modules_v2.py").read_text(
        encoding="utf-8", errors="replace")
    appels = src.count("verifier_instrumentation(")
    assert appels >= 2, (
        "verifier_instrumentation est definie mais jamais appelee "
        "depuis main()")


# =====================================================================
# 2. Le plan doit survivre a une interruption
# =====================================================================
@pytest.mark.skipif(not BALAYAGE_DEBIT.is_file(), reason=f"{BALAYAGE_DEBIT.name} archivé")
def test_le_plan_est_sauve_apres_chaque_job():
    """~4 h de lot : une interruption au job 52 jetait 51 bitrates.

    Test statique : lancer() doit ecrire le plan DANS sa boucle, pas
    seulement a son retour.
    """
    src = BALAYAGE_DEBIT.read_text(encoding="utf-8", errors="replace")
    debut = src.index("def lancer(")
    fin = src.index("def ecrire_plan(")
    corps = src[debut:fin]
    assert "ecrire_plan(" in corps, (
        "lancer() n'ecrit le plan qu'a la fin : une interruption "
        "perd toutes les mesures accumulees")


@pytest.mark.skipif(not BALAYAGE_DEBIT.is_file(), reason=f"{BALAYAGE_DEBIT.name} archivé")
def test_la_sauvegarde_ne_fait_pas_tomber_le_lot():
    """Une ecriture ratee ne doit pas tuer 4 h de calcul."""
    src = BALAYAGE_DEBIT.read_text(encoding="utf-8", errors="replace")
    debut = src.index("def lancer(")
    fin = src.index("def ecrire_plan(")
    corps = src[debut:fin]
    i = corps.index("ecrire_plan(")
    assert "try:" in corps[max(0, i - 200):i], (
        "la sauvegarde incrementale n'est pas protegee : une erreur "
        "d'ecriture ferait tomber tout le lot")


# =====================================================================
# 3. Un zero MESURE n'est pas une absence
# =====================================================================
@pytest.mark.parametrize("fichier", [
    "run_rate_sweep.py", "run_quality_validation.py",
])
def test_pas_de_test_de_verite_sur_une_taille(fichier):
    """`taille if taille else ""` confond 0 octet et non mesure.

    Un .bin de 0 octet est ce que laisse un encodeur qui a plante
    tout en sortant 0. C'est le signal le PLUS diagnostique du lot :
    l'ecrire comme une cellule vide l'efface, et inverse la regle n1
    (la cellule vide se met a cacher un fait mesure).
    """
    chemin = RACINE / "harness" / fichier
    if not chemin.is_file():
        pytest.skip(f"{fichier} archivé")
    src = chemin.read_text(encoding="utf-8", errors="replace")
    for i, ligne in enumerate(src.splitlines(), 1):
        depouille = ligne.strip()
        if depouille.startswith("#"):
            continue
        if "taille if taille else" in ligne or "points if points else" in ligne:
            pytest.fail(
                f"{fichier}:{i} : test de verite sur une mesure -> "
                f"0 devient vide.\n    {depouille}")
