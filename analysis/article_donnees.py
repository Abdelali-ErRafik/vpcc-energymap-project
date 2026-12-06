#!/usr/bin/env python3
"""Jeu de données de l'article : une ligne par encodage, pour les lots utilisés dans l'article.

    python analysis/article_donnees.py

Écrit results/article/runs.csv (une ligne par encodage) et results/article/stages.csv (une ligne
par encodage et par étape). Tout le reste de l'article (modèle de coût, figures, tableaux) part de
ces deux fichiers.

Énergie des étapes : `raw_stage_energy_j`, c'est-à-dire l'énergie RAPL directe de chaque appel
sommée. Pour les trois étapes très courtes (occupancy_map_generation, occupancy_video_generation et
parfois patch_packing), chaque valeur isolée est peu fiable (intervalles de quelques ms), mais leur
MOYENNE sur des centaines d'encodages reste valide si l'on garde les zéros : on les garde donc, avec
le drapeau `court=True`.

« Encodeur » = somme des 7 étapes toujours valides (définition du 16/11), comme dans les suivis.
"""
import re
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "results" / "article"

LOTS = {
    "15/11": "repeated_energy_ci_v1",
    "21/11": "native_substage_two_sequences_v1",
    "04/12": "native_substage_four_sequences_v1",
}
ETAPES = [
    "patch_generation", "patch_packing", "occupancy_map_generation", "occupancy_video_generation",
    "geometry_video_generation", "attribute_video_generation", "occupancy_video_encoding",
    "geometry_video_encoding_d0", "attribute_video_encoding_t0", "point_cloud_reconstruction",
]
COURTES = {"occupancy_map_generation", "occupancy_video_generation", "patch_packing"}
ENC7 = ["patch_generation", "geometry_video_generation", "attribute_video_generation",
        "geometry_video_encoding_d0", "attribute_video_encoding_t0", "occupancy_video_encoding",
        "point_cloud_reconstruction"]
PARAMS = ["nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]
PATCH = re.compile(r"^\s*Patch \d+ ->", re.M)
CC = re.compile(r"# CC (\d+)")


def contenu_du_journal(chemin):
    """Nombre de patches et de composantes connexes écrits par TMC2 pendant la segmentation."""
    texte = chemin.read_text(errors="replace")
    debut = texte.find("ENERGYMAP_STAGE|patch_generation|START")
    fin = texte.find("ENERGYMAP_STAGE|patch_generation|END")
    bloc = texte[debut:fin] if debut >= 0 and fin > debut else texte
    return len(PATCH.findall(bloc)), sum(int(x) for x in CC.findall(bloc))


def charger(lot, dossier):
    d = RACINE / "data" / dossier
    r = pd.read_csv(d / "results.csv")
    s = pd.read_csv(d / "stage_energy.csv")
    top = s[s.stage_name.isin(ETAPES)].copy()
    assert top.groupby("run_id").stage_name.nunique().eq(len(ETAPES)).all(), f"{lot} : étape manquante"

    e = top.pivot_table(index="run_id", columns="stage_name", values="raw_stage_energy_j", aggfunc="sum")
    t = top.pivot_table(index="run_id", columns="stage_name", values="stage_wall_ms", aggfunc="sum") / 1000
    ok = s[s.stage_name.isin(ENC7) & (s.measurement_status == "ok")]
    assert ok.groupby("run_id").size().eq(len(ENC7)).all(), f"{lot} : encodeur incomplet"

    runs = r.set_index("run_id")
    out = pd.DataFrame(index=runs.index)
    out["lot"] = lot
    out["sequence"] = runs.sequence
    out["block_id"] = runs.block_id
    out["parameter"] = runs.parameter
    out["parameter_value"] = runs.parameter_value
    out["is_reference"] = runs.is_reference.astype(int)
    for p in PARAMS:
        out[p] = runs[p].astype(float)
    out["n_points"] = runs.input_points.astype(float)
    out["E_run_j"] = pd.to_numeric(runs.rapl_package_energy_j)
    out["T_run_s"] = pd.to_numeric(runs.process_wall_s_including_metrics)
    out["E_enc_j"] = ok.groupby("run_id").stage_energy_j.sum()
    out["T_enc_s"] = ok.groupby("run_id").stage_wall_ms.sum() / 1000
    for c in ["total_bpp", "geometry_bpp", "attribute_bpp", "occupancy_bpp",
              "psnr_p2point", "psnr_y", "psnr_u", "psnr_v", "bitstream_sha256"]:
        if c not in runs:              # le lot du 15/11 n'enregistrait pas l'empreinte du flux
            out[c] = None
            continue
        out[c] = runs[c] if c == "bitstream_sha256" else pd.to_numeric(runs[c], errors="coerce")
    for st in ETAPES:
        out[f"E_{st}"] = e[st]
        out[f"T_{st}"] = t[st]

    patches, ccs = [], []
    for rid in out.index:
        log = d / "logs" / Path(str(runs.loc[rid, "log_file"])).name
        n, c = contenu_du_journal(log)
        patches.append(n)
        ccs.append(c)
    out["n_patches"] = patches
    out["n_cc_points"] = ccs
    out = out.reset_index()

    long = top[["run_id", "stage_name", "raw_stage_energy_j", "stage_wall_ms", "measurement_status"]].copy()
    long.insert(0, "lot", lot)
    long["court"] = long.stage_name.isin(COURTES)
    return out, long


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    tous, etapes = [], []
    for lot, dossier in LOTS.items():
        r, s = charger(lot, dossier)
        tous.append(r)
        etapes.append(s)
        print(f"{lot} : {len(r)} encodages, {r.sequence.nunique()} séquences, "
              f"patches {r.n_patches.min()}-{r.n_patches.max()}")
    runs = pd.concat(tous, ignore_index=True)
    assert (runs.n_patches > 0).all(), "un journal sans patch : le motif de lecture est faux"
    runs.to_csv(SORTIE / "runs.csv", index=False)
    pd.concat(etapes, ignore_index=True).to_csv(SORTIE / "stages.csv", index=False)
    print(f"écrit : {SORTIE / 'runs.csv'} ({len(runs)} lignes)")


if __name__ == "__main__":
    main()
