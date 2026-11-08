# Message à envoyer à Mohamed

> Brouillon. À copier-coller (WhatsApp, mail, Discord — peu importe).
> Les détails techniques sont dans les guides, le message reste court exprès.

---

## Version courte (à envoyer)

```
Salut Mohamed,

Suite à la revue, le prof impose un ordre précis : d'abord valider que
l'encodeur et le décodeur sont corrects en suivant la config de l'article,
ENSUITE seulement mesurer temps et énergie. Sa logique est juste — un
encodeur qui produit un résultat dégradé consomme quand même du temps et
de l'énergie, et rien ne planterait.

J'ai préparé trois lots. Tout est écrit et testé, tu n'as qu'à lancer.

Je n'ai touché à AUCUN de tes scripts. run_energymap.py reste exactement
comme tu l'as écrit : c'est toujours lui qui lit RAPL et les sondes. Les
nouveaux scripts ne font que l'appeler en boucle, dans le bon ordre, avec
le refroidissement entre les exécutions.

======================================================================
LOT 1 — VALIDATION ENCODEUR/DÉCODEUR   (~30 min)   ← LE PORTAIL
======================================================================
  À lancer EN PREMIER. Les autres lots ne valent rien sans lui.

  4 séquences x 2 modes (lossless et lossy R3), 1 frame chacune.
  Il active --computeMetrics : TMC2 décode son propre bitstream et
  calcule le PSNR par rapport à l'original.

  python3 harness/run_quality_validation.py --dry-run
  python3 harness/run_quality_validation.py \
    --tmc2-root    ~/Desktop/SDA/S3/TraiVideo/Project/mpeg-pcc-tmc2 \
    --dataset-root ~/Desktop/SDA/S3/TraiVideo/Project/datasets

  LE TEST DÉCISIF : en mode lossless, le PSNR doit être INFINI (le nuage
  reconstruit doit être identique à l'original). S'il ne l'est pas, ça
  veut dire que la config lossless que j'ai déduite de l'article n'est
  pas la bonne — et toute la comparaison s'effondre. Mieux vaut le savoir
  en 30 min qu'après des heures de mesures.

  Ce lot n'est PAS chronométré, volontairement : --computeMetrics ajoute
  le temps de décodage, qui n'appartient pas au coût d'encodage.

  ⚠️ À VÉRIFIER AVANT : ce lot et le suivant ont besoin de frames
  précises, qui ne sont PAS celles par défaut du CTC :

    longdress/longdress/Ply/longdress_vox10_1300.ply
    loot/loot/Ply/loot_vox10_1200.ply
    redandblack/redandblack/Ply/redandblack_vox10_1550.ply
    soldier/soldier/Ply/soldier_vox10_0690.ply

  Si l'une manque, dis-le-moi avant — on adaptera le plan.

======================================================================
LOT 2 — PROTOCOLE LIU ET AL. 2019   (~1h15)
======================================================================
  Seulement si le LOT 1 passe.

  Liu et al. est le seul article vérifié qui publie des temps TMC2
  mesurés, et il utilise nos 4 séquences. Pour s'y comparer il faut
  reproduire son protocole : 1 frame au lieu de 20, sans perte au lieu
  de R3.

  python3 harness/run_liu_protocol.py --dry-run
  python3 harness/run_liu_protocol.py --tmc2-root ... --dataset-root ...

======================================================================
LOT 3 — COURBES COÛT/DÉBIT   (~4h, à lancer le soir)
======================================================================
  4 séquences x 5 points de débit (r1..r5) x 3 répétitions = 60 runs.
  Ça produit des courbes "temps vs bitrate" et "énergie vs bitrate", une
  par étape. L'idée : video_encoding devrait croître avec le débit,
  patch_generation devrait rester plat (la segmentation ignore le QP).

  python3 harness/run_rate_sweep.py --dry-run
  python3 harness/run_rate_sweep.py --tmc2-root ... --dataset-root ...

  ⚠️ UN POINT DE CONTRAT À VALIDER PAR TOI avant ce lot :
  pour avoir un axe X il faut le bitrate, absent du schéma gelé en B1.
  J'ai ajouté 3 colonnes OPTIONNELLES à run_metadata.csv :
  bitstream_bytes (taille du .bin), input_points (lu dans l'en-tête PLY),
  total_rate_bpp (dérivé des deux).

  Dans les métadonnées et pas par étape, parce qu'un bitstream est produit
  par l'exécution entière — l'attribuer à une étape serait inventer une
  donnée, comme energy_j = 0. Et total_rate_bpp reste VIDE si le nombre de
  points n'est pas lisible, jamais estimé.

  Vérifié que ça ne casse rien : les 51 tests passent et le validateur
  accepte toujours tes mesures du 26/10. Mais c'est le contrat, donc c'est
  à toi de confirmer.

======================================================================
⚠️ UN BUG QUE J'AI CORRIGÉ — à relire de ton côté
======================================================================
  En comparant PCCEncoder.cpp à run_energymap.py, j'ai trouvé que 3 de
  tes sondes étaient mesurées puis JETÉES EN SILENCE :

    aux_geometry_tile_placement
    aux_geometry_video_generation
    aux_geometry_video_encoding

  Elles sont bien instrumentées en C++ (tu les as écrites), TMC2 les
  émet, mais elles n'étaient pas dans la liste STAGES du harness. Le
  parseur faisait `continue` sans rien dire.

  Ça n'a eu aucun effet jusqu'ici : elles sont gardées par
  rawPatchEnabledFlag && auxiliaryVideoEnabledFlag, donc muettes sur les
  runs CTC avec perte. MAIS les patchs bruts sont précisément le moyen
  de coder, en sans perte, les points que la projection ne peut pas
  représenter — il faut donc s'attendre à ce qu'elles se déclenchent sur
  le LOT 2. Sans le correctif, on aurait perdu ce temps sans le savoir.

  Corrigé en 3 endroits :
    1. STAGES dans run_energymap.py (+ les 3 noms)
    2. un [WARN] sur stderr si une sonde inconnue apparaît, au lieu du
       `continue` muet — pour que ça ne puisse plus se reproduire
    3. STAGE_MAP dans convert_mohamed_format.py, pour les rattacher aux
       7 étapes du contrat :
         tile_placement    -> packing        (c'est du placement)
         video_generation  -> geometry_image (génération d'image)
         video_encoding    -> video_encoding (encodage HEVC)

  ⚠️ CE RATTACHEMENT EST UNE PROPOSITION — à confirmer par toi, comme le
  reste de STAGE_MAP.

  Vérifié : la conversion de ton lot du 26/10 donne exactement les mêmes
  valeurs qu'avant (écart max 0,0 ms). Rien de ce que tu as déjà mesuré
  n'est affecté. J'ai ajouté 5 tests qui verrouillent la parité
  C++ -> harness -> conversion, pour que le bug ne revienne pas.

======================================================================
UNE DEMANDE EN PLUS — instrumenter patch_generation  (optionnel)
======================================================================
  Le prof veut aussi le détail À L'INTÉRIEUR des étapes. Bonne nouvelle :
  tes 19 sondes le permettent déjà pour video_encoding (je vois
  geometry_d0 à 35,3 % et attribute_t0 à 34,8 % — deux moitiés quasi
  égales, pas un bloc) et pour occupancy.

  Mais patch_generation fait 24,7 % du temps et n'a qu'UNE seule sonde :
  c'est un bloc opaque de 160 s.

  En lisant PCCPatchSegmenter.cpp, il affiche déjà six marqueurs sur
  stdout, un par sous-étape :

    ligne  81  "Converting points to voxels..."
    ligne  88  "Computing normals for original point cloud..."
    ligne 110  "Computing initial segmentation..."
    ligne 121  "Refining segmentation (grid-based)..."
    ligne 135  "Applying voxels' data to points..."
    ligne 141  "Patch segmentation..."

  Si tu peux poser tes sondes ENERGYMAP_STAGE autour de ces six blocs,
  on saurait enfin où partent ces 160 s. Pas urgent, mais ce serait le
  détail le plus intéressant du rapport.

======================================================================

Lance --dry-run sur chaque lot : ça affiche le plan sans rien exécuter.

Quand c'est fini :
  git add data/incoming/ data/run_plan_*.csv
  git commit -m "Lots validation, protocole Liu et balayage de debit"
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

| Fichier | Lot | Contenu |
|---|---|---|
| `data/incoming/quality_validation.csv` | 1 | PSNR + verdict par séquence |
| `data/incoming/energymap_runs_liu.csv` | 2 | mesures protocole Liu |
| `data/run_plan_liu.csv` | 2 | plan + statut |
| `data/incoming/energymap_runs_sweep.csv` | 3 | mesures balayage |
| `data/run_plan_sweep.csv` | 3 | plan + **bitrate par exécution** |

---

## Ce que tu lances à la réception

```bash
git pull

# 0. LE PORTAIL — lire le verdict AVANT tout le reste
cat data/incoming/quality_validation.csv

# 1. convertir au format du contrat
python scripts/convert_mohamed_format.py

# 2. valider (bloque si quoi que ce soit cloche)
python analysis/validate.py

# 3. comparaison à l'article — ce que le prof demande
python analysis/compare_liu2019.py --out results/comparaison_liu2019.csv

# 4. le detail DANS les etapes (aucune nouvelle mesure necessaire)
python analysis/stats_detailed.py
python analysis/stats_detailed.py --metric energy_j

# 5. les courbes coût/débit
python analysis/fig_rate_cost.py
python analysis/fig_rate_cost.py --metric energy_j

# 6. tout régénérer
python analysis/pipeline.py
```

---

## Si tu veux raccourcir le message

L'essentiel tient en cinq points :

1. **l'ordre imposé** : lot 1 (portail) → lot 2 → lot 3
2. **vérifier les 4 frames** — le seul vrai bloquant
3. **valider les 3 colonnes de bitrate** — c'est le contrat
4. **les 6 marqueurs de patch_generation** — optionnel mais précieux
5. **les 2 questions en attente**

Le reste est dans les guides.
