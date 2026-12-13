# Guide de présentation

[`Guide_Presentation_Soutenance.pdf`](Guide_Presentation_Soutenance.pdf) donne le texte parlé et l’ordre des clics pour les 22 diapositives du PowerPoint. Les diapositives 1 à 13 du guide suivent le même ordre que le diaporama interactif (depuis le 12 décembre : reproductibilité, résultats, puis les quatre paramètres testés). Les [courbes des paramètres](../presentation/soutenance-interactive.html#14.4) occupent ensuite la diapositive 14 du HTML, qui n’a pas de page dans le guide : à partir de la diapositive 14 du guide, ajoutez 1 pour retrouver la même diapositive dans le HTML interactif. Pour lire les notes de la version interactive, appuyez sur **N**.

Depuis le 11 décembre, l’exposé suit **les six points demandés par l’enseignant** (problématique et hypothèse, état de l’art et baseline, contribution et justification, protocole et reproductibilité, résultats et interprétation, conclusion et limites), et le guide aussi : chaque page donne le numéro du point, et le tableau de la page 2 compare la durée visée à la durée demandée pour chaque point.

| Pages | Contenu |
|---|---|
| 1 | couverture |
| 2 | comment utiliser le guide ; qui parle et quand (durée demandée, durée visée et horloge de chaque point ; le point 4 est partagé) ; sept règles simples |
| 3 | les commandes du diaporama (touches, vue présentateur, touche A pour les diapos de secours) ; les dix minutes avant ; ce qu’on fait vivre à l’écran |
| 4 | la partie de chacun en 3 phrases ; le message de l’exposé ; ce que nous n’affirmons pas ; si tu perds le fil |
| 5 | mini-dictionnaire : le mot simple, le mot de l’article, ce que c’est en facile |
| 6 à 27 | **une page par diapositive** (page = diapositive + 5) : miniature avec tous les éléments, à retenir, une image pour s’en souvenir, ce que je dis avec le clic qui déclenche chaque phrase, ce qui apparaît à chaque clic, ce qu’on fait à l’écran, la phrase de passage, trois questions probables ; les pages 26 et 27 sont les deux diapositives de secours (threads, M4) |
| 28 et 29 | annexe : les 16 questions probables, avec une réponse facile à dire et qui répond en premier |
| 30 | aide-mémoire : les six chiffres à retenir, puis tous les chiffres, avec le numéro de la diapositive |

Abdelaali présente les diapositives 1 à 9 (introduction, points 1 à 3, données et matériel du point 4 : 823 mots, environ 5 min 35 s), Mohamed les diapositives 10 à 19 (fin du point 4, points 5 et 6 : 890 mots, environ 5 min 50 s) : violet et turquoise, comme dans le diaporama. La première répartition (points 1 à 4 contre 5 et 6) donnait 59 % du texte à Abdelaali : elle a été corrigée. **Le texte de « Ce que je dis » est celui des notes de la vue présentateur**, sauf sur deux diapositives où le guide garde sa propre version (plan et compromis, voir plus bas ; 1 713 mots pour les diapositives 1 à 19). Les durées affichées sur chaque page viennent des notes. Les notes techniques d’avant (vocabulaire de l’article) ne sont plus utilisées. **La répartition des orateurs et des questions (huit chacun) est une proposition à confirmer entre vous** ; elle est celle de la fiche de réponses du diaporama (touche Q).

## Fichiers

| Fichier | Rôle |
|---|---|
| `guide_content.py` | **tout le texte du guide** : à modifier pour changer une phrase, une réponse ou un chiffre |
| `build_guide.py` | assemble les pages et imprime le PDF avec Chrome ou Edge |
| `miniatures.py` | recapture les miniatures depuis le diaporama (à relancer si une diapositive change) |
| `miniatures/` | les 22 images des diapositives, avec tous leurs éléments affichés |

## Refaire le PDF

Lancez ces commandes depuis la racine du dépôt. Après un changement du texte parlé dans `guide_content.py`, exécutez le [générateur de notes](../presentation/interactive-src/make_notes.py) pour mettre à jour `notes.json`, utilisé par le guide et le diaporama interactif. Si le contenu affiché change, [reconstruisez le diaporama HTML](../presentation/README.md#la-version-html-interactive--conçue-pour-le-navigateur) avant de refaire les miniatures.

```bash
pip install pillow pypdf fonttools brotli          # une fois
python sources/presentation/interactive-src/make_notes.py  # si le texte parlé a changé
python sources/guide/miniatures.py                  # seulement si le diaporama a changé
python sources/guide/build_guide.py
```

Il faut Chrome ou Edge installé (variable d’environnement `NAVIGATEUR` pour indiquer un autre exécutable). Le script **refuse de produire le PDF** si le guide et le diaporama divergent : nombre de clics d’une diapositive différent de celui de `slides.js`, orateur différent de celui de `notes.json`, ou nombre de pages inattendu (une page qui déborde en ajoute une).

## Ce qui a été vérifié, et ce qui ne l’a pas été

- La marge libre au-dessus du pied de page est **mesurée par le script pour chaque page** : il refuse de produire le PDF si une page a moins de 3 mm (dernier résultat, le 12 décembre : au moins 5 mm). Une douzaine de pages ont été relues à l’écran après la mise à jour (1 à 5, 8, 12, 20, 21, 26, 28, 30 et d’autres) ; les autres ont seulement passé les contrôles automatiques.
- Le nombre de clics de chaque page est comparé automatiquement à celui du diaporama ; les durées et les orateurs viennent de `notes.json`.
- **Le PDF fini a été relu par un script, sur le texte extrait du PDF lui-même** (11 décembre, puis une nouvelle passe le 13 décembre après le nouvel ordre des diapositives 10 à 13 : 248 contrôles réussis, 3 signalés) : 30 pages, aucune police Type 3, pied de page présent partout ; pour chacune des 22 pages de diapositives : bon bandeau (« diapositive n sur 20 » ou « annexe »), bon orateur, bonne durée, bon nombre de clics (comparé à `slides.js`), une miniature, liste des clics complète, texte « Ce que je dis » **identique** à `notes.json`, deux ou trois questions probables ; fiche de 16 questions répartie 8 et 8 ; chiffres de la page 30 ; aucun terme périmé (ancienne répartition, anciens totaux). Trois contrôles signalent un écart. **Page 7 (plan, clic 2) :** le guide garde le texte dicté pour la diapositive 2 (« Puis les réglages et les conditions des essais. Cinq : les résultats. Six : la conclusion et les limites »), alors que `make_notes.py` met dans la vue présentateur du HTML une autre phrase (« La deuxième partie présente la reproductibilité, puis le profil énergétique… ») ; à décider avec Mohamed. **Page 24 :** le texte « Ce que je dis » y suit un encadré « Sur l’écran » ; relue à la main, identique. **Page 20 (compromis) :** le guide suit le PowerPoint et garde la phrase sur les 6 threads au clic 3, alors que `notes.json` (vue présentateur du HTML) dit « On retient le gain d’énergie avec k… », car le tableau du HTML n’a plus la ligne des threads (voir `make_notes.py`) ; l’écart est écrit dans l’encadré « Sur l’écran » de la page. Le script n’est pas dans le dépôt.
- **Contrôle automatique des nombres :** chaque nombre du texte dit, des réponses et des chiffres à connaître a été cherché dans l’article (`paper/sections/body.fr.tex`), `data/ENTREES_PLY.md`, les données et le texte du diaporama : tous retrouvés, sauf « 9,8 W » qui est l’arrondi de 9,78 W de l’article, et « 13,0 % » (temps à 6 threads), qui n’est plus dans les données du diaporama depuis que la ligne des threads a quitté le tableau du HTML : retrouvé dans `results/article/threads_effets.csv` (moyenne des quatre séquences : −12,97 %). Ce contrôle ne détecte pas un nombre attribué à la mauvaise phrase : relis les réponses chiffrées, surtout celles de la page 20 (compromis), qui viennent d’un calcul fait pour la présentation et non d’un tableau de l’article.
- Les polices (Geist et Bricolage Grotesque, licence SIL OFL, celles du diaporama) sont embarquées comme vraies polices : le texte est net et sélectionnable.
- Les phrases sont courtes et en mots de tous les jours : une seule phrase de plus de 20 mots dans le texte dit, la page 20 (les 14 phrases trop longues de la première version ont été coupées le 11 décembre ; mesuré le 13 décembre : 9 mots par phrase en moyenne, 190 phrases), 0,3 terme technique pour 100 mots. Les mots du diaporama (patch, thread, RAPL, BD-rate, séquence…) restent, mais chacun est expliqué à voix haute ou dans le dictionnaire.
- **Non vérifié :** une lecture à voix haute avec chronomètre. Les durées sont des estimations tirées du nombre de mots ; les phrases du guide sont plus courtes que les notes du diaporama et se disent avec tes mots, pas par cœur. Les réponses aux questions probables sont courtes : relis-les avec l’article (`paper/`) si une question vise un détail.
