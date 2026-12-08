# Guide — lancer le lot « protocole Liu et al. 2019 »

> 📄 **Version courte : [`MOHAMED_START_HERE.md`](MOHAMED_START_HERE.md)** — les 3 commandes en une page.
> Ce document-ci donne le détail et les justifications.

**Pour Mohamed.** Sur Fedora. Environ 1 h 15 de machine, presque rien à surveiller.

> ⚠️ C'est le **LOT 2**. Lancer d'abord la validation encodeur/décodeur
> (`harness/run_quality_validation.py`, ~30 min) : le professeur demande de prouver
> que l'encodeur et le décodeur sont corrects avant toute mesure de coût. Si ce
> portail échoue, ce lot-ci ne sert à rien.

---

## Pourquoi ce lot

Le professeur nous demande de comparer nos résultats à l'article de référence.

**Liu et al. 2019** (IEEE TBC, arXiv:1912.09674) est le **seul** article vérifié qui publie
des temps d'encodage TMC2 mesurés — et il utilise exactement nos quatre séquences. Pour nous
y comparer, il faut reproduire *leur* protocole, qui n'est pas celui de notre lot principal :

| | Liu et al. 2019 | Notre lot actuel |
|---|---|---|
| Frames | **1 par séquence** | 20 |
| Mode | **sans perte** (géométrie + couleur) | CTC R3 (avec perte) |
| Séquences | **4** | longdress seule |
| Version | TMC2 V5 (2019) | v25 |
| Machine | i7-8700K, Windows 10 | la tienne, Fedora |

Les numéros de frames viennent des noms de lignes de leur tableau : `Longdress_vox10_1300`,
`Loot_vox10_1200`, `Redandblack_vox10_1550`, `Soldier_vox10_0690`. Ils encodent **une seule
frame**, pas 300.

> ### ⚠️ On ne cherche PAS à retrouver leurs chiffres
>
> Deux écarts sont irréductibles : la version de TMC2 et la machine. Les valeurs absolues
> ne coïncideront pas, et c'est normal.
>
> Ce qui est reproductible, c'est le **protocole**, et surtout le **classement** des
> séquences entre elles :
>
> ```
> soldier (219,9 s) > longdress (177,9) > redandblack (161,1) ≈ loot (159,7)
> ```
>
> Un classement ne dépend ni du CPU ni de la version du logiciel. Si on le retrouve, c'est
> une convergence réelle. Si on ne le retrouve pas, c'est un résultat à expliquer — les deux
> sont publiables.

---

## Ce qui ne change pas

**Rien dans ton code.** `harness/run_energymap.py` reste tel quel — c'est toujours lui qui
lit RAPL et les sondes. Le nouveau script ne fait qu'**ordonnancer** des appels vers le tien.

Un seul endroit où la mesure existe, et c'est le tien.

---

## Avant de lancer — 4 vérifications

### 1. Les frames nécessaires existent

Le protocole demande des frames précises, différentes des débuts CTC habituels :

```bash
cd <ton-dossier-datasets>
ls longdress/longdress/Ply/longdress_vox10_1300.ply
ls loot/loot/Ply/loot_vox10_1200.ply
ls redandblack/redandblack/Ply/redandblack_vox10_1550.ply
ls soldier/soldier/Ply/soldier_vox10_0690.ply
```

**Si l'une manque, dis-le-moi avant de lancer** — on adaptera le plan plutôt que de laisser
l'exécution échouer au milieu.

### 2. Les configurations sans perte sont présentes

```bash
cd <ton-tmc2>
ls cfg/condition/ctc-all-intra-lossless-geometry-attribute.cfg
ls cfg/rate/ctc-r5-lossless.cfg
```

Vérifié de mon côté : elles existent bien dans le dépôt.

### 3. RAPL répond

```bash
cat /sys/class/powercap/intel-rapl:0/energy_uj
```

### 4. Regarder le plan sans rien lancer

```bash
cd <ton-projet>/vpcc-energymap-project
python3 harness/run_liu_protocol.py --dry-run
```

Ça affiche l'ordre d'exécution et écrit `data/run_plan_liu.csv`. **Aucun encodage n'est
lancé.** Lis la sortie avant de continuer.

---

## Lancer

```bash
python3 harness/run_liu_protocol.py \
  --tmc2-root    /chemin/vers/mpeg-pcc-tmc2 \
  --dataset-root /chemin/vers/datasets
```

Chez toi, d'après tes exécutions précédentes, ce sera probablement :

```bash
python3 harness/run_liu_protocol.py \
  --tmc2-root    ~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2 \
  --dataset-root ~/Desktop/SDA/S3/TraiVideo/Project/datasets
```

Le script attend **5 secondes** avant de démarrer — `Ctrl+C` pour annuler.

### Ce qu'il fait

```
20 exécutions   (4 séquences × 5 répétitions)
+ 1 préchauffe  (jetée)
ordre randomisé, graine 20261031
120 s de refroidissement entre chaque
```

Durée : **~1 h 15**, dont une bonne partie en attente de refroidissement.

### Pourquoi la préchauffe et le refroidissement

- **Préchauffe jetée** : la première exécution d'une session part d'un CPU froid et tourne
  plus vite. On la lance, on jette le résultat, les 20 mesures partent du même état.
- **120 s entre exécutions** : sans ça, un CPU qui chauffe ralentit progressivement, et la
  dérive thermique se confond avec un effet de séquence.

> Sur le lot du 26/10, il n'y avait **aucun refroidissement** (~0,1 s). Sans conséquence
> visible, parce qu'il n'y avait qu'une seule configuration — rien à confondre. Ici, avec
> 4 séquences qui alternent, le refroidissement devient nécessaire.

### Si ça s'interrompt

Les échecs sont **consignés dans le plan, jamais supprimés**. Pour reprendre une partie :

```bash
python3 harness/run_liu_protocol.py \
  --sequences soldier loot \
  --tmc2-root ... --dataset-root ...
```

---

## Après : m'envoyer le résultat

Un seul fichier :

```
data/incoming/energymap_runs_liu.csv
```

Plus `data/run_plan_liu.csv` (qui porte le statut de chaque exécution).

```bash
git add data/incoming/energymap_runs_liu.csv data/run_plan_liu.csv
git commit -m "Lot protocole Liu 2019 : 4 sequences, 1 frame, sans perte"
git push
```

Je m'occupe du reste : conversion au format du contrat, validation, comparaison.

---

## Ce qui se passe de mon côté ensuite

```bash
python scripts/convert_mohamed_format.py     # vers le format gelé en B1
python analysis/validate.py                  # les 9 contrôles
python analysis/compare_liu2019.py           # la comparaison
```

Le script de comparaison produit trois choses :

1. **Contrôle de plausibilité** — même ordre de grandeur que Liu ?
2. **Classement des séquences** — le vrai test, avec corrélation de Spearman
3. **Ce que la comparaison ne permet pas** — Liu publie un temps *total*, pas par étape

---

## Deux questions en attente, sans rapport avec ce lot

Toujours ouvertes depuis le 18/10 — pas bloquantes pour lancer, mais à régler avant le rapport :

1. **Le commit TMC2 `7e79331a`** n'apparaît dans aucun des 56 tags du dépôt officiel MPEG,
   alors que notre contrat épingle `d47e6ce8` (= release-v25.0). D'où vient-il ? Ton fork
   contient-il bien `d47e6ce8` ?

2. **La table de correspondance** entre tes 19 sous-étapes et les 7 étapes du contrat
   (`scripts/convert_mohamed_format.py`, `STAGE_MAP`) : peux-tu la relire et confirmer ?
   Tout le reste en dépend.

Détail dans [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md).

---

## Résumé — 3 commandes

```bash
# 1. voir le plan, sans rien lancer
python3 harness/run_liu_protocol.py --dry-run

# 2. lancer (~1 h 15)
python3 harness/run_liu_protocol.py \
  --tmc2-root ~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2 \
  --dataset-root ~/Desktop/SDA/S3/TraiVideo/Project/datasets

# 3. pousser
git add data/incoming/energymap_runs_liu.csv data/run_plan_liu.csv && \
git commit -m "Lot protocole Liu 2019" && git push
```
