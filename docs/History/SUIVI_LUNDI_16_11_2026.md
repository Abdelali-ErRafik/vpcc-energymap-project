# Suivi — lundi 16 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

Machine de mesure : **AMD Ryzen 5 5600H** (Zen 3, 6 cœurs / 12 threads, TDP 45 W),
Fedora, compteur RAPL `package-0`.

---

## En résumé

| question du prof | réponse | chiffre clé |
|---|---|---|
| **Q1** — quel paramètre contrôle l'énergie ? | **Trois boutons**, chacun agit sur *son* étape : le nombre de voisins *k*, le QP géométrie, le QP attribut | `k` : patch_generation **-13,5 %** (k=8) / **+31,8 %** (k=32) |
| **Q2** — comment mesurer les étapes courtes ? | **Résolu** : 7 sous-modules mesurés sur 10 (+ packing pour 3 séquences). Les 2 qui restent vides pèsent au plus **0,014 %** du run | plancher de mesure : **-0,007 ± 0,006 J** (nul) |
| **Q3** — comment la minimiser ? | **k : 16 → 8** économise **-3,76 %** de l'énergie de l'encodeur, sans perte de qualité | IC 95 % **[-5,73 ; -1,79]**, débit **+1,0 %** |

Une hypothèse est **réfutée** : le nombre d'itérations de raffinement n'est pas un levier.
Son effet sur l'énergie est **non détectable** (+0,3 % ± 2,0 à 20 itérations) ; il n'apparaît
qu'en temps (+1,7 %).

---

## 1. Protocole (lot du 15/11, commit `5a9375c`)

| | |
|---|---|
| plan | **240 exécutions** : 5 blocs × 48 configurations, ordre aléatoire |
| paramètres testés | voisins *k* {8, 16, 32} · QP géométrie {16, 24, 32} · QP attribut {22, 32, 42} · itérations {5, 10, 20} |
| séquences | longdress, loot, redandblack, soldier (1 frame, avec perte r3) |
| appariement | chaque variante est comparée à la **référence du même bloc**, mesurée quelques minutes plus tôt ou plus tard |
| mesure | RAPL **lecture directe** 240/240, refroidissement 120 s, même binaire encodeur que le lot du 14/11 (sha256 identique) |
| durée | 10,9 h, 1 861 mesures d'étape valides sur 2 400 |

---

## 2. Q1 — Qui contrôle quoi ?

![Carte de contrôle](../figures/suivi_16_11/figQ1a_carte_controle.png)

**Chaque bouton allume uniquement son étape** — c'est la définition d'un paramètre de contrôle :

| paramètre | étape touchée | effet (valeurs extrêmes) |
|---|---|---|
| voisins *k* | `patch_generation` | -13,5 % (k=8) · +31,8 % (k=32) |
| QP géométrie | `geometry_enc` (+ `reconstruction`) | +21,1 % (QP 16) · -13,1 % (QP 32) |
| QP attribut | `attribute_enc` | +30,1 % (QP 22) · -8,6 % (QP 42) |
| itérations | aucune | non détecté dans l'énergie de l'encodeur (visible en temps : +1,7 % à 20) |

![Réponse à la dose](../figures/suivi_16_11/figQ1b_dose_reponse.png)

**Isolation des deux QP (hypothèse H1, confirmée).** Changer `attributeQP` laisse le PSNR
géométrie **strictement inchangé** (+0,000 dB sur les 4 séquences) alors que la couleur bouge
de ±4,3 à 4,6 dB. Les deux QP sont donc deux boutons séparés, pas un seul.

---

## 3. Q2 — Les cases vides

![Plancher de mesure](../figures/suivi_16_11/figQ2_plancher.png)

**Pourquoi le lot du 08/11 était faux.** Chaque lecture via `sudo cat` prenait ~37 ms. Les
marqueurs de l'encodeur arrivent en rafale, ils **s'empilaient**, et les fenêtres de mesure se
décalaient :

| étape (durée réelle) | écart entre deux lignes — sudo (08/11) | lecture directe (15/11) |
|---|---|---|
| `patch_packing` (12-14 ms) | 75,3 ms | **12,1 ms** |
| `occupancy_map` (3 ms) | 76,2 ms | **3,0 ms** |
| `occupancy_video` (1 ms) | 76,0 ms | **1,0 ms** |

En lecture directe, l'écart entre deux lignes égale la durée de l'étape : la mesure est
alignée sur l'étape. La puissance reste à **10,6 W** (7,8 – 15,4 W) de 10 ms à 25 s ; sur les
étapes < 100 ms, la droite énergie-durée a une ordonnée de **-0,007 ± 0,006 J** : l'ancien
plancher de ~0,9 J a disparu.

**Ce qui reste vide, et pourquoi c'est physique.** Le compteur n'avance que toutes les
**0,96 ms** (IC 95 % [0,92 ; 1,04]), mesuré sur ses propres lectures nulles : 30 % des lectures
de l'étape de 0,7 ms valent exactement 0 µJ. Sous ~10 ms, une lecture isolée n'est pas fiable.

| sous-module | durée | état |
|---|---|---|
| 7 sous-modules (generation, encodeurs, reconstruction…) | 70 ms - 14 s (moyennes) | **240/240 mesurés** |
| `patch_packing` | 9 - 26 ms | mesuré pour **3 séquences sur 4** (longdress : 9 ms, sous le seuil) |
| `occupancy_map_gen`, `occupancy_video_gen` | 3,3 ms ; 0,9 ms | **vides** — au plus 0,06 J, soit **0,014 %** du run (durée × puissance maximale observée) |

→ Les deux cases encore vides ne peuvent changer aucune conclusion.

---

## 4. Q3 — Minimiser l'énergie

![Compromis énergie / qualité](../figures/suivi_16_11/figQ3_compromis.png)

**Un seul réglage est quasi gratuit : *k* = 16 → 8.**

| sur l'encodeur | valeur |
|---|---|
| énergie | **-3,76 %** — IC 95 % bruit [-5,15 ; -2,37] · IC 95 % séquences [-5,73 ; -1,79] |
| sur le run complet | -2,95 % ± 1,16 (dilué par les 19 % hors sondes) |
| PSNR | au plus 0,065 dB d'écart sur chaque séquence, signes mélangés |
| débit | **+1,0 %** (de +0,58 à +1,55 % : le prix réel) |

**Détail chiffré — variation d'énergie de l'encodeur (négatif = économie)**

| réglage | énergie encodeur | IC 95 % bruit (20 paires) | IC 95 % séquences (4) | Holm |
|---|---|---|---|---|
| voisins k = 8 | **-3,76 %** | [-5,15 ; -2,37] | [-5,73 ; -1,79] | significatif (p = 0,0001) |
| voisins k = 32 | **+9,71 %** | [+7,97 ; +11,46] | [+5,97 ; +13,46] | significatif (p < 0,0001) |
| QP géométrie = 16 | **+7,48 %** | [+6,09 ; +8,86] | [+5,14 ; +9,81] | significatif (p < 0,0001) |
| QP géométrie = 32 | **-5,42 %** | [-6,69 ; -4,15] | [-6,73 ; -4,11] | significatif (p < 0,0001) |
| QP attribut = 22 | **+8,23 %** | [+5,71 ; +10,74] | [+2,97 ; +13,49] | significatif (p < 0,0001) |
| QP attribut = 42 | **-2,79 %** | [-4,52 ; -1,07] | [-5,93 ; **+0,34**] | significatif (p = 0,0093) |
| itérations = 5 | **-0,99 %** | [-2,77 ; +0,78] | [-3,95 ; +1,97] | non significatif (p = 0,5139) |
| itérations = 20 | **+0,27 %** | [-1,69 ; +2,23] | [-0,98 ; +1,53] | non significatif (p = 0,7746) |

Seul **QP attribut = 42** ne se généralise pas d'une séquence à l'autre (son IC « séquences »
contient 0) : son économie dépasse le bruit de mesure, mais pas la variabilité entre séquences.
L'effet de *k* sur l'énergie est monotone : plus de voisins coûte plus cher (+9,71 % à k=32),
moins de voisins économise.

Les QP sont **payants** : QP géométrie 32 économise 5,4 % mais coûte 3,2 dB ; QP attribut 42
économise 2,8 % mais coûte 4,6 dB et divise le débit par deux. Ce ne sont pas des optimisations,
ce sont des déplacements le long de la courbe débit-qualité.

![Mécanisme](../figures/suivi_16_11/figQ3b_mecanisme.png)

**Pourquoi *k* marche et pas les itérations.** Le coût de `patch_generation` est linéaire en
*k* : **324 ms par voisin**, soit **39 %** de l'étape à k=16 (recherche des plus proches
voisins). La boucle de raffinement ne coûte que **65 ms par itération** : la retirer
entièrement ne dépasse pas 5 % de l'étape. (Le nombre d'itérations change pourtant la
segmentation — le débit varie de façon monotone — et fait varier `patch_packing` de ±10 %, mais
cette étape pèse 0,19 J sur 468 J.)

---

## 5. Fiabilité statistique

- **Plan en blocs aléatoires** : chaque candidat est apparié à la référence de son bloc, donc à
  son état thermique. Dérive sur 10,9 h : +0,11 %/h ± 0,15 (non significative) ; bruit
  d'exécution à exécution : 2,1 %.
- **Deux niveaux d'IC, à ne pas confondre** : *bruit* (20 paires) répond à « l'effet dépasse-t-il
  le bruit de mesure ? » ; *séquences* (4 moyennes, t(3)) répond à « l'effet se retrouve-t-il
  d'une séquence à l'autre ? ». Les deux excluent 0 pour k=8.
- **Holm** sur les 8 tests : 6 significatifs (le plus faible, QP attribut 42 : p = 0,009), 2 non
  (itérations). Chaque cellule de la carte est corrigée sur l'ensemble des cellules.
- **La qualité est déterministe** (PSNR et débit identiques d'une répétition à l'autre) : elle est
  donnée *par séquence*, jamais avec un IC sur 20 paires, qui serait trop étroit.
- **Correction du 14/11** : le lot à 1 répétition annonçait -4,0 % pour k=8 ; avec 5 répétitions
  et la somme de l'encodeur, on obtient **-3,76 %**, avec un IC.

---

## 6. Limites

1. **Une machine, une frame, 4 séquences.** Les classements et les ordres de grandeur se
   généralisent, pas les valeurs absolues.
2. **RAPL AMD n'est pas validé contre un wattmètre externe** dans ce projet. Tous nos résultats
   sont des comparaisons *relatives appariées* : un biais systématique s'annule.
3. **L'énergie suit le temps à 1 thread** : puissance quasi constante (10,6 W), R² = 0,99. Une économie
   d'énergie est ici une économie de temps ; seul `nbThread` peut dissocier les deux.
4. **L'encodeur instrumenté représente 80,8 % du run** (378 J sur 468 J) ; 19 % est hors sondes
   (lecture `.ply`, écriture du bitstream, PSNR). Le réglage k=8 ne le modifie pas
   (+0,37 ± 0,77 J), il dilue seulement les pourcentages du run.
5. **Le coude de *k* n'est pas localisé** : on a testé 8, 16, 32. Au-dessous de 8, rien de mesuré.

---

## 7. Prochaines mesures et questions

| # | mesure | pourquoi | coût | dans son script |
|---|---|---|---|---|
| 1 | *k* = 4, 6, 8, 12, 16 (seul paramètre) | localiser le coude qualité / énergie | 100 exécutions, environ 4,6 h | `SWEEPS` réduit à `nnNormalEstimation` |
| 2 | `--threads` = 1, 2, 4, 6, 12 à la référence | seul levier qui dissocie énergie et temps (course au repos) ; 6 = cœurs physiques, 12 = SMT | 100 exécutions, environ 4,6 h | `--threads N`, `SWEEPS` réduit à la référence |
| — | lot 32 frames | remplirait les 2 cases vides | — | **non nécessaire** (au plus 0,014 % de l'énergie) |

**Questions pour le prof**

1. Le gain « quasi gratuit » de -3,8 % suffit-il comme réponse à la minimisation, ou faut-il
   chercher le coude (k < 8) ?
2. Faut-il étendre aux threads, seul levier qui rend l'énergie indépendante du temps ?
3. Des comparaisons relatives appariées sur une machine, sans wattmètre externe, suffisent-elles
   pour l'article ?

---

## Annexe

| | |
|---|---|
| mesures | `data/repeated_energy_ci_v1/` (commit `5a9375c`) |
| analyse | `python analysis/fig_suivi_16_11.py` → `results/suivi_16_11_*.csv` + `figures/suivi_16_11/` |
| tests | `tests/test_suivi_16_11.py` |
| sources | Zen 3 / TDP 45 W : [Notebookcheck](https://www.notebookcheck.net/AMD-Ryzen-5-5600H-Processor-Benchmarks-and-Specs.512758.0.html), [WikiChip](https://en.wikichip.org/wiki/amd/ryzen_5/5600h) |
