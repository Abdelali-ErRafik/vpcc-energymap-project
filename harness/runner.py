#!/usr/bin/env python3
"""Plan d'experiences randomise — taches A5 et B5.

    python harness/runner.py --plan                 # genere le plan
    python harness/runner.py --plan --seed 20261013
    python harness/runner.py --show data/run_plan.csv

Ce module ne lance pas les encodages : il produit l'ORDRE dans lequel
les lancer, et c'est le point essentiel.

POURQUOI L'ORDRE EST RANDOMISE
------------------------------
Un processeur qui chauffe ralentit au fil d'une session. Si on execute
toutes les mesures de la configuration A, puis toutes celles de B, la
derive thermique se confond avec l'effet de la configuration.

Sur un chassis 15 W, une simulation de ralentissement progressif de
25 % sans AUCUNE difference reelle entre A et B produit :

    n par config    ordre groupe        ordre randomise
    5               50 % de faux pos.   1,3 %
    10              84 %                1,6 %
    15              95 %                1,2 %

Le taux d'erreur AUGMENTE avec le nombre de mesures : c'est la
signature d'un biais, pas d'un bruit. Plus on mesure, plus on est
confiant dans une difference qui n'existe pas.

La graine est consignee dans le plan pour que l'ordre soit
reproductible.
"""

import argparse
import csv
import random
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Facteurs du plan principal. A ajuster apres le pilote, quand la duree
# reelle d'une execution sera connue (surtout pas avant).
SEQUENCES = ["loot", "longdress", "soldier", "redandblack"]
CONDITIONS = ["ctc-r3-ai", "ctc-r3-ra"]   # all-intra vs random-access
THREADS = [1, 4]
REPEATS = 5

COOLDOWN_S = 120   # entre deux executions, pour repartir du meme etat thermique


def build_plan(seed, sequences, conditions, threads, repeats, platform):
    cells = [(s, c, t, r)
             for s in sequences
             for c in conditions
             for t in threads
             for r in range(1, repeats + 1)]

    rng = random.Random(seed)
    # UN SEUL melange sur le lot entier, pas un melange par configuration :
    # melanger a l'interieur de chaque groupe laisserait les groupes en bloc.
    rng.shuffle(cells)

    rows = []
    for i, (seq, cond, thr, rep) in enumerate(cells):
        rows.append({
            "run_index": i,
            "run_id": f"{'R' if platform == 'fedora' else 'W'}{i+1:03d}",
            "platform": platform,
            "sequence": seq,
            "config_id": cond,
            "threads": thr,
            "repeat": rep,
            "seed": seed,
            "status": "pending",
        })
    return rows


def check_interleaving(rows):
    """Verifie que le melange a bien casse les blocs de configuration."""
    sig = [f"{r['sequence']}|{r['config_id']}|{r['threads']}" for r in rows]
    switches = sum(1 for a, b in zip(sig, sig[1:]) if a != b)
    distinct = len(set(sig))
    worst = distinct - 1          # un ordre parfaitement groupe
    best = len(sig) - 1           # alternance a chaque execution
    return switches, worst, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true", help="generer un plan randomise")
    ap.add_argument("--show", metavar="FICHIER", help="afficher un plan existant")
    ap.add_argument("--seed", type=int, default=20261013)
    # Comparaison 2-plateformes abandonnee le 24/10 (RAPL bloque sur Windows
    # sans droits admin) -- une seule plateforme desormais, voir schema.PLATFORMS.
    ap.add_argument("--platform", default="fedora", choices=["fedora"])
    ap.add_argument("--repeats", type=int, default=REPEATS)
    ap.add_argument("--sequences", nargs="+", default=SEQUENCES,
                    help="ex. --sequences longdress (defaut : les 4 sequences)")
    ap.add_argument("--conditions", nargs="+", default=CONDITIONS,
                    help="ex. --conditions ctc-r3-ai")
    ap.add_argument("--threads", nargs="+", type=int, default=THREADS)
    ap.add_argument("--out", default="data/run_plan.csv")
    args = ap.parse_args()

    if args.show:
        rows = list(csv.DictReader(open(args.show, encoding="utf-8")))
        print(f"{len(rows)} execution(s) dans {args.show}\n")
        for r in rows[:15]:
            print(f"  [{r['run_index']:>3}] {r['run_id']:<6} {r['sequence']:<12} "
                  f"{r['config_id']:<12} threads={r['threads']} rep={r['repeat']}")
        if len(rows) > 15:
            print(f"  ... et {len(rows)-15} de plus")
        return 0

    if not args.plan:
        ap.print_help()
        return 1

    seqs = args.sequences
    conds = args.conditions
    thr = args.threads

    rows = build_plan(args.seed, seqs, conds, thr, args.repeats, args.platform)
    switches, worst, best = check_interleaving(rows)

    print(f"Plan pour {args.platform} : {len(rows)} executions")
    print(f"  sequences   : {', '.join(seqs)}")
    print(f"  conditions  : {', '.join(conds)}")
    print(f"  threads     : {thr}")
    print(f"  repetitions : {args.repeats}")
    print(f"  graine      : {args.seed}")
    print()
    print(f"  Alternances de configuration : {switches}")
    print(f"    (ordre groupe = {worst}, alternance maximale = {best})")
    if switches <= worst:
        print("    ATTENTION : l'ordre reste groupe, le melange n'a rien casse.")
    else:
        print("    OK : les configurations alternent, la derive thermique ne se")
        print("    confondra pas avec un effet de configuration.")

    print(f"\n  Refroidissement prevu entre executions : {COOLDOWN_S} s")
    print("  Prevoir aussi une execution de prechauffe, JETEE, avant chaque")
    print("  mesure, pour que toutes partent du meme etat thermique.")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"\nEcrit -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
