#!/usr/bin/env python3
"""Le TOTAL ne doit pas se faire passer pour le cout du run.

    pytest tests/test_stats_detailed_denominateur.py -v

LE DEFAUT
---------
En mode energie, les sous-etapes non fiables sont ecartees -- a juste
titre. Mais leur somme etait ensuite affichee comme `TOTAL` et servait
de denominateur a toutes les parts.

Sur le lot du 24/10 : "TOTAL 4043,3 J", des parts sommant a 100 %, et
`packing`, `occupancy`, `reconstruction` ABSENTES du tableau -- sans
ligne, sans marqueur, sans note. Un lecteur ne pouvait pas distinguer
"cette etape ne coute rien" de "cette etape n'a pas pu etre mesuree".
"""

import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "analysis" / "stats_detailed.py"
SOURCE = RACINE / "data" / "incoming" / "energymap_runs_mohamed_20261024.csv"

pytestmark = pytest.mark.skipif(
    not SCRIPT.exists() or not SOURCE.exists(),
    reason="stats_detailed.py ou le lot du 24/10 absent")


def lancer(metrique):
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(SOURCE),
         "--metric", metrique],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def test_le_total_partiel_est_nomme():
    """En energie, 3 etapes sur 7 manquent : le total doit le dire."""
    sortie = lancer("energy_j")
    assert "TOTAL des etapes RETENUES" in sortie, (
        "un total partiel est presente comme le total du run")


def test_les_etapes_absentes_sont_listees():
    """Le lecteur doit savoir CE QUI manque, pas seulement qu'il manque."""
    sortie = lancer("energy_j")
    for etape in ("packing", "occupancy", "reconstruction"):
        assert etape in sortie, f"{etape} disparait sans trace"


def test_la_raison_de_l_absence_est_donnee():
    """Distinguer 'non mesurable' de 'absent de la source'."""
    sortie = lancer("energy_j")
    assert "mesure non fiable" in sortie
    assert "patch_packing" in sortie, (
        "la sous-etape ecartee n'est pas nommee")


def test_les_parts_sont_annoncees_comme_surestimees():
    """Ne pas laisser croire que les parts portent sur le run entier."""
    sortie = lancer("energy_j")
    assert "surestimees" in sortie or "PAS au cout total" in sortie


def test_mode_temps_inchange():
    """Contre-test : en wall_ms les 19 sous-etapes sont la.

    Le correctif ne doit pas ajouter d'avertissement la ou il n'y a
    rien a signaler.
    """
    sortie = lancer("wall_ms")
    assert "TOTAL des etapes RETENUES" not in sortie, (
        "avertissement affiche alors que rien ne manque")
