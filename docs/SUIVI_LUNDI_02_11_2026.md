# Suivi — lundi 2 novembre 2026

**S1 · V-PCC EnergyMap · G9** — Mohamed Moussaaif (mesures) · Abdelaali ER-Rafik (analyse)

> 🎯 **Classement de Liu reproduit exactement (ρ = 1,000)** · **encodeur et
> décodeur validés (8/8, écart 0,000 dB)** · débits à 3–10 % des valeurs
> publiées · énergie RAPL mesurée · chaîne d'analyse testée (56 tests).
>
> Reste : la répartition **par étape** sur les 4 séquences, et la rédaction.

---

# PARTIE 0 — LE PROTOCOLE SUIVI

**Nous reproduisons le protocole de Liu et al. 2019**, pas seulement leurs
mesures. Voici ce que nous avons repris, et ce que nous ne pouvons pas reprendre.

## Les séquences et les frames

Les numéros viennent des **noms de lignes de leurs tableaux** — ils encodent
**une seule frame** par séquence, pas 300 :

| séquence | frame | défaut CTC |
|---|---|---|
| `Longdress_vox10_1300` | **1300** | ~~1051~~ |
| `Loot_vox10_1200` | **1200** | ~~1000~~ |
| `Redandblack_vox10_1550` | **1550** | ~~1450~~ |
| `Soldier_vox10_0690` | **690** | ~~536~~ |

## Les deux cas de l'article

| | Liu | notre config TMC2 |
|---|---|---|
| **Case 1** | géométrie + couleur **sans perte** | `ctc-all-intra-lossless-geometry-attribute.cfg` + `ctc-r5-lossless.cfg` |
| **Case 3** | géométrie + couleur **avec perte**, 5 débits | `ctc-all-intra.cfg` + `ctc-r1…r5.cfg` |

*Le **case 2** (géométrie sans perte, couleur avec perte) est absent : l'article
lui-même écrit « **Because the TMC2 cannot work in this case** », et ne compare
donc que les encodeurs G-PCC. Rien à reproduire de notre côté.*

## Les 5 points de débit — paramètres vérifiés

| config | geometry QP | attribute QP | occupancy precision |
|---|---|---|---|
| `ctc-r1` | 32 | 42 | 4 |
| `ctc-r2` | 28 | 37 | 4 |
| `ctc-r3` | 24 | 32 | 4 |
| `ctc-r4` | 20 | 27 | 4 |
| `ctc-r5` | 16 | 22 | 2 |

**QP élevé = plus de compression, moins de qualité.** Ces étiquettes `r1…r5`
ne sont **pas** des débits : ce sont des réglages prédéfinis.

> Vérifié trois fois : valeurs lues dans `cfg/rate/*.cfg`, documentées dans
> [`terms_explaination.md`](terms_explaination.md), et consignées dans chaque
> ligne de mesure (`geometry_qp`, `attribute_qp`).

## Vocabulaire : leurs termes ↔ les nôtres

| Liu et al. | nous | signification |
|---|---|---|
| GQP | `geometry_qp` | quantification de la géométrie |
| **TQP** (Texture QP) | `attribute_qp` | quantification de la couleur |
| OMapRate | `occupancy_bpp` | débit de la carte d'occupation |
| GMapRate | `geometry_bpp` | débit de la géométrie |
| TMapRate | `attribute_bpp` | débit de la couleur |
| Total Rate | `total_bpp` | débit total |

> Détail et exemples dans [`terms_explaination.md`](terms_explaination.md)
> (rédigé par Mohamed).

## ⚠️ Ce que nous ne pouvons PAS reproduire

| | pourquoi |
|---|---|
| **Les valeurs de temps** | TMC2 **v25** contre leur **V5 (2019)**, et une autre machine (i7-8700K / Windows). Six ans d'optimisations. |
| **Les 3 tableaux BD-PSNR** | le BD-rate compare **deux codecs sur la même machine**. Liu compare G-PCC à TMC2 ; nous n'avons qu'un codec. |
| **Les courbes de leur Fig. 10** | elles portent sur **TMC13 (G-PCC)**, pas sur V-PCC. |

**Ce qui reste testable, et que nous testons :** le **classement des séquences**
— il ne dépend ni du CPU ni de la version du logiciel. Voir C1.

---

## ✅ Encodeur ET décodeur validés

![decodeur](../figures/figC0_decodeur.png)

**Les 8 points sont sur la diagonale** — écart maximal **0,000 dB**.
4 séquences × 2 modes.

`PccAppDecoder` ne sait **rien** de l'encodage : il relit le `.bin` seul et le
compare au nuage d'origine. Ça prouve ce que la reconstruction interne de
l'encodeur ne prouvait pas — un programme **indépendant** retrouve exactement
les mêmes mesures.

> Exemple sur `soldier` sans perte : checksum `69f76241…`, PSNR 77,452896 dB,
> identique au chiffre annoncé par l'encodeur.

**La demande du professeur — *tester encodeur et décodeur* — est satisfaite.**

---

# PARTIE 1 — NOS RÉSULTATS

> **Rappel d'unité.** *Débit total* = *Total Bitrate* dans l'article — même
> grandeur. En **bpp** : `bits_du_bitstream / nombre_de_points_du_nuage`.
> Vérifié : 207 252 octets × 8 ÷ 857 966 points = 1,932 bpp.

## R1 — Sans perte, les 4 séquences

![R1](../figures/figR1_sans_perte.png)

Débit, PSNR géométrie, PSNR couleur. Médiane sur 5 répétitions.

> Le PSNR n'est **pas infini** : le codec vidéo est sans perte, mais la
> projection 3D→2D puis la reconstruction laissent une erreur résiduelle.

---

## R2 — Avec perte, les 4 séquences

![R2](../figures/figR2_avec_perte.png)

Courbes débit-PSNR, 5 points de débit (r1→r5), 1 frame, all-intra.

---

## R3 — Temps et énergie, les 4 séquences

![R3](../figures/figR3_cout.png)

**`soldier` se détache sur les deux grandeurs** : 76 s et 887 J, contre
~59 s et ~710 J pour les trois autres.

> Énergie = **exécution entière**. La répartition par étape demande le lot
> instrumenté. Le temps inclut le décodage et le calcul PSNR.

---

# PARTIE 2 — COMPARAISON À L'ARTICLE

## C1 — Le classement est reproduit ← **le résultat le plus fort**

![classement](../figures/figM3_classement.png)

```
Liu  : soldier > longdress > redandblack > loot
Nous : soldier > longdress > redandblack > loot        ρ = 1,000
```

> Les **valeurs** ne sont pas comparables (v25 contre V5, autre machine) — d'où
> deux échelles. Un **classement** ne dépend ni du CPU ni de la version.

Rapport de temps stable : **2,7 à 3,0× plus rapide**.

---

## C2 — Sans perte : débit et temps

![sans perte](../figures/figM1_sans_perte.png)

| | nous vs Liu |
|---|---|
| **débit** | écart **3 à 10 %** → encodeur conforme |
| **temps** | **2,7 à 3,0× plus rapide** |

> Liu ne publie **aucun PSNR** en sans perte → pas de courbe possible.

---

## C3 — Avec perte : les deux courbes

![avec perte](../figures/figM2_avec_perte.png)

Trait plein = nous (v25) · pointillé = Liu (V5).
**Nos courbes sont à gauche** : à PSNR égal, v25 compresse mieux.

> Courbe Liu relevée **à l'œil sur leur Fig. 11 p. 10** — aucun tableau publié.
> Précision ±0,15 bpp / ±0,3 dB ; leur *case 3* diffère de notre CTC all-intra.

---

## C4a — Énergie, mode SANS PERTE

![energie sans perte](../figures/figM4a_energie_sans_perte.png)

Liu et al. **ne mesurent pas l'énergie**. C'est notre apport.

> Un seul point de fonctionnement en sans perte → des barres, pas de courbe.

---

## C4b — Énergie, mode AVEC PERTE

![energie avec perte](../figures/figM4b_energie_avec_perte.png)

**L'énergie croît avec le débit**, sur les 4 séquences.

> Une courbe par séquence : agréger les quatre mélangerait leur écart de coût
> avec l'effet du débit.
>
> 1 seule exécution par point — le creux à r3 sur `loot` et `redandblack`
> n'est pas distinguable du bruit.

---

## C5 — Table II de l'article : débit décomposé + temps

| séquence | occupancy | geometry | couleur | **total** | écart | temps (s) | ratio |
|---|---|---|---|---|---|---|---|
| longdress | 0,02 / 0,09 | 1,92 / 1,36 | 11,89 / 13,75 | **13,83 / 15,20** | −9,0 % | 59,6 / 177,9 | 2,98× |
| loot | 0,02 / 0,10 | 1,89 / 1,30 | 7,72 / 7,90 | **9,64 / 9,30** | +3,6 % | 58,7 / 159,7 | 2,72× |
| redandblack | 0,02 / 0,16 | 2,15 / 1,55 | 9,80 / 11,54 | **11,98 / 13,25** | −9,6 % | 59,4 / 161,1 | 2,71× |
| soldier | 0,02 / 0,10 | 2,05 / 1,43 | 8,72 / 8,91 | **10,80 / 10,45** | +3,4 % | 75,5 / 219,9 | 2,91× |

*format : nous / Liu*

**Le total converge, mais la composition diffère :**

- `occupancy` : **0,02 contre 0,09–0,16 bpp** — v25 code la carte d'occupation
  ~5× plus efficacement
- `geometry` : un peu **plus** cher chez nous
- `couleur` : **moins** cher

> Nos temps incluent le décodage et le calcul PSNR : l'écart réel est plus grand.

---

## C6 — Table VIII : temps en mode avec perte

| séquence | nous : médiane (min–max) | Liu | ratio |
|---|---|---|---|
| longdress | 39,8 s (37–48) | 159,2 | 4,00× |
| loot | 42,6 s (39–47) | 162,6 | 3,82× |
| redandblack | 43,3 s (40–48) | 165,0 | 3,81× |
| soldier | 51,4 s (48–59) | 202,9 | 3,94× |

Liu publie **un** temps par séquence ; nous avons 5 points de débit, d'où la
plage.

> ### ❌ Les 3 tableaux de BD-PSNR ne sont pas reproductibles
>
> Le BD-rate mesure l'écart entre **deux codecs sur la même machine**. Liu
> compare G-PCC (RAHT, LoD) à TMC2 ; **nous n'avons qu'un codec**. Un BD-rate
> nous/Liu comparerait deux machines et deux versions — le chiffre n'aurait
> pas de sens.
>
> La Table I décrit des paramètres de codage, pas des mesures.

---

# PARTIE 3 — COÛT PAR ÉTAPE (longdress, 20 frames)

> ⚠️ **Une seule séquence pour l'instant.** Les 3 autres demandent le lot 2.

## E1 — Temps par étape ← **le cœur du sujet S1**

![temps](../figures/fig1_time_by_stage_fedora.png)

| étape | temps | part |
|---|---|---|
| `video_encoding` | 457,0 s ± 0,9 | **70,6 %** |
| `patch_generation` | 160,1 s ± 0,3 | **24,7 %** |

**Deux étapes = 95 %.** Aucun chevauchement d'intervalle.

---

## E2 — Énergie par étape

![energie etape](../figures/fig2_energy_by_stage.png)

| étape | énergie | part |
|---|---|---|
| `video_encoding` | 5400 J ± 36 | **74,2 %** |
| `patch_generation` | 1565 J ± 8 | **21,5 %** |

> 3 étapes absentes : trop courtes pour RAPL (< 250 ms). **Vides, jamais zéro**.

---

## E3 — Variabilité

![variabilite](../figures/fig3_variability_fedora.png)

Boîtes étroites = reproductible sur 20 exécutions.

---

## E4 — Le détail dans les étapes

```
video_encoding                    457,0 s   70,6 %
  ├─ geometry_video_encoding_d0   228,6 s   35,3 %   ← profondeur
  ├─ attribute_video_encoding_t0  225,2 s   34,8 %   ← couleur
  └─ occupancy_video_encoding       3,2 s    0,5 %
```

**Pas un bloc : deux moitiés quasi égales.** Idem en énergie (37,0 / 36,6 / 0,5 %).
**3 sous-étapes portent 94,8 % du coût.**

---

# ÉTAT

| | |
|---|---|
| ✅ **Fait** | **80 exécutions, 80/80** · **décodeur validé 8/8** (`2dd426d`) · **classement Liu reproduit (ρ=1,0)** · énergie RAPL · chaîne d'analyse 56 tests · D1 |
| 🔄 **En cours** | lot **par étape** 4 séquences (1 h 15) · courbes débit (4 h) · D2 (4/10) |
| ⬜ **À faire** | A6 · rédaction W1/W2/W3 — **`paper/` est vide** |

**W2 (protocole statistique + limites) ne dépend d'aucun lot** → peut démarrer maintenant.

---

# DEUX CORRECTIONS DE MÉTHODE

**1. Trois sondes mesurées puis jetées.** `PCCEncoder.cpp` en instrumente 14, le
harness n'en déclarait que 11. Les `aux_geometry_*` étaient ignorées sans message.
Muettes en mode avec perte, **mais actives en sans perte** — donc sur le lot à venir.
Corrigé + avertissement explicite + 5 tests de non-régression.

**2. Fig. 11 de Liu jamais extraite.** Notre fichier de référence ne reprenait que
les *tableaux*. La courbe débit-PSNR de TMC2 existe bien, dans une **figure**.
→ *Vérifier les figures, pas seulement les tableaux.*

---

# LIMITES

1. Coût mesuré sur **une seule séquence** (`longdress`) — pas encore généralisable
2. **3 étapes sans énergie** — RAPL ne résout pas < 250 ms
3. **Une seule plateforme** (Fedora) — RAPL inaccessible sous Windows sans admin
4. Périmètre **RAPL package-0**, sans GPU : TMC2 n'a **aucun code CUDA/OpenCL**
   (vérifié sur tout le source), parallélisme Intel TBB = CPU
5. Commit TMC2 `7e79331a` absent des 56 tags officiels MPEG — **ouvert depuis le 18/10**
6. Temps absolus **non reproductibles** (v25 vs V5, autre machine) — seul le
   **classement des séquences** est testable

---

# PLAN

| | Action | Qui | Durée |
|---|---|---|---|
| 1 | Lot **par étape** — 4 séquences, temps + énergie | Mohamed | 1 h 15 |
| 2 | Lot courbes débit — 5 points | Mohamed | 4 h |
| 3 | **W2** — protocole et limites | Abdelaali | en parallèle |
| 4 | Confirmer `STAGE_MAP` + commit TMC2 | Mohamed | — |

> ~~Décodeur autonome~~ ✅ fait le 02/11.

---

# QUESTIONS

1. **Le décodeur autonome (8/8, écart 0,000 dB) satisfait-il la demande**
   « tester encodeur *et* décodeur » ? Notre lecture : un programme
   indépendant relit les bitstreams et retrouve les mêmes PSNR.
2. Les courbes PSNR de l'article sont du **TMC13 (G-PCC)** — la comparaison
   attendue porte bien sur **TMC2** ?
3. Les temps absolus ne sont pas reproductibles — le **classement des séquences**
   convient-il comme critère de validation ?
