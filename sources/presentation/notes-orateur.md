# Notes de l’orateur : soutenance « Où va l’énergie dans V-PCC ? »

Texte des notes des 22 diapositives du fichier PowerPoint `soutenance.pptx` (volet « Notes » de chaque diapositive) : 19 pour l’exposé (environ 11 minutes), une de références et deux diapositives de secours (annexes). Les repères entre crochets, comme [1:00], sont les durées visées : elles sont calculées d’après le nombre de mots de chaque note, à 150 mots par minute (1639 mots en tout) ; le nom entre parenthèses est celui de la personne qui parle. La liste des clics est donnée à la fin de chaque note. Ce fichier est généré à partir des notes du PowerPoint : en cas de différence, c’est le PowerPoint qui fait foi. Les notes sont les mêmes que celles de la présentation HTML (`interactive-src/notes.json`).

## Les six points demandés par l’enseignant

| Point | Diapositives | Durée demandée | Durée visée | Qui parle |
|---|---|---|---|---|
| Introduction | Titre et plan | — | 0:35 | Abdelaali |
| 1 · Problématique et hypothèse | 3 | 1 min | 0:50 | Abdelaali |
| 2 · État de l’art et baseline | 4 à 5 | 1 à 2 min | 1:05 | Abdelaali |
| 3 · Contribution et justification | 6 à 8 | 2 à 3 min | 2:05 | Abdelaali |
| 4 · Protocole et reproductibilité : données et matériel | 9 | 2 à 3 min (point entier) | 0:45 | Abdelaali |
| 4 · Protocole et reproductibilité : paramètres, conditions, reproductibilité | 10 à 11 | (suite du point 4) | 1:15 | Mohamed |
| 5 · Résultats et interprétation | 12 à 16 | 3 à 4 min | 3:10 | Mohamed |
| 6 · Conclusion et limites | 17 à 19 | 1 à 2 min | 1:20 | Mohamed |

Total de l’exposé : environ 11 min 05 s à 150 mots par minute (environ 10:05 à 165 mots par minute, 12:19 à 135), hors questions, plus environ une seconde par clic et par changement de diapositive (environ 1 min). Durée demandée : 10 à 15 minutes. Chaque point est dans sa fourchette, sauf le point 1 (50 s pour la minute demandée). Répartition équilibrée, à confirmer entre vous : Abdelaali présente l’introduction, les points 1 à 3 et les données et le matériel du point 4 (diapositives 1 à 9, environ 5:20), puis passe la parole à Mohamed à la diapositive 10 ; Mohamed présente la suite du point 4 (paramètres, conditions, reproductibilité), puis les points 5 et 6 (diapositives 10 à 19, environ 5:45). Les huit questions probables de chacun sont réparties dans la fiche de questions-réponses, dans les notes de la diapositive 19, après le mot de fin.

Distinction exigée par l’enseignant : chaque résultat est étiqueté **mesuré** (énergie et temps par étape, sous-étapes des patches, effets des paramètres, threads, coût des sondes), **estimé** (énergie des sous-étapes de HM, répartie selon le temps) ou **calculé** (effets relatifs, intervalles de confiance, erreurs des modèles en validation croisée) ; rien n’est simulé.

## Diapositive 1 · Où va l’énergie dans V-PCC ?

[0:15] (Abdelaali) Bonjour à tous, et merci d’être là. Notre question : quand un ordinateur compresse une scène 3D, où va l’énergie ? L’exposé suit six points. Je présente le début, jusqu’aux données. Mohamed présente la suite.
▶ CLICS : 1) les deux orateurs

## Diapositive 2 · Le plan : les six points demandés

[0:20] (Abdelaali) Voici le plan : les six points demandés. Moi, je présente les trois premiers points, et les données du quatrième. Un : le problème. Deux : l’état de l’art et la référence. Trois : notre contribution. Mohamed continue avec les réglages, puis les résultats et la conclusion.
▶ CLICS : 1) points 1 à 3 et données (Abdelaali) · 2) paramètres, résultats, conclusion (Mohamed)

## Diapositive 3 · Problématique : où va l’énergie de V-PCC ?

[0:50] (Abdelaali) Premier point : le problème. Notre question : où va l’énergie de l’encodeur de référence de V-PCC, étape par étape ? Et peut-on la réduire, ou la prédire ? Nous avons deux idées avant de calculer. Idée 1, H1 : quelques étapes consomment presque tout, et ce sont toujours les mêmes, quelle que soit la séquence. Idée 2, H2 : on peut deviner l’énergie d’une nouvelle séquence. L’erreur serait de 25 % au maximum. Nos trois buts. Une carte de l’énergie. Les effets de quatre réglages et des threads. Un modèle de coût. Nos mesures : l’énergie en joules, le temps, la puissance en watts, la taille du fichier. Et deux qualités : celle de la forme, celle de la couleur.
▶ CLICS : 1) la question · 2) hypothèses H1 et H2 · 3) trois objectifs · 4) métriques principales

## Diapositive 4 · État de l’art : ce que l’on sait, ce qui manque

[0:35] (Abdelaali) Deuxième point : ce qu’on sait déjà. V-PCC compresse une scène 3D en trois temps. D’abord, des morceaux plats : les patches. Ensuite, trois images. Enfin, un logiciel vidéo, HM, les compresse. On sait mesurer le temps, et lire le compteur d’énergie sur de courts bouts de code. Les travaux proches étudient un autre codec, ou du matériel dédié. Ce qui manque : à notre connaissance, personne n’avait mesuré l’énergie de cet outil, étape par étape. Sans cette carte, on économise à l’aveugle.
▶ CLICS : 1) pipeline V-PCC · 2) ce que l’on sait · 3) ce qui manque

## Diapositive 5 · Baseline : TMC2 et HM, réglages par défaut

[0:30] (Abdelaali) Notre référence, c’est l’outil lui-même : TMC2, version 25.0, avec le logiciel vidéo HM. Chaque image est compressée seule, avec perte, avec un seul thread. Voici ses réglages par défaut. k égale 16. Dix itérations. Le bouton de qualité de la forme à 24, celui de la couleur à 32. La règle : on compare toujours à cette référence. Même ordinateur, même programme, même groupe de mesures, ordre mélangé, deux à deux. Et jamais de joules comparés d’un groupe à l’autre.
▶ CLICS : 1) le codec de référence · 2) la configuration de référence · 3) la règle de comparaison

## Diapositive 6 · Contribution : ce que nous apportons, et pourquoi

[0:45] (Abdelaali) Troisième point : ce que nous apportons, et pourquoi. Un : une carte de l’énergie par étape et sous-étape. Pourquoi : on ne peut pas économiser sans savoir où va l’énergie. Deux : les effets de quatre réglages et des threads. On regarde l’énergie, le temps, la taille du fichier et la qualité. Pourquoi : isoler l’effet de chaque levier. Trois : une règle de comparaison, par effets relatifs, deux à deux. Pourquoi : les joules changent d’un groupe à l’autre, jusqu’à 23 %. Quatre : un modèle de coût honnête, avec des tests écrits à l’avance. Pourquoi : voir si le nombre de points suffit à prédire l’énergie.
▶ CLICS : 1) la carte de l’énergie · 2) les effets des leviers · 3) des effets relatifs, par paires · 4) un modèle de coût honnête

## Diapositive 7 · Dix étapes mesurées par un compteur d’énergie

[0:35] (Abdelaali) Voici la modification : des sondes d’énergie dans l’outil. L’outil fait dix étapes. Les trois en couleur sont les plus importantes. Avant et après chaque étape, on lit RAPL, le compteur d’énergie du processeur. La différence, c’est l’énergie de l’étape. Pour les patches, on mesure cinq parties directement. Pour HM, tout est mélangé. Alors on regarde toutes les 5 millisecondes ce qui travaille. Et on partage l’énergie selon le temps. Ce chiffre est estimé, pas mesuré. Les sondes coûtent peu : 3,9 % d’énergie en plus.
▶ CLICS : 1) les dix étapes de TMC2 · 2) mesure : deux lectures RAPL par étape · 3) sous-étapes et coût des sondes

## Diapositive 8 · Justification : peut-on se fier à la mesure ?

[0:45] (Abdelaali) Peut-on faire confiance à la mesure ? Trois preuves, et une limite. Preuve 1 : nos sondes changent peu le résultat. 3,9 % d’énergie en plus, 3,4 % de temps en plus. Et les fichiers compressés sont identiques. Preuve 2 : on retrouve la même chose dans deux groupes différents. 31 effets sur 32 vont dans le même sens. Preuve 3 : on vérifie avec nos propres données. Le calcul par sous-étape tombe juste 61 fois sur 64. La limite : les joules changent d’un groupe à l’autre, jusqu’à 23 %, avec le même programme. Alors on ne compare jamais des joules entre groupes. On compare des pourcentages.
▶ CLICS : 1) les sondes ajoutent peu · 2) la réplication entre lots · 3) la validation interne · 4) la limite : jamais de joules entre lots

## Diapositive 9 · Données et matériel

[0:45] (Abdelaali) Quatrième point : le protocole et la reproductibilité. D’abord les données et le matériel. Les données : quatre séquences MPEG, quatre personnes scannées en 3D. Entre 757 000 et 1,09 million de points. Une image chacune, compressée seule. Le matériel : un portable AMD Ryzen 5 5600H. Six cœurs, douze threads. Fedora 44, 15 gigas de mémoire, sur secteur. Au repos, le processeur consomme environ 3,4 watts. Le capteur : RAPL, le compteur d’énergie du processeur, lu directement. Le logiciel : TMC2 et HM, un seul thread, identifiés par une empreinte. Un seul ordinateur : c’est une limite. On le dit. Mohamed continue avec les réglages et les conditions.
▶ CLICS : 1) les quatre séquences · 2) le matériel · 3) capteur et logiciel

## Diapositive 10 · Paramètres, conditions et lots d’essais

[0:45] (Mohamed) Merci Abdelaali. Voici les réglages et les conditions des essais. Quatre réglages, changés un à la fois autour de la référence. k de 5 à 64. Les itérations de 1 à 50. Le QP de la forme de moins 12 à 38. Le QP de la couleur de moins 12 à 48. Les mesures sont celles du premier point. Les conditions : l’ordre est mélangé au hasard. On attend 120 secondes entre deux compressions. On compare deux à deux. Chaque résultat a une marge d’erreur à 95 %. Au total, 1008 compressions, en cinq groupes indépendants, faits entre le 15 novembre et le 7 décembre. Tout est noté dans le dépôt.
▶ CLICS : 1) quatre paramètres, un à la fois · 2) les conditions d’essai · 3) cinq lots indépendants

## Diapositive 11 · Reproductibilité et statut de chaque résultat

[0:30] (Mohamed) Peut-on refaire nos mesures ? Oui, presque tout. Le dépôt public contient les 1008 compressions, le patch de TMC2, les scripts et 415 tests. Les séquences et le code d’origine ne sont pas redistribués. Une chose n’a pas été refaite : compiler l’encodeur depuis un clone propre. Trois statuts. Mesuré : l’énergie par étape, les effets des réglages. Estimé : les sous-étapes de HM. Calculé : les marges d’erreur et les erreurs des modèles. Simulé : rien.
▶ CLICS : 1) ce qui est public · 2) mesuré, estimé, calculé

## Diapositive 12 · Trois étapes portent 94–96 % de l’énergie

[0:35] (Mohamed) Cinquième point : les résultats. Voici la carte de l’énergie. Elle est mesurée. Trois étapes prennent presque tout : 94 à 96 %. Les patches, de 24 à 39 %. HM pour la forme, de 30 à 36 %. HM pour la couleur, de 25 à 34 %. Les sept autres, moins de 6 % ensemble. À droite, le temps : même histoire. Notre idée 1 est confirmée. Un détail : l’ordinateur consomme plus pendant HM (11,4 watts) que pendant les patches (9,8 watts). Le temps seul donne une image fausse.
▶ CLICS : 1) la carte : énergie et temps par étape · 2) mesuré : baseline, lot A

## Diapositive 13 · À l’intérieur : la décision de mode domine HM

[0:35] (Mohamed) À l’intérieur des étapes. À gauche, les patches : mesurés. Pour longdress, le plus gros travail est de deviner la direction de chaque point : 53 %. Pour les trois autres, c’est raffiner le découpage : environ la moitié. Cela dépend de la séquence. À droite, HM : estimé avec le temps. La décision de mode prend 64 à 67 % de l’énergie de HM. Sur les dix étapes, c’est 38 à 47 %, plus que tous les patches : une cible stable.
▶ CLICS : 1) génération des patches (mesurée) · 2) encodage HM (estimé) · 3) décision de mode, patches

## Diapositive 14 · Réduire k de 16 à 8 : −3,7 % d’énergie, à confirmer

[0:35] (Mohamed) Les leviers, comparés à la référence. Les deux boutons de qualité, les QP, changent l’énergie de 43 à 67 %, mais aussi la qualité. Pour k, l’énergie change de 30 à 41 %. Pour les itérations, seulement 4 à 10 %. Mais avec k, la qualité ne bouge presque pas. Je passe k de 16 à 8. Résultat : 3,7 % d’énergie en moins, pour 1 % de fichier en plus. Attention : c’est clair pour deux séquences sur quatre, et il manque le test BD-rate.
▶ CLICS : 1) sensibilité aux quatre paramètres · 2) le levier k : explorateur · 3) la réserve : à confirmer

## Diapositive 15 · Compromis : énergie, temps, débit, qualité

[0:40] (Mohamed) Voici les compromis, par rapport à la référence. Vert : on gagne. Rouge : on perd. k de 16 à 8 : 3,7 % d’énergie en moins, 5,9 % de temps en moins. Le fichier grossit de 1 %. La qualité ne change pas. Les itérations : rien à gagner. Les QP échangent. Le QP de la forme à 32 : 5 % d’énergie et 13 % de fichier en moins, mais 3,2 décibels perdus. Celui de la couleur à 42 : fichier divisé par deux, mais 4,6 décibels perdus. Six threads : 13 % de temps en moins, 4 % d’énergie en moins.
▶ CLICS : 1) k et les itérations · 2) les deux QP · 3) les threads, et le message

## Diapositive 16 · Le modèle prévu échoue ; M4 est conçu après coup

[0:45] (Mohamed) Peut-on prédire le coût ? Ces erreurs sont calculées sans voir la séquence testée. Voici l’erreur de cinq modèles, avec notre seuil de 25 %. Sur soldier, les modèles linéaires se trompent de 36 à 41 %. Le meilleur, de 21 %, est pire que le modèle naïf : 17 %. M4, hachuré, est sous 3 %. Quatre tests fixés à l’avance : trois échecs, un seul réussi. Pourquoi ? Le raffinement change jusqu’à 8,5 fois d’une séquence à l’autre. Donc le nombre de points ne suffit pas : l’idée 2 est rejetée. M4 est fait après coup. Ses erreurs sont trop belles, tant qu’une nouvelle séquence ne les confirme pas.
▶ CLICS : 1) les erreurs des cinq modèles · 2) les quatre critères · 3) pourquoi, et ce qu’est M4

## Diapositive 17 · Limites : ce que l’étude permet, et ne permet pas

[0:35] (Mohamed) Sixième point : conclusion et limites. D’abord les limites. Nous affirmons trois choses. Trois étapes consomment presque tout, sur les quatre séquences. La mesure se répète. Les sondes coûtent peu. Nous n’affirmons pas quatre choses. Un : les joules exacts. Sur AMD, le compteur est un calcul : étudié sur Zen 2, et notre portable est un Zen 3. Deux : que ça marche partout. Trois : que M4 est validé. Quatre : que k = 8 reste vrai à qualité égale.
▶ CLICS : 1) nous affirmons · 2) nous n’affirmons pas

## Diapositive 18 · Trois étapes portent l’énergie ; la décision de mode de HM est une cible stable

[0:35] (Mohamed) Voici notre réponse. Trois étapes prennent 94 à 96 % de l’énergie. Passer k de 16 à 8 économise 3,7 %, à confirmer. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup. Si vous ne retenez qu’une chose, c’est ceci : la décision de mode de HM. Elle prend entre un tiers et la moitié de l’énergie, 38 à 47 %. C’est une cible stable. La suite : tester M4 sur une nouvelle séquence, et mesurer sur un deuxième ordinateur avec un wattmètre.
▶ CLICS : 1) les trois résultats · 2) à retenir : la décision de mode de HM · 3) la suite

## Diapositive 19 · Merci. Questions ?

[0:10] (Ensemble) Merci de votre attention. Nous sommes prêts pour vos questions. Le code, les données et l’article sont publics. Chaque nombre du texte est recalculé par des tests.
FICHE QUESTIONS-RÉPONSES (ne pas lire à voix haute).
RÉPARTITION PROPOSÉE DES RÉPONSES, à confirmer, huit chacun : Abdelaali, qui présente jusqu’aux données du protocole, pour les questions 1, 2, 6, 7, 8, 12, 14, 15 (RAPL, séquences, coût de la mesure, HM estimé, généralisation, k et QP, baseline, matériel) ; Mohamed, qui présente la suite du protocole, les résultats et la conclusion, pour les questions 3, 4, 5, 9, 10, 11, 13, 16 (M4, threads, gain de k, protocole, cahier des charges, reproductibilité, MAPE et BD-rate, mesuré ou estimé).
1. Pourquoi RAPL, s’il n’est pas parfait sur AMD ? C’est le seul compteur sans matériel en plus. Sur AMD, c’est un calcul du processeur, pas une vraie mesure (étudié sur Zen 2 ; notre portable est un Zen 3, peut-être pareil). Donc on compare des pourcentages, jamais des joules d’un groupe à l’autre.
2. Pourquoi seulement quatre séquences ? Ce sont les scans standard de MPEG, de même taille. Avec quatre, on ne peut pas être sûr de tout : M4 doit être testé sur une cinquième.
3. M4 est-il valide ? Pas encore. Nous l’avons fait après avoir vu les résultats, donc ses erreurs sont trop belles. Il faut le tester sur une nouvelle séquence.
4. Pourquoi un seul thread ? Pour savoir quelle étape consomme quoi, sans mélange. De 1 à 6 threads, l’énergie baisse seulement de 2 à 6 %. Mais nous n’avons pas prouvé la répartition par étape avec plusieurs threads.
5. Le gain de k = 8 est-il réel ? Environ 3,7 % d’énergie, retrouvé dans deux groupes de mesures (3,76 % puis 3,74 %). Mais la marge d’erreur est large pour chaque séquence, et il manque le test BD-rate.
6. Que coûte la mesure ? 3,4 % de temps et 3,9 % d’énergie en plus. Les fichiers compressés sont identiques. On ne sait pas si ce coût est partagé de façon égale entre les étapes.
7. Pourquoi l’énergie de HM est-elle estimée ? HM fait des millions de toutes petites actions. Lire le compteur à chaque fois le perturberait. On regarde toutes les 5 ms et on partage selon le temps.
8. Est-ce que ça marche sur d’autres processeurs ? Pas prouvé. La forme de la carte devrait se retrouver, pas les chiffres.
9. Le protocole était-il vraiment écrit avant ? Il est daté du 6 décembre, mais enregistré avec le code et les premiers résultats. Il n’y a pas de date officielle : c’est notre parole.
10. Et le modèle de votre cahier des charges ? Celui prévu à l’avance échoue. M4 est le modèle utile, réglé avec des mesures de la nouvelle séquence.
11. Peut-on refaire les mesures ? Oui. Le dépôt contient les 1008 compressions, l’outil de mesure (21 lignes dans HM) et les scripts. 415 tests réussissent, 7 sont sautés. Nous n’avons pas refait la compilation de l’encodeur sur un ordinateur neuf.
12. C’est quoi k et les QP ? k : le nombre de voisins regardés autour de chaque point (16 normalement). QP : le bouton de compression de HM. Plus il monte, plus le fichier est petit et moins l’image est belle.
13. C’est quoi la MAPE et le BD-rate ? MAPE : l’erreur moyenne d’une prédiction, en pourcentage. BD-rate : le fichier grossit-il quand on garde la même qualité ? Nous ne l’avons pas calculé pour k.
14. Quelle est votre baseline ? TMC2 version 25.0 avec HM 16.20, une image seule, avec perte, réglée par défaut : k 16, 10 itérations, QP 24 pour la forme, 32 pour la couleur, un seul thread. Chaque effet est une variation par rapport à elle.
15. Sur quel matériel avez-vous mesuré ? Un portable AMD Ryzen 5 5600H (Zen 3, 6 cœurs, 12 threads), sous Fedora 44, 15 gigas de mémoire, sur secteur. Capteur : RAPL, lu directement. Un seul ordinateur : c’est une limite.
16. Qu’est-ce qui est mesuré, estimé ou calculé ? Mesuré : l’énergie et le temps par étape, les sous-étapes des patches, les effets des réglages, les threads, le coût des sondes. Estimé : l’énergie des sous-étapes de HM. Calculé : les effets relatifs, les marges d’erreur, les erreurs des modèles. Rien n’est simulé.

## Diapositive 20 · Références citées dans l’exposé

[0:00] () À lire seulement si on te demande d’où vient une information. Les références 3 à 5 accélèrent les patches. La 2 donne les temps de calcul. Les 6 et 7 sont les travaux proches sur l’énergie. Les 8 à 10 parlent du compteur RAPL. Les 11 et 12 décrivent les données et les logiciels.

## Diapositive 21 · Les threads réduisent le temps, pas l’énergie

[0:40] (Ensemble) À montrer si on parle des threads. Jusqu’ici, tout est mesuré avec un seul thread. Un thread, c’est un travailleur du processeur. Nous avons testé 1, 2, 4 et 6 threads : 48 compressions. De 1 à 6 threads, le temps baisse de 7 à 16 %. Mais l’énergie baisse seulement de 2 à 6 %. Pourquoi ? Parce que plus de travailleurs, ça consomme plus de watts en même temps. Voici les trois chiffres pour 6 threads. Les barres d’erreur sont grandes : pour soldier, le gain d’énergie pourrait être zéro. Conclusion : les threads font gagner du temps, pas vraiment de l’énergie.
▶ CLICS : 1) le graphique : temps, énergie, puissance · 2) les trois chiffres

## Diapositive 22 · M4 calibré : 1,6–2,9 %, mais a posteriori

[0:55] (Ensemble) À montrer si on parle de M4. Nous l’avons créé après avoir vu les données, et nous le disons clairement. Comment marche M4 ? On mesure quatre fois la nouvelle séquence, et on prend la moyenne. Puis on corrige avec l’effet moyen de chaque réglage, appris sur les autres séquences. L’erreur : 1,6 à 2,9 %. Sans l’effet des réglages, 8,6 à 9,9 %. Sans partir des mesures de la séquence, 2,8 à 17,3 %. Les deux ingrédients servent. À droite, l’explorateur. La ligne noire, c’est la mesure. La ligne violette en pointillés, c’est la prédiction. Elles sont presque collées. Mais attention : ces erreurs sont trop belles tant qu’on n’a pas testé M4 sur une nouvelle séquence. Nous n’en avons pas. Bonne nouvelle : M4 reste bon avec peu de données, 2,3 à 3,5 %.
▶ CLICS : 1) M4 et ses deux variantes · 2) définition de M4 · 3) a posteriori, et la robustesse
