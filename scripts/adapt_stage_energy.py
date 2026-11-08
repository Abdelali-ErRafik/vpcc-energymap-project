#!/usr/bin/env python3
"""Adapte le format LONG de Mohamed au contrat gelé en B1.

    python scripts/adapt_stage_energy.py data/final_energy_mapping/tmc2_stage_energy.csv
    python scripts/adapt_stage_energy.py <stage_csv> --runs <paper_results_csv> -o data/raw/

POURQUOI UN SCRIPT SÉPARÉ DE convert_mohamed_format.py
-------------------------------------------------------
Mohamed a changé de format entre deux lots, et les deux sont légitimes :

    26/10  format LARGE  : une COLONNE par sous-étape
                           (stage_patch_generation_wall_ms, ...)
                           -> scripts/convert_mohamed_format.py

    08/11  format LONG   : une LIGNE par sous-étape
                           (run_id, stage_name, stage_wall_ms, ...)
                           -> ce script

Le format long est plus propre — il n'explose pas en colonnes quand une
sous-étape est appelée N fois. Mais il demande une lecture différente :
convert_mohamed_format.py cherche des colonnes `stage_*` et échoue net sur
un fichier long. Mieux vaut deux lecteurs explicites qu'un seul qui devine.

CE QUE CE SCRIPT FAIT
---------------------
1. Regroupe les 10 sous-étapes mesurées en les 7 étapes du contrat,
   en réutilisant STAGE_MAP — une seule table de correspondance pour
   tout le projet.
2. Somme `wall_ms` et `cpu_ms` séparément (règle n°2 du contrat).
3. Somme l'énergie avec `min_count=1` : si TOUTES les sous-étapes d'un
   groupe sont vides, le résultat reste VIDE. Jamais zéro.
4. Produit les métadonnées assorties, pour que le validateur ait ses
   deux fichiers.

GOF_ID
------
Le contrat prévoit `gof_id` parce que TMC2 traite une étape sur les
32 frames d'un GOF. Les lots de Mohamed encodent UNE frame, donc un seul
GOF : `gof_id` vaut 0 partout. Ce n'est pas une valeur inventée — c'est
la valeur réelle pour un encodage à une frame.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
sys.path.insert(0, str(RACINE / "analysis"))

from convert_mohamed_format import STAGE_MAP  # noqa: E402
from schema import STAGES, STAGE_COLUMNS, METADATA_COLUMNS  # noqa: E402

# L'inverse de STAGE_MAP : sous-étape -> étape du contrat.
PARENT = {sous: etape for etape, liste in STAGE_MAP.items() for sous in liste}
# `reconstruction` est traitée à part dans le format large (N appels
# numérotés). Dans le format long, elle arrive sous un seul nom.
PARENT["point_cloud_reconstruction"] = "reconstruction"

# Statuts que Mohamed écrit quand la mesure n'est pas exploitable.
# Ces lignes gardent leur temps, mais leur énergie reste VIDE.
STATUTS_ENERGIE_INVALIDE = {
    "short_interval_unreliable",
    "implausible_power",
    "rapl_read_failed",
    "rapl_delta_unavailable",
    "missing_start_marker",
    "missing_wall_time",
    "negative_energy",
    "zero_delta_unreliable",
}

# Mêmes seuils que harness/run_tmc2_energy_modules_v2.py. On les réapplique
# ICI parce que le lot du 08/11 a été produit AVANT le filtre : son
# `measurement_status` dit `ok` sur des lignes à 968 W. Se fier au statut
# seul laisserait passer ces valeurs. Les deux garde-fous sont voulus :
# le runner empêche d'en écrire, l'adaptateur empêche d'en lire.
MIN_FIABLE_MS = 250.0
MAX_WATTS_PLAUSIBLE = 120.0

# Plancher de mesure : cout fixe des deux lectures RAPL (`sudo cat`).
# Mesure sur les 400 lignes du lot du 08/11 : mediane 0,904 J, et le
# MEME plancher apparait dans les intervalles ou aucune etape ne tourne.
# Une energie faite a plus de moitie de ce plancher decrit la mesure,
# pas l'etape.
PLANCHER_MESURE_J = 0.904
MAX_PART_PLANCHER = 0.5


def energie_fiable(wall_ms, energie_j):
    """(garder, motif). Juge une mesure sur sa seule physique.

    Le statut écrit par le runner n'est pas consulté : un lot ancien
    peut porter `ok` sur une valeur impossible.
    """
    if pd.isna(energie_j):
        return True, None                      # déjà vide : rien à juger
    if energie_j < 0:
        return False, "négative"
    if energie_j == 0:
        return False, "delta nul"
    if pd.isna(wall_ms):
        return False, "durée manquante"
    if wall_ms < MIN_FIABLE_MS:
        return False, "< 250 ms"
    # Le plancher domine-t-il la valeur ? Cas reels du lot du 08/11 :
    # occupancy_video_encoding 1,01 J (89 % de plancher) et
    # geometry_video_generation 1,12 J (81 %). Tous deux marques « ok ».
    # Leur 3,5 W apparent est la signature du biais, pas une mesure
    # sobre : les etapes reellement mesurees sont entre 9 et 13 W.
    if PLANCHER_MESURE_J / energie_j > MAX_PART_PLANCHER:
        return False, "cout de mesure dominant"
    secondes = wall_ms / 1000.0
    if secondes > 0 and energie_j / secondes > MAX_WATTS_PLAUSIBLE:
        return False, "> 120 W"
    return True, None


def parent_de(sous_etape):
    """Étape du contrat qui contient cette sous-étape, ou None."""
    nom = str(sous_etape)
    if nom in PARENT:
        return PARENT[nom]
    # Tolère les appels numérotés (point_cloud_reconstruction_call3).
    for prefixe, etape in PARENT.items():
        if nom.startswith(prefixe + "_call"):
            return etape
    return None


def charger_etapes(chemin):
    d = pd.read_csv(chemin, dtype=str, keep_default_na=False, na_values=[""])
    requis = {"run_id", "stage_name", "stage_wall_ms", "stage_cpu_ms",
              "stage_energy_j"}
    manquant = requis - set(d.columns)
    if manquant:
        sys.exit(
            f"Colonnes manquantes : {sorted(manquant)}\n"
            f"Ce script lit le format LONG (une ligne par étape).\n"
            f"Pour le format LARGE, utiliser scripts/convert_mohamed_format.py."
        )
    for c in ("stage_wall_ms", "stage_cpu_ms", "stage_energy_j"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def convertir(etapes):
    """Regroupe en 7 étapes et renomme vers le contrat."""
    d = etapes.copy()
    d["stage"] = d["stage_name"].map(parent_de)

    inconnues = sorted(set(d.loc[d["stage"].isna(), "stage_name"]))
    if inconnues:
        print(f"  [WARN] sous-étapes non rattachées, IGNORÉES : {inconnues}")
        print( "         ajouter à STAGE_MAP dans convert_mohamed_format.py")
    d = d[d["stage"].notna()]

    # Une mesure d'énergie invalide reste VIDE — le temps, lui, est bon.
    if "measurement_status" in d.columns:
        invalide = d["measurement_status"].isin(STATUTS_ENERGIE_INVALIDE)
        d.loc[invalide, "stage_energy_j"] = pd.NA
        n = int(invalide.sum())
        if n:
            print(f"  {n} ligne(s) écartée(s) par leur statut -> cellule VIDE "
                  f"(jamais zéro)")

    # Deuxième garde-fou, indépendant du statut : la physique.
    # Indispensable pour le lot du 08/11, produit AVANT le filtre du runner
    # et qui porte donc `ok` sur des lignes à 968 W.
    motifs = {}
    for i, r in d.iterrows():
        garder, motif = energie_fiable(r["stage_wall_ms"], r["stage_energy_j"])
        if not garder:
            d.at[i, "stage_energy_j"] = pd.NA
            motifs[motif] = motifs.get(motif, 0) + 1
    if motifs:
        detail = ", ".join(f"{v} {k}" for k, v in sorted(motifs.items()))
        print(f"  {sum(motifs.values())} ligne(s) physiquement invalide(s) "
              f"-> cellule VIDE ({detail})")

    groupes = d.groupby(["run_id", "stage"], as_index=False).agg(
        # min_count=1 PARTOUT : la somme d'un groupe entièrement vide doit
        # rester NaN, pas retomber à 0. Vrai pour le temps comme pour
        # l'énergie — un `wall_ms` à 0 affirmerait « étape instantanée ».
        wall_ms=("stage_wall_ms", lambda s: s.sum(min_count=1)),
        user_ms=("stage_cpu_ms", lambda s: s.sum(min_count=1)),
        energy_j=("stage_energy_j", lambda s: s.sum(min_count=1)),
    )

    groupes["platform"] = "fedora"
    groupes["gof_id"] = 0          # un seul GOF : encodage à une frame
    groupes["energy_domain"] = groupes["energy_j"].apply(
        lambda v: "pkg" if pd.notna(v) else "")

    return groupes[list(STAGE_COLUMNS)].sort_values(["run_id", "stage"])


def metadonnees(etapes, runs_csv):
    """Métadonnées assorties, pour que le validateur ait ses deux fichiers."""
    base = etapes.drop_duplicates("run_id")[
        [c for c in ("run_id", "sequence", "case", "frame", "rate_point")
         if c in etapes.columns]].copy()

    if runs_csv and Path(runs_csv).exists():
        r = pd.read_csv(runs_csv, dtype=str, keep_default_na=False,
                        na_values=[""])
        garder = [c for c in ("run_id", "input_points", "bitstream_bytes",
                              "total_bpp") if c in r.columns]
        if len(garder) > 1:
            base = base.merge(r[garder], on="run_id", how="left")

    m = pd.DataFrame({"run_id": base["run_id"]})
    m["platform"] = "fedora"
    m["sequence"] = base.get("sequence", "")
    m["config_id"] = base.get("rate_point", "")
    m["frame_count"] = 1           # ces lots encodent UNE frame
    m["gof_size"] = ""
    m["threads"] = ""
    m["repeat"] = ""
    m["run_index"] = range(len(m))
    m["seed"] = ""
    m["tmc2_commit"] = ""
    m["compiler"] = ""
    m["cpu"] = ""
    m["os"] = ""
    m["ac_power"] = ""
    for c in ("bitstream_bytes", "input_points", "total_bpp"):
        m[c] = base[c] if c in base.columns else ""
    m["notes"] = base.get("case", "")

    return m[[c for c in METADATA_COLUMNS if c in m.columns]]


def main():
    ap = argparse.ArgumentParser(
        description="Adapte le format long de Mohamed au contrat.")
    ap.add_argument("source", help="CSV long (tmc2_stage_energy.csv)")
    ap.add_argument("--runs", default=None,
                    help="tmc2_paper_results.csv assorti, pour le bitrate")
    ap.add_argument("-o", "--output-dir", default=None,
                    help="dossier de sortie (défaut : à côté de la source)")
    args = ap.parse_args()

    src = Path(args.source)
    if not src.exists():
        sys.exit(f"Introuvable : {src}")

    print(f"Source : {src.name}")
    etapes = charger_etapes(src)
    print(f"  {len(etapes)} ligne(s), {etapes['run_id'].nunique()} exécution(s), "
          f"{etapes['stage_name'].nunique()} sous-étape(s)")

    mesures = convertir(etapes)
    meta = metadonnees(etapes, args.runs)

    out = Path(args.output_dir) if args.output_dir else src.parent
    out.mkdir(parents=True, exist_ok=True)
    f_mes = out / "stage_measurements.csv"
    f_met = out / "run_metadata.csv"
    mesures.to_csv(f_mes, index=False)
    meta.to_csv(f_met, index=False)

    vides = int(mesures["energy_j"].isna().sum())
    print(f"\n  {len(mesures)} ligne(s) -> {len(STAGES)} étapes du contrat")
    print(f"  énergie : {len(mesures) - vides} mesurée(s), {vides} vide(s) "
          f"(= non mesuré)")
    print(f"\n  écrit -> {f_mes}")
    print(f"  écrit -> {f_met}")
    print("\n  Vérifier avec :")
    print(f"    python analysis/validate.py --stages {f_mes} --metadata {f_met}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
