# Instrumentation de TMC2 — tâche A3 (Mohamed)

Ce dossier accueillera `stage-timers.patch` : le diff minimal qui ajoute les sondes de
chronométrage aux frontières d'étape de TMC2.

**Le patch n'existe pas encore.** Ce fichier décrit ce qu'il doit faire, pour que la
spécification soit écrite avant le code.

---

## Ce que le patch doit produire

Une ligne CSV par **(exécution × GOF × étape)**, exactement au format de
[`../docs/DATA_SCHEMA.md`](../docs/DATA_SCHEMA.md) :

```csv
run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain
R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg
```

Les sept noms d'étape sont une **liste fermée** (`../analysis/schema.py`). Un nom hors liste
est rejeté par le validateur.

---

## Ne rien importer : le chronomètre existe déjà

`PCCChrono.h` est **déjà inclus** dans `PCCEncoder.cpp` (ligne 45) et fournit :

```cpp
pcc::chrono::Stopwatch<std::chrono::steady_clock> sw;   // temps horloge, monotone
pcc::chrono::StopwatchUserTime                   swu;   // temps CPU (self + enfants)
```

Inutile d'ajouter `<chrono>` ou une bibliothèque tierce.

---

## Où poser les sondes

Frontières vérifiées dans `PCCEncoder::encode` (`PCCEncoder.cpp:71`), dans l'ordre
d'exécution :

| Étape du schéma | Fonction |
|---|---|
| `patch_generation` | `generateSegments` |
| `packing` | `placeSegments` (+ `placeTiles`) |
| `occupancy` | `generateOccupancyMap` + `generateOccupancyMapVideo` |
| `geometry_image` | `generateGeometryVideo` |
| `attribute_image` | `generateAttributeVideo` |
| `video_encoding` | tous les appels `PCCVideoEncoder::compress`, discriminés par `PCCVideoType` |
| `reconstruction` | boucle `generatePointCloud` + `createPatchFrameDataStructure` |

À **confirmer dans la version compilée** avant de poser quoi que ce soit : ces noms viennent
d'une lecture du code au commit `d47e6ce8`, pas d'une exécution.

---

## Les quatre pièges

### 1. Le pipeline n'est pas frame-par-frame

TMC2 exécute une étape sur les **32 frames d'un GOF**, puis passe à la suivante. Une sonde
produit donc naturellement **une mesure par (étape × GOF)**, pas par frame.

Conséquence directe : **n = 1 par étape et par exécution**. L'incertitude ne peut venir que
des répétitions *entre* exécutions — d'où le plan randomisé à 5 répétitions.

### 2. `wall` et `user` ne se comparent pas entre eux

Avec `nbThread > 1`, **Σ(user) > wall est attendu** : plusieurs threads accumulent du temps CPU
en parallèle. Le test de clôture (Σ étapes ≈ total) doit comparer wall contre wall **et** user
contre user, séparément. Les confondre produit un faux diagnostic de sonde défectueuse.

### 3. Ne pas compter deux fois

Une étape imbriquée dans une autre fausse le total. Vérifier que Σ(étapes) ≈ temps total de
`PccAppEncoder`, et **publier le résidu non attribué** comme un chiffre à part plutôt que de
le répartir.

### 4. Ne pas journaliser dans une boucle serrée

Écrire une ligne par petite opération fausse le timing qu'on mesure. Accumuler en mémoire,
écrire une fois en fin de GOF.

---

## Instrumentation activable

L'encodeur doit pouvoir tourner **sans** instrumentation, pour mesurer le surcoût de celle-ci
(tâche A5). Prévoir un drapeau de compilation ou une option de ligne de commande, et garder la
sortie de profilage **séparée** de la sortie normale de TMC2.

---

## Générer le patch

```bash
cd mpeg-pcc-tmc2
git diff > ../vpcc-energymap-project/instrumentation/stage-timers.patch
```

L'appliquer ailleurs :

```bash
cd mpeg-pcc-tmc2
git checkout d47e6ce879206b8a7881ecabce9e1ad2e8254a38
git apply ../vpcc-energymap-project/instrumentation/stage-timers.patch
```

---

## En attendant le patch

`../harness/stage_probe.py` donne un premier profil temporel **sans recompiler**, en horodatant
les marqueurs que TMC2 imprime déjà sur stdout. Moins précis, mais disponible immédiatement — et
il produit l'histogramme des durées qui déterminera quelles étapes sont trop courtes pour qu'on
puisse leur attribuer une énergie fiable.
