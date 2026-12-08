# Protocole du modèle de coût — fixé AVANT de calculer la moindre erreur

Écrit le 06/12/2026, avant tout ajustement. Rien de ce qui suit ne sera modifié après lecture des
résultats ; un changement éventuel sera ajouté en bas, daté, avec sa raison.

## Données

- **Apprentissage et test** : lot natif du 04/12 (`data/native_substage_four_sequences_v1`),
  480 encodages, 4 séquences (longdress, loot, redandblack, soldier), 40 cellules par séquence,
  3 répétitions. Une ligne = un encodage.
- **Contrôle externe** : lot du 15/11 (`data/repeated_energy_ci_v1`), 240 encodages, 5 répétitions.
  Les joules ne se comparent pas d'un lot à l'autre (décalage de −10 à +28 % observé) : ce lot ne
  sert qu'à vérifier les **variations relatives** prédites (en % par rapport à la référence).

## Cibles

Énergie (J) et temps (s) de chaque étape mesurée directement, et de l'encodeur (somme des 7 étapes
valides, définition du 16/11). Les énergies des sous-étapes HM (estimées à partir du temps) ne sont
pas des cibles du modèle.

## Variables explicatives

- **Connues avant l'encodage** : nombre de points du nuage ; k ; nombre d'itérations ; QP géométrie ;
  QP attribut. La résolution (1024³) est la même pour les 4 séquences : elle n'est pas une variable.
- **Mesurées pendant l'encodage** (modèle explicatif seulement, pas prédictif a priori) : nombre de
  patches, débit.

## Modèles comparés

- **M0** naïf : moyenne de l'étape sur les séquences d'apprentissage pour la même configuration.
- **M1** linéaire : énergie = combinaison linéaire des variables connues avant l'encodage.
- **M2** par point : énergie / nombre de points = fonction linéaire des paramètres (forme physique :
  les étapes de TMC2 sont des boucles sur les points).
- **M3** non linéaire : gradient boosting sur les mêmes variables que M1.

## Validation

- **Une séquence tenue à l'écart, à tour de rôle** (leave-one-sequence-out, 4 plis), groupée par
  séquence, jamais par encodage.
- Erreur : **MAPE** par pli et par étape, **et** RMSE en joules. Les 4 plis sont rapportés un par
  un ; jamais une moyenne seule.

## Critères de réussite (fixés maintenant)

1. Le meilleur modèle bat M0 sur **chacun** des 4 plis, pour l'énergie de l'encodeur.
2. MAPE < **25 %** sur la séquence tenue à l'écart pour les étapes qui pèsent plus de 10 % de
   l'énergie de l'encodeur.
3. Le **classement** des étapes (qui coûte le plus) est identique sur les 4 plis et dans les
   prédictions.
4. Les signes des effets de paramètres sont physiquement attendus (k et itérations augmentent le
   coût ; QP le diminue).

Un critère non atteint sera rapporté comme tel dans l'article.

## Ajout post hoc du 06/12/2026 (après lecture des premiers résultats)

Les critères 1 (soldier), 2 (génération des patches) et 3 (classement) ne sont pas atteints par les
modèles M0 à M3 : rapporté tel quel. Ajout, **déclaré post hoc et donc exploratoire**, d'un modèle
**M4 calibré** : un seul encodage de la nouvelle séquence à la configuration de référence (bloc 1),
puis les variations relatives par configuration apprises sur les séquences d'apprentissage. Raison :
les premiers résultats montrent que l'écart entre séquences est un décalage propre au contenu
(coût fixe du raffinement de la segmentation multiplié par 8,5 d'une séquence à l'autre à nombre de
points comparable), alors que les effets relatifs des paramètres se ressemblent. Évalué avec le même
découpage (une séquence tenue à l'écart), l'encodage de calibration étant exclu de l'évaluation.
