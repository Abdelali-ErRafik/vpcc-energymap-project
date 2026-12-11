# Figures de l'article

Le script [`analysis/article_figures.py`](../../analysis/article_figures.py) lit `results/article/*.csv`. Il lit aussi le [CSV de validation des sous-étapes](../../results/suivi_23_11_prediction.csv) pour la figure 2 et les `results.csv` des lots A et C pour la dérive (figure 3). Chaque figure est dessinée à sa largeur d'impression finale (3,4 in pour une colonne, 6,4 in pour la pleine largeur).

- [`pdf/`](pdf) et [`pdf_fr/`](pdf_fr) contiennent les figures vectorielles utilisées par LaTeX, en anglais et en français.
- [`apercu/`](apercu) et [`apercu_fr/`](apercu_fr) contiennent leurs aperçus PNG.

| Figure dans l'article | Fichier | Montre |
|---|---|---|
| 1 | `fig0_pipeline` | pipeline de l'encodeur TMC2 avec la part d'énergie de chaque étape |
| 2 | `fig10_substage_validation` | effet sur l'exécution entière prédit à partir d'une sous-étape, contre l'effet mesuré |
| 3 | `fig9_drift` | écart de chaque encodage de référence en fonction du temps écoulé |
| 4 | `fig6_replication_across_lots` | effets relatifs des paramètres dans le lot A contre le lot C |
| 5 | `fig1_energy_time_by_stage` | énergie et temps par étape, quatre séquences |
| 6 | `fig2_substage_shares` | parts des sous-étapes dans la génération des patches et dans les deux encodages HM |
| 7 | `fig3_power_per_stage` | puissance moyenne du package par étape |
| 8 | `fig8_sensitivity_curves` | énergie de l'encodeur en fonction de chacun des quatre paramètres |
| 9 | `fig4_factor_importance` | étendue de la variation d'énergie produite par chaque paramètre |
| 10 | `fig7_energy_quality_tradeoff` | variation du PSNR de géométrie contre variation de l'énergie |
| 11 | `fig11_threads` | variation du temps, de l'énergie et de la puissance par rapport à un thread (lot D) |
| 12 | `fig5_prediction_error` | erreurs des modèles de coût sur la séquence tenue à l'écart |

Les numéros de figure sont ceux de l'article ; les noms de fichier gardent leur numérotation d'origine. `pdf_fr/` et `apercu_fr/` contiennent les mêmes figures avec le texte en français et les virgules décimales (`--lang fr`).

Conventions de lecture, protégées par [`tests/test_article_figures.py`](../../tests/test_article_figures.py) :

- Figures 2 et 4 : les limites des axes sont calculées à partir des extrémités des barres d'IC à 95 %, de sorte qu'aucune barre n'est coupée par le cadre.
- Figure 6, panneau (a) : les trois barres hachurées sont les sous-étapes que le protocole marque `short_intervals_unreliable` (17–35 % de la somme brute, selon la séquence) ; à lire comme indicatives.
- Figure 12 : M0 à M3 ne voient jamais la séquence tenue à l'écart ; M4 (hachuré, *a posteriori*) est calibré sur quatre encodages de référence de cette séquence, qui sont exclus du panneau (b). La ligne tiretée à 25 % est le seuil fixé à l'avance pour H2 (énergie de l'encodeur) ; C2 l'applique à chaque étape principale.

Depuis la racine, `python analysis/article_figures.py --lang fr fig10` redessine la figure 2 en français. Le script utilise le numéro du fichier (`fig10` dans ce cas). Les tailles, polices et palettes sont dans [`analysis/article_style.py`](../../analysis/article_style.py).
