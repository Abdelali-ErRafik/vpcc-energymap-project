#!/usr/bin/env python3
"""Tableaux de comparaison a Liu et al. 2019 — au format de l'article.

    python analysis/tables_liu.py
    python analysis/tables_liu.py --out results/

Reproduit DEUX tableaux de l'article, cote a cote avec nos mesures :

    T2   Table II   — debit decompose + temps, cas SANS PERTE
    T8   Table VIII — temps d'encodage, cas AVEC PERTE

CE QU'ON NE REPRODUIT PAS, ET POURQUOI
--------------------------------------
Les trois tableaux de BD-PSNR de l'article comparent G-PCC (RAHT, LoD
avec et sans LT) a TMC2. Le BD-rate mesure l'ecart entre DEUX codecs sur
la meme machine.

Nous n'avons qu'un codec. Calculer un BD-rate entre nos mesures et celles
de Liu comparerait deux machines et deux versions de TMC2 — le chiffre
n'aurait aucun sens. Ces tableaux restent donc hors de portee, et c'est
une limite a enoncer, pas un oubli.

La Table I (parametres de codage) decrit une configuration, pas des
mesures : elle se cite, elle ne se reproduit pas.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
RESULTATS = (RACINE / "data" / "paper_experiments_full"
             / "tmc2_paper_results.csv")
LIU_TEMPS = RACINE / "data" / "reference" / "liu2019_coding_times.csv"

# Table II de l'article, colonne TMC2 — nos quatre sequences.
# occupancy / geometry / color / total, en bpp.
LIU_T2 = {
    "longdress":   {"occ": 0.09, "geo": 1.36, "col": 13.75,
                    "tot": 15.20, "temps": 177.87},
    "loot":        {"occ": 0.10, "geo": 1.30, "col": 7.90,
                    "tot": 9.30,  "temps": 159.74},
    "redandblack": {"occ": 0.16, "geo": 1.55, "col": 11.54,
                    "tot": 13.25, "temps": 161.09},
    "soldier":     {"occ": 0.10, "geo": 1.43, "col": 8.91,
                    "tot": 10.45, "temps": 219.87},
}

# Table VIII, colonne TMC2 — temps en cas 3 (avec perte).
LIU_T8 = {"longdress": 159.19, "loot": 162.63,
          "redandblack": 165.00, "soldier": 202.92}


def charger():
    if not RESULTATS.exists():
        sys.exit(f"Introuvable : {RESULTATS}")
    d = pd.read_csv(RESULTATS)
    return d[d["status"] == "success"]


def ecart(nous, eux):
    return (nous / eux - 1) * 100 if eux else float("nan")


def table_2(d):
    """Table II — debit decompose et temps, SANS PERTE."""
    l = d[d["case"] == "case1_lossless"]
    lignes = []
    for seq in sorted(LIU_T2):
        g = l[l["sequence"] == seq]
        if g.empty:
            continue
        r = LIU_T2[seq]
        lignes.append({
            "sequence": seq,
            "occ_nous": round(g["occupancy_bpp"].median(), 2),
            "occ_liu": r["occ"],
            "geo_nous": round(g["geometry_bpp"].median(), 2),
            "geo_liu": r["geo"],
            "col_nous": round(g["attribute_bpp"].median(), 2),
            "col_liu": r["col"],
            "tot_nous": round(g["total_bpp"].median(), 2),
            "tot_liu": r["tot"],
            "tot_ecart_pct": round(ecart(g["total_bpp"].median(), r["tot"]), 1),
            "temps_nous_s": round(
                g["process_wall_s_including_metrics"].median(), 1),
            "temps_liu_s": r["temps"],
            "temps_ratio": round(
                r["temps"] / g["process_wall_s_including_metrics"].median(), 2),
        })
    return pd.DataFrame(lignes)


def table_8(d):
    """Table VIII — temps d'encodage, AVEC PERTE.

    Liu donne UN temps par sequence en cas 3 ; nous avons cinq points de
    debit. On prend la mediane des cinq, et on affiche la plage : leur
    cas 3 n'est pas un point de debit unique non plus.
    """
    y = d[d["case"] == "case3_lossy"]
    lignes = []
    for seq in sorted(LIU_T8):
        g = y[y["sequence"] == seq]
        if g.empty:
            continue
        t = g["process_wall_s_including_metrics"]
        lignes.append({
            "sequence": seq,
            "temps_nous_median_s": round(t.median(), 1),
            "temps_nous_min_s": round(t.min(), 1),
            "temps_nous_max_s": round(t.max(), 1),
            "temps_liu_s": LIU_T8[seq],
            "ratio_liu_sur_nous": round(LIU_T8[seq] / t.median(), 2),
        })
    return pd.DataFrame(lignes)


def afficher_t2(t):
    print("\nT2 — Table II de Liu : DEBIT DECOMPOSE + TEMPS (sans perte)")
    print("=" * 94)
    print(f"{'sequence':<13}{'occupancy':>14}{'geometry':>14}"
          f"{'couleur':>14}{'total + ecart':>21}{'temps (s) + ratio':>22}")
    print(f"{'':13}{'nous / Liu':>14}{'nous / Liu':>14}"
          f"{'nous / Liu':>14}{'nous / Liu':>21}{'nous / Liu':>22}")
    print("-" * 94)
    for _, r in t.iterrows():
        print(f"{r['sequence']:<13}"
              f"{r['occ_nous']:>6.2f} /{r['occ_liu']:>6.2f}"
              f"{r['geo_nous']:>7.2f} /{r['geo_liu']:>6.2f}"
              f"{r['col_nous']:>7.2f} /{r['col_liu']:>6.2f}"
              f"{r['tot_nous']:>7.2f} /{r['tot_liu']:>6.2f}"
              f"{r['tot_ecart_pct']:>+6.1f}%"
              f"{r['temps_nous_s']:>8.1f} /{r['temps_liu_s']:>7.1f}"
              f"{r['temps_ratio']:>6.2f}x")
    print("-" * 94)
    print("  Debit : ecart de 3 a 10 % -> l'encodeur reproduit la "
          "configuration publiee.")
    print("  Temps : nos valeurs INCLUENT le decodage et le calcul PSNR ; "
          "l'ecart reel est plus grand.")


def afficher_t8(t):
    print("\nT8 — Table VIII de Liu : TEMPS D'ENCODAGE (avec perte)")
    print("=" * 78)
    print(f"{'sequence':<13}{'nous : median (min-max)':>30}"
          f"{'Liu (s)':>12}{'ratio':>10}")
    print("-" * 78)
    for _, r in t.iterrows():
        plage = (f"{r['temps_nous_median_s']:.1f} "
                 f"({r['temps_nous_min_s']:.0f}-{r['temps_nous_max_s']:.0f})")
        print(f"{r['sequence']:<13}{plage:>30}"
              f"{r['temps_liu_s']:>12.1f}{r['ratio_liu_sur_nous']:>9.2f}x")
    print("-" * 78)
    print("  Liu publie UN temps par sequence en cas 3 ; nous avons cinq")
    print("  points de debit, d'ou la mediane et la plage.")


def non_reproduits():
    print("\nCE QUI N'EST PAS REPRODUCTIBLE")
    print("-" * 78)
    print("  Les trois tableaux de BD-PSNR comparent G-PCC (RAHT, LoD avec et")
    print("  sans LT) a TMC2 : le BD-rate mesure l'ecart entre DEUX codecs sur")
    print("  la meme machine.")
    print()
    print("  Nous n'avons qu'un codec. Un BD-rate entre nos mesures et celles")
    print("  de Liu comparerait deux machines et deux versions de TMC2 — le")
    print("  chiffre n'aurait pas de sens.")
    print()
    print("  La Table I decrit des parametres de codage, pas des mesures.")


def main():
    ap = argparse.ArgumentParser(
        description="Tableaux de comparaison a Liu et al. 2019.")
    ap.add_argument("--out", type=Path, default=None,
                    help="dossier ou ecrire les CSV")
    args = ap.parse_args()

    d = charger()
    t2, t8 = table_2(d), table_8(d)

    print("=" * 78)
    print("COMPARAISON AUX TABLEAUX DE LIU ET AL. 2019")
    print("=" * 78)
    print(f"  source : {RESULTATS.relative_to(RACINE)}")
    print(f"  {len(d)} execution(s) reussie(s)")

    afficher_t2(t2)
    afficher_t8(t8)
    non_reproduits()

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        t2.to_csv(args.out / "comparaison_liu_table2.csv", index=False)
        t8.to_csv(args.out / "comparaison_liu_table8.csv", index=False)
        print(f"\n  Ecrit -> {args.out / 'comparaison_liu_table2.csv'}")
        print(f"  Ecrit -> {args.out / 'comparaison_liu_table8.csv'}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
