# Suivi — lundi 2 novembre 2026

**S1 · V-PCC EnergyMap · G9** — Mohamed Moussaaif (mesures) · Abdelaali ER-Rafik (analyse)

> 🎯 **Le classement de Liu est reproduit exactement — Spearman ρ = 1,000.**
> Débits à 3–10 % des valeurs publiées · énergie RAPL mesurée · chaîne complète
> (56 tests) · **2 sous-étapes portent 72 % du coût**.
> Reste : la répartition **par étape** sur les 4 séquences, et la rédaction.

---

# COMPARAISON À L'ARTICLE

## 1 — LE CLASSEMENT EST REPRODUIT ← **le résultat le plus fort**

![classement](../figures/figM3_classement.png)

```
Liu  : soldier > longdress > redandblack > loot
Nous : soldier > longdress > redandblack > loot        ρ = 1,000
```

> Les **valeurs** ne sont pas comparables (v25 contre V5, autre machine) — d'où
> deux échelles. Un **classement**, lui, ne dépend ni du CPU ni de la version.
> C'est le test de validation, et il passe.

Rapport de temps très stable : **2,7 à 3,0× plus rapide** sur les 4 séquences.

---

## 2 — Énergie mesurée (RAPL)

![energie](../figures/figM4_energie.png)

**Aucun équivalent publié** : Liu et al. ne mesurent pas l'énergie.

> Valeurs au niveau de l'**exécution entière**. La répartition par étape demande
> le lot instrumenté.

---

## 3 — MODE SANS PERTE

![sans perte](../figures/figM1_sans_perte.png)

| | nous vs Liu |
|---|---|
| **débit** | écart **3 à 10 %** → encodeur conforme |
| **temps** | **2,7 à 3,0× plus rapide**, ratio très stable |

> Liu ne publie **aucun PSNR** en sans perte → pas de courbe possible, d'où les
> barres. Nos temps **incluent** le décodage et le calcul PSNR : l'écart réel
> est encore plus grand.

---

## 4 — MODE AVEC PERTE

![avec perte](../figures/figM2_avec_perte.png)

Trait plein = nous (v25) · pointillé = Liu (V5).

**Nos courbes sont nettement à gauche** : à PSNR égal, v25 atteint la même
qualité pour un débit bien inférieur. Six ans d'optimisation, visibles.

> Courbe Liu relevée **à l'œil sur leur Fig. 11 p. 10** — l'article n'en publie
> aucun tableau. Précision ±0,15 bpp / ±0,3 dB ; leur *case 3* n'est pas
> identique à notre CTC all-intra → comparer la **forme**.

---

## 5 — Nos courbes seules (format de l'article)

![rate-distortion](../figures/figV1_rate_distortion.png)

4 séquences · 5 débits · 1 frame · all-intra.

> Les courbes de l'article portent sur **TMC13 (G-PCC)**. Celles-ci sont du **V-PCC**.

---

## 6 — Sans perte vs avec perte

![psnr](../figures/figV3_psnr_modes.png)

**76–78 dB** vs **66–72 dB**.

> Le sans perte ne donne **pas** l'infini : le codec vidéo est sans perte, mais
> la projection 3D→2D puis la reconstruction laissent une erreur résiduelle.

---

# RÉSULTATS DE COÛT

## 7 — Temps par étape ← **le résultat du projet**

![temps](../figures/fig1_time_by_stage_fedora.png)

| étape | temps | part |
|---|---|---|
| `video_encoding` | 457,0 s ± 0,9 | **70,6 %** |
| `patch_generation` | 160,1 s ± 0,3 | **24,7 %** |

**Deux étapes = 95 %.** Aucun chevauchement d'intervalle : classement établi.

---

## 8 — Énergie par étape

![energie](../figures/fig2_energy_by_stage.png)

| étape | énergie | part |
|---|---|---|
| `video_encoding` | 5400 J ± 36 | **74,2 %** |
| `patch_generation` | 1565 J ± 8 | **21,5 %** |

> 3 étapes absentes : trop courtes pour RAPL (< 250 ms). Cellules **vides, jamais zéro**.

---

## 9 — Variabilité

![variabilite](../figures/fig3_variability_fedora.png)

Boîtes étroites = reproductible sur 20 exécutions.

---

## 10 — Le détail dans les étapes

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
| ✅ **Fait** | **80 exécutions, 80/80** (`3afe14e` + `6a2fab1`) · **classement Liu reproduit (ρ=1,0)** · énergie RAPL · chaîne d'analyse 56 tests · D1 |
| 🔄 **En cours** | décodeur autonome (15 min) · lot **par étape** 4 séquences (1 h 15) · courbes débit (4 h) · D2 (4/10) |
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
| 1 | Décodeur autonome | Mohamed | 15 min |
| 2 | Lot Liu — 4 séquences, temps + énergie | Mohamed | 1 h 15 |
| 3 | Lot courbes débit — 5 points | Mohamed | 4 h |
| 4 | **W2** — protocole et limites | Abdelaali | en parallèle |
| 5 | Confirmer `STAGE_MAP` + commit TMC2 | Mohamed | — |

---

# QUESTIONS

1. Le **décodeur autonome** répond-il à « tester encodeur *et* décodeur » ?
   (Le lot actuel n'appelle que `PccAppEncoder` ; les PSNR viennent de sa
   reconstruction interne.)
2. Les courbes PSNR de l'article sont du **TMC13 (G-PCC)** — la comparaison
   attendue porte bien sur **TMC2** ?
3. Les temps absolus ne sont pas reproductibles — le **classement des séquences**
   convient-il comme critère de validation ?
