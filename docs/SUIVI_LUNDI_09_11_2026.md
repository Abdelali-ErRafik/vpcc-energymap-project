# Suivi — lundi 9 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

**Tâche :** mesurer chaque étape V-PCC avec répétitions, en ouvrant chaque
étape sur ses sous-modules TMC2.

**Fait :** 7 étapes, 10 sous-modules, 80 exécutions, IC 95 % sur chaque chiffre.

---

## 1. Protocole

| | |
|---|---|
| séquences | longdress, loot, redandblack, soldier (8i, 1 frame) |
| sans perte | 5 répétitions × 4 séquences = **20 exécutions** |
| avec perte | 3 répétitions × 5 débits × 4 séquences = **60 exécutions** |
| énergie | RAPL, domaine `package` |

---

## 2. Le résultat

![Part d'énergie par étape](../figures/suivi_09_11/figS8_resume.png)

`video_encoding` + `patch_generation` = **97,9 ± 0,1 %** de l'énergie
(sans perte).

En mode avec perte, `patch_generation` passe de **23,5 ± 2,0 %** à
**33,4 ± 1,5 %** — les intervalles ne se recouvrent pas, la hausse est réelle.

### Portée des mesures

![Couverture des sondes](../figures/suivi_09_11/figS0_couverture.png)

Nos sondes mesurent **608 J sur 709 J** consommés (86 %). Les 102 J restants
ne sont pas instrumentés : lecture du `.ply`, écriture du bitstream, PSNR.

→ Tous nos pourcentages portent sur ces 608 J.

---

## 3. Les 7 étapes

Chaque valeur est une moyenne **± l'intervalle de confiance à 95 %**, calculé
sur les répétitions.

### 3.1 Mode sans perte

| étape | sous-module | temps | énergie |
|---|---|---|---|
| 1. patch_generation | `patch_generation` | **13,60 ± 1,08 s** | **146,1 ± 18,2 J** |
| 2. packing | `patch_packing` | 16,1 ± 2,5 ms | — |
| 3. occupancy | `occupancy_map_gen` | 3,26 ± 0,10 ms | — |
| | `occupancy_video_gen` | 0,97 ± 0,03 ms | — |
| 4. geometry_image | `geometry_video_gen` | 320,2 ± 14,9 ms | 3,7 ± 0,3 J |
| 5. attribute_image | `attribute_video_gen` | 1,23 ± 0,06 s | 11,1 ± 0,8 J |
| 6. video_encoding | `geometry_encoding` | **16,16 ± 0,42 s** | **178,8 ± 5,0 J** |
| | `attribute_encoding` | **24,95 ± 0,80 s** | **269,7 ± 8,6 J** |
| | `occupancy_encoding` | 283,7 ± 3,7 ms | — |
| 7. reconstruction | `reconstruction` | 75,4 ± 3,9 ms | — |

**Total `video_encoding` : 41,40 s et 448,5 J.**

### 3.2 Mode avec perte

| étape | sous-module | temps | énergie |
|---|---|---|---|
| 1. patch_generation | `patch_generation` | **13,58 ± 0,60 s** | **142,0 ± 9,0 J** |
| 2. packing | `patch_packing` | 16,2 ± 1,4 ms | — |
| 3. occupancy | `occupancy_map_gen` | 3,25 ± 0,04 ms | — |
| | `occupancy_video_gen` | 1,18 ± 0,08 ms | — |
| 4. geometry_image | `geometry_video_gen` | 320,4 ± 8,6 ms | 3,5 ± 0,2 J |
| 5. attribute_image | `attribute_video_gen` | 1,26 ± 0,03 s | 11,7 ± 0,5 J |
| 6. video_encoding | `geometry_encoding` | **11,91 ± 0,26 s** | **137,7 ± 3,1 J** |
| | `attribute_encoding` | **11,06 ± 0,35 s** | **124,7 ± 4,2 J** |
| | `occupancy_encoding` | 255,7 ± 33,0 ms | 3,7 ± 0,4 J |
| 7. reconstruction | `reconstruction` | 72,4 ± 2,0 ms | — |

**Total `video_encoding` : 23,22 s et 266,2 J.**

« — » = étape sous 250 ms, énergie non mesurable par RAPL (voir §5).

### 3.3 Le détail en figures

Une figure par étape, à son échelle propre — **mode sans perte, puis mode avec
perte**. Barres d'erreur = IC 95 %.

### Étape 1/7 — `patch_generation`

**Sans perte**

![Étape 1 sans perte](../figures/suivi_09_11/figS1_patch_generation_a_sans_perte.png)

**Avec perte**

![Étape 1 avec perte](../figures/suivi_09_11/figS1_patch_generation_b_avec_perte.png)

Même temps dans les deux modes. L'écart entre **séquences** est fort : soldier 18,6 s contre longdress 9,2 s.

### Étape 2/7 — `packing`

**Sans perte**

![Étape 2 sans perte](../figures/suivi_09_11/figS2_packing_a_sans_perte.png)

**Avec perte**

![Étape 2 avec perte](../figures/suivi_09_11/figS2_packing_b_avec_perte.png)

16 ms. Énergie non mesurable.

### Étape 3/7 — `occupancy`

**Sans perte**

![Étape 3 sans perte](../figures/suivi_09_11/figS3_occupancy_a_sans_perte.png)

**Avec perte**

![Étape 3 avec perte](../figures/suivi_09_11/figS3_occupancy_b_avec_perte.png)

`occupancy_map_gen` (3,3 ms) coûte **3× plus** que `occupancy_video_gen` (1,0 ms).

### Étape 4/7 — `geometry_image`

**Sans perte**

![Étape 4 sans perte](../figures/suivi_09_11/figS4_geometry_image_a_sans_perte.png)

**Avec perte**

![Étape 4 avec perte](../figures/suivi_09_11/figS4_geometry_image_b_avec_perte.png)

~320 ms, sauf soldier à 400 ms. En sans perte, `loot` et `redandblack` n'ont pas d'énergie : passés sous le seuil des 250 ms.

### Étape 5/7 — `attribute_image`

**Sans perte**

![Étape 5 sans perte](../figures/suivi_09_11/figS5_attribute_image_a_sans_perte.png)

**Avec perte**

![Étape 5 avec perte](../figures/suivi_09_11/figS5_attribute_image_b_avec_perte.png)

~1,2 s. Temps et énergie se suivent.

### Étape 6/7 — `video_encoding`

**Sans perte**

![Étape 6 sans perte](../figures/suivi_09_11/figS6_video_encoding_a_sans_perte.png)

**Avec perte**

![Étape 6 avec perte](../figures/suivi_09_11/figS6_video_encoding_b_avec_perte.png)

3 sous-modules × 4 séquences. En sans perte `attribute_encoding` domine partout ; en avec perte l'ordre s'inverse (détail en §4).

### Étape 7/7 — `reconstruction`

**Sans perte**

![Étape 7 sans perte](../figures/suivi_09_11/figS7_reconstruction_a_sans_perte.png)

**Avec perte**

![Étape 7 avec perte](../figures/suivi_09_11/figS7_reconstruction_b_avec_perte.png)

~75 ms. Énergie non mesurable.

---

## 4. Comparaison des deux modes

![Qui réagit au débit](../figures/suivi_09_11/figS9_comparaison_modes.png)

**Seuls les deux encodages vidéo réagissent au débit.**

| sous-module | temps | énergie |
|---|---|---|
| `attribute_encoding` | **−56 %** | **−54 %** |
| `geometry_encoding` | **−26 %** | **−23 %** |
| tout le reste | ~0 % | ~0 % |

### Détail débit par débit

![Variation débit par débit](../figures/suivi_09_11/figS10_par_debit.png)

La moyenne ci-dessus écrase un gradient — voici le coût réel, en secondes :

| sous-module | sans perte | r1 | r2 | r3 | r4 | r5 |
|---|---|---|---|---|---|---|
| `attribute_encoding` | 24,9 s | **9,4 s** | 9,7 s | 10,4 s | 11,8 s | 13,9 s |
| `geometry_encoding` | 16,2 s | **10,1 s** | 11,1 s | 11,7 s | 12,8 s | 14,0 s |

**Plus on compresse, moins ça coûte.** `attribute_encoding` tombe de 24,9 s à
9,4 s au débit le plus bas — mais seulement à 13,9 s au débit le plus haut.

C'est pourquoi la moyenne (−56 %) est trompeuse : l'économie réelle va de
**−62 % (r1) à −44 % (r5)**.

**Saut à r5 :** `occupancy_encoding` passe de 165 ms à **619 ms**. La CTC y
change `occupancy_precision` de 4 à 2 — la carte d'occupation double
(2 980 → 6 070 octets). Effet de configuration, pas de débit.

### Dans `video_encoding`, l'ordre s'inverse

![Détail video_encoding](../figures/suivi_09_11/figE2_video_encoding_detail.png)

| | sans perte | avec perte |
|---|---|---|
| `attribute_encoding` | **269,7 ± 8,6 J** (60 %) | 124,7 ± 4,2 J (47 %) |
| `geometry_encoding` | 178,8 ± 5,0 J (40 %) | **137,7 ± 3,1 J** (52 %) |

Les intervalles ne se recouvrent pas : l'inversion est réelle, pas du bruit.

L'attribut chute de 54 %, la géométrie de 23 % seulement : **la couleur est le
poste sensible au débit**.

Vérifié séquence par séquence : l'inversion tient sur **3 séquences sur 4**.
Sur `longdress` les deux sont à égalité (écart 4,3 J, p = 0,51).

### `patch_generation` devient le premier poste

Même temps dans les deux modes (13,60 ± 1,08 s vs 13,58 ± 0,60 s — les
intervalles se recouvrent) : cette étape travaille avant toute compression. Quand les encodages vidéo tombent à ~11 s, elle
devient le sous-module le plus coûteux du pipeline.

→ Pour optimiser les basses qualités, c'est **la génération des patches**
qu'il faut viser.

---

## 5. Fiabilité

Quatre étapes durent moins de 250 ms. Leur énergie reste **vide** — jamais
zéro.

**Pourquoi.** Lire le compteur RAPL coûte lui-même ~0,9 J. Sur une étape de
1 ms, c'est 99 % de la valeur : on mesurerait l'instrument.

Preuve — l'énergie est plate alors que la durée varie ×250 :

| durée | énergie médiane |
|---|---|
| 0–2 ms | 0,994 J |
| 2–5 ms | 0,937 J |
| 5–20 ms | 0,928 J |
| 20–250 ms | 0,832 J |

Les intervalles où **aucune étape ne tourne** montrent le même plancher
(~0,91 J).

### Lot précédent contre celui-ci

| | 8/11 | **9/11** |
|---|---|---|
| lignes > 120 W | **80 / 400** | **0 / 1600** |
| puissance maximale | **1410 W** | **19,3 W** |
| plage conservée | 2 – 968 W | **8,1 – 19,3 W** |

---

## 6. Limites

1. **4 étapes sur 7 sans énergie** — trop rapides. Temps publié, énergie non.
2. **2 sous-modules à faible échantillon** — `occupancy_encoding` 18 mesures
   sur 120, `geometry_video_gen` 36.
3. **Couverture 86 %** (sans perte) et **81 %** (avec perte).
4. **Une seule machine, une seule frame.**
5. **À VÉRIFIER — chaque exécution est mesurée deux fois.** Le script annonce
   80 exécutions, les fichiers contiennent 160 lignes — deux mesures réelles
   par exécution (V001 : 42,33 s puis 41,76 s). Sans effet sur les résultats
   (répétitions doublées), mais `run_id` n'identifie plus une exécution
   unique. À élucider avec Mohamed.

---

## 7. Questions

1. **Le seuil à 250 ms est-il acceptable ?** Il laisse 4 étapes sans énergie.
   L'alternative : publier des valeurs fausses.
2. **Faut-il mesurer les étapes courtes sur plusieurs frames cumulées**, pour
   dépasser la résolution de RAPL ?
3. Les 2 sous-modules à faible échantillon doivent-ils être publiés avec leur
   limite, ou écartés ?

---

## Annexe

| | |
|---|---|
| mesures | `data/final_energy_mapping_v2/` (commit `3fbcb87`) |
| contrat | `data/raw_v2/` — validateur : **valide** |
| figures | `figures/suivi_09_11/` — 20 PNG |
| script | `python analysis/fig_etapes_vpcc.py` |
