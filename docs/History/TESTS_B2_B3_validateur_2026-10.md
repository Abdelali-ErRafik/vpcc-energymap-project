> **Archived (October 2026, French).** The original `tests/README.md`: the guide to the validator and statistics tests (tasks B2 and B3). Still accurate for those tests; the current suite is larger, see `tests/README.md`. Links below are relative to `tests/`.

---

# Tests — tâches B2 et B3

```bash
pip install -r requirements.txt     # pytest est inclus
pytest tests/ -v
```

Attendu : **34 tests passés** — 19 pour le validateur (B2), 15 pour les
statistiques (B3).

| Fichier | Couvre |
|---|---|
| [`test_validate.py`](test_validate.py) | [`analysis/validate.py`](../analysis/validate.py) — les 9 contrôles |
| [`test_stats.py`](test_stats.py) | [`analysis/stats.py`](../analysis/stats.py) — IC 95 %, agrégation, énergie |

---

## Pourquoi tester un validateur

[`analysis/validate.py`](../analysis/validate.py) est un détecteur d'erreurs. Un détecteur
cassé ne crie pas : il affiche `RESULTAT : valide.` sur des données fausses, et on le croit.

Ces tests vérifient qu'il sait dire **NON**. Chacun fabrique un CSV minuscule portant
**une seule** violation, puis vérifie que le validateur la rejette — une à la fois, pour
qu'un test qui échoue désigne une fonction précise.

Les CSV sont écrits dans un dossier temporaire fourni par pytest (`tmp_path`), détruit
après chaque test. **Les fichiers de `data/raw/` ne sont jamais lus ni modifiés.**

---

## Couverture — les 9 contrôles du livrable

| # | Contrôle | Test |
|---|---|---|
| 1 | Colonnes obligatoires | `test_colonne_manquante_est_rejetee` |
| 2 | Noms d'étape hors liste fermée | `test_nom_etape_inconnu_est_rejete` |
| 3 | Durées nulles, négatives, non numériques | `test_duree_invalide_est_rejetee` (×3) |
| 4 | Doublons (run, gof, étape) | `test_doublon_est_rejete` |
| 5 | **`energy_j = 0`** | `test_energie_zero_est_rejetee` |
| 6 | `energy_domain` obligatoire si énergie | `test_energie_sans_domaine_est_rejetee` |
| 7 | Exécutions incomplètes | `test_execution_incomplete_est_signalee` |
| 8 | Lien avec `run_metadata` | `test_run_id_orphelin_est_rejete` |
| 9 | Ordre d'exécution non randomisé | `test_ordre_groupe_est_signale` |

### Les tests qui vérifient l'inverse

Un validateur qui refuse tout est aussi inutile qu'un qui accepte tout. Ces tests-là
vérifient qu'il sait aussi dire **OUI** :

- `test_donnees_propres_sont_acceptees` — sans lui, tous les autres passeraient avec un
  `return False` écrit en dur
- `test_energie_vide_est_acceptee` — **vide ≠ zéro.** Les mesures Windows ont `energy_j`
  vide (RAPL inaccessible sans droits admin) : elles doivent passer
- `test_ordre_alterne_ne_declenche_pas_l_alerte` — sinon l'alerte n°9 se déclencherait sur
  toutes les données, y compris correctement randomisées, et deviendrait un bruit ignoré

---

## Vérifier que les tests servent à quelque chose

Un test qui n'a jamais échoué n'a rien prouvé. Pour s'en convaincre, casser volontairement
le contrôle central dans [`analysis/validate.py`](../analysis/validate.py) :

```python
zeros = df[(~is_blank) & (numeric == 0)]
if False:          # au lieu de : if len(zeros):
```

`pytest tests/ -q` doit alors afficher :

```
FAILED tests/test_validate.py::test_energie_zero_est_rejetee
1 failed, 18 passed
```

Le validateur saboté affiche `RESULTAT : valide.` sur des données contenant `energy_j = 0` —
c'est précisément la panne silencieuse que ces tests rendent impossible. **Rétablir le code
ensuite.**

---

## B3 — les statistiques

### Pourquoi ces tests sont encore plus critiques

Un validateur cassé affiche « valide » à tort : c'est grave, mais visible si on le cherche.

Une statistique cassée produit des nombres **d'apparence parfaitement normale**. Un
intervalle de confiance deux fois trop étroit ne se voit pas à l'œil nu — il se voit à la
soutenance, quand quelqu'un refait le calcul.

### Ce qui est vérifié

| Propriété | Test |
|---|---|
| Valeurs identiques → intervalle nul | `test_ci95_valeurs_identiques_donne_zero` |
| **n=1 → NaN, jamais 0** | `test_ci95_une_seule_mesure_donne_nan_pas_zero` |
| Plus de dispersion → intervalle plus large | `test_ci95_plus_de_dispersion_...` |
| Plus d'exécutions → intervalle plus étroit | `test_ci95_plus_de_mesures_...` |
| Calcul exact, vérifié à la main | `test_ci95_encadre_bien_la_moyenne` |
| **Les GOF d'une exécution = 1 observation** | `test_les_gof_d_une_execution_comptent_pour_une_seule_observation` |
| **`energy_j` vide ne baisse pas la moyenne** | `test_energie_vide_ne_tire_pas_la_moyenne_vers_le_bas` |
| Exécution sans énergie → NaN, pas 0 | `test_execution_entierement_non_mesuree_reste_nan` |
| Fedora et Windows jamais mélangés | `test_les_plateformes_ne_sont_jamais_melangees` |
| Les parts totalisent 100 % | `test_les_parts_totalisent_cent_pour_cent` |

### Le même sabotage, côté statistiques

Dans [`analysis/stats.py`](../analysis/stats.py), retirer `min_count=1` :

```python
.sum())            # au lieu de : .sum(min_count=1))
```

`pytest tests/ -q` affiche alors :

```
FAILED test_energie_vide_ne_tire_pas_la_moyenne_vers_le_bas
FAILED test_execution_entierement_non_mesuree_reste_nan
2 failed, 32 passed
```

**Le plus instructif :** `python analysis/stats.py --metric energy_j` continue d'afficher un
tableau d'apparence normale, avec les mêmes chiffres et aucun avertissement. Sans `min_count=1`,
une somme entièrement vide vaut `0` en pandas — et chaque exécution Windows apparaîtrait avec
0 J, écrasant les moyennes d'énergie. Seuls les tests voient la différence. **Rétablir le code
ensuite.**
