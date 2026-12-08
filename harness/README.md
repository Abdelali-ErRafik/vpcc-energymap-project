# Programmes de mesure (harness)

Programmes qui pilotent TMC2, lisent le compteur RAPL du package et écrivent les mesures brutes dans [`../data/`](../data/README.md). Ils tournent sur la **machine de mesure** (Linux, compteur RAPL lisible, TMC2 compilé) ; voir [`../instrumentation/`](../instrumentation/README.md) pour la compilation.

Lancer `python3 harness/<programme>.py --help` pour les options d'un programme. Les deux programmes **natifs** (lots B et C) et la campagne BD-rate prennent l'arbre de TMC2 avec `--tmc2-root`, écrivent dans le dossier donné par `--output-dir`, proposent `--dry-run` (écrire le plan sans encoder) et ne contiennent aucun repli sur `sudo`. De plus, les programmes natifs écrivent dans un dossier **neuf** (une campagne existante n'est jamais écrasée), randomisent l'ordre des encodages à l'intérieur des blocs, enregistrent la configuration exacte de chaque exécution et vérifient le compteur d'énergie **avant** d'encoder.

## Programmes des lots de l'article

| Programme | Campagne | Lot |
|---|---|---|
| [`run_tmc2_repeated_energy_ci.py`](run_tmc2_repeated_energy_ci.py) | balayage des paramètres sur une image, 4 séquences × 12 configurations en 5 blocs randomisés, énergie du processus entier et par étape, compteur lu directement | **A** (15 nov., 240 encodages) |
| [`run_tmc2_native_substages.py`](run_tmc2_native_substages.py) | étapes parentes lues directement par RAPL et enfants de la génération des patches, enfants HM estimés ; 2 séquences, 3 blocs | **B** (21 nov., 216) |
| [`run_tmc2_native_four_sequences.py`](run_tmc2_native_four_sequences.py) | la même chose sur quatre séquences avec pertes, au point de débit r3, un paramètre à la fois | **C** (4 déc., 480) |
| [`run_tmc2_k_bdrate_campaign.py`](run_tmc2_k_bdrate_campaign.py) | `k` = 8 contre 16 sur les points de débit r1–r5, pour le BD-rate ; reprenable | *pas encore lancée* |

## Briques de base

| Fichier | Rôle |
|---|---|
| [`rapl_linux.py`](rapl_linux.py) | lit les compteurs RAPL via `/sys/class/powercap` |
| [`runner.py`](runner.py) | plan d'exécution randomisé |
| [`stage_probe.py`](stage_probe.py) | profil de temps par étape sans recompiler TMC2 |

## Programmes anciens ou auxiliaires

`run_tmc2_energy_modules.py` et `_v2.py` (premières campagnes par étape), `run_tmc2_paper_experiments.py` et `run_liu_protocol.py` (protocole inspiré de Liu et al.), `run_tmc2_parameter_energy_v1.py` et `run_parameter_sweep.py` (balayages un facteur à la fois), `run_rate_sweep.py` (points de débit), `run_short_stages.py` (énergie des étapes courtes), `run_quality_validation.py` et `run_decoder_validation.py` (aller-retour encodeur/décodeur), `run_energymap.py` (processus entier plus enregistrements par étape).

Ils ont été écrits pour les premières campagnes et ne partagent **pas** tous les conventions ci-dessus. Plusieurs se rabattent sur `sudo cat` pour lire le compteur quand il n'est pas lisible par l'utilisateur, ce qui est plus lent et ajoute son propre coût à la mesure ; chaque fichier le documente en haut. Pour toute nouvelle campagne, préférer les programmes natifs.

## Activer le compteur

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj     # une fois par démarrage, par un administrateur
```

Les programmes natifs vérifient avant d'encoder que le compteur est lisible et avance, et refusent de démarrer sinon.
