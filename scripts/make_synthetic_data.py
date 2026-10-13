#!/usr/bin/env python3
"""Génère des mesures synthétiques pour développer l'analyse sans attendre
les vraies exécutions (tâches B2–B4, dès le jour 1).

    python scripts/make_synthetic_data.py                 # données propres
    python scripts/make_synthetic_data.py --broken        # avec erreurs connues
    python scripts/make_synthetic_data.py --out data/raw  # destination

Les proportions entre étapes sont des HYPOTHÈSES de travail, pas des
mesures. Elles servent uniquement à vérifier que la chaîne d'analyse
fonctionne. Ne jamais les présenter comme des résultats.
"""

import argparse
import random
from pathlib import Path

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
from schema import STAGES  # noqa: E402

# Part du temps total par étape — hypothèse de travail uniquement.
SHARE = {
    "patch_generation": 0.30,
    "packing":          0.06,
    "occupancy":        0.04,
    "geometry_image":   0.11,
    "attribute_image":  0.13,
    "video_encoding":   0.31,
    "reconstruction":   0.05,
}
# Puissance moyenne indicative par étape (W), pour fabriquer des joules
# cohérents avec les durées sur la plateforme qui mesure l'énergie.
POWER_W = {
    "patch_generation": 11.0, "packing": 6.0, "occupancy": 7.0,
    "geometry_image": 12.0, "attribute_image": 12.5,
    "video_encoding": 15.0, "reconstruction": 7.5,
}

SEQUENCES = ["loot", "longdress", "soldier", "redandblack"]


def build(rng, broken=False):
    stage_rows, meta_rows = [], []

    plan = []
    for seq in SEQUENCES:
        for threads in (1, 4):
            for rep in range(1, 4):
                plan.append(("fedora", seq, threads, rep))
    for seq in SEQUENCES[:2]:
        for rep in range(1, 3):
            plan.append(("windows", seq, 4, rep))

    # Ordre randomisé, comme le protocole l'exige.
    order = list(range(len(plan)))
    rng.shuffle(order)

    for position, plan_i in enumerate(order):
        platform, seq, threads, rep = plan[plan_i]
        prefix = "R" if platform == "fedora" else "W"
        run_id = f"{prefix}{plan_i + 1:03d}"
        frame_count = 16 if platform == "fedora" else 8

        # La machine Windows est plus lente ; la variabilité est plus forte
        # sur un châssis 15 W qui throttle.
        base_ms = 95_000 if platform == "fedora" else 290_000
        jitter = 0.04 if platform == "fedora" else 0.11
        run_total = base_ms * (frame_count / 16) * rng.uniform(1 - jitter, 1 + jitter)
        run_total *= 1.0 if threads == 4 else 2.3

        for stage in STAGES:
            wall = run_total * SHARE[stage] * rng.uniform(0.93, 1.07)
            user = wall * (threads * rng.uniform(0.72, 0.95) if threads > 1 else 1.0)

            if platform == "fedora":
                energy = f"{wall / 1000.0 * POWER_W[stage]:.1f}"
                domain = "pkg"
            else:
                # Pas de mesure d'énergie possible sous Windows : cellules VIDES.
                energy, domain = "", ""

            stage_rows.append({
                "run_id": run_id, "platform": platform, "gof_id": 0, "stage": stage,
                "wall_ms": f"{wall:.1f}", "user_ms": f"{user:.1f}",
                "energy_j": energy, "energy_domain": domain,
            })

        meta_rows.append({
            "run_id": run_id, "platform": platform, "sequence": seq,
            "config_id": "ctc-r3-ai", "frame_count": frame_count, "gof_size": 32,
            "threads": threads, "repeat": rep, "run_index": position, "seed": 20261013,
            "tmc2_commit": "d47e6ce8",
            "compiler": "gcc-14.2" if platform == "fedora" else "msvc-19.4x",
            "cpu": "i7-placeholder" if platform == "fedora" else "i5-1145G7",
            "os": "Fedora 44" if platform == "fedora" else "Win11 26300",
            "ac_power": "yes", "notes": "" if platform == "fedora" else "frameCount reduit (15W)",
        })

    if broken:
        # Erreurs délibérées, une par contrôle du validateur.
        stage_rows.append({**stage_rows[0], "stage": "voxelisation"})        # nom hors liste
        stage_rows.append({**stage_rows[1], "energy_j": "0", "energy_domain": "pkg"})  # zéro
        stage_rows.append(dict(stage_rows[2]))                                # doublon exact
        stage_rows.append({**stage_rows[3], "wall_ms": "-5"})                 # durée négative
        stage_rows.append({**stage_rows[4], "run_id": "ZZZ999"})              # run inconnu
        stage_rows.append({**stage_rows[5], "energy_j": "42.0", "energy_domain": ""})  # domaine absent

    return stage_rows, meta_rows


def write_csv(rows, path, columns):
    import csv
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(columns), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"  écrit {len(rows):4d} ligne(s) -> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--broken", action="store_true",
                    help="injecte des erreurs connues pour tester le validateur")
    ap.add_argument("--seed", type=int, default=20261013)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    stage_rows, meta_rows = build(rng, broken=args.broken)

    out = Path(args.out)
    sfx = "_broken" if args.broken else ""
    write_csv(stage_rows, out / f"stage_measurements{sfx}.csv",
              ["run_id", "platform", "gof_id", "stage", "wall_ms", "user_ms",
               "energy_j", "energy_domain"])
    write_csv(meta_rows, out / f"run_metadata{sfx}.csv",
              ["run_id", "platform", "sequence", "config_id", "frame_count", "gof_size",
               "threads", "repeat", "run_index", "seed", "tmc2_commit", "compiler",
               "cpu", "os", "ac_power", "notes"])
    print("\nDonnées SYNTHÉTIQUES — pour tester la chaîne, jamais à présenter comme résultats.")


if __name__ == "__main__":
    main()
