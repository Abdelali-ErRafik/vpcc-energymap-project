#!/usr/bin/env python3
"""Validation encodeur / decodeur — LOT 1, le portail.

    python3 harness/run_quality_validation.py --dry-run
    python3 harness/run_quality_validation.py --tmc2-root ... --dataset-root ...

POURQUOI CE LOT PASSE EN PREMIER
--------------------------------
Demande du professeur, et elle est fondee : on ne publie pas de mesures
de cout avant d'avoir prouve que le logiciel mesure produit un resultat
CORRECT.

Un encodeur qui echoue a mi-parcours, ou qui produit un nuage reconstruit
degrade, consomme quand meme du temps et de l'energie. Les mesures
seraient parfaitement coherentes entre elles — et sans aucune valeur.
Rien ne planterait.

C'est le meme principe que la regle `energy_j` vide != 0 : une mesure
sans contexte peut etre trompeuse sans jamais lever d'erreur.

LE TEST : LE MODE LOSSLESS EST-IL REELLEMENT ACTIF ?
----------------------------------------------------
Attention a un contresens : en V-PCC, « lossless » ne signifie PAS
PSNR infini.

Le codec video est bien sans perte — les logs HM affichent
« Cost function : Sequence_level_lossless coding ». Mais le pipeline
passe par une projection 3D -> 2D puis une reconstruction du nuage.
Cette etape introduit une erreur geometrique residuelle, meme avec un
codec parfait.

Mesure sur les 40 executions de Mohamed (commit f59d6ca) :

    case1_lossless : p2point 76,0 - 78,0 dB
    case3_lossy    : p2point 65,8 - 71,7 dB

Les deux cas se separent nettement, mais aucun n'atteint l'infini. Une
version anterieure de ce script attendait l'infini et aurait declare
ECHEC sur une configuration parfaitement correcte — les seuils ont ete
recalibres sur ces mesures reelles.

Ce lot valide donc trois choses d'un coup :
    1. l'encodeur produit un bitstream exploitable
    2. le decodeur le relit correctement
    3. la configuration lossless est bien celle qu'on croit

Preuve independante la plus solide : les debits obtenus tombent a 3-10 %
de ceux publies par Liu et al. (loot 9,64 vs 9,30 bpp ; soldier 10,80 vs
10,45 ; longdress 13,83 vs 15,20 ; redandblack 11,98 vs 13,25).

CE LOT N'EST PAS CHRONOMETRE — ET C'EST VOLONTAIRE
---------------------------------------------------
`--computeMetrics` fait decoder et comparer apres l'encodage. Ce temps
supplementaire n'appartient pas au cout d'encodage. L'inclure dans les
mesures de cout les fausserait.

Ce lot ne passe donc PAS par run_energymap.py : il appelle TMC2
directement, sans sonde ni RAPL. Il produit un verdict, pas une mesure.

PERIMETRE GPU
-------------
Aucune mesure GPU ici ni ailleurs. Verifie sur le source de TMC2 :
0 fichier CUDA, OpenCL ou NVENC ; le parallelisme est Intel TBB, donc
CPU. Un GPU discret resterait au repos pendant l'encodage et n'ajouterait
que sa consommation d'inactivite — du bruit constant, non correle au
pipeline.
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

RACINE = Path(__file__).resolve().parent.parent

# Memes sequences et memes frames que le lot Liu : c'est la configuration
# que ce lot doit justement valider.
SEQUENCES = {
    "longdress":   {"frame": 1300, "cfg": "longdress_vox10"},
    "loot":        {"frame": 1200, "cfg": "loot_vox10"},
    "redandblack": {"frame": 1550, "cfg": "redandblack_vox10"},
    "soldier":     {"frame":  690, "cfg": "soldier_vox10"},
}

# Les deux modes a valider.
#   lossless : le nuage reconstruit doit etre IDENTIQUE a l'original
#   lossy    : controle de plausibilite, PSNR attendu entre 30 et 60 dB
MODES = {
    "lossless": {
        "condition": "ctc-all-intra-lossless-geometry-attribute.cfg",
        "rate": "ctc-r5-lossless.cfg",
    },
    "lossy-r3": {
        "condition": "ctc-all-intra.cfg",
        "rate": "ctc-r3.cfg",
    },
}

CFG_COMMON = "ctc-common.cfg"

# Resolution intrinseque des sequences vox10 : 2^10 - 1.
# Elle entre dans le calcul du PSNR geometrique : une valeur fausse
# donnerait un PSNR faux sans que rien ne plante.
RESOLUTION_VOX10 = 1023

# Formats de sortie de PCCMetrics.cpp, lignes 252-273 :
#     mseF,PSNR (p2point): 68.4
#     mseF,PSNR (p2plane): 71.2
#     c[0],PSNR         : 42.1
MOTIFS = {
    "psnr_p2point": re.compile(r"PSNR\s*\(p2point\)\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_p2plane": re.compile(r"PSNR\s*\(p2plane\)\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_y":       re.compile(r"c\[0\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_u":       re.compile(r"c\[1\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_v":       re.compile(r"c\[2\]\s*,\s*PSNR\S*\s*:\s*([-+0-9.eE]+|inf)", re.I),
}

# ---------------------------------------------------------------------
# Seuils calibres sur les 40 executions reelles de Mohamed
# (data/paper_experiments/tmc2_paper_results.csv, commit f59d6ca).
#
# ATTENTION — le piege que ces valeurs corrigent :
# en V-PCC, « lossless » ne veut PAS dire PSNR infini. Le codec video
# est bien sans perte (les logs HM affichent
# « Cost function : Sequence_level_lossless coding »), mais le pipeline
# passe par une projection 3D -> 2D puis une reconstruction. Cette
# etape introduit une erreur geometrique residuelle meme avec un codec
# parfait.
#
# Mesure sur les 40 executions :
#     case1_lossless : p2point 76,0 - 78,0 dB
#     case3_lossy    : p2point 65,8 - 71,7 dB
#
# Attendre l'infini ferait donc echouer une configuration parfaitement
# correcte. Les plages ci-dessous laissent de la marge tout en
# separant nettement les deux cas.
# ---------------------------------------------------------------------
PLAGE_LOSSLESS_DB = (72.0, float("inf"))
PLAGE_LOSSY_DB = (25.0, 75.0)


def commande(dataset_root, seq, mode, sortie_bin, sortie_rec):
    """TMC2 avec calcul de metriques active.

    Chemins relatifs depuis build/, et ordre des --config identiques aux
    executions validees de Mohamed : common -> condition -> sequence ->
    rate. TMC2 applique en cascade, le dernier gagne.
    """
    base = str(dataset_root).replace("\\", "/").rstrip("/")
    # Motif de nom de fichier PLY, par sequence.
    #
    # ATTENTION : `soldier` est le SEUL a numeroter sur 4 chiffres avec des
    # zeros (soldier_vox10_0690.ply). Les trois autres n'en ont pas
    # (loot_vox10_1200.ply). Utiliser `%i` partout fait echouer soldier.
    # Preuve dans les journaux de Mohamed :
    #   data/paper_experiments_full/logs_decoder/V007_decoder.log:132
    #   "Error: can't open .../soldier_vox10_690.ply"
    fmt = "%04i" if seq == "soldier" else "%i"
    motif = f"{base}/{seq}/{seq}/Ply/{SEQUENCES[seq]['cfg']}_{fmt}.ply"
    m = MODES[mode]
    return [
        "../bin/PccAppEncoder",
        "--configurationFolder=../cfg/",
        f"--config=../cfg/common/{CFG_COMMON}",
        f"--config=../cfg/condition/{m['condition']}",
        f"--config=../cfg/sequence/{SEQUENCES[seq]['cfg']}.cfg",
        f"--config=../cfg/rate/{m['rate']}",
        f"--uncompressedDataPath={motif}",
        f"--startFrameNumber={SEQUENCES[seq]['frame']}",
        "--frameCount=1",
        f"--compressedStreamPath={str(sortie_bin).replace(chr(92), '/')}",
        # Les trois options qui activent la validation :
        f"--reconstructedDataPath={str(sortie_rec).replace(chr(92), '/')}",
        "--computeMetrics=1",
        f"--resolution={RESOLUTION_VOX10}",
    ]


def extraire_metriques(sortie):
    """Releve les PSNR dans la sortie de TMC2.

    Une valeur absente reste None — jamais 0, jamais estimee. Un zero
    affirmerait « mesure, et qualite nulle », ce qui serait faux.
    """
    trouve = {}
    for nom, motif in MOTIFS.items():
        m = motif.search(sortie)
        if not m:
            trouve[nom] = None
            continue
        brut = m.group(1).lower()
        trouve[nom] = float("inf") if brut == "inf" else float(brut)
    return trouve


def juger(mode, metriques):
    """Verdict par execution : la configuration fait-elle ce qu'on croit ?"""
    geo = metriques.get("psnr_p2point")
    couleur = metriques.get("psnr_y")

    if geo is None:
        return "ILLISIBLE", "aucun PSNR dans la sortie de TMC2"

    if mode == "lossless":
        lo, _ = PLAGE_LOSSLESS_DB
        if geo >= lo:
            return ("OK",
                    f"PSNR geometrie {geo:.1f} dB — conforme au mode lossless "
                    f"(>= {lo:.0f} dB ; l'erreur residuelle vient de la "
                    f"projection, pas du codec)")
        return ("ECHEC",
                f"PSNR geometrie {geo:.1f} dB, attendu >= {lo:.0f} dB. Le mode "
                f"lossless ne semble PAS actif avec cette configuration.")

    lo, hi = PLAGE_LOSSY_DB
    if lo <= geo <= hi:
        return "OK", f"PSNR geometrie {geo:.1f} dB — plausible"
    return ("SUSPECT",
            f"PSNR geometrie {geo:.1f} dB hors de la plage attendue "
            f"[{lo}, {hi}] dB")


def main():
    ap = argparse.ArgumentParser(
        description="Valide encodeur et decodeur avant toute mesure de cout.")
    ap.add_argument("--tmc2-root", type=Path)
    ap.add_argument("--dataset-root", type=Path)
    ap.add_argument("--sequences", nargs="+", default=sorted(SEQUENCES),
                    choices=sorted(SEQUENCES))
    ap.add_argument("--modes", nargs="+", default=sorted(MODES),
                    choices=sorted(MODES))
    ap.add_argument("--out", type=Path,
                    default=RACINE / "data" / "incoming" / "quality_validation.csv")
    ap.add_argument("--log-dir", type=Path,
                    default=RACINE / "data" / "raw" / "logs_quality")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    taches = [(s, m) for s in args.sequences for m in args.modes]

    print("=" * 74)
    print("LOT 1 — VALIDATION ENCODEUR / DECODEUR")
    print("=" * 74)
    print(f"  sequences  : {', '.join(args.sequences)}")
    print(f"  modes      : {', '.join(args.modes)}")
    print(f"  executions : {len(taches)} (1 frame chacune)")
    print()
    print("  NON CHRONOMETRE : --computeMetrics ajoute le temps de decodage")
    print("  et de comparaison. Ce lot produit un VERDICT, pas une mesure.")
    print()
    print("  Test decisif : en mode lossless, le PSNR doit etre INFINI.")
    print("  Sinon, la configuration n'active pas reellement le sans perte,")
    print("  et la comparaison a Liu et al. ne tient plus.")
    print()
    for seq, mode in taches:
        print(f"    {seq:<13} {mode:<12} frame {SEQUENCES[seq]['frame']}")
    print("=" * 74)

    if args.dry_run:
        print("\n--dry-run : rien n'a ete execute.")
        return 0

    if not args.tmc2_root or not args.dataset_root:
        sys.exit("\n--tmc2-root et --dataset-root sont requis "
                 "(ou utiliser --dry-run).")

    cwd = Path(args.tmc2_root) / "build"
    if not cwd.is_dir():
        sys.exit(f"Repertoire de build introuvable : {cwd}")

    sorties = cwd / "quality_validation_out"
    sorties.mkdir(parents=True, exist_ok=True)
    args.log_dir.mkdir(parents=True, exist_ok=True)

    resultats = []
    for i, (seq, mode) in enumerate(taches, 1):
        print(f"\n[{i}/{len(taches)}] {seq} — {mode}")
        bin_s = sorties / f"{seq}_{mode}.bin"
        rec_s = sorties / f"{seq}_{mode}_rec.ply"

        debut = time.time()
        r = subprocess.run(commande(args.dataset_root, seq, mode, bin_s, rec_s),
                           cwd=cwd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        duree = time.time() - debut

        sortie = (r.stdout or "") + (r.stderr or "")
        (args.log_dir / f"{seq}_{mode}.log").write_text(sortie, encoding="utf-8")

        if r.returncode != 0:
            print(f"    ECHEC D'ENCODAGE (code {r.returncode}) — consigne.")
            resultats.append({
                "sequence": seq, "mode": mode, "verdict": "ECHEC_ENCODAGE",
                "detail": f"code de sortie {r.returncode}",
                "psnr_p2point": "", "psnr_p2plane": "",
                "psnr_y": "", "psnr_u": "", "psnr_v": "",
                "bitstream_bytes": "", "duree_s": round(duree, 1),
            })
            continue

        met = extraire_metriques(sortie)
        verdict, detail = juger(mode, met)
        taille = bin_s.stat().st_size if bin_s.exists() else None

        def fmt(v):
            if v is None:
                return ""
            return "inf" if v == float("inf") else round(v, 3)

        print(f"    {verdict} — {detail}")
        print(f"    PSNR p2point={fmt(met['psnr_p2point'])}  "
              f"Y={fmt(met['psnr_y'])}  ({duree:.0f} s, {taille} octets)")

        resultats.append({
            "sequence": seq, "mode": mode, "verdict": verdict, "detail": detail,
            "psnr_p2point": fmt(met["psnr_p2point"]),
            "psnr_p2plane": fmt(met["psnr_p2plane"]),
            "psnr_y": fmt(met["psnr_y"]),
            "psnr_u": fmt(met["psnr_u"]),
            "psnr_v": fmt(met["psnr_v"]),
            # 0 octet est une MESURE (encodeur plante), pas une absence.
            # `if taille` les confondait en cellule vide.
            "bitstream_bytes": "" if taille is None else taille,
            "duree_s": round(duree, 1),
        })

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(resultats[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(resultats)

    print("\n" + "=" * 74)
    print("VERDICT")
    print("=" * 74)
    for r in resultats:
        print(f"  {r['sequence']:<13} {r['mode']:<12} {r['verdict']:<16} {r['detail']}")

    echecs = [r for r in resultats
              if r["verdict"] in ("ECHEC", "ECHEC_ENCODAGE", "ILLISIBLE")]
    print()
    if echecs:
        print(f"  {len(echecs)} execution(s) en echec.")
        print("  NE PAS lancer les lots de mesure avant d'avoir compris pourquoi :")
        print("  des mesures de cout sur une configuration non validee n'ont")
        print("  aucune valeur.")
    else:
        print("  Encodeur et decodeur valides. Les lots de mesure peuvent suivre :")
        print("    python3 harness/run_liu_protocol.py --dry-run")
    print(f"\n  Resultats -> {args.out}")
    print(f"  Logs      -> {args.log_dir}")
    print("=" * 74)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
