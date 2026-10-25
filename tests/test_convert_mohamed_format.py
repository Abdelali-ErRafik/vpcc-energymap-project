"""Tests du convertisseur format large (Mohamed) -> format long (contrat).

Couvre : la correspondance des 7 étapes, le cas reconstruction (N appels, un
par frame), les sous-étapes absentes (ex. geometry_video_encoding_d1 vide),
et une validation de bout en bout avec analysis/validate.py sur le vrai
fichier reçu le 24/10 (voir docs/A_REGLER_AVEC_MOHAMED.md, point 3).
"""
import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "analysis"))

from convert_mohamed_format import (  # noqa: E402
    STAGE_MAP, convert, reconstruction_call_prefixes, sum_metric,
)
from schema import STAGES  # noqa: E402

REAL_FILE = ROOT / "data" / "incoming" / "energymap_runs_mohamed_20261024.csv"


def write_source(tmp_path, rows, extra_cols=()):
    """Construit un CSV source minimal au format large."""
    base_cols = ["run_id", "platform", "sequence", "config_id", "frame_count",
                 "repeat", "tmc2_commit", "cpu", "os", "elapsed_s",
                 "package_energy_j", "hostname"]
    stage_cols = []
    for stage_prefixes in STAGE_MAP.values():
        for prefix in stage_prefixes:
            stage_cols += [f"stage_{prefix}_wall_ms", f"stage_{prefix}_cpu_ms"]
    recon_cols = []
    for i in range(1, 3):
        recon_cols += [f"stage_point_cloud_reconstruction_call{i}_wall_ms",
                        f"stage_point_cloud_reconstruction_call{i}_cpu_ms"]
    cols = base_cols + stage_cols + recon_cols + list(extra_cols)

    p = tmp_path / "source.csv"
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            full = {c: "" for c in cols}
            full.update(row)
            w.writerow(full)
    return p


def test_stage_map_covers_exactly_the_contract():
    assert set(STAGE_MAP) | {"reconstruction"} == set(STAGES)


def test_reconstruction_call_prefixes_sorted_numerically():
    fieldnames = [
        "stage_point_cloud_reconstruction_call10_wall_ms",
        "stage_point_cloud_reconstruction_call2_wall_ms",
        "stage_point_cloud_reconstruction_call1_wall_ms",
        "unrelated_column",
    ]
    prefixes = reconstruction_call_prefixes(fieldnames)
    assert prefixes == [
        "point_cloud_reconstruction_call1",
        "point_cloud_reconstruction_call2",
        "point_cloud_reconstruction_call10",
    ]


def test_sum_metric_sums_present_columns():
    row = {"stage_patch_generation_wall_ms": "10.5",
           "stage_patch_packing_wall_ms": "2.5"}
    assert sum_metric(row, ["patch_generation", "patch_packing"], "wall_ms") == 13.0


def test_sum_metric_returns_none_when_all_absent():
    row = {"stage_geometry_video_encoding_d1_wall_ms": ""}
    assert sum_metric(row, ["geometry_video_encoding_d1"], "wall_ms") is None


def test_sum_metric_treats_empty_as_zero_when_some_present():
    # Cas réel : d0 présent, d1 vide (pas de deuxième couche en ctc-r3-ai).
    row = {"stage_geometry_video_encoding_d0_wall_ms": "100.0",
           "stage_geometry_video_encoding_d1_wall_ms": ""}
    assert sum_metric(row, ["geometry_video_encoding_d0",
                             "geometry_video_encoding_d1"], "wall_ms") == 100.0


def test_convert_one_run_produces_seven_stages(tmp_path):
    row = {
        "run_id": "R1", "platform": "fedora", "sequence": "longdress",
        "config_id": "ctc-r3-ai", "frame_count": "2", "repeat": "1",
        "tmc2_commit": "deadbeef", "cpu": "x86_64", "os": "Linux",
        "elapsed_s": "10.0", "package_energy_j": "100.0", "hostname": "h",
        "stage_patch_generation_wall_ms": "1000", "stage_patch_generation_cpu_ms": "990",
        "stage_patch_packing_wall_ms": "10", "stage_patch_packing_cpu_ms": "9",
        "stage_occupancy_map_generation_wall_ms": "5", "stage_occupancy_map_generation_cpu_ms": "4",
        "stage_occupancy_video_generation_wall_ms": "3", "stage_occupancy_video_generation_cpu_ms": "2",
        "stage_geometry_video_generation_wall_ms": "50", "stage_geometry_video_generation_cpu_ms": "48",
        "stage_attribute_video_generation_wall_ms": "60", "stage_attribute_video_generation_cpu_ms": "58",
        "stage_occupancy_video_encoding_wall_ms": "20", "stage_occupancy_video_encoding_cpu_ms": "19",
        "stage_geometry_video_encoding_d0_wall_ms": "200", "stage_geometry_video_encoding_d0_cpu_ms": "198",
        "stage_attribute_video_encoding_t0_wall_ms": "300", "stage_attribute_video_encoding_t0_cpu_ms": "295",
        "stage_point_cloud_reconstruction_call1_wall_ms": "7", "stage_point_cloud_reconstruction_call1_cpu_ms": "6",
        "stage_point_cloud_reconstruction_call2_wall_ms": "8", "stage_point_cloud_reconstruction_call2_cpu_ms": "7",
    }
    src = write_source(tmp_path, [row])
    dst = tmp_path / "stage_measurements_mohamed_converted.csv"
    n_runs, n_lines, meta_path = convert(src, dst)

    assert n_runs == 1
    assert n_lines == 7  # les 7 étapes du contrat, aucune absente ici

    out = list(csv.DictReader(io.open(dst, encoding="utf-8")))
    by_stage = {r["stage"]: r for r in out}
    assert set(by_stage) == set(STAGES)

    # reconstruction = somme des 2 appels (un par frame_count=2)
    assert float(by_stage["reconstruction"]["wall_ms"]) == 15.0  # 7 + 8
    # video_encoding = occupancy_encoding + geometry_d0 + attribute_t0 (d1 absent)
    assert float(by_stage["video_encoding"]["wall_ms"]) == 520.0  # 20 + 200 + 300
    # occupancy = map_generation + video_generation (pas l'encoding, compté ailleurs)
    assert float(by_stage["occupancy"]["wall_ms"]) == 8.0  # 5 + 3

    # energy_j par étape reste vide : Mohamed mesure au niveau run, pas par étape.
    assert all(r["energy_j"] == "" for r in out)

    # Le run_metadata assorti reprend l'énergie de l'exécution dans notes.
    meta = list(csv.DictReader(io.open(meta_path, encoding="utf-8")))
    assert len(meta) == 1
    assert "run_energy_j=100.0" in meta[0]["notes"]
    assert meta[0]["tmc2_commit"] == "deadbeef"


def test_convert_omits_stage_when_all_subcolumns_absent(tmp_path):
    """Si aucune colonne d'une étape n'a de valeur, la ligne est omise —
    jamais un wall_ms=0 fabriqué, conformément à la règle du contrat."""
    row = {
        "run_id": "R1", "platform": "fedora", "sequence": "loot",
        "config_id": "ctc-r3-ai", "frame_count": "1", "repeat": "1",
        "tmc2_commit": "x", "cpu": "x86_64", "os": "Linux",
        "elapsed_s": "1.0", "package_energy_j": "1.0", "hostname": "h",
        "stage_patch_generation_wall_ms": "1000", "stage_patch_generation_cpu_ms": "990",
        "stage_point_cloud_reconstruction_call1_wall_ms": "5", "stage_point_cloud_reconstruction_call1_cpu_ms": "4",
        # toutes les autres colonnes volontairement absentes/vides
    }
    src = write_source(tmp_path, [row])
    dst = tmp_path / "stage_measurements_mohamed_converted.csv"
    n_runs, n_lines, meta_path = convert(src, dst)

    out = list(csv.DictReader(io.open(dst, encoding="utf-8")))
    stages_present = {r["stage"] for r in out}
    assert "patch_generation" in stages_present
    assert "reconstruction" in stages_present
    assert "packing" not in stages_present  # aucune colonne -> omise, pas à 0


def test_real_file_converts_and_validates(tmp_path):
    """Bout en bout sur le vrai fichier reçu le 24/10, si présent."""
    if not REAL_FILE.exists():
        import pytest
        pytest.skip(f"{REAL_FILE} absent (fichier reçu hors dépôt, pas garanti)")

    dst = tmp_path / "stage_measurements_mohamed_converted.csv"
    n_runs, n_lines, meta_path = convert(REAL_FILE, dst)

    assert n_runs == 5
    # 7 étapes par run : d1 est absent sur ce lot (pas de 2e couche en
    # ctc-r3-ai), mais video_encoding regroupe d0+occupancy+attribute et
    # existe donc quand même -> les 7 étapes sont présentes pour chaque run.
    assert n_lines == 5 * 7

    import importlib
    validate = importlib.import_module("validate")
    assert validate.validate(str(dst), str(meta_path)) is True


def test_stage_energy_kept_only_when_every_substage_is_reliable(tmp_path):
    """energy_j par etape : somme des sous-etapes fiables, vide sinon (jamais 0)."""
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location(
        "conv", ROOT / "scripts" / "convert_mohamed_format.py")
    conv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conv)

    row = {
        "stage_occupancy_video_encoding_wall_ms": "3000",
        "stage_occupancy_video_encoding_package_energy_est_j": "37.5",
        "stage_occupancy_video_encoding_energy_quality": "approximate_package_interval",
        "stage_geometry_video_encoding_d0_wall_ms": "200000",
        "stage_geometry_video_encoding_d0_package_energy_est_j": "2700",
        "stage_geometry_video_encoding_d0_energy_quality": "approximate_package_interval",
        "stage_geometry_video_encoding_d1_wall_ms": "",   # absent : ignore
        "stage_patch_packing_wall_ms": "230",
        "stage_patch_packing_package_energy_est_j": "0.8",
        "stage_patch_packing_energy_quality": "short_interval_unreliable",
    }
    assert conv.sum_energy(row, ["occupancy_video_encoding",
                                 "geometry_video_encoding_d0",
                                 "geometry_video_encoding_d1"]) == 2737.5
    assert conv.sum_energy(row, ["patch_packing"]) is None      # trop court
    assert conv.sum_energy(row, ["attribute_video_generation"]) is None  # absent
