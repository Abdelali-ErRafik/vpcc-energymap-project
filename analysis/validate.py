#!/usr/bin/env python3
"""Validateur des fichiers de mesures — tâche B2.

Répond à une seule question : ces données sont-elles exploitables ?

    python analysis/validate.py
    python analysis/validate.py --stages data/raw/stage_measurements.csv \
                                --metadata data/raw/run_metadata.csv

Code de sortie 0 si tout est valide, 1 sinon — utilisable en CI.

Le contrôle le plus important de ce fichier est celui des énergies :
un `energy_j` vide signifie "non mesuré", jamais "zéro joule". Une
colonne d'énergie entièrement à zéro est presque toujours le symptôme
d'un pipeline qui a confondu les deux.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# La console Windows utilise cp1252 par defaut et leve une
# UnicodeEncodeError sur les accents francais. On force UTF-8 pour que le
# meme script tourne a l'identique sur Fedora et sur Windows.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import (  # noqa: E402
    STAGES, PLATFORMS, ENERGY_DOMAINS,
    STAGE_REQUIRED, METADATA_REQUIRED,
    DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE,
)


class Report:
    """Collecte erreurs et avertissements, puis les affiche groupés."""

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.notes = []

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def note(self, msg):
        self.notes.append(msg)

    @property
    def ok(self):
        return not self.errors

    def show(self):
        # ASCII uniquement : la console Windows par defaut (cp1252) leve une
        # UnicodeEncodeError sur les symboles comme U+26A0. Le code doit
        # tourner identiquement sur Fedora et sur Windows.
        for m in self.notes:
            print(f"  [info] {m}")
        for m in self.warnings:
            print(f"  [WARN] {m}")
        for m in self.errors:
            print(f"  [FAIL] {m}")
        print()
        if self.ok and not self.warnings:
            print("RESULTAT : valide.")
        elif self.ok:
            print(f"RESULTAT : valide, avec {len(self.warnings)} avertissement(s).")
        else:
            print(f"RESULTAT : INVALIDE - {len(self.errors)} erreur(s), "
                  f"{len(self.warnings)} avertissement(s).")


def check_columns(df, required, name, rep):
    missing = [c for c in required if c not in df.columns]
    if missing:
        rep.error(f"{name} : colonnes obligatoires manquantes : {missing}")
        return False
    return True


def check_stages(df, rep):
    """Noms d'étapes dans la liste fermée."""
    seen = set(df["stage"].dropna().unique())
    unknown = sorted(seen - set(STAGES))
    if unknown:
        rep.error(
            f"noms d'étapes inconnus : {unknown}. "
            f"Attendus : {list(STAGES)}. "
            f"Pour ajouter un regroupement, modifier analysis/schema.py ET "
            f"documenter la raison dans docs/DATA_SCHEMA.md."
        )


def check_platforms(df, name, rep):
    seen = set(df["platform"].dropna().unique())
    unknown = sorted(seen - set(PLATFORMS))
    if unknown:
        rep.error(f"{name} : plateformes inconnues : {unknown}. Attendues : {list(PLATFORMS)}.")


def check_durations(df, rep):
    """Durées strictement positives, et user/wall cohérents."""
    for col in ("wall_ms", "user_ms"):
        if col not in df.columns:
            continue
        numeric = pd.to_numeric(df[col], errors="coerce")
        bad = df[numeric.isna() | (numeric <= 0)]
        if len(bad):
            ids = bad[["run_id", "gof_id", "stage"]].head(5).to_dict("records")
            rep.error(f"{col} : {len(bad)} valeur(s) nulle(s), négative(s) ou non numérique(s). "
                      f"Exemples : {ids}")


def check_duplicates(df, rep):
    key = ["run_id", "gof_id", "stage"]
    if not all(k in df.columns for k in key):
        return
    dups = df[df.duplicated(subset=key, keep=False)]
    if len(dups):
        rep.error(f"{len(dups)} ligne(s) en double sur (run_id, gof_id, stage). "
                  f"Exemples : {dups[key].head(5).to_dict('records')}")


def check_energy(df, rep):
    """Le contrôle central : énergie vide ≠ énergie nulle."""
    if "energy_j" not in df.columns:
        rep.warn("colonne energy_j absente — aucune mesure d'énergie dans ce fichier.")
        return

    raw = df["energy_j"]
    is_blank = raw.isna() | (raw.astype(str).str.strip() == "")
    numeric = pd.to_numeric(raw, errors="coerce")

    measured = (~is_blank).sum()
    blank = is_blank.sum()
    rep.note(f"énergie : {measured} mesure(s), {blank} cellule(s) vide(s) (= non mesuré).")

    # Un zéro explicite est presque toujours une erreur : il prétend
    # qu'une étape n'a consommé aucune énergie.
    zeros = df[(~is_blank) & (numeric == 0)]
    if len(zeros):
        rep.error(
            f"{len(zeros)} ligne(s) avec energy_j = 0. Un zéro affirme « mesuré, et l'étape "
            f"n'a rien consommé » — ce qui est faux. Pour « non mesuré », laisser la cellule VIDE."
        )

    negatives = df[(~is_blank) & (numeric < 0)]
    if len(negatives):
        rep.error(f"{len(negatives)} ligne(s) avec energy_j négatif — probable débordement de "
                  f"compteur RAPL non géré (le compteur revient à zéro et doit être corrigé).")

    # energy_domain obligatoire dès qu'une énergie est présente
    if "energy_domain" in df.columns:
        dom = df["energy_domain"]
        dom_blank = dom.isna() | (dom.astype(str).str.strip() == "")
        orphan = df[(~is_blank) & dom_blank]
        if len(orphan):
            rep.error(f"{len(orphan)} ligne(s) ont une énergie sans energy_domain. "
                      f"Le périmètre de mesure doit toujours être déclaré.")
        unknown = sorted(set(dom[~dom_blank].unique()) - set(ENERGY_DOMAINS))
        if unknown:
            rep.error(f"energy_domain inconnu(s) : {unknown}. Attendus : {list(ENERGY_DOMAINS)}.")


def check_completeness(df, rep):
    """Chaque (run_id, gof_id) doit porter les 7 étapes."""
    if not all(c in df.columns for c in ("run_id", "gof_id", "stage")):
        return
    expected = set(STAGES)
    incomplete = []
    for (run, gof), grp in df.groupby(["run_id", "gof_id"]):
        missing = expected - set(grp["stage"])
        if missing:
            incomplete.append((run, gof, sorted(missing)))
    if incomplete:
        shown = incomplete[:5]
        rep.warn(
            f"{len(incomplete)} exécution(s)×GOF incomplète(s) — étapes manquantes. "
            f"Elles sont signalées INCOMPLÈTES, jamais traitées comme ayant duré 0 ms. "
            f"Exemples : {shown}"
        )


def check_metadata_link(stages, meta, rep):
    """Toute mesure doit se rattacher à une exécution décrite."""
    if "run_id" not in meta.columns:
        return
    known = set(meta["run_id"])
    used = set(stages["run_id"])

    orphan = sorted(used - known)
    if orphan:
        rep.error(f"{len(orphan)} run_id présent(s) dans les mesures mais absent(s) des "
                  f"métadonnées : {orphan[:10]}")

    unused = sorted(known - used)
    if unused:
        rep.warn(f"{len(unused)} exécution(s) décrite(s) sans aucune mesure : {unused[:10]} "
                 f"(échec d'exécution ? à consigner dans `notes` plutôt qu'à supprimer)")

    # La plateforme doit être la même des deux côtés pour un run donné
    if "platform" in stages.columns and "platform" in meta.columns:
        m = meta.set_index("run_id")["platform"].to_dict()
        mismatch = []
        for run, grp in stages.groupby("run_id"):
            if run in m:
                sp = set(grp["platform"])
                if sp != {m[run]}:
                    mismatch.append((run, sorted(sp), m[run]))
        if mismatch:
            rep.error(f"plateforme incohérente entre mesures et métadonnées : {mismatch[:5]}")


def check_randomisation(meta, rep):
    """run_index doit refléter un ordre randomisé, pas l'ordre de saisie."""
    if "run_index" not in meta.columns or len(meta) < 4:
        return
    idx = pd.to_numeric(meta["run_index"], errors="coerce")
    if idx.isna().any():
        rep.warn("run_index contient des valeurs non numériques.")
        return

    # Ce qui compte n'est PAS l'ordre des lignes dans le fichier (le
    # generateur peut tres bien les ecrire deja triees), mais si les
    # configurations ont ete GROUPEES pendant l'execution : toutes les
    # mesures de A, puis toutes celles de B. Sur un CPU qui chauffe, un
    # ordre groupe produit jusqu'a 84 % de faux positifs.
    #
    # Test : en triant par run_index (= ordre reel d'execution), les
    # configurations doivent alterner, pas former des blocs.
    group_cols = [c for c in ("sequence", "threads", "config_id") if c in meta.columns]
    if not group_cols or len(meta) < 6:
        return

    ordered = meta.sort_values("run_index")
    signature = (ordered[group_cols].fillna("").astype(str)
                 .agg("|".join, axis=1).tolist())

    # Nombre de transitions entre configurations differentes.
    switches = sum(1 for a, b in zip(signature, signature[1:]) if a != b)
    distinct = len(set(signature))
    # Un ordre parfaitement groupe donne exactement (distinct - 1) transitions.
    if distinct > 1 and switches <= distinct - 1:
        rep.warn(
            f"les configurations semblent GROUPEES dans l'ordre d'execution "
            f"({switches} alternance(s) pour {distinct} configurations distinctes). "
            f"Un ordre groupe confond la derive thermique avec un effet de configuration. "
            f"Melanger l'ordre des executions, avec une graine consignee."
        )
    if "seed" in meta.columns and meta["seed"].isna().all():
        rep.warn("aucune graine (seed) consignée — l'ordre randomisé ne sera pas reproductible.")


def validate(stage_path, meta_path):
    rep = Report()

    if not Path(stage_path).exists():
        print(f"Fichier de mesures introuvable : {stage_path}")
        return False
    stages = pd.read_csv(stage_path, dtype=str, keep_default_na=False, na_values=[""])
    rep.note(f"mesures : {len(stages)} ligne(s) depuis {stage_path}")

    meta = None
    if Path(meta_path).exists():
        meta = pd.read_csv(meta_path, dtype=str, keep_default_na=False, na_values=[""])
        rep.note(f"métadonnées : {len(meta)} exécution(s) depuis {meta_path}")
    else:
        rep.error(f"métadonnées introuvables : {meta_path}")

    if check_columns(stages, STAGE_REQUIRED, "mesures", rep):
        check_stages(stages, rep)
        check_platforms(stages, "mesures", rep)
        check_durations(stages, rep)
        check_duplicates(stages, rep)
        check_energy(stages, rep)
        check_completeness(stages, rep)

    if meta is not None and check_columns(meta, METADATA_REQUIRED, "métadonnées", rep):
        check_platforms(meta, "métadonnées", rep)
        check_metadata_link(stages, meta, rep)
        check_randomisation(meta, rep)

    print()
    rep.show()
    return rep.ok


def main():
    ap = argparse.ArgumentParser(description="Valide les fichiers de mesures V-PCC EnergyMap.")
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    args = ap.parse_args()
    sys.exit(0 if validate(args.stages, args.metadata) else 1)


if __name__ == "__main__":
    main()
