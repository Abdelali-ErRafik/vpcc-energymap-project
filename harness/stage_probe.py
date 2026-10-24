#!/usr/bin/env python3
"""Profil temporel par etape SANS recompiler TMC2.

    python harness/stage_probe.py --run "./PccAppEncoder --config=..." \
                                  --run-id R001 --platform fedora

TMC2 imprime deja des marqueurs de progression sur stdout. En les
horodatant, on obtient un premier profil par etape des le premier jour,
avant meme d'avoir pose la moindre sonde dans le code C++.

Ce profil sert a deux choses :
  1. donner une mesure tout de suite, pendant que l'instrumentation
     C++ (tache A3) est encore en cours ;
  2. produire l'histogramme des durees reelles, qui determine QUELLES
     etapes sont trop courtes pour qu'on puisse leur attribuer une
     energie fiable.

LIMITE A CONNAITRE
------------------
Un horodatage de stdout mesure l'instant ou TMC2 ANNONCE une etape, pas
l'instant exact ou elle commence ou se termine. La precision est donc
moindre que celle des sondes C++. C'est une premiere approximation, a
remplacer par la mesure instrumentee des qu'elle existe.

Les motifs ci-dessous sont des HYPOTHESES tirees de la lecture du code
(PCCPatchSegmenter.cpp, PCCEncoder.cpp). A confirmer sur la vraie sortie
de la version compilee, puis a corriger ici.
"""

import argparse
import csv
import re
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
from schema import STAGES  # noqa: E402

# Motif -> etape du schema. A VERIFIER sur la sortie reelle.
MARKERS = [
    (re.compile(r"Converting points to voxels", re.I),      "patch_generation"),
    (re.compile(r"Computing normals", re.I),                "patch_generation"),
    (re.compile(r"Computing initial segmentation", re.I),   "patch_generation"),
    (re.compile(r"Refining segmentation", re.I),            "patch_generation"),
    (re.compile(r"Patch segmentation", re.I),               "patch_generation"),
    (re.compile(r"packing|placeSegments", re.I),            "packing"),
    (re.compile(r"generateOccupancyMap|occupancy", re.I),   "occupancy"),
    (re.compile(r"generateGeometryVideo|geometry video", re.I), "geometry_image"),
    (re.compile(r"generateAttributeVideo|attribute video", re.I), "attribute_image"),
    (re.compile(r"compress.*video|video encoder|HM ", re.I), "video_encoding"),
    (re.compile(r"generatePointCloud|reconstruct", re.I),   "reconstruction"),
]


def classify(line):
    for pattern, stage in MARKERS:
        if pattern.search(line):
            return stage
    return None


def run_and_probe(command, echo=True):
    """Execute la commande et horodate chaque marqueur reconnu.

    Retourne (segments, code_retour, duree_totale) ou segments est une
    liste de (etape, debut_s, fin_s).
    """
    proc = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            bufsize=1, errors="replace")
    t0 = time.monotonic()
    segments = []
    current = None   # (stage, start)
    unmatched = 0

    for line in proc.stdout:
        now = time.monotonic() - t0
        if echo:
            print(line.rstrip())
        stage = classify(line)
        if stage is None:
            unmatched += 1
            continue
        if current is None:
            current = (stage, now)
        elif current[0] != stage:
            segments.append((current[0], current[1], now))
            current = (stage, now)

    proc.wait()
    total = time.monotonic() - t0
    if current is not None:
        segments.append((current[0], current[1], total))

    return segments, proc.returncode, total, unmatched


def merge_segments(segments):
    """Additionne les durees d'une meme etape (elle peut revenir plusieurs fois)."""
    acc = {}
    for stage, start, end in segments:
        acc[stage] = acc.get(stage, 0.0) + (end - start)
    return acc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="commande d'encodage complete")
    ap.add_argument("--run-id", required=True)
    # Comparaison 2-plateformes abandonnee le 24/10 -- voir schema.PLATFORMS.
    ap.add_argument("--platform", required=True, choices=["fedora"])
    ap.add_argument("--gof-id", type=int, default=0)
    ap.add_argument("--out", default="data/raw/stage_measurements.csv")
    ap.add_argument("--quiet", action="store_true", help="ne pas reafficher la sortie de TMC2")
    args = ap.parse_args()

    print(f"Execution : {args.run}\n")
    segments, code, total, unmatched = run_and_probe(args.run, echo=not args.quiet)

    print(f"\n{'='*64}")
    print(f"Code de retour : {code}   Duree totale : {total:.1f} s")
    print(f"Lignes non reconnues : {unmatched}")

    if code != 0:
        print("\nL'encodage a ECHOUE. Aucune mesure ecrite.")
        print("Consigner cet echec dans run_metadata.csv plutot que de l'ignorer.")
        return 1

    durations = merge_segments(segments)
    if not durations:
        print("\nAucun marqueur reconnu. Les motifs de MARKERS ne correspondent")
        print("probablement pas a la sortie de cette version : les corriger dans ce fichier.")
        return 1

    print(f"\n{'etape':<20} {'duree':>10} {'part':>8}")
    print(f"{'-'*20} {'-'*10} {'-'*8}")
    for stage in STAGES:
        if stage in durations:
            d = durations[stage]
            print(f"{stage:<20} {d:>8.2f} s {d/total*100:>7.1f} %")

    covered = sum(durations.values())
    print(f"\nCouvert par les marqueurs : {covered:.1f} s sur {total:.1f} s "
          f"({covered/total*100:.0f} %)")
    if covered < total * 0.85:
        print("  Plus de 15 % du temps n'est attribue a aucune etape : il manque")
        print("  probablement des marqueurs. A corriger avant d'exploiter ce profil.")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    exists = out.exists()
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if not exists:
            w.writerow(["run_id", "platform", "gof_id", "stage",
                        "wall_ms", "user_ms", "energy_j", "energy_domain"])
        for stage in STAGES:
            if stage in durations:
                ms = durations[stage] * 1000.0
                # user_ms = wall_ms ici : stdout ne donne pas le temps CPU.
                # Les vraies valeurs viendront des sondes C++ (tache A3).
                # energy_j reste VIDE : non mesure, jamais zero.
                w.writerow([args.run_id, args.platform, args.gof_id, stage,
                            f"{ms:.1f}", f"{ms:.1f}", "", ""])
    print(f"\nAjoute -> {out}")
    print("Note : user_ms reprend wall_ms (stdout ne donne pas le temps CPU),")
    print("et energy_j reste vide. Les vraies valeurs viendront des sondes C++.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
