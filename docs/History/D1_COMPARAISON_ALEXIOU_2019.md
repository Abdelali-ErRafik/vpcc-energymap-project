# D1 — Comparaison méthodologique avec Alexiou et al. 2019

> **Statut** : rédigé le 18/10/2026, à partir d'une **lecture intégrale du PDF**
> (27 pages, archivé dans [`docs/articles/alexiou2019_rd_performance_mpeg_pcc.pdf`](articles/alexiou2019_rd_performance_mpeg_pcc.pdf)).
> Chaque affirmation sur l'article est appuyée par une citation et un numéro de page.

**Référence complète**
Alexiou, E., Viola, I., Borges, T. M., Fonseca, T. A., de Queiroz, R. L., Ebrahimi, T.
*A comprehensive study of the rate-distortion performance in MPEG point cloud compression.*
APSIPA Transactions on Signal and Information Processing, vol. 8, e27, 2019.
DOI [10.1017/ATSIP.2019.20](https://doi.org/10.1017/ATSIP.2019.20) · Open Access (CC BY-NC-ND 4.0)

---

## 1. Pourquoi cet article, et ce qu'on peut légitimement en tirer

Le sujet demande de confronter nos résultats à un article de référence. Alexiou et al. 2019
est le bon choix pour une raison précise : c'est l'étude publiée dont la **configuration
d'encodage recoupe le plus exactement la nôtre** — mêmes séquences, mêmes identités de frame,
mêmes points de débit CTC, même codec.

Mais il faut être net sur un point dès le départ, parce qu'il détermine toute la suite :

> **Cet article ne mesure ni temps, ni énergie, ni complexité. Aucune de nos mesures n'a de
> contrepartie chiffrée dedans.**

Vérifié par recherche exhaustive sur le texte intégral : les termes *encoding time*, *runtime*,
*execution time*, *complexity*, *computational*, *CPU* et *profiling* n'apparaissent **nulle
part** dans l'article. Les deux seules occurrences de « energy » et « power » sont sans rapport
avec la consommation (p. 4 « strain energy » d'un maillage ; p. 5 « prediction power » d'une
métrique).

**Conséquence directe** : cet article ne peut pas servir à valider nos chiffres. Il sert à
valider notre **protocole**. C'est une comparaison méthodologique, et prétendre autre chose
serait malhonnête. Les points 2 et 3 ci-dessous font ce travail ; le point 5 dit où chercher
un ordre de grandeur pour les temps.

---

## 2. Ce qui correspond exactement

### 2.1 Les séquences et les identités de frame

L'article, p. 7 (section IV.A) :

> *« The former set of point clouds consists of the longdress [55] (longdress_vox10_1300),
> loot [55] (loot_vox10_1200), redandblack [55] (redandblack_vox10_1550), soldier [55]
> (soldier_vox10_0690), and the20smaria [56] (HHI_The20sMaria_Frame_00600) models, which were
> obtained from the MPEG repository. »*

| | Alexiou et al. 2019 | Notre protocole | |
|---|---|---|---|
| Séquences | longdress, loot, redandblack, soldier (+ the20smaria, + 4 objets) | longdress, loot, redandblack, soldier | **identique** sur les 4 |
| Identités de frame | `longdress_vox10_1300`, `loot_vox10_1200`, `redandblack_vox10_1550`, `soldier_vox10_0690` | les mêmes | **identique** |
| Profondeur de voxel | 10 bits | 10 bits | **identique** |
| Origine | dépôt MPEG | dépôt MPEG | **identique** |

Les quatre séquences que nous utilisons sont donc exactement celles de l'article, à la frame
près. C'est le point le plus solide de la comparaison : nos contenus d'entrée ne sont pas un
choix arbitraire, ils sont ceux d'une étude publiée et des CTC MPEG.

> Note de lecture : `redandblack_vox10_1550` est coupé par un retour à la ligne dans le PDF
> (« redand-black_vox10_1550 »), ce qui le rend invisible à une recherche naïve. Il est bien
> présent.

### 2.2 Les points de débit

L'article, p. 8 (section V.A) :

> *« Moreover, five degradation levels for the V-PCC codec (from most degraded to least
> degraded: R1, R2, R3, R4, R5) were obtained, following the Common Test Conditions document
> released by the MPEG committee [57]. Using the V-PCC codec, the degradation levels were
> achieved by modifying the geometry and texture Quantization Parameter (QP). »*

Deux choses à retenir, et une à corriger.

**Ce qui correspond** : les cinq points R1–R5 sont les points CTC officiels, obtenus en
faisant varier les QP géométrie et texture. C'est la même grille que la nôtre, et notre `r3`
désigne bien le même point de fonctionnement que son R3.

**Attention à ne pas confondre** : l'article utilise **six** niveaux (R1–R6) pour G-PCC, et
**cinq** (R1–R5) pour V-PCC. Comme nous ne travaillons que sur V-PCC, c'est R1–R5 qui nous
concerne. Citer « R1–R6 » dans le rapport serait une erreur.

### 2.3 Le codec

L'article, p. 8 (section IV.B) :

> *« The contents were encoded using the latest versions of the state-of-the-art compression
> techniques for point clouds at the time of this writing, namely version 5.1 of V-PCC [28]
> and version 6.0-rc1 of G-PCC [29]. The configuration of the encoders was set according to
> the guidelines detailed in the MPEG Common Test Conditions document [57]. »*

| | Alexiou et al. 2019 | Notre protocole |
|---|---|---|
| Codec | V-PCC (TMC2) | V-PCC (TMC2) |
| Version | **v5.1** (2019) | **`d47e6ce8` = release-v25.0** (2026) |
| Réglages | MPEG CTC | MPEG CTC |

Même codec, mêmes conditions de test, mais **vingt versions d'écart**. Ce point est traité
au §3.3 : c'est une limite, pas un détail.

---

## 3. Ce qui diffère — et ce que ça interdit de conclure

### 3.1 Un seul point de débit chez nous, cinq chez eux

**C'est un écart que nos notes affirmaient à tort.** Le plan d'équipe
([`docs/PLAN_EQUIPE_ENERGYMAPPING.md`](PLAN_EQUIPE_ENERGYMAPPING.md), lignes 19 et 187) et la
fiche de [`web/articles.html`](../web/articles.html) disent « mêmes 5 points CTC ». La
vérification du harness dit autre chose :

```python
# harness/runner.py:45
CONDITIONS = ["ctc-r3-ai", "ctc-r3-ra"]   # all-intra vs random-access
```

Nous mesurons **un seul point de débit, R3**, dans deux configurations temporelles. Pas cinq.

Ce n'est pas une erreur de conception — c'est un choix défendable : notre objet d'étude est la
**répartition du coût entre les étapes**, pas la courbe débit-distorsion. Un seul point de
fonctionnement représentatif suffit à cartographier où passe le temps, et cinq points
multiplieraient par cinq un budget d'exécution déjà contraint par le refroidissement de 120 s
entre runs.

Mais il faut l'écrire comme un choix, pas le maquiller en correspondance. **Ce qu'on peut
affirmer** : notre R3 est un point CTC officiel, le même que celui de l'article. **Ce qu'on
ne peut pas affirmer** : que notre couverture de la plage de débit égale la sienne.

> **Action** : corriger les trois endroits qui disent « mêmes 5 points CTC » — voir §6.

### 3.2 Contenu statique chez eux, multi-frames chez nous

L'article, p. 7 : *« A total of nine static models are used in the experiments. »*

L'article encode **une seule frame par séquence**. Nous encodons 8 ou 16 frames par exécution
(`frame_count` ∈ {8, 16}, `gof_size` = 32), en deux conditions : `ai` (all-intra) et `ra`
(random-access).

C'est l'écart le plus structurant, et il a une conséquence qu'il faut comprendre :

**Les étapes du pipeline V-PCC n'ont pas le même poids sur une frame isolée que sur un groupe
de frames.** Tout ce qui relève de la cohérence temporelle — l'appariement de patchs entre
frames, le codage inter-frames de la vidéo géométrie — est soit absent, soit dégénéré sur une
frame unique. Or c'est précisément ce que notre `video_encoding` mesure.

Donc : même si l'article *avait* publié des temps par étape, ils ne seraient pas comparables
aux nôtres. L'écart n'est pas qu'une question de version ou de machine — c'est une question
d'objet mesuré. À dire explicitement dans les menaces à la validité (W2).

### 3.3 Vingt versions de TMC2 d'écart

v5.1 (2019) contre release-v25.0 (2026). Entre les deux, le codec a reçu des changements
d'algorithme, pas seulement des corrections : le raffinement de segmentation, le
sur-échantillonnage de la carte d'occupation et le remplissage des patchs ont tous évolué.

**Ce que ça interdit** : attribuer un écart de performance entre nos mesures et une valeur de
2019 à la plateforme, au compilateur ou au réglage. L'explication la plus probable serait
simplement la version du codec.

### 3.4 Ce que l'article mesure, et nous pas

| | Alexiou et al. 2019 | Nous |
|---|---|---|
| Objet mesuré | qualité **perçue** (MOS), corrélation des métriques objectives | **coût de calcul** par étape d'encodage |
| Instrument | ~2 laboratoires, observateurs humains, écrans calibrés BT.709 | horloges `PCCChrono` instrumentées dans TMC2, RAPL |
| Sortie | MOS vs débit, PLCC / SROCC / RMSE / OR | `wall_ms`, `user_ms`, `energy_j` par étape |
| Question posée | *quelle métrique objective prédit le jugement humain ?* | *où part le temps dans l'encodeur ?* |

Les deux études portent sur le même codec, les mêmes contenus, les mêmes points de débit — et
ne mesurent rien en commun. C'est exactement pour ça que la comparaison ne peut être que
méthodologique.

---

## 4. La limite, énoncée franchement

À reprendre telle quelle dans le rapport :

> L'article d'Alexiou et al. (2019) publie des courbes MOS en fonction du débit ainsi que des
> indices de corrélation (PLCC, SROCC, RMSE, OR) entre scores subjectifs et métriques
> objectives. Il **ne publie aucun tableau plat débit/PSNR**, et **aucune mesure de temps,
> de complexité ou d'énergie**. Une comparaison chiffre à chiffre avec nos résultats est donc
> impossible — non par manque d'accès aux données, mais parce que les deux études ne mesurent
> pas la même grandeur.
>
> Ce que la confrontation établit est néanmoins utile : notre configuration expérimentale
> (quatre séquences MPEG en 10 bits, identités de frame exactes, points de débit CTC obtenus
> par variation des QP géométrie et texture, codec TMC2 réglé selon les Common Test
> Conditions) est **conforme à une étude publiée et revue par les pairs**. Nos mesures de coût
> par étape portent donc sur un point de fonctionnement reconnu par la littérature, et non sur
> un réglage arbitraire.

**Vérification des 7 tableaux de l'article** — aucun ne contient de données débit/PSNR pour
V-PCC :

| Tableau | Contenu | Utilisable pour nous ? |
|---|---|---|
| 1 | Configurations expérimentales des études antérieures | non |
| 2 | Provenance et spécifications des contenus (points en entrée/sortie, profondeur) | **oui** — confirme nos séquences |
| 3 | Corrélation entre scores subjectifs des laboratoires | non |
| 4 | Test *t* de Welch sur les modules de codage couleur G-PCC | non |
| 5 | Indices de performance des métriques objectives | non |
| 6 | Paramètres d'encodage **G-PCC** (depth, level, bpp) | non — G-PCC, pas V-PCC |
| 7 | Paramètres d'encodage **G-PCC** (depth, QP, bpp) | non — G-PCC, pas V-PCC |

Les seules colonnes `bpp` de l'article (tableaux 6 et 7) concernent G-PCC. Il n'existe aucune
colonne de débit pour V-PCC.

---

## 5. Où chercher un ordre de grandeur pour les temps

Puisque Alexiou et al. ne donne aucun temps, le recoupement d'ordre de grandeur devait venir
d'ailleurs. Le candidat était **Graziosi et al. 2020** (APSIPA SIP, DOI
[10.1017/ATSIP.2020.12](https://doi.org/10.1017/ATSIP.2020.12)).

> ⚠️ **Vérifié le 18/10 dans le cadre de D2 : cette piste est un échec.** Graziosi 2020 ne
> publie **aucune mesure de temps** non plus — les termes `encoding time`, `runtime`,
> `execution time`, `GHz` et `CPU` sont absents du texte intégral (17 p. lues). La seule
> mention de complexité est qualitative. **Nos deux articles de référence principaux ne
> mesurent donc ni l'un ni l'autre le coût de calcul.** Conséquences et options dans
> [`docs/D2_VERIFICATION_REFERENCES.md`](D2_VERIFICATION_REFERENCES.md).

**Ce que la vérification a donné** :

- [x] Publie-t-il des temps d'encodage ? → **non, aucun**
- [x] Quelle version de TMC2 ? → v1.0 contre v8.0, loin de notre v25.0
- [x] Que publie-t-il alors ? → courbes R-D (D1, D2, PSNR luma) et gains BD-rate, en graphique
- [x] Quelle machine ? → **non précisée**, puisqu'aucun temps n'est mesuré

> **Règle à ne pas enfreindre** : un temps lu dans un article de 2020, sur une version
> inconnue et une machine inconnue, sert à détecter une **absurdité d'ordre de grandeur**
> (un facteur 100 qui révèle un bug de mesure), jamais à valider une valeur. Cette
> vérification relève de D2.

---

## 6. Ce que cette lecture oblige à corriger

La lecture a mis au jour une affirmation fausse, propagée dans trois fichiers. Elle doit être
corrigée avant le rapport, et avant que le prof la lise.

| Fichier | Ligne | Dit | Devrait dire |
|---|---|---|---|
| [`docs/PLAN_EQUIPE_ENERGYMAPPING.md`](PLAN_EQUIPE_ENERGYMAPPING.md) | 19 | « mêmes 5 points CTC » | « point CTC R3, l'un des cinq de l'article » |
| [`docs/PLAN_EQUIPE_ENERGYMAPPING.md`](PLAN_EQUIPE_ENERGYMAPPING.md) | 187 | « mêmes 5 points CTC » | idem |
| [`web/articles.html`](../web/articles.html) | ~124 | « les 5 points de débit officiels R1–R5 » | préciser que l'article en a 5, nous en mesurons 1 (R3) |

Deux autres précisions à ajouter, issues de la lecture :

- la version V-PCC de l'article est **v5.1**, pas seulement « TMC2 v5.1 » sans contexte — et
  l'écart de 20 versions avec notre `d47e6ce8` doit figurer dans les menaces à la validité ;
- l'article encode des **modèles statiques (une frame)**, là où nous encodons 8 à 16 frames.
  Cet écart n'était documenté nulle part et c'est le plus important des trois.

---

## 7. Résumé pour le suivi

**Ce qui est acquis.** Nos quatre séquences, leurs identités de frame exactes, leur profondeur
de voxel, notre codec et notre point de débit R3 sont ceux d'une étude publiée et revue par
les pairs, conforme aux Common Test Conditions MPEG. Notre protocole n'est pas arbitraire.

**Ce qui est impossible.** Toute comparaison chiffrée avec cet article. Il mesure la qualité
perçue par des humains ; nous mesurons le coût de calcul d'un encodeur. Même codec, mêmes
contenus, grandeurs incommensurables.

**Ce qui reste à faire.**
1. Corriger les trois affirmations « 5 points CTC » (§6) — à faire maintenant, c'est une
   inexactitude factuelle dans nos propres documents.
2. Vérifier Graziosi et al. 2020 pour l'ordre de grandeur des temps (§5) — relève de D2.
3. Reporter dans W2 les trois écarts du §3 comme menaces explicites à la validité.

**Si le prof demande « avez-vous comparé à l'article original ? »** — la réponse honnête est :
oui, et la comparaison a montré que l'article de référence ne mesure pas la même grandeur que
nous. Ce qui a été validé, c'est la conformité de notre configuration expérimentale. Et cette
lecture a corrigé une erreur dans nos propres notes, ce qui est précisément à quoi sert une
vérification.
