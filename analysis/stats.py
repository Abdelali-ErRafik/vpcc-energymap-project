#!/usr/bin/env python3
"""Statistiques par etape — tache B3.

    python analysis/stats.py
    python analysis/stats.py --platform fedora
    python analysis/stats.py --out results/summary.csv

Produit, par (plateforme x etape) : n, moyenne, mediane, ecart-type,
intervalle de confiance a 95 %, et part du temps total.

LE PIEGE A EVITER
-----------------
Le pipeline TMC2 traite une etape sur les 32 frames d'un GOF, puis passe
a la suivante. Les GOF d'une meme execution ne sont donc PAS des
repetitions independantes : ils partagent la meme machine, la meme
configuration, le meme etat thermique.

Agreger d'abord par execution, puis calculer l'incertitude ENTRE
executions. Traiter chaque GOF comme une observation independante
gonflerait artificiellement n et retrecirait faussement les intervalles.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import STAGES, DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402


def load(stage_path, meta_path):
    stages = pd.read_csv(stage_path)
    meta = pd.read_csv(meta_path) if Path(meta_path).exists() else None
    for col in ("wall_ms", "user_ms", "energy_j"):
        if col in stages.columns:
            stages[col] = pd.to_numeric(stages[col], errors="coerce")
    return stages, meta


def per_run_totals(df, metric):
    """Somme le metrique sur tous les GOF d'une execution.

    C'est l'unite d'observation correcte : une execution = une mesure
    independante.
    """
    return (df.groupby(["run_id", "platform", "stage"], as_index=False)[metric]
              .sum(min_count=1))


def ci95(values):
    """Intervalle de confiance a 95 % sur la moyenne (intervalle de Student).

    Retourne (demi-largeur, methode). Avec n < 2 l'incertitude n'est pas
    estimable — on retourne NaN plutot qu'un zero trompeur.
    """
    v = np.asarray([x for x in values if np.isfinite(x)], dtype=float)
    n = len(v)
    if n < 2:
        return float("nan"), "n<2"
    sem = sps.sem(v)
    if not np.isfinite(sem) or sem == 0:
        return 0.0, "t"
    half = sem * sps.t.ppf(0.975, n - 1)
    return float(half), "t"


def summarise(stages, metric="wall_ms"):
    rows = []
    totals = per_run_totals(stages, metric)

    for platform, pgrp in totals.groupby("platform"):
        # Temps total par execution, pour calculer des parts coherentes.
        run_total = pgrp.groupby("run_id")[metric].sum()

        for stage in STAGES:
            sgrp = pgrp[pgrp["stage"] == stage]
            vals = sgrp[metric].dropna().tolist()
            if not vals:
                continue

            half, method = ci95(vals)
            mean = float(np.mean(vals))

            # Part du total : calculee par execution puis moyennee, ce qui
            # evite qu'une execution longue domine le ratio.
            shares = []
            for _, r in sgrp.iterrows():
                tot = run_total.get(r["run_id"], np.nan)
                if np.isfinite(tot) and tot > 0 and np.isfinite(r[metric]):
                    shares.append(r[metric] / tot)
            share_mean = float(np.mean(shares)) * 100 if shares else float("nan")

            rows.append({
                "platform": platform,
                "stage": stage,
                "n_runs": len(vals),
                "mean": round(mean, 1),
                "median": round(float(np.median(vals)), 1),
                "std": round(float(np.std(vals, ddof=1)), 1) if len(vals) > 1 else float("nan"),
                "ci95_half": round(half, 1) if np.isfinite(half) else float("nan"),
                "ci95_method": method,
                "share_pct": round(share_mean, 1),
            })

    out = pd.DataFrame(rows)
    if not out.empty:
        out = out.sort_values(["platform", "mean"], ascending=[True, False])
    return out


def bottleneck_ranking(summary, unit="ms"):
    """Classement des etapes par cout, par plateforme.

    Signale quand deux etapes voisines ont des intervalles qui se
    chevauchent : leur ordre n'est alors pas etabli par les donnees.
    """
    lines = []
    for platform, grp in summary.groupby("platform"):
        grp = grp.sort_values("mean", ascending=False).reset_index(drop=True)
        lines.append(f"\n  {platform.upper()}")
        for i, r in grp.iterrows():
            ci = f" +/- {r['ci95_half']:.0f}" if np.isfinite(r["ci95_half"]) else ""
            lines.append(f"    {i+1}. {r['stage']:<18} {r['mean']:>10.0f} {unit}{ci}"
                         f"   ({r['share_pct']:.1f} %)   n={r['n_runs']}")
            if i + 1 < len(grp):
                nxt = grp.iloc[i + 1]
                if np.isfinite(r["ci95_half"]) and np.isfinite(nxt["ci95_half"]):
                    if r["mean"] - r["ci95_half"] < nxt["mean"] + nxt["ci95_half"]:
                        lines.append(f"       ^ intervalles chevauchants avec "
                                     f"{nxt['stage']} : ordre non etabli")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--metric", default="wall_ms", choices=["wall_ms", "user_ms", "energy_j"])
    ap.add_argument("--platform", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    stages, _ = load(args.stages, args.metadata)
    if args.platform:
        stages = stages[stages["platform"] == args.platform]

    if args.metric == "energy_j":
        before = len(stages)
        stages = stages[stages["energy_j"].notna()]
        print(f"Energie : {len(stages)}/{before} ligne(s) avec une mesure. "
              f"Les cellules vides sont EXCLUES, jamais traitees comme zero.\n")
        if stages.empty:
            print("Aucune mesure d'energie disponible.")
            return

    summary = summarise(stages, args.metric)
    if summary.empty:
        print("Aucune donnee exploitable.")
        return

    print(f"RESUME PAR ETAPE  —  metrique : {args.metric}")
    print("=" * 78)
    print(summary.to_string(index=False))
    print()
    print("CLASSEMENT DES GOULOTS")
    print("=" * 78)
    print(bottleneck_ranking(summary, "J" if args.metric == "energy_j" else "ms"))
    print()
    print("n_runs = nombre d'EXECUTIONS, pas de GOF : les GOF d'une meme execution")
    print("ne sont pas des repetitions independantes.")

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        summary.to_csv(args.out, index=False)
        print(f"\nEcrit -> {args.out}")


if __name__ == "__main__":
    main()
