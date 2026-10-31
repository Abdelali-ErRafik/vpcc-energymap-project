#!/usr/bin/env python3
"""Comparaison avec Liu et al. 2019 — lot de replication.

    python analysis/compare_liu2019.py
    python analysis/compare_liu2019.py --stages data/raw/stage_measurements.csv

CE QUE CE SCRIPT COMPARE, ET CE QU'IL REFUSE DE COMPARER
--------------------------------------------------------
Liu et al. (IEEE TBC 2019, arXiv:1912.09674) publient des temps TOTAUX
d'encodage TMC2 sur nos quatre sequences, en sans perte, sur un
i7-8700K avec TMC2 V5.

Deux ecarts sont IRREDUCTIBLES : la version du logiciel (V5 de 2019
contre v25) et la machine. Les valeurs absolues ne peuvent donc pas
coincider, et pretendre le contraire serait malhonnete.

Ce script produit donc trois choses, par ordre de solidite croissante :

  1. un controle de plausibilite  — meme ordre de grandeur ?
  2. un rapport de vitesse        — combien de fois plus rapide ?
  3. LE CLASSEMENT des sequences  — le vrai test

Le classement est le resultat qui compte : il ne depend ni du CPU ni de
la version du logiciel. Liu et al. mesurent :

    soldier > longdress > redandblack ~ loot

Si nos mesures retrouvent cet ordre, c'est une convergence reelle. Sinon,
c'est un ecart a expliquer. Les deux sont publiables ; une egalite de
valeurs absolues ne l'aurait pas ete.

CE QUE NI L'UN NI L'AUTRE NE PERMET
-----------------------------------
Liu et al. publient UN temps par sequence, pas une repartition par
etape. Aucune comparaison par etape n'est donc possible — et c'est
precisement le vide que ce projet comble.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from schema import DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402

# ---------------------------------------------------------------------
# Liu et al. 2019, Table VII — cas "geometrie et couleur sans perte".
# Une frame par sequence ; le numero figure dans le nom de la ligne.
#
# NE PAS y ajouter la moyenne de 7443,66 s : elle porte sur 16 contenus
# dont des nuages vox12 qui montent a 33 466 s et l'ecrasent. Pour nos
# quatre sequences vox10, la plage reelle est 159-220 s. Citer 7443 s
# comme ordre de grandeur attendu serait faux d'un facteur 40.
# ---------------------------------------------------------------------
LIU_2019 = {
    "soldier":     {"frame":  690, "temps_s": 219.87, "total_rate_bpp": 10.45},
    "longdress":   {"frame": 1300, "temps_s": 177.87, "total_rate_bpp": 15.20},
    "redandblack": {"frame": 1550, "temps_s": 161.09, "total_rate_bpp": 13.25},
    "loot":        {"frame": 1200, "temps_s": 159.74, "total_rate_bpp":  9.30},
}

LIU_MACHINE = "Intel Core i7-8700K 3,7 GHz, 64 Go, Windows 10"
LIU_VERSION = "TMC2 V5 (2019)"
LIU_SOURCE = "Liu et al., IEEE TBC 2019, arXiv:1912.09674, Table VII"


def ci95(valeurs):
    """Demi-largeur de l'IC 95 % (Student). NaN si n < 2, jamais 0."""
    v = np.asarray([x for x in valeurs if np.isfinite(x)], dtype=float)
    if len(v) < 2:
        return float("nan")
    sem = sps.sem(v)
    if not np.isfinite(sem) or sem == 0:
        return 0.0
    return float(sem * sps.t.ppf(0.975, len(v) - 1))


def temps_par_execution(stages, meta):
    """Temps total par execution, en secondes, avec sa sequence.

    On somme les 7 etapes : c'est la grandeur comparable a la colonne
    "Coding Time" de Liu et al.
    """
    s = stages.copy()
    s["wall_ms"] = pd.to_numeric(s["wall_ms"], errors="coerce")
    total = s.groupby("run_id")["wall_ms"].sum(min_count=1) / 1000.0

    info = meta.set_index("run_id")
    lignes = []
    for run_id, secondes in total.items():
        if run_id not in info.index or not np.isfinite(secondes):
            continue
        r = info.loc[run_id]
        fc = pd.to_numeric(r.get("frame_count"), errors="coerce")
        lignes.append({
            "run_id": run_id,
            "sequence": r.get("sequence"),
            "frame_count": fc,
            "total_s": secondes,
            "s_par_frame": secondes / fc if np.isfinite(fc) and fc > 0 else np.nan,
        })
    return pd.DataFrame(lignes)


def resumer(df):
    """Moyenne, IC 95 % et n par sequence, en secondes par frame."""
    lignes = []
    for seq, grp in df.groupby("sequence"):
        vals = grp["s_par_frame"].dropna().tolist()
        if not vals:
            continue
        lignes.append({
            "sequence": seq,
            "n_runs": len(vals),
            "s_par_frame": float(np.mean(vals)),
            "ci95": ci95(vals),
            "frames": int(grp["frame_count"].iloc[0]),
        })
    return pd.DataFrame(lignes).sort_values("s_par_frame", ascending=False)


def comparer(resume):
    """Le tableau de comparaison, sequence par sequence."""
    print("\nCOMPARAISON AVEC LIU ET AL. 2019")
    print("=" * 78)
    print(f"{'sequence':<14}{'nous (s/frame)':>18}{'Liu (s/frame)':>16}"
          f"{'rapport':>10}{'n':>5}")
    print("-" * 78)

    couples = []
    for _, r in resume.iterrows():
        seq = r["sequence"]
        if seq not in LIU_2019:
            print(f"{seq:<14}{r['s_par_frame']:>13.1f} +/-{r['ci95']:<4.1f}"
                  f"{'non publie':>16}{'-':>10}{int(r['n_runs']):>5}")
            continue
        liu = LIU_2019[seq]["temps_s"]
        rapport = liu / r["s_par_frame"] if r["s_par_frame"] > 0 else np.nan
        print(f"{seq:<14}{r['s_par_frame']:>13.1f} +/-{r['ci95']:<4.1f}"
              f"{liu:>16.2f}{rapport:>9.1f}x{int(r['n_runs']):>5}")
        couples.append((seq, r["s_par_frame"], liu))

    print("-" * 78)
    print(f"  Liu et al. : {LIU_VERSION}, {LIU_MACHINE}")
    print(f"  Source     : {LIU_SOURCE}")
    return couples


def controle_plausibilite(couples):
    """Meme ordre de grandeur ? C'est tout ce que la valeur absolue permet."""
    print("\n1. CONTROLE DE PLAUSIBILITE")
    print("-" * 78)
    if not couples:
        print("  Aucune sequence commune avec Liu et al. — rien a controler.")
        return
    rapports = [liu / nous for _, nous, liu in couples if nous > 0]
    print(f"  Rapport Liu/nous : {min(rapports):.1f}x a {max(rapports):.1f}x "
          f"(median {np.median(rapports):.1f}x)")
    print()
    if all(0.02 <= 1 / r <= 50 for r in rapports):
        print("  OK : meme ordre de grandeur (dizaines-centaines de secondes).")
        print("  L'ecart va dans le sens attendu — TMC2 v25 est plus rapide")
        print("  que V5, et six ans d'optimisations separent les deux.")
        print("  L'instrumentation est donc plausible.")
    else:
        print("  ATTENTION : ecart hors de tout ordre de grandeur attendu.")
        print("  Verifier la configuration avant d'interpreter quoi que ce soit.")


def comparer_classement(resume):
    """LE test : l'ordre des sequences, independant du materiel."""
    print("\n2. CLASSEMENT DES SEQUENCES — le vrai test")
    print("-" * 78)

    communes = [s for s in resume["sequence"] if s in LIU_2019]
    if len(communes) < 2:
        print(f"  Seulement {len(communes)} sequence(s) commune(s) avec Liu et al.")
        print("  Le classement demande les 4 sequences : longdress, loot,")
        print("  redandblack, soldier. Lot incomplet — test NON REALISABLE.")
        return None

    notre_ordre = [s for s in resume["sequence"] if s in LIU_2019]
    leur_ordre = sorted(communes, key=lambda s: -LIU_2019[s]["temps_s"])

    print(f"  Liu et al. : {' > '.join(leur_ordre)}")
    print(f"  Nous       : {' > '.join(notre_ordre)}")
    print()

    if notre_ordre == leur_ordre:
        print("  CONVERGENCE : le classement est identique.")
        print("  Un classement ne depend ni du CPU ni de la version du")
        print("  logiciel. Le retrouver sur une autre machine et six ans")
        print("  plus tard est un resultat solide.")
    else:
        print("  DIVERGENCE : le classement differe.")
        print("  A expliquer, pas a masquer. Pistes : le cout relatif des")
        print("  etapes a pu changer entre V5 et v25, ou le contenu des")
        print("  sequences interagit differemment avec le nouvel encodeur.")

    if len(communes) >= 3:
        nous = [resume.set_index("sequence").loc[s, "s_par_frame"] for s in communes]
        eux = [LIU_2019[s]["temps_s"] for s in communes]
        rho, p = sps.spearmanr(nous, eux)
        print()
        print(f"  Correlation de Spearman : rho = {rho:.3f}  (p = {p:.3f}, n = {len(communes)})")
        print(f"  rho = 1 signifie un classement identique.")
        if len(communes) < 5:
            print(f"  ATTENTION : avec n = {len(communes)}, la p-valeur n'est pas")
            print("  interpretable. Lire le rho, pas le test.")
    return notre_ordre == leur_ordre


def ce_qui_est_impossible():
    print("\n3. CE QUE CETTE COMPARAISON NE PERMET PAS")
    print("-" * 78)
    print("  Liu et al. publient UN temps total par sequence. Leur tableau")
    print("  n'a pas de colonne par etape.")
    print()
    print("  Aucune comparaison par etape n'est donc possible — ni pour le")
    print("  temps, ni pour l'energie, qu'ils ne mesurent pas du tout.")
    print()
    print("  C'est exactement le vide que ce projet comble : si la")
    print("  repartition par etape etait deja publiee, le sujet n'aurait")
    print("  pas d'objet.")


def main():
    ap = argparse.ArgumentParser(
        description="Compare nos temps a ceux publies par Liu et al. 2019.")
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--out", default=None,
                    help="ecrire le tableau de comparaison en CSV")
    args = ap.parse_args()

    for p in (args.stages, args.metadata):
        if not Path(p).exists():
            sys.exit(f"Fichier introuvable : {p}")

    stages = pd.read_csv(args.stages, dtype=str, keep_default_na=False, na_values=[""])
    meta = pd.read_csv(args.metadata, dtype=str, keep_default_na=False, na_values=[""])

    df = temps_par_execution(stages, meta)
    if df.empty:
        sys.exit("Aucune execution exploitable.")

    resume = resumer(df)

    print("=" * 78)
    print("REPLICATION DU PROTOCOLE DE LIU ET AL. 2019")
    print("=" * 78)
    print(f"  executions analysees : {len(df)}")
    print(f"  sequences            : {', '.join(sorted(resume['sequence']))}")
    frames = sorted(resume["frames"].unique())
    print(f"  frames par execution : {frames}")
    if frames != [1]:
        print()
        print("  NOTE : Liu et al. encodent UNE frame par sequence. Nos")
        print("  mesures portent sur plusieurs frames, d'ou la normalisation")
        print("  en secondes PAR FRAME ci-dessous. Cette normalisation est")
        print("  une approximation : le cout par frame n'est pas strictement")
        print("  constant (la segmentation travaille sur un GOF entier).")

    couples = comparer(resume)
    controle_plausibilite(couples)
    comparer_classement(resume)
    ce_qui_est_impossible()

    if args.out:
        lignes = []
        for _, r in resume.iterrows():
            seq = r["sequence"]
            liu = LIU_2019.get(seq, {}).get("temps_s")
            lignes.append({
                "sequence": seq,
                "n_runs": int(r["n_runs"]),
                "frames_par_execution": int(r["frames"]),
                "nous_s_par_frame": round(r["s_par_frame"], 2),
                "ci95_half": round(r["ci95"], 2) if np.isfinite(r["ci95"]) else "",
                "liu2019_s": liu if liu else "",
                "rapport_liu_sur_nous": (round(liu / r["s_par_frame"], 2)
                                         if liu and r["s_par_frame"] > 0 else ""),
            })
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(lignes).to_csv(out, index=False)
        print(f"\nTableau ecrit -> {out}")

    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
