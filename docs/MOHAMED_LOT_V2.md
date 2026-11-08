# Mohamed — relance du lot énergie (v2)

**Une commande, ~4 h.** Le script est le tien, avec trois correctifs.

---

## La commande

```bash
cd ~/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project

TMC2=~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2
DATA=~/Desktop/SDA/S3/TraiVideo/Project/datasets

python3 harness/run_tmc2_energy_modules_v2.py \
  --tmc2-root $TMC2 --dataset-root $DATA
```

Voir le plan sans rien lancer :

```bash
python3 harness/run_tmc2_energy_modules_v2.py --dry-run
```

> Sortie dans `data/final_energy_mapping_v2/` — **ton lot du 08/11 n'est pas
> écrasé.**

---

## Ton lot du 08/11 est bon — 3 choses à corriger

### 🔴 1. L'énergie des étapes courtes n'est pas mesurable

J'ai calculé la **puissance** impliquée (J ÷ s) sur tes 400 lignes :

| étape | durée | énergie | puissance |
|---|---|---|---|
| `occupancy_video_generation` | 1,0 ms | 0,98 J | **968 W** |
| `occupancy_map_generation` | 3,3 ms | 0,95 J | **287 W** |
| `patch_packing` | 14,0 ms | 0,93 J | **69 W** |
| `point_cloud_reconstruction` | 70 ms | 0,78 J | 11 W |
| `patch_generation` | 13,2 s | 129 J | 9,4 W |
| `attribute_video_encoding_t0` | 19,0 s | 208 J | 11 W |

Un CPU de portable dissipe **15–45 W**. 968 W est impossible — c'est la
latence de lecture RAPL, pas l'énergie de l'étape. Les étapes longues, elles,
tombent à 9–13 W : parfaitement cohérent.

**Tu l'avais déjà anticipé** dans ton docstring :

> *« stage energy is an approximation and includes a small marker/measurement
> delay »*

Le correctif rend ça explicite dans les données : en dessous de **250 ms**,
`stage_energy_j` est laissé **VIDE** et `measurement_status` passe à
`short_interval_unreliable`.

C'est la règle gelée en B1 : **vide = non mesuré, jamais zéro ni une valeur
inventée**. Ton lot du 26/10 le faisait déjà — on remet le garde-fou.

> **Effet sur tes données actuelles** : 176 lignes sur 400 passeraient en
> `short_interval_unreliable`, 224 restent `ok`. Toutes les lignes conservées
> tombent entre **2 et 19 W**.
>
> **Et le résultat principal ne bouge pas** : `attribute_video_encoding_t0`
> 44,0 %, `geometry_video_encoding_d0` 32,4 %, `patch_generation` 21,5 %.
> Les 3 étapes dominantes portent toujours ~98 % de l'énergie.

### 🟡 2. Répétitions en mode avec perte

```
case 1 (sans perte) : 5 répétitions  ✅
case 3 (avec perte) : 1 répétition   ❌
```

Sans répétition, pas d'intervalle de confiance. On ne peut pas dire si le
creux à **r3** sur `loot` et `redandblack` est réel ou du bruit.

Ton script avait déjà l'option — elle était juste à 1. **Le défaut passe à 3.**

### 🟡 3. Couverture

La somme des étapes fait **83 % de l'énergie** du run et **89 % du temps**.
Le reste est hors sondes : lecture des `.ply`, écriture du bitstream, et le
décodage + PSNR de `--computeMetrics`.

Si tu veux monter la couverture, ajoute `--no-metrics` — mais tu perdras les
PSNR. **À toi de voir** : on a déjà la validation qualité (8/8) et les PSNR
de ton lot du 01/11, donc on peut s'en passer ici.

```bash
# variante sans les métriques, couverture plus haute
python3 harness/run_tmc2_energy_modules_v2.py \
  --tmc2-root $TMC2 --dataset-root $DATA --no-metrics
```

---

## Ce qui change exactement dans le code

**Trois modifications, rien d'autre.** Le reste est ton script à l'identique.

| | avant | après |
|---|---|---|
| nouvelle fonction `qualify_stage_energy()` | — | filtre < 250 ms, > 120 W, ≤ 0 J |
| `--case3-repetitions` | `default=1` | `default=3` |
| `--cooldown` | `default=30` | `default=120` |
| `--output-dir` | `paper_experiments` | `final_energy_mapping_v2` |

Le filtre rejette **quatre** cas, pas un seul :

| cas | pourquoi | `measurement_status` |
|---|---|---|
| durée < 250 ms | RAPL ne résout pas l'intervalle | `short_interval_unreliable` |
| puissance > 120 W | physiquement impossible sur un portable | `implausible_power` |
| énergie **négative** | débordement du compteur mal rattrapé | `negative_energy` |
| énergie **exactement 0** | le compteur n'a pas bougé = lecture ratée | `zero_delta_unreliable` |

Les deux derniers viennent d'un audit du 08/11 : `qualify_stage_energy(5000, 0.0)`
rendait `0.0`, et `qualify_stage_energy(5000, -3.0)` rendait `-3.0`. Un 0 J sur
une étape de 5 s n'est pas « gratuit », c'est une mesure ratée — et une énergie
négative n'existe pas.

Le filtre est appelé **à un seul endroit** — dans `make_stage_row()` — donc
les trois chemins d'appel en bénéficient sans duplication.

Le cooldown à 120 s correspond au protocole qu'on s'était fixé ; tu étais à
84 s en pratique, ce qui était déjà bien.

---

## Ce que ça donne

```
80 exécutions   (20 sans perte + 60 avec perte)
ordre randomisé, graine 20261101
120 s de refroidissement
~4 h
```

À lancer le soir. Pour suivre sans bloquer le terminal :

```bash
nohup python3 harness/run_tmc2_energy_modules_v2.py \
  --tmc2-root $TMC2 --dataset-root $DATA > v2.log 2>&1 &

tail -f v2.log
```

---

## Puis pousse

```bash
git add data/final_energy_mapping_v2/ harness/run_tmc2_energy_modules_v2.py
git commit -m "Lot energie v2 : 3 repetitions, filtre RAPL sur etapes courtes"
git push
```

---

## ⚠️ Vérifie d'abord le TMC2

Les sondes doivent être présentes — sinon le script tournerait 4 h pour des
colonnes vides :

```bash
grep -c energyMapProfileStage \
  $TMC2/source/lib/PccLibEncoder/source/PCCEncoder.cpp
```

Doit afficher **15**, pas 0. (Si 0, c'est la copie `mpeg-pcc-tmc2-clean`.)

---

## 🔴 4. Le plancher de mesure (trouvé le 08/11, après audit)

En calculant l'énergie par tranche de durée sur tes 400 lignes :

| durée | n | énergie médiane |
|---|---|---|
| 0–2 ms | 38 | 0,994 J |
| 2–5 ms | 42 | 0,937 J |
| 5–20 ms | 30 | 0,928 J |
| 20–250 ms | 66 | 0,832 J |

L'énergie est **plate** alors que la durée varie ×250. Un coût qui ne
dépend pas de la durée n'est pas le coût de l'étape : c'est le coût de la
**mesure** (les deux `sudo cat` de RAPL, ~0,9 J).

Confirmation : les intervalles où **aucune étape ne tourne** montrent le
même plancher (~0,91 J).

Conséquence : mon seuil à 250 ms écartait les cas criants (968 W) mais
laissait passer ceux où le biais est juste gros :

| étape | énergie | part de plancher |
|---|---|---|
| `occupancy_video_encoding` | 1,01 J | **89 %** |
| `geometry_video_generation` | 1,12 J | **81 %** |
| `attribute_video_generation` | 10,05 J | 9 % |
| `patch_generation` | 129 J | 0,7 % |

Les deux premières étaient marquées `ok`. Leur 3,5 W apparent n'était pas
une étape sobre — c'était la signature du biais. Les étapes réellement
mesurées sont toutes entre **9 et 13 W**.

**Ce qui change dans le script :**
- on chronomètre la **vraie fenêtre** entre les deux lectures RAPL
  (`time.monotonic()`), au lieu de se fier au chrono C++ qui est ~70 ms
  plus court ;
- deux colonnes en plus dans le CSV : `sample_interval_s` et
  `overhead_share`, pour que l'écart soit **vérifiable** et pas caché ;
- une énergie faite à plus de 50 % de plancher est laissée **VIDE**
  (`overhead_dominated`).

> **Ton résultat principal ne bouge pas** : video_encoding 72,7 %,
> patch_generation 24,8 %. Ce sont les petites étapes qui étaient fausses.

---

## Corrigé aussi : le bug `soldier` (3 autres scripts)

Tes journaux du 01/11 avaient raison :

```
data/paper_experiments_full/logs_decoder/V007_decoder.log:132
Error: can't open .../soldier/Ply/soldier_vox10_690.ply
```

`soldier` est la **seule** séquence dont les fichiers sont numérotés sur
4 chiffres (`soldier_vox10_0690.ply`) ; les trois autres non
(`loot_vox10_1200.ply`). J'avais codé `%i` partout.

Je l'avais corrigé dans `run_decoder_validation.py` fin octobre, mais le même
bug restait dans **3 scripts** : `run_liu_protocol.py`, `run_rate_sweep.py` et
`run_quality_validation.py`. Corrigé dans les trois, et verrouillé par
`tests/test_chemins_ply.py` pour qu'il ne revienne pas.

> Ça ne change rien à la commande ci-dessus — mais si tu relances un jour
> `run_rate_sweep.py`, soldier ne plantera plus après des heures de calcul.

---

## Questions toujours ouvertes

1. **Commit TMC2 `7e79331a`** — absent des 56 tags officiels MPEG, alors que
   le contrat épingle `d47e6ce8`. Posée le 18/10.
2. **Table `STAGE_MAP`** (`scripts/convert_mohamed_format.py`) — à relire et
   confirmer.

Merci !
