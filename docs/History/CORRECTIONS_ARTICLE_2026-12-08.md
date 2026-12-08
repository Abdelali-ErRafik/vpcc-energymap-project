# Corrections de l'article, 8 décembre 2026

Six imprécisions du texte, trouvées en recalculant chaque nombre de `paper/sections/body.tex` depuis les fichiers de résultats (`tests/test_article_chiffres.py`), et trois corrections issues de la lecture de la littérature et de l'export HM. Les versions française et anglaise ont été corrigées ensemble.

## Chiffres du texte qui ne correspondaient pas aux données

| # | Section | Texte avant | Ce que donnent les données | Texte après |
|---|---|---|---|---|
| 1 | 5.2, puissance | « R² 0,958–0,995 pour les étapes de plus de **1** J » | deux étapes entre 1 et 10 J sortent de la plage : génération des images de géométrie (3,4 J) R² 0,93 ; encodage vidéo d'occupation (1,8 J) R² 0,27 | « … de plus de **10** J » |
| 2 | 5.7, erreurs | « **Cinq** sont des QP d'attribut bas sur longdress » (7 cellules à plus de 5 %) | quatre sur longdress (QP 16, 18, 20, 22 ; −6,4 à −8,8 %), **une sur loot** (QP 16, **+5,8 %**, écart de signe opposé), deux cellules d'itérations | « Quatre … ; une est le QP d'attribut 16 sur loot (sur-prédit de 5,8 %) ; les deux autres … » |
| 3 | 5.3, effet de k = 8 | « baisse de 2,4–4,4 % » sans préciser le lot | 2,4–4,4 % est la plage **du lot C** par séquence ; sur le lot A : 1,9–4,7 % | « 2,4–4,4 % selon la séquence dans le lot C » |
| 4 | 5.3 et 6.1, qualité | « le PSNR ne bouge que de 0,27 dB au plus » | PSNR de **géométrie** : 0,12 dB au plus ; PSNR de **couleur** : 0,27 dB (canal U) | « géométrie 0,12 dB au plus et couleur 0,27 dB au plus » |
| 5 | 5.1 et 6.2, couverture | « les dix étapes couvrent 80–82 % » ; « l'encodeur exclut 18–20 % » | valables pour le **lot A** ; lot C : 82–84 % et 16–18 % | lot A et lot C donnés tous les deux |
| 6 | 5.1, répétabilité | « CV du temps 0,2–0,5 %, de l'énergie 1,8–2,6 % (lot A) » | exécution entière, 20 encodages de référence : temps 0,2–0,4 %, énergie 1,8–2,4 % (les anciennes valeurs mélangeaient exécution entière et encodeur seul) | « 0,2–0,4 % … 1,8–2,4 % » |

## Autres corrections

- **Luo et al. (2024)** : « jusqu'à 31,86 % » était la formulation du résumé ; le texte intégral donne 31,86 % comme **moyenne** sur six séquences (de 22,3 % à 43,3 % selon la séquence). BD-rate de −1,58 % : moyenne en point-à-plan (D2). Lu dans le texte intégral de la page HTML de l'éditeur (lecture partielle, voir `paper/refs.bib`).
- **Affirmation de nouveauté** : « l'énergie de l'encodeur V-PCC n'a pas été mesurée » est devenu « à notre connaissance, l'énergie de l'encodeur de référence TMC2 n'a pas été mesurée étape par étape ». La recherche a trouvé trois travaux voisins, désormais cités : Ying et al. (MICRO 2022, énergie de G-PCC sur carte GPU), Santos et al. (LASCAS 2024, complexité de G-PCC) et Fréneau et al. (ICIP 2026, énergie d'un encodage HEVC sur FPGA dans un encodeur V-PCC pratique ; titre seul connu). Aucun ne mesure l'énergie de TMC2 par étape.
- **Sondes HM** : « 16 fichiers HM instrumentés » était inexact. Nos changements dans HM sont **21 lignes ajoutées dans six fichiers** ; les dix autres fichiers exportés sont identiques à HM + le patch de TMC2 (vérifié sur un clone neuf).

## Ce que le test ne couvre pas

Les affirmations qualitatives, les nombres cités d'autres articles (Rhyu, Jia, Ying, …), et quelques décomptes que le texte définit en mots. Aucune valeur de la littérature n'est vérifiée par un calcul.
