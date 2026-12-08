# Schéma CSV — validé

> **Note du 24/10** : la ligne d'exemple `W014,windows,...` ci-dessous date d'avant l'abandon
> de la comparaison 2-plateformes. Conservée telle quelle, c'est une trace historique de la
> décision du 15/10 — voir [`DATA_SCHEMA.md`](DATA_SCHEMA.md) pour le schéma à jour (une seule
> plateforme, `fedora`).

> ## ✅ Contrat gelé — 15 octobre 2026
>
> **Mohamed a accepté les trois divergences sans réserve.** Le schéma décrit dans
> [`DATA_SCHEMA.md`](DATA_SCHEMA.md) est désormais le contrat de référence entre
> l'instrumentation (Mohamed) et l'analyse (Abdelaali).
>
> Aucune modification n'a été nécessaire : les trois propositions sont retenues telles quelles.
>
> **Toute évolution ultérieure du schéma se discute avant d'être commitée**, et met à jour
> `DATA_SCHEMA.md` et `analysis/schema.py` ensemble, dans le même commit.
>
> *Ce document conserve les trois divergences et leur résolution — c'est la trace de la décision.*

---

## Le schéma proposé

### `data/raw/stage_measurements.csv`

```csv
run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain
R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg
R001,fedora,0,packing,1876.2,1901.4,24.1,pkg
W014,windows,0,patch_generation,98221.7,372118.3,,
```

### `data/raw/run_metadata.csv`

```csv
run_id,platform,sequence,config_id,frame_count,gof_size,threads,repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes
R001,fedora,loot,ctc-r3-ai,16,32,4,1,7,20261013,d47e6ce8,gcc-14.2,i7-XXXX,Fedora 44,yes,
```

Détail complet : [`DATA_SCHEMA.md`](DATA_SCHEMA.md)

---

## Divergence 1 — `gof_id` au lieu de `frame_id`

**Ton plan proposait :** une ligne par frame (`run_id,frame_id,stage,duration_ms,energy_j`)

**Ce qu'on propose :** une ligne par **GOF**, pas par frame.

**Pourquoi.** En lisant `PCCEncoder::encode` (`PCCEncoder.cpp:71`), le pipeline ne boucle pas
frame par frame. Il exécute une étape sur **les 32 frames d'un Group-Of-Frames**, puis passe à
l'étape suivante :

```
PAS ça :  frame1[étape1→7], frame2[étape1→7], ...
MAIS ça : étape1[frames 1..32], étape2[frames 1..32], ...
```

Une colonne `frame_id` serait donc impossible à remplir honnêtement : la sonde mesure un
intervalle qui couvre 32 frames d'un coup. On ne pourrait y mettre qu'une valeur inventée.

**Conséquence qui compte pour la suite :** n = 1 par étape et par exécution. L'incertitude ne
peut venir que des répétitions **entre** exécutions — d'où le plan randomisé à 5 répétitions.

> ⚠️ **Si tu constates en instrumentant que certaines étapes tournent réellement par frame,
> dis-le tout de suite.** Cette divergence est la plus structurante des trois : elle change
> ton patch C++ et tout mon code d'analyse.

**Réponse de Mohamed : OK.** Accepté sans réserve — le pipeline est stage-major sur le GOF,
`frame_id` ne serait pas remplissable honnêtement. Le patch d'instrumentation (A3) émettra `gof_id`.

---

## Divergence 2 — 7 étapes au lieu de 4

**Ton plan proposait :** voxelization · segmentation/patch generation · packing · atlas video encoding

**Ce qu'on propose :**

```
patch_generation · packing · occupancy · geometry_image
attribute_image · video_encoding · reconstruction
```

**Pourquoi.** Ton plan disait lui-même que ces quatre catégories sont « proposées, pas garanties
correspondre à des fonctions du code » et qu'il faut inspecter la version réelle. C'est ce qui a
été fait : `PCCEncoder::encode` révèle sept frontières distinctes, chacune pilotée par une
variable de coût différente — ce qui rend le modèle de coût interprétable au lieu de colinéaire.

| Étape | Fonction | Variable de coût dominante |
|---|---|---|
| `patch_generation` | `generateSegments` | nb points × kNN × itérations |
| `packing` | `placeSegments` | nombre de patches |
| `occupancy` | `generateOccupancyMap` | aire de l'atlas |
| `geometry_image` | `generateGeometryVideo` | aire × nb cartes |
| `attribute_image` | `generateAttributeVideo` | aire × nb cartes, mode remplissage |
| `video_encoding` | `PCCVideoEncoder::compress` | aire × frames × QP |
| `reconstruction` | `generatePointCloud` + atlas | nb points, nb patches |

**Si une étape est trop courte pour être isolée**, on la regroupe avec sa voisine contiguë et on
documente la raison — c'est prévu dans `DATA_SCHEMA.md`, section « Si une étape ne peut pas
être isolée ».

**Réponse de Mohamed : OK.** Accepté sans réserve — les sept frontières correspondent à des
fonctions réelles de `PCCEncoder::encode`. Le regroupement reste possible s'il est documenté.

---

## Divergence 3 — `wall_ms` + `user_ms` au lieu de `duration_ms`

**Ton plan proposait :** une seule colonne `duration_ms`

**Ce qu'on propose :** deux colonnes distinctes.

**Pourquoi.** Ton propre plan avertit : *« le temps écoulé autour d'une étape parallèle est
généralement du temps horloge, pas la somme des temps CPU »*. Avec `nbThread > 1`,
**Σ(user_ms) > wall_ms est attendu**, pas un bug.

Avec une seule colonne, on ne saurait pas laquelle des deux elle contient, et le test de clôture
(Σ étapes ≈ total) donnerait un faux diagnostic de sonde défectueuse.

Bonne nouvelle pour toi : `PCCChrono.h` est **déjà inclus** dans `PCCEncoder.cpp` ligne 45 et
fournit les deux — `Stopwatch` pour le temps horloge, `StopwatchUserTime` pour le temps CPU.
Rien à importer.

**Réponse de Mohamed : OK.** Accepté sans réserve — `PCCChrono.h` fournit déjà `Stopwatch`
et `StopwatchUserTime`. Les deux colonnes seront émises séparément.

---

## Les trois règles non négociables

Celles-ci ne sont pas des divergences — elles viennent de **ton** plan et on les a reprises
telles quelles. Je les rappelle pour qu'elles soient actées :

1. **`energy_j` vide signifie « non mesuré », jamais « zéro joule ».**
   Un zéro affirmerait qu'une étape ne consomme rien, ce qui est faux. Le validateur le rejette.

2. **Ne jamais fabriquer une énergie par étape** en répartissant l'énergie totale au prorata du
   temps. Si le compteur est trop lent pour une étape, on mesure l'énergie sur l'exécution
   entière et on publie les temps par étape séparément.

3. **Une ligne = un niveau d'agrégation.** Jamais de mélange entre « une frame », « un GOF » et
   « une exécution » dans le même fichier.

---

## Une fois les trois points tranchés

- [x] Mohamed répond aux trois divergences ci-dessus et commite ce fichier
- [x] Si un point change, `DATA_SCHEMA.md` et `analysis/schema.py` sont mis à jour **ensemble**
      → *aucun point n'a changé : les trois divergences sont acceptées telles quelles.*
- [x] B1 est cochée sur le board, et chacun avance sans plus dépendre de l'autre

Pour vérifier que le schéma fonctionne de bout en bout, cette commande produit des données
synthétiques au format proposé et les valide :

```bash
python scripts/make_synthetic_data.py
python analysis/validate.py
```
