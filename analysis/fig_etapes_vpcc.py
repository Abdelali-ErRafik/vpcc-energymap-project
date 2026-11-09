#!/usr/bin/env python3
"""Les 7 etapes V-PCC detaillees en sous-modules, avec repetitions.

    python analysis/fig_etapes_vpcc.py
    python analysis/fig_etapes_vpcc.py --source <stage_energy.csv> --out <dir>

CE QUE CE SCRIPT REPOND
-----------------------
« Mesurer chaque etape avec repetitions » — et pas seulement les 7 etapes du
contrat : chacune est ouverte sur les SOUS-MODULES que TMC2 execute a
l'interieur.

Exemple : `video_encoding` n'est pas une boite noire. Elle contient trois
encodages video distincts (geometrie, attribut, occupation), qui ne coutent
pas la meme chose et dont l'ordre CHANGE selon le mode.

Avec des repetitions, chaque chiffre porte un intervalle de confiance a 95 %.
Sans repetition, on ne saurait pas si un ecart est reel ou du bruit.

LA REGLE N1 DU CONTRAT
----------------------
Une energie non mesurable reste VIDE — jamais zero, jamais une valeur
inventee. Les etapes trop courtes (< 250 ms) sortent donc sans energie :
RAPL ne resout pas un intervalle aussi bref. Leur TEMPS, lui, reste valide.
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

from palette import theme  # noqa: E402
from figures import style_axes  # noqa: E402

# Les 7 etapes du contrat (B1), et les sous-modules TMC2 de chacune.
# L'ordre est celui du pipeline, pas l'ordre alphabetique : c'est ainsi
# qu'on lit un pipeline.
ARBRE = [
    ("patch_generation", ["patch_generation"]),
    ("packing", ["patch_packing"]),
    ("occupancy", ["occupancy_map_generation", "occupancy_video_generation"]),
    ("geometry_image", ["geometry_video_generation"]),
    ("attribute_image", ["attribute_video_generation"]),
    ("video_encoding", ["geometry_video_encoding_d0",
                        "attribute_video_encoding_t0",
                        "occupancy_video_encoding"]),
    ("reconstruction", ["point_cloud_reconstruction"]),
]

COURT = {
    "patch_generation": "patch_generation",
    "patch_packing": "patch_packing",
    "occupancy_map_generation": "occupancy_map_gen",
    "occupancy_video_generation": "occupancy_video_gen",
    "geometry_video_generation": "geometry_video_gen",
    "attribute_video_generation": "attribute_video_gen",
    "geometry_video_encoding_d0": "geometry_encoding",
    "attribute_video_encoding_t0": "attribute_encoding",
    "occupancy_video_encoding": "occupancy_encoding",
    "point_cloud_reconstruction": "reconstruction",
}

COULEURS = {
    "patch_generation": "#2f7ed8",
    "packing": "#8bbc21",
    "occupancy": "#910000",
    "geometry_image": "#f28e2b",
    "attribute_image": "#e15759",
    "video_encoding": "#1aadce",
    "reconstruction": "#9a60b4",
}


def ic95(valeurs):
    """Demi-largeur de l'IC 95 %. NaN si n < 2 — jamais zero.

    Un zero affirmerait « mesure, et parfaitement stable ». Avec une
    seule observation, l'incertitude n'est pas nulle : elle est
    INCONNUE.
    """
    v = np.asarray([x for x in valeurs if np.isfinite(x)], dtype=float)
    if len(v) < 2:
        return float("nan")
    return float(sps.sem(v) * sps.t.ppf(0.975, len(v) - 1))


def charger(source):
    d = pd.read_csv(source)
    for c in ("stage_wall_ms", "stage_energy_j"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d


def stats_sous_module(d, nom, mode):
    """(n, temps_moyen_s, ic_temps, energie_moyenne_J, ic_energie, n_energie)."""
    g = d[(d["stage_name"] == nom)
          & (d["case"].str.contains(mode, na=False))]
    if g.empty:
        return None

    t = (g["stage_wall_ms"] / 1000.0).dropna()
    # L'energie ne compte QUE les lignes exploitables : une cellule vide
    # est une absence de mesure, pas un zero.
    e = g.loc[g["measurement_status"] == "ok", "stage_energy_j"].dropna()

    return {
        "n": len(t),
        "t": t.mean() if len(t) else float("nan"),
        "t_ic": ic95(t),
        "n_e": len(e),
        "e": e.mean() if len(e) else float("nan"),
        "e_ic": ic95(e),
    }


def tableau(d, mode, titre):
    """Arborescence texte : 7 etapes, chacune ouverte en sous-modules."""
    lignes = [f"\n{titre}", "=" * 86,
              f"{'etape / sous-module':<40}{'n':>5}"
              f"{'temps (s)':>18}{'energie (J)':>22}",
              "-" * 86]

    for etape, sous in ARBRE:
        parts = [(n, stats_sous_module(d, n, mode)) for n in sous]
        parts = [(n, s) for n, s in parts if s]
        if not parts:
            continue

        # Total de l'etape : somme des sous-modules.
        t_tot = sum(s["t"] for _, s in parts if np.isfinite(s["t"]))
        e_vals = [s["e"] for _, s in parts if np.isfinite(s["e"])]
        e_tot = sum(e_vals) if e_vals else float("nan")
        e_txt = f"{e_tot:>12.1f}" if np.isfinite(e_tot) else f"{'VIDE':>12}"
        lignes.append(f"{etape:<40}{'':<5}{t_tot:>14.2f}    {e_txt}")

        for i, (nom, s) in enumerate(parts):
            branche = "`--" if i == len(parts) - 1 else "|--"
            t_txt = (f"{s['t']:>8.2f} +/-{s['t_ic']:>5.2f}"
                     if np.isfinite(s["t_ic"]) else f"{s['t']:>8.2f}      ")
            if np.isfinite(s["e"]):
                e_txt = f"{s['e']:>10.2f} +/-{s['e_ic']:>6.2f} (n={s['n_e']})"
            else:
                # Honnete : on dit POURQUOI c'est vide.
                e_txt = f"{'VIDE — etape < 250 ms':>30}"
            lignes.append(f"  {branche} {COURT.get(nom, nom):<35}"
                          f"{s['n']:>4} {t_txt}  {e_txt}")

    return "\n".join(lignes)


def figure_arbre(d, mode, titre, nom_fichier, out, dark=False):
    """Barres horizontales : sous-modules groupes par etape du contrat.

    Le temps plutot que l'energie comme grandeur principale : il est
    disponible pour les 10 sous-modules, alors que l'energie manque sur
    les etapes trop courtes. Une figure ou la moitie des barres seraient
    absentes ne se lirait pas.
    """
    t = theme(dark)

    etiquettes, valeurs, erreurs, couleurs, sans_energie = [], [], [], [], []
    for etape, sous in ARBRE:
        for nom in sous:
            s = stats_sous_module(d, nom, mode)
            if not s or not np.isfinite(s["t"]):
                continue
            etiquettes.append(COURT.get(nom, nom))
            valeurs.append(s["t"])
            erreurs.append(0.0 if not np.isfinite(s["t_ic"]) else s["t_ic"])
            couleurs.append(COULEURS[etape])
            sans_energie.append(not np.isfinite(s["e"]))

    if not valeurs:
        return None

    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    y = np.arange(len(valeurs))[::-1]
    ax.barh(y, valeurs, height=0.62, color=couleurs,
            xerr=erreurs,
            error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.1,
                      "capsize": 3})

    span = max(valeurs) if valeurs else 1.0
    for yi, (v, e, vide) in zip(y, zip(valeurs, erreurs, sans_energie)):
        suffixe = "  (energie non mesurable)" if vide else ""
        ax.text(v + e + span * 0.015, yi, f"{v:.2f} s{suffixe}",
                va="center", fontsize=8, color=t["ink_soft"])

    ax.set_yticks(y)
    ax.set_yticklabels(etiquettes, color=t["ink_soft"], fontsize=9)
    ax.set_xlim(0, span * 1.42)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    ax.set_title(titre, loc="left", pad=12)
    style_axes(ax, t, xlabel="secondes par execution")

    # Legende : une couleur = une etape du contrat.
    from matplotlib.patches import Patch
    presentes = [e for e, s in ARBRE
                 if any(stats_sous_module(d, n, mode) for n in s)]
    fig.legend([Patch(facecolor=COULEURS[e]) for e in presentes],
               presentes, loc="lower center", ncol=4, frameon=False,
               fontsize=8, labelcolor=t["ink_soft"],
               bbox_to_anchor=(0.5, 0.065))

    fig.text(0.01, 0.012,
             "Barres = IC 95 % sur les repetitions. Une couleur = une etape "
             "du contrat ; chaque barre = un sous-module TMC2.\n"
             "« energie non mesurable » : l'etape dure moins de 250 ms, RAPL "
             "ne resout pas l'intervalle — la cellule reste VIDE, jamais zero.",
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.19, 1, 1))
    p = out / nom_fichier
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def figure_video_encoding(d, out, dark=False):
    """Zoom sur video_encoding : l'ordre des sous-modules CHANGE de mode.

    C'est le resultat qui justifie d'ouvrir les etapes. Vue de
    l'exterieur, `video_encoding` est juste « l'etape la plus chere ».
    Ouverte, elle montre que l'attribut domine en sans perte (60 %) et
    que la geometrie reprend la tete en avec perte (52 %).
    """
    t = theme(dark)
    sous = ["geometry_video_encoding_d0", "attribute_video_encoding_t0",
            "occupancy_video_encoding"]
    modes = [("lossless", "SANS PERTE"), ("lossy", "AVEC PERTE")]

    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9))
    trouve = False

    for ax, (mode, lab) in zip(axes, modes):
        vals, ics, noms, ns = [], [], [], []
        for nom in sous:
            s = stats_sous_module(d, nom, mode)
            if not s or not np.isfinite(s["e"]):
                continue
            vals.append(s["e"])
            ics.append(0.0 if not np.isfinite(s["e_ic"]) else s["e_ic"])
            noms.append(COURT.get(nom, nom))
            ns.append(s["n_e"])
        if not vals:
            ax.set_visible(False)
            continue
        trouve = True

        total = sum(vals)
        y = np.arange(len(vals))[::-1]
        ax.barh(y, vals, height=0.55, color="#1aadce", xerr=ics,
                error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.1,
                          "capsize": 3})
        for yi, (v, e, n) in zip(y, zip(vals, ics, ns)):
            ax.text(v + e + total * 0.02, yi,
                    f"{v:.1f} J  ({100 * v / total:.0f} %)  n={n}",
                    va="center", fontsize=8, color=t["ink_soft"])
        ax.set_yticks(y)
        ax.set_yticklabels(noms, color=t["ink_soft"], fontsize=9)
        ax.set_xlim(0, max(vals) * 1.75)
        ax.set_title(lab, loc="left", pad=10, fontsize=10)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="joules par execution")

    if not trouve:
        plt.close(fig)
        return None

    fig.suptitle("Dans video_encoding : l'ordre des sous-modules change "
                 "selon le mode", x=0.01, ha="left", fontsize=11.5,
                 color=t["ink"])
    fig.text(0.01, 0.015,
             "Barres = IC 95 %. En SANS PERTE l'attribut domine ; en AVEC "
             "PERTE la geometrie repasse devant.\n"
             "Un debit plus faible allege surtout l'attribut, dont le cout "
             "suit la quantite d'information couleur conservee.",
             fontsize=7.5, color=t["muted"])
    fig.tight_layout(rect=(0, 0.1, 1, 0.9))
    p = out / "figE2_video_encoding_detail.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def figure_une_etape(d, etape, sous, numero, out, dark=False,
                     mode_unique=None, suffixe=""):
    """UNE figure par etape du contrat, a sa propre echelle.

    UN SEUL MODE PAR FIGURE
    -----------------------
    `mode_unique` ("lossless" ou "lossy") ne trace QUE ce mode. Melanger
    les deux dans un seul cadre obligeait le lecteur a decoder les
    hachures avant de voir quoi que ce soit, et doublait la hauteur de
    la figure. Separe, chaque graphique repond a une seule question.

    La COMPARAISON entre modes a sa propre figure, a la fin
    (`figure_comparaison_modes`), ou c'est le sujet et non un parasite.

    POURQUOI UNE FIGURE PAR ETAPE
    -----------------------------
    Les durees vont de 0,001 s (`occupancy_video_generation`) a 14,5 s
    (`attribute_video_encoding_t0`) : un rapport de 14 000. Sur un axe
    commun, six sous-modules sur dix sont des traits invisibles colles a
    zero — on voit que les deux encodages video sont chers, et rien
    d'autre.

    Chaque etape a donc son propre cadre et sa propre echelle. Un
    `patch_packing` a 16 ms devient lisible, et on peut enfin comparer
    ses sequences entre elles.

    DEUX PANNEAUX : TEMPS ET ENERGIE
    --------------------------------
    Le temps existe pour les 10 sous-modules ; l'energie manque sous
    250 ms. Quand elle manque, le panneau de droite le DIT au lieu de
    rester vide sans explication.

    DECOUPAGE PAR SEQUENCE
    ----------------------
    Meme une etape a un seul sous-module merite sa figure : elle montre
    l'ecart ENTRE SEQUENCES, qui est important (patch_generation :
    9,2 s sur longdress contre 18,6 s sur soldier, soit x2).
    """
    t = theme(dark)
    couleur = COULEURS[etape]

    d_et = d[d["stage_name"].isin(sous)]
    if d_et.empty:
        return None

    tous = [("lossless", "sans perte"), ("lossy", "avec perte")]
    modes = ([(m, l) for m, l in tous if m == mode_unique]
             if mode_unique else tous)
    if not modes:
        return None
    seqs = sorted(d_et["sequence"].dropna().unique())
    if not seqs:
        return None

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 0.52 * len(sous)
                                            * len(seqs) * len(modes) + 2.6))

    for ax, (grandeur, unite, titre) in zip(
            axes,
            [("stage_wall_ms", "secondes", "Temps"),
             ("stage_energy_j", "joules", "Energie (RAPL package)")]):

        etiquettes, valeurs, erreurs, hachures = [], [], [], []
        n_manquant = 0

        for mode, lab_mode in modes:
            for nom in sous:
                for seq in seqs:
                    g = d_et[(d_et["stage_name"] == nom)
                             & (d_et["sequence"] == seq)
                             & (d_et["case"].str.contains(mode, na=False))]
                    if g.empty:
                        continue

                    if grandeur == "stage_energy_j":
                        # Regle n1 : seules les lignes exploitables
                        # comptent. Une cellule vide n'est pas un zero.
                        g = g[g["measurement_status"] == "ok"]
                        v = g["stage_energy_j"].dropna()
                    else:
                        v = (g["stage_wall_ms"] / 1000.0).dropna()

                    if v.empty:
                        n_manquant += 1
                        continue

                    court = COURT.get(nom, nom)
                    base = f"{seq}" if len(sous) == 1 else f"{court} · {seq}"
                    # Inutile de repeter le mode sur chaque barre quand
                    # la figure entiere ne montre que celui-la.
                    etiquettes.append(base if mode_unique
                                      else f"{base}  [{lab_mode}]")
                    valeurs.append(v.mean())
                    ic = ic95(v)
                    erreurs.append(0.0 if not np.isfinite(ic) else ic)
                    hachures.append(lab_mode == "avec perte")

        if not valeurs:
            # Une etape entierement non mesurable en energie : le dire.
            ax.text(0.5, 0.5,
                    "Energie non mesurable\n\n"
                    "Cette etape dure moins de 250 ms.\n"
                    "RAPL ne resout pas un intervalle aussi bref :\n"
                    "la cellule reste VIDE, jamais zero.",
                    ha="center", va="center", fontsize=9.5,
                    color=t["muted"], transform=ax.transAxes)
            ax.set_xticks([])
            ax.set_yticks([])
            for bord in ax.spines.values():
                bord.set_visible(False)
            ax.set_title(titre, loc="left", pad=10, fontsize=10)
            continue

        y = np.arange(len(valeurs))[::-1]
        ax.barh(y, valeurs, height=0.62, color=couleur,
                hatch=["///" if h else None for h in hachures],
                edgecolor=t["surface"], linewidth=0.8,
                xerr=erreurs,
                error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.0,
                          "capsize": 3})

        span = max(valeurs)

        # Assez de decimales pour SEPARER les barres entre elles.
        #
        # Un format fixe a 3 decimales affichait "0.001" sur les quatre
        # sequences d'`occupancy_video_gen` : des barres de longueurs
        # visiblement differentes portaient le meme chiffre. On choisit
        # donc la precision d'apres l'ECART entre valeurs, pas d'apres
        # leur ordre de grandeur.
        # On se cale sur le PLUS PETIT ecart entre deux barres voisines,
        # pas sur l'etendue totale : deux barres differentes ne doivent
        # jamais porter le meme chiffre (loot 0,2946 s et redandblack
        # 0,2868 s sont bien distinctes, p = 0,002, mais s'affichaient
        # toutes deux "0.29").
        tries = sorted(valeurs)
        gaps = [b - a for a, b in zip(tries, tries[1:]) if b - a > 1e-12]
        reference = min(gaps) if gaps else span
        if reference >= 1:
            dec = 2
        else:
            # Premier rang significatif du plus petit ecart, + 1.
            dec = min(5, int(np.ceil(-np.log10(reference))) + 1)
        fmt = "{:." + str(dec) + "f}"

        for yi, (v, e) in zip(y, zip(valeurs, erreurs)):
            ax.text(v + e + span * 0.03, yi, fmt.format(v),
                    va="center", fontsize=8, color=t["ink_soft"])

        ax.set_yticks(y)
        ax.set_yticklabels(etiquettes, color=t["ink_soft"], fontsize=8.5)
        ax.set_xlim(0, span * 1.32)
        ax.set_title(titre, loc="left", pad=10, fontsize=10)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel=unite)

    noms_sous = ", ".join(COURT.get(n, n) for n in sous)
    lab = modes[0][1] if mode_unique else "les deux modes"
    fig.suptitle(f"Etape {numero}/7 — {etape}  ·  mode {lab}",
                 x=0.01, ha="left", fontsize=12, color=t["ink"])

    fig.text(0.01, 0.015,
             f"Sous-module(s) TMC2 : {noms_sous}.  "
             f"Barres = IC 95 % sur les lignes de mesure "
             f"(40 sans perte, 120 avec perte ; 2 lignes par execution).\n"
             + (f"Echelle propre a cette etape : les durees du pipeline "
                f"vont de 0,001 s a 14,5 s." if mode_unique else
                f"Hachures = mode avec perte. Echelle propre a cette "
                f"etape : les durees vont de 0,001 s a 14,5 s."),
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.075, 1, 0.94))
    p = out / f"figS{numero}_{etape}{suffixe}.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def separer_passes(d, colonne_cle="stage_name"):
    """Distingue les deux executions qui partagent un meme `run_id`.

    POURQUOI C'EST NECESSAIRE
    -------------------------
    Le script a ete lance deux fois et les resultats se sont ajoutes au
    meme fichier : 160 executions pour 80 identifiants. Sommer par
    `run_id` compte donc DEUX executions comme une seule et donne des
    totaux a 171 % — un resultat impossible qui signale l'erreur.

    On rend l'unicite en classant chronologiquement : la 1re ligne d'un
    (run_id, sous-module) appartient a la passe 0, la 2e a la passe 1.
    """
    d = d.copy()
    d["_t"] = pd.to_datetime(d["timestamp_utc"], errors="coerce")
    d = d.sort_values("_t")
    cles = ["run_id", colonne_cle] if colonne_cle else ["run_id"]
    d["passe"] = d.groupby(cles).cumcount()
    return d


def figure_couverture(d, resultats, out, dark=False):
    """Ce que les sondes couvrent — et ce qui leur echappe.

    POURQUOI CETTE FIGURE
    ---------------------
    Toutes les parts publiees (73,8 %, 24,1 %...) se rapportent a la
    somme des ETAPES INSTRUMENTEES, pas au cout total du run. Sans cette
    figure, un lecteur additionne les parts, trouve 100 %, et conclut
    que le pipeline est entierement mesure. Il ne l'est pas.

    Ce qui echappe aux sondes : lecture des fichiers .ply, ecriture du
    bitstream, et le decodage + calcul PSNR de `--computeMetrics`.
    """
    if not Path(resultats).exists():
        return None
    t = theme(dark)

    r = pd.read_csv(resultats)
    r["_t"] = pd.to_datetime(r["timestamp_utc"], errors="coerce")
    r = r.sort_values("_t")
    r["passe"] = r.groupby("run_id").cumcount()

    dd = separer_passes(d)
    dd["j"] = pd.to_numeric(dd["stage_energy_j"], errors="coerce")

    modes, mesure, reste, etiquettes = [], [], [], []
    for mode, lab in (("lossless", "sans perte"), ("lossy", "avec perte")):
        a = dd[dd["case"].str.contains(mode, na=False)]
        b = r[r["case"].str.contains(mode, na=False)]
        if a.empty or b.empty:
            continue
        son = (a[a["measurement_status"] == "ok"]
               .groupby(["run_id", "passe"])["j"].sum().mean())
        tot = b["rapl_package_energy_j"].mean()
        if not np.isfinite(son) or not np.isfinite(tot) or tot <= 0:
            continue
        modes.append(lab)
        mesure.append(son)
        reste.append(max(0.0, tot - son))
        etiquettes.append(f"{lab}\n{tot:.0f} J consommes")

    if not modes:
        return None

    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    y = np.arange(len(modes))[::-1]

    ax.barh(y, mesure, height=0.5, color="#2f7ed8",
            label="MESURE par nos sondes (les 7 etapes)")
    ax.barh(y, reste, height=0.5, left=mesure, color="#c9d1d9",
            hatch="///", edgecolor="#9aa7b4", linewidth=0.6,
            label="NON INSTRUMENTE (lecture du fichier, ecriture du "
                  "bitstream, calcul du PSNR)")

    for yi, (m, rr) in zip(y, zip(mesure, reste)):
        total = m + rr
        # Joules ET pourcentage : le pourcentage seul obligeait a
        # retrouver le total ailleurs pour comprendre de quoi on parle.
        ax.text(m / 2, yi, f"{m:.0f} J\n{100 * m / total:.0f} %",
                va="center", ha="center", fontsize=9.5,
                color="white", weight="bold", linespacing=1.3)
        ax.text(m + rr / 2, yi, f"{rr:.0f} J\n{100 * rr / total:.0f} %",
                va="center", ha="center", fontsize=9.5,
                color=t["ink"], linespacing=1.3)

    ax.set_yticks(y)
    ax.set_yticklabels(etiquettes, color=t["ink_soft"], fontsize=9)
    ax.set_xlim(0, max(m + rr for m, rr in zip(mesure, reste)) * 1.04)
    # Titre qui ENONCE le resultat au lieu de nommer le sujet.
    # "Ce que les sondes couvrent du cout total" obligeait a lire la
    # figure pour savoir de quoi elle parle.
    if mesure and reste:
        ax.set_title(f"Sur {mesure[0] + reste[0]:.0f} J consommes, "
                     f"nos sondes en mesurent {mesure[0]:.0f}",
                     loc="left", pad=12)
    else:
        ax.set_title("Ce que nos sondes mesurent du cout total",
                     loc="left", pad=12)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    style_axes(ax, t, xlabel="joules par execution")

    fig.legend(loc="lower center", ncol=1, frameon=False, fontsize=8,
               labelcolor=t["ink_soft"], bbox_to_anchor=(0.5, 0.10))
    fig.text(0.01, 0.012,
             "A RETENIR : tous les pourcentages par etape de ce document "
             "se rapportent a la partie BLEUE.\n"
             "Exemple : video_encoding = 73,8 % du bleu, soit environ "
             "63 % de l'execution entiere.",
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.30, 1, 1))
    p = out / "figS0_couverture.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def figure_resume(d, out, dark=False):
    """UNE figure de synthese : les 7 etapes, part d'energie, 2 modes.

    C'est la figure a montrer en premier. Les figS1..S7 donnent le
    detail ; celle-ci donne la reponse : OU part l'energie, et qu'est-ce
    qui CHANGE entre les deux modes.
    """
    t = theme(dark)
    dd = d.copy()
    dd["j"] = pd.to_numeric(dd["stage_energy_j"], errors="coerce")
    parent = {s: e for e, lst in ARBRE for s in lst}
    dd["etape"] = dd["stage_name"].map(parent)

    # Part calculee PAR EXECUTION, puis moyennee — et non comme un
    # rapport de totaux.
    #
    # Les deux donnent des chiffres proches (24,1 % contre 23,5 %) mais
    # seul le calcul par execution permet un INTERVALLE DE CONFIANCE :
    # un rapport de totaux est un nombre unique, sans dispersion.
    # C'est aussi le calcul qu'emploie le texte du suivi, et deux
    # chiffres differents pour la meme grandeur seraient trompeurs.
    dd = separer_passes(dd)
    ordre = [e for e, _ in ARBRE]
    donnees, incert = {}, {}
    for mode, lab in (("lossless", "sans perte"), ("lossy", "avec perte")):
        ok = dd[(dd["case"].str.contains(mode, na=False))
                & (dd["measurement_status"] == "ok")]
        if ok.empty:
            continue
        parts = {e: [] for e in ordre}
        for _, g in ok.groupby(["run_id", "passe"]):
            tot = g["j"].sum()
            if tot <= 0:
                continue
            for e in ordre:
                parts[e].append(100 * g.loc[g["etape"] == e, "j"].sum() / tot)
        donnees[lab] = {e: float(np.mean(v)) if v else 0.0
                        for e, v in parts.items()}
        incert[lab] = {e: ic95(v) for e, v in parts.items()}

    if len(donnees) < 2:
        return None

    presentes = [e for e in ordre
                 if any(d_[e] > 0.05 for d_ in donnees.values())]
    labs = list(donnees)

    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    h = 0.36
    y = np.arange(len(presentes))[::-1]

    for i, lab in enumerate(labs):
        vals = [donnees[lab][e] for e in presentes]
        # Barres d'erreur = IC 95 % entre executions. Un IC non
        # calculable vaut 0 ici pour satisfaire matplotlib, mais le
        # cas ne se presente pas : chaque etape a n >= 40.
        errs = [0.0 if not np.isfinite(incert[lab][e]) else incert[lab][e]
                for e in presentes]
        ax.barh(y + (0.5 - i) * h, vals, height=h,
                color=[COULEURS[e] for e in presentes],
                hatch="///" if i == 1 else None,
                edgecolor=t["surface"], linewidth=0.8,
                xerr=errs,
                error_kw={"ecolor": t["ink_soft"], "elinewidth": 1.0,
                          "capsize": 2.5})
        for yi, v, er in zip(y + (0.5 - i) * h, vals, errs):
            # TOUJOURS etiqueter, meme une barre minuscule.
            #
            # Un seuil (`if v >= 0.5`) laissait `geometry_image` sans
            # chiffre : sa barre etait visible mais muette, et le
            # lecteur ne pouvait pas savoir si elle valait 0,3 % ou
            # rien du tout. Une valeur mesuree doit s'afficher.
            #
            # Sous 1 %, on passe a deux decimales : "0.3 %" et "0.25 %"
            # ne disent pas la meme chose a cette echelle.
            texte = f"{v:.2f} %" if v < 1 else f"{v:.1f} %"
            # Decaler au-dela de la barre d'erreur, sinon le chiffre
            # se superpose au trait.
            ax.text(v + er + 1.4, yi, texte, va="center",
                    fontsize=8, color=t["ink_soft"])

    ax.set_yticks(y)
    ax.set_yticklabels(presentes, color=t["ink_soft"], fontsize=9)
    ax.set_xlim(0, 86)
    ax.set_title("Part de l'energie par etape — les deux modes",
                 loc="left", pad=12)
    ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    style_axes(ax, t, xlabel="% de l'energie mesuree")

    from matplotlib.patches import Patch
    fig.legend([Patch(facecolor="#888888"),
                Patch(facecolor="#888888", hatch="///")],
               [f"barre pleine = {labs[0]}", f"hachuree = {labs[1]}"],
               loc="lower center", ncol=2, frameon=False, fontsize=8,
               labelcolor=t["ink_soft"], bbox_to_anchor=(0.5, 0.115))

    fig.text(0.01, 0.012,
             "Les etapes sans energie mesurable (packing, occupancy, "
             "reconstruction) n'apparaissent pas : elles durent moins de "
             "250 ms.\n"
             "Parts calculees sur l'energie MESUREE, qui couvre 86 % "
             "(sans perte) et 81 % (avec perte) du run — voir figS0.",
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.26, 1, 1))
    p = out / "figS8_resume.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def figure_comparaison_modes(d, out, dark=False):
    """LA figure de comparaison, a la fin : qui reagit au debit ?

    POURQUOI ELLE ARRIVE EN DERNIER
    -------------------------------
    Les figures par etape repondent chacune a « combien coute cette
    etape ». Celle-ci repond a une autre question : « qu'est-ce qui
    CHANGE quand on baisse le debit ». Melanger les deux modes dans
    chaque figure brouillait la premiere question sans bien traiter la
    seconde.

    CE QU'ELLE MONTRE
    -----------------
    La variation relative sans perte -> avec perte, par sous-module.
    Une barre vers la gauche = le sous-module coute moins cher en mode
    avec perte. Proche de zero = insensible au debit.
    """
    t = theme(dark)
    dd = d.copy()
    dd["j"] = pd.to_numeric(dd["stage_energy_j"], errors="coerce")
    dd["s"] = pd.to_numeric(dd["stage_wall_ms"], errors="coerce") / 1000.0

    noms, var_t, var_j, couleurs = [], [], [], []
    parent = {n: e for e, lst in ARBRE for n in lst}

    for etape, sous in ARBRE:
        for nom in sous:
            g = dd[dd["stage_name"] == nom]
            a = g[g["case"].str.contains("lossless", na=False)]
            b = g[g["case"].str.contains("lossy", na=False)]
            if a.empty or b.empty or not np.isfinite(a["s"].mean()):
                continue
            if a["s"].mean() <= 0:
                continue
            # L'etiquette montre AVANT -> APRES en secondes, pas
            # seulement le pourcentage.
            #
            # Un lecteur ne peut pas deviner ce que "-56 %" represente
            # s'il ne sait pas de quoi on part. "24,9 s -> 11,1 s" se
            # comprend sans calcul, et rend evident qu'un +22 % sur
            # 1 ms n'a rien de comparable a -56 % sur 25 s.
            base_s = a["s"].mean()
            apres_s = b["s"].mean()
            fmt = lambda v: (f"{v:.1f} s" if v >= 1
                             else f"{v * 1000:.0f} ms")
            noms.append(f"{COURT.get(nom, nom)}\n"
                        f"{fmt(base_s)} -> {fmt(apres_s)}")
            var_t.append(100 * (b["s"].mean() - a["s"].mean()) / a["s"].mean())
            ao = a[a["measurement_status"] == "ok"]["j"]
            bo = b[b["measurement_status"] == "ok"]["j"]
            # Energie absente -> NaN, jamais 0 : un 0 se lirait
            # "aucune variation", ce qui serait une affirmation fausse.
            var_j.append(100 * (bo.mean() - ao.mean()) / ao.mean()
                         if len(ao) and len(bo) and ao.mean() > 0
                         else float("nan"))
            couleurs.append(COULEURS[parent[nom]])

    if not noms:
        return None

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 5.4))
    y = np.arange(len(noms))[::-1]

    for ax, vals, titre in ((axes[0], var_t, "Temps"),
                            (axes[1], var_j, "Energie")):
        finis = [v if np.isfinite(v) else 0.0 for v in vals]
        ax.barh(y, finis, height=0.6, color=couleurs)
        ax.axvline(0, color=t["ink_soft"], linewidth=1.0)

        etendue = max(abs(v) for v in finis) if finis else 1.0
        for yi, v in zip(y, vals):
            if not np.isfinite(v):
                ax.text(etendue * 0.04, yi, "non mesurable", va="center",
                        fontsize=7.5, color=t["muted"], style="italic")
            else:
                dec = etendue * 0.03
                # "-0 %" n'a aucun sens et ressemble a un bug : sous
                # 1 %, on montre une decimale. L'arrondi a l'entier
                # effacait des valeurs comme -0,46 %.
                texte = f"{v:+.1f} %" if abs(v) < 1 else f"{v:+.0f} %"
                ax.text(v + (dec if v >= 0 else -dec), yi, texte,
                        va="center", ha="left" if v >= 0 else "right",
                        fontsize=8, color=t["ink_soft"])

        ax.set_yticks(y)
        ax.set_yticklabels(noms if titre == "Temps" else [""] * len(noms),
                           color=t["ink_soft"], fontsize=8)
        ax.set_xlim(-etendue * 1.45, etendue * 1.45)
        ax.set_title(titre, loc="left", pad=10, fontsize=10)
        ax.xaxis.grid(True, color=t["grid"], linewidth=0.7)
        ax.set_axisbelow(True)
        style_axes(ax, t, xlabel="variation sans perte -> avec perte (%)")

    fig.suptitle("Qui reagit au debit ? — comparaison des deux modes",
                 x=0.01, ha="left", fontsize=12, color=t["ink"])
    fig.text(0.01, 0.015,
             "Barre vers la GAUCHE = moins cher en mode avec perte. "
             "Proche de zero = insensible au debit.\n"
             "Seuls les deux encodages video reagissent ; tout le reste "
             "travaille autant quel que soit le debit.",
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.09, 1, 0.93))
    p = out / "figS9_comparaison_modes.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def figure_par_debit(d, out, dark=False):
    """Le cout en SECONDES a chaque debit — pas en pourcentage.

    POURQUOI PAS DE POURCENTAGE
    ---------------------------
    La version precedente tracait 7 courbes en % de variation. Deux
    problemes :

    1. Un pourcentage ne se lit pas sans connaitre le point de depart.
       "+118 %" semblait enorme alors qu'il vaut 0,03 s.
    2. Les 5 sous-modules negligeables encombraient la figure autant
       que les 2 qui portent le resultat.

    Ici on trace les SECONDES. L'echelle fait le tri toute seule : ce
    qui coute peu reste en bas, pres de zero, sans avoir besoin de
    l'exclure. Et le lecteur voit directement « 25 s -> 11 s ».
    """
    t = theme(dark)
    dd = d.copy()
    dd["s"] = pd.to_numeric(dd["stage_wall_ms"], errors="coerce") / 1000.0

    debits = [r for r in ("ctc-r1", "ctc-r2", "ctc-r3", "ctc-r4", "ctc-r5")
              if r in set(dd["rate_point"].dropna())]
    if not debits:
        return None

    # SEULEMENT les deux encodages video.
    #
    # Ce sont les seuls qui reagissent au debit : 13,9 s et 4,3 s
    # d'ecart. Tous les autres bougent de moins de 0,05 s — les
    # tracer ajoutait six courbes plates collees a l'axe, qui
    # encombraient la figure sans rien apprendre.
    #
    # Le message de cette figure est « de combien baisse le cout quand
    # on compresse davantage ». Deux courbes suffisent a le dire.
    RETENUS = ["attribute_video_encoding_t0", "geometry_video_encoding_d0"]
    courbes = []
    for nom in RETENUS:
        g = dd[dd["stage_name"] == nom]
        base = g[g["case"].str.contains("lossless", na=False)]["s"].mean()
        if not np.isfinite(base):
            continue
        vals = [g[g["rate_point"] == r]["s"].mean() for r in debits]
        if not any(np.isfinite(v) for v in vals):
            continue
        parent = {x: e for e, lst in ARBRE for x in lst}
        courbes.append((COURT.get(nom, nom), base, vals,
                        COULEURS[parent[nom]]))

    if not courbes:
        return None

    courbes.sort(key=lambda c: -c[1])
    # Les deux appartiennent a `video_encoding` et auraient donc la
    # meme couleur : on les distingue explicitement.
    distinctes = ["#e15759", "#2f7ed8"]
    courbes = [(n_, b, v, distinctes[i % 2])
               for i, (n_, b, v, _) in enumerate(courbes)]
    fig, ax = plt.subplots(figsize=(9.4, 4.8))
    x = np.arange(len(debits))

    for i_c, (nom, base, vals, couleur) in enumerate(courbes):
        # Le niveau sans perte, en pointille : la reference.
        ax.plot([-0.45, len(debits) - 0.55], [base, base],
                linestyle=":", linewidth=1.3, color=couleur, alpha=0.75)
        ax.plot(x, vals, marker="o", markersize=6, linewidth=2.4,
                color=couleur)
        # Les 2 courbes se rejoignent a r5 : sans decalage les noms
        # se superposent.
        ax.annotate(f"  {nom}", (x[-1], vals[-1]),
                    textcoords="offset points",
                    xytext=(9, 9 if i_c == 0 else -11),
                    fontsize=9, color=couleur, va="center")
        ax.annotate(f"sans perte : {base:.1f} s", (-0.45, base),
                    textcoords="offset points", xytext=(2, 6),
                    fontsize=7.5, color=couleur)

    # Chiffrer le premier et le dernier point : on lit le gain sans
    # avoir a viser l'axe.
    for i_c, (nom, base, vals, couleur) in enumerate(courbes):
        for xi, v in ((x[0], vals[0]), (x[-1], vals[-1])):
            if np.isfinite(v):
                ax.annotate(f"{v:.1f} s", (xi, v),
                            textcoords="offset points",
                            xytext=(0, 10 if i_c == 0 else -16),
                            fontsize=8, color=couleur, ha="center")

    ax.set_xticks(x)
    ax.set_xticklabels([r.replace("ctc-", "") for r in debits],
                       color=t["ink_soft"])
    ax.set_xlim(-0.6, len(debits) - 0.4)
    ax.set_ylim(bottom=0)
    ax.margins(x=0.22)
    ax.set_title("Cout en secondes a chaque niveau de qualite",
                 loc="left", pad=12)
    ax.yaxis.grid(True, color=t["grid"], linewidth=0.7)
    ax.set_axisbelow(True)
    style_axes(ax, t,
               xlabel="r1 = tres compresse (basse qualite)   ->   "
                      "r5 = peu compresse (haute qualite)",
               ylabel="secondes par execution")

    fig.text(0.01, 0.015,
             "Pointille = le cout en mode SANS PERTE. Plus la courbe "
             "s'en eloigne, plus on economise.\n"
             "Seuls les 2 encodages video sont traces : ce sont les "
             "seuls qui reagissent au debit.\n"
             "Les 8 autres sous-modules varient de moins de 0,05 s "
             "entre r1 et r5.",
             fontsize=7.5, color=t["muted"])

    fig.tight_layout(rect=(0, 0.09, 1, 1))
    p = out / "figS10_par_debit.png"
    fig.savefig(p, facecolor=t["surface"], dpi=130)
    plt.close(fig)
    return p


def main():
    ap = argparse.ArgumentParser(
        description="Les 7 etapes V-PCC, detaillees en sous-modules.")
    ap.add_argument("--source",
                    default=str(RACINE / "data" / "final_energy_mapping_v2"
                                / "tmc2_stage_energy.csv"))
    ap.add_argument("--out", default=str(RACINE / "figures" / "suivi_09_11"))
    ap.add_argument("--dark", action="store_true")
    args = ap.parse_args()

    src = Path(args.source)
    if not src.exists():
        sys.exit(f"Introuvable : {src}")

    d = charger(src)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print(tableau(d, "lossless", "LES 7 ETAPES V-PCC — MODE SANS PERTE"))
    print(tableau(d, "lossy", "LES 7 ETAPES V-PCC — MODE AVEC PERTE"))

    resultats = src.parent / "tmc2_paper_results.csv"

    produites = [
        # La synthese d'abord : c'est la figure a montrer en premier.
        figure_resume(d, out, args.dark),
        figure_couverture(d, resultats, out, args.dark),
        # Vues d'ensemble : les 10 sous-modules sur une echelle commune.
        figure_arbre(d, "lossless",
                     "Les 7 etapes V-PCC et leurs sous-modules — SANS PERTE",
                     "figE1a_etapes_sans_perte.png", out, args.dark),
        figure_arbre(d, "lossy",
                     "Les 7 etapes V-PCC et leurs sous-modules — AVEC PERTE",
                     "figE1b_etapes_avec_perte.png", out, args.dark),
        figure_video_encoding(d, out, args.dark),
    ]

    # UNE figure par etape ET PAR MODE, chacune a son echelle.
    #
    # Separer les modes : melanger sans perte et avec perte dans un
    # meme cadre obligeait a decoder les hachures avant de lire quoi
    # que ce soit, et doublait la hauteur. Chaque figure repond
    # maintenant a une seule question.
    for i, (etape, sous) in enumerate(ARBRE, start=1):
        produites.append(figure_une_etape(
            d, etape, sous, i, out, args.dark,
            mode_unique="lossless", suffixe="_a_sans_perte"))
        produites.append(figure_une_etape(
            d, etape, sous, i, out, args.dark,
            mode_unique="lossy", suffixe="_b_avec_perte"))

    # La comparaison des deux modes vient A LA FIN, comme sujet propre.
    produites.append(figure_comparaison_modes(d, out, args.dark))
    # Le detail debit par debit : la moyenne de figS9 ecrasait un
    # vrai gradient (-62 % a -44 % selon le debit).
    produites.append(figure_par_debit(d, out, args.dark))

    print()
    for p in produites:
        if p:
            print(f"  ecrit -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
