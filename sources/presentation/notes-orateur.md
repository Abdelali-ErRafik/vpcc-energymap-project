# Notes de l’orateur : soutenance « Où va l’énergie dans V-PCC ? »

Texte des notes des 16 diapositives du fichier PowerPoint `soutenance.pptx` (volet « Notes » de chaque diapositive) : 15 pour l’exposé (environ 12 minutes) et une de références. Les repères entre crochets, comme [1:00], sont les durées visées : elles sont calculées d’après le nombre de mots de chaque note, à 150 mots par minute (1849 mots en tout) ; le nom entre parenthèses est celui de la personne qui parle. Sous chaque note, la ligne « ▶ CLICS » donne l’ordre des clics : chaque diapositive arrive avec son titre seul, puis un clic fait apparaître chaque temps du discours. Ce fichier est généré à partir des notes du PowerPoint : en cas de différence, c’est le PowerPoint qui fait foi.

## Les six chapitres

L’exposé suit six questions ; la frise en bas de chaque diapositive les nomme, et sa couleur indique qui parle (violet : Abdelaali, turquoise : Mohamed).

| Chapitre | Contenu | Diapositives | Qui parle | Durée visée | Clics |
|---|---|---|---|---|---|
| Introduction | titre et fil de l’exposé | 1 et 2 | Abdelaali | 0:50 | 3 |
| 1 · La question | contexte, pipeline V-PCC, hypothèses | 3 | Abdelaali | 0:55 | 4 |
| 2 · La mesure | instrumentation, protocole, validation | 4 à 6 | Abdelaali | 2:25 | 10 |
| 3 · Les résultats | carte de l’énergie, intérieur des étapes | 7 et 8 | Abdelaali | 2:00 | 3 |
| 4 · Les leviers | le paramètre k, les threads | 9 et 10 | Mohamed | 2:05 | 5 |
| 5 · Le modèle | modèle fixé à l’avance, M4 | 11 et 12 | Mohamed | 2:05 | 6 |
| 6 · La conclusion | limites, conclusion, questions | 13 à 15 | Mohamed (15 : ensemble) | 2:05 | 5 |
| Références | | 16 | | | 0 |

Abdelaali : diapositives 1 à 8, environ 6:10. Mohamed : diapositives 9 à 15, environ 6:15. Total : environ 12 min 25 s à 150 mots par minute (environ 11:17 à 165 mots par minute, 13:48 à 135), plus les questions. Répartition proposée, à confirmer entre vous : le passage de parole a lieu entre les diapositives 8 et 9 (poussée, fond et pastille qui changent). La fiche de questions-réponses est dans les notes de la diapositive 15, après le mot de fin.

## Diapositive 1 · Où va l’énergie dans V-PCC ?

[0:25] (Abdelaali) Bonjour. Notre projet V-PCC EnergyMap pose une question : où va l’énergie dans l’encodeur de référence de MPEG pour les nuages de points ? L’exposé dure environ 12 minutes, en six chapitres : la question, la mesure, les résultats, les leviers, le modèle et la conclusion. Je présente les trois premiers ; Mohamed présente les trois derniers.
▶ CLICS : 1) les deux orateurs

## Diapositive 2 · Le fil de l’exposé : six chapitres, six questions

[0:25] (Abdelaali) Voici le fil de l’exposé : six chapitres, qui sont six questions. Pourquoi mesurer l’énergie de V-PCC ? Comment la mesure-t-on, et avec quelle confiance ? Où va-t-elle ? Que peut-on changer ? Peut-on prédire le coût ? Et que retenir ? Je présente les trois premiers chapitres ; Mohamed présente les trois derniers, à partir des leviers.
▶ CLICS : 1) chapitres 1 à 3 (Abdelaali) · 2) chapitres 4 à 6 (Mohamed)

## Diapositive 3 · Quelles étapes dominent l’énergie ?

[0:55] (Abdelaali) V-PCC compresse un nuage de points 3D en trois temps : on le projette sur des patches 2D, on range les patches dans trois images, géométrie, attributs et occupation, puis un encodeur vidéo, HM, compresse ces images. Dans la littérature, on trouve le temps d’une exécution complète, ou le temps gagné par un outil précis. À notre connaissance, personne n’avait mesuré l’énergie de l’encodeur de référence TMC2 étape par étape ; les travaux voisins portent sur G-PCC, l’autre codec MPEG, et sur HEVC sur FPGA, connu par son seul titre. Sans carte de l’énergie, on optimise à l’aveugle. Nous avons posé deux hypothèses avant tout calcul : H1, quelques étapes dominent, les mêmes pour tout contenu ; H2, on prédit l’énergie d’une séquence jamais vue à 25 % près, à partir du nombre de points et de quatre paramètres.
▶ CLICS : 1) pipeline V-PCC · 2) ce que l’on sait, ce qui manque · 3) hypothèse H1 · 4) hypothèse H2

## Diapositive 4 · Dix étapes mesurées par un compteur d’énergie

[0:50] (Abdelaali) Deuxième chapitre : la mesure. Nous avons instrumenté TMC2 : chacune de ses dix étapes est encadrée par deux lectures du compteur RAPL, le compteur d’énergie du package du processeur. L’énergie d’une étape est la différence entre les deux lectures, corrigée des dépassements du compteur. Les trois étapes en couleur sont celles que la carte détaillera plus loin. Dans la génération des patches, cinq sous-étapes sont mesurées directement. Dans HM, les cinq catégories sont trop imbriquées pour être encadrées : un thread échantillonne l’énergie toutes les 5 millisecondes et la répartit au prorata du temps de chaque catégorie. Leur énergie est donc estimée, pas mesurée. Notre modification de HM fait 21 lignes dans six fichiers, et les sondes coûtent 3,9 % d’énergie et 3,4 % de temps.
▶ CLICS : 1) étapes 1 à 5 · 2) étapes 6 à 10 · 3) l’énergie : le compteur RAPL · 4) sous-étapes et coût des sondes

## Diapositive 5 · Un protocole répété, randomisé et apparié

[0:50] (Abdelaali) Le protocole. Quatre séquences MPEG 8i, une trame chacune, en all-intra, c’est-à-dire chaque image codée seule : longdress, loot, redandblack et soldier. 1008 encodages en cinq lots indépendants, entre le 15 novembre et le 7 décembre. Dans chaque lot, chaque configuration apparaît une fois par bloc, l’ordre est randomisé avec une graine enregistrée, et 120 secondes de pause séparent deux encodages. Intervalles de confiance de Student à 95 %, effets calculés par paires dans chaque bloc, correction de Holm pour les comparaisons multiples. Les lots D et E, ajoutés à la fin, mesurent les threads et le coût des sondes. Un seul paramètre varie à la fois : k, les itérations de raffinement, le QP de géométrie et celui d’attribut.
▶ CLICS : 1) quatre chiffres · 2) cinq lots indépendants

## Diapositive 6 · Peut-on se fier à la mesure ?

[0:45] (Abdelaali) Peut-on se fier à cette mesure ? Les sondes ajoutent 3,4 % au temps et 3,9 % à l’énergie, mesurés sur 24 encodages appariés, et les flux binaires sont identiques avec et sans sondes. Les effets relatifs se répliquent entre deux lots indépendants : 31 cellules sur 32 ont le même signe, corrélation 0,96. En validation interne, l’effet prédit par la seule sous-étape visée tombe dans l’intervalle de confiance de l’effet mesuré sur l’encodage entier dans 61 cas sur 64. Limite importante : les joules absolus dérivent d’un lot à l’autre, jusqu’à 23 %, avec le même binaire et des flux identiques. Nous ne comparons donc jamais de joules entre lots, seulement des effets relatifs.
▶ CLICS : 1) les sondes ajoutent peu · 2) la réplication entre lots · 3) la validation interne · 4) la limite : jamais de joules entre lots

## Diapositive 7 · Trois étapes portent 94–96 % de l’énergie

[0:55] (Abdelaali) Troisième chapitre : les résultats. Voici la carte, lot A, configuration de référence : à gauche l’énergie, à droite le temps, pour chaque séquence. Trois étapes portent 94 à 96 % de l’énergie des dix étapes : la génération des patches, de 24 à 39 % ; l’encodage HM de la géométrie, de 30 à 36 % ; l’encodage HM des attributs, de 25 à 34 %. Les sept autres pèsent moins de 6 % ensemble, et le temps a la même structure. H1 est soutenue : le même trio domine sur les quatre séquences, même si l’ordre change. Un détail utile : la puissance n’est pas constante, 9,8 watts pendant la génération des patches contre environ 11,4 pendant HM ; un profil de temps surestime donc d’environ 15 % la part des patches.
▶ CLICS : 1) la carte : énergie et temps par étape

## Diapositive 8 · À l’intérieur : la décision de mode domine HM

[1:05] (Abdelaali) À l’intérieur des étapes. À gauche, la génération des patches, mesurée directement : sur longdress l’estimation des normales domine, 53 % ; sur les trois autres, c’est le raffinement de la segmentation, de 48,7 à 52,5 %. Ce coût dépend du contenu : à une seule itération, le raffinement prend 9,4 joules sur longdress contre 58 à 80 sur les autres séquences, dont deux ont pourtant moins de points. Les barres hachurées sont des sous-étapes de moins de 10 millisecondes : lecture indicative, mais leur moyenne reste valide. À droite, HM, estimé à partir du temps : la décision de mode, qui choisit les modes de prédiction et les blocs, prend 64 à 67 % de l’énergie de HM. Sur les deux encodages, c’est 38 à 47 % de l’énergie des dix étapes, plus que toute la génération des patches : une cible d’optimisation stable. Mohamed va maintenant présenter ce que l’on peut changer, puis le modèle de coût.
▶ CLICS : 1) les sous-étapes · 2) décision de mode, patches

## Diapositive 9 · Réduire k de 16 à 8 : −3,7 % d’énergie, à confirmer

[1:15] (Mohamed) Merci Abdelaali. Quatrième chapitre : les leviers. Sensibilité aux quatre paramètres, balayés un à la fois. Chaque barre montre l’étendue du changement d’énergie de l’encodeur sur le domaine testé, moyenne des quatre séquences. Le QP d’attribut change l’énergie de 60 à 67 %, le QP de géométrie de 43 à 51 %, le nombre de voisins k de 30 à 41 %, les itérations de raffinement de 4 à 10 %. Les QP échangent la qualité contre de l’énergie. Pas k, le nombre de voisins utilisés pour estimer la normale de chaque point : sur toute sa plage, le PSNR de géométrie bouge d’au plus 0,12 décibel et celui de couleur de 0,27. Passer k de 16 à 8 économise 3,7 % de l’énergie de l’encodeur, 10 à 19 joules sur 383 à 485, pour 0,6 à 1,6 % de débit en plus. Prudence : avec trois blocs, l’intervalle de confiance exclut zéro sur seulement deux séquences sur quatre, et le coût à qualité égale demande un BD-rate que nous n’avons pas réalisé. La valeur 16 est le défaut de TMC2, sans justification documentée.
▶ CLICS : 1) sensibilité aux quatre paramètres · 2) le levier k · 3) la réserve : à confirmer

## Diapositive 10 · Les threads réduisent le temps, pas l’énergie

[0:50] (Mohamed) Toutes les mesures précédentes sont à un thread. Pour voir ce que cela cache, le lot D encode chaque séquence avec 1, 2, 4 et 6 threads : 48 encodages, flux identiques. De 1 à 6 threads, l’encodage raccourcit de 7 % sur longdress et de 14 à 16 % sur les trois autres, mais l’énergie ne baisse que de 2 à 6 %, parce que la puissance moyenne monte de 5 à 12 %. Les barres d’erreur sont larges avec trois blocs : l’énergie de soldier reste compatible avec zéro. Selon la loi d’Amdahl, la fraction parallélisée n’est que d’environ 8 % sur longdress et 20 % sur soldier. Les threads sont un levier de temps plus que d’énergie, et la décomposition par étape reste un résultat à un thread.
▶ CLICS : 1) le graphique : temps, énergie, puissance · 2) les trois chiffres

## Diapositive 11 · Le modèle fixé à l’avance échoue à 3 critères sur 4

[1:05] (Mohamed) Cinquième chapitre : le modèle. Le modèle de coût. Nous avions fixé à l’avance quatre critères. C1 : le meilleur modèle bat le modèle naïf sur chaque séquence. C2 : erreur MAPE sous 25 % pour chaque étape au-dessus de 10 % de l’énergie. C3 : le classement des étapes est juste sur chaque séquence. C4 : les effets des paramètres ont le signe attendu. Résultat : les modèles prévus à l’avance échouent à C1, C2 et C3. Sur soldier, la séquence la plus grande, les modèles linéaires se trompent de 36 à 41 % et le meilleur modèle atteint 21 %, pire que le modèle naïf à 17 %. La génération des patches n’est jamais prédite sous 29 %. La cause : le coût fixe du raffinement de la segmentation varie d’un facteur 8,5 entre séquences de taille voisine, donc le nombre de points ne suffit pas à prédire l’énergie. H2 est rejetée dans sa forme initiale.
▶ CLICS : 1) les erreurs des cinq modèles · 2) les quatre critères · 3) pourquoi : le raffinement dépend du contenu

## Diapositive 12 · M4 calibré : 1,6–2,9 %, mais a posteriori

[1:00] (Mohamed) Nous avons alors ajouté M4, et nous le déclarons : il a été conçu après avoir vu les données. Il prend la moyenne de quatre encodages de référence de la séquence testée, et la multiplie par l’effet relatif moyen de chaque configuration, appris sur les autres séquences. Erreur de 1,6 à 2,9 % sur l’énergie de l’encodeur. L’ablation montre que les deux ingrédients sont nécessaires : sans les effets relatifs, c’est-à-dire en prédisant la valeur de calibration pour toute configuration, l’erreur monte à 8,6 à 9,9 % ; sans la calibration, elle va de 2,8 à 17,3 %. M4 est robuste à la façon dont on l’alimente : des effets appris sur une seule séquence donnent 2,3 à 3,2 %, et une calibration sur une configuration quelconque 2,6 à 3,5 %. Mais ces erreurs sont optimistes tant qu’elles ne sont pas confirmées sur une séquence indépendante, que nous n’avons pas.
▶ CLICS : 1) M4 et ses deux variantes · 2) définition de M4 · 3) a posteriori, et la robustesse

## Diapositive 13 · Ce que l’étude permet, et ne permet pas

[1:00] (Mohamed) Sixième chapitre : la conclusion. Ce que nous affirmons : trois étapes dominent l’énergie, les mêmes sur quatre séquences ; la mesure est reproductible, effets répliqués et flux identiques ; les sondes coûtent peu ; le nombre de points ne suffit pas à prédire le coût. Ce que nous n’affirmons pas : des joules absolus fiables, car sur AMD RAPL est un modèle et non une mesure et les joules dérivent entre lots, d’où nos comparaisons relatives ; une généralisation, avec un ordinateur portable, quatre séquences, une trame, all-intra, un thread ; que M4 soit validé ; ni que le gain de k égal 8 tienne à qualité égale, faute de BD-rate. Enfin, le protocole du modèle de coût a été écrit avant de lancer les modèles, mais versionné avec le code et les premiers résultats : l’ordre repose sur notre déclaration, pas sur un horodatage.
▶ CLICS : 1) nous affirmons · 2) nous n’affirmons pas

## Diapositive 14 · Trois étapes portent l’énergie ; la décision de mode de HM est une cible stable

[0:55] (Mohamed) En réponse à notre question : trois étapes portent 94 à 96 % de l’énergie, la génération des patches et les deux encodages HM. Leur coût ne se prédit pas à partir du nombre de points, parce que le raffinement de la segmentation dépend du contenu ; avec quatre encodages de référence par séquence, M4 atteint 1,6 à 2,9 % d’erreur, mais il a été conçu a posteriori. Réduire k de 16 à 8 économise 3,7 % d’énergie, à confirmer par un BD-rate. Si l’on ne retient qu’une chose : la décision de mode de HM, 38 à 47 % de l’énergie des dix étapes, et sa part dans HM est la même sur toutes les séquences. C’est une cible d’optimisation stable. Il reste à confirmer M4 sur une séquence indépendante et sur une seconde machine avec un wattmètre externe.
▶ CLICS : 1) les trois résultats · 2) à retenir : la décision de mode de HM · 3) la suite

## Diapositive 15 · Merci. Questions ?

[0:10] (Ensemble) Merci de votre attention. Nous sommes prêts pour vos questions. Le code, les données et l’article sont publics, et chaque nombre du texte est recalculé depuis les données par des tests.
FICHE QUESTIONS-RÉPONSES (ne pas lire à voix haute).
RÉPARTITION PROPOSÉE DES RÉPONSES, à confirmer : Abdelaali pour les chapitres 1 à 3, soit les questions 1, 2, 6, 7, 8, 9 et 11 (mesure, séquences, généralisation, reproductibilité) ; Mohamed pour les chapitres 4 à 6, soit les questions 3, 4, 5, 10, 12 et 13 (modèle, threads, k, paramètres, métriques).
1. Pourquoi RAPL alors qu’il est modélisé sur AMD ? C’est la seule source disponible sans matériel externe. Sur AMD Zen 2 le package est modélisé et lit moins qu’un wattmètre : c’est pourquoi nous comparons des effets relatifs et jamais des joules entre lots. Une seconde machine avec wattmètre externe est la suite.
2. Pourquoi seulement quatre séquences ? Ce sont des séquences standard MPEG 8i de même résolution. Les effets de contenu reposent sur n = 4 : M4 doit être confirmé sur une cinquième séquence.
3. M4 est-il valide ? Pas confirmé : il a été conçu après avoir vu les données, ses erreurs sont optimistes.
4. Pourquoi un seul thread ? Pour attribuer l’énergie aux étapes sans recouvrement. Le lot D montre que de 1 à 6 threads l’énergie ne baisse que de 2 à 6 %, mais la décomposition par étape n’est pas établie à plusieurs threads.
5. Le gain de k égal 8 est-il réel ? Environ 3,7 % de l’énergie de l’encodeur, reproduit entre deux lots (moins 3,76 % puis moins 3,74 %). Mais avec trois blocs l’intervalle par séquence est large, et le coût en débit à qualité égale demande un BD-rate non réalisé.
6. Que coûte l’instrumentation ? Plus 3,4 % de temps et plus 3,9 % d’énergie, flux identiques. On ne sait pas si ce surcoût est réparti uniformément entre les étapes.
7. Pourquoi l’énergie des sous-étapes HM est-elle estimée ? HM exécute des millions d’intervalles très courts : lire un compteur à chacun perturberait l’encodeur. Un thread échantillonne toutes les 5 ms et répartit au prorata du temps exclusif. Les enfants somment au parent par construction, ce qui ne valide pas la répartition.
8. Cela se généralise-t-il à d’autres processeurs ? Non établi : la structure de la carte devrait se transférer, pas les nombres.
9. Le protocole était-il vraiment écrit avant ? Daté du 6 décembre, mais versionné avec le code et les premiers résultats : cela repose sur notre déclaration.
10. Et le modèle prédictif de votre cahier des charges ? Le modèle prévu à l’avance échoue ; M4 est le modèle utile, avec calibration.
11. Peut-on refaire les mesures ? Le dépôt contient les 1008 encodages bruts, l’instrumentation (patch TMC2 de 5 fichiers, 21 lignes dans HM) et les scripts ; 415 tests réussissent sur notre machine, 7 se sautent faute de TMC2 amont ou de compilateur C++. La compilation de l’encodeur depuis un clone propre n’a pas été rejouée.
12. Que sont k et les QP ? k est le nombre de plus proches voisins utilisés pour estimer la normale de chaque point (16 par défaut dans TMC2). Les QP de géométrie et d’attribut sont les paramètres de quantification de HM : plus ils sont grands, plus la compression est forte et moins l’image est fidèle.
13. Que sont la MAPE et le BD-rate ? La MAPE est l’erreur relative moyenne d’une prédiction, en pourcentage. Le BD-rate est la variation moyenne de débit à qualité égale (Bjøntegaard) : nous ne l’avons pas calculé pour k.

## Diapositive 16 · Références citées dans l’exposé

Références citées dans l’exposé, avec leur niveau de lecture quand il est limité : la référence 7 n’est connue que par son titre, la référence 9 que par son résumé. Les références 3 à 5 sont les travaux qui accélèrent la génération des patches ; 2 donne les temps d’exécution complets ; 6 et 7 sont les travaux voisins sur l’énergie ; 8 à 10 concernent le compteur RAPL ; 11 et 12 décrivent les données et les logiciels. La liste complète, avec 20 références, est dans l’article.
