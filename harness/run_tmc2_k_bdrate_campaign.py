#!/usr/bin/env python3
"""Campagne BD-rate : k = 8 contre k = 16, sur les 5 points de debit CTC.

POURQUOI CETTE CAMPAGNE
-----------------------
Le suivi du 23/11 affirme : « passer k de 16 a 8 economise 4 a 6 % d'energie
de l'encodeur, sans changer la qualite, pour +1 % de debit ». Cette phrase
n'est pas defendable telle quelle : elle est mesuree a UN SEUL point de debit
(r3, avec perte). Un relecteur repondra que la qualite n'est pas « inchangee »
si le flux grossit de 1 % : on l'a rachetee avec des bits.

La reponse standard est le BD-rate (Bjontegaard) : le surcout de debit A
QUALITE EGALE, mesure sur plusieurs points de debit. Il faut au moins
4 points ; le CTC en definit 5 (r1 a r5).

DEUX QUESTIONS, DEUX COUTS
--------------------------
Cette campagne repond a deux questions qui n'ont PAS le meme cout :

  1. BD-rate : combien de bits en plus, a qualite egale ?
     Le flux et le PSNR sont DETERMINISTES (un seul flux par cellule, verifie
     sur les 240 encodages du 15/11 et les 216 du 21/11). UNE passe suffit :
     4 sequences x 5 points x 2 valeurs de k = 40 encodages.

  2. Energie : combien d'energie en moins ?
     L'energie, elle, VARIE d'une repetition a l'autre. Sur le lot du 15/11
     (energie du processus complet, r3, 5 blocs), l'ecart apparie k=8 contre
     k=16 a un ecart-type de 1,60 / 1,86 / 2,18 / 3,81 points (longdress /
     loot / redandblack / soldier ; 2,48 en poolant). Avec 3 repetitions,
     l'IC a 95 % d'UNE cellule fait donc de +-4 a +-9 points : il contient
     zero meme si l'effet est reel. C'est pourquoi :
       - le defaut est de 5 BLOCS (200 encodages) ;
       - les deux membres d'une paire (k=16, k=8) sont mesures L'UN APRES
         L'AUTRE (voir build_plan) ;
       - l'estimation PRINCIPALE est AGREGEE sur toutes les cellules
         (bdrate_k.py) ; le tableau par cellule est exploratoire.

ORDRE DE GRANDEUR ATTENDU DE L'ENERGIE
--------------------------------------
Cette campagne mesure l'energie du PROCESSUS COMPLET (RAPL, metriques
comprises). Sur le lot du 15/11, k=8 la fait baisser de 2,95 % en moyenne
sur les 4 sequences (r3), et de 3,9 a 5,8 % sur longdress et soldier au 21/11.
Les « 4 a 6 % » du suivi sont l'energie de l'ENCODEUR seul (somme de 7
etapes), pas celle du processus : ne pas s'attendre a ce chiffre ici.

CE QUE FAIT CE SCRIPT
---------------------
Pour chaque sequence, chaque point de debit r1..r5 et k dans {16, 8} :
une execution, repetee sur N blocs. Un bloc = une passe complete sur toutes
les cellules (sequence, point de debit), dans un ordre aleatoire.

  4 sequences x 5 points x 2 valeurs de k x 5 blocs = 200 executions
  (~10 h : 60 s d'encodage + 120 s de refroidissement par execution, comme l'annonce
  --dry-run ; --sequences, --rate-points et --blocks ajustent ;
  --blocks 1 = 40 executions, ~2 h, suffit au BD-rate)

CE QU'IL NE FAIT PAS, VOLONTAIREMENT
------------------------------------
- Il ne calcule PAS le BD-rate : c'est le role de
  `analysis/bdrate_k.py`, qui lit le results.csv produit ici. Mesurer et
  analyser sont separes pour que l'analyse soit rejouable sans machine.
- Il ne modifie AUCUN fichier existant du depot. Il importe
  `run_tmc2_repeated_energy_ci` (les sequences, la construction de la
  commande, les parseurs de log, l'echantillonneur RAPL PackageSampler,
  appele comme le fait run_tmc2_native_substages ligne ~348).
- Il n'active PAS l'instrumentation native par defaut (ENERGYMAP_NATIVE=0) :
  on mesure ici l'energie du PROCESSUS, pas les sous-etapes, et
  l'instrumentation coute ~5 % de temps sans rien apporter au BD-rate.
  `--native` la reactive. Le binaire par defaut est celui de ton script natif
  (<tmc2-root>/bin/PccAppEncoder) ; HMLIB est actif par defaut, comme au 21/11
  (`--no-hmlib` pour l'ecarter).

CE QUI EST MESURE, ET CE QUI NE L'EST PAS
-----------------------------------------
- Energie : compteur RAPL du paquet, sur tout le processus (metriques
  comprises). Ce n'est pas une prise murale.
- Qualite : PSNR geometrie (p2point) et couleur (Y, U, V), lus dans le log.
  Deterministe : deux executions identiques donnent le meme flux.
- Debit : octets du flux / nombre de points (bpp).
- Le QP n'est PAS impose par nous : chaque point de debit CTC fixe le sien
  (r1 : 32/42 ... r5 : 16/22). On ne surcharge QUE nnNormalEstimation.
- PERIMETRE : UNE image par sequence, all-intra, 4 sequences, 1 machine,
  1 fil. Ce n'est PAS un BD-rate CTC complet (qui porte sur des sequences
  dynamiques) : c'est un BD-rate intra a une image.

PAIRES ADJACENTES
-----------------
Dans un bloc, on tire au sort l'ORDRE DES CELLULES, puis, dans chaque cellule,
l'ordre de k = 16 et k = 8, qui sont lances l'un APRES l'autre. L'ecart entre
les deux membres d'une paire est alors d'environ 3 minutes (44 s d'encodage +
120 s de refroidissement). Melanger toutes les executions d'un bloc, comme le
faisaient nos lots precedents, laissait en moyenne 37 minutes entre les deux
membres (jusqu'a 90) : toute derive lente (ventilateur, temperature ambiante,
autre processus) entrait directement dans la difference appariee. Simulation
(derive lineaire, marche aleatoire, marche) : l'ecart-type de la difference
apparie est divise par 1,5 a 2,8. L'ordre INTERIEUR a la paire est tire au
sort pour qu'un eventuel effet d'ordre (le 2e encodage part d'un processeur
plus chaud) ne biaise pas le resultat ; bdrate_k.py le mesure et le signale.

PRECAUTIONS REPRISES DU LOT DU 21/11
------------------------------------
- Un seul fil d'execution (nbThread=1), comme tous nos lots.
- Refroidissement entre executions, et verification que le flux produit
  est non vide.
- Chaque execution verifie dans son propre log que les parametres effectifs
  sont bien ceux demandes (meme garde que le lot natif).
- « success » veut dire « utilisable par l'analyse » : code 0, parametres conformes, flux
  non vide, PSNR geometrie ET couleur Y finis dans le journal, energie RAPL strictement
  positive (si le compteur est actif). Sinon l'execution est « failed », la raison est dans
  status_detail, le script le signale tout de suite (code de sortie 1) et --resume la rejoue.
- Les joules de deux lots differents ne se comparent pas : tout est
  compare PAR BLOC a l'interieur de CE lot.
- Les fichiers intermediaires et les reconstructions (plusieurs Mo par
  execution) sont SUPPRIMES apres lecture du log pour les executions reussies :
  seuls le flux final et son empreinte sont conserves. `--keep-reconstructions`
  les garde (le script verifie alors l'espace disque).

UTILISATION
-----------
    # verifier le plan sans rien executer (aucune machine requise)
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir /tmp/essai --dry-run

    # verifier la MACHINE (encodeur, configs, nuages de points, compteur RAPL,
    # espace disque) : quelques secondes, aucun encodage
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_v1 --check

    # pilote : 1 sequence, 1 bloc (10 executions, ~30 min)
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_pilot --sequences longdress --blocks 1

    # BD-rate seul : 1 bloc, 4 sequences (40 executions, ~2 h)
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_bd --blocks 1

    # campagne complete BD-rate + energie : 5 blocs (200 executions, ~10 h)
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_v1

    # REPRISE apres un arret (plantage, Ctrl-C, erreur du compteur RAPL) :
    # la MEME commande, plus --resume. Les executions reussies sont conservees
    # et sautees ; seules les autres sont rejouees.
    python harness/run_tmc2_k_bdrate_campaign.py --output-dir data/k_bdrate_v1 --resume

    # puis l'analyse (sur n'importe quelle machine)
    python analysis/bdrate_k.py --lot data/k_bdrate_v1

REPRISE ET SECURITE DES DONNEES
-------------------------------
- results.csv est ecrit ligne par ligne : un arret ne perd que l'execution en
  cours.
- Relancer SANS --resume dans un dossier qui contient deja des resultats est
  REFUSE (comme dans run_tmc2_native_substages.py) : on ne melange pas deux
  campagnes par accident.
- Avec --resume : le plan est relu dans plan.csv (il fait foi, il n'est pas
  recalcule), les executions reussies sont sautees, les echecs sont archives
  dans echecs.csv (avec leur journal renomme) puis rejoues. results.csv ne
  contient donc jamais deux lignes pour un meme run_id.
- Une reprise est REFUSEE si le binaire de l'encodeur a change depuis le
  debut (un lot ne doit pas melanger deux binaires), ou si --native, --hmlib
  ou la disponibilite du compteur d'energie different.
- Une erreur du compteur RAPL, un depassement de delai ou une erreur de
  lancement ARRETENT la campagne proprement : echantillonneur ferme, lignes
  deja ecrites conservees, message de reprise. Le compteur est considere
  invalide apres une erreur (voir base.PackageSampler) : continuer ne
  donnerait que des executions sans energie.

Codes de sortie : 0 tout est reussi ; 1 des executions ont echoue (rejouables
avec --resume) ; 2 refus de demarrer (verification, dossier non vide, ...) ;
3 arret sur erreur ; 130 interruption clavier.

Python standard uniquement pour l'execution. SciPy n'est PAS requis ici.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tmc2_repeated_energy_ci as base

ROOT = Path(__file__).resolve().parents[1]

# Les 5 points de debit CTC (N17229). Les QP viennent de CES fichiers,
# on ne les impose jamais nous-memes.
RATE_POINTS = list(base.CASE3_RATES)            # ctc-r1 .. ctc-r5
# Le parametre etudie et ses deux valeurs : la reference du CTC et notre candidat.
PARAM = 'nnNormalEstimation'
K_REFERENCE = 16
K_CANDIDATE = 8

# Champs ajoutes a ceux de base.RESULT_FIELDS (meme esprit que le lot natif).
EXTRA_FIELDS = ['block_id', 'k', 'is_reference', 'parameter', 'parameter_value',
                'nbThread', 'rapl_read_mode', 'bitstream_sha256', 'energy_available',
                'parameter_validation', 'native_enabled', 'cooldown_s',
                'order_in_block', 'pair_position', 'status_detail']
RESULT_FIELDS = list(base.RESULT_FIELDS) + EXTRA_FIELDS

PLAN_FIELDS = ['run_id', 'block_id', 'order_in_block', 'pair_position', 'sequence',
               'frame', 'rate_point', 'k', 'is_reference']


def write_csv(path, rows, fields=None):
    """Ecrit un CSV avec un ordre de colonnes stable (vide = fichier non cree)."""
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields or list(rows[0]),
                                extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def write_row(path, row, fields):
    """Ajoute une ligne (en-tete a la premiere ecriture), sans passer par
    l'enveloppe de base.append_csv qui reecrirait les colonnes de QP."""
    path.parent.mkdir(parents=True, exist_ok=True)
    nouveau_fichier = not path.exists()
    with path.open('a', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction='ignore')
        if nouveau_fichier:
            writer.writeheader()
        writer.writerow(row)


def lire_csv(chemin):
    with Path(chemin).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def charger_plan(chemin):
    """Relit plan.csv. En reprise, le plan ECRIT fait foi : on ne le recalcule pas
    (une autre version de Python pourrait melanger autrement avec la meme graine)."""
    jobs = []
    for r in lire_csv(chemin):
        jobs.append(dict(run_id=r['run_id'], block_id=int(r['block_id']),
                         order_in_block=int(r['order_in_block']),
                         pair_position=int(r.get('pair_position') or 0), sequence=r['sequence'],
                         frame=int(r['frame']), rate_point=r['rate_point'],
                         k=int(r['k']), is_reference=int(r['is_reference'])))
    return jobs


def verifier_plan(jobs):
    """Controles de coherence du plan. Renvoie la liste des problemes (vide = ok).

    Chaque cellule (sequence, point de debit, k) doit exister exactement une
    fois par bloc, et chaque (sequence, point de debit) doit avoir ses DEUX
    valeurs de k dans chaque bloc : sinon la comparaison par bloc est bancale.
    On le verifie AVANT de lancer six heures de calcul, sur le plan neuf comme
    sur un plan relu.
    """
    problemes = []
    if not jobs:
        return ['plan vide']
    ids = [j['run_id'] for j in jobs]
    if len(set(ids)) != len(ids):
        problemes.append('run_id en double dans le plan')
    for j in jobs:
        if j['sequence'] not in base.SEQUENCES:
            problemes.append(f'sequence inconnue : {j["sequence"]}')
        elif j['frame'] != base.SEQUENCES[j['sequence']]['frame']:
            problemes.append(f'image {j["frame"]} inattendue pour {j["sequence"]}')
        if j['rate_point'] not in RATE_POINTS:
            problemes.append(f'point de debit inconnu : {j["rate_point"]}')
        if j['k'] not in (K_REFERENCE, K_CANDIDATE):
            problemes.append(f'k inattendu : {j["k"]}')
        if j['is_reference'] != int(j['k'] == K_REFERENCE):
            problemes.append(f'is_reference incoherent pour {j["run_id"]}')
    attendu = None
    for bloc in sorted({j['block_id'] for j in jobs}):
        cellules = [(j['sequence'], j['rate_point'], j['k']) for j in jobs if j['block_id'] == bloc]
        if len(cellules) != len(set(cellules)):
            problemes.append(f'bloc {bloc} : cellule en double')
        if attendu is None:
            attendu = set(cellules)
        elif set(cellules) != attendu:
            problemes.append(f'bloc {bloc} : cellules differentes de celles du premier bloc')
        valeurs = defaultdict(set)
        for sequence, rate, k in cellules:
            valeurs[(sequence, rate)].add(k)
        for cle, ks in sorted(valeurs.items()):
            if ks != {K_REFERENCE, K_CANDIDATE}:
                problemes.append(f'bloc {bloc} {cle} : valeurs de k incompletes {sorted(ks)}')
        # les deux membres d'une paire doivent etre CONSECUTIFS : c'est ce qui rend la derive
        # thermique negligeable dans leur difference
        membres = defaultdict(list)
        for j in jobs:
            if j['block_id'] == bloc:
                membres[(j['sequence'], j['rate_point'])].append(j)
        for cle, js in sorted(membres.items()):
            if len(js) != 2:
                continue
            ordres = sorted(j['order_in_block'] for j in js)
            if ordres[1] - ordres[0] != 1:
                problemes.append(f'bloc {bloc} {cle} : les deux membres de la paire ne sont pas consecutifs')
            if sorted(j['pair_position'] for j in js) != [1, 2]:
                problemes.append(f'bloc {bloc} {cle} : pair_position doit valoir 1 et 2')
            premier = min(js, key=lambda j: j['order_in_block'])
            if premier['pair_position'] != 1:
                problemes.append(f'bloc {bloc} {cle} : pair_position incoherent avec order_in_block')
    return sorted(set(problemes))


def verifier_resultats(lignes, jobs):
    """results.csv existant contre le plan : pas de doublon, pas d'intrus."""
    problemes = []
    ids_plan = {j['run_id'] for j in jobs}
    for run_id, n in Counter(l['run_id'] for l in lignes if l.get('status') == 'success').items():
        if n > 1:
            problemes.append(f'run_id reussi en double dans results.csv : {run_id} ({n} lignes)')
    for run_id in sorted({l['run_id'] for l in lignes} - ids_plan):
        problemes.append(f'run_id de results.csv absent du plan : {run_id}')
    return problemes


def archiver_echecs(out, lignes):
    """Deplace les executions non reussies vers echecs.csv et reecrit results.csv.

    Un echec rejoue ne doit pas laisser deux lignes pour le meme run_id ; mais
    sa ligne et son journal sont des diagnostics precieux : on les GARDE, dans
    echecs.csv, le journal etant renomme pour ne pas etre ecrase par le rejeu.
    """
    echecs = [l for l in lignes if l.get('status') != 'success']
    gardees = [l for l in lignes if l.get('status') == 'success']
    if not echecs:
        return gardees
    horodatage = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    archives = []
    for ligne in echecs:
        ligne = dict(ligne)
        journal = Path(ligne.get('log_file') or '')
        if journal.is_file():
            cible = journal.with_name(f'{journal.stem}.echec-{horodatage}{journal.suffix}')
            try:
                journal.rename(cible)
                ligne['log_file'] = str(cible)
            except OSError:
                pass
        ligne['archive_utc'] = horodatage
        archives.append(ligne)
    for ligne in archives:
        write_row(out / 'echecs.csv', ligne, RESULT_FIELDS + ['archive_utc'])
    # reecriture atomique : un arret ici ne laisse jamais un results.csv tronque
    temporaire = out / 'results.csv.tmp'
    with temporaire.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_FIELDS, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(gardees)
    os.replace(temporaire, out / 'results.csv')
    return gardees


def build_plan(sequences, rate_points, blocks, seed):
    """Un bloc = une passe sur TOUTES les cellules (sequence, point de debit).

    Dans une cellule, k = 16 et k = 8 sont mesures L'UN APRES L'AUTRE, dans un
    ordre aleatoire : les deux membres d'une paire sont separes d'environ
    3 minutes, pas de plusieurs dizaines. Melanger toutes les executions d'un
    bloc laissait en moyenne 37 minutes entre eux (jusqu'a 90) : toute derive
    lente entrait directement dans la difference appariee. L'ordre INTERIEUR a
    la paire est tire au sort pour qu'un effet d'ordre ne biaise pas le
    resultat (bdrate_k.py le mesure).
    """
    rng = random.Random(seed)
    jobs = []
    for block in range(1, blocks + 1):
        cellules = [(seq, rate) for seq in sequences for rate in rate_points]
        rng.shuffle(cellules)
        ordre = 0
        for seq, rate in cellules:
            valeurs = [K_REFERENCE, K_CANDIDATE]
            rng.shuffle(valeurs)
            for position, k in enumerate(valeurs, start=1):
                ordre += 1
                jobs.append(dict(
                    run_id=f'bdrate_{len(jobs) + 1:04d}_{seq}_{rate}_k{k}_b{block}',
                    block_id=block,
                    order_in_block=ordre,
                    pair_position=position,
                    sequence=seq,
                    frame=base.SEQUENCES[seq]['frame'],
                    rate_point=rate,
                    k=k,
                    is_reference=int(k == K_REFERENCE),
                ))
    return jobs


# Un parametre effectif est imprime par TMC2 sous la forme «   nom   valeur ».
def parameter_mismatches(log_text, job):
    """Verifie dans le log que les parametres EFFECTIFS sont ceux demandes.

    On verifie k (que nous imposons) et les deux QP (que le point de debit
    impose). Si TMC2 a lu une autre valeur, la cellule est fausse et la
    ligne est marquee « failed » : mieux vaut perdre une execution que
    publier une comparaison faussee.
    """
    attendu = {PARAM: job['k'],
               'geometryQP': base.CASE3_QP[job['rate_point']]['geometry_qp'],
               'attributeQP': base.CASE3_QP[job['rate_point']]['attribute_qp'],
               'occupancyPrecision': base.CASE3_QP[job['rate_point']]['occupancy_precision']}
    mismatches = []
    for nom, valeur in attendu.items():
        found = re.findall(rf'^\s*{nom}\s+(-?\d+)\s*$', log_text, re.M)
        if not found:
            mismatches.append(f'{nom}=absent')
        elif int(found[-1]) != int(valeur):
            mismatches.append(f'{nom}={found[-1]}!={valeur}')
    return mismatches


def make_sampler(args):
    """Echantillonneur RAPL de base.py, ou None si le compteur est absent.

    base.PackageSampler(root, mode, power_bound) est la MEME classe que celle
    du lot du 21/11 (run_tmc2_native_substages l'appelle a sa ligne ~348) :
    meme lecture, memes unites, meme detection du rebouclage du compteur.
    Elle leve RuntimeError si aucun domaine RAPL n'existe, et il faut
    l'arreter avec close() a la fin de la campagne.
    """
    try:
        return base.PackageSampler(args.rapl_root, 'direct', args.power_bound_w), None
    except (RuntimeError, OSError) as erreur:
        return None, str(erreur)


def preflight(args, jobs):
    """Verifications qui ne coutent AUCUN encodage. Renvoie la liste des problemes.

    Reprend l'esprit du preflight de run_tmc2_native_substages.py : mieux vaut
    echouer en une seconde avec une phrase claire qu'au bout d'une heure.
    """
    problemes = []
    encodeur = args.tmc2_root / 'bin' / 'PccAppEncoder'
    if not encodeur.is_file():
        problemes.append(f'encodeur introuvable : {encodeur}')
    elif args.native and b'ENERGYMAP_NATIVE|' not in encodeur.read_bytes():
        problemes.append('--native demande, mais le binaire ne contient pas l instrumentation')
    if not args.build_dir.is_dir():
        problemes.append(f'repertoire d execution introuvable : {args.build_dir}')
    if not Path(args.time_binary).is_file():
        problemes.append(f'/usr/bin/time introuvable : {args.time_binary}')
    # les commandes utilisent des chemins relatifs au repertoire d'execution : ../cfg/...
    cfg = args.build_dir / '..' / 'cfg'
    fichiers = [cfg / 'common' / base.COMMON_CFG, cfg / 'condition' / base.CASE3_CONDITION_CFG]
    fichiers += [cfg / 'rate' / f'{r}.cfg' for r in sorted({j['rate_point'] for j in jobs})]
    fichiers += [cfg / 'sequence' / f'{base.SEQUENCES[s]["cfg"]}.cfg'
                 for s in sorted({j['sequence'] for j in jobs})]
    for chemin in fichiers:
        if not chemin.is_file():
            problemes.append(f'configuration introuvable : {chemin}')
    taille_max = 0
    for sequence, frame in sorted({(j['sequence'], j['frame']) for j in jobs}):
        ply = base.get_input_ply(args.dataset_root, sequence, frame)
        if not base.get_point_count(ply):
            problemes.append(f'nuage de points illisible ou absent : {ply}')
        else:
            taille_max = max(taille_max, ply.stat().st_size)
    # Une execution ecrit une reconstruction et des fichiers intermediaires de l'ordre de
    # deux fois la taille du nuage d'entree. Supprimes apres chaque execution reussie, il en
    # faut pour UNE execution ; conserves (--keep-reconstructions), pour TOUTES.
    if taille_max:
        executions = len(jobs) if getattr(args, 'keep_reconstructions', False) else 1
        besoin = executions * taille_max * 3
        libre = shutil.disk_usage(args.output_dir).free
        if libre < besoin:
            problemes.append(f'espace disque insuffisant dans {args.output_dir} : '
                             f'{libre / 2 ** 30:.1f} Go libres, environ {besoin / 2 ** 30:.1f} Go necessaires')
    return problemes


def verifier_rapl(sampler):
    """Le compteur doit avancer ; sinon la campagne n'aurait aucune mesure d'energie."""
    avant = sampler.snapshot()
    time.sleep(0.05)
    apres = sampler.snapshot()
    if getattr(sampler, 'error', None):
        return str(sampler.error)
    energie = base.calculate_rapl_energy(avant, apres)
    if not avant or not apres or energie is None or energie <= 0:
        return 'le compteur RAPL n avance pas ou ne se lit pas'
    return None


# Une execution n'est utilisable par l'analyse que si ces deux PSNR (geometrie et couleur Y) sont finis.
METRIQUES_REQUISES = ('psnr_p2point', 'psnr_y')


def raisons_d_echec(code, mismatches, octets, points, metriques, sampler_present, energie):
    """Pourquoi une execution n'est PAS utilisable par l'analyse (liste vide = utilisable).

    « success » doit vouloir dire « l'analyse pourra s'en servir ». Une execution qui rend 0 mais
    dont le journal n'a ni PSNR ni energie laisserait un trou decouvert seulement a l'analyse, apres
    des heures. Marquee en echec, elle est signalee tout de suite (code de sortie 1) et rejouee par
    --resume ; la raison est dans la colonne status_detail.
    """
    raisons = []
    if code != 0:
        raisons.append(f'code de retour {code}')
    if mismatches:
        raisons.append('parametres effectifs differents de ceux demandes')
    if not octets:
        raisons.append('flux absent ou vide')
    if not points:
        raisons.append('nombre de points du nuage inconnu')
    manquantes = [nom for nom in METRIQUES_REQUISES
                  if metriques.get(nom) is None or not math.isfinite(metriques[nom])]
    if manquantes:
        raisons.append('metriques absentes ou non finies dans le journal : ' + ', '.join(manquantes))
    if sampler_present and (energie is None or energie <= 0):
        raisons.append('energie RAPL absente ou nulle')
    return raisons


def execute(job, args, out, sampler):
    """Une execution : commande, mesure, extraction, verifications."""
    qp = base.CASE3_QP[job['rate_point']]
    # ATTENTION : base.build_tmc2_command est enveloppe (ligne ~360 de
    # run_tmc2_repeated_energy_ci.py). L'enveloppe ajoute APRES tous les
    # fichiers de configuration : --geometryQP, --attributeQP,
    # --iterationCountRefineSegmentation, --nnNormalEstimation, puis
    # --occupancyPrecision=4 EN DUR. Ces options ecrasent donc le fichier du
    # point de debit. Si on la laissait faire, les cinq points de debit
    # seraient encodes avec les QP de la baseline (ceux de r3) et r5 avec une
    # precision d'occupation de 4 au lieu de 2 : les cinq points seraient
    # identiques et le BD-rate n'aurait aucun sens.
    # On remplit donc CURRENT avec les valeurs DU POINT DE DEBIT, et on corrige
    # la precision d'occupation apres coup.
    base.CURRENT = dict(
        job,
        iterationCountRefineSegmentation=base.BASELINE['iterationCountRefineSegmentation'],
        nnNormalEstimation=job['k'],
        geometryQP=qp['geometry_qp'],
        attributeQP=qp['attribute_qp'],
        nbThread=1,
        rapl_read_mode='direct' if sampler else 'unavailable')
    stream = out / 'bitstreams' / f'{job["run_id"]}.bin'
    reconstruction = out / 'bitstreams' / f'{job["run_id"]}_%i.ply'
    stream.parent.mkdir(parents=True, exist_ok=True)

    command = base.build_tmc2_command(
        args.dataset_root, job['sequence'], job['frame'],
        base.CASE3_CONDITION_CFG, f'{job["rate_point"]}.cfg',
        stream, reconstruction, True)
    command[0] = str(args.tmc2_root / 'bin' / 'PccAppEncoder')
    # L'enveloppe a mis --occupancyPrecision=4 en dur : on le remplace par la
    # valeur du point de debit (2 pour r5).
    attendue = f'--occupancyPrecision={qp["occupancy_precision"]}'
    command = [attendue if c.startswith('--occupancyPrecision=') else c for c in command]
    assert attendue in command, 'occupancyPrecision absent de la commande'
    assert sum(c.startswith('--nnNormalEstimation=') for c in command) == 1
    assert f'--nnNormalEstimation={job["k"]}' in command
    assert f'--geometryQP={qp["geometry_qp"]}' in command
    assert f'--attributeQP={qp["attribute_qp"]}' in command
    if args.hmlib:
        command.extend(['--videoEncoderGeometryCodecId=HMLIB',
                        '--videoEncoderAttributeCodecId=HMLIB',
                        '--videoEncoderOccupancyCodecId=HMLIB'])

    env = dict(os.environ, ENERGYMAP_NATIVE='1' if args.native else '0',
               ENERGYMAP_RAPL_ROOT=str(args.rapl_root))
    log_path = out / 'logs' / f'{job["run_id"]}.log'
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with (out / 'commands.jsonl').open('a', encoding='utf-8') as handle:
        handle.write(json.dumps(dict(run_id=job['run_id'],
                                     cwd=str(args.build_dir),
                                     argv=command)) + '\n')

    before = sampler.snapshot() if sampler else None
    start = time.monotonic()
    with log_path.open('w', encoding='utf-8', errors='replace') as log:
        proc = subprocess.Popen(base.build_timed_command(command, args.time_binary),
                                cwd=args.build_dir, env=env, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = proc.wait(timeout=args.run_timeout)
        except (KeyboardInterrupt, subprocess.TimeoutExpired):
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            raise
    wall = time.monotonic() - start
    after = sampler.snapshot() if sampler else None
    if sampler and getattr(sampler, 'error', None):
        raise RuntimeError(sampler.error)

    text = log_path.read_text(errors='replace')
    mismatches = parameter_mismatches(text, job)
    points = base.get_point_count(
        base.get_input_ply(args.dataset_root, job['sequence'], job['frame']))
    sizes = base.extract_component_sizes(text)
    cpu = base.extract_cpu_times(text)
    octets = stream.stat().st_size if stream.exists() else None
    metriques = base.extract_metrics(text)
    energie = base.calculate_rapl_energy(before, after) if sampler else None
    raisons = raisons_d_echec(code, mismatches, octets, points, metriques,
                              sampler is not None, energie)

    row = {k_: '' for k_ in RESULT_FIELDS}
    row.update(
        run_id=job['run_id'], timestamp_utc=datetime.now(timezone.utc).isoformat(),
        case='case3_lossy', sequence=job['sequence'], frame=job['frame'],
        rate_point=job['rate_point'], geometry_qp=qp['geometry_qp'],
        attribute_qp=qp['attribute_qp'], occupancy_precision=qp['occupancy_precision'],
        return_code=code,
        status='success' if not raisons else 'failed',
        status_detail='; '.join(raisons),
        process_wall_s_including_metrics=base.format_value(wall, 3),
        cpu_user_s=base.format_value(cpu['cpu_user_s'], 3),
        cpu_system_s=base.format_value(cpu['cpu_system_s'], 3),
        cpu_total_s=base.format_value(cpu['cpu_total_s'], 3),
        rapl_package_energy_j=base.format_value(energie, 6) if sampler else '',
        input_points=points if points is not None else '',
        bitstream_bytes=octets if octets is not None else '',
        log_file=str(log_path), bitstream_file=str(stream),
        block_id=job['block_id'], k=job['k'], is_reference=job['is_reference'],
        parameter=PARAM, parameter_value=job['k'], nbThread=1,
        rapl_read_mode='direct' if sampler else 'unavailable_timing_only',
        bitstream_sha256=hashlib.sha256(stream.read_bytes()).hexdigest() if stream.exists() else '',
        energy_available=int(sampler is not None),
        parameter_validation='ok' if not mismatches else ','.join(mismatches),
        native_enabled=int(bool(args.native)), cooldown_s=args.cooldown,
        order_in_block=job.get('order_in_block', ''), pair_position=job.get('pair_position', ''))
    for nom, valeur in metriques.items():
        row[nom] = base.format_value(valeur, 4)
    for nom in ('occupancy', 'geometry', 'attribute'):
        row[nom + '_bytes_from_log'] = sizes[nom + '_bytes'] if sizes[nom + '_bytes'] is not None else ''
        row[nom + '_bpp'] = base.format_value(base.calculate_bpp(sizes[nom + '_bytes'], points))
    row['total_bpp'] = base.format_value(base.calculate_bpp(octets, points))
    # Les reconstructions et fichiers intermediaires pesent plusieurs Mo par execution
    # (des Go sur toute la campagne) et ne servent a rien apres la lecture du log : le
    # PSNR et les tailles sont deja dans le journal. On garde le flux final (son empreinte
    # est dans le CSV) et on garde TOUT pour une execution echouee, qui sera diagnostiquee.
    if row['status'] == 'success' and not getattr(args, 'keep_reconstructions', False):
        for fichier in (out / 'bitstreams').glob(f'{job["run_id"]}_*'):
            try:
                fichier.unlink()
            except OSError:
                pass
    return row


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--tmc2-root', type=Path, default=ROOT / 'mpeg-pcc-tmc2-clean_copy',
                   help='racine TMC2 (contient bin/PccAppEncoder)')
    p.add_argument('--build-dir', type=Path, default=None,
                   help='repertoire d execution ; defaut : <tmc2-root>/build-native')
    p.add_argument('--dataset-root', type=Path, default=ROOT.parent / 'datasets')
    p.add_argument('--sequences', nargs='+', default=sorted(base.SEQUENCES),
                   choices=sorted(base.SEQUENCES))
    p.add_argument('--rate-points', nargs='+', default=RATE_POINTS, choices=RATE_POINTS)
    p.add_argument('--blocks', type=int, default=5,
                   help='repetitions : un bloc = une passe sur toutes les cellules. Le BD-rate '
                        'n en demande qu un (deterministe) ; l energie en demande davantage : '
                        'a 3 blocs, l IC d une cellule fait +-4 a +-9 points')
    p.add_argument('--keep-reconstructions', action='store_true',
                   help='garder les reconstructions et fichiers intermediaires (plusieurs Mo par execution)')
    p.add_argument('--seed', type=int, default=20261129)
    p.add_argument('--cooldown', type=float, default=120)
    p.add_argument('--run-timeout', type=float, default=3600)
    p.add_argument('--rapl-root', type=Path, default=Path('/sys/class/powercap'))
    p.add_argument('--time-binary', type=Path, default=Path('/usr/bin/time'))
    p.add_argument('--power-bound-w', type=float, default=120,
                   help='borne de puissance pour detecter un rebouclage manque du compteur')
    p.add_argument('--native', action='store_true',
                   help='activer l instrumentation des sous-etapes (+5 %% de temps, inutile au BD-rate)')
    p.add_argument('--hmlib', action='store_true', default=True,
                   help='utiliser HMLIB (defaut, comme le lot du 21/11)')
    p.add_argument('--no-hmlib', dest='hmlib', action='store_false')
    p.add_argument('--allow-no-rapl', action='store_true',
                   help='continuer sans compteur d energie (temps et debit seulement)')
    p.add_argument('--dry-run', action='store_true',
                   help='ecrire le plan et s arreter : aucune execution, aucune machine requise')
    p.add_argument('--check', action='store_true',
                   help='verifier la machine (encodeur, configs, nuages, compteur RAPL) puis s arreter')
    p.add_argument('--resume', action='store_true',
                   help='reprendre une campagne interrompue : relit plan.csv, saute les reussies, rejoue les echecs')
    args = p.parse_args(argv)
    if args.build_dir is None:
        args.build_dir = args.tmc2_root / 'build-native'
    return args


def sha256_fichier(chemin):
    resume = hashlib.sha256()
    with Path(chemin).open('rb') as handle:
        for morceau in iter(lambda: handle.read(1 << 20), b''):
            resume.update(morceau)
    return resume.hexdigest()


def main(argv=None):
    args = parse_args(argv)
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    chemin_resultats, chemin_plan, chemin_manifest = out / 'results.csv', out / 'plan.csv', out / 'manifest.json'

    existantes = lire_csv(chemin_resultats) if chemin_resultats.exists() else []
    if existantes and not args.resume:
        print(f'ERREUR : {chemin_resultats} contient deja {len(existantes)} ligne(s).')
        print('  - pour CONTINUER cette campagne : relancer avec --resume ;')
        print('  - pour en faire une AUTRE : utiliser un nouveau --output-dir.')
        return 2

    reprise = bool(args.resume and chemin_plan.exists())
    jobs = (charger_plan(chemin_plan) if reprise
            else build_plan(args.sequences, args.rate_points, args.blocks, args.seed))
    problemes = verifier_plan(jobs) + (verifier_resultats(existantes, jobs) if existantes else [])
    if problemes:
        print('ERREUR : plan ou resultats incoherents :')
        for probleme in problemes:
            print('  -', probleme)
        return 2
    if not reprise:
        write_csv(chemin_plan, jobs, PLAN_FIELDS)

    reussies = {l['run_id'] for l in existantes if l.get('status') == 'success'}
    a_faire = [j for j in jobs if j['run_id'] not in reussies]
    sequences = sorted({j['sequence'] for j in jobs})
    points = sorted({j['rate_point'] for j in jobs})
    blocs = len({j['block_id'] for j in jobs})
    print(f'{len(jobs)} executions : {len(sequences)} sequence(s) x {len(points)} point(s) de debit '
          f'x 2 valeurs de k x {blocs} bloc(s)')
    if reprise:
        print(f'reprise : plan relu dans {chemin_plan} ; {len(reussies)} deja reussie(s), '
              f'{len(a_faire)} a faire')
    duree = len(a_faire) * (60 + args.cooldown) / 3600
    print(f'estimation grossiere du reste : {duree:.1f} h '
          f'(60 s par encodage + {args.cooldown:.0f} s de refroidissement)')
    if args.dry_run:
        print('--dry-run : rien n a ete execute.')
        return 0
    if not a_faire:
        print('Rien a faire : toutes les executions sont deja reussies.')
        print('Analyse : python analysis/bdrate_k.py --lot', out)
        return 0

    probleme_machine = preflight(args, jobs)
    if probleme_machine:
        print('ERREUR : la machine n est pas prete :')
        for probleme in probleme_machine:
            print('  -', probleme)
        return 2

    sampler = None
    try:
        sampler, raison = make_sampler(args)
        if sampler is None:
            message = 'pas de mesure d energie : ' + str(raison)
            if not args.allow_no_rapl:
                print('ERREUR :', message)
                print('Relancer avec --allow-no-rapl pour ne mesurer que le temps et le debit.')
                return 2
            print('ATTENTION :', message)
        else:
            defaut = verifier_rapl(sampler)
            if defaut:
                if not args.allow_no_rapl:
                    print('ERREUR : compteur RAPL inutilisable :', defaut)
                    print('Relancer avec --allow-no-rapl pour ne mesurer que le temps et le debit.')
                    return 2
                print('ATTENTION : compteur RAPL inutilisable :', defaut)
                sampler.close()
                sampler = None
        if args.check:
            print('--check : la machine est prete (encodeur, configurations, nuages, compteur).')
            return 0

        encodeur = args.tmc2_root / 'bin' / 'PccAppEncoder'
        empreinte = sha256_fichier(encodeur)
        if reprise and chemin_manifest.exists():
            manifest = json.loads(chemin_manifest.read_text(encoding='utf-8'))
            refus = []
            if manifest.get('encoder_sha256') and manifest['encoder_sha256'] != empreinte:
                refus.append('le binaire de l encodeur a CHANGE depuis le debut de la campagne : '
                             'un lot ne doit pas melanger deux binaires')
            for cle, valeur in (('native_enabled', bool(args.native)), ('hmlib', bool(args.hmlib)),
                                ('energy_available', sampler is not None)):
                if cle in manifest and manifest[cle] != valeur:
                    refus.append(f'{cle} : {manifest[cle]} au debut, {valeur} maintenant')
            if refus:
                print('ERREUR : reprise refusee :')
                for ligne in refus:
                    print('  -', ligne)
                return 2
            manifest.setdefault('reprises', []).append(dict(
                date=datetime.now(timezone.utc).isoformat(), deja_reussies=len(reussies),
                cooldown_s=args.cooldown))
        else:
            manifest = dict(
                script=Path(__file__).name,
                but='BD-rate k=8 contre k=16 sur les 5 points de debit CTC',
                cree=datetime.now(timezone.utc).isoformat(),
                sequences=sequences, rate_points=points, blocks=blocs,
                parametre=PARAM, k_reference=K_REFERENCE, k_candidat=K_CANDIDATE,
                qp_par_point={r: base.CASE3_QP[r] for r in points},
                seed=args.seed, cooldown_s=args.cooldown, nbThread=1,
                native_enabled=bool(args.native), hmlib=bool(args.hmlib),
                energy_available=sampler is not None, encoder_sha256=empreinte,
                energie_mesuree='processus complet (compteur RAPL du paquet)',
                plan='blocs de cellules (sequence, point de debit), paires k=16/k=8 consecutives',
                limites=('1 image par sequence, all-intra (frameCount=1), 4 sequences, 1 machine, 1 fil : '
                         'ce n est PAS un BD-rate CTC complet.'),
                note=('Les QP viennent des fichiers CTC de chaque point de debit ; '
                      'seul nnNormalEstimation est surcharge. Comparaison PAR PAIRE. '
                      'Ne pas comparer ces joules a ceux d un autre lot.'))
        chemin_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n',
                                   encoding='utf-8')

        # On n'archive les echecs qu'ICI, apres tous les refus possibles : une
        # verification (--check, --dry-run) ou un refus ne modifie jamais les donnees.
        if existantes:
            archiver_echecs(out, existantes)

        code, faites = 0, 0
        try:
            for position, job in enumerate(a_faire, start=1):
                print(f'[{position}/{len(a_faire)}] {job["run_id"]}', flush=True)
                row = execute(job, args, out, sampler)
                # base.append_csv est enveloppe (base.py ligne ~372) : il reecrit
                # geometry_qp / attribute_qp depuis CURRENT et force
                # occupancy_precision a 4 (r5 perdrait sa precision de 2).
                # On ecrit donc nous-memes, avec notre propre ordre de colonnes.
                write_row(chemin_resultats, row, RESULT_FIELDS)
                faites += 1
                if row['status'] != 'success':
                    print('   ECHEC :', row['status_detail'], '| parametres :', row['parameter_validation'],
                          '| code', row['return_code'])
                if position < len(a_faire) and args.cooldown:
                    time.sleep(args.cooldown)
        except KeyboardInterrupt:
            print()
            print(f'INTERROMPU apres {faites}/{len(a_faire)} execution(s) de cette session.')
            print('Les lignes deja ecrites sont conservees. Relancer avec --resume pour continuer.')
            code = 130
        except Exception as erreur:  # erreur RAPL, delai depasse, encodeur introuvable...
            traceback.print_exc()
            print()
            print(f'ARRET apres {faites}/{len(a_faire)} execution(s) : {type(erreur).__name__}: {erreur}')
            print('Les lignes deja ecrites sont conservees. Corriger la cause, puis relancer '
                  'avec --resume : seules les executions manquantes seront rejouees.')
            code = 3
        if code:
            return code
    finally:
        # Quoi qu'il arrive (refus, erreur, Ctrl-C), le thread d'echantillonnage s'arrete.
        if sampler is not None:
            try:
                sampler.close()
            except Exception:
                pass

    finales = lire_csv(chemin_resultats)
    reussis = {l['run_id'] for l in finales if l.get('status') == 'success'}
    manquantes = [j['run_id'] for j in jobs if j['run_id'] not in reussis]
    print()
    print(f'{len(reussis)}/{len(jobs)} executions reussies -> {chemin_resultats}')
    if manquantes:
        print(f'ATTENTION : {len(manquantes)} execution(s) sans succes. Relancer avec --resume pour les '
              f'rejouer (les lignes en echec seront archivees dans echecs.csv).')
        return 1
    print('Analyse : python analysis/bdrate_k.py --lot', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
