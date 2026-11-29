#!/usr/bin/env python3
"""Validation de la campagne BD-rate et de son analyse, AVANT de couter ~10 h de machine.

    pytest tests/test_bdrate_k.py -v

CE QUE CES TESTS VERROUILLENT
-----------------------------
Deux fichiers vont etre confies a Mohamed :
  - harness/run_tmc2_k_bdrate_campaign.py : 200 encodages (~10 h), ou 40 pour le BD-rate
    seul (~2 h) ;
  - analysis/bdrate_k.py : le BD-rate calcule dessus.

Une erreur dans le premier gache dix heures de machine ; une erreur dans le
second donne un chiffre faux mais credible, ce qui est pire. D'ou :

  1. la METHODE BD-rate sur des cas a reponse connue (dont SciPy) ;
  2. les REFUS : des donnees invalides ne doivent jamais produire un chiffre ;
  3. les COMMANDES : les 5 points de debit doivent differer, r5 doit garder sa
     precision d'occupation de 2, et k doit etre le SEUL ecart entre les bras ;
  4. le PLAN : equilibre, apparie par bloc, identifiants uniques ;
  5. BOUT EN BOUT : un lot synthetique dont la verite est connue doit etre
     retrouve par l'analyse.

Le piege principal est documente dans docs/CAMPAGNE_BDRATE_K.md : la fonction
base.build_tmc2_command est enveloppee et ajoute --occupancyPrecision=4 en dur
APRES les fichiers de configuration. Sans la correction, les cinq points de
debit seraient identiques. Le test `test_cinq_points_donnent_cinq_commandes`
echouerait alors.
"""
import csv
import math
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / 'harness'))
sys.path.insert(0, str(RACINE / 'analysis'))

CAMPAGNE = RACINE / 'harness' / 'run_tmc2_k_bdrate_campaign.py'
ANALYSE = RACINE / 'analysis' / 'bdrate_k.py'
pytestmark = pytest.mark.skipif(not (CAMPAGNE.exists() and ANALYSE.exists()),
                                reason='scripts BD-rate absents')

import bdrate_k as bd  # noqa: E402
import run_tmc2_k_bdrate_campaign as camp  # noqa: E402
import run_tmc2_repeated_energy_ci as base  # noqa: E402

def lignes_bd_rate(resultats):
    """Les lignes de BD-rate sur le PSNR : le rapport contient aussi l'energie agregee, le
    BD-energie et l'effet d'ordre, qui ont leurs propres tests."""
    return [r for r in resultats if r.get('metrique') in ('psnr_p2point', 'psnr_y')]


# Une courbe debit-qualite plausible et monotone, reutilisee partout.
DEBITS = [0.20, 0.35, 0.60, 1.00, 1.70]
PSNR = [62.0, 65.0, 67.5, 69.4, 71.0]


# ------------------------------------------------------------ 1. la methode
def test_courbe_identique_donne_zero():
    taux, _ = bd.bd_rate(DEBITS, PSNR, DEBITS, PSNR)
    assert abs(taux) < 1e-9
    assert abs(bd.bd_psnr(DEBITS, PSNR, DEBITS, PSNR)) < 1e-9


@pytest.mark.parametrize('facteur,attendu', [(1.10, 10.0), (0.80, -20.0), (1.005, 0.5)])
def test_debit_multiplie_donne_le_bd_rate_exact(facteur, attendu):
    """Multiplier le debit par f a qualite egale DOIT donner (f-1) en %."""
    taux, _ = bd.bd_rate(DEBITS, PSNR, [d * facteur for d in DEBITS], PSNR)
    assert abs(taux - attendu) < 1e-6, taux


def test_psnr_decale_donne_le_bd_psnr_exact():
    assert abs(bd.bd_psnr(DEBITS, PSNR, DEBITS, [p + 1.0 for p in PSNR]) - 1.0) < 1e-9


def test_bd_psnr_integre_sur_le_recouvrement_des_debits():
    """Deux courbes qui ne couvrent pas les memes debits : seule la zone commune compte. PSNR lineaire en
    log10(debit), decale de +1 dB : le BD-PSNR vaut exactement +1 dB sur n'importe quelle zone commune."""
    def courbe(debits, decalage):
        return debits, [60 + 10 * math.log10(d) + decalage for d in debits]

    dr, pr = courbe([0.20, 0.35, 0.60, 1.00, 1.70], 0.0)
    dt, pt = courbe([0.45, 0.70, 1.10, 1.90, 3.20], 1.0)          # recouvrement : de 0,45 a 1,70
    assert abs(bd.bd_psnr(dr, pr, dt, pt) - 1.0) < 1e-9


def test_antisymetrie():
    """Echanger reference et test doit inverser exactement le sens."""
    a, _ = bd.bd_rate(DEBITS, PSNR, [d * 1.10 for d in DEBITS], PSNR)
    b, _ = bd.bd_rate([d * 1.10 for d in DEBITS], PSNR, DEBITS, PSNR)
    assert abs((1 + a / 100) * (1 + b / 100) - 1) < 1e-9


def test_integrale_pchip_egale_scipy():
    """La reference de fait. Sans SciPy, le test est saute, pas contourne."""
    scipy = pytest.importorskip('scipy.interpolate')
    attendu = scipy.PchipInterpolator(DEBITS, PSNR).integrate(DEBITS[0], DEBITS[-1])
    assert abs(bd.integrale_pchip(DEBITS, PSNR, DEBITS[0], DEBITS[-1]) - attendu) < 1e-9


def test_integrale_pchip_egale_scipy_sur_des_courbes_aleatoires():
    """300 courbes, y compris NON monotones (extremums locaux, pentes de bord a borner) : toutes les
    branches des pentes de Fritsch-Carlson sont exercees, pas seulement la courbe de reference."""
    interpolation = pytest.importorskip('scipy.interpolate')
    import random
    rng = random.Random(11)
    for essai in range(300):
        n = rng.randint(4, 8)
        x = [0.0]
        for _ in range(n - 1):
            x.append(x[-1] + rng.uniform(0.2, 3.0))
        y = [rng.uniform(-5, 5) for _ in range(n)]
        a = rng.uniform(x[0], x[-1] - 0.1)
        b = rng.uniform(a + 0.05, x[-1])
        attendu = interpolation.PchipInterpolator(x, y).integrate(a, b)
        obtenu = bd.integrale_pchip(x, y, a, b)
        assert abs(obtenu - attendu) < 1e-9 * max(1.0, abs(attendu)), (essai, x, y, a, b, obtenu, attendu)


def test_integrale_pchip_n_oscille_pas():
    """Une entree en marches ne doit pas faire depasser l'interpolant."""
    xs, ys = [0.0, 1.0, 2.0, 3.0, 4.0], [0.0, 1.0, 1.1, 1.2, 5.0]
    aire = bd.integrale_pchip(xs, ys, 0.0, 4.0)
    assert 0.0 <= aire <= 5.0 * 4.0


def test_integrale_sur_un_sous_intervalle():
    """Bornes a l'interieur des segments : additivite de l'integrale."""
    entier = bd.integrale_pchip(DEBITS, PSNR, 0.30, 1.50)
    morceaux = (bd.integrale_pchip(DEBITS, PSNR, 0.30, 0.70)
                + bd.integrale_pchip(DEBITS, PSNR, 0.70, 1.50))
    assert abs(entier - morceaux) < 1e-9


def test_autotest_du_script_passe():
    """`--autotest` doit passer : c'est ce que Mohamed lancera en premier."""
    p = subprocess.run([sys.executable, str(ANALYSE), '--autotest'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert p.returncode == 0, p.stdout + p.stderr
    assert 'ÉCHEC' not in (p.stdout or '')


# ------------------------------------------------------------ 2. les refus
@pytest.mark.parametrize('nom,args', [
    ('moins de 4 points', ([0.2, 0.4, 0.8], [60.0, 65.0, 69.0],
                           [0.2, 0.4, 0.8], [60.0, 65.0, 69.0])),
    ('PSNR non monotone', (DEBITS, [62.0, 65.0, 64.0, 69.4, 71.0], DEBITS, PSNR)),
    ('plages disjointes', (DEBITS, PSNR, DEBITS, [p + 50 for p in PSNR])),
    ('debits dupliques', ([0.2, 0.2, 0.6, 1.0, 1.7], PSNR, DEBITS, PSNR)),
])
def test_donnees_invalides_sont_refusees(nom, args):
    """Mieux vaut un refus qu'un chiffre faux mais credible."""
    with pytest.raises(bd.RefusBD):
        bd.bd_rate(*args, etiquette=nom)


# ------------------------------------------------------------ 3. les commandes
def construire(rate, k, seq='longdress'):
    """Reproduit ce que fait execute(), sans lancer l'encodeur."""
    qp = base.CASE3_QP[rate]
    base.CURRENT = dict(
        iterationCountRefineSegmentation=base.BASELINE['iterationCountRefineSegmentation'],
        nnNormalEstimation=k, geometryQP=qp['geometry_qp'],
        attributeQP=qp['attribute_qp'], nbThread=1)
    commande = base.build_tmc2_command(
        Path('/data'), seq, base.SEQUENCES[seq]['frame'], base.CASE3_CONDITION_CFG,
        f'{rate}.cfg', Path('/tmp/x.bin'), Path('/tmp/x_%i.ply'), True)
    attendue = f'--occupancyPrecision={qp["occupancy_precision"]}'
    return [attendue if c.startswith('--occupancyPrecision=') else c for c in commande]


def test_cinq_points_donnent_cinq_commandes():
    """LE test qui attrape le piege de l'enveloppe : sans la correction, les
    cinq points de debit seraient encodes a l'identique."""
    signatures = {r: tuple(sorted(construire(r, 8))) for r in camp.RATE_POINTS}
    assert len(set(signatures.values())) == 5, 'des points de debit sont identiques'


@pytest.mark.parametrize('rate', camp.RATE_POINTS)
def test_les_qp_viennent_du_point_de_debit(rate):
    qp = base.CASE3_QP[rate]
    commande = construire(rate, 8)
    assert f'--geometryQP={qp["geometry_qp"]}' in commande
    assert f'--attributeQP={qp["attribute_qp"]}' in commande
    assert f'--config=../cfg/rate/{rate}.cfg' in commande


def test_r5_garde_sa_precision_d_occupation():
    """r5 est le SEUL point a precision 2 ; l'enveloppe force 4 en dur."""
    commande = construire('ctc-r5', 8)
    assert '--occupancyPrecision=2' in commande
    assert sum(c.startswith('--occupancyPrecision=') for c in commande) == 1
    for autre in ('ctc-r1', 'ctc-r2', 'ctc-r3', 'ctc-r4'):
        assert '--occupancyPrecision=4' in construire(autre, 8)


@pytest.mark.parametrize('rate', camp.RATE_POINTS)
def test_k_est_le_seul_ecart_entre_les_deux_bras(rate):
    """Toute autre difference invaliderait la comparaison."""
    ecart = set(construire(rate, 16)) ^ set(construire(rate, 8))
    assert ecart == {'--nnNormalEstimation=16', '--nnNormalEstimation=8'}, ecart


def test_un_seul_fil_d_execution():
    assert '--nbThread=1' in construire('ctc-r3', 8)


# ------------------------------------------------------------ 4. le plan
def test_plan_equilibre_et_apparie():
    sequences = ['longdress', 'soldier']
    jobs = camp.build_plan(sequences, camp.RATE_POINTS, 3, seed=1)
    assert len(jobs) == len(sequences) * 5 * 2 * 3
    assert len({j['run_id'] for j in jobs}) == len(jobs)
    for bloc in (1, 2, 3):
        cellules = [(j['sequence'], j['rate_point'], j['k'])
                    for j in jobs if j['block_id'] == bloc]
        # chaque cellule exactement une fois par bloc : l'appariement en depend
        assert len(cellules) == len(set(cellules)) == len(sequences) * 5 * 2
        ordres = sorted(j['order_in_block'] for j in jobs if j['block_id'] == bloc)
        assert ordres == list(range(1, len(cellules) + 1))


def test_plan_reproductible_et_melange():
    """Meme graine = meme plan (rejouable) ; l'ordre n'est pas trivial."""
    a = camp.build_plan(['longdress'], camp.RATE_POINTS, 2, seed=5)
    b = camp.build_plan(['longdress'], camp.RATE_POINTS, 2, seed=5)
    assert [j['run_id'] for j in a] == [j['run_id'] for j in b]
    c = camp.build_plan(['longdress'], camp.RATE_POINTS, 2, seed=6)
    ordre_a = [(j['rate_point'], j['k']) for j in a]
    assert ordre_a != [(j['rate_point'], j['k']) for j in c]
    # pas tous les k=16 avant les k=8 : la derive thermique serait confondue
    ks = [j['k'] for j in a if j['block_id'] == 1]
    assert ks != sorted(ks, reverse=True) and ks != sorted(ks)


def test_les_valeurs_par_defaut_sont_celles_du_mode_d_emploi():
    """docs/CAMPAGNE_BDRATE_K.md promet : 200 encodages par defaut (5 blocs), 40 avec --blocks 1,
    10 pour le pilote, 120 s de refroidissement, HMLIB actif, instrumentation native coupee."""
    args = camp.parse_args(['--output-dir', 'x'])
    assert (args.blocks, args.cooldown, args.hmlib, args.native) == (5, 120, True, False)
    assert sorted(args.sequences) == ['longdress', 'loot', 'redandblack', 'soldier']
    assert args.rate_points == ['ctc-r1', 'ctc-r2', 'ctc-r3', 'ctc-r4', 'ctc-r5']
    assert len(camp.build_plan(args.sequences, args.rate_points, args.blocks, args.seed)) == 200
    assert len(camp.build_plan(args.sequences, args.rate_points, 1, args.seed)) == 40
    assert len(camp.build_plan(['longdress'], args.rate_points, 1, args.seed)) == 10
    # chemins par defaut : ceux du script natif de Mohamed (le mode d'emploi le promet)
    assert args.tmc2_root == camp.ROOT / 'mpeg-pcc-tmc2-clean_copy'
    assert args.build_dir == args.tmc2_root / 'build-native'
    assert args.dataset_root == camp.ROOT.parent / 'datasets'
    assert args.rapl_root == Path('/sys/class/powercap') and args.time_binary == Path('/usr/bin/time')
    assert (args.power_bound_w, args.run_timeout, args.seed) == (120, 3600, 20261129)
    assert not (args.dry_run or args.check or args.resume or args.keep_reconstructions or args.allow_no_rapl)


@pytest.mark.parametrize('extra,executions,heures', [
    ([], 200, '10.0'),
    (['--blocks', '1'], 40, '2.0'),
    (['--sequences', 'longdress', '--blocks', '1'], 10, '0.5'),
])
def test_le_dry_run_annonce_les_chiffres_du_mode_d_emploi(tmp_path, capsys, extra, executions, heures):
    """Le mode d'emploi annonce 200 encodages (~10 h), 40 (~2 h) et le pilote de 10 (~30 min) : ce
    sont les chiffres que --dry-run affiche, a ne pas laisser deriver."""
    assert camp.main(['--output-dir', str(tmp_path / 'lot'), '--dry-run', *extra]) == 0
    sortie = capsys.readouterr().out
    assert f'{executions} executions' in sortie and f'{heures} h' in sortie, sortie


def test_dry_run_n_execute_rien(tmp_path):
    p = subprocess.run([sys.executable, str(CAMPAGNE), '--output-dir', str(tmp_path),
                        '--dry-run'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    assert p.returncode == 0, p.stdout + p.stderr
    assert (tmp_path / 'plan.csv').exists()
    assert not (tmp_path / 'results.csv').exists()
    assert not (tmp_path / 'bitstreams').exists()


def test_la_precision_d_occupation_du_journal_est_verifiee():
    """Le piege de l'enveloppe, vu depuis le journal : r5 encode a 4 au lieu de 2."""
    job = dict(k=8, rate_point='ctc-r5')
    journal = ('  nnNormalEstimation      8\n   geometryQP        16\n'
               '   attributeQP       22\n   occupancyPrecision     4\n')
    assert camp.parameter_mismatches(journal, job) == ['occupancyPrecision=4!=2']
    bon = journal.replace('occupancyPrecision     4', 'occupancyPrecision     2')
    assert camp.parameter_mismatches(bon, job) == []


@pytest.mark.parametrize('texte', ['nan', 'NaN', 'inf', '-inf', '', None, 'abc'])
def test_une_valeur_non_finie_n_est_pas_un_nombre(texte):
    assert bd.nombre(texte) is None


def test_un_nombre_ordinaire_est_lu():
    assert bd.nombre('3.5') == 3.5 and bd.nombre('-2') == -2.0 and bd.nombre('0') == 0.0


def test_parametres_non_conformes_sont_detectes():
    """La garde qui empeche de publier une cellule faussee."""
    job = dict(k=8, rate_point='ctc-r3')
    bon = ('  nnNormalEstimation      8\n   geometryQP        24\n'
           '   attributeQP       32\n   occupancyPrecision     4\n')
    assert camp.parameter_mismatches(bon, job) == []
    mauvais = bon.replace('nnNormalEstimation      8', 'nnNormalEstimation      16')
    assert any('nnNormalEstimation' in m for m in camp.parameter_mismatches(mauvais, job))
    absent = bon.replace('   geometryQP        24\n', '')
    assert any('geometryQP=absent' in m for m in camp.parameter_mismatches(absent, job))


# ------------------------------------------------------------ 5. bout en bout
def ecrire_lot(dossier, bd_rate_vrai=0.08, energie_vraie=-5.0, points=None, bruit=0.004):
    """Fabrique un lot synthetique dont la verite est connue."""
    import random
    rng = random.Random(7)
    points = points or camp.RATE_POINTS
    lignes = []
    for seq in ('longdress', 'soldier'):
        for i, r in enumerate(points):
            bpp = 0.25 * (1.55 ** i)
            psnr = 60 + 7 * math.log10(bpp / 0.25 + 1)
            y = 30 + 4 * math.log10(bpp / 0.25 + 1)
            for k in (16, 8):
                for b in (1, 2, 3):
                    debit = bpp * (1 + bd_rate_vrai) if k == 8 else bpp
                    energie = (500 * (1 + 0.1 * i)
                               * (1 + energie_vraie / 100 if k == 8 else 1)
                               * (1 + rng.gauss(0, bruit)))
                    lignes.append(dict(
                        run_id=f'{seq}_{r}_k{k}_b{b}', status='success', sequence=seq,
                        rate_point=r, k=k, block_id=b, total_bpp=f'{debit:.6f}',
                        psnr_p2point=f'{psnr:.4f}', psnr_y=f'{y:.4f}',
                        rapl_package_energy_j=f'{energie:.4f}', parameter_validation='ok'))
    dossier.mkdir(parents=True, exist_ok=True)
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    return dossier


def test_bout_en_bout_retrouve_la_verite(tmp_path, capsys):
    """+8 % de debit et -5 % d'energie plantes dans les donnees doivent ressortir."""
    lot = ecrire_lot(tmp_path / 'lot', bd_rate_vrai=0.08, energie_vraie=-5.0)
    resultats, energies = bd.analyser(lot)
    capsys.readouterr()
    ok = [r for r in lignes_bd_rate(resultats) if r['statut'] == 'ok']
    assert len(ok) == 4, resultats          # 2 sequences x 2 metriques
    for ligne in ok:
        assert abs(ligne['bd_rate_pct'] - 8.0) < 0.01, ligne
        assert ligne['n_points'] == 5
    moyenne = sum(e['energie_pct'] for e in energies) / len(energies)
    assert abs(moyenne + 5.0) < 0.5, moyenne
    assert all(e['n_paires'] == 3 for e in energies)


def test_bout_en_bout_detecte_une_economie_de_debit(tmp_path, capsys):
    """Le signe doit etre juste dans l'autre sens aussi."""
    lot = ecrire_lot(tmp_path / 'lot2', bd_rate_vrai=-0.05)
    resultats, _ = bd.analyser(lot)
    capsys.readouterr()
    ok = [r for r in lignes_bd_rate(resultats) if r['statut'] == 'ok']
    assert len(ok) == 4
    for ligne in ok:
        assert abs(ligne['bd_rate_pct'] + 5.0) < 0.01


def test_lot_a_trois_points_est_refuse(tmp_path, capsys):
    lot = ecrire_lot(tmp_path / 'lot3', points=camp.RATE_POINTS[:3])
    resultats, _ = bd.analyser(lot)
    capsys.readouterr()
    bd_rate = lignes_bd_rate(resultats)
    assert len(bd_rate) == 4 and all(r['statut'] != 'ok' for r in bd_rate)


def test_execution_non_conforme_arrete_l_analyse(tmp_path):
    """Une cellule faussee ne doit pas etre moyennee en silence."""
    lot = ecrire_lot(tmp_path / 'lot4')
    chemin = lot / 'results.csv'
    lignes = list(csv.DictReader(chemin.open(encoding='utf-8')))
    lignes[3]['parameter_validation'] = 'nnNormalEstimation=16!=8'
    with chemin.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    with pytest.raises(SystemExit):
        bd.analyser(lot)


def test_les_echecs_sont_ecartes(tmp_path, capsys):
    """Une execution 'failed' ne doit jamais entrer dans un calcul."""
    lot = ecrire_lot(tmp_path / 'lot5')
    chemin = lot / 'results.csv'
    lignes = list(csv.DictReader(chemin.open(encoding='utf-8')))
    lignes[0]['status'] = 'failed'
    lignes[0]['total_bpp'] = '999'          # valeur aberrante : si elle entre, ca se voit
    with chemin.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    gardees, refusees = bd.charger(lot)
    assert refusees == 1 and all(g['status'] == 'success' for g in gardees)
    resultats, _ = bd.analyser(lot)
    capsys.readouterr()
    ok = [r for r in lignes_bd_rate(resultats) if r['statut'] == 'ok']
    assert len(ok) == 4
    for ligne in ok:
        assert abs(ligne['bd_rate_pct'] - 8.0) < 0.5


def test_energie_appariee_par_bloc():
    """L'appariement doit se faire bloc par bloc, pas en vrac."""
    lignes = [
        dict(sequence='s', rate_point='ctc-r3', block_id='1', k='16', rapl_package_energy_j='100'),
        dict(sequence='s', rate_point='ctc-r3', block_id='1', k='8', rapl_package_energy_j='90'),
        dict(sequence='s', rate_point='ctc-r3', block_id='2', k='16', rapl_package_energy_j='200'),
        dict(sequence='s', rate_point='ctc-r3', block_id='2', k='8', rapl_package_energy_j='180'),
    ]
    paires = bd.energie_appariee(lignes)
    valeurs = paires[('s', 'ctc-r3')]
    assert len(valeurs) == 2 and all(abs(v + 10.0) < 1e-9 for v in valeurs)
    # un bloc depareille ne doit produire aucune paire
    seul = [lignes[0], lignes[3]]
    assert not bd.energie_appariee(seul)
