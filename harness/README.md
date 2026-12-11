# Programmes de mesure (harness)

Ces programmes pilotent TMC2 et produisent les [mesures brutes](../data/README.md). Lancez-les depuis la racine du dépôt sur la machine de mesure, avec Linux, GNU `time`, un compteur RAPL lisible, un encodeur compilé et les [quatre trames PLY](../data/ENTREES_PLY.md). La [procédure de compilation](../instrumentation/README.md) décrit les sources et les deux dispositions attendues.

## Programmes des lots de l'article

| Lot | Programme | Mesures | Encodages |
|---|---|---|---:|
| A | [`run_tmc2_repeated_energy_ci.py`](run_tmc2_repeated_energy_ci.py) | Quatre séquences, cinq blocs. Lecture RAPL dans Python aux marqueurs d'étape de TMC2. | 240 |
| B | [`run_tmc2_native_substages.py`](run_tmc2_native_substages.py) | Balayage sur deux séquences, trois blocs. Étapes parentes et sous-étapes des patches mesurées dans TMC2, énergie des sous-étapes HM estimée. Utiliser `--mode full` pour ce lot. | 216 |
| C | [`run_tmc2_native_four_sequences.py`](run_tmc2_native_four_sequences.py) | Balayage natif sur quatre séquences, trois blocs, un paramètre à la fois au point de débit r3. | 480 |
| D | [`run_tmc2_threads.py`](run_tmc2_threads.py) | Un, deux, quatre et six threads sur quatre séquences, trois blocs, sondes natives inactives. | 48 |
| E | [`run_tmc2_instrumentation_overhead.py`](run_tmc2_instrumentation_overhead.py) | Sondes natives actives et inactives sur quatre séquences, trois blocs appariés. | 24 |

Le binaire se trouve dans `<tmc2>/bin/PccAppEncoder`. Le lot A attend un arbre `<tmc2>/build/` et les marqueurs `ENERGYMAP_STAGE` dans le binaire. Les lots B à E attendent `<tmc2>/build-native/` et un binaire avec le profilage natif. D et E utilisent le même binaire que C.

Pour voir les options d'un programme, lancez-le avec `--help`. Les cinq programmes acceptent `--dry-run` pour vérifier le plan sans encoder. Par exemple, pour préparer le lot C depuis la racine du dépôt, après avoir adapté les chemins :

```sh
python3 harness/run_tmc2_native_four_sequences.py \
  --tmc2-root ../mpeg-pcc-tmc2 \
  --dataset-root ../datasets \
  --output-dir /tmp/vpcc-lot-c-plan \
  --dry-run
```

Pour mesurer, retirez `--dry-run` et choisissez un nouveau dossier de sortie. Le [README des données](../data/README.md#structure-des-lots) indique quoi ouvrir dans chaque lot.

## Scripts des premières campagnes

| Fichier | Usage |
|---|---|
| [`run_energymap.py`](run_energymap.py) | Premières mesures du processus entier et des étapes. |
| [`run_tmc2_paper_experiments.py`](run_tmc2_paper_experiments.py) | Validation de l'encodage sur quatre séquences, en lossless et aux points de débit lossy. |
| [`run_decoder_validation.py`](run_decoder_validation.py) | Vérification des flux avec le décodeur autonome. |
| [`run_tmc2_energy_modules.py`](run_tmc2_energy_modules.py), [`run_tmc2_energy_modules_v2.py`](run_tmc2_energy_modules_v2.py) | Deux premières campagnes d'énergie par étape. |
| [`run_tmc2_parameter_energy_v1.py`](run_tmc2_parameter_energy_v1.py) | Premier balayage des quatre paramètres pour l'énergie et la qualité. |
| [`runner.py`](runner.py) | Génération du premier plan randomisé. |

Les résultats de ces premières campagnes sont conservés dans l'historique Git. Plusieurs anciens scripts peuvent appeler `sudo cat` pour lire RAPL. Les campagnes de l'article utilisent la lecture directe.

## Contrôles partagés

[`run_tmc2_k_bdrate_campaign.py`](run_tmc2_k_bdrate_campaign.py) fournit au lot D les contrôles de démarrage, de disponibilité de RAPL et de réussite d'un encodage. La campagne BD-rate elle-même est hors du périmètre de l'article.

## Activer le compteur

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj     # une fois par démarrage, par un administrateur
```

Les campagnes de l'article vérifient l'accès au compteur avant de commencer les mesures d'énergie.
