# Campagne BD-rate : *k* = 8 contre *k* = 16 — mode d'emploi

**Pour Mohamed.** Quatre fichiers nouveaux, plus ce mode d'emploi ; aucun fichier existant n'est modifié.

| Fichier | Rôle |
|---|---|
| `harness/run_tmc2_k_bdrate_campaign.py` | lance la campagne : plan, exécutions, reprise après arrêt |
| `analysis/bdrate_k.py` | lit le `results.csv` produit et calcule BD-rate, énergie agrégée, BD-énergie |
| `tests/test_bdrate_k.py` | 52 tests de la méthode et de l'analyse (sans machine) |
| `tests/test_campagne_bdrate_reprise.py` | 86 tests du lanceur avec un faux encodeur (sans machine) |

---

## 1. Pourquoi cette campagne

Notre suivi du 23/11 dit que passer *k* de 16 à 8 économise de l'énergie « sans
changer la qualité, pour +1 % de débit ». **Ce n'est pas défendable tel quel** :
c'est mesuré à **un seul** point de débit (r3). Si le flux grossit de 1 %, la
qualité n'est pas « inchangée » : on l'a payée en bits.

La réponse standard est le **BD-rate** (Bjontegaard) : le surcoût de débit **à
qualité égale**, mesuré sur plusieurs points de débit (il en faut au moins 4 ; le
CTC en définit 5, r1 à r5).

Cette campagne répond à **deux questions qui n'ont pas le même coût** :

| Question | Ce qu'il faut | Encodages | Durée estimée |
|---|---|---|---|
| **BD-rate** : combien de bits en plus, à qualité égale ? | 1 bloc : le flux est déterministe (un seul flux par cellule sur nos 240 + 216 encodages) | **40** | ~2 h |
| **Énergie** : combien de joules en moins ? | 5 blocs : l'énergie varie d'une répétition à l'autre | **200** | ~10 h |

Durées : hypothèse prudente de 60 s d'encodage + 120 s de refroidissement par
exécution (c'est ce qu'affiche `--dry-run`) ; le pilote te donnera la vraie durée.

**Pourquoi 5 blocs et pas 3.** Au 15/11 (énergie du processus, r3), l'écart apparié
*k* = 8 contre *k* = 16 a un écart-type de 1,60 / 1,86 / 2,18 / 3,81 points
(longdress / loot / redandblack / soldier). Avec 3 répétitions, l'IC à 95 % d'**une**
cellule fait donc de ±4 à ±9 points : il contient zéro même si l'effet est réel.
L'estimation **principale** est donc **agrégée** sur toutes les cellules ; le
tableau par cellule est explicitement exploratoire.

**Ordre de grandeur à attendre pour l'énergie.** On mesure ici l'énergie du
**processus complet** (RAPL, métriques comprises) : −2,95 % en moyenne sur les 4
séquences au 15/11 (r3). Les « 4 à 6 % » du suivi sont l'énergie de l'**encodeur**
seul (7 étapes) : ne pas s'attendre à ce chiffre ici. Les joules de ce lot ne se
comparent à ceux d'aucun autre lot.

---

## 2. Lancer, dans cet ordre

Les chemins par défaut sont ceux de ton script natif (`--tmc2-root`,
`--dataset-root`, `--rapl-root`, `/usr/bin/time`) ; ajuste-les si besoin.

```bash
# 0. Les tests (n'importe quelle machine, ~10 s). Attendu : 138 passed
#    pytest ne figure pas dans requirements.txt : pip install pytest si besoin
python -m pytest tests/test_bdrate_k.py tests/test_campagne_bdrate_reprise.py -q

# 1. Le plan, sans rien exécuter (instantané)
python harness/run_tmc2_k_bdrate_campaign.py --output-dir /tmp/essai --dry-run

# 2. La MACHINE : encodeur, configs, nuages de points, compteur RAPL, espace disque
#    (quelques secondes, aucun encodage). Code de sortie 2 + la liste des problèmes sinon.
python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_v1 --check

# 3. Le pilote : 1 séquence, 1 bloc = 10 encodages (~30 min)
python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_pilot \
    --sequences longdress --blocks 1

# 4a. BD-rate seul : 1 bloc, 4 séquences = 40 encodages (~2 h)
python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_bd --blocks 1

# 4b. BD-rate + énergie : 5 blocs = 200 encodages (~10 h)
python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_v1

# 5. L'analyse (n'importe quelle machine)
python analysis/bdrate_k.py --lot data/k_bdrate_v1 --csv results/bdrate_k.csv
```

### Ce qu'il faut regarder dans le pilote avant de lancer les 10 heures

```bash
python - <<'EOF'
import csv
lignes = list(csv.DictReader(open('data/k_bdrate_pilot/results.csv')))
for r in lignes:
    print(r['rate_point'], 'k=' + r['k'], r['status'], r['parameter_validation'], r['status_detail'],
          'occ=' + r['occupancy_precision'], r['bitstream_sha256'][:8], r['total_bpp'],
          r['psnr_p2point'], r['psnr_y'], r['rapl_package_energy_j'])
for k in ('16', '8'):
    empreintes = {r['bitstream_sha256'] for r in lignes if r['k'] == k}
    print(f'k={k} : {len(empreintes)} flux distincts sur 5 points de débit (attendu : 5)')
EOF
```

- `status` = `success` partout. « success » veut dire **utilisable par l'analyse** : code 0, paramètres
  effectifs conformes (`parameter_validation` = `ok`), flux non vide, PSNR géométrie et couleur Y présents
  et finis, énergie RAPL > 0. Sinon l'exécution est en échec et `status_detail` dit pourquoi ;
- `occupancy_precision` = **2 pour ctc-r5**, 4 ailleurs ;
- **5 flux distincts** pour chaque valeur de *k* : si deux points de débit donnent le
  même flux, les QP n'ont pas été appliqués (voir §6) ;
- `total_bpp`, `psnr_p2point` et `psnr_y` **augmentent** de r1 à r5 ; `rapl_package_energy_j` est renseigné partout ;
- `commands.jsonl` (la commande exacte de chaque exécution) montre **5 valeurs de `--geometryQP`** :
  `grep -o -- '--geometryQP=[0-9]*' data/k_bdrate_pilot/commands.jsonl | sort | uniq -c` doit afficher
  16, 20, 24, 28 et 32, **chacune 2 fois** (une par valeur de *k*), et `--occupancyPrecision=2` ne doit
  apparaître que dans les 2 commandes de ctc-r5.

Puis `python analysis/bdrate_k.py --lot data/k_bdrate_pilot` doit afficher un BD-rate
pour longdress (5 points). L'énergie agrégée n'a pas d'IC avec un seul bloc : normal.

---

## 3. Le plan

4 séquences × 5 points de débit × 2 valeurs de *k* × 5 blocs = **200 encodages**.
`--sequences`, `--rate-points` et `--blocks` l'ajustent (le BD-rate exige au moins
4 points de débit).

Un **bloc** est une passe complète sur toutes les cellules (séquence, point de
débit), dans un ordre aléatoire. Dans chaque cellule, *k* = 16 et *k* = 8 sont
lancés **l'un après l'autre** (ordre tiré au sort) : environ 3 minutes les séparent,
contre 37 minutes en moyenne (jusqu'à 90) quand on mélange toutes les exécutions
d'un bloc, comme nos lots précédents. Toute dérive lente (ventilateur, température
de la pièce, autre processus) entrait directement dans la différence appariée ;
en simulation, l'écart-type de cette différence est divisé par 1,5 à 2,8. L'ordre à
l'intérieur de la paire est tiré au sort pour qu'un effet d'ordre ne biaise pas le
résultat ; l'analyse le mesure (section 5 du rapport).

Le plan est écrit dans `plan.csv` ; **c'est lui qui fait foi** à la reprise.

---

## 4. Lire le rapport

| Section | Contenu | Statut |
|---|---|---|
| 1 | **BD-rate** sur le PSNR géométrie (p2point) et couleur (Y), une ligne par séquence. Positif = *k* = 8 a besoin de **plus** de bits à qualité égale. Calculé sur les points de débit communs aux deux courbes. | résultat |
| 2 | **Énergie agrégée** : variation d'un jeu CTC complet (somme des points de débit), bloc par bloc, puis moyenne ± IC 95 % sur les blocs. | **estimation principale** |
| 3 | **BD-énergie** : variation d'énergie à qualité égale (les joules prennent la place du débit). Mis en regard du BD-rate, c'est le bilan : *« k = 8 achète X % d'énergie pour Y % de débit »*. | résultat |
| 4 | Énergie par cellule, avec IC si n ≥ 3. | **exploratoire** |
| 5 | Effet d'ordre dans la paire. Un avertissement n'apparaît que si l'écart dépasse 2 erreurs-types **et** 0,5 point. | contrôle |

Le périmètre est rappelé en tête du rapport. Sans `--csv`, rien n'est écrit sur disque.

**L'analyse refuse de produire un chiffre plutôt que d'en inventer un** (message
`REFUS` + la raison) dans ces cas :

- moins de 4 points de débit communs aux deux courbes ;
- PSNR ou débit non monotone (signe d'une mesure douteuse, on ne l'intègre pas en silence) ;
- plages de PSNR qui ne se recouvrent pas ;
- exécution dont les paramètres effectifs ne sont pas ceux demandés, `run_id` ou cellule en double ;
- flux ou qualité **différents** d'un bloc à l'autre pour une même cellule : le BD-rate
  suppose un encodeur déterministe. `--allow-nondeterministic` passe outre, en
  affichant la liste ; à n'utiliser qu'en connaissance de cause.

`python analysis/bdrate_k.py --autotest` vérifie la méthode sans données : une
courbe comparée à elle-même donne 0, un débit ×1,10 donne +10 %, et l'intégrale PCHIP
et le quantile de Student sont comparés à SciPy quand il est installé.

---

## 5. Si ça s'arrête

`results.csv` est écrit ligne par ligne : un arrêt ne perd que l'exécution en cours.

- **Relancer sans `--resume`** dans un dossier qui contient déjà des résultats est
  **refusé** (on ne mélange pas deux campagnes par accident).
- **`--resume`** : relit `plan.csv`, saute les exécutions réussies, archive les échecs
  dans `echecs.csv` (journal renommé en `*.echec-<date>.log`) puis les rejoue.
  `results.csv` ne contient jamais deux lignes pour un même `run_id`.
- Une reprise est **refusée** si le binaire de l'encodeur a changé depuis le début, ou
  si `--native`, `--no-hmlib` ou la disponibilité du compteur diffèrent.
- Une erreur du compteur RAPL, un dépassement de délai (`--run-timeout`) ou une erreur
  de lancement **arrêtent** la campagne proprement (échantillonneur fermé, lignes déjà
  écrites conservées). Le compteur est invalide après une erreur : continuer ne
  donnerait que des exécutions sans énergie.
- Codes de sortie : **0** tout est réussi · **1** des exécutions ont échoué (rejouables
  avec `--resume`) · **2** refus de démarrer · **3** arrêt sur erreur · **130** Ctrl-C.

Les reconstructions et fichiers intermédiaires (plusieurs Mo par exécution) sont
**supprimés** après lecture du journal, pour les exécutions réussies : seuls le flux
final et son empreinte sont conservés. `--keep-reconstructions` les garde.

Dans le dossier de sortie : `plan.csv`, `results.csv`, `echecs.csv` (s'il y en a),
`manifest.json` (empreinte du binaire, options, reprises), `commands.jsonl` (commande exacte de chaque
exécution), `logs/`, `bitstreams/`.

**Messages fréquents.**

| Message | Que faire |
|---|---|
| `ERREUR : la machine n est pas prete` + une liste | corriger chaque point de la liste, relancer `--check` |
| `contient deja N ligne(s)` | `--resume` pour continuer cette campagne, ou un nouveau `--output-dir` pour en faire une autre |
| `reprise refusee` | le binaire ou une option a changé depuis le début : on ne mélange pas, nouveau dossier |
| `pas de mesure d energie` | aucun domaine RAPL sous `--rapl-root` (défaut `/sys/class/powercap`) : vérifier le chemin |
| `compteur RAPL inutilisable` | droits de lecture de `/sys/class/powercap/.../energy_uj` (pas de `sudo` dans le script) ; `--allow-no-rapl` ne mesure que temps et débit |
| `ECHEC : …` pendant la campagne | l'exécution est marquée en échec et sera rejouée par `--resume` ; la raison est dans `status_detail`, `parameter_validation`, `return_code` et dans son journal |

**Quand c'est fini.** Le dossier du lot est déjà dans `data/` (c'est `--output-dir`) : signale-le dans
`data/board-state.json`, comme pour tes lots précédents. Les flux (`bitstreams/`, `*.bin`) sont déjà ignorés par Git ; garde `results.csv`,
`plan.csv`, `manifest.json`, `commands.jsonl`, `echecs.csv` et `logs/`. Ne lance pas l'analyse d'un lot
incomplet sans le dire : l'énergie agrégée écarte les blocs incomplets et l'affiche.

---

## 6. Un piège à connaître

`base.build_tmc2_command` est **définie deux fois** dans
`run_tmc2_repeated_energy_ci.py`. Celle qu'on obtient à l'import est une enveloppe
(ligne ~360) qui ajoute **après tous les fichiers de configuration** :

```
--iterationCountRefineSegmentation=…  --nnNormalEstimation=…  --geometryQP=…  --attributeQP=…  --occupancyPrecision=4
```

avec les valeurs de `base.CURRENT`, et la précision d'occupation **en dur à 4**.

Si on ne fait rien, les cinq points de débit sont encodés avec les QP de la baseline
(ceux de r3) et r5 avec une précision de 4 au lieu de 2 : **les cinq points sont
identiques et le BD-rate n'a aucun sens.** Le lanceur remplit donc `CURRENT` avec les
valeurs **du point de débit**, corrige la précision après coup, et un `assert` vérifie
la commande avant chaque exécution. `base.append_csv` est enveloppée de la même façon
(elle force `occupancy_precision=4`) : le lanceur écrit son CSV lui-même.

Si tu ajoutes un jour un balayage de points de débit à ton propre script, le même
piège t'attend.

---

## 7. Ce qui a été vérifié, et ce qui ne l'a pas été

**Vérifié, sans machine :**

- **La méthode** : 14 contrôles à réponse connue (`--autotest`), dont l'égalité
  avec l'intégrale PCHIP de SciPy et le quantile de Student de SciPy.
- **Bout en bout** : sur un lot synthétique où la vérité est connue (+8 % de débit,
  −5 % d'énergie), l'analyse retrouve **+8,00 %**, **−5,01 %** et un BD-énergie de
  −5,06 / −4,96 %.
- **Le lanceur, avec un faux encodeur qui relit vraiment les fichiers de config** :
  commandes différentes pour les 5 points de débit, r5 à la précision 2, *k* seul écart
  entre les deux bras ; arrêt sur erreur RAPL puis reprise sans doublon ; refus sans
  `--resume` ; échecs archivés puis rejoués ; refus si le binaire change ; `--check`
  refuse chaque élément manquant ; interruption au clavier.
- **Les tests ont des dents** : 128 bugs volontaires, injectés un par un dans les deux scripts (signe du
  BD-rate inversé, paires non consécutives, refroidissement supprimé, QP de la baseline à la place de
  ceux du point de débit, précision d'occupation de r5 perdue, options HMLIB retirées…), sont tous
  attrapés par la suite. Un premier essai en laissait passer 17 : chacun a donné un test.
- **Plan** : séparation exacte d'une exécution entre les deux membres d'une paire,
  *k* = 8 en 1re position dans 50 paires sur 100 (graine par défaut).
- Le lecteur de paramètres des journaux a été validé sur 864 lectures de journaux réels
  des lots précédents.

**Non vérifié — c'est le rôle du pilote :**

- **Rien n'a été exécuté sur une vraie machine Linux avec RAPL.** Le faux encodeur imite
  les journaux que lisent les parseurs de `base` ; le vrai binaire peut différer.
- Les durées sont des estimations.
- Le comportement de ton `PccAppEncoder` avec `--nbThread=1` et les options HMLIB : le
  lanceur reprend celles de ton script natif.

---

## 8. Périmètre : ce que le résultat permettra de dire, et ce qu'il ne permettra pas

C'est **un BD-rate intra à une image** : 1 image par séquence, all-intra, 4 séquences,
**1 machine, 1 fil**. Ce n'est **pas** un BD-rate CTC complet (qui porte sur des
séquences dynamiques). L'énergie est celle du paquet (RAPL), pas la prise murale, et
elle comprend environ 19 % de travail non sondé (métriques, etc.).

Si le BD-rate est petit et l'énergie agrégée négative et IC hors zéro, la phrase
devient : *« sur ces 4 images, en all-intra, sur cette machine, *k* = 8 coûte X % de
BD-rate et économise Y % d'énergie du processus »*. Pas plus. Il reste non testé : le
mode sans perte, d'autres machines, les plans de projection 10/18
(`additionalProjectionPlaneMode` ≠ 0), les nuages bruités.

---

## 9. Après cette campagne

1. **Une deuxième machine** : tous nos chiffres viennent d'un seul processeur. Relancer
   la même campagne ailleurs ne coûte que du temps machine.
2. **Plus de répétitions** sur le balayage de paramètres : aujourd'hui seules 7
   cellules sur 64 survivent à la correction de Holm (n = 3).
3. **Les réglages de recherche de mode de HM** : la décision de mode pèse 63 à 66 % des
   deux encodages vidéo (Q2 du suivi), un levier bien plus gros que *k*.
