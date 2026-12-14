"""Contenu du guide de présentation, en français facile : tout le texte est ici, rien dans le script qui fabrique le PDF.

Règles d'écriture : phrases courtes (une idée par phrase), mots de tous les jours, présent, « on » ;
le mot technique vient après le mot simple, avec une image pour s'en souvenir.
Les nombres sont ceux de l'article (paper/sections/body.fr.tex) et du diaporama ; les durées viennent de
presentation/interactive-src/notes.json (150 mots par minute).
Le guide suit les six points demandés par l'enseignant : problématique et hypothèse, état de l'art et baseline,
contribution et justification, protocole et reproductibilité, résultats et interprétation, conclusion et limites.
"""

TITRE = "Où va l’énergie dans V-PCC ?"
SOUS_TITRE = "Une carte de l’énergie et du temps de l’encodeur MPEG TMC2, par étape et par sous-étape"
DATE = "14 décembre 2026"

PERSONNES = {
    "A": {"nom": "Abdelaali ER-RAFIK", "court": "Abdelaali", "role": "diapos 1 à 9 : problème, état de l’art, contribution, données", "chapitres": "1 à 9", "classe": "a"},
    "M": {"nom": "Mohamed MOUSSAAIF", "court": "Mohamed", "role": "diapos 10 à 19 : reproductibilité, résultats, paramètres, conclusion et limites", "chapitres": "10 à 19", "classe": "m"},
    "E": {"nom": "Toute l’équipe", "court": "Toute l’équipe", "role": "", "chapitres": "", "classe": "e"},
}

NB_PRINCIPALES = 20   # diapositives de l'exposé (références comprises) ; les deux suivantes sont des diapositives de secours

PARTIES = {1: "INTRODUCTION", 2: "INTRODUCTION", 3: "POINT 1 · PROBLÉMATIQUE ET HYPOTHÈSE", 4: "POINT 2 · ÉTAT DE L’ART ET BASELINE", 5: "POINT 2 · ÉTAT DE L’ART ET BASELINE",
           6: "POINT 3 · CONTRIBUTION ET JUSTIFICATION", 7: "POINT 3 · CONTRIBUTION ET JUSTIFICATION", 8: "POINT 3 · CONTRIBUTION ET JUSTIFICATION",
           9: "POINT 4 · PROTOCOLE ET REPRODUCTIBILITÉ", 10: "POINT 4 · PROTOCOLE ET REPRODUCTIBILITÉ",
           11: "POINT 5 · RÉSULTATS ET INTERPRÉTATION", 12: "POINT 5 · RÉSULTATS ET INTERPRÉTATION", 13: "POINT 5 · RÉSULTATS ET INTERPRÉTATION",
           14: "POINT 5 · RÉSULTATS ET INTERPRÉTATION", 15: "POINT 5 · RÉSULTATS ET INTERPRÉTATION", 16: "POINT 5 · RÉSULTATS ET INTERPRÉTATION",
           17: "POINT 6 · CONCLUSION ET LIMITES", 18: "POINT 6 · CONCLUSION ET LIMITES", 19: "POINT 6 · CONCLUSION ET LIMITES",
           20: "RÉFÉRENCES", 21: "DIAPOSITIVE DE SECOURS", 22: "DIAPOSITIVE DE SECOURS"}

IDS = ["cover", "plan", "probleme", "etat", "baseline", "apports", "instrumentation", "validation", "materiel", "repro",
       "carte", "interieur", "protocole", "sensibilite", "compromis", "modele", "limites", "conclusion", "questions", "references", "annexe_threads", "annexe_m4"]

# Groupes du tableau « qui parle et quand » : (nom, qui, diapositives, durée demandée par l'enseignant)
GROUPES = [("Introduction", "A", [1, 2], "—"),
           ("1 · Problématique et hypothèse", "A", [3], "1 min"),
           ("2 · État de l’art et baseline", "A", [4, 5], "1 à 2 min"),
           ("3 · Contribution et justification", "A", [6, 7, 8], "2 à 3 min"),
           ("4 · Données et matériel", "A", [9], "2 à 3 min (point 4)"),
           ("4 · Conditions et reproductibilité", "M", [10], "suite du point 4"),
           ("5 · Résultats et interprétation", "M", [11, 12, 13, 14, 15, 16], "3 à 4 min"),
           ("6 · Conclusion et limites", "M", [17, 18, 19], "1 à 2 min")]

# ----------------------------------------------------------------------------------------------------------------------
# Règles, préparation, commandes
# ----------------------------------------------------------------------------------------------------------------------
REGLES = [
    "Ne lis pas la diapositive. Regarde-la une seconde, puis parle à la salle.",
    "Un clic, une idée. Clique, attends une seconde, puis parle.",
    "Dis le numéro de chaque point à voix haute. À la fin de la diapo 9, tu passes la parole à Mohamed.",
    "Dis toujours si un chiffre est mesuré, estimé ou calculé. L’enseignant l’a demandé. Rien n’est simulé.",
    "Fais deux silences : diapo 8 (la limite reste affichée) et diapo 18 (le dernier message).",
    "Réponds en vingt à trente secondes. Celui qui a présenté le point répond. Sinon : « Mohamed, veux-tu ajouter quelque chose ? »",
    "Tu ne sais pas ? Dis ce qu’on a mesuré et ce qu’on n’a pas mesuré. Touche Q : la fiche des réponses. Touche A : les diapos de secours.",
]

GAGNER_TEMPS = "Si tu as du retard : saute les barres hachurées (diapo 12) et la ligne des itérations (diapo 15)."

COMMANDES = [
    ("→  ·  Espace  ·  Entrée  ·  clic", "clic suivant, puis diapositive suivante"),
    ("←  ·  Retour arrière  ·  clic droit", "revenir d’un clic"),
    ("Page suivante / précédente", "pareil, pour une télécommande de présentation"),
    ("P", "vue du présentateur dans une deuxième fenêtre : tes notes, le chrono, la diapo suivante"),
    ("F", "plein écran"),
    ("B  ou  .", "écran noir (pour parler sans que la salle regarde l’écran)"),
    ("Q", "la fiche des questions-réponses, par-dessus la diapositive ; Échap pour la fermer"),
    ("A", "les deux diapos de secours (threads, M4) ; A de nouveau : retour à la diapo des questions"),
    ("N", "les notes sous la diapositive"),
    ("G", "aller à une diapositive (tape son numéro)"),
    ("T", "couper ou remettre les grands écrans de couleur"),
    ("Début  ·  Fin", "première diapositive · les références (diapo 20)"),
]

AVANT = [
    "Ouvre soutenance-interactive.html avec Chrome, Edge ou Firefox (clic droit, « Ouvrir avec »). Pas depuis un aperçu OneDrive.",
    "Appuie sur F (plein écran). Appuie sur P et autorise les fenêtres pop-up. Mets la vue du présentateur sur l’écran de l’ordinateur, et la présentation sur le projecteur.",
    "Passe les 20 diapos une fois avec la flèche droite (51 clics), puis les 2 diapos de secours avec la touche A (5 clics). Si quelque chose ne va pas, tu le vois avant la salle.",
    "Si l’animation saccade, recharge avec « ?lite » à la fin de l’adresse. Ce n’est pas grave : seul le décor change.",
    "Garde le fichier PowerPoint (soutenance.pptx) et le PDF (soutenance.pdf) sur une clé USB. C’est le plan B.",
]

ECRAN = [
    ("Diapo 4", "au clic 1, le schéma se dessine. Le carré de HM se coupe en petits carrés tout seul : c’est l’image de la « décision de mode »."),
    ("Diapo 7", "au clic 2, un petit point « lit le compteur » sur les dix étapes, l’une après l’autre."),
    ("Diapo 14", "version longue seulement (le diaporama interactif n’a plus cette diapo) : au clic 2, le curseur de k passe de 16 à 8 tout seul."),
    ("Diapo 15", "les lignes du tableau arrivent par deux. Vert : on gagne. Rouge : on perd. Gris : rien ne bouge."),
    ("Diapo 21", "clique sur 1, 2, 4 ou 6 threads : les trois chiffres changent, et les petits carrés (les travailleurs) s’allument."),
    ("Légendes", "diapos 11, 12, 16, 21 : un clic sur un nom de la légende montre seulement celui-là. Un deuxième clic remet tout."),
]

# ----------------------------------------------------------------------------------------------------------------------
# « Ta partie en 3 phrases », message, ce qu'on n'affirme pas, si tu perds le fil
# ----------------------------------------------------------------------------------------------------------------------
TROIS_PHRASES = {
    "A": ["On cherche où va l’énergie de V-PCC, étape par étape. On compare tout à l’outil de référence, TMC2, avec ses réglages par défaut.",
          "Notre apport : une carte de l’énergie, faite avec un compteur ajouté dans l’outil. On vérifie que la mesure est fiable.",
          "On a testé quatre séquences sur un seul portable AMD. On compare des pourcentages, jamais des joules d’un groupe à l’autre."],
    "M": ["1008 compressions, en cinq groupes, un réglage à la fois. Tout est public. Chaque résultat est mesuré, estimé ou calculé : rien n’est simulé.",
          "Trois étapes prennent 94 à 96 % de l’énergie ; la décision de mode de HM prend 38 à 47 %. k de 16 à 8 : −3,7 % d’énergie, à confirmer. Les QP échangent la qualité. Les threads gagnent du temps, pas de l’énergie.",
          "Le modèle prévu avant les mesures échoue. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup. On dit ce qu’on ne sait pas."],
}

MESSAGE = "Trois étapes consomment presque toute l’énergie. Dans HM, la décision de mode est la meilleure cible. Et nous disons clairement ce que nous ne savons pas."

NON_AFFIRME = [
    "Les joules exacts. Sur AMD, le compteur est un calcul du processeur (étudié sur Zen 2 ; notre portable est un Zen 3). Et les joules changent d’un groupe à l’autre.",
    "Que ça marche partout. Nous avons un seul portable, quatre séquences, une image par séquence, un seul thread.",
    "Que M4 est validé. Nous l’avons fait après avoir vu les résultats. Il faut le tester sur une nouvelle séquence.",
    "Que le gain de k = 8 reste vrai à qualité égale. Il manque un test, le BD-rate.",
]

PERDU = [
    "Dis la phrase « À retenir » de la diapo. Elle suffit pour rattraper l’exposé.",
    "Regarde le numéro du point, en haut de la diapo. Il dit où on en est dans les six points.",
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
    ("la référence", "baseline", "TMC2 avec ses réglages par défaut : on compare tout à lui"),
    ("un patch", "patch", "un morceau de la scène 3D mis à plat, comme un morceau de puzzle"),
    ("HM", "encodeur vidéo HEVC", "le programme qui compresse les vidéos. Ici, il compresse nos trois images"),
    ("le compteur d’énergie", "RAPL", "le compteur d’électricité du processeur"),
    ("une sonde", "probe", "une lecture du compteur, avant et après une étape"),
    ("mesuré · estimé · calculé", "mesuré · estimé · calculé", "lu sur le compteur · partagé selon le temps · obtenu par un calcul"),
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
]

# ----------------------------------------------------------------------------------------------------------------------
# Les diapositives
# say : liste de (phrase, numéro du clic qui la déclenche ou None)
# image : une image simple pour s'en souvenir (facultatif)
# ----------------------------------------------------------------------------------------------------------------------
SLIDES = [
    dict(n=1, qui="A", titre="Couverture",
         retenir="Notre question : où va l’énergie quand on compresse une scène 3D ? Six points, environ onze minutes.",
         image="Une scène 3D en points, c’est une personne faite de milliers de petits points colorés.",
         passage="« Voyons le plan. »",
         say=[('Bonjour à tous, et merci d’être là.', None),
              ('Notre question : quand un ordinateur compresse une scène 3D, où va l’énergie ?', None)],
         clics=["Les cartes des noms : les deux orateurs et l’encadrant (rien à dire ici)."],
         ecran=None,
         qa=[("Pourquoi l’énergie ?", "Pour savoir où économiser. Sans carte de l’énergie, on cherche au hasard."),
             ("C’est quoi V-PCC ?", "Une méthode officielle pour compresser les scènes 3D. Elle transforme la 3D en vidéos, puis compresse les vidéos."),
             ("Le nuage coloré, c’est votre donnée ?", "Non, c’est un dessin. Nos vraies données sont quatre séquences, quatre personnes scannées : longdress, loot, redandblack et soldier.")]),

    dict(n=2, qui="A", titre="Le plan : les six points demandés",
         retenir="Six points, dans l’ordre demandé. Moi : les points 1 à 3 et les données. Mohamed : la reproductibilité (fin du point 4), puis les points 5 et 6.",
         image=None,
         passage="« Premier point : le problème. »",
         say=[('Voici le plan : les six points demandés.', None),
              ('Un : le problème. Deux : l’état de l’art et la référence. Trois : notre contribution. Quatre : le protocole, d’abord les données et le matériel.', 1),
              ('Puis les réglages et les conditions des essais. Cinq : les résultats. Six : la conclusion et les limites.', 2)],
         clics=["Partie 1 : les points 1, 2 et 3.", "Partie 2 : les points 4, 5 et 6."],
         ecran=None,
         qa=[("Pourquoi cet ordre ?", "C’est l’ordre demandé : problème, état de l’art, contribution, protocole, résultats, conclusion."),
             ("Qui répond aux questions ?", "Celui qui a présenté le point. L’autre peut ajouter quelque chose.")]),

    dict(n=3, qui="A", titre="Problématique : où va l’énergie de V-PCC ?",
         retenir="Où va l’énergie de V-PCC, étape par étape ? Deux idées à tester : H1 et H2.",
         image="V-PCC est un tuyau : on met une scène 3D, il sort un petit fichier. On cherche où le tuyau consomme.",
         passage="« Deuxième point : ce qu’on sait déjà, et notre référence. »",
         say=[("Premier point : le problème.", None),
              ("Notre question : où va l’énergie de l’encodeur de référence de V-PCC, étape par étape ? Et peut-on la réduire, ou la prédire ?", 1),
              ("Nous avons deux idées avant de calculer. Idée 1, H1 : quelques étapes consomment presque tout, et ce sont toujours les mêmes, quelle que soit la séquence. Idée 2, H2 : on peut deviner l’énergie d’une nouvelle séquence. L’erreur serait de 25 % au maximum.", 2),
              ("Nos trois buts. Une carte de l’énergie. Les effets de quatre réglages et des threads. Un modèle de coût.", 3),
              ("Nos mesures : l’énergie en joules, le temps, la puissance en watts, la taille du fichier. Et deux qualités : celle de la forme, celle de la couleur.", 4)],
         clics=["La grande question.", "Les idées H1 et H2.", "Les trois objectifs.", "Les six mesures : énergie, temps, puissance, débit, qualité de la forme, qualité de la couleur."],
         ecran=None,
         qa=[("C’est quoi H1 et H2 ?", "Deux idées écrites avant de calculer. H1 : quelques étapes dominent. H2 : on prédit l’énergie à 25 % près."),
             ("C’est quoi le débit ?", "La taille du fichier compressé, en bits par point."),
             ("Pourquoi l’énergie, pas seulement le temps ?", "Parce que la puissance change d’une étape à l’autre. Le temps seul donne une image fausse.")]),

    dict(n=4, qui="A", titre="État de l’art : ce que l’on sait, ce qui manque",
         retenir="Les autres mesurent le temps. À notre connaissance, personne n’avait mesuré l’énergie de TMC2 étape par étape.",
         image="Comme un plan de ville où il manque une rue : on sait où sont les autres, pas celle-là.",
         passage="« Quelle est notre référence pour comparer ? »",
         say=[('Deuxième point : ce qu’on sait déjà.', None),
              ('V-PCC compresse une scène 3D en trois étapes. Un : on la découpe en morceaux plats, les patches. Deux : on en fait trois images. Trois : le logiciel HM compresse ces images.', 1),
              ('On sait déjà mesurer le temps. On sait aussi lire le compteur d’énergie, mais sur de petits bouts de code. Les autres travaux étudient un autre codec, G-PCC, ou du matériel spécial, une puce FPGA.', 2),
              ('Ce qui manque : l’énergie de cet outil, étape par étape. À notre connaissance, personne ne l’avait mesurée. Sans cette carte, on économise sans savoir où.', 3)],
         clics=["Le schéma de gauche à droite : scène 3D, patches, trois images, HM (le carré se coupe), fichier compressé.", "La carte « Ce que l’on sait » : trois lignes.", "La carte « Ce qui manque »."],
         ecran="Au clic 1, le schéma se dessine. Le carré de HM se coupe en petits carrés tout seul : c’est la « décision de mode ». Laisse-le tourner pendant que tu parles.",
         qa=[("C’est quoi un patch ?", "Un morceau de la scène 3D mis à plat, comme un morceau de puzzle."),
             ("C’est quoi HM ?", "Le programme qui compresse les vidéos. Ici, il compresse nos trois images."),
             ("Et les autres travaux ?", "Ils mesurent le temps, ou ils étudient d’autres codecs. À notre connaissance, aucun ne mesure l’énergie de cet outil étape par étape.")]),

    dict(n=5, qui="A", titre="Baseline : TMC2 et HM, réglages par défaut",
         retenir="Notre référence, c’est TMC2 avec HM, réglé par défaut. Tout est comparé à elle.",
         image="Comme la photo « avant » d’un régime : on compare toujours à elle.",
         passage="« Voyons ce que nous apportons. »",
         say=[("Notre référence, c’est l’outil lui-même : TMC2, avec le logiciel vidéo HM. Chaque image est compressée seule, avec une petite perte de qualité. Et un seul thread.", 1),
              ("Voici ses réglages par défaut. k vaut 16 : le nombre de voisins. Dix itérations. Deux boutons de qualité : 24 pour la forme, 32 pour la couleur.", 2),
              ("La règle : on compare toujours à cette référence. Même ordinateur, même programme, même groupe de mesures. Les essais sont dans un ordre mélangé, et on compare par paires. Jamais de joules comparés entre deux groupes.", 3)],
         clics=["Le codec de référence : TMC2 25.0, HM 16.20, all-intra, point de débit r3, un thread.", "Les quatre réglages par défaut : k 16, itérations 10, QP forme 24, QP couleur 32.",
                "La règle de comparaison : trois pastilles et la phrase « par rapport à cette baseline »."],
         ecran=None,
         qa=[("Pourquoi cette référence ?", "C’est l’encodeur officiel de MPEG pour V-PCC. C’est le point de départ de tout le monde."),
             ("Pourquoi 16 par défaut ?", "C’est la valeur de l’outil, sans explication écrite. Nous ne savons pas pourquoi."),
             ("C’est quoi r3 ?", "Un niveau de compression de la liste officielle de MPEG. C’est notre point de référence.")]),

    dict(n=6, qui="A", titre="Contribution : ce que nous apportons, et pourquoi",
         retenir="Quatre apports. Pour chacun, une raison.",
         image="Quatre outils : une carte, des leviers, une règle de comparaison, un modèle de prix.",
         passage="« Voyons d’abord comment on a ajouté la mesure. »",
         say=[("Troisième point : ce que nous apportons, et pourquoi.", None),
              ("Un : une carte de l’énergie par étape et sous-étape. Pourquoi : on ne peut pas économiser sans savoir où va l’énergie.", 1),
              ("Deux : les effets de quatre réglages et des threads. On regarde l’énergie, le temps, la taille du fichier et la qualité. Pourquoi : isoler l’effet de chaque levier.", 2),
              ("Trois : une règle de comparaison, par effets relatifs, deux à deux. Pourquoi : les joules changent d’un groupe à l’autre, jusqu’à 23 %.", 3),
              ("Quatre : un modèle de coût honnête, avec des tests écrits à l’avance. Pourquoi : voir si le nombre de points suffit à prédire l’énergie.", 4)],
         clics=["Apport 1 : la carte de l’énergie, avec sa raison.", "Apport 2 : les effets des leviers.", "Apport 3 : les effets relatifs, par paires.", "Apport 4 : le modèle de coût honnête."],
         ecran=None,
         qa=[("Qu’est-ce qui est nouveau ?", "La carte de l’énergie par étape : à notre connaissance, personne ne l’avait mesurée."),
             ("Vos sondes changent-elles le résultat ?", "Non : les fichiers compressés sont identiques. Elles ajoutent 3,9 % d’énergie."),
             ("C’est quoi un effet relatif ?", "Le changement en pourcentage quand on bouge un réglage, par rapport à la référence.")]),

    dict(n=7, qui="A", titre="Dix étapes mesurées par un compteur d’énergie",
         retenir="On lit le compteur d’énergie avant et après chaque étape. La différence, c’est l’énergie de l’étape.",
         image="Comme le compteur d’électricité de la maison : tu lis avant, tu lis après, et tu sais ce que la machine a consommé.",
         passage="« Peut-on se fier à cette mesure ? »",
         say=[('Notre modification : on ajoute des sondes d’énergie dans TMC2. Une sonde, c’est une lecture du compteur.', None),
              ('TMC2 fait dix étapes. Les trois en couleur sont les plus importantes.', 1),
              ('Avant et après chaque étape, on lit RAPL, le compteur d’énergie du processeur. La différence, c’est l’énergie de l’étape.', 2),
              ('Pour les patches, on mesure cinq parties directement. Pour HM, tout est mélangé. Alors on regarde toutes les 5 millisecondes ce qui travaille. Et on partage l’énergie selon le temps. Ce chiffre est estimé, pas mesuré.', 3),
              ('Les sondes coûtent peu : 3,9 % d’énergie en plus.', None)],
         clics=["Les dix étapes en deux rangées. Patches, HM forme et HM couleur sont en couleur.",
                "Les points de lecture (bleu, vert) s’allument étape par étape. Bulle : « énergie d’une étape = lecture 2 − lecture 1 ».",
                "Deux cartes : « Énergie » et « Sous-étapes » (pastille : sondes +3,9 %)."],
         ecran="Au clic 2, laisse le point parcourir les dix étapes (environ quatre secondes) avant de parler des sous-étapes.",
         qa=[("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. Sur AMD, c’est un calcul du processeur, pas une vraie mesure. Donc on compare des pourcentages, pas des joules."),
             ("Que coûte la mesure ?", "3,9 % d’énergie et 3,4 % de temps en plus. Les fichiers compressés restent identiques."),
             ("Pourquoi « estimé » pour HM ?", "HM fait des millions de toutes petites actions. Lire le compteur à chaque fois le perturberait. On regarde toutes les 5 ms et on partage selon le temps.")]),

    dict(n=8, qui="A", titre="Justification : peut-on se fier à la mesure ?",
         retenir="La mesure est fiable pour comparer. Mais on ne compare jamais des joules d’un groupe à l’autre.",
         image="Comme une balance qui n’est pas réglée pareil chaque jour : on compare les écarts du même jour, pas les kilos de jours différents.",
         passage="« Voyons maintenant les données et le matériel. »",
         say=[("Peut-on faire confiance à la mesure ? Trois preuves, et une limite.", None),
              ("Preuve 1 : nos sondes changent très peu. Elles ajoutent 3,9 % d’énergie et 3,4 % de temps. Les fichiers compressés restent identiques.", 1),
              ("Preuve 2 : on refait les essais dans un autre groupe. Dans 31 cas sur 32, le résultat va dans le même sens.", 2),
              ("Preuve 3 : on vérifie avec nos propres chiffres. Le calcul par sous-étape est juste 61 fois sur 64.", 3),
              ("La limite : avec le même programme, les joules changent d’un groupe à l’autre, jusqu’à 23 %. Donc jamais de joules comparés entre groupes. On compare des pourcentages.", 4)],
         clics=["Carte « +3,9 % » avec les barres de temps et d’énergie.", "Carte « 31 / 32 » : trente et un points pleins, un creux.",
                "Carte « 61 / 64 » : soixante et un points pleins, trois creux.", "Carte « Jamais » avec la jauge à 23 %."],
         ecran="Après le clic 4, fais un silence. La phrase « jamais de joules entre lots » reste affichée : laisse la salle la lire.",
         qa=[("Pourquoi les joules changent ?", "On ne sait pas exactement. La température et l’activité de l’ordinateur peuvent jouer. Sur AMD, le compteur est aussi un calcul."),
             ("C’est quoi une « cellule » ?", "Un cas précis : une séquence, un réglage, une valeur. On compare son effet dans deux groupes."),
             ("Peut-on refaire les mesures ?", "Oui. Le dépôt contient les 1008 compressions, les scripts et 415 tests qui réussissent (7 sont sautés).")]),

    dict(n=9, qui="A", titre="Données et matériel",
         retenir="Quatre séquences, un seul portable AMD, un compteur RAPL. Tout est noté.",
         image="Comme la fiche technique d’une expérience : les échantillons, l’appareil, le thermomètre.",
         passage="« Je passe la parole pour la reproductibilité des mesures. »",
         say=[('Quatrième point : le protocole et la reproductibilité. D’abord les données et le matériel.', None),
              ('Les données : quatre séquences MPEG, quatre personnes scannées en 3D. Chacune a entre 757 000 et 1,09 million de points. On prend une image de chaque personne, et on la compresse seule.', 1),
              ('Le matériel : un portable AMD Ryzen 5 5600H. Six cœurs, douze threads. Il tourne sous Fedora 44, avec 15 gigas de mémoire, sur secteur. Au repos, le processeur consomme environ 3,4 watts.', 2),
              ('Le capteur : RAPL, le compteur d’énergie du processeur, lu directement. Le logiciel : TMC2 et HM, avec un seul thread. Une empreinte, un code unique, prouve que le programme n’a pas changé.', 3),
              ('Un seul ordinateur : c’est une limite. On le dit. Je passe la parole pour la reproductibilité des mesures.', None)],
         clics=["Les quatre séquences, avec leur nombre de points (barres).", "La carte « Matériel » : processeur, cœurs, mémoire, système, alimentation, repos.", "La carte « Capteur et logiciel »."],
         ecran="Dans le HTML, après le clic 3, clique une fois de plus : un écran turquoise « Passage de parole » passe une seconde. Puis Mohamed commence.",
         qa=[("Pourquoi un seul ordinateur ?", "C’est celui qu’on avait. La forme de la carte devrait se retrouver ailleurs, pas les chiffres. Ce n’est pas prouvé."),
             ("Pourquoi quatre séquences ?", "Ce sont les scans standard de MPEG, de même taille. Avec quatre, on ne peut pas être sûr de tout."),
             ("C’est quoi une empreinte SHA-256 ?", "Un code unique pour un fichier. Il prouve qu’on part des mêmes données et du même programme.")]),

    dict(n=10, qui="M", titre="Protocole et reproductibilité",
         retenir="Ordre mélangé, 120 secondes de pause, 1008 compressions. Tout est public. Chaque résultat est mesuré, estimé ou calculé.",
         image="Comme une expérience de laboratoire : on mélange l’ordre, on laisse refroidir, on note tout. Trois étiquettes : mesuré = lu sur le compteur ; estimé = partagé selon le temps ; calculé = obtenu par un calcul.",
         passage="« Voyons maintenant les résultats. »",
         say=[('Merci. Avant de voir les résultats, voici comment nous avons organisé et documenté les essais.', None),
              ('Nous avons mélangé l’ordre des encodages et attendu 120 secondes entre deux essais. Les effets sont comparés par paires, avec des intervalles de confiance à 95 %. La correction de Holm s’applique aux comparaisons multiples. Chaque lot utilise le même binaire, identifié par son empreinte. Au total, 1008 encodages répartis en cinq lots indépendants.', 1),
              ('Le dépôt donne les mesures brutes, les scripts, les sondes de TMC2 et de HM et les empreintes. Nous n’avons pas rejoué la compilation depuis un clone propre. Sur les graphiques, l’énergie des étapes et des sous-étapes des patches est mesurée. Celle des sous-étapes de HM est estimée à partir du temps. Les effets relatifs et les erreurs de prédiction sont calculés.', 2)],
         clics=["Les cinq pastilles de conditions (ordre mélangé, pause de 120 s, effets par paires, marge à 95 % et Holm, même programme par groupe) et les barres des cinq groupes A à E (240, 216, 480, 48 et 24 compressions).",
                "Les cartes « Ce qui est public » (avec l’encadré « Compilation non rejouée ») et « Statut des résultats » : mesuré, estimé, calculé, aucun simulé."],
         ecran="Au clic 1, les barres des cinq groupes grandissent d’un coup : lis seulement le total, 1008. Les étiquettes MESURÉ (vert), ESTIMÉ (jaune) et CALCULÉ (bleu) reviennent sur les diapos de résultats : montre-les du doigt.",
         qa=[("Pourquoi 120 secondes de pause ?", "Pour que le processeur refroidisse. Sinon, la chaleur change l’énergie."),
             ("C’est quoi la correction de Holm ?", "Une règle qui évite de trouver un faux effet quand on fait beaucoup de comparaisons."),
             ("Peut-on tout refaire ?", "Les mesures, oui : les données brutes et les scripts sont publics. Nous n’avons pas refait la compilation de l’encodeur sur un ordinateur neuf.")]),

    dict(n=11, qui="M", titre="Trois étapes portent 94–96 % de l’énergie",
         retenir="Trois étapes consomment 94 à 96 % de l’énergie : les patches et les deux compressions HM.",
         image="Comme une facture d’électricité : trois appareils sur dix font presque toute la facture.",
         passage="« Regardons maintenant à l’intérieur de ces étapes. »",
         say=[('Cinquième point : les résultats. Voici la carte de l’énergie. Elle est mesurée.', None),
              ('Trois étapes prennent presque tout : 94 à 96 %. Les patches, de 24 à 39 %. HM pour la forme, de 30 à 36 %. HM pour la couleur, de 25 à 34 %. Les sept autres, moins de 6 % ensemble.', 1),
              ('À droite, le temps : même histoire. Notre idée 1 est confirmée.', 2),
              ('Un détail : l’ordinateur consomme plus pendant HM (11,4 watts) que pendant les patches (9,8 watts). Le temps seul donne une image fausse.', None)],
         clics=["Le panneau « Énergie par encodage » : barres empilées, quatre séquences, et la bulle « 3 premières : 94–96 % ».", "Le panneau « Temps par encodage » et l’étiquette MESURÉ en bas."],
         ecran="Clique sur « HM géométrie » dans la légende pour voir cette étape seule. Un deuxième clic remet tout.",
         qa=[("Pourquoi l’énergie, pas seulement le temps ?", "Parce que la puissance change : 9,8 W pour les patches, 11,4 W pour HM. Le temps surestime les patches d’environ 15 %."),
             ("Et les sept autres étapes ?", "Elles pèsent moins de 6 % ensemble. Ce n’est pas là qu’il faut économiser."),
             ("C’est quoi le groupe A ?", "Le premier groupe de mesures, mi-novembre : 240 compressions, 20 par séquence pour la référence.")]),

    dict(n=12, qui="M", titre="À l’intérieur : la décision de mode domine HM",
         retenir="Dans HM, la décision de mode prend presque les deux tiers de l’énergie. C’est la meilleure cible.",
         image="HM regarde chaque petit carré, essaie plusieurs façons de le dessiner, et garde la meilleure. Essayer beaucoup, ça coûte de l’énergie.",
         passage="« Voyons quels réglages nous avons testés. »",
         say=[('À l’intérieur des étapes. À gauche, les patches : mesurés.', None),
              ('Pour longdress, le plus gros travail est de deviner la direction de chaque point : 53 %. Pour les trois autres, c’est raffiner le découpage : environ la moitié. Cela dépend de la séquence.', 1),
              ('À droite, HM : estimé avec le temps. La décision de mode prend 64 à 67 % de l’énergie de HM.', 2),
              ('Sur les dix étapes, c’est 38 à 47 %, plus que toute la génération des patches. Voyons maintenant quels réglages nous avons testés dans ces étapes.', 3)],
         clics=["Graphique (a) : sous-étapes des patches, mesurées (barre = moyenne, un repère par séquence).",
                "Graphique (b) : sous-étapes de HM, estimées avec le temps.", "Colonnes du bas : décision de mode (vert) contre patches (bleu), pour chaque séquence."],
         ecran="Les barres hachurées sont très courtes (moins de 10 ms) : le chiffre est approximatif, mais la moyenne reste correcte. Tu peux ne pas en parler.",
         qa=[("C’est quoi la décision de mode ?", "Pour chaque petit carré, HM essaie plusieurs façons de le prédire et de le découper. Il garde la meilleure. Ce travail est long."),
             ("Pourquoi longdress est différent ?", "Chez lui, une étape coûte peu : le raffinement. Elle dépend de la séquence, pas seulement du nombre de points. On ne sait pas encore pourquoi."),
             ("Pourquoi « estimée » pour HM ?", "Le partage est un calcul selon le temps. Le total tombe toujours juste, mais on ne peut pas prouver que chaque part est exacte.")]),

    dict(n=13, qui="M", titre="Les quatre paramètres testés",
         retenir="Quatre réglages, un à la fois : k, les itérations, et les deux QP. Les trois autres gardent leur valeur de référence.",
         image="Comme quatre boutons sur un tableau de bord : on en tourne un seul à la fois, les autres restent à leur place.",
         passage="« Voyons ce que chaque réglage change. »",
         say=[('Voici les quatre réglages étudiés dans les étapes que nous venons de voir.', None),
              ('Dans les patches, k fixe le nombre de voisins utilisés pour estimer les normales. Les itérations disent combien de fois on revoit la segmentation.', 1),
              ('Dans HM, le QP de géométrie règle la quantification de la profondeur. Le QP d’attribut règle celle de la couleur.', 2),
              ('Pour chaque essai, on modifie un seul paramètre. Les trois autres gardent leur valeur de référence. Passons maintenant aux courbes d’énergie et de qualité.', 3)],
         clics=["Le tableau, lignes « Nombre de voisins k » et « Itérations de raffinement » (réglages des patches).",
                "Les lignes « QP de géométrie » et « QP d’attribut » (réglages de HM).",
                "Les valeurs de référence (16, 10, 24 et 32) et la phrase « Un paramètre varie à la fois »."],
         ecran="Dans le HTML, la diapo suivante (14) montre les courbes d’énergie et de qualité des quatre réglages, un clic par réglage. Elle n’est pas dans ce guide : ses notes sont dans la vue présentateur (touche P).",
         qa=[("C’est quoi k et les QP ?", "k : le nombre de voisins regardés autour de chaque point (16 normalement). QP : le bouton de compression de HM. Plus il monte, plus le fichier est petit et moins l’image est belle."),
             ("Pourquoi un seul réglage à la fois ?", "Pour voir l’effet de chacun, sans mélange."),
             ("Quelles sont les valeurs de référence ?", "Les réglages par défaut de TMC2 : k 16, 10 itérations, QP de la forme 24, QP de la couleur 32.")]),

    dict(n=14, qui="M", titre="Réduire k de 16 à 8 économise de l’énergie",
         retenir="Passer k de 16 à 8 économise 3,7 % d’énergie, sans changer la qualité de la forme. À confirmer.",
         image="k, c’est le nombre de voisins qu’on regarde autour d’un point, pour deviner dans quel sens il est tourné.",
         passage="« Voyons tous les compromis, dans un seul tableau. »",
         say=[('Les leviers, comparés à la référence.', None),
              ('Les deux boutons de qualité, les QP, changent l’énergie de 43 à 67 %, mais aussi la qualité. Pour k, l’énergie change de 30 à 41 %. Pour les itérations, seulement 4 à 10 %.', 1),
              ('Mais avec k, la qualité ne bouge presque pas. Je passe k de 16 à 8. Résultat : 3,7 % d’énergie en moins, pour 1 % de fichier en plus.', 2),
              ('Attention : c’est clair pour deux séquences sur quatre, et il manque le test BD-rate.', 3)],
         clics=["Le graphique : QP couleur, QP forme, voisins k, itérations (barres et étendue).",
                "L’explorateur « énergie selon k » : la courbe et le curseur, qui glisse de 16 à 8.", "L’encadré jaune : « À confirmer… BD-rate non réalisé »."],
         ecran="Au clic 2, le curseur se déplace tout seul de 16 à 8. Attends qu’il s’arrête, puis lis le −3,7 %. Tu peux le bouger à la main pour une autre valeur. Dans le HTML, l’encadré jaune dit : « L’IC à 95 % exclut zéro sur 2 séquences sur 4. Comparaison à QP fixé. »",
         qa=[("C’est quoi k et les QP ?", "k : le nombre de voisins regardés autour de chaque point (16 normalement). QP : le bouton de compression de HM. Plus il monte, plus le fichier est petit et moins l’image est belle."),
             ("Le gain de k = 8 est-il réel ?", "Oui, environ 3,7 %, retrouvé dans deux groupes de mesures (3,76 % puis 3,74 %). Mais la marge d’erreur est large pour chaque séquence, et il manque le BD-rate."),
             ("Pourquoi 16 par défaut ?", "C’est le choix de l’outil, sans explication écrite. Nous ne savons pas pourquoi.")]),

    dict(n=15, qui="M", titre="Compromis : énergie, temps, débit, qualité",
         retenir="k est le seul levier presque gratuit. Les QP échangent la qualité. Les threads gagnent du temps, pas de l’énergie.",
         image="Comme un tableau de bord : vert = on gagne, rouge = on perd, gris = ça ne bouge pas.",
         passage="« Peut-on prédire le coût ? »",
         say=[('Voici les compromis, par rapport à la référence. Vert : on gagne. Rouge : on perd.', None),
              ('k de 16 à 8 : 3,7 % d’énergie en moins, 5,9 % de temps en moins. Le fichier grossit de 1 %. La qualité bouge très peu. Les itérations : rien à gagner.', 1),
              ('Les QP échangent. Le QP de la forme à 32 : 5 % d’énergie et 13 % de fichier en moins, mais 3,2 décibels perdus. Celui de la couleur à 42 : fichier divisé par deux, mais 4,6 décibels perdus.', 2),
              ('Six threads : 13 % de temps en moins, 4 % d’énergie en moins.', 3)],
         clics=["Deux lignes : k de 16 à 8 et itérations de 10 à 5.", "Deux lignes : QP de la forme et QP de la couleur.", "La ligne « 6 threads », la note sur la puissance et le message en bas."],
         ecran="Lis les couleurs, pas tous les chiffres : vert = bon, rouge = mauvais, gris = pas d’effet. Si tu manques de temps, dis seulement la ligne k. Dans le HTML, il n’y a pas de ligne « 6 threads » (elle est dans la diapo de secours) : au clic 3, dis seulement « On retient le gain d’énergie avec k, pour de très faibles écarts de PSNR. »",
         qa=[("Pourquoi la qualité reste à 0,0 dB pour k ?", "Elle bouge de moins de 0,01 dB pour k de 16 à 8. Sur toute la plage de k, d’au plus 0,12 dB pour la forme et 0,27 dB pour la couleur."),
             ("Les QP, ça vaut le coup ?", "Ça dépend de la qualité qu’on accepte. Ils échangent la qualité contre le fichier et l’énergie. Nous ne disons pas quel QP choisir."),
             ("Pourquoi la puissance monte avec les threads ?", "Plus de cœurs travaillent en même temps : plus de watts, pendant moins longtemps.")]),

    dict(n=16, qui="M", titre="Le modèle prévu échoue ; M4 est conçu après coup",
         retenir="Le modèle prévu avant les mesures échoue. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup.",
         image="Comme prédire une facture d’électricité avec le seul nombre de pièces : ça ne marche pas si les habitants sont différents.",
         passage="« Voyons ce que l’étude permet, et ne permet pas. »",
         say=[('Peut-on prédire le coût ? Ces erreurs sont calculées sans voir la séquence testée.', None),
              ('Voici l’erreur de cinq modèles, avec notre seuil de 25 %. Sur soldier, les modèles linéaires se trompent de 36 à 41 %. Le meilleur, de 21 %, est pire que le modèle naïf : 17 %. M4, hachuré, est sous 3 %.', 1),
              ('Quatre tests fixés à l’avance : trois échecs, un seul réussi.', 2),
              ('Pourquoi ? Le raffinement change jusqu’à 8,5 fois d’une séquence à l’autre. Donc le nombre de points ne suffit pas : l’idée 2 est rejetée. M4 est fait après coup. Les erreurs présentées concernent les quatre séquences de l’étude.', 3)],
         clics=["Le graphique : erreur des modèles M0 à M4 pour chaque séquence, avec le seuil de 25 %. M4 est hachuré. Étiquette CALCULÉ.", "Les quatre tests C1 à C4 : trois croix rouges, une coche verte.",
                "La carte « Pourquoi » avec le facteur 8,5, et l’encadré jaune sur M4."],
         ecran="Touche A pour ouvrir la diapo de secours sur M4 (ses variantes et l’explorateur) si on te pose la question.",
         qa=[("Et le modèle de votre cahier des charges ?", "Celui prévu à l’avance échoue. Le modèle utile est M4, réglé avec des mesures de la nouvelle séquence."),
             ("Le protocole était-il écrit avant ?", "Oui, daté du 6 décembre et enregistré avec le code et les premiers résultats. Mais il n’y a pas de date officielle : c’est notre parole."),
             ("M4 est-il valide ?", "Pas encore confirmé. Il faut le tester sur une séquence que nous n’avons pas utilisée.")]),

    dict(n=17, qui="M", titre="Limites : ce que l’étude permet, et ne permet pas",
         retenir="On affirme la carte, la mesure et les sondes. On n’affirme pas les joules exacts, ni M4, ni que ça marche partout.",
         image="Une étude honnête dit aussi ce qu’elle ne sait pas.",
         passage="« Si on ne retient qu’une chose, c’est ceci. »",
         say=[('Sixième point : conclusion et limites. D’abord les limites.', None),
              ('Nous affirmons trois choses. Trois étapes consomment presque tout, sur les quatre séquences. La mesure se répète. Les sondes coûtent peu.', 1),
              ('Nous n’affirmons pas quatre choses. Un : les joules exacts. Sur AMD, le compteur est un calcul : étudié sur Zen 2, et notre portable est un Zen 3. Deux : que ça marche partout. Trois : que M4 est validé. Quatre : que k = 8 reste vrai à qualité égale.', 2)],
         clics=["Carte « Nous affirmons » : quatre coches vertes.", "Carte « Nous n’affirmons pas » : quatre points d’exclamation jaunes."],
         ecran="La 4e coche (le nombre de points ne prédit pas le coût) a déjà été dite à la diapo 16 : montre-la du doigt, sans la redire.",
         qa=[("Est-ce que ça marche sur d’autres processeurs ?", "Pas prouvé. La forme de la carte devrait se retrouver, pas les chiffres."),
             ("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. D’où les pourcentages. La suite : un deuxième ordinateur avec un vrai wattmètre."),
             ("Que feriez-vous avec plus de temps ?", "Tester M4 sur une cinquième séquence, mesurer avec un wattmètre sur un deuxième ordinateur, faire le test BD-rate pour k, et chercher d’autres paramètres liés à la décision de mode de HM.")]),

    dict(n=18, qui="M", titre="Trois étapes portent l’énergie ; la décision de mode de HM est une cible stable",
         retenir="Si tu ne retiens qu’une chose : la décision de mode de HM : entre un tiers et la moitié de l’énergie (38 à 47 %).",
         image="Une cible stable : même si la séquence change, c’est toujours la même étape qui coûte le plus.",
         passage="« Merci de votre attention. Nous sommes prêts pour vos questions. »",
         say=[('Voici notre réponse. Trois étapes prennent 94 à 96 % de l’énergie.', 1),
              ('Passer k de 16 à 8 économise 3,7 % d’énergie à QP fixé. M4 se trompe de 1,6 à 2,9 %, mais il est fait après coup.', None),
              ('Si vous ne retenez qu’une chose, c’est ceci : la décision de mode de HM. Elle prend entre un tiers et la moitié de l’énergie, 38 à 47 %. C’est une cible stable.', 2),
              ('La suite : tester M4 sur une nouvelle séquence, et mesurer sur un deuxième ordinateur avec un wattmètre. Nous voulons aussi chercher d’autres paramètres liés à la décision de mode de HM.', 3)],
         clics=["Trois cartes : « 94–96 % », « −3,7 % », « 1,6–2,9 % ».", "La grande carte « À retenir : 38–47 % » (la décision de mode de HM).", "La bande « Suite »."],
         ecran="Après le clic 2, fais un silence de trois secondes : c’est le message à retenir.",
         qa=[("Pourquoi la décision de mode est-elle une cible stable ?", "Sa part dans HM est la même pour les quatre séquences (64 à 67 %). Partout, c’est elle qui coûte le plus."),
             ("Comment la réduire ?", "Nous ne l’avons pas testé. La carte la montre du doigt. La réduire, c’est le travail suivant : nous voulons chercher d’autres paramètres liés à la décision de mode de HM."),
             ("Et la suite ?", "Tester M4 sur une nouvelle séquence et sur un deuxième ordinateur avec wattmètre, faire le BD-rate de k, chercher d’autres paramètres liés à la décision de mode de HM, et comprendre pourquoi le raffinement change selon la séquence.")]),

    dict(n=19, qui="E", titre="Merci. Questions ?",
         retenir="Merci. Le code, les données et l’article sont publics. Chaque nombre est recalculé par des tests.",
         image=None,
         passage="Touche Q : la fiche des questions-réponses. Touche A : les diapos de secours.",
         say=[("Merci de votre attention. Nous sommes prêts pour vos questions.", None),
              ("Le code, les données et l’article sont publics. Chaque nombre du texte est recalculé par des tests.", None)],
         clics=[], ecran="Les trois chiffres du bas sont des réponses toutes prêtes : 1008 compressions publiées, 21 lignes ajoutées dans HM, 4 séquences identifiées par une empreinte (SHA-256).",
         qa=[("Où trouver le code et les données ?", "Dans le dépôt GitHub : les 1008 compressions, les scripts et l’article."),
             ("Peut-on refaire tout ça ?", "Les mesures, oui. Mais nous n’avons pas refait la compilation de l’encodeur sur un ordinateur neuf."),
             ("C’est quoi les quatre empreintes SHA-256 ?", "Une empreinte est un code unique pour un fichier. Ici, elle prouve qu’on part des mêmes quatre séquences.")]),

    dict(n=20, qui="E", titre="Références citées dans l’exposé",
         retenir="Douze références. La 7 est connue par son titre seulement, la 9 par son résumé seulement.",
         image=None,
         passage="On ne la lit pas. On l’affiche seulement si on te demande une source.",
         say=[("À lire seulement si on te demande d’où vient une information.", None),
              ("Les références 3 à 5 accélèrent les patches. La 2 donne les temps de calcul. Les 6 et 7 sont les travaux proches sur l’énergie. Les 8 à 10 parlent du compteur RAPL. Les 11 et 12 décrivent les données et les logiciels.", None)],
         clics=[], ecran=None,
         qa=[("Pourquoi la référence 7 est connue par son titre seulement ?", "Nous n’avons pas pu lire l’article complet. Nous le disons plutôt que de faire comme si."),
             ("Où est la liste complète ?", "Dans l’article : vingt références.")]),

    dict(n=21, qui="E", titre="Diapo de secours : les threads réduisent le temps, pas l’énergie",
         retenir="Avec plus de threads, on gagne du temps (7 à 16 %), mais peu d’énergie (2 à 6 %).",
         image="Six ouvriers finissent plus vite, mais ensemble ils consomment plus d’électricité en même temps.",
         passage="Touche A : retour à la diapo des questions.",
         say=[("À montrer si on parle des threads. Jusqu’ici, tout est mesuré avec un seul thread. Un thread, c’est un travailleur du processeur.", None),
              ("Nous avons testé 1, 2, 4 et 6 threads : 48 compressions. De 1 à 6 threads, le temps baisse de 7 à 16 %. Mais l’énergie baisse seulement de 2 à 6 %. Pourquoi ? Parce que plus de travailleurs, ça consomme plus de watts en même temps.", 1),
              ("Voici les trois chiffres pour 6 threads. Les barres d’erreur sont grandes : pour soldier, le gain d’énergie pourrait être zéro.", 2),
              ("Conclusion : les threads font gagner du temps, pas vraiment de l’énergie.", None)],
         clics=["Les trois graphiques : temps, énergie, puissance, selon 1, 2, 4 et 6 threads.", "Le sélecteur de threads (avec les petits carrés) et les trois chiffres."],
         ecran="Clique sur 2, puis sur 6 : les trois chiffres et les petits carrés changent. Clique sur un nom de séquence dans la légende pour la suivre seule.",
         qa=[("Pourquoi un seul thread dans les mesures ?", "Pour savoir quelle étape consomme quoi, sans mélange. Avec plusieurs threads, nous n’avons pas prouvé la répartition par étape."),
             ("Pourquoi la puissance monte ?", "Plus de cœurs travaillent en même temps : le processeur consomme plus de watts, même si ça dure moins longtemps."),
             ("C’est quoi la loi d’Amdahl ?", "Une partie du travail ne peut pas se partager. Elle limite le gain. Ici, seulement environ 8 % (longdress) à 20 % (soldier) du travail se partage.")]),

    dict(n=22, qui="E", titre="Diapo de secours : M4 calibré, 1,6–2,9 %, mais a posteriori",
         retenir="M4 se trompe de 1,6 à 2,9 % seulement. Mais on l’a inventé après avoir vu les résultats.",
         image="Comme corriger un examen en connaissant déjà les réponses : le score est trop beau tant qu’un nouvel examen ne le confirme pas.",
         passage="Touche A : retour à la diapo des questions.",
         say=[("À montrer si on parle de M4. Nous l’avons créé après avoir vu les données, et nous le disons clairement.", None),
              ("Comment marche M4 ? On mesure quatre fois la nouvelle séquence, et on prend la moyenne. Puis on corrige avec l’effet moyen de chaque réglage, appris sur les autres séquences. L’erreur : 1,6 à 2,9 %. Sans l’effet des réglages, 8,6 à 9,9 %. Sans partir des mesures de la séquence, 2,8 à 17,3 %. Les deux ingrédients servent.", 1),
              ("À droite, l’explorateur. La ligne noire, c’est la mesure. La ligne violette en pointillés, c’est la prédiction. Elles sont presque collées.", 2),
              ("Mais attention : ces erreurs sont trop belles tant qu’on n’a pas testé M4 sur une nouvelle séquence. Nous n’en avons pas. Bonne nouvelle : M4 reste bon avec peu de données, 2,3 à 3,5 %.", 3)],
         clics=["Le graphique : M4 complet, sans l’effet des réglages, sans partir des mesures de la séquence.", "L’explorateur : les points apparaissent un à un (mesure contre prédiction).",
                "Les deux encadrés : « A posteriori » (jaune) et « Robuste : 2,3–3,2 % ; 2,6–3,5 % »."],
         ecran="Pour répondre sur un réglage précis, choisis la séquence et le réglage dans l’explorateur : tu lis la mesure, la prédiction et l’erreur.",
         qa=[("M4 est-il valide ?", "Pas encore confirmé. Il faut le tester sur une séquence que nous n’avons pas utilisée."),
             ("C’est quoi une ablation ?", "On enlève un ingrédient à la fois pour voir s’il sert. Sans l’effet des réglages : 8,6 à 9,9 % d’erreur. Sans les mesures de la séquence : 2,8 à 17,3 %."),
             ("Pourquoi quatre mesures de référence ?", "C’est ce qu’il faut pour régler M4 sur une nouvelle séquence. On prend leur moyenne.")]),
]

# ----------------------------------------------------------------------------------------------------------------------
# Annexe : les 16 questions de la fiche du diaporama (touche Q), avec qui répond en premier.
# La fiche du diaporama garde les réponses techniques ; ici, la version à dire, en français facile.
# ----------------------------------------------------------------------------------------------------------------------
REPARTITION = {1: "A", 2: "A", 3: "M", 4: "M", 5: "M", 6: "A", 7: "A", 8: "A", 9: "M", 10: "M", 11: "M", 12: "A", 13: "M", 14: "A", 15: "A", 16: "M"}

QR_FACILE = {
    1: ("Pourquoi RAPL, s’il n’est pas parfait sur AMD ?", "C’est le seul compteur sans matériel en plus. Sur AMD, c’est un calcul du processeur, pas une vraie mesure (étudié sur Zen 2 ; notre portable est un Zen 3, peut-être pareil). Donc on compare des pourcentages, jamais des joules d’un groupe à l’autre."),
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
    14: ("Quelle est votre baseline ?", "TMC2 version 25.0 avec HM 16.20, une image seule, avec perte, réglée par défaut : k 16, 10 itérations, QP 24 pour la forme, 32 pour la couleur, un seul thread. Chaque effet est une variation par rapport à elle."),
    15: ("Sur quel matériel avez-vous mesuré ?", "Un portable AMD Ryzen 5 5600H (Zen 3, 6 cœurs, 12 threads), sous Fedora 44, 15 gigas de mémoire, sur secteur. Capteur : RAPL, lu directement. Un seul ordinateur : c’est une limite."),
    16: ("Qu’est-ce qui est mesuré, estimé ou calculé ?", "Mesuré : l’énergie et le temps par étape, les sous-étapes des patches, les effets des réglages, les threads, le coût des sondes. Estimé : l’énergie des sous-étapes de HM. Calculé : les effets relatifs, les marges d’erreur, les erreurs des modèles. Rien n’est simulé."),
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
    ("LE PROBLÈME ET LA RÉFÉRENCE", [
        ("25 %", "seuil d’erreur de l’idée H2, fixé à l’avance", "3 · 16"),
        ("16 · 10 · 24 · 32", "référence : k · itérations · QP de la forme · QP de la couleur", "5"),
    ]),
    ("LA MESURE ET LE PROTOCOLE", [
        ("21 lignes", "ajoutées dans HM pour mesurer", "7 · 11"),
        ("+3,9 % · +3,4 %", "énergie · temps en plus à cause des sondes", "7 · 8"),
        ("31 sur 32 · 61 sur 64", "effets dans le même sens · vérifications qui tombent juste", "8"),
        ("757 000 à 1,09 million", "points par séquence (4 séquences) · portable AMD Zen 3, 6 cœurs, 12 threads", "9"),
        ("1008 · 5 · 120 s · 95 %", "compressions · groupes · pause · confiance des résultats", "10"),
        ("415 · 7", "tests qui réussissent · tests sautés", "11 · 19"),
    ]),
    ("LES RÉSULTATS", [
        ("94 à 96 %", "de l’énergie : patches + HM forme + HM couleur", "12 · 18"),
        ("24–39 · 30–36 · 25–34 %", "part des patches · de HM forme · de HM couleur", "12"),
        ("9,8 W · 11,4 W", "puissance pendant les patches · pendant HM", "12"),
        ("53 % · la moitié", "patches : longdress (directions) · les trois autres (raffinement)", "13"),
        ("64–67 % · 38–47 %", "décision de mode : part de HM · part des dix étapes", "13 · 18"),
        ("60–67 · 43–51 · 30–41 · 4–10 %", "effet sur l’énergie : QP couleur · QP forme · k · itérations", "14"),
        ("−3,7 % · +0,6 à 1,6 %", "k de 16 à 8 : énergie · taille du fichier", "14 · 15"),
        ("0,12 dB · 0,27 dB", "bougé maximal de la qualité (forme · couleur) quand k change", "14 · 15"),
    ]),
    ("LES COMPROMIS (15)", [
        ("−4,9 % · −5,1 % · −12,7 %", "QP de la forme 24 → 32 : énergie · temps · fichier (qualité −3,2 dB)", "15"),
        ("−3,2 % · −2,6 % · −48,5 %", "QP de la couleur 32 → 42 : énergie · temps · fichier (qualité −4,6 dB)", "15"),
        ("−4,4 % · −13,0 %", "6 threads : énergie · temps (puissance +5 à +12 %)", "15 · 21"),
    ]),
    ("LE MODÈLE", [
        ("36–41 % · 21 % · 17 %", "soldier : modèles simples · meilleur modèle · modèle naïf", "16"),
        ("× 8,5", "le raffinement varie jusqu’à 8,5 fois selon la séquence", "16"),
        ("1,6–2,9 %", "erreur de M4 (fait après coup)", "16 · 18 · 22"),
        ("8,6–9,9 % · 2,8–17,3 %", "M4 sans l’effet des réglages · sans les mesures de la séquence", "22"),
        ("2,3–3,5 %", "M4 avec peu de données", "22"),
    ]),
]
