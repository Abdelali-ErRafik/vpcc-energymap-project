# Présentation de soutenance

Exposé de 10 à 15 minutes en français, suivi d’une discussion : **« Où va l’énergie dans V-PCC ? »**. Seize diapositives : quinze pour l’exposé (environ 12 minutes à voix haute) et une de références. L’exposé suit **six chapitres, qui sont six questions** (la question, la mesure, les résultats, les leviers, le modèle, la conclusion). Abdelaali présente les trois premiers, Mohamed les trois derniers : le passage de parole a lieu entre les diapositives 8 et 9. Chaque diapositive arrive avec son titre seul ; **un clic fait apparaître chaque temps du discours** (graphique, carte, chiffre).

| Fichier ou dossier | Contenu |
|---|---|
| [`soutenance.pptx`](soutenance.pptx) | **la présentation PowerPoint** : 16 diapositives, mode clair, apparition au clic, texte et formes modifiables, notes de l’orateur dans chaque diapositive (avec l’ordre des clics) |
| [`soutenance-interactive.html`](soutenance-interactive.html) | **la présentation conçue pour le navigateur** (295 Ko, un seul fichier, hors ligne) : graphiques vivants tracés depuis les données de l’article, curseurs et explorateurs, animations, transitions de chapitre, vue présentateur avec aperçu en direct de la diapositive en cours et de la suivante ; voir « La version HTML interactive » plus bas |
| [`interactive-src/`](interactive-src) | les **sources** de la version interactive (textes et diapositives dans `src/slides.js`, graphiques dans `src/charts.js`, style dans `src/style.css`) et le script qui assemble le fichier unique ; voir plus bas |
| [`soutenance.html`](soutenance.html) | **copie fidèle du PowerPoint en un seul fichier HTML** (2 Mo) : mêmes diapositives, mêmes 36 clics, mêmes notes ; moins riche que la version interactive, gardée comme solution de repli ; voir « L’ancienne version HTML » plus bas |
| [`../guide/`](../guide) | **le guide de présentation** (PDF de 23 pages) : ce que chacun dit, diapositive par diapositive, en mots simples, avec le clic qui déclenche chaque phrase, les questions probables et les chiffres à connaître ; voir le [README du guide](../guide/README.md) |
| [`soutenance.pdf`](soutenance.pdf) | les mêmes 16 diapositives en PDF, exportées par PowerPoint depuis le fichier ci-dessus, tout affiché : à projeter si PowerPoint manque, ou à imprimer (le PDF n’a pas d’animation) |
| [`notes-orateur.md`](notes-orateur.md) | le texte des notes de chaque diapositive, avec la durée visée, le nom de la personne qui parle et l’ordre des clics, et la fiche de questions-réponses (notes de la diapositive 15) ; généré à partir du fichier PowerPoint |
| [`images/`](images) | les six graphiques des diapositives, en PNG sur fond blanc, et les cinq pictogrammes du pipeline V-PCC (`images/pictogrammes/`) |
| [`generer_graphiques.py`](generer_graphiques.py) | redessine les six graphiques à partir de `results/article/*.csv` (mêmes calculs que les figures de l’article, en plus grand) |
| [`generer_pictogrammes.py`](generer_pictogrammes.py) | redessine les cinq pictogrammes schématiques de la diapositive 3 |
| [`deck/`](deck) | **ancienne version** du diaporama en ligne (sombre, six parties par personne) : voir « À savoir » plus bas |

## Les six chapitres

La frise en bas de chaque diapositive nomme les six chapitres et surligne celui en cours ; sa **couleur** indique qui parle (violet : Abdelaali, turquoise : Mohamed), comme la pastille en haut à droite. La diapositive 2 présente le fil de l’exposé.

| Chapitre | Question | Diapositives | Qui parle |
|---|---|---|---|
| Introduction | | 1 titre · 2 fil de l’exposé | Abdelaali |
| 1 · La question | Pourquoi mesurer l’énergie de V-PCC ? | 3 contexte, pipeline V-PCC, hypothèses H1 et H2 | Abdelaali |
| 2 · La mesure | Comment mesurer, et avec quelle confiance ? | 4 les dix étapes et RAPL · 5 protocole · 6 validation | Abdelaali |
| 3 · Les résultats | Où va l’énergie ? | 7 énergie et temps par étape · 8 à l’intérieur des étapes | Abdelaali |
| 4 · Les leviers | Que peut-on changer ? | 9 le paramètre k · 10 nombre de threads | Mohamed |
| 5 · Le modèle | Peut-on prédire le coût ? | 11 le modèle fixé à l’avance échoue · 12 M4 et ablation | Mohamed |
| 6 · La conclusion | Que retenir, et que reste-t-il à faire ? | 13 limites · 14 conclusion · 15 questions | Mohamed (15 : ensemble) |
| Références | | 16 | |

Le fichier PowerPoint a les mêmes huit sections (Introduction, six chapitres, Références) dans son volet de navigation. L’ordre est « question, mesure, résultats, leviers, modèle, conclusion » : on explique comment on mesure avant de montrer ce que la mesure donne. Les durées visées sont dans [`notes-orateur.md`](notes-orateur.md) ; elles sont **calculées d’après le nombre de mots des notes** (1 849 mots), à 150 mots par minute : Abdelaali environ 6 min 10 s, Mohamed environ 6 min 15 s, total environ 12 min 25 s. À 165 mots par minute, environ 11 min 15 s ; à 135, environ 13 min 50 s : l’exposé reste dans la fenêtre de 10 à 15 minutes dans les trois cas. Ce sont des estimations, pas un chronométrage : le jour où vous répétez à voix haute, remplacez-les. Répartition des orateurs proposée, à confirmer.

Pour changer de personne dans le fichier PowerPoint : Affichage, puis Masque des diapositives ; les mises en page « C1 » à « C6 » portent la pastille de la personne (lettre et prénom), la couleur et le fond ; puis adapter la couverture (diapositive 1), le fil de l’exposé (diapositive 2) et les phrases de passage dans les notes des diapositives 8 et 9.

## Les clics : comment se déroule une diapositive

- La diapositive arrive avec son titre et la frise ; rien d’autre. **Chaque clic (ou flèche droite) fait apparaître le « temps » suivant** : un graphique, une carte, un chiffre, une réserve. Quand tous les temps sont apparus, le clic suivant passe à la diapositive suivante.
- **36 clics en tout** : par exemple, diapositive 3 : le pipeline V-PCC, puis « ce que l’on sait / ce qui manque », puis H1, puis H2 ; diapositive 6 : un clic par argument de validation ; diapositive 9 : le graphique, le levier k, puis la réserve « à confirmer ». La diapositive 14 révèle les trois résultats, puis **la décision de mode de HM en dernier message**.
- **Sans clic :** la couverture (le titre apparaît seul ; un clic présente les deux orateurs), la diapositive de questions et celle de références.
- **L’ordre des clics est écrit sous chaque note** (ligne « ▶ CLICS : 1) … 2) … ») pour la répétition.
- **Transitions :** fondu de 0,6 s entre les diapositives ; poussée vers la gauche de 0,9 s à l’arrivée de la diapositive 9, qui marque le passage de parole. Les apparitions sont des fondus (les graphiques et le pipeline se dévoilent de gauche à droite).
- **Où les voir :** en mode Diaporama (touche F5). Elles ne se voient ni en mode Normal, ni dans le PDF.
- **Tout afficher d’un coup** (répétition, impression, relecteur) : Diaporama, Configurer le diaporama, cocher « Afficher sans animation » (les transitions restent).
- **Ce qui a été vérifié :** le nombre de clics de chaque diapositive, l’absence de démarrage automatique en dehors de la couverture, des questions et des références, et les transitions ont été relus dans le fichier enregistré par PowerPoint ; le fichier s’ouvre et s’exporte dans PowerPoint. La lecture en mode Diaporama n’a pas été jouée sur un écran : à essayer une fois en entier avant le jour J.

## La version HTML interactive : conçue pour le navigateur

`soutenance-interactive.html` n’est **pas une copie du PowerPoint** : mêmes six chapitres, mêmes textes et mêmes notes, mais elle utilise ce qu’un navigateur sait faire et qu’un PowerPoint ne sait pas faire. Un seul fichier de 295 Ko, **aucune ressource externe**, donc hors ligne ; double-clic pour l’ouvrir (Chrome, Edge ou Firefox récents), puis **F** pour le plein écran.

- **Graphiques vivants.** Tous les graphiques sont tracés en SVG à partir des nombres des CSV de l’article (extraits par [`interactive-src/make_data.py`](interactive-src/make_data.py) dans `deck_data.json`), pas à partir d’images. Le survol d’une barre ou d’un point affiche ses valeurs exactes ; les graphiques se dessinent au clic. Recalculé à partir des CSV : la baisse d’énergie de k = 16 à 8 retombe sur −3,74 %, la valeur de l’article.
- **Explorateurs.** Diapositive 9 : un **curseur sur k** (5 à 64) donne l’énergie, le débit et le PSNR de chaque valeur. Diapositive 10 : un sélecteur de threads. Diapositives 7, 8, 10, 11 et 12 : les **légendes sont cliquables** (isoler une étape, une séquence ou un modèle). Diapositive 12 : un **explorateur de la prédiction de M4** (choisir la séquence et le paramètre, voir l’énergie mesurée contre l’énergie prédite et l’erreur, valeur par valeur).
- **Animations qui expliquent.** Diapositive 3 : le pipeline V-PCC s’anime (nuage de points qui tourne, patches, images, **découpage en blocs de l’encodeur HM**, flux de bits) ; le bloc de HM se découpe en quatre, puis en plus petits blocs, et chaque bloc reçoit un mode (couleur), ce qui prépare le message final sur la décision de mode. Diapositive 4 : une sonde RAPL « mesure » chacune des dix étapes l’une après l’autre. Diapositive 10 : une rangée de six noyaux s’allume selon le nombre de threads choisi. Compteurs, jauge, grilles de points (31 sur 32, 61 sur 64).
- **Pictogrammes.** Un jeu de 21 icônes au même trait, dessinées dans le code (aucune bibliothèque, aucune image) : une par chapitre (diapositive 2, et sur le carton plein écran de chaque chapitre), sur les cartes des diapositives 3, 4, 5, 10, 11 et 15. Ils ne changent ni le texte ni le nombre de clics.
- **Transitions.** Fond de couleur qui glisse d’une diapositive à l’autre, pastille de chapitre et frise de progression animées, **carton plein écran à chaque changement de chapitre** (touche **T** pour le couper), passage de parole signalé par la pastille de l’orateur.
- **Vue présentateur (touche P).** Deuxième fenêtre avec un **aperçu en direct** de la diapositive en cours *et* de l’état exact après le prochain clic, les notes, l’ordre des clics, le chronomètre comparé à la durée visée. Il faut autoriser les fenêtres pop-up pour ce fichier.
- **Autres touches.** **Q** : fiche questions-réponses en surimpression (cliquer une question affiche la réponse) · **N** notes · **G** aller à · **B** écran noir · **H** aide · flèches, espace, clic, clic droit, glisser au doigt pour avancer ou reculer. Adresse `#9.1` : diapositive 9, premier clic.
- **Impression (Ctrl+P).** 16 pages, une par diapositive, tout affiché et compteurs à leur valeur finale.
- **37 clics** (le PowerPoint en a 36 : les diapositives 4, 7, 8 et 12 sont découpées autrement). L’ordre des clics affiché dans la vue présentateur est celui de cette version ; `notes-orateur.md` suit le PowerPoint. Le texte parlé des notes est le même.
- **Illustration schématique.** Le nuage de points coloré (couverture, pipeline) est généré : ce n’est pas l’une des quatre séquences mesurées, et la couverture le dit.
- **Polices.** Bricolage Grotesque, Geist et Geist Mono (licence SIL OFL), embarquées dans le fichier : l’affichage ne dépend pas des polices de la machine.
- **Ce qui a été vérifié** (Chrome, sans écran, avec un vrai contrôle du navigateur) : les 16 diapositives rendues à leur dernier clic et relues une à une ; un test automatique **en temps réel** parcourt les 53 états (16 diapositives et 37 clics) en avant puis en arrière et vérifie, à chaque état, que chaque élément et chaque compteur est dans le bon état, **sans aucune erreur** ; le curseur de k, le sélecteur de threads, les légendes et l’explorateur de M4 ont été manipulés ; le carton de chapitre a été capturé en cours d’animation ; **la vue présentateur s’ouvre avec la touche P dans Chrome et dans Edge**, ses deux aperçus suivent les clics et son bouton ▶ fait avancer la présentation ; les touches d’une télécommande (page suivante, page précédente, espace, entrée, point pour l’écran noir) font ce qu’il faut ; avec « réduire les animations » activé dans le système, le carton de chapitre, les flèches et le nuage s’arrêtent ; l’impression donne 16 pages ; la fiche Q, l’aide et les notes s’ouvrent ; la page se met à l’échelle d’une fenêtre 1366 × 768 ou verticale ; quatre diapositives ont aussi été rendues dans Edge et Firefox. **Lisibilité :** 99 % des caractères font 24 px ou plus sur la diapositive de 1920 × 1080 (12 pt sur une diapositive de 13,33 pouces), et 40 % font 28 px ou plus (14 pt) ; tout texte sur fond clair atteint un contraste d’au moins 4,5:1 (le gris des axes et l’orange d’un titre ont été foncés) ; les étiquettes blanches sur les barres colorées sont grandes et en gras. **Fluidité :** sans carte graphique (mode logiciel du navigateur, le pire cas), la couverture et le pipeline tournent à 60 images par seconde ; une première version, avec un flou d’arrière-plan, tombait à 4 images par seconde dans ce même cas, d’où le retrait des flous. Si malgré tout l’affichage saccade (moins de 20 images par seconde pendant 4 secondes), les effets décoratifs se coupent tout seuls ; **`?lite`** à la fin de l’adresse les coupe d’emblée. Le test automatique est intégré : ajouter `?selftest` à l’adresse le relance (environ 3 minutes).
- **Ce qui n’a pas été vérifié :** Safari et les Mac ; la lecture par une personne devant un projecteur ; la vue présentateur dans Firefox ; une vraie télécommande (seules ses touches ont été simulées) ; l’écran tactile. **Limite connue :** une grande partie du texte courant (cartes, notes sous les graphiques) fait 25 à 28 px, soit 12,5 à 14 pt : lisible sur un écran d’ordinateur ou un projecteur de salle de classe, juste dans une grande salle. La version PowerPoint tient 14 pt partout, pas celle-ci. **À dérouler une fois en entier, avec le chronomètre, sur la machine de la salle.** Les durées visées restent des estimations tirées du nombre de mots.
- **Modifier :** les sources sont dans [`interactive-src/`](interactive-src). Pour changer un texte, un chiffre ou un ordre de clic : éditer `src/slides.js`, puis, dans ce dossier, `node build_deck.js ../soutenance-interactive.html` (Node, essayé avec la version 20 ; aucune dépendance à installer ; le script refuse de produire un fichier qui contiendrait une ressource externe ou un nombre de balises script inattendu). Pour recalculer les graphiques après un changement des CSV : `python make_data.py <racine du dépôt> deck_data.json` (pandas et numpy). Les notes de l’orateur et les durées viennent de `notes.json` (extrait du PowerPoint : à modifier là pour que la vue présentateur les reflète). Le PowerPoint reste le fichier le plus facile à modifier à deux.
- **Si du texte de programme s’affiche à l’écran :** le fichier n’est pas lu comme une page web (aperçu OneDrive, éditeur de texte, messagerie) ou il a été modifié. Rouvrez le fichier d’origine avec Chrome, Edge ou Firefox (clic droit, « Ouvrir avec »).

## L’ancienne version HTML : copie fidèle du PowerPoint

`soutenance.html` contient tout (diapositives, graphiques, polices, notes) : **aucune ressource externe**, donc elle fonctionne hors ligne, et elle s’affiche à l’identique sur Windows, Mac et Linux, ce qui évite le risque de polices du PowerPoint. Elle est **générée à partir du même code que le PowerPoint** : mêmes textes, mêmes positions, mêmes clics, mêmes notes.

- **Ouvrir :** double-clic sur le fichier (Chrome, Edge ou Firefox récents), puis **F** pour le plein écran. Un clic de souris, la flèche droite, la barre d’espace ou la touche « page suivante » d’une télécommande donnent le clic suivant, puis la diapositive suivante ; la flèche gauche ou le clic droit reviennent en arrière.
- **Touches :** **N** affiche les notes sur l’écran · **P** ouvre la vue présentateur dans une deuxième fenêtre (notes, ordre des clics, prochain clic, diapositive suivante, chronomètre comparé à la durée visée ; il faut autoriser les fenêtres pop-up pour ce fichier) · **G** aller à une diapositive · **B** ou **.** écran noir · **H** aide · **Début** et **Fin**. L’adresse garde la position (`#9.1` : diapositive 9, premier clic), pratique pour reprendre une répétition.
- **Imprimer en PDF :** Ctrl+P, « Enregistrer au format PDF » : les 16 diapositives sortent avec tout affiché, au format 1920 × 1080.
- **Polices :** « Segoe UI » si elle est installée (Windows), sinon **Selawik**, police libre de Microsoft (licence SIL OFL 1.1) conçue pour avoir les mêmes largeurs que Segoe UI, et embarquée dans le fichier. Les repères en chasse fixe utilisent Consolas ou, à défaut, une police à chasse fixe du système : leur largeur peut changer un peu.
- **Mêmes transitions que le PowerPoint :** fondu entre les diapositives, poussée à l’arrivée de la diapositive 9 ; apparitions en fondu, graphiques dévoilés de gauche à droite.
- **Ce qui a été vérifié :** les 16 diapositives ont été rendues dans Edge avec tous leurs clics effectués, et comparées à l’export PowerPoint ; trois diapositives ont aussi été rendues à des états intermédiaires (avant tout clic, après un ou deux clics) ; un test automatique a parcouru la présentation en avant puis en arrière (51 étapes : 36 clics et 15 changements de diapositive) **sans erreur dans Chrome 158, Firefox 146 et Edge** ; la vraie fenêtre présentateur (touche P) s’ouvre et se remplit correctement dans Chrome et Edge ; l’impression donne 16 pages ; le fichier ne référence aucune ressource externe.
- **Ce qui n’a pas été vérifié :** Safari, un Mac, la fenêtre présentateur dans Firefox, de vraies pressions de touches (le test appelle directement les fonctions de navigation), les touches d’une télécommande, et un projecteur. À essayer sur la machine de la salle avant le jour J.
- **Si du texte de programme s’affiche à l’écran** (par exemple « function openPresenter… ») : le fichier n’est pas lu comme une page web, ou il a été modifié. Rouvrez le fichier d’origine avec Chrome, Edge ou Firefox (clic droit, « Ouvrir avec »), pas depuis un aperçu OneDrive, un éditeur de texte ou une messagerie, et ne l’enregistrez pas depuis un éditeur qui reformate le code. Le fichier est construit pour qu’aucune balise de script ne puisse en interrompre un autre, et la construction refuse de produire un fichier qui n’en aurait pas exactement deux.
- **Limite :** ce fichier n’est pas fait pour être modifié à la main. Si le PowerPoint change, le HTML doit être régénéré (le script de génération est dans la session de travail, pas dans ce dépôt) : le PowerPoint reste la référence et le seul fichier facile à modifier pour vous deux.

## Ce que montrent les diapositives, et ce qui y est défini

- **Diapositive 3, le pipeline V-PCC :** cinq pictogrammes (nuage 3D, patches 2D, trois images, encodeur HM, flux compressé), qui apparaissent un par un. Ce sont des dessins **schématiques** : la silhouette en points colorés illustre ce qu’est un nuage de points, ce n’est pas l’une des quatre séquences mesurées.
- **Diapositive 4, les dix étapes :** les trois étapes en couleur (patches, HM géométrie, HM attributs) reprennent les couleurs du graphique de la diapositive 7, mais sans leurs chiffres : les résultats viennent après la mesure.
- **Termes définis là où ils apparaissent :** décision de mode de HM (8), RAPL (4), MAPE (axe, 11), IC, all-intra, Holm (5), k (5 et 9), QP (5), BD-rate (9).
- **Diapositive 14, le dernier message :** la décision de mode de HM, 38–47 % de l’énergie des dix étapes (lot C), plus que toute la génération des patches sur chacune des quatre séquences, avec la même part dans HM partout (64–67 %). Ces chiffres sont ceux de l’article.
- **Texte :** tout le texte du contenu fait 14 points ou plus (vérifié par script sur le fichier). Seuls les numéros de page et les libellés de la frise, en bas, font 13 points.

## Le fichier PowerPoint

- **Structure :** un thème « Aurora clair » (couleurs et polices) ; dix mises en page (couverture, fil de l’exposé, une par chapitre de « C1 » à « C6 », questions, références) ; huit sections. Chaque mise en page porte le fond, le libellé du chapitre, la personne qui parle et la frise de progression : ils se modifient à un seul endroit.
- **Contenu :** texte, cartes, pastilles et schéma des dix étapes sont des objets PowerPoint modifiables ; les titres sont de vrais titres (plan de la présentation, lecteurs d’écran). Les notes de l’orateur sont dans le volet « Notes » de chaque diapositive.
- **Images :** les six graphiques (barres d’erreur, hachures et repères par séquence, que les graphiques PowerPoint ne savent pas reproduire) et les cinq pictogrammes. Pour les modifier, régénérer les images (voir plus bas) et les remplacer.
- **Polices :** Segoe UI et Consolas, livrées avec Office sous Windows. Sur Mac, PowerPoint les remplace par une police voisine : l’espacement peut alors changer légèrement ; vérifier avant le jour J.
- **Vérifié :** le fichier passe la validation de structure, s’ouvre dans PowerPoint, et les 16 diapositives ont été exportées et relues une à une (débordements corrigés). Les graphiques et les pictogrammes se régénèrent à l’identique depuis les scripts de ce dossier.

## Direction visuelle

Mode clair : fond blanc bleuté avec un voile violet (chapitres 1 à 3) ou turquoise (chapitres 4 à 6), cartes blanches à l’ombre légère, graphiques sur fond blanc. Deux couleurs suivent la personne qui parle ; le **texte** de la frise et des repères dit le contenu. L’ambre signale les réserves (« à confirmer », « a posteriori »), le vert et le rose la réussite et l’échec des critères. Polices : Segoe UI et Consolas.

## Régénérer les images

Depuis la racine du dépôt, après avoir produit `results/article/` (voir le [README racine](../../README.md)) :

```bash
python sources/presentation/generer_graphiques.py . sources/presentation/images
python sources/presentation/generer_pictogrammes.py sources/presentation/images/pictogrammes
```

Le premier script écrit les six PNG (fond blanc) ; il demande la police Arial (sinon, DejaVu Sans) et les dépendances de [`requirements.txt`](../../requirements.txt). Le second écrit les cinq pictogrammes ; il utilise Consolas gras (Windows), sinon la police par défaut de PIL, et le dessin change alors un peu. Tous les nombres des diapositives sont ceux de l’article : si l’un d’eux change, il faut aussi modifier le texte des diapositives dans le fichier PowerPoint.

## À savoir

- Les réponses aux questions probables sont dans la fiche des notes de la diapositive 15 (13 questions, dont « Que sont k et les QP ? » et « Que sont la MAPE et le BD-rate ? »), avec une répartition proposée entre les deux auteurs. Elle indique que 415 tests réussissent sur la machine de travail et que 7 se sautent (TMC2 amont ou compilateur C++ absents).
- `deck/` contient les sources de **l’ancienne version en ligne** du diaporama (outil de présentation de Claude, type « Slides », non public) : fond sombre, six parties alternant les deux personnes, diapositive de plan, sans pipeline, sans schéma des dix étapes, sans clics. Elle n’a **pas** été mise à jour : la présentation de référence est `soutenance.pptx`. Dans ces sources, les images sont référencées par l’identifiant reçu à leur téléversement en ligne. Correspondance (les fichiers de `images/` ont depuis été redessinés sur fond blanc) :

| Identifiant dans les diapositives | Fichier de `images/` |
|---|---|
| `538baa1f36469d81a03ac3a6f5463d17` | `carte_energie_temps.png` |
| `c953d28ba3271f7b6cd2b49460f17c69` | `sous_etapes.png` |
| `e40a29243b5c7cbbc95acca843e2e15c` | `sensibilite.png` |
| `27e888fa492f63e5fe29ad07ab8254a8` | `threads.png` |
| `b2a8de6fcede19b7192c325f6092034d` | `modele_mape.png` |
| `890fa25e19e2cf8d875fb999454e7f23` | `ablation.png` |

- `soutenance.pdf` est l’export PDF de `soutenance.pptx` par PowerPoint : il montre exactement le fichier PowerPoint, tout affiché, sans les animations.
- Les valeurs de plateforme (RAM, noyau, profil d’alimentation, gouverneur) ne figurent plus sur les diapositives ; si elles sont demandées, les réponses sont dans l’article et dans le README racine : elles sont rapportées par l’auteur des mesures, et les sorties brutes des commandes ne sont pas dans le dépôt.
