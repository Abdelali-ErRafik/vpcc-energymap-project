#!/usr/bin/env python3
"""Lisibilite et exactitude des figures du suivi du 16/11.

    pytest tests/test_figures_lisibles.py -v

CE QUE CES TESTS VERROUILLENT
-----------------------------
Consigne : « les figures doivent etre faciles a lire, aussi dans le markdown ».
Un apercu markdown montre ~900 px de large : une figure plus large est reduite
et son texte devient minuscule. On verifie donc :

  1. chaque figure du document fait 880 a 1 000 px de large (affichage naturel) ;
  2. aucun texte de figure ne depasse en dessous de 9 pt ;
  3. chaque figure a au plus 4 panneaux ;

et, parce qu'une jolie figure fausse est pire qu'une laide, que ses chiffres
sont ceux des CSV et se recalculent par un chemin independant.
"""

import re
import struct
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.text import Text  # noqa: E402
import numpy as np
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

LOT = RACINE / "data" / "repeated_energy_ci_v1"
DOC = RACINE / "docs" / "SUIVI_COMPLET_16_11_2026.md"
RES = RACINE / "results"
pytestmark = pytest.mark.skipif(
    not (LOT.exists() and DOC.exists() and (RES / "suivi_complet_reference.csv").exists()),
    reason="lot, document ou CSV absents")

import fig_courbes_parametres as FCP  # noqa: E402
import fig_lisibles as FL  # noqa: E402
import fig_suivi_16_11 as B  # noqa: E402
import fig_suivi_complet as C  # noqa: E402
from palette import theme  # noqa: E402

T = theme(False)
TAILLE_MIN_PT = 9.0


@pytest.fixture(scope="module")
def donnees():
    return C.charger_complet()


@pytest.fixture(scope="module")
def figures(donnees):
    r, s = donnees
    sortie = FL.toutes(r, s)
    yield sortie
    plt.close("all")


@pytest.fixture(scope="module")
def courbes(donnees):
    r, _ = donnees
    sortie = {}
    for metrique, parametre in (("psnr_y", "attributeQP"), ("psnr_y", "nnNormalEstimation"),
                                ("energie", "geometryQP"), ("psnr_geo", "attributeQP")):
        valeurs = dict(FCP.BALAYAGES)[parametre]
        sortie[(metrique, parametre)] = FCP.construire_figure(r, parametre, valeurs, metrique, T)[0]
    yield sortie
    plt.close("all")


def largeur_png(chemin):
    with open(chemin, "rb") as f:
        return struct.unpack(">II", f.read(24)[16:24])


# =====================================================================
# 1. Taille d'affichage
# =====================================================================
def test_toutes_les_figures_du_document_font_880_a_1000_px_de_large():
    liens = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", DOC.read_text(encoding="utf-8"))
    assert len(liens) == 19
    for lien in liens:
        w, h = largeur_png((DOC.parent / lien).resolve())
        assert 880 <= w <= 1000, f"{lien} : {w} px de large"
        # la LARGEUR est ce qui compte (une figure plus large est reduite) ; une figure haute defile
        assert h <= 1000, f"{lien} : {h} px de haut"


def test_les_figures_construites_ont_la_largeur_prevue(figures):
    for nom, (fig, _) in figures.items():
        w = fig.get_size_inches()[0] * fig.dpi
        assert 930 <= w <= 960, f"{nom} : {w} px"


# =====================================================================
# 2-3. Polices et panneaux
# =====================================================================
def textes_visibles(fig):
    return [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]


def test_aucun_texte_de_figure_sous_9_pt(figures):
    for nom, (fig, _) in figures.items():
        trop_petits = [(t.get_text()[:30], t.get_fontsize()) for t in textes_visibles(fig)
                       if t.get_fontsize() < TAILLE_MIN_PT]
        assert not trop_petits, f"{nom} : {trop_petits[:3]}"


def test_aucun_texte_de_courbe_sous_9_pt(courbes):
    for cle, fig in courbes.items():
        trop_petits = [(t.get_text()[:30], t.get_fontsize()) for t in textes_visibles(fig)
                       if t.get_fontsize() < TAILLE_MIN_PT]
        assert not trop_petits, f"{cle} : {trop_petits[:3]}"


def test_au_plus_quatre_panneaux_par_figure(figures):
    for nom, (fig, _) in figures.items():
        assert len(fig.axes) <= 4, f"{nom} : {len(fig.axes)} panneaux"


def test_les_courbes_ont_un_seul_panneau(courbes):
    for cle, fig in courbes.items():
        assert len(fig.axes) == 1, cle


# =====================================================================
# Exactitude des chiffres
# =====================================================================
def test_la_carte_reprend_les_csv_et_se_recalcule(figures, donnees):
    _, M = figures["q1_carte.png"]
    etapes = pd.read_csv(RES / "suivi_16_11_etapes.csv")
    enc = pd.read_csv(RES / "suivi_16_11_effets.csv")
    for i, (p, v, _) in enumerate(B.VARIANTES):
        for j, (nom, _) in enumerate(FL.COLONNES):
            x = etapes[(etapes.parametre == p) & (etapes.valeur == v) & (etapes.sous_module == nom)]
            assert M[i, j] == pytest.approx(x.iloc[0].variation_pct)
        e = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
        assert M[i, -1] == pytest.approx(e.variation_pct)
    # recalcul independant d'une case : patch_generation, k = 8, pairee par bloc
    brut = pd.read_csv(LOT / "stage_energy.csv")
    ok = brut[(brut.measurement_status == "ok") & (brut.stage_name == "patch_generation")]
    ref = ok[(ok.is_reference == 1) & (ok.parameter == "nnNormalEstimation")]
    cand = ok[(ok.parameter == "nnNormalEstimation") & (ok.parameter_value == 8) & (ok.is_reference == 0)]
    r_ = ref.set_index(["sequence", "block_id"]).stage_energy_j
    pct = [100 * (x.stage_energy_j / r_[(x.sequence, x.block_id)] - 1) for _, x in cand.iterrows()]
    assert M[0, 0] == pytest.approx(np.mean(pct), abs=1e-9)
    assert len(pct) == 20


def test_la_carte_n_encadre_que_les_effets_certains(figures):
    """Les cadres noirs sont exactement les cellules significatives apres Holm."""
    fig, _ = figures["q1_carte.png"]
    ax = fig.axes[0]
    cadres = [p for p in ax.patches if getattr(p, "get_edgecolor", None)
              and tuple(p.get_edgecolor()[:3]) == (0.0, 0.0, 0.0)]
    etapes = pd.read_csv(RES / "suivi_16_11_etapes.csv")
    enc = pd.read_csv(RES / "suivi_16_11_effets.csv")
    colonnes = [n for n, _ in FL.COLONNES]
    attendus = int(etapes[etapes.sous_module.isin(colonnes)].signif_holm.sum()
                   + enc[enc.variation_pct.notna()].signif_holm.sum())
    assert len(cadres) == attendus


def test_le_graphe_par_sequence_a_un_nombre_sur_chaque_point_sans_chevauchement(figures):
    fig, extra = figures["q1_par_sequence.png"]
    textes, pts = extra["textes"], extra["points"]
    eseq = pd.read_csv(RES / "suivi_complet_effets_sequences.csv")
    assert len(textes) == len(pts) == len(eseq) == 32
    # chaque point porte son nombre, et c'est celui du CSV
    assert sorted(t.get_text() for t in textes) == sorted(B.fr(v, 1, True) for v in eseq.energie_pct)
    for _, x in pts.iterrows():
        c = eseq[(eseq.parametre == x.parametre) & (eseq.valeur == x.valeur)
                 & (eseq.sequence == x.sequence)].iloc[0]
        assert x.pct == pytest.approx(c.energie_pct, abs=1e-9)
        assert x.ic == pytest.approx(c.ic95_energie, abs=1e-9)
    # aucun chevauchement entre nombres
    boites = FCP.boites_pixels(fig, textes)
    for i in range(len(boites)):
        for j in range(i + 1, len(boites)):
            assert not boites[i].overlaps(boites[j]), (textes[i].get_text(), textes[j].get_text())
    # aucun nombre ne recouvre une forme
    ax = fig.axes[0]
    centres = [ax.transData.transform((x.pct, x.y)) for _, x in pts.iterrows()]
    for b, t in zip(boites, textes):
        for cx, cy in centres:
            assert not (b.x0 <= cx <= b.x1 and b.y0 <= cy <= b.y1), f"{t.get_text()} recouvre une forme"
    # les 6 reglages actifs : les 4 formes du meme cote de zero
    actifs = pts[pts.parametre != "iterationCountRefineSegmentation"]
    for (p, v), g in actifs.groupby(["parametre", "valeur"]):
        assert (g.pct > 0).all() or (g.pct < 0).all(), f"{p} {v} : signes mélangés"


def test_la_dose_reprend_les_effets(figures):
    _, valeurs = figures["q1_dose.png"]
    enc = pd.read_csv(RES / "suivi_16_11_effets.csv")
    for p, (ys, hs) in valeurs.items():
        niv = dict(FCP.BALAYAGES)[p]
        for k, v in enumerate(niv):
            if v == B.BASE[p]:
                assert ys[k] == 0.0
            else:
                e = enc[(enc.parametre == p) & (enc.valeur == v)].iloc[0]
                assert ys[k] == pytest.approx(e.variation_pct, abs=1e-9)
                assert hs[k] == pytest.approx(e.ic95_bruit, abs=1e-9)


def test_economie_les_barres_sont_les_effets_et_les_couleurs_les_verdicts(figures):
    fig, vus = figures["q3_economie.png"]
    ax = fig.axes[0]
    enc = pd.read_csv(RES / "suivi_16_11_effets.csv")
    barres = sorted(p.get_width() for p in ax.patches if p.get_width() != 0)
    assert barres == pytest.approx(sorted(enc.variation_pct), abs=1e-9)
    # k = 8 est la seule barre verte
    verts = [p for p in ax.patches if p.get_facecolor()[:3] == matplotlib.colors.to_rgb("#2e7d32")]
    assert len(verts) == 1
    assert verts[0].get_width() == pytest.approx(
        enc[(enc.parametre == "nnNormalEstimation") & (enc.valeur == 8)].iloc[0].variation_pct)


def test_mecanisme_reprend_les_constantes_du_document(figures):
    _, (a, b, part) = figures["q3_mecanisme_k.png"]
    d16 = pd.read_csv(RES / "suivi_16_11_divers.csv").set_index("cle").valeur
    assert 1000 * b == pytest.approx(d16.nn_cout_par_voisin_ms, abs=1e-6)
    assert 100 * part == pytest.approx(d16.nn_part_patchgen_pct, abs=1e-6)
    _, (a2, b2, part2) = figures["q3_mecanisme_iterations.png"]
    assert 1000 * b2 == pytest.approx(d16.iter_cout_par_iteration_ms, abs=1e-6)


def test_plancher_cite_des_valeurs_physiquement_absurdes_pour_l_ancien_lot(figures):
    _, (med_court, med_new) = figures["q2_plancher.png"]
    assert med_court > 120, "l'ancien lot n'est plus aberrant : le titre est faux"
    assert 9.0 < med_new < 12.0
    dv = pd.read_csv(RES / "suivi_complet_divers.csv").set_index("cle").valeur
    assert med_new == pytest.approx(dv.puissance_mediane_w, abs=0.05)


def test_compteur_reprend_la_periode_du_document(figures):
    _, (tau, lo, hi, _) = figures["q2_compteur.png"]
    d16 = pd.read_csv(RES / "suivi_16_11_divers.csv").set_index("cle").valeur
    assert tau == pytest.approx(d16.tau_compteur_ms, abs=1e-9)
    assert (lo, hi) == pytest.approx((d16.tau_ic_bas_ms, d16.tau_ic_haut_ms), abs=1e-9)
    assert lo < tau < hi


def test_compteur_chaque_point_porte_son_pourcentage_et_son_effectif(figures):
    """Les nombres ecrits sur le graphe du compteur se recalculent depuis les lectures brutes."""
    fig, (tau, lo, hi, extra) = figures["q2_compteur.png"]
    brut = pd.read_csv(LOT / "stage_energy.csv")
    g = brut[brut.stage_name == "occupancy_video_generation"]
    T = (g.sample_interval_s * 1000).to_numpy(float)
    z = ((g.energy_after_uj - g.energy_before_uj) == 0).to_numpy(float)
    attendus = []
    for b0, b1 in zip([0, .5, .6, .7, .8, .9], [.5, .6, .7, .8, .9, 1.3]):
        m = (T > b0) & (T <= b1)
        if m.sum() >= 3:
            attendus.append(f"{B.fr(100 * z[m].mean(), 0)} % (n = {int(m.sum())})")
    textes = extra["textes"]
    ecrits = [t.get_text() for t in textes]
    assert len(attendus) >= 5
    for a in attendus:
        assert a in ecrits, (a, ecrits)
    # les deux valeurs cles du modele (1 - fenetre / periode) sont ecrites avec la periode estimee
    assert f"50 % à {B.fr(tau / 2, 2)} ms" in ecrits and f"0 % dès {B.fr(tau, 2)} ms" in ecrits
    assert len(textes) == len(attendus) + 2
    # aucun chevauchement entre les nombres
    boites = FCP.boites_pixels(fig, textes)
    for i in range(len(boites)):
        for j in range(i + 1, len(boites)):
            assert not boites[i].overlaps(boites[j]), (ecrits[i], ecrits[j])


def test_ou_va_l_energie_montre_les_10_etapes_et_les_3_courtes_en_moyenne(figures):
    """Chaque panneau a les 10 etapes, dans l'ordre du codec, avec les noms francais du suivi."""
    fig, _ = figures["q2_ou_va_energie.png"]
    courtes = pd.read_csv(RES / "suivi_complet_courtes_sequences.csv")
    ordre = [n for n, _ in B.COLONNES]
    assert len(ordre) == 10
    courtes_noms = {"patch_packing", "occupancy_map_generation", "occupancy_video_generation"}
    assert len(fig.axes) == 4
    for ax, seq in zip(fig.axes, C.SEQS):
        etiquettes = [t.get_text() for t in ax.get_yticklabels()]
        attendu = [FL.NOM_ETAPE[n] + (" *" if n in courtes_noms else "") for n in ordre]
        assert etiquettes == attendu, (seq, etiquettes)
        # les 3 etapes courtes : leur valeur est ecrite a cote, et c'est celle du CSV (moyenne brute, zeros inclus)
        ecrits = [t.get_text() for t in ax.texts if t.get_text().endswith(" J *")]
        voulu = []
        for n in ordre:
            if n in courtes_noms:
                e = courtes[(courtes.sous_module == n) & (courtes.sequence == seq)].iloc[0].energie_j
                voulu.append(B.fr(e, 3 if e < 0.1 else 2) + " J *")
        assert sorted(ecrits) == sorted(voulu), (seq, ecrits, voulu)


def test_ou_va_l_energie_reprend_la_part_des_trois_etapes(figures):
    _, part3 = figures["q2_ou_va_energie.png"]
    ref = pd.read_csv(RES / "suivi_complet_reference.csv")
    brut = pd.read_csv(LOT / "stage_energy.csv")
    runs = pd.read_csv(LOT / "results.csv")
    parts = []
    for seq in C.SEQS:
        ids = runs[(runs.is_reference == 1) & (runs.sequence == seq)].run_id
        b = brut[brut.run_id.isin(ids) & (brut.measurement_status == "ok")]
        par = b.groupby("stage_name").stage_energy_j.sum()
        enc7 = par[B.ENC7].sum()
        parts.append(100 * (par["patch_generation"] + par["geometry_video_encoding_d0"]
                            + par["attribute_video_encoding_t0"]) / enc7)
    assert part3 == pytest.approx(np.mean(parts), abs=1e-9)
    assert 90 < part3 < 100
