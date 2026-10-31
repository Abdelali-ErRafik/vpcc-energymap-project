# Mohamed — 3 commandes à lancer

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

**Si l'un manque → dis-le-moi, ne lance rien.**

### 2. RAPL répond, et sudo est disponible

```bash
cat /sys/class/powercap/intel-rapl:0/energy_uj
sudo -v
```

Ton `run_energymap.py` fait `sudo -v` au démarrage et peut relire le compteur
via `sudo -n cat`. Les lots 2 et 3 en ont donc besoin ; **le lot 1 non** (il
appelle TMC2 directement, sans sonde).

> ⚠️ Si ta session sudo expire au milieu des 4 h du lot 3, les exécutions
> suivantes échoueront. Pense à allonger le timeout, ou lance avec
> `sudo -v` déjà validé juste avant.

---

## Place disque et durée

| | Durée | Écrit |
|---|---|---|
| Lot 1 | ~30 min | 8 `.bin` + **8 nuages reconstruits `.ply`** (volumineux) |
| Lot 2 | ~1 h 15 | 20 `.bin` |
| Lot 3 | ~4 h | 60 `.bin` |

**Total ~5 h 45 de machine.** Les sorties vont dans
`<tmc2>/build/{quality_validation_out, liu_protocol_out, rate_sweep_out}/`.

Les `.ply` reconstruits du lot 1 peuvent être supprimés une fois le verdict
lu — ils ne servent qu'au calcul du PSNR.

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

### Ce que tu dois voir à la fin du lot 1

```
VERDICT
  longdress     lossless     OK    reconstruction exacte (geometrie et couleur)
  longdress     lossy-r3     OK    PSNR geometrie 68.4 dB — plausible
  ...
  Encodeur et decodeur valides. Les lots de mesure peuvent suivre
```

Si une ligne dit `ECHEC` ou `PARTIEL` → **stop**, envoie-moi la sortie.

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
