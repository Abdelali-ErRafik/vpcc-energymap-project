# Article

**Français (version recommandée par l'enseignant) :** *Où va l'énergie dans V-PCC ? Une carte de l'énergie et du temps de l'encodeur MPEG TMC2, par étape et par sous-étape.*
**Anglais :** *Where Does the Energy Go in V-PCC? A Stage- and Sub-Stage-Level Energy Map of the MPEG TMC2 Encoder.*

L'article existe en deux langues, chacune en deux mises en page. Les deux langues disent la même chose : un test vérifie que chaque nombre, référence, figure et tableau du texte français est égal à celui du texte anglais.

| Fichier | Langue, mise en page |
|---|---|
| [`preprint-fr.pdf`](preprint-fr.pdf) | **français**, mise en page moderne (18 pages) |
| [`main-fr.pdf`](main-fr.pdf) | **français**, format conférence IEEE (11 pages) |
| [`preprint.pdf`](preprint.pdf) | anglais, mise en page moderne (17 pages) : texte à empattements, titres, légendes et tableaux sans empattements, légendes à côté des figures d'une colonne |
| [`main.pdf`](main.pdf) | anglais, format conférence IEEE (11 pages), pour soumission |

Les quatre PDF sont paginés.

## Sources

| Fichier | Ce que c'est |
|---|---|
| [`sections/body.fr.tex`](sections/body.fr.tex), [`sections/abstract.fr.tex`](sections/abstract.fr.tex) | le texte français |
| [`sections/body.tex`](sections/body.tex), [`sections/abstract.tex`](sections/abstract.tex) | le texte anglais |
| [`preprint-fr.tex`](preprint-fr.tex), [`preprint.tex`](preprint.tex), [`energymap-preprint.sty`](energymap-preprint.sty) | enveloppes et style de la mise en page moderne (`\usepackage[french]{energymap-preprint}` bascule babel, l'en-tête courant et les libellés) |
| [`main-fr.tex`](main-fr.tex), [`main.tex`](main.tex) | enveloppes de la mise en page IEEE (`IEEEtran`) |
| [`refs.bib`](refs.bib) | bibliographie (17 entrées ; quatre ne sont vérifiées qu'au niveau du résumé). Les titres restent dans leur langue d'origine, et le style bibliographique imprime des libellés anglais (`pp.`, `vol.`) dans les versions françaises |
| [`tables/`](tables), [`tables_fr/`](tables_fr) | `tab_*.tex`, **générés** par `analysis/article_tables.py` (`--lang fr` pour le français) ; ne pas modifier |
| [`PROTOCOLE_MODELE_COUT.md`](PROTOCOLE_MODELE_COUT.md) | protocole du modèle de coût (hypothèses, modèles, critères de succès C1–C4), daté du 6 décembre 2026 |

Les figures ne sont pas dans ce dossier : elles sont lues dans [`../figures/article/pdf/`](../figures/article/README.md) (anglais) et `pdf_fr/` (français), et sont elles aussi générées.

## Compiler

```sh
cd paper
pdflatex preprint-fr && bibtex preprint-fr && pdflatex preprint-fr && pdflatex preprint-fr
pdflatex main-fr     && bibtex main-fr     && pdflatex main-fr     && pdflatex main-fr
pdflatex preprint    && bibtex preprint    && pdflatex preprint    && pdflatex preprint
pdflatex main        && bibtex main        && pdflatex main        && pdflatex main
```

Si un nombre change, régénérer d'abord les figures et les tableaux dans les deux langues (commandes dans le [README racine](../README.md#reproduire-larticle-à-partir-des-données)), modifier **à la fois** `body.tex` et `body.fr.tex`, et lancer `pytest tests/test_article_langues.py` : il échoue si les deux textes divergent sur un nombre, une référence, une étiquette, une figure ou un tableau, ou s'il reste un mot anglais dans la prose française. Les fichiers auxiliaires (`*.aux`, `*.log`, …) sont ignorés par Git.

## Conventions dans le texte

- `\pending{…}` (rouge ; *EN ATTENTE* en français) marque un résultat qui attend une campagne de mesure pas encore lancée ou un détail que seule la machine de mesure peut donner ; `\toverify{…}` (orange) marque une référence pas encore vérifiée sur son texte intégral. Les deux doivent avoir disparu avant soumission.
- Les affirmations sont étiquetées *Observation*, *Inférence* ou *Spéculation* quand la différence compte.
- Les effets sont toujours calculés à l'intérieur des blocs (appariés) ; les intervalles sont des intervalles de Student à 95 % ; les comparaisons multiples utilisent la correction de Holm.
- Les critères de succès du modèle de coût ont été écrits avant de lancer les modèles ([`PROTOCOLE_MODELE_COUT.md`](PROTOCOLE_MODELE_COUT.md), daté du 6 décembre 2026). Le fichier a été versionné avec le code et les premiers résultats : le dépôt ne peut donc pas prouver l'ordre, qui repose sur la déclaration des auteurs. Le modèle calibré M4 a été ajouté ensuite et est étiqueté *a posteriori* (*post hoc*) partout.
- Typographie française : virgule décimale, espace insécable avant `:` `;` `?` `!` et `%` (gérée par `babel`), « all-intra », « frame », « threads » conservés comme dans l'usage du domaine.
- Pagination : le format conférence IEEE n'imprime pas de numéros de page (l'organisateur les ajoute) ; `main.tex` et `main-fr.tex` les activent (`\pagestyle{plain}`) pour la lecture ; supprimer cette ligne pour une version finale si le modèle de la conférence l'exige.
