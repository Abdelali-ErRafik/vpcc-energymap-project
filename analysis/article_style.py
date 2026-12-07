#!/usr/bin/env python3
"""Style unique des figures de l'article.

Règles, valables pour TOUTES les figures :
  - chaque figure est dessinée à sa taille FINALE (une colonne W1, pleine largeur W2) : aucune
    réduction à la compilation, donc le texte a la même taille (7-7,5 pt) partout ;
  - la police est celle du document, via LaTeX : Helvetica (Nimbus Sans, Type 1), le standard des
    figures IEEE ; mathématiques en sans-serif (sfmath) ;
  - la couleur suit l'ENTITÉ, jamais le rang :
      étapes de TMC2      -> bleu / orange / vert / gris
      séquences           -> violet / ambre / rose / vert foncé  (+ une forme de marqueur)
      paramètres          -> la couleur de l'étape qu'ils pilotent (k, itérations : génération des
                             patches ; QP géométrie : encodage HM géométrie ; QP attribut : HM attribut)
    Les deux palettes catégorielles ont été validées par validate_palette.js (CVD dE 9,1 et 16,3 ;
    vision normale dE > 19).
  - marques fines, grille discrète, légende toujours présente quand il y a au moins deux séries,
    étiquettes de panneau (a), (b), sans titre dans l'image (le titre est la légende LaTeX).

Sans LaTeX sur la machine, les figures se régénèrent quand même (police STIX fournie avec matplotlib),
avec un avertissement : leur typographie diffère alors légèrement de celle du document.

Sortie : figures/article/pdf/<nom>.pdf (vectoriel, inclus par LaTeX) et figures/article/apercu/<nom>.png.
"""
import shutil
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("pdf")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from article_lang import LANG, SUFFIXE, T, nb  # noqa: E402  (langue : --lang fr ou ARTICLE_LANG=fr)

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "results" / "article"
PDF = RACINE / "figures" / "article" / ("pdf" + SUFFIXE)          # pdf, pdf_fr
APERCU = RACINE / "figures" / "article" / ("apercu" + SUFFIXE)   # apercu, apercu_fr

# ---------------------------------------------------------------- dimensions finales (pouces)
W1 = 3.4        # une colonne IEEE (3,5 pouces) / 0,55 de la largeur du préprint
W2 = 6.4        # pleine largeur (7,16 pouces en IEEE, 6,3 pouces dans le préprint)

# ---------------------------------------------------------------- tailles de police (pt), fixes
T_LABEL, T_TICK, T_LEG, T_NOTE, T_PANEL = 7.5, 7.0, 7.0, 6.5, 8.5

# ---------------------------------------------------------------- encres
INK, SOFT, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURF = "#e1e0d9", "#a8a79f", "#ffffff"

# ---------------------------------------------------------------- palettes (validées)
STAGE = {"patch": "#2a78d6", "geo": "#eb6834", "att": "#1baf7a", "other": "#b9b8b0"}
SEQS = ["longdress", "loot", "redandblack", "soldier"]
SEQ_COLOR = dict(zip(SEQS, ["#4a3aa7", "#eda100", "#e87ba4", "#008300"]))
SEQ_MARK = dict(zip(SEQS, ["o", "s", "^", "D"]))
PARAM = {   # parametre -> (nom, couleur, marqueur plein ?)
    "nnNormalEstimation": (T("neighbours $k$"), STAGE["patch"], True),
    "iterationCountRefineSegmentation": (T("iterations"), STAGE["patch"], False),
    "geometryQP": (T("geometry QP"), STAGE["geo"], True),
    "attributeQP": (T("attribute QP"), STAGE["att"], True),
}

PREAMBULE = r"\usepackage[T1]{fontenc}\usepackage{helvet}\usepackage{sfmath}\usepackage{amsmath}\usepackage{xcolor}"


def _latex_disponible():
    return shutil.which("latex") is not None and shutil.which("kpsewhich") is not None


USETEX = _latex_disponible()
if not USETEX:
    print("AVERTISSEMENT : LaTeX introuvable, figures sans la police du document (STIX).", file=sys.stderr)

plt.rcParams.update({
    "text.usetex": USETEX,
    "text.latex.preamble": PREAMBULE,
    "font.family": "sans-serif" if USETEX else "STIXGeneral",
    "font.sans-serif": ["Helvetica"],
    "mathtext.fontset": "stix",
    "font.size": T_LABEL,
    "axes.labelsize": T_LABEL,
    "axes.titlesize": T_LABEL,
    "xtick.labelsize": T_TICK,
    "ytick.labelsize": T_TICK,
    "legend.fontsize": T_LEG,
    "axes.linewidth": 0.6,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": INK,
    "xtick.color": SOFT, "ytick.color": SOFT,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "xtick.major.pad": 2.0, "ytick.major.pad": 2.0,
    "axes.labelpad": 2.5,
    "lines.linewidth": 1.1,
    "lines.markersize": 4.0,
    "patch.linewidth": 0.0,
    "grid.color": GRID, "grid.linewidth": 0.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False,
    "legend.handlelength": 1.4, "legend.handletextpad": 0.45, "legend.columnspacing": 1.2,
    "figure.facecolor": SURF, "axes.facecolor": SURF,
    "pdf.fonttype": 42,
    "savefig.bbox": None,          # taille finale exacte : pas de rognage automatique
})


def L(texte):
    """Texte libre pour matplotlib : échappe le % quand LaTeX est actif (écrire « % » tout court)."""
    return texte.replace("%", "\\%") if USETEX else texte


def pc(x, d=0, signe=False):
    """Pourcentage formaté (« +12 % », « 32.8 % »), avec un vrai signe moins."""
    s = nb(x, d, signe)                                  # virgule décimale en français
    s = s.replace("-", "$-$") if USETEX else s.replace("-", "−")
    return L(s + " %")


class _FormatNombres(matplotlib.ticker.ScalarFormatter):
    """Graduations avec virgule décimale (français) : « 9,5 » au lieu de « 9.5 »."""

    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", "{,}")


def axe(ax, grille="y"):
    """Axes discrets : pas de cadre haut/droite, grille fine sur l'axe de lecture seulement."""
    ax.grid(axis=grille, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, width=0.6, labelsize=T_TICK)
    if LANG == "fr":
        ax.xaxis.set_major_formatter(_FormatNombres())
        ax.yaxis.set_major_formatter(_FormatNombres())


def panneau(ax, lettre, texte="", note=""):
    """Titre de panneau « (a) texte », à gauche, lettre en gras ; `note` : 2e ligne, petite et grise.
    C'est un vrai titre d'axe : la mise en page contrainte lui réserve la place."""
    if USETEX:
        t = "\\textbf{(" + lettre + ")}" + (" " + texte if texte else "")
        if note:
            t = ("\\shortstack[l]{" + t + "\\\\[1pt]{\\fontsize{6}{7}\\selectfont\\color[HTML]{898781} " + note + "}}")
    else:
        t = "(" + lettre + ")" + (" " + texte if texte else "") + ("\n" + note if note else "")
    ax.set_title(t, loc="left", fontsize=T_LABEL + 0.5, color=INK, pad=3)


def legende_haut(fig, handles, labels, ncol=None):
    """Une seule légende, au-dessus de la figure, sur une ligne (réservée par la mise en page contrainte)."""
    fig.legend(handles, labels, loc="outside upper center", ncol=ncol or len(handles), frameon=False)


def poignees_sequences():
    return [Line2D([0], [0], marker=SEQ_MARK[q], color=SEQ_COLOR[q], lw=1.1, ms=4.5, mec=SURF, mew=0.4)
            for q in SEQS], SEQS


def poignees_points_sequences():
    return [Line2D([0], [0], marker=SEQ_MARK[q], color=SEQ_COLOR[q], lw=0, ms=4.5, mec=SURF, mew=0.4)
            for q in SEQS], SEQS


def poignees_etapes(noms):
    cles = ["patch", "geo", "att", "other"]
    return [Patch(facecolor=STAGE[c], edgecolor="none") for c in cles], noms


def sauver(fig, nom, largeur_max=None):
    """PDF vectoriel pour LaTeX + aperçu PNG pour relecture ; vérifie la taille finale."""
    PDF.mkdir(parents=True, exist_ok=True)
    APERCU.mkdir(parents=True, exist_ok=True)
    chemin = PDF / f"{nom}.pdf"
    fig.savefig(chemin)
    plt.close(fig)
    import pymupdf
    page = pymupdf.open(chemin)[0]
    page.get_pixmap(dpi=200).save(APERCU / f"{nom}.png")
    largeur_in = page.rect.width / 72
    print(f"écrit {chemin.name}  ({largeur_in:.2f} x {page.rect.height / 72:.2f} in)")
    assert largeur_max is None or largeur_in <= largeur_max + 0.01, f"{nom} dépasse {largeur_max} pouces"
    return largeur_in
