#!/usr/bin/env python3
"""Tests de l'adaptateur format long -> contrat.

    pytest tests/test_adapt_stage_energy.py -v

CE QUE CET ADAPTATEUR DOIT GARANTIR
------------------------------------
Mohamed a changé de format entre deux lots (large le 26/10, long le 08/11).
`scripts/adapt_stage_energy.py` lit le format long et le ramène aux 7 étapes
du contrat gelé en B1.

Le point critique est la règle n°1 : une énergie non fiable doit arriver
VIDE dans le contrat, jamais à zéro. Un zéro affirmerait « mesuré, et
l'étape n'a rien consommé » — faux, et il fausserait toutes les moyennes
en aval sans que rien ne plante.
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
SCRIPT = RACINE / "scripts" / "adapt_stage_energy.py"

EN_TETE = ("run_id,timestamp_utc,case,sequence,frame,rate_point,stage_name,"
           "stage_wall_ms,stage_cpu_ms,energy_before_uj,energy_after_uj,"
           "stage_energy_j,measurement_status")


def ligne(run, stage, wall, cpu, energie, statut="ok"):
    e = "" if energie is None else energie
    return (f"{run},2026-11-08T00:00:00+00:00,case1_lossless,longdress,1300,"
            f"ctc-r5-lossless,{stage},{wall},{cpu},1000,2000,{e},{statut}")


def lancer(tmp_path, lignes):
    src = tmp_path / "tmc2_stage_energy.csv"
    src.write_text("\n".join([EN_TETE] + lignes) + "\n", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), str(src), "-o", str(tmp_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout + r.stderr
    return pd.read_csv(tmp_path / "stage_measurements.csv"), r.stdout


pytestmark = pytest.mark.skipif(not SCRIPT.exists(), reason="adaptateur absent")


# =====================================================================
# La règle n°1 — vide, jamais zéro
# =====================================================================
def test_energie_non_fiable_arrive_vide(tmp_path):
    """Une étape marquée short_interval_unreliable perd son énergie.

    Son TEMPS reste valide — c'est seulement l'énergie que RAPL ne
    résout pas sur un intervalle aussi court.
    """
    d, _ = lancer(tmp_path, [
        ligne("R1", "occupancy_map_generation", 3.2, 3.1, 0.95,
              "short_interval_unreliable"),
    ])
    occ = d[d["stage"] == "occupancy"].iloc[0]
    assert pd.isna(occ["energy_j"]), "énergie non fiable conservée à tort"
    assert occ["wall_ms"] == 3.2, "le temps doit survivre"


def test_jamais_zero_quand_tout_le_groupe_est_vide(tmp_path):
    """Le piège de pandas : sum() d'une série vide vaut 0, pas NaN.

    `occupancy` regroupe DEUX sous-étapes. Si les deux sont vides, la
    somme doit rester VIDE — d'où `min_count=1`. Sans ça, chaque étape
    non mesurée apparaîtrait à 0 J et écraserait les moyennes.
    """
    d, _ = lancer(tmp_path, [
        ligne("R1", "occupancy_map_generation", 3.0, 3.0, None,
              "short_interval_unreliable"),
        ligne("R1", "occupancy_video_generation", 1.0, 1.0, None,
              "short_interval_unreliable"),
    ])
    occ = d[d["stage"] == "occupancy"].iloc[0]
    assert pd.isna(occ["energy_j"])
    assert occ["energy_j"] != 0


def test_aucun_zero_dans_la_sortie(tmp_path):
    """Contrôle global : la colonne énergie ne contient jamais 0."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13000, 12900, 129.0),
        ligne("R1", "patch_packing", 14.0, 13.9, 0.93,
              "short_interval_unreliable"),
        ligne("R1", "occupancy_map_generation", 3.0, 3.0, None,
              "rapl_read_failed"),
    ])
    assert (d["energy_j"].dropna() != 0).all()


def test_energie_fiable_est_conservee(tmp_path):
    """Le pendant indispensable : ce qui est mesurable doit passer.

    Un adaptateur qui viderait tout serait aussi inutile qu'un qui
    accepte tout.
    """
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13236.3, 12900.0, 129.13),
    ])
    pg = d[d["stage"] == "patch_generation"].iloc[0]
    assert pg["energy_j"] == pytest.approx(129.13)
    assert pg["wall_ms"] == pytest.approx(13236.3)


# =====================================================================
# Le regroupement vers les 7 étapes
# =====================================================================
def test_regroupement_en_7_etapes(tmp_path):
    """Les 10 sous-étapes se ramènent aux noms du contrat."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 100, 99, 1.0),
        ligne("R1", "patch_packing", 300, 299, 2.0),
        ligne("R1", "occupancy_map_generation", 300, 299, 3.0),
        ligne("R1", "geometry_video_generation", 300, 299, 4.0),
        ligne("R1", "attribute_video_generation", 300, 299, 5.0),
        ligne("R1", "geometry_video_encoding_d0", 300, 299, 6.0),
        ligne("R1", "point_cloud_reconstruction", 300, 299, 7.0),
    ])
    import sys as _s
    _s.path.insert(0, str(RACINE / "analysis"))
    from schema import STAGES
    assert set(d["stage"]) <= set(STAGES), "nom hors du contrat produit"


def test_sous_etapes_du_meme_groupe_sont_sommees(tmp_path):
    """`video_encoding` agrège plusieurs sous-étapes : somme, pas moyenne."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "geometry_video_encoding_d0", 1000, 990, 10.0),
        ligne("R1", "attribute_video_encoding_t0", 2000, 1990, 20.0),
        ligne("R1", "occupancy_video_encoding", 500, 495, 5.0),
    ])
    ve = d[d["stage"] == "video_encoding"].iloc[0]
    assert ve["energy_j"] == pytest.approx(35.0)
    assert ve["wall_ms"] == pytest.approx(3500.0)


def test_wall_et_cpu_restent_distincts(tmp_path):
    """Règle n°2 : ne jamais confondre temps horloge et temps CPU."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 1000.0, 3950.0, 10.0),
    ])
    r = d.iloc[0]
    assert r["wall_ms"] == pytest.approx(1000.0)
    assert r["user_ms"] == pytest.approx(3950.0)


def test_sous_etape_inconnue_est_signalee(tmp_path):
    """Une sonde non rattachée doit crier, pas disparaître en silence.

    C'est le bug des 3 sondes `aux_geometry_*` du 31/10, transposé à
    ce nouveau lecteur.
    """
    d, sortie = lancer(tmp_path, [
        ligne("R1", "patch_generation", 1000, 990, 10.0),
        ligne("R1", "sonde_inventee_xyz", 1000, 990, 10.0),
    ])
    assert "sonde_inventee_xyz" in sortie
    assert "WARN" in sortie


# =====================================================================
# La sortie respecte le contrat
# =====================================================================
def test_colonnes_du_contrat(tmp_path):
    """Les 8 colonnes de STAGE_COLUMNS, dans l'ordre."""
    import sys as _s
    _s.path.insert(0, str(RACINE / "analysis"))
    from schema import STAGE_COLUMNS

    d, _ = lancer(tmp_path, [ligne("R1", "patch_generation", 100, 99, 1.0)])
    assert list(d.columns) == list(STAGE_COLUMNS)


def test_energy_domain_vide_si_energie_vide(tmp_path):
    """Le contrat l'exige : pas de domaine sans mesure."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13000, 12900, 129.0),
        ligne("R1", "patch_packing", 14.0, 13.9, 0.9,
              "short_interval_unreliable"),
    ])
    for _, r in d.iterrows():
        if pd.isna(r["energy_j"]):
            assert pd.isna(r["energy_domain"]) or r["energy_domain"] == ""
        else:
            assert r["energy_domain"] == "pkg"


def test_sortie_passe_le_validateur(tmp_path):
    """Bout en bout : l'adaptateur produit un fichier conforme."""
    lancer(tmp_path, [
        ligne(f"R{i}", s, 13000, 12900, 129.0)
        for i in (1, 2)
        for s in ("patch_generation", "patch_packing",
                  "occupancy_map_generation", "geometry_video_generation",
                  "attribute_video_generation", "geometry_video_encoding_d0",
                  "point_cloud_reconstruction")
    ])
    r = subprocess.run(
        [sys.executable, str(RACINE / "analysis" / "validate.py"),
         "--stages", str(tmp_path / "stage_measurements.csv"),
         "--metadata", str(tmp_path / "run_metadata.csv")],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert r.returncode == 0, r.stdout


# =====================================================================
# Le garde-fou physique, independant du statut (ajoute le 08/11)
# =====================================================================
def test_puissance_impossible_rejetee_malgre_statut_ok(tmp_path):
    """968 W doit partir meme si Mohamed a ecrit `ok`.

    Le lot du 08/11 a ete produit AVANT le filtre du runner : son
    `measurement_status` vaut `ok` sur des lignes a 1 ms / 0,98 J.
    Se fier au statut seul publierait 968 W.
    """
    d, sortie = lancer(tmp_path, [
        ligne("R1", "occupancy_video_generation", 1.02, 1.0, 0.98, "ok"),
    ])
    occ = d[d["stage"] == "occupancy"].iloc[0]
    assert pd.isna(occ["energy_j"]), "968 W publie"
    assert occ["wall_ms"] == pytest.approx(1.02), "le temps doit survivre"


def test_energie_negative_rejetee(tmp_path):
    """Debordement RAPL : impossible, donc vide."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13000, 12900, -5.0, "ok"),
    ])
    assert pd.isna(d[d["stage"] == "patch_generation"].iloc[0]["energy_j"])


def test_zero_rejete_a_la_lecture(tmp_path):
    """Un 0 J deja present dans la source ne doit pas franchir l'adaptateur."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13000, 12900, 0.0, "ok"),
    ])
    assert pd.isna(d[d["stage"] == "patch_generation"].iloc[0]["energy_j"])


def test_etape_courte_rejetee_malgre_statut_ok(tmp_path):
    """Sous 250 ms, RAPL ne resout pas l'intervalle -- statut ou non."""
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_packing", 13.95, 13.9, 0.93, "ok"),
    ])
    assert pd.isna(d[d["stage"] == "packing"].iloc[0]["energy_j"])


def test_le_resultat_principal_survit_aux_deux_filtres(tmp_path):
    """Contre-test : les 3 etapes dominantes passent toutes.

    Un adaptateur qui viderait tout serait aussi faux qu'un qui
    accepte tout.
    """
    d, _ = lancer(tmp_path, [
        ligne("R1", "patch_generation", 13236.35, 12900, 129.13),
        ligne("R1", "geometry_video_encoding_d0", 15181.0, 15000, 186.58),
        ligne("R1", "attribute_video_encoding_t0", 19047.9, 18900, 208.36),
    ])
    assert d["energy_j"].notna().all(), "resultat principal detruit"
    assert d["energy_j"].sum() == pytest.approx(524.07)


# =====================================================================
# min_count sur le temps aussi
# =====================================================================
def test_temps_vide_ne_devient_pas_zero(tmp_path):
    """Un groupe sans aucune duree reste VIDE, pas 0 ms.

    Meme piege pandas que pour l'energie : sum() d'une serie vide
    vaut 0. Un `wall_ms` a 0 affirmerait << etape instantanee >>.
    """
    d, _ = lancer(tmp_path, [
        ligne("R1", "occupancy_map_generation", "", "", None, "missing_wall_time"),
    ])
    occ = d[d["stage"] == "occupancy"].iloc[0]
    assert pd.isna(occ["wall_ms"]), "duree absente publiee a 0"
    assert pd.isna(occ["user_ms"]), "cpu absent publie a 0"
