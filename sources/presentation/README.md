# Présentation de soutenance

Exposé de 10 à 15 minutes en français, suivi d’une discussion : **« Où va l’énergie dans V-PCC ? »**. Passage prévu le **lundi 14 décembre 2026**. Vingt diapositives pour l’exposé (environ **11 min de parole**, soit environ 12 min avec les clics, références comprises) et **deux diapositives de secours** (annexes). L’exposé suit **les six points demandés par l’enseignant**, dans son ordre : 1 problématique et hypothèse, 2 état de l’art et baseline, 3 contribution et justification, 4 protocole et reproductibilité, 5 résultats et interprétation, 6 conclusion et limites. **Répartition équilibrée (version du 11 décembre, soir) :** Abdelaali présente les diapositives 1 à 9 (introduction, points 1 à 3 et les données et le matériel du point 4, environ 5 min 20 s), Mohamed les diapositives 10 à 19 (paramètres, conditions et reproductibilité du point 4, puis les points 5 et 6, environ 5 min 45 s) : le passage de parole a lieu entre les diapositives 9 et 10. Chaque diapositive arrive avec son titre seul ; **un clic fait apparaître chaque temps du discours** (graphique, carte, chiffre).

| Fichier ou dossier | Contenu |
|---|---|
| [`soutenance.pptx`](soutenance.pptx) | **la présentation PowerPoint** : 22 diapositives, mode clair, apparition au clic, texte et formes modifiables, notes de l’orateur dans chaque diapositive (avec l’ordre des clics) |
| [`soutenance-interactive.html`](soutenance-interactive.html) | **la présentation conçue pour le navigateur** (318 Ko, un seul fichier, hors ligne) : graphiques vivants tracés depuis les données de l’article, curseurs et explorateurs, animations, transitions de point, vue présentateur avec aperçu en direct ; voir « La version HTML interactive » plus bas |
| [`interactive-src/`](interactive-src) | sources HTML interactives, avec `src/slides.js` pour les diapositives, `src/charts.js` pour les graphiques, `src/style.css` pour le style, `make_data.py` et `make_notes.py` pour les données et notes, et `build_deck.js` pour l'assemblage |
| [`soutenance.html`](soutenance.html) | **copie du PowerPoint en un seul fichier HTML** (2 Mo) : mêmes 22 diapositives, mêmes 56 clics, mêmes notes ; moins riche que la version interactive, gardée comme solution de repli |
| [`../guide/`](../guide) | **le guide de présentation** (PDF de 30 pages) : ce que chacun dit, diapositive par diapositive, en mots simples, avec le clic qui déclenche chaque phrase, les questions probables et les chiffres à connaître ; voir le [README du guide](../guide/README.md) |
| [`soutenance.pdf`](soutenance.pdf) | les mêmes 22 diapositives en PDF, exportées par PowerPoint depuis le fichier ci-dessus, tout affiché : à projeter si PowerPoint manque, ou à imprimer (le PDF n’a pas d’animation) |
| [`notes-orateur.md`](notes-orateur.md) | le texte des notes de chaque diapositive, avec la durée visée, le nom de la personne qui parle et l’ordre des clics, et la fiche de questions-réponses (notes de la diapositive 19) ; généré à partir du fichier PowerPoint |
| [`images/`](images) | les six graphiques des diapositives, en PNG sur fond blanc, et les cinq pictogrammes du pipeline V-PCC (`images/pictogrammes/`) |
| [`generer_graphiques.py`](generer_graphiques.py) | redessine les six graphiques à partir de `results/article/*.csv` (mêmes calculs que les figures de l’article, en plus grand) |
| [`generer_pictogrammes.py`](generer_pictogrammes.py) | redessine les cinq pictogrammes schématiques de la diapositive 4 |
| [`deck/`](deck) | **ancienne version** du diaporama en ligne (sombre, six parties par personne) : voir « À savoir » plus bas |

## Les six points demandés, et ce que couvre chaque diapositive

L’enseignant demande de présenter, dans cet ordre : **1** problématique et hypothèse (1 min : question, objectifs, métriques principales) ; **2** état de l’art et baseline (1 à 2 min : travaux proches, méthode ou codec de référence) ; **3** contribution et justification (2 à 3 min : apports, modifications proposées et leur justification) ; **4** protocole et reproductibilité (2 à 3 min : données, matériel, paramètres, métriques, conditions expérimentales) ; **5** résultats et interprétation (3 à 4 min : résultats, comparaison à la baseline, compromis qualité, débit, énergie et temps) ; **6** conclusion et limites (1 à 2 min). Il demande aussi de **distinguer les résultats mesurés de ceux qui sont recalculés, estimés ou simulés**, et de comparer dans des conditions cohérentes et expliquées.

La frise en bas de chaque diapositive nomme les six points et surligne celui en cours ; sa **couleur** indique qui parle (violet : Abdelaali, turquoise : Mohamed), comme la pastille en haut à droite. La diapositive 2 présente le plan.

| Point | Demandé | Visé | Diapositives | Qui parle |
|---|---|---|---|---|
| Introduction | | 0 min 35 s | 1 titre · 2 plan | Abdelaali |
| 1 · Problématique et hypothèse | 1 min | 0 min 50 s | 3 question, hypothèses H1 et H2, objectifs, six métriques | Abdelaali |
| 2 · État de l’art et baseline | 1 à 2 min | 1 min 05 s | 4 pipeline V-PCC, ce que l’on sait, ce qui manque · 5 baseline : TMC2 25.0 et HM 16.20 aux réglages par défaut, règle de comparaison | Abdelaali |
| 3 · Contribution et justification | 2 à 3 min | 2 min 05 s | 6 les quatre apports et leurs raisons · 7 la modification : dix étapes, sondes RAPL · 8 justification de la mesure (sondes, réplication, validation interne, limite) | Abdelaali |
| 4 · Protocole et reproductibilité (début) | 2 à 3 min (point entier : 2 min 00 s) | 0 min 45 s | 9 quatre séquences et matériel | Abdelaali |
| 4 · Protocole et reproductibilité (suite) | | 1 min 15 s | 10 paramètres, conditions, cinq lots · 11 ce qui est public, et statut de chaque résultat | Mohamed |
| 5 · Résultats et interprétation | 3 à 4 min | 3 min 10 s | 12 carte de l’énergie · 13 à l’intérieur des étapes · 14 le levier k · 15 **compromis** énergie, temps, débit, qualité · 16 modèle de coût | Mohamed |
| 6 · Conclusion et limites | 1 à 2 min | 1 min 20 s | 17 limites · 18 conclusion · 19 questions | Mohamed (19 : ensemble) |
| Références | | | 20 | |
| Annexes (secours) | | | 21 threads · 22 M4, ablation et explorateur | Ensemble |

Les durées visées sont dans [`notes-orateur.md`](notes-orateur.md) ; elles sont **calculées d’après le nombre de mots des notes** (1 639 mots), à 150 mots par minute : Abdelaali 5 min 20 s (779 mots, 27 clics, 48 %), Mohamed 5 min 45 s (860 mots, 24 clics, 52 %), total 11 min 05 s de parole. **Il faut ajouter les clics :** environ une seconde par clic et par changement de diapositive (51 clics et 19 changements), soit environ 12 min à 150 mots par minute ; à 135 mots par minute, environ 13 min 20 s ; à 165, environ 11 min 05 s. L’exposé reste dans la fenêtre de 10 à 15 minutes dans les trois cas, et chaque point est dans sa fourchette (le point 1 vise 50 s pour la minute demandée). À 120 mots par minute (débit lent), on arrive à environ 14 min 50 s : encore sous 15 minutes (c’est la limite : ne pas parler plus lentement). Ce sont des estimations, pas un chronométrage : le jour où vous répétez à voix haute, remplacez-les. **Historique de la répartition :** la première version donnait à Abdelaali 59 % des mots et 32 clics sur 51 (1 068 mots, 7 min 10 s) contre 41 % à Mohamed : elle a été jugée inéquitable par Abdelaali et corrigée le 11 décembre ; le texte parlé a en même temps été raccourci d’environ 15 % (1 803 mots avant, 1 639 maintenant) pour garder de la marge sous 15 minutes avec les clics. Pour 10 minutes, l’enseignant conseille de s’en tenir au minimum de chaque point ; avec plus de temps, de développer la méthode, les comparaisons et les résultats : les points 3, 4 et 5 pèsent 7 min 15 s sur 11 min 05 s. **Répartition à confirmer avec Mohamed.**

### Mesuré, estimé, calculé

La diapositive 11 énonce les trois statuts ; des **étiquettes de couleur** les rappellent sur les diapositives de résultats (MESURÉ en vert, ESTIMÉ en jaune, CALCULÉ en bleu).

| Statut | Quoi |
|---|---|
| **Mesuré** (compteur RAPL, temps réel) | énergie et temps de chaque étape, sous-étapes de la génération des patches, effets des quatre paramètres, threads, coût des sondes, débit et qualité |
| **Estimé** | énergie des sous-étapes de HM : l’énergie de l’encodage est répartie selon la part de temps de chaque catégorie (échantillon toutes les 5 ms) |
| **Calculé** | effets relatifs et intervalles de confiance, erreurs des modèles (validation croisée entre séquences) |
| **Simulé** | rien |

### Comparaisons dans des conditions cohérentes

Toutes les comparaisons sont des **effets relatifs à la baseline** (TMC2 v25.0 et HM-16.20 aux réglages par défaut : k = 16, 10 itérations, QP 24 et 32, point de débit r3, un thread), sur la même machine, avec le même binaire, dans le même lot, par paires. Les joules absolus ne sont jamais comparés d’un lot à l’autre (ils dérivent jusqu’à 23 %). La diapositive 15 résume les compromis : k de 16 à 8 (−3,7 % d’énergie, −5,9 % de temps, +1,0 % de débit, qualité inchangée), itérations de 10 à 5 (rien à gagner), QP de géométrie de 24 à 32 (−4,9 % d’énergie, −12,7 % de débit, −3,2 dB de PSNR de géométrie), QP d’attribut de 32 à 42 (−3,2 % d’énergie, −48,5 % de débit, −4,6 dB de PSNR de couleur), 6 threads au lieu de 1 (−13,0 % de temps, −4,4 % d’énergie, puissance +5 à +12 %). Ces effets sont recalculés par [`interactive-src/make_data.py`](interactive-src/make_data.py) à partir des CSV de l’article (moyenne des quatre séquences, ratio au sein de chaque bloc) ; ce tableau est calculé pour la présentation (il n’est pas dans l’article sous cette forme). Les valeurs de k et de threads recoupent l’article (−3,74 % ; −2,4 à −6,1 % d’énergie et −6,9 à −16,3 % de temps selon la séquence) ; celles des QP n’ont pas été comparées à un second calcul.

## Langue : français facile à l’oral, vocabulaire de l’article à l’écran

**Ce que vous dites** (notes du PowerPoint, vue présentateur du HTML, fiche de questions-réponses, `notes-orateur.md`) est écrit en **français facile** : le même texte que le [guide](../guide/README.md), une seule version à apprendre. Mesure du 11 décembre sur les 19 diapositives parlées : 6,3 mots par phrase, aucune phrase de plus de 20 mots et 0,3 terme technique pour 100 mots, contre 9,0 mots par phrase, 11 phrases de plus de 20 mots et 3,3 termes techniques pour 100 mots dans la version technique abandonnée (gardée pour mémoire, non utilisée, dans `make_notes.py`).

**Ce qui est écrit sur les diapositives** garde le vocabulaire de l’article et de l’enseignant (les six titres de point, all-intra, PSNR, intervalle de confiance, Holm, validation croisée, MAPE, a posteriori, BD-rate, RAPL, SHA-256) : le jury le lit, et chaque terme est expliqué en mots simples à voix haute et dans le mini-dictionnaire du guide. Ce texte affiché n’a pas été simplifié.

## Les clics : comment se déroule une diapositive

- La diapositive arrive avec son titre et la frise ; rien d’autre. **Chaque clic (ou flèche droite) fait apparaître le « temps » suivant** : un graphique, une carte, un chiffre, une réserve. Quand tous les temps sont apparus, le clic suivant passe à la diapositive suivante.
- **56 clics en tout** (51 pour les diapositives 1 à 20, 5 pour les deux annexes) : par exemple, diapositive 3 : la question, H1 et H2, les trois objectifs, les six métriques ; diapositive 8 : un clic par argument de validation ; diapositive 15 : deux lignes du tableau par clic, puis les threads et le message. La diapositive 18 révèle les trois résultats, puis **la décision de mode de HM en dernier message**.
- **Sans clic :** les diapositives de questions (19) et de références (20).
- **L’ordre des clics est écrit sous chaque note** (ligne « ▶ CLICS : 1) … 2) … ») pour la répétition.
- **Transitions du PowerPoint :** fondu de 0,6 s entre les diapositives ; poussée vers la gauche de 0,9 s à l’arrivée de la diapositive 10, qui marque le passage de parole. Les apparitions sont des fondus (les graphiques et le pipeline se dévoilent de gauche à droite). Elles se voient en mode Diaporama (F5), ni en mode Normal ni dans le PDF.
- **Tout afficher d’un coup** (répétition, impression, relecteur) : Diaporama, Configurer le diaporama, cocher « Afficher sans animation » (les transitions restent).
- **Diapositives de secours :** elles viennent après les références. Dans le PowerPoint, aller à la diapositive 21 ou 22 depuis la vue Trieuse ; dans la version HTML, touche **A**.
- **Ce qui a été vérifié (PowerPoint) :** le fichier passe la validation de structure, s’ouvre et s’exporte dans PowerPoint ; les 22 diapositives ont été exportées et relues ; le nombre de clics de chaque diapositive a été relu dans le plan d’animation (56). La lecture en mode Diaporama n’a pas été jouée sur un écran : à essayer une fois en entier avant le jour J.

## La version HTML interactive : conçue pour le navigateur

`soutenance-interactive.html` n’est **pas une copie du PowerPoint** : mêmes six points, mêmes textes et mêmes notes, mais elle utilise ce qu’un navigateur sait faire et qu’un PowerPoint ne sait pas faire. Un seul fichier de 318 Ko, **aucune ressource externe**, donc hors ligne ; double-clic pour l’ouvrir (Chrome, Edge ou Firefox récents), puis **F** pour le plein écran.

- **Graphiques vivants.** Tous les graphiques sont tracés en SVG à partir des nombres des CSV de l’article (extraits par [`interactive-src/make_data.py`](interactive-src/make_data.py) dans `deck_data.json`), pas à partir d’images. Le survol d’une barre ou d’un point affiche ses valeurs exactes ; les graphiques se dessinent au clic. Recalculé à partir des CSV : la baisse d’énergie de k = 16 à 8 retombe sur −3,74 %, la valeur de l’article.
- **Explorateurs.** Diapositive 14 : un **curseur sur k** (5 à 64) donne l’énergie, le débit et le PSNR de chaque valeur. Diapositive 21 (annexe) : un sélecteur de threads. Diapositives 12, 13, 16 et 21 : les **légendes sont cliquables** (isoler une étape, une séquence ou un modèle). Diapositive 22 (annexe) : un **explorateur de la prédiction de M4**.
- **Étiquettes de statut.** MESURÉ, ESTIMÉ ou CALCULÉ sur les cartes de résultats (voir plus haut) ; **tableau des compromis** de la diapositive 15 en cases colorées (vert : on gagne, rouge : on perd, gris : rien ne bouge).
- **Animations qui expliquent.** Diapositive 4 : le pipeline V-PCC s’anime (nuage de points qui tourne, patches, images, **découpage en blocs de l’encodeur HM**, flux de bits). Diapositive 7 : une sonde RAPL « mesure » chacune des dix étapes l’une après l’autre. Diapositive 21 : une rangée de six noyaux s’allume selon le nombre de threads choisi. Compteurs, jauge, grilles de points (31 sur 32, 61 sur 64), barres des cinq lots.
- **Pictogrammes.** Un jeu de 22 icônes au même trait, dessinées dans le code (aucune bibliothèque, aucune image) : une par point (diapositive 2 et carton plein écran), sur les cartes de plusieurs diapositives.
- **Transitions.** Fond de couleur qui glisse d’une diapositive à l’autre, pastille de point et frise de progression animées, **carton plein écran à chaque changement de point** (touche **T** pour le couper), passage de parole signalé par la pastille de l’orateur **et par un écran turquoise « Passage de parole : Mohamed prend la parole » à l’arrivée de la diapositive 10** (ajouté le 12 décembre : le point 4 étant partagé, aucun carton de point ne marquait le relais). **Les grands écrans disparaissent toujours** : seuls (environ 0,9 s pour le passage de parole, 1,25 s pour un nouveau point, puis 0,75 s de fermeture), même si le navigateur suspend les animations (ils sont alors masqués par un minuteur), et tout de suite dès qu’on appuie sur une touche ou qu’on clique après les premières 0,5 s ; un changement de diapositive demandé pendant l’écran (touche G, lien `#n`) annule le changement différé. La pastille du point (en haut à gauche) ne peut plus rester sur un texte périmé quand deux changements se suivent à moins d’une demi-seconde (défaut corrigé le 12 décembre).
- **Vue présentateur (touche P).** Deuxième fenêtre avec un **aperçu en direct** de la diapositive en cours *et* de l’état exact après le prochain clic, les notes, l’ordre des clics, le chronomètre comparé à la durée visée. Il faut autoriser les fenêtres pop-up pour ce fichier.
- **Autres touches.** **Q** : fiche questions-réponses (16 questions) en surimpression · **A** : diapositives de secours (A de nouveau : retour à la diapositive des questions) · **N** notes · **G** aller à · **B** écran noir · **H** aide · **Fin** : les références · flèches, espace, clic, clic droit, glisser au doigt pour avancer ou reculer. Adresse `#14.1` : diapositive 14, premier clic.
- **Impression (Ctrl+P).** Une page par diapositive (22), tout affiché et compteurs à leur valeur finale.
- **Le nombre de clics de chaque diapositive est le même que dans le PowerPoint** (56 au total), et le texte parlé des notes aussi ; le contenu d’un clic diffère un peu sur les diapositives 12, 13 et 22 (la liste des clics de la version HTML est dans la vue présentateur et dans le guide).
- **Illustration schématique.** Le nuage de points coloré (couverture, pipeline) est généré : ce n’est pas l’une des quatre séquences mesurées. La légende « illustration schématique » a été retirée de la couverture le 12 décembre, à la demande d’Abdelaali ; si on pose la question, le dire à l’oral (voir la question 3 de la diapositive 1 dans le guide).
- **Polices.** Bricolage Grotesque, Geist et Geist Mono (licence SIL OFL), embarquées dans le fichier.
- **Ce qui a été vérifié (11 décembre, après la mise à jour aux six points)** (Chrome, sans écran, avec un vrai contrôle du navigateur) : les 22 diapositives rendues à leur dernier clic et relues une à une (débordements corrigés) ; un test automatique **en temps réel** parcourt les **78 états** (22 diapositives et 56 clics) en avant puis en arrière et vérifie, à chaque état, que chaque élément et chaque compteur est dans le bon état, **sans aucune erreur** ; les nombres de la diapositive 15 et des diapositives de matériel et de protocole ont été comparés aux CSV et à l’article (domaines des paramètres, nombre de points, matériel, 1008 encodages). Le test est intégré : ajouter `?selftest` à l’adresse le relance (environ 3 à 4 minutes).
- **Vérifié aussi sur la version à 22 diapositives (Chrome, 11 décembre) :** la vue présentateur (touche P) s’ouvre et affiche la diapositive, la durée cumulée visée et le prochain clic ; la touche A ouvre la première diapositive de secours, A de nouveau revient aux questions, Fin va aux références, Début à la première ; le clic suivant depuis les références mène à l’annexe ; l’impression donne 22 pages. **Vérifié avant la mise à jour (version à 16 diapositives) et non rejoué :** la vue présentateur dans Edge, les touches d’une télécommande simulées, « réduire les animations », la mise à l’échelle 1366 × 768 ou verticale, la fluidité sans carte graphique (60 images par seconde ; effets décoratifs coupés sous 20 images par seconde, ou avec **`?lite`**).
- **Ce qui n’a pas été vérifié :** Safari et les Mac ; la lecture par une personne devant un projecteur ; la vue présentateur dans Firefox ; une vraie télécommande ; l’écran tactile. **Limite connue :** une grande partie du texte courant (cartes, notes sous les graphiques) fait 22 à 28 px, soit 11 à 14 pt : lisible sur un écran d’ordinateur ou un projecteur de salle de classe, juste dans une grande salle. La version PowerPoint tient 14 pt partout, pas celle-ci. **À dérouler une fois en entier, avec le chronomètre, sur la machine de la salle.**
- **Modifier :** les sources sont dans [`interactive-src/`](interactive-src). Pour changer un texte, un chiffre ou un ordre de clic : éditer `src/slides.js`, puis, dans ce dossier, `node build_deck.js ../soutenance-interactive.html` (Node, essayé avec la version 20 ; aucune dépendance à installer ; le script refuse de produire un fichier qui contiendrait une ressource externe ou un nombre de balises script inattendu). Pour recalculer les graphiques et le tableau des compromis après un changement des CSV : `python make_data.py <racine du dépôt> deck_data.json` (pandas et numpy). **Le texte dit à voix haute est écrit une seule fois, en français facile, dans [`../guide/guide_content.py`](../guide/guide_content.py)** ; `python make_notes.py` le relit et écrit `notes.json` (notes de l’orateur, durées, fiche de questions) ; le PowerPoint et le guide lisent le même `notes.json`.
- **Si du texte de programme s’affiche à l’écran :** le fichier n’est pas lu comme une page web (aperçu OneDrive, éditeur de texte, messagerie) ou il a été modifié. Rouvrez le fichier d’origine avec Chrome, Edge ou Firefox (clic droit, « Ouvrir avec »).

## La copie HTML du PowerPoint (solution de repli)

`soutenance.html` contient tout (diapositives, graphiques, polices, notes) : **aucune ressource externe**, donc elle fonctionne hors ligne et s’affiche à l’identique sur Windows, Mac et Linux. Elle est **générée à partir du même code que le PowerPoint** : mêmes textes, mêmes positions, mêmes clics, mêmes notes. Un clic de souris, la flèche droite, la barre d’espace ou la touche « page suivante » donnent le clic suivant ; **N** affiche les notes, **P** ouvre la vue présentateur, **G** aller à une diapositive, **B** écran noir, **H** aide. Polices : « Segoe UI » si elle est installée, sinon Selawik (SIL OFL), embarquée ; les repères en chasse fixe utilisent Consolas ou une police voisine.

- **Vérifié :** régénérée le 11 décembre à partir de la nouvelle version (22 diapositives, 56 clics, 2,16 Mo) ; une diapositive (15) a été rendue dans Chrome et comparée à l’export PowerPoint.
- **Non rejoué sur cette version :** le test automatique de navigation (il avait été passé sans erreur sur la version à 16 diapositives dans Chrome, Firefox et Edge), la vue présentateur, l’impression. Le PowerPoint reste la référence.
- **Limite :** ce fichier n’est pas fait pour être modifié à la main. Si le PowerPoint change, le HTML doit être régénéré avec le script de génération de la session de travail (`TARGET=html`), qui n’est pas dans ce dépôt.

## Le fichier PowerPoint

- **Structure :** un thème « Aurora clair » (couleurs et polices) ; des mises en page (couverture, plan, une par point de « C1 » à « C6 », questions, références, annexes) ; neuf sections (Introduction, six points, Références, Annexes). Chaque mise en page porte le fond, le libellé du point, la personne qui parle et la frise de progression : ils se modifient à un seul endroit.
- **Contenu :** texte, cartes, pastilles, tableau des compromis (cases) et schéma des dix étapes sont des objets PowerPoint modifiables ; les titres sont de vrais titres. Les notes de l’orateur sont dans le volet « Notes » de chaque diapositive.
- **Images :** les six graphiques (barres d’erreur, hachures et repères par séquence, que les graphiques PowerPoint ne savent pas reproduire) et les cinq pictogrammes. Pour les modifier, régénérer les images (voir plus bas) et les remplacer.
- **Polices :** Segoe UI et Consolas, livrées avec Office sous Windows. Sur Mac, PowerPoint les remplace par une police voisine : vérifier avant le jour J.
- **Texte :** tout le texte du contenu fait 14 points ou plus (aucun texte de diapositive sous 14 pt, vérifié par script sur le fichier final) ; seuls les numéros de page et les libellés de la frise, dans les mises en page, font 13 points.
- **Modifier le PowerPoint.** Éditez le fichier dans PowerPoint. Pour les notes parlées, mettez aussi à jour [`guide_content.py`](../guide/guide_content.py), puis relancez `make_notes.py` pour le guide et la version HTML interactive. Les notes embarquées dans le fichier `.pptx` se mettent à jour dans PowerPoint.

## Direction visuelle

Mode clair : fond blanc bleuté avec un voile violet (diapositives 1 à 9) ou turquoise (diapositives 10 à 19 ; le segment du point 4 de la frise est mi-violet, mi-turquoise), cartes blanches à l’ombre légère, graphiques sur fond blanc. Deux couleurs suivent la personne qui parle ; le **texte** de la frise et des repères dit le contenu. L’ambre signale les réserves (« à confirmer », « a posteriori »), le vert et le rose la réussite et l’échec des critères. Polices : Segoe UI et Consolas (PowerPoint), Bricolage Grotesque et Geist (HTML).

## Régénérer les images

Depuis la racine du dépôt, après avoir produit `results/article/` (voir le [README racine](../../README.md)) :

```bash
python sources/presentation/generer_graphiques.py . sources/presentation/images
python sources/presentation/generer_pictogrammes.py sources/presentation/images/pictogrammes
```

Le premier script écrit les six PNG (fond blanc) ; il demande la police Arial (sinon, DejaVu Sans) et les dépendances de [`requirements.txt`](../../requirements.txt). Le second écrit les cinq pictogrammes ; il utilise Consolas gras (Windows), sinon la police par défaut de PIL, et le dessin change alors un peu. Tous les nombres des diapositives sont ceux de l’article : si l’un d’eux change, il faut aussi modifier le texte des diapositives.

## À savoir

- La fiche des notes de la diapositive 19 regroupe **16 questions**. La répartition proposée donne à Abdelaali les questions 1, 2, 6, 7, 8, 12, 14 et 15, et à Mohamed les questions 3, 4, 5, 9, 10, 11, 13 et 16. La procédure pour vérifier les tests du dépôt se trouve dans le [README des tests](../../tests/README.md).
- **RAPL et AMD :** l’étude de référence [10] établit que sur AMD **Zen 2** le compteur est un modèle, non une mesure. Notre portable est un **Zen 3** : il peut partager cette propriété, ce qui n’est pas établi. C’est la formulation retenue dans les diapositives, les notes et le guide.
- `deck/` contient les sources de **l’ancienne version en ligne** du diaporama (outil de présentation de Claude, type « Slides », non public) : fond sombre, six parties alternant les deux personnes. Elle n’a **pas** été mise à jour : la présentation de référence est `soutenance.pptx`. Dans ces sources, les images sont référencées par l’identifiant reçu à leur téléversement en ligne. Correspondance (les fichiers de `images/` ont depuis été redessinés sur fond blanc) :

| Identifiant dans les diapositives | Fichier de `images/` |
|---|---|
| `538baa1f36469d81a03ac3a6f5463d17` | `carte_energie_temps.png` |
| `c953d28ba3271f7b6cd2b49460f17c69` | `sous_etapes.png` |
| `e40a29243b5c7cbbc95acca843e2e15c` | `sensibilite.png` |
| `27e888fa492f63e5fe29ad07ab8254a8` | `threads.png` |
| `b2a8de6fcede19b7192c325f6092034d` | `modele_mape.png` |
| `890fa25e19e2cf8d875fb999454e7f23` | `ablation.png` |

- `soutenance.pdf` est l’export PDF de `soutenance.pptx` par PowerPoint : il montre exactement le fichier PowerPoint, tout affiché, sans les animations.
- Les valeurs de plateforme (RAM, noyau, profil d’alimentation, gouverneur) sont rapportées par l’auteur des mesures ; les sorties brutes des commandes ne sont pas dans le dépôt. Les diapositives 9 et 10 en donnent l’essentiel (processeur, mémoire, système, alimentation, puissance au repos, capteur).
