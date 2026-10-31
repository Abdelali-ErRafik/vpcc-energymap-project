#!/usr/bin/env python3
"""Parité des sondes : C++ ↔ harness ↔ conversion.

    pytest tests/test_probe_parity.py -v

LE BUG QUE CES TESTS EMPÊCHENT DE REVENIR
------------------------------------------
Trois sondes (`aux_geometry_tile_placement`, `aux_geometry_video_generation`,
`aux_geometry_video_encoding`) étaient instrumentées dans `PCCEncoder.cpp`,
émises à l'exécution... et **silencieusement jetées** par le harness, parce
qu'absentes de sa liste `STAGES`. Le parseur faisait `continue` sans un mot.

Rien ne plantait. Du temps mesuré disparaissait, et personne ne pouvait
s'en apercevoir — la même famille de panne silencieuse que `energy_j = 0`.

Ces tests verrouillent la chaîne complète :

    PCCEncoder.cpp  ──►  run_energymap.py  ──►  convert_mohamed_format.py
      (mesure)            (enregistre)           (rattache aux 7 étapes)

Une sonde ajoutée en C++ sans être déclarée dans les deux autres fichiers
rend un de ces tests rouge.

NOTE SUR LA DÉPENDANCE À TMC2
-----------------------------
Le premier test lit le source C++, qui n'est pas toujours présent (il peut
être cloné à côté plutôt que dans le dépôt). Dans ce cas le test est
ignoré, pas en échec : son absence n'est pas une régression.
"""

import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

ENCODER_CPP = (RACINE / "mpeg-pcc-tmc2" / "source" / "lib" / "PccLibEncoder"
               / "source" / "PCCEncoder.cpp")
HARNESS = RACINE / "harness" / "run_energymap.py"

RE_SONDE_CPP = re.compile(r'energyMapProfileStage\(\s*"([a-z_0-9]+)"')


def sondes_cpp():
    src = ENCODER_CPP.read_text(encoding="utf-8", errors="replace")
    return set(RE_SONDE_CPP.findall(src))


def stages_harness():
    src = HARNESS.read_text(encoding="utf-8", errors="replace")
    bloc = re.search(r"^STAGES = \((.*?)^\)", src, re.S | re.M)
    assert bloc, "bloc STAGES introuvable dans run_energymap.py"
    # Ignorer les noms cités dans les commentaires explicatifs.
    sans_commentaires = re.sub(r"#[^\n]*", "", bloc.group(1))
    return set(re.findall(r'"([a-z_0-9]+)"', sans_commentaires))


@pytest.mark.skipif(not ENCODER_CPP.exists(),
                    reason="source TMC2 absent — cloné séparément")
def test_toute_sonde_cpp_est_enregistree_par_le_harness():
    """Une sonde probée en C++ mais absente de STAGES est perdue en silence.

    C'est exactement le bug trouvé le 31/10 : trois sondes `aux_geometry_*`
    mesurées puis jetées. Le harness faisait `continue` sans avertir.
    """
    manquantes = sondes_cpp() - stages_harness()
    assert not manquantes, (
        f"Sondes instrumentées en C++ mais absentes de STAGES dans "
        f"run_energymap.py : {sorted(manquantes)}. Leurs mesures seraient "
        f"ENREGISTRÉES PAR AUCUN FICHIER. Ajouter ces noms à STAGES."
    )


@pytest.mark.skipif(not ENCODER_CPP.exists(),
                    reason="source TMC2 absent — cloné séparément")
def test_le_harness_n_attend_pas_de_sonde_inexistante():
    """L'inverse : une entrée de STAGES sans sonde correspondante.

    Moins grave — on attend une colonne qui ne viendra jamais — mais ça
    signale une sonde supprimée du C++ sans mise à jour du harness.
    """
    fantomes = stages_harness() - sondes_cpp()
    assert not fantomes, (
        f"STAGES déclare des étapes qu'aucune sonde C++ n'émet : "
        f"{sorted(fantomes)}. Sonde retirée de PCCEncoder.cpp ?"
    )


def test_toute_etape_du_harness_est_rattachee_aux_7_du_contrat():
    """Troisième maillon : la conversion doit savoir où ranger chaque sonde.

    Une étape enregistrée par le harness mais absente de STAGE_MAP serait
    perdue à la conversion — le bug déplacé d'un cran, pas corrigé.
    """
    from convert_mohamed_format import STAGE_MAP

    rattachees = {p for prefixes in STAGE_MAP.values() for p in prefixes}
    # `point_cloud_reconstruction` est traitée à part : un nombre variable
    # d'appels, détectés dynamiquement par reconstruction_prefixes().
    rattachees.add("point_cloud_reconstruction")

    orphelines = stages_harness() - rattachees
    assert not orphelines, (
        f"Étapes enregistrées par le harness mais absentes de STAGE_MAP "
        f"dans convert_mohamed_format.py : {sorted(orphelines)}. Leur coût "
        f"serait mesuré puis perdu à la conversion."
    )


def test_stage_map_ne_reference_que_des_sondes_connues():
    """Et réciproquement : pas de préfixe fantôme dans STAGE_MAP."""
    from convert_mohamed_format import STAGE_MAP

    connues = stages_harness()
    inconnues = {p for prefixes in STAGE_MAP.values() for p in prefixes
                 if p not in connues}
    assert not inconnues, (
        f"STAGE_MAP référence des sondes absentes de STAGES : "
        f"{sorted(inconnues)}. Faute de frappe, ou sonde renommée ?"
    )


def test_les_trois_sondes_aux_geometry_sont_bien_prises_en_compte():
    """Test de non-régression nommé sur le bug précis du 31/10.

    Ces trois sondes restent muettes en mode avec perte — elles sont
    gardées par `rawPatchEnabledFlag && auxiliaryVideoEnabledFlag`. Mais
    les patchs bruts sont précisément le mécanisme qui code, en SANS
    PERTE, les points que la projection ne peut pas représenter : on les
    attend actives sur le lot Liu.
    """
    from convert_mohamed_format import STAGE_MAP

    attendues = {
        "aux_geometry_tile_placement",
        "aux_geometry_video_generation",
        "aux_geometry_video_encoding",
    }
    assert attendues <= stages_harness(), (
        "Les sondes aux_geometry_* ont disparu de STAGES — régression du "
        "bug du 31/10."
    )
    rattachees = {p for prefixes in STAGE_MAP.values() for p in prefixes}
    assert attendues <= rattachees, (
        "Les sondes aux_geometry_* ne sont plus rattachées dans STAGE_MAP."
    )
