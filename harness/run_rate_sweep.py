#!/usr/bin/env python3
"""Balayage des points de debit — courbes cout/debit.

    python3 harness/run_rate_sweep.py --dry-run
    python3 harness/run_rate_sweep.py --tmc2-root ... --dataset-root ...

POURQUOI CE LOT
---------------
Les articles de reference (Liu et al. 2019, Alexiou et al. 2019) tracent
des courbes debit-distorsion : bitrate en X, PSNR en Y. Elles repondent a
« quelle qualite pour quelle taille ? ».

Ce lot trace la meme FORME de courbe, mais avec le COUT en Y :

    bitrate (bpp) en X,  temps (s) et energie (J) en Y

Soit : « quand on augmente la qualite, qu'est-ce que ca coute ? »

Et surtout, une courbe PAR ETAPE. L'hypothese a tester :

    video_encoding devrait croitre avec le debit (plus de donnees a
    compresser), tandis que patch_generation devrait rester PLAT — la
    segmentation ne depend pas du QP.

Si cela se verifie, c'est un resultat qu'aucun article verifie ne publie.

CE QUE CE LOT AJOUTE AU CONTRAT
-------------------------------
Pour avoir un axe X, il faut le bitrate, absent du schema gele en B1.
Trois colonnes OPTIONNELLES sont ajoutees a run_metadata.csv :

    bitstream_bytes   taille du .bin produit        (mesuree)
    input_points      nb de points du nuage source  (compte dans le PLY)
    total_rate_bpp    bitstream_bytes*8/input_points (derivee)

Elles vivent dans les METADONNEES, pas dans les mesures par etape : un
bitstream V-PCC est produit par l'execution entiere. L'attribuer a une
etape serait inventer une donnee — meme faute que `energy_j = 0`.

Si le nombre de points ne peut pas etre lu, `total_rate_bpp` reste VIDE.
Jamais zero, jamais estime.

CE SCRIPT N'INSTRUMENTE RIEN
----------------------------
Il ordonnance des appels a harness/run_energymap.py, qui reste le seul
endroit ou RAPL et les sondes sont lus.
"""

import argparse
import csv
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
RUN_ENERGYMAP = RACINE / "harness" / "run_energymap.py"

# Les cinq points de debit CTC. r5 est le plus haut debit avec perte ;
# ctc-r5-lossless.cfg est un cas different, reserve au lot Liu.
DEBITS = ["ctc-r1", "ctc-r2", "ctc-r3", "ctc-r4", "ctc-r5"]

SEQUENCES = {
    "longdress":   {"cfg": "longdress_vox10",   "start": 1051},
    "loot":        {"cfg": "loot_vox10",        "start": 1000},
    "redandblack": {"cfg": "redandblack_vox10", "start": 1450},
    "soldier":     {"cfg": "soldier_vox10",     "start":  536},
}

CFG_CONDITION = "ctc-all-intra.cfg"
CFG_COMMON = "ctc-common.cfg"

FRAME_COUNT = 1          # une frame par point : 5 debits x 4 seq x 3 rep = 60
REPETITIONS = 3
COOLDOWN_S = 120
GRAINE = 20261101

EN_TETE_PLY = re.compile(rb"element\s+vertex\s+(\d+)", re.I)


def compter_points_ply(chemin):
    """Nombre de points, lu dans l'en-tete PLY.

    Renvoie None si le fichier est absent ou l'en-tete illisible : le
    bpp restera alors VIDE, jamais estime.
    """
    try:
        with open(chemin, "rb") as f:
            entete = f.read(4096)
        m = EN_TETE_PLY.search(entete)
        return int(m.group(1)) if m else None
    except OSError:
        return None


def construire_plan(graine, repetitions, sequences, debits):
    """Plan randomise sur le lot ENTIER.

    Melanger a l'interieur de chaque sequence laisserait les debits en
    blocs : sur un CPU qui chauffe, la derive thermique se confondrait
    avec l'effet du debit — exactement ce qu'on veut mesurer ici.
    """
    cellules = [(s, d, r)
                for s in sequences
                for d in debits
                for r in range(1, repetitions + 1)]
    random.Random(graine).shuffle(cellules)

    return [{
        "run_index": i,
        "run_id": f"S{i + 1:03d}",
        "platform": "fedora",
        "sequence": seq,
        "config_id": f"{debit}-ai",
        "rate_point": debit,
        "start_frame": SEQUENCES[seq]["start"],
        "frame_count": FRAME_COUNT,
        "repeat": rep,
        "seed": graine,
        "status": "pending",
    } for i, (seq, debit, rep) in enumerate(cellules)]


def compter_alternances(lignes, cle):
    sig = [l[cle] for l in lignes]
    return sum(1 for a, b in zip(sig, sig[1:]) if a != b)


def chemin_ply(dataset_root, seq, frame):
    base = str(dataset_root).replace("\\", "/").rstrip("/")
    return f"{base}/{seq}/{seq}/Ply/{SEQUENCES[seq]['cfg']}_{frame}.ply"


def commande_tmc2(dataset_root, seq, debit, start_frame, sortie_bin):
    """Chemins relatifs depuis build/, comme les executions de Mohamed."""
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
    return [
        "../bin/PccAppEncoder",
        "--configurationFolder=../cfg/",
        f"--config=../cfg/common/{CFG_COMMON}",
        f"--config=../cfg/condition/{CFG_CONDITION}",
        f"--config=../cfg/sequence/{SEQUENCES[seq]['cfg']}.cfg",
        f"--config=../cfg/rate/{debit}.cfg",
        f"--uncompressedDataPath={motif}",
        f"--startFrameNumber={start_frame}",
        f"--frameCount={FRAME_COUNT}",
        f"--compressedStreamPath={str(sortie_bin).replace(chr(92), '/')}",
    ]


def afficher_plan(lignes):
    seqs = sorted({l["sequence"] for l in lignes})
    debits = sorted({l["rate_point"] for l in lignes})
    alt_d = compter_alternances(lignes, "rate_point")
    alt_s = compter_alternances(lignes, "sequence")

    print("=" * 72)
    print("BALAYAGE DES POINTS DE DEBIT — PLAN D'EXECUTION")
    print("=" * 72)
    print(f"  sequences    : {', '.join(seqs)}")
    print(f"  debits       : {', '.join(debits)}")
    print(f"  frames       : {FRAME_COUNT} par execution")
    print(f"  repetitions  : {max(l['repeat'] for l in lignes)}")
    print(f"  executions   : {len(lignes)}")
    print(f"  graine       : {lignes[0]['seed']}")
    print(f"  cooldown     : {COOLDOWN_S} s")
    print()
    print(f"  Alternances de debit    : {alt_d} (ordre groupe = {len(debits) - 1})")
    print(f"  Alternances de sequence : {alt_s} (ordre groupe = {len(seqs) - 1})")
    if alt_d <= len(debits) - 1 or alt_s <= len(seqs) - 1:
        print("    ATTENTION : l'ordre reste groupe.")
    else:
        print("    OK : debits et sequences alternent.")
    print()
    print("  Hypothese testee : video_encoding croit avec le debit,")
    print("  patch_generation reste plat (la segmentation ignore le QP).")
    print()
    for l in lignes[:12]:
        print(f"    [{l['run_index']:>3}] {l['run_id']}  {l['sequence']:<13}"
              f" {l['rate_point']:<8} rep={l['repeat']}")
    if len(lignes) > 12:
        print(f"    ... et {len(lignes) - 12} de plus (voir le CSV du plan)")
    print("=" * 72)



def verifier_instrumentation(tmc2_root):
    """Refuse un TMC2 sans sondes.

    Mohamed a deux copies : `mpeg-pcc-tmc2` (instrumentee, 15 sondes)
    et d'autres copies sans sondes (validation de
    qualite). Lancer ce lot sur la copie propre tournerait des heures
    pour produire des colonnes vides, sans la moindre erreur.
    """
    source = (Path(tmc2_root) / "source" / "lib" / "PccLibEncoder"
              / "source" / "PCCEncoder.cpp")
    if not source.exists():
        sys.exit(f"PCCEncoder.cpp introuvable sous {tmc2_root} : "
                 f"le sous-module est-il initialise ?")
    n = source.read_text(encoding="utf-8",
                         errors="replace").count("energyMapProfileStage")
    if n == 0:
        sys.exit(
            "\nCe TMC2 n'est PAS instrumente : aucune sonde "
            f"energyMapProfileStage dans {source}.\n\n"
            "Ce lot mesure l'energie et le temps PAR ETAPE. Sans sondes "
            "il tournerait des heures pour ne rien produire.\n\n"
            "Pointer --tmc2-root vers la copie dont PCCEncoder.cpp "
            "contient les sondes (grep -c energyMapProfileStage "
            "doit afficher 15 ; le nom du dossier ne prouve "
            "rien).\n")
    print(f"  TMC2 instrumente : {n} sonde(s) detectee(s).")


def lancer(lignes, tmc2_root, dataset_root, csv_sortie, log_dir, cooldown,
           prechauffe=True, plan_out=None):
    """Execute le plan. `plan_out` : ou reecrire le plan APRES CHAQUE job.

    POURQUOI ECRIRE A CHAQUE FOIS
    -----------------------------
    Le plan n'etait sauvegarde qu'au RETOUR de cette fonction. Une
    interruption au job 52 sur 60 — Ctrl+C, veille de la machine, OOM —
    jetait les 51 bitrates deja mesures : le fichier sur disque annoncait
    encore `pending` partout, alors que 51 fichiers .bin existaient.
    Le lot dure ~4 h ; refaire 3 h de calcul pour une colonne perdue
    serait absurde.

    Une reecriture complete apres chaque job coute quelques millisecondes
    pour 60 lignes, face a 240 s de calcul par job. Le compromis est
    evident.
    """
    verifier_instrumentation(tmc2_root)
    cwd = Path(tmc2_root) / "build"
    if not cwd.is_dir():
        sys.exit(f"Repertoire de build introuvable : {cwd}")

    sorties = cwd / "rate_sweep_out"
    sorties.mkdir(parents=True, exist_ok=True)

    if prechauffe:
        l = lignes[0]
        print(f"\n--- PRECHAUFFE ({l['sequence']} {l['rate_point']}) — JETEE ---")
        subprocess.run(
            commande_tmc2(dataset_root, l["sequence"], l["rate_point"],
                          l["start_frame"], sorties / "warmup.bin"),
            cwd=cwd, capture_output=True, text=True)
        print(f"    Terminee. Refroidissement {cooldown} s.")
        time.sleep(cooldown)

    echecs = []
    for i, l in enumerate(lignes, 1):
        seq, debit = l["sequence"], l["rate_point"]
        print(f"\n[{i}/{len(lignes)}] {l['run_id']}  {seq}  {debit}  rep={l['repeat']}")

        bin_sortie = sorties / f"{l['run_id']}_{seq}_{debit}.bin"
        appel = [
            sys.executable, str(RUN_ENERGYMAP),
            "--cwd", str(cwd),
            "--tmc2-root", str(tmc2_root),
            "--sequence", seq,
            "--config-id", l["config_id"],
            "--start-frame", str(l["start_frame"]),
            "--frame-count", str(FRAME_COUNT),
            "--repeat", str(l["repeat"]),
            "--csv", str(csv_sortie),
            "--log-dir", str(log_dir),
            "--", *commande_tmc2(dataset_root, seq, debit,
                                 l["start_frame"], bin_sortie),
        ]

        debut = time.time()
        r = subprocess.run(appel)
        duree = time.time() - debut

        # Le bitrate : taille du .bin, et nb de points lu dans le PLY.
        # Les deux sont conserves ; le bpp reste VIDE si l'un manque.
        taille = bin_sortie.stat().st_size if bin_sortie.exists() else None
        points = compter_points_ply(
            chemin_ply(dataset_root, seq, l["start_frame"]))

        # `if taille` traitait 0 comme absent. Or un .bin de 0 octet est
        # une mesure REELLE, et la plus diagnostique qui soit : c'est ce
        # que laisse un encodeur qui a plante tout en sortant 0. L'ecrire
        # vide effacerait le signal le plus clair qu'on ait.
        # On distingue donc "non mesure" (None) de "mesure a zero" (0).
        l["bitstream_bytes"] = "" if taille is None else taille
        l["input_points"] = "" if points is None else points
        l["total_rate_bpp"] = (round(taille * 8 / points, 6)
                               if taille and points else "")
        if taille == 0:
            print("    ATTENTION : bitstream de 0 octet — encodage vide ?")

        if r.returncode != 0:
            print(f"    ECHEC (code {r.returncode}) — consigne, pas supprime.")
            echecs.append((l["run_id"], seq, debit, r.returncode))
            l["status"] = f"failed:{r.returncode}"
        else:
            bpp = l["total_rate_bpp"]
            print(f"    OK en {duree:.1f} s"
                  + (f"  |  {taille} octets, {bpp} bpp" if bpp else
                     f"  |  {taille} octets, bpp indeterminable"))
            l["status"] = "success"

        # Sauvegarde immediate : ce qui est mesure est sur le disque.
        if plan_out is not None:
            try:
                ecrire_plan(lignes, plan_out)
            except OSError as e:
                # Ne jamais faire tomber un lot de 4 h pour une ecriture
                # ratee : on signale et on continue a mesurer.
                print(f"    [WARN] sauvegarde du plan impossible : {e}")

        if i < len(lignes):
            print(f"    Refroidissement {cooldown} s...")
            time.sleep(cooldown)

    return echecs


def ecrire_plan(lignes, chemin):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    champs = list(lignes[0])
    for extra in ("bitstream_bytes", "input_points", "total_rate_bpp"):
        if extra not in champs:
            champs.append(extra)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=champs, lineterminator="\n",
                           extrasaction="ignore")
        w.writeheader()
        for l in lignes:
            w.writerow({c: l.get(c, "") for c in champs})


def main():
    ap = argparse.ArgumentParser(
        description="Balaye les points de debit CTC pour tracer le cout.")
    ap.add_argument("--tmc2-root", type=Path)
    ap.add_argument("--dataset-root", type=Path)
    ap.add_argument("--sequences", nargs="+", default=sorted(SEQUENCES),
                    choices=sorted(SEQUENCES))
    ap.add_argument("--rates", nargs="+", default=DEBITS, choices=DEBITS)
    ap.add_argument("--repetitions", type=int, default=REPETITIONS)
    ap.add_argument("--seed", type=int, default=GRAINE)
    ap.add_argument("--cooldown", type=int, default=COOLDOWN_S)
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--csv", type=Path,
                    default=RACINE / "data" / "incoming" / "energymap_runs_sweep.csv")
    ap.add_argument("--log-dir", type=Path,
                    default=RACINE / "data" / "raw" / "logs")
    ap.add_argument("--plan-out", type=Path,
                    default=RACINE / "data" / "run_plan_sweep.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    lignes = construire_plan(args.seed, args.repetitions,
                             args.sequences, args.rates)
    afficher_plan(lignes)
    ecrire_plan(lignes, args.plan_out)
    print(f"\nPlan ecrit -> {args.plan_out}")

    if args.dry_run:
        print("\n--dry-run : rien n'a ete execute.")
        return 0

    if not args.tmc2_root or not args.dataset_root:
        sys.exit("\n--tmc2-root et --dataset-root sont requis "
                 "(ou utiliser --dry-run).")

    print(f"\nDuree estimee : ~{len(lignes) * (120 + args.cooldown) / 3600:.1f} h")
    print("Demarrage dans 5 s — Ctrl+C pour annuler.")
    time.sleep(5)

    debut = datetime.now(timezone.utc)
    echecs = lancer(lignes, args.tmc2_root, args.dataset_root,
                    args.csv, args.log_dir, args.cooldown,
                    prechauffe=not args.no_warmup,
                    plan_out=args.plan_out)
    ecrire_plan(lignes, args.plan_out)

    minutes = (datetime.now(timezone.utc) - debut).total_seconds() / 60
    print("\n" + "=" * 72)
    print(f"TERMINE en {minutes:.0f} min")
    print(f"  mesures -> {args.csv}")
    print(f"  plan    -> {args.plan_out}  (porte le bitrate de chaque execution)")
    if echecs:
        print(f"\n  {len(echecs)} ECHEC(S) — consignes, jamais supprimes :")
        for rid, seq, d, code in echecs:
            print(f"    {rid} {seq} {d} (code {code})")
    print("=" * 72)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
