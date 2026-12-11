# Résultats

Tableaux calculés à partir de [`../data/`](../data/README.md). Tout ce qui est ici est généré par les scripts de [`../analysis/`](../analysis/README.md) ; ne pas modifier à la main.

## `article/` : alimente l'article

| Fichier | Contenu |
|---|---|
| `runs.csv` | une ligne par encodage (lots A, B, C) : énergie, temps, débit, PSNR, paramètres, contenu |
| `stages.csv` | une ligne par encodage et par étape ou sous-étape |
| `modele_loso.csv`, `modele_predictions.csv` | erreurs et prédictions des modèles de coût M0–M4, une séquence laissée de côté à tour de rôle |
| `modele_importance.csv`, `modele_classement.csv`, `modele_sensibilite.csv` | quels facteurs comptent, classement des étapes, sensibilité de l'énergie de l'encodeur à chaque paramètre |
| `modele_puissance.csv` | puissance moyenne par étape et ajustement linéaire de l'énergie en fonction du temps |
| `modele_relatif_15_11.csv` | effets relatifs du lot A reproduits à partir des autres lots |
| `ablation_m4.csv`, `ablation_appariement.csv`, `erreurs_m4.csv` | ablations du modèle calibré, intervalles appariés contre non appariés, cellules où M4 se trompe de plus de 5 % |
| `threads_effets.csv` | lot D : variation du temps, de l'énergie et de la puissance par rapport à un thread, par séquence et par nombre de threads, avec intervalles à 95 % sur les blocs |
| `surcout_paires.csv`, `surcout_resume.csv` | lot E, 12 paires de deux encodages avec sondes inactives et actives, puis coût des sondes par séquence |
| `valeurs_brutes_reference.csv` | valeurs brutes de la configuration de référence derrière le tableau des étapes dominantes |

Pour régénérer : `python analysis/article_donnees.py`, puis les autres scripts `article_*.py`, dans l'ordre donné dans le [README de l'analyse](../analysis/README.md).

## Entrée de la figure 2

[`suivi_23_11_prediction.csv`](suivi_23_11_prediction.csv) contient les effets prédits à partir des sous-étapes et les effets mesurés sur l'exécution entière (64 cellules du lot B). [`fig_suivi_23_11.py`](../analysis/fig_suivi_23_11.py) l'a produit. Le générateur de la figure 2 lit directement la copie publiée ici.

## Résultats historiques

| Fichiers | Origine |
|---|---|
| `summary_*.csv`, `run_report.md` | Premier pipeline d'analyse. |
| `comparaison_liu_*.csv` | Comparaison de plausibilité avec Liu et al. |
| `suivi_complet_*.csv`, `suivi_16_11_*.csv` | Suivi du 16 novembre. |
| `suivi_23_11_*.csv`, `native_substage_two_sequences_v1_*.csv` | Suivi du 23 novembre et analyse du lot B. |
