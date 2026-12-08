# Mesures

Sortie brute de chaque campagne de mesure, telle qu'écrite par les programmes de [`../harness/`](../harness/README.md). Rien ici n'est modifié à la main ; l'analyse le lit et écrit dans [`../results/`](../results/README.md).

## Les cinq lots de l'article

| Lot | Dossier | Date | Programme | Encodages | Sert à |
|---|---|---|---|---|---|
| **A** | [`repeated_energy_ci_v1/`](repeated_energy_ci_v1) | 15 nov. | `run_tmc2_repeated_energy_ci.py` | 240 | carte absolue de l'énergie et du temps, réplication |
| **B** | [`native_substage_two_sequences_v1/`](native_substage_two_sequences_v1) | 21 nov. | `run_tmc2_native_substages.py` | 216 | validation des sous-étapes, dérive |
| **C** | [`native_substage_four_sequences_v1/`](native_substage_four_sequences_v1) | 4 déc. | `run_tmc2_native_four_sequences.py` | 480 | sous-étapes, modèle de puissance, sensibilité, modèle de coût |
| **D** | `tmc2_threads_v1/` | 7 déc. | `run_tmc2_threads.py` | 48 | 1, 2, 4 et 6 threads, temps, énergie et puissance du processus entier (sondes natives inactives) |
| **E** | `native_instrumentation_overhead_v1/` | 7 déc. | `run_tmc2_instrumentation_overhead.py` | 24 | coût des sondes natives (inactives contre actives, appariées par bloc) |

Les lots D et E ont été mesurés par Mohamed le 7 décembre avec le même binaire d'encodeur que le lot C. Ils sont analysés par `analysis/article_surcout_threads.py`, qui s'arrête si un encodage a échoué, si la grille est incomplète, si un flux binaire diffère entre conditions ou de celui de référence du lot C, ou si le binaire n'est pas celui du lot C.

Les joules absolus **diffèrent d'un lot à l'autre** (même binaire, flux binaires identiques, jours différents) : l'article ne compare donc les joules qu'à l'intérieur d'un lot, et compare les effets relatifs entre lots.

Fichiers d'un lot natif (B, C) : `results.csv` (une ligne par encodage : énergie du processus entier, temps, débit, PSNR, SHA-256 du flux binaire), `stage_energy.csv` (une ligne par encodage et par étape ou sous-étape), `paired_savings.csv` et `confidence_intervals.csv` (effets à l'intérieur des blocs avec intervalles à 95 %), `manifest.json` (paramètres, empreintes des sources et du binaire, méthodes de mesure), `plan.csv` (ordre randomisé), `config_snapshot/` (configuration exacte de l'encodeur pour chaque exécution), `logs/`.

## Ce qui n'est pas publié

Seuls les cinq lots ci-dessus sont dans ce dépôt : ce sont les 1008 encodages derrière chaque nombre de l'article. Les pilotes et vérifications antérieurs de l'instrumentation (20–21 nov.), les campagnes antérieures (octobre–14 nov.), les premières livraisons et les données synthétiques de test ont été retirés pour limiter le dépôt à ce que l'article utilise. Le fichier du tableau de bord partagé entre les deux auteurs n'est pas publié non plus.

## Notes pour lire les fichiers

- `energy_j` vide signifie *non mesuré*, jamais zéro. Les étapes de moins de 10 ms sont signalées : une lecture isolée n'est pas fiable, mais leur moyenne sur des centaines d'exécutions est valide quand les lectures nulles sont conservées.
- L'énergie des sous-étapes **à l'intérieur de HM est estimée** à partir des parts de temps (`sampled_time_attribution`) ; l'énergie des étapes parentes et des cinq sous-étapes de la génération des patches est lue directement.
- Les chemins absolus des journaux et des manifestes (par exemple `/home/<utilisateur>/…`) sont ceux de la machine de mesure.
- Les nuages de points eux-mêmes ne sont pas stockés ici ; [`ENTREES_PLY.md`](ENTREES_PLY.md) liste les quatre trames utilisées, leur provenance et la façon de relever leurs empreintes SHA-256.
