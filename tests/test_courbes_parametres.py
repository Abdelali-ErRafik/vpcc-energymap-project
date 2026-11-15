#!/usr/bin/env python3
"""Validation des courbes par parametre (analysis/fig_courbes_parametres.py).

    pytest tests/test_courbes_parametres.py -v

Chaque exigence du cahier des charges de Mohamed est un test :

  1. exactement quatre figures separees, aux bonnes valeurs ;
  2. moyennes et IC recalcules par un chemin independant (results.csv lu
     directement) ;
  3. IC de largeur nulle CONSERVE quand les repetitions sont identiques ;
  4. un balayage ne melange pas les references des autres balayages ;
  5. executions echouees exclues, valeur absente jamais remplacee par zero ;
  6. axe X : seulement les valeurs testees, triees ;
  7. chaque point annote de sa valeur, annotations sans chevauchement,
     aucune etiquette sur un marqueur ;
  8. couleurs et marqueurs identiques d'une figure a l'autre ;
  9. une courbe plate n'est pas grossie en variation.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

LOT = RACINE / "data" / "repeated_energy_ci_v1"
pytestmark = pytest.mark.skipif(not LOT.exists(), reason="lot absent")

import fig_courbes_parametres as F  # noqa: E402
import fig_suivi_complet as C  # noqa: E402
from palette import theme  # noqa: E402

T = theme(False)
SEQS = ["longdress", "loot", "redandblack", "soldier"]


@pytest.fixture(scope="module")
def r():
    return C.charger_complet()[0]


@pytest.fixture(scope="module")
def figures(r):
    """Les 16 figures (4 metriques x 4 parametres), construites une fois."""
    sortie = {}
    for metrique in F.METRIQUES:
        for parametre, valeurs in F.BALAYAGES:
            sortie[(metrique, parametre)] = F.construire_figure(r, parametre, valeurs, metrique, T)
    yield sortie
    plt.close("all")


# =====================================================================
# 1. Quatre figures, bonnes valeurs
# =====================================================================
def test_les_quatre_balayages_demandes():
    assert F.BALAYAGES == [("iterationCountRefineSegmentation", [5, 10, 20]),
                           ("nnNormalEstimation", [8, 16, 32]),
                           ("geometryQP", [16, 24, 32]),
                           ("attributeQP", [22, 32, 42])]


def test_exactement_quatre_figures_separees_par_metrique(r, tmp_path):
    chemins = F.figures_metrique(r, "psnr_y", T, dossier=tmp_path)
    assert len(chemins) == 4
    assert sorted(p.name for p in chemins) == sorted(
        f"psnr_y_{p}.png" for p, _ in F.BALAYAGES)
    assert all(p.exists() and p.stat().st_size > 10_000 for p in chemins)
    assert len(list(tmp_path.glob("*.png"))) == 4, "une figure en trop"


# =====================================================================
# 2. Recalcul independant
# =====================================================================
@pytest.mark.parametrize("metrique", ["psnr_y", "psnr_geo", "bpp"])
def test_moyennes_et_ic_recalcules_depuis_results_csv(r, metrique):
    brut = pd.read_csv(LOT / "results.csv")
    col = F.METRIQUES[metrique]["col"]
    for parametre, valeurs in F.BALAYAGES:
        s = F.serie(r, parametre, metrique)
        assert len(s) == 12                     # 4 sequences x 3 valeurs
        assert sorted(s.valeur.unique()) == valeurs
        for _, x in s.iterrows():
            g = brut[(brut.status == "success") & (brut.parameter == parametre)
                     & (brut.parameter_value == x.valeur) & (brut.sequence == x.sequence)]
            assert len(g) == x.n == 5
            assert x.moyenne == pytest.approx(g[col].mean(), rel=1e-12)
            attendu = 0.0 if g[col].nunique() == 1 else sps.sem(g[col]) * sps.t.ppf(0.975, 4)
            assert x.ic95 == pytest.approx(attendu, abs=1e-12)


def test_energie_recalculee_depuis_les_etapes(r):
    """Energie de l'encodeur : somme des 7 sous-modules lue dans stage_energy.csv."""
    brut = pd.read_csv(LOT / "stage_energy.csv")
    runs = pd.read_csv(LOT / "results.csv")
    s = F.serie(r, "geometryQP", "energie")
    x = s[(s.sequence == "loot") & (s.valeur == 16)].iloc[0]
    ids = runs[(runs.parameter == "geometryQP") & (runs.parameter_value == 16)
               & (runs.sequence == "loot")].run_id
    b = brut[brut.run_id.isin(ids) & brut.stage_name.isin(C.B.ENC7)
             & (brut.measurement_status == "ok")]
    par_run = b.groupby("run_id").stage_energy_j.sum()
    assert len(par_run) == 5
    assert x.moyenne == pytest.approx(par_run.mean(), rel=1e-12)
    assert x.ic95 == pytest.approx(sps.sem(par_run) * sps.t.ppf(0.975, 4), rel=1e-9)


# =====================================================================
# 3. IC de largeur nulle conserve
# =====================================================================
def test_psnr_y_est_deterministe_ic_nuls_conserves(r):
    for parametre, _ in F.BALAYAGES:
        s = F.serie(r, parametre, "psnr_y")
        assert (s.n == 5).all()
        assert s.ic95.notna().all(), "un IC de largeur nulle ne doit pas disparaitre"
        assert (s.ic95 == 0.0).all()


def test_une_seule_repetition_n_a_pas_d_ic(r):
    un = r[(r.parameter == "geometryQP") & (r.parameter_value == 16) & (r.sequence == "loot")].head(1)
    autres = r[~((r.parameter == "geometryQP") & (r.parameter_value == 16) & (r.sequence == "loot"))]
    s = F.serie(pd.concat([autres, un]), "geometryQP", "psnr_y")
    x = s[(s.sequence == "loot") & (s.valeur == 16)].iloc[0]
    assert x.n == 1 and np.isnan(x.ic95)


def test_energie_a_des_ic_non_nuls(r):
    s = F.serie(r, "nnNormalEstimation", "energie")
    assert (s.ic95 > 0).all()


# =====================================================================
# 4. Pas de melange des references entre balayages
# =====================================================================
def test_un_balayage_ne_melange_pas_les_references_des_autres(r):
    avant = F.serie(r, "nnNormalEstimation", "psnr_y")
    truque = r.copy()
    m = (truque.parameter == "geometryQP") & (truque.is_reference == 1)
    assert m.sum() == 20
    truque.loc[m, "psnr_y"] += 10.0           # la reference du balayage geometryQP change
    apres_nn = F.serie(truque, "nnNormalEstimation", "psnr_y")
    pd.testing.assert_frame_equal(avant, apres_nn)          # nn : strictement identique
    apres_geo = F.serie(truque, "geometryQP", "psnr_y")
    ref_geo = apres_geo[apres_geo.valeur == 24]
    assert (ref_geo.moyenne > 40).all()
    assert (ref_geo.n == 5).all(), "la reference d'un balayage compte 5 repetitions, pas 20"


# =====================================================================
# 5. Echecs exclus, jamais de zero
# =====================================================================
def test_une_execution_echouee_est_exclue(r):
    cible = r[(r.parameter == "attributeQP") & (r.parameter_value == 22) & (r.sequence == "soldier")]
    truque = r.copy()
    i = cible.index[0]
    truque.loc[i, "status"] = "failed"
    truque.loc[i, "psnr_y"] = 0.0
    s = F.serie(truque, "attributeQP", "psnr_y")
    x = s[(s.sequence == "soldier") & (s.valeur == 22)].iloc[0]
    assert x.n == 4
    assert x.moyenne == pytest.approx(cible.drop(index=i).psnr_y.mean())
    assert x.moyenne > 30, "l'echec a ete compte comme un zero"


def test_une_valeur_absente_n_est_jamais_remplacee_par_zero(r):
    sans = r[~((r.parameter == "geometryQP") & (r.parameter_value == 32) & (r.sequence == "loot"))]
    s = F.serie(sans, "geometryQP", "psnr_y")
    assert len(s) == 11
    assert s[(s.sequence == "loot") & (s.valeur == 32)].empty
    assert (s.moyenne > 0).all()


def test_une_valeur_manquante_n_entre_pas_dans_la_moyenne(r):
    truque = r.copy()
    i = truque[(truque.parameter == "nnNormalEstimation") & (truque.sequence == "loot")
               & (truque.parameter_value == 8)].index[0]
    truque.loc[i, "psnr_y"] = np.nan
    s = F.serie(truque, "nnNormalEstimation", "psnr_y")
    x = s[(s.sequence == "loot") & (s.valeur == 8)].iloc[0]
    assert x.n == 4 and x.moyenne > 30


# =====================================================================
# 6-9. Figures
# =====================================================================
CAS = [(m, p) for m in F.METRIQUES for p, _ in F.BALAYAGES]


@pytest.mark.parametrize("metrique,parametre", CAS)
def test_axe_x_seulement_les_valeurs_testees_triees(figures, metrique, parametre):
    _, ax, _, _ = figures[(metrique, parametre)]
    valeurs = dict(F.BALAYAGES)[parametre]
    assert list(ax.get_xticks()) == valeurs
    assert [t.get_text() for t in ax.get_xticklabels()] == [str(v) for v in valeurs]


@pytest.mark.parametrize("metrique,parametre", CAS)
def test_chaque_point_est_annote_de_sa_valeur(figures, metrique, parametre):
    _, _, textes, df = figures[(metrique, parametre)]
    nd = F.METRIQUES[metrique]["nd"]
    assert len(textes) == len(df) == 12
    attendu = sorted(F.fr(v, nd) for v in df.moyenne)
    assert sorted(t.get_text() for t in textes) == attendu


@pytest.mark.parametrize("metrique,parametre", CAS)
def test_annotations_sans_chevauchement(figures, metrique, parametre):
    fig, ax, textes, df = figures[(metrique, parametre)]
    boites = F.boites_pixels(fig, textes)
    for i in range(len(boites)):
        for j in range(i + 1, len(boites)):
            assert not boites[i].overlaps(boites[j]), (textes[i].get_text(), textes[j].get_text())
    # dans la figure
    f = fig.bbox
    for b, t in zip(boites, textes):
        assert b.x0 >= f.x0 and b.x1 <= f.x1 and b.y0 >= f.y0 and b.y1 <= f.y1, t.get_text()
    # aucune etiquette ne recouvre un marqueur (les siens compris)
    centres = [ax.transData.transform((x.valeur, x.moyenne)) for _, x in df.iterrows()]
    for b, t in zip(boites, textes):
        for cx, cy in centres:
            assert not (b.x0 <= cx <= b.x1 and b.y0 <= cy <= b.y1), \
                f"l'etiquette {t.get_text()} recouvre un marqueur"


@pytest.mark.parametrize("metrique,parametre", CAS)
def test_les_points_traces_sont_les_moyennes_exactes(figures, metrique, parametre):
    """Aucune valeur inventee : l'ordonnee de chaque point est la moyenne calculee."""
    _, ax, _, df = figures[(metrique, parametre)]
    traces = {}
    for c, q in zip(ax.containers, SEQS):
        x, y = c.lines[0].get_data()
        traces[q] = dict(zip(x, y))
    for _, p in df.iterrows():
        assert traces[p.sequence][p.valeur] == pytest.approx(p.moyenne, abs=1e-12)
    assert sum(len(v) for v in traces.values()) == 12


@pytest.mark.parametrize("parametre", [p for p, _ in F.BALAYAGES])
def test_une_courbe_plate_n_est_pas_amplifiee(figures, parametre):
    """PSNR : l'axe Y couvre au moins 1 dB, donc 0,07 dB ne ressemble pas a 5 dB."""
    for metrique, minimum in (("psnr_y", 1.0), ("psnr_geo", 1.0)):
        _, ax, _, _ = figures[(metrique, parametre)]
        lo, hi = ax.get_ylim()
        assert hi - lo >= minimum - 1e-9


def test_couleurs_et_marqueurs_identiques_sur_toutes_les_figures(figures):
    attendu = None
    for (metrique, parametre), (_, ax, _, _) in figures.items():
        vus = {}
        for c, q in zip(ax.containers, SEQS):
            vus[q] = (c.lines[0].get_color(), c.lines[0].get_marker())
        assert len({v[0] for v in vus.values()}) == 4        # 4 couleurs distinctes
        assert len({v[1] for v in vus.values()}) == 4        # 4 marqueurs distincts
        if attendu is None:
            attendu = vus
        assert vus == attendu, (metrique, parametre)


def test_barres_d_erreur_dessinees_meme_de_largeur_nulle(figures):
    _, ax, _, _ = figures[("psnr_y", "geometryQP")]
    assert len(ax.containers) == 4
    for c in ax.containers:
        assert c.has_yerr and len(c.lines[2]) == 1, "barres d'erreur absentes"


# =====================================================================
# 10. Figures de synthese
# =====================================================================
def test_debit_distorsion_borne_k_et_iterations(r, tmp_path):
    cfg = pd.read_csv(C.RESULTATS / "suivi_complet_configs.csv")
    _, (d_y, d_g, d_b) = F.fig_debit_distorsion(cfg, T, dossier=tmp_path)
    brut = pd.read_csv(LOT / "results.csv")
    ref = brut[brut.is_reference == 1].groupby("sequence").first()
    pires = []
    for p in ("nnNormalEstimation", "iterationCountRefineSegmentation"):
        c = brut[(brut.parameter == p) & (brut.is_reference == 0)].groupby(
            ["parameter_value", "sequence"]).first().reset_index()
        for _, x in c.iterrows():
            pires.append((abs(x.psnr_y - ref.loc[x.sequence, "psnr_y"]),
                          abs(x.psnr_p2point - ref.loc[x.sequence, "psnr_p2point"]),
                          abs(100 * (x.total_bpp / ref.loc[x.sequence, "total_bpp"] - 1))))
    assert d_y == pytest.approx(max(p[0] for p in pires), abs=1e-9)
    assert d_g == pytest.approx(max(p[1] for p in pires), abs=1e-9)
    assert d_b == pytest.approx(max(p[2] for p in pires), abs=1e-9)


def test_energie_debit_cite_l_effet_apparie(tmp_path):
    cfg = pd.read_csv(C.RESULTATS / "suivi_complet_configs.csv")
    enc = pd.read_csv(C.RESULTATS / "suivi_16_11_effets.csv")
    k8 = enc[(enc.parametre == "nnNormalEstimation") & (enc.valeur == 8)].iloc[0].variation_pct
    _, (de, db) = F.fig_energie_debit(cfg, k8, T, dossier=tmp_path)
    assert de == k8                       # un meme effet, un seul chiffre
    assert -4.0 < de < -3.5
    assert db == pytest.approx(1.0, abs=0.1)
