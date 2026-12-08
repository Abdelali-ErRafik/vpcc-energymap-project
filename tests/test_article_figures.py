"""Garde-fous de lisibilité des figures de l'article (analysis/article_figures.py).

Ces tests construisent les figures SANS les dessiner ni les écrire (S.sauver est remplacée) : ils vérifient la
géométrie et le contenu des objets matplotlib, pas l'apparence finale. Ils protègent trois corrections demandées
après relecture des figures :

  * aucune barre d'incertitude n'est coupée par le cadre (fig. 2 et 4 de l'article : fig10 et fig6) ;
  * les trois sous-étapes de la génération des patches marquées « intervalles trop courts » sont hachurées (fig. 6) ;
  * la figure du modèle M4 (fig. 12) dit que M4 est calibré sur des encodages de la séquence testée.

Importer article_style change les réglages GLOBAUX de matplotlib (backend, polices, tailles). Le module n'est donc
chargé que dans la fixture `F`, qui remet ces réglages en état à la fin : sans cela, les autres tests de la suite
(par exemple l'audit des polices de test_suivi_23_11.py) verraient les réglages de l'article.
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def F():
    """Le module article_figures, importé à la demande ; les réglages globaux de matplotlib sont restaurés ensuite."""
    reglages, backend = matplotlib.rcParams.copy(), matplotlib.get_backend()
    sys.path.insert(0, str(RACINE / "analysis"))
    try:
        import article_figures
        yield article_figures
    finally:
        sys.path.remove(str(RACINE / "analysis"))
        # switch_backend, pas matplotlib.use : après un simple rcParams.update, `use` croit le backend déjà bon
        # (la chaîne est identique) et laisse pyplot sur « pdf », qui n'a pas de get_renderer.
        import matplotlib.pyplot as plt
        plt.switch_backend(backend)
        matplotlib.rcParams.update(reglages)


@pytest.fixture
def capture(monkeypatch, F):
    """Remplace S.sauver : la figure est construite, jamais rendue (pas de LaTeX nécessaire).

    Les figures créées sont fermées à la fin : pyplot les garde sinon en mémoire, et un test ultérieur qui parcourt
    les figures ouvertes (audit des polices de test_suivi_23_11.py) y trouverait un canevas PDF sans rendu.
    """
    import matplotlib.pyplot as plt
    avant = set(plt.get_fignums())
    prises = []
    monkeypatch.setattr(F.S, "sauver", lambda fig, nom, largeur: prises.append((nom, fig)))
    yield prises
    for numero in set(plt.get_fignums()) - avant:
        plt.close(numero)


def segments_d_incertitude(ax):
    """Toutes les extrémités des barres d'erreur (LineCollection) d'un axe : (x_min, x_max, y_min, y_max)."""
    pts = np.concatenate([np.asarray(seg, float) for c in ax.collections if hasattr(c, "get_segments")
                          for seg in c.get_segments()])
    return pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()


def test_limites_englobantes_contiennent_tout_et_sont_arrondies(F):
    lo, hi = F.limites_englobantes([-12.4, 3.0], [18.7, np.nan], pas=5)
    assert (lo, hi) == (-15.0, 20.0)
    lo, hi = F.limites_englobantes([-19.5], [35.5], pas=5)
    assert (lo, hi) == (-20.0, 40.0)
    assert F.limites_englobantes([0.0, 5.0], pas=5) == [0.0, 5.0]        # pile sur un multiple : pas de marge inventée


def test_fig10_aucune_barre_d_incertitude_coupee(F, capture):
    F.fig10_validation_sous_etapes()
    (nom, fig), = capture
    ax = fig.axes[0]
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    xm, xM, ym, yM = segments_d_incertitude(ax)
    assert y0 <= ym and yM <= y1, f"barre coupée : IC de {ym:.1f} à {yM:.1f} pour des limites {y0}..{y1}"
    assert x0 <= xm and xM <= x1
    p = pd.read_csv(RACINE / "results" / "suivi_23_11_prediction.csv")
    assert (p.run_pct - p.run_ic95).min() >= y0 and (p.run_pct + p.run_ic95).max() <= y1
    assert (x0, x1) == (y0, y1)                  # mêmes limites sur les deux axes : l'identité reste à 45°


def test_fig6_aucune_barre_d_incertitude_coupee(F, capture):
    runs = pd.read_csv(F.DOSSIER / "runs.csv")
    F.fig6_replication(runs)
    (nom, fig), = capture
    ax = fig.axes[0]
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    xm, xM, ym, yM = segments_d_incertitude(ax)
    assert x0 <= xm and xM <= x1, f"barre horizontale coupée : {xm:.1f}..{xM:.1f} pour {x0}..{x1}"
    assert y0 <= ym and yM <= y1, f"barre verticale coupée : {ym:.1f}..{yM:.1f} pour {y0}..{y1}"
    assert (x0, x1) == (y0, y1)


def test_fig2_trois_sous_etapes_courtes_hachurees_dans_le_panneau_a(F, capture):
    F.fig2_sous_etapes()
    (nom, fig), = capture
    a, b, c = fig.axes[:3]
    hachurees = [p for p in a.patches if p.get_hatch()]
    assert len(hachurees) == 3, "les trois sous-étapes `short_intervals_unreliable` doivent être hachurées"
    assert len(a.patches) == 5
    assert not [p for ax in (b, c) for p in ax.patches if p.get_hatch()], "les panneaux HM ne portent pas ce marquage"
    legende = a.get_legend()
    assert legende is not None and "indicative" in legende.get_texts()[0].get_text()
    # ce sont exactement les sous-étapes que le protocole marque, et elles pèsent 17 à 35 % de la somme brute
    s = pd.read_csv(RACINE / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
    s = s[(s.is_reference == 1) & s.stage_name.str.startswith("patch_generation.")].copy()
    s["enfant"] = s.stage_name.str.split(".").str[1]
    assert set(s[s.measurement_status == "short_intervals_unreliable"].enfant) == {
        "connected_components", "patch_construction_finalization", "spatial_preparation"}
    s["part"] = 100 * s.raw_stage_energy_j / s.groupby("run_id").raw_stage_energy_j.transform("sum")
    courts = s[s.measurement_status == "short_intervals_unreliable"].groupby(["run_id", "sequence"]).part.sum()
    par_sequence = courts.groupby("sequence").mean()
    assert round(par_sequence.min()) == 17 and round(par_sequence.max()) == 35, par_sequence.round(1).to_dict()


def test_fig5_dit_que_m4_est_calibre_sur_la_sequence_testee(F, capture):
    F.fig5_modeles()
    (nom, fig), = capture
    ax = fig.axes[0]
    textes = " ".join(t.get_text() for t in ax.texts)
    assert "four reference encodings of" in textes and "H2" in textes
    # « quatre » dans la figure et dans la légende LaTeX : c'est bien ce que contiennent les données
    p = pd.read_csv(F.DOSSIER / "modele_predictions.csv")
    calib = p[(p.modele == "M4") & p.calibration].groupby("sequence").size()
    assert calib.to_dict() == {q: 4 for q in F.SEQS}
    # ces encodages ne sont pas évalués : le panneau (b) ne montre que les autres
    b = fig.axes[1]
    n_points = sum(len(c.get_offsets()) for c in b.collections)
    assert n_points == int(((p.modele == "M4") & ~p.calibration).sum())
