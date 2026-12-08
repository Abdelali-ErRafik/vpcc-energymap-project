#!/usr/bin/env python3
"""Tests du validateur — tâche B2.

    pytest tests/ -v

Un validateur est un détecteur d'erreurs. Un détecteur cassé ne crie pas :
il reste silencieux et affiche « valide » sur des données fausses. On ne
peut donc pas lui faire confiance tant que personne n'a vérifié qu'il sait
dire NON.

Chaque test fabrique un CSV minuscule portant UNE seule violation, puis
vérifie que `validate()` la rejette. Une violation à la fois : si un CSV
en contenait six et que le validateur répond « invalide », on ne saurait
pas laquelle il a vue — ni s'il en rate cinq.

Les CSV sont écrits dans un dossier temporaire fourni par pytest
(`tmp_path`), détruit après chaque test. Les fichiers de `data/raw/` ne
sont jamais lus ni modifiés.
"""

import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from validate import validate  # noqa: E402

# ---------------------------------------------------------------------
# Le jeu de données de référence : VALIDE.
#
# Chaque test part de cette base et n'y introduit qu'un seul défaut. Les
# sept étapes sont présentes pour le run R001 (sinon check_completeness
# émettrait un avertissement parasite).
# ---------------------------------------------------------------------
EN_TETE = "run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain"

LIGNES_OK = [
    "R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg",
    "R001,fedora,0,packing,1876.2,1901.4,24.1,pkg",
    "R001,fedora,0,occupancy,742.9,760.2,9.6,pkg",
    "R001,fedora,0,geometry_image,4120.7,15330.8,54.2,pkg",
    "R001,fedora,0,attribute_image,4890.3,18112.6,64.7,pkg",
    "R001,fedora,0,video_encoding,52310.8,201447.2,701.3,pkg",
    "R001,fedora,0,reconstruction,2210.4,2302.1,28.9,pkg",
]

META_EN_TETE = (
    "run_id,platform,sequence,config_id,frame_count,gof_size,threads,"
    "repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes"
)
META_LIGNES = [
    "R001,fedora,loot,ctc-r3-ai,16,32,4,1,0,20261013,d47e6ce8,gcc-14.2,i7,Fedora 44,yes,",
]

ETAPES = (
    "patch_generation", "packing", "occupancy", "geometry_image",
    "attribute_image", "video_encoding", "reconstruction",
)


def ecrire(tmp_path, mesures, metadonnees=None):
    """Écrit une paire de CSV dans le dossier temporaire et renvoie les chemins.

    `mesures` est la liste des lignes de données (sans l'en-tête).
    """
    f_mesures = tmp_path / "stage_measurements.csv"
    f_meta = tmp_path / "run_metadata.csv"

    f_mesures.write_text(
        "\n".join([EN_TETE] + mesures) + "\n", encoding="utf-8"
    )
    f_meta.write_text(
        "\n".join([META_EN_TETE] + (metadonnees or META_LIGNES)) + "\n",
        encoding="utf-8",
    )
    return str(f_mesures), str(f_meta)


# =====================================================================
# Test 0 — le plus important : des données PROPRES doivent PASSER.
#
# Un validateur qui refuse tout est aussi inutile qu'un qui accepte tout.
# Sans ce test, les neuf suivants pourraient tous réussir avec un
# `return False` écrit en dur.
# =====================================================================
def test_donnees_propres_sont_acceptees(tmp_path):
    mesures, meta = ecrire(tmp_path, LIGNES_OK)
    assert validate(mesures, meta) is True


# =====================================================================
# Sous-tâche 1 — colonnes obligatoires
# =====================================================================
def test_colonne_manquante_est_rejetee(tmp_path):
    """Un fichier sans la colonne `stage` n'est pas exploitable du tout."""
    f_mesures = tmp_path / "stage_measurements.csv"
    f_meta = tmp_path / "run_metadata.csv"
    # en-tête amputé de `stage`
    f_mesures.write_text(
        "run_id,platform,gof_id,wall_ms,user_ms,energy_j,energy_domain\n"
        "R001,fedora,0,31042.5,118330.1,412.8,pkg\n",
        encoding="utf-8",
    )
    f_meta.write_text(
        "\n".join([META_EN_TETE] + META_LIGNES) + "\n", encoding="utf-8"
    )
    assert validate(str(f_mesures), str(f_meta)) is False


# =====================================================================
# Sous-tâche 2 — noms d'étape hors liste fermée
# =====================================================================
def test_nom_etape_inconnu_est_rejete(tmp_path):
    """`voxelisation` vient du plan initial à 4 étapes : il n'existe plus.

    Si le validateur l'acceptait, cette étape disparaîtrait silencieusement
    des statistiques groupées par nom.
    """
    lignes = LIGNES_OK + [
        "R001,fedora,0,voxelisation,100.0,100.0,1.0,pkg",
    ]
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 3 — durées nulles ou négatives
# =====================================================================
@pytest.mark.parametrize("duree", ["0", "-5.0", "abc"])
def test_duree_invalide_est_rejetee(tmp_path, duree):
    """Zéro, négatif ou non numérique : une étape dure forcément un temps > 0.

    `parametrize` relance le même test trois fois, une par valeur. Chacune
    apparaît séparément dans le rapport pytest.
    """
    lignes = list(LIGNES_OK)
    lignes[0] = f"R001,fedora,0,patch_generation,{duree},118330.1,412.8,pkg"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 4 — doublons (run, gof, étape)
# =====================================================================
def test_doublon_est_rejete(tmp_path):
    """Deux mesures pour le même (run, gof, étape) : laquelle est la bonne ?

    Non détecté, le doublon fausse toutes les moyennes en comptant une
    étape deux fois.
    """
    lignes = LIGNES_OK + [LIGNES_OK[1]]  # `packing` en double
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 5 — LE CONTRÔLE CENTRAL : energy_j = 0
# =====================================================================
def test_energie_zero_est_rejetee(tmp_path):
    """Un zéro affirme « mesuré, et l'étape n'a rien consommé » — c'est faux.

    C'est la raison d'être du validateur. Les lignes Windows ont `energy_j`
    vide car RAPL est inaccessible sans droits admin. Si un `fillna(0)` les
    transforme en zéros, pandas les compte dans les moyennes au lieu de les
    ignorer : le résultat est faux, et RIEN ne plante.
    """
    lignes = list(LIGNES_OK)
    lignes[1] = "R001,fedora,0,packing,1876.2,1901.4,0,pkg"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


def test_energie_vide_est_acceptee(tmp_path):
    """Le pendant indispensable du test précédent.

    Vide signifie « non mesuré » : c'est une information légitime, pas un
    trou à combler. Le cas d'origine (mesures Windows sans RAPL) n'existe
    plus depuis l'abandon de la comparaison 2-plateformes le 24/10 — mais
    la règle reste vraie pour toute étape trop courte pour être mesurée
    sur Fedora (compteur RAPL trop lent), donc le test reste nécessaire.
    """
    lignes = [
        "R099,fedora,0,patch_generation,98221.7,372118.3,,",
        "R099,fedora,0,packing,5912.0,6033.8,,",
        "R099,fedora,0,occupancy,2100.4,2200.1,,",
        "R099,fedora,0,geometry_image,8300.2,25100.5,,",
        "R099,fedora,0,attribute_image,9100.8,27300.2,,",
        "R099,fedora,0,video_encoding,88400.1,290200.7,,",
        "R099,fedora,0,reconstruction,4200.6,4400.3,,",
    ]
    meta_r = [
        "R099,fedora,loot,ctc-r3-ai,8,32,4,1,0,20261013,d47e6ce8,"
        "gcc-14.2,i7-placeholder,Fedora 44,yes,RAPL trop lent pour cette etape",
    ]
    mesures, meta = ecrire(tmp_path, lignes, meta_r)
    assert validate(mesures, meta) is True


def test_energie_negative_est_rejetee(tmp_path):
    """Une énergie négative = débordement du compteur RAPL non corrigé.

    Le compteur est un entier qui revient à zéro ; la différence devient
    négative. C'est un bug de sonde, pas une mesure.
    """
    lignes = list(LIGNES_OK)
    lignes[2] = "R001,fedora,0,occupancy,742.9,760.2,-9.6,pkg"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 6 — energy_domain obligatoire dès qu'une énergie existe
# =====================================================================
def test_energie_sans_domaine_est_rejetee(tmp_path):
    """412.8 joules mesurés sur quoi ? Le paquet CPU seul ? La DRAM aussi ?

    Sans le périmètre, le chiffre n'est pas comparable d'une plateforme à
    l'autre — l'annexe C du sujet l'exige explicitement.
    """
    lignes = list(LIGNES_OK)
    lignes[0] = "R001,fedora,0,patch_generation,31042.5,118330.1,412.8,"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


def test_domaine_energie_inconnu_est_rejete(tmp_path):
    """Les domaines RAPL valides sont pkg, pp0, pp1, dram — pas « cpu »."""
    lignes = list(LIGNES_OK)
    lignes[0] = "R001,fedora,0,patch_generation,31042.5,118330.1,412.8,cpu"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 7 — exécutions incomplètes
# =====================================================================
def test_execution_incomplete_est_signalee(tmp_path, capsys):
    """Une étape manquante est signalée, jamais traitée comme ayant duré 0 ms.

    C'est un AVERTISSEMENT, pas une erreur : les données restent
    exploitables, mais le total par exécution ne doit pas être comparé à
    celui d'une exécution complète. On vérifie donc le MESSAGE, et que
    `validate` renvoie bien True.
    """
    lignes = LIGNES_OK[:4]  # 4 étapes sur 7
    mesures, meta = ecrire(tmp_path, lignes)
    resultat = validate(mesures, meta)
    sortie = capsys.readouterr().out

    assert resultat is True
    assert "incompl" in sortie.lower()


# =====================================================================
# Sous-tâche 8 — lien avec run_metadata
# =====================================================================
def test_run_id_orphelin_est_rejete(tmp_path):
    """Une mesure sans métadonnées est inexploitable.

    Sans la ligne correspondante, on ignore la séquence, le nombre de
    threads, la machine — donc on ne peut ni la comparer ni la reproduire.
    """
    lignes = LIGNES_OK + [
        "R999,fedora,0,patch_generation,1000.0,1000.0,10.0,pkg",
    ]
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


def test_plateforme_incoherente_est_rejetee(tmp_path):
    """R001 est `fedora` dans les métadonnées : il ne peut pas être `ubuntu` ici.

    Une incohérence signale un mélange de fichiers.
    """
    lignes = list(LIGNES_OK)
    lignes[0] = "R001,ubuntu,0,patch_generation,31042.5,118330.1,412.8,pkg"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


def test_plateforme_inconnue_est_rejetee(tmp_path):
    """Seule `fedora` existe dans ce projet.

    `windows` était valide avant le 24/10 ; depuis l'abandon de la
    comparaison 2-plateformes (RAPL bloqué sans droits admin), c'est
    désormais une plateforme inconnue comme une autre — ce test vérifie
    que le validateur la rejette bien, pour ne pas laisser passer une
    mesure Windows réintroduite par erreur.
    """
    lignes = list(LIGNES_OK)
    lignes[0] = "R001,windows,0,patch_generation,31042.5,118330.1,412.8,pkg"
    mesures, meta = ecrire(tmp_path, lignes)
    assert validate(mesures, meta) is False


# =====================================================================
# Sous-tâche 9 — ordre d'exécution non randomisé
# =====================================================================
def _six_executions(sequences):
    """Fabrique 6 exécutions complètes dans l'ordre de `sequences`.

    `run_index` suit la position dans la liste : c'est l'ordre RÉEL
    d'exécution, celui qu'analyse le validateur.
    """
    mesures_lignes, meta_lignes = [], []
    for i, seq in enumerate(sequences):
        run = f"R{i:03d}"
        for etape in ETAPES:
            mesures_lignes.append(f"{run},fedora,0,{etape},1000.0,1000.0,10.0,pkg")
        meta_lignes.append(
            f"{run},fedora,{seq},ctc-r3-ai,16,32,4,1,{i},20261013,"
            f"d47e6ce8,gcc-14.2,i7,Fedora 44,yes,"
        )
    return mesures_lignes, meta_lignes


def test_ordre_groupe_est_signale(tmp_path, capsys):
    """Six exécutions groupées : loot, loot, loot, puis soldier x3.

    Sur un CPU qui chauffe, un ordre groupé confond la dérive thermique
    avec un effet de configuration — jusqu'à 84 % de faux positifs à n=10.

    C'est un AVERTISSEMENT : les données restent valides. On vérifie donc
    le MESSAGE affiché, pas le code de retour. `capsys` est l'outil pytest
    qui capture la sortie écran.
    """
    m, md = _six_executions(["loot", "loot", "loot",
                             "soldier", "soldier", "soldier"])
    mesures, meta = ecrire(tmp_path, m, md)
    resultat = validate(mesures, meta)
    sortie = capsys.readouterr().out

    assert resultat is True          # avertissement, pas erreur
    assert "GROUPEES" in sortie


def test_ordre_alterne_ne_declenche_pas_l_alerte(tmp_path, capsys):
    """Les mêmes six exécutions, mais en ordre alterné : aucune alerte.

    Sans ce test, l'alerte précédente pourrait se déclencher sur TOUTES les
    données — y compris correctement randomisées — et deviendrait un bruit
    que l'on apprend à ignorer.
    """
    m, md = _six_executions(["loot", "soldier", "loot",
                             "soldier", "loot", "soldier"])
    mesures, meta = ecrire(tmp_path, m, md)
    resultat = validate(mesures, meta)
    sortie = capsys.readouterr().out

    assert resultat is True
    assert "GROUPEES" not in sortie


# =====================================================================
# Robustesse — fichier absent
# =====================================================================
def test_fichier_absent_est_rejete(tmp_path):
    """Pas de plantage : un message clair et un code de sortie 1."""
    absent = str(tmp_path / "nexistepas.csv")
    meta = tmp_path / "run_metadata.csv"
    meta.write_text(
        "\n".join([META_EN_TETE] + META_LIGNES) + "\n", encoding="utf-8"
    )
    assert validate(absent, str(meta)) is False
