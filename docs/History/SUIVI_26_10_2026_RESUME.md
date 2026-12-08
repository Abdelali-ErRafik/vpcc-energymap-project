  # Suivi du 26/10/2026 — version courte
### G9 — Mohamed Moussaid, Abdelaali ER-Rafik — S1 : V-PCC EnergyMap

## En 5 phrases

1. On mesure **où passent le temps et l'énergie** dans l'encodeur V-PCC (TMC2), étape par étape, sur Fedora.
2. Deux séries de vraies mesures sont arrivées : un **pilote** (5 exécutions × 10 frames) et un **lot de 20 exécutions × 20 frames**.
3. Résultat principal : **l'encodage vidéo domine** (71 % du temps ; 74 % de l'énergie des 4 étapes mesurées), suivi de la génération de patches (25 % du temps).
4. Le classement est **le même sur les deux séries** et les mesures sont très stables (± 0,15 % sur le temps).
5. Aucun article vérifié ne publie ce découpage par étape : c'est ce qui donne un objet au sujet.

---

## 1. Objectif et méthode

On ne cherche pas à améliorer le codec : on établit une **cartographie du coût de calcul**, avec intervalles de confiance.

| | Comment |
|---|---|
| **Temps** | Chronomètres déjà présents dans TMC2 (`PCCChrono.h`), une sonde par étape. 7 étapes. |
| **Énergie** | Compteur **RAPL** du CPU, lu sans droits administrateur sous Linux (d'où Fedora). |
| **Qualité de mesure** | Répétitions multiples, intervalle de confiance à 95 %, ordre randomisé et repos entre exécutions (prévus). |
| **Règle d'or** | **Jamais de valeur fabriquée** : une case non mesurée reste vide, jamais un zéro. |

**Travail fait :** schéma de données gelé, validateur, statistiques, figures, pipeline en une commande, convertisseur du format de Mohamed (détail sections 2 et 3). 48 tests automatisés passent (49 avec le test ajouté pour la règle d'énergie).

---

## 2. Ce qui est fait (résumé)

| # | Tâche | Fichier | En clair |
|---|---|---|---|
| B1 | Schéma de données gelé | `docs/DATA_SCHEMA.md` | La « règle du jeu » : Mohamed et Abdelaali ont fixé la forme exacte des fichiers (colonnes, noms d'étapes). Ce que Mohamed mesure est lu sans surprise. |
| B2 | Validateur | `analysis/validate.py` (9 contrôles, 19 tests) | Le « contrôleur à l'entrée » : vérifie que les données sont propres (colonnes, noms d'étapes, pas de zéro à la place d'une mesure manquante). Si c'est faux, tout s'arrête. |
| B3 | Statistiques | `analysis/stats.py` | La « calculatrice » : moyenne par étape, marge d'erreur (IC 95 %), classement des goulots. |
| B4 | Figures | `analysis/figures.py` | Les « dessins » : temps par étape, énergie par étape, régularité des mesures. Couleurs lisibles par un daltonien. |
| B5 | Pipeline complet | `analysis/pipeline.py` | Le « bouton unique » : une commande refait toute l'analyse dans le bon ordre. Si la validation échoue, aucune figure. |
| B6 | Lecture du format de Mohamed | `scripts/convert_mohamed_format.py` | Le « traducteur » : une ligne par exécution devient une ligne par étape, sans rien inventer. L'énergie d'une étape n'est gardée que si toutes ses parties sont fiables, sinon la case reste vide. |
| B7 | Contrôle de plausibilité | `analysis/fig_compare_liu.py` | Le « test de bon sens » : compare notre temps à celui d'un article publié (Liu 2019), avec les vraies durées lues dans le fichier de Mohamed. |
| B8 | Test de la règle d'énergie | `tests/test_convert_mohamed_format.py` | Test automatique : une étape trop courte pour le compteur reçoit une case vide, jamais un 0 inventé. |
| D1 | Comparaison à la littérature | `docs/D1_COMPARAISON_ALEXIOU_2019.md` | Lecture intégrale d'Alexiou 2019 : l'article ne publie ni temps ni énergie, la comparaison reste méthodologique. |

**Tests :** 48 tests automatisés passés sur le dépôt (exécution du 25/10), plus 1 ajouté pour la règle d'énergie : 49 attendus.

**Données :** les données de test synthétiques ont été rangées dans `data/synthetic/`. `data/raw/` contient désormais **le lot réel de 20 exécutions** (converti, 140 lignes). La chaîne complète a tourné sur de vraies mesures.

---

## 3. Le code d'analyse (dossier `analysis/`)

C'est la partie qu'Abdelaali a construite. Principe : **un seul contrat de données**, puis une chaîne qui valide, calcule et dessine, **sans qu'on puisse sauter la validation**.

```
mesures de Mohamed → conversion → data/raw/ → validation → statistiques → figures + rapport
```

| Fichier | Rôle | Point important |
|---|---|---|
| `schema.py` | **Le contrat** : les 7 étapes, les colonnes des 2 fichiers, les domaines RAPL | Tout le reste l'importe. Le modifier = changer le contrat, donc en discuter avec Mohamed. |
| `validate.py` | **Contrôleur à l'entrée** : 9 contrôles (colonnes, noms d'étapes, plateforme, durées positives, doublons, **énergie**, complétude, lien mesures ↔ métadonnées, ordre d'exécution) | Une énergie vide veut dire « non mesuré », **jamais zéro**. Code de sortie 0 ou 1. |
| `stats.py` | **Calculatrice** : moyenne, médiane, écart-type, **IC 95 %** (loi de Student), part du temps, classement des goulots | Signale quand deux étapes ont des intervalles qui se chevauchent (leur ordre n'est alors pas prouvé). |
| `figures.py` | **Dessins** : fig. 1 temps par étape, fig. 2 énergie par étape, fig. 3 dispersion entre exécutions | Une seule échelle par figure, valeur écrite sur chaque barre, `n` et unités affichés. La fig. 2 n'est produite que si l'énergie est attribuable. |
| `palette.py` | 7 couleurs vérifiées pour le **daltonisme** | La couleur ne porte jamais seule l'information. |
| `fig_compare_liu.py` | **Test de bon sens** contre l'article de Liu 2019 | Lit les durées dans le fichier de Mohamed ; compare l'exécution entière, **jamais étape contre étape**. |
| `pipeline.py` | **Bouton unique** : 9 étapes enchaînées (plan, lecture, validation, consolidation, tableaux, figures, rapport des exécutions ratées) | Si la validation échoue, **aucune figure n'est produite**. L'option « sauter la validation » n'existe pas, volontairement. |

Hors du dossier, `scripts/convert_mohamed_format.py` traduit le fichier de Mohamed (une ligne par exécution, des dizaines de colonnes) vers le contrat (une ligne par étape), sans rien inventer.

**Trois garanties de méthode :**
1. **`n` = nombre d'exécutions, pas de GOF.** Les GOF d'une même exécution partagent la machine et l'état thermique : les compter comme des mesures indépendantes rétrécirait faussement les intervalles. `stats.py` agrège d'abord par exécution.
2. **Aucune valeur fabriquée.** Étape manquante ≠ 0 ms ; énergie manquante ≠ 0 J. Le rapport d'exécutions liste ce qui manque.
3. **Pas de figure sur des données invalides**, et chaque sortie annonce ses limites (avertissements en fin de chaîne).

**Sur le lot réel (20 exécutions) :** 140 lignes de mesures, 20 exécutions décrites, données valides, tableaux et figures régénérés par une seule commande : `python analysis/pipeline.py`.

---

## 4. Résultats : le temps

**Nouveau test** : `longdress`, 20 exécutions de 20 frames, durée moyenne **706,6 s** (± 1,1 s).

| # | Étape | Temps moyen | Part du temps |
|---|---|---|---|
| 1 | `video_encoding` | 457,0 s | **70,6 %** |
| 2 | `patch_generation` | 160,1 s | 24,7 % |
| 3 | `attribute_image` | 22,5 s | 3,5 % |
| 4 | `geometry_image` | 5,8 s | 0,9 % |
| 5–7 | `reconstruction`, `packing`, `occupancy` | < 2 s | < 0,3 % |

![Temps par étape](../figures/mesure_20frames/fig1_time_by_stage_fedora.png)

**Recoupement avec le pilote** (5 × 10 frames) :

| | Pilote | Lot de 20 |
|---|---|---|
| Durée moyenne d'une exécution | 359,6 s | 706,6 s |
| Temps par frame | 36,0 s | 35,3 s |
| `video_encoding` / `patch_generation` | 70,5 % / 24,8 % | 70,6 % / 24,7 % |

Le profil de coût ne change pas quand on double le nombre de frames. Pour 8,4 % du temps, aucune étape n'est responsable : on le publie à part au lieu de le cacher.

---

## 5. Résultats : l'énergie

Énergie du CPU (package) par exécution : **7 981 J** en moyenne (≈ 399 J par frame), puissance moyenne 11,3 W.

Quatre étapes sur sept ont une énergie mesurée de façon fiable ; elles couvrent **91 % de l'énergie de l'exécution**. Les trois autres, trop courtes pour le compteur, restent vides.

| # | Étape | Énergie | Part de l'énergie | Puissance |
|---|---|---|---|---|
| 1 | `video_encoding` | 5 400 J | **74,2 %** | 11,8 W |
| 2 | `patch_generation` | 1 565 J | 21,5 % | 9,8 W |
| 3 | `attribute_image` | 251 J | 3,5 % | 11,2 W |
| 4 | `geometry_image` | 65 J | 0,9 % | 11,3 W |

![Énergie par étape](../figures/mesure_20frames/fig2_energy_by_stage.png)

**Résultat nouveau :** l'énergie n'a pas les mêmes parts que le temps. `patch_generation` consomme **9,8 W** contre **11,8 W** pour l'encodage vidéo. Un modèle de coût en temps ne se convertit donc pas en énergie avec une constante unique. La cause n'est pas vérifiée.

**À noter :** l'énergie par frame baisse de 10 % entre le pilote (444 J) et le lot de 20 (399 J), alors que le temps par frame reste stable. L'état de la machine (fréquence, alimentation) est la piste probable, mais non vérifiée.

---

## 6. Comparaison avec les articles de référence

**But :** (1) vérifier que nos chiffres sont plausibles ; (2) voir si notre découpage par étape existe déjà dans la littérature. Trois des quatre articles lus intégralement (PDF entiers, pas des résumés) :

| Article | Publie un temps ? | Publie une énergie ? | Découpage par étape ? |
|---|---|---|---|
| **Alexiou et al. 2019** (APSIPA SIP) : mêmes séquences, mêmes points de débit CTC | non | non | non |
| **Graziosi et al. 2020** (APSIPA SIP) | non | non | non |
| **Liu et al. 2019** (IEEE Trans. Broadcasting) | **oui, global** : 160 à 220 s par frame, Intel i7-8700K | non | non |

**Conclusion à présenter :** aucun article vérifié ne décompose le coût par étape. Ce n'est pas une lacune de notre recherche : c'est ce qui donne un objet au sujet. Notre classement des goulots n'a **aucun équivalent publié** à confronter.

### Comment on compare quand même : le contrôle de plausibilité

Seul Liu donne un vrai temps, et seulement pour **l'exécution entière**. Trois étapes :

**1. Lire ses temps pour une frame**, cas avec perte (le plus proche de notre réglage) :

| Séquence | Temps Liu (1 frame) |
|---|---|
| `longdress` | 159,2 s |
| `loot` | 162,6 s |
| `redandblack` | 165,0 s |
| `soldier` | 202,9 s |

**2. Poser une règle, pas une égalité :** pour N frames, l'extrapolation naïve est N × (temps d'une frame). L'encodage multi-frames amortit le coût de l'encodeur vidéo, donc le vrai temps doit être **inférieur**. Un temps supérieur, ou proche de zéro, signalerait une erreur de mesure.

**3. Confronter à nos mesures** (`longdress`) :

| | Pilote (5 × 10 frames) | Lot de 20 (20 × 20 frames) |
|---|---|---|
| Extrapolation naïve de Liu | 1 592 s | 3 184 s |
| Mesuré | 359,6 s | 706,6 s ± 2,3 s |
| Part de l'extrapolation | 23 % | 22 % |

![Comparaison avec Liu et al. 2019](../figures/mesure_20frames/fig5_plausibilite_vs_liu2019.png)

**Lecture honnête :**
- Le résultat est **sous** l'extrapolation, dans le sens attendu, et **identique sur les deux séries**.
- Mais l'écart est d'un facteur **≈ 4,5**, pas « 2 à 3 » comme on l'avait d'abord écrit. On ne l'a pas réécrit pour que ça colle.
- Causes possibles : version de TMC2 (Liu : V5/V6 ; nous : un commit non confirmé), matériel (i7-8700K sous Windows contre une machine Fedora au CPU non consigné), amortissement multi-frames. **Aucune n'est vérifiée.**
- Point qualitatif qui concorde : Liu attribue la lenteur de TMC2 à l'encodeur vidéo, et c'est `video_encoding` qui domine chez nous (70,6 %).

**Ce que cette comparaison ne permet pas :** comparer une étape à une étape de l'article. Détail : `docs/D2_VERIFICATION_REFERENCES.md`.

**Règle qu'on s'est donnée :** ouvrir et lire chaque article avant de le citer. Elle a déjà servi : elle a corrigé une erreur de nos notes (« 5 points de débit CTC » alors qu'on n'en mesure qu'un, R3) et écarté une référence suspecte (année de publication impossible).

---

## 7. Ce qui bloque avant le lot complet

| Point | État |
|---|---|
| **Version de TMC2** | Les mesures portent le commit `7e79331a`, introuvable parmi les versions officielles ; le contrat vise `d47e6ce8`. **Priorité n° 1.** |
| **Repos entre exécutions** | 0,1 s au lieu de 120 s prévues. Légère dérive (−0,5 %) visible sur le lot. |
| **Paramètres non consignés** | `nbThread`, `iterationCountRefineSegmentation`, modèle exact du CPU, mode d'alimentation. |
| **Plan et graine d'exécution** | Absents : le lot a une seule configuration, donc rien à randomiser ; indispensable pour le lot complet. |
| **Énergie par étape** | Étiquetée « approximative » ; méthode exacte à confirmer avec Mohamed. |
| **Couverture** | 1 séquence sur 4, 1 condition sur 2. Lot complet prévu : 80 exécutions, ≈ 18 h. |

---

## 8. Questions pour l'encadrant

1. L'absence de découpage par étape dans la littérature : **limite du travail ou justification du sujet ?** (Nous penchons pour la seconde.)
2. Mesurer **uniquement sur Fedora** (RAPL bloqué sous Windows) : acceptable, ou la comparaison 2 plateformes était-elle obligatoire ?
3. L'énergie par étape « approximative » (4 étapes sur 7, 91 % du total) peut-elle être publiée avec son étiquette, ou faut-il s'en tenir à l'énergie de l'exécution entière ?
4. 5 répétitions par configuration suffisent-elles pour le lot complet, sachant que 20 donnent ± 0,15 % ?
5. Notre temps par frame est 4,5 fois plus bas que celui de Liu : se limiter à la plausibilité, ou essayer de reproduire leur configuration ?

---

## Lexique

| Terme | Sens |
|---|---|
| **V-PCC / TMC2** | Norme MPEG de compression de nuages de points, et son logiciel de référence. |
| **Frame / GOF** | Une image 3D ; un GOF est un groupe de frames encodé en une passe. |
| **IC 95 %** | Intervalle où la vraie valeur se trouve très probablement. |
| **RAPL** | Compteur d'énergie intégré au CPU Intel. |
| **Goulot** | Étape qui concentre la plus grande part du coût. |
