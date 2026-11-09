# Suivi — lundi 9 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

## Tâche traitée

> **Mesurer chaque étape avec répétitions** — et ouvrir chaque étape sur les
> **sous-modules** que TMC2 exécute à l'intérieur.

**Fait.** Les 7 étapes du contrat sont mesurées, chacune décomposée en ses
sous-modules TMC2 — **10 sous-modules** au total — sur **80 exécutions**
(20 sans perte, 60 avec perte). Chaque chiffre porte un **intervalle de
confiance à 95 %** calculé sur les répétitions.

*(Une particularité des fichiers de mesure — chaque exécution y figure deux
fois — est documentée en §6.5. Elle ne change pas les résultats.)*

---

## Le résultat en une figure

![Résumé — part d'énergie par étape](../figures/suivi_09_11/figS8_resume.png)

**Deux étapes portent tout le coût** : `video_encoding` et `patch_generation`
font ensemble **97,9 %** de l'énergie mesurée en sans perte, **96,9 %** en
avec perte.

**Et leur équilibre se déplace selon le mode** : quand on passe en mode avec
perte, `patch_generation` monte de **24,1 % à 34,0 %**. Le reste du document
explique pourquoi, et ce qui se passe à l'intérieur de chaque étape.

### Attention : nos pourcentages ne portent pas sur 100 % du run

![Couverture des sondes](../figures/suivi_09_11/figS0_couverture.png)

Une exécution consomme **709 J**. Nos sondes en mesurent **608 J (86 %)**.

Les **102 J manquants** ne sont pas perdus : ce sont des opérations que nous
n'avons simplement pas instrumentées — lecture du fichier `.ply`, écriture du
bitstream, et le calcul du PSNR.

⚠️ **Conséquence à retenir.** Tous les pourcentages de ce document se
rapportent aux 608 J mesurés. Quand nous écrivons *« video_encoding = 73,8 % »*,
cela fait environ **63 % de l'exécution entière**.

*(En mode avec perte : 514 J consommés, 418 J mesurés, soit 81 %.)*

---

## 1. Le protocole

| | |
|---|---|
| séquences | longdress, loot, redandblack, soldier (8i, 1 frame) |
| mode sans perte | **5 répétitions** × 4 séquences = 20 exécutions *(40 lignes)* |
| mode avec perte | **3 répétitions** × 5 débits × 4 séquences = 60 exécutions *(120 lignes)* |
| mesure énergie | RAPL, domaine `package` |
| sondes | 10 points d'instrumentation dans `PCCEncoder.cpp` |

**Pourquoi des répétitions ?** Sans elles, aucun intervalle de confiance n'est
calculable : on ne peut pas distinguer un écart réel d'un bruit de mesure. Le
lot précédent n'avait qu'une exécution par point de débit, ce qui nous avait
fait croire à un « creux » qui s'est révélé être du bruit.

---

## 2. Les 7 étapes, ouvertes en sous-modules

### 2.1 Mode sans perte

| étape du contrat | sous-module TMC2 | n (lignes) | temps (s) | énergie (J) |
|---|---|---|---|---|
| **1. patch_generation** | `patch_generation` | 40 | **13,60** ± 1,08 | **146,1** ± 18,3 |
| **2. packing** | `patch_packing` | 40 | 0,016 *(16 ms)* | *non mesurable* |
| **3. occupancy** | `occupancy_map_gen` | 40 | 0,003 *(3 ms)* | *non mesurable* |
| | `occupancy_video_gen` | 40 | 0,001 *(1 ms)* | *non mesurable* |
| **4. geometry_image** | `geometry_video_gen` | 40 | 0,32 ± 0,01 | 3,7 ± 0,3 *(n=20)* |
| **5. attribute_image** | `attribute_video_gen` | 40 | 1,23 ± 0,06 | 11,1 ± 0,8 |
| **6. video_encoding** | `geometry_encoding` | 40 | **16,16** ± 0,42 | **178,8** ± 5,0 |
| | `attribute_encoding` | 40 | **24,95** ± 0,80 | **269,7** ± 8,6 |
| | `occupancy_encoding` | 40 | 0,284 *(284 ms)* | *non mesurable* |
| **7. reconstruction** | `reconstruction` | 40 | 0,075 *(75 ms)* | *non mesurable* |

**Total étape `video_encoding` : 41,40 s et 448,5 J.**

> `n` compte les **lignes de mesure** (2 par exécution planifiée, cf. §6.5),
> soit 40 lignes pour 20 exécutions en sans perte.

### 2.2 Mode avec perte

| étape du contrat | sous-module TMC2 | n (lignes) | temps (s) | énergie (J) |
|---|---|---|---|---|
| **1. patch_generation** | `patch_generation` | 120 | **13,58** ± 0,60 | **142,0** ± 9,0 |
| **2. packing** | `patch_packing` | 120 | 0,016 *(16 ms)* | *non mesurable* |
| **3. occupancy** | `occupancy_map_gen` | 120 | 0,003 *(3 ms)* | *non mesurable* |
| | `occupancy_video_gen` | 120 | 0,001 *(1 ms)* | *non mesurable* |
| **4. geometry_image** | `geometry_video_gen` | 120 | 0,32 ± 0,01 | 3,5 ± 0,2 *(n=36)* |
| **5. attribute_image** | `attribute_video_gen` | 120 | 1,26 ± 0,03 | 11,7 ± 0,5 |
| **6. video_encoding** | `geometry_encoding` | 120 | **11,91** ± 0,26 | **137,7** ± 3,1 |
| | `attribute_encoding` | 120 | **11,06** ± 0,35 | **124,7** ± 4,2 |
| | `occupancy_encoding` | 120 | 0,26 ± 0,03 | 3,7 ± 0,4 *(n=18)* |
| **7. reconstruction** | `reconstruction` | 120 | 0,072 *(72 ms)* | *non mesurable* |

**Total étape `video_encoding` : 23,22 s et 266,2 J.**

---

## 3. Une figure par étape, et par mode

Les durées vont de **0,001 s à 14,5 s** : un rapport de **14 000**. Sur une
échelle commune, six sous-modules sur dix seraient des traits invisibles collés
à zéro. Chaque étape a donc sa propre figure, à sa propre échelle, avec
**temps et énergie côte à côte** et un découpage **par séquence**.

> **Les deux modes sont séparés** : une figure pour le mode sans perte, une
> pour le mode avec perte. Les mélanger obligeait à décoder des hachures avant
> de pouvoir lire quoi que ce soit. La **comparaison entre modes** a sa propre
> figure, en §4.
>
> Les barres d'erreur sont les IC 95 %.

### Étape 1/7 — `patch_generation`

**Sans perte**

![Étape 1 sans perte](../figures/suivi_09_11/figS1_patch_generation_a_sans_perte.png)

**Avec perte**

![Étape 1 avec perte](../figures/suivi_09_11/figS1_patch_generation_b_avec_perte.png)

Le temps est **identique dans les deux modes** pour chaque séquence
(longdress 9,20 s contre 9,19 s ; soldier 18,62 s contre 18,53 s). Cette étape
travaille sur la géométrie d'entrée, **avant toute compression** : le débit ne
l'affecte pas.

L'écart entre **séquences**, lui, est important : soldier coûte **2× longdress**
(18,6 s contre 9,2 s).

### Étape 2/7 — `packing`

**Sans perte**

![Étape 2 sans perte](../figures/suivi_09_11/figS2_packing_a_sans_perte.png)

**Avec perte**

![Étape 2 avec perte](../figures/suivi_09_11/figS2_packing_b_avec_perte.png)

**16 ms.** Trop court pour mesurer l'énergie — le panneau de droite le dit
explicitement au lieu de rester vide.

### Étape 3/7 — `occupancy`

**Sans perte**

![Étape 3 sans perte](../figures/suivi_09_11/figS3_occupancy_a_sans_perte.png)

**Avec perte**

![Étape 3 avec perte](../figures/suivi_09_11/figS3_occupancy_b_avec_perte.png)

Deux sous-modules enfin lisibles : `occupancy_map_gen` (3 ms) coûte **3× plus**
que `occupancy_video_gen` (1 ms). Les deux restent sous le seuil de mesure
énergétique.

### Étape 4/7 — `geometry_image`

**Sans perte**

![Étape 4 sans perte](../figures/suivi_09_11/figS4_geometry_image_a_sans_perte.png)

**Avec perte**

![Étape 4 avec perte](../figures/suivi_09_11/figS4_geometry_image_b_avec_perte.png)

**~0,30 s**, sauf soldier à 0,40 s.

En **sans perte**, les deux panneaux n'ont pas le même nombre de barres :
`loot` et `redandblack` sont passés sous le seuil des 250 ms, leur énergie est
donc absente. La figure ne les invente pas.

### Étape 5/7 — `attribute_image`

**Sans perte**

![Étape 5 sans perte](../figures/suivi_09_11/figS5_attribute_image_a_sans_perte.png)

**Avec perte**

![Étape 5 avec perte](../figures/suivi_09_11/figS5_attribute_image_b_avec_perte.png)

**~1,2 s.** Les deux grandeurs se suivent : le coût est proportionnel au
temps, sans surprise.

### Étape 6/7 — `video_encoding`

**Sans perte**

![Étape 6 sans perte](../figures/suivi_09_11/figS6_video_encoding_a_sans_perte.png)

**Avec perte**

![Étape 6 avec perte](../figures/suivi_09_11/figS6_video_encoding_b_avec_perte.png)

L'étape la plus riche : 3 sous-modules × 4 séquences.

**En sans perte**, `attribute_encoding` domine sur les quatre séquences.
**En avec perte**, l'ordre s'inverse — mais pas partout :

| séquence | sans perte | avec perte |
|---|---|---|
| longdress | attribut 284,0 > géom. 168,3 | attribut 138,6 ≈ géom. 134,4 — **égalité** |
| loot | attribut 242,8 > géom. 170,5 | **géom. 133,2 > attribut 112,4** |
| redandblack | attribut 248,9 > géom. 172,7 | **géom. 139,8 > attribut 121,2** |
| soldier | attribut 303,3 > géom. 203,7 | **géom. 143,4 > attribut 126,8** |

L'inversion se vérifie sur **trois séquences sur quatre**. Sur `longdress`,
l'écart de 4,3 J n'est **pas significatif** (p = 0,51) : les deux sous-modules
y sont à égalité, l'attribut ne « gagne » pas.

C'est donc une tendance forte sur 3 séquences, pas une règle absolue sur 4.

### Étape 7/7 — `reconstruction`

**Sans perte**

![Étape 7 sans perte](../figures/suivi_09_11/figS7_reconstruction_a_sans_perte.png)

**Avec perte**

![Étape 7 avec perte](../figures/suivi_09_11/figS7_reconstruction_b_avec_perte.png)

**~73 ms.** Sous le seuil, énergie non mesurable.

---

## 4. Comparaison des deux modes — qui réagit au débit ?

![Comparaison des deux modes](../figures/suivi_09_11/figS9_comparaison_modes.png)

**C'est la figure de synthèse de la comparaison.** Elle montre, pour chaque
sous-module, la variation quand on passe du mode sans perte au mode avec perte.

**Le résultat tient en une phrase : seuls les deux encodages vidéo réagissent
au débit.**

| sous-module | temps | énergie |
|---|---|---|
| `attribute_encoding` (24,9 s) | **−56 %** | **−54 %** |
| `geometry_encoding` (16,2 s) | **−26 %** | **−23 %** |
| `patch_generation` (13,6 s) | −0 % | −3 % |
| `attribute_video_gen` (1,2 s) | +3 % | +5 % |
| `geometry_video_gen` (320 ms) | +0 % | −3 % |

Tout le reste travaille **autant quel que soit le débit**.

> ⚠️ **`occupancy_video_gen` affiche +22 %** — statistiquement réel
> (p < 0,0001), mais sur **1 ms** : l'écart absolu est de 0,2 ms. C'est
> pourquoi la figure indique la valeur de départ entre parenthèses — un
> pourcentage seul ferait croire à un effet comparable à celui des encodeurs.

### 4.1 Dans `video_encoding` : l'ordre s'inverse selon le mode ⭐

![Détail de video_encoding](../figures/suivi_09_11/figE2_video_encoding_detail.png)

| sous-module | sans perte | avec perte |
|---|---|---|
| `attribute_encoding` | **269,7 J — 60 %** | 124,7 J — 47 % |
| `geometry_encoding` | 178,8 J — 40 % | **137,7 J — 52 %** |
| `occupancy_encoding` | *non mesurable* | 3,7 J — 1 % |

**L'attribut domine en sans perte ; la géométrie reprend la tête en avec
perte.** Les intervalles de confiance (±8,6 et ±5,0 J) sont bien plus petits
que l'écart : l'inversion est réelle, pas du bruit.

> **Nuance, détaillée en §3 (figS6).** Ces chiffres sont des moyennes sur les
> 4 séquences. Séquence par séquence, l'inversion se vérifie sur **3 séquences
> sur 4** ; sur `longdress`, les deux sous-modules sont à égalité (écart de
> 4,3 J, p = 0,51).

**Interprétation.** Réduire le débit allège surtout l'encodage de l'**attribut**
(la couleur), qui passe de 269,7 à 124,7 J — **−54 %**. La géométrie ne baisse
que de 178,8 à 137,7 J — **−23 %**. La couleur est donc le poste le plus
sensible au débit.

> Vue de l'extérieur, `video_encoding` est juste « l'étape la plus chère ».
> Ouverte, elle montre **quel sous-module** réagit au débit, et lequel reste
> incompressible.

### 4.2 `patch_generation` devient le premier poste en mode avec perte

`patch_generation` coûte **le même temps dans les deux modes** (13,60 s contre
13,58 s — les intervalles se recouvrent complètement) : il ne dépend pas du
débit, puisqu'il travaille sur la géométrie d'entrée avant toute compression.

Conséquence : en mode avec perte, où les encodages vidéo tombent à ~11 s,
`patch_generation` devient **le sous-module le plus coûteux du pipeline**.

| | sans perte | avec perte |
|---|---|---|
| part de `patch_generation` dans l'énergie | 24,1 % | **34,0 %** |
| part de `video_encoding` | 73,8 % | 63,0 % |

> C'est le résultat le plus exploitable pour une optimisation : si l'on vise les
> basses qualités, c'est la **génération des patches** qu'il faut optimiser,
> pas l'encodage vidéo.

## 5. Fiabilité des mesures

### 5.1 Quatre étapes sur sept sont trop rapides pour être mesurées

`packing`, `occupancy` et `reconstruction` durent **moins de 100 ms**. Leur
énergie reste **VIDE** — jamais zéro.

**Pourquoi.** Le compteur RAPL est lu par un sous-processus, et ces lectures
coûtent elles-mêmes ~0,9 J. Sur une étape de 1 ms, ce coût fixe représente
**99 % de la valeur mesurée** : on mesurerait l'instrument, pas l'étape.

Preuve : l'énergie relevée est **plate (~0,9 J) alors que la durée varie ×250**.

| durée de l'étape | n | énergie médiane |
|---|---|---|
| 0–2 ms | 38 | 0,994 J |
| 2–5 ms | 42 | 0,937 J |
| 5–20 ms | 30 | 0,928 J |
| 20–250 ms | 66 | 0,832 J |

Un coût qui ne dépend pas de la durée n'est pas le coût de l'étape. Confirmation
décisive : les intervalles où **aucune étape ne tourne** montrent le même
plancher (~0,91 J).

> **C'est la règle n°1 de notre contrat de données** : une absence de mesure
> reste vide. Un zéro affirmerait « mesuré, et l'étape n'a rien consommé » —
> ce qui est faux et fausserait toutes les moyennes.
>
> Leur **temps**, lui, reste parfaitement valide et figure dans les tableaux.

---

### 5.2 Le lot précédent contre celui-ci

Le lot précédent attribuait une énergie à toutes les étapes, y compris celles
de 1 ms, produisant des puissances impossibles (**968 W**, jusqu'à **1410 W**).
Un CPU de portable dissipe 15–45 W.

| | lot 8/11 | **lot 9/11** |
|---|---|---|
| exécutions planifiées | 40 | **80** |
| lignes de mesure | 40 *(1 par exécution)* | 160 *(2 par exécution — §6.5)* |
| lignes > 120 W | **80 / 400** | **0 / 1600** |
| puissance maximale | **1410 W** | **19,3 W** |
| plage des mesures conservées | 2 – 968 W | **8,1 – 19,3 W** (médiane 11,0) |
| énergies nulles ou négatives | — | **0** |

Toutes les mesures conservées sont désormais dans une plage physiquement
cohérente pour un CPU de portable sous charge.

---

## 6. Limites

1. **Quatre étapes sans énergie.** `packing`, `occupancy`, `reconstruction` et
   `occupancy_encoding` (en sans perte) sont trop rapides. Nous publions leur
   temps, pas leur énergie.

2. **Deux sous-modules à faible échantillon.** `occupancy_encoding` ne conserve
   que **18 mesures** sur 120, `geometry_video_gen` **36**. Leurs chiffres sont
   à lire avec prudence.

3. **Couverture partielle.** Sur 709 J consommés, nos sondes en mesurent
   **608 J (86 %)** en sans perte ; 418 J sur 514 J (**81 %**) en avec perte.
   Le reste n'est pas instrumenté : lecture du `.ply`, écriture du bitstream,
   calcul du PSNR. Tous nos pourcentages portent donc sur la partie mesurée.

4. **Une seule machine, une seule frame.**

5. **⚠️ Chaque exécution est mesurée deux fois — à éclaircir avec Mohamed.**

   Le script annonce **80 exécutions** (`[1/80]` … `[80/80]`), mais les fichiers
   contiennent **160 lignes** : chaque `run_id` y figure deux fois, à ~64 s
   d'intervalle.

   Ce ne sont pas des copies — V001 donne 42,33 s / 499,7 J puis 41,76 s /
   554,5 J, au même débit. Deux mesures réelles de la même configuration.

   **Sans effet sur les résultats** : cela revient à doubler les répétitions,
   ce qui resserre les intervalles de confiance. Mais le phénomène est nouveau
   (le lot du 8/11 ne l'a pas), et `run_id` n'identifie plus une exécution
   unique. À élucider avant le rendu final.

---

## 7. Questions

1. **Le seuil à 250 ms est-il acceptable ?** Il laisse 4 étapes sur 7 sans
   énergie. L'alternative serait de publier des valeurs que nous savons fausses.

2. **Faut-il instrumenter plus finement** les étapes courtes (`packing`,
   `occupancy`, `reconstruction`), par exemple en les mesurant sur plusieurs
   frames cumulées pour dépasser le seuil de résolution de RAPL ?

3. Les deux sous-modules à faible échantillon doivent-ils figurer dans les
   résultats avec leur limite indiquée, ou être écartés ?

---

## Annexe

| | |
|---|---|
| mesures brutes | `data/final_energy_mapping_v2/` (commit `3fbcb87`) |
| format contrat | `data/raw_v2/` — validateur : **valide** |
| figures | `figures/suivi_09_11/` — 18 dans ce document |
| · synthèse | `figS8` (part d'énergie), `figS0` (couverture des sondes) |
| · par étape, sans perte | `figS1_*_a_sans_perte` … `figS7_*_a_sans_perte` |
| · par étape, avec perte | `figS1_*_b_avec_perte` … `figS7_*_b_avec_perte` |
| · comparaison des modes | `figS9_comparaison_modes` |
| · zoom video_encoding | `figE2` |
| script | `analysis/fig_etapes_vpcc.py` (tableaux + figures) |

Reproduire :

```bash
python analysis/fig_etapes_vpcc.py
```
