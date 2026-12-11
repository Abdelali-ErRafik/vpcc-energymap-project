# Mesures

Sortie brute de chaque campagne de mesure, telle qu'écrite par les programmes de [`../harness/`](../harness/README.md). Rien ici n'est modifié à la main ; l'analyse le lit et écrit dans [`../results/`](../results/README.md).

## Les cinq lots de l'article

| Lot | Dossier | Date | Programme | Encodages | Sert à |
|---|---|---|---|---|---|
| **A** | [`repeated_energy_ci_v1/`](repeated_energy_ci_v1) | 15 nov. | `run_tmc2_repeated_energy_ci.py` | 240 | carte absolue de l'énergie et du temps, réplication |
| **B** | [`native_substage_two_sequences_v1/`](native_substage_two_sequences_v1) | 21 nov. | `run_tmc2_native_substages.py` | 216 | validation des sous-étapes, dérive |
| **C** | [`native_substage_four_sequences_v1/`](native_substage_four_sequences_v1) | 4 déc. | `run_tmc2_native_four_sequences.py` | 480 | sous-étapes, modèle de puissance, sensibilité, modèle de coût |
| **D** | [`tmc2_threads_v1/`](tmc2_threads_v1) | 7 déc. | `run_tmc2_threads.py` | 48 | 1, 2, 4 et 6 threads, temps, énergie et puissance du processus entier (sondes natives inactives) |
| **E** | [`native_instrumentation_overhead_v1/`](native_instrumentation_overhead_v1) | 7 déc. | `run_tmc2_instrumentation_overhead.py` | 24 | coût des sondes natives (inactives contre actives, appariées par bloc) |

Les lots D et E ont été mesurés par Mohamed le 7 décembre avec le même binaire d'encodeur que le lot C. Ils sont analysés par `analysis/article_surcout_threads.py`, qui s'arrête si un encodage a échoué, si la grille est incomplète, si un flux binaire diffère entre conditions ou de celui de référence du lot C, ou si le binaire n'est pas celui du lot C.

Les joules absolus **diffèrent d'un lot à l'autre** (même binaire, flux binaires identiques, jours différents) : l'article ne compare donc les joules qu'à l'intérieur d'un lot, et compare les effets relatifs entre lots.

## Structure des lots

| Fichier ou dossier | Contenu commun |
|---|---|
| `plan.csv` | Ordre des encodages et réglages prévus. |
| `results.csv` | Une ligne par encodage avec son statut, le temps et l'énergie du processus. Les autres colonnes dépendent de la campagne. |
| `manifest.json` | Paramètres de la campagne, méthodes de mesure et empreintes enregistrées. |
| `commands.jsonl`, `config_snapshot/`, `logs/` | Commandes d'encodage, copie des configurations et journaux TMC2. |

| Lot | Autres fichiers | Ce qu'ils décrivent |
|---|---|---|
| A | `stage_energy.csv`, `stage_totals.csv`, `mean_energy_ci.csv`, `paired_savings.csv`, `confidence_intervals.csv` | Mesures et totaux par étape, moyennes et effets appariés avec intervalles à 95 %. |
| B et C | `stage_energy.csv`, `parent_child_checks.csv`, `substage_summary.csv`, `run_summary.csv`, `sequence_means.csv`, `paired_savings.csv`, `confidence_intervals.csv` | Mesures et estimations par étape et sous-étape, contrôle des totaux, moyennes et effets appariés. Le débit, le PSNR et le SHA-256 du flux figurent dans `results.csv`. |
| D | `thread_summary.csv` | Comparaisons appariées de temps, d'énergie et de puissance par rapport à un thread. |
| E | `stage_energy.csv`, `paired_overhead.csv`, `overhead_summary.csv` | Détail des étapes, 12 paires de mesures avec sondes inactives et actives, puis résumé de leur coût. |

## Ce qui n'est pas publié

Seuls les cinq lots ci-dessus sont dans ce dépôt : ce sont les 1008 encodages derrière chaque nombre de l'article. Les pilotes et vérifications antérieurs de l'instrumentation (20–21 nov.), les campagnes antérieures (octobre–14 nov.), les premières livraisons et les données synthétiques de test ont été retirés pour limiter le dépôt à ce que l'article utilise. Le fichier du tableau de bord partagé entre les deux auteurs n'est pas publié non plus.

## Notes pour lire les fichiers

- `energy_j` vide signifie *non mesuré*, jamais zéro. Les étapes de moins de 10 ms sont signalées : une lecture isolée n'est pas fiable, mais leur moyenne sur des centaines d'exécutions est valide quand les lectures nulles sont conservées.
- L'énergie des sous-étapes **à l'intérieur de HM est estimée** à partir des parts de temps (`sampled_time_attribution`) ; l'énergie des étapes parentes et des cinq sous-étapes de la génération des patches est lue directement.
- Les chemins absolus des journaux et des manifestes (par exemple `/home/<utilisateur>/…`) sont ceux de la machine de mesure.
- Les nuages de points eux-mêmes ne sont pas stockés ici ; [`ENTREES_PLY.md`](ENTREES_PLY.md) liste les quatre trames utilisées, leur provenance et la façon de relever leurs empreintes SHA-256.
