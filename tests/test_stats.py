#!/usr/bin/env python3
"""Tests des statistiques — tâche B3.

    pytest tests/test_stats.py -v

POURQUOI CES TESTS SONT PLUS CRITIQUES QUE CEUX DU VALIDATEUR
-------------------------------------------------------------
Un validateur cassé affiche « valide » à tort : c'est grave, mais le
symptôme reste visible si on le cherche.

Une statistique cassée produit des nombres d'apparence parfaitement
normale. Un intervalle de confiance deux fois trop étroit ne se voit
PAS à l'œil nu — il se voit à la soutenance, quand quelqu'un refait
le calcul.

Chaque test ci-dessous construit un cas dont on connaît la bonne
réponse à l'avance, puis vérifie que le code la donne.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from stats import ci95, per_run_totals, summarise  # noqa: E402

ETAPES = (
    "patch_generation", "packing", "occupancy", "geometry_image",
    "attribute_image", "video_encoding", "reconstruction",
)


def mesures(lignes):
    """Construit un DataFrame de mesures à partir de tuples courts.

    Chaque tuple : (run_id, platform, gof_id, stage, wall_ms, energy_j)
    """
    return pd.DataFrame(
        lignes,
        columns=["run_id", "platform", "gof_id", "stage", "wall_ms", "energy_j"],
    )


# =====================================================================
# ci95 — l'intervalle de confiance lui-même
# =====================================================================
def test_ci95_valeurs_identiques_donne_zero():
    """Six mesures identiques : aucune dispersion, donc aucune incertitude.

    C'est le seul cas où un intervalle nul est la bonne réponse.
    """
    demi, methode = ci95([100.0] * 6)
    assert demi == 0.0
    assert methode == "t"


def test_ci95_une_seule_mesure_donne_nan_pas_zero():
    """Avec n=1, l'incertitude n'est PAS calculable.

    Renvoyer 0 affirmerait « précision parfaite » — c'est faux et
    dangereux. NaN dit « inconnu », ce qui est la vérité.

    Même logique que `energy_j` vide != 0 : une absence ne doit jamais
    se déguiser en valeur.
    """
    demi, methode = ci95([42.0])
    assert np.isnan(demi)
    assert methode == "n<2"


def test_ci95_liste_vide_donne_nan():
    """Aucune mesure : rien à estimer."""
    demi, methode = ci95([])
    assert np.isnan(demi)
    assert methode == "n<2"


def test_ci95_ignore_les_valeurs_manquantes():
    """Les NaN sont écartés avant le calcul, pas comptés comme des zéros.

    Si un NaN était converti en 0, la moyenne s'effondrerait et
    l'intervalle exploserait.
    """
    demi_avec_nan, _ = ci95([10.0, 12.0, 11.0, float("nan")])
    demi_sans_nan, _ = ci95([10.0, 12.0, 11.0])
    assert demi_avec_nan == pytest.approx(demi_sans_nan)


def test_ci95_plus_de_dispersion_donne_un_intervalle_plus_large():
    """À n égal, des mesures dispersées produisent un intervalle plus large.

    C'est la propriété fondamentale : l'intervalle traduit la confiance
    qu'on peut accorder à la moyenne.
    """
    serre, _ = ci95([100.0, 101.0, 99.0, 100.5, 99.5, 100.0])
    disperse, _ = ci95([100.0, 180.0, 20.0, 150.0, 50.0, 100.0])
    assert disperse > serre


def test_ci95_plus_de_mesures_donne_un_intervalle_plus_etroit():
    """À dispersion égale, plus d'exécutions = plus de précision.

    C'est l'argument qui justifie les répétitions du plan d'exécution.
    """
    base = [90.0, 110.0, 95.0, 105.0]
    peu, _ = ci95(base)
    beaucoup, _ = ci95(base * 5)   # même dispersion, n cinq fois plus grand
    assert beaucoup < peu


def test_ci95_encadre_bien_la_moyenne():
    """Vérification indépendante sur un cas calculable à la main.

    Pour [2, 4, 4, 4, 5, 5, 7, 9] : moyenne = 5 et écart-type
    D'ÉCHANTILLON (ddof=1) = 2.138 — pas 2.0, qui est l'écart-type de
    population (ddof=0). L'intervalle de confiance utilise toujours le
    premier : on estime une moyenne inconnue à partir d'un échantillon,
    on ne décrit pas une population entière.

        erreur-type  = 2.138 / sqrt(8)  = 0.756
        t(0.975, 7)  = 2.365
        demi-largeur = 0.756 x 2.365    = 1.787
    """
    valeurs = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    demi, _ = ci95(valeurs)
    assert demi == pytest.approx(1.787, abs=0.002)


# =====================================================================
# per_run_totals — LE PIÈGE STRUCTUREL DU PROJET
# =====================================================================
def test_les_gof_d_une_execution_comptent_pour_une_seule_observation():
    """Trois GOF d'une même exécution ne sont PAS trois répétitions.

    C'est le piège central de ce projet. Le pipeline TMC2 traite une
    étape sur les 32 frames d'un GOF, puis passe à la suivante. Les GOF
    d'une même exécution partagent la machine, la configuration et
    l'état thermique : ils sont corrélés.

    Les traiter comme indépendants gonflerait n (3 au lieu de 1) et
    rétrécirait faussement l'intervalle — on publierait une précision
    qu'on n'a pas.
    """
    df = mesures([
        ("R001", "fedora", 0, "packing", 1000.0, 10.0),
        ("R001", "fedora", 1, "packing", 1100.0, 11.0),
        ("R001", "fedora", 2, "packing", 1200.0, 12.0),
    ])
    totaux = per_run_totals(df, "wall_ms")

    assert len(totaux) == 1                      # UNE observation, pas trois
    assert totaux.iloc[0]["wall_ms"] == 3300.0   # les GOF sont additionnés


def test_n_runs_compte_les_executions_pas_les_gof():
    """Vérification de bout en bout du même piège, via summarise().

    Deux exécutions de 3 GOF chacune doivent donner n_runs = 2, pas 6.
    """
    lignes = []
    for run in ("R001", "R002"):
        for gof in (0, 1, 2):
            lignes.append((run, "fedora", gof, "packing", 1000.0, 10.0))
    resume = summarise(mesures(lignes), "wall_ms")

    ligne = resume[resume["stage"] == "packing"].iloc[0]
    assert ligne["n_runs"] == 2


# =====================================================================
# energy_j — LA RÈGLE N°1, jusqu'au bout de la chaîne
# =====================================================================
def test_energie_vide_ne_tire_pas_la_moyenne_vers_le_bas():
    """Une cellule vide est EXCLUE, jamais comptée comme zéro.

    C'est la règle gelée en B1, vérifiée en B2 par le validateur — et
    ici au niveau des statistiques. Si une cellule vide devenait 0, la
    moyenne serait divisée alors qu'aucune mesure ne le justifie.

    Trois exécutions mesurées à 100 J, une quatrième non mesurée :
    la moyenne doit valoir 100, pas 75.
    """
    lignes = [
        ("R001", "fedora", 0, "packing", 1000.0, 100.0),
        ("R002", "fedora", 0, "packing", 1000.0, 100.0),
        ("R003", "fedora", 0, "packing", 1000.0, 100.0),
        ("R004", "fedora", 0, "packing", 1000.0, float("nan")),
    ]
    resume = summarise(mesures(lignes), "energy_j")
    ligne = resume[resume["stage"] == "packing"].iloc[0]

    assert ligne["mean"] == pytest.approx(100.0)   # et surtout PAS 75.0
    assert ligne["n_runs"] == 3                    # la 4e n'est pas comptée


def test_execution_entierement_non_mesuree_reste_nan():
    """Une exécution sans aucune mesure d'énergie ne doit pas devenir 0.

    C'est le piège de `sum()` en pandas : par défaut, la somme d'une
    série entièrement vide vaut 0. Le code utilise `min_count=1` pour
    qu'elle reste NaN — « non mesuré » et non « zéro joule ».

    Sans cela, une exécution sans énergie mesurée apparaîtrait avec 0 J et
    écraserait toutes les moyennes d'énergie.
    """
    df = mesures([
        ("W001", "fedora2", 0, "packing", 1000.0, float("nan")),
        ("W001", "fedora2", 1, "packing", 1100.0, float("nan")),
    ])
    totaux = per_run_totals(df, "energy_j")
    assert np.isnan(totaux.iloc[0]["energy_j"])


def test_le_temps_reste_mesure_quand_l_energie_est_absente():
    """Une étape sans énergie mesurée garde quand même son temps valide.

    L'absence d'énergie ne doit pas disqualifier la ligne entière : le
    classement des goulots repose précisément sur ces temps-là.
    """
    lignes = [
        ("W001", "fedora2", 0, "packing", 8000.0, float("nan")),
        ("W002", "fedora2", 0, "packing", 8200.0, float("nan")),
    ]
    resume = summarise(mesures(lignes), "wall_ms")
    ligne = resume[resume["stage"] == "packing"].iloc[0]

    assert ligne["n_runs"] == 2
    assert ligne["mean"] == pytest.approx(8100.0)


# =====================================================================
# summarise — séparation des plateformes et parts
# =====================================================================
def test_les_plateformes_ne_sont_jamais_melangees():
    """stats.py n'a pas de liste fermée de plateformes (contrairement à
    schema.PLATFORMS) : la garantie à tester est générique, même si une
    seule plateforme (Fedora) est active depuis l'abandon de la
    comparaison 2-plateformes le 24/10. Deux machines quelconques ne
    doivent jamais être moyennées ensemble.
    """
    lignes = [
        ("R001", "fedora", 0, "packing", 1000.0, 10.0),
        ("R002", "fedora", 0, "packing", 1100.0, 11.0),
        ("W001", "fedora2", 0, "packing", 9000.0, float("nan")),
        ("W002", "fedora2", 0, "packing", 9200.0, float("nan")),
    ]
    resume = summarise(mesures(lignes), "wall_ms")

    assert set(resume["platform"]) == {"fedora", "fedora2"}
    fedora = resume[resume["platform"] == "fedora"].iloc[0]
    fedora2 = resume[resume["platform"] == "fedora2"].iloc[0]

    assert fedora["mean"] == pytest.approx(1050.0)
    assert fedora2["mean"] == pytest.approx(9100.0)
    # une moyenne commune vaudrait 5075 — un chiffre qui ne décrit rien
    assert fedora["mean"] != fedora2["mean"]


def test_les_parts_totalisent_cent_pour_cent():
    """Les sept étapes d'une exécution couvrent 100 % de son temps.

    Un écart signalerait du temps perdu entre les sondes — c'est le test
    de clôture qui détecte une sonde mal placée.
    """
    lignes = [
        ("R001", "fedora", 0, etape, 1000.0, 10.0) for etape in ETAPES
    ]
    resume = summarise(mesures(lignes), "wall_ms")
    assert resume["share_pct"].sum() == pytest.approx(100.0, abs=0.5)


def test_etape_absente_n_apparait_pas_avec_zero():
    """Une étape jamais mesurée est absente du résumé, pas présente à 0 ms.

    L'afficher à 0 affirmerait « mesurée, et instantanée » — la même
    erreur que `energy_j = 0`, transposée au temps.
    """
    lignes = [("R001", "fedora", 0, "packing", 1000.0, 10.0)]
    resume = summarise(mesures(lignes), "wall_ms")

    assert "packing" in set(resume["stage"])
    assert "video_encoding" not in set(resume["stage"])


# =====================================================================
# summarise — une condition n'est pas une repetition (ajoute le 08/11)
# =====================================================================
def metadonnees(lignes):
    """(run_id, sequence, config_id) -> DataFrame de metadonnees."""
    return pd.DataFrame(lignes, columns=["run_id", "sequence", "config_id"])


def test_conditions_differentes_ne_sont_pas_moyennees():
    """Deux sequences doivent donner deux lignes, pas une moyenne.

    `soldier` coute ~20 % de plus que `loot` a tous les debits. Les
    confondre melange un EFFET REEL avec du bruit de mesure : l'IC95
    obtenu ne mesure plus la stabilite de la machine.
    """
    lignes = [
        ("R1", "fedora", 0, "video_encoding", 100.0, None),
        ("R2", "fedora", 0, "video_encoding", 104.0, None),
        ("R3", "fedora", 0, "video_encoding", 500.0, None),
        ("R4", "fedora", 0, "video_encoding", 504.0, None),
    ]
    meta = metadonnees([
        ("R1", "loot", "r5"), ("R2", "loot", "r5"),
        ("R3", "soldier", "r5"), ("R4", "soldier", "r5"),
    ])
    resume = summarise(mesures(lignes), "wall_ms", meta=meta)
    ve = resume[resume["stage"] == "video_encoding"]

    assert len(ve) == 2, "les deux sequences ont ete fondues en une"
    assert set(ve["sequence"]) == {"loot", "soldier"}

    loot = ve[ve["sequence"] == "loot"].iloc[0]
    soldier = ve[ve["sequence"] == "soldier"].iloc[0]
    assert loot["mean"] == pytest.approx(102.0, abs=0.5)
    assert soldier["mean"] == pytest.approx(502.0, abs=0.5)

    # Le point crucial : un IC etroit, propre a chaque condition.
    # En melangeant, l'ecart-type serait d'environ 230 ms.
    assert loot["ci95_half"] < 50, "IC gonfle par l'effet de sequence"
    assert soldier["ci95_half"] < 50, "IC gonfle par l'effet de sequence"


def test_debits_differents_ne_sont_pas_moyennes():
    """Meme exigence sur `config_id` : r1 et r5 ne sont pas des repetitions."""
    lignes = [
        ("R1", "fedora", 0, "video_encoding", 200.0, None),
        ("R2", "fedora", 0, "video_encoding", 202.0, None),
        ("R3", "fedora", 0, "video_encoding", 900.0, None),
        ("R4", "fedora", 0, "video_encoding", 904.0, None),
    ]
    meta = metadonnees([
        ("R1", "loot", "r1"), ("R2", "loot", "r1"),
        ("R3", "loot", "r5"), ("R4", "loot", "r5"),
    ])
    resume = summarise(mesures(lignes), "wall_ms", meta=meta)
    ve = resume[resume["stage"] == "video_encoding"]
    assert len(ve) == 2, "les deux debits ont ete fondus en un"
    assert set(ve["config_id"]) == {"r1", "r5"}


def test_vraies_repetitions_restent_groupees():
    """Le contre-test : une MEME condition doit bien etre agregee.

    Sans ce test, un code qui separerait chaque execution passerait le
    test precedent tout en rendant tout IC95 incalculable.
    """
    lignes = [
        ("R1", "fedora", 0, "video_encoding", 300.0, None),
        ("R2", "fedora", 0, "video_encoding", 302.0, None),
        ("R3", "fedora", 0, "video_encoding", 298.0, None),
    ]
    meta = metadonnees([
        ("R1", "loot", "r5"), ("R2", "loot", "r5"), ("R3", "loot", "r5"),
    ])
    resume = summarise(mesures(lignes), "wall_ms", meta=meta)
    ve = resume[resume["stage"] == "video_encoding"]
    assert len(ve) == 1, "des repetitions reelles ont ete separees"
    assert ve.iloc[0]["n_runs"] == 3, "n doit valoir 3, pas 1"
    assert np.isfinite(ve.iloc[0]["ci95_half"]), "IC95 devenu incalculable"


def test_avertissement_sans_metadonnees(capsys):
    """Appeler sans metadonnees doit crier, pas agreger en silence.

    Le defaut historique est conserve pour compatibilite, mais il ne
    doit plus etre invisible.
    """
    lignes = [
        ("R1", "fedora", 0, "video_encoding", 100.0, None),
        ("R2", "fedora", 0, "video_encoding", 500.0, None),
    ]
    summarise(mesures(lignes), "wall_ms")
    err = capsys.readouterr().err
    assert "WARN" in err
    assert "condition" in err.lower()
