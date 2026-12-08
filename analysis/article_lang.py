#!/usr/bin/env python3
"""Langue des figures et des tableaux de l'article (anglais par défaut, français avec --lang fr).

    python analysis/article_figures.py --lang fr        -> figures/article/pdf_fr/
    python analysis/article_tables.py  --lang fr        -> paper/tables_fr/
    ARTICLE_LANG=fr python analysis/article_figures.py  (équivalent)

Tout texte visible passe par T(). En français, un texte sans traduction est noté dans MANQUANTS et
`verifier()` fait échouer la génération : aucune chaîne anglaise ne peut se glisser dans une figure française.
Les nombres décimaux s'écrivent avec une virgule en français (fonction nb).
"""
import os
import sys


def _langue():
    if "--lang" in sys.argv:
        i = sys.argv.index("--lang")
        valeur = sys.argv[i + 1]
        del sys.argv[i:i + 2]          # laisse le reste de la ligne de commande aux scripts (noms de figures)
        return valeur
    return os.environ.get("ARTICLE_LANG", "en")


LANG = _langue()
assert LANG in ("en", "fr"), f"langue inconnue : {LANG}"
SUFFIXE = "" if LANG == "en" else f"_{LANG}"      # pdf, pdf_fr, apercu_fr, tables_fr
MANQUANTS = set()

FR = {
    # ---- schéma du pipeline (fig. 1 de l'article)
    "Input": "Entrée", "point cloud": "nuage de points",
    "Patch generation": "Génération des patches",
    "normals, segmentation,": "normales, segmentation,", "refinement, patches": "raffinement, patches",
    "Patch": "Empaquetage", "packing": "des patches",
    "Occupancy map": "Carte d'occupation", "and image": "et image",
    "Geometry and": "Images", "attribute images": "géométrie et attribut",
    "HM: occupancy": "HM : occupation", "video": "vidéo",
    "HM: geometry": "HM : géométrie", "HM: attribute": "HM : attribut",
    "Bitstream": "Flux binaire", "and reconstruction": "et reconstruction",
    # ---- étapes (légendes de fig. 5 et tableaux)
    "Geometry video encoding (HM)": "Encodage HM géométrie", "Attribute video encoding (HM)": "Encodage HM attributs",
    "Other (7 stages)": "Autres (7 étapes)",
    "energy per encoding (J)": "énergie par encodage (J)", "time per encoding (s)": "temps par encodage (s)",
    # ---- sous-étapes (fig. 6)
    "measured, direct RAPL": "mesurée, RAPL direct", "estimated from time": "estimée à partir du temps",
    "Geometry video (HM)": "Vidéo géométrie (HM)", "Attribute video (HM)": "Vidéo attributs (HM)",
    "normal estimation": "normales", "refinement": "raffinement", "spatial prep.": "prép. spatiale",
    "patch construction": "constr. patches", "connected comp.": "comp. connexes",
    "mode decision": "décision de mode", "transform + quant.": "transf. + quant.",
    "entropy coding": "codage entropique", "in-loop filter": "filtre en boucle", "preparation": "préparation",
    "share of the stage (%)": "part de l'étape (%)",
    "short intervals:\nindicative": "intervalles courts :\nlecture indicative",
    # ---- puissance (fig. 7)
    "Geometry video enc.": "Encodage HM géométrie", "Attribute video enc.": "Encodage HM attributs",
    "Attribute image gen.": "Images d'attributs", "Geometry image gen.": "Images de géométrie",
    "Reconstruction": "Reconstruction", "Occupancy video enc.": "Encodage HM occupation",
    "Encoder (7 stages)": "Encodeur (7 étapes)", "Whole process": "Processus entier",
    "average package power (W)": "puissance moyenne du package (W)",
    # ---- paramètres (fig. 8, 9, 10)
    "neighbours $k$": "voisins $k$", "iterations": "itérations", "geometry QP": "QP géométrie",
    "attribute QP": "QP attribut", "refinement iterations": "itérations de raffinement",
    "-12 to 48": "-12 à 48", "-12 to 38": "-12 à 38", "5 to 64": "5 à 64", "1 to 50": "1 à 50",
    "change in encoder energy (% of reference)": "variation de l'énergie de l'encodeur (% de la référence)",
    "change in encoder energy (%)": "variation de l'énergie de l'encodeur (%)",
    "parameter value": "valeur du paramètre",
    "change in encoder energy (%)\n(2 lines)": "variation de l'énergie\nde l'encodeur (%)",
    # ---- modèles (fig. 11)
    "M0 naive": "M0 naïf", "M1 linear": "M1 linéaire", "M2 per stage": "M2 par étape", "M3 boosting": "M3 boosting",
    "M4 calibrated": "M4 calibré",
    "25 % bar (H2)": "seuil de 25 % (H2)",
    "M4 (hatched): post hoc, calibrated\non four reference encodings of\nthe held-out sequence (M0 to M3\nnever see it).":
        "M4 (hachuré) : a posteriori, calibré\nsur quatre encodages de référence\nde la séquence tenue à l'écart\n(M0 à M3 ne la voient pas).",
    "MAPE on the held-out sequence (%)": "MAPE sur la séquence\ntenue à l'écart (%)",
    "measured encoder energy (J)": "énergie mesurée de l'encodeur (J)", "predicted by M4 (J)": "prédite par M4 (J)",
    # ---- réplication, compromis, dérive, validation
    "same sign": "même signe", "effect in lot A (%)": "effet dans le lot A (%)", "effect in lot C (%)": "effet dans le lot C (%)",
    "varying geometry QP": "variation du QP géométrie", "varying neighbours $k$": "variation du nombre de voisins $k$",
    "varying geometry QP ": "variation du QP géométrie", "varying neighbours k": "variation du nombre de voisins k",
    "change in geometry PSNR (dB)": "variation du PSNR géométrique (dB)",
    "lot A": "lot A", "lot C": "lot C",
    "hours since the start of the lot": "heures depuis le début du lot",
    "deviation from the sequence\nmean (\\%)": "écart à la moyenne de la\nséquence (\\%)",
    "deviation from the sequence\nmean (%)": "écart à la moyenne de la\nséquence (%)",
    "predicted from the targeted sub-stage (%)": "prédit à partir de la sous-étape visée (%)",
    "measured on the whole run (%)": "mesuré sur l'encodage complet (%)",
    "within the 95\\% CI": "dans l'IC à 95\\,\\%", "within the 95% CI": "dans l'IC à 95 %", "slope": "pente",
    # ---- threads (nouvelle figure)
    "time": "temps", "energy": "énergie", "power": "puissance",
    "change against 1 thread (%)": "variation par rapport à 1 thread (%)", "encoding threads": "threads d'encodage",
    # ---- tableaux
    "Stage": "Étape", "Patch generation ": "Génération des patches", "Held out": "Séquence testée",
    "Variant": "Variante", "M4 (full)": "M4 (complet)", "without relative effects": "sans effets relatifs",
    "without calibration": "sans calibration", "effects from 1 sequence": "effets appris sur 1 séquence",
    "calibration on another config.": "calibration sur une autre config.",
    "longd.": "longd.", "loot": "loot", "redand.": "redand.", "soldier": "soldier",
    "Sequence": "Séquence", "Time (%)": "Temps (%)", "Energy (%)": "Énergie (%)", "Mean of four": "Moyenne des 4",
    "Time": "Temps", "Energy": "Énergie",
    "Energy (J, mean $\\pm$ 95\\,\\% CI) and time (s, mean) of the dominant stages, reference configuration, lot A (20 encodings per sequence). Medians and raw values: supplementary material.":
        "Énergie (J, moyenne $\\pm$ IC à 95\\,\\%) et temps (s, moyenne) des étapes dominantes, configuration de référence, lot A (20 encodages par séquence). Médianes et valeurs brutes : matériel complémentaire.",
    "Mean stage energy, average power (95\\,\\% CI) and R$^2$ of the fit $E_s=a+P\\,T_s$ over the 480 encodings of lot C.":
        "Énergie moyenne par étape, puissance moyenne (IC à 95\\,\\%) et R$^2$ de l'ajustement $E_s=a+P\\,T_s$ sur les 480 encodages du lot C.",
    "MAPE (\\%) on the held-out sequence for the encoder energy (time in brackets). Bold: best pre-registered model per fold.":
        "MAPE (\\%) sur la séquence tenue à l'écart pour l'énergie de l'encodeur (temps entre parenthèses). Gras : meilleur modèle pré-enregistré par pli.",
    "$^\\ast$ post hoc (Sec.~\\ref{sec:m4}); M2 is defined for energy only.":
        "$^\\ast$ \\emph{a posteriori} (Sec.~\\ref{sec:m4}) ; M2 n'est défini que pour l'énergie.",
    "Ablation of M4: MAPE (\\%) of the encoder energy on the held-out sequence.":
        "Ablation de M4 : MAPE (\\%) de l'énergie de l'encodeur sur la séquence tenue à l'écart.",
    "Cost of the native probes: change of the whole-process time and energy when the probes are on rather than off (paired by block; mean and 95\\,\\% CI over three blocks; the last row is the mean of the four sequences).":
        "Coût des sondes natives : variation du temps et de l'énergie du processus entier quand les sondes sont actives plutôt qu'inactives (apparié par bloc ; moyenne et IC à 95\\,\\% sur trois blocs ; la dernière ligne est la moyenne des quatre séquences).",
    "$\\bar E_s$ (J)": "$\\bar E_s$ (J)", "$\\bar P_s$ (W)": "$\\bar P_s$ (W)",
}


def T(texte):
    """Texte visible dans la langue choisie ; en français, un texte non traduit est noté puis refusé par verifier()."""
    if LANG == "en":
        return texte
    if texte in FR:
        return FR[texte]
    MANQUANTS.add(texte)
    return texte


def nb(x, d=1, signe=False):
    """Nombre formaté, virgule décimale en français."""
    s = f"{x:+.{d}f}" if signe else f"{x:.{d}f}"
    return s.replace(".", ",") if LANG == "fr" else s


def nbm(x, d=2):
    """Nombre dans une formule LaTeX : « 0{,}18 » en français (une virgule nue y serait suivie d'une espace)."""
    s = f"{x:.{d}f}"
    return s.replace(".", "{,}") if LANG == "fr" else s


def verifier():
    """À appeler en fin de génération : refuse toute chaîne visible sans traduction."""
    if LANG == "fr" and MANQUANTS:
        for m in sorted(MANQUANTS):
            print("TRADUCTION MANQUANTE :", repr(m), file=sys.stderr)
        raise SystemExit(f"{len(MANQUANTS)} texte(s) sans traduction française")
