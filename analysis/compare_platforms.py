#!/usr/bin/env python3
"""Comparaison Fedora vs Windows — la contribution 2-plateformes.

    python analysis/compare_platforms.py
    python analysis/compare_platforms.py --out results/platform_comparison.csv

LA QUESTION POSEE
-----------------
Le classement des goulots est-il le meme sur les deux plateformes, ou
depend-il de la machine ?

C'est la seule question que ces donnees peuvent trancher. Ce script
refuse volontairement de repondre a d'autres.

CE QUI SE COMPARE
-----------------
  - les PARTS relatives (% du temps total par etape)
  - le CLASSEMENT des goulots
  - la stabilite de ce classement

CE QUI NE SE COMPARE PAS
------------------------
  - les temps ABSOLUS : une machine est plus rapide que l'autre, cela
    ne dit rien du codec
  - l'ENERGIE : mesuree sur Fedora seulement ; les cellules vides des
    executions Windows ne sont pas des zeros
  - l'ORIGINE d'un ecart : OS, CPU et compilateur varient ENSEMBLE.
    Trois variables confondues, deux plateformes — aucune ne peut etre
    isolee. A ecrire tel quel dans les menaces a la validite.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import STAGES, DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402
from stats import load, summarise  # noqa: E402


def spearman_rank_agreement(rank_a, rank_b):
    """Correlation de rang entre deux classements d'etapes.

    1.0 = classements identiques ; 0 = aucun lien ; -1 = inverses.
    """
    common = [s for s in rank_a if s in rank_b]
    if len(common) < 3:
        return float("nan")
    a = [rank_a.index(s) for s in common]
    b = [rank_b.index(s) for s in common]
    n = len(common)
    d2 = sum((x - y) ** 2 for x, y in zip(a, b))
    return 1 - (6 * d2) / (n * (n * n - 1))


def compare(stages):
    plats = sorted(stages["platform"].unique())
    if len(plats) < 2:
        print(f"Une seule plateforme presente ({plats}). Comparaison impossible.")
        return None

    summary = summarise(stages, "wall_ms")
    rows = []
    ranks = {}

    for p in plats:
        g = summary[summary["platform"] == p].sort_values("mean", ascending=False)
        ranks[p] = list(g["stage"])

    for stage in STAGES:
        row = {"stage": stage}
        for p in plats:
            sub = summary[(summary["platform"] == p) & (summary["stage"] == stage)]
            if sub.empty:
                row[f"share_{p}"] = np.nan
                row[f"rank_{p}"] = np.nan
                row[f"n_{p}"] = 0
            else:
                row[f"share_{p}"] = float(sub["share_pct"].iloc[0])
                row[f"rank_{p}"] = ranks[p].index(stage) + 1
                row[f"n_{p}"] = int(sub["n_runs"].iloc[0])
        if len(plats) >= 2:
            a, b = row.get(f"share_{plats[0]}"), row.get(f"share_{plats[1]}")
            row["share_delta_pp"] = (round(b - a, 2)
                                     if np.isfinite(a) and np.isfinite(b) else np.nan)
        rows.append(row)

    return pd.DataFrame(rows), ranks, plats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stages, _ = load(args.stages, args.metadata)
    result = compare(stages)
    if result is None:
        return 1
    table, ranks, plats = result

    print("COMPARAISON DE PLATEFORMES — parts du temps total")
    print("=" * 74)
    print(table.to_string(index=False))

    print()
    print("CLASSEMENT DES GOULOTS")
    print("=" * 74)
    for p in plats:
        print(f"\n  {p.upper()}")
        for i, s in enumerate(ranks[p], 1):
            print(f"    {i}. {s}")

    rho = spearman_rank_agreement(ranks[plats[0]], ranks[plats[1]])
    print()
    print("ACCORD ENTRE CLASSEMENTS")
    print("=" * 74)
    print(f"  Correlation de rang (Spearman) : {rho:.3f}")
    if np.isfinite(rho):
        if rho >= 0.9:
            print("  Les deux plateformes donnent essentiellement le MEME classement.")
            print("  Le classement des goulots semble robuste au changement de machine.")
        elif rho >= 0.6:
            print("  Classements proches mais pas identiques : examiner les etapes")
            print("  dont le rang differe.")
        else:
            print("  Les classements DIVERGENT : le goulot depend de la plateforme.")
            print("  C'est un resultat en soi, a rapporter tel quel.")

    # Les ecarts de parts ne sont interpretables que s'ils depassent
    # l'incertitude ; sans IC sur les parts on se contente de signaler
    # les plus grands, sans conclure.
    big = table.reindex(table["share_delta_pp"].abs().sort_values(ascending=False).index)
    big = big[big["share_delta_pp"].notna()].head(3)
    if not big.empty:
        print()
        print("  Plus grands ecarts de part (points de pourcentage) :")
        for _, r in big.iterrows():
            print(f"    {r['stage']:<18} {r['share_delta_pp']:+.1f} pp")
        print("  Sans intervalle de confiance sur les parts, ces ecarts sont")
        print("  indicatifs : ne pas conclure a un effet sans le quantifier.")

    print()
    print("LIMITE STRUCTURELLE — a reprendre dans les menaces a la validite")
    print("=" * 74)
    print("  Les deux plateformes different simultanement par le systeme")
    print("  d'exploitation, le processeur et le compilateur. Un ecart observe")
    print("  ne peut etre attribue a aucun des trois isolement. Cette comparaison")
    print("  teste la STABILITE du classement, pas l'effet du systeme d'exploitation.")
    print()
    print("  L'energie n'est mesuree que sur Fedora : la comparaison energetique")
    print("  est hors de portee de ce dispositif.")

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(args.out, index=False)
        print(f"\nEcrit -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
