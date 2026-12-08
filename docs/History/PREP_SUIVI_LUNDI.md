> **Suivi passé** — ce document préparait le suivi du 12/10/2026, avant les résultats et avant
> l'abandon de la comparaison 2-plateformes le 24/10. Pour le suivi à jour, voir
> [`SUIVI_26_10_2026.md`](SUIVI_26_10_2026.md). Conservé pour la trace, notamment le contexte
> applicatif (section 2) et l'explication de V-PCC (section 3), toujours valables.

---

# Préparation suivi — Lundi 12/10/2026
### G9 — Mohamed Moussaaif, Abdelaali ER-Rafik — S1 : V-PCC EnergyMap

But de ce document : pouvoir **expliquer le projet à l'oral, sans notes**, et répondre aux questions qu'un encadrant pose naturellement à ce stade (compréhension, pas encore de résultats).

---

## 1. Le pitch en 60 secondes (à savoir réciter)

> « On travaille sur **V-PCC**, le codec vidéo-based de compression de nuages de points normalisé par MPEG (ISO/IEC 23090-5). C'est le codec qui transforme un nuage de points 3D — typiquement un humain scanné en mouvement — en trois flux vidéo 2D (géométrie, texture, occupancy) pour pouvoir réutiliser un codec vidéo classique comme HEVC.
>
> Notre question : **quelles étapes de ce pipeline consomment réellement le temps et l'énergie**, et peut-on **prédire** ce coût à partir de variables simples du contenu — nombre de points, nombre de patches, résolution — plutôt que de devoir tout réencoder pour le savoir ?
>
> On ne cherche **pas** à améliorer la compression. On produit une **cartographie énergétique** du pipeline, avec intervalles de confiance, et un modèle de coût validé sur une séquence qu'on n'a jamais utilisée pour l'ajuster. »

---

## 2. Pourquoi ce sujet, pourquoi maintenant (le contexte applicatif)

À avoir en tête pour ne pas rester muet si on demande « et alors, ça sert à quoi ? » :

- Les nuages de points dynamiques (capture volumétrique, télé-présence 3D, XR) sont **énormes en brut** : ~1 million de points/frame × 30 fps × (position+couleur) dépasse largement ce qu'on peut transmettre sans compression.
- MPEG a standardisé deux familles : **G-PCC** (géométrie directe, pour LiDAR/nuages épars) et **V-PCC** (projection 2D + codec vidéo, pour contenu dense et dynamique comme des humains).
- V-PCC est efficace en débit, mais **son coût de calcul et énergétique est mal caractérisé publiquement** — la littérature donne des chiffres épars, souvent sur un seul run, sur du matériel desktop haut de gamme (i7-8700K, 64 Go RAM). Personne ne documente où va l'énergie *module par module*, et encore moins sur une plateforme mobile basse consommation.
- **Notre angle distinctif** : profiler sur un **portable 4 cœurs / 15 W**, pas un serveur — c'est le scénario réaliste pour du edge/mobile XR, et c'est une contrainte, pas un choix de confort.

---

## 3. V-PCC expliqué — le niveau de détail attendu à l'oral

### 3.1 L'idée centrale (schéma à pouvoir dessiner au tableau)

```
Nuage 3D (x,y,z,RGB)
        │
        ▼
  [1] Normales + segmentation  →  chaque point assigné à 1 des 6 faces d'un cube
        │
        ▼
  [2] Patch generation          →  composantes connexes = "patches" (morceaux de surface)
        │
        ▼
  [3] Packing                   →  patches rangés dans une image 2D (comme un Tetris)
        │
        ▼
  [4] Génération 3 images :      GEOMETRY (profondeur) / TEXTURE (couleur) / OCCUPANCY (masque)
        │
        ▼
  [5] Encodage vidéo (HEVC)     →  sur chacun des 3 flux
        │
        ▼
     Bitstream compressé  +  métadonnées atlas (position des patches)
```

Décodage = l'inverse : décoder les 3 vidéos, relire l'atlas, re-projeter chaque pixel en un point 3D.

### 3.2 Pourquoi cette idée est à la fois maline et coûteuse

- **Maline** : réutilise 20 ans de R&D en codecs vidéo 2D (HEVC) au lieu de réinventer une compression 3D.
- **Coûteuse** : il faut calculer des normales par point (coûteux en kNN), segmenter, regrouper en patches, les ranger sans gâcher d'espace, remplir les trous (padding) pour que HEVC ne soit pas perturbé par des bords nets — **avant même** d'arriver à l'encodage vidéo proprement dit.

### 3.3 Le fait le plus important découvert pendant la recherche — à ABSOLUMENT savoir

**Le pipeline TMC2 n'est pas organisé frame par frame.** Il traite une étape pour **tout un groupe de 32 frames (GOF)** avant de passer à l'étape suivante :

```
❌ PAS ÇA :  frame1[étape1→2→...→7], frame2[étape1→2→...→7], ...
✅ ÇA :      étape1[frame1..32], étape2[frame1..32], étape3[frame1..32], ...
```

**Pourquoi c'est important à dire à l'oral** : ça montre qu'on a lu le code source, pas juste la doc MPEG. Et ça a une conséquence méthodologique directe : une seule mesure par étape par exécution (n=1 intra-run), donc **les répétitions doivent se faire entre exécutions complètes**, pas en répétant l'étape isolément.

### 3.4 Les 7 modules qu'on va mesurer (notre découpage, pas celui du sujet brut)

Le sujet demande de décomposer *"au moins voxelisation, segmentation/patch generation, packing, encodage atlas"*. On a affiné en 7 groupes, chacun piloté par **une variable de coût distincte** (ce qui rend le modèle statistique interprétable) :

| # | Groupe | Variable de coût attendue |
|---|---|---|
| G1 | Génération de patches (voxelisation, normales, segmentation) | nb points × kNN × itérations |
| G2 | Packing & placement | nombre de patches |
| G3 | Génération occupancy | aire de l'atlas |
| G4 | Image géométrie + padding | aire atlas × nb cartes |
| G5 | Image attribut (texture) + padding | aire atlas × nb cartes, mode remplissage |
| G6 | Encodage vidéo HEVC (les 3 flux) | aire atlas × frames × QP — **le suspect n°1** |
| G7 | Reconstruction + écriture bitstream | nb points, nb patches |

**Hypothèse de travail (à formuler avec prudence à l'oral)** : on *soupçonne* que G6 (HEVC) domine, par analogie avec la littérature citée sur d'autres plateformes — mais c'est précisément ce qu'on va mesurer, pas supposer. Ne jamais dire "on sait que c'est HEVC" — dire "c'est notre hypothèse testable, les mesures trancheront."

---

## 4. La question de recherche, formulée proprement

> **Quelles étapes du pipeline V-PCC dominent réellement l'énergie et le temps, et peut-on prédire leur coût à partir de variables de contenu et de paramètres d'exécution ?**

Hypothèse testable (à pouvoir reformuler, pas réciter mot à mot) :
> La consommation n'est pas uniformément répartie entre modules, et peut s'expliquer par un petit nombre de facteurs mesurables (nombre de points, nombre de patches, résolution).

Ce qui rend l'hypothèse **falsifiable** (point que l'encadrant testera certainement) :
- Si tous les modules consomment à peu près pareil → hypothèse réfutée, et c'est un résultat valide à publier quand même.
- Si le modèle de coût ne généralise pas à la séquence tenue à l'écart → on le dit, on ne le cache pas.

---

## 5. Pourquoi mesurer l'ÉNERGIE est difficile (le point technique le plus riche à présenter)

C'est probablement la partie la plus intéressante à montrer à l'encadrant, car elle prouve un vrai travail d'investigation.

### 5.1 Le bon réflexe : CPU Intel → RAPL existe

**RAPL** (Running Average Power Limit) = compteurs matériels dans le CPU Intel qui accumulent l'énergie en joules, par domaine : **PKG** (package entier), **PP0** (cœurs), **PP1** (iGPU), DRAM. Notre CPU (i5-1145G7, Tiger Lake) les expose.

### 5.2 Le problème réel qu'on a découvert : accéder à RAPL sous Windows n'est pas trivial

| Outil envisagé | Verdict vérifié |
|---|---|
| Intel Power Gadget | **Arrêté par Intel** (fin 2023), ne couvre pas notre génération de CPU |
| Intel PCM | Exige de compiler un driver + désactiver la signature de pilotes Windows (testsigning) + redémarrer |
| LibreHardwareMonitor | Fonctionne, **mais** nécessite un petit pilote tiers (PawnIO) pour lire les MSR, **absent par défaut** |
| Batterie Windows (WMI) | Rafraîchie toutes les 4-5 secondes, quantifiée à ~36 joules par incrément → **inutilisable** pour mesurer une étape de quelques secondes |

**Le point clé à exprimer à l'oral** : on ne suppose pas que l'instrumentation va marcher — on a prévu une **porte de validation** (test go/no-go) avant de s'engager dans des semaines de mesures.

### 5.3 La décision méthodologique qui en découle (à défendre, pas à cacher)

> « Si l'instrumentation énergétique directe échoue sur cette machine, le **temps d'exécution devient la mesure primaire**, et l'énergie devient secondaire ou absente — documenté comme telle. »

C'est explicitement permis par le sujet lui-même (plan de repli : "granularité insuffisante → regrouper et documenter"). **Ce n'est pas un aveu de faiblesse, c'est de la rigueur scientifique.** Un encadrant qui voit ce raisonnement comprend que vous anticipez les risques au lieu de les découvrir en semaine 6.

---

## 6. Le protocole scientifique — ce que l'Annexe du sujet exige, et pourquoi

L'encadrant va très probablement vérifier que vous avez compris les annexes B et C (conditions de validité), pas juste la fiche S1. Points à maîtriser :

| Exigence | Ce que ça veut dire concrètement pour nous |
|---|---|
| **Périmètre énergétique explicite** | On déclare : "on mesure PKG (package CPU), PAS l'écran/SSD/Wi-Fi/machine entière" |
| **Unité de comparaison** | Joules par million de points, joules par méga-pixel d'atlas — jamais un chiffre brut non normalisé |
| **Baseline forte + naïve** | Naïve = pipeline non instrumenté, chronométré de bout en bout. Forte = mesure par module |
| **Répétitions + IC 95%** | Chaque run répété (5, puis 10 sur les cas clés), **ordre randomisé** — pas "tout A puis tout B" |
| **Train/val/test strict** | Le modèle de coût s'ajuste sur 4 séquences, se valide sur 1 séquence **jamais vue** |
| **Résultats négatifs rapportés** | Si un module ne montre aucune différence significative, on le dit — on ne supprime pas l'expérience |

### Pourquoi la randomisation n'est pas un détail (argument chiffré à connaître)

Sur un portable 15W qui chauffe et throttle, enchaîner toutes les mesures de la config A puis toutes celles de B **crée un faux signal** : si la puce ralentit progressivement de 25% au fil de la session (plausible, sans AUCUNE vraie différence entre A et B), un ordre groupé donne **jusqu'à 84% de "fausses découvertes"** à n=10 répétitions, contre ~1-2% avec un ordre randomisé. C'est un argument qu'on peut citer tel quel à l'oral — ça montre qu'on comprend *pourquoi* on randomise, pas juste qu'on applique une checklist.

---

## 7. Où on en est concrètement (statut honnête pour lundi)

À dire tel quel si demandé — ne pas sur-vendre un avancement qu'on n'a pas :

- ✅ Sujet compris, pipeline V-PCC étudié en détail dans le **code source réel** de TMC2 (pas seulement la doc MPEG)
- ✅ Machine de référence caractérisée (CPU, RAM, OS, contraintes identifiées : pas de compilateur installé, pas de droits admin par défaut, WSL non installé)
- ✅ Plan expérimental chiffré : 4 séquences (8i + Owlii), découpage en 7 modules, ~100 exécutions prévues
- ✅ Risques anticipés avec plans de repli écrits (surtout sur la mesure d'énergie)
- ⏳ **Pas encore fait** : build de TMC2, test réel des portes de validation (admin/RAPL), aucune mesure acquise
- ⏳ Prochaine étape immédiate : tester si on peut obtenir les droits admin et installer l'outil de lecture RAPL — ça décide du périmètre exact du projet

---

## 8. Questions probables de l'encadrant — Q/R à préparer

**Q : Pourquoi V-PCC et pas G-PCC ?**
R : C'est le sujet assigné (S1), mais la raison technique est que V-PCC cible du contenu dense et dynamique (humains en mouvement), là où G-PCC vise plutôt des nuages épars/statiques type LiDAR. Le coût de V-PCC est aussi moins documenté publiquement par module, ce qui justifie l'étude.

**Q : Votre hypothèse — vous pensez déjà que c'est l'encodage vidéo qui domine, non ?**
R : C'est une hypothèse de travail issue de la littérature sur d'autres plateformes, pas une certitude. On la teste, et un résultat où ça ne domine pas serait tout aussi publiable.

**Q : Comment vous allez mesurer l'énergie, concrètement ?**
R : Compteurs RAPL du CPU Intel, lus via un outil logiciel (LibreHardwareMonitor + un petit pilote). On a une porte de validation en tout début de projet pour confirmer que ça fonctionne sur notre machine précise ; si ça échoue, on bascule sur le temps d'exécution comme mesure primaire, ce qui reste scientifiquement valide et prévu par le sujet.

**Q : Combien d'expériences allez-vous faire, et pourquoi ce nombre ?**
R : De l'ordre de 100 exécutions mesurées (4 séquences × 2 conditions × 2 niveaux de threads × 5 répétitions, plus des répétitions supplémentaires sur les cas critiques). Ce nombre vient d'un calcul de budget temps réaliste sur notre machine, pas d'un chiffre arbitraire — on valide d'abord avec un petit pilote avant de lancer la campagne complète.

**Q : Qu'est-ce qui pourrait faire échouer le projet ?**
R : Le risque principal est l'accès aux compteurs d'énergie sous Windows sans droits admin stables. On a un plan de repli écrit : si l'énergie n'est pas mesurable de façon fiable par module, on publie un profil temporel complet (toujours valide scientifiquement) et on documente explicitement la limite.

**Q : Quelle est votre baseline ?**
R : Deux : (1) naïve — le pipeline complet non instrumenté, chronométré globalement ; (2) forte — les mesures par module elles-mêmes, comparées à un modèle linéaire simple vs un modèle non-linéaire pour voir lequel capture mieux la réalité.

**Q : Comment vous validez votre modèle de prédiction de coût ?**
R : On l'ajuste sur 4 séquences contrastées (en nombre de points, résolution, complexité), puis on le teste sur une 5e séquence jamais utilisée pendant l'ajustement — pour éviter le surapprentissage et vérifier la vraie capacité de généralisation.

**Q : Pourquoi seulement 4-5 séquences, ce n'est pas un peu petit ?**
R : Oui, et on le documente explicitement comme une limite de validité (menace à la validité externe) — avec si peu de séquences, les intervalles de confiance sur les effets liés au contenu resteront larges. On privilégie la rigueur (beaucoup de répétitions, données brutes publiées) sur un petit nombre de contenus, plutôt que l'inverse.

**Q : Qu'avez-vous fait concrètement cette semaine ?**
R : (répondre avec la section 7 ci-dessus, honnêtement)

---

## 9. Vocabulaire à maîtriser sans hésiter

| Terme | Définition en une phrase |
|---|---|
| V-PCC | Codec MPEG qui compresse un nuage de points en le projetant en vidéo 2D |
| Patch | Morceau de surface 3D projeté à plat, regroupé par connectivité |
| Atlas | L'image 2D où sont rangés tous les patches d'une frame |
| Occupancy map | Masque binaire indiquant quels pixels de l'atlas contiennent un vrai point |
| RAPL | Compteurs matériels Intel mesurant l'énergie consommée, en joules |
| GOF (Group of Frames) | Bloc de frames (32 par défaut) traité ensemble, étape par étape |
| Baseline naïve / forte | Référence minimale / référence sérieuse à laquelle on compare ses résultats |
| IC 95% | Intervalle dans lequel la vraie valeur se trouve avec 95% de confiance, calculé sur des répétitions |
| LOSO (Leave-One-Sequence-Out) | Validation où on exclut une séquence entière du test pour éviter la fuite d'information |
| Menace à la validité | Limite connue et assumée de l'étude (ex : un seul CPU, 4 séquences) |

---

## 10. Pour aller plus loin si l'encadrant pousse

Documents déjà produits, disponibles dans `docs/` si besoin de détails :
- [PLAN_EXECUTION_S1.md](PLAN_EXECUTION_S1.md) — plan complet, planning, répartition des tâches, 16 risques chiffrés
- `recherche_01_build_tmc2.md` à `recherche_05_modele_cout.md` — recherche technique détaillée par thème
