# Protocole — suivi du 16 novembre 2026

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF
**Machine de mesure : AMD Ryzen 5 5600H (6 cœurs / 12 threads, TDP 35–54 W), Fedora, RAPL package.**

Ce document est écrit comme la section « Experimental setup » du futur
article : questions de recherche, hypothèses posées **avant** de mesurer,
facteurs, analyse, menaces à la validité.

---

## Questions de recherche (consigne du prof)

| | question | état |
|---|---|---|
| **Q1** | Quels paramètres contrôlent l'énergie ? | prouvé pour le *couple* QP — l'isolation par bouton est dans le lot à lancer |
| **Q2** | Comment mesurer l'énergie des étapes courtes (panneau vide) ? | résolu — 2 leviers implémentés, lot de validation à lancer |
| **Q3** | Comment minimiser l'énergie ? | hypothèses posées, lot à lancer |

---

## Q1 — Paramètres de contrôle

### Déjà prouvé (lot du 9/11, aucune mesure en plus)

![figP1](../figures/suivi_09_11/figP1_controle_qp.png)

| paramètre | effet | preuve |
|---|---|---|
| couple QP 32/42 → 16/22 | `attribute_enc` **+52 %**, `geometry_enc` **+40 %** | 24 mesures/point, IC 95 % disjoints |
| occupancyPrecision 4 → 2 | `occupancy_enc` **×3,7** | plat de r1 à r4 (le QP n'y fait rien), saute au seul point où la précision change |
| `patch_generation` | **insensible** au QP (p = 0,198) | courbe plate |

### Caveat assumé → résolu par le lot

Dans l'échelle CTC les deux QP bougent **ensemble** : la preuve porte sur le
couple. Le lot isole donc chaque bouton (r3 fixé, un seul QP bouge, sur toute
l'étendue CTC) :

**H1 (falsifiable) :** `attributeQP` n'agit que sur `attribute_encoding` ;
`geometryQP` n'agit que sur `geometry_encoding` ; aucun des deux ne bouge
`patch_generation`.

---

## Q2 — Le panneau « Énergie non mesurable »

### Diagnostic validé sur nos données

Le plancher de ~0,9 J **n'est pas une limite de RAPL** : c'est le coût de nos
deux sous-processus `sudo cat` (l'énergie est plate de 1 à 250 ms ; les
intervalles sans aucune étape montrent le même plancher). Le compteur est
réservé à root depuis le correctif PLATYPUS — **CVE-2020-12912 pour AMD**,
CVE-2020-8694 pour Intel ; même interface `intel-rapl` sous Linux, déjà
utilisée avec succès par tous les lots de Mohamed (domaine `package-0`).

### Levier 1 — lecture directe + auto-calibration (implémenté)

```bash
# une fois par démarrage :
sudo chmod a+r /sys/class/powercap/intel-rapl*/energy_uj
```

Le harness lit alors le compteur **en direct** (microsecondes), et se
**calibre au démarrage** : il mesure son propre plancher et règle le seuil
dessus (règle 280 ms/J bornée à [20, 250] ms — redonne exactement les 250 ms
historiques pour le plancher 0,904 J du 9/11 : rien ne change
rétroactivement). Chaque ligne garde `sample_interval_s` et `overhead_share` :
la calibration est vérifiable après coup.

> Honnêteté : ce `chmod` relâche la mitigation PLATYPUS jusqu'au redémarrage.
> Acceptable sur une machine de test personnelle ; à écrire dans l'article.

### Levier 2 — accumulation sur 32 frames (implémenté)

TMC2 traite chaque étape sur toutes les frames du groupe : `--frameCount=32`
multiplie chaque fenêtre par 32. Énergie par frame = total ÷ 32.

| étape | ×32 | mesurable |
|---|---|---|
| `patch_packing` 16 ms | ~0,5 s | ✅ même sans chmod |
| `reconstruction` 73 ms | ~2,3 s | ✅ |
| `occupancy_map_gen` 3 ms | ~105 ms | ✅ lecture directe |
| `occupancy_video_gen` 1 ms | ~35 ms | ✅ lecture directe (seuil 20 ms) |

**H2 :** avec les deux leviers, les 7 étapes obtiennent une énergie dont le
coût de mesure (`overhead_share`) reste < 10 %.

---

## Q3 — Minimiser

**H3a — `iterationCountRefineSegmentation` (10 → 5, 2, 0).** La boucle de
raffinement est dans `patch_generation` (34 % de l'énergie avec perte,
insensible au QP). Hypothèse : énergie ↓ quasi linéairement avec les
itérations ; la question ouverte est le coût qualité (ΔPSNR).

**H3b — `nbThread` (1 → 2, 4, 6, 12).** TMC2 est mono-thread par défaut.
Niveaux choisis pour le 5600H : **6 = tous les cœurs physiques, 12 = SMT
complet** — les deux points où le régime change. Moins de temps mais plus de
puissance : l'effet **net** sur les joules (course au repos) est la vraie
question. Le TDP 35–54 W reste loin du plafond de plausibilité (120 W).

**Verdict de minimisation** : pour chaque réglage, *joules économisés* contre
*dB perdus*. Un gain n'est retenu que si ΔPSNR ≈ 0, sinon il rejoint la
courbe de compromis énergie/qualité.

---

## Plan d'expérience (les trois lots)

### Lot A — `run_parameter_sweep.py` (Q1 + Q3, ~5 h 30)

| facteur | niveaux | référence CTC | cible |
|---|---|---|---|
| iterationCountRefineSegmentation | 0, 2, 5 | 10 | H3a |
| nbThread | 2, 4, 6, 12 | 1 | H3b |
| attributeQP (isolé) | 22, 42 | 32 | H1 |
| geometryQP (isolé) | 16, 32 | 24 | H1 |

- 12 configurations × 4 séquences × 3 répétitions = **144 exécutions**
- condition fixe : avec perte r3 ; **une référence unique** partagée par les
  4 balayages (même nuit, même état thermique)
- ordre aléatoire (graine 20261114), préchauffe, refroidissement 120 s,
  secteur branché, PSNR relevé à chaque exécution, plan sauvé après chacune

### Lot B — `run_short_stages.py` (Q2, ~5 h)

12 exécutions de 32 frames (4 séquences × 3 répétitions, r3), frames de
départ 1051/1000/1450/536.

### Analyse (identique pour les deux lots)

- **Appariement par séquence** : effet = variante ÷ référence *de la même
  séquence*. Élimine la variance entre séquences (soldier = 2× longdress) —
  IC ~5× plus serrés qu'en mélangeant.
- IC 95 % de Student sur les répétitions ; **effet + IC publiés**, jamais un
  « p » seul.
- Chaque effet d'énergie est publié avec son ΔPSNR et son Δbpp.

---

## Menaces à la validité (section article, prête)

| menace | traitement |
|---|---|
| dérive thermique | ordre aléatoire + préchauffe + 120 s de refroidissement |
| coût de l'instrument | calibré au démarrage, consigné par ligne (`overhead_share`) |
| débordement compteur | non-problème vérifié sur cette machine : compteur large (> 2³² µJ observés sans boucle) ; la limite « un seul débordement » du code resterait fausse sur un compteur étroit de ~262 J |
| couverture des sondes | 86 % de l'énergie du run (mesuré) ; les parts portent sur la portion instrumentée |
| validité externe | 1 machine (5600H), 1 frame (sauf lot B : 32), 4 séquences — classements et ordres de grandeur, pas valeurs absolues |
| n = 4 séquences | accord de classement par hasard : 1/24 — dit tel quel |

---

## Commandes pour Mohamed

```bash
TMC2=~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2
DATA=~/Desktop/SDA/S3/TraiVideo/Project/datasets

# a chaque demarrage, AVANT de lancer :
sudo chmod a+r /sys/class/powercap/intel-rapl*/energy_uj

# soir 1 (~5 h 30)
nohup python3 harness/run_parameter_sweep.py \
  --tmc2-root $TMC2 --dataset-root $DATA > sweep.log 2>&1 &

# soir 2 (~5 h)
nohup python3 harness/run_short_stages.py \
  --tmc2-root $TMC2 --dataset-root $DATA > short.log 2>&1 &
```

**Vérifier dans le log** : la ligne `[CALIBRATION] lecture directe : ...`.
Si elle dit `sudo cat`, le chmod a été oublié — le lot reste valide mais les
deux étapes les plus courtes resteront vides.

Sorties : `data/parameter_sweep/` et `data/short_stages_32f/`. Rien
d'existant n'est écrasé.

---

## Vérification du code

164 tests (sabotage-vérifiés) : surcharges placées **après** les `--config`
(sinon la CTC les écrase et le lot mesurerait 144 fois la même chose),
lecture directe réellement utilisée, calibration qui ajuste réellement le
seuil, niveaux threads couvrant 6 et 12, QP isolés couvrant l'étendue CTC,
plan sauvé après chaque exécution.
