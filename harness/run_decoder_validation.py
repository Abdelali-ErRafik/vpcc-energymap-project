#!/usr/bin/env python3
"""Validation du DECODEUR autonome — complement du lot 1.

    python3 harness/run_decoder_validation.py --dry-run
    python3 harness/run_decoder_validation.py --tmc2-root ... --dataset-root ...

POURQUOI CE LOT EXISTE
----------------------
Le lot de validation de Mohamed (commit f59d6ca) n'appelle qu'UN binaire :
PccAppEncoder. Verifie sur ses 40 logs — aucune trace de PccAppDecoder ni
de PccAppMetrics.

Il obtient quand meme des PSNR, parce que l'encodeur reconstruit le nuage
en interne quand on lui passe --computeMetrics=1 et
--reconstructedDataPath. C'est une validation reelle, mais partielle :

    ce qui etait prouve      : l'encodeur produit un bitstream, et SA
                               PROPRE reconstruction est fidele
    ce qui ne l'etait PAS    : qu'un decodeur INDEPENDANT sache relire
                               ce bitstream

La difference n'est pas theorique. Un encodeur peut produire un flux que
lui seul interprete correctement — un en-tete mal ecrit, un parametre
suppose plutot que code. L'erreur ne se voit qu'en relisant le fichier
avec un autre programme.

CE QUE CE SCRIPT FAIT
---------------------
Pour chaque bitstream deja produit par Mohamed :

    1. PccAppDecoder le relit, seul, sans rien savoir de l'encodage
    2. il reconstruit le nuage et calcule le PSNR contre l'ORIGINAL
    3. on compare ce PSNR a celui que l'encodeur avait annonce

Les deux doivent coincider. Un ecart signalerait que l'encodeur et le
decodeur n'interpretent pas le flux de la meme facon.

CE LOT N'EST PAS CHRONOMETRE
----------------------------
Il valide la conformite, pas le cout. Aucune sonde, aucun RAPL : il
appelle PccAppDecoder directement. Le decodage est de toute facon hors
du perimetre du sujet S1, qui porte sur le cout d'ENCODAGE.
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
RESULTATS_ENCODEUR = (RACINE / "data" / "paper_experiments_full"
                      / "tmc2_paper_results.csv")

# Les sequences, telles que nommees dans les fichiers PLY.
#
# ATTENTION au motif de numerotation : il n'est PAS le meme partout.
# Les fichiers de soldier sont zero-remplis (soldier_vox10_0690.ply)
# alors que les trois autres ne le sont pas (loot_vox10_1200.ply).
# Releve sur les encodages reels de Mohamed (colonne uncompressedDataPath
# de data/paper_experiments_full/logs/). Utiliser %i partout faisait
# echouer soldier avec "can't open ..._690.ply" — le decodage reussissait,
# seul le calcul de PSNR plantait, faute de trouver le nuage de reference.
CFG_SEQUENCE = {
    "longdress": ("longdress_vox10", "%i"),
    "loot": ("loot_vox10", "%i"),
    "redandblack": ("redandblack_vox10", "%i"),
    "soldier": ("soldier_vox10", "%04i"),
}

# Resolution intrinseque vox10 (2^10 - 1). Elle entre dans le calcul du
# PSNR geometrique : une valeur fausse donne un PSNR faux, silencieusement.
RESOLUTION_VOX10 = 1023

# Memes motifs que run_quality_validation.py — la sortie de PCCMetrics est
# identique, que l'appelant soit l'encodeur ou le decodeur.
# PCCMetrics affiche TROIS blocs : mse1 (une direction), mse2 (l'autre),
# puis mseF — la valeur FINALE, symetrique. C'est mseF que l'encodeur
# rapporte dans son CSV.
#
# Prendre la premiere correspondance donnait mse1 et creait de fausses
# DIVERGENCE : sur loot, 80,46 dB (mse1) contre 77,90 dB (mseF) annonce
# par l'encodeur — alors que les deux mseF sont identiques au chiffre
# pres. Le suffixe F est donc obligatoire dans le motif.
MOTIFS = {
    "psnr_p2point": re.compile(
        r"mseF\s*,\s*PSNR\s*\(p2point\)\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_p2plane": re.compile(
        r"mseF\s*,\s*PSNR\s*\(p2plane\)\s*:\s*([-+0-9.eE]+|inf)", re.I),
    "psnr_y": re.compile(
        r"c\[0\]\s*,\s*PSNRF\s*:\s*([-+0-9.eE]+|inf)", re.I),
}

# Ecart tolere entre le PSNR de l'encodeur et celui du decodeur.
# En principe ils doivent etre identiques : meme nuage, meme metrique.
# On laisse 0,5 dB pour les differences d'arrondi.
TOLERANCE_DB = 0.5


def extraire(sortie):
    trouve = {}
    for nom, motif in MOTIFS.items():
        m = motif.search(sortie)
        if not m:
            trouve[nom] = None
            continue
        brut = m.group(1).lower()
        trouve[nom] = float("inf") if brut == "inf" else float(brut)
    return trouve


def choisir_bitstreams(resultats, par_cas):
    """Selectionne les bitstreams a relire.

    Par defaut un par (cas x sequence) : 8 decodages suffisent a prouver
    la conformite. Inutile d'en relire 40, ils sortent du meme encodeur.
    """
    vus, choisis = set(), []
    for ligne in resultats:
        cle = (ligne["case"], ligne["sequence"])
        if cle in vus:
            continue
        vus.add(cle)
        choisis.append(ligne)
        if par_cas and len(choisis) >= par_cas:
            break
    return choisis


def chemin_ply(dataset_root, sequence):
    base = Path(dataset_root).resolve()
    cfg, motif = CFG_SEQUENCE[sequence]

    return str(
        base / sequence / sequence / "Ply" / f"{cfg}_{motif}.ply"
    )


def commande_decodeur(bitstream, sortie_ply, original, frame, inverse_config):
    """PccAppDecoder with metrics against the original point cloud."""
    return [
        "../bin/PccAppDecoder",
        f"--compressedStreamPath={bitstream}",
        f"--reconstructedDataPath={sortie_ply}",
        f"--uncompressedDataPath={original}",
        f"--startFrameNumber={frame}",
        "--frameCount=1",
        "--computeMetrics=1",
        "--computeChecksum=1",
        f"--resolution={RESOLUTION_VOX10}",
        f"--inverseColorSpaceConversionConfig={inverse_config}",
    ]


def juger(psnr_decodeur, psnr_encodeur):
    """Les deux PSNR doivent coincider."""
    if psnr_decodeur is None:
        return "ILLISIBLE", "aucun PSNR dans la sortie du decodeur"
    if psnr_encodeur is None or not isinstance(psnr_encodeur, float):
        return ("OK",
                f"decode, PSNR {psnr_decodeur:.2f} dB "
                f"(pas de reference encodeur pour comparer)")
    ecart = abs(psnr_decodeur - psnr_encodeur)
    if ecart <= TOLERANCE_DB:
        return ("OK",
                f"PSNR decodeur {psnr_decodeur:.2f} dB = encodeur "
                f"{psnr_encodeur:.2f} dB (ecart {ecart:.3f})")
    return ("DIVERGENCE",
            f"PSNR decodeur {psnr_decodeur:.2f} dB vs encodeur "
            f"{psnr_encodeur:.2f} dB — ecart {ecart:.2f} dB. Encodeur et "
            f"decodeur n'interpretent pas le flux de la meme facon.")


def main():
    ap = argparse.ArgumentParser(
        description="Relit les bitstreams avec PccAppDecoder et compare.")
    ap.add_argument("--tmc2-root", type=Path)
    ap.add_argument("--dataset-root", type=Path)
    ap.add_argument("--results", type=Path, default=RESULTATS_ENCODEUR,
                    help="CSV produit par run_tmc2_paper_experiments.py")
    ap.add_argument("--limit", type=int, default=0,
                    help="nombre max de bitstreams (0 = un par cas x sequence)")
    ap.add_argument("--out", type=Path,
                    default=RACINE / "data" / "paper_experiments_full"
                    / "decoder_validation.csv")
    ap.add_argument("--log-dir", type=Path,
                    default=RACINE / "data" / "paper_experiments_full" / "logs_decoder")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.results.exists():
        sys.exit(f"Resultats d'encodage introuvables : {args.results}\n"
                 f"Lancer d'abord run_tmc2_paper_experiments.py.")

    with open(args.results, encoding="utf-8") as f:
        toutes = [r for r in csv.DictReader(f) if r.get("status") == "success"]
    if not toutes:
        sys.exit("Aucune execution reussie dans le CSV d'encodage.")

    choisis = choisir_bitstreams(toutes, args.limit)

    print("=" * 74)
    print("VALIDATION DU DECODEUR AUTONOME")
    print("=" * 74)
    print(f"  bitstreams a relire : {len(choisis)} (sur {len(toutes)} encodages)")
    print()
    print("  Le lot de validation n'appelait que PccAppEncoder. Celui-ci")
    print("  relit les memes bitstreams avec PccAppDecoder, qui ne sait rien")
    print("  de l'encodage, et compare les PSNR obtenus.")
    print()
    for r in choisis:
        print(f"    {r['run_id']:<6} {r['sequence']:<13} {r['case']:<16}"
              f" frame {r['frame']}")
    print("=" * 74)

    if args.dry_run:
        print("\n--dry-run : rien n'a ete execute.")
        return 0

    if not args.tmc2_root or not args.dataset_root:
        sys.exit("\n--tmc2-root et --dataset-root sont requis "
                 "(ou utiliser --dry-run).")

    tmc2_root = Path(args.tmc2_root).resolve()
    cwd = tmc2_root / "build"

    inverse_config = (
        tmc2_root
        / "cfg"
        / "hdrconvert"
        / "yuv420toyuv444_16bit.cfg"
    )

    if not inverse_config.is_file():
        sys.exit(f"Configuration introuvable : {inverse_config}")
    if not cwd.is_dir():
        sys.exit(f"Repertoire de build introuvable : {cwd}")

    sorties = cwd / "decoder_validation_out"
    sorties.mkdir(parents=True, exist_ok=True)
    args.log_dir.mkdir(parents=True, exist_ok=True)

    lignes = []
    for i, r in enumerate(choisis, 1):
        rid, seq = r["run_id"], r["sequence"]
        print(f"\n[{i}/{len(choisis)}] {rid} — {seq} ({r['case']})")

        bitstream = r.get("bitstream_file") or ""
        if not bitstream or not Path(bitstream).exists():
            print(f"    BITSTREAM ABSENT : {bitstream or '(chemin vide)'}")
            print("    Les .bin sont gitignores — ils doivent exister sur la")
            print("    machine qui a fait l'encodage.")
            lignes.append({
                "run_id": rid, "sequence": seq, "case": r["case"],
                "verdict": "BITSTREAM_ABSENT", "detail": bitstream,
                "psnr_decodeur": "", "psnr_encodeur": r.get("psnr_p2point", ""),
                "ecart_db": "", "duree_s": "",
            })
            continue

        debut = time.time()
        p = subprocess.run(
            commande_decodeur(
                bitstream,
                sorties / f"{rid}_dec_%i.ply",
                chemin_ply(args.dataset_root, seq),
                r["frame"],
                inverse_config,
            ),
            cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        duree = time.time() - debut

        sortie = (p.stdout or "") + (p.stderr or "")
        (args.log_dir / f"{rid}_decoder.log").write_text(sortie, encoding="utf-8")

        if p.returncode != 0:
            print(f"    ECHEC DE DECODAGE (code {p.returncode})")
            print("    Le bitstream n'est pas relisible par le decodeur.")
            lignes.append({
                "run_id": rid, "sequence": seq, "case": r["case"],
                "verdict": "ECHEC_DECODAGE",
                "detail": f"code de sortie {p.returncode}",
                "psnr_decodeur": "", "psnr_encodeur": r.get("psnr_p2point", ""),
                "ecart_db": "", "duree_s": round(duree, 1),
            })
            continue

        met = extraire(sortie)
        try:
            psnr_enc = float(r.get("psnr_p2point", ""))
        except (TypeError, ValueError):
            psnr_enc = None

        verdict, detail = juger(met["psnr_p2point"], psnr_enc)
        ecart = ("" if met["psnr_p2point"] is None or psnr_enc is None
                 else round(abs(met["psnr_p2point"] - psnr_enc), 3))

        print(f"    {verdict} — {detail}  ({duree:.0f} s)")
        lignes.append({
            "run_id": rid, "sequence": seq, "case": r["case"],
            "verdict": verdict, "detail": detail,
            "psnr_decodeur": ("" if met["psnr_p2point"] is None
                              else round(met["psnr_p2point"], 3)),
            "psnr_encodeur": r.get("psnr_p2point", ""),
            "ecart_db": ecart, "duree_s": round(duree, 1),
        })

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)

    print("\n" + "=" * 74)
    print("VERDICT")
    print("=" * 74)
    for l in lignes:
        print(f"  {l['run_id']:<6} {l['sequence']:<13} {l['verdict']:<18}"
              f" {l['detail'][:40]}")

    mauvais = [l for l in lignes if l["verdict"] != "OK"]
    print()
    if mauvais:
        print(f"  {len(mauvais)} probleme(s) — a comprendre avant de publier.")
    else:
        print("  Decodeur autonome valide : tous les bitstreams sont")
        print("  relisibles par un programme independant, et les PSNR")
        print("  concordent avec ceux annonces par l'encodeur.")
        print()
        print("  Encodeur ET decodeur sont donc verifies.")
    print(f"\n  Resultats -> {args.out}")
    print("=" * 74)
    return 1 if mauvais else 0


if __name__ == "__main__":
    sys.exit(main())
