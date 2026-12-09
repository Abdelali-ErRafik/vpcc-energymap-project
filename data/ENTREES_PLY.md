# Manifeste des nuages de points d'entrée

Les quatre trames PLY utilisées par les cinq lots de l'article. Les nuages de points ne sont **pas** dans ce dépôt : ce fichier dit lesquels, d'où ils viennent et comment vérifier qu'on rejoue les encodages avec les mêmes entrées.

## Provenance

- **Jeu de données :** *8i Voxelized Full Bodies* (8iVFB), **version 2**, fourni par 8i Labs (Eugene d'Eon, Bob Harrison, Taos Myers, Philip A. Chou). Document d'accompagnement : ISO/IEC JTC1/SC29 WG11 M40059 / WG1 M74006, Genève, janvier 2017.
- **Page officielle :** <https://plenodb.jpeg.org/pc/8ilabs/> (JPEG Pleno Database).
- **Archive complète** (5,5 Go, format `.7z`, d'après cette page) : <https://plenodb.jpeg.org/pc/8ilabs/8iVFBv2.7z>.
- **Licence :** l'accord de licence est publié à <https://plenodb.jpeg.org/pc/8ilabs/license.pdf>. D'après la page officielle, le jeu est mis à disposition comme matériel de test pour la normalisation MPEG/JPEG et pour un usage non commercial, selon cet accord. Nous n'avons pas relu l'accord ici : le lire avant toute redistribution.
- **Résolution :** un cube de 1024 × 1024 × 1024 voxels (profondeur 10), d'où le suffixe `vox10`.
- **Provenance des copies :** Mohamed, qui a fait les mesures, confirme que les copies utilisées viennent de cette archive. Leurs dates de modification (février 2017, tableau ci-dessous) sont compatibles avec des fichiers extraits d'un paquet daté de la publication du jeu et non modifiés depuis (une date de modification n'est cependant pas une preuve) ; le chemin sur la machine de mesure suggère un dossier par séquence.

La page officielle ne publie aucune somme de contrôle : les SHA-256 ci-dessous ne peuvent donc pas être comparés à une référence officielle, seulement à ceux d'une autre copie du même jeu.

## Les quatre trames

| Séquence | Trame | Fichier | Points (en-tête = lus par l'encodeur) | Taille (octets) | SHA-256 |
|---|---|---|---|---|---|
| longdress | 1300 | `longdress_vox10_1300.ply` | 857 966 | 19 408 770 | `da32b3ee5e3c3d83407c31a75acc08c22ed137ece83339d056547c41a266b001` |
| loot | 1200 | `loot_vox10_1200.ply` | 805 285 | 17 543 324 | `64d9a6c368c85fba0218a066518124ced0e174b7264eda9bf4a61f6ad70c86e6` |
| redandblack | 1550 | `redandblack_vox10_1550.ply` | 757 691 | 16 335 043 | `6091282374f7e396e6b9f01ae4a3e0d5041d0ee3a0cb22556353ff5f600906f8` |
| soldier | 690 | `soldier_vox10_0690.ply` | 1 089 091 | 24 274 354 | `873b9e187d10314501daa041b52fbf1b1355db6974f40f9eb5d4da47ebfcd1a6` |

Les quatre fichiers sont au format `ascii 1.0`. Dates de modification (UTC) : longdress 2017-02-02 00:30:26, loot 2017-02-01 17:08:48, redandblack 2017-02-01 21:43:14, soldier 2017-02-01 19:41:18, toutes antérieures de près de dix ans au premier lot (15 novembre 2026).

Sur la machine de mesure, les fichiers étaient lus à l'adresse `/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/datasets/<séquence>/<séquence>/Ply/<séquence>_vox10_<trame>.ply` (le numéro de trame de soldier est écrit sur quatre chiffres, `0690`).

## Ce que les lots enregistrent, et ce qu'ils n'enregistrent pas

Chaque lot enregistre (dans `manifest.json`, `commands.jsonl` et `results.csv`) le nom de la séquence, le numéro de trame, la configuration TMC2 (`longdress_vox10`, `loot_vox10`, `redandblack_vox10`, `soldier_vox10`), le chemin d'entrée et le nombre de points lu par l'encodeur. Les lots A, C, D et E utilisent les quatre trames ; le lot B utilise longdress et soldier.

Ils n'ont **pas** enregistré le SHA-256 des fichiers PLY au moment des mesures : les manifestes contiennent les empreintes du binaire de l'encodeur et des sources instrumentées, pas celles des entrées. Les empreintes du tableau ont été relevées après coup, par Mohamed, sur les fichiers de la machine de mesure. Deux éléments relient ces fichiers aux mesures : le nombre de points de chaque en-tête (`element vertex`) est égal, pour les quatre séquences, au nombre de points lu par l'encodeur et enregistré dans `results.csv`, et les dates de modification sont antérieures à toutes les mesures.

## Relever les empreintes (commande utilisée, à lancer dans un terminal bash)

```sh
cd /home/medmsf/Desktop/SDA/S3/TraiVideo/Project/datasets
for f in longdress/longdress/Ply/longdress_vox10_1300.ply \
         loot/loot/Ply/loot_vox10_1200.ply \
         redandblack/redandblack/Ply/redandblack_vox10_1550.ply \
         soldier/soldier/Ply/soldier_vox10_0690.ply; do
  sha256sum "$f"
  head -c 600 "$f" | grep -a -m2 -E "^(format|element vertex)"
  stat -c '%s octets, modifié le %y' "$f"
done
```

Pour comparer avec une autre copie du jeu, calculer le SHA-256 des mêmes quatre fichiers (sous PowerShell : `Get-FileHash -Algorithm SHA256 <fichier>`) et comparer aux valeurs du tableau.
