# Suivi du lundi 16 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

Ce suivi répond aux **trois questions du prof** :

1. **Q1** — Quel paramètre contrôle l'énergie ?
2. **Q2** — Comment réparer les graphes d'énergie vides (« Énergie non mesurable ») ?
3. **Q3** — Comment minimiser l'énergie ?

Données : **240 encodages** mesurés par Mohamed le 15/11 sur un AMD Ryzen 5 5600H (dossier
`data/repeated_energy_ci_v1/`).

## Comment lire ce document

- **Joule (J)** : l'énergie. Plus c'est bas, mieux c'est.
- **Référence** : les réglages normaux du codec (*k* = 16, QP géométrie 24, QP attribut 32, 10 itérations).
- **−5 %** : le réglage consomme 5 % **de moins** que la référence. **+5 %** : 5 % de plus.
- **IC 95 %** (la « marge d'erreur », écrite aussi ± ou entre crochets) : la vraie valeur est dans cet
  intervalle, avec 95 % de confiance. Si l'intervalle contient 0, on ne peut pas affirmer qu'il y a un effet.
- **Effet certain** (ou « net ») : la variation dépasse le bruit de mesure, après un test statistique corrigé
  pour les comparaisons multiples (test de Holm).
- **Chaque comparaison utilise la référence mesurée dans le même bloc**, quelques minutes avant ou après :
  l'ordinateur chauffe au fil des heures, et cela évite que la chauffe fausse le résultat.
- **Lot** : une série de mesures. Le « lot du 15/11 » est celui de ce suivi (les 240 encodages de Mohamed) ; le
  « lot du 09/11 » est celui de la semaine précédente.
- **PSNR** (en dB) : la qualité de l'image reconstruite, plus c'est haut mieux c'est.
  **Débit** : la taille du fichier compressé, en bits par point.

## En résumé

|  | question du prof | réponse | chiffre clé |
|---|---|---|---|
| **Q1** | Quel paramètre contrôle l'énergie ? | Sur les **4 paramètres testés**, **3 contrôlent l'énergie** : le nombre de voisins **k**, le **QP géométrie** et le **QP attribut**. Chacun ne change qu'une seule étape du codec. Le 4e, les itérations, agit dans le bon sens mais trop peu pour être confirmé. | *k* = 32 : **+31,8 %** sur la génération des patches |
| **Q2** | Comment réparer les graphes vides ? | Le défaut venait de l'outil de mesure, pas du codec. Avec la lecture directe du compteur, **7 étapes sur 10** sont mesurées à chaque encodage. Les 3 plus courtes (1 à 26 ms) ont une énergie **moyenne** fiable sur 240 encodages : les 10 étapes ont maintenant une valeur. | coût fixe de la mesure : ~0,9 J avant, **-0,007 ± 0,006 J** maintenant |
| **Q3** | Comment minimiser l'énergie ? | Passer **k de 16 à 8** : sans effet notable sur la qualité. | **-3,76 %** d'énergie, IC 95 % entre séquences **[-5,73 ; -1,79]** ; débit +1,0 % |

---

## Q1 — Quel paramètre contrôle l'énergie ?

**Réponse : sur les 4 paramètres testés, 3 contrôlent l'énergie.** Le nombre de voisins **k**
(`nnNormalEstimation`), le **QP géométrie** (`geometryQP`) et le **QP attribut** (`attributeQP`). Chacun ne
change l'énergie que d'**une seule étape** du codec : c'est ce qui prouve qu'il la contrôle. Le 4e paramètre, le
nombre d'itérations de raffinement (`iterationCountRefineSegmentation`), agit dans le bon sens mais
**trop peu pour être confirmé** (§1.5).

Les quatre paramètres testés (choisis par Mohamed) :

| paramètre | valeurs testées | référence | étape visée | contrôle l'énergie ? |
|---|---|---|---|---|
| `iterationCountRefineSegmentation` (itérations de raffinement) | 5, 10, 20 | 10 | génération des patches | **faiblement** : -3,2 % / +3,9 % sur son étape, non confirmé |
| `nnNormalEstimation` (voisins *k*) | 8, 16, 32 | 16 | génération des patches | **oui** : -13,5 % / +31,8 % sur son étape |
| `geometryQP` | 16, 24, 32 | 24 | encodage de la géométrie | **oui** : +21,1 % / -13,1 % sur son étape |
| `attributeQP` | 22, 32, 42 | 32 | encodage de l'attribut (la couleur) | **oui** : +30,1 % / -8,6 % sur son étape |

### 1.1 Quel réglage change quelle étape ?

![Chaque réglage ne change que son étape](../figures/seizieme/q1_carte.png)

Chaque ligne est un réglage testé, chaque colonne une étape du codec. Le chiffre est la variation
d'énergie de l'étape, en %. Un **cadre noir** marque un effet certain. **Une case sans cadre ne veut pas
dire « zéro »** : l'effet est trop petit pour être confirmé.

| réglage | étape qui réagit | variation d'énergie de l'étape (IC 95 %) |
|---|---|---|
| voisins *k* | génération des patches | k = 8 : **-13,5 %** [-16,6 ; -10,4] · k = 32 : **+31,8 %** [+26,6 ; +37,0] |
| QP géométrie | encodage de la géométrie | QP 16 : **+21,1 %** [+18,7 ; +23,4] · QP 32 : **-13,1 %** [-14,3 ; -11,8] |
| QP attribut | encodage de l'attribut (la couleur) | QP 22 : **+30,1 %** [+25,6 ; +34,6] · QP 42 : **-8,6 %** [-11,4 ; -5,9] |
| itérations | génération des patches (sens attendu) | 5 : **-3,2 %** [-5,0 ; -1,3] · 20 : **+3,9 %** [+1,2 ; +6,6] (pas de cadre : non confirmé, voir §1.5) |

La reconstruction réagit aussi au QP géométrie 32 (-6,7 %).
Les autres cases sont trop petites pour être confirmées. (Le placement des patches, `patch_packing`, bouge de +9,5 % à 5 itérations, mais il ne
consomme que 0,19 J : sans importance.)

### 1.2 Plus on tourne le bouton, plus l'énergie change

![L'énergie suit le réglage](../figures/seizieme/q1_dose.png)

Ici c'est l'énergie **totale** de l'encodeur (toutes les étapes ensemble). Elle varie moins que l'étape qui réagit
(§1.1), car chaque étape n'est qu'une partie du total : par exemple k = 8 donne -13,5 % sur la génération
des patches, mais -3,8 % sur le total.

- **Voisins *k* :** plus de voisins, plus d'énergie (+9,7 % à k = 32, -3,8 % à k = 8).
- **QP :** un QP plus petit donne une image plus fine et coûte plus d'énergie. QP géométrie 16 : +7,5 % ;
  QP attribut 22 : +8,2 %.
- **Itérations :** la courbe est presque plate sur l'énergie totale (-1,0 % à 5,
  +0,3 % à 20, dans la marge d'erreur). L'effet existe sur leur étape : voir §1.5.

### 1.3 Même sens sur chaque séquence

![Effet sur chacune des 4 séquences](../figures/seizieme/q1_par_sequence.png)

**Lecture :** chaque forme est une séquence (rond : longdress, carré : loot, triangle : redandblack, losange :
soldier). Le **nombre** à côté d'une forme est la variation d'énergie de cette séquence, en %. La barre est sa marge
d'erreur. La **moyenne des 4** est écrite sous le nom du réglage. Si les 4 formes sont du même côté du pointillé (0),
l'effet va dans le même sens sur toutes les séquences.

Sur les 4 séquences, les **6 réglages actifs vont tous dans le même sens** (6 sur
6) ; seule l'ampleur change. Pris séquence par séquence, avec 5 comparaisons seulement, 18 cas
sur 24 sont nets : c'est le prix de la petite taille d'échantillon, pas une absence d'effet.

**Une réserve :** QP attribut 42 (-2,8 %) dépasse le bruit de mesure, mais pas la différence
entre séquences (son IC sur les 4 séquences, [-5,93 ; +0,34], contient 0).

### 1.4 L'énergie en joules, réglage par réglage

Une courbe par séquence. Chaque point porte sa valeur en joules ; la barre est la marge d'erreur
(IC 95 %, 5 encodages par point). Chaque courbe n'utilise que les encodages où **seul ce réglage change**.

![Énergie de l'encodeur selon le nombre de voisins k](../figures/courbes/energie/energie_nnNormalEstimation.png)

![Énergie de l'encodeur selon le QP géométrie](../figures/courbes/energie/energie_geometryQP.png)

![Énergie de l'encodeur selon le QP attribut](../figures/courbes/energie/energie_attributeQP.png)

![Énergie de l'encodeur selon le nombre d'itérations](../figures/courbes/energie/energie_iterationCountRefineSegmentation.png)

### 1.5 Le quatrième paramètre : les itérations de raffinement

Les itérations **agissent sur la bonne étape, dans le bon sens, mais faiblement** :

- **Sur la génération des patches :** -3,2 % à 5 itérations (IC [-5,0 ; -1,3]) et
  +3,9 % à 20 itérations (IC [+1,2 ; +6,6]). Les deux intervalles excluent 0.
- **C'est ce que prévoit le coût mesuré :** une itération coûte 65 ms, ce qui donne
  -2,4 % à 5 itérations et +4,9 % à 20. Les mesures tombent dans ces prévisions.
- **Mais ce n'est pas « certain » au sens strict :** le test corrigé pour les 64 comparaisons ne le confirme pas
  (p = 0,1248 et p = 0,3379). Ce test est volontairement très prudent.
- **Sur l'énergie totale de l'encodeur**, l'effet est dilué (cette étape pèse 33 % de l'encodeur) : environ
  +1,8 % à 20 itérations, sous la marge d'erreur de la mesure (±2,0 %). On ne le voit pas.
- **Le temps de calcul, lui, le voit :** +1,7 % à 20 itérations (IC [+1,1 ; +2,4]).

**Conclusion :** les itérations sont un bouton **faible** : au plus quelques % de leur étape, 1 à 2 % du total.
Pour le confirmer, il faut plus de répétitions ou une valeur plus éloignée (la valeur CTC est 50).

### 1.6 Les deux QP sont deux boutons séparés

![PSNR de la géométrie selon le QP attribut](../figures/courbes/psnr_geo/psnr_geo_attributeQP.png)

Quand on change le QP attribut, le PSNR de la **géométrie** ne bouge pas du tout (0,000 dB d'écart sur les
4 séquences), alors que le PSNR de la **couleur** change de +4,05 à +4,61 dB (QP 22) et de
-4,92 à -3,86 dB (QP 42). Le QP attribut n'agit donc que sur la couleur : ce sont bien deux leviers
indépendants.

---

## Q2 — Comment réparer les graphes d'énergie vides ?

**Réponse : le défaut venait de l'outil de mesure, pas du codec, et il est réparé pour la configuration
mesurée (avec perte, r3).** Avec la lecture
directe du compteur, **7 étapes sur 10 sont mesurées à chaque encodage**. Les 3 autres sont trop courtes
(1 à 26 ms) pour qu'une lecture isolée soit fiable : on en donne la **moyenne sur 240 encodages**, qui, elle, est
fiable (§2.4). Les 10 étapes ont donc une valeur d'énergie. Ces 3 étapes pèsent **ensemble au plus 0,064 %**
de l'énergie totale.

### 2.1 Pourquoi les graphes étaient vides

Pour lire l'énergie, l'ancien script interrogeait le compteur du processeur (RAPL) avec la commande
`sudo cat`. **Chaque lecture prenait de 25 à 38 ms** (deux lectures par étape).
Or les étapes courtes durent de 1 à 26 ms : les lectures
s'empilaient, et chaque étape recevait environ 1 joule d'instrument au lieu de sa vraie énergie. Les valeurs
étaient absurdes (en médiane **166 W** pour les étapes de moins de 20 ms, sur un processeur de 45 W),
donc le script les écartait. D'où les cases « Énergie non mesurable ».

![Avant : énergie fausse sur les étapes courtes. Après : environ 10 W](../figures/seizieme/q2_plancher.png)

**Un test simple le prouve :** l'écart de temps entre deux lignes consécutives d'un encodage. Avec la lecture
directe, il est égal à la durée de l'étape. Avec `sudo`, il vaut toujours 51 à 76 ms, quelle que soit l'étape.

| étape | durée réelle | écart entre lignes, 08/11 (sudo) | 09/11 (sudo) | 15/11 (lecture directe) |
|---|---|---|---|---|
| placement des patches (`patch_packing`) | 12,0 ms | 75,3 ms | 50,5 ms | **12,1 ms** |
| carte d'occupation (`occupancy_map_generation`) | 3,1 ms | 76,2 ms | 57,2 ms | **3,0 ms** |
| image d'occupation (`occupancy_video_generation`) | 0,9 ms | 76,0 ms | 59,1 ms | **1,0 ms** |

### 2.2 Ce qu'on a changé

- **Lecture directe** du fichier du compteur (sans `sudo`), par un thread qui lit en continu.
- **240 encodages en 5 blocs, dans un ordre aléatoire**, avec 120 s de refroidissement entre deux encodages.
- **Chaque variante est comparée à la référence de son bloc.**
- **Contrôles :** les 240 journaux de l'encodeur contiennent exactement les réglages prévus (0 écart) ;
  nous avons recalculé les 32 intervalles de confiance de Mohamed par une autre voie : ils sont exacts.

**Le test de réussite :** on trace l'énergie mesurée en fonction de la durée de l'étape. Si la mesure est juste, la
droite passe par zéro : une étape de durée nulle consomme zéro. Sur les 421 mesures de moins de 100 ms,
elle passe à **-0,007 ± 0,006 J**, c'est-à-dire zéro. L'ancien lot avait un coût fixe
d'environ 0,9 J par étape : il a disparu.

### 2.3 Résultat : les panneaux sont remplis (avec perte, r3)

![Où va l'énergie, étape par étape, pour chaque séquence](../figures/seizieme/q2_ou_va_energie.png)

Le graphique montre **les 10 étapes**, avec les mêmes noms que le tableau ci-dessous. Les 3 étapes marquées d'une étoile
(placement des patches, carte d'occupation, image d'occupation) sont hachurées : elles sont si courtes que leur barre est
invisible à cette échelle (0,01 à 0,3 J contre plus de 100 J), on lit donc leur valeur à côté.

**Avant / maintenant, étape par étape** (même configuration : avec perte, r3). La colonne « valides » est la part des
mesures d'énergie utilisables :

| étape | durée moyenne | avant (09/11) : valides | maintenant (15/11) : valides | état maintenant |
|---|---|---|---|---|
| génération des patches (`patch_generation`) | 13,55 s | 100 % | **100 %** (240/240) | **mesurée** |
| placement des patches (`patch_packing`) | 15,4 ms | 0 % | **75 %** (181/240) | **partielle** par encodage (manque pour longdress, 9,6 ms, sous le seuil de 10 ms) ; **moyenne** pour les 4 séquences, §2.4 |
| carte d'occupation (`occupancy_map_generation`) | 3,3 ms | 0 % | **0 %** (0/240) | **moyenne seulement** : 0,031 ± 0,001 J, §2.4 |
| image d'occupation (`occupancy_video_generation`) | 0,9 ms | 0 % | **0 %** (0/240) | **moyenne seulement** : 0,010 ± 0,001 J, §2.4 |
| image géométrie (`geometry_video_generation`) | 307,2 ms | 17 % | **100 %** (240/240) | **mesurée** |
| image attribut (`attribute_video_generation`) | 1,24 s | 100 % | **100 %** (240/240) | **mesurée** |
| encodage géométrie (`geometry_video_encoding_d0`) | 11,64 s | 100 % | **100 %** (240/240) | **mesurée** |
| encodage attribut (`attribute_video_encoding_t0`) | 10,44 s | 100 % | **100 %** (240/240) | **mesurée** |
| encodage occupation (`occupancy_video_encoding`) | 158,9 ms | 0 % | **100 %** (240/240) | **mesurée** |
| reconstruction (`point_cloud_reconstruction`) | 69,5 ms | 0 % | **100 %** (240/240) | **mesurée** |

Avant : **4 étapes sur 10** avaient une énergie. Maintenant : **7 sur 10 par encodage**, et les
3 autres **en moyenne** : les 10 étapes ont une valeur.

**Une limite :** seule la configuration **avec perte r3** a été re-mesurée avec la lecture directe. Les autres panneaux
du 09/11 (sans perte, débits r1, r2, r4, r5) sont encore à refaire avec le même script.

### 2.4 Les 3 étapes les plus courtes : on mesure leur moyenne

![Le compteur d'énergie n'avance que toutes les 0,96 ms](../figures/seizieme/q2_compteur.png)

**Comment lire ce graphique :** le compteur ressemble à un compteur de taxi qui ne se met à jour qu'une fois toutes les
0,96 ms. La **ligne bleue** est la prédiction : plus la fenêtre de mesure est courte, plus le compteur a de
chances de n'avoir pas bougé. Une fenêtre de 0,48 ms (la moitié de la période) donne environ 50 % de lectures à zéro ;
à partir de 0,96 ms, il n'y en a plus. Les **points rouges** sont nos mesures (n = nombre de lectures) : ils
suivent la ligne, ce qui confirme la période.

Le compteur ne se met à jour que toutes les **0,96 ms** (IC 95 % : de 0,92 à 1,04 ms).
Une étape de 1 ms voit donc parfois zéro mise à jour : 30 % de ses lectures valent exactement 0.
Ce n'est pas un défaut du script : c'est la résolution du matériel.

**Une lecture isolée n'est donc pas fiable, mais la moyenne de nombreuses lectures l'est.** L'arrondi du compteur se
compense d'un encodage à l'autre, à condition de **garder les zéros**. Le contrôle : la puissance que cette moyenne
implique doit être celle des étapes longues (10,6 W).

| étape | durée | lectures à zéro | énergie moyenne ± IC 95 % | puissance impliquée |
|---|---|---|---|---|
| placement des patches (`patch_packing`), longdress | 9,5 ms | 0 % | **0,102 ± 0,002 J** (60 encodages) | 10,7 W (+1 %) |
| placement des patches (`patch_packing`), loot | 11,3 ms | 0 % | **0,122 ± 0,002 J** (60 encodages) | 10,8 W (+2 %) |
| placement des patches (`patch_packing`), redandblack | 14,5 ms | 0 % | **0,155 ± 0,005 J** (60 encodages) | 10,7 W (+1 %) |
| placement des patches (`patch_packing`), soldier | 26,4 ms | 0 % | **0,284 ± 0,006 J** (60 encodages) | 10,7 W (+1 %) |
| carte d'occupation (`occupancy_map_generation`) | 3,3 ms | 0 % | **0,031 ± 0,001 J** (240 encodages) | 9,4 W (-11 %) |
| image d'occupation (`occupancy_video_generation`) | 0,9 ms | 30 % | **0,010 ± 0,001 J** (240 encodages) | 11,0 W (+4 %) |

**À retenir :** ces 3 valeurs sont des **moyennes sur 60 à 240 encodages**, pas des mesures encodage par encodage. Elles
sont à environ ±11 % près de la puissance des étapes longues (`occupancy_map` est la plus éloignée).
Ces 3 étapes pèsent au plus 0,064 % du total : aucune conclusion ne dépend d'elles.

### 2.5 Les anciennes mesures ne sont plus comparables en joules

![Mêmes réglages, mêmes durées, énergies différentes entre les deux lots](../figures/seizieme/q2_deux_lots.png)

Sur la même configuration, **les durées concordent** (écart d'au plus 2,1 %) mais
**l'énergie du lot du 09/11 s'écarte de celle du 15/11 de -12 % à +28 %**
selon l'étape. La cause n'est pas établie. **Règle :** les joules viennent du seul lot du 15/11 ; les conclusions
relatives du 09/11 (quelle étape pèse le plus) restent valables.

---

## Q3 — Comment minimiser l'énergie ?

**Réponse : passer *k* de 16 à 8.** L'énergie de l'encodeur baisse de **3,76 %** (IC 95 %
entre séquences [-5,73 ; -1,79]) sans effet notable sur la qualité : au plus 0,065 dB d'écart de PSNR. **Le prix :**
+1,0 % de débit en plus (de +0,58 à +1,55 % selon la séquence). Sur un encodage complet, qui
inclut 19 % de travail non mesuré (lecture du fichier, calcul du PSNR), le gain est de
2,95 % ± 1,16.

### 3.1 Les 8 réglages testés

![Variation d'énergie de chaque réglage, colorée par verdict](../figures/seizieme/q3_economie.png)

| réglage | énergie | PSNR géométrie (dB) | PSNR couleur (dB) | débit | verdict |
|---|---|---|---|---|---|
| voisins *k* = 8 | -3,76 % | 0,00 | 0,00 | +1,0 % | **économie quasi gratuite** |
| voisins *k* = 32 | +9,71 % | -0,03 | -0,02 | -0,8 % | **surcoût** |
| QP géométrie 16 | +7,48 % | +2,03 | +0,24 | +32,9 % | **surcoût** |
| QP géométrie 32 | -5,42 % | -3,18 | -0,44 | -12,7 % | **économie payante (qualité en baisse)** |
| QP attribut 22 | +8,23 % | 0,00 | +4,31 | +167,3 % | **surcoût** |
| QP attribut 42 | -2,79 % | 0,00 | -4,56 | -48,5 % | **économie payante (qualité en baisse)** |
| itérations 5 | -0,99 % | +0,02 | +0,05 | +1,9 % | **non détecté** |
| itérations 20 | +0,27 % | -0,04 | -0,03 | -0,9 % | **non détecté** |

- **Économie quasi gratuite :** l'énergie baisse et le PSNR ne bouge pas de plus de 0,1 dB sur aucune séquence.
- **Économie payante :** l'énergie baisse mais la qualité aussi. Les QP ne sont pas des optimisations : ils
  déplacent le point le long de la courbe débit-qualité.
- **Surcoût :** l'énergie monte. **Non détecté :** l'écart sur l'énergie totale reste dans la marge d'erreur
  (c'est le cas des itérations, dont l'effet sur leur propre étape est décrit au §1.5).

### 3.2 Pourquoi *k* marche, et pas les itérations

![Durée de la génération des patches selon k](../figures/seizieme/q3_mecanisme_k.png)

![Durée de la génération des patches selon les itérations](../figures/seizieme/q3_mecanisme_iterations.png)

- **Chaque voisin coûte 324 ms** à la génération des patches : à k = 16, la recherche des voisins fait
  39 % de l'étape, et cette étape pèse 33 % de l'encodeur. Passer à k = 8 retire la moitié de ce travail.
- **Chaque itération ne coûte que 65 ms** : les 10 itérations de la référence font 5 % de l'étape. C'est trop peu
  pour que l'énergie bouge de façon visible. Le **temps** le voit pourtant : +1,7 % à 20 itérations
  (IC [+1,1 ; +2,4]), car il est mesuré 8 fois plus précisément que l'énergie.
- **L'énergie suit le temps de calcul.** Pour k = 8, la durée baisse de 6,3 % et l'énergie de 3,8 % :
  les deux varient dans le même sens, mais la puissance n'est pas parfaitement constante.

### 3.3 La qualité ne bouge pas quand on baisse k

Quatre courbes du **PSNR Y** (la luminosité de l'image), une par paramètre, une courbe par séquence. Chaque
point porte sa valeur. **Les barres d'erreur sont de largeur nulle** : l'encodeur donne exactement le même
résultat à chaque répétition (on dit qu'il est *déterministe*), il n'y a donc rien à moyenner.

![PSNR Y selon le nombre de voisins k](../figures/courbes/psnr_y/psnr_y_nnNormalEstimation.png)

![PSNR Y selon le QP géométrie](../figures/courbes/psnr_y/psnr_y_geometryQP.png)

![PSNR Y selon le QP attribut](../figures/courbes/psnr_y/psnr_y_attributeQP.png)

![PSNR Y selon le nombre d'itérations](../figures/courbes/psnr_y/psnr_y_iterationCountRefineSegmentation.png)

| paramètre | valeurs | variation du PSNR Y, de la plus petite à la plus grande valeur |
|---|---|---|
| `iterationCountRefineSegmentation` | 5 → 10 → 20 | **-0,19 à 0,00 dB** selon la séquence |
| `nnNormalEstimation` | 8 → 16 → 32 | **-0,07 à +0,01 dB** selon la séquence |
| `geometryQP` | 16 → 24 → 32 | **-1,09 à -0,44 dB** selon la séquence |
| `attributeQP` | 22 → 32 → 42 | **-9,41 à -7,91 dB** selon la séquence |

Le QP attribut est le bouton de la couleur (de -9,41 à -7,91 dB), puis le QP géométrie.
Attention : le QP géométrie agit surtout sur le PSNR de la **géométrie** (-3,18 dB à QP 32, voir le
tableau du §3.1), pas sur le PSNR Y qui mesure la luminosité.
**Le nombre de voisins *k* et les itérations ne déplacent presque pas la qualité** : passer à k = 8 est quasi
gratuit en qualité (il coûte seulement 1,0 % de débit).

### 3.4 Et ensuite ? Pour minimiser davantage

Quatre mesures à faire **avec les scripts de Mohamed**, par simple changement de configuration :

|  | mesure | pourquoi | coût |
|---|---|---|---|
| 1 | *k* = 4, 6, 8, 12, 16 | trouver où le gain d'énergie commence à coûter de la qualité | environ 100 encodages, 4,5 h |
| 2 | nombre de threads (fils d'exécution) : 1, 2, 4, 6, 12 | le seul levier qui peut séparer l'énergie du temps de calcul | environ 100 encodages, 4,5 h |
| 3 | réglages de l'encodeur vidéo HM (`RDOQ`, `MaxPartitionDepth`, `SAO`, `TransformSkip`) | les deux encodeurs HM pèsent **62 %** de l'énergie de l'encodeur et aucun de leurs réglages n'a été testé | environ 100 à 150 encodages |
| 4 | itérations : 5, 10, 20 et 50 (valeur CTC), avec plus de répétitions | confirmer ou écarter le 4e paramètre, aujourd'hui seulement probable | environ 40 à 80 encodages |

**À décider avec le prof :**

1. Le gain de -3,8 % sans perte de qualité suffit-il, ou faut-il chercher plus loin (*k* < 8, réglages HM) ?
2. Faut-il tester le nombre de threads ?
3. Des comparaisons relatives sur une seule machine, sans wattmètre externe, suffisent-elles pour l'article ?

### 3.5 Pourquoi on peut se fier à ces chiffres

- **240 encodages**, 20 par séquence pour la référence ; chaque variante est comparée à la référence de son bloc.
- **Deux sortes d'intervalles :** le premier (20 comparaisons) dit si l'effet dépasse le bruit de mesure ; le second (4
  séquences) dit si l'effet se retrouve d'une séquence à l'autre. Pour *k* = 8, les deux excluent 0.
- **La chauffe de l'ordinateur est contrôlée :** dérive mesurée de +0,11 %/h ± 0,15 sur 10,9 h (non significative).
- **Ce n'est pas une mesure absolue :** il n'y a pas de wattmètre externe. Ce sont des comparaisons *relatives*
  entre réglages sur une machine, une image par séquence. Les classements se généralisent, pas les joules exacts.

