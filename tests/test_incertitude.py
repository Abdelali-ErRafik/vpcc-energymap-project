#!/usr/bin/env python3
"""Une incertitude ABSENTE ne doit pas se dessiner comme une incertitude NULLE.

    pytest tests/test_incertitude.py -v

LE PROBLEME
-----------
matplotlib refuse un `yerr` contenant NaN. Le reflexe est :

    yerr = serie.fillna(0)

Une barre d'erreur de longueur nulle se lit << mesure, et tres
precise >>. Avec n = 1, c'est l'inverse de la verite : l'incertitude
n'est pas nulle, elle est INCONNUE.

C'etait le cas dans trois figures (fig_rate_cost ligne 146,
figures.py lignes 83 et 134). Un lecteur y voyait des points
apparemment tres precis la ou il n'y avait qu'UNE execution.

C'est la regle n1 du contrat, transposee aux figures : une absence ne
doit jamais se deguiser en valeur.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from incertitude import barres_erreur, marquer_points_sans_ic  # noqa: E402


# =====================================================================
# barres_erreur
# =====================================================================
def test_nan_est_signale_pas_seulement_rempli():
    """Le NaN devient 0 pour matplotlib, MAIS le masque le denonce.

    C'est tout l'interet du helper : sans le masque renvoye, le 0
    serait indistinguable d'une vraie mesure de dispersion nulle.
    """
    yerr, absent, note = barres_erreur([5.0, float("nan"), 3.0])

    assert list(yerr) == [5.0, 0.0, 3.0], "matplotlib exige des nombres finis"
    assert list(absent) == [False, True, False], "le NaN n'est pas signale"
    assert note is not None and "INCONNUE" in note


def test_zero_mesure_et_zero_absent_sont_distingues():
    """Le coeur du probleme : deux 0 de sens oppose.

    Six mesures identiques donnent un IC reellement nul (cas legitime).
    Une seule mesure donne un IC inconnu. Les deux valent 0 dans
    `yerr` -- seul le masque les separe.
    """
    yerr, absent, _ = barres_erreur([0.0, float("nan")])

    assert yerr[0] == 0.0 and yerr[1] == 0.0, "les deux sont 0 cote trace"
    assert absent[0] is np.False_ or absent[0] == False  # noqa: E712
    assert absent[1], "le 0-absent doit etre distingue du 0-mesure"


def test_aucune_note_quand_tout_est_mesure():
    """Pas de bruit inutile : sans NaN, aucune note a afficher."""
    yerr, absent, note = barres_erreur([1.0, 2.0, 3.0])
    assert not absent.any()
    assert note is None


def test_chaines_vides_comptent_comme_absentes():
    """Le contrat ecrit les absences en cellules VIDES.

    Lues par pandas, elles peuvent arriver en chaine vide plutot qu'en
    NaN. Elles doivent etre traitees comme absentes, pas converties en
    0 silencieusement.
    """
    yerr, absent, note = barres_erreur(pd.Series(["", "2.5"]))
    assert absent[0], "cellule vide prise pour une mesure"
    assert yerr[1] == pytest.approx(2.5)
    assert note is not None


def test_note_compte_les_points_concernes():
    """La note doit dire COMBIEN de points sont sans IC."""
    _, _, note = barres_erreur([float("nan"), float("nan"), 1.0])
    assert "2 point(s)" in note


# =====================================================================
# marquer_points_sans_ic
# =====================================================================
def test_marquage_trace_uniquement_les_points_absents():
    """Un seul appel, portant les 2 points concernes sur 4."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    avant = len(ax.lines)
    marquer_points_sans_ic(ax, [1, 2, 3, 4], [10, 20, 30, 40],
                           [False, True, False, True], "#888888")
    assert len(ax.lines) == avant + 1, "aucun marquage ajoute"
    marque = ax.lines[-1]
    assert list(marque.get_xdata()) == [2, 4]
    assert marque.get_markerfacecolor() == "none", "le marqueur doit etre creux"
    plt.close(fig)


def test_aucun_marquage_si_rien_ne_manque():
    """Ne pas polluer une figure entierement mesuree."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    avant = len(ax.lines)
    marquer_points_sans_ic(ax, [1, 2], [10, 20], [False, False], "#888888")
    assert len(ax.lines) == avant, "marquage ajoute sans raison"
    plt.close(fig)


# =====================================================================
# Les figures utilisent bien le helper
# =====================================================================
@pytest.mark.parametrize("fichier", ["fig_rate_cost.py", "figures.py"])
def test_plus_de_fillna_muet_dans_les_figures(fichier):
    """Interdit le retour du `fillna(0)` direct sur un IC.

    Test statique : il n'exige ni donnees ni rendu, et bloque la
    regression a la relecture.
    """
    src = (RACINE / "analysis" / fichier).read_text(
        encoding="utf-8", errors="replace")
    for i, ligne in enumerate(src.splitlines(), 1):
        depouille = ligne.strip()
        if depouille.startswith("#"):
            continue                      # commentaire citant le bug
        if "fillna(0)" in ligne and ("ci95" in ligne or "err" in ligne):
            pytest.fail(
                f"{fichier}:{i} : fillna(0) direct sur un IC -> une barre "
                f"nulle se lit 'mesure precisement'.\n"
                f"    utiliser incertitude.barres_erreur()\n    {depouille}")


@pytest.mark.parametrize("fichier", ["fig_rate_cost.py", "figures.py"])
def test_les_figures_importent_le_helper(fichier):
    """Le pendant : exiger la bonne forme, pas seulement interdire la mauvaise."""
    src = (RACINE / "analysis" / fichier).read_text(
        encoding="utf-8", errors="replace")
    assert "barres_erreur" in src, f"{fichier} n'utilise pas le helper"
