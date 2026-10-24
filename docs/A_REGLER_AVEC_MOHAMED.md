# Trois points à régler — le point 3 est urgent

> Points 1 et 2 relevés en examinant les commits `98c6543` et `d299264` poussés par Mohamed
> le 15/10. **Point 3 ajouté le 24/10** : Mohamed a envoyé de premières vraies mesures par un
> canal hors Git (`energymap_runs.csv`, 5 exécutions) — archivées dans
> `data/incoming/energymap_runs_mohamed_20261024.csv`. Bonne nouvelle : TMC2 compile et
> produit des chiffres cohérents. Mauvaise nouvelle : le format ne correspond pas au contrat,
> et le point 1 (commit TMC2) n'a **toujours pas été réglé** — il a mesuré avec `7e79331a`,
> le même commit introuvable signalé il y a six jours.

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

Si le commit mesuré n'est pas celui du contrat, le classement des goulots n'est plus
attribuable à la version de référence du codec — et toute comparaison future avec un autre
commit (nôtre, ou celui d'une mesure ultérieure) devient impossible à interpréter. Ce point
reste critique même après l'abandon de la comparaison 2-plateformes (24/10, voir note en tête
de ce document) : c'est la cohérence interne des mesures de Mohamed qui est en jeu, pas une
comparaison entre machines.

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
R002,fedora,loot,...,yes,,,,etape trop courte pour RAPL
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

---

## Point 3 — Les premières mesures reçues, et pourquoi elles ne passent pas encore

### Le fichier

`energymap_runs.csv`, reçu le 24/10 hors Git, archivé dans
[`data/incoming/energymap_runs_mohamed_20261024.csv`](../data/incoming/energymap_runs_mohamed_20261024.csv).
5 exécutions, toutes `longdress`, `ctc-r3-ai`, `frameCount=10`, `repeat` 1 à 5, sur Fedora
(`MOHAMED-MSF`).

### Ce qui est bon, et vaut d'être dit d'abord

**TMC2 compile et tourne.** Les temps et l'énergie sont stables sur les 5 répétitions
(durée 357,7–362,8 s, puissance moyenne 12,17–12,41 W, `patch_generation` 81,6–82,2 s) —
aucune dérive visible entre la 1ʳᵉ et la 5ᵉ. La somme des étapes instrumentées couvre 92 % du
temps total mesuré (333,0 s sur 362,8 s), ce qui est cohérent : le reste est du montage/E-S non
instrumenté. **L'instrumentation elle-même est solide.**

### Trois problèmes, par ordre d'urgence

**1. Le commit TMC2 n'a pas changé — toujours `7e79331a`.**
C'est le point 1 ci-dessus, non résolu depuis le 18/10. Si ces mesures sont sur un code
différent de `d47e6ce8` (= `release-v25.0`, notre contrat), elles ne sont pas comparables au
contrat validé, ni à une éventuelle mesure future sur le bon commit. **Ne pas lancer le lot
complet avant d'avoir réglé ceci** — sinon tout est à refaire.

**2. Le format est en colonnes larges, pas en lignes — et plus fin que notre contrat.**
Notre `stage_measurements.csv` attend une ligne par `(run, gof, stage)` avec 7 noms d'étape
fermés. Son fichier a une colonne `stage_<nom>_wall_ms` par sous-étape, avec **19 noms**, pas
7 :

```
patch_generation, patch_packing,
occupancy_map_generation, occupancy_video_generation, occupancy_video_encoding,
geometry_video_generation, geometry_video_encoding_d0, geometry_video_encoding_d1,
attribute_video_generation, attribute_video_encoding_t0,
point_cloud_reconstruction_call1 … call10
```

Deux choses à remarquer avant de parler de « non-conformité » :

- `point_cloud_reconstruction_call1` à `call10` correspond exactement à `frame_count=10` —
  **un appel par frame**, pas dix étapes distinctes. Leur somme (774,4 ms) est notre
  `reconstruction`.
- Il n'y a **aucune colonne `video_encoding` séparée** : le codage HEVC est réparti dans
  `*_video_encoding` à l'intérieur de chaque flux (occupancy, geometry, attribute). C'est en
  fait **plus précis** que notre catégorie unique — mais ça veut dire que notre étape
  `video_encoding` n'a pas d'équivalent 1-pour-1, elle est la somme de trois sous-mesures.

**Proposition de correspondance** (à valider avec lui avant de convertir quoi que ce soit) :

| Notre étape (contrat) | Ses colonnes à sommer |
|---|---|
| `patch_generation` | `patch_generation` |
| `packing` | `patch_packing` |
| `occupancy` | `occupancy_map_generation` + `occupancy_video_generation` |
| `geometry_image` | `geometry_video_generation` |
| `attribute_image` | `attribute_video_generation` |
| `video_encoding` | `occupancy_video_encoding` + `geometry_video_encoding_d0` + `geometry_video_encoding_d1` + `attribute_video_encoding_t0` |
| `reconstruction` | somme de `point_cloud_reconstruction_call1` … `call_N` (N = `frame_count`) |

**3. `elapsed_s` entre répétitions ≈ 0,1 s — pas les 120 s de cooldown exigés.**
Notre harness (`harness/runner.py:48`) impose `COOLDOWN_S = 120` entre deux exécutions pour
repartir du même état thermique. Ici les 5 répétitions se suivent avec un écart de 0,09 à
0,11 s. **Les chiffres ne montrent pas de dérive sur ce lot** (voir plus haut), donc rien n'est
perdu — mais rien ne garantit que ça tienne sur un lot complet à 4 séquences, 2 conditions, et
plusieurs heures d'affilée. Le risque documenté (`docs/PLAN_EQUIPE_ENERGYMAPPING.md`) est
jusqu'à 84 % de faux positifs sur un ordre groupé avec throttling.

### Ce qu'il faut de sa part avant le lot complet

- [ ] Confirmer la provenance de `7e79331a`, ou repointer sur `d47e6ce8`
- [ ] Valider (ou corriger) la table de correspondance ci-dessus
- [ ] Activer le cooldown de 120 s entre exécutions, et idéalement l'ordre randomisé entre
      séquences/conditions prévu par `harness/runner.py`
- [ ] Pousser via Git désormais (`data/raw/*.csv`), pas par un canal hors dépôt — sinon
      aucune trace de version n'accompagne les mesures

### Ce qui est fait de notre côté, dès maintenant

Un script de conversion (`scripts/convert_mohamed_format.py`) qui applique la table ci-dessus
et produit un `stage_measurements.csv` + `run_metadata.csv` conformes au contrat. **Testé de
bout en bout** : `analysis/validate.py` accepte le résultat (35 lignes, 5 exécutions, 0 échec —
1 seul avertissement attendu sur `run_index`, qu'il ne fournit pas). `analysis/stats.py` tourne
dessus et produit un vrai classement des goulots :

```
1. video_encoding   232706 ms ± 2256   (70.5 %)   n=5
2. patch_generation  81890 ms ±  374   (24.8 %)   n=5
3. attribute_image   11400 ms ±   85   ( 3.5 %)   n=5
4. geometry_image     2924 ms ±   33   ( 0.9 %)   n=5
5. reconstruction      762 ms ±   10   ( 0.2 %)   n=5
6. packing              113 ms ±    1   ( 0.0 %)   n=5
7. occupancy              58 ms ±    0   ( 0.0 %)   n=5
```

**Deux recoupements positifs**, consignés dans `docs/D2_VERIFICATION_REFERENCES.md` :

- Liu et al. 2019 attribue la lenteur de TMC2 au coût de l'encodeur HEVC (p. 12) —
  cohérent avec `video_encoding` à 70,5 % ici, le plus gros poste de loin.
- Le temps total mesuré (362,8 s pour 10 frames) est bien **inférieur** à la borne naïve
  « 10 × 170 s » extrapolée depuis une frame isolée (Liu, nos séquences) — attendu, puisque
  l'encodage multi-frames amortit le coût HEVC au lieu de le payer dix fois. Pas d'absurdité
  d'ordre de grandeur, pas de piège de configuration visible sur ce lot.

**Cela reste un essai de lecture**, pas un remplacement des fichiers officiels de `data/raw/` :
tant que la table STAGE_MAP n'est pas confirmée par Mohamed (en particulier le regroupement
`video_encoding` et le traitement de `reconstruction` comme somme de N appels), ces chiffres
ne doivent pas être cités comme résultat final. Mais ils montrent que **l'ensemble de la
chaîne — mesure, conversion, validation, stats — fonctionne sur de vraies données.**

---

## Réponses attendues — point 3

- [ ] D'où vient `7e79331a` (toujours en suspens depuis le 18/10) ?
- [ ] La table de correspondance ci-dessus est-elle correcte ?
- [ ] Peux-tu repasser par Git pour les prochains envois ?

**Réponse de Mohamed :** _(à compléter)_
