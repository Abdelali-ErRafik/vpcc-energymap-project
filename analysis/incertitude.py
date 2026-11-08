#!/usr/bin/env python3
"""Comment dessiner une incertitude ABSENTE — regle commune aux figures.

LE PROBLEME
-----------
matplotlib refuse un `yerr` contenant NaN. Le reflexe est alors :

    yerr = serie.fillna(0)          # <-- FAUX

Mais une barre d'erreur de longueur nulle se lit << mesure, et tres
precise >>. Avec n = 1, c'est exactement l'inverse de la verite :
l'incertitude n'est pas nulle, elle est INCONNUE.

Ce module donne la seule facon honnete de s'en sortir : remplacer le
NaN par 0 pour satisfaire matplotlib, MAIS renvoyer en meme temps le
masque des points concernes, pour que l'appelant les marque
visuellement et le dise dans la legende.

C'est la regle n1 du contrat, transposee aux figures : une absence ne
doit jamais se deguiser en valeur.
"""

import numpy as np
import pandas as pd


def barres_erreur(serie):
    """(yerr, masque_absent, note).

    yerr          : serie avec 0 a la place des NaN (exigence matplotlib)
    masque_absent : True la ou l'incertitude est INCONNUE (n < 2)
    note          : phrase prete pour la legende, ou None
    """
    s = pd.to_numeric(pd.Series(serie), errors="coerce")
    absent = s.isna()
    yerr = s.fillna(0.0)
    n = int(absent.sum())
    note = None
    if n:
        note = (f"{n} point(s) sans IC95 (n<2) — marques en creux : "
                f"incertitude INCONNUE, pas nulle")
    return yerr, absent.to_numpy(), note


def marquer_points_sans_ic(ax, x, y, absent, couleur):
    """Entoure en creux les points dont l'incertitude est inconnue.

    Un cercle vide, plus grand que le marqueur : visible sans masquer
    la valeur, et lisible en clair comme en sombre.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    absent = np.asarray(absent, dtype=bool)
    if not absent.any():
        return
    ax.plot(x[absent], y[absent], linestyle="none", marker="o",
            markersize=9, markerfacecolor="none",
            markeredgecolor=couleur, markeredgewidth=1.4, zorder=5)
