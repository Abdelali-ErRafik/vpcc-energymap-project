# Mohamed — ce qu'il reste à lancer

> ## 🎯 Tes deux lots du 01/11 — et un résultat majeur
>
> `3afe14e` (validation) puis `6a2fab1` (énergie RAPL + temps CPU) :
> **80 exécutions, 80/80 réussies.** Merci.
>
> ### Le classement de Liu est reproduit EXACTEMENT
>
> ```
> Liu  : soldier > longdress > redandblack > loot
> Toi  : soldier > longdress > redandblack > loot      Spearman ρ = 1,000
> ```
>
> C'était le test annoncé comme décisif : les valeurs absolues ne sont pas
> comparables (v25 contre V5, autre machine), mais un **classement** ne dépend
> ni du CPU ni de la version. **Il passe parfaitement.**
>
> Et tes débits tombent à **3–10 %** des valeurs publiées :
>
> | séquence | toi | Liu | écart |
> |---|---|---|---|
> | loot | 9,64 | 9,30 | +4 % |
> | soldier | 10,80 | 10,45 | +3 % |
> | longdress | 13,83 | 15,20 | −9 % |
> | redandblack | 11,98 | 13,25 | −10 % |
>
> Rapport de temps très stable : **2,7 à 3,0× plus rapide**.
> Énergie : 703 à 887 J sans perte, et elle croît bien avec le débit
> (r1 482 J → r5 572 J) — l'hypothèse du lot 3, déjà visible.
>
> **Mon erreur, au passage :** j'attendais un PSNR *infini* en lossless. C'est
> faux — le codec vidéo est bien sans perte (tes logs HM le disent :
> `Sequence_level_lossless coding`), mais la projection 3D→2D puis la
> reconstruction laissent une erreur résiduelle. Tes 76–78 dB sont **normaux**.
> Tu as eu raison de garder les valeurs finies ; j'ai recalibré mon script.
>
> ### Ce qui manque encore
>
> Ton énergie est au niveau de l'**exécution entière** — aucune colonne par
> étape. Or la répartition par étape est le cœur du sujet S1.
>
> D'où les lots ci-dessous, qui passent par `run_energymap.py` et le TMC2
> **instrumenté**.

Tout est écrit et testé. Tu lances, tu pousses, je fais le reste.
**Je n'ai modifié aucun de tes scripts.** `run_energymap.py` est intact — les
nouveaux scripts ne font que l'appeler en boucle.

---

## ⚠️ D'abord : 2 choses à vérifier (2 minutes)

### 1. Les 4 frames existent

**Ce ne sont pas les frames par défaut du CTC** (qui commencent à 1051, 1000,
1450, 536) :

```bash
cd ~/Desktop/SDA/S3/TraiVideo/Project/datasets
ls longdress/longdress/Ply/longdress_vox10_1300.ply
ls loot/loot/Ply/loot_vox10_1200.ply
ls redandblack/redandblack/Ply/redandblack_vox10_1550.ply
ls soldier/soldier/Ply/soldier_vox10_0690.ply
```

**Si l'un manque → dis-le-moi avant de lancer les lots 2 et 3.**

*(Tu les as forcément, puisque ton lot du 01/11 les a encodées — c'est juste
une vérification qu'ils n'ont pas été déplacés depuis.)*

### 2. RAPL répond, et sudo est disponible

```bash
cat /sys/class/powercap/intel-rapl:0/energy_uj
sudo -v
```

Ton `run_energymap.py` fait `sudo -v` au démarrage et peut relire le compteur
via `sudo -n cat`. **Seuls les lots 2 et 3 en ont besoin** — le lot 1bis
(décodeur) appelle TMC2 directement, sans sonde ni RAPL.

> ⚠️ Si ta session sudo expire au milieu des 4 h du lot 3, les exécutions
> suivantes échoueront. Pense à allonger le timeout, ou lance avec
> `sudo -v` déjà validé juste avant.

---

## Place disque et durée

| | Durée | Écrit |
|---|---|---|
| ~~Lot 1~~ validation encodeur | ✅ fait | — |
| **1bis** décodeur autonome | **~15 min** | 8 `.ply` reconstruits (supprimables après) |
| **2** protocole Liu | **~1 h 15** | 20 `.bin` |
| **3** courbes coût/débit | **~4 h** | 60 `.bin` |

**Total ~5 h 30 de machine**, dont ~2 h de refroidissement.

Sorties dans `<tmc2>/build/{decoder_validation_out, liu_protocol_out,
rate_sweep_out}/`.

---

## Les commandes

> ### 🚨 Le piège à éviter : tu as deux TMC2 sur ta machine
>
> | copie | sondes | à utiliser pour |
> |---|---|---|
> | `mpeg-pcc-tmc2` | **15 sondes** `energyMapProfileStage` | **les lots 2 et 3** |
> | `mpeg-pcc-tmc2-clean` | aucune | ton lot de validation (déjà fait) |
>
> Les lots 2 et 3 servent à mesurer **l'énergie et le temps par étape**. Avec
> la copie `-clean`, aucune sonde n'émettrait quoi que ce soit : les scripts
> tourneraient 5 h et produiraient des colonnes vides.
>
> **→ Toujours `--tmc2-root` sur `mpeg-pcc-tmc2` (sans `-clean`).**

Remplace `TMC2` et `DATA` par tes chemins :

```bash
cd ~/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project

# ATTENTION : la copie INSTRUMENTEE, pas mpeg-pcc-tmc2-clean
TMC2=~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2
DATA=~/Desktop/SDA/S3/TraiVideo/Project/datasets

# verification en une ligne : doit afficher 15, pas 0
grep -c energyMapProfileStage \
  $TMC2/source/lib/PccLibEncoder/source/PCCEncoder.cpp
```

### ~~1️⃣ Validation~~ — ✅ déjà fait (ton commit `3afe14e`)

Rien à relancer. Ton `run_tmc2_paper_experiments.py` a fait le travail, et
mieux que prévu : tu as couvert les 5 points de débit en plus.

*(`harness/run_quality_validation.py` existe toujours, recalibré sur tes
mesures — utile seulement s'il faut revérifier après un changement de config.)*

### 1️⃣bis Décodeur autonome (~15 min) ← **commence par ça**

```bash
python3 harness/run_decoder_validation.py --tmc2-root $TMC2 --dataset-root $DATA
```

Ton lot n'appelle **que `PccAppEncoder`** — vérifié sur les 40 logs, aucune
trace de `PccAppDecoder`. Tu obtiens quand même des PSNR parce que l'encodeur
reconstruit le nuage en interne avec `--computeMetrics=1`.

C'est une vraie validation, mais partielle :

| | prouvé ? |
|---|---|
| l'encodeur produit un bitstream, et **sa propre** reconstruction est fidèle | ✅ |
| un décodeur **indépendant** sait relire ce bitstream | ❌ |

Le prof a demandé de tester encodeur **et** décodeur. Ce script relit 8 de tes
bitstreams (un par cas × séquence) avec `PccAppDecoder`, qui ne sait rien de
l'encodage, et compare les PSNR obtenus aux tiens. Ils doivent coïncider.

**~15 min, aucun ré-encodage** — il réutilise les `.bin` que tu as déjà.

> ⚠️ Les `.bin` sont gitignorés : ils doivent encore exister dans
> `data/paper_experiments/bitstreams/` sur ta machine. Si tu les as
> supprimés, dis-le-moi.

Celui-ci peut tourner sur `mpeg-pcc-tmc2-clean` **ou** sur la copie
instrumentée : il ne mesure ni temps ni énergie, juste la conformité.

### 2️⃣ Protocole de l'article (~1 h 15)

```bash
python3 harness/run_liu_protocol.py --tmc2-root $TMC2 --dataset-root $DATA
```

Reproduit le protocole de Liu et al. 2019 : 4 séquences, 1 frame, sans perte.

**Pourquoi relancer alors que tu mesures déjà l'énergie ?** Parce que ton lot
passe par TMC2 **non instrumenté** (`mpeg-pcc-tmc2-clean`), donc sans les
sondes. Tu obtiens un total par exécution, pas la répartition :

| | ton lot (`6a2fab1`) | lot 2 |
|---|---|---|
| bitrate + PSNR | ✅ | — |
| énergie RAPL | ✅ **globale** | ✅ **par étape** |
| temps | ✅ global, inclut décodage + PSNR | ✅ **par étape**, encodage pur |

C'est toute la différence : savoir qu'une exécution coûte 720 J ne dit pas
**où** partent ces joules. Le sujet S1 demande la répartition.

Tu as bien fait 5 répétitions en lossless (1 seule par point de débit en
lossy) — mais sans cooldown entre les exécutions. Le lot 2 ajoute 120 s
d'attente, pour que la dérive thermique ne se confonde pas avec un effet de
séquence.

### 3️⃣ Courbes coût/débit (~4 h — lance-le le soir)

```bash
python3 harness/run_rate_sweep.py --tmc2-root $TMC2 --dataset-root $DATA
```

60 encodages aux 5 points de débit. Donne les courbes "temps vs bitrate" et
"énergie vs bitrate".

---

## Puis pousse

```bash
git add data/incoming/ data/run_plan_*.csv
git add data/paper_experiments/decoder_validation.csv
git add data/paper_experiments/logs_decoder/
git commit -m "Validation decodeur, protocole Liu, balayage de debit"
git push
```

---

## 💡 Astuces

### Voir le plan sans rien lancer

```bash
python3 harness/run_liu_protocol.py --dry-run
```

Chaque script accepte `--dry-run`. Utile avant de lancer 4 h de calcul.

### Lancer en arrière-plan (lot 3 surtout)

```bash
nohup python3 harness/run_rate_sweep.py \
  --tmc2-root $TMC2 --dataset-root $DATA > sweep.log 2>&1 &

tail -f sweep.log      # suivre l'avancement
```

Comme ça, fermer le terminal n'interrompt pas les 4 h.

### Si ça plante au milieu

**Rien n'est perdu** : les mesures s'ajoutent au CSV au fur et à mesure
(mode append), et le plan garde le statut de chaque exécution.

Pour reprendre une partie seulement :

```bash
# relancer 2 sequences
python3 harness/run_liu_protocol.py --sequences soldier loot \
  --tmc2-root $TMC2 --dataset-root $DATA

# lot 3 reduit si trop long : 2 repetitions au lieu de 3
python3 harness/run_rate_sweep.py --repetitions 2 \
  --tmc2-root $TMC2 --dataset-root $DATA
```

Les échecs sont **consignés, jamais supprimés** — envoie-moi le fichier même
s'il est incomplet, je saurai quoi en faire.

### Ce que tu dois voir à la fin du lot 1bis

```
VERDICT
  V001   longdress     OK                 PSNR decodeur 68.42 dB = encodeur...
  V003   redandblack   OK                 PSNR decodeur 75.96 dB = encodeur...
  ...
  Decodeur autonome valide : tous les bitstreams sont
  relisibles par un programme independant, et les PSNR
  concordent avec ceux annonces par l'encodeur.

  Encodeur ET decodeur sont donc verifies.
```

Si une ligne dit `DIVERGENCE`, `ECHEC_DECODAGE` ou `BITSTREAM_ABSENT` →
**stop**, envoie-moi la sortie.

---

# 3 choses à me confirmer

Pas bloquantes pour lancer, mais nécessaires avant le rapport.

### 1. J'ai corrigé un bug dans le harness — peux-tu relire ?

3 de tes sondes étaient **mesurées puis jetées en silence** :

```
aux_geometry_tile_placement
aux_geometry_video_generation
aux_geometry_video_encoding
```

Tu les avais bien écrites dans `PCCEncoder.cpp`, mais elles manquaient dans la
liste `STAGES` de `run_energymap.py`. Le parseur les ignorait sans rien dire.

Aucun effet jusqu'ici (elles sont muettes en mode avec perte), **mais elles
vont probablement s'activer en sans perte** — donc au lot 2.

Je les ai rattachées comme ceci, **à confirmer** :

| sonde | → étape du contrat |
|---|---|
| `aux_geometry_tile_placement` | `packing` |
| `aux_geometry_video_generation` | `geometry_image` |
| `aux_geometry_video_encoding` | `video_encoding` |

*Vérifié : ton lot du 26/10 donne exactement les mêmes valeurs qu'avant.*

### 2. 3 colonnes ajoutées pour le lot 3

Les courbes ont besoin d'un axe X. J'ai ajouté à `run_metadata.csv` :
`bitstream_bytes`, `input_points`, `total_rate_bpp`.

Elles sont **optionnelles** (tes anciens fichiers restent valides) et dans les
**métadonnées**, pas par étape — un bitstream est produit par l'exécution
entière, l'attribuer à une étape serait inventer une donnée.

### 3. Les 2 vieilles questions du 18/10

- Le commit TMC2 `7e79331a` n'est dans aucun des 56 tags du dépôt MPEG
  officiel, alors que notre contrat épingle `d47e6ce8`. D'où vient-il ?
- La table `STAGE_MAP` dans `scripts/convert_mohamed_format.py` : peux-tu la
  relire ? Toute mon analyse en dépend.

---

# 🎁 Bonus (optionnel) — le détail de patch_generation

`patch_generation` fait **24,7 % du temps** et n'a qu'une seule sonde : c'est un
bloc opaque de 160 s.

Or `PCCPatchSegmenter.cpp` affiche **déjà** six marqueurs, un par sous-étape :

```
ligne  81   "Converting points to voxels..."
ligne  88   "Computing normals for original point cloud..."
ligne 110   "Computing initial segmentation..."
ligne 121   "Refining segmentation (grid-based)..."
ligne 135   "Applying voxels' data to points..."
ligne 141   "Patch segmentation..."
```

Avec ton wrapper `energyMapProfileStage()`, c'est six blocs à entourer. On
saurait enfin où partent ces 160 s — et ça permettrait de démontrer par la
mesure le piège `iterationCountRefineSegmentation` (facteur 5× entre séquences).

Pas urgent, mais ce serait le détail le plus intéressant du rapport.

---

## Si tu veux les détails

| Document | Contenu |
|---|---|
| [`GUIDE_MOHAMED_PROTOCOLE_LIU.md`](GUIDE_MOHAMED_PROTOCOLE_LIU.md) | le lot 2 en détail, pourquoi ces frames |
| [`GUIDE_MOHAMED_COURBES_DEBIT.md`](GUIDE_MOHAMED_COURBES_DEBIT.md) | le lot 3, les colonnes de bitrate |
| [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md) | les questions ouvertes |

Merci !
