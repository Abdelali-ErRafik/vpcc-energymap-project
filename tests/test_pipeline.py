#!/usr/bin/env python3
"""Tests de la chaine d'analyse — tâche B5.

    pytest tests/test_pipeline.py -v

La garantie à verrouiller ici tient en une phrase :

    des données invalides ne doivent JAMAIS produire de figure.

C'est la raison d'être de `pipeline.py`. Enchaîner les étapes à la main
laisse toujours la possibilité d'oublier la validation un jour de
fatigue — et de publier des images calculées sur des données fausses.
Rien ne planterait : les images sortiraient, simplement fausses.

Ces tests lancent le vrai script dans un sous-processus, comme vous le
feriez en ligne de commande, et vérifient son code de sortie ainsi que
les fichiers réellement écrits.
"""

import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
PIPELINE = RACINE / "analysis" / "pipeline.py"

EN_TETE = "run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain"
ETAPES = ("patch_generation", "packing", "occupancy", "geometry_image",
          "attribute_image", "video_encoding", "reconstruction")

META_EN_TETE = (
    "run_id,platform,sequence,config_id,frame_count,gof_size,threads,"
    "repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes"
)


def jeu_valide(n_runs=3):
    """n exécutions complètes, mesures + métadonnées, en ordre alterné."""
    mesures, meta = [], []
    sequences = ["loot", "soldier", "redandblack"]
    for i in range(n_runs):
        run = f"R{i:03d}"
        for etape in ETAPES:
            mesures.append(f"{run},fedora,0,{etape},1000.0,1100.0,10.0,pkg")
        meta.append(
            f"{run},fedora,{sequences[i % len(sequences)]},ctc-r3-ai,16,32,4,"
            f"1,{i},20261013,d47e6ce8,gcc-14.2,i7,Fedora 44,yes,"
        )
    return mesures, meta


def ecrire(tmp_path, mesures, meta):
    f_m = tmp_path / "stage_measurements.csv"
    f_md = tmp_path / "run_metadata.csv"
    f_m.write_text("\n".join([EN_TETE] + mesures) + "\n", encoding="utf-8")
    f_md.write_text("\n".join([META_EN_TETE] + meta) + "\n", encoding="utf-8")
    return f_m, f_md


def lancer(f_mesures, f_meta):
    """Lance pipeline.py comme en ligne de commande."""
    return subprocess.run(
        [sys.executable, str(PIPELINE),
         "--stages", str(f_mesures), "--metadata", str(f_meta),
         "--metrics", "wall_ms"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


# =====================================================================
# La garantie centrale
# =====================================================================
def test_donnees_invalides_n_arrivent_jamais_aux_figures(tmp_path):
    """Un `energy_j = 0` doit arrêter la chaîne AVANT toute figure.

    C'est le test qui justifie l'existence de pipeline.py. Si cette
    garantie tombe, le script ne sert plus à rien : autant enchaîner
    les commandes à la main.
    """
    mesures, meta = jeu_valide()
    mesures[1] = "R000,fedora,0,packing,1000.0,1100.0,0,pkg"   # zéro interdit
    f_m, f_md = ecrire(tmp_path, mesures, meta)

    r = lancer(f_m, f_md)

    assert r.returncode == 1
    assert "CHAINE INTERROMPUE" in r.stdout
    assert "aucune figure" in r.stdout.lower()


def test_mesure_sans_metadonnees_arrete_la_chaine(tmp_path):
    """Une exécution mesurée mais non décrite est inexploitable.

    Sans métadonnées on ignore la séquence, la machine, les threads :
    la mesure ne peut être ni comparée ni reproduite.
    """
    mesures, meta = jeu_valide()
    mesures.append("ZZZ999,fedora,0,packing,1000.0,1100.0,10.0,pkg")
    f_m, f_md = ecrire(tmp_path, mesures, meta)

    r = lancer(f_m, f_md)

    assert r.returncode == 1
    assert "ZZZ999" in r.stdout


def test_fichier_absent_arrete_la_chaine(tmp_path):
    """Pas de plantage brut : un message clair et un code de sortie 1."""
    _, meta = jeu_valide()
    f_md = tmp_path / "run_metadata.csv"
    f_md.write_text("\n".join([META_EN_TETE] + meta) + "\n", encoding="utf-8")

    r = lancer(tmp_path / "nexistepas.csv", f_md)

    assert r.returncode == 1
    assert "introuvable" in r.stdout


# =====================================================================
# Le chemin nominal
# =====================================================================
def test_donnees_valides_produisent_tout(tmp_path):
    """Des données propres vont jusqu'au bout et écrivent le rapport.

    Le pendant indispensable des tests ci-dessus : une chaîne qui
    refuserait tout passerait les trois premiers sans rien garantir.
    """
    mesures, meta = jeu_valide()
    f_m, f_md = ecrire(tmp_path, mesures, meta)

    r = lancer(f_m, f_md)

    assert r.returncode == 0
    assert "TERMINE" in r.stdout
    assert (RACINE / "results" / "run_report.md").exists()


def test_le_rapport_signale_une_execution_sans_mesure(tmp_path):
    """Une exécution décrite mais jamais mesurée = probable échec d'encodage.

    Ce n'est PAS bloquant — les autres mesures restent exploitables —
    mais ça doit apparaître dans le rapport. L'annexe C du sujet exige
    que les échecs soient consignés, jamais supprimés silencieusement.
    """
    mesures, meta = jeu_valide()
    meta.append(
        "R999,fedora,loot,ctc-r3-ai,16,32,4,1,99,20261013,d47e6ce8,"
        "gcc-14.2,i7,Fedora 44,yes,encodage interrompu"
    )
    f_m, f_md = ecrire(tmp_path, mesures, meta)

    r = lancer(f_m, f_md)

    assert r.returncode == 0          # avertissement, pas erreur
    assert "R999" in r.stdout
    rapport = (RACINE / "results" / "run_report.md").read_text(encoding="utf-8")
    assert "R999" in rapport


def test_etape_manquante_est_signalee_sans_bloquer(tmp_path):
    """6 étapes sur 7 : exploitable, mais la limite doit être écrite.

    Une étape absente n'a pas duré 0 ms — elle n'a pas été mesurée.
    Le total de cette exécution ne doit donc pas être comparé à celui
    d'une exécution complète.
    """
    mesures, meta = jeu_valide()
    mesures = [m for m in mesures if not m.startswith("R000,fedora,0,occupancy")]
    f_m, f_md = ecrire(tmp_path, mesures, meta)

    r = lancer(f_m, f_md)

    assert r.returncode == 0
    assert "incomplete" in r.stdout.lower()
    rapport = (RACINE / "results" / "run_report.md").read_text(encoding="utf-8")
    assert "occupancy" in rapport


# ---------------------------------------------------------------------
# Plan d'executions : rapprochement par cle et cas "une seule configuration"
# ---------------------------------------------------------------------

def _charger_pipeline():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pipeline_mod", PIPELINE)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(RACINE / "analysis"))
    spec.loader.exec_module(mod)
    return mod


def test_plan_rapproche_par_cle_quand_les_run_id_different():
    """Le harness ecrit des UUID, le plan des R001 : on rapproche par
    (sequence, config_id, repeat), et on detecte les executions manquantes."""
    import pandas as pd
    pl = _charger_pipeline()
    plan = pd.DataFrame({"run_id": ["R001", "R002", "R003"],
                         "sequence": ["longdress"] * 3,
                         "config_id": ["ctc-r3-ai"] * 3,
                         "repeat": ["1", "2", "3"]})
    meta = pd.DataFrame({"run_id": ["uuid-a", "uuid-b"],
                         "sequence": ["longdress"] * 2,
                         "config_id": ["ctc-r3-ai"] * 2,
                         "repeat": ["1", "2"]})
    stages = pd.DataFrame({"run_id": ["uuid-a", "uuid-b"]})
    assert pl.prevues_non_mesurees(plan, stages, meta) == ["longdress|ctc-r3-ai|3"]


def test_une_seule_configuration(tmp_path):
    pl = _charger_pipeline()
    f = tmp_path / "meta.csv"
    f.write_text(META_EN_TETE + "\n"
                 "a,fedora,longdress,ctc-r3-ai,20,,,1,,,x,,,,,\n"
                 "b,fedora,longdress,ctc-r3-ai,20,,,2,,,x,,,,,\n", encoding="utf-8")
    assert pl.une_seule_configuration(f) is True
    f.write_text(META_EN_TETE + "\n"
                 "a,fedora,longdress,ctc-r3-ai,20,,,1,,,x,,,,,\n"
                 "b,fedora,loot,ctc-r3-ai,20,,,1,,,x,,,,,\n", encoding="utf-8")
    assert pl.une_seule_configuration(f) is False
