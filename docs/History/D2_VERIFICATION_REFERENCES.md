# D2 — Vérification des références

> **Statut** : en cours, démarré le 18/10/2026.
> Règle : une référence n'est validée qu'après avoir été **ouverte et lue**. Jamais sur la foi
> d'un résumé de recherche. Une référence proposée en cours de projet portait l'identifiant
> `arxiv.org/html/2604.26815` — année 2604, impossible. Elle a été interceptée avant d'entrer
> dans la bibliographie, et c'est la raison d'être de cette tâche.

---

## Résultat principal : le problème de comparaison chiffrée n'est PAS résolu

D1 avait établi qu'Alexiou et al. 2019 ne publie aucune mesure de temps. La suite logique
était de recouper avec Graziosi et al. 2020. **C'est fait, et la réponse est négative.**

### Graziosi et al. 2020 — vérifié, aucun temps publié

PDF complet lu (17 pages, `%%EOF` présent), archivé dans
[`docs/articles/graziosi2020_overview_vpcc_gpcc.pdf`](articles/graziosi2020_overview_vpcc_gpcc.pdf).

Recherche exhaustive sur le texte intégral :

| Terme | Occurrences |
|---|---|
| `encoding time` | **0** |
| `runtime` / `run time` | **0** |
| `execution time` | **0** |
| `seconds` | 0 (la seule correspondance est « theSecondStep », faux positif) |
| `GHz`, `Xeon`, `CPU` | **0** |
| `elapsed` | **0** |

La seule mention de complexité est **qualitative**, p. 8 :

> *« The common criterion that determines which method to use is a combination of
> rate-distortion performance and computational complexity. »*

C'est une phrase sur le choix entre RAHT et Predicting/Lifting. Elle ne contient aucun chiffre.

**Ce que l'article publie** : des courbes de distorsion géométrique point-à-point (D1) et
point-à-plan (D2), du PSNR d'attribut, des débits, et des gains BD-rate — p. 9 : *« savings in
BD-rate for the point-to-point metric (D1) and about 40 savings in BD-rate for the luma
attribute »*. Comparaison **TMC2 v1.0 contre TMC2 v8.0** (Fig. 18).

**Conclusion** : nos deux articles de référence principaux — les deux de la même revue APSIPA,
les deux cités dans tous nos documents — **ne mesurent ni l'un ni l'autre le temps
d'encodage.** Aucun recoupement d'ordre de grandeur n'est possible avec eux.

---

## Ce que ça change pour le projet

Il faut arrêter de présenter ces deux articles comme une base de comparaison chiffrée. Ils
valident notre **protocole** (séquences, frames, points de débit CTC, codec) ; ils ne peuvent
pas valider nos **chiffres**.

Deux options honnêtes, à trancher :

**Option A — assumer qu'il n'y a pas de comparaison chiffrée externe.**
Le rapport dit explicitement que la littérature de référence sur V-PCC publie des
performances débit-distorsion, pas des coûts de calcul, et que notre contribution est
précisément de produire cette mesure manquante. C'est défendable, et c'est même l'argument le
plus fort du sujet S1 : *si les temps par étape étaient publiés partout, le projet n'aurait
pas d'objet.*

**Option B — chercher un article qui mesure réellement les temps par étape.**
Deux pistes ont émergé pendant cette vérification, mais **aucune des deux n'est validée** (voir
ci-dessous). Les poursuivre coûte du temps et peut ne rien donner.

> **Recommandation** : partir sur A pour le rapport, et traiter B comme un bonus. L'option A
> est vraie, vérifiable, et ne dépend de personne.

---

## Pistes pour un ordre de grandeur — NON VÉRIFIÉES

Deux chiffres ont été vus pendant la recherche. **Ils sont contradictoires et aucun n'a été
tracé jusqu'à sa source primaire.** Ils sont consignés ici comme pistes, pas comme données.

### Piste 1 — « ~70 % du temps dans la génération d'images de patchs (TMC2 v13.0) »

Formulation vue : *« the patch image generation process … accounting for about 70% of the
encoder's self-running time in TMC2 v13.0 »*.

- **Source réelle non identifiée.** Attribuée tantôt à uvgVPCCenc (MMSys 2025), tantôt à
  *Improved Patch Packing and Refining Segmentation for the V-PCC Standard* (MDPI Applied
  Sciences, 14(4), 1405, 2024).
- MDPI a renvoyé **HTTP 403** ; ACM également **403**. Le PDF uvgVPCCenc n'a pas pu être lu.
- **Ne pas citer ce chiffre avant d'avoir ouvert l'article qui le publie.**

> **MISE À JOUR 30/10 — les deux sources sont en accès libre, seul le téléchargement
> automatique est bloqué.** Vérifié par OpenAlex et Unpaywall :
>
> | Article | Statut | Où le lire |
> |---|---|---|
> | MDPI *Applied Sciences* 14(4):1405 | ✅ **Gold OA**, DOI `10.3390/app14041405` | [PDF direct](https://www.mdpi.com/2076-3417/14/4/1405/pdf?version=1707388178) |
> | uvgVPCCenc, MMSys 2025 | ✅ **CC-BY (hybrid OA)** | [PDF Tampere](https://researchportal.tuni.fi/files/154197877/uvgVPCCenc_Practical_Open_Source_Encoder_for_Fast_V_PCC_Compression.pdf) · [dépôt](https://trepo.tuni.fi/handle/10024/230128) |
>
> Les 403 viennent de protections anti-robot (Cloudflare, Anubis), **pas** d'un paywall :
> les deux s'ouvrent normalement dans un navigateur. Le n° 5 du tableau n'est donc plus
> « inaccessible » mais « à lire ».
>
> ⚠️ Le chiffre des 70 % reste **non vérifié** tant que l'un des deux PDF n'a pas été lu
> et la phrase exacte localisée. La règle ne change pas.
>
> Métadonnées MDPI confirmées par OpenAlex : Hao Luo, Yirong Chi, Shiyu Lu, Yang Ding,
> Cheng Han — *Improved Patch Packing and Refining Segmentation for the V-PCC Standard*,
> Applied Sciences 14(4):1405, 2024. Annonce −1,58 % BD-rate, **−31,86 % de temps
> d'encodage** et −20,14 % sur la carte d'occupation.

### Piste 2 — « self-time 15,9 % en moyenne, 48,2 % au maximum »

Vue dans un résumé de *Tool Space Exploration of the V-PCC Patch Generation for Practical
Point Cloud Encoding* (Fréneau et al., Picture Coding Symposium 2024,
DOI 10.1109/PCS60826.2024.10566350).

- **Contredit apparemment la piste 1** (15,9 % contre 70 %) — mais les deux chiffres ne
  mesurent probablement pas la même chose : « self-time » d'un module isolé contre « temps de
  la génération d'images de patchs » prise globalement. **À ne pas opposer sans avoir lu les
  deux définitions.**
- IEEE Xplore non accessible sans authentification.

> **Leçon de méthode, à retenir pour le rapport** : ces deux chiffres circulent dans des
> résumés automatiques sans que leur périmètre de mesure soit défini. C'est exactement le
> piège que notre propre schéma évite en distinguant `wall_ms` de `user_ms` et en imposant un
> périmètre explicite par étape. **Un pourcentage sans définition du périmètre n'est pas une
> donnée.**

### Si on veut poursuivre

Accès institutionnel de l'université pour MDPI, ACM et IEEE. À faire depuis le réseau de la
fac ou via le proxy de la bibliothèque. Les deux articles valent d'être lus pour eux-mêmes :
ils portent sur la même question que nous (où part le temps dans l'encodeur V-PCC).

---

## Les deux références RAPL — vérifiées le 18/10

Ce sont elles qui justifient que RAPL soit un instrument fiable pour notre mesure d'énergie.
Un problème ici n'affecterait pas seulement la bibliographie, mais directement
l'instrumentation de Mohamed (tâche A4). D'où la priorité.

### n° 8 — Hähnel et al. 2012 : ✅ validé, et plus utile que prévu

PDF intégral lu (5 pages, `%%EOF` vérifié), archivé dans
[`docs/articles/hahnel2012_rapl_short_code_paths.pdf`](articles/hahnel2012_rapl_short_code_paths.pdf).

**Citation complète vérifiée** : Hähnel, M., Döbel, B., Völp, M., Härtig, H. *Measuring Energy
Consumption for Short Code Paths Using RAPL.* GreenMetrics 2012 / ACM SIGMETRICS Performance
Evaluation Review. Technische Universität Dresden.

Notre fiche disait : *« le papier fondateur sur les limites de RAPL : résolution temporelle,
bruit de mesure »*. **C'est exact**, et le détail est plus précis et plus directement
exploitable que ce que la fiche laissait entendre :

**1. La fréquence de mise à jour de 1 ms n'est pas régulière.** C'est le cœur du papier, p. 2 :

> *« Intel reports an update rate of the RAPL MSRs once every 1 ms [7, Ch.14]. […]
> Unfortunately, updates of RAPL counters do not occur accurately every millisecond »*

Mesuré sur un Core i5-2400S à 2,5 GHz : les mises à jour sont attendues toutes les 2 500 000
cycles, et la figure 1 montre leur déviation réelle par rapport à cet intervalle. **Ce n'est
donc pas seulement une question de résolution, mais de gigue (jitter).**

**2. Leur solution est directement applicable à nos étapes courtes.** Plutôt que de renoncer,
ils alignent les points d'instrumentation sur les mises à jour RAPL, p. 4 :

> *« The function for measuring the start of a code path begins with a loop that reads the RAPL
> MSR until it sees a change in the obtained value. »*

Autrement dit : avant de démarrer la mesure, on attend activement qu'un compteur change — on
démarre ainsi au début d'une fenêtre RAPL, et on termine de même. Leur framework s'appelle
HAECER.

**3. Leur cas d'usage est remarquablement proche du nôtre.** Ils mesurent l'énergie de
décodage vidéo **par slice**, puis vérifient la cohérence en comparant à une mesure
**par frame** (p. 5) :

> *« The average relative error per frame is 1.13%, the maximum 3.6% and the minimum 0.5%. »*

C'est exactement la démarche que notre schéma prévoit : comparer la somme des mesures fines à
une mesure englobante pour contrôler la cohérence. Et l'ordre de grandeur de l'erreur (~1 %)
donne une **borne de référence réaliste** pour juger nos propres écarts.

**4. Les trois domaines RAPL correspondent à notre schéma** (tableau p. 2) :

| Article | Notre `analysis/schema.py` |
|---|---|
| `RAPL PKG` — whole CPU package | `pkg` |
| `RAPL PP0` — processor cores only | `pp0` |
| `RAPL DRAM` — memory controller | `dram` |

Nous déclarons en plus `pp1` (GPU intégré), absent de l'article — ce n'est pas une
contradiction, le papier ne prétend pas lister tous les domaines.

> ⚠️ **À signaler à Mohamed** : l'article note (note de bas de page 2, p. 3) que *« The DRAM
> sensor documented by Intel is only available in newer versions of the Xeon server-level
> CPUs »*. C'était vrai en 2012 et ça s'est généralisé depuis, mais **cela confirme qu'il faut
> relever les domaines réellement présents au lieu de les supposer** — ce que
> `harness/rapl_linux.py --probe` fait déjà. Ne pas écrire `dram` dans `energy_domain` sans
> avoir vérifié que le domaine existe sur sa machine.

**Verdict** : référence solide, correctement décrite, et elle fournit en prime une méthode
(alignement sur les mises à jour) et une borne d'erreur (~1 %) réutilisables. La fiche de
`web/articles.html` sous-vendait son utilité.

### n° 9 — Khan et al. 2018 : ⚠️ métadonnées validées, texte intégral NON LU

**Citation complète vérifiée** auprès du portail institutionnel d'Aalto (source officielle,
pas un résumé de recherche) :

> Khan, K. N., Hirki, M., Niemi, T., Nurminen, J. K., Ou, Z. *RAPL in Action: Experiences in
> Using RAPL for Power Measurements.* ACM Transactions on Modeling and Performance Evaluation
> of Computing Systems (TOMPECS), vol. 3, n° 2, article 9, 26 pages, avril 2018.
> DOI [10.1145/3177754](https://doi.org/10.1145/3177754).

Tous les éléments de notre fiche sont confirmés : auteurs, revue, année, DOI. **La référence
existe et n'est pas fabriquée.**

**Abstract authentique** (portail Aalto) :

> *« To improve energy efficiency and comply with the power budgets, it is important to be able
> to measure the power consumption of cloud computing servers. Intel's Running Average Power
> Limit (RAPL) interface is a powerful tool for this purpose. RAPL provides power limiting
> features and accurate energy readings for CPUs and DRAM […] However, the advantages and
> disadvantages of RAPL have not been well investigated yet… »*

**Mais le texte intégral n'a pas pu être lu.** ACM (403), portail Aalto (pas de PDF ouvert),
Helsinki (403). Les 26 pages restent inaccessibles sans authentification.

Notre fiche affirme : *« catalogue des pièges pratiques de RAPL sur du matériel réel (dérive,
domaines non additifs) »*. **Cette description n'est PAS vérifiée.** Elle est plausible au vu
du titre et de l'abstract, mais je n'ai pas lu le papier, et notamment pas la partie
« domaines non additifs », qui est une affirmation technique forte.

Une note de lecture tierce ([devsustainability.com](https://www.devsustainability.com/p/paper-notes-rapl-in-action))
mentionne des éléments cohérents — débordement du registre 32 bits, sensibilité à la
température de l'ordre de 8 à 12 %, gigue de 1 ms empêchant le profilage sous la
milliseconde, absence de mesure par cœur. **Ce sont des informations de seconde main et elles
ne valent pas lecture.** Elles ne doivent pas être citées comme venant de l'article.

**Verdict** : la citation est sûre et peut figurer dans la bibliographie. En revanche, **aucune
affirmation technique précise ne doit être attribuée à cet article avant lecture** — en
particulier « domaines non additifs ». À lire via l'accès institutionnel de l'université.

> **Au passage, une confirmation de l'utilité de D2** : en cherchant cet article, le premier
> résultat de recherche était `arxiv.org/html/2604.26815` — **la citation fabriquée déjà
> interceptée en début de projet** (année 2604, impossible). Elle continue de circuler dans
> les résultats de recherche. C'est la démonstration que la règle « ouvrir avant de citer »
> n'est pas une précaution théorique.

---

## Réponse à la question « avec quel article comparer nos mesures ? »

**Liu et al. 2019 est le seul article vérifié qui publie de vrais temps d'encodage mesurés.**
Mais il ne permet qu'une comparaison **au niveau de l'exécution entière**, pas par étape.

PDF intégral lu (17 pages), archivé dans
[`docs/articles/liu2019_comprehensive_study_mpeg_pcc.pdf`](articles/liu2019_comprehensive_study_mpeg_pcc.pdf).

**Citation complète vérifiée** : Liu, H., Yuan, H., Liu, Q., Hou, J., Liu, J. *A Comprehensive
Study and Comparison of Core Technologies for MPEG 3D Point Cloud Compression.* IEEE
Transactions on Broadcasting, 2019. [arXiv:1912.09674](https://arxiv.org/abs/1912.09674).

### Ce qu'il publie, et qui nous est utile

Contrairement à Alexiou et Graziosi, cet article **mesure et publie des temps**, dans des
tableaux chiffrés (Tables II, VII, VIII), avec le matériel précisé — p. 8 :

> *« a computer equipped with Intel Core i7 8700K CPU (3.7GHz frequency), 64GB memory, and
> windows 10 operating system was used »*

Le chiffre central, p. 12 :

> *« the average coding time of TMC13 and TMC2 are 8.28 and 7443.66 seconds respectively,
> when the geometry and color are losslessly compressed »*

**Soit environ 2 heures d'encodage par nuage de points en sans perte avec TMC2**, contre 8
secondes pour G-PCC. L'article attribue cet écart au coût de l'encodeur HEVC.

Et il utilise **nos quatre séquences** : longdress, loot, redandblack, soldier (plus Queen).

### Les trois limites, à énoncer si on s'en sert

**1. Les temps sont GLOBAUX, pas par étape.** C'est la limite décisive. Les tableaux donnent
une colonne « Coding times (s) » par séquence et par codec — rien par module. L'article décrit
bien les étapes (patch generation, packing, occupancy map, image generation) mais **ne les
chronomètre pas séparément**. Il ne peut donc pas valider notre classement des goulots, qui
est le cœur de notre contribution.

**2. TMC2 V5/V6, contre notre v25.0** — p. 8 : *« TMC13 version 5 (TMC13 V5) and TMC2 version 5
(TMC2 V5) were used »*, avec un repli sur V6 pour certains contenus. Même écart d'époque
qu'Alexiou.

**3. Configuration sans perte**, là où nous mesurons au point de débit CTC R3. Les 7443 s
correspondent au cas « géométrie et couleur sans perte », qui n'est pas notre point de
fonctionnement.

### Ce qu'on peut donc en faire, et uniquement cela

**Un contrôle de plausibilité au niveau de l'exécution.** Si nos exécutions complètes
tombaient à 3 secondes ou à 20 heures, ce serait le signe d'un problème de mesure ou de
configuration. L'ordre de grandeur « des minutes à des heures par séquence sur un cœur
grand public » est confirmé par une source publiée et vérifiée.

**Ce qu'on ne peut pas en faire** : comparer une étape. Aucune valeur par étape n'existe dans
la littérature que nous avons vérifiée.

> **C'est précisément ce qui justifie le projet.** Trois articles de référence lus
> intégralement, tous sur V-PCC, tous utilisant nos séquences : aucun ne publie de
> décomposition du temps par étape. Notre cartographie n'est pas une redite de la
> littérature — elle produit une donnée qui n'existe pas encore sous cette forme.

### Les mesures extraites, et la borne réellement utilisable

Les valeurs des Tables II (p. 9) et VIII (p. 15) sont extraites dans
[`data/reference/liu2019_coding_times.csv`](../data/reference/liu2019_coding_times.csv) —
34 lignes, les 16 contenus de l'article pour les deux cas.

**Contrôle de fidélité de l'extraction** : les moyennes publiées par l'article se recalculent
exactement depuis les lignes extraites (7443,66 s pour le cas 1, 778,98 s pour le cas 3,
écart 0,00 %). L'extraction est donc fiable.

#### ⚠️ La moyenne de 7443 s ne nous concerne pas

C'est le piège de ce tableau, et il faut le dire avant de citer quoi que ce soit. La moyenne
de l'article porte sur **16 contenus très hétérogènes**, dont des nuages `vox12` larges et
épars qui montent à 33 465 s. Ils écrasent tout :

| Cas | Moyenne publiée | Nos 4 séquences (`vox10`) | Contenus `vox12` |
|---|---|---|---|
| 1 — sans perte | 7443,66 s | **159,7 – 219,9 s** | 4 598 – 33 466 s (**×152**) |
| 3 — avec perte | 778,98 s | **159,2 – 202,9 s** | 835 – 3 256 s (×16) |

Citer « 7443 s » comme ordre de grandeur attendu pour nos séquences serait **faux d'un facteur
40**. C'est exactement le type d'erreur que D2 doit empêcher.

#### La borne à retenir

Pour les quatre séquences que nous mesurons, sur un i7-8700K à 3,7 GHz, avec TMC2 V5 :

| Séquence | Cas 1 (sans perte) | Cas 3 (avec perte) |
|---|---|---|
| `longdress_vox10_1300` | 177,9 s | 159,2 s |
| `loot_vox10_1200` | 159,7 s | 162,6 s |
| `redandblack_vox10_1550` | 161,1 s | 165,0 s |
| `soldier_vox10_0690` | 219,9 s | 202,9 s |
| **médiane** | **169,5 s** | **163,8 s** |

Deux observations utiles :

**Les temps sont stables entre les deux cas** (médiane 169,5 s contre 163,8 s). Le coût
d'encodage de V-PCC dépend donc beaucoup plus du contenu que du réglage de qualité — cohérent
avec le fait que la segmentation et la génération de patchs ne dépendent pas du QP.

**`soldier` est la plus coûteuse des quatre** dans les deux cas (219,9 s et 202,9 s), et c'est
aussi celle qui a le plus de points (1 089 091 d'après Alexiou et al., Table 2). L'ordre
`soldier > longdress > redandblack ≈ loot` est une prédiction vérifiable sur nos propres
mesures.

#### Omission corrigée le 01/11 — la Fig. 11 contient une courbe TMC2

L'extraction initiale (`data/reference/liu2019_coding_times.csv`) n'a repris
que les **tableaux** : temps d'encodage et débits. Elle a manqué la **Fig. 11
(p. 10)**, *« Comparisons of rate-PSNR curves of case 3 »*, qui trace une
**courbe débit-PSNR pour TMC2** sur nos quatre séquences — 5 points chacune.

C'est le seul endroit de l'article où TMC2 apparaît sous forme de courbe
débit-distorsion. Conclure « Liu ne publie pas de courbe exploitable pour
TMC2 » était donc **faux**.

Relevé à l'œil dans `data/reference/liu2019_fig11_tmc2_rd.csv` (précision
estimée ±0,15 bpp / ±0,3 dB), et tracé en regard de nos mesures dans
`figures/figV5_rd_superposee.png`.

⚠️ Ces valeurs sont **lues sur une figure**, pas extraites d'un tableau. À
présenter comme telles : comparaison de forme et d'ordre de grandeur, jamais
comme des chiffres publiés.

**Correction du 02/11** : le premier relevé de `longdress` était faux — j'avais lu
34,8 dB au premier point alors que la courbe part de **32,2 dB à 1,25 bpp**.
L'erreur venait d'une extraction trop petite de la figure. Reprise à un zoom ×14
sur chaque panneau, les quatre séquences ont été revérifiées une à une.
Un doublon introduit au passage sur `redandblack` a aussi été corrigé.

**Leçon** : un article peut publier une donnée dans une figure sans jamais la
tabuler. Vérifier les figures, pas seulement les tableaux — et relire un relevé
à l'œil avant de s'en servir.

#### Comment s'en servir, concrètement

L'article encode **une frame** par contenu. Nos exécutions en encodent 8 ou 16. Une
comparaison directe n'a donc de sens qu'après normalisation — et même là, elle reste
approximative, car l'encodage multi-frames introduit du codage inter-frames absent du cas à
une frame.

> **Règle de plausibilité** : une exécution de 8 frames sur une séquence `vox10` devrait coûter
> *de l'ordre de* 8 × 170 s ≈ 23 min sur un processeur comparable, à un facteur 2 ou 3 près
> (version du codec, nombre de fils, compilateur). Si nous obtenons 30 secondes ou 15 heures,
> **c'est un problème de mesure ou de configuration, pas un résultat.**

C'est tout ce que cet article permet. Il ne dit rien sur la répartition entre étapes.

### Récapitulatif : qui mesure quoi

| Article | Temps publiés ? | Granularité | Version TMC2 | Utilisable pour |
|---|---|---|---|---|
| Alexiou et al. 2019 | ❌ aucun | — | v5.1 | conformité du protocole (séquences, frames, R3) |
| Graziosi et al. 2020 | ❌ aucun | — | v1.0 / v8.0 | contexte du standard, courbes R-D |
| **Liu et al. 2019** | ✅ **oui, mesurés** | **exécution entière** | V5 / V6 | **plausibilité : 160–220 s par frame sur nos 4 séquences** |
| Hähnel et al. 2012 | ✅ énergie | par slice vidéo | — | méthode RAPL, borne d'erreur ~1 % |

---

## État de la vérification des 10 références

| # | Référence | Statut | Vérifié comment |
|---|---|---|---|
| 1 | **Alexiou et al. 2019** — APSIPA SIP 8:e27 | ✅ **validé** | PDF intégral lu (27 p.), archivé. Citations p. 7 et 8 vérifiées. Voir [D1](D1_COMPARAISON_ALEXIOU_2019.md). |
| 2 | **Graziosi et al. 2020** — APSIPA SIP 9:e13 | ✅ **validé** | PDF intégral lu (17 p.), archivé. DOI 10.1017/ATSIP.2020.12 confirmé. **Aucun temps publié.** |
| 3 | mpeg.expert — page MPEG-I PCC | ⬜ à vérifier | — |
| 4 | **Liu et al. 2019** — IEEE TBC / arXiv:1912.09674 | ✅ **validé** | PDF intégral lu (17 p.), archivé. **Le seul à publier des temps mesurés** (7443 s pour TMC2, i7-8700K) — mais au niveau de l'exécution, pas par étape. |
| 5 | Fréneau et al. — uvgVPCCenc, MMSys 2025 | ⚠️ **partiel** | DOI 10.1145/3712676.3718336 existe ; PDF inaccessible (403). Contenu non vérifié. |
| 6 | Ramasubbu et al. — arXiv:2207.02676 | ⬜ à vérifier | fonde la méthode énergie |
| 7 | Ramasubbu et al. — arXiv:2410.01158 | ⬜ à vérifier | fonde la méthode énergie |
| 8 | **Hähnel et al. 2012** — GreenMetrics / SIGMETRICS PER | ✅ **validé** | PDF intégral lu (5 p.), archivé. Fournit en prime une méthode d'alignement et une borne d'erreur de ~1 %. |
| 9 | **Khan et al. 2018** — ACM TOMPECS 3(2):9 | ⚠️ **métadonnées validées, texte NON LU** | Citation et abstract confirmés par le portail Aalto. ACM/Helsinki en 403 — ne rien lui attribuer techniquement avant lecture. |
| 10 | **Li, Gao & Gao 2024** — chapitre Springer | ⚠️ **métadonnées validées, texte NON LU** | Voir ci-dessous. **Aucune version libre n'existe** (vérifié). |

**Priorité pour la suite** : les n° 6 et 7 (Ramasubbu et al., arXiv) — ils fondent le modèle
de coût énergétique et sont sur arXiv, donc librement accessibles. Puis le n° 3.

---

### n° 10 — Li, Gao & Gao 2024 : métadonnées validées, aucune version libre

*MPEG Video-Based Point Cloud Compression (V-PCC) Standard*, chapitre 9 de
**Point Cloud Compression — Technologies and Standardization**, Springer Nature
Singapore, 2024, p. 199–218. DOI `10.1007/978-981-97-1957-0_9`.
ISBN 978-981-97-1956-3 (papier) / 978-981-97-1957-0 (électronique). 21 citations.

**Métadonnées confirmées par Crossref**, indépendamment de la page Springer.

**Texte intégral inaccessible, et aucune version libre n'existe.** Vérifié le 30/10 par
quatre voies :

| Voie | Résultat |
|---|---|
| Springer direct | redirection `303` vers `idp.springer.com` (portail d'authentification) |
| **OpenAlex** | `is_oa: false`, `oa_status: "closed"`, `best_oa_location: null` |
| **Unpaywall** | `is_oa: false`, `oa_locations` **vide** — aucun dépôt légal indexé |
| arXiv / préprint auteurs | aucun préprint de ce chapitre |

Unpaywall recense les dépôts institutionnels, les préprints et les versions auteur de
~50 000 éditeurs. Un `oa_locations` vide signifie qu'**aucune copie légale et gratuite
n'est publiée** — ce n'est pas un échec de recherche, c'est un fait vérifié.

**Ce que ça ne change pas pour le projet.** C'est un chapitre *descriptif* : il explique
le fonctionnement de V-PCC, ce que nous savons déjà par la lecture directe du code source
de TMC2 et les notes d'étape de Mohamed. Il n'y a aucune raison d'attendre d'un chapitre de
standardisation qu'il publie des temps d'encodage **par étape** — ce n'est pas son objet,
et c'est précisément le vide que le sujet S1 vient combler.

> Même règle que pour les n° 5 et 9 : **métadonnées citables, aucune affirmation technique
> ne doit lui être attribuée** tant que le texte n'a pas été lu.

**Si on veut vraiment le lire** : accès institutionnel via la bibliothèque universitaire,
ou demande directe à l'auteur correspondant — **Wei Gao**, dont l'adresse figure sur la première
page de Wang & Gao, *UniPCGC*, AAAI 2025 (arXiv:2503.18541), où il est désigné
*« Corresponding Author »* (adresse non recopiée ici, ce dépôt étant public). Brouillon de message prêt dans
[`EMAIL_DEMANDE_CHAPITRE.md`](EMAIL_DEMANDE_CHAPITRE.md).

Dans ce cas, n'y chercher qu'une chose : un tableau de temps d'encodage par étape. À défaut,
il ne change rien au rapport.

**Piste connexe explorée, également fermée** : Gao, Xie, Fan, Li, Liu & Gao,
*Deep Learning-Based Point Cloud Compression: An In-Depth Survey and Benchmark*,
IEEE TPAMI 47(11):10731–10752, 2025, DOI `10.1109/TPAMI.2025.3594355` — mêmes auteurs,
`oa_status: "closed"`, aucun préprint arXiv indexé.

> **Leçon pratique** : arXiv a livré le texte intégral immédiatement, là où MDPI, ACM et IEEE
> Xplore ont tous répondu 403. Commencer par les références disponibles en archive ouverte
> fait gagner du temps.

Les n° 8 et 9 sont traités ci-dessus. Reste à lire le texte intégral de Khan 2018 via l'accès
institutionnel, uniquement si l'on veut lui attribuer une affirmation technique précise.

---

## Ce qui a déjà été corrigé grâce à cette vérification

- **Lien PDF d'Alexiou** : il était décrit comme « tronqué au test ». Il a finalement livré
  l'article complet. Corrigé dans [`web/articles.html`](../web/articles.html), et le PDF est
  désormais archivé dans le dépôt pour ne plus dépendre d'un lien instable.
- **Affirmation « mêmes 5 points CTC »** : fausse, corrigée dans trois fichiers (voir D1).
- **Les deux articles APSIPA** sont maintenant archivés localement (4,7 Mo au total). Les
  liens Cambridge sont instables : un téléchargement d'Alexiou était arrivé tronqué le 13/10,
  complet le 18/10. Toujours vérifier la présence de `%%EOF` avant de se fier à un PDF.
