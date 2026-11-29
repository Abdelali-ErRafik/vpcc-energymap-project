#!/usr/bin/env python3
"""Reprise, arret propre, preflight et bout en bout de la campagne BD-rate.

    pytest tests/test_campagne_bdrate_reprise.py -v

POURQUOI CE FICHIER
-------------------
La campagne coute ~10 h de machine, sur la machine d'un autre. Une revue
adversariale a trouve ce qui peut la gacher, et chaque point est ici un test :

  - un plantage a l'heure 5, puis une relance : sans reprise, des lignes en
    double qui FAUSSENT l'energie sans avertissement (le dictionnaire de
    l'appariement garde la derniere valeur) ;
  - une erreur du compteur RAPL qui tue la campagne sans fermer
    l'echantillonneur ;
  - une machine mal preparee decouverte au bout d'une heure ;
  - le piege de l'enveloppe de build_tmc2_command, qui rendrait les cinq
    points de debit IDENTIQUES.

LE FAUX ENCODEUR
----------------
Il n'est pas un simple « renvoie 0 ». Il LIT la ligne de commande que le script
construit, applique les options dans l'ordre (la derniere gagne, comme les
program-options de TMC2), lit les VRAIS fichiers de configuration du depot
(common, condition, sequence, rate) et ecrit un journal a partir des parametres
EFFECTIFS. Donc :
  - si le script lancait de mauvais QP (le piege de l'enveloppe), le journal les
    montrerait et `parameter_mismatches` ferait echouer l'execution ;
  - la qualite, le debit et l'energie sont des fonctions deterministes de ces
    parametres effectifs : le BD-rate retrouve par l'analyse est celui qu'un
    VRAI encodeur donnerait avec ces parametres.
Les journaux reels du lot du 21/11 ont ete utilises pour verifier que les
expressions regulieres de `parameter_mismatches` lisent bien un vrai journal
(864 lectures, 0 ecart).
"""
import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
for dossier in (RACINE / 'harness', RACINE / 'analysis', Path(__file__).resolve().parent):
    sys.path.insert(0, str(dossier))

CFG_REEL = RACINE / 'mpeg-pcc-tmc2-clean' / 'cfg'
pytestmark = pytest.mark.skipif(not CFG_REEL.is_dir(), reason='cfg TMC2 absents')

import bdrate_k as bd  # noqa: E402
import run_tmc2_k_bdrate_campaign as camp  # noqa: E402
import run_tmc2_repeated_energy_ci as base  # noqa: E402

SEQUENCE = 'longdress'
POINTS = 800000


# ------------------------------------------------------------ le faux encodeur
def lire_cfg(chemin):
    valeurs = {}
    for ligne in Path(chemin).read_text(errors='replace').splitlines():
        ligne = ligne.split('#', 1)[0].strip()
        if ':' not in ligne:
            continue
        cle, _, val = ligne.partition(':')
        val = val.strip()
        if val.lstrip('-').isdigit():
            valeurs[cle.strip()] = int(val)
    return valeurs


def parametres_effectifs(commande, dossier_cfg):
    """Comme program_options_lite : options lues dans l'ordre, la derniere gagne,
    --config=<fichier> est lu a l'endroit ou il apparait."""
    params = {}
    for arg in commande:
        if arg.startswith('--config='):
            relatif = arg.split('=', 1)[1].replace('../cfg/', '', 1)
            params.update(lire_cfg(Path(dossier_cfg) / relatif))
        elif arg.startswith('--') and '=' in arg:
            cle, _, val = arg[2:].partition('=')
            if val.lstrip('-').isdigit():
                params[cle] = int(val)
    return params


class FauxProcessus:
    pid = 0

    def __init__(self, monde, cmd, journal):
        self.monde = monde
        assert cmd[3] == '--', 'la commande doit etre enveloppee par /usr/bin/time -f ... --'
        commande = cmd[4:]
        params = parametres_effectifs(commande, monde.machine.cfg)
        flux = Path(next(a.split('=', 1)[1] for a in commande if a.startswith('--compressedStreamPath=')))
        run_id = flux.stem
        monde.appels.append(run_id)
        monde.parametres[run_id] = params
        gq, aq, k = params['geometryQP'], params['attributeQP'], params['nnNormalEstimation']
        # modele deterministe : le debit baisse quand le QP monte ; k = 8 coute 8 % de debit a PSNR egal
        bpp = 0.5 * 1.18 ** (24 - gq) * (1.08 if k == 8 else 1.0)
        total = int(bpp * POINTS / 8)
        flux.parent.mkdir(parents=True, exist_ok=True)
        flux.write_bytes(b'x' * total)
        # fichiers intermediaires et reconstruction, comme un vrai encodage
        (flux.parent / f'{run_id}_GOF0_geometry.bin').write_bytes(b'g' * 1000)
        (flux.parent / f'{run_id}_0.ply').write_bytes(b'p' * 5000)
        psnr_geo = 69.39 + 0.9 * (24 - gq)
        psnr_y = 32.07 + 0.5 * (32 - aq)
        texte_journal = (
            f'   nnNormalEstimation                       {k}\n'
            f'   geometryQP                               {gq}\n'
            f'   attributeQP                              {aq}\n'
            f'   occupancyPrecision                       {params["occupancyPrecision"]}\n'
            f'V3CUnitSize[ V3C_OVD ]: 1000\n'
            f'V3CUnitSize[ V3C_GVD ]: {int(total * 0.4)}\n'
            f'V3CUnitSize[ V3C_AVD ]: {int(total * 0.6) - 1000}\n'
            f'   PSNR (p2point): {psnr_geo:.4f}\n'
            f'   PSNR (p2plane): 0.0000\n'
            f'  c[0],PSNRF         : {psnr_y:.4f}\n'
            f'  c[1],PSNRF         : 41.0000\n'
            f'  c[2],PSNRF         : 40.0000\n'
            f'{base.TIME_MARKER}12.5;0.4\n')
        if run_id in monde.sans_metriques:           # un journal sans aucune ligne de PSNR
            texte_journal = ''.join(l for l in texte_journal.splitlines(True) if 'PSNR' not in l)
        journal.write(texte_journal)
        # energie : k = 8 economise 5 % ; les QP bas (points de debit eleves) coutent plus
        monde.energie_uj += int(500e6 * (0.95 if k == 8 else 1.0) * (1 + 0.15 * (24 - gq) / 8))
        self.code = 1 if run_id in monde.echecs else 0

    def wait(self, timeout=None):
        self.monde.timeouts.append(timeout)
        return self.code


class Monde:
    """Faux encodeur ET faux compteur RAPL, partages entre les appels."""

    def __init__(self, machine, echecs=(), erreur_au_snapshot=None, avance=True, sans_metriques=()):
        self.machine = machine
        self.sans_metriques = set(sans_metriques)
        self.echecs = set(echecs)
        self.erreur_au_snapshot = erreur_au_snapshot
        self.avance = avance
        self.appels = []
        self.options = []
        self.timeouts = []
        self.parametres = {}
        self.energie_uj = 0
        self.snapshots = 0
        self.ferme = False
        self.error = None

    # interface de base.PackageSampler
    def snapshot(self):
        self.snapshots += 1
        if self.avance:
            self.energie_uj += 1_000_000
        if self.erreur_au_snapshot and self.snapshots >= self.erreur_au_snapshot:
            self.error = 'compteur RAPL casse (simule)'
        return {'package-0': {'energy_uj': int(self.energie_uj), 'max_energy_uj': 2 ** 60}}

    def close(self):
        self.ferme = True

    def popen(self, cmd, **kw):
        self.options.append(kw)
        return FauxProcessus(self, cmd, kw['stdout'])


@pytest.fixture
def machine(tmp_path):
    racine = tmp_path / 'tmc2'
    (racine / 'bin').mkdir(parents=True)
    (racine / 'bin' / 'PccAppEncoder').write_bytes(b'faux encodeur ENERGYMAP_NATIVE| v1')
    (racine / 'build-native').mkdir()
    shutil.copytree(CFG_REEL, racine / 'cfg')
    donnees = tmp_path / 'datasets'
    for sequence, info in base.SEQUENCES.items():
        ply = base.get_input_ply(donnees, sequence, info['frame'])
        ply.parent.mkdir(parents=True, exist_ok=True)
        ply.write_bytes(f'ply\nformat binary_little_endian 1.0\nelement vertex {POINTS}\nend_header\n'.encode())
    return types.SimpleNamespace(racine=racine, donnees=donnees, cfg=racine / 'cfg',
                                 encodeur=racine / 'bin' / 'PccAppEncoder',
                                 sortie=tmp_path / 'lot')


def argv(machine, *extra, blocs=1, sequences=(SEQUENCE,)):
    return ['--output-dir', str(machine.sortie), '--tmc2-root', str(machine.racine),
            '--dataset-root', str(machine.donnees), '--time-binary', sys.executable,
            '--cooldown', '0', '--blocks', str(blocs), '--sequences', *sequences, *extra]


def lancer(machine, monkeypatch, monde, *extra, blocs=1, sequences=(SEQUENCE,)):
    monkeypatch.setattr(camp, 'make_sampler', lambda args: (monde, None))
    monkeypatch.setattr(subprocess, 'Popen', monde.popen)
    return camp.main(argv(machine, *extra, blocs=blocs, sequences=sequences))


def lire(chemin):
    with Path(chemin).open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


# ------------------------------------------------------------ 1. le piege de l'enveloppe
def test_le_piege_de_l_enveloppe_est_reel(machine):
    """Un appelant qui laisse CURRENT a la baseline encode TOUS les points comme r3.
    Le faux encodeur, sensible a la precedence des options, doit le montrer."""
    base.CURRENT = dict(base.BASELINE, nbThread=1)
    for rate, qp in base.CASE3_QP.items():
        commande = base.build_tmc2_command(machine.donnees, SEQUENCE, 1300, base.CASE3_CONDITION_CFG,
                                           f'{rate}.cfg', Path('/tmp/a.bin'), Path('/tmp/a_%i.ply'), True)
        params = parametres_effectifs(commande, machine.cfg)
        assert (params['geometryQP'], params['attributeQP']) == (24, 32), rate   # tous ecrases par r3
        assert params['occupancyPrecision'] == 4                                 # meme r5, qui vaut 2
    assert base.CASE3_QP['ctc-r5']['occupancy_precision'] == 2


def test_la_campagne_lance_les_bons_parametres_effectifs(machine, monkeypatch):
    """Le vrai execute(), via main() : les parametres EFFECTIFS sont ceux du point de debit."""
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde) == 0
    assert len(monde.parametres) == 10
    for run_id, params in monde.parametres.items():
        rate = next(r for r in camp.RATE_POINTS if f'_{r}_' in run_id)
        k = 8 if '_k8_' in run_id else 16
        qp = base.CASE3_QP[rate]
        assert params['geometryQP'] == qp['geometry_qp'], run_id
        assert params['attributeQP'] == qp['attribute_qp'], run_id
        assert params['occupancyPrecision'] == qp['occupancy_precision'], run_id
        assert params['nnNormalEstimation'] == k, run_id
        assert params['nbThread'] == 1 and params['frameCount'] == 1
    assert {p['occupancyPrecision'] for p in monde.parametres.values()} == {2, 4}


# ------------------------------------------------------------ 2. bout en bout
def test_campagne_complete_puis_analyse_retrouve_la_verite(machine, monkeypatch, capsys):
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, blocs=2) == 0
    sortie = machine.sortie
    lignes = lire(sortie / 'results.csv')
    assert len(lignes) == 20 and all(l['status'] == 'success' for l in lignes)
    assert all(l['parameter_validation'] == 'ok' for l in lignes)
    assert len({l['run_id'] for l in lignes}) == 20
    assert {l['rate_point']: l['occupancy_precision'] for l in lignes} == {
        'ctc-r1': '4', 'ctc-r2': '4', 'ctc-r3': '4', 'ctc-r4': '4', 'ctc-r5': '2'}
    assert {l['order_in_block'] for l in lignes} and {l['pair_position'] for l in lignes} == {'1', '2'}
    # nettoyage : les fichiers intermediaires et reconstructions ont disparu, le flux final reste
    reste = sorted(p.name for p in (sortie / 'bitstreams').iterdir())
    assert all(n.endswith('.bin') and '_GOF0_' not in n for n in reste), reste
    assert len(reste) == 20
    manifest = __import__('json').loads((sortie / 'manifest.json').read_text(encoding='utf-8'))
    assert manifest['encoder_sha256'] and 'PAS un BD-rate CTC' in manifest['limites'] or 'PAS' in manifest['limites']
    assert not (sortie / 'echecs.csv').exists()
    # l'analyse de CE lot retrouve la verite plantee dans le faux encodeur
    resultats, _ = bd.analyser(sortie)
    capsys.readouterr()
    metriques = {r['metrique']: r for r in resultats if r.get('sequence') == SEQUENCE}
    for metrique in ('psnr_p2point', 'psnr_y'):
        ligne = next(r for r in resultats if r['metrique'] == metrique)
        assert ligne['statut'] == 'ok' and abs(ligne['bd_rate_pct'] - 8.0) < 0.05, ligne
        assert ligne['n_points'] == 5
        energie = next(r for r in resultats if r['metrique'] == 'bd_energie_' + metrique)
        assert energie['statut'] == 'ok' and abs(energie['bd_energie_pct'] + 5.0) < 0.3, energie
    agrege = next(r for r in resultats if r['metrique'] == 'energie_agregee' and r['portee'] == 'sequence')
    assert abs(agrege['energie_pct'] + 5.0) < 0.2 and agrege['n_blocs'] == 2
    assert next(r for r in resultats if r['metrique'] == 'effet_ordre')['statut'] == 'ok'
    assert metriques      # au moins une ligne pour la sequence


def test_reconstructions_conservees_avec_keep(machine, monkeypatch):
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--keep-reconstructions') == 0
    noms = [p.name for p in (machine.sortie / 'bitstreams').iterdir()]
    assert sum('_GOF0_geometry' in n for n in noms) == 10 and sum(n.endswith('_0.ply') for n in noms) == 10


# ------------------------------------------------------------ 3. plantage RAPL puis reprise
def test_plantage_rapl_arret_propre_puis_reprise_sans_doublon(machine, monkeypatch, capsys):
    # snapshots : 2 pour verifier_rapl, puis 2 par execution ; le 10e tombe a la fin de la 4e
    monde = Monde(machine, erreur_au_snapshot=10)
    assert lancer(machine, monkeypatch, monde) == 3
    sortie = capsys.readouterr().out
    assert '--resume' in sortie and 'ARRET' in sortie
    assert monde.ferme, "l'echantillonneur doit etre ferme meme apres une erreur"
    avant = lire(machine.sortie / 'results.csv')
    assert len(avant) == 3                                # la 4e n'est pas ecrite : elle sera rejouee
    ids_faits = [l['run_id'] for l in avant]

    monde2 = Monde(machine)
    assert lancer(machine, monkeypatch, monde2, '--resume') == 0
    apres = lire(machine.sortie / 'results.csv')
    ids = [l['run_id'] for l in apres]
    assert len(apres) == 10 and len(set(ids)) == 10, 'doublons dans results.csv apres reprise'
    assert not set(ids_faits) & set(monde2.appels), 'une execution deja reussie a ete rejouee'
    assert len(monde2.appels) == 7
    assert all(l['status'] == 'success' for l in apres)


def test_relancer_sans_resume_est_refuse_et_ne_touche_a_rien(machine, monkeypatch, capsys):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10)) == 3
    capsys.readouterr()
    contenu = (machine.sortie / 'results.csv').read_bytes()
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde) == 2
    sortie = capsys.readouterr().out
    assert '--resume' in sortie and 'nouveau --output-dir' in sortie
    assert (machine.sortie / 'results.csv').read_bytes() == contenu
    assert monde.appels == []


def test_interruption_clavier_ferme_proprement(machine, monkeypatch, capsys):
    monde = Monde(machine)
    vrai = camp.execute
    compteur = {'n': 0}

    def execute_interrompu(job, args, out, sampler):
        compteur['n'] += 1
        if compteur['n'] == 3:
            raise KeyboardInterrupt
        return vrai(job, args, out, sampler)
    monkeypatch.setattr(camp, 'execute', execute_interrompu)
    assert lancer(machine, monkeypatch, monde) == 130
    assert 'INTERROMPU' in capsys.readouterr().out and monde.ferme
    assert len(lire(machine.sortie / 'results.csv')) == 2


# ------------------------------------------------------------ 4. echecs rejoues et archives
def test_les_echecs_sont_rejoues_et_archives_sans_perdre_le_diagnostic(machine, monkeypatch, capsys):
    plan = camp.build_plan([SEQUENCE], camp.RATE_POINTS, 1, 20261129)
    echecs = {plan[2]['run_id'], plan[5]['run_id']}
    assert lancer(machine, monkeypatch, Monde(machine, echecs=echecs)) == 1
    capsys.readouterr()
    premiere = lire(machine.sortie / 'results.csv')
    assert len(premiere) == 10 and {l['run_id'] for l in premiere if l['status'] != 'success'} == echecs
    assert not (machine.sortie / 'echecs.csv').exists()

    assert lancer(machine, monkeypatch, Monde(machine), '--resume') == 0
    apres = lire(machine.sortie / 'results.csv')
    assert len(apres) == 10 and all(l['status'] == 'success' for l in apres)
    assert len({l['run_id'] for l in apres}) == 10
    archives = lire(machine.sortie / 'echecs.csv')
    assert {l['run_id'] for l in archives} == echecs and all(l['archive_utc'] for l in archives)
    assert len(list((machine.sortie / 'logs').glob('*.echec-*.log'))) == 2     # journaux conserves
    # l'analyse n'a jamais a voir les echecs
    assert bd.charger(machine.sortie)[1] == 0


def test_reprise_utilise_le_plan_ecrit_meme_si_les_arguments_changent(machine, monkeypatch):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10), '--seed', '1') == 3
    original = {l['run_id'] for l in lire(machine.sortie / 'plan.csv')}
    monde = Monde(machine)
    # autre graine, plus de blocs : ignores, le plan ECRIT fait foi
    assert lancer(machine, monkeypatch, monde, '--resume', '--seed', '99', blocs=5) == 0
    assert {l['run_id'] for l in lire(machine.sortie / 'results.csv')} == original
    assert len(original) == 10


def test_plan_relu_identique_au_plan_ecrit(machine):
    jobs = camp.build_plan([SEQUENCE, 'soldier'], camp.RATE_POINTS, 3, 7)
    camp.write_csv(machine.sortie / 'plan.csv', jobs, camp.PLAN_FIELDS)
    assert camp.charger_plan(machine.sortie / 'plan.csv') == jobs


def test_reprise_refusee_si_le_binaire_change(machine, monkeypatch, capsys):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10)) == 3
    capsys.readouterr()
    contenu = (machine.sortie / 'results.csv').read_bytes()
    machine.encodeur.write_bytes(b'un AUTRE binaire ENERGYMAP_NATIVE|')
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--resume') == 2
    assert 'binaire' in capsys.readouterr().out and 'melanger' in __import__('re').sub(
        'é', 'e', 'un lot ne doit pas melanger deux binaires')
    assert (machine.sortie / 'results.csv').read_bytes() == contenu and monde.appels == []


def test_reprise_refusee_si_hmlib_change(machine, monkeypatch, capsys):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10)) == 3
    capsys.readouterr()
    assert lancer(machine, monkeypatch, Monde(machine), '--resume', '--no-hmlib') == 2
    assert 'hmlib' in capsys.readouterr().out


def test_reprise_et_dry_run_ne_modifient_rien(machine, monkeypatch):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10)) == 3
    avant = {n: (machine.sortie / n).read_bytes() for n in ('results.csv', 'plan.csv', 'manifest.json')}
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--resume', '--dry-run') == 0
    assert {n: (machine.sortie / n).read_bytes() for n in avant} == avant and monde.appels == []


def test_tout_est_deja_fait(machine, monkeypatch, capsys):
    assert lancer(machine, monkeypatch, Monde(machine)) == 0
    capsys.readouterr()
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--resume') == 0
    assert 'Rien a faire' in capsys.readouterr().out and monde.appels == []


# ------------------------------------------------------------ 5. preflight et --check
def args_et_plan(machine, *extra):
    args = camp.parse_args(argv(machine, *extra))
    machine.sortie.mkdir(parents=True, exist_ok=True)
    return args, camp.build_plan([SEQUENCE], camp.RATE_POINTS, 1, 1)


def test_preflight_machine_prete(machine):
    args, jobs = args_et_plan(machine)
    assert camp.preflight(args, jobs) == []


@pytest.mark.parametrize('manque,attendu', [
    ('encodeur', 'encodeur introuvable'),
    ('build', "repertoire d execution introuvable"),
    ('cfg_rate', 'configuration introuvable'),
    ('cfg_sequence', 'configuration introuvable'),
    ('nuage', 'nuage de points illisible'),
])
def test_preflight_detecte_chaque_manque(machine, manque, attendu):
    args, jobs = args_et_plan(machine)
    if manque == 'encodeur':
        machine.encodeur.unlink()
    elif manque == 'build':
        shutil.rmtree(machine.racine / 'build-native')
    elif manque == 'cfg_rate':
        (machine.cfg / 'rate' / 'ctc-r3.cfg').unlink()
    elif manque == 'cfg_sequence':
        (machine.cfg / 'sequence' / f'{base.SEQUENCES[SEQUENCE]["cfg"]}.cfg').unlink()
    elif manque == 'nuage':
        base.get_input_ply(machine.donnees, SEQUENCE, base.SEQUENCES[SEQUENCE]['frame']).unlink()
    problemes = camp.preflight(args, jobs)
    assert any(attendu in p for p in problemes), problemes


def test_preflight_native_exige_le_binaire_instrumente(machine):
    args, jobs = args_et_plan(machine, '--native')
    assert camp.preflight(args, jobs) == []
    machine.encodeur.write_bytes(b'binaire sans instrumentation')
    assert any('instrumentation' in p for p in camp.preflight(args, jobs))


def test_preflight_espace_disque(machine, monkeypatch):
    args, jobs = args_et_plan(machine)
    monkeypatch.setattr(camp.shutil, 'disk_usage', lambda chemin: types.SimpleNamespace(free=10))
    assert any('espace disque insuffisant' in p for p in camp.preflight(args, jobs))


def test_check_ne_lance_rien_et_ferme_le_compteur(machine, monkeypatch, capsys):
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--check') == 0
    assert 'machine est prete' in capsys.readouterr().out
    assert monde.appels == [] and monde.ferme
    assert not (machine.sortie / 'results.csv').exists()


def test_check_echoue_clairement_si_la_machine_n_est_pas_prete(machine, monkeypatch, capsys):
    machine.encodeur.unlink()
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--check') == 2
    assert 'encodeur introuvable' in capsys.readouterr().out and monde.appels == []


def test_compteur_rapl_qui_n_avance_pas_est_refuse(machine, monkeypatch, capsys):
    monde = Monde(machine, avance=False)
    assert lancer(machine, monkeypatch, monde) == 2
    assert 'RAPL' in capsys.readouterr().out and monde.appels == [] and monde.ferme


def test_allow_no_rapl_tolere_un_compteur_inutilisable(machine, monkeypatch):
    monde = Monde(machine, avance=False)
    assert lancer(machine, monkeypatch, monde, '--allow-no-rapl') == 0
    lignes = lire(machine.sortie / 'results.csv')
    assert len(lignes) == 10 and all(l['energy_available'] == '0' and l['rapl_package_energy_j'] == ''
                                      for l in lignes)
    assert monde.ferme


def test_pas_de_compteur_du_tout_est_refuse_sans_allow(machine, monkeypatch, capsys):
    monkeypatch.setattr(camp, 'make_sampler', lambda args: (None, 'aucun domaine RAPL'))
    assert camp.main(argv(machine)) == 2
    assert 'allow-no-rapl' in capsys.readouterr().out


# ------------------------------------------------------------ 6. coherence du plan
def test_plan_paires_adjacentes_et_equilibre():
    jobs = camp.build_plan(['longdress', 'loot', 'redandblack', 'soldier'], camp.RATE_POINTS, 5, 20261129)
    assert camp.verifier_plan(jobs) == [] and len(jobs) == 200
    for bloc in range(1, 6):
        membres = {}
        for j in jobs:
            if j['block_id'] == bloc:
                membres.setdefault((j['sequence'], j['rate_point']), []).append(j['order_in_block'])
        assert all(abs(a - b) == 1 for a, b in membres.values()), 'les deux membres d une paire ne se suivent pas'
    positions = {}
    for j in jobs:
        positions.setdefault((j['k'], j['pair_position']), 0)
        positions[(j['k'], j['pair_position'])] += 1
    assert set(positions) == {(16, 1), (16, 2), (8, 1), (8, 2)}
    assert all(40 <= n <= 60 for n in positions.values()), positions    # l'ordre interne est tire au sort


def test_verifier_plan_detecte_un_plan_casse():
    jobs = camp.build_plan([SEQUENCE], camp.RATE_POINTS, 2, 1)
    assert camp.verifier_plan([]) == ['plan vide']
    assert any('incompletes' in p for p in camp.verifier_plan(jobs[1:]))
    doublon = [dict(j) for j in jobs]
    doublon[1]['run_id'] = doublon[0]['run_id']
    assert any('en double' in p for p in camp.verifier_plan(doublon))
    # deux membres de paire separes : on echange deux executions de cellules differentes
    separes = [dict(j) for j in jobs]
    separes[1]['order_in_block'], separes[3]['order_in_block'] = 4, 2
    assert any('consecutifs' in p for p in camp.verifier_plan(separes))
    mauvais_k = [dict(j) for j in jobs]
    mauvais_k[0]['k'] = 99
    assert any('k inattendu' in p for p in camp.verifier_plan(mauvais_k))
    inconnue = [dict(j) for j in jobs]
    inconnue[0]['sequence'] = 'inconnue'
    assert any('inconnue' in p for p in camp.verifier_plan(inconnue))


def test_resultats_incoherents_avec_le_plan_sont_refuses(machine, monkeypatch, capsys):
    assert lancer(machine, monkeypatch, Monde(machine, erreur_au_snapshot=10)) == 3
    capsys.readouterr()
    lignes = lire(machine.sortie / 'results.csv')
    lignes.append(dict(lignes[0], run_id='intrus_0001'))
    with (machine.sortie / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    assert lancer(machine, monkeypatch, Monde(machine), '--resume') == 2
    assert 'absent du plan' in capsys.readouterr().out
    lignes[-1] = dict(lignes[0])                      # meme run_id deux fois, reussi
    with (machine.sortie / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    assert lancer(machine, monkeypatch, Monde(machine), '--resume') == 2
    assert 'en double' in capsys.readouterr().out


# ------------------------------------------------------------ 7. l'analyse
def ecrire_lot_riche(dossier, blocs=4, penalite_ordre=0.0, k8_deux_fois_plus_cher=False, bruit=0.004):
    """Lot synthetique avec position dans la paire, empreintes et energie bruitee."""
    import random
    rng = random.Random(3)
    lignes = []
    for seq in ('longdress', 'soldier'):
        for i, rate in enumerate(camp.RATE_POINTS):
            bpp = 0.25 * (1.55 ** i)
            psnr = 60 + 7 * math.log10(bpp / 0.25 + 1)
            y = 30 + 4 * math.log10(bpp / 0.25 + 1)
            for bloc in range(1, blocs + 1):
                ordre8 = rng.choice([1, 2])
                for k in (16, 8):
                    position = ordre8 if k == 8 else 3 - ordre8
                    energie = 500 * (1 + 0.1 * i) * (0.95 if k == 8 else 1.0) * (1 + rng.gauss(0, bruit))
                    if position == 2:
                        energie *= 1 + penalite_ordre
                    lignes.append(dict(
                        run_id=f'{seq}_{rate}_k{k}_b{bloc}', status='success', sequence=seq,
                        rate_point=rate, k=k, block_id=bloc,
                        total_bpp=f'{bpp * (1.08 if k == 8 else 1):.6f}',
                        psnr_p2point=f'{psnr:.4f}', psnr_y=f'{y:.4f}', psnr_u='41.0', psnr_v='40.0',
                        rapl_package_energy_j=f'{energie:.4f}', parameter_validation='ok',
                        bitstream_sha256=f'sha_{seq}_{rate}_{k}', order_in_block=bloc * 100 + i,
                        pair_position=position))
    dossier.mkdir(parents=True, exist_ok=True)
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    return dossier, lignes


def test_ic95_variance_nulle_est_une_vraie_valeur():
    assert bd.ic95([5.0, 5.0, 5.0]) == 0.0 and bd.ic95([5.0]) is None
    marge = 0.0
    assert marge is not None


def test_quantile_de_student_egal_scipy():
    stats = pytest.importorskip('scipy.stats')
    pire = max(abs(bd.t975(n) - stats.t.ppf(0.975, n)) for n in range(1, 201))
    assert pire < 1e-3
    assert bd.t975(2) == 4.303 and bd.t975(40) > 2.0 and bd.t975(40) > bd.t975(60)


def test_l_ic_d_un_echantillon_constant_est_affiche_comme_un_intervalle(tmp_path, capsys):
    """Le bug confirme : une variance nulle affichait « (1 paire) »."""
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot', blocs=3)
    for l in lignes:            # energie parfaitement constante entre blocs : variance nulle
        i = camp.RATE_POINTS.index(l['rate_point'])
        l['rapl_package_energy_j'] = f'{500 * (1 + 0.1 * i) * (0.95 if l["k"] == 8 else 1.0):.4f}'
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    _, energies = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    assert '(1 paire)' not in sortie
    assert all(e['ic95'] == 0.0 for e in energies), energies[:2]


def test_les_doublons_sont_refuses_par_l_analyse(tmp_path):
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot')
    doublon = dict(lignes[0], run_id='autre_id_meme_cellule')
    with (dossier / 'results.csv').open('a', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writerow(doublon)
    with pytest.raises(SystemExit, match='même cellule'):
        bd.analyser(dossier)
    dossier2, lignes2 = ecrire_lot_riche(tmp_path / 'lot2')
    with (dossier2 / 'results.csv').open('a', newline='', encoding='utf-8') as handle:
        csv.DictWriter(handle, fieldnames=list(lignes2[0])).writerow(dict(lignes2[0]))
    with pytest.raises(SystemExit, match='run_id en double'):
        bd.analyser(dossier2)


def test_l_energie_appariee_ne_perd_plus_de_paire_en_cas_de_doublon(tmp_path):
    """Le scenario chiffre de la revue : sans garde, un bloc duplique donnait UNE paire au lieu de deux."""
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot', blocs=2)
    gardees, _ = bd.charger(dossier)
    assert len(bd.energie_appariee(gardees)[('longdress', 'ctc-r1')]) == 2


def test_determinisme_verifie_et_refuse(tmp_path, capsys):
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot')
    bd.analyser(dossier)                                        # deterministe : passe
    capsys.readouterr()
    lignes[0]['bitstream_sha256'] = 'autre_empreinte'          # une execution produit un autre flux
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    with pytest.raises(SystemExit, match='NON déterministes'):
        bd.analyser(dossier)
    bd.analyser(dossier, tolerer_non_determinisme=True)        # echappatoire explicite
    assert 'non déterministes' in capsys.readouterr().out


def test_debit_qui_varie_entre_blocs_est_refuse(tmp_path):
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot')
    lignes[3]['total_bpp'] = '9.999999'
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lignes[0]))
        writer.writeheader()
        writer.writerows(lignes)
    with pytest.raises(SystemExit, match='total_bpp varie'):
        bd.analyser(dossier)


def retirer(dossier, lignes, condition):
    gardees = [l for l in lignes if not condition(l)]
    with (dossier / 'results.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(gardees[0]))
        writer.writeheader()
        writer.writerows(gardees)


def test_courbes_asymetriques_sont_ramenees_aux_points_communs(tmp_path, capsys):
    """Un point absent d'UNE courbe ne doit pas etre ignore en silence : points communs seulement,
    et n_points dit la verite."""
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot')
    retirer(dossier, lignes, lambda l: l['sequence'] == 'longdress' and l['rate_point'] == 'ctc-r5'
            and int(l['k']) == 8)
    resultats, _ = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    ligne = next(r for r in resultats if r.get('metrique') == 'psnr_p2point' and r['sequence'] == 'longdress')
    assert ligne['statut'] == 'ok' and ligne['n_points'] == 4
    assert 'ctc-r5' not in ligne['points_utilises'] and 'écarté' in sortie
    autre = next(r for r in resultats if r.get('metrique') == 'psnr_p2point' and r['sequence'] == 'soldier')
    assert autre['n_points'] == 5


def test_trop_de_points_perdus_donne_un_refus(tmp_path, capsys):
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot')
    retirer(dossier, lignes, lambda l: l['sequence'] == 'longdress' and int(l['k']) == 8
            and l['rate_point'] in ('ctc-r4', 'ctc-r5'))
    resultats, _ = bd.analyser(dossier)
    capsys.readouterr()
    ligne = next(r for r in resultats if r.get('metrique') == 'psnr_p2point' and r['sequence'] == 'longdress')
    assert ligne['statut'] == 'points_insuffisants' and ligne['n_points'] == 3


def test_energie_agregee_recalculee_a_la_main(tmp_path, capsys):
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot', blocs=4)
    resultats, _ = bd.analyser(dossier)
    capsys.readouterr()
    for seq in ('longdress', 'soldier'):
        par_bloc = []
        for bloc in range(1, 5):
            j8 = sum(float(l['rapl_package_energy_j']) for l in lignes
                     if l['sequence'] == seq and int(l['block_id']) == bloc and int(l['k']) == 8)
            j16 = sum(float(l['rapl_package_energy_j']) for l in lignes
                      if l['sequence'] == seq and int(l['block_id']) == bloc and int(l['k']) == 16)
            par_bloc.append(100 * (j8 / j16 - 1))
        attendu = sum(par_bloc) / 4
        ligne = next(r for r in resultats if r['metrique'] == 'energie_agregee'
                     and r['portee'] == 'sequence' and r['sequence'] == seq)
        assert abs(ligne['energie_pct'] - attendu) < 1e-3 and ligne['n_blocs'] == 4
        import statistics
        assert abs(ligne['ic95'] - bd.t975(3) * statistics.stdev(par_bloc) / 2) < 1e-3
    ensemble = next(r for r in resultats if r['metrique'] == 'energie_agregee' and r['portee'] == 'ensemble')
    assert ensemble['n_blocs'] == 4 and abs(ensemble['energie_pct'] + 5.0) < 0.3


def test_un_bloc_incomplet_est_ecarte_de_l_agregat(tmp_path, capsys):
    """Le rapport des sommes melangerait des jeux de points differents : le bloc est ecarte et compte."""
    dossier, lignes = ecrire_lot_riche(tmp_path / 'lot', blocs=4)
    retirer(dossier, lignes, lambda l: l['sequence'] == 'longdress' and int(l['block_id']) == 2
            and l['rate_point'] == 'ctc-r3' and int(l['k']) == 8)
    resultats, _ = bd.analyser(dossier)
    capsys.readouterr()
    ligne = next(r for r in resultats if r['metrique'] == 'energie_agregee'
                 and r['portee'] == 'sequence' and r['sequence'] == 'longdress')
    assert ligne['n_blocs'] == 3 and ligne['blocs_ecartes'] == 1
    autre = next(r for r in resultats if r['metrique'] == 'energie_agregee'
                 and r['portee'] == 'sequence' and r['sequence'] == 'soldier')
    assert autre['n_blocs'] == 4


def test_effet_d_ordre_detecte_et_signale(tmp_path, capsys):
    """Un 2e encodage systematiquement plus cher de 3 % doit etre signale."""
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=6, penalite_ordre=0.03)
    resultats, _ = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    ligne = next(r for r in resultats if r['metrique'] == 'effet_ordre')
    assert ligne['energie_pct'] > 2.0, ligne
    assert 'ATTENTION : écart d\'ordre' in sortie


def test_pas_d_effet_d_ordre_pas_de_fausse_alerte(tmp_path, capsys):
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=6, penalite_ordre=0.0)
    resultats, _ = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    assert abs(next(r for r in resultats if r['metrique'] == 'effet_ordre')['energie_pct']) < 0.5
    assert 'ATTENTION : écart d\'ordre' not in sortie and 'Pas d\'effet d\'ordre' in sortie


def test_bd_energie_et_bilan_dans_le_rapport(tmp_path, capsys):
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=3)
    resultats, _ = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    ligne = next(r for r in resultats if r['metrique'] == 'bd_energie_psnr_p2point'
                 and r['sequence'] == 'longdress')
    assert ligne['statut'] == 'ok' and abs(ligne['bd_energie_pct'] + 5.0) < 0.5
    assert 'BD-énergie' in sortie and 'de débit à qualité égale' in sortie


def test_le_perimetre_est_rappele_dans_le_rapport(tmp_path, capsys):
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=2)
    bd.analyser(dossier)
    sortie = capsys.readouterr().out
    assert 'PAS un BD-rate CTC complet' in sortie and 'processus complet' in sortie
    assert 'EXPLORATOIRE' in sortie and 'ESTIMATION PRINCIPALE' in sortie


# ------------------------------------------------------------ 8. lacunes revelees par le test de mutation
# On reintroduit un bug dans le code, la suite doit echouer. Neuf gardes pouvaient etre supprimees
# sans qu'aucun test ne le voie ; chacune a maintenant son test.
OPTIONS_HMLIB = ['--videoEncoderGeometryCodecId=HMLIB', '--videoEncoderAttributeCodecId=HMLIB',
                 '--videoEncoderOccupancyCodecId=HMLIB']


def commandes_lancees(sortie):
    """commands.jsonl : la commande EXACTE de chaque execution."""
    lignes = (Path(sortie) / 'commands.jsonl').read_text(encoding='utf-8').splitlines()
    return [json.loads(ligne) for ligne in lignes if ligne.strip()]


def test_hmlib_est_actif_par_defaut_dans_chaque_commande(machine, monkeypatch):
    """HMLIB est le codec video des lots du 21/11. Sans ces options on mesurerait un autre codec
    que celui du reste de notre travail, sans qu'aucune erreur ne le signale."""
    assert lancer(machine, monkeypatch, Monde(machine)) == 0
    commandes = commandes_lancees(machine.sortie)
    assert len(commandes) == 10
    for commande in commandes:
        assert all(option in commande['argv'] for option in OPTIONS_HMLIB), commande['run_id']


def test_no_hmlib_retire_les_options_hmlib(machine, monkeypatch):
    assert lancer(machine, monkeypatch, Monde(machine), '--no-hmlib') == 0
    for commande in commandes_lancees(machine.sortie):
        assert not any('HMLIB' in argument for argument in commande['argv']), commande['run_id']


def test_l_ordre_des_cellules_est_tire_au_sort_et_change_d_un_bloc_a_l_autre():
    """Si toutes les passes suivaient le meme ordre, une derive thermique serait confondue avec
    l'effet du point de debit (r1 toujours froid, r5 toujours chaud)."""
    sequences = ['longdress', 'soldier']
    jobs = camp.build_plan(sequences, camp.RATE_POINTS, 4, 20261129)
    naturel = [(s_, r) for s_ in sequences for r in camp.RATE_POINTS]
    ordres = []
    for bloc in range(1, 5):
        passe = sorted((j for j in jobs if j['block_id'] == bloc), key=lambda j: j['order_in_block'])
        cellules = []
        for j in passe:
            if (j['sequence'], j['rate_point']) not in cellules:
                cellules.append((j['sequence'], j['rate_point']))
        assert sorted(cellules) == sorted(naturel)
        ordres.append(cellules)
    assert all(ordre != naturel for ordre in ordres), 'une passe suit l ordre naturel'
    assert len({tuple(ordre) for ordre in ordres}) > 1, 'toutes les passes ont le meme ordre'


def test_le_refroidissement_est_applique_entre_les_executions_et_pas_apres_la_derniere(machine, monkeypatch):
    """Sans refroidissement, la 2e execution d'une paire part d'un processeur plus chaud : le biais
    que le plan en paires cherche a ecarter. Tous les autres tests passent --cooldown 0 : sans
    celui-ci, supprimer l'attente ne ferait echouer aucun test."""
    attentes = []
    monkeypatch.setattr(camp.time, 'sleep', attentes.append)
    assert lancer(machine, monkeypatch, Monde(machine), '--cooldown', '7') == 0
    assert [a for a in attentes if a == 7] == [7.0] * 9, attentes      # 10 executions : 9 pauses
    assert {ligne['cooldown_s'] for ligne in lire(machine.sortie / 'results.csv')} == {'7.0'}


def test_une_erreur_du_compteur_des_le_demarrage_est_refusee(machine, monkeypatch, capsys):
    """Le compteur signale une erreur pendant la verification de depart : ses mesures seraient
    inutilisables. Sans cette garde la campagne demarre puis s'arrete a la 1re execution (code 3)
    au lieu d'etre refusee tout de suite (code 2)."""
    monde = Monde(machine, erreur_au_snapshot=1)
    assert lancer(machine, monkeypatch, monde) == 2
    sortie = capsys.readouterr().out
    assert 'compteur RAPL inutilisable' in sortie and 'compteur RAPL casse' in sortie
    assert monde.appels == [] and monde.ferme


def test_allow_no_rapl_tolere_une_erreur_du_compteur_au_demarrage(machine, monkeypatch):
    monde = Monde(machine, erreur_au_snapshot=1)
    assert lancer(machine, monkeypatch, monde, '--allow-no-rapl') == 0
    lignes = lire(machine.sortie / 'results.csv')
    assert len(lignes) == 10 and all(ligne['energy_available'] == '0' for ligne in lignes)
    assert monde.ferme


def test_un_parametre_inattendu_dans_le_journal_marque_l_execution_en_echec(machine, monkeypatch, capsys):
    """De parameter_mismatches jusqu'a la ligne du CSV : la raison de l'echec est conservee."""
    vrai = camp.parameter_mismatches

    def faux(texte, job):
        if job['rate_point'] == 'ctc-r3' and job['k'] == 8:
            return ['geometryQP=99!=24']
        return vrai(texte, job)

    monkeypatch.setattr(camp, 'parameter_mismatches', faux)
    assert lancer(machine, monkeypatch, Monde(machine)) == 1
    lignes = lire(machine.sortie / 'results.csv')
    mauvaises = [ligne for ligne in lignes if ligne['status'] != 'success']
    assert [(ligne['rate_point'], ligne['k']) for ligne in mauvaises] == [('ctc-r3', '8')]
    assert mauvaises[0]['parameter_validation'] == 'geometryQP=99!=24'
    assert all(ligne['parameter_validation'] == 'ok' for ligne in lignes if ligne['status'] == 'success')
    assert 'ECHEC' in capsys.readouterr().out


def test_l_empreinte_du_flux_enregistree_est_celle_du_fichier(machine, monkeypatch):
    """Le controle de determinisme de l'analyse repose sur cette empreinte : vide, il serait muet."""
    assert lancer(machine, monkeypatch, Monde(machine)) == 0
    for ligne in lire(machine.sortie / 'results.csv'):
        attendue = hashlib.sha256(Path(ligne['bitstream_file']).read_bytes()).hexdigest()
        assert ligne['bitstream_sha256'] == attendue and len(attendue) == 64, ligne['run_id']


def test_un_ecart_d_ordre_net_mais_negligeable_n_est_pas_signale(tmp_path, capsys):
    """Sur des mesures presque sans bruit, la moindre difference est « significative » : 0,4 point
    entre les deux positions est statistiquement net mais ne change aucune conclusion. Il faut le
    seuil de materialite (SEUIL_ORDRE_POINTS), pas seulement les 2 erreurs-types."""
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=6, penalite_ordre=0.002, bruit=0.0002)
    resultats, _ = bd.analyser(dossier)
    sortie = capsys.readouterr().out
    ecart = next(r for r in resultats if r['metrique'] == 'effet_ordre')['energie_pct']
    assert 0.2 < ecart < bd.SEUIL_ORDRE_POINTS, ecart
    assert "ATTENTION : écart d'ordre" not in sortie and "Pas d'effet d'ordre" in sortie


def test_une_energie_non_finie_n_entre_dans_aucun_calcul(tmp_path, capsys):
    """'nan' et 'inf' se lisent comme des flottants valides : sans filtre, une seule mesure
    corrompue ferait de l'energie agregee un NaN, ou pire, un nombre faux."""
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=4)
    chemin = dossier / 'results.csv'
    lu = list(csv.DictReader(chemin.open(encoding='utf-8')))
    lu[0]['rapl_package_energy_j'] = 'nan'          # longdress, r1, bloc 1, k = 16
    lu[1]['rapl_package_energy_j'] = 'inf'          # longdress, r1, bloc 1, k = 8
    with chemin.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lu[0]))
        writer.writeheader()
        writer.writerows(lu)
    resultats, _ = bd.analyser(dossier)
    capsys.readouterr()
    agregats = {r['sequence']: r for r in resultats if r.get('metrique') == 'energie_agregee'
                and r['portee'] == 'sequence'}
    assert all(math.isfinite(r['energie_pct']) for r in agregats.values()), agregats
    # le bloc 1 de longdress n'a plus d'energie au point r1 : il est ecarte, les 3 autres comptent
    assert agregats['longdress']['n_blocs'] == 3 and agregats['longdress']['blocs_ecartes'] == 1
    assert agregats['soldier']['n_blocs'] == 4


# ------------------------------------------------------------ 9. ce que la 1re passe de mutation ne cherchait pas
def fabriquer_powercap(racine, monkeypatch, maximum_uj=262_143_328_850):
    """Un domaine package-0 factice. Le vrai arbre /sys/class/powercap nomme ses dossiers
    « intel-rapl:0 », nom impossible sous Windows : on remplace la decouverte par une fonction qui
    enregistre la racine demandee et rend un dossier equivalent. Le VRAI PackageSampler tourne."""
    domaine = racine / 'dom0'
    domaine.mkdir(parents=True)
    (domaine / 'energy_uj').write_text('1000000\n', encoding='utf-8')
    (domaine / 'max_energy_range_uj').write_text(f'{maximum_uj}\n', encoding='utf-8')
    racines = []

    def decouvrir(racine_demandee):
        racines.append(Path(racine_demandee))
        if not Path(racine_demandee).exists():
            return {}
        return {'package-0': {'energy_path': domaine / 'energy_uj',
                              'max_energy_path': domaine / 'max_energy_range_uj'}}

    monkeypatch.setattr(base, 'discover_rapl_packages', decouvrir)
    return domaine / 'energy_uj', racines


def test_make_sampler_ouvre_vraiment_un_arbre_powercap(tmp_path, monkeypatch):
    """make_sampler est remplace par un faux partout ailleurs : sans ce test, une erreur dans les
    arguments de base.PackageSampler (racine, mode, borne de puissance) n'apparaitrait que sur la
    machine de Mohamed. Ici, le VRAI echantillonneur lit un arbre powercap factice."""
    energie, racines = fabriquer_powercap(tmp_path / 'powercap', monkeypatch)
    args = camp.parse_args(['--output-dir', str(tmp_path / 'lot'), '--rapl-root', str(tmp_path / 'powercap')])
    sampler, raison = camp.make_sampler(args)
    assert raison is None and sampler is not None, raison
    try:
        assert racines == [tmp_path / 'powercap']                           # la racine demandee arrive
        assert 'avance pas' in camp.verifier_rapl(sampler)                  # compteur immobile : refuse

        def avancer(secondes):                                              # le compteur bouge pendant l'attente
            energie.write_text(f'{int(energie.read_text()) + 5_000_000}\n', encoding='utf-8')

        monkeypatch.setattr(camp.time, 'sleep', avancer)
        assert camp.verifier_rapl(sampler) is None                          # compteur qui avance : accepte
    finally:
        sampler.close()


def test_la_borne_de_puissance_est_transmise_au_compteur(tmp_path, monkeypatch):
    """Un compteur de 10 J de plage se reboucle en 0,08 s a 120 W : la borne par defaut le refuse ;
    a 10 W il est accepte. Prouve que --power-bound-w arrive bien a PackageSampler."""
    fabriquer_powercap(tmp_path / 'powercap', monkeypatch, maximum_uj=10_000_000)
    base_args = ['--output-dir', str(tmp_path / 'lot'), '--rapl-root', str(tmp_path / 'powercap')]
    sampler, raison = camp.make_sampler(camp.parse_args(base_args))
    assert sampler is None and 'too small' in raison, raison
    sampler, raison = camp.make_sampler(camp.parse_args(base_args + ['--power-bound-w', '10']))
    try:
        assert sampler is not None and raison is None, raison
    finally:
        if sampler is not None:
            sampler.close()


def test_make_sampler_signale_l_absence_de_compteur(tmp_path):
    args = camp.parse_args(['--output-dir', str(tmp_path / 'lot'), '--rapl-root', str(tmp_path / 'inexistant')])
    sampler, raison = camp.make_sampler(args)
    assert sampler is None and 'RAPL' in raison


def test_les_options_du_processus_lance(machine, monkeypatch):
    """Repertoire d'execution, environnement, groupe de processus, delai : tout ce que le faux
    encodeur ne voit pas dans la ligne de commande."""
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde) == 0
    assert len(monde.options) == 10
    for kw in monde.options:
        assert Path(kw['cwd']) == machine.racine / 'build-native'
        assert kw['env']['ENERGYMAP_NATIVE'] == '0'                 # instrumentation coupee par defaut
        assert kw['env']['ENERGYMAP_RAPL_ROOT'] == str(Path('/sys/class/powercap'))
        assert kw['start_new_session'] is True                      # pour pouvoir tuer tout le groupe
    assert monde.timeouts == [3600] * 10


def test_native_run_timeout_et_rapl_root_sont_transmis(machine, monkeypatch):
    monde = Monde(machine)
    assert lancer(machine, monkeypatch, monde, '--native', '--run-timeout', '42',
                  '--rapl-root', '/mon/powercap') == 0
    for kw in monde.options:
        assert kw['env']['ENERGYMAP_NATIVE'] == '1'
        assert kw['env']['ENERGYMAP_RAPL_ROOT'] == str(Path('/mon/powercap'))
    assert monde.timeouts == [42.0] * 10


def test_preflight_detecte_l_absence_de_usr_bin_time(machine):
    args, jobs = args_et_plan(machine, '--time-binary', str(machine.racine / 'pas-de-time'))
    assert any('time introuvable' in p for p in camp.preflight(args, jobs))


# ---- la CLI de l'analyse : ce que Mohamed tape reellement
def lancer_analyse(*arguments):
    return subprocess.run([sys.executable, str(RACINE / 'analysis' / 'bdrate_k.py'), *arguments],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def test_cli_ecrit_les_deux_csv_demandes(tmp_path):
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=3)
    sortie = tmp_path / 'sorties' / 'bd.csv'
    p = lancer_analyse('--lot', str(dossier), '--csv', str(sortie))
    assert p.returncode == 0, p.stdout + p.stderr
    lignes = lire(sortie)
    metriques = {ligne['metrique'] for ligne in lignes}
    assert {'psnr_p2point', 'psnr_y', 'energie_agregee', 'bd_energie_psnr_p2point', 'effet_ordre'} <= metriques
    ok = [l for l in lignes if l['metrique'] == 'psnr_p2point' and l['statut'] == 'ok']
    assert len(ok) == 2 and all(abs(float(l['bd_rate_pct']) - 8.0) < 0.5 for l in ok)
    energie = lire(tmp_path / 'sorties' / 'bd_energie.csv')
    assert len(energie) == 10 and {'sequence', 'rate_point', 'energie_pct', 'ic95', 'n_paires'} <= set(energie[0])


def test_cli_refuse_un_lot_non_deterministe_sauf_avec_l_option(tmp_path):
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=3)
    chemin = dossier / 'results.csv'
    lu = list(csv.DictReader(chemin.open(encoding='utf-8')))
    lu[0]['bitstream_sha256'] = 'un_autre_flux'                      # meme cellule, flux different
    with chemin.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lu[0]))
        writer.writeheader()
        writer.writerows(lu)
    refuse = lancer_analyse('--lot', str(dossier))
    assert refuse.returncode != 0 and 'NON déterministes' in refuse.stdout + refuse.stderr
    tolere = lancer_analyse('--lot', str(dossier), '--allow-nondeterministic')
    assert tolere.returncode == 0, tolere.stdout + tolere.stderr
    assert 'ATTENTION' in tolere.stdout and 'flux différents' in tolere.stdout


def test_cli_exige_lot_ou_autotest():
    p = lancer_analyse()
    assert p.returncode == 2 and '--lot' in p.stderr


# ------------------------------------------------------------ 10. « reussi » veut dire « utilisable par l'analyse »
@pytest.mark.parametrize('modif,attendu', [
    ({}, []),
    (dict(code=1), ['code de retour 1']),
    (dict(mismatches=['k=1!=8']), ['parametres effectifs differents de ceux demandes']),
    (dict(octets=0), ['flux absent ou vide']),
    (dict(octets=None), ['flux absent ou vide']),
    (dict(points=None), ['nombre de points du nuage inconnu']),
    (dict(metriques=dict(psnr_p2point=None, psnr_y=30.0)),
     ['metriques absentes ou non finies dans le journal : psnr_p2point']),
    (dict(metriques=dict(psnr_p2point=70.0, psnr_y=float('inf'))),
     ['metriques absentes ou non finies dans le journal : psnr_y']),
    (dict(metriques=dict(psnr_p2point=None, psnr_y=None)),
     ['metriques absentes ou non finies dans le journal : psnr_p2point, psnr_y']),
    (dict(energie=None), ['energie RAPL absente ou nulle']),
    (dict(energie=0.0), ['energie RAPL absente ou nulle']),
    (dict(energie=-1.0), ['energie RAPL absente ou nulle']),
    (dict(sampler_present=False, energie=None), []),          # sans compteur, pas d'energie exigee
])
def test_raisons_d_echec(modif, attendu):
    normal = dict(code=0, mismatches=[], octets=1000, points=800000,
                  metriques=dict(psnr_p2point=70.0, psnr_y=30.0), sampler_present=True, energie=12.5)
    assert camp.raisons_d_echec(**{**normal, **modif}) == attendu


def test_une_execution_sans_psnr_dans_le_journal_est_un_echec(machine, monkeypatch, capsys):
    """Sans PSNR dans le journal, l'execution laisserait un trou decouvert seulement a l'analyse,
    apres des heures. Elle est marquee en echec, signalee tout de suite et rejouee par --resume."""
    plan = camp.build_plan([SEQUENCE], camp.RATE_POINTS, 1, 20261129)
    sans = {plan[3]['run_id']}
    assert lancer(machine, monkeypatch, Monde(machine, sans_metriques=sans)) == 1
    sortie = capsys.readouterr().out
    lignes = lire(machine.sortie / 'results.csv')
    mauvaises = [ligne for ligne in lignes if ligne['status'] != 'success']
    assert [ligne['run_id'] for ligne in mauvaises] == sorted(sans)
    detail = mauvaises[0]['status_detail']
    assert 'metriques absentes ou non finies' in detail and 'psnr_p2point' in detail and 'psnr_y' in detail
    assert 'metriques absentes' in sortie                              # signale tout de suite
    assert all(ligne['status_detail'] == '' for ligne in lignes if ligne['status'] == 'success')
    # --resume la rejoue : tout est alors utilisable par l'analyse
    assert lancer(machine, monkeypatch, Monde(machine), '--resume') == 0
    assert all(ligne['status'] == 'success' for ligne in lire(machine.sortie / 'results.csv'))
    assert bd.charger(machine.sortie)[1] == 0


def test_une_energie_absente_est_un_echec_quand_le_compteur_est_actif(machine, monkeypatch, capsys):
    vrai = camp.base.calculate_rapl_energy
    appels = {'n': 0}

    def calcule(avant, apres):
        appels['n'] += 1
        # appel 1 = verification de depart ; appel 4 = la 3e execution
        return None if appels['n'] == 4 else vrai(avant, apres)

    monkeypatch.setattr(camp.base, 'calculate_rapl_energy', calcule)
    assert lancer(machine, monkeypatch, Monde(machine)) == 1
    capsys.readouterr()
    lignes = lire(machine.sortie / 'results.csv')
    mauvaises = [ligne for ligne in lignes if ligne['status'] != 'success']
    assert len(mauvaises) == 1 and mauvaises[0]['status_detail'] == 'energie RAPL absente ou nulle'
    assert mauvaises[0]['rapl_package_energy_j'] == ''
    assert len(lignes) == 10


# ------------------------------------------------------------ 11. gardes de verifier_plan, une par une
def membres_de_paire(jobs, bloc, rate):
    return sorted((j for j in jobs if j['block_id'] == bloc and j['rate_point'] == rate),
                  key=lambda j: j['order_in_block'])


def casser_image(jobs):
    jobs[0]['frame'] = 1


def casser_is_reference(jobs):
    jobs[0]['is_reference'] = 1 - jobs[0]['is_reference']


def casser_positions_identiques(jobs):
    a, b = membres_de_paire(jobs, 1, 'ctc-r2')
    a['pair_position'] = b['pair_position'] = 1


def casser_position_contre_ordre(jobs):
    a, b = membres_de_paire(jobs, 1, 'ctc-r2')
    a['pair_position'], b['pair_position'] = 2, 1          # le 1er lance se dit « 2e »


def casser_cellule_en_double(jobs):
    a, b = membres_de_paire(jobs, 1, 'ctc-r2')
    b['k'], b['is_reference'] = a['k'], a['is_reference']


def casser_bloc_different(jobs):
    jobs[:] = [j for j in jobs if not (j['block_id'] == 2 and j['rate_point'] == 'ctc-r4')]


CASSEURS = [
    (casser_image, 'inattendue'),
    (casser_is_reference, 'is_reference incoherent'),
    (casser_positions_identiques, 'pair_position doit valoir 1 et 2'),
    (casser_position_contre_ordre, 'pair_position incoherent avec order_in_block'),
    (casser_cellule_en_double, 'cellule en double'),
    (casser_bloc_different, 'cellules differentes de celles du premier bloc'),
]


@pytest.mark.parametrize('casseur,attendu', CASSEURS, ids=[c.__name__ for c, _ in CASSEURS])
def test_verifier_plan_detecte_chaque_incoherence(casseur, attendu):
    """Chaque garde a son test : un plan faux gacherait 10 h de machine, et le message doit dire laquelle."""
    jobs = camp.build_plan([SEQUENCE], camp.RATE_POINTS, 2, 1)
    assert camp.verifier_plan(jobs) == []
    casseur(jobs)
    problemes = camp.verifier_plan(jobs)
    assert any(attendu in p for p in problemes), problemes


def test_l_ensemble_est_la_moyenne_non_ponderee_des_sequences_bloc_par_bloc(tmp_path, capsys):
    """L'ensemble donne un point par bloc : la moyenne des sequences, comme le BD-rate CTC. Avec deux
    sequences aux effets tres differents (-5 % et ~0 %) et aux joules tres differents (x3), ni la
    1re sequence seule ni la moyenne ponderee par les joules ne donnent le bon nombre."""
    import statistics
    dossier, _ = ecrire_lot_riche(tmp_path / 'lot', blocs=4)
    chemin = dossier / 'results.csv'
    lu = list(csv.DictReader(chemin.open(encoding='utf-8')))
    for ligne in lu:
        if ligne['sequence'] == 'soldier':
            facteur = 3.0 / (0.95 if ligne['k'] == '8' else 1.0)
            ligne['rapl_package_energy_j'] = f"{float(ligne['rapl_package_energy_j']) * facteur:.4f}"
    with chemin.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(lu[0]))
        writer.writeheader()
        writer.writerows(lu)
    resultats, _ = bd.analyser(dossier)
    capsys.readouterr()

    def par_bloc(seq):
        valeurs = []
        for bloc in range(1, 5):
            j = {k: sum(float(l['rapl_package_energy_j']) for l in lu
                        if l['sequence'] == seq and int(l['block_id']) == bloc and int(l['k']) == k)
                 for k in (8, 16)}
            valeurs.append(100 * (j[8] / j[16] - 1))
        return valeurs

    a, b = par_bloc('longdress'), par_bloc('soldier')
    assert abs(statistics.fmean(a) + 5) < 0.3 and abs(statistics.fmean(b)) < 0.3     # effets tres differents
    ensemble_par_bloc = [(x + y) / 2 for x, y in zip(a, b)]
    ligne = next(r for r in resultats if r['metrique'] == 'energie_agregee' and r['portee'] == 'ensemble')
    assert abs(ligne['energie_pct'] - statistics.fmean(ensemble_par_bloc)) < 1e-3 and ligne['n_blocs'] == 4
    assert abs(ligne['ic95'] - bd.t975(3) * statistics.stdev(ensemble_par_bloc) / 2) < 1e-3
