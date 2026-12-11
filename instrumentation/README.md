# Instrumentation de TMC2 et de HM

Nos modifications de l'encodeur MPEG TMC2 et de la bibliothèque vidéo HM permettent de profiler l'énergie du package par étape et par sous-étape. Les empreintes des sources concernent la compilation du lot C, dont le binaire sert aussi aux lots D et E.

## Contenu

| Chemin | Ce que c'est |
|---|---|
| [`tmc2/tmc2-native.patch`](tmc2/tmc2-native.patch) | Modifications de **5 fichiers TMC2 amont** (marqueurs d'étape, sondes natives, une correction de compilation, CMake). Contre le commit amont `d47e6ce879206b8a7881ecabce9e1ad2e8254a38` (version 25.0). |
| [`tmc2/EnergyMapNative.cpp`](tmc2/EnergyMapNative.cpp), [`.h`](tmc2/EnergyMapNative.h) | La bibliothèque de sondes : lit le compteur RAPL, accumule l'énergie par étape et par catégorie, affiche des enregistrements `ENERGYMAP_NATIVE`. Nouveaux fichiers, copiés dans `<tmc2>/instrumentation/`. |
| [`hm/hm-probes.patch`](hm/hm-probes.patch) | **Toute notre modification de HM : 21 lignes ajoutées dans six fichiers**, aucune retirée. Contre HM-16.20+SCM-8.8 plus le patch HM `with_RDO` propre à TMC2. |
| [`hm/`](hm/README.md) | Les **16 fichiers source HM** de la compilation du lot C, exportés le 8 déc. 2026 et vérifiés contre le manifeste du lot : six portent nos sondes, dix sont identiques octet pour octet à HM + patch de TMC2. |
| [`MANIFEST.json`](MANIFEST.json) | Chaque fichier instrumenté avec le SHA-256 qu'il avait dans la compilation du lot C. C'est ce que contrôle `verify`. |
| [`instrumentation_files.py`](instrumentation_files.py) | `apply`, `apply-hm`, `verify`, `export-hm`. Testé dans [`tests/test_instrumentation_files.py`](../tests/test_instrumentation_files.py). |

## Ce qui a été vérifié, et ce qui ne l'a pas été

- **Vérifié :** appliquer `tmc2-native.patch` et les deux nouveaux fichiers au commit amont `d47e6ce` reproduit les sources TMC2 instrumentées de la compilation du lot C. Les deux fichiers dont le manifeste du lot enregistre l'empreinte (`PCCEncoder.cpp`, `PCCPatchSegmenter.cpp`) correspondent exactement ; les autres sont contrôlés contre les empreintes de la copie instrumentée.
- **Non vérifié :** qu'une compilation depuis un clone neuf donne le même binaire que celui du lot C (`encoder_sha256` dans le manifeste du lot). La compilation a été faite une seule fois, sur la machine de mesure (Fedora, GCC). Les empreintes de binaire dépendent aussi du compilateur et des chemins.
- **Vérifié (côté HM) :** TMC2 clone HM à la configuration dans `dependencies/HM-16.20+SCM-8.8/` ; nos sondes n'y existaient donc que sur la machine de mesure, jusqu'à ce que Mohamed exporte les 16 fichiers HM listés par le manifeste du lot (8 déc. 2026, commit `51772d1`). Les 16 correspondent aux empreintes du lot C, et les fichiers sont stockés avec l'empreinte de leur forme LF. Six d'entre eux contiennent nos sondes ; les dix autres ne contiennent aucune sonde de notre part.
- **Rejoué sur des arbres amont neufs (8 déc. 2026) :** TMC2 amont à `d47e6ce` → `apply` → HM cloné à son tag et patché avec le patch `with_RDO` de TMC2 comme le fait `hm.cmake` → `verify` signale exactement les six fichiers à sondes → `apply-hm` → les 23 fichiers correspondent au manifeste. Les dix autres fichiers étaient déjà identiques octet pour octet à HM + patch, et `hm/hm-probes.patch` transforme les six autres en fichiers exportés, octet pour octet. Des tests qui demandent deux variables d'environnement couvrent cela (voir [`tests/README.md`](../tests/README.md)).
- **Non rejoué :** la compilation elle-même. Cette machine n'a pas de compilateur C++, et l'encodeur n'a été compilé qu'une fois, sur la machine de mesure.

## Compiler l'encodeur instrumenté

Les commandes se lancent depuis le dossier qui contient `vpcc-energymap-project/`. Elles préparent l'arbre `build-native/` attendu par les lots B à E. Le lot A attend un arbre `build/` et `bin/PccAppEncoder` avec les marqueurs `ENERGYMAP_STAGE`. Son binaire historique a sa propre empreinte dans le [manifeste du lot A](../data/repeated_energy_ci_v1/manifest.json).

```sh
# 1. TMC2 amont, au commit utilisé pour toutes les mesures (cloner en entier : un clone partiel casse CMake)
git clone https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2 && git checkout d47e6ce879206b8a7881ecabce9e1ad2e8254a38 && cd ..

# 2. nos modifications de TMC2 (contrôle aussi chaque fichier contre MANIFEST.json)
python vpcc-energymap-project/instrumentation/instrumentation_files.py apply --tmc2-root mpeg-pcc-tmc2

# 3. configurer une fois pour que CMake clone HM, puis superposer nos fichiers HM et compiler
cmake -S mpeg-pcc-tmc2 -B mpeg-pcc-tmc2/build-native -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_CXX_FLAGS=-Wno-changes-meaning -DCONFORMANCE_TRACE=OFF
python vpcc-energymap-project/instrumentation/instrumentation_files.py apply-hm --tmc2-root mpeg-pcc-tmc2
cmake --build mpeg-pcc-tmc2/build-native --target PccAppEncoder -j 4
```

Les options de compatibilité permettent de compiler l'ancien TBB fourni avec un CMake et un GCC récents. HM est lié comme bibliothèque et le programme de mesure choisit `HMLIB` par son nom. L'option `USE_HM_PCC_RDO` de TMC2 vaut `TRUE` par défaut : CMake applique donc le patch HM `with_RDO`, celui sur lequel reposent nos modifications. Les étapes 1 et 2, la superposition HM et le contrôle final sont testés sur de vrais arbres amont ; la compilation de l'étape 3 est la procédure utilisée sur la machine de mesure et n'a pas été rejouée depuis un clone propre.

### Exporter les fichiers HM (fait une fois, sur la machine de mesure)

Cela a été fait le 8 décembre 2026. La commande est conservée pour une future campagne avec une autre compilation :

```sh
python instrumentation/instrumentation_files.py export-hm --tmc2-root <arbre tmc2 utilisé pour le lot>
```

Elle contrôle chacun des 16 fichiers HM contre `MANIFEST.json`, les copie dans `hm/` (fins de ligne LF, comme Git les stocke) et les marque `in_repo`. C'est tout ou rien : si un fichier a été modifié après la mesure du lot, elle n'exporte rien et dit lequel.

## Sémantique de la mesure

`ENERGYMAP_NATIVE=1` active le profilage ; sans lui, les sondes ne lisent aucun compteur et ne créent aucun thread.

- Les **étapes parentes** (les dix étapes de premier niveau) sont encadrées par des lectures directes du compteur.
- La **génération des patches** a cinq enfants (préparation spatiale, estimation des normales, segmentation et raffinement, composantes connexes, construction des patches), eux aussi lus directement.
- Les **encodages HM** (géométrie et attributs) ont chacun cinq catégories : préparation et finalisation, prédiction et décision de mode, transformée et quantification avec reconstruction locale, codage entropique final, filtrage de reconstruction. HM exécute des millions d'intervalles de catégorie très courts : lire un compteur à chacun perturberait l'encodeur. Un thread d'arrière-plan échantillonne donc l'énergie du package et le temps CPU du processus environ toutes les 5 ms et répartit chaque échantillon entre les catégories au prorata de leur temps d'horloge exclusif. **Les énergies des enfants HM sont donc des estimations** (`sampled_time_attribution`), non des mesures directes ; les enfants s'additionnent au parent par construction, ce qui ne valide pas la répartition.
- RAPL rapporte le package entier, y compris le travail des autres processus du CPU et le coût propre du profileur. Gardez la charge annexe faible. Les mesures natives par étape des lots B et C utilisent un seul thread d'encodeur. Le lot D fait varier le nombre de threads avec les sondes natives inactives.

## Accès au matériel

Le compteur du package doit être lisible par l'utilisateur qui lance l'encodeur. Le programme de mesure le vérifie avant d'encoder et ne se replie jamais sur `sudo`. Sur la machine de mesure, un administrateur accorde l'accès en lecture une fois par démarrage :

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj
```

Voir la section sur la validité de l'[article](../paper/README.md) pour les limites des lectures RAPL et des comparaisons entre lots.

## Lancer des campagnes

Le [README des programmes de mesure](../harness/README.md) donne les commandes et le [README des données](../data/README.md#structure-des-lots) décrit les fichiers produits par chaque lot.
