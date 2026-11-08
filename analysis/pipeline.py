#!/usr/bin/env python3
"""Chaine d'analyse complete — tache B5.

    python analysis/pipeline.py

Une seule commande qui regenere TOUTE l'analyse depuis data/raw/ :

    1. lecture du plan d'executions (si present)
    2. verification que chaque mesure a ses metadonnees
    3. validation des donnees brutes
    4. consolidation -> data/processed/
    5. tableaux        -> results/
    6. figures         -> figures/
    7. rapport des executions ratees ou incompletes

POURQUOI UNE SEULE COMMANDE
---------------------------
Enchainer les etapes a la main, c'est oublier la validation un jour de
fatigue et publier des figures calculees sur des donnees invalides.
Rien ne plante : les images sortent, elles sont simplement fausses.

Ici l'ordre est force par le code. Si la validation echoue, la chaine
s'arrete AVANT de produire la moindre figure.

    --skip-validation  n'existe pas, et c'est volontaire.

CE QUI N'EST PAS FAIT ICI
-------------------------
Ce script ne lance aucun encodage : il part des mesures deja ecrites
dans data/raw/. L'ORDRE dans lequel les encodages doivent etre lances
est produit par harness/runner.py (tache A5), avant toute mesure.
"""

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from schema import STAGES, DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402

PLAN = RACINE / "data" / "run_plan.csv"
PROCESSED = RACINE / "data" / "processed"
RESULTS = RACINE / "results"
FIGURES = RACINE / "figures"


class Etape:
    """Trace l'avancement et retient la premiere erreur bloquante."""

    def __init__(self):
        self.n = 0
        self.avertissements = []

    def titre(self, texte):
        self.n += 1
        print(f"\n[{self.n}] {texte}")
        print("-" * 70)

    def ok(self, texte):
        print(f"    OK   {texte}")

    def warn(self, texte):
        print(f"    WARN {texte}")
        self.avertissements.append(texte)

    def stop(self, texte):
        print(f"\n    ECHEC : {texte}")
        print("\n" + "=" * 70)
        print("CHAINE INTERROMPUE — aucune figure n'a ete produite.")
        print("Corriger le probleme ci-dessus, puis relancer.")
        print("=" * 70)
        sys.exit(1)


def une_seule_configuration(chemin_meta):
    """Vrai si le lot ne contient qu'UNE configuration (sequence, config, threads).

    Le plan randomise sert a empecher que des configurations differentes soient
    executees en blocs (derive thermique confondue avec un effet de config).
    Avec une seule configuration, il n'y a rien a melanger : l'absence de plan
    n'est pas un probleme de methode, juste un fait a mentionner.
    """
    try:
        meta = pd.read_csv(chemin_meta, dtype=str)
    except Exception:
        return False
    cols = [c for c in ("sequence", "config_id", "threads") if c in meta.columns]
    if not cols or len(meta) == 0:
        return False
    return len(meta[cols].fillna("").drop_duplicates()) == 1


def lire_plan(e, chemin_meta=None):
    """Le plan d'executions, s'il existe.

    Absent, ce n'est pas bloquant : on peut analyser des mesures sans
    avoir conserve le plan. Avertissement seulement si le lot melange
    plusieurs configurations (sinon il n'y a rien a randomiser).
    """
    e.titre("Plan d'executions")
    if not PLAN.exists():
        if chemin_meta and une_seule_configuration(chemin_meta):
            e.ok("pas de plan (run_plan.csv), mais le lot ne contient qu'UNE configuration : "
                 "rien a randomiser. A mentionner dans le rapport.")
        else:
            e.warn(f"aucun plan trouve ({PLAN.name}) — impossible de detecter "
                   f"les executions prevues mais absentes.")
        return None
    plan = pd.read_csv(PLAN, dtype=str)
    e.ok(f"{len(plan)} execution(s) prevue(s) dans {PLAN.name}")
    return plan


def charger(e, stage_path, meta_path):
    e.titre("Lecture des donnees brutes")
    for p, nom in ((stage_path, "mesures"), (meta_path, "metadonnees")):
        if not Path(p).exists():
            e.stop(f"{nom} introuvable : {p}")
    stages = pd.read_csv(stage_path, dtype=str, keep_default_na=False, na_values=[""])
    meta = pd.read_csv(meta_path, dtype=str, keep_default_na=False, na_values=[""])
    e.ok(f"{len(stages)} ligne(s) de mesures")
    e.ok(f"{len(meta)} execution(s) decrite(s)")
    return stages, meta


def verifier_metadonnees(e, stages, meta):
    """Chaque mesure doit se rattacher a une execution decrite.

    C'est bloquant : une mesure sans metadonnees est inexploitable, on
    ignore la sequence, la machine, le nombre de threads.
    """
    e.titre("Correspondance mesures <-> metadonnees")
    connues = set(meta["run_id"])
    utilisees = set(stages["run_id"])

    orphelines = sorted(utilisees - connues)
    if orphelines:
        e.stop(f"{len(orphelines)} execution(s) mesuree(s) sans metadonnees : "
               f"{orphelines[:10]}")
    e.ok("toutes les mesures ont leurs metadonnees")

    sans_mesure = sorted(connues - utilisees)
    if sans_mesure:
        e.warn(f"{len(sans_mesure)} execution(s) decrite(s) sans aucune mesure : "
               f"{sans_mesure[:10]} (echec d'encodage ? a consigner dans `notes`)")
    return sans_mesure


def valider(e, stage_path, meta_path):
    """Lance le validateur. Son code de sortie decide de la suite.

    On reutilise analysis/validate.py tel quel plutot que de reecrire
    les controles : un seul endroit ou la regle existe.
    """
    e.titre("Validation des donnees")
    r = subprocess.run(
        [sys.executable, str(RACINE / "analysis" / "validate.py"),
         "--stages", str(stage_path), "--metadata", str(meta_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    for ligne in (r.stdout or "").splitlines():
        if ligne.strip():
            print(f"    | {ligne}")
    if r.returncode != 0:
        e.stop("les donnees sont invalides (voir ci-dessus).")
    e.ok("donnees valides")


def consolider(e, stages, meta):
    """Jointure mesures + metadonnees -> un fichier unique exploitable.

    C'est ce fichier que l'on ouvre pour inspecter, pas les deux bruts.
    """
    e.titre("Consolidation")
    PROCESSED.mkdir(parents=True, exist_ok=True)

    colonnes_meta = [c for c in meta.columns if c not in ("platform",)]
    fusion = stages.merge(meta[colonnes_meta], on="run_id", how="left")

    sortie = PROCESSED / "measurements_joined.csv"
    fusion.to_csv(sortie, index=False)
    e.ok(f"{len(fusion)} ligne(s) -> {sortie.relative_to(RACINE)}")
    return fusion


def executions_incompletes(e, stages):
    """Une execution x GOF qui ne porte pas les 7 etapes.

    Signale, jamais corrige : une etape manquante n'a PAS dure 0 ms.
    """
    e.titre("Executions incompletes")
    attendues = set(STAGES)
    manquantes = []
    for (run, gof), grp in stages.groupby(["run_id", "gof_id"]):
        absentes = attendues - set(grp["stage"])
        if absentes:
            manquantes.append((run, gof, sorted(absentes)))
    if manquantes:
        e.warn(f"{len(manquantes)} execution(s) x GOF incomplete(s)")
        for run, gof, absentes in manquantes[:5]:
            print(f"         {run} gof={gof} : manque {', '.join(absentes)}")
    else:
        e.ok("toutes les executions portent les 7 etapes")
    return manquantes


def produire(e, stage_path, meta_path, metriques):
    """Tableaux puis figures, en reutilisant stats.py et figures.py."""
    e.titre("Tableaux de synthese")
    RESULTS.mkdir(parents=True, exist_ok=True)
    for metrique in metriques:
        sortie = RESULTS / f"summary_{metrique}.csv"
        r = subprocess.run(
            [sys.executable, str(RACINE / "analysis" / "stats.py"),
             "--stages", str(stage_path), "--metadata", str(meta_path),
             "--metric", metrique, "--out", str(sortie)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r.returncode != 0:
            e.stop(f"stats.py a echoue sur {metrique} :\n{r.stderr}")
        if sortie.exists():
            e.ok(f"{metrique} -> {sortie.relative_to(RACINE)}")
        else:
            e.warn(f"{metrique} : aucun tableau produit (aucune mesure ?)")

    e.titre("Figures")
    FIGURES.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        [sys.executable, str(RACINE / "analysis" / "figures.py"),
         "--stages", str(stage_path), "--metadata", str(meta_path),
         "--out", str(FIGURES)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if r.returncode != 0:
        e.stop(f"figures.py a echoue :\n{r.stderr}")
    for ligne in (r.stdout or "").splitlines():
        if "->" in ligne or "NON produite" in ligne:
            print(f"    | {ligne.strip()}")
    e.ok("figures regenerees")


def _repetition(valeur):
    """Normalise `repeat` en chaine comparable, sans jamais planter.

    POURQUOI CE DETOUR
    ------------------
    `int(float(valeur))` plantait sur une cellule VIDE :

        ValueError: could not convert string to float: ''

    Et une cellule vide est legitime ici : l'adaptateur de format long
    (scripts/adapt_stage_energy.py) ecrit `repeat = ""` quand le lot de
    Mohamed ne note pas le numero de repetition. Faire tomber tout le
    pipeline sur cette absence serait disproportionne : le rapprochement
    plan <-> mesures doit juste traiter << repetition inconnue >> comme
    une categorie, pas comme une erreur fatale.

    L'absence reste VISIBLE (""), elle n'est pas convertie en 0 : un 0
    affirmerait << repetition numero 0 >> et pourrait se confondre avec
    une vraie premiere repetition.
    """
    if valeur is None:
        return ""
    texte = str(valeur).strip()
    if texte == "" or texte.lower() in ("nan", "none", "<na>"):
        return ""
    try:
        return str(int(float(texte)))
    except (TypeError, ValueError):
        return texte          # garde la valeur brute plutot que de planter


def cles_executions(df):
    """(sequence, config_id, repeat) de chaque ligne : cle de rapprochement
    plan <-> mesures qui ne depend pas du run_id (le harness de Mohamed
    genere des UUID, le plan des R001...)."""
    return {(str(r["sequence"]), str(r["config_id"]), _repetition(r["repeat"]))
            for _, r in df.iterrows()}


def prevues_non_mesurees(plan, stages, meta):
    """Executions du plan sans mesure. Rapproche par run_id si les identifiants
    coincident, sinon par (sequence, config_id, repeat)."""
    if set(plan["run_id"]) & set(stages["run_id"]):
        return sorted(set(plan["run_id"]) - set(stages["run_id"]))
    needed = {"sequence", "config_id", "repeat"}
    if not needed <= set(plan.columns) or not needed <= set(meta.columns):
        return sorted(plan["run_id"])
    mesurees = cles_executions(meta[meta["run_id"].isin(set(stages["run_id"]))])
    return sorted("|".join(k) for k in cles_executions(plan) - mesurees)


def rapport(e, plan, sans_mesure, incompletes, stages, meta=None, une_config=False):
    """Le compte rendu des executions ratees ou incompletes.

    Ecrit sur disque pour etre versionne : les echecs se consignent,
    ils ne se suppriment pas silencieusement (annexe C du sujet).
    """
    e.titre("Rapport des executions")
    RESULTS.mkdir(parents=True, exist_ok=True)
    chemin = RESULTS / "run_report.md"

    lignes = [
        "# Rapport des executions",
        "",
        f"> Genere par `analysis/pipeline.py` le {date.today().isoformat()}.",
        "> Les echecs sont consignes, jamais supprimes silencieusement.",
        "",
        "## Resume",
        "",
        f"- mesures : **{len(stages)}** ligne(s)",
        f"- executions mesurees : **{stages['run_id'].nunique()}**",
    ]

    if plan is not None:
        prevues = set(plan["run_id"])
        jamais = prevues_non_mesurees(plan, stages, meta if meta is not None else plan.iloc[0:0])
        lignes.append(f"- executions prevues au plan : **{len(prevues)}**")
        lignes += ["", "## Executions prevues mais jamais mesurees", ""]
        if jamais:
            lignes.append(f"**{len(jamais)}** manquante(s) — a expliquer :")
            lignes += [f"- `{r}`" for r in jamais[:50]]
        else:
            lignes.append("Aucune : toutes les executions prevues ont ete mesurees.")
    else:
        if une_config:
            msg = ("_Aucun plan (`data/run_plan.csv`) : le lot ne contient qu'une seule "
                   "configuration, executee en sequence (repetitions 1 a N). Il n'y a pas "
                   "d'ordre randomise a verifier._")
        else:
            msg = "_Aucun plan (`data/run_plan.csv`) : comparaison impossible._"
        lignes += ["", "## Executions prevues mais jamais mesurees", "", msg]

    lignes += ["", "## Executions decrites sans mesure", ""]
    if sans_mesure:
        lignes.append(f"**{len(sans_mesure)}** execution(s) ont des metadonnees "
                      "mais aucune mesure — probable echec d'encodage :")
        lignes += [f"- `{r}`" for r in sans_mesure[:50]]
    else:
        lignes.append("Aucune.")

    lignes += ["", "## Executions incompletes", "",
               "Une etape manquante est signalee ici, **jamais traitee comme "
               "ayant dure 0 ms**.", ""]
    if incompletes:
        lignes.append(f"**{len(incompletes)}** (execution x GOF) incomplete(s) :")
        lignes += [f"- `{run}` gof={gof} : manque {', '.join(a)}"
                   for run, gof, a in incompletes[:50]]
    else:
        lignes.append("Aucune : toutes portent les 7 etapes.")

    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    e.ok(f"-> {chemin.relative_to(RACINE)}")
    return chemin


def main():
    ap = argparse.ArgumentParser(
        description="Regenere toute l'analyse depuis data/raw/.")
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--metrics", nargs="+", default=["wall_ms", "energy_j"],
                    choices=["wall_ms", "user_ms", "energy_j"])
    args = ap.parse_args()

    print("=" * 70)
    print("CHAINE D'ANALYSE V-PCC ENERGYMAP")
    print("=" * 70)

    e = Etape()
    plan = lire_plan(e, args.metadata)
    stages, meta = charger(e, args.stages, args.metadata)
    sans_mesure = verifier_metadonnees(e, stages, meta)
    valider(e, args.stages, args.metadata)          # bloquant
    consolider(e, stages, meta)
    incompletes = executions_incompletes(e, stages)
    produire(e, args.stages, args.metadata, args.metrics)
    rapport(e, plan, sans_mesure, incompletes, stages, meta,
            une_seule_configuration(args.metadata))

    print("\n" + "=" * 70)
    if e.avertissements:
        print(f"TERMINE — {len(e.avertissements)} avertissement(s) :")
        for a in e.avertissements:
            print(f"  - {a}")
        print("\nCes points ne bloquent pas l'analyse, mais doivent etre")
        print("mentionnes dans le rapport : ils limitent ce qu'on peut conclure.")
    else:
        print("TERMINE — aucun avertissement.")
    print("=" * 70)


if __name__ == "__main__":
    main()
