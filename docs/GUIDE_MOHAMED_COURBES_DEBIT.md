# Guide — lot « courbes coût-débit »

> 📄 **Version courte : [`MOHAMED_START_HERE.md`](MOHAMED_START_HERE.md)** — les 3 commandes en une page.
> Ce document-ci donne le détail et les justifications.

**Pour Mohamed.** Sur Fedora. **~4 h de machine**, presque rien à surveiller.

> ⚠️ C'est le **LOT 3**, le dernier. À lancer après :
> 1. la validation encodeur/décodeur (`run_quality_validation.py`, ~30 min)
> 2. le protocole Liu ([`GUIDE_MOHAMED_PROTOCOLE_LIU.md`](GUIDE_MOHAMED_PROTOCOLE_LIU.md), ~1 h 15)

---

## Pourquoi ce lot

Les articles de référence tracent des courbes **débit-distorsion** : bitrate en X, PSNR en Y.
Elles répondent à *« quelle qualité pour quelle taille ? »*.

Ce lot trace la même forme de courbe, mais avec le **coût** en Y :

```
     temps (s)                         energie (J)
        |          /                      |          /
        |        /                        |        /
        |      /                          |      /
        +----------- bitrate (bpp)        +----------- bitrate (bpp)
```

Soit : *« quand on augmente la qualité, qu'est-ce que ça coûte ? »*

Et surtout **une courbe par étape**. L'hypothèse à tester :

| Étape | Attendu | Pourquoi |
|---|---|---|
| `video_encoding` | **croît** avec le débit | plus de données à compresser, QP plus bas |
| `patch_generation` | **plat** | la segmentation travaille sur la géométrie d'entrée, elle ignore le QP |

**Si les deux courbes se croisent, le goulot d'étranglement change selon le point de
fonctionnement.** C'est un résultat exploitable — et aucun article que nous avons vérifié ne
le publie.

---

## Ce qui change dans le contrat

Pour avoir un axe X, il faut le **bitrate**, absent du schéma gelé en B1. Trois colonnes
**optionnelles** sont ajoutées à `run_metadata.csv` :

| Colonne | Contenu | Origine |
|---|---|---|
| `bitstream_bytes` | taille du `.bin` produit | **mesurée** |
| `input_points` | nb de points du nuage source | lu dans l'en-tête PLY |
| `total_rate_bpp` | `bitstream_bytes × 8 / input_points` | dérivée |

**Trois décisions, à valider avec toi :**

1. **Dans les métadonnées, pas dans les mesures par étape.** Un bitstream V-PCC est produit
   par l'exécution entière. L'attribuer à une étape serait inventer une donnée — la même
   faute que `energy_j = 0`.
2. **Optionnelles.** Les lots déjà mesurés ne les portent pas, et leur absence ne doit
   invalider aucun fichier existant. Vérifié : les 56 tests passent, le validateur accepte
   toujours tes mesures du 26/10.
3. **`total_rate_bpp` reste VIDE** si le nombre de points n'a pas pu être lu. Jamais zéro,
   jamais estimé. Les deux colonnes sources sont conservées pour pouvoir recalculer si le
   compte de points est corrigé plus tard.

Si l'une de ces trois décisions te semble fausse, **dis-le avant de lancer** : le contrat se
discute, il ne se modifie pas unilatéralement.

---

## Avant de lancer — 2 vérifications

### 1. Les 5 configs de débit existent

```bash
cd <ton-tmc2>
ls cfg/rate/ctc-r1.cfg cfg/rate/ctc-r2.cfg cfg/rate/ctc-r3.cfg \
   cfg/rate/ctc-r4.cfg cfg/rate/ctc-r5.cfg
```

Vérifié de mon côté : elles sont bien dans le dépôt.

### 2. Regarder le plan sans rien lancer

```bash
cd <ton-projet>/vpcc-energymap-project
python3 harness/run_rate_sweep.py --dry-run
```

Attendu :

```
sequences    : longdress, loot, redandblack, soldier
debits       : ctc-r1, ctc-r2, ctc-r3, ctc-r4, ctc-r5
executions   : 60
Alternances de debit    : 49 (ordre groupe = 4)
Alternances de sequence : 47 (ordre groupe = 3)
  OK : debits et sequences alternent.
```

---

## Lancer

```bash
python3 harness/run_rate_sweep.py \
  --tmc2-root    ~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2 \
  --dataset-root ~/Desktop/SDA/S3/TraiVideo/Project/datasets
```

```
4 sequences x 5 debits x 3 repetitions = 60 executions
+ 1 prechauffe (jetee)
ordre randomise, graine 20261101
120 s de refroidissement entre chaque
```

**Durée : ~4 h**, dont 2 h de refroidissement. À lancer le soir.

### Pourquoi l'ordre est mélangé sur le lot entier

Si on faisait « tous les r1, puis tous les r2… », le CPU chaufferait progressivement et la
dérive thermique se confondrait **exactement avec l'effet du débit** — c'est-à-dire avec ce
qu'on veut mesurer. Le mélange porte donc sur les 60 exécutions d'un coup.

### Si c'est trop long

Un sous-ensemble reste exploitable :

```bash
# 2 sequences seulement : 30 executions, ~2 h
python3 harness/run_rate_sweep.py --sequences longdress soldier \
  --tmc2-root ... --dataset-root ...

# 2 repetitions au lieu de 3 : 40 executions, ~2 h 40
python3 harness/run_rate_sweep.py --repetitions 2 \
  --tmc2-root ... --dataset-root ...
```

> ⚠️ **Ne pas descendre sous 3 points de débit** : avec 2 points on trace une droite, et on
> ne peut rien dire de la forme de la courbe.

---

## Après : m'envoyer

```bash
git add data/incoming/energymap_runs_sweep.csv data/run_plan_sweep.csv
git commit -m "Lot balayage de debit : 4 sequences x 5 debits x 3 repetitions"
git push
```

`run_plan_sweep.csv` porte le **bitrate de chaque exécution** — c'est lui qui donne l'axe X.

---

## Ce que je produis ensuite

```bash
python analysis/fig_rate_cost.py                      # temps
python analysis/fig_rate_cost.py --metric energy_j    # energie
```

Deux figures par métrique :

- **fig5** — une sous-figure par séquence, une courbe par étape (disposition en grille,
  comme les figures débit-distorsion des articles)
- **fig6** — coût total par séquence, la plus proche visuellement de leurs courbes

Plus un tableau de tendance qui répond directement à l'hypothèse :

```
etape                  r median   variation                        lecture
patch_generation         -0.059        1.7%    PLAT (independant du debit)
video_encoding            0.999      205.9%            croit avec le debit
```

---

## Rappel — deux questions toujours ouvertes

Sans rapport avec ce lot, mais à régler avant le rapport :

1. **Le commit TMC2 `7e79331a`** n'apparaît dans aucun des 56 tags du dépôt officiel MPEG,
   alors que le contrat épingle `d47e6ce8` (= release-v25.0). D'où vient-il ?
2. **La table de correspondance** `STAGE_MAP` (19 sous-étapes → 7 étapes du contrat), dans
   `scripts/convert_mohamed_format.py` : peux-tu la relire et confirmer ? Tout le reste en
   dépend.

Détail dans [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md).

---

## Résumé — les trois lots

```bash
# LOT 1 — validation encodeur/decodeur (~30 min) — LE PORTAIL
python3 harness/run_quality_validation.py --tmc2-root ... --dataset-root ...

# LOT 2 — protocole Liu (~1 h 15)
python3 harness/run_liu_protocol.py --dry-run
python3 harness/run_liu_protocol.py --tmc2-root ... --dataset-root ...

# LOT 3 — courbes cout-debit (~4 h)
python3 harness/run_rate_sweep.py --dry-run
python3 harness/run_rate_sweep.py --tmc2-root ... --dataset-root ...

git add data/incoming/ data/run_plan_*.csv && git commit -m "..." && git push
```
