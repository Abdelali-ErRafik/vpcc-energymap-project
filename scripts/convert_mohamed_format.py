"""Convertit le format large de Mohamed vers le contrat (format long).

Son harness produit UNE LIGNE PAR EXÉCUTION avec une colonne
`stage_<nom>_wall_ms` / `_cpu_ms` par sous-étape (19 noms, dont 10 appels de
reconstruction — un par frame). Le contrat (docs/DATA_SCHEMA.md) attend UNE
LIGNE PAR (run, gof, étape) parmi les 7 noms fermés de analysis/schema.py.

Ce script applique la table de correspondance proposée dans
docs/A_REGLER_AVEC_MOHAMED.md (point 3). TANT QUE MOHAMED N'A PAS CONFIRMÉ
CETTE TABLE, sa sortie est un essai de lecture, pas un remplacement des
fichiers officiels de data/raw/ — ne jamais l'y copier directement.

Usage :
    python scripts/convert_mohamed_format.py data/incoming/energymap_runs_mohamed_20261024.csv
"""

import argparse
import csv
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
from schema import STAGES  # noqa: E402

# ---------------------------------------------------------------------
# Table de correspondance — À VALIDER PAR MOHAMED avant tout usage réel.
# Chaque entrée : notre étape -> liste de préfixes de colonnes `stage_<x>`
# à sommer (wall_ms et cpu_ms séparément). "reconstruction" est spéciale :
# un nombre variable d'appels (un par frame) détectés dynamiquement.
# ---------------------------------------------------------------------
STAGE_MAP = {
    "patch_generation": ["patch_generation"],
    # `aux_geometry_tile_placement` place les tuiles des points bruts,
    # c'est du placement — même nature que le packing des patchs.
    "packing": ["patch_packing", "aux_geometry_tile_placement"],
    "occupancy": ["occupancy_map_generation", "occupancy_video_generation"],
    # `aux_geometry_video_generation` produit l'image des points bruts :
    # même rôle que la génération d'image de géométrie.
    "geometry_image": ["geometry_video_generation",
                       "aux_geometry_video_generation"],
    "attribute_image": ["attribute_video_generation"],
    "video_encoding": [
        "occupancy_video_encoding",
        "geometry_video_encoding_d0",
        "geometry_video_encoding_d1",
        "attribute_video_encoding_t0",
        # Encodage HEVC de la vidéo auxiliaire : c'est bien de
        # l'encodage vidéo, il appartient donc à cette étape.
        "aux_geometry_video_encoding",
    ],
    # reconstruction : géré à part, voir reconstruction_prefixes()
}

# ---------------------------------------------------------------------
# Les trois `aux_geometry_*` ci-dessus couvrent le chemin des points
# BRUTS (raw/missed points) : ceux que la projection ne peut pas
# représenter. Dans PCCEncoder.cpp ils sont gardés par
#     asps.getRawPatchEnabledFlag() && asps.getAuxiliaryVideoEnabledFlag()
# donc ils restent muets sur les exécutions CTC avec perte — aucune
# colonne n'apparaît, et la somme vaut alors zéro contribution.
#
# En SANS PERTE en revanche, les patchs bruts sont précisément le moyen
# de coder les points que la projection perd : il faut s'attendre à ce
# qu'ils se déclenchent sur le lot Liu. Sans ce rattachement, leur coût
# serait mesuré par les sondes C++ puis perdu à la conversion.
#
# ⚠️ Ce rattachement est une PROPOSITION, au même titre que le reste de
# STAGE_MAP : à faire confirmer par Mohamed.
# ---------------------------------------------------------------------

RECON_CALL_RE = re.compile(r"^stage_point_cloud_reconstruction_call(\d+)_wall_ms$")

assert set(STAGE_MAP) | {"reconstruction"} == set(STAGES), (
    "STAGE_MAP ne couvre pas exactement les 7 étapes du contrat — "
    "vérifier analysis/schema.py avant de continuer."
)


def reconstruction_call_prefixes(fieldnames):
    """Les suffixes call1..callN présents dans CE fichier (N = frame_count).

    Renvoie des suffixes sans le préfixe `stage_`, dans le même style que
    STAGE_MAP, pour que sum_metric() puisse reconstruire `stage_<x>_<suffix>`
    de la même façon dans les deux cas.
    """
    calls = sorted(
        (int(m.group(1)), f"point_cloud_reconstruction_call{m.group(1)}")
        for fn in fieldnames
        if (m := RECON_CALL_RE.match(fn))
    )
    return [suffix for _, suffix in calls]


def sum_metric(row, prefixes, suffix):
    """Somme une métrique (wall_ms ou cpu_ms) sur une liste de préfixes.

    Une colonne vide (ex. geometry_video_encoding_d1 quand il n'y a pas de
    deuxième couche de profondeur) compte pour 0 — c'est la bonne lecture
    ici : la sous-étape n'a simplement pas eu lieu pour cette exécution.
    """
    total = 0.0
    any_present = False
    for prefix in prefixes:
        col = f"stage_{prefix}_{suffix}"
        v = row.get(col, "")
        if v not in ("", None):
            total += float(v)
            any_present = True
    return total if any_present else None


UNRELIABLE = "short_interval_unreliable"


def sum_energy(row, prefixes):
    """Energie (J) d'une etape du contrat, ou None si non attribuable.

    Regle : on somme les sous-etapes PRESENTES, et on renvoie None des qu'une
    seule est absente de l'energie, vide, ou marquee `short_interval_unreliable`
    (intervalle trop court pour le compteur RAPL). Jamais de repartition au
    prorata du temps, jamais de 0 invente.
    """
    total, seen = 0.0, False
    for prefix in prefixes:
        wall = row.get(f"stage_{prefix}_wall_ms", "")
        if wall in ("", None):
            continue                      # sous-etape absente (ex. d1) : ignoree
        e = row.get(f"stage_{prefix}_package_energy_est_j", "")
        q = row.get(f"stage_{prefix}_energy_quality", "")
        if e in ("", None) or q == UNRELIABLE:
            return None
        total += float(e)
        seen = True
    return total if seen else None


def convert(src_path, dst_path):
    dst_path = Path(dst_path)
    with io.open(src_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    recon_prefixes = reconstruction_call_prefixes(fieldnames)
    if not recon_prefixes:
        raise SystemExit("Aucune colonne point_cloud_reconstruction_call* trouvée — "
                          "le fichier source a-t-il le format attendu ?")

    out_rows = []
    for row in rows:
        run_id = row["run_id"]
        platform = row["platform"]
        # Une seule ligne par run dans ce fichier -> un seul GOF (frame_count
        # < gof_size=32 pour ce lot pilote). À revoir si un lot complet
        # dépasse 32 frames par exécution.
        gof_id = 0

        for stage in STAGES:
            prefixes = recon_prefixes if stage == "reconstruction" else STAGE_MAP[stage]
            wall = sum_metric(row, prefixes, "wall_ms")
            cpu = sum_metric(row, prefixes, "cpu_ms")
            energy = sum_energy(row, prefixes)
            if wall is None:
                # Sous-étape absente pour cette exécution (ex. pas de d1
                # sans deuxième couche) -> on omet la ligne plutôt que
                # d'écrire un faux zéro, cohérent avec la règle du contrat.
                continue
            out_rows.append({
                "run_id": run_id,
                "platform": platform,
                "gof_id": gof_id,
                "stage": stage,
                "wall_ms": round(wall, 3),
                "user_ms": round(cpu, 3) if cpu is not None else "",
                "energy_j": ("" if energy is None else round(energy, 3)),
                "energy_domain": ("" if energy is None else "pkg"),
            })

    with io.open(dst_path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=[
            "run_id", "platform", "gof_id", "stage", "wall_ms", "user_ms",
            "energy_j", "energy_domain",
        ])
        w.writeheader()
        w.writerows(out_rows)

    order = {r["run_id"]: i for i, r in enumerate(
        sorted(rows, key=lambda r: r.get("started_at_utc", "")))}
    meta_rows = [convert_metadata_row(row, order.get(row["run_id"], ""))
                 for row in rows]
    meta_path = dst_path.parent / (dst_path.stem.replace(
        "stage_measurements", "run_metadata") + ".csv")
    with io.open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(meta_rows[0].keys()))
        w.writeheader()
        w.writerows(meta_rows)

    return len(rows), len(out_rows), meta_path


def convert_metadata_row(row, run_index=""):
    """Une ligne run_metadata.csv à partir d'une ligne de son fichier.

    threads/run_index/seed n'ont pas d'équivalent direct dans sa sortie :
    laissés vides plutôt que fabriqués. energy_j AU NIVEAU RUN est repris
    tel quel (package_energy_j) — c'est la mesure que le point 2 de
    A_REGLER_AVEC_MOHAMED.md propose d'accueillir, pas une invention.
    """
    return {
        "run_id": row["run_id"],
        "platform": row["platform"],
        "sequence": row["sequence"],
        "config_id": row["config_id"],
        "frame_count": row["frame_count"],
        "gof_size": "",  # non fourni par son harness — à lui demander
        "threads": "",   # idem (threads_label='configured-default' n'est pas un nombre)
        "repeat": row["repeat"],
        "run_index": run_index,  # ordre REEL d'execution (started_at_utc), pas un ordre randomise
        "seed": "",
        "tmc2_commit": row["tmc2_commit"],
        "compiler": "",
        "cpu": row["cpu"],
        "os": row["os"],
        "ac_power": "",
        "notes": (
            f"run_energy_j={row['package_energy_j']};"
            f"run_energy_domain=pkg;"
            f"run_energy_method=rapl_delta_start_end;"
            f"elapsed_s={row['elapsed_s']};"
            f"hostname={row['hostname']}"
        ),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", help="CSV au format large de Mohamed")
    p.add_argument("-o", "--output",
                    default="data/incoming/stage_measurements_mohamed_converted.csv",
                    help="Fichier de sortie (format long, contrat)")
    args = p.parse_args()

    n_runs, n_lines, meta_path = convert(args.source, Path(args.output))
    print(f"{n_runs} exécution(s) -> {n_lines} ligne(s) (run, gof, étape)")
    print(f"Écrit : {args.output}")
    print(f"Écrit : {meta_path} (métadonnées assorties)")
    print()
    print("RAPPEL : essai de lecture, pas un remplacement de data/raw/ tant que")
    print("la table STAGE_MAP n'est pas confirmée par Mohamed (voir")
    print("docs/A_REGLER_AVEC_MOHAMED.md, point 3).")


if __name__ == "__main__":
    main()
