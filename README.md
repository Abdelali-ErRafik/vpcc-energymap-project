# V-PCC EnergyMap

**Où va l'énergie dans V-PCC ?** Une carte de l'énergie et du temps de l'encodeur MPEG TMC2, par étape et par sous-étape, avec un modèle de coût validé sur une séquence tenue à l'écart.

**Abdelaali ER-RAFIK** (analyse, statistiques, figures, article) et **Mohamed MOUSSAAIF** (instrumentation, mesures).

📄 **Lire l'article (français, version recommandée) :** [`paper/preprint-fr.pdf`](paper/preprint-fr.pdf) (mise en page moderne) · [`paper/main-fr.pdf`](paper/main-fr.pdf) (format conférence IEEE).
📄 **Article en anglais :** [`paper/preprint.pdf`](paper/preprint.pdf) (mise en page moderne) · [`paper/main.pdf`](paper/main.pdf) (format conférence IEEE). Les deux langues disent la même chose : un test vérifie que chaque nombre, référence, figure et tableau est identique ([`paper/README.md`](paper/README.md)).

---

## Ce que nous avons trouvé

Mesures faites avec le compteur d'énergie du package du processeur (RAPL) sur un seul ordinateur portable, quatre séquences MPEG, une image all-intra chacune, 1008 encodages randomisés et répétés, intervalles de confiance à 95 %.

- **Trois étapes portent 94–96 % de l'énergie des dix étapes mesurées :** la génération des patches (24–39 %), l'encodage vidéo de la géométrie (30–36 %) et l'encodage vidéo des attributs (25–34 %).
- **Dans l'encodeur vidéo HM, la décision de mode prend environ les deux tiers de l'énergie** (64–67 %, estimée à partir des parts de temps). Additionnée sur les deux encodages HM, elle dépasse la génération des patches dans son ensemble.
- **La génération des patches dépend du contenu.** L'estimation des normales domine sur une séquence, le raffinement de la segmentation sur les trois autres.
- **Un levier peu coûteux, à confirmer :** passer le nombre de voisins `k` de 16 à 8 réduit l'énergie de l'encodeur de 3,7 % en moyenne (9,7–18,6 J sur 383–485 J ; avec trois blocs, l'IC à 95 % exclut zéro sur seulement 2 séquences sur 4) pour +0,6–1,6 % de débit, alors que sur toute la plage testée de `k` le PSNR de géométrie varie d'au plus 0,12 dB et le PSNR de couleur d'au plus 0,27 dB (savoir si cela est rentable à qualité égale demande la campagne BD-rate, voir *État d'avancement*).
- **La mesure elle-même coûte peu, et un seul thread est un choix raisonnable.** Les sondes natives ajoutent 3,4 % au temps et 3,9 % à l'énergie d'un encodage ; passer d'un à six threads raccourcit l'encodage de 7–16 % mais ne réduit son énergie que de 2–6 %.
- **Prédiction du coût avec des mesures de référence.** Les modèles spécifiés à l'avance manquent plusieurs critères d'évaluation. Sur les quatre plis tenus à l'écart, M4 utilise la moyenne de quatre encodages à la configuration de référence de chaque séquence testée et obtient une erreur absolue moyenne en pourcentage de 1,6–2,9 % sur l'énergie de l'encodeur. M4 a été conçu après avoir regardé les données. Sa précision reste à confirmer sur une séquence indépendante.

---

## Où regarder

| Je veux… | Aller à |
|---|---|
| lire le résultat | [`paper/`](paper/README.md) |
| voir les mesures brutes | [`data/`](data/README.md) : les lots A à E sont les cinq utilisés dans l'article |
| régénérer les figures et les tableaux | [`analysis/`](analysis/README.md), commandes plus bas |
| voir comment les mesures ont été faites | [`instrumentation/`](instrumentation/README.md) (patch pour TMC2 et HM) et [`harness/`](harness/README.md) (programmes de mesure) |
| vérifier que le code est testé | [`tests/`](tests/README.md) : `pytest tests -q` |
| voir la présentation de soutenance | [`sources/presentation/`](sources/presentation/README.md) : PowerPoint, PDF, notes de l'orateur |
| vérifier ce qui avait été fixé avant de lancer les modèles | [`paper/PROTOCOLE_MODELE_COUT.md`](paper/PROTOCOLE_MODELE_COUT.md) : hypothèses, modèles, critères de succès C1–C4 |

## Plan du dépôt

```
vpcc-energymap-project/
├── paper/              l'article : sources LaTeX, quatre PDF, bibliographie, tableaux générés
├── analysis/           Python : données → modèles → figures → tableaux de l'article (+ anciens scripts de suivi)
├── instrumentation/    nos modifications de TMC2 et de HM (patch + sondes) et l'outil qui les applique et les vérifie
├── harness/            programmes qui pilotent TMC2 et lisent RAPL (un par campagne de mesure)
├── data/               mesures brutes des cinq lots utilisés dans l'article (CSV, manifestes, copies de configuration, journaux)
├── results/            tableaux calculés depuis data/ (results/article/ alimente l'article)
├── figures/article/    les figures de l'article, dessinées à leur taille finale
├── tests/              suite pytest (nombres de l'article, figures, code d'analyse, programmes de mesure, instrumentation)
├── sources/            la présentation de soutenance (PowerPoint, PDF, notes de l'orateur, graphiques)
├── requirements.txt    dépendances Python
├── CITATION.cff        comment citer
└── LICENSE             MIT (code et nos mesures ; notices des tiers plus bas)
```

Chaque dossier publié a son propre `README.md` qui dit ce qu'il contient et quel fichier ouvrir en premier.

---

## Reproduire l'article à partir des données

Il faut Python 3.10 ou plus récent (développé sous 3.12) et, pour les PDF, une installation complète de TeX Live (`pdflatex`, `bibtex`). Les figures utilisent LaTeX pour leur texte quand il est disponible, et une police intégrée sinon.

```bash
git clone https://github.com/Abdelali-ErRafik/vpcc-energymap-project.git
cd vpcc-energymap-project
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -r requirements.txt

python analysis/article_donnees.py          # lots A/B/C  ->  results/article/runs.csv, stages.csv
python analysis/article_surcout_threads.py  # lots D/E (threads, coût des sondes)  ->  results/article/threads_effets.csv, surcout_*.csv
python analysis/article_modele_cout.py      # modèles de coût, une séquence laissée de côté à tour de rôle
python analysis/article_ablations.py        # ablations du modèle calibré
python analysis/article_figures.py          # figures/article/pdf/*.pdf          (ajouter --lang fr pour pdf_fr/)
python analysis/article_tables.py           # paper/tables/*.tex                 (ajouter --lang fr pour tables_fr/)

cd paper                                    # anglais : preprint, main    français : preprint-fr, main-fr
pdflatex preprint && bibtex preprint && pdflatex preprint && pdflatex preprint
pdflatex main     && bibtex main     && pdflatex main     && pdflatex main
```

Pour la version française, lancer une seconde fois les deux générateurs avec `--lang fr`, puis compiler `preprint-fr` et `main-fr` de la même façon.

Aucun nombre des figures et des tableaux n'est tapé à la main : ils sont générés à partir de `results/article/*.csv`, eux-mêmes calculés depuis `data/`. Les nombres cités dans le texte courant ont été recopiés à la main depuis ces fichiers ; deux tests les protègent : `tests/test_article_chiffres.py` les recalcule depuis les CSV et les mesures brutes et exige leur présence mot pour mot dans le texte anglais, et `tests/test_article_langues.py` garde le texte français identique à l'anglais sur chaque nombre.

```bash
pytest tests -q          # 415 tests avec un arbre TMC2 présent ; sur un clone propre, 329 réussissent et 93 se sautent d'eux-mêmes (ni TMC2, ni g++)
```

## Refaire les mesures sur sa propre machine

Les mesures demandent Linux, un compteur d'énergie RAPL lisible et un TMC2 compilé : elles se font donc sur la machine de mesure, pas dans l'environnement d'analyse.

1. Compiler l'encodeur instrumenté : [`instrumentation/README.md`](instrumentation/README.md) (TMC2 amont au commit `d47e6ce`, notre patch, puis HM).
2. Lancer une campagne depuis [`harness/`](harness/README.md), par exemple `harness/run_tmc2_native_four_sequences.py` (lot C, 480 encodages, environ 23 h).
3. Ajouter le nouveau dossier de sortie à `LOTS` en haut de `analysis/article_donnees.py`, puis relancer la chaîne ci-dessus.

Les nuages de points 8i ne sont **pas** dans ce dépôt (voir *Licences*) ; les programmes de mesure les attendent à un chemin donné en ligne de commande.

---

## État d'avancement

L'article est une prépublication ; il inclut l'expérience sur le nombre de threads (lot D) et l'expérience sur le coût de l'instrumentation (lot E).

- **Le BD-rate de `k` = 8 contre 16** à qualité égale sur cinq points de débit est hors du périmètre de cette étude. La comparaison présentée utilise des QP fixés.
- **Reconstruire l'encodeur depuis un clone propre :** l'instrumentation est complète dans le dépôt. Notre modification de TMC2 est un patch de 5 fichiers plus 2 nouveaux fichiers ; notre modification de HM est de 21 lignes ajoutées dans six fichiers, et les 16 fichiers HM de la compilation du lot C sont inclus. Rejouée sur des arbres amont neufs, chaque fichier correspond au manifeste du lot C. La compilation elle-même n'a pas été rejouée.
- **Machine de mesure.** Environ 15 GiB de RAM utilisable. Le noyau Linux était `7.2.15-300.fc45` pour les lots A–C et `7.3.6-300.fc45` pour les lots D–E. Les journaux TuneD montrent l'alimentation secteur et le profil `balanced` pour les cinq lots. Le gouverneur CPU (`powersave`) et la puissance du package au repos (3,3–3,5 W) ont été relevés lors de trois pilotes. Ces valeurs de plateforme ont été rapportées par l'auteur qui a fait les mesures ; les sorties brutes des commandes et les journaux des pilotes ne sont pas dans ce dépôt.
- **Limites de l'étude :** un seul ordinateur portable, quatre séquences, une image chacune, all-intra, un thread. Sur les processeurs AMD, le compteur RAPL est modélisé et non mesuré : les joules absolus sont donc moins fiables que les effets relatifs, et nous ne comparons jamais les joules d'un lot à l'autre.

## Licences et éléments tiers

- **Notre code et nos mesures :** MIT, voir [`LICENSE`](LICENSE).
- **TMC2 et HM :** les sources amont ne sont pas redistribuées. `instrumentation/` contient notre patch contre TMC2, deux nouveaux fichiers de notre cru, et 16 fichiers source HM complets exportés de notre compilation (six avec nos sondes). Les fichiers HM gardent la licence propre à HM, indiquée dans leurs en-têtes ; TMC2 garde aussi la sienne ([MPEGGroup/mpeg-pcc-tmc2](https://github.com/MPEGGroup/mpeg-pcc-tmc2)).
- **Nuages de points :** les séquences 8i Voxelized Full Bodies, version 2 (longdress, loot, redandblack, soldier) ne sont pas incluses ; il faut les obtenir auprès de leurs propriétaires, selon leur licence. [`data/ENTREES_PLY.md`](data/ENTREES_PLY.md) donne la page officielle, les quatre trames utilisées (1300, 1200, 1550, 690) et la façon de vérifier les fichiers.
- **Articles cités :** non redistribués ; voir `paper/refs.bib`.

## Citer

Voir [`CITATION.cff`](CITATION.cff) (GitHub affiche un bouton « Cite this repository »).
