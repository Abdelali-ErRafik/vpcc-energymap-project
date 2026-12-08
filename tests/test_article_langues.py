"""La version française de l'article doit dire la même chose que la version anglaise.

Une traduction peut se tromper de chiffre sans que personne ne le voie. Ces tests comparent le texte français
(paper/sections/body.fr.tex, abstract.fr.tex) au texte anglais (body.tex, abstract.tex) :
  - les NOMBRES : mêmes valeurs, mêmes quantités (la virgule décimale française est ramenée au point) ;
  - les étiquettes, les références bibliographiques, les figures et les tableaux inclus : mêmes éléments, même ordre ;
  - la structure : mêmes sections, sous-sections, équations, flottants, marqueurs [PENDING] ;
  - aucun mot anglais courant ne reste dans la prose française ;
  - les figures et tableaux français référencés existent.
"""
import re
from collections import Counter
from pathlib import Path

import pytest

PAPER = Path(__file__).resolve().parents[1] / "paper"
FIGURES = PAPER.parent / "figures" / "article"
SECTIONS = PAPER / "sections"


def lire(nom):
    return (SECTIONS / nom).read_text(encoding="utf-8")


EN = {"body": lire("body.tex"), "abstract": lire("abstract.tex")}
FR = {"body": lire("body.fr.tex"), "abstract": lire("abstract.fr.tex")}


def sans_commentaires(t):
    return "\n".join(ligne for ligne in t.splitlines() if not ligne.lstrip().startswith("%"))


def nombres(texte):
    """Multiensemble des nombres d'un texte LaTeX (hors références, noms de fichiers et URL)."""
    t = sans_commentaires(texte)
    t = re.sub(r"\\(?:cite|label|ref|url|input|widefig|onefig)\{[^}]*\}", " ", t)
    t = re.sub(r"\\singlefig\{[^}]*\}", " ", t)                    # premier argument = nom de fichier
    t = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", " ", t)           # mise en page (marges de tableau), pas du contenu
    t = t.replace("{,}", ".").replace(r"\,", "")                   # virgule décimale en formule, espace fine
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)                          # 9,78 -> 9.78 (la virgule française)
    return Counter(re.findall(r"\d+(?:\.\d+)?", t))


def sequence(motif, texte):
    return re.findall(motif, sans_commentaires(texte))


@pytest.mark.parametrize("partie", ["body", "abstract"])
def test_memes_nombres_dans_les_deux_langues(partie):
    en, fr = nombres(EN[partie]), nombres(FR[partie])
    seulement_en, seulement_fr = en - fr, fr - en
    assert not seulement_en and not seulement_fr, (
        f"nombres présents seulement en anglais : {dict(seulement_en)} ; seulement en français : {dict(seulement_fr)}")


def test_memes_etiquettes_dans_le_meme_ordre():
    assert sequence(r"\\label\{([^}]+)\}", FR["body"]) == sequence(r"\\label\{([^}]+)\}", EN["body"])


def test_memes_references_bibliographiques_dans_le_meme_ordre():
    cles = lambda t: [k.strip() for g in sequence(r"\\cite\{([^}]+)\}", t) for k in g.split(",")]
    assert cles(FR["body"]) == cles(EN["body"])


def test_memes_renvois_croises():
    renvois = lambda t: sequence(r"\\ref\{([^}]+)\}", t)
    assert renvois(FR["body"]) == renvois(EN["body"])


def test_memes_figures_et_tableaux_inclus():
    figures = lambda t: sequence(r"\\(?:widefig|singlefig|onefig)\{([^}]+)\}", t)
    assert figures(FR["body"]) == figures(EN["body"])
    tableaux = lambda t: [Path(x).name for x in sequence(r"\\input\{([^}]+)\}", t)]
    assert tableaux(FR["body"]) == tableaux(EN["body"])
    assert all(x.startswith("tables_fr/") for x in sequence(r"\\input\{([^}]+)\}", FR["body"]))


@pytest.mark.parametrize("commande", [r"\\section\{", r"\\subsection\{", r"\\begin\{equation\}", r"\\begin\{figure\*?\}",
                                      r"\\begin\{table\*?\}", r"\\begin\{enumerate\}", r"\\item ", r"\\pending\{",
                                      r"\\toverify\{", r"\\textbf\{", r"\\emph\{", r"\\texttt\{", r"\\url\{"])
def test_meme_structure(commande):
    assert len(re.findall(commande, sans_commentaires(FR["body"]))) == len(re.findall(commande, sans_commentaires(EN["body"])))


def test_les_figures_et_tableaux_francais_existent():
    for nom in sequence(r"\\(?:widefig|singlefig|onefig)\{([^}]+)\}", FR["body"]):
        assert (FIGURES / "pdf_fr" / f"{nom}.pdf").is_file(), f"figure française absente : {nom} (python analysis/article_figures.py --lang fr)"
    for chemin in sequence(r"\\input\{([^}]+)\}", FR["body"]):
        assert (PAPER / chemin).is_file(), f"tableau français absent : {chemin} (python analysis/article_tables.py --lang fr)"


MOTS_ANGLAIS = {"the", "and", "of", "to", "is", "are", "was", "were", "with", "from", "that", "this", "which", "for", "by"}


def prose(texte):
    """Texte lu par un humain : sans commandes, formules, noms de fichiers, URL ni identifiants de code."""
    t = sans_commentaires(texte)
    t = re.sub(r"\\(?:cite|label|ref|url|input|widefig|onefig)\{[^}]*\}", " ", t)
    t = re.sub(r"\\singlefig\{[^}]*\}", " ", t)
    t = re.sub(r"\\texttt\{[^}]*\}", " ", t)
    t = re.sub(r"\$[^$]*\$", " ", t)
    t = re.sub(r"\\begin\{(?:equation|tabular\*?|tabularx)\}.*?\\end\{(?:equation|tabular\*?|tabularx)\}", " ", t, flags=re.S)
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    return t


@pytest.mark.parametrize("partie", ["body", "abstract"])
def test_aucun_mot_anglais_dans_la_prose_francaise(partie):
    mots = re.findall(r"[A-Za-zÀ-ÿ']+", prose(FR[partie]))
    anglais = Counter(m.lower() for m in mots if m.lower() in MOTS_ANGLAIS)
    assert not anglais, f"mots anglais dans la version française : {dict(anglais)}"


def test_les_enveloppes_francaises_utilisent_les_bons_fichiers():
    for nom in ("main-fr.tex", "preprint-fr.tex"):
        t = (PAPER / nom).read_text(encoding="utf-8")
        assert "sections/body.fr.tex" in t and "sections/abstract.fr.tex" in t, nom
        assert "pdf_fr" in t, nom
        assert "french" in t, nom
