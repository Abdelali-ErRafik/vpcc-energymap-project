"""Palette de visualisation — validee, ne pas modifier a l'oeil.

Les sept couleurs ci-dessous ont ete verifiees avec le validateur de
palette sur la pairlist adjacente (barres triees, segments empiles) :

  mode clair : CVD dE 9.1 (plancher 8) · vision normale dE 19.6 (plancher 15)
  mode sombre : CVD dE 8.4 · vision normale dE 19.3 · contraste tous >= 3:1

Trois couleurs du mode clair passent sous 3:1 de contraste sur fond
clair : la regle de relief s'applique, et c'est pourquoi chaque barre
porte une etiquette directe lisible plutot que de dependre de sa couleur.

Changer une valeur ici invalide ces garanties : re-executer le
validateur avant tout commit.
"""

# L'ORDRE des slots est le mecanisme de securite CVD, pas de la cosmetique.
# Ne pas reordonner sans revalider.
SERIES_LIGHT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
                "#e87ba4", "#008300", "#4a3aa7"]
SERIES_DARK = ["#3987e5", "#d95926", "#199e70", "#c98500",
               "#d55181", "#008300", "#9085e9"]

LIGHT = {
    "surface":   "#fcfcfb",
    "ink":       "#0b0b0b",
    "ink_soft":  "#52514e",
    "muted":     "#898781",
    "grid":      "#e1e0d9",
    "axis":      "#c3c2b7",
    "series":    SERIES_LIGHT,
}

DARK = {
    "surface":   "#1a1a19",
    "ink":       "#ffffff",
    "ink_soft":  "#c3c2b7",
    "muted":     "#898781",
    "grid":      "#2c2c2a",
    "axis":      "#383835",
    "series":    SERIES_DARK,
}

# Une couleur par etape, FIXE : la couleur suit l'entite, jamais son rang.
# Un filtre qui change le nombre d'etapes affichees ne doit pas repeindre
# celles qui restent.
from schema import STAGES  # noqa: E402

STAGE_COLOR_LIGHT = {s: SERIES_LIGHT[i] for i, s in enumerate(STAGES)}
STAGE_COLOR_DARK = {s: SERIES_DARK[i] for i, s in enumerate(STAGES)}


def theme(dark=False):
    return DARK if dark else LIGHT


def stage_colors(dark=False):
    return STAGE_COLOR_DARK if dark else STAGE_COLOR_LIGHT
