#!/usr/bin/env python3
"""Balayage des parametres de controle de l'energie — demande du prof.

    python3 harness/run_parameter_sweep.py --tmc2-root <TMC2> --dataset-root <DATA>
    python3 harness/run_parameter_sweep.py --dry-run
    python3 harness/run_parameter_sweep.py --quick ...   # 2 sequences au lieu de 4

LA QUESTION DU PROF
-------------------
1. Trouver les parametres de CONTROLE : ceux dont le changement change
   l'energie.
2. Chercher comment MINIMISER l'energie.

CE QUE LE LOT DU 9/11 PROUVE DEJA (aucune nouvelle mesure necessaire)
---------------------------------------------------------------------
    QP (quantification)      -> +52 % sur attribute_encoding,
                                +40 % sur geometry_encoding (QP32 -> QP16)
    occupancyPrecision 4->2  -> x3,7 sur occupancy_encoding (r5)
    mode sans/avec perte     -> -54 % sur attribute_encoding

    MAIS patch_generation est INSENSIBLE au QP (p = 0,198) — et c'est
    34 % de l'energie en mode avec perte. Pour le reduire, il faut
    d'autres leviers. C'est ce que CE script mesure.

LES DEUX LEVIERS TESTES ICI (un facteur a la fois, le reste = CTC)
-------------------------------------------------------------------
    A. iterationCountRefineSegmentation   {0, 2, 5, 10*}
       La boucle de raffinement de la segmentation tourne 10 fois par
       defaut. Elle est DANS patch_generation. Moins d'iterations =
       moins de calcul — a quel cout de qualite ? C'est la tache A6 du
       board, deja reperee par Mohamed.

    B. nbThread                           {1*, 2, 4, 8}
       TMC2 est MONO-THREAD par defaut. Plus de threads = moins de
       temps mais plus de puissance : l'effet NET sur l'energie
       (course au repos, « race-to-idle ») est une question empirique
       classique — exactement le genre de reponse attendue.

    (* = valeur CTC par defaut ; les deux balayages partagent la meme
       execution de reference, 10 iterations / 1 thread.)

    Condition fixe : case3 avec perte, point r3 (milieu de gamme),
    --computeMetrics garde pour relever le PSNR : minimiser l'energie
    sans regarder la qualite n'aurait aucun sens.

TAILLE DU LOT
-------------
    1 reference + 3 + 4 + 2 + 2 = 12 configurations x 4 sequences
    x 3 repetitions = 144 executions. Beaucoup sont PLUS COURTES que la
    reference (moins d'iterations, plus de threads) : ~5 h 30 avec le
    refroidissement de 120 s (--cooldown 90 : ~4 h 45).
    --quick : 2 sequences (longdress la legere, soldier la lourde).

Le plan est reecrit sur disque APRES CHAQUE execution : une coupure a
l'execution 70 n'en perd aucune des 69 precedentes.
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

# Le module v2 est le harness de Mohamed + nos garde-fous. On le REUTILISE
# au lieu de dupliquer 1900 lignes : meme mesure RAPL, meme filtre de
# fiabilite, memes formats CSV. Ce script n'est qu'un plan d'execution.
_spec = importlib.util.spec_from_file_location(
    "energy_v2", RACINE / "harness" / "run_tmc2_energy_modules_v2.py")
v2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v2)

# Un facteur a la fois. La valeur CTC (marquee reference) n'est executee
# qu'une fois et sert de base a TOUS les balayages.
#
# POURQUOI CES NIVEAUX
# --------------------
# nbThread : la machine de mesure est un AMD Ryzen 5 5600H =
#   6 coeurs physiques / 12 threads SMT. Les niveaux couvrent les
#   points qui comptent : 2 et 4 (forme de la courbe), 6 (tous les
#   coeurs physiques), 12 (SMT complet). La question est energetique,
#   pas seulement temporelle : moins de temps mais plus de puissance —
#   qui gagne ?
#
# attributeQP / geometryQP ISOLES : dans l'echelle CTC les deux QP
#   bougent ENSEMBLE (32/42 -> 16/22), donc le lot du 9/11 prouve que
#   « le couple QP » controle l'energie, pas chaque bouton isolement.
#   Ici on fixe r3 (geometryQP 24 / attributeQP 32) et on ne bouge
#   QU'UN bouton a la fois, sur toute l'etendue CTC de ce bouton.
#   Hypothese falsifiable : attributeQP n'agit QUE sur
#   attribute_encoding, geometryQP QUE sur geometry_encoding.
BALAYAGES = [
    ("iterationCountRefineSegmentation", [0, 2, 5], 10),
    ("nbThread", [2, 4, 6, 12], 1),
    ("attributeQP", [22, 42], 32),
    ("geometryQP", [16, 32], 24),
]

CONDITION = ("case3_lossy", "ctc-all-intra.cfg", "ctc-r3", "ctc-r3.cfg")

SEQ_TOUTES = ["longdress", "loot", "redandblack", "soldier"]
SEQ_RAPIDES = ["longdress", "soldier"]     # la plus legere + la plus lourde

CHAMPS_PLAN = [
    "run_id", "sweep_parameter", "sweep_value", "is_baseline",
    "sequence", "case", "rate_point", "repeat", "status",
]


def construire_jobs(sequences, repetitions, graine):
    """Le plan : reference partagee + une variante par valeur testee."""
    cas, cond_cfg, rate, rate_cfg = CONDITION
    jobs = []

    configs = [("baseline", None, True)]
    for param, valeurs, _defaut in BALAYAGES:
        for val in valeurs:
            configs.append((param, val, False))

    for seq in sequences:
        for param, val, base in configs:
            for rep in range(1, repetitions + 1):
                jobs.append({
                    "sweep_parameter": param,
                    "sweep_value": "" if val is None else val,
                    "is_baseline": int(base),
                    "sequence": seq,
                    "case": cas,
                    "condition_cfg": cond_cfg,
                    "rate_point": rate,
                    "rate_cfg": rate_cfg,
                    "repeat": rep,
                    "status": "pending",
                })

    # Ordre aleatoire reproductible : une derive thermique ne doit pas
    # se deguiser en effet d'un parametre.
    random.Random(graine).shuffle(jobs)
    for i, j in enumerate(jobs, start=1):
        j["run_id"] = f"P{i:03d}"
    return jobs


def extra_params_de(job):
    if job["is_baseline"]:
        return None
    return [f"--{job['sweep_parameter']}={job['sweep_value']}"]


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
        description="Balayage des parametres de controle (energie).")
    ap.add_argument("--tmc2-root", type=Path, default=None)
    ap.add_argument("--dataset-root", type=Path, default=None)
    ap.add_argument("--output-dir", type=Path,
                    default=RACINE / "data" / "parameter_sweep")
    ap.add_argument("--repetitions", type=int, default=3)
    ap.add_argument("--cooldown", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261114)
    ap.add_argument("--quick", action="store_true",
                    help="2 sequences au lieu de 4 (~2 h au lieu de ~4 h)")
    ap.add_argument("--rapl-root", default="/sys/class/powercap")
    ap.add_argument("--time-binary", type=Path, default=Path("/usr/bin/time"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sequences = SEQ_RAPIDES if args.quick else SEQ_TOUTES
    jobs = construire_jobs(sequences, args.repetitions, args.seed)

    print("=" * 70)
    print("BALAYAGE DES PARAMETRES DE CONTROLE")
    print("=" * 70)
    for param, valeurs, defaut in BALAYAGES:
        print(f"  {param} : {valeurs}  (reference CTC = {defaut})")
    print(f"  condition fixe : {CONDITION[0]} / {CONDITION[2]}")
    print(f"  sequences : {', '.join(sequences)}")
    print(f"  {len(jobs)} executions, graine {args.seed}, "
          f"refroidissement {args.cooldown} s")
    print(f"  duree estimee : ~{len(jobs) * (45 + args.cooldown) / 3600:.1f} h")

    if args.dry_run:
        for j in jobs[:10]:
            etiquette = ("reference" if j["is_baseline"]
                         else f"{j['sweep_parameter']}={j['sweep_value']}")
            print(f"    {j['run_id']}  {j['sequence']:<12} {etiquette}  "
                  f"rep={j['repeat']}")
        print(f"    ... et {len(jobs) - 10} autres")
        print("\nDry run : rien n'a ete lance.")
        return 0

    if args.tmc2_root is None or args.dataset_root is None:
        ap.error("--tmc2-root et --dataset-root sont requis")

    tmc2 = args.tmc2_root.resolve()
    build_dir = tmc2 / "build"
    if not build_dir.is_dir():
        sys.exit(f"Repertoire de build introuvable : {build_dir}")

    # Un TMC2 sans sondes tournerait 4 h pour des colonnes vides.
    v2.verifier_instrumentation(tmc2)

    # Calibration : regle le seuil de fiabilite sur le cout REEL de
    # la lecture RAPL (direct ~ms vs sudo cat ~0,9 J).
    v2.calibrer_mesure(args.rapl_root)

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    plan_csv = out / "sweep_plan.csv"
    stage_csv = out / "tmc2_stage_energy.csv"
    results_csv = out / "tmc2_paper_results.csv"
    logs = out / "logs"
    bitstreams = out / "bitstreams"

    ecrire_plan(jobs, plan_csv)
    print(f"\nPlan ecrit -> {plan_csv}")

    print("\nPrechauffe (ignoree des resultats)...")
    chauffe = dict(jobs[0])
    v2.run_one(
        build_dir=build_dir, dataset_root=args.dataset_root.resolve(),
        sequence=chauffe["sequence"], case_name=chauffe["case"],
        rate_point=chauffe["rate_point"], frame=v2.SEQUENCES[chauffe["sequence"]]["frame"],
        run_id="WARMUP", output_dir=bitstreams, log_dir=logs,
        compute_metrics=False, rapl_root=args.rapl_root,
        time_binary=args.time_binary.resolve(),
        stage_csv_path=out / "warmup_discard.csv",
        extra_params=extra_params_de(chauffe),
    )
    (out / "warmup_discard.csv").unlink(missing_ok=True)

    for i, job in enumerate(jobs, start=1):
        etiquette = ("reference CTC" if job["is_baseline"]
                     else f"{job['sweep_parameter']}={job['sweep_value']}")
        print(f"\n[{i}/{len(jobs)}] {job['run_id']} | {job['sequence']} | "
              f"{etiquette} | rep={job['repeat']}")

        row = v2.run_one(
            build_dir=build_dir, dataset_root=args.dataset_root.resolve(),
            sequence=job["sequence"], case_name=job["case"],
            rate_point=job["rate_point"],
            frame=v2.SEQUENCES[job["sequence"]]["frame"],
            run_id=job["run_id"], output_dir=bitstreams, log_dir=logs,
            compute_metrics=True, rapl_root=args.rapl_root,
            time_binary=args.time_binary.resolve(),
            stage_csv_path=stage_csv,
            extra_params=extra_params_de(job),
        )

        # Le resultat porte le parametre balaye : indispensable pour
        # l'analyse, et le CSV reste autoportant.
        row["sweep_parameter"] = job["sweep_parameter"]
        row["sweep_value"] = job["sweep_value"]
        v2.append_csv(results_csv, row,
                      v2.RESULT_FIELDS + ["sweep_parameter", "sweep_value"])

        job["status"] = row.get("status", "unknown")
        # Sauvegarde immediate : ce qui est mesure est sur le disque.
        try:
            ecrire_plan(jobs, plan_csv)
        except OSError as e:
            print(f"    [WARN] sauvegarde du plan impossible : {e}")

        print(f"  Status: {job['status']}")
        if i < len(jobs):
            print(f"  Refroidissement {args.cooldown} s...")
            time.sleep(args.cooldown)

    print("\nTermine.")
    print(f"  mesures etapes -> {stage_csv}")
    print(f"  resultats      -> {results_csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
