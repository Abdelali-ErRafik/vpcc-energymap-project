# Deux points à régler avant les premières mesures

> Relevés en examinant les commits `98c6543` et `d299264` poussés par Mohamed le 15/10.
> Les deux touchent au contrat gelé le 15/10 — autant les traiter maintenant plutôt
> qu'après avoir produit des mesures.

---

## Point 1 — Le sous-module TMC2 ne pointe pas sur le commit convenu

### Le constat

```
Contrat (docs/DATA_SCHEMA.md, README) : d47e6ce879206b8a7881ecabce9e1ad2e8254a38
Sous-module external/mpeg-pcc-tmc2    : 7e79331a66de83dc4af57a0a14c97c29d73e7028
```

**Vérifié le 18/10 sur le dépôt officiel `github.com/MPEGGroup/mpeg-pcc-tmc2` :**

- `d47e6ce8` = `HEAD`, `refs/heads/master` **et** `refs/tags/release-v25.0`
- `7e79331a` = **introuvable** parmi les 56 tags publiés, ni dans `master`

### Pourquoi ça compte

Si les deux machines ne compilent pas le même code, la comparaison Fedora/Windows perd sa
base, et le classement des goulots n'est plus attribuable au codec.

### Ce qu'il faut savoir

Ce n'est pas forcément une erreur. Trois explications possibles :

1. le sous-module vient d'un **fork ou d'un miroir** (gitlab MPEG, copie locale) ;
2. c'est un **commit local** non poussé ;
3. c'est une version **antérieure** récupérée autrement.

**Question pour Mohamed :** d'où vient `7e79331a` ? Si ce n'est pas `release-v25.0`, soit on
repointe le sous-module sur `d47e6ce8`, soit on met à jour le contrat pour adopter son commit —
mais les deux doivent viser **le même**.

Pour vérifier de son côté :

```bash
cd external/mpeg-pcc-tmc2
git log -1 --format="%H %d %s"
git remote -v
```

---

## Point 2 — L'énergie au niveau de l'exécution n'a pas de case

### Sa remarque, telle qu'il l'a écrite

> *« `run_metadata.csv` ne contient pas de champ dédié à l'énergie totale de l'exécution. Si
> l'énergie est mesurée pour l'exécution entière, envisager d'ajouter un enregistrement
> d'énergie au niveau run, ou des champs explicitement convenus, avant de geler le schéma.
> Ne pas répartir l'énergie totale entre les étapes au prorata de leur durée et l'étiqueter
> comme mesure directe. »*

### Il a raison, et c'est une incohérence de notre schéma

Notre propre règle dit :

> *Si le compteur est trop lent pour une étape, on mesure l'énergie sur **l'exécution entière**
> et on publie les temps par étape séparément.*

Or **aucune colonne ne permet actuellement de stocker cette énergie d'exécution**. La règle de
repli est écrite, mais le format ne la rend pas applicable.

### Proposition : trois colonnes dans `run_metadata.csv`

| Colonne | Type | Description |
|---|---|---|
| `run_energy_j` | décimal ou **vide** | Énergie de l'exécution entière, en joules. Vide = non mesurée. |
| `run_energy_domain` | `pkg` \| `pp0` \| `dram` ou vide | Domaine RAPL. Vide si `run_energy_j` est vide. |
| `run_energy_method` | texte ou vide | Comment elle a été obtenue (ex. `rapl_delta_start_end`). |

Exemple :

```csv
run_id,platform,sequence,...,ac_power,run_energy_j,run_energy_domain,run_energy_method,notes
R001,fedora,loot,...,yes,1842.6,pkg,rapl_delta_start_end,
W014,windows,loot,...,yes,,,,frameCount reduit (15W)
```

Cela permet le cas que la règle prévoit déjà : **les étapes trop courtes gardent `energy_j`
vide dans `stage_measurements.csv`, et l'énergie réelle existe au niveau de l'exécution.**
Aucune valeur n'est fabriquée, et rien n'est perdu.

### Ce que ça implique si on accepte

- `docs/DATA_SCHEMA.md` → ajouter les trois colonnes
- `analysis/schema.py` → les ajouter à `METADATA_COLUMNS`
- `analysis/validate.py` → un contrôle de plus : `run_energy_j = 0` rejeté, domaine exigé si
  une valeur est présente — la même règle que pour les étapes
- `scripts/make_synthetic_data.py` → produire les colonnes
- `analysis/figures.py` → la figure 2 peut enfin tracer « énergie totale par exécution » quand
  l'attribution par étape n'est pas valide, ce que son plan initial demandait déjà

**Les deux fichiers sont mis à jour dans le même commit**, comme le contrat l'exige.

---

## Réponses attendues

### Point 1 — commit TMC2

- [ ] D'où vient `7e79331a` ?
- [ ] On aligne sur `d47e6ce8` (= `release-v25.0`), ou on adopte le sien et on met à jour le contrat ?

**Réponse de Mohamed :** _(à compléter)_

### Point 2 — énergie au niveau exécution

- [ ] D'accord pour ajouter `run_energy_j`, `run_energy_domain`, `run_energy_method` ?

**Réponse de Mohamed :** _(à compléter)_

---

## Au passage — ce qui va bien

Ses notes montrent qu'il a identifié **les mêmes frontières d'étapes** que nous en lisant le
code, indépendamment :

> *Stage one: segmentation · Stage two: segment placement and packing · Stage three: occupancy
> map generation and encoding · Stage four: geometry image generation and encoding · Stage
> five: attribute generation and encoding*

Et il a relevé seul la cascade de configuration (`common → condition → sequence → rate`, les
derniers fichiers écrasant les précédents) — c'est exactement le piège qui impose la tâche A6.
