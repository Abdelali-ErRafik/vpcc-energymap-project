#!/usr/bin/env python3
"""Tests du suivi COMPLET du 16/11 : analysis/fig_suivi_complet.py et
analysis/doc_suivi_complet.py.

    pytest tests/test_suivi_complet.py -v

CE QUE CES TESTS VERROUILLENT
-----------------------------
1. Chaque tableau se recalcule par un chemin INDEPENDANT (stage_energy.csv
   lu directement, sans passer par le chargeur du module).
2. Les logs de l'encodeur portent les parametres du plan, et la verification
   DETECTE un log falsifie (controle negatif).
3. La reproduction des IC de Mohamed detecte une valeur falsifiee.
4. La comparaison des deux lots exclut longdress parce que ses 50 iterations
   different, et ce choix est DERIVE des logs, pas suppose.
5. Le document est a jour avec les CSV, ne contient aucun residu de
   formatage, et ses figures existent.
6. Les phrases qualitatives du document sont gardees par des assertions : si
   les donnees les contredisent, la generation echoue.
"""

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sps

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "analysis"))

LOT = RACINE / "data" / "repeated_energy_ci_v1"
DOC = RACINE / "docs" / "SUIVI_COMPLET_16_11_2026.md"
RES = RACINE / "results"

pytestmark = pytest.mark.skipif(
    not (LOT.exists() and (RES / "suivi_complet_reference.csv").exists()),
    reason="lot ou CSV du suivi complet absents (lancer analysis/fig_suivi_complet.py)")

import doc_suivi_complet as D  # noqa: E402
import fig_suivi_16_11 as B  # noqa: E402
import fig_suivi_complet as C  # noqa: E402


@pytest.fixture(scope="module")
def donnees():
    return C.charger_complet()


# =====================================================================
# 1. Recalcul independant
# =====================================================================
def test_moy_ic_valeurs_connues():
    m, h, n = C.moy_ic([1, 2, 3, 4, 5])
    assert (m, n) == (3.0, 5)
    assert h == pytest.approx(sps.t.ppf(0.975, 4) * np.sqrt(2.5 / 5), rel=1e-12)
    assert h == pytest.approx(1.9630, abs=1e-3)


def test_reference_vingt_executions_et_energie_recalculee(donnees):
    """20 references par sequence ; l'energie de l'encodeur = somme des 7 sous-modules."""
    r, _ = donnees
    ref = pd.read_csv(RES / "suivi_complet_reference.csv")
    brut = pd.read_csv(LOT / "stage_energy.csv")
    runs = pd.read_csv(LOT / "results.csv")
    for seq in C.SEQS:
        ids = runs[(runs.is_reference == 1) & (runs.sequence == seq)].run_id
        assert len(ids) == 20
        b = brut[brut.run_id.isin(ids) & brut.stage_name.isin(B.ENC7)
                 & (brut.measurement_status == "ok")]
        par_run = b.groupby("run_id").stage_energy_j.sum()
        assert len(par_run) == 20
        ligne = ref[(ref.sequence == seq) & (ref.sous_module == "_encodeur7")].iloc[0]
        assert ligne.energie_j == pytest.approx(par_run.mean(), rel=1e-12)
        h = sps.sem(par_run) * sps.t.ppf(0.975, 19)
        assert ligne.ic95_j == pytest.approx(h, rel=1e-9)


def test_hors_sondes_est_le_complement(donnees):
    """encodeur (7 sous-modules) + hors sondes = energie du run complet."""
    r, _ = donnees
    assert np.allclose(r.enc_j + r.hors_sondes_j, r.rapl_package_energy_j)
    assert (r.hors_sondes_j > 0).all()


def test_energie_publiee_seulement_si_assez_de_mesures():
    """patch_packing de longdress : 0 mesure valide -> pas d'energie, jamais zero."""
    ref = pd.read_csv(RES / "suivi_complet_reference.csv")
    pk = ref[(ref.sous_module == "patch_packing") & (ref.sequence == "longdress")].iloc[0]
    assert pk.n_valides == 0 and np.isnan(pk.energie_j)
    vides = ref[ref.sous_module.isin(["occupancy_map_generation", "occupancy_video_generation"])]
    assert vides.energie_j.isna().all()
    assert (ref.energie_j.dropna() > 0).all()


def test_moyenne_des_sequences_egale_l_effet_global():
    """Cinq paires par sequence partout : la moyenne des 4 moyennes = la moyenne des 20.

    Si un jour une sequence perd une paire, l'egalite casse et le test le dit."""
    seq = pd.read_csv(RES / "suivi_complet_effets_sequences.csv")
    glob = pd.read_csv(RES / "suivi_16_11_effets.csv")
    assert (seq.n_paires == 5).all()
    for _, g in glob.iterrows():
        x = seq[(seq.parametre == g.parametre) & (seq.valeur == g.valeur)]
        assert len(x) == 4
        assert x.energie_pct.mean() == pytest.approx(g.variation_pct, abs=1e-9)


def test_configs_absolues(donnees):
    cfg = pd.read_csv(RES / "suivi_complet_configs.csv")
    assert len(cfg) == 9 * 4
    ref = cfg[cfg.parametre == "reference"]
    assert (ref.n == 20).all() and len(ref) == 4
    assert (cfg[cfg.parametre != "reference"].n == 5).all()
    assert cfg.qualite_deterministe.all()
    # qualite recopiee du lot, pas recalculee autrement
    r, _ = donnees
    x = r[(r.is_reference == 1) & (r.sequence == "loot")].iloc[0]
    y = ref[ref.sequence == "loot"].iloc[0]
    assert (y.psnr_col, y.bpp) == (x.psnr_y, x.total_bpp)


def test_plancher_et_puissance_recalcules(donnees):
    _, s = donnees
    ok = s[s.measurement_status == "ok"]
    c = ok[ok.stage_wall_ms < 100]
    pente, ordonnee = np.polyfit(c.sample_interval_s, c.stage_energy_j, 1)
    d = C.plancher_et_puissance(s)
    assert d["plancher_j"] == pytest.approx(ordonnee, abs=1e-9)
    assert d["plancher_pente_w"] == pytest.approx(pente, abs=1e-9)
    assert d["puissance_mediane_w"] == pytest.approx(
        np.median(ok.stage_energy_j / ok.sample_interval_s), abs=1e-12)
    assert abs(d["plancher_j"]) < 0.05, "il reste un cout fixe de mesure"


# =====================================================================
# 2. Logs et plan
# =====================================================================
def test_les_logs_correspondent_au_plan(donnees):
    r, _ = donnees
    lus, ecarts = C.verifier_logs(r)
    assert lus == 240
    assert sum(ecarts.values()) == 0, ecarts


def test_un_log_falsifie_est_detecte(donnees, tmp_path):
    """Controle negatif : on change geometryQP dans un log, la verification le voit."""
    r, _ = donnees
    trois = r.head(3)
    for f in trois.log_file:
        src = LOT / "logs" / Path(str(f).replace(chr(92), "/")).name
        shutil.copy(src, tmp_path / src.name)
    lus, ecarts = C.verifier_logs(trois, dossier=tmp_path)
    assert lus == 3 and sum(ecarts.values()) == 0
    cible = tmp_path / Path(str(trois.log_file.iloc[0]).replace(chr(92), "/")).name
    texte = cible.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, ligne in enumerate(texte):
        if ligne.split() and ligne.split()[0] == "geometryQP":
            texte[i] = "\t   geometryQP                             99"
            break
    else:
        pytest.fail("ligne geometryQP introuvable dans le log")
    cible.write_text("\n".join(texte), encoding="utf-8")
    lus, ecarts = C.verifier_logs(trois, dossier=tmp_path)
    assert ecarts["geometryQP"] == 1


def test_longdress_tournait_a_50_iterations_dans_l_ancien_lot():
    anc = C.config_ancien_lot()
    it = anc.groupby("sequence").iterations.agg(lambda v: sorted(set(v)))
    assert it["longdress"] == [50]
    assert all(it[q] == [10] for q in ["loot", "redandblack", "soldier"])
    # la comparaison des lots n'utilise QUE les sequences a configuration identique
    identiques = {q for q in C.SEQS if it[q] == [10]}
    assert set(C.SEQS_COMPARABLES) == identiques


def test_les_lots_se_comparent_a_configuration_identique(donnees):
    """Recalcul independant de l'ecart d'energie sur patch_generation."""
    _, s = donnees
    ancien = pd.read_csv(C.ANCIEN_STAGE)
    a = ancien[(ancien.case == "case3_lossy") & (ancien.rate_point == "ctc-r3")
               & (ancien.measurement_status == "ok") & (ancien.stage_name == "patch_generation")]
    b = s[(s.is_reference == 1) & (s.measurement_status == "ok")
          & (s.stage_name == "patch_generation")]
    ecarts = [100 * (a[a.sequence == q].stage_energy_j.mean()
                     / b[b.sequence == q].stage_energy_j.mean() - 1) for q in C.SEQS_COMPARABLES]
    lots = pd.read_csv(RES / "suivi_complet_lots.csv")
    ligne = lots[lots.sous_module == "patch_generation"].iloc[0]
    assert ligne.ecart_energie_pct == pytest.approx(np.mean(ecarts), abs=1e-9)
    assert ligne.n_sequences == 3
    # mêmes frames dans les deux lots : sans cela la comparaison n'aurait aucun sens
    fa = ancien.groupby("sequence").frame.unique().map(set)
    fb = s.groupby("sequence").frame.unique().map(set)
    assert all(fa[q] == fb[q] for q in C.SEQS)


def test_les_durees_concordent_et_l_energie_non():
    lots = pd.read_csv(RES / "suivi_complet_lots.csv")
    assert lots.ecart_duree_pct.abs().max() < 5
    assert (lots.ecart_energie_pct.abs() > 5).all()


def test_l_ancien_lot_etait_lu_par_sudo_le_nouveau_en_direct():
    """Ecart entre deux lignes = duree de l'etape en direct ; ~35 ms de plus en sudo."""
    esp = pd.read_csv(RES / "suivi_complet_espacement.csv")
    direct = esp[esp.lot == "15/11"]
    assert ((direct.ecart_ms - direct.duree_ms).abs() < 2.0).all()
    for lot in ("08/11", "09/11"):
        sudo = esp[esp.lot == lot]
        assert (sudo.ecart_ms > 40).all(), lot


# =====================================================================
# 3. IC de Mohamed
# =====================================================================
def test_les_ic_de_mohamed_sont_reproduits(donnees):
    r, _ = donnees
    n, ecart = C.recalcul_ic_mohamed(r)
    assert n == 32 and ecart < 1e-9


def test_un_ic_falsifie_est_detecte(donnees, tmp_path):
    r, _ = donnees
    ci = pd.read_csv(LOT / "confidence_intervals.csv")
    m = ci.stage_name == "whole_process_including_metrics"
    ci.loc[m.idxmax(), "saving_pct_ci_high"] += 0.01
    ci.to_csv(tmp_path / "confidence_intervals.csv", index=False)
    _, ecart = C.recalcul_ic_mohamed(r, data=tmp_path)
    assert ecart == pytest.approx(0.01, abs=1e-6)


# =====================================================================
# 4. Coherence des signes
# =====================================================================
def _eff_synth(signes):
    lignes = []
    for i, sg in enumerate(signes):
        for q in C.SEQS:
            lignes.append(dict(parametre="geometryQP", valeur=i, sequence=q,
                               energie_pct=sg * 5.0, ic95_energie=1.0))
    return pd.DataFrame(lignes)


def test_coherence_signes_synthetique():
    meme, n, hors0, total = C.coherence_signes(_eff_synth([+1, -1, +1, -1, +1, -1]))
    assert (meme, n, hors0, total) == (6, 6, 24, 24)
    d = _eff_synth([+1, -1, +1, -1, +1, -1])
    d.loc[(d.valeur == 2) & (d.sequence == "soldier"), "energie_pct"] = -5.0
    meme, n, _, _ = C.coherence_signes(d)
    assert (meme, n) == (5, 6)


def test_coherence_signes_exclut_les_iterations():
    d = _eff_synth([+1])
    d["parametre"] = "iterationCountRefineSegmentation"
    assert C.coherence_signes(d)[1] == 0


def test_barre_qui_franchit_zero_n_est_pas_comptee():
    d = _eff_synth([+1])
    d["ic95_energie"] = 6.0          # |5| < 6 : la barre franchit 0
    assert C.coherence_signes(d)[2] == 0


# =====================================================================
# 5. Document
# =====================================================================
pytestmark_doc = pytest.mark.skipif(not DOC.exists(), reason="document pas encore genere")


ANNEXES = RACINE / "docs" / "ANNEXES_16_11_2026.md"


@pytest.fixture(scope="module")
def generes():
    """Textes que le generateur produit MAINTENANT (principal, annexes).

    Les tests de structure controlent ceci, pas le fichier ecrit : une alteration du
    generateur est vue meme si le .md n'a pas ete regenere.
    """
    return D.construire()


@pytestmark_doc
def test_les_documents_sont_a_jour_avec_les_csv():
    """Les fichiers .md sont exactement ce que le generateur produit maintenant."""
    principal, annexes = D.construire()
    assert DOC.read_text(encoding="utf-8") == principal, \
        "docs/SUIVI_COMPLET_16_11_2026.md est perime : relancer analysis/doc_suivi_complet.py"
    assert ANNEXES.read_text(encoding="utf-8") == annexes, \
        "docs/ANNEXES_16_11_2026.md est perime : relancer analysis/doc_suivi_complet.py"


@pytestmark_doc
def test_le_suivi_ne_contient_que_les_trois_questions_du_prof(generes):
    """Consigne : le suivi du 16/11 ne contient que les 3 questions du prof."""
    import re
    t = generes[0]
    titres = re.findall(r"^## (.+)$", t, flags=re.M)
    assert len(titres) == 5, titres
    assert titres[0].startswith("Comment lire") and titres[1].startswith("En résumé")
    assert [x[:2] for x in titres[2:]] == ["Q1", "Q2", "Q3"], titres
    for hors_sujet in ("Rappel de la semaine", "Limites", "Annexe", "Fiabilité statistique"):
        assert hors_sujet not in "\n".join(titres), hors_sujet
    # ce qui est hors questions est dans les annexes
    a = generes[1]
    assert "Rappel de la semaine du 09/11" in a and "Limites" in a


@pytestmark_doc
@pytest.mark.parametrize("i", [0, 1], ids=["suivi", "annexes"])
def test_le_document_n_a_aucun_residu_de_formatage(generes, i):
    import re
    t = generes[i]
    for mauvais in ("bound method", "NaN", "p = <", "-0,00 ", "{", "}"):
        assert mauvais not in t, mauvais
    assert not re.search(r"\bnan\b", t), "valeur nan dans le document"


@pytestmark_doc
def test_aucune_syntaxe_propre_a_pandoc_dans_le_markdown(generes):
    """`![..](..){width=78%}` s'affiche comme du texte brut dans un apercu markdown."""
    import re
    for i in (0, 1):
        t = generes[i]
        assert not re.search(r"\)\{[a-z]+=", t), f"attribut pandoc dans le document {i}"


@pytestmark_doc
def test_le_vocabulaire_du_suivi_est_simple(generes):
    """Le texte principal evite le jargon : un mot technique doit etre explique ou absent."""
    t = generes[0]
    for mot in ("sous-module", "balayage", "apparié", "Student", "t(19)", "t(4)", "pooled", "Zen 3"):
        assert mot not in t, f"jargon dans le suivi : {mot}"
    # un terme technique reste permis s'il est explique dans la meme phrase
    if "déterministe" in t:
        a_plat = " ".join(t.split())          # les retours a la ligne ne comptent pas
        assert "exactement le même résultat à chaque répétition (on dit qu'il est *déterministe*)" in a_plat
    # les termes indispensables sont definis dans « Comment lire ce document »
    lire = t.split("## En résumé")[0]
    for terme in ("IC 95 %", "Référence", "PSNR", "Débit", "Lot", "Effet certain"):
        assert terme in lire, f"terme non defini : {terme}"


@pytestmark_doc
def test_les_quatre_parametres_testes_sont_tous_presentes(generes):
    """Les 4 parametres de Mohamed figurent dans Q1, chacun avec son verdict ; on n'en passe aucun sous silence."""
    t = generes[0]
    q1 = t.split("## Q1")[1].split("## Q2")[0]
    for nom in ("iterationCountRefineSegmentation", "nnNormalEstimation", "geometryQP", "attributeQP"):
        assert f"`{nom}`" in q1, f"{nom} absent de Q1"
    assert "4 paramètres testés" in q1 and "3 contrôlent l'énergie" in q1
    # valeurs testees et references de son tableau
    for v in ("5, 10, 20", "8, 16, 32", "16, 24, 32", "22, 32, 42"):
        assert v in q1, f"valeurs testees manquantes : {v}"
    # le 4e est traite honnetement : ni « aucun effet », ni « certain »
    assert "aucun effet" not in t and "n'a pas d'effet" not in t
    assert "Le quatrième paramètre" in q1 and "faible" in q1


def test_l_effet_des_iterations_sur_leur_etape_est_celui_du_document():
    """Recalcul independant : -3,2 % a 5 iterations, +3,9 % a 20, appariees par bloc sur patch_generation."""
    brut = pd.read_csv(LOT / "stage_energy.csv")
    ok = brut[(brut.measurement_status == "ok") & (brut.stage_name == "patch_generation")
              & (brut.parameter == "iterationCountRefineSegmentation")]
    ref = ok[ok.is_reference == 1].set_index(["sequence", "block_id"]).stage_energy_j
    etapes = pd.read_csv(RES / "suivi_16_11_etapes.csv")
    for val in (5, 20):
        c = ok[(ok.parameter_value == val) & (ok.is_reference == 0)]
        pct = [100 * (x.stage_energy_j / ref[(x.sequence, x.block_id)] - 1) for _, x in c.iterrows()]
        csv = etapes[(etapes.parametre == "iterationCountRefineSegmentation") & (etapes.valeur == val)
                     & (etapes.sous_module == "patch_generation")].iloc[0]
        assert len(pct) == 20
        assert csv.variation_pct == pytest.approx(np.mean(pct), abs=1e-9)
        assert csv.signif_holm == False  # noqa: E712  -> « non confirmé » : le texte le dit


@pytestmark_doc
def test_le_tableau_avant_maintenant_est_recalcule_depuis_les_deux_lots(generes):
    """Q2 : la part de mesures valides avant (09/11) et maintenant (15/11), lue dans les fichiers bruts."""
    q2 = generes[0].split("## Q2")[1].split("## Q3")[0]
    a = pd.read_csv(C.ANCIEN_STAGE)
    a = a[(a.case == "case3_lossy") & (a.rate_point == "ctc-r3")]
    avant = {st: 100 * (g.measurement_status == "ok").mean() for st, g in a.groupby("stage_name")}
    # geometry_image etait partielle, attribute_image deja complete (une erreur de ma part l'a confondue)
    assert 0 < avant["geometry_video_generation"] < 50
    assert avant["attribute_video_generation"] == 100
    assert (f"| image géométrie (`geometry_video_generation`) | 307,2 ms | "
            f"{D.fr(avant['geometry_video_generation'], 0)} % |") in q2
    assert "| image attribut (`attribute_video_generation`) | 1,24 s | 100 % |" in q2
    # maintenant : stage_energy.csv du lot du 15/11, lu directement
    n = pd.read_csv(LOT / "stage_energy.csv")
    ok = n[n.stage_name == "patch_packing"].measurement_status.eq("ok").sum()
    assert f"**75 %** ({ok}/240)" in q2
    assert "Avant : **4 étapes sur 10**" in q2 and "Maintenant : **7 sur 10 par encodage**" in q2
    assert "les 10 étapes ont une valeur" in q2
    # la limite : seul r3 a ete re-mesure
    assert set(pd.read_csv(LOT / "results.csv").rate_point) == {"ctc-r3"}
    assert "seule la configuration **avec perte r3**" in q2


def test_la_moyenne_des_etapes_courtes_se_recalcule_et_garde_les_zeros(donnees):
    """Q2 : energie moyenne des 3 etapes courtes, lue dans les lectures BRUTES (avant - apres)."""
    _, s = donnees
    brut = pd.read_csv(LOT / "stage_energy.csv")
    csv = pd.read_csv(RES / "suivi_complet_courtes.csv")
    for st in ("patch_packing", "occupancy_map_generation", "occupancy_video_generation"):
        g = brut[brut.stage_name == st]
        raw = (g.energy_after_uj - g.energy_before_uj) / 1e6
        if st == "patch_packing":
            for q in C.SEQS:
                x = raw[g.sequence == q]
                c = csv[(csv.sous_module == st) & (csv.sequence == q)].iloc[0]
                assert c.energie_j == pytest.approx(x.mean(), rel=1e-12) and c.n == len(x) == 60
        else:
            c = csv[csv.sous_module == st].iloc[0]
            assert c.energie_j == pytest.approx(raw.mean(), rel=1e-12) and c.n == len(raw) == 240
            # AUCUNE lecture n'est ecartee : les zeros comptent (sinon la moyenne serait biaisee vers le haut)
            assert c.lectures_nulles_pct == pytest.approx(100 * (raw == 0).mean())
    zeros = csv[csv.sous_module == "occupancy_video_generation"].iloc[0].lectures_nulles_pct
    assert zeros > 20
    # controle de plausibilite : la puissance impliquee est celle des etapes longues
    dv = pd.read_csv(RES / "suivi_complet_divers.csv").set_index("cle").valeur
    assert ((csv.puissance_w / dv.puissance_mediane_w - 1).abs() < 0.15).all()


def test_les_moyennes_par_sequence_des_3_etapes_courtes_se_recalculent():
    """Le graphique « ou va l'energie » trace ces valeurs : 3 etapes x 4 sequences, n = 60, zeros inclus."""
    brut = pd.read_csv(LOT / "stage_energy.csv")
    csv = pd.read_csv(RES / "suivi_complet_courtes_sequences.csv")
    assert len(csv) == 12 and (csv.n == 60).all()
    for st in ("patch_packing", "occupancy_map_generation", "occupancy_video_generation"):
        for q in C.SEQS:
            g = brut[(brut.stage_name == st) & (brut.sequence == q)]
            raw = (g.energy_after_uj - g.energy_before_uj) / 1e6
            c = csv[(csv.sous_module == st) & (csv.sequence == q)].iloc[0]
            assert c.energie_j == pytest.approx(raw.mean(), rel=1e-12)
            assert c.ic95_j == pytest.approx(sps.sem(raw) * sps.t.ppf(0.975, len(raw) - 1), rel=1e-9)
    # la version « toutes sequences » du tableau reste la moyenne des 240 lectures
    tout = pd.read_csv(RES / "suivi_complet_courtes.csv")
    g = brut[brut.stage_name == "occupancy_map_generation"]
    assert tout[tout.sous_module == "occupancy_map_generation"].iloc[0].energie_j == pytest.approx(
        ((g.energy_after_uj - g.energy_before_uj) / 1e6).mean(), rel=1e-12)


@pytestmark_doc
def test_le_tableau_et_le_graphique_ont_les_memes_noms_d_etapes(generes):
    """Les tableaux du suivi portent le nom francais du graphique, suivi du nom du code."""
    import fig_lisibles as FL
    q2 = generes[0].split("## Q2")[1].split("## Q3")[0]
    for code, nom in FL.NOM_ETAPE.items():
        assert f"{nom} (`{code}`)" in q2, f"{code} : nom du graphique absent du tableau"
    assert "Le graphique montre **les 10 étapes**" in q2
    # le graphique du compteur est explique, avec la periode et sa moitie tirees des donnees
    assert "**Comment lire ce graphique :**" in q2
    d16 = pd.read_csv(RES / "suivi_16_11_divers.csv").set_index("cle").valeur
    assert f"Une fenêtre de {D.fr(d16.tau_compteur_ms / 2, 2)} ms (la moitié de la période)" in " ".join(q2.split())


def test_ecarter_les_zeros_biaiserait_la_moyenne_de_l_etape_de_1_ms():
    """Garde la raison d'etre du « garder les zeros » : sans eux la moyenne serait trop haute."""
    brut = pd.read_csv(LOT / "stage_energy.csv")
    g = brut[brut.stage_name == "occupancy_video_generation"]
    raw = (g.energy_after_uj - g.energy_before_uj) / 1e6
    assert raw[raw > 0].mean() > raw.mean() * 1.25


@pytestmark_doc
def test_les_figures_du_document_existent(generes):
    import re
    t = generes[0]
    liens = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", t)
    # Q1 : carte, dose, par sequence + 4 courbes d'energie + PSNR geometrie = 8
    # Q2 : plancher, ou va l'energie, compteur, deux lots = 4
    # Q3 : economie, mecanisme x2 + 4 courbes PSNR Y = 7
    assert len(liens) == 19, f"{len(liens)} figures dans le document"
    assert len(set(liens)) == 19, "une figure apparait deux fois"
    for lien in liens:
        assert (DOC.parent / lien).resolve().exists(), lien
    assert "![" not in generes[1], "les annexes n'integrent pas de figure"


@pytestmark_doc
def test_le_document_contient_les_chiffres_cles(generes):
    t = generes[0]
    enc = pd.read_csv(RES / "suivi_16_11_effets.csv")
    k8 = enc[(enc.parametre == "nnNormalEstimation") & (enc.valeur == 8)].iloc[0]
    assert D.fr(k8.variation_pct, 2, True) in t
    dv = pd.read_csv(RES / "suivi_complet_divers.csv").set_index("cle").valeur
    assert f"{dv.logs_lus:.0f} journaux" in t
    lots = pd.read_csv(RES / "suivi_complet_lots.csv")
    assert D.fr(lots.ecart_energie_pct.max(), 0, True) in t
    # l'IC du compteur est affiche avec SES vraies bornes (il est asymetrique)
    d16 = pd.read_csv(RES / "suivi_16_11_divers.csv").set_index("cle").valeur
    assert f"de {D.fr(d16.tau_ic_bas_ms, 2)} à {D.fr(d16.tau_ic_haut_ms, 2)} ms" in t
    # tableau de couverture
    assert "240/240" in t and "181/240" in t and "0/240" in t
    # le bruit du temps est dans les annexes (details statistiques)
    assert D.fr(dv.bruit_temps_pct, 2) in generes[1]


# =====================================================================
# 6. Les assertions du generateur protegent le texte
# =====================================================================
def _generer_avec_csv_modifie(monkeypatch, tmp_path, fichier, modif):
    for f in RES.glob("suivi_*.csv"):
        shutil.copy(f, tmp_path / f.name)
    d = pd.read_csv(tmp_path / fichier)
    modif(d)
    d.to_csv(tmp_path / fichier, index=False)
    monkeypatch.setattr(D, "RES", tmp_path)
    return D.construire()


def test_le_texte_ne_peut_pas_dire_meme_signe_si_ce_n_est_plus_vrai(monkeypatch, tmp_path):
    def modif(d):
        d.loc[d.cle == "reglages_meme_signe", "valeur"] = 5
    with pytest.raises(AssertionError, match="signe"):
        _generer_avec_csv_modifie(monkeypatch, tmp_path, "suivi_complet_divers.csv", modif)


def test_le_texte_ne_peut_pas_dire_logs_conformes_si_un_ecart(monkeypatch, tmp_path):
    def modif(d):
        d.loc[d.cle == "logs_ecarts_total", "valeur"] = 1
    with pytest.raises(AssertionError, match="logs"):
        _generer_avec_csv_modifie(monkeypatch, tmp_path, "suivi_complet_divers.csv", modif)


def test_le_texte_ne_peut_pas_dire_deux_lots_discordent_si_ils_concordent(monkeypatch, tmp_path):
    def modif(d):
        d["ecart_energie_pct"] = 0.5
    with pytest.raises(AssertionError, match="ecart d'energie"):
        _generer_avec_csv_modifie(monkeypatch, tmp_path, "suivi_complet_lots.csv", modif)


def test_le_texte_ne_peut_pas_dire_qp_isoles_si_attributeqp_touche_la_geometrie(monkeypatch, tmp_path):
    def modif(d):
        d.loc[(d.parametre == "attributeQP") & (d.valeur == 22), "d_psnr_geo"] = 0.5
    with pytest.raises(AssertionError, match="geometrie"):
        _generer_avec_csv_modifie(monkeypatch, tmp_path, "suivi_16_11_qualite.csv", modif)
