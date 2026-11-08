#!/usr/bin/env python3
"""Courbes cout-debit — temps et energie en fonction du bitrate.

    python analysis/fig_rate_cost.py
    python analysis/fig_rate_cost.py --metric energy_j --out figures/

CE QUE CES FIGURES MONTRENT, ET POURQUOI ELLES SONT NOUVELLES
-------------------------------------------------------------
Les articles de reference tracent le debit en X et le PSNR en Y :
« quelle qualite pour quelle taille ? ».

Ici, meme axe X, mais le COUT en Y :
« quand on augmente la qualite, qu'est-ce que ca coute ? »

Et une courbe PAR ETAPE, ce qu'aucun article verifie ne publie.
L'hypothese a lire sur la figure :

    video_encoding doit CROITRE avec le debit — plus de donnees a
    compresser, et le QP baisse.
    patch_generation doit rester PLAT — la segmentation travaille sur
    la geometrie d'entree, elle ignore le QP.

Si les deux courbes se croisent, le goulot d'etranglement CHANGE selon
le point de fonctionnement. C'est un resultat exploitable : optimiser
patch_generation n'a de sens qu'a bas debit.

CE QUI EST REFUSE
-----------------
Une execution sans bitrate n'est pas tracee. Pas d'estimation, pas de
valeur par defaut : un point invente sur un axe X fausserait toute la
courbe, et personne ne le verrait.
"""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats as sps  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

from incertitude import barres_erreur, marquer_points_sans_ic  # noqa: E402

from schema import STAGES, DEFAULT_STAGE_FILE, DEFAULT_METADATA_FILE  # noqa: E402
from palette import theme, stage_colors  # noqa: E402
from figures import style_axes  # noqa: E402

UNITES = {"wall_ms": ("secondes", 1000.0),
          "user_ms": ("secondes CPU", 1000.0),
          "energy_j": ("joules", 1.0)}


def ci95(valeurs):
    """Demi-largeur de l'IC 95 %. NaN si n < 2 — jamais 0."""
    v = np.asarray([x for x in valeurs if np.isfinite(x)], dtype=float)
    if len(v) < 2:
        return float("nan")
    sem = sps.sem(v)
    if not np.isfinite(sem) or sem == 0:
        return 0.0
    return float(sem * sps.t.ppf(0.975, len(v) - 1))


def charger(stage_path, meta_path, metrique):
    """Joint mesures et metadonnees, et exige un bitrate exploitable."""
    stages = pd.read_csv(stage_path, dtype=str, keep_default_na=False, na_values=[""])
    meta = pd.read_csv(meta_path, dtype=str, keep_default_na=False, na_values=[""])

    if "total_rate_bpp" not in meta.columns:
        sys.exit(
            "Colonne `total_rate_bpp` absente des metadonnees.\n"
            "Ces courbes demandent le lot de balayage de debit :\n"
            "    python3 harness/run_rate_sweep.py --tmc2-root ... --dataset-root ...\n"
            "Voir docs/GUIDE_MOHAMED_COURBES_DEBIT.md."
        )

    stages[metrique] = pd.to_numeric(stages[metrique], errors="coerce")
    meta["bpp"] = pd.to_numeric(meta["total_rate_bpp"], errors="coerce")

    avant = meta["run_id"].nunique()
    meta = meta[meta["bpp"].notna() & (meta["bpp"] > 0)]
    apres = meta["run_id"].nunique()
    if apres < avant:
        print(f"  {avant - apres} execution(s) sans bitrate exploitable : EXCLUES. "
              f"Aucun point n'est estime.")
    if meta.empty:
        sys.exit("Aucune execution ne porte de bitrate — rien a tracer.")

    # Une observation = une execution. Les GOF d'une meme execution ne
    # sont pas independants : on les somme avant d'agreger.
    par_run = (stages.groupby(["run_id", "stage"], as_index=False)[metrique]
                     .sum(min_count=1))
    return par_run.merge(
        meta[["run_id", "sequence", "bpp", "config_id"]], on="run_id", how="inner")


def agreger(df, metrique, diviseur):
    """Moyenne et IC 95 % par (sequence, bpp, etape)."""
    lignes = []
    for (seq, bpp, stage), grp in df.groupby(["sequence", "bpp", "stage"]):
        vals = grp[metrique].dropna().tolist()
        if not vals:
            continue
        lignes.append({
            "sequence": seq, "bpp": bpp, "stage": stage,
            "n": len(vals),
            "valeur": float(np.mean(vals)) / diviseur,
            "ci95": ci95(vals) / diviseur,
        })
    return pd.DataFrame(lignes)


def figure_par_etape(agg, metrique, out, dark):
    """Une sous-figure par sequence ; une courbe par etape.

    Meme disposition en grille que les figures debit-distorsion des
    articles, pour que la comparaison visuelle soit immediate.
    """
    t, colors = theme(dark), stage_colors(dark)
    unite, _ = UNITES[metrique]
    seqs = sorted(agg["sequence"].unique())
    if not seqs:
        return None

    ncols = min(2, len(seqs))
    nrows = (len(seqs) + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(5.6 * ncols, 4.0 * nrows),
                             squeeze=False)

    notes_ic = set()
    for idx, seq in enumerate(seqs):
        ax = axes[idx // ncols][idx % ncols]
        sous = agg[agg["sequence"] == seq]

        for stage in STAGES:
            d = sous[sous["stage"] == stage].sort_values("bpp")
            if d.empty:
                continue
            # Un IC manquant (n<2) ne doit PAS devenir une barre de
            # longueur nulle : ca se lirait "mesure tres precisement".
            # Le point est trace puis entoure en creux.
            yerr, sans_ic, note_ic = barres_erreur(d["ci95"])
            ax.errorbar(d["bpp"], d["valeur"],
                        yerr=yerr,
                        marker="o", markersize=4, linewidth=1.6,
                        color=colors[stage], label=stage,
                        capsize=2.5, elinewidth=0.9)
            marquer_points_sans_ic(ax, d["bpp"], d["valeur"], sans_ic,
                                   colors[stage])
            if note_ic:
                notes_ic.add(note_ic.split(" — ")[1])

        ax.set_title(seq, loc="left", pad=8)
        ax.grid(True, color=t["grid"], linewidth=0.6)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="bitrate total (bpp)", ylabel=unite)

    for j in range(len(seqs), nrows * ncols):
        axes[j // ncols][j % ncols].set_visible(False)

    # Legende collectee sur TOUS les panneaux, pas seulement le premier.
    #
    # La boucle par etape saute une etape absente de la sequence
    # courante (`if d.empty: continue`). Ne lire que axes[0][0] donnait
    # donc une legende reduite aux etapes presentes dans la PREMIERE
    # sequence : une etape tracee ailleurs apparaissait en couleur, sans
    # cle. Et ici la couleur est le seul canal qui identifie une etape —
    # la courbe devenait illisible.
    poignees, etiquettes = [], []
    for rangee in axes:
        for ax_i in rangee:
            for h, lab in zip(*ax_i.get_legend_handles_labels()):
                if lab not in etiquettes:
                    poignees.append(h)
                    etiquettes.append(lab)
    # Ordre du contrat plutot qu'ordre de rencontre : stable d'une
    # figure a l'autre.
    rang = {nom: i for i, nom in enumerate(STAGES)}
    paires = sorted(zip(etiquettes, poignees),
                    key=lambda c: rang.get(c[0], len(rang)))
    etiquettes = [c[0] for c in paires]
    poignees = [c[1] for c in paires]

    fig.legend(poignees, etiquettes, loc="lower center",
               ncol=min(4, len(etiquettes)), frameon=False,
               fontsize=8.5, labelcolor=t["ink_soft"],
               bbox_to_anchor=(0.5, 0.035))

    n_min = int(agg["n"].min())
    note = (f"Moyenne sur {n_min} repetition(s) minimum, barres = IC 95 %. "
            f"Une ligne = une etape du pipeline.")
    if metrique == "energy_j":
        note += (" Etapes sans mesure d'energie exclues, jamais comptees "
                 "comme zero.")
    if notes_ic:
        # Honnetete de lecture : dire qu'une barre absente n'est pas
        # une barre nulle.
        note += " Cercles en creux = " + " ; ".join(sorted(notes_ic)) + "."
    # Sous la legende, jamais dessus : la note se lit, elle ne gene pas.
    fig.text(0.01, 0.008, note, fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.105, 1, 1))
    p = out / f"fig5_rate_cost_{metrique}.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def figure_totaux(agg, metrique, out, dark):
    """Cout TOTAL par execution vs debit — une courbe par sequence.

    C'est la figure la plus proche, dans sa forme, des courbes
    debit-distorsion publiees : un trace par sequence, le debit en X.
    """
    t = theme(dark)
    unite, _ = UNITES[metrique]

    # `sum()` additionne les etapes PRESENTES, pas forcement les 7.
    # Avec le filtre RAPL, une etape courte arrive vide : le total porte
    # alors sur moins d'etapes. On compte donc combien en portent chaque
    # point, pour pouvoir le DIRE au lieu d'annoncer "les 7 etapes".
    tot = (agg.groupby(["sequence", "bpp"], as_index=False)
              .agg(valeur=("valeur", "sum"), n=("n", "min"),
                   n_etapes=("stage", "nunique")))
    if tot.empty:
        return None

    etapes_min = int(tot["n_etapes"].min())
    etapes_max = int(tot["n_etapes"].max())
    # Couverture inegale = points non comparables entre eux. A signaler
    # dans la figure, pas seulement dans un journal.
    couverture_inegale = etapes_min != etapes_max

    couleurs = ["#2f7ed8", "#f28e2b", "#59a14f", "#e15759", "#b07aa1"]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))

    for i, seq in enumerate(sorted(tot["sequence"].unique())):
        d = tot[tot["sequence"] == seq].sort_values("bpp")
        ax.plot(d["bpp"], d["valeur"], marker="o", markersize=5,
                linewidth=1.8, color=couleurs[i % len(couleurs)], label=seq)
        # Etiquette directe : la couleur ne porte jamais seule l'information.
        der = d.iloc[-1]
        ax.annotate(seq, (der["bpp"], der["valeur"]),
                    textcoords="offset points", xytext=(6, 0),
                    fontsize=8.5, color=couleurs[i % len(couleurs)],
                    va="center")

    ax.set_title(f"Cout total d'encodage en fonction du debit",
                 loc="left", pad=12)
    ax.grid(True, color=t["grid"], linewidth=0.6)
    ax.set_axisbelow(True)
    ax.margins(x=0.14)
    style_axes(ax, t, xlabel="bitrate total (bpp)", ylabel=unite)

    if couverture_inegale:
        porte = (f"Somme de {etapes_min} a {etapes_max} etapes selon le point "
                 f"(sur 7) : les points ne portent PAS le meme perimetre et "
                 f"ne sont pas strictement comparables.")
    elif etapes_max < len(STAGES):
        porte = (f"Somme de {etapes_max} etapes sur {len(STAGES)} — "
                 f"les autres n'ont pas de mesure exploitable.")
    else:
        porte = f"Somme des {len(STAGES)} etapes par execution."
    fig.text(0.01, 0.015,
             porte + " Barres omises ici pour la lisibilite : voir fig5 "
                     "pour le detail par etape avec IC 95 %.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    p = out / f"fig6_rate_cost_total_{metrique}.png"
    fig.savefig(p, facecolor=t["surface"])
    plt.close(fig)
    return p


def lire_tendances(agg, metrique):
    """Affiche, par etape, si le cout croit avec le debit.

    C'est le test de l'hypothese, en texte : une pente positive nette
    pour video_encoding, une pente plate pour patch_generation.
    """
    print("\nTENDANCE PAR ETAPE — le cout croit-il avec le debit ?")
    print("-" * 74)
    print(f"{'etape':<20}{'r median':>11}{'variation':>12}{'lecture':>31}")
    print("-" * 74)

    # La tendance se calcule PAR SEQUENCE, puis on agrege.
    #
    # Melanger les sequences fausserait tout : soldier coute ~25 % de
    # plus que loot a tous les debits, et cet ecart ENTRE sequences
    # serait compte comme une variation DUE AU DEBIT. Une etape plate
    # paraitrait alors variable.
    for stage in STAGES:
        rs, variations = [], []
        for seq, sous in agg[agg["stage"] == stage].groupby("sequence"):
            g = sous.groupby("bpp")["valeur"].mean().sort_index()
            if len(g) < 3 or g.mean() == 0:
                continue
            r, _ = sps.pearsonr(g.index.values, g.values)
            rs.append(r)
            variations.append((g.max() - g.min()) / g.mean())
        if not rs:
            continue

        r_med = float(np.median(rs))
        var_med = float(np.median(variations))

        # L'amplitude prime sur la correlation : une etape dont le cout
        # varie de moins de 10 % est PLATE, meme si un r eleve ressort
        # du seul bruit de mesure.
        if var_med < 0.10:
            lecture = "PLAT (independant du debit)"
        elif r_med > 0.8:
            lecture = "croit avec le debit"
        elif r_med < -0.8:
            lecture = "decroit"
        else:
            lecture = "non monotone"
        print(f"{stage:<20}{r_med:>11.3f}{var_med * 100:>11.1f}%{lecture:>31}")

    print("-" * 74)
    print("  Calcul par sequence puis median : melanger les sequences")
    print("  compterait leur ecart de cout comme un effet du debit.")
    print("  PLAT = variation < 10 % de la moyenne sur toute la plage.")


def main():
    ap = argparse.ArgumentParser(
        description="Trace le cout (temps, energie) en fonction du debit.")
    ap.add_argument("--stages", default=DEFAULT_STAGE_FILE)
    ap.add_argument("--metadata", default=DEFAULT_METADATA_FILE)
    ap.add_argument("--metric", default="wall_ms",
                    choices=["wall_ms", "user_ms", "energy_j"])
    ap.add_argument("--out", type=Path, default=RACINE / "figures")
    ap.add_argument("--dark", action="store_true")
    args = ap.parse_args()

    unite, diviseur = UNITES[args.metric]
    print(f"Courbes cout-debit — metrique : {args.metric} ({unite})")

    df = charger(args.stages, args.metadata, args.metric)
    if args.metric == "energy_j":
        avant = len(df)
        df = df[df[args.metric].notna()]
        print(f"  energie : {len(df)}/{avant} ligne(s) mesurees. "
              f"Les vides sont EXCLUS, jamais traites comme zero.")
        if df.empty:
            sys.exit("Aucune mesure d'energie — figure NON produite (volontaire).")

    agg = agreger(df, args.metric, diviseur)
    if agg.empty:
        sys.exit("Rien a tracer apres agregation.")

    debits = sorted(agg["bpp"].unique())
    print(f"  points de debit : {len(debits)}")
    if len(debits) < 2:
        sys.exit("Il faut au moins 2 points de debit pour tracer une courbe.\n"
                 "Lancer le balayage : harness/run_rate_sweep.py")

    args.out.mkdir(parents=True, exist_ok=True)
    for p in (figure_par_etape(agg, args.metric, args.out, args.dark),
              figure_totaux(agg, args.metric, args.out, args.dark)):
        if p:
            print(f"  ecrit -> {p}")

    lire_tendances(agg, args.metric)
    return 0


if __name__ == "__main__":
    sys.exit(main())
