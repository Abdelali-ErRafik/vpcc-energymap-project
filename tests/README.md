# Tests — tâche B2

```bash
pip install -r requirements.txt     # pytest est inclus
pytest tests/ -v
```

Attendu : **19 tests passés**.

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
