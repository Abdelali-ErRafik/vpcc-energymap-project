"""Contenu du guide de présentation, en français facile : tout le texte est ici, rien dans le script qui fabrique le PDF.

Règles d'écriture : phrases courtes (une idée par phrase), mots de tous les jours, présent, « on » ;
le mot technique vient après le mot simple, avec une image pour s'en souvenir.
Les nombres sont ceux de l'article (paper/sections/body.fr.tex) et du diaporama ; les durées viennent de
presentation/interactive-src/notes.json (150 mots par minute).
"""

TITRE = "Où va l’énergie dans V-PCC ?"
SOUS_TITRE = "Une carte de l’énergie et du temps de l’encodeur MPEG TMC2, par étape et par sous-étape"
DATE = "11 décembre 2026"

PERSONNES = {
    "A": {"nom": "Abdelaali ER-RAFIK", "court": "Abdelaali", "role": "la question, la mesure, les résultats", "chapitres": "1 à 3", "classe": "a"},
    "M": {"nom": "Mohamed MOUSSAAIF", "court": "Mohamed", "role": "les leviers, le modèle, la conclusion", "chapitres": "4 à 6", "classe": "m"},
    "E": {"nom": "Toute l’équipe", "court": "Toute l’équipe", "role": "", "chapitres": "", "classe": "e"},
}

PARTIES = {1: "INTRODUCTION", 2: "INTRODUCTION", 3: "CHAPITRE 1 · LA QUESTION", 4: "CHAPITRE 2 · LA MESURE", 5: "CHAPITRE 2 · LA MESURE",
           6: "CHAPITRE 2 · LA MESURE", 7: "CHAPITRE 3 · LES RÉSULTATS", 8: "CHAPITRE 3 · LES RÉSULTATS", 9: "CHAPITRE 4 · LES LEVIERS",
           10: "CHAPITRE 4 · LES LEVIERS", 11: "CHAPITRE 5 · LE MODÈLE", 12: "CHAPITRE 5 · LE MODÈLE", 13: "CHAPITRE 6 · LA CONCLUSION",
           14: "CHAPITRE 6 · LA CONCLUSION", 15: "CHAPITRE 6 · LA CONCLUSION", 16: "RÉFÉRENCES"}

IDS = ["cover", "plan", "contexte", "instrumentation", "protocole", "validation", "carte", "interieur",
       "sensibilite", "threads", "modele", "ablation", "limites", "conclusion", "questions", "references"]

# ----------------------------------------------------------------------------------------------------------------------
# Règles, préparation, commandes
# ----------------------------------------------------------------------------------------------------------------------
REGLES = [
    "Ne lis pas la diapositive. Regarde-la une seconde, puis parle à la salle.",
    "Un clic, une idée. Clique, attends une seconde, puis parle.",
    "Dis la phrase de passage à voix haute. À la fin de la diapo 8, tu passes la parole à Mohamed.",
    "Fais deux silences : diapo 6 (la limite reste affichée) et diapo 14 (le dernier message).",
    "Réponds en vingt à trente secondes. Celui qui a présenté le chapitre répond. Sinon : « Mohamed, veux-tu ajouter quelque chose ? »",
    "Tu ne sais pas ? Dis ce qu’on a mesuré et ce qu’on n’a pas mesuré. Tu peux aussi ouvrir la fiche des réponses avec la touche Q.",
    "Pour gagner du temps : saute les barres hachurées (diapo 8) et la loi d’Amdahl (diapo 10). Diapo 12, dis seulement « M4 » et « après coup ».",
]

COMMANDES = [
    ("→  ·  Espace  ·  Entrée  ·  clic", "clic suivant, puis diapositive suivante"),
    ("←  ·  Retour arrière  ·  clic droit", "revenir d’un clic"),
    ("Page suivante / précédente", "pareil, pour une télécommande de présentation"),
    ("P", "vue du présentateur dans une deuxième fenêtre : tes notes, le chrono, la diapo suivante"),
    ("F", "plein écran"),
    ("B  ou  .", "écran noir (pour parler sans que la salle regarde l’écran)"),
    ("Q", "la fiche des questions-réponses, par-dessus la diapositive ; Échap pour la fermer"),
    ("N", "les notes sous la diapositive"),
    ("G", "aller à une diapositive (tape son numéro)"),
    ("T", "couper ou remettre le grand écran de couleur qui annonce chaque chapitre"),
    ("Début  ·  Fin", "première / dernière diapositive"),
]

AVANT = [
    "Ouvre soutenance-interactive.html avec Chrome, Edge ou Firefox (clic droit, « Ouvrir avec »). Pas depuis un aperçu OneDrive.",
    "Appuie sur F (plein écran). Appuie sur P et autorise les fenêtres pop-up. Mets la vue du présentateur sur l’écran de l’ordinateur, et la présentation sur le projecteur.",
    "Passe les 16 diapos une fois avec la flèche droite (37 clics). Si quelque chose ne va pas, tu le vois avant la salle.",
    "Si l’animation saccade, recharge avec « ?lite » à la fin de l’adresse. Ce n’est pas grave : seul le décor change.",
    "Garde le fichier PowerPoint (soutenance.pptx) et le PDF (soutenance.pdf) sur une clé USB. C’est le plan B.",
]

ECRAN = [
    ("Diapo 3", "au clic 1, le schéma se dessine. Le carré de HM se coupe en petits carrés tout seul : c’est l’image de la « décision de mode »."),
    ("Diapo 4", "au clic 2, un petit point « lit le compteur » sur les dix étapes, l’une après l’autre."),
    ("Diapo 9", "au clic 2, le curseur de k passe de 16 à 8 tout seul. Tu peux le bouger à la main si on te demande une autre valeur."),
    ("Diapo 10", "clique sur 1, 2, 4 ou 6 threads : les trois chiffres changent, et les petits carrés (les travailleurs) s’allument."),
    ("Diapo 12", "au clic 2, les points apparaissent un par un. Tu peux choisir une séquence et un réglage pour répondre à une question."),
    ("Légendes", "diapos 7, 8, 10, 11, 12 : un clic sur un nom de la légende montre seulement celui-là. Un deuxième clic remet tout."),
]

# ----------------------------------------------------------------------------------------------------------------------
# « Ta partie en 3 phrases », message, ce qu'on n'affirme pas, si tu perds le fil
# ----------------------------------------------------------------------------------------------------------------------
TROIS_PHRASES = {
    "A": ["On a mesuré l’énergie des dix étapes de l’outil, avec un compteur lu avant et après chaque étape.",
          "On peut faire confiance à la mesure. Mais on compare des pourcentages, jamais des joules d’un groupe de mesures à l’autre.",
          "Trois étapes prennent 94 à 96 % de l’énergie. Dans HM, la décision de mode prend à elle seule 38 à 47 %."],
    "M": ["Passer k de 16 à 8 économise 3,7 % d’énergie : à confirmer. Plus de threads font gagner du temps, pas de l’énergie.",
          "Le modèle prévu avant les mesures échoue : le nombre de points ne suffit pas. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup.",
          "On dit ce qu’on sait et ce qu’on ne sait pas. Message final : la décision de mode de HM est la meilleure cible."],
}

MESSAGE = "Trois étapes consomment presque toute l’énergie. Dans HM, la décision de mode est la meilleure cible. Et nous disons clairement ce que nous ne savons pas."

NON_AFFIRME = [
    "Les joules exacts. Sur AMD, le compteur est un calcul du processeur, et les joules changent d’un groupe de mesures à l’autre.",
    "Que ça marche partout. Nous avons un seul portable, quatre séquences, une image par séquence, un seul thread.",
    "Que M4 est validé. Nous l’avons fait après avoir vu les résultats. Il faut le tester sur une nouvelle séquence.",
    "Que le gain de k = 8 reste vrai à qualité égale. Il manque un test, le BD-rate.",
]

PERDU = [
    "Dis la phrase « À retenir » de la diapo. Elle suffit pour rattraper l’exposé.",
    "Regarde la question du chapitre, en haut de la diapo. Elle dit où on en est.",
    "Dis ce qu’on a mesuré et ce qu’on n’a pas mesuré. C’est exactement le sens de l’exposé.",
]

# ----------------------------------------------------------------------------------------------------------------------
# Mini-dictionnaire : mot simple · mot de l'article · ce que c'est (facile)
# ----------------------------------------------------------------------------------------------------------------------
DICO = [
    ("une scène 3D en points", "nuage de points", "des milliers de petits points colorés qui dessinent une personne en 3D"),
    ("une séquence", "séquence (8i)", "une personne scannée en 3D. Nous en avons quatre : longdress, loot, redandblack, soldier"),
    ("compresser", "compression", "rendre le fichier plus petit, comme un fichier .zip"),
    ("V-PCC", "Video-based Point Cloud Compression", "la méthode officielle pour compresser une scène 3D en points"),
    ("TMC2", "logiciel de référence", "le programme qui applique V-PCC : c’est lui qu’on mesure"),
    ("un patch", "patch", "un morceau de la scène 3D mis à plat, comme un morceau de puzzle"),
    ("HM", "encodeur vidéo HEVC", "le programme qui compresse les vidéos. Ici, il compresse nos trois images"),
    ("le compteur d’énergie", "RAPL", "le compteur d’électricité du processeur"),
    ("une sonde", "probe", "une lecture du compteur, avant et après une étape"),
    ("le joule · le watt", "J · W", "l’énergie consommée · la puissance (joules = watts × secondes)"),
    ("une image seule", "all-intra", "chaque image est compressée seule, comme une photo"),
    ("un levier", "levier", "ce qu’on peut changer pour économiser de l’énergie"),
    ("k", "nombre de voisins", "combien de points voisins on regarde pour deviner la direction d’un point (16 normalement)"),
    ("le bouton de compression", "QP (paramètre de quantification)", "plus il monte, plus le fichier est petit, et moins l’image est belle"),
    ("un thread", "thread", "un travailleur du processeur : avec 6 threads, 6 travaux en même temps"),
    ("un groupe de mesures", "lot (A, B, C, D, E)", "une série de compressions faite pendant une période"),
    ("la marge d’erreur", "intervalle de confiance (95 %)", "la fourchette où se trouve sûrement la vraie valeur"),
    ("la qualité de la forme", "PSNR de géométrie", "à quel point la forme 3D reste fidèle (en décibels, dB)"),
    ("le test BD-rate", "BD-rate", "le fichier grossit-il quand on garde la même qualité ?"),
    ("la décision de mode", "mode decision", "dans HM : essayer plusieurs façons de dessiner chaque petit carré, garder la meilleure"),
    ("l’erreur moyenne", "MAPE", "l’erreur moyenne d’une prédiction, en pourcentage"),
    ("après coup", "a posteriori", "inventé après avoir vu les résultats"),
    ("enlever un ingrédient", "ablation", "enlever une partie du modèle pour voir si elle sert"),
]

# ----------------------------------------------------------------------------------------------------------------------
# Les diapositives
# say : liste de (phrase, numéro du clic qui la déclenche ou None)
# image : une image simple pour s'en souvenir (facultatif)
# ----------------------------------------------------------------------------------------------------------------------
SLIDES = [
    dict(n=1, qui="A", titre="Couverture",
         retenir="Notre question : où va l’énergie quand on compresse une scène 3D ?",
         image="Une scène 3D en points, c’est une personne faite de milliers de petits points colorés.",
         passage="« Voyons le plan. »",
         say=[("Bonjour à tous, et merci d’être là.", None),
              ("Notre projet pose une question simple : quand un ordinateur compresse une scène 3D, où va l’énergie ?", None),
              ("Une scène 3D, ici, c’est un nuage de points : une personne faite de milliers de petits points de couleur.", None),
              ("L’exposé dure environ douze minutes, en six chapitres. Je présente les trois premiers. Mohamed présente les trois derniers.", 1)],
         clics=["Les deux cartes des orateurs : Abdelaali (chapitres 1 à 3) et Mohamed (chapitres 4 à 6)."],
         ecran=None,
         qa=[("Pourquoi l’énergie ?", "Pour savoir où économiser. Sans carte de l’énergie, on cherche au hasard."),
             ("C’est quoi V-PCC ?", "Une méthode officielle pour compresser les scènes 3D. Elle transforme la 3D en vidéos, puis compresse les vidéos."),
             ("Le nuage coloré, c’est votre donnée ?", "Non, c’est un dessin. Nos vraies données sont quatre séquences, quatre personnes scannées : longdress, loot, redandblack et soldier.")]),

    dict(n=2, qui="A", titre="Le fil de l’exposé : six chapitres, six questions",
         retenir="Six chapitres, six questions. Moi : les trois premiers. Mohamed : les trois derniers.",
         image=None,
         passage="« Première question : pourquoi mesurer l’énergie ? »",
         say=[("Voici le plan : six chapitres, six questions.", None),
              ("Moi, je réponds à trois questions. Pourquoi mesurer l’énergie ? Comment on mesure ? Où va l’énergie ?", 1),
              ("Mohamed répond aux trois autres. Que peut-on changer ? Peut-on prédire le coût ? Que faut-il retenir ?", 2),
              ("En tout, douze minutes. Après, nous répondons à vos questions.", None)],
         clics=["Les chapitres 1 à 3, avec la pastille d’Abdelaali.", "Les chapitres 4 à 6, avec la pastille de Mohamed."],
         ecran=None,
         qa=[("Pourquoi expliquer la mesure avant les résultats ?", "Pour que vous sachiez comment on a mesuré avant de voir les chiffres."),
             ("Qui répond aux questions ?", "Celui qui a présenté le chapitre. L’autre peut ajouter quelque chose.")]),

    dict(n=3, qui="A", titre="Quelles étapes dominent l’énergie ?",
         retenir="Personne n’avait mesuré l’énergie de cet outil étape par étape. On a deux idées à tester.",
         image="V-PCC est un tuyau : on met une scène 3D, il sort un petit fichier. On cherche où le tuyau consomme.",
         passage="« Voyons comment on a mesuré. »",
         say=[("Première question : pourquoi mesurer l’énergie ?", None),
              ("V-PCC compresse une scène 3D en trois temps. D’abord, on la découpe en morceaux plats : les patches. Ensuite, on range ces morceaux dans trois images. Enfin, un logiciel vidéo, HM, compresse ces images.", 1),
              ("Les autres travaux mesurent le temps. À notre connaissance, personne n’avait mesuré l’énergie de cet outil, étape par étape. Sans carte, on économise à l’aveugle.", 2),
              ("Nous avons deux idées avant de calculer. Idée 1, qu’on appelle H1 : quelques étapes consomment presque tout, et ce sont toujours les mêmes.", 3),
              ("Idée 2, H2 : on peut deviner l’énergie d’une nouvelle séquence, avec une erreur de 25 % au maximum.", 4)],
         clics=["Le schéma de gauche à droite : scène 3D, patches, trois images, HM (le carré se coupe), fichier compressé.",
                "Deux cartes : « Ce que l’on sait » et « Ce qui manque ».", "L’idée H1.", "L’idée H2."],
         ecran=None,
         qa=[("C’est quoi un patch ?", "Un morceau de la scène 3D mis à plat, comme un morceau de puzzle."),
             ("C’est quoi HM ?", "Le programme qui compresse les vidéos. Ici, il compresse nos trois images."),
             ("Et les autres travaux ?", "Ils mesurent le temps, ou ils étudient d’autres codecs. À notre connaissance, aucun ne mesure l’énergie de cet outil étape par étape.")]),

    dict(n=4, qui="A", titre="Dix étapes mesurées par un compteur d’énergie",
         retenir="On lit le compteur d’énergie avant et après chaque étape. La différence, c’est l’énergie de l’étape.",
         image="Comme le compteur d’électricité de la maison : tu lis avant, tu lis après, et tu sais ce que la machine a consommé.",
         passage="« Voyons maintenant comment on a organisé les mesures. »",
         say=[("Deuxième chapitre : comment on mesure.", None),
              ("L’outil fait dix étapes. Les trois en couleur sont les plus importantes. On les verra plus loin.", 1),
              ("Avant et après chaque étape, on lit un compteur d’énergie du processeur. Il s’appelle RAPL. La différence entre les deux lectures, c’est l’énergie de l’étape.", 2),
              ("Pour les patches, on mesure cinq petites parties directement. Pour HM, tout est trop mélangé. Alors on regarde toutes les 5 millisecondes ce qui travaille, et on partage l’énergie selon le temps. Ce chiffre est donc estimé, pas mesuré.", 3),
              ("Nos sondes coûtent peu : 3,9 % d’énergie en plus.", None)],
         clics=["Les dix étapes en deux rangées. Patches, HM forme et HM couleur sont en couleur.",
                "Les points de lecture (bleu, vert) s’allument étape par étape. Bulle : « énergie d’une étape = lecture 2 − lecture 1 ».",
                "Deux cartes : « Énergie » et « Sous-étapes » (pastille : sondes +3,9 %)."],
         ecran="Au clic 2, laisse le point parcourir les dix étapes (environ quatre secondes) avant de parler des sous-étapes.",
         qa=[("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. Sur AMD, c’est un calcul du processeur, pas une vraie mesure. Donc on compare des pourcentages, pas des joules."),
             ("Que coûte la mesure ?", "3,9 % d’énergie et 3,4 % de temps en plus. Les fichiers compressés restent identiques."),
             ("Pourquoi « estimé » pour HM ?", "HM fait des millions de toutes petites actions. Lire le compteur à chaque fois le perturberait. On regarde toutes les 5 ms et on partage selon le temps.")]),

    dict(n=5, qui="A", titre="Un protocole répété, randomisé et apparié",
         retenir="1008 compressions, en cinq groupes, dans un ordre mélangé, et comparées deux à deux.",
         image="Comme une expérience de laboratoire : on répète, on mélange l’ordre, et on laisse refroidir entre deux essais.",
         passage="« Reste à voir si la mesure est fiable. »",
         say=[("Voici comment on a organisé les mesures.", None),
              ("Nous avons quatre séquences : quatre personnes scannées en 3D. Pour chacune, une seule image, compressée seule. En tout, 1008 compressions. On attend 120 secondes entre deux compressions, pour laisser refroidir l’ordinateur. Et chaque résultat a une marge d’erreur, avec 95 % de confiance.", 1),
              ("Ces 1008 compressions forment cinq groupes indépendants, faits entre le 15 novembre et le 7 décembre. Dans chaque groupe, l’ordre est mélangé au hasard. Et on compare deux à deux, dans le même tour.", 2),
              ("On change un seul réglage à la fois : k, les itérations, et les deux boutons de qualité, les QP.", None)],
         clics=["Quatre chiffres : 4 séquences, 1008 compressions, 120 s de pause, 95 % de confiance.",
                "La carte des cinq groupes A à E (240, 216, 480, 48, 24 compressions) et la phrase « un paramètre à la fois »."],
         ecran=None,
         qa=[("Pourquoi seulement quatre séquences ?", "Ce sont les scans standard de MPEG, de même taille. Avec quatre, on ne peut pas être sûr de tout. Le modèle doit être testé sur une cinquième."),
             ("C’est quoi « all-intra » ?", "Chaque image est compressée seule, comme une photo. On mesure donc le coût d’une image."),
             ("Pourquoi 120 secondes de pause ?", "Pour que le processeur refroidisse. Sinon, la chaleur change l’énergie.")]),

    dict(n=6, qui="A", titre="Peut-on se fier à la mesure ?",
         retenir="La mesure est fiable pour comparer. Mais on ne compare jamais des joules d’un groupe à l’autre.",
         image="Comme une balance qui n’est pas réglée pareil chaque jour : on compare les écarts du même jour, pas les kilos de jours différents.",
         passage="« Voyons maintenant ce que la mesure montre : où va l’énergie. »",
         say=[("Peut-on faire confiance à la mesure ? Trois preuves, et une limite.", None),
              ("Preuve 1 : nos sondes changent peu le résultat. 3,9 % d’énergie en plus, 3,4 % de temps en plus. Et les fichiers compressés sont identiques.", 1),
              ("Preuve 2 : on retrouve la même chose dans deux groupes différents. 31 effets sur 32 vont dans le même sens.", 2),
              ("Preuve 3 : on vérifie avec nos propres données. Le calcul par sous-étape tombe juste 61 fois sur 64.", 3),
              ("La limite : les joules changent d’un groupe à l’autre, jusqu’à 23 %, avec le même programme. Alors on ne compare jamais des joules entre groupes. On compare des pourcentages.", 4)],
         clics=["Carte « +3,9 % » avec les barres de temps et d’énergie.", "Carte « 31 / 32 » : trente et un points pleins, un creux.",
                "Carte « 61 / 64 » : soixante et un points pleins, trois creux.", "Carte « Jamais » avec la jauge à 23 %."],
         ecran="Après le clic 4, fais un silence. La phrase « jamais de joules entre lots » reste affichée : laisse la salle la lire.",
         qa=[("Pourquoi les joules changent ?", "On ne sait pas exactement. La température et l’activité de l’ordinateur peuvent jouer. Sur AMD, le compteur est aussi un calcul."),
             ("C’est quoi une « cellule » ?", "Un cas précis : une séquence, un réglage, une valeur. On compare son effet dans deux groupes."),
             ("Peut-on refaire les mesures ?", "Oui. Le dépôt contient les 1008 compressions, les scripts et 415 tests qui réussissent (7 sont sautés).")]),

    dict(n=7, qui="A", titre="Trois étapes portent 94–96 % de l’énergie",
         retenir="Trois étapes consomment 94 à 96 % de l’énergie : les patches et les deux compressions HM.",
         image="Comme une facture d’électricité : trois appareils sur dix font presque toute la facture.",
         passage="« Regardons maintenant à l’intérieur de ces étapes. »",
         say=[("Troisième chapitre : les résultats. Voici la carte de l’énergie.", None),
              ("Chaque barre est une séquence. Trois étapes prennent presque tout : 94 à 96 %. Les patches, de 24 à 39 %. HM pour la forme, de 30 à 36 %. HM pour la couleur, de 25 à 34 %. Les sept autres étapes, moins de 6 % ensemble.", 1),
              ("À droite, le temps : même histoire. Notre idée 1 est confirmée. Ce sont toujours les trois mêmes étapes, même si l’ordre change.", 2),
              ("Un détail : l’ordinateur consomme plus pendant HM (11,4 watts) que pendant les patches (9,8 watts). Le temps seul donne donc une image fausse.", None)],
         clics=["Le panneau « Énergie par encodage » : barres empilées, quatre séquences, et la bulle « 3 premières : 94–96 % ».", "Le panneau « Temps par encodage »."],
         ecran="Clique sur « HM géométrie » dans la légende pour voir cette étape seule. Un deuxième clic remet tout.",
         qa=[("Pourquoi l’énergie, pas seulement le temps ?", "Parce que la puissance change : 9,8 W pour les patches, 11,4 W pour HM. Le temps surestime les patches d’environ 15 %."),
             ("Et les sept autres étapes ?", "Elles pèsent moins de 6 % ensemble. Ce n’est pas là qu’il faut économiser."),
             ("C’est quoi le groupe A ?", "Le premier groupe de mesures, mi-novembre : 240 compressions.")]),

    dict(n=8, qui="A", titre="À l’intérieur : la décision de mode domine HM",
         retenir="Dans HM, la décision de mode prend presque les deux tiers de l’énergie. C’est la meilleure cible.",
         image="HM regarde chaque petit carré, essaie plusieurs façons de le dessiner, et garde la meilleure. Essayer beaucoup, ça coûte de l’énergie.",
         passage="« Mohamed va maintenant parler de ce qu’on peut changer. »",
         say=[("On regarde maintenant à l’intérieur des étapes. À gauche, les patches, mesurés pour de vrai.", None),
              ("Pour longdress, le plus gros travail, c’est deviner la direction de chaque point : 53 %. Pour les trois autres séquences, c’est raffiner le découpage : environ la moitié. Ce coût dépend de la séquence, pas seulement du nombre de points.", 1),
              ("À droite, HM. Ces chiffres sont estimés avec le temps. Le plus gros travail, c’est la décision de mode. Elle prend 64 à 67 % de l’énergie de HM : presque les deux tiers.", 2),
              ("Sur les deux compressions, c’est 38 à 47 % de l’énergie des dix étapes. C’est plus que tous les patches. C’est donc une cible stable pour économiser.", 3)],
         clics=["Graphique (a) : sous-étapes des patches, mesurées (barre = moyenne, un repère par séquence).",
                "Graphique (b) : sous-étapes de HM, estimées avec le temps.", "Colonnes du bas : décision de mode (vert) contre patches (bleu), pour chaque séquence."],
         ecran="Les barres hachurées sont très courtes (moins de 10 ms) : le chiffre est approximatif, mais la moyenne reste correcte. Tu peux ne pas en parler.",
         qa=[("C’est quoi la décision de mode ?", "Pour chaque petit carré, HM essaie plusieurs façons de le prédire et de le découper. Il garde la meilleure. Ce travail est long."),
             ("Pourquoi longdress est différent ?", "Chez lui, une étape coûte peu : le raffinement. Elle dépend de la séquence, pas seulement du nombre de points. On ne sait pas encore pourquoi."),
             ("Pourquoi « estimée » pour HM ?", "Le partage est un calcul selon le temps. Le total tombe toujours juste, mais on ne peut pas prouver que chaque part est exacte.")]),

    dict(n=9, qui="M", titre="Réduire k de 16 à 8 : −3,7 % d’énergie, à confirmer",
         retenir="Passer k de 16 à 8 économise 3,7 % d’énergie, sans changer la qualité de la forme. À confirmer.",
         image="k, c’est le nombre de voisins qu’on regarde autour d’un point, pour deviner dans quel sens il est tourné.",
         passage="« Tout est mesuré avec un seul thread. Voyons ce que cela cache. »",
         say=[("Merci Abdelaali. Quatrième chapitre : que peut-on changer ? Ce sont les leviers.", None),
              ("On change un réglage à la fois. Les deux boutons de qualité, les QP, changent beaucoup l’énergie, mais ils changent aussi la qualité. On échange qualité contre énergie. Pour k, l’énergie change de 30 à 41 %. Pour les itérations, seulement 4 à 10 %.", 1),
              ("Mais k est spécial : la qualité ne bouge presque pas. Regardez le curseur : je passe k de 16 à 8. Résultat : 3,7 % d’énergie en moins. Le fichier est juste un peu plus gros : 0,6 à 1,6 %.", 2),
              ("Attention, nous ne sommes pas sûrs. Pour deux séquences sur quatre seulement, le résultat est clair. Et il manque un test, le BD-rate : le fichier grossit-il à qualité égale ? Nous ne l’avons pas fait.", 3),
              ("Dernière remarque : 16 est la valeur par défaut de l’outil, sans explication écrite.", None)],
         clics=["Le graphique : QP couleur, QP forme, voisins k, itérations (barres et étendue).",
                "L’explorateur « énergie selon k » : la courbe et le curseur, qui glisse de 16 à 8.", "L’encadré jaune : « À confirmer… BD-rate non réalisé »."],
         ecran="Au clic 2, le curseur se déplace tout seul de 16 à 8. Attends qu’il s’arrête, puis lis le −3,7 %. Tu peux le bouger à la main pour une autre valeur.",
         qa=[("C’est quoi k et les QP ?", "k : le nombre de voisins regardés autour de chaque point (16 normalement). QP : le bouton de compression de HM. Plus il monte, plus le fichier est petit et moins l’image est belle."),
             ("Le gain de k = 8 est-il réel ?", "Oui, environ 3,7 %, retrouvé dans deux groupes de mesures (3,76 % puis 3,74 %). Mais la marge d’erreur est large pour chaque séquence, et il manque le BD-rate."),
             ("Pourquoi 16 par défaut ?", "C’est le choix de l’outil, sans explication écrite. Nous ne savons pas pourquoi.")]),

    dict(n=10, qui="M", titre="Les threads réduisent le temps, pas l’énergie",
         retenir="Avec plus de threads, on gagne du temps (7 à 16 %), mais peu d’énergie (2 à 6 %).",
         image="Six ouvriers finissent plus vite, mais ensemble ils consomment plus d’électricité en même temps.",
         passage="« Passons au modèle : peut-on prédire le coût ? »",
         say=[("Jusqu’ici, tout est mesuré avec un seul thread. Un thread, c’est un travailleur du processeur.", None),
              ("Nous avons testé 1, 2, 4 et 6 threads : 48 compressions. De 1 à 6 threads, le temps baisse de 7 à 16 %. Mais l’énergie baisse seulement de 2 à 6 %. Pourquoi ? Parce que plus de travailleurs, ça consomme plus de watts en même temps.", 1),
              ("Voici les trois chiffres pour 6 threads. Les barres d’erreur sont grandes : pour soldier, le gain d’énergie pourrait être zéro.", 2),
              ("Conclusion : les threads font gagner du temps, pas vraiment de l’énergie.", None)],
         clics=["Les trois graphiques : temps, énergie, puissance, selon 1, 2, 4 et 6 threads.", "Le sélecteur de threads (avec les petits carrés) et les trois chiffres."],
         ecran="Clique sur 2, puis sur 6 : les trois chiffres et les petits carrés changent. Clique sur un nom de séquence dans la légende pour la suivre seule.",
         qa=[("Pourquoi un seul thread dans les mesures ?", "Pour savoir quelle étape consomme quoi, sans mélange. Avec plusieurs threads, nous n’avons pas prouvé la répartition par étape."),
             ("Pourquoi la puissance monte ?", "Plus de cœurs travaillent en même temps : le processeur consomme plus de watts, même si ça dure moins longtemps."),
             ("C’est quoi la loi d’Amdahl ?", "Une partie du travail ne peut pas se partager. Elle limite le gain. Ici, seulement environ 8 % (longdress) à 20 % (soldier) du travail se partage.")]),

    dict(n=11, qui="M", titre="Le modèle fixé à l’avance échoue à 3 critères sur 4",
         retenir="Le modèle prévu avant les mesures échoue à 3 tests sur 4. Le nombre de points ne suffit pas.",
         image="Comme prédire une facture d’électricité avec le seul nombre de pièces : ça ne marche pas si les habitants sont différents.",
         passage="« Nous avons alors ajouté un modèle, et nous le disons : c’est après coup. »",
         say=[("Cinquième chapitre : peut-on prédire le coût ?", None),
              ("Voici l’erreur de cinq modèles, pour chaque séquence. La ligne pointillée, c’est notre seuil : 25 %. Regardez soldier, la plus grosse séquence. Les modèles simples se trompent de 36 à 41 %. Même le meilleur fait 21 %. Le plus simple de tous, le modèle naïf, fait 17 %.", 1),
              ("Nous avions fixé quatre tests à l’avance. Un : battre le modèle naïf. Deux : rester sous 25 % d’erreur pour chaque étape. Trois : trouver le bon classement des étapes. Quatre : trouver le bon sens des effets. Résultat : trois échecs. Seul le test 4 réussit.", 2),
              ("Pourquoi ? Une étape, le raffinement, change beaucoup d’une séquence à l’autre : jusqu’à 8,5 fois. Pourtant, le nombre de points est presque le même. Donc le nombre de points ne suffit pas. Notre idée 2 est rejetée.", 3)],
         clics=["Le graphique : erreur des modèles M0 à M4 pour chaque séquence, avec le seuil de 25 %.", "Les quatre tests C1 à C4 : trois croix rouges, une coche verte.", "La carte « Pourquoi » : le facteur 8,5."],
         ecran="La barre bleue hachurée est M4. Ne la commente pas encore : elle est pour la diapo suivante.",
         qa=[("Et le modèle de votre cahier des charges ?", "Celui prévu à l’avance échoue. Le modèle utile est M4, réglé avec des mesures de la nouvelle séquence."),
             ("Le protocole était-il écrit avant ?", "Oui, daté du 6 décembre et enregistré avec le code et les premiers résultats. Mais il n’y a pas de date officielle : c’est notre parole."),
             ("C’est quoi la MAPE ?", "L’erreur moyenne d’une prédiction, en pourcentage.")]),

    dict(n=12, qui="M", titre="M4 calibré : 1,6–2,9 %, mais a posteriori",
         retenir="M4 se trompe de 1,6 à 2,9 % seulement. Mais on l’a inventé après avoir vu les résultats.",
         image="Comme corriger un examen en connaissant déjà les réponses : le score est trop beau tant qu’un nouvel examen ne le confirme pas.",
         passage="« Voyons maintenant ce que l’étude permet, et ne permet pas. »",
         say=[("Alors nous avons ajouté un modèle, M4. Nous le disons clairement : nous l’avons créé après avoir vu les données.", None),
              ("Comment marche M4 ? On mesure quatre fois la nouvelle séquence, et on prend la moyenne. Puis on corrige avec l’effet moyen de chaque réglage, appris sur les autres séquences. L’erreur : 1,6 à 2,9 %. Sans l’effet des réglages, 8,6 à 9,9 %. Sans partir des mesures de la séquence, 2,8 à 17,3 %. Les deux ingrédients servent.", 1),
              ("À droite, l’explorateur. La ligne noire, c’est la mesure. La ligne violette en pointillés, c’est la prédiction. Elles sont presque collées.", 2),
              ("Mais attention : ces erreurs sont trop belles tant qu’on n’a pas testé M4 sur une nouvelle séquence. Nous n’en avons pas. Bonne nouvelle : M4 reste bon avec peu de données, 2,3 à 3,5 %.", 3)],
         clics=["Le graphique : M4 complet, sans l’effet des réglages, sans partir des mesures de la séquence.", "L’explorateur : les points apparaissent un à un (mesure contre prédiction).",
                "Les deux encadrés : « A posteriori » (jaune) et « Robuste : 2,3–3,2 % ; 2,6–3,5 % »."],
         ecran="Pour répondre sur un réglage précis, choisis la séquence et le réglage dans l’explorateur : tu lis la mesure, la prédiction et l’erreur.",
         qa=[("M4 est-il valide ?", "Pas encore confirmé. Il faut le tester sur une séquence que nous n’avons pas utilisée."),
             ("C’est quoi une ablation ?", "On enlève un ingrédient à la fois pour voir s’il sert. Sans l’effet des réglages : 8,6 à 9,9 % d’erreur. Sans les mesures de la séquence : 2,8 à 17,3 %."),
             ("Pourquoi quatre mesures de référence ?", "C’est ce qu’il faut pour régler M4 sur une nouvelle séquence. On prend leur moyenne.")]),

    dict(n=13, qui="M", titre="Ce que l’étude permet, et ne permet pas",
         retenir="On affirme la carte, la mesure et les sondes. On n’affirme pas les joules exacts, ni M4, ni que ça marche partout.",
         image="Une étude honnête dit aussi ce qu’elle ne sait pas.",
         passage="« Si on ne retient qu’une chose, c’est ceci. »",
         say=[("Sixième chapitre : que retenir ? D’abord, ce que l’étude permet, et ce qu’elle ne permet pas.", None),
              ("Nous affirmons quatre choses. Trois étapes consomment presque tout, sur les quatre séquences. La mesure se répète. Les sondes coûtent peu. Et le nombre de points ne suffit pas à prédire le coût.", 1),
              ("Nous n’affirmons pas quatre choses. Les joules exacts : sur AMD, le compteur est un calcul. Que ça marche partout : un seul portable, quatre séquences, une image, un thread. Que M4 est validé. Et que le gain de k = 8 reste vrai à qualité égale. Il manque un test, le BD-rate.", 2),
              ("Enfin, le protocole du modèle a été écrit avant les modèles. Mais l’ordre repose sur notre parole, pas sur une date officielle.", None)],
         clics=["Carte « Nous affirmons » : quatre coches vertes.", "Carte « Nous n’affirmons pas » : quatre points d’exclamation jaunes."],
         ecran=None,
         qa=[("Est-ce que ça marche sur d’autres processeurs ?", "Pas prouvé. La forme de la carte devrait se retrouver, pas les chiffres."),
             ("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. D’où les pourcentages. La suite : un deuxième ordinateur avec un vrai wattmètre."),
             ("Que feriez-vous avec plus de temps ?", "Tester M4 sur une cinquième séquence, mesurer avec un wattmètre sur un deuxième ordinateur, et faire le test BD-rate pour k.")]),

    dict(n=14, qui="M", titre="Trois étapes portent l’énergie ; la décision de mode de HM est une cible stable",
         retenir="Si tu ne retiens qu’une chose : la décision de mode de HM : entre un tiers et la moitié de l’énergie (38 à 47 %).",
         image="Une cible stable : même si la séquence change, c’est toujours la même étape qui coûte le plus.",
         passage="« Merci de votre attention. Nous sommes prêts pour vos questions. »",
         say=[("Voici notre réponse. Trois étapes prennent 94 à 96 % de l’énergie : les patches et les deux compressions HM.", 1),
              ("Passer k de 16 à 8 économise 3,7 %, à confirmer. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup.", None),
              ("Si vous ne retenez qu’une chose : la décision de mode de HM. Entre un tiers et la moitié de l’énergie : 38 à 47 %. Et c’est vrai sur toutes les séquences. C’est une cible stable.", 2),
              ("La suite : tester M4 sur une nouvelle séquence. Mesurer sur un deuxième ordinateur, avec un wattmètre. Et faire le test BD-rate.", 3)],
         clics=["Trois cartes : « 94–96 % », « −3,7 % », « 1,6–2,9 % ».", "La grande carte « À retenir : 38–47 % » (la décision de mode de HM).", "La bande « Suite »."],
         ecran="Après le clic 2, fais un silence de trois secondes : c’est le message à retenir.",
         qa=[("Pourquoi la décision de mode est-elle une cible stable ?", "Sa part dans HM est la même pour les quatre séquences (64 à 67 %). Partout, c’est elle qui coûte le plus."),
             ("Comment la réduire ?", "Nous ne l’avons pas testé. La carte la montre du doigt. La réduire, c’est le travail suivant."),
             ("Et la suite ?", "Tester M4 sur une nouvelle séquence et sur un deuxième ordinateur avec wattmètre, faire le BD-rate de k, et comprendre pourquoi le raffinement change selon la séquence.")]),

    dict(n=15, qui="E", titre="Merci. Questions ?",
         retenir="Merci. Le code, les données et l’article sont publics. Chaque nombre est recalculé par des tests.",
         image=None,
         passage="Touche Q : la fiche des questions-réponses s’ouvre par-dessus la diapositive.",
         say=[("Merci de votre attention. Nous sommes prêts pour vos questions.", None),
              ("Le code, les données et l’article sont publics. Chaque nombre du texte est recalculé par des tests.", None)],
         clics=[], ecran="Les quatre chiffres du bas sont des réponses toutes prêtes : 1008 compressions publiées, 415 tests, 21 lignes ajoutées dans HM, 4 séquences identifiées par une empreinte (SHA-256).",
         qa=[("Où trouver le code et les données ?", "Dans le dépôt GitHub : les 1008 compressions, les scripts et l’article."),
             ("Peut-on refaire tout ça ?", "Les mesures, oui. Mais nous n’avons pas refait la compilation de l’encodeur sur un ordinateur neuf."),
             ("C’est quoi les quatre empreintes SHA-256 ?", "Une empreinte est un code unique pour un fichier. Ici, elle prouve qu’on part des mêmes quatre séquences.")]),

    dict(n=16, qui="E", titre="Références citées dans l’exposé",
         retenir="Douze références. La 7 est connue par son titre seulement, la 9 par son résumé seulement.",
         image=None,
         passage="On ne la lit pas. On l’affiche seulement si on te demande une source.",
         say=[("À lire seulement si on te demande d’où vient une information.", None),
              ("Les références 3 à 5 accélèrent les patches. La 2 donne les temps de calcul. Les 6 et 7 sont les travaux proches sur l’énergie. Les 8 à 10 parlent du compteur RAPL. Les 11 et 12 décrivent les données et les logiciels.", None)],
         clics=[], ecran=None,
         qa=[("Pourquoi la référence 7 est connue par son titre seulement ?", "Nous n’avons pas pu lire l’article complet. Nous le disons plutôt que de faire comme si."),
             ("Où est la liste complète ?", "Dans l’article : vingt références.")]),
]

# ----------------------------------------------------------------------------------------------------------------------
# Annexe : les 13 questions de la fiche du diaporama (touche Q), avec qui répond en premier.
# La fiche du diaporama garde les réponses techniques ; ici, la version à dire, en français facile.
# ----------------------------------------------------------------------------------------------------------------------
REPARTITION = {1: "A", 2: "A", 3: "M", 4: "M", 5: "M", 6: "A", 7: "A", 8: "A", 9: "A", 10: "M", 11: "A", 12: "M", 13: "M"}

QR_FACILE = {
    1: ("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. Sur AMD, c’est un calcul du processeur, pas une vraie mesure. Donc on compare des pourcentages, jamais des joules d’un groupe à l’autre. La suite : un vrai wattmètre sur un deuxième ordinateur."),
    2: ("Pourquoi seulement quatre séquences ?", "Ce sont les scans standard de MPEG, de même taille. Avec quatre, on ne peut pas être sûr de tout : M4 doit être testé sur une cinquième."),
    3: ("M4 est-il valide ?", "Pas encore. Nous l’avons fait après avoir vu les résultats, donc ses erreurs sont trop belles. Il faut le tester sur une nouvelle séquence."),
    4: ("Pourquoi un seul thread ?", "Pour savoir quelle étape consomme quoi, sans mélange. De 1 à 6 threads, l’énergie baisse seulement de 2 à 6 %. Mais nous n’avons pas prouvé la répartition par étape avec plusieurs threads."),
    5: ("Le gain de k = 8 est-il réel ?", "Environ 3,7 % d’énergie, retrouvé dans deux groupes de mesures (3,76 % puis 3,74 %). Mais la marge d’erreur est large pour chaque séquence, et il manque le test BD-rate."),
    6: ("Que coûte la mesure ?", "3,4 % de temps et 3,9 % d’énergie en plus. Les fichiers compressés sont identiques. On ne sait pas si ce coût est partagé de façon égale entre les étapes."),
    7: ("Pourquoi l’énergie de HM est-elle estimée ?", "HM fait des millions de toutes petites actions. Lire le compteur à chaque fois le perturberait. On regarde toutes les 5 ms et on partage selon le temps."),
    8: ("Est-ce que ça marche sur d’autres processeurs ?", "Pas prouvé. La forme de la carte devrait se retrouver, pas les chiffres."),
    9: ("Le protocole était-il vraiment écrit avant ?", "Il est daté du 6 décembre, mais enregistré avec le code et les premiers résultats. Il n’y a pas de date officielle : c’est notre parole."),
    10: ("Et le modèle de votre cahier des charges ?", "Celui prévu à l’avance échoue. M4 est le modèle utile, réglé avec des mesures de la nouvelle séquence."),
    11: ("Peut-on refaire les mesures ?", "Oui. Le dépôt contient les 1008 compressions, l’outil de mesure (21 lignes dans HM) et les scripts. 415 tests réussissent, 7 sont sautés. Nous n’avons pas refait la compilation de l’encodeur sur un ordinateur neuf."),
    12: ("C’est quoi k et les QP ?", "k : le nombre de voisins regardés autour de chaque point (16 normalement). QP : le bouton de compression de HM. Plus il monte, plus le fichier est petit et moins l’image est belle."),
    13: ("C’est quoi la MAPE et le BD-rate ?", "MAPE : l’erreur moyenne d’une prédiction, en pourcentage. BD-rate : le fichier grossit-il quand on garde la même qualité ? Nous ne l’avons pas calculé pour k."),
}

# ----------------------------------------------------------------------------------------------------------------------
# Aide-mémoire : les six chiffres, puis tous les chiffres (groupe, nombre, ce que c'est, diapositives)
# ----------------------------------------------------------------------------------------------------------------------
SIX_CHIFFRES = [
    ("94 à 96 %", "de l’énergie vient de trois étapes"),
    ("38 à 47 %", "de l’énergie vient de la décision de mode de HM"),
    ("−3,7 %", "d’énergie si k passe de 16 à 8 (à confirmer)"),
    ("3,9 %", "d’énergie en plus à cause de nos sondes"),
    ("jusqu’à 23 %", "de changement des joules d’un groupe à l’autre"),
    ("1,6 à 2,9 %", "d’erreur pour M4 (fait après coup)"),
]

CHIFFRES = [
    ("LE PROTOCOLE", [
        ("4 · 1008 · 5", "séquences · compressions · groupes de mesures", "5"),
        ("120 s · 95 %", "pause entre deux compressions · confiance des résultats", "5"),
    ]),
    ("LA MESURE", [
        ("21 lignes", "ajoutées dans HM pour mesurer", "4"),
        ("+3,9 % · +3,4 %", "énergie · temps en plus à cause des sondes", "4 · 6"),
        ("31 sur 32 · 61 sur 64", "effets dans le même sens · vérifications qui tombent juste", "6"),
    ]),
    ("LES RÉSULTATS", [
        ("94 à 96 %", "de l’énergie : patches + HM forme + HM couleur", "7 · 14"),
        ("24–39 · 30–36 · 25–34 %", "part des patches · de HM forme · de HM couleur", "7"),
        ("9,8 W · 11,4 W", "puissance pendant les patches · pendant HM", "7"),
        ("53 % · la moitié", "patches : longdress (directions) · les trois autres (raffinement)", "8"),
        ("64–67 % · 38–47 %", "décision de mode : part de HM · part des dix étapes", "8 · 14"),
    ]),
    ("LES LEVIERS", [
        ("60–67 · 43–51 · 30–41 · 4–10 %", "effet sur l’énergie : QP couleur · QP forme · k · itérations", "9"),
        ("−3,7 % · +0,6 à 1,6 %", "k de 16 à 8 : énergie · taille du fichier", "9"),
        ("0,12 dB · 0,27 dB", "bougé maximal de la qualité (forme · couleur) quand k change", "9"),
        ("−7 à −16 % · −2 à −6 % · +5 à +12 %", "de 1 à 6 threads : temps · énergie · puissance", "10"),
    ]),
    ("LE MODÈLE", [
        ("25 %", "seuil d’erreur fixé à l’avance", "3 · 11"),
        ("36–41 % · 21 % · 17 %", "soldier : modèles simples · meilleur modèle · modèle naïf", "11"),
        ("× 8,5", "le raffinement varie jusqu’à 8,5 fois selon la séquence", "11"),
        ("1,6–2,9 %", "erreur de M4 (fait après coup)", "12 · 14"),
        ("8,6–9,9 % · 2,8–17,3 %", "M4 sans l’effet des réglages · sans les mesures de la séquence", "12"),
        ("2,3–3,5 %", "M4 avec peu de données", "12"),
    ]),
    ("LE DÉPÔT", [
        ("1008 · 415 · 7", "compressions publiées · tests qui réussissent · tests sautés", "15"),
    ]),
]
