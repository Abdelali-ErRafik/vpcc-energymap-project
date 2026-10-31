# Message à envoyer à Mohamed

> Brouillon. À copier-coller (WhatsApp, mail, Discord — peu importe).
> Les détails techniques sont dans les deux guides, le message reste court exprès.

---

## Version courte (à envoyer)

```
Salut Mohamed,

Suite à la revue de lundi, le prof demande qu'on compare nos résultats à
l'article de référence en suivant son protocole. J'ai préparé deux lots de
mesures. Tout est déjà écrit et testé — tu n'as qu'à lancer.

Je n'ai touché à AUCUN de tes scripts. run_energymap.py reste exactement
comme tu l'as écrit : c'est toujours lui qui lit RAPL et les sondes. Les
deux nouveaux scripts ne font que l'appeler en boucle, dans le bon ordre,
avec le refroidissement entre les exécutions.

LOT 1 — protocole Liu et al. 2019   (~1h15)   ← le plus urgent
  4 séquences × 1 frame × 5 répétitions, en SANS PERTE.
  Liu et al. est le seul article vérifié qui publie des temps TMC2
  mesurés, et il utilise nos 4 séquences. Pour s'y comparer il faut
  reproduire son protocole, qui n'est pas le nôtre (1 frame au lieu
  de 20, sans perte au lieu de R3).

  python3 harness/run_liu_protocol.py --dry-run
  python3 harness/run_liu_protocol.py \
    --tmc2-root    ~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2 \
    --dataset-root ~/Desktop/SDA/S3/TraiVideo/Project/datasets

  ⚠️ À VÉRIFIER AVANT DE LANCER : ce lot a besoin de frames précises,
  qui ne sont PAS celles par défaut du CTC. Peux-tu vérifier qu'elles
  existent chez toi ?

    longdress/longdress/Ply/longdress_vox10_1300.ply
    loot/loot/Ply/loot_vox10_1200.ply
    redandblack/redandblack/Ply/redandblack_vox10_1550.ply
    soldier/soldier/Ply/soldier_vox10_0690.ply

  Si l'une manque, dis-le-moi avant — on adaptera le plan plutôt que de
  planter au milieu du lot.

LOT 2 — courbes coût/débit   (~4h, à lancer le soir)
  4 séquences × 5 points de débit (r1..r5) × 3 répétitions = 60 runs.
  Ça produit des courbes "temps vs bitrate" et "énergie vs bitrate",
  une par étape. L'idée : video_encoding devrait croître avec le débit,
  patch_generation devrait rester plat (la segmentation ignore le QP).
  Si ça se vérifie, c'est un résultat qu'aucun article ne publie.

  python3 harness/run_rate_sweep.py --dry-run
  python3 harness/run_rate_sweep.py --tmc2-root ... --dataset-root ...

  ⚠️ UN POINT DE CONTRAT À VALIDER PAR TOI avant ce lot :
  pour avoir un axe X il faut le bitrate, qui n'est pas dans le schéma
  gelé en B1. J'ai ajouté 3 colonnes OPTIONNELLES à run_metadata.csv :
  bitstream_bytes (taille du .bin), input_points (lu dans l'en-tête PLY)
  et total_rate_bpp (dérivé des deux).

  Dans les métadonnées et pas par étape, parce qu'un bitstream est produit
  par l'exécution entière — l'attribuer à une étape serait inventer une
  donnée, comme energy_j = 0. Et total_rate_bpp reste VIDE si le nombre de
  points n'est pas lisible, jamais estimé.

  J'ai vérifié que ça ne casse rien : les 51 tests passent et le validateur
  accepte toujours tes mesures du 26/10. Mais c'est le contrat, donc c'est
  à toi de confirmer. Si un de ces 3 choix te semble faux, dis-le.

Lance d'abord --dry-run sur les deux : ça affiche le plan sans rien
exécuter, tu vois exactement ce qui va tourner.

Quand c'est fini :
  git add data/incoming/ data/run_plan_*.csv
  git commit -m "Lots protocole Liu et balayage de debit"
  git push

Je m'occupe du reste (conversion, validation, figures, comparaison).

Guides détaillés dans le repo :
  docs/GUIDE_MOHAMED_PROTOCOLE_LIU.md
  docs/GUIDE_MOHAMED_COURBES_DEBIT.md

Et les 2 questions toujours en attente depuis le 18/10, pas bloquantes
pour les lots mais à régler avant le rapport :
  1. Le commit TMC2 7e79331a n'est dans aucun des 56 tags du dépôt MPEG
     officiel, alors que notre contrat épingle d47e6ce8 (release-v25.0).
     D'où vient-il ? Ton fork contient bien d47e6ce8 ?
  2. La table STAGE_MAP dans scripts/convert_mohamed_format.py (tes 19
     sous-étapes → les 7 du contrat) : peux-tu la relire et confirmer ?
     Toute mon analyse en dépend.

Merci !
Abdelaali
```

---

## Ce qu'il te renverra

| Fichier | Contenu |
|---|---|
| `data/incoming/energymap_runs_liu.csv` | mesures du lot 1 |
| `data/run_plan_liu.csv` | plan + statut de chaque exécution |
| `data/incoming/energymap_runs_sweep.csv` | mesures du lot 2 |
| `data/run_plan_sweep.csv` | plan + **bitrate de chaque exécution** |

---

## Ce que tu lances à la réception

```bash
git pull

# 1. convertir au format du contrat
python scripts/convert_mohamed_format.py

# 2. valider (bloque si quoi que ce soit cloche)
python analysis/validate.py

# 3. comparaison à l'article — ce que le prof demande
python analysis/compare_liu2019.py --out results/comparaison_liu2019.csv

# 4. les courbes coût/débit
python analysis/fig_rate_cost.py
python analysis/fig_rate_cost.py --metric energy_j

# 5. tout régénérer
python analysis/pipeline.py
```

---

## Si tu veux raccourcir le message

L'essentiel tient en quatre points :

1. **deux lots, les commandes** (lot 1 d'abord)
2. **vérifier les 4 frames** — le seul vrai bloquant
3. **valider les 3 colonnes de bitrate** — c'est le contrat
4. **les 2 questions en attente**

Le reste est dans les guides.
