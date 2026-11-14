#!/usr/bin/env python3
"""Mesurer ENFIN l'energie des etapes courtes — le panneau vide du suivi.

    python3 harness/run_short_stages.py --tmc2-root <TMC2> --dataset-root <DATA>
    python3 harness/run_short_stages.py --dry-run

LE PROBLEME (figS2/S3/S7 du suivi du 9/11 : « Energie non mesurable »)
----------------------------------------------------------------------
4 etapes sur 7 duraient moins de 250 ms sur UNE frame ; le cout de
lecture du compteur (~0,9 J via `sudo cat`) dominait toute mesure.

LA SOLUTION — deux leviers combines
------------------------------------
1. LECTURE DIRECTE (deja dans le harness v2) : apres
       sudo chmod a+r /sys/class/powercap/intel-rapl*/energy_uj
   la lecture passe de ~35 ms a quelques microsecondes. Le harness le
   detecte seul et recalibre son seuil (~20 ms au lieu de 250 ms).

2. ACCUMULATION SUR 32 FRAMES : TMC2 traite chaque etape sur TOUTES
   les frames du groupe avant de passer a la suivante. Avec
   --frameCount=32, chaque fenetre d'etape dure 32 fois plus :

       patch_packing      16 ms  -> ~0,5 s   mesurable meme en sudo cat
       reconstruction     73 ms  -> ~2,3 s   mesurable
       occupancy_map_gen   3 ms  -> ~0,1 s   mesurable en lecture directe
       occupancy_video_gen 1 ms  -> ~35 ms   mesurable en lecture directe

   L'energie PAR FRAME = total / 32. C'est le levier deja identifie en
   question 2 du suivi du 9/11 ; ce script l'applique.

TAILLE DU LOT
-------------
   4 sequences x 3 repetitions x 1 condition (r3) = 12 executions
   de ~32 frames (~20-25 min chacune) : a lancer la nuit, ~5 h.
   --quick : 2 sequences, ~2,5 h.

Le chemin d'entree utilise les frames de DEPART des sequences (1051,
1000, 1450, 536) : il faut 32 fichiers .ply consecutifs.
"""

import argparse
import csv
import importlib.util
import random
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent

_spec = importlib.util.spec_from_file_location(
    "energy_v2", RACINE / "harness" / "run_tmc2_energy_modules_v2.py")
v2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v2)

# Premiere frame de chaque sequence 8i : 32 fichiers consecutifs existent
# a partir de la (memes valeurs que run_rate_sweep.py).
FRAME_DEPART = {"longdress": 1051, "loot": 1000,
                "redandblack": 1450, "soldier": 536}

FRAMES = 32
CONDITION = ("case3_lossy", "ctc-r3")
SEQ_TOUTES = ["longdress", "loot", "redandblack", "soldier"]
SEQ_RAPIDES = ["longdress", "soldier"]

CHAMPS_PLAN = ["run_id", "sequence", "case", "rate_point", "frame_count",
               "start_frame", "repeat", "status"]


def construire_jobs(sequences, repetitions, graine):
    cas, rate = CONDITION
    jobs = []
    for seq in sequences:
        for rep in range(1, repetitions + 1):
            jobs.append({
                "sequence": seq, "case": cas, "rate_point": rate,
                "frame_count": FRAMES,
                "start_frame": FRAME_DEPART[seq],
                "repeat": rep, "status": "pending",
            })
    random.Random(graine).shuffle(jobs)
    for i, j in enumerate(jobs, start=1):
        j["run_id"] = f"F{i:03d}"
    return jobs


def ecrire_plan(jobs, chemin):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CHAMPS_PLAN, lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        for j in jobs:
            w.writerow(j)


def main():
    ap = argparse.ArgumentParser(
        description="Energie des etapes courtes par accumulation 32 frames.")
    ap.add_argument("--tmc2-root", type=Path, default=None)
    ap.add_argument("--dataset-root", type=Path, default=None)
    ap.add_argument("--output-dir", type=Path,
                    default=RACINE / "data" / "short_stages_32f")
    ap.add_argument("--repetitions", type=int, default=3)
    ap.add_argument("--cooldown", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261116)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--rapl-root", default="/sys/class/powercap")
    ap.add_argument("--time-binary", type=Path, default=Path("/usr/bin/time"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sequences = SEQ_RAPIDES if args.quick else SEQ_TOUTES
    jobs = construire_jobs(sequences, args.repetitions, args.seed)

    print("=" * 70)
    print(f"ETAPES COURTES — ACCUMULATION SUR {FRAMES} FRAMES")
    print("=" * 70)
    print(f"  {len(jobs)} executions de ~{FRAMES} frames "
          f"(~20-25 min chacune), graine {args.seed}")
    print(f"  duree estimee : ~{len(jobs) * (22 * 60 + args.cooldown) / 3600:.1f} h")
    print( "  energie PAR FRAME = valeur mesuree / 32")

    if args.dry_run:
        for j in jobs:
            print(f"    {j['run_id']}  {j['sequence']:<12} "
                  f"frames {j['start_frame']}..{j['start_frame'] + FRAMES - 1}"
                  f"  rep={j['repeat']}")
        print("\nDry run : rien n'a ete lance.")
        return 0

    if args.tmc2_root is None or args.dataset_root is None:
        ap.error("--tmc2-root et --dataset-root sont requis")

    tmc2 = args.tmc2_root.resolve()
    build_dir = tmc2 / "build"
    if not build_dir.is_dir():
        sys.exit(f"Repertoire de build introuvable : {build_dir}")

    v2.verifier_instrumentation(tmc2)
    # La calibration decide du seuil : en lecture directe, ~20 ms
    # suffisent et meme occupancy_video_gen (35 ms sur 32 frames)
    # devient mesurable.
    v2.calibrer_mesure(args.rapl_root)

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    plan_csv = out / "plan_32frames.csv"
    stage_csv = out / "tmc2_stage_energy.csv"
    results_csv = out / "tmc2_paper_results.csv"

    ecrire_plan(jobs, plan_csv)
    print(f"\nPlan ecrit -> {plan_csv}")

    for i, job in enumerate(jobs, start=1):
        print(f"\n[{i}/{len(jobs)}] {job['run_id']} | {job['sequence']} | "
              f"{FRAMES} frames | rep={job['repeat']}")

        row = v2.run_one(
            build_dir=build_dir, dataset_root=args.dataset_root.resolve(),
            sequence=job["sequence"], case_name=job["case"],
            rate_point=job["rate_point"], frame=job["start_frame"],
            run_id=job["run_id"], output_dir=out / "bitstreams",
            log_dir=out / "logs", compute_metrics=False,
            rapl_root=args.rapl_root,
            time_binary=args.time_binary.resolve(),
            stage_csv_path=stage_csv,
            # La surcharge vient EN DERNIER et ecrase le
            # --frameCount=1 du harness : c'est tout le mecanisme.
            extra_params=[f"--frameCount={FRAMES}"],
        )
        row["frame_count_override"] = FRAMES
        v2.append_csv(results_csv, row,
                      v2.RESULT_FIELDS + ["frame_count_override"])

        job["status"] = row.get("status", "unknown")
        try:
            ecrire_plan(jobs, plan_csv)
        except OSError as e:
            print(f"    [WARN] sauvegarde du plan impossible : {e}")

        print(f"  Status: {job['status']}")
        if i < len(jobs):
            print(f"  Refroidissement {args.cooldown} s...")
            time.sleep(args.cooldown)

    print(f"\nTermine. Mesures -> {stage_csv}")
    print("Rappel : diviser les energies par 32 pour la valeur par frame.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
