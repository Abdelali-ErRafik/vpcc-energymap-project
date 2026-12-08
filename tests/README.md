# Tests

```bash
pip install -r requirements.txt
pytest tests -q          # 415 tests avec un arbre TMC2 présent, moins d'une minute
```

La suite vérifie le code d'analyse, les nombres et les figures de l'article et la logique des programmes de mesure, pas TMC2 lui-même. Sur un clone propre (ni arbre TMC2, ni compilateur), 329 tests réussissent, 93 se sautent d'eux-mêmes et aucun n'échoue.

| Groupe | Fichiers |
|---|---|
| nombres de l'article | `test_article_chiffres.py` : recalcule les nombres tapés dans le texte anglais à partir de `results/article/*.csv` et des mesures brutes, et exige leur présence mot pour mot dans le texte. Son écriture a révélé six imprécisions dans le texte, maintenant corrigées. |
| article, deux langues | `test_article_langues.py` : le texte français doit être égal à l'anglais sur chaque nombre, référence, étiquette, figure et tableau, et aucun mot anglais ne doit rester dans la prose française. |
| figures de l'article | `test_article_figures.py` : aucune barre d'erreur coupée par le cadre, sous-étapes aux intervalles courts peu fiables hachurées, M4 déclaré *a posteriori* et calibré sur quatre encodages. Il construit les figures sans les dessiner. |
| statistiques et incertitude | `test_stats.py`, `test_incertitude.py`, `test_mesure_fine.py`, `test_courbes_parametres.py` |
| contrat des données | `test_validate.py`, `test_pipeline.py`, `test_stage_energy_filter.py` |
| programmes de mesure et campagnes | `test_native_substages.py`, `test_parameter_sweep.py`, `test_bdrate_k.py`, `test_campagne_bdrate_reprise.py`, `test_robustesse_runners.py`, `test_chemins_ply.py` |
| instrumentation | `test_instrumentation_files.py` (application du patch et contrôle des empreintes) |

Les tests des rapports de suivi hebdomadaires et des anciens convertisseurs de format ne sont pas publiés : ils demandent des dossiers de données et des documents qui ne sont pas dans ce dépôt.

## Tests qui se sautent d'eux-mêmes

Un test qui a besoin de quelque chose que cette machine n'a pas est sauté, pas échoué :

- `test_native_substages.py` compile la sonde C++ du compteur et a besoin de `g++`.
- `test_campagne_bdrate_reprise.py` (86 tests) lit les fichiers de configuration propres à TMC2 : il lui faut donc un arbre TMC2 à la racine du dépôt.
- Cinq tests de `test_instrumentation_files.py` utilisent de vrais arbres amont : trois rejouent l'instrumentation, un vérifie que TMC2 écrit le flux d'atlas après l'encodeur proprement dit, un que les sources de l'encodeur ne contiennent aucun code GPU. `TMC2_UPSTREAM` est un clone de `MPEGGroup/mpeg-pcc-tmc2` au commit `d47e6ce`. `HM_PRISTINE_RDO` est un clone de HM au tag `HM-16.20+SCM-8.8` avec le patch `dependencies` de TMC2 pour `with_RDO` appliqué.

Lancer `pytest tests -q -rs` pour voir lesquels ont été sautés et pourquoi.

## Effets de bord

`test_pipeline.py` écrit dans les vrais dossiers `results/` et `data/` : il réécrit la ligne de date de `results/run_report.md` et crée `data/processed/`. Annuler les deux avant de commiter.

## Pourquoi le validateur est testé

Le validateur des fichiers de mesure est un détecteur d'erreurs, et un détecteur en panne ne se plaint pas : il affiche « valide » sur des données fausses. Ses tests construisent chacun un minuscule CSV avec une seule violation et vérifient qu'il est rejeté, plus les vérifications inverses (des données propres sont acceptées).
