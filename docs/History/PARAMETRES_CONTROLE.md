# Paramètres de contrôle de l'énergie

**S1 — V-PCC EnergyMap** · G9 · Abdelaali ER-RAFIK, Mohamed MOUSSAAIF

**Demande du prof :** trouver les paramètres qui contrôlent l'énergie, puis
chercher comment la minimiser.

---

## 1. Ce que nos mesures prouvent déjà

![Le QP contrôle l'énergie](../figures/suivi_09_11/figP1_controle_qp.png)

Le lot du 9/11 fait déjà varier un paramètre : le **QP** (quantification),
de 32 à 16 sur les 5 points de débit.

| paramètre | effet mesuré | preuve |
|---|---|---|
| **QP** 32 → 16 | `attribute_encoding` **+52 %**, `geometry_encoding` **+40 %** | 24 mesures/point, IC 95 % disjoints |
| **occupancyPrecision** 4 → 2 | `occupancy_encoding` **×3,7** (165 → 619 ms) | changement CTC au point r5 |
| **mode** sans perte → avec perte | `attribute_encoding` **−54 %** | §4 du suivi du 9/11 |

→ **Réponse à la question 1 : oui, le QP est un paramètre de contrôle.**
Baisser la qualité visée baisse l'énergie des deux encodeurs vidéo.

## 2. La limite — et le prochain levier

**`patch_generation` est insensible au QP** (p = 0,198 — la courbe verte est
plate). Or c'est **34 %** de l'énergie en mode avec perte.

Pour le réduire, il faut d'autres paramètres. Deux candidats, trouvés dans la
configuration TMC2 :

| paramètre | défaut CTC | pourquoi c'est un candidat |
|---|---|---|
| `iterationCountRefineSegmentation` | **10** | la boucle de raffinement tourne 10 fois, dans `patch_generation` — déjà repérée par Mohamed (tâche A6) |
| `nbThread` | **1** | TMC2 est mono-thread ; plus de threads = moins de temps mais plus de puissance — l'effet net sur l'énergie est la vraie question |

## 3. Le lot de mesures à lancer

`harness/run_parameter_sweep.py` — un facteur à la fois, le reste en CTC :

| balayage | valeurs testées |
|---|---|
| `iterationCountRefineSegmentation` | 0, 2, 5 *(réf. 10)* |
| `nbThread` | 2, 4, 6, 12 *(réf. 1 — 5600H : 6 cœurs / 12 threads)* |
| `attributeQP` isolé | 22, 42 *(réf. 32)* |
| `geometryQP` isolé | 16, 32 *(réf. 24)* |

- 12 configurations × 4 séquences × 3 répétitions = **144 exécutions, ~5 h 30**
- condition fixe : avec perte, point r3 (milieu de gamme)
- **PSNR relevé à chaque exécution** : minimiser l'énergie sans surveiller la
  qualité n'aurait aucun sens
- ordre aléatoire (graine 20261114), plan sauvé après chaque exécution

```bash
# Mohamed — voir le plan sans rien lancer :
python3 harness/run_parameter_sweep.py --dry-run

# Lancer (le soir, ~4 h ; --quick = 2 séquences, ~2 h) :
TMC2=~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2
DATA=~/Desktop/SDA/S3/TraiVideo/Project/datasets
nohup python3 harness/run_parameter_sweep.py \
  --tmc2-root $TMC2 --dataset-root $DATA > sweep.log 2>&1 &
tail -f sweep.log
```

Sortie dans `data/parameter_sweep/` — rien d'existant n'est écrasé.

## 4. Comment on répondra à « minimiser »

Pour chaque valeur testée : **énergie économisée** contre **PSNR perdu**.

- Si 2 itérations au lieu de 10 font −X % d'énergie pour −0,0 dB → gain gratuit.
- Si le PSNR chute → le gain a un prix, et on trace la courbe énergie/qualité
  pour choisir le compromis.

C'est la même logique que le QP : on ne publie jamais un gain d'énergie sans
son coût de qualité.
