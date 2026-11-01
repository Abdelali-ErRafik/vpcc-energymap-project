# Progrès de Mohamed — au 1er novembre 2026

**Rôle :** génération des mesures · Fedora 44 · tâches A1–A6

> **En une ligne :** TMC2 compilé et instrumenté (15 sondes), 80 exécutions
> réussies sur 80, et **le classement de Liu et al. reproduit exactement**
> (ρ = 1,000). Reste la répartition **par étape**.

---

## Chronologie

| date | commit | contenu |
|---|---|---|
| 15/10 | `98c6543` | notes V-PCC — 455 lignes, 27 images, 8 parties |
| 15/10 | `d299264` | TMC2 en sous-module |
| 26/10 | `f498199` | code source TMC2 dans le dépôt (1955 fichiers) + 1er lot de mesures |
| 26/10 | `5477056` | suppression du sous-module |
| 01/11 | `3afe14e` | **runner d'expériences** (1318 l.) + 40 exécutions |
| 01/11 | `6a2fab1` | **+ énergie RAPL et temps CPU** (+704 l.) + 40 exécutions |

---

## Ce qu'il a produit

### 1. Instrumentation de TMC2 ✅

**15 sondes** `energyMapProfileStage` dans `PCCEncoder.cpp`, via un wrapper
réutilisable qu'il a écrit lui-même. Elles couvrent 19 sous-étapes :

```
patch_generation · patch_packing · occupancy_map_generation
occupancy_video_generation · occupancy_video_encoding
geometry_video_generation · geometry_video_encoding_d0 / _d1
attribute_video_generation · attribute_video_encoding_t0
point_cloud_reconstruction (×N appels)
aux_geometry_tile_placement / _video_generation / _video_encoding
```

Avec un **indicateur de qualité énergétique par sous-étape** — c'est lui qui
permet d'exclure les intervalles trop courts pour RAPL.

### 2. Harness de mesure ✅

`harness/run_energymap.py` — lecture RAPL via powercap, gestion du débordement
de compteur, sortie CSV. C'est **le seul endroit du projet où la mesure existe**.

### 3. Premier lot de coût — 26/10 ✅

20 exécutions, `longdress`, 20 frames, CTC R3, avec énergie par étape.

**C'est ce lot qui porte les résultats du projet** : `video_encoding` 70,6 %,
`patch_generation` 24,7 %.

### 4. Validation contre l'article — 01/11 ✅

`harness/run_tmc2_paper_experiments.py`, écrit de zéro (1948 lignes au total).

```
40 exécutions · 40/40 réussies
4 séquences · frames 690/1200/1300/1550 · lossless + lossy · 5 débits
```

Il a trouvé **les mêmes frames et les mêmes configs** que de notre côté,
indépendamment.

### 5. Énergie et temps CPU — 01/11 ✅

Extension du même script : `rapl_package_energy_j`, `cpu_user_s`,
`cpu_system_s`, `cpu_total_s`. **40/40 renseignés** (474 à 899 J).

---

## Résultats obtenus

### 🎯 Le classement de Liu reproduit exactement

```
Liu  : soldier > longdress > redandblack > loot
Nous : soldier > longdress > redandblack > loot     Spearman ρ = 1,000
```

C'était le test annoncé comme décisif : un classement ne dépend ni du CPU ni de
la version du logiciel.

### Débits conformes

| séquence | nous | Liu | écart |
|---|---|---|---|
| loot | 9,64 | 9,30 | +3,6 % |
| soldier | 10,80 | 10,45 | +3,4 % |
| longdress | 13,83 | 15,20 | −9,0 % |
| redandblack | 11,98 | 13,25 | −9,6 % |

### Temps et énergie

Rapport **2,7 à 3,0× plus rapide** que Liu, très stable.
Énergie sans perte : 703 à 887 J par frame.
Avec perte, le coût croît bien avec le débit (r1 482 J → r5 572 J).

---

## Qualités de méthode

**Il a laissé les cellules d'énergie VIDES** là où RAPL ne résout pas
l'intervalle (`short_interval_unreliable`), au lieu d'écrire 0 ou de répartir
au prorata. C'est la règle n°1 du contrat, respectée dans de vraies mesures.

**Il a créé un TMC2 non instrumenté** (`mpeg-pcc-tmc2-clean`) pour que la
validation de qualité ne soit pas polluée par les sondes.

**Il documente les limites de son propre script** :

> *« process_wall_s includes encoding, reconstruction and metrics when
> --computeMetrics=1. It is not pure encoding time. »*

**Il a gardé les PSNR finis** en mode sans perte (76–78 dB) plutôt que de forcer
l'infini — et il avait raison : la projection 3D→2D laisse une erreur
résiduelle. Notre script de contrôle attendait l'infini ; il a été recalibré sur
ses mesures.

---

## Ce qui reste

### Mesures

| | durée | pourquoi |
|---|---|---|
| **Décodeur autonome** | 15 min | ses 40 exécutions n'appellent que `PccAppEncoder` — un décodeur indépendant n'a jamais relu les bitstreams |
| **Lot par étape, 4 séquences** | 1 h 15 | son lot mesure l'énergie de l'**exécution entière**, pas par étape — or c'est le cœur du sujet S1 |
| **Balayage de débit instrumenté** | 4 h | pour les courbes coût/débit par étape |

⚠️ Les deux derniers doivent tourner sur **`mpeg-pcc-tmc2`** (instrumenté), pas
sur la copie `-clean`. Les lanceurs refusent désormais un TMC2 sans sondes.

### Questions ouvertes

1. **Commit TMC2 `7e79331a`** — absent des 56 tags officiels MPEG, alors que le
   contrat épingle `d47e6ce8`. Posée le 18/10, **toujours sans réponse**.
2. **Table `STAGE_MAP`** (19 sous-étapes → 7 du contrat) — à relire et
   confirmer. Toute l'analyse en dépend.
3. **Rattachement des 3 sondes `aux_geometry_*`** — proposé, à valider.

### Rédaction

**W1** (méthode et instrumentation) pas commencé. `paper/` est vide.

---

## Un bug trouvé dans la chaîne commune

`PCCEncoder.cpp` instrumente **14 sondes**, le harness n'en déclarait que **11**.
Les trois `aux_geometry_*` étaient parsées puis **jetées sans message**.

Sans effet jusqu'ici — elles sont muettes en mode avec perte — mais elles
s'activent en **sans perte**, donc sur le lot à venir. Corrigé, avec un
avertissement explicite et 5 tests de non-régression.

---

*Mis à jour le 01/11/2026 · voir [`SUIVI_LUNDI_02_11_2026.md`](SUIVI_LUNDI_02_11_2026.md)*
