# Analyse

Code Python qui transforme les mesures de [`../data/`](../data/README.md) en modèles, figures et tableaux de l'article, plus les scripts des anciens suivis hebdomadaires. Tout se lance depuis la racine du dépôt. Les commentaires et les docstrings sont en français pour la plupart.

## La chaîne de l'article (à lancer dans cet ordre)

| Étape | Script | Lit → écrit |
|---|---|---|
| 1 | [`article_donnees.py`](article_donnees.py) | les trois lots (`LOTS` en haut du fichier) → `results/article/runs.csv` (une ligne par encodage), `stages.csv` (une ligne par encodage et par étape). S'arrête s'il manque une étape ou un total d'encodeur. |
| 1b | [`article_surcout_threads.py`](article_surcout_threads.py) | lots D (threads) et E (coût des sondes) → `results/article/threads_effets.csv`, `surcout_paires.csv`, `surcout_resume.csv`. `--threads-dir` et `--overhead-dir` désignent d'autres dossiers. S'arrête sur tout encodage échoué, grille incomplète, flux binaire différent ou binaire étranger. |
| 2 | [`article_modele_cout.py`](article_modele_cout.py) | modèles de coût M0–M4, une séquence laissée de côté à tour de rôle → `results/article/modele_*.csv` |
| 3 | [`article_ablations.py`](article_ablations.py) | ablations et analyse des erreurs de M4 → `results/article/ablation_*.csv`, `erreurs_m4.csv` |
| 4 | [`article_figures.py`](article_figures.py) | `results/article/*.csv`, mesures brutes des lots A et C pour la dérive, CSV du lot B ci-dessous → `figures/article/pdf/*.pdf` et `figures/article/apercu/*.png` (`python analysis/article_figures.py fig5` redessine la figure 12 de l'article) |
| 5 | [`article_tables.py`](article_tables.py) | `results/article/*.csv` → `paper/tables/*.tex` |

Les étapes 4 et 5 acceptent `--lang fr` et écrivent alors les figures françaises dans `figures/article/pdf_fr/` et les tableaux français dans `paper/tables_fr/`. [`article_lang.py`](article_lang.py) contient tous les textes français des figures et des tableaux et refuse de terminer si un texte anglais visible n'a pas de traduction. [`article_style.py`](article_style.py) est importé par le script des figures : largeurs de figure (3,4 in et 6,4 in, dessinées à leur taille finale et incluses à l'échelle 1:1), polices et les trois palettes de couleurs (étapes, séquences, paramètres).

La figure 2 utilise [`results/suivi_23_11_prediction.csv`](../results/suivi_23_11_prediction.csv). Ce fichier versionné provient de la validation des sous-étapes sur le lot B dans [`fig_suivi_23_11.py`](fig_suivi_23_11.py). Pour régénérer les figures de l'article, le script utilise directement le CSV fourni.

Le protocole du modèle de coût (critères de succès C1–C4, écrits avant de lancer les modèles) est dans [`../paper/PROTOCOLE_MODELE_COUT.md`](../paper/PROTOCOLE_MODELE_COUT.md).

**Seuls les six scripts `article_*.py` ci-dessus forment la chaîne de reproduction.** Tout ce qui suit est conservé comme trace des suivis hebdomadaires et du premier pipeline. Plusieurs de ces scripts lisent d'anciennes données de pilotes ou écrivent des documents de suivi qui ne sont pas publiés dans ce dépôt : ils ne s'exécutent donc pas tous depuis un clone propre.

## Rapports de suivi (16 et 23 novembre)

| Script | Produit |
|---|---|
| `fig_suivi_16_11.py`, `fig_suivi_complet.py`, `fig_lisibles.py`, `doc_suivi_complet.py` | figures et document de suivi du 16 novembre (non publié), à partir du lot A |
| `fig_suivi_23_11.py`, `doc_suivi_23_11.py` | figures et document de suivi du 23 novembre (non publié), à partir du lot B. Le document cite des numéros de ligne du source de TMC2 : le régénérer demande TMC2 amont (commit `d47e6ce`) extrait sous le nom `mpeg-pcc-tmc2-clean/` à la racine du dépôt. |
| `analyse_native_two_sequences.py` | analyse des paramètres et figures par étape et sous-étape du lot B |
| `bdrate_k.py` | Analyse de la campagne BD-rate de `k` = 8 contre 16, hors du périmètre de l'article. |

## Autres scripts de figures et d'analyse

`fig_courbes_parametres.py` (une métrique en fonction de chaque paramètre), `fig_etapes_vpcc.py` (sept étapes découpées en sous-modules), `fig_parametres.py` (le QP commande l'énergie), `fig_rate_cost.py` (coût en fonction du débit), `fig_validation.py` (figures de validation pour relecture).

## Comparaison avec Liu et al. (2019)

`compare_liu2019.py`, `tables_liu.py`, `fig_compare_liu.py` : vérification de plausibilité de notre configuration contre une étude publiée.

## Premier pipeline (octobre, contrat CSV)

La première version de l'analyse, construite autour d'un contrat CSV fixe entre les deux auteurs.

| Script | Rôle |
|---|---|
| `schema.py` | le contrat (colonnes, liste fermée des noms d'étapes) |
| `validate.py` | validateur des fichiers de mesure ; le pipeline s'arrête s'il échoue |
| `stats.py`, `stats_detailed.py` | moyennes, intervalles à 95 %, classement par étape ; détail à l'intérieur des sept étapes |
| `figures.py`, `palette.py`, `incertitude.py` | les premières figures ; palette validée ; règle pour dessiner l'incertitude absente |
| `pipeline.py` | enchaîne validation → consolidation → tableaux → figures en une seule commande |
