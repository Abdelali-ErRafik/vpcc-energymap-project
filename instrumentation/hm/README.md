# Fichiers HM de la compilation du lot C

Toute notre modification de HM tient en **21 lignes ajoutées dans six fichiers**, rien n'est retiré : l'inclusion de `EnergyMapNative.h` dans chaque fichier et huit sondes à portée limitée (`energy_map::Category …`) qui découpent un encodage HM en catégories (prédiction et décision de mode, transformée et quantification, codage entropique, filtrage). Elle est écrite en entier dans [`hm-probes.patch`](hm-probes.patch) (132 lignes avec le contexte), contre `HM-16.20+SCM-8.8` **plus le patch HM propre à TMC2 dans sa variante `with_RDO`**. C'est cette variante que CMake applique, car l'option `USE_HM_PCC_RDO` vaut `TRUE` par défaut dans le `CMakeLists.txt` de TMC2.

Le dossier contient aussi les **16 fichiers source HM** que le manifeste du lot C liste avec leur SHA-256, exportés de la machine de mesure le 8 décembre 2026 (16 sur 16 correspondent, voir [`../MANIFEST.json`](../MANIFEST.json)) :

| Fichiers | Relation avec HM + patch de TMC2 |
|---|---|
| `TEncCu`, `TEncSearch`, `TComTrQuant`, `TEncSlice`, `TComLoopFilter`, `TEncSampleAdaptiveOffset` (`.cpp`) | **six avec nos sondes** : identiques à HM + patch, plus les lignes ajoutées de `hm-probes.patch` |
| `TEncGOP`, `TEncTop`, `TEncSbac`, `TEncCavlc`, `TEncEntropy`, `TEncBinCoderCABAC`, `TEncBinCoderCABACCounter`, `TEncPic`, `TEncPreanalyzer`, `TEncRateCtrl` (`.cpp`) | **dix sans aucune modification de notre part** : identiques octet pour octet à HM + patch de TMC2 |

Cela a été vérifié sur un clone neuf de HM (tag `HM-16.20+SCM-8.8`, GitLab du Fraunhofer HHI) avec le patch `with_RDO` appliqué comme le fait CMake. Avec l'autre variante du patch de TMC2, les fichiers diffèrent beaucoup plus (par exemple `TEncCu` de 243 lignes), ce qui est aussi la façon dont nous savons que la compilation du lot C utilisait `with_RDO`. Le test `test_hm_probes_patch_on_real_hm_reproduces_the_exported_files` rejoue cela quand `HM_PRISTINE_RDO` pointe vers un tel arbre.

Pourquoi le manifeste du lot liste exactement ces dix fichiers inchangés n'a pas été investigué ; les 16 sont tous des fichiers touchés par le patch HM propre à TMC2.

`python instrumentation/instrumentation_files.py apply-hm --tmc2-root <tmc2>` superpose les 16 fichiers à l'arbre HM après la première configuration CMake. Sur un vrai arbre HM, `verify` avant la superposition signale exactement les six fichiers à sondes comme différents, et 23 fichiers sur 23 correspondent après.
