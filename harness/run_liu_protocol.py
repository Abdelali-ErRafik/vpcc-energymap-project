#!/usr/bin/env python3
"""Replication du protocole de Liu et al. 2019 — lot de comparaison.

    python3 harness/run_liu_protocol.py --dry-run          # voir le plan
    python3 harness/run_liu_protocol.py --tmc2-root ...    # lancer

POURQUOI CE SCRIPT EXISTE
-------------------------
Liu et al. (IEEE TBC 2019, arXiv:1912.09674) publient des temps d'encodage
TMC2 mesures sur nos quatre sequences. C'est la seule reference connue qui
publie des temps. Pour pouvoir s'y comparer, il faut reproduire LEUR
protocole, qui n'est pas le notre :

    Liu et al.                     notre lot principal
    ----------------------------   ----------------------------
    1 frame par sequence           20 frames
    sans perte (geometrie+couleur) CTC R3 (avec perte)
    4 sequences                    longdress seule
    TMC2 V5, i7-8700K, Windows     TMC2 v25, Fedora

Les frames exactes sont lisibles dans les noms de leur tableau :
Longdress_vox10_1300, Loot_vox10_1200, Redandblack_vox10_1550,
Soldier_vox10_0690.

CE QUE CE SCRIPT NE PRETEND PAS FAIRE
-------------------------------------
Retrouver leurs valeurs. Deux ecarts sont irreductibles : la version de
TMC2 (V5 de 2019 contre v25) et la machine. Ce qui est reproductible,
c'est le PROTOCOLE, et surtout le CLASSEMENT des sequences entre elles :

    soldier (219,9 s) > longdress (177,9) > redandblack (161,1) ~ loot (159,7)

Un classement ne depend ni du CPU ni de la version du logiciel. S'il se
retrouve, c'est une convergence reelle ; sinon, c'est un resultat a
expliquer. Dans les deux cas, c'est defendable.

CE SCRIPT N'INSTRUMENTE RIEN
----------------------------
Il se contente d'ordonnancer des appels a harness/run_energymap.py, qui
reste le seul endroit ou les sondes et RAPL sont lus. Un seul endroit ou
la mesure existe.
"""

import argparse
import csv
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
RUN_ENERGYMAP = RACINE / "harness" / "run_energymap.py"

# ---------------------------------------------------------------------
# Le protocole de Liu et al. : une frame precise par sequence.
#
# Les numeros viennent des noms de lignes de leur tableau, PAS des
# valeurs startFrameNumber des fichiers cfg/sequence/*.cfg (qui valent
# 1051, 1000, 1450, 536 et correspondent au debut des CTC, pas a la
# frame unique qu'ils ont encodee).
#
# `temps_liu_s` : colonne "Coding Time (s)", cas sans perte (Table VII).
# Conserve ici pour que le plan affiche la comparaison attendue.
# ---------------------------------------------------------------------
SEQUENCES = {
    "longdress":   {"frame": 1300, "cfg": "longdress_vox10",   "temps_liu_s": 177.87},
    "loot":        {"frame": 1200, "cfg": "loot_vox10",        "temps_liu_s": 159.74},
    "redandblack": {"frame": 1550, "cfg": "redandblack_vox10", "temps_liu_s": 161.09},
    "soldier":     {"frame":  690, "cfg": "soldier_vox10",     "temps_liu_s": 219.87},
}

# Sans perte geometrie + couleur, comme Liu et al.
CONFIG_ID = "liu2019-lossless"
CFG_CONDITION = "ctc-all-intra-lossless-geometry-attribute.cfg"
CFG_RATE = "ctc-r5-lossless.cfg"
CFG_COMMON = "ctc-common.cfg"

# Une seule frame par execution : c'est le protocole de Liu.
FRAME_COUNT = 1

REPETITIONS = 5
COOLDOWN_S = 120
GRAINE = 20261031


def construire_plan(graine, repetitions, sequences):
    """Plan randomise : une ligne par (sequence x repetition).

    Le melange porte sur le LOT ENTIER, jamais a l'interieur de chaque
    sequence : melanger par groupe laisserait les groupes en blocs, et
    c'est precisement ce qu'on veut eviter. Sur un CPU qui chauffe, un
    ordre groupe confond la derive thermique avec un effet de sequence.
    """
    cellules = [(s, r) for s in sequences for r in range(1, repetitions + 1)]
    random.Random(graine).shuffle(cellules)

    lignes = []
    for i, (seq, rep) in enumerate(cellules):
        lignes.append({
            "run_index": i,
            "run_id": f"L{i + 1:03d}",
            "platform": "fedora",
            "sequence": seq,
            "config_id": CONFIG_ID,
            "start_frame": SEQUENCES[seq]["frame"],
            "frame_count": FRAME_COUNT,
            "repeat": rep,
            "seed": graine,
            "status": "pending",
        })
    return lignes


def compter_alternances(lignes):
    """Nombre de changements de sequence dans l'ordre d'execution.

    Un ordre parfaitement groupe donne (nb_sequences - 1) alternances.
    Au-dela, les sequences alternent vraiment.
    """
    sig = [l["sequence"] for l in lignes]
    return sum(1 for a, b in zip(sig, sig[1:]) if a != b)


def commande_tmc2(tmc2_root, dataset_root, seq, start_frame, sortie_bin):
    """La ligne de commande PccAppEncoder, en mode sans perte.

    L'ordre des --config compte : TMC2 les applique en cascade, le
    dernier gagne. common -> condition -> sequence -> rate, comme dans
    les scripts CTC officiels.
    """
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
    # Chemins relatifs depuis build/, comme dans les executions reelles de
    # Mohamed. L'ordre des --config est celui de ses lancements validés :
    # common -> condition -> sequence -> rate. TMC2 applique en cascade,
    # le dernier gagne.
    return [
        "../bin/PccAppEncoder",
        "--configurationFolder=../cfg/",
        f"--config=../cfg/common/{CFG_COMMON}",
        f"--config=../cfg/condition/{CFG_CONDITION}",
        f"--config=../cfg/sequence/{SEQUENCES[seq]['cfg']}.cfg",
        f"--config=../cfg/rate/{CFG_RATE}",
        f"--uncompressedDataPath={motif}",
        f"--startFrameNumber={start_frame}",
        f"--frameCount={FRAME_COUNT}",
        f"--compressedStreamPath={str(sortie_bin).replace(chr(92), '/')}",
    ]


def afficher_plan(lignes):
    alternances = compter_alternances(lignes)
    pire = len({l["sequence"] for l in lignes}) - 1

    print("=" * 72)
    print("PROTOCOLE LIU ET AL. 2019 — PLAN D'EXECUTION")
    print("=" * 72)
    print(f"  sequences    : {', '.join(sorted({l['sequence'] for l in lignes}))}")
    print(f"  frames       : 1 par execution (protocole de Liu)")
    print(f"  mode         : sans perte geometrie + couleur")
    print(f"  repetitions  : {max(l['repeat'] for l in lignes)}")
    print(f"  executions   : {len(lignes)}")
    print(f"  graine       : {lignes[0]['seed']}")
    print(f"  cooldown     : {COOLDOWN_S} s entre executions")
    print()
    print(f"  Alternances de sequence : {alternances} (ordre groupe = {pire})")
    if alternances <= pire:
        print("    ATTENTION : l'ordre reste groupe.")
    else:
        print("    OK : les sequences alternent.")
    print()
    print("  Temps publies par Liu et al. (sans perte, i7-8700K, TMC2 V5) :")
    for seq in sorted(SEQUENCES, key=lambda s: -SEQUENCES[s]["temps_liu_s"]):
        print(f"    {seq:<13} {SEQUENCES[seq]['temps_liu_s']:>7.2f} s"
              f"   (frame {SEQUENCES[seq]['frame']})")
    print()
    print("  Le CLASSEMENT ci-dessus est la prediction testable.")
    print("  Les VALEURS ne sont pas reproductibles : TMC2 v25 != V5,")
    print("  et la machine differe.")
    print()
    print("  Ordre d'execution :")
    for l in lignes:
        print(f"    [{l['run_index']:>3}] {l['run_id']}  {l['sequence']:<13}"
              f" frame={l['start_frame']:<5} rep={l['repeat']}")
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
           prechauffe=True):
    """Execute le plan, dans l'ordre randomise, avec refroidissement."""
    verifier_instrumentation(tmc2_root)
    cwd = Path(tmc2_root) / "build"
    if not cwd.is_dir():
        sys.exit(f"Repertoire de build introuvable : {cwd}")

    sorties = Path(tmc2_root) / "build" / "liu_protocol_out"
    sorties.mkdir(parents=True, exist_ok=True)

    if prechauffe:
        seq = lignes[0]["sequence"]
        print(f"\n--- PRECHAUFFE ({seq}) — resultat JETE ---")
        print("    Pour que la premiere mesure ne parte pas d'un CPU froid.")
        cmd = commande_tmc2(tmc2_root, dataset_root, seq,
                            SEQUENCES[seq]["frame"], sorties / "warmup.bin")
        subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        print(f"    Terminee. Refroidissement {cooldown} s.")
        time.sleep(cooldown)

    echecs = []
    for i, l in enumerate(lignes, 1):
        seq = l["sequence"]
        print(f"\n[{i}/{len(lignes)}] {l['run_id']}  {seq}"
              f"  frame={l['start_frame']}  rep={l['repeat']}")

        bin_sortie = sorties / f"{l['run_id']}_{seq}.bin"
        cmd_tmc2 = commande_tmc2(tmc2_root, dataset_root, seq,
                                 l["start_frame"], bin_sortie)

        appel = [
            sys.executable, str(RUN_ENERGYMAP),
            "--cwd", str(cwd),
            "--tmc2-root", str(tmc2_root),
            "--sequence", seq,
            "--config-id", CONFIG_ID,
            "--start-frame", str(l["start_frame"]),
            "--frame-count", str(FRAME_COUNT),
            "--repeat", str(l["repeat"]),
            "--csv", str(csv_sortie),
            "--log-dir", str(log_dir),
            "--", *cmd_tmc2,
        ]

        debut = time.time()
        r = subprocess.run(appel)
        duree = time.time() - debut

        if r.returncode != 0:
            print(f"    ECHEC (code {r.returncode}) — consigne, pas supprime.")
            echecs.append((l["run_id"], seq, r.returncode))
            l["status"] = f"failed:{r.returncode}"
        else:
            print(f"    OK en {duree:.1f} s")
            l["status"] = "success"

        if i < len(lignes):
            print(f"    Refroidissement {cooldown} s...")
            time.sleep(cooldown)

    return echecs


def main():
    ap = argparse.ArgumentParser(
        description="Replique le protocole de Liu et al. 2019 sur TMC2.")
    ap.add_argument("--tmc2-root", type=Path,
                    help="racine du depot TMC2 (contenant build/ et cfg/)")
    ap.add_argument("--dataset-root", type=Path,
                    help="dossier contenant longdress/, loot/, ...")
    ap.add_argument("--sequences", nargs="+", default=sorted(SEQUENCES),
                    choices=sorted(SEQUENCES))
    ap.add_argument("--repetitions", type=int, default=REPETITIONS)
    ap.add_argument("--seed", type=int, default=GRAINE)
    ap.add_argument("--cooldown", type=int, default=COOLDOWN_S)
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--csv", type=Path,
                    default=RACINE / "data" / "incoming" / "energymap_runs_liu.csv")
    ap.add_argument("--log-dir", type=Path,
                    default=RACINE / "data" / "raw" / "logs")
    ap.add_argument("--plan-out", type=Path,
                    default=RACINE / "data" / "run_plan_liu.csv")
    ap.add_argument("--dry-run", action="store_true",
                    help="afficher le plan sans rien executer")
    args = ap.parse_args()

    lignes = construire_plan(args.seed, args.repetitions, args.sequences)
    afficher_plan(lignes)

    args.plan_out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.plan_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)
    print(f"\nPlan ecrit -> {args.plan_out}")

    if args.dry_run:
        print("\n--dry-run : rien n'a ete execute.")
        return 0

    if not args.tmc2_root or not args.dataset_root:
        sys.exit("\n--tmc2-root et --dataset-root sont requis pour executer "
                 "(ou utiliser --dry-run).")

    duree = len(lignes) * (200 + args.cooldown) / 60
    print(f"\nDuree estimee : ~{duree:.0f} min "
          f"({len(lignes)} executions + cooldown)")
    print("Demarrage dans 5 s — Ctrl+C pour annuler.")
    time.sleep(5)

    debut = datetime.now(timezone.utc)
    echecs = lancer(lignes, args.tmc2_root, args.dataset_root,
                    args.csv, args.log_dir, args.cooldown,
                    prechauffe=not args.no_warmup)

    with open(args.plan_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)

    print("\n" + "=" * 72)
    print(f"TERMINE en {(datetime.now(timezone.utc) - debut).total_seconds() / 60:.1f} min")
    print(f"  mesures -> {args.csv}")
    print(f"  plan    -> {args.plan_out}")
    if echecs:
        print(f"\n  {len(echecs)} ECHEC(S) — consignes, jamais supprimes :")
        for rid, seq, code in echecs:
            print(f"    {rid} {seq} (code {code})")
    print("=" * 72)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
