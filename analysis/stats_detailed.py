#!/usr/bin/env python3
"""Analyse fine — le detail DANS les 7 etapes du contrat.

    python analysis/stats_detailed.py
    python analysis/stats_detailed.py --metric energy_j
    python analysis/stats_detailed.py --source data/incoming/energymap_runs_liu.csv

POURQUOI CE SCRIPT N'A BESOIN D'AUCUNE NOUVELLE MESURE
-------------------------------------------------------
Le professeur demande de descendre dans le detail : quelle PARTIE de
l'encodage video coute cher ? quelle PARTIE de l'occupancy ?

Ces mesures existent deja. L'instrumentation de Mohamed produit 19
sous-etapes ; `scripts/convert_mohamed_format.py` les regroupe ensuite
en les 7 etapes du contrat gele en B1.

Ce script lit le fichier BRUT, avant regroupement, et montre ce que
l'agregation masque. Exemple sur le lot du 26/10 :

    video_encoding                           70,6 %   <- ce qu'on publie
      |- geometry_video_encoding_d0          35,3 %   <- la profondeur
      |- attribute_video_encoding_t0         34,8 %   <- la couleur
      `- occupancy_video_encoding             0,5 %

Deux sous-etapes a parts quasi egales, et non un bloc monolithique.

POURQUOI LE CONTRAT RESTE A 7 ETAPES
------------------------------------
Le regroupement n'est pas une perte : c'est le contrat gele avec Mohamed,
et il garantit que les deux chaines parlent de la meme chose. Cette
analyse fine s'ajoute, elle ne le remplace pas.

Autrement dit : 7 etapes pour les resultats principaux, 19 sous-etapes
pour expliquer D'OU vient le cout a l'interieur d'une etape.

LIMITE A ENONCER AVEC CES CHIFFRES
----------------------------------
L'energie n'est PAS mesurable sur toutes les sous-etapes. RAPL a besoin
d'un intervalle assez long ; en dessous, le compteur ne resout rien.
Mohamed marque ces cas `short_interval_unreliable` et laisse la cellule
VIDE. Ce script respecte ce choix : une sous-etape sans energie fiable
est EXCLUE, jamais comptee comme zero.
"""

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))

DEFAUT = RACINE / "data" / "incoming" / "energymap_runs_20frames.csv"

# Rattachement de chaque sous-etape a l'etape du contrat qui la contient.
# Repris de scripts/convert_mohamed_format.py — une seule source de
# verite pour ce regroupement.
PARENT = {
    "patch_generation": "patch_generation",
    "patch_packing": "packing",
    "occupancy_map_generation": "occupancy",
    "occupancy_video_generation": "occupancy",
    "occupancy_video_encoding": "video_encoding",
    "geometry_video_generation": "geometry_image",
    "geometry_video_encoding_d0": "video_encoding",
    "geometry_video_encoding_d1": "video_encoding",
    "attribute_video_generation": "attribute_image",
    "attribute_video_encoding_t0": "video_encoding",
    # Chemin des points BRUTS (raw/missed points) : muet sur les
    # executions avec perte, attendu actif en sans perte.
    "aux_geometry_tile_placement": "packing",
    "aux_geometry_video_generation": "geometry_image",
    "aux_geometry_video_encoding": "video_encoding",
}

RE_RECON = re.compile(r"^point_cloud_reconstruction_call(\d+)$")

ORDRE = ("patch_generation", "packing", "occupancy", "geometry_image",
         "attribute_image", "video_encoding", "reconstruction")


def parent_de(sous_etape):
    if RE_RECON.match(sous_etape):
        return "reconstruction"
    return PARENT.get(sous_etape)


def ci95(valeurs):
    """Demi-largeur de l'IC 95 %. NaN si n < 2 — jamais 0."""
    v = np.asarray([x for x in valeurs if np.isfinite(x)], dtype=float)
    if len(v) < 2:
        return float("nan")
    sem = sps.sem(v)
    if not np.isfinite(sem) or sem == 0:
        return 0.0
    return float(sem * sps.t.ppf(0.975, len(v) - 1))


def charger(chemin, metrique):
    """Extrait les sous-etapes du fichier brut, au format large.

    `metrique` vaut wall_ms, cpu_ms ou energie. Les colonnes brutes
    s'appellent stage_<nom>_wall_ms, stage_<nom>_cpu_ms et
    stage_<nom>_package_energy_est_j.
    """
    ecartees = {}
    suffixes = {
        "wall_ms": "_wall_ms",
        "cpu_ms": "_cpu_ms",
        "energy_j": "_package_energy_est_j",
    }
    suf = suffixes[metrique]
    d = pd.read_csv(chemin, dtype=str, keep_default_na=False, na_values=[""])

    lignes = []
    for col in d.columns:
        if not (col.startswith("stage_") and col.endswith(suf)):
            continue
        nom = col[len("stage_"):-len(suf)]
        parent = parent_de(nom)
        if parent is None:
            print(f"  [WARN] sous-etape inconnue, ignoree : {nom}")
            continue

        qualite_col = f"stage_{nom}_energy_quality"
        valeurs = pd.to_numeric(d[col], errors="coerce")

        for i, v in valeurs.items():
            if not np.isfinite(v):
                continue
            # L'energie d'un intervalle trop court n'est pas fiable :
            # Mohamed le marque, on l'exclut plutot que de la compter.
            if metrique == "energy_j" and qualite_col in d.columns:
                q = str(d.loc[i, qualite_col])
                if "short_interval_unreliable" in q:
                    # Ecartee a juste titre, mais on GARDE sa trace :
                    # sans ca, l'etape disparait du tableau sans que le
                    # lecteur puisse distinguer "ne coute rien" de
                    # "n'a pas pu etre mesuree".
                    ecartees.setdefault(parent, set()).add(nom)
                    continue
            lignes.append({
                "run_id": d.loc[i, "run_id"],
                "sequence": d.loc[i, "sequence"] if "sequence" in d.columns else "",
                "sous_etape": nom,
                "etape": parent,
                "valeur": float(v),
            })
    cadre = pd.DataFrame(lignes)
    # Porte sur le DataFrame : pandas tolere un attribut libre, et ca
    # evite de changer la signature pour tous les appelants.
    cadre.attrs["ecartees"] = ecartees
    return cadre


def regrouper_reconstruction(df):
    """Les N appels de reconstruction = UNE sous-etape par execution.

    `point_cloud_reconstruction` est appelee une fois par frame. Les
    garder separes gonflerait artificiellement le nombre d'observations.
    """
    recon = df[df["etape"] == "reconstruction"]
    autres = df[df["etape"] != "reconstruction"]
    if recon.empty:
        return df
    somme = (recon.groupby(["run_id", "sequence"], as_index=False)["valeur"]
                  .sum(min_count=1))
    somme["sous_etape"] = "point_cloud_reconstruction (tous appels)"
    somme["etape"] = "reconstruction"
    return pd.concat([autres, somme], ignore_index=True)


def afficher(df, metrique, unite, diviseur):
    """Arborescence : chaque etape du contrat, puis ses sous-etapes.

    CE QUE `total` EST, ET N'EST PAS
    --------------------------------
    `total` est la somme des sous-etapes RETENUES, pas le cout du run.
    En mode energie, les sous-etapes dont la mesure n'est pas fiable
    sont ecartees (a juste titre) — mais le total, lui, etait presente
    comme s'il etait complet, et servait de denominateur a toutes les
    parts.

    Resultat sur le lot du 24/10 : « TOTAL 4043,3 J » et des parts
    sommant a 100 %, alors que `packing`, `occupancy` et
    `reconstruction` etaient ABSENTES du tableau — sans ligne, sans
    marqueur, sans note. Un lecteur ne pouvait pas distinguer « cette
    etape ne coute rien » de « cette etape n'a pas pu etre mesuree ».

    On nomme donc le total pour ce qu'il est, et on liste ce qui
    manque.
    """
    total = df.groupby("run_id")["valeur"].sum().mean()
    if not np.isfinite(total) or total == 0:
        sys.exit("Total nul — rien a afficher.")

    print(f"\nDETAIL PAR SOUS-ETAPE — metrique : {metrique} ({unite})")
    print("=" * 78)
    print(f"{'etape / sous-etape':<46}{'moyenne':>12}{'IC 95%':>10}{'part':>8}")
    print("-" * 78)

    for etape in ORDRE:
        sous = df[df["etape"] == etape]
        if sous.empty:
            continue

        par_run = sous.groupby("run_id")["valeur"].sum()
        moy = par_run.mean() / diviseur
        demi = ci95(par_run.tolist()) / diviseur
        part = par_run.mean() / total * 100

        print(f"{etape:<46}{moy:>12.1f}{demi:>10.1f}{part:>7.1f}%")

        noms = sorted(sous["sous_etape"].unique(),
                      key=lambda n: -sous[sous["sous_etape"] == n]["valeur"].mean())
        if len(noms) == 1 and noms[0] == etape:
            continue   # une seule sous-etape du meme nom : rien a detailler

        for j, nom in enumerate(noms):
            vals = sous[sous["sous_etape"] == nom]["valeur"]
            m = vals.mean() / diviseur
            c = ci95(vals.tolist()) / diviseur
            p = vals.mean() / total * 100
            branche = "`-" if j == len(noms) - 1 else "|-"
            etiquette = f"  {branche} {nom}"
            print(f"{etiquette:<46}{m:>12.1f}{c:>10.1f}{p:>7.1f}%")

    print("-" * 78)

    # Les etapes du contrat absentes de ce tableau.
    presentes = set(df["etape"].unique())
    manquantes = [e for e in ORDRE if e not in presentes]
    ecartees = df.attrs.get("ecartees", {})

    if manquantes:
        libelle = "TOTAL des etapes RETENUES"
        print(f"{libelle:<46}{total / diviseur:>12.1f}")
        print()
        print(f"  ATTENTION — ce total ne couvre pas les {len(ORDRE)} etapes "
              f"du contrat.")
        print(f"  {len(manquantes)} etape(s) absente(s) du denominateur : "
              f"{', '.join(manquantes)}")
        for etape in manquantes:
            noms = sorted(ecartees.get(etape, []))
            if noms:
                print(f"     - {etape} : mesure non fiable "
                      f"({', '.join(noms)})")
            else:
                print(f"     - {etape} : aucune sous-etape dans la source")
        print()
        print("  Les parts ci-dessus se rapportent donc aux etapes retenues,")
        print("  PAS au cout total du run : elles sont surestimees d'autant.")
    else:
        print(f"{'TOTAL':<46}{total / diviseur:>12.1f}")


def dominantes(df, diviseur, seuil=10.0):
    """Les sous-etapes qui portent reellement le cout."""
    total = df.groupby("run_id")["valeur"].sum().mean()
    parts = (df.groupby("sous_etape")["valeur"].mean() / total * 100)
    parts = parts.sort_values(ascending=False)
    grosses = parts[parts >= seuil]

    print(f"\nSOUS-ETAPES DOMINANTES (>= {seuil:.0f} % du total)")
    print("-" * 78)
    for nom, p in grosses.items():
        print(f"  {nom:<50}{p:>7.1f}%")
    print(f"\n  {len(grosses)} sous-etape(s) portent {grosses.sum():.1f} % du cout,")
    print(f"  sur {len(parts)} sous-etapes mesurees.")


def main():
    ap = argparse.ArgumentParser(
        description="Detaille les 7 etapes du contrat en sous-etapes.")
    ap.add_argument("--source", type=Path, default=DEFAUT,
                    help="fichier BRUT de Mohamed (format large)")
    ap.add_argument("--metric", default="wall_ms",
                    choices=["wall_ms", "cpu_ms", "energy_j"])
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    if not args.source.exists():
        sys.exit(f"Fichier introuvable : {args.source}")

    unites = {"wall_ms": ("secondes", 1000.0),
              "cpu_ms": ("secondes CPU", 1000.0),
              "energy_j": ("joules", 1.0)}
    unite, diviseur = unites[args.metric]

    print(f"Source : {args.source.name}")
    df = charger(args.source, args.metric)
    if df.empty:
        sys.exit("Aucune sous-etape exploitable dans ce fichier.")

    if args.metric == "energy_j":
        print("  Energie : les sous-etapes marquees "
              "`short_interval_unreliable` sont EXCLUES,")
        print("  jamais comptees comme zero. RAPL ne resout pas les "
              "intervalles courts.")

    df = regrouper_reconstruction(df)
    print(f"  {df['run_id'].nunique()} execution(s), "
          f"{df['sous_etape'].nunique()} sous-etape(s)")

    afficher(df, args.metric, unite, diviseur)
    dominantes(df, diviseur)

    print("\n  Rappel : le contrat reste a 7 etapes (B1). Ce detail s'ajoute,")
    print("  il ne remplace pas les resultats principaux.")

    if args.out:
        agg = (df.groupby(["etape", "sous_etape"])["valeur"]
                 .agg(["mean", "count"]).reset_index())
        agg["mean"] = agg["mean"] / diviseur
        agg = agg.rename(columns={"mean": f"moyenne_{unite.split()[0]}",
                                  "count": "n_observations"})
        args.out.parent.mkdir(parents=True, exist_ok=True)
        agg.to_csv(args.out, index=False)
        print(f"\n  Ecrit -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
