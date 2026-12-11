#!/usr/bin/env python3
"""Le motif de nom PLY doit zero-padder `soldier`, et lui seul.

    pytest tests/test_chemins_ply.py -v

LE BUG QUE CES TESTS VERROUILLENT
----------------------------------
Les quatre sequences 8i ne numerotent pas leurs frames pareil :

    loot_vox10_1200.ply          <- pas de zeros
    longdress_vox10_1300.ply     <- pas de zeros
    redandblack_vox10_1550.ply   <- pas de zeros
    soldier_vox10_0690.ply       <- QUATRE chiffres, zero-padde

J'avais code `%i` partout. Resultat, le 01/11, deux executions sur huit
ont echoue cote decodeur -- et j'ai d'abord cru a un probleme chez
Mohamed. La preuve est dans ses journaux :

    data/paper_experiments_full/logs_decoder/V007_decoder.log:132
    Error: can't open .../soldier/Ply/soldier_vox10_690.ply

Le cout d'une regression ici est eleve : le script tourne des heures
avant d'echouer sur la sequence la plus lourde. D'ou un test statique
qui n'exige ni TMC2 ni dataset.
"""

import re
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent

SCRIPTS = [
    "run_liu_protocol.py",
    "run_rate_sweep.py",
    "run_quality_validation.py",
    "run_decoder_validation.py",
]


def source(nom):
    p = RACINE / "harness" / nom
    if not p.exists():
        pytest.skip(f"{nom} absent")
    return p.read_text(encoding="utf-8", errors="replace")


@pytest.mark.parametrize("nom", SCRIPTS)
def test_soldier_est_zero_padde(nom):
    """`%04i` doit apparaitre, associe a soldier."""
    src = source(nom)
    assert "%04i" in src, (
        f"{nom} : aucun motif %04i -- soldier echouera a l'ouverture du PLY")
    i = src.index("%04i")
    voisinage = src[max(0, i - 300):i + 300]
    assert "soldier" in voisinage, (
        f"{nom} : %04i present mais non rattache a soldier")


@pytest.mark.parametrize("nom", SCRIPTS)
def test_pas_de_motif_i_nu_sur_le_chemin_d_entree(nom):
    """Interdit un `_%i.ply` fixe sur le PLY SOURCE.

    C'est la forme exacte du bug : une f-string unique qui sert aux
    quatre sequences en entree.

    Ne concerne QUE l'entree. Le PLY de SORTIE du decodeur
    (`{rid}_dec_%i.ply`) porte un nom que TMC2 ECRIT : il n'a aucun
    fichier a retrouver sur le disque, donc aucun zero a respecter.
    Le distinguer evite un faux positif qui pousserait a << corriger >>
    du code juste.
    """
    src = source(nom)
    for ligne in src.splitlines():
        depouille = ligne.strip()
        if depouille.startswith("#"):
            continue                       # commentaire citant le bug
        if not re.search(r"_%i\.ply", ligne):
            continue
        if "soldier" in ligne or "%04i" in ligne:
            continue                       # motif choisi par sequence
        if "_dec_" in ligne:
            continue                       # sortie du decodeur, pas entree
        pytest.fail(
            f"{nom} : motif %i applique a toutes les sequences en entree -> "
            f"soldier echouera.\n    {depouille}")


@pytest.mark.parametrize("nom", SCRIPTS)
def test_le_motif_d_entree_est_choisi_par_sequence(nom):
    """Le motif d'entree doit etre selectionne, pas code en dur.

    Complement du test precedent : celui-la interdit la mauvaise
    forme, celui-ci exige la bonne. Sans lui, un script qui ne
    construirait aucun chemin d'entree passerait en silence.

    Deux formes acceptees, les deux presentes dans le projet :
        fmt = "%04i" if seq == "soldier" else "%i"     (3 scripts)
        CFG_SEQUENCE = {... "soldier": (..., "%04i")}  (decodeur)
    """
    src = source(nom)
    assert 'if seq == "soldier"' in src or "CFG_SEQUENCE" in src, (
        f'{nom} : aucune selection du motif par sequence '
        f'(attendu `if seq == "soldier"` ou une table CFG_SEQUENCE)')


@pytest.mark.parametrize("nom", SCRIPTS)
def test_les_quatre_sequences_sont_couvertes(nom):
    """Garde-fou : aucun script ne doit oublier une sequence."""
    src = source(nom)
    for seq in ("longdress", "loot", "redandblack", "soldier"):
        assert seq in src, f"{nom} : sequence {seq} absente"
