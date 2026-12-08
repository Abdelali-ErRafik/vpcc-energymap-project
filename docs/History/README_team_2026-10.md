> **Archived team guide (October 2026, French).** This was the project README before the public release. Some statements are superseded, for example the instrumentation patch now exists (see `instrumentation/`). Relative links below refer to the repository root, not to this folder. The current entry point is the root `README.md`.

---

# V-PCC EnergyMap

Profilage énergétique et modèle de coût du pipeline V-PCC (MPEG TMC2).

**Sujet S1** · Master S3 — Traitement de Données Multimédia Avancé · **Groupe G9**

| | Rôle | Plateforme |
|---|---|---|
| **Mohamed Moussaaif** | Génération des mesures — instrumentation TMC2, mesure d'énergie
| **Abdelaali ER-Rafik** | Traitement des mesures — validation, statistiques, figures | Windows 11 (ne compile pas TMC2) |

> Une seule plateforme de **mesure** : Fedora. La comparaison 2-plateformes a été abandonnée
> le 24/10 — RAPL est bloqué sur Windows sans droits admin, et ça ne servait qu'à ça. Voir
> [`docs/A_REGLER_AVEC_MOHAMED.md`](docs/A_REGLER_AVEC_MOHAMED.md). Abdelaali traite les
> données reçues sur son poste Windows, sans y compiler ni exécuter TMC2.

---

## La question de recherche

> Quelles étapes du pipeline V-PCC dominent réellement l'énergie et le temps,
> et peut-on prédire leur coût à partir de variables de contenu et de paramètres d'exécution ?

**Aucun gain algorithmique n'est requis.** Le livrable est une cartographie mesurée, avec
intervalles de confiance et un modèle de coût validé sur une séquence tenue à l'écart.

---

## Démarrage rapide

### 1. Cloner ce dépôt

```bash
git clone <URL-du-dépôt>
cd vpcc-energymap-project
```

### 2. Environnement Python (les deux)

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

### 3. TMC2 — cloné séparément, PAS dans ce dépôt (côté Mohamed, Fedora uniquement)

Le code de TMC2 (74 Mo) n'est pas versionné ici. Il se clone sur la machine qui mesure,
**au commit du contrat** :

```bash
git clone https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2
git checkout d47e6ce879206b8a7881ecabce9e1ad2e8254a38
```

> ⚠️ **Cloner en entier, sans `--depth` ni sparse-checkout.** Le `CMakeLists.txt` appelle
> `ADD_SUBDIRECTORY(dependencies)` sans condition — un clone partiel casse la configuration.

**Fedora :**
```bash
sudo dnf install gcc-c++ cmake
mkdir build && cd build && cmake .. && make -j$(nproc)
```

### 4. Appliquer notre patch d'instrumentation

> ⏳ **Pas encore disponible** — c'est la tâche A3 (Mohamed).
> [`instrumentation/README.md`](instrumentation/README.md) spécifie ce que le patch doit
> produire, où poser les sondes, et les quatre pièges à éviter.

Une fois le patch écrit :

```bash
cd mpeg-pcc-tmc2
git apply ../vpcc-energymap-project/instrumentation/stage-timers.patch
```

**En attendant**, un premier profil temporel est déjà possible sans recompiler :

```bash
python harness/stage_probe.py --run "./PccAppEncoder --config=..." \
                              --run-id R001 --platform fedora
```

---

## Structure du dépôt

```
vpcc-energymap-project/
├── README.md                  ← vous êtes ici
├── requirements.txt           dépendances Python
├── .gitignore                 exclut TMC2, .ply, builds
│
├── docs/                      documentation du projet
│   ├── PLAN_EQUIPE_ENERGYMAPPING.md   ← LE plan de référence
│   ├── PLAN_EXECUTION_S1.md            plan détaillé, risques
│   ├── PREP_SUIVI_LUNDI.md             préparation orale
│   ├── DATA_SCHEMA.md                  contrat CSV entre nous deux
│   ├── sujet-TNV-2627.pdf              énoncé officiel
│   └── research/                       recherche technique par thème
│
├── instrumentation/           [Mohamed] patch C++ pour TMC2
│   ├── README.md                  spécification des sondes + pièges
│   └── stage-timers.patch         (à produire — tâche A3)
│
├── harness/                   [Mohamed] scripts de mesure
│   ├── rapl_linux.py              lecture RAPL via powercap
│   ├── stage_probe.py             profil temporel sans recompiler
│   └── runner.py                  plan d'exécution randomisé
│
├── analysis/                  [Abdelaali] traitement des données
│   ├── schema.py                  le contrat, en un seul endroit
│   ├── validate.py                validateur CSV (9 contrôles)
│   ├── stats.py                   moyennes, IC 95 %, classement
│   ├── palette.py                 couleurs validées (CVD)
│   ├── figures.py                 les 3 figures EnergyMap
│   └── fig_compare_liu.py         controle de plausibilite vs Liu et al. 2019
│
├── scripts/
│   └── make_synthetic_data.py     données de test (mode --broken)
│
├── configs/                   configurations d'encodage épinglées
├── data/
│   ├── raw/                       mesures brutes (CSV versionnés)
│   └── processed/                 données consolidées
├── figures/                   sorties graphiques
├── results/                   tableaux de synthèse
├── paper/                     rapport final (12 sections)
├── web/                       pages de suivi du projet
└── scripts/                   utilitaires
```

---

## Les deux fichiers de données

Le **contrat** entre nos deux chaînes de travail. Détail complet : [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md).

**`data/raw/stage_measurements.csv`**
```csv
run_id,platform,gof_id,stage,wall_ms,user_ms,energy_j,energy_domain
R001,fedora,0,patch_generation,31042.5,118330.1,412.8,pkg
```

**`data/raw/run_metadata.csv`**
```csv
run_id,platform,sequence,config_id,frame_count,gof_size,threads,repeat,run_index,seed,tmc2_commit,compiler,cpu,os,ac_power,notes
```

### Règles non négociables

- `energy_j` **vide** = non mesuré ou non attribuable. **Jamais `0`.**
- **Ne jamais fabriquer** une énergie par étape en répartissant l'énergie totale au prorata du temps.
- `wall_ms` et `user_ms` sont distincts : avec plusieurs threads, Σ(user) > wall est **attendu**.
- Une ligne = **un (run × gof × étape)**. Ne jamais mélanger les niveaux d'agrégation.

### Noms d'étapes — liste fermée

```
patch_generation · packing · occupancy · geometry_image
attribute_image · video_encoding · reconstruction
```

Tout autre nom est rejeté par le validateur. Un regroupement d'étapes s'ajoute ici explicitement,
avec sa justification documentée.

---

## Travailler ensemble

### Branches

```
main          toujours fonctionnel
mohamed/*     instrumentation, mesures
abdelaali/*   analyse, figures
```

Exemple :
```bash
git checkout -b abdelaali/validateur-csv
# ... travail ...
git add analysis/validate.py
git commit -m "Ajout du validateur CSV avec détection des energy_j vides"
git push -u origin abdelaali/validateur-csv
```

Puis Pull Request sur GitHub, relue par l'autre avant fusion.

### Qui touche à quoi

| Dossier | Propriétaire | L'autre peut |
|---|---|---|
| `instrumentation/`, `harness/` | Mohamed | lire, commenter en PR |
| `analysis/`, `figures/` | Abdelaali | lire, commenter en PR |
| `docs/DATA_SCHEMA.md` | **les deux** | ⚠️ tout changement se discute avant |
| `data/raw/` | qui mesure | ne jamais réécrire les données de l'autre |

---

## Reproductibilité (Annexe C du sujet)

Toute mesure publiée doit être accompagnée de :

- [ ] Machine de référence : CPU, RAM, OS, compilateur, versions logicielles
- [ ] Commit TMC2 exact + configuration effective **entièrement résolue**
- [ ] Périmètre énergétique explicite (« domaine RAPL PKG seul — exclut écran, SSD, Wi-Fi, DRAM »)
- [ ] Répétitions en **ordre randomisé**, graine consignée
- [ ] Moyenne ± IC 95 %, **valeurs brutes conservées**
- [ ] Échecs et mesures incomplètes consignés, jamais supprimés silencieusement

### Régénérer toute l'analyse — une seule commande

```bash
python analysis/pipeline.py
```

Enchaîne, dans cet ordre forcé : plan d'exécutions → métadonnées → **validation** →
consolidation → tableaux → figures → rapport des échecs.

**Si la validation échoue, la chaîne s'arrête avant de produire la moindre figure**
(code de sortie `1`). Il n'existe pas d'option `--skip-validation`, et c'est volontaire :
des données invalides ne doivent jamais atteindre une image. Sans ce verrou, oublier une
étape un jour de fatigue produirait des figures fausses — et rien ne planterait.

Sorties : `data/processed/`, `results/summary_*.csv`, `results/run_report.md`, `figures/`.

À ne pas confondre avec [`harness/runner.py`](harness/runner.py), qui produit l'**ordre
randomisé** dans lequel lancer les encodages — donc *avant* toute mesure.

### Vérifier la chaîne

```bash
pytest tests/ -v        # 40 tests
```

---

## Pièges vérifiés dans le code source

Trouvés en lisant le code réel de TMC2 — à ne pas réapprendre à nos dépens :

1. **Le pipeline n'est pas frame-par-frame.** `PCCEncoder.cpp:71` — TMC2 exécute une étape sur
   les **32 frames d'un GOF**, puis passe à la suivante. Conséquence : **n = 1 par étape et par
   exécution**. Les intervalles de confiance reposent sur les répétitions *entre* exécutions.

2. **Configuration qui s'écrase en cascade.** `longdress_vox10.cfg` force
   `iterationCountRefineSegmentation` à **50**, Owlii à **20**, le commun est à **10**.
   Comparer longdress à loot sans épingler cette valeur compare des *configurations*, pas des
   contenus — **facteur 5×** sur l'étape supposée dominante.

3. **L'ordre des exécutions doit être randomisé.** Sur un CPU qui throttle, un ordre groupé
   (tout A puis tout B) produit jusqu'à **84 % de faux positifs** à n=10.

4. **Chronomètre déjà présent.** `PCCChrono.h` est inclus dans `PCCEncoder.cpp:45` avec
   `Stopwatch` et `StopwatchUserTime` — ne rien importer d'autre.

5. **RAPL : Linux ≠ Windows.** Sous Linux, `/sys/class/powercap/intel-rapl:0/energy_uj` se lit
   sans droits admin. Sous Windows, il faut un pilote noyau signé et une élévation — c'est la
   raison directe de la décision du 24/10 : une seule plateforme de mesure (Fedora), la
   comparaison 2-plateformes étant abandonnée.

---

## Référence pour la comparaison

**Alexiou et al. (2019)** — *A comprehensive study of the rate-distortion performance in MPEG
point cloud compression*, APSIPA Trans. SIP, vol. 8, e27. DOI `10.1017/ATSIP.2019.20`

Mêmes séquences, mêmes numéros de frame, mêmes 5 points de débit CTC que nous.

> ⚠️ **Limite** : cet article publie des courbes MOS et des corrélations, **pas** un tableau
> chiffré bitrate/PSNR. La comparaison est donc une **validation méthodologique** (notre
> configuration est conforme à une étude publiée), pas un diff chiffre-à-chiffre.

Bibliographie complète : [`web/articles.html`](web/articles.html)

---

## Utiliser le board

Le board affiche les tâches, leurs dépendances, et ce que chacun peut démarrer maintenant.
Les **statuts et les sous-tâches cochées** sont partagés via Git : les deux vivent dans
`data/board-state.json`, donc chacun voit l'avancement fin de l'autre après un `git pull`.

### Lancer le board

```bash
python scripts/board_server.py
```

La page s'ouvre sur <http://127.0.0.1:8750/web/taches.html>.

Ce petit serveur local existe pour une raison précise : **un navigateur ne peut pas écrire dans
un fichier du disque**. Avec Live Server ou un double-clic, le bouton *Enregistrer* reste
désactivé et il faut passer par *Exporter* pour copier le JSON à la main.

### Le cycle de travail

```
  Déplacer une carte      → badge « à exporter » sur la carte
  Cliquer Enregistrer     → écrit data/board-state.json
  git commit && git push  → l'autre le reçoit
  git pull + recharger    → tu vois ses changements
```

Le serveur refuse tout JSON invalide, tout statut inconnu ou tout `subs` malformé plutôt que
d'écraser le fichier partagé, et conserve la version précédente dans `board-state.json.bak`.

### Le format de `data/board-state.json`

```json
"B2": {
  "status": "done",          // todo | doing | blocked | done
  "by": "AE",                // AE = Abdelaali, MM = Mohamed
  "at": "2026-10-18",
  "note": "…",               // contexte libre, lu par l'autre
  "subs": [0,1,2,3,4,5,6,7,8]  // indices des sous-tâches cochées
}
```

`subs` contient les **indices** des sous-tâches cochées, `0` étant la première de la liste
affichée sur la carte. Les cocher dans le board est le plus simple, mais le fichier reste
modifiable à la main.

> **Attention** : ces indices renvoient à l'ordre du tableau `TASKS` dans `web/taches.html`.
> Si on réordonne ou supprime une sous-tâche, les `subs` déjà enregistrés désignent la
> mauvaise ligne et doivent être réajustés. Un indice hors bornes est ignoré à l'affichage.

### Ce que les couleurs disent

| Indice | Signification |
|---|---|
| Badge **prêt** | Rien ne bloque cette tâche, elle peut démarrer |
| Badge **attend A2, B1** | Ces tâches doivent être finies d'abord |
| Carte grisée | Bloquée par une dépendance |
| Pastille **A jour avec Git** | Le board correspond au fichier versionné |
| Pastille **N à exporter** | N changements pas encore enregistrés |
| Barre **3/5** sur une carte | 3 sous-tâches cochées sur 5 |

---

## Suivi du projet

| Page | Contenu |
|---|---|
| [`web/taches.html`](web/taches.html) | Board des tâches (glisser-déposer, dépendances, statuts partagés) |
| [`web/plan.html`](web/plan.html) | Planning S1 → S7 |
| [`web/articles.html`](web/articles.html) | Bibliographie vérifiée |
| [`web/vpcc-energymap.html`](web/vpcc-energymap.html) | Explorateur interactif du pipeline |
