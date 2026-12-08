# Manifeste des nuages de points d'entrée

Les quatre trames PLY utilisées par les cinq lots de l'article. Les nuages de points ne sont **pas** dans ce dépôt : ce fichier dit lesquels, d'où ils viennent et comment vérifier qu'on rejoue les encodages avec les mêmes entrées.

## Provenance

- **Jeu de données :** *8i Voxelized Full Bodies* (8iVFB), **version 2**, fourni par 8i Labs (Eugene d'Eon, Bob Harrison, Taos Myers, Philip A. Chou). Document d'accompagnement : ISO/IEC JTC1/SC29 WG11 M40059 / WG1 M74006, Genève, janvier 2017.
- **Page officielle :** <https://plenodb.jpeg.org/pc/8ilabs/> (JPEG Pleno Database).
- **Archive complète** (5,5 Go, format `.7z`, d'après cette page) : <https://plenodb.jpeg.org/pc/8ilabs/8iVFBv2.7z>.
- **Licence :** l'accord de licence est publié à <https://plenodb.jpeg.org/pc/8ilabs/license.pdf>. D'après la page officielle, le jeu est mis à disposition comme matériel de test pour la normalisation MPEG/JPEG et pour un usage non commercial, selon cet accord. Nous n'avons pas relu l'accord ici : le lire avant toute redistribution.
- **Résolution :** un cube de 1024 × 1024 × 1024 voxels (profondeur 10), d'où le suffixe `vox10`.
- **À confirmer par Mohamed :** que les copies utilisées pour les mesures viennent bien de cette archive (le chemin sur sa machine, plus bas, suggère un dossier par séquence, extrait de l'archive).

La page officielle ne publie aucune somme de contrôle : les SHA-256 ci-dessous ne peuvent donc pas être comparés à une référence officielle, seulement entre deux copies.

## Les quatre trames

| Séquence | Trame | Fichier | Points lus par l'encodeur | SHA-256 du fichier |
|---|---|---|---|---|
| longdress | 1300 | `longdress_vox10_1300.ply` | 857 966 | **à relever** (voir ci-dessous) |
| loot | 1200 | `loot_vox10_1200.ply` | 805 285 | **à relever** |
| redandblack | 1550 | `redandblack_vox10_1550.ply` | 757 691 | **à relever** |
| soldier | 690 | `soldier_vox10_0690.ply` | 1 089 091 | **à relever** |

Sur la machine de mesure, les fichiers étaient lus à l'adresse `/home/medmsf/Desktop/SDA/S3/TraiVideo/Project/datasets/<séquence>/<séquence>/Ply/<séquence>_vox10_<trame>.ply` (le numéro de trame de soldier est écrit sur quatre chiffres, `0690`).

Ce que les lots enregistrent déjà (dans `manifest.json`, `commands.jsonl` et `results.csv` de chaque lot) : le nom de la séquence, le numéro de trame, la configuration TMC2 (`longdress_vox10`, `loot_vox10`, `redandblack_vox10`, `soldier_vox10`), le chemin d'entrée et le nombre de points lu par l'encodeur. Les lots A, C, D et E utilisent les quatre trames ; le lot B utilise longdress et soldier.

**Ce qu'ils n'enregistrent pas : le SHA-256 des fichiers PLY.** Les manifestes contiennent les empreintes du binaire de l'encodeur et des sources instrumentées, pas celles des entrées. Les empreintes ci-dessus doivent donc être relevées sur les fichiers eux-mêmes, après coup ; la seule vérification disponible pour les mesures déjà faites est le nombre de points, qui doit égaler la ligne `element vertex` de l'en-tête du fichier.

## Relever les empreintes (sur la machine de mesure)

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

Reporter dans le tableau le SHA-256, et vérifier que `element vertex` vaut bien le nombre de points de la colonne « Points lus par l'encodeur ». Si la date de modification d'un fichier est postérieure au 15 novembre 2026 (premier lot), le dire ici : le fichier a pu changer depuis les mesures.
