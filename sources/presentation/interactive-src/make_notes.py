"""Écrit notes.json : le texte dit à voix haute, la durée visée, l'orateur et la fiche de questions-réponses.

Source unique des notes : lue par la présentation HTML (vue présentateur, touche P), par le générateur du PowerPoint et par le guide.
Structure : les six points demandés par l'enseignant (problématique, état de l'art et baseline, contribution, protocole, résultats, conclusion).

    python make_notes.py
"""
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
# Le texte dit à voix haute est écrit UNE SEULE FOIS, en français facile, dans le guide : on le relit ici (une seule version à apprendre).
sys.path.insert(0, str(ICI.parents[1] / "guide"))
import guide_content as G
WPM = 150  # mots par minute : estimation, à remplacer par un chronométrage

# Version TECHNIQUE du texte (vocabulaire de l'article). Gardée pour mémoire, NON utilisée : le texte dit est celui du guide (français facile).
TEXTES_TECHNIQUES = [
    ("cover", "Abdelaali", "Bonjour. Notre projet pose une question : où va l’énergie dans l’encodeur de référence de MPEG pour les nuages de points ? L’exposé suit les six points demandés. Je présente le début ; Mohamed présente la fin."),
    ("plan", "Abdelaali", "Voici le plan, qui suit les six points demandés : problématique, état de l’art et baseline, contribution, protocole, résultats, conclusion et limites. Je présente jusqu’aux données du protocole ; Mohamed continue avec les paramètres, les résultats et la conclusion."),
    ("probleme", "Abdelaali", "Premier point : la problématique. V-PCC compresse un nuage de points 3D, c’est-à-dire des milliers de points colorés ; son encodeur de référence, TMC2, consomme de l’énergie. Notre question : où va cette énergie, étape par étape, et peut-on la réduire ou la prédire ? Deux hypothèses, écrites avant tout calcul. H1 : quelques étapes dominent, les mêmes pour tout contenu. H2 : on prédit l’énergie d’une séquence jamais vue à 25 % près. Elles sont rejetables : si les données les contredisent, nous le dirons clairement. Trois objectifs : une carte de l’énergie, les effets de quatre paramètres et des threads, un modèle de coût. Nos métriques : énergie en joules, temps, puissance, débit, c’est-à-dire la taille du fichier, et PSNR de géométrie et de couleur."),
    ("etat", "Abdelaali", "Deuxième point : l’état de l’art. V-PCC projette le nuage en patches 2D, les range dans trois images, géométrie, attributs et occupation, puis un encodeur vidéo, HM, les compresse. On connaît le temps d’exécution, complet ou par outil, et le compteur RAPL sur de courts segments de code ; les travaux voisins portent sur G-PCC, l’autre codec MPEG, ou sur du matériel dédié. Ce qui manque : à notre connaissance, personne n’avait mesuré l’énergie de TMC2 étape par étape. Sans cette carte, on optimise à l’aveugle."),
    ("baseline", "Abdelaali", "Notre baseline est l’outil lui-même : TMC2 version 25.0 avec HM 16.20, en all-intra avec perte, au point de débit r3, un seul thread, à ses réglages par défaut : 16 voisins, 10 itérations, QP de géométrie 24, QP d’attribut 32. Chaque effet est une variation par rapport à cette baseline, sur la même machine, dans le même lot, par paires. Nous ne changeons qu’un paramètre à la fois. Jamais de joules comparés entre lots."),
    ("apports", "Abdelaali", "Troisième point : notre contribution, et pourquoi. Un : une carte de l’énergie par étape et sous-étape, grâce à des sondes RAPL dans TMC2 et HM ; on ne peut pas optimiser sans savoir où va l’énergie. Deux : les effets de quatre paramètres et des threads sur l’énergie, le temps, le débit et la qualité ; pour isoler chaque levier. Trois : des effets relatifs, par paires ; car les joules absolus dérivent jusqu’à 23 % d’un lot à l’autre. Quatre : un modèle de coût aux critères fixés à l’avance ; pour tester si le nombre de points suffit. Nos modifications ne changent pas les flux binaires."),
    ("instrumentation", "Abdelaali", "Voici la modification. TMC2 fait dix étapes, chacune encadrée par deux lectures de RAPL, le compteur d’énergie du processeur : la différence est l’énergie de l’étape. Dans les patches, cinq sous-étapes sont mesurées directement. Dans HM, elles sont trop courtes et imbriquées : un thread échantillonne toutes les 5 millisecondes et répartit l’énergie selon le temps ; elle est donc estimée, pas mesurée. La modification de HM fait 21 lignes. Le lot E compare sondes inactives et actives, pour mesurer leur coût."),
    ("validation", "Abdelaali", "Justification : peut-on se fier à cette mesure ? Trois preuves, et une limite. Les sondes ajoutent 3,9 % d’énergie et 3,4 % de temps, sur 24 encodages appariés, et les flux binaires sont identiques : elles ne changent pas ce que l’encodeur produit. Les effets se répliquent entre les lots A et C : 31 cellules sur 32 ont le même signe. La validation interne, sur le lot B, tombe juste dans 61 cas sur 64. Limite : les joules absolus dérivent d’un lot à l’autre, jusqu’à 23 %. C’est pourquoi nous ne comparons que des effets relatifs."),
    ("materiel", "Abdelaali", "Quatrième point : protocole et reproductibilité. Les données : quatre séquences MPEG 8i, longdress, loot, redandblack et soldier, de 757 000 à 1,09 million de points, une trame chacune, en all-intra avec perte. Le matériel : un portable AMD Ryzen 5 5600H, Zen 3, 6 cœurs et 12 threads, sous Fedora 44, 15 gibioctets de mémoire, sur secteur ; au repos, le package consomme environ 3,4 watts. Le capteur : RAPL, lu directement ; il mesure le package du processeur, pas la prise murale. Le logiciel : TMC2 25.0 et HM 16.20, un seul thread, identifiés par SHA-256. Un seul ordinateur : une limite que nous assumons. Mohamed continue avec les paramètres et les conditions."),
    ("protocole", "Mohamed", "Merci Abdelaali. Les paramètres : quatre, balayés un à la fois autour de la baseline. k de 5 à 64, les itérations de 1 à 50, le QP de géométrie de moins 12 à 38, le QP d’attribut de moins 12 à 48. Les métriques sont celles du premier point : énergie lue par RAPL, temps, puissance, débit, PSNR de géométrie et de couleur. Les conditions : cinq lots indépendants, 1008 encodages ; dans chaque lot, un ordre mélangé avec graine enregistrée, 120 secondes de pause, des effets par paires, des intervalles de confiance à 95 % et la correction de Holm. Les lots D et E mesurent les threads et le coût des sondes."),
    ("repro", "Mohamed", "Reproductibilité, et statut de chaque résultat. Le dépôt contient les 1008 encodages bruts, le patch de TMC2, les scripts et 415 tests ; les nuages et le code amont ne sont pas redistribués, et nous n’avons pas rejoué la compilation depuis un clone propre. Nous distinguons : mesuré, comme l’énergie par étape ; estimé, comme les sous-étapes de HM ; calculé, comme les erreurs des modèles. Chaque résultat porte son étiquette. Rien n’est simulé."),
    ("carte", "Mohamed", "Cinquième point : les résultats. Voici la carte de l’énergie, mesurée, à la baseline. Trois étapes portent 94 à 96 % de l’énergie des dix étapes : la génération des patches, de 24 à 39 % ; l’encodage HM de la géométrie, de 30 à 36 % ; celui des attributs, de 25 à 34 %. Le temps a la même structure : H1 est soutenue. La puissance varie : 9,8 watts pour les patches, 11,4 pour HM, donc le temps seul surestime les patches d’environ 15 %. Moyennes de vingt encodages par séquence, lot A."),
    ("interieur", "Mohamed", "À l’intérieur des étapes. À gauche, les patches, mesurés : sur longdress l’estimation des normales domine, 53 % ; sur les trois autres, c’est le raffinement de la segmentation, environ la moitié, et il dépend du contenu. À droite, HM, estimé à partir du temps : la décision de mode prend 64 à 67 % de l’énergie de HM, soit 38 à 47 % des dix étapes, plus que toute la génération des patches : une cible stable."),
    ("sensibilite", "Mohamed", "Les leviers, par rapport à la baseline. Chaque barre montre l’étendue du changement d’énergie quand un paramètre varie sur son domaine. Les deux QP changent l’énergie de 43 à 67 %, au prix de la qualité. k la change de 30 à 41 % sans changer la qualité : le PSNR de géométrie bouge d’au plus 0,12 décibel. Passer k de 16 à 8 économise 3,7 % d’énergie, pour 1 % de débit en plus. Prudence : l’effet est net sur deux séquences sur quatre, et le BD-rate n’est pas réalisé."),
    ("compromis", "Mohamed", "Les compromis, par rapport à la baseline, moyenne des quatre séquences. k de 16 à 8 : moins 3,7 % d’énergie, moins 5,9 % de temps, plus 1 % de débit, qualité inchangée : le seul levier presque gratuit. Les itérations n’apportent rien. Les QP échangent : le QP de géométrie à 32 économise 5 % d’énergie et 13 % de débit, mais perd 3,2 décibels ; celui d’attribut à 42 réduit le débit de moitié, mais perd 4,6 décibels. Six threads : moins 13 % de temps, moins 4 % d’énergie."),
    ("modele", "Mohamed", "Le modèle de coût, calculé par validation croisée entre séquences. Quatre critères fixés à l’avance, seuil de 25 % : les modèles prévus échouent à C1, C2 et C3. Sur soldier, les modèles linéaires se trompent de 36 à 41 %, le meilleur de 21 %, pire que le modèle naïf à 17 %. Cause : le coût du raffinement varie d’un facteur 8,5 entre séquences de taille voisine, donc le nombre de points ne suffit pas ; H2 est rejetée. M4, ajouté après avoir vu les données et déclaré comme tel, atteint 1,6 à 2,9 % d’erreur : optimiste tant qu’une séquence indépendante ne le confirme pas."),
    ("limites", "Mohamed", "Sixième point : conclusion et limites. Nous affirmons : trois étapes dominent l’énergie, les mêmes sur quatre séquences ; la mesure est reproductible ; les sondes coûtent peu. Nous n’affirmons pas : des joules absolus fiables, car RAPL est modélisé sur AMD Zen 2 et notre Zen 3 peut l’être ; une généralisation, avec un portable, quatre séquences, un thread ; que M4 soit validé ; ni le gain de k égal 8 à qualité égale, faute de BD-rate."),
    ("conclusion", "Mohamed", "En réponse à notre question : trois étapes portent 94 à 96 % de l’énergie. Réduire k de 16 à 8 économise 3,7 % d’énergie à QP fixé. M4 prédit à 1,6 à 2,9 %, mais a posteriori. Si l’on ne retient qu’une chose : la décision de mode de HM, 38 à 47 % de l’énergie des dix étapes, une cible stable. La suite consiste à évaluer M4 sur une nouvelle séquence et à mesurer sur une seconde machine avec un wattmètre."),
    ("questions", "Ensemble", "Merci de votre attention. Nous sommes prêts pour vos questions. Code, données et article sont publics."),
    ("references", "", "Références citées dans l’exposé, avec leur niveau de lecture quand il est limité : la référence 7 n’est connue que par son titre, la référence 9 que par son résumé. Les références 3 à 5 sont les travaux qui accélèrent la génération des patches ; 2 donne les temps d’exécution complets ; 6 et 7 sont les travaux voisins sur l’énergie ; 8 à 10 concernent le compteur RAPL ; 11 et 12 décrivent les données et les logiciels. La liste complète, avec 20 références, est dans l’article."),
    ("annexe_threads", "Ensemble", "Diapositive de secours : les threads. Le lot D encode chaque séquence avec 1, 2, 4 et 6 threads, flux identiques. De 1 à 6 threads, le temps baisse de 7 à 16 %, l’énergie de 2 à 6 % seulement, car la puissance monte de 5 à 12 %. L’énergie de soldier reste compatible avec zéro. Selon la loi d’Amdahl, la fraction parallélisée n’est que d’environ 8 % sur longdress et 20 % sur soldier."),
    ("annexe_m4", "Ensemble", "Diapositive de secours : M4 en détail. M4 prend la moyenne de quatre encodages de référence de la séquence testée et la multiplie par l’effet relatif moyen appris sur les autres séquences. Sans les effets relatifs, l’erreur monte à 8,6 à 9,9 % ; sans la calibration, elle va de 2,8 à 17,3 %. M4 est robuste : 2,3 à 3,2 % avec des effets appris sur une seule séquence, 2,6 à 3,5 % avec une calibration quelconque. Mais il a été conçu après avoir vu les données."),
]

QR_TECHNIQUE = [
    ("Pourquoi RAPL, alors qu’il est modélisé sur AMD Zen 2 ?", "C’est la seule source disponible sans matériel externe. Sur AMD Zen 2 le package est modélisé et lit moins qu’un wattmètre ; notre processeur est un Zen 3, qui peut partager cette propriété. C’est pourquoi nous comparons des effets relatifs et jamais des joules entre lots. Une seconde machine avec wattmètre externe est la suite."),
    ("Pourquoi seulement quatre séquences ?", "Ce sont des séquences standard MPEG 8i de même résolution. Les effets de contenu reposent sur n = 4 : M4 doit être confirmé sur une cinquième séquence."),
    ("M4 est-il valide ?", "Pas confirmé : il a été conçu après avoir vu les données, ses erreurs sont optimistes."),
    ("Pourquoi un seul thread ?", "Pour attribuer l’énergie aux étapes sans recouvrement. Le lot D montre que de 1 à 6 threads l’énergie ne baisse que de 2 à 6 %, mais la décomposition par étape n’est pas établie à plusieurs threads."),
    ("Le gain de k égal 8 est-il réel ?", "Environ 3,7 % de l’énergie de l’encodeur, reproduit entre deux lots (moins 3,76 % puis moins 3,74 %). Mais avec trois blocs l’intervalle par séquence est large, et le coût en débit à qualité égale demande un BD-rate non réalisé."),
    ("Que coûte l’instrumentation ?", "Plus 3,4 % de temps et plus 3,9 % d’énergie, flux identiques. On ne sait pas si ce surcoût est réparti uniformément entre les étapes."),
    ("Pourquoi l’énergie des sous-étapes HM est-elle estimée ?", "HM exécute des millions d’intervalles très courts : lire un compteur à chacun perturberait l’encodeur. Un thread échantillonne toutes les 5 ms et répartit au prorata du temps exclusif. Les enfants somment au parent par construction, ce qui ne valide pas la répartition."),
    ("Cela se généralise-t-il à d’autres processeurs ?", "Non établi : la structure de la carte devrait se transférer, pas les nombres."),
    ("Le protocole était-il vraiment écrit avant ?", "Daté du 6 décembre, mais versionné avec le code et les premiers résultats : cela repose sur notre déclaration."),
    ("Et le modèle prédictif de votre cahier des charges ?", "Le modèle prévu à l’avance échoue ; M4 est le modèle utile, avec calibration."),
    ("Peut-on refaire les mesures ?", "Le dépôt contient les 1008 encodages bruts, l’instrumentation (patch TMC2 de 5 fichiers, 21 lignes dans HM) et les scripts ; 415 tests réussissent sur notre machine, 7 se sautent faute de TMC2 amont ou de compilateur C++. La compilation de l’encodeur depuis un clone propre n’a pas été rejouée."),
    ("Que sont k et les QP ?", "k est le nombre de plus proches voisins utilisés pour estimer la normale de chaque point (16 par défaut dans TMC2). Les QP de géométrie et d’attribut sont les paramètres de quantification de HM : plus ils sont grands, plus la compression est forte et moins l’image est fidèle."),
    ("Que sont la MAPE et le BD-rate ?", "La MAPE est l’erreur relative moyenne d’une prédiction, en pourcentage. Le BD-rate est la variation moyenne de débit à qualité égale (Bjøntegaard) : nous ne l’avons pas calculé pour k."),
    ("Quelle est votre baseline ?", "TMC2 v25.0 (commit d47e6ce) avec HM-16.20, en all-intra avec perte, à sa configuration par défaut : k = 16, 10 itérations de raffinement, QP de géométrie 24, QP d’attribut 32, point de débit r3, un thread. Chaque effet est une variation par rapport à cette configuration, dans le même lot."),
    ("Sur quel matériel avez-vous mesuré ?", "Un portable AMD Ryzen 5 5600H (Zen 3, 6 cœurs, 12 threads, 45 W de TDP), sous Fedora 44, 15 Gio de mémoire, sur secteur avec le profil TuneD balanced. Capteur : RAPL package, lu directement dans /sys/class/powercap. Un seul ordinateur : c’est une limite."),
    ("Qu’est-ce qui est mesuré, estimé ou calculé ?", "Mesuré : énergie et temps par étape, sous-étapes des patches, effets des paramètres, threads, coût des sondes, débit et qualité. Estimé : l’énergie des sous-étapes de HM, par part de temps. Calculé : effets relatifs, intervalles de confiance, erreurs des modèles par validation croisée. Rien n’est simulé."),
]

QUI = {"A": "Abdelaali", "M": "Mohamed", "E": "Ensemble"}
# Phrases propres à la version interactive, où les réglages suivent les cartes.
PHRASES_INTERACTIVES = {
    ("plan", 2): "La deuxième partie présente la reproductibilité, puis le profil énergétique, les effets des réglages et la conclusion.",
    ("repro", None): "Merci. Avant de voir les résultats, voici comment nous avons organisé et documenté les essais.",
    ("repro", 1): "Nous avons mélangé l’ordre des encodages et attendu 120 secondes entre deux essais. Les effets sont comparés par paires, avec des intervalles de confiance à 95 %. La correction de Holm s’applique aux comparaisons multiples. Chaque lot utilise le même binaire, identifié par son empreinte. Au total, 1008 encodages répartis en cinq lots indépendants.",
    ("repro", 2): "Le dépôt donne les mesures brutes, les scripts, les sondes de TMC2 et de HM et les empreintes. Nous n’avons pas rejoué la compilation depuis un clone propre. Sur les graphiques, l’énergie des étapes et des sous-étapes des patches est mesurée. Celle des sous-étapes de HM est estimée à partir du temps. Les effets relatifs et les erreurs de prédiction sont calculés.",
    ("interieur", 3): "Sur les dix étapes, c’est 38 à 47 %, plus que toute la génération des patches. Voyons maintenant quels réglages nous avons testés dans ces étapes.",
    ("protocole", None): "Voici les quatre réglages étudiés dans les étapes que nous venons de voir.",
    ("protocole", 1): "Dans les patches, k fixe le nombre de voisins utilisés pour estimer les normales. Les itérations disent combien de fois on revoit la segmentation.",
    ("protocole", 2): "Dans HM, le QP de géométrie règle la quantification de la profondeur. Le QP d’attribut règle celle de la couleur.",
    ("protocole", 3): "Pour chaque essai, on modifie un seul paramètre. Les trois autres gardent leur valeur de référence. Passons maintenant aux courbes d’énergie et de qualité.",
    ("compromis", 3): "On retient le gain d’énergie avec k, pour de très faibles écarts de PSNR. À QP fixé, le gain est statistiquement clair sur deux séquences sur quatre.",
}

# (identifiant, orateur, texte dit) : une phrase par ligne du guide, dans l'ordre des clics
TEXTES_GUIDE = [
    (sid, "" if sid == "references" else QUI[sl["qui"]], " ".join(
        PHRASES_INTERACTIVES.get((sid, clic), texte)
        for texte, clic in sl["say"]
    ).replace("Mohamed continue avec les réglages et les conditions.", "Je passe la parole pour la reproductibilité des mesures."))
    for sid, sl in zip(G.IDS, G.SLIDES)
]
COURBES = (
    "courbes_parametres", "Mohamed",
    "Chaque clic montre un paramètre. À gauche, l’énergie moyenne de l’encodeur en joules. À droite, le changement de PSNR par rapport au réglage de référence. Les échelles de qualité varient entre les cartes. Le PSNR bouge peu avec k et les itérations. Avec les QP, le compromis entre énergie et qualité devient plus visible.",
)
CONCLUSION = (
    "conclusion_limites", "Mohamed",
    "Trois étapes concentrent 94 à 96 % de l’énergie. Passer de 16 à 8 voisins économise 3,74 % à QP fixé. "
    "M4 donne une erreur de 1,6 à 2,9 % après calibration. "
    "La décision de mode de HM est la première cible d’optimisation, avec 38 à 47 % de l’énergie des dix étapes. "
    "Ces mesures viennent d’un ordinateur et de quatre séquences. Il reste à vérifier le gain de k à qualité égale, "
    "à tester M4 sur une séquence indépendante et à refaire les mesures avec un wattmètre sur une autre machine. "
    "Nous voulons aussi chercher d’autres paramètres liés à la décision de mode de HM.",
)
GUIDE_ONLY = ("sensibilite", "limites", "conclusion")
REMPLACEMENTS = {"sensibilite": COURBES, "conclusion": CONCLUSION}
TEXTES = [REMPLACEMENTS.get(sid, note) for note in TEXTES_GUIDE if (sid := note[0]) != "limites"]
# fiche questions-réponses : les réponses « à dire », en français facile
QR = [G.QR_FACILE[k] for k in sorted(G.QR_FACILE)]

# qui répond en premier : huit questions chacun (Abdelaali : mesure, baseline, matériel ; Mohamed : protocole, résultats, modèle)
REPARTITION = {1: "A", 2: "A", 3: "M", 4: "M", 5: "M", 6: "A", 7: "A", 8: "A", 9: "M", 10: "M", 11: "M", 12: "A", 13: "M", 14: "A", 15: "A", 16: "M"}


def sec_of(texte: str) -> int:
    return max(10, round(len(texte.split()) / (WPM / 60) / 5) * 5)


def main() -> None:
    slides = {}
    guide_only = [note for note in TEXTES_GUIDE if note[0] in GUIDE_ONLY]
    for sid, orateur, texte in TEXTES + guide_only:
        slides[sid] = {"text": texte, "sec": 0 if sid == "references" else sec_of(texte), "speaker": orateur}
    qr_items = [{"n": i, "q": q, "a": a} for i, (q, a) in enumerate(QR, start=1)]
    repartition = ("RÉPARTITION PROPOSÉE DES RÉPONSES, huit chacun : Abdelaali, qui présente jusqu’aux données du protocole, pour les questions "
                   + ", ".join(str(n) for n, w in REPARTITION.items() if w == "A")
                   + " (RAPL, séquences, coût de la mesure, HM estimé, généralisation, k et QP, baseline, matériel) ; Mohamed, qui présente la suite du protocole, les résultats et la conclusion, pour les questions "
                   + ", ".join(str(n) for n, w in REPARTITION.items() if w == "M") + " (M4, threads, gain de k, protocole, cahier des charges, reproductibilité, MAPE et BD-rate, mesuré ou estimé).")
    qr = "FICHE QUESTIONS-RÉPONSES (ne pas lire à voix haute).\n" + repartition + "\n" + "\n".join(f"{it['n']}. {it['q']} {it['a']}" for it in qr_items)
    out = {"slides": slides, "qr": qr, "qrItems": qr_items, "guideOnly": GUIDE_ONLY}
    (ICI / "notes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    ordre = [k for k, _, _ in TEXTES]
    total = sum(slides[k]["sec"] for k in ordre if not k.startswith("annexe"))
    mm = lambda s: f"{s // 60}:{s % 60:02d}"
    print("durées :", " · ".join(f"{k} {mm(slides[k]['sec'])}" for k in ordre if not k.startswith("annexe")))
    a = sum(slides[k]["sec"] for k in ordre[: ordre.index("repro")])
    print(f"Abdelaali {mm(a)} · Mohamed {mm(total - a)} · total {mm(total)}")
    sections = [("1 problématique", ["probleme"]), ("2 état de l'art + baseline", ["etat", "baseline"]), ("3 contribution", ["apports", "instrumentation", "validation"]),
                ("4 protocole", ["materiel", "repro"]), ("5 résultats", ["carte", "interieur", "protocole", "courbes_parametres", "compromis", "modele"]), ("6 conclusion", ["conclusion_limites", "questions"])]
    print("par point :", " · ".join(f"{n} {mm(sum(slides[k]['sec'] for k in ks))}" for n, ks in sections), "(+ couverture et plan :", mm(slides["cover"]["sec"] + slides["plan"]["sec"]) + ")")


if __name__ == "__main__":
    main()
