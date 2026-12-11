# Guide de présentation

[`Guide_Presentation_Soutenance.pdf`](Guide_Presentation_Soutenance.pdf) : **« Ce que je dis, diapositive par diapositive, en mots simples »**, 23 pages A4, pour préparer la soutenance (10 à 15 minutes, en français, puis questions). **Le texte est écrit en français facile**, pour le comprendre vite et s’en souvenir : phrases courtes (moins de 9 mots en moyenne), mots de tous les jours, une image simple pour retenir chaque diapositive, et les mots difficiles expliqués dans le mini-dictionnaire. Il suit le diaporama interactif [`../presentation/soutenance-interactive.html`](../presentation/soutenance-interactive.html) : mêmes 16 diapositives, mêmes 37 clics, mêmes durées visées (12 min 25 s au total, estimation à 150 mots par minute).

| Pages | Contenu |
|---|---|
| 1 | couverture |
| 2 | comment utiliser le guide ; qui parle et quand (durée et horloge de chaque chapitre) ; sept règles simples |
| 3 | les commandes du diaporama (touches, vue présentateur) ; les dix minutes avant ; ce qu’on fait vivre à l’écran |
| 4 | la partie de chacun en 3 phrases ; le message de l’exposé ; ce que nous n’affirmons pas ; si tu perds le fil |
| 5 | mini-dictionnaire : le mot simple, le mot de l’article, ce que c’est en facile |
| 6 à 21 | **une page par diapositive** (page = diapositive + 5) : miniature avec tous les éléments, à retenir, une image pour s’en souvenir, ce que je dis avec le clic qui déclenche chaque phrase, ce qui apparaît à chaque clic, ce qu’on fait à l’écran, la phrase de passage, trois questions probables |
| 22 | annexe : les 13 questions probables, avec une réponse facile à dire et qui répond en premier |
| 23 | aide-mémoire : les six chiffres à retenir, puis tous les chiffres, avec le numéro de la diapositive |

Abdelaali présente les diapositives 1 à 8 (chapitres 1 à 3), Mohamed les diapositives 9 à 15 (chapitres 4 à 6) : violet et turquoise, comme dans le diaporama. La répartition des questions est celle proposée dans la fiche de réponses du diaporama (touche Q), à confirmer entre vous.

## Fichiers

| Fichier | Rôle |
|---|---|
| `guide_content.py` | **tout le texte du guide** : à modifier pour changer une phrase, une réponse ou un chiffre |
| `build_guide.py` | assemble les pages et imprime le PDF avec Chrome ou Edge |
| `miniatures.py` | recapture les miniatures depuis le diaporama (à relancer si une diapositive change) |
| `miniatures/` | les 16 images des diapositives, avec tous leurs éléments affichés |

## Refaire le PDF

```bash
pip install pillow pypdf fonttools brotli          # une fois
python sources/guide/miniatures.py                  # seulement si le diaporama a changé
python sources/guide/build_guide.py
```

Il faut Chrome ou Edge installé (variable d’environnement `NAVIGATEUR` pour indiquer un autre exécutable). Le script **refuse de produire le PDF** si le guide et le diaporama divergent : nombre de clics d’une diapositive différent de celui de `slides.js`, orateur différent de celui de `notes.json`, ou nombre de pages inattendu (une page qui déborde en ajoute une).

## Ce qui a été vérifié, et ce qui ne l’a pas été

- La marge libre au-dessus du pied de page est **mesurée par le script pour chaque page** : il refuse de produire le PDF si une page a moins de 3 mm (dernier résultat : au moins 10 mm). Les pages les plus chargées (2, 5, 8, 9, 13, 16, 23) ont été relues à l’écran après la dernière modification.
- Le nombre de clics de chaque page est comparé automatiquement à celui du diaporama ; les durées et les orateurs viennent de `notes.json`.
- Contrôle automatique : aucun nombre du guide n’est absent à la fois du diaporama, des notes et de l’article ; les chiffres clés ont en plus été relus contre `paper/sections/body.fr.tex`. Ce contrôle ne détecte pas un nombre attribué à la mauvaise phrase : relis les réponses chiffrées.
- Les polices (Geist et Bricolage Grotesque, licence SIL OFL, celles du diaporama) sont embarquées comme vraies polices : le texte est net et sélectionnable.
- **Les phrases dites** ont une moyenne de 8,6 mots (la plus longue : 20 mots). Les mots du diaporama (patch, thread, RAPL, BD-rate, séquence…) restent, mais chacun est expliqué à voix haute ou dans le dictionnaire. Le fichier `guide_content.py` suit la règle : un mot simple d’abord, le mot de l’article ensuite.
- **Non vérifié :** une lecture à voix haute avec chronomètre. Les durées sont des estimations tirées du nombre de mots ; les phrases du guide sont plus courtes que les notes du diaporama et se disent avec tes mots, pas par cœur. Les réponses aux questions probables sont courtes : relis-les avec l’article (`paper/`) si une question vise un détail.
