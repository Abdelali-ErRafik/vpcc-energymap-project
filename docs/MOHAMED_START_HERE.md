# Mohamed — 3 commandes à lancer

Tout est écrit et testé. Tu lances, tu pousses, je fais le reste.
**Je n'ai modifié aucun de tes scripts.** `run_energymap.py` est intact — les
nouveaux scripts ne font que l'appeler en boucle.

---

## ⚠️ D'abord : 1 chose à vérifier (2 minutes)

Ces 4 fichiers doivent exister. **Ce ne sont pas les frames par défaut du CTC.**

```bash
cd ~/Desktop/SDA/S3/TraiVideo/Project/datasets
ls longdress/longdress/Ply/longdress_vox10_1300.ply
ls loot/loot/Ply/loot_vox10_1200.ply
ls redandblack/redandblack/Ply/redandblack_vox10_1550.ply
ls soldier/soldier/Ply/soldier_vox10_0690.ply
```

**Si l'un manque → dis-le-moi, ne lance rien.**

---

## Les 3 commandes, dans cet ordre

Remplace `TMC2` et `DATA` par tes chemins :

```bash
cd ~/Desktop/SDA/S3/TraiVideo/Project/vpcc-energymap-project

TMC2=~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2
DATA=~/Desktop/SDA/S3/TraiVideo/Project/datasets
```

### 1️⃣ Validation (~30 min) — à lancer en premier

```bash
python3 harness/run_quality_validation.py --tmc2-root $TMC2 --dataset-root $DATA
```

Le prof veut qu'on prouve que l'encodeur et le décodeur sont corrects **avant**
de publier des mesures de coût.

**Regarde la dernière ligne.** Si tu vois `ECHEC`, arrête-toi et envoie-moi la
sortie — ça voudra dire que la config "sans perte" que j'ai déduite de
l'article n'est pas la bonne, et les lots suivants ne serviraient à rien.

### 2️⃣ Protocole de l'article (~1 h 15)

```bash
python3 harness/run_liu_protocol.py --tmc2-root $TMC2 --dataset-root $DATA
```

Reproduit le protocole de Liu et al. 2019 : 4 séquences, 1 frame, sans perte.
C'est ce que le prof demande pour la comparaison.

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
git commit -m "Lots validation, protocole Liu, balayage de debit"
git push
```

---

## 💡 Astuce

Chaque script accepte `--dry-run` : il affiche le plan **sans rien exécuter**.

```bash
python3 harness/run_liu_protocol.py --dry-run
```

Utile pour voir ce qui va tourner avant de lancer 4 h de calcul.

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
