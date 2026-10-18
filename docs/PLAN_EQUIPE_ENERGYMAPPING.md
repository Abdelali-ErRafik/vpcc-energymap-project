# Plan d'équipe — Phase EnergyMapping
### G9 · Mohamed Moussaaif (Fedora 44) + Abdelaali ER-Rafik (Windows 11)

> **Base** : le plan rédigé par Mohamed, conservé dans sa structure (deux responsabilités
> d'ingénierie réelles, travail parallèle dès le jour 1).
> **Ajouts** : la comparaison 2-plateformes comme contribution, et 5 corrections issues de la
> lecture du code source réel de TMC2 (commit `d47e6ce879206b8a7881ecabce9e1ad2e8254a38`).

---

## 0. Ce qui change par rapport au plan initial

| # | Correction | Source | Conséquence |
|---|---|---|---|
| 1 | **Le pipeline n'est PAS frame-par-frame** | `PCCEncoder.cpp:71` vérifié | TMC2 exécute une étape sur les **32 frames d'un GOF**, puis passe à la suivante. Le schéma CSV doit utiliser `gof_id`, pas `frame_id` par étape. |
| 2 | **Piège de configuration inter-séquences** | `cfg/sequence/*.cfg` vérifiés | `longdress_vox10.cfg` écrase `iterationCountRefineSegmentation` à **50**, Owlii à **20**, commun = **10**. Comparer longdress à loot sans le savoir compare des *configurations*, pas des contenus — facteur **5×** sur l'étape supposée dominante. |
| 3 | **Randomiser l'ordre des exécutions** | Simulation dérive thermique | Ordre groupé (tout A puis tout B) sur CPU qui throttle = jusqu'à **84 % de faux positifs** à n=10. Randomisation obligatoire, graine consignée. |
| 4 | **Colonne `platform` dans le CSV** | Nouveau périmètre | Permet la comparaison Fedora / Windows. |
| 5 | **Article de référence vérifié** | Lecture PDF intégrale | Alexiou et al. 2019 (APSIPA SIP e27, DOI 10.1017/ATSIP.2019.20) — mêmes séquences, mêmes identités de frame, V-PCC réglé CTC. Notre R3 est l'un des cinq points CTC de l'article (il en mesure 5, nous 1). **Limites** : l'article publie des courbes MOS et des corrélations, **aucun temps ni énergie** ; il encode des modèles **statiques** (1 frame) en **v5.1**, nous 8–16 frames en v25.0 → validation méthodologique, jamais un diff chiffré. Détail : [`docs/D1_COMPARAISON_ALEXIOU_2019.md`](D1_COMPARAISON_ALEXIOU_2019.md). |

---

## 1. Répartition des responsabilités

Pas « l'un cherche, l'autre documente ». Deux rôles d'ingénierie :

| | **Mohamed — Fedora 44** | **Abdelaali — Windows 11** |
|---|---|---|
| **Possède** | La génération des mesures | Le traitement des mesures |
| **Garantit** | Que les valeurs sont justes et bien placées dans le code | Que les données sont valides, l'incertitude correcte, les figures honnêtes |
| **Énergie** | ✅ RAPL via `/sys/class/powercap/` — sans admin | ❌ bloqué (pas de droits admin) → temps seulement |
| **Livrables** | TMC2 instrumenté, CSV bruts, métadonnées machine | Validateur, statistiques, figures, rapport EnergyMap |
| **Second rôle** | — | Encodages Windows → **comparaison plateforme** |

**Les deux relisent les résultats.** Abdelaali doit comprendre les limites de la mesure d'énergie ;
Mohamed doit comprendre comment les statistiques sont calculées.

---

## 2. Le contrat : schéma CSV (à geler le jour 1, ensemble)

C'est le seul point de synchronisation obligatoire. Une fois figé, plus aucun blocage mutuel.

### `stage_measurements.csv`

```csv
run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain
R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg
R001,fedora,0,packing,1876.2,1901.4,24.1,pkg
R001,fedora,0,occupancy,742.9,760.2,9.6,pkg
R001,fedora,0,geometry_image,4120.7,15330.8,54.2,pkg
R001,fedora,0,attribute_image,4890.3,18112.6,64.7,pkg
R001,fedora,0,video_encoding,52310.8,201447.2,701.3,pkg
R001,fedora,0,reconstruction,2210.4,2302.1,28.9,pkg
W014,windows,0,patch_generation,98221.7,372118.3,,
W014,windows,0,packing,5912.0,6033.8,,
```

**Règles non négociables :**

- `energy_j` **vide** = non mesuré ou non attribuable de façon fiable. **Jamais 0.**
- **Ne jamais fabriquer** une énergie par étape en répartissant l'énergie totale au prorata du temps.
  Si le compteur est trop lent pour une étape, on mesure l'énergie sur l'exécution entière et on
  publie les temps par étape séparément.
- `wall_ms` et `user_ms` sont **distincts** : avec plusieurs threads, Σ(user) > wall est **attendu**,
  pas un bug.
- Une ligne = **un (run × gof × étape)**, jamais un mélange de niveaux.

### `run_metadata.csv`

```csv
run_id,platform,sequence,config_id,frame_count,gof_size,threads,repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes
R001,fedora,loot,ctc-r3-ai,16,32,4,1,7,20261013,d47e6ce8,gcc-14.2,i7-XXXX,Fedora 44,yes,
W014,windows,loot,ctc-r3-ai,8,32,4,1,3,20261013,d47e6ce8,msvc-19.4x,i5-1145G7,Win11 26300,yes,frameCount réduit (machine 15W)
```

`run_index` = position dans l'ordre **randomisé** (pas l'ordre de saisie) — sert à détecter la dérive thermique.

### Noms d'étapes — liste fermée

```
patch_generation · packing · occupancy · geometry_image
attribute_image · video_encoding · reconstruction
```

Tout autre nom = rejeté par le validateur. Si Mohamed doit regrouper deux étapes faute de
granularité mesurable, il le documente et on ajoute le nom groupé **à cette liste, explicitement**.

---

## 2bis. Décision tranchée : qui écrit le patch C++

**Question posée :** Abdelaali peut écrire le code C++ sur Windows et Mohamed l'exécuter sur
Fedora — faut-il faire ainsi ?

**Décision : non. Mohamed écrit le patch d'instrumentation (A3). Abdelaali le relit en PR.**

### Pourquoi

1. **La boucle de retour décide de la qualité.** Instrumenter, c'est de l'essai-erreur : une sonde
   mal placée compte deux fois, une autre rate du travail entre deux étapes. Il faut *voir les
   chiffres* pour savoir si la sonde est juste. Sur la machine qui exécute, une itération prend
   deux minutes ; à distance, une heure.

2. **Cartographier (A2) et instrumenter (A3) sont le même travail intellectuel.** Les séparer
   entre deux personnes revient à faire lire le code à l'un et écrire à l'autre.

3. **Un piège n'est visible qu'à l'exécution.** Avec `nbThread > 1`, le test de clôture doit
   comparer wall contre wall *et* user contre user séparément — sinon on diagnostique un faux bug
   de sonde. Invisible sans lancer le code.

4. **Équilibre de charge.** Abdelaali porte déjà 12 tâches contre 8.

### Ce que cela n'enlève PAS à Abdelaali

- **Il spécifie ce que la sonde doit produire** — `DATA_SCHEMA.md` est son document ; Mohamed
  implémente le format qui y est défini.
- **Il relit le patch en PR**, en vérifiant notamment les deux pièges connus : la structure par
  GOF (et non par frame) et l'écrasement de `iterationCountRefineSegmentation`.
- **Il compile quand même TMC2 sur Windows** (C1-C2), pour la comparaison 2-plateformes et pour
  pouvoir vérifier le patch localement.

### Quand cette décision devrait être revue

Si Mohamed n'est pas à l'aise en C++ et qu'Abdelaali l'est nettement plus : un code juste écrit
lentement vaut mieux qu'un code faux écrit vite. Dans ce cas, réassigner A3 à Abdelaali et
prioriser l'installation de Build Tools (C1).

---

## 3. Tâches — Mohamed (Fedora)

| Tâche | Effort | Contenu | Fait quand |
|---|---|---|---|
| **A1 — Baseline reproductible** | 0,5–1,5 j | Cloner TMC2 (**commit `d47e6ce8`**, le même qu'Abdelaali), compiler, encoder une séquence courte, noter commande + config + statut. Lancer 2 fois. | On peut rejouer la même exécution sans deviner la commande |
| **A2 — Cartographier le pipeline** | 1–2 j | Trouver les frontières réelles dans le code. **Point de départ déjà vérifié** : `generateSegments` → `placeSegments` → `generateOccupancyMap` → `generateGeometryVideo` → `generateAttributeVideo` → `PCCVideoEncoder::compress` → `createPatchFrameDataStructure` | Document listant fichiers, fonctions, frontières, dépendances |
| **A3 — Sondes de temps** | 1–3 j | **Ne rien importer** : `PCCChrono.h` est déjà inclus (`PCCEncoder.cpp:45`), avec `Stopwatch` et `StopwatchUserTime`. Émettre une ligne CSV par (gof, étape). Instrumentation activable/désactivable. | L'encodeur instrumenté produit des temps valides ET termine normalement |
| **A4 — Énergie RAPL** | 1–2 j | `/sys/class/powercap/intel-rapl:0/energy_uj`. Vérifier : domaines disponibles, unité, **valeur de wraparound**, intervalle de rafraîchissement, droits de lecture. | Domaines documentés + lectures plausibles et répétables |
| **A5 — Valider et produire** | 2–4 j | Pilote (≈5 répétitions), procédure de préchauffe, **ordre randomisé avec graine**, mesurer le surcoût de l'instrumentation, consigner les échecs au lieu de les supprimer | Lot de mesures validé, exporté au schéma convenu |

### Points d'attention spécifiques pour Mohamed

- **Le pipeline est par GOF, pas par frame** → une sonde donne naturellement 1 mesure par (étape × GOF).
  Conséquence : **n = 1 par étape et par exécution**. Les intervalles de confiance reposent
  entièrement sur les répétitions **entre** exécutions.
- **Épingler `iterationCountRefineSegmentation: 10`** identiquement sur toutes les séquences pour le
  plan principal (sinon le contenu et la config sont confondus). Garder 10-vs-50 sur longdress comme
  **ablation contrôlée** — expérience quasi gratuite offerte par les configs officielles.
- **Dumper la configuration effective résolue** de chaque exécution, pas seulement la liste des fichiers cfg.
- Ne pas logger dans une boucle serrée : ça fausse le timing.

---

## 4. Tâches — Abdelaali (Windows)

### Rôle principal — traitement des données

| Tâche | Effort | Contenu | Fait quand |
|---|---|---|---|
| **B1 — Schéma CSV + métadonnées** | 0,5–1 j | Section 2 de ce document, **validée avec Mohamed** | Les deux sont d'accord : son instrumentation peut le produire, mes scripts peuvent le lire |
| **B2 — Validateur** | 1–2 j | Script Python détectant : colonnes manquantes, noms d'étapes inconnus, durées négatives, doublons, métadonnées absentes, **`energy_j` vide traité comme 0**, exécutions incomplètes | Une commande valide un dossier et dit : complet / incomplet / invalide |
| **B3 — Statistiques** | 1–2 j | Par étape : n, moyenne, médiane, écart-type, **IC 95 %**, part du total. **Ne pas traiter des GOF corrélés d'une même séquence comme des répétitions indépendantes.** | Tableau de synthèse avec incertitude, sans édition manuelle |
| **B4 — Figures EnergyMap** | 1–2 j | (1) temps par étape + barres d'erreur, (2) énergie par étape **seulement si attribution valide**, sinon énergie totale par exécution, (3) variabilité (boîtes à moustaches), (4) **comparaison Fedora/Windows en parts relatives** | Les figures se régénèrent depuis les fichiers validés, unités et n affichés |
| **B5 — Runner d'expériences** | 1–2 j | Lire un manifeste, vérifier les métadonnées, importer, valider, combiner, produire tableaux + figures + rapport des exécutions ratées | Une commande documentée régénère toute l'analyse |

### Second rôle — encodages Windows (comparaison plateforme)

| Tâche | Effort | Contenu |
|---|---|---|
| **C1 — Installer Build Tools** | 0,5 j | `winget install Microsoft.VisualStudio.2022.BuildTools` en **PowerShell admin**, workload VCTools. ⚠️ ~8 Go. CMake 3.31.8 déjà installé (portable, `C:\pcc\tools`). |
| **C2 — Compiler TMC2** | 0,5 j | Même commit `d47e6ce8` que Mohamed. Noter la version MSVC. |
| **C3 — Optimiser la machine** | 0,5 j | Secteur + plan « Performances élevées » (**le CPU tourne actuellement à 1,1 GHz sur 2,6 max**), exclure `C:\pcc` de Defender, fermer OneDrive/navigateur, surélever le portable. |
| **C4 — Encodages réduits** | 2–3 j | **frameCount = 4 ou 8** (pas 16 — compter 3 à 5 h par exécution sinon). Même séquence, même config que Mohamed. Ordre randomisé. `energy_j` laissé **vide**. |

---

## 5. Tâches transverses

Ces tâches n'appartiennent à aucune des deux chaînes mais sont exigées par le sujet.
Elles figurent sur le board au même titre que les autres.

### Configuration et comparaison externe

| Tâche | Qui | Effort | Contenu |
|---|---|---|---|
| **A6 — Épingler `iterationCountRefineSegmentation: 10`** | Mohamed | 0,5 j | Piège vérifié : `longdress_vox10.cfg` l'écrase à **50**, Owlii à **20**, le commun est à **10**. Sans épinglage, comparer longdress à loot compare des *configurations*, pas des contenus — **facteur 5×** sur l'étape supposée dominante. Garder 10-vs-50 sur longdress comme **ablation contrôlée** (expérience quasi gratuite). |
| **D1 — Comparer à Alexiou et al. 2019** | Abdelaali | 1 j | APSIPA SIP e27, DOI `10.1017/ATSIP.2019.20`. **FAIT le 18/10** → [`docs/D1_COMPARAISON_ALEXIOU_2019.md`](D1_COMPARAISON_ALEXIOU_2019.md), PDF archivé dans `docs/articles/`. Mêmes séquences et identités de frame ; notre R3 est l'un de ses cinq points CTC. **Trois écarts** : 1 point de débit contre 5, modèles statiques (1 frame) contre 8–16 frames, V-PCC v5.1 contre v25.0. **Limite majeure** : l'article ne mesure **ni temps ni énergie** → validation **méthodologique** uniquement. |
| **D2 — Vérifier chaque référence** | Abdelaali | 0,5 j | Une citation précédemment proposée portait un identifiant arXiv impossible (année 2604). Toute référence doit être **lue**, pas supposée, avant d'entrer dans la bibliographie. |

### Rédaction — partagée, chacun écrit ce qu'il a fait

Le plan initial ne disait pas qui rédige. Décision : **chacun rédige la partie qu'il a produite**,
puis relit celle de l'autre. C'est la seule répartition honnête scientifiquement — on ne décrit
bien que ce qu'on a mesuré soi-même.

| Tâche | Qui | Sections du rapport |
|---|---|---|
| **W1 — Rédiger la mesure** | Mohamed | Instrumentation, frontières de mesure, protocole énergétique RAPL, limites d'attribution de l'énergie |
| **W2 — Rédiger l'analyse** | Abdelaali | Protocole statistique, résultats, comparaison 2 plateformes, menaces à la validité |
| **W3 — Relecture croisée** | Mohamed | **Non négociable** : Abdelaali doit comprendre les limites de la mesure d'énergie, Mohamed doit comprendre comment les statistiques ont été calculées. Chacun relit et conteste la moitié de l'autre. |

---

## 6. Déroulé en parallèle — 7 jours

| Jour | Mohamed (Fedora) | Abdelaali (Windows) |
|---|---|---|
| **1** | Cloner TMC2, vérifier prérequis, choisir la séquence | **Geler le schéma CSV avec Mohamed** · générer des CSV synthétiques |
| **2** | Compiler, exécuter la baseline, noter commit + specs | Validateur B2 sur données synthétiques |
| **3** | Cartographier les fonctions C++ (A2) | Notebook statistiques B3 |
| **4** | Premières sondes de temps (A3) | Figures B4 sur données d'exemple · lancer l'install Build Tools en tâche de fond |
| **5** | Tester l'instrumentation, exporter de vrais temps | Tester l'analyse sur **ses premiers vrais logs** · compiler TMC2 côté Windows |
| **6** | Investiguer RAPL (A4), exécutions pilotes | Optimiser la machine, premiers encodages Windows (frameCount=4) |
| **7** | Exporter un lot validé | **Premier rapport EnergyMap** incluant la comparaison 2 plateformes |

Ce sont des cibles, pas des échéances. Si la compilation traîne côté Fedora, Abdelaali continue
l'infrastructure sans être bloqué — et inversement.

---

## 7. Livrables de fin de phase

- [ ] **Encodeur V-PCC instrumenté** — modifications C++ mesurant les frontières convenues
- [ ] **Enregistrements reproductibles** — configurations, infos machine, run IDs, logs bruts
- [ ] **Mesures d'énergie validées** — domaines, unités et **limites d'attribution** documentés
- [ ] **Synthèse temps + énergie** — moyennes, variabilité, incertitude, classement des goulots
- [ ] **Figures EnergyMap** — temps par étape, énergie selon périmètre valide, variabilité
- [ ] **Comparaison 2 plateformes** — le classement des goulots dépend-il de la plateforme ?
- [ ] **Méthodologie de mesure** — procédure, limites, reproductibilité

---

## 8. Ce que la comparaison 2-plateformes peut et ne peut pas dire

### ✅ Ce qu'on peut affirmer

- Les **parts relatives** (% du temps total par étape) se comparent entre plateformes
- Le **classement des goulots** se compare → est-il stable ou dépendant de la plateforme ?
- La **forme** du modèle de coût (les exposants) se compare

### ❌ Ce qu'on ne peut PAS affirmer

- **Les temps absolus** — la machine de Mohamed est plus rapide, c'est tout, ça ne dit rien du codec
- **L'énergie sur Windows** — non mesurée, et un `energy_j` vide ne devient jamais un zéro
- **L'origine d'un écart** — OS, CPU et compilateur (GCC vs MSVC) sont **trois variables confondues**.
  On ne peut pas les séparer avec deux machines seulement.

### Texte pour *Menaces à la validité*

> Les deux plateformes diffèrent simultanément par le système d'exploitation, le processeur et le
> compilateur (GCC sur Fedora, MSVC sur Windows). Un écart observé dans les parts relatives ne peut
> donc être attribué à aucun de ces trois facteurs isolément. Nous rapportons la comparaison comme
> un test de **stabilité du classement** des goulots, et non comme une mesure de l'effet du système
> d'exploitation. Par ailleurs, l'énergie n'a pu être mesurée que sur la plateforme Linux : sous
> Windows, la lecture des compteurs RAPL exige un pilote en mode noyau et des droits administrateur
> dont nous ne disposions pas. Les champs d'énergie des exécutions Windows sont vides, et ne doivent
> en aucun cas être interprétés comme nuls.

---

## 9. Règles communes aux deux (Annexe C du sujet)

1. **Machine de référence publiée** : CPU, RAM, OS, compilateur, versions logicielles, commit TMC2
2. **Périmètre énergétique explicite** : « domaine RAPL PKG uniquement — exclut écran, SSD, Wi-Fi, DRAM »
3. **Séparer** énergie active / repos / système
4. **Répétitions en ordre randomisé**, graine consignée, moyenne ± IC 95 %, valeurs brutes conservées
5. **Au moins une baseline forte et une baseline naïve**
6. **Rapporter les compromis**, pas seulement le meilleur point
7. **Consigner les échecs** et les mesures incomplètes au lieu de les supprimer silencieusement

---

## 10. Priorité absolue de cette phase

> Pour un MVP d'EnergyMapping, **la fiabilité prime sur le volume**. Un petit jeu de données avec
> des frontières de mesure validées et une incertitude honnête vaut mieux qu'un grand jeu de données
> à l'attribution énergétique douteuse.

*(Formulation de Mohamed — conservée telle quelle, elle est juste.)*
