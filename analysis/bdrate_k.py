#!/usr/bin/env python3
"""BD-rate de k = 8 contre k = 16, et energie a qualite egale.

    python analysis/bdrate_k.py --lot data/k_bdrate_v1
    python analysis/bdrate_k.py --autotest        # sans donnees : verifie la methode

CE QUE REPOND CE SCRIPT
-----------------------
« k = 8 economise 4 a 6 % d'energie sans changer la qualite, pour +1 % de
debit » est mesure a UN point de debit. Un relecteur repondra que la qualite
n'est pas inchangee si le flux grossit : on l'a rachetee avec des bits.

Le BD-rate (Bjontegaard) repond a la bonne question : **a qualite egale,
combien de debit en plus ?** Positif = k = 8 coute des bits. Negatif = il
en economise.

LA METHODE, ET SES PIEGES
-------------------------
Bjontegaard : on interpole le PSNR en fonction de log10(debit), puis on
integre l'ecart entre les deux courbes sur l'intervalle de PSNR COMMUN aux
deux, et on divise par la largeur de cet intervalle.

  - BD-rate (%) : on integre log10(debit) en fonction du PSNR, puis
    10**ecart - 1. C'est un ecart de DEBIT a qualite egale.
  - BD-PSNR (dB) : on integre le PSNR en fonction de log10(debit). C'est un
    ecart de QUALITE a debit egal.

Pieges, traites ici par un REFUS explicite plutot que par un rafistolage :
  1. moins de 4 points de debit -> refus (l'interpolation cubique n'a pas
     de sens) ;
  2. intervalles de PSNR qui ne se recouvrent pas -> refus ;
  3. debit ou PSNR non monotone -> refus, avec le detail. Une courbe
     debit-qualite non monotone signale une mesure douteuse, pas un
     resultat : on ne l'integre pas en silence.

Interpolation : PCHIP (Hermite cubique monotone), la variante courante.
Elle n'oscille pas entre les points, contrairement a une spline naturelle.
Implementee ici (une quinzaine de lignes) pour ne pas dependre de SciPy ;
`--autotest` la compare a SciPy quand SciPy est installe.

TROIS NOMBRES, ET LEUR STATUT
-----------------------------
  1. BD-rate : surcout de debit a qualite egale. Le flux est deterministe,
     donc UNE passe suffit ; le script VERIFIE le determinisme (empreinte du
     flux identique entre blocs) et refuse sinon.
  2. Energie du processus complet : variation d'un jeu CTC complet
     (somme sur les points de debit), calculee BLOC PAR BLOC puis moyennee sur
     les blocs. C'est l'estimation PRINCIPALE : un point par bloc, donc des
     unites independantes. Le tableau par cellule est EXPLORATOIRE : sur le lot
     du 15/11, l'ecart-type de la difference appariee est de 1,6 a 3,8 points,
     donc l'IC d'une cellule a n = 3 fait +-4 a +-9 points.
  3. BD-energie : variation d'energie a qualite egale (les joules prennent la
     place du debit dans le meme calcul). Mis en regard du BD-rate, il donne le
     bilan : « k = 8 achete X % d'energie pour Y % de debit ».

Le perimetre est rappele en tete de chaque rapport : UNE image par sequence,
all-intra, 1 machine, 1 fil. Ce n'est pas un BD-rate CTC complet.

CE QUE CE SCRIPT NE FAIT PAS
----------------------------
- Il ne mesure rien : il lit le results.csv de
  `harness/run_tmc2_k_bdrate_campaign.py`.
- Il ne melange jamais deux lots (les joules absolus ne sont pas
  comparables d'un lot a l'autre).
- Il ne moyenne pas les sequences entre elles : une ligne par sequence,
  comme dans tous nos suivis.
"""
import argparse
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

# Le terminal Windows est en cp1252 : sans cela, un « − » ou un « é » plante
# le script au milieu d'une analyse. Mohamed est sous Linux, mais le script
# doit tourner des deux côtés.
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

RACINE = Path(__file__).resolve().parents[1]
K_REFERENCE = 16
K_CANDIDAT = 8
MIN_POINTS = 4          # minimum pour une interpolation cubique honnete
# Un ecart d'ordre n'est signale que s'il est a la fois statistiquement visible (> 2 erreurs-types)
# ET materiel : sur des donnees quasi sans bruit, la moindre difference serait « significative ».
SEUIL_ORDRE_POINTS = 0.5
# Les metriques de qualite sur lesquelles on calcule un BD-rate.
METRIQUES = [('psnr_p2point', 'géométrie (p2point)'), ('psnr_y', 'couleur Y')]


# ----------------------------------------------------------------- PCHIP
def _pentes_pchip(x, y):
    """Pentes de Fritsch-Carlson : interpolation cubique qui ne depasse pas."""
    n = len(x)
    h = [x[i + 1] - x[i] for i in range(n - 1)]
    delta = [(y[i + 1] - y[i]) / h[i] for i in range(n - 1)]
    d = [0.0] * n
    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] <= 0:
            d[i] = 0.0                      # extremum local : pente nulle
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
    # Extremites : formule a trois points, bornee pour rester monotone.
    def bout(h0, h1, d0, d1):
        d_ = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if d_ * d0 <= 0:
            return 0.0
        if d0 * d1 <= 0 and abs(d_) > abs(3 * d0):
            return 3 * d0
        return d_
    d[0] = bout(h[0], h[1], delta[0], delta[1]) if n > 2 else delta[0]
    d[-1] = bout(h[-1], h[-2], delta[-1], delta[-2]) if n > 2 else delta[-1]
    return d


def integrale_pchip(x, y, a, b):
    """Integrale de l'interpolant PCHIP de (x, y) entre a et b (x croissants)."""
    d = _pentes_pchip(x, y)
    total = 0.0
    for i in range(len(x) - 1):
        gauche, droite = max(a, x[i]), min(b, x[i + 1])
        if droite <= gauche:
            continue
        h = x[i + 1] - x[i]
        # Hermite cubique sur [0, 1], integre analytiquement entre t0 et t1.
        t0, t1 = (gauche - x[i]) / h, (droite - x[i]) / h
        c0, c1 = y[i], d[i] * h
        c2 = 3 * (y[i + 1] - y[i]) - (2 * d[i] + d[i + 1]) * h
        c3 = -2 * (y[i + 1] - y[i]) + (d[i] + d[i + 1]) * h

        def primitive(t):
            return c0 * t + c1 * t * t / 2 + c2 * t ** 3 / 3 + c3 * t ** 4 / 4
        total += h * (primitive(t1) - primitive(t0))
    return total


# ----------------------------------------------------------------- BD-rate
class RefusBD(Exception):
    """La courbe ne permet pas un BD-rate honnete : on refuse de le calculer."""


def _verifier(debits, psnr, etiquette):
    if len(debits) < MIN_POINTS:
        raise RefusBD(f'{etiquette} : {len(debits)} point(s) de débit, minimum {MIN_POINTS}')
    if len(set(debits)) != len(debits):
        raise RefusBD(f'{etiquette} : deux points ont le même débit')
    couples = sorted(zip(debits, psnr))
    q = [p for _, p in couples]
    if any(b <= a for a, b in zip(q, q[1:])):
        detail = ', '.join(f'{d:.4f}->{p:.3f}' for d, p in couples)
        raise RefusBD(f'{etiquette} : PSNR non croissant avec le débit ({detail})')
    return [d for d, _ in couples], q


def bd_rate(debits_ref, psnr_ref, debits_test, psnr_test, etiquette=''):
    """Ecart de debit (%) a qualite egale. Positif = le test coute des bits."""
    dr, pr = _verifier(debits_ref, psnr_ref, etiquette + ' [référence]')
    dt, pt = _verifier(debits_test, psnr_test, etiquette + ' [test]')
    lr = [math.log10(d) for d in dr]
    lt = [math.log10(d) for d in dt]
    bas, haut = max(min(pr), min(pt)), min(max(pr), max(pt))
    if haut - bas <= 0:
        raise RefusBD(f'{etiquette} : les plages de PSNR ne se recouvrent pas '
                      f'([{min(pr):.3f}; {max(pr):.3f}] contre [{min(pt):.3f}; {max(pt):.3f}])')
    # On integre log10(debit) EN FONCTION du PSNR : d'ou l'inversion des axes.
    aire_ref = integrale_pchip(pr, lr, bas, haut)
    aire_test = integrale_pchip(pt, lt, bas, haut)
    return (10 ** ((aire_test - aire_ref) / (haut - bas)) - 1) * 100, (bas, haut)


def bd_psnr(debits_ref, psnr_ref, debits_test, psnr_test, etiquette=''):
    """Ecart de qualite (dB) a debit egal. Positif = le test est meilleur."""
    dr, pr = _verifier(debits_ref, psnr_ref, etiquette + ' [référence]')
    dt, pt = _verifier(debits_test, psnr_test, etiquette + ' [test]')
    lr = [math.log10(d) for d in dr]
    lt = [math.log10(d) for d in dt]
    bas, haut = max(min(lr), min(lt)), min(max(lr), max(lt))
    if haut - bas <= 0:
        raise RefusBD(f'{etiquette} : les plages de débit ne se recouvrent pas')
    return (integrale_pchip(lt, pt, bas, haut) - integrale_pchip(lr, pr, bas, haut)) / (haut - bas)


# ----------------------------------------------------------------- donnees
def charger(lot):
    chemin = Path(lot) / 'results.csv'
    if not chemin.exists():
        raise SystemExit(f'introuvable : {chemin}')
    with chemin.open(encoding='utf-8') as handle:
        lignes = list(csv.DictReader(handle))
    gardees = [l for l in lignes if l.get('status') == 'success']
    refusees = len(lignes) - len(gardees)
    vus_id, vues_cellule = set(), {}
    for ligne in gardees:
        if ligne.get('parameter_validation') not in ('ok', '', None):
            raise SystemExit('une exécution a des paramètres non conformes : '
                             f'{ligne["run_id"]} ({ligne["parameter_validation"]})')
        # Un doublon fausserait la moyenne (qualite, debit) ET l'appariement par bloc
        # (le dictionnaire de energie_appariee garderait la derniere valeur en silence).
        if ligne['run_id'] in vus_id:
            raise SystemExit(f'run_id en double dans results.csv : {ligne["run_id"]}. '
                             'Une campagne relancée sans --resume a probablement ajouté des lignes.')
        vus_id.add(ligne['run_id'])
        cle = (ligne['sequence'], ligne['rate_point'], ligne['k'], ligne['block_id'])
        if cle in vues_cellule:
            raise SystemExit('deux exécutions réussies pour la même cellule '
                             f'(séquence, point de débit, k, bloc) = {cle} : '
                             f'{vues_cellule[cle]} et {ligne["run_id"]}')
        vues_cellule[cle] = ligne['run_id']
    return gardees, refusees


def nombre(texte):
    try:
        valeur = float(texte)
    except (TypeError, ValueError):
        return None
    return valeur if math.isfinite(valeur) else None


def moyenne_par_cellule(lignes, colonne):
    """Moyenne par (sequence, point de debit, k). La qualite est deterministe ;
    le debit aussi. Seule l'energie varie d'une repetition a l'autre."""
    seaux = defaultdict(list)
    for ligne in lignes:
        valeur = nombre(ligne.get(colonne))
        if valeur is not None:
            seaux[(ligne['sequence'], ligne['rate_point'], int(ligne['k']))].append(valeur)
    return {cle: statistics.fmean(v) for cle, v in seaux.items()}, seaux


def energie_appariee(lignes):
    """Variation d'energie k=8 contre k=16, appariee PAR BLOC et par point de debit.

    Apparier par bloc neutralise la derive thermique : les deux valeurs de k
    d'un meme bloc ont ete mesurees dans les memes conditions.
    """
    par = defaultdict(dict)
    for ligne in lignes:
        energie = nombre(ligne.get('rapl_package_energy_j'))
        if energie is None:
            continue
        cle = (ligne['sequence'], ligne['rate_point'], ligne['block_id'])
        par[cle][int(ligne['k'])] = energie
    paires = defaultdict(list)
    for (seq, rate, _bloc), valeurs in par.items():
        if K_REFERENCE in valeurs and K_CANDIDAT in valeurs:
            paires[(seq, rate)].append(100 * (valeurs[K_CANDIDAT] / valeurs[K_REFERENCE] - 1))
    return paires


# Quantile 97,5 % de la loi de Student (IC a 95 % bilateral), 1 a 30 degres de liberte.
_T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
         9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
         16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074,
         23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045,
         30: 2.042}


def t975(ddl):
    """Quantile 97,5 % de Student. Table jusqu'a 30 ddl ; au-dela, developpement de
    Cornish-Fisher (erreur < 1e-3). On ne renvoie JAMAIS 1,96 pour un petit nombre de
    ddl : l'intervalle serait trop etroit, donc trop confiant."""
    if ddl < 1:
        raise ValueError('au moins 1 degre de liberte')
    if ddl in _T975:
        return _T975[ddl]
    z = 1.959964
    return z + (z ** 3 + z) / (4 * ddl) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * ddl ** 2)


def ic95(valeurs):
    """Demi-largeur de l'IC 95 % (Student). None si moins de 2 valeurs.

    Une variance NULLE donne 0.0, qui est une vraie valeur (intervalle de
    largeur nulle) : l'appelant doit tester `is not None`, jamais la valeur de
    verite -- sinon un intervalle nul serait affiche « 1 paire ».
    """
    if len(valeurs) < 2:
        return None
    return t975(len(valeurs) - 1) * statistics.stdev(valeurs) / math.sqrt(len(valeurs))


# ----------------------------------------------------------------- rapport
PERIMETRE = ("1 image par séquence, all-intra, séquences du lot, 1 machine, 1 fil : "
             "ce n'est PAS un BD-rate CTC complet.")


def moyenne_ic(valeurs):
    """(moyenne, demi-IC 95 % ou None s'il y a moins de 2 valeurs)."""
    valeurs = list(valeurs)
    return statistics.fmean(valeurs), ic95(valeurs)


def formater_ic(moyenne, marge):
    if marge is None:
        return f'{moyenne:+7.2f} %  (n < 2 : pas d\'IC)'
    return f'{moyenne:+7.2f} % [{moyenne - marge:+6.2f} ; {moyenne + marge:+6.2f}]'


def verifier_determinisme(lignes):
    """Dans une cellule (sequence, point de debit, k), les blocs doivent donner le MEME
    flux, le meme debit et les memes PSNR.

    La campagne enregistre l'empreinte du flux de chaque execution. Si elle varie, la
    moyenne par cellule cacherait un encodeur non deterministe (autre binaire en cours
    de campagne, plusieurs fils, ...) et le BD-rate calcule dessus ne serait plus celui
    d'un seul codec. Renvoie la liste des cellules qui different.
    """
    par = defaultdict(list)
    for ligne in lignes:
        par[(ligne['sequence'], ligne['rate_point'], int(ligne['k']))].append(ligne)
    problemes = []
    for cle, groupe in sorted(par.items()):
        if len(groupe) < 2:
            continue
        empreintes = {l.get('bitstream_sha256') for l in groupe if l.get('bitstream_sha256')}
        if len(empreintes) > 1:
            problemes.append(f'{cle} : {len(empreintes)} flux différents (sha256) sur {len(groupe)} exécutions')
        for colonne in ('total_bpp', 'psnr_p2point', 'psnr_y', 'psnr_u', 'psnr_v'):
            valeurs = {l.get(colonne) for l in groupe if l.get(colonne) not in (None, '')}
            if len(valeurs) > 1:
                problemes.append(f'{cle} : {colonne} varie entre les blocs ({len(valeurs)} valeurs)')
    return problemes


def donnees_energie(lignes):
    """(sequence, bloc) -> {point de debit: {k: {energie, ordre, position}}}, energie numerique seulement."""
    donnees = defaultdict(lambda: defaultdict(dict))
    for ligne in lignes:
        energie = nombre(ligne.get('rapl_package_energy_j'))
        if energie is None:
            continue
        donnees[(ligne['sequence'], ligne['block_id'])][ligne['rate_point']][int(ligne['k'])] = dict(
            energie=energie, ordre=nombre(ligne.get('order_in_block')),
            position=nombre(ligne.get('pair_position')))
    return donnees


def energie_agregee(lignes):
    """Variation d'energie d'un jeu CTC COMPLET, bloc par bloc, puis moyenne sur les blocs.

    Pour une sequence et un bloc : somme(J k=8) / somme(J k=16) - 1, sur TOUS les points de
    debit. C'est la reponse a « combien coute un jeu CTC complet ». Un bloc dont un point
    de debit manque (execution echouee) est ECARTE et compte : sans cela, le rapport des
    sommes melangerait des jeux de points differents. Les blocs sont des repetitions
    independantes : un point par bloc, IC de Student a (blocs - 1) ddl.

    Pondere par les joules : r5 (QP 16/22) coute bien plus que r1 (QP 32/42), donc il pese
    davantage -- ce qui est exactement ce que coute un jeu CTC. La moyenne NON ponderee des
    pourcentages par cellule (ancienne ligne de resume) donnait -4,60 % la ou le rapport
    des sommes donnait -5,14 % sur un profil plausible : un ecart du meme ordre que l'effet.
    """
    donnees = donnees_energie(lignes)
    points = sorted({l['rate_point'] for l in lignes})
    sequences = sorted({l['sequence'] for l in lignes})
    par_sequence = defaultdict(dict)
    ecartes = defaultdict(int)
    for (sequence, bloc), cellules in sorted(donnees.items()):
        complet = all(r in cellules and K_REFERENCE in cellules[r] and K_CANDIDAT in cellules[r]
                      for r in points)
        if not complet:
            ecartes[sequence] += 1
            continue
        j8 = sum(cellules[r][K_CANDIDAT]['energie'] for r in points)
        j16 = sum(cellules[r][K_REFERENCE]['energie'] for r in points)
        par_sequence[sequence][bloc] = 100 * (j8 / j16 - 1)
    sorties = []
    for sequence in sequences:
        valeurs = list(par_sequence[sequence].values())
        if not valeurs:
            sorties.append(dict(portee='sequence', sequence=sequence, statut='aucun_bloc_complet',
                                n_blocs=0, blocs_ecartes=ecartes[sequence]))
            continue
        moyenne, marge = moyenne_ic(valeurs)
        sorties.append(dict(portee='sequence', sequence=sequence, statut='ok',
                            energie_pct=round(moyenne, 4),
                            ic95=round(marge, 4) if marge is not None else '',
                            n_blocs=len(valeurs), blocs_ecartes=ecartes[sequence]))
    # Ensemble : un point par bloc = moyenne NON ponderee des sequences (comme le BD-rate CTC)
    if sequences and all(par_sequence[s_] for s_ in sequences):
        communs = sorted(set.intersection(*(set(par_sequence[s_]) for s_ in sequences)))
        valeurs = [statistics.fmean(par_sequence[s_][b] for s_ in sequences) for b in communs]
        if valeurs:
            moyenne, marge = moyenne_ic(valeurs)
            sorties.append(dict(portee='ensemble', sequence='toutes', statut='ok',
                                energie_pct=round(moyenne, 4),
                                ic95=round(marge, 4) if marge is not None else '',
                                n_blocs=len(valeurs), blocs_ecartes=len(
                                    {b for s_ in sequences for b in par_sequence[s_]}) - len(communs)))
    return sorties


def energie_moyenne_par_cellule(lignes):
    """Energie moyenne par (sequence, point de debit, k) sur les blocs."""
    seaux = defaultdict(list)
    for ligne in lignes:
        energie = nombre(ligne.get('rapl_package_energy_j'))
        if energie is not None:
            seaux[(ligne['sequence'], ligne['rate_point'], int(ligne['k']))].append(energie)
    return {cle: statistics.fmean(v) for cle, v in seaux.items()}


def diagnostic_ordre(lignes):
    """Effet d'ordre dans la paire : le 2e encodage part-il d'un etat different du 1er ?

    Renvoie {1: [...], 2: [...]} : les ecarts d'energie (%) des paires dans lesquelles k = 8 a ete
    lance en 1re / 2e position. Si le refroidissement est suffisant, les deux groupes ont la meme
    moyenne ; sinon une des deux valeurs de k est systematiquement favorisee.
    """
    groupes = {1: [], 2: []}
    for cellules in donnees_energie(lignes).values():
        for ks in cellules.values():
            if K_REFERENCE in ks and K_CANDIDAT in ks:
                position = ks[K_CANDIDAT]['position']
                if position in (1, 2):
                    groupes[int(position)].append(
                        100 * (ks[K_CANDIDAT]['energie'] / ks[K_REFERENCE]['energie'] - 1))
    return groupes


def analyser(lot, sortie_csv=None, tolerer_non_determinisme=False):
    lignes, refusees = charger(lot)
    if not lignes:
        raise SystemExit('aucune exécution réussie dans ce lot')
    problemes = verifier_determinisme(lignes)
    if problemes:
        liste = '\n  - '.join(problemes[:10]) + (f'\n  ... et {len(problemes) - 10} autre(s)' if len(problemes) > 10 else '')
        if not tolerer_non_determinisme:
            raise SystemExit('flux ou qualité NON déterministes entre les blocs :\n  - ' + liste +
                             '\nMoyenner ces cellules cacherait un encodeur qui change d\'une exécution à l\'autre.'
                             '\nPour continuer en connaissance de cause : --allow-nondeterministic')
        print('ATTENTION : flux ou qualité non déterministes (--allow-nondeterministic) :\n  - ' + liste)
    sequences = sorted({l['sequence'] for l in lignes})
    points = sorted({l['rate_point'] for l in lignes})
    blocs = sorted({l['block_id'] for l in lignes})
    debits, _ = moyenne_par_cellule(lignes, 'total_bpp')
    energies = energie_appariee(lignes)
    energie_cellule = energie_moyenne_par_cellule(lignes)
    exemplaires = defaultdict(int)
    for ligne in lignes:
        exemplaires[(ligne['sequence'], ligne['rate_point'], int(ligne['k']))] += 1

    print(f'Lot : {lot}')
    print(f'  {len(lignes)} exécutions réussies' + (f' ({refusees} écartées)' if refusees else ''))
    print(f'  séquences : {", ".join(sequences)}')
    print(f'  points de débit : {", ".join(points)} | blocs : {len(blocs)}')
    print(f'  périmètre : {PERIMETRE}')
    print('  énergie : processus complet (compteur RAPL du paquet), pas la prise murale.')
    if len(points) < MIN_POINTS:
        print(f'\nATTENTION : {len(points)} point(s) de débit. Le BD-rate en exige {MIN_POINTS}.')
    print()

    resultats = []
    qualites_par_metrique = {}
    bd_rate_par = {}
    for colonne, nom in METRIQUES:
        qualites, _ = moyenne_par_cellule(lignes, colonne)
        qualites_par_metrique[colonne] = qualites
        print(f'=== 1. BD-rate sur le PSNR {nom} (k = {K_CANDIDAT} contre k = {K_REFERENCE})')
        for seq in sequences:
            # Les deux courbes doivent couvrir EXACTEMENT les memes points de debit : sinon le
            # recouvrement de PSNR serait calcule sur des supports differents.
            communs = [r for r in points
                       if all((seq, r, k) in debits and (seq, r, k) in qualites
                              for k in (K_REFERENCE, K_CANDIDAT))]
            if len(communs) < MIN_POINTS:
                print(f'  {seq:12s} REFUS : {len(communs)} point(s) de débit communs aux deux courbes '
                      f'(minimum {MIN_POINTS})')
                resultats.append(dict(sequence=seq, metrique=colonne, statut='points_insuffisants',
                                      n_points=len(communs), points_utilises=' '.join(communs)))
                continue
            ecartes = [r for r in points if r not in communs]
            if ecartes:
                print(f'  {seq:12s} ATTENTION : point(s) écarté(s), absents d\'une des deux courbes : '
                      f'{", ".join(ecartes)}')
            dr, pr = zip(*[(debits[(seq, r, K_REFERENCE)], qualites[(seq, r, K_REFERENCE)]) for r in communs])
            dt, pt = zip(*[(debits[(seq, r, K_CANDIDAT)], qualites[(seq, r, K_CANDIDAT)]) for r in communs])
            try:
                taux, (bas, haut) = bd_rate(dr, pr, dt, pt, f'{seq}/{nom}')
                delta = bd_psnr(dr, pr, dt, pt, f'{seq}/{nom}')
            except RefusBD as refus:
                print(f'  {seq:12s} REFUS : {refus}')
                resultats.append(dict(sequence=seq, metrique=colonne, statut='refus',
                                      detail=str(refus), n_points=len(communs)))
                continue
            n_blocs = min(exemplaires[(seq, r, k)] for r in communs for k in (K_REFERENCE, K_CANDIDAT))
            sens = 'coûte' if taux > 0 else 'économise'
            print(f'  {seq:12s} BD-rate {taux:+7.2f} %  ({sens} des bits à qualité égale)'
                  f' | BD-PSNR {delta:+6.3f} dB | {len(communs)} points, {n_blocs} bloc(s)'
                  f' | recouvrement {bas:.2f}-{haut:.2f} dB')
            bd_rate_par[(seq, colonne)] = taux
            resultats.append(dict(sequence=seq, metrique=colonne, statut='ok',
                                  bd_rate_pct=round(taux, 4), bd_psnr_db=round(delta, 4),
                                  psnr_bas=round(bas, 4), psnr_haut=round(haut, 4),
                                  n_points=len(communs), points_utilises=' '.join(communs),
                                  blocs_min=n_blocs))
        print()

    print('=== 2. Énergie du processus complet : variation d\'un jeu CTC COMPLET (k = 8 contre k = 16)')
    print('    ESTIMATION PRINCIPALE : somme des points de débit, bloc par bloc, puis moyenne sur les blocs.')
    agregats = energie_agregee(lignes)
    for ligne in agregats:
        etiquette = 'ensemble' if ligne['portee'] == 'ensemble' else ligne['sequence']
        if ligne['statut'] != 'ok':
            print(f'  {etiquette:12s} aucun bloc complet ({ligne["blocs_ecartes"]} bloc(s) écarté(s))')
            continue
        marge = ligne['ic95'] if ligne['ic95'] != '' else None
        ecart = f', {ligne["blocs_ecartes"]} bloc(s) écarté(s)' if ligne['blocs_ecartes'] else ''
        print(f'  {etiquette:12s} {formater_ic(ligne["energie_pct"], marge)}  n={ligne["n_blocs"]} bloc(s){ecart}')
        resultats.append(dict(ligne, metrique='energie_agregee'))
    print()

    print('=== 3. BD-énergie : variation d\'énergie à QUALITÉ ÉGALE (les joules à la place du débit)')
    for colonne, nom in METRIQUES:
        qualites = qualites_par_metrique[colonne]
        for seq in sequences:
            communs = [r for r in points
                       if all((seq, r, k) in energie_cellule and (seq, r, k) in qualites
                              for k in (K_REFERENCE, K_CANDIDAT))]
            if len(communs) < MIN_POINTS:
                print(f'  {seq:12s} [{nom}] REFUS : {len(communs)} point(s) avec énergie')
                resultats.append(dict(sequence=seq, metrique='bd_energie_' + colonne,
                                      statut='points_insuffisants', n_points=len(communs)))
                continue
            er, pr = zip(*[(energie_cellule[(seq, r, K_REFERENCE)], qualites[(seq, r, K_REFERENCE)]) for r in communs])
            et, pt = zip(*[(energie_cellule[(seq, r, K_CANDIDAT)], qualites[(seq, r, K_CANDIDAT)]) for r in communs])
            try:
                taux_e, _ = bd_rate(er, pr, et, pt, f'{seq}/énergie/{nom}')
            except RefusBD as refus:
                # Une courbe énergie-qualité non monotone est un constat sur la mesure d'énergie
                # (bruit supérieur à l'écart entre deux points de débit), pas un bug.
                print(f'  {seq:12s} [{nom}] REFUS : {refus}')
                resultats.append(dict(sequence=seq, metrique='bd_energie_' + colonne,
                                      statut='refus', detail=str(refus)))
                continue
            bilan = ''
            if (seq, colonne) in bd_rate_par:
                bilan = (f' | pour {bd_rate_par[(seq, colonne)]:+.2f} % de débit à qualité égale')
            print(f'  {seq:12s} [{nom}] BD-énergie {taux_e:+7.2f} %{bilan}')
            resultats.append(dict(sequence=seq, metrique='bd_energie_' + colonne, statut='ok',
                                  bd_energie_pct=round(taux_e, 4), n_points=len(communs),
                                  points_utilises=' '.join(communs)))
    print()

    print('=== 4. Énergie par cellule (EXPLORATOIRE : chaque IC ne repose que sur n paires)')
    lignes_energie = []
    for seq in sequences:
        for r in points:
            valeurs = energies.get((seq, r), [])
            if not valeurs:
                continue
            moyenne = statistics.fmean(valeurs)
            marge = ic95(valeurs) if len(valeurs) >= 3 else None
            intervalle = (f'[{moyenne - marge:+6.2f} ; {moyenne + marge:+6.2f}]'
                          if marge is not None else '(n < 3 : pas d\'IC)')
            print(f'  {seq:12s} {r:8s} {moyenne:+6.2f} % {intervalle}  n={len(valeurs)}')
            lignes_energie.append(dict(sequence=seq, rate_point=r, energie_pct=round(moyenne, 4),
                                       ic95=round(marge, 4) if marge is not None else '',
                                       n_paires=len(valeurs)))
    if lignes_energie:
        toutes = [l['energie_pct'] for l in lignes_energie]
        print(f'\n  sur {len(toutes)} cellules : de {min(toutes):+.2f} % à {max(toutes):+.2f} %'
              f' (moyenne NON pondérée {statistics.fmean(toutes):+.2f} % : voir la section 2)')
    print()

    groupes = diagnostic_ordre(lignes)
    print('=== 5. Effet d\'ordre dans la paire (le 2e encodage part-il d\'un état différent ?)')
    if len(groupes[1]) >= 2 and len(groupes[2]) >= 2:
        m1, m2 = statistics.fmean(groupes[1]), statistics.fmean(groupes[2])
        erreur = math.sqrt(statistics.variance(groupes[1]) / len(groupes[1])
                           + statistics.variance(groupes[2]) / len(groupes[2]))
        print(f'  k = {K_CANDIDAT} lancé en 1er : {m1:+.2f} % (n={len(groupes[1])}) | '
              f'lancé en 2e : {m2:+.2f} % (n={len(groupes[2])}) | écart {m2 - m1:+.2f} point(s)')
        if abs(m2 - m1) > max(2 * erreur, SEUIL_ORDRE_POINTS):
            print(f'  ATTENTION : écart d\'ordre supérieur à 2 erreurs-types et à {SEUIL_ORDRE_POINTS} point : le')
            print('  refroidissement est probablement trop court (une des deux valeurs de k est favorisée).')
            print('  Allonger --cooldown, ou ne retenir que les paires où k = 8 passe en 1er ET celles où il passe en 2e.')
        else:
            print('  Pas d\'effet d\'ordre détectable (écart inférieur à 2 erreurs-types ou à '
                  f'{SEUIL_ORDRE_POINTS} point).')
        resultats.append(dict(metrique='effet_ordre', statut='ok', sequence='toutes',
                              energie_pct=round(m2 - m1, 4), n_blocs=len(groupes[1]) + len(groupes[2])))
    else:
        print('  non évaluable (position dans la paire absente ou trop peu de paires).')
    print()
    print('Lecture : un BD-rate positif signifie que k = 8 a besoin de PLUS de bits pour')
    print('la même qualité. À mettre en regard du BD-énergie (section 3) et de l\'énergie')
    print('agrégée (section 2). Le tableau par cellule (section 4) est exploratoire.')

    if sortie_csv:
        chemin = Path(sortie_csv)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        champs = sorted({c for ligne in resultats for c in ligne})
        with chemin.open('w', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=champs)
            writer.writeheader()
            writer.writerows(resultats)
        energie_csv = chemin.with_name(chemin.stem + '_energie.csv')
        if lignes_energie:
            with energie_csv.open('w', newline='', encoding='utf-8') as handle:
                writer = csv.DictWriter(handle, fieldnames=list(lignes_energie[0]))
                writer.writeheader()
                writer.writerows(lignes_energie)
        print(f'\nécrit : {chemin}' + (f' et {energie_csv}' if lignes_energie else ''))
    return resultats, lignes_energie


# ----------------------------------------------------------------- autotest
def autotest():
    """Verifie la methode SANS donnees de mesure. Doit passer sur toute machine."""
    ok = True

    def verifier(nom, condition, detail=''):
        nonlocal ok
        print(('  OK   ' if condition else '  ÉCHEC') + f' {nom}' + (f' — {detail}' if detail else ''))
        ok = ok and condition

    print('Autotest de la méthode BD-rate\n')

    # 1. Une courbe identique a elle-meme : BD-rate exactement nul.
    d = [0.20, 0.35, 0.60, 1.00, 1.70]
    p = [62.0, 65.0, 67.5, 69.4, 71.0]
    taux, _ = bd_rate(d, p, d, p, 'identique')
    verifier('courbe identique -> BD-rate = 0', abs(taux) < 1e-9, f'{taux:.2e} %')
    verifier('courbe identique -> BD-PSNR = 0', abs(bd_psnr(d, p, d, p)) < 1e-9)

    # 2. Debit multiplie par 1,10 a qualite egale -> BD-rate = +10 %.
    d10 = [x * 1.10 for x in d]
    taux, _ = bd_rate(d, p, d10, p, '+10 %')
    verifier('debit x1,10 -> BD-rate = +10 %', abs(taux - 10.0) < 1e-6, f'{taux:+.6f} %')

    # 3. Debit reduit de 20 % -> BD-rate = -20 %.
    d80 = [x * 0.80 for x in d]
    taux, _ = bd_rate(d, p, d80, p, '-20 %')
    verifier('debit x0,80 -> BD-rate = -20 %', abs(taux + 20.0) < 1e-6, f'{taux:+.6f} %')

    # 4. Antisymetrie : echanger les courbes doit inverser le sens.
    a, _ = bd_rate(d, p, d10, p)
    b, _ = bd_rate(d10, p, d, p)
    verifier('antisymétrie', abs((1 + a / 100) * (1 + b / 100) - 1) < 1e-9)

    # 5. PSNR decale de +1 dB a debit egal -> BD-PSNR = +1 dB.
    p1 = [x + 1.0 for x in p]
    verifier('PSNR +1 dB -> BD-PSNR = +1 dB', abs(bd_psnr(d, p, d, p1) - 1.0) < 1e-9)

    # 6. Les refus doivent se declencher.
    for nom, args_ in [
            ('moins de 4 points', ([0.2, 0.4, 0.8], [60.0, 65.0, 69.0],
                                   [0.2, 0.4, 0.8], [60.0, 65.0, 69.0])),
            ('PSNR non monotone', (d, [62.0, 65.0, 64.0, 69.4, 71.0], d, p)),
            ('plages disjointes', (d, p, d, [x + 50 for x in p]))]:
        try:
            bd_rate(*args_, etiquette=nom)
            verifier(f'refus : {nom}', False, 'aucun refus levé')
        except RefusBD as refus:
            verifier(f'refus : {nom}', True, str(refus)[:60])

    # 7. PCHIP : exacte sur un polynome de degre <= 3 ? (non, mais proche)
    #    et surtout, elle ne doit pas osciller : une entree monotone donne
    #    une integrale comprise entre les rectangles min et max.
    xs = [0.0, 1.0, 2.0, 3.0, 4.0]
    ys = [0.0, 1.0, 1.1, 1.2, 5.0]
    aire = integrale_pchip(xs, ys, 0.0, 4.0)
    verifier('PCHIP ne dépasse pas (pas d oscillation)', 0.0 <= aire <= 5.0 * 4.0, f'{aire:.3f}')

    # 7 bis. Intervalle de variance nulle : une vraie valeur (0.0), pas « absent ».
    verifier('IC95 d\'un echantillon constant = 0.0 (et non None)',
             ic95([5.0, 5.0, 5.0]) == 0.0 and ic95([5.0]) is None)
    verifier('quantile de Student a 2 ddl = 4,303 (pas 1,96)', abs(t975(2) - 4.303) < 1e-9)

    # 8. Comparaison a SciPy si disponible (la reference de fait).
    try:
        from scipy.interpolate import PchipInterpolator
        import numpy as np
        xs2 = np.array(d, float)
        ys2 = np.array(p, float)
        attendu = PchipInterpolator(xs2, ys2).integrate(d[0], d[-1])
        obtenu = integrale_pchip(d, p, d[0], d[-1])
        verifier('intégrale PCHIP == SciPy', abs(attendu - obtenu) < 1e-9,
                 f'{obtenu:.9f} contre {attendu:.9f}')
        from scipy import stats as sps
        pire = max(abs(t975(n) - sps.t.ppf(0.975, n)) for n in range(1, 201))
        verifier('quantile de Student == SciPy (1 a 200 ddl)', pire < 1e-3, f'écart max {pire:.2e}')
    except ImportError:
        print('  (SciPy absent : comparaison à la référence non faite)')

    print('\n' + ('Tous les contrôles passent.' if ok else 'DES CONTRÔLES ONT ÉCHOUÉ.'))
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--lot', type=Path, help='dossier produit par run_tmc2_k_bdrate_campaign.py')
    p.add_argument('--csv', type=Path, help='où écrire le tableau des résultats')
    p.add_argument('--allow-nondeterministic', action='store_true',
                   help='continuer même si le flux ou la qualité diffèrent entre les blocs')
    p.add_argument('--autotest', action='store_true', help='vérifier la méthode sans données')
    args = p.parse_args()
    if args.autotest:
        return autotest()
    if not args.lot:
        p.error('indiquer --lot ou --autotest')
    analyser(args.lot, args.csv, tolerer_non_determinisme=args.allow_nondeterministic)
    return 0


if __name__ == '__main__':
    sys.exit(main())
