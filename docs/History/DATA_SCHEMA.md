# Schéma de données — le contrat

> ## ✅ GELÉ — 15 octobre 2026
>
> **Tâche B1 close.** Schéma validé par **Mohamed Moussaid** et **Abdelaali ER-Rafik**.
> Les trois divergences au plan initial ont été acceptées sans réserve — trace et
> justifications dans [`SCHEMA_A_VALIDER.md`](SCHEMA_A_VALIDER.md).
>
> Ce fichier est le **contrat de référence** : l'instrumentation l'émet, l'analyse le lit.
> Aucun des deux ne bloque l'autre désormais.
>
> ⚠️ **Tout changement se discute avant d'être commité**, et met à jour `DATA_SCHEMA.md`
> et `analysis/schema.py` **dans le même commit**.
>
> **Mise à jour du 24 octobre 2026** : la comparaison 2-plateformes (Fedora vs Windows) est
> abandonnée. RAPL est bloqué sur Windows sans droits administrateur, et compiler TMC2 sous
> Windows n'aurait servi qu'à cette comparaison. `PLATFORMS` ne contient plus que `fedora` —
> voir [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md) et
> [`SUIVI_26_10_2026.md`](SUIVI_26_10_2026.md) pour le raisonnement complet.

---

## Pourquoi deux fichiers

Séparer **ce qui a été mesuré** (une ligne par étape) de **comment l'expérience était configurée**
(une ligne par exécution). Les mélanger produit des moyennes trompeuses.

Le lien entre les deux est `run_id`.

---

## `data/raw/stage_measurements.csv`

Une ligne = **un (run × gof × étape)**.

| Colonne | Type | Obligatoire | Description |
|---|---|---|---|
| `run_id` | texte | ✅ | Identifiant unique de l'exécution. Lie à `run_metadata.csv`. |
| `platform` | `fedora` | ✅ | Plateforme de mesure (une seule, voir note du 24/10 ci-dessus). |
| `gof_id` | entier ≥ 0 | ✅ | Index du Group-Of-Frames. **Pas un numéro de frame.** |
| `stage` | voir liste fermée | ✅ | Nom de l'étape mesurée. |
| `wall_ms` | décimal > 0 | ✅ | Temps horloge (wall-clock), en millisecondes. |
| `user_ms` | décimal > 0 | ✅ | Temps CPU utilisateur cumulé sur tous les threads. |
| `energy_j` | décimal ou **vide** | ❌ | Énergie en joules. **Vide = non mesuré. Jamais `0`.** |
| `energy_domain` | `pkg` \| `pp0` \| `dram` ou vide | ❌ | Domaine RAPL mesuré. Vide si `energy_j` est vide. |

### Exemple

```csv
run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain
R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg
R001,fedora,0,packing,1876.2,1901.4,24.1,pkg
R001,fedora,0,occupancy,742.9,760.2,9.6,pkg
R001,fedora,0,geometry_image,4120.7,15330.8,54.2,pkg
R001,fedora,0,attribute_image,4890.3,18112.6,64.7,pkg
R001,fedora,0,video_encoding,52310.8,201447.2,701.3,pkg
R001,fedora,0,reconstruction,2210.4,2302.1,28.9,pkg
```

`energy_j` et `energy_domain` restent **vides** chaque fois que l'énergie n'a pas été mesurée
pour cette étape (compteur RAPL trop lent pour la durée de l'étape, par exemple). Ce vide est
une information, pas une absence de données à combler — voir la règle de repli au niveau
exécution dans [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md).

---

## `data/raw/run_metadata.csv`

Une ligne = **une exécution**.

| Colonne | Type | Description |
|---|---|---|
| `run_id` | texte | Clé primaire, référencée par `stage_measurements.csv`. |
| `platform` | `fedora` | Doit correspondre aux lignes de mesure. |
| `sequence` | texte | `loot`, `longdress`, `soldier`, … |
| `config_id` | texte | Ex. `ctc-r3-ai` (rate point + condition). |
| `frame_count` | entier | Nombre de frames encodées. |
| `gof_size` | entier | Taille du Group-Of-Frames (32 par défaut dans TMC2). |
| `threads` | entier | Valeur de `nbThread`. |
| `repeat` | entier ≥ 1 | Numéro de la répétition de cette configuration. |
| `run_index` | entier | **Position dans l'ordre randomisé**, pas l'ordre de saisie. |
| `seed` | entier | Graine du mélange aléatoire. |
| `tmc2_commit` | texte | Hash court du commit TMC2. |
| `compiler` | texte | Ex. `gcc-14.2`, `msvc-19.4x`. |
| `cpu` | texte | Modèle du processeur. |
| `os` | texte | Ex. `Fedora 44`, `Win11 26300`. |
| `ac_power` | `yes` \| `no` | Sur secteur ou sur batterie. |
| `notes` | texte libre | Écarts au protocole, incidents. |

### Exemple

```csv
run_id,platform,sequence,config_id,frame_count,gof_size,threads,repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes
R001,fedora,loot,ctc-r3-ai,16,32,4,1,7,20261013,d47e6ce8,gcc-14.2,i7-XXXX,Fedora 44,yes,
```

---

## Noms d'étapes — liste fermée

```
patch_generation
packing
occupancy
geometry_image
attribute_image
video_encoding
reconstruction
```

Le validateur **rejette** tout autre nom. Ce n'est pas de la rigidité : un nom libre fait
silencieusement disparaître une étape des statistiques.

### Si une étape ne peut pas être isolée

C'est prévu par le sujet. Procédure :

1. Regrouper avec l'étape **contiguë**, jamais une étape éloignée.
2. Ajouter le nom groupé à cette liste, dans ce fichier.
3. Documenter **pourquoi** (ex. « durée sous le plancher de résolution du compteur »).
4. Prévenir l'autre — c'est un changement de contrat.

---

## Règles non négociables

### 1. `energy_j` vide ne vaut jamais zéro

Une cellule vide signifie « non mesuré » ou « non attribuable de façon fiable ». Un `0` signifierait
« mesuré, et l'étape n'a consommé aucune énergie » — ce qui est faux et indéfendable.

Le validateur signale toute colonne énergie remplie de zéros comme une erreur probable.

### 2. Ne jamais fabriquer une énergie par étape

> Si le compteur d'énergie est trop lent pour une étape courte, **mesurer l'énergie sur
> l'exécution entière** et publier les temps par étape séparément.

Répartir l'énergie totale au prorata du temps d'exécution, puis présenter le résultat comme une
mesure directe, serait une fabrication de données.

### 3. `wall_ms` et `user_ms` sont distincts

Avec `nbThread > 1`, **Σ(user_ms) > wall_ms est attendu** — ce n'est pas un bug de sonde.
Le test de clôture compare wall contre wall, et user contre user, séparément.

### 4. Une ligne = un niveau d'agrégation

Jamais de mélange entre « une frame », « un GOF » et « une exécution entière » dans le même
fichier. Le niveau est fixé : **(run × gof × étape)**.

### 5. `run_index` reflète l'ordre randomisé

Sert à détecter la dérive thermique : si la métrique corrèle avec `run_index`, la machine
a chauffé pendant la session, et les comparaisons sont biaisées.

---

## Ce que le validateur vérifie

Implémenté dans [`analysis/validate.py`](../analysis/validate.py) :

- [ ] Colonnes requises présentes
- [ ] Noms d'étapes dans la liste fermée
- [ ] Durées strictement positives
- [ ] Pas de doublon `(run_id, gof_id, stage)`
- [ ] Chaque `run_id` des mesures existe dans les métadonnées
- [ ] `energy_j` vide ≠ `0` (alerte si une colonne énergie est entièrement à zéro)
- [ ] `energy_domain` renseigné dès que `energy_j` l'est
- [ ] Exécutions complètes : les 7 étapes présentes pour chaque `(run_id, gof_id)`
- [ ] `platform` cohérent entre mesures et métadonnées pour un même `run_id`

Une exécution à qui il manque une étape est signalée **incomplète**, jamais traitée comme si
l'étape manquante avait duré zéro milliseconde.
