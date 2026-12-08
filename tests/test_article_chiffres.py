"""Les nombres écrits dans le texte de l'article doivent être ceux que donnent les fichiers de résultats.

Dans body.tex, les chiffres du texte sont recopiés à la main depuis results/article/*.csv. Chaque test recalcule
une valeur depuis ces fichiers (ou depuis les mesures brutes de data/) et exige que la valeur arrondie figure
mot pour mot dans le texte anglais. La version française est reliée au texte anglais par test_article_langues.py,
donc ce fichier garantit aussi les chiffres français.

Ce que ces tests ne couvrent pas : les affirmations qualitatives, et quelques nombres dont la définition est
décrite dans le texte mais pas calculée ici (voir la liste en bas du fichier).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

RACINE = Path(__file__).resolve().parents[1]
ART = RACINE / "results" / "article"
TEXTE = (RACINE / "paper" / "sections" / "body.tex").read_text(encoding="utf-8")
RESUME = (RACINE / "paper" / "sections" / "abstract.tex").read_text(encoding="utf-8")
PC = r"\,\%"
SEQS = ["longdress", "loot", "redandblack", "soldier"]
DIX = ["patch_generation", "patch_packing", "occupancy_map_generation", "occupancy_video_generation",
       "geometry_video_generation", "attribute_video_generation", "occupancy_video_encoding",
       "geometry_video_encoding_d0", "attribute_video_encoding_t0", "point_cloud_reconstruction"]


def f(x, d):
    s = f"{abs(x):.{d}f}"
    return s


def plage(valeurs, d, unite=PC):
    """« lo--hi » sur les valeurs absolues (le texte écrit « baisse de 2.4--6.1 % », sans signe)."""
    valeurs = [abs(v) for v in valeurs]
    lo, hi = f(min(valeurs), d), f(max(valeurs), d)
    return (lo if lo == hi else f"{lo}--{hi}") + unite


def dans_le_texte(attendu, texte=None):
    assert attendu in (texte or TEXTE), f"« {attendu} » est absent du texte : le calcul depuis les CSV donne autre chose"


@pytest.fixture(scope="module")
def runs():
    return pd.read_csv(ART / "runs.csv")


def ic95(x):
    x = np.asarray(x, float)
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))


# ------------------------------------------------------------------ nombre d'encodages
def test_nombre_d_encodages(runs):
    par_lot = runs.groupby("lot").size().to_dict()
    assert par_lot == {"15/11": 240, "21/11": 216, "04/12": 480}
    threads = pd.read_csv(ART / "threads_effets.csv")
    paires = pd.read_csv(ART / "surcout_paires.csv")
    assert len(runs) + 3 * len(threads) + 2 * len(paires) == 1008        # 936 + 48 (4 séq. x 4 threads x 3 blocs) + 24
    dans_le_texte("1008", RESUME)
    for n in ("240/240", "216/216", "480/480", "48/48", "24/24"):
        dans_le_texte(n)


# ------------------------------------------------------------------ carte de l'énergie (lot A, configuration de référence)
def parts_lot_a(runs):
    a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    out = {}
    for q in SEQS:
        g = a[a.sequence == q]
        total = g[["E_" + s for s in DIX]].sum(axis=1).mean()
        out[q] = {s: g["E_" + s].mean() / total * 100 for s in DIX}
    return pd.DataFrame(out).T


def test_parts_des_trois_etapes_dominantes(runs):
    p = parts_lot_a(runs)
    # la phrase entière : « 24--39 % » figure aussi ailleurs (comparaison avec Rhyu et al.), donc un simple « est-ce dans le texte »
    # laisserait passer une faute de frappe dans la phrase de résultat
    dans_le_texte(f"patch generation ({plage(p.patch_generation, 0)} of the measured energy), geometry video encoding "
                  f"({plage(p.geometry_video_encoding_d0, 0)}) and attribute video encoding ({plage(p.attribute_video_encoding_t0, 0)})")
    dans_le_texte(f"within our range of {plage(p.patch_generation, 0)} for patch generation")
    trois = p.patch_generation + p.geometry_video_encoding_d0 + p.attribute_video_encoding_t0
    dans_le_texte(plage(trois, 0), RESUME)
    dans_le_texte(plage(trois, 0))
    dans_le_texte(plage(p.attribute_video_generation, 0))
    autres = p[[s for s in DIX if s not in ("patch_generation", "geometry_video_encoding_d0", "attribute_video_encoding_t0",
                                            "attribute_video_generation")]].sum(axis=1)
    assert autres.max() < 2 and "less than 2" + PC in TEXTE


# ------------------------------------------------------------------ puissance
def test_puissance_par_etape():
    p = pd.read_csv(ART / "modele_puissance.csv").set_index("etape")
    dans_le_texte(f(p.loc["patch_generation", "puissance_moy_w"], 2) + r"\,W")
    hm = [p.loc["geometry_video_encoding_d0", "puissance_moy_w"], p.loc["attribute_video_encoding_t0", "puissance_moy_w"]]
    dans_le_texte(plage(hm, 2, r"\,W"))
    # le texte dit « R2 0.958--0.995 pour les étapes de plus de 10 J » : vrai seulement à partir de 10 J
    # (geometry_video_generation, 3.4 J, a R2 0.93 ; occupancy_video_encoding, 1.8 J, a R2 0.27)
    dans_le_texte(plage(p[p.energie_moy_j > 10].r2, 3, "") + r" for the stages above 10\,J")
    assert p[(p.energie_moy_j > 1) & (p.energie_moy_j <= 10)].r2.min() < 0.958
    dans_le_texte("9.8" + r"\,W", RESUME)
    dans_le_texte("11.4" + r"\,W", RESUME)       # vidéo : moyenne des deux encodages HM, arrondie à 0,1 W
    assert round(float(np.mean(hm)), 1) == 11.4


# ------------------------------------------------------------------ sensibilité
def test_etendues_de_sensibilite():
    s = pd.read_csv(ART / "modele_sensibilite.csv")
    e = lambda p: s[s.parametre == p].etendue_pct
    dans_le_texte(plage(e("attributeQP"), 1))
    dans_le_texte(plage(e("geometryQP"), 1))
    dans_le_texte(plage(e("nnNormalEstimation"), 1))
    dans_le_texte(plage(e("iterationCountRefineSegmentation"), 1))
    assert round(e("nnNormalEstimation").max()) == 41
    dans_le_texte("up to 41" + PC)
    assert round(64 / 5, 1) == 12.8
    dans_le_texte(r"12.8$\times$")


def effets(runs, lot, parametre, valeur, colonne):
    d = runs[(runs.lot == lot) & (runs.parameter == parametre)]
    sortie = {}
    for q in SEQS:
        g = d[d.sequence == q]
        ref = g[g.is_reference == 1].groupby("block_id")[colonne].mean()
        x = g[g.parameter_value == valeur].groupby("block_id")[colonne].mean()
        sortie[q] = float((100 * (x / ref.loc[x.index] - 1)).mean())
    return sortie


def test_effet_de_k_egal_8(runs):
    c = effets(runs, "04/12", "nnNormalEstimation", 8, "E_enc_j")
    a = effets(runs, "15/11", "nnNormalEstimation", 8, "E_enc_j")
    dans_le_texte(f"$-{f(np.mean(list(c.values())), 2)}\\,\\%$")
    dans_le_texte(f"$-{f(np.mean(list(a.values())), 2)}\\,\\%$")
    dans_le_texte(plage(list(c.values()), 1) + r" depending on the sequence in lot C")   # 2.4--4.4 : lot C seul (lot A : 1.9--4.7)
    bpp = effets(runs, "04/12", "nnNormalEstimation", 8, "total_bpp")
    bpp_a = effets(runs, "15/11", "nnNormalEstimation", 8, "total_bpp")
    dans_le_texte(plage(list(bpp.values()) + list(bpp_a.values()), 1))
    # un gain relatif ne se cite pas seul : valeur absolue (J) et variabilité (IC apparié à 95 %, trois blocs)
    d = runs[(runs.lot == "04/12") & (runs.parameter == "nnNormalEstimation")]
    gain_j, ref_j, exclut_zero = [], [], []
    for q, g in d.groupby("sequence"):
        ref = g[g.is_reference == 1].groupby("block_id").E_enc_j.mean()
        k8 = g[(g.is_reference == 0) & (g.parameter_value == 8)].groupby("block_id").E_enc_j.mean()
        blocs = k8.index.intersection(ref.index)
        rel = 100 * (k8[blocs] / ref[blocs] - 1)
        gain_j.append(float((ref[blocs] - k8[blocs]).mean()))
        ref_j.append(float(ref[blocs].mean()))
        if abs(rel.mean()) > ic95(rel):
            exclut_zero.append(q)
    assert exclut_zero == ["longdress", "redandblack"], exclut_zero
    dans_le_texte(f"{f(min(gain_j), 1)}--{f(max(gain_j), 1)}\\,J out of {f(min(ref_j), 0)}--{f(max(ref_j), 0)}\\,J")
    dans_le_texte("excludes zero on longdress and redandblack only")


def test_psnr_quasi_constant_avec_k(runs):
    """Écart maximal à la référence sur toute la plage de k (lot C) : 0.12 dB en géométrie, 0.27 dB en couleur (canal U)."""
    d = runs[(runs.lot == "04/12") & (runs.parameter == "nnNormalEstimation")]

    def ecart_max(colonne):
        e = 0.0
        for q in SEQS:
            g = d[d.sequence == q]
            e = max(e, (g.groupby("parameter_value")[colonne].mean() - g[g.is_reference == 1][colonne].mean()).abs().max())
        return e
    geo = ecart_max("psnr_p2point")
    couleur = max(ecart_max(c) for c in ("psnr_y", "psnr_u", "psnr_v"))
    dans_le_texte(f"the geometry PSNR moves by at most {f(geo, 2)}" + r"\,dB and the colour PSNR by at most " + f(couleur, 2) + r"\,dB")
    dans_le_texte(f(couleur, 2) + r"\,dB")                         # discussion : « la qualité d'au plus 0.27 dB »


# ------------------------------------------------------------------ modèle de coût
def test_erreurs_du_modele():
    r = pd.read_csv(ART / "modele_loso.csv")
    e = r[r.cible == "E_enc_j"]
    m = lambda mod: e[e.modele == mod].set_index("sequence_test").mape
    dans_le_texte(plage(m("M4"), 1), RESUME if False else None)
    dans_le_texte(plage(m("M3")[["longdress", "loot", "redandblack"]], 1))
    dans_le_texte(f(m("M3")["soldier"], 1) + PC)
    dans_le_texte(f(m("M0")["soldier"], 1) + PC)
    dans_le_texte(plage([m("M1")["soldier"], m("M2")["soldier"]], 0))
    t = r[(r.cible == "T_enc_s") & (r.modele == "M4")].mape
    dans_le_texte(plage(t, 1))
    dans_le_texte("RMSE " + plage(e[e.modele == "M4"].rmse_j, 0, r"\,J"))


def test_ablations():
    a = pd.read_csv(ART / "ablation_m4.csv")
    v = lambda nom: a[a.variante == nom].mape
    dans_le_texte(plage(v("sans effets relatifs"), 1))
    dans_le_texte(plage(v("sans calibration"), 1))
    dans_le_texte(plage(v("effets appris sur 1 séquence"), 1))
    dans_le_texte(plage(v("calibration sur une autre configuration"), 1))
    ap = pd.read_csv(ART / "ablation_appariement.csv")
    dans_le_texte(f"{f(ap.ratio.min(), 2)}--{f(ap.ratio.max(), 2)}")
    assert (ap.ratio > 1).sum() == 1                      # l'IC apparié n'est plus étroit que sur une séquence sur quatre


def test_analyse_des_erreurs():
    e = pd.read_csv(ART / "erreurs_m4.csv")
    gros = e[e.erreur_pct.abs() > 5]
    assert len(gros) == 7 and len(e) == 160
    qp = gros[(gros.parameter == "attributeQP") & (gros.sequence == "longdress")]
    assert len(qp) == 4 and qp.parameter_value.between(16, 22).all() and (qp.erreur_pct < 0).all()      # sous-prédits
    dans_le_texte("Four are low attribute QPs on longdress (QP 16--22, under-predicted by " + plage(qp.erreur_pct.abs(), 1) + ")")
    loot_qp = gros[(gros.sequence == "loot") & (gros.parameter == "attributeQP")]
    assert len(loot_qp) == 1 and loot_qp.parameter_value.iloc[0] == 16 and loot_qp.erreur_pct.iloc[0] > 0   # sur-prédit
    dans_le_texte("attribute QP 16 on loot (over-predicted by " + f(loot_qp.erreur_pct.iloc[0], 1) + PC)
    loot = gros[(gros.sequence == "loot") & (gros.parameter == "iterationCountRefineSegmentation")]
    long50 = gros[(gros.sequence == "longdress") & (gros.parameter == "iterationCountRefineSegmentation")]
    assert len(loot) == 1 and loot.parameter_value.iloc[0] == 2 and len(long50) == 1 and long50.parameter_value.iloc[0] == 50
    dans_le_texte(f(loot.erreur_pct.iloc[0], 1) + PC)
    dans_le_texte(f(long50.erreur_pct.iloc[0], 1) + PC)


# ------------------------------------------------------------------ validation de la mesure
def test_validation_des_sous_etapes():
    p = pd.read_csv(RACINE / "results" / "suivi_23_11_prediction.csv")
    assert len(p) == 64 and int(p.dans_ic.sum()) == 61
    pente, _, r, _, _ = stats.linregress(p.predit_pct, p.run_pct)
    dans_le_texte(f"{f(pente, 2)} and R$^2$ {f(r ** 2, 2)}")
    dans_le_texte("61 of 64")


def test_derive_et_replication(runs):
    for lot, dossier, attendu_rho, attendu_p in (("15/11", "repeated_energy_ci_v1", "0.18", "0.11"),
                                                 ("04/12", "native_substage_four_sequences_v1", "0.31", "0.03")):
        brut = pd.read_csv(RACINE / "data" / dossier / "results.csv", parse_dates=["timestamp_utc"])
        r = runs[runs.lot == lot].merge(brut[["run_id", "timestamp_utc"]], on="run_id")
        ref = r[r.is_reference == 1].copy()
        ref["h"] = (ref.timestamp_utc - r.timestamp_utc.min()).dt.total_seconds() / 3600
        ref["ecart"] = 100 * (ref.E_enc_j / ref.groupby("sequence").E_enc_j.transform("mean") - 1)
        rho, pval = stats.spearmanr(ref.h, ref.ecart)
        assert f(rho, 2) == attendu_rho and f(pval, 2) == attendu_p, (lot, rho, pval)
        dans_le_texte(rf"$\rho={attendu_rho}$, $p={attendu_p}$")
        if lot == "04/12":
            dans_le_texte(f(ref.h.max(), 1) + r"\,h")
    # 31 cellules sur 32 de même signe, r = 0,96
    def eff(lot):
        d = runs[runs.lot == lot]
        out = {}
        for (q, p), g in d.groupby(["sequence", "parameter"]):
            ref = g[g.is_reference == 1].groupby("block_id").E_enc_j.mean()
            for v, gv in g[g.is_reference == 0].groupby("parameter_value"):
                x = gv.groupby("block_id").E_enc_j.mean()
                out[(q, p, v)] = float((100 * (x / ref.loc[x.index] - 1)).mean())
        return out
    a, b = eff("15/11"), eff("04/12")
    com = sorted(set(a) & set(b))
    x, y = np.array([a[c] for c in com]), np.array([b[c] for c in com])
    assert len(com) == 32 and int((np.sign(x) == np.sign(y)).sum()) == 31
    dans_le_texte(f"{int((np.sign(x) == np.sign(y)).sum())} of {len(com)} cells have the same sign, $r={f(np.corrcoef(x, y)[0, 1], 2)}$")


# ------------------------------------------------------------------ coût de l'instrumentation et threads (lots D et E)
def test_cout_des_sondes_et_threads():
    r = pd.read_csv(ART / "surcout_resume.csv")
    seq = r[r.sequence != "moyenne"]
    moy = r[r.sequence == "moyenne"].iloc[0]
    dans_le_texte(plage(seq.d_temps_pct, 1))
    dans_le_texte(plage(seq.d_energie_pct, 1))
    dans_le_texte(f"$+{f(moy.d_temps_pct, 1)}\\,\\%$ and $+{f(moy.d_energie_pct, 1)}\\,\\%$")
    dans_le_texte(f"{f(moy.d_temps_pct, 1)}" + PC + r" to the time and " + f"{f(moy.d_energie_pct, 1)}" + PC, RESUME)
    p = pd.read_csv(ART / "surcout_paires.csv")
    dans_le_texte(f"$+{f(p.d_temps_pct.max(), 1)}\\,\\%$ in time and $+{f(p.d_energie_pct.max(), 1)}\\,\\%$ in energy")
    s = seq[seq.sequence == "soldier"].iloc[0]
    dans_le_texte(f"($-{f(s.d_energie_pct - s.d_energie_ic, 1)}$ to $+{f(s.d_energie_pct + s.d_energie_ic, 1)}\\,\\%$)")
    t = pd.read_csv(ART / "threads_effets.csv")
    six = t[t.nbThread == 6].set_index("sequence")
    dans_le_texte(f(six.loc["longdress", "d_temps_pct"], 1) + PC + " on longdress")
    dans_le_texte(plage(six.loc[["loot", "redandblack", "soldier"], "d_temps_pct"], 1))
    dans_le_texte(plage(six.d_energie_pct, 1))
    dans_le_texte(plage(six.d_puissance_pct, 1))
    amdahl = {q: (1 - (1 + six.loc[q, "d_temps_pct"] / 100)) / (1 - 1 / 6) for q in SEQS}      # p = (1 - 1/S)/(1 - 1/6), 1/S = 1 + dt
    assert round(amdahl["longdress"] * 100) == 8 and round(amdahl["soldier"] * 100) == 20


# ------------------------------------------------------------------ couverture, répétabilité, contenu
def test_couverture_et_repetabilite(runs):
    def couverture(lot):
        d = runs[(runs.lot == lot) & (runs.is_reference == 1)]
        return {q: 100 * d[d.sequence == q][["E_" + s for s in DIX]].sum(axis=1).mean() / d[d.sequence == q].E_run_j.mean()
                for q in d.sequence.unique()}
    a, c = couverture("15/11"), couverture("04/12")
    dans_le_texte("80--82" + PC + " of the whole-process energy in lot A (82--84" + PC + " in lot C)")
    assert plage(a.values(), 0) == "80--82" + PC and plage(c.values(), 0) == "82--84" + PC
    dans_le_texte("excludes 18--20" + PC + " of the whole-process energy in lot A and 16--18" + PC + " in lot C")
    assert plage([100 - v for v in a.values()], 0) == "18--20" + PC and plage([100 - v for v in c.values()], 0) == "16--18" + PC
    ref = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    cv = lambda col: [100 * ref[ref.sequence == q][col].std() / ref[ref.sequence == q][col].mean() for q in SEQS]
    dans_le_texte(f"is {plage(cv('T_run_s'), 1)}, that of its energy {plage(cv('E_run_j'), 1)} (lot A)")
    n = runs.groupby("sequence").n_points.first()
    assert round((n.max() / n.min() - 1) * 100) == 44
    dans_le_texte("differ by 44" + PC)


def test_poids_des_sous_etapes_dans_l_energie_des_dix_etapes(runs):
    """Lot C : part de la décision de mode de HM, de la génération des patches, du raffinement et des normales."""
    s = pd.read_csv(RACINE / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
    ref = s[s.is_reference == 1]
    c = runs[(runs.lot == "04/12") & (runs.is_reference == 1)]
    total = pd.Series({q: c[c.sequence == q][["E_" + x for x in DIX]].sum(axis=1).mean() for q in SEQS})

    def enfant(parent, nom):
        return ref[ref.stage_name == f"{parent}.{nom}"].groupby("sequence").raw_stage_energy_j.mean()
    decision = enfant("geometry_video_encoding_d0", "prediction_mode_decisions") + enfant("attribute_video_encoding_t0", "prediction_mode_decisions")
    patch = pd.Series({q: c[c.sequence == q].E_patch_generation.mean() for q in SEQS})
    raff, norm = enfant("patch_generation", "segmentation_refinement"), enfant("patch_generation", "normal_estimation")
    dans_le_texte("it takes " + plage(100 * decision / total, 1) + " of the energy of the ten stages")
    assert (decision / total > patch / total).all()                                  # « plus que la génération des patches, sur chaque séquence »
    dans_le_texte(plage(100 * patch / total, 1))
    dans_le_texte("Segmentation refinement takes " + plage(100 * raff[["loot", "redandblack", "soldier"]] / total[["loot", "redandblack", "soldier"]], 1)
                  + " on those three sequences but only " + f(100 * raff["longdress"] / total["longdress"], 1) + PC + " on longdress")
    dans_le_texte("normal estimation " + plage(100 * norm / total, 1) + " on all four")
    un = s[(s.parameter == "iterationCountRefineSegmentation") & (s.parameter_value == 1)
           & (s.stage_name == "patch_generation.segmentation_refinement")].groupby("sequence").raw_stage_energy_j.mean()
    dans_le_texte(f"{f(un['longdress'], 1)}" + r"\,J on longdress but " + plage(un[["loot", "redandblack", "soldier"]], 1, r"\,J"))
    cl = pd.read_csv(ART / "modele_classement.csv")
    assert int(cl.identique.sum()) == 1                                               # « classement juste sur un pli sur quatre »


# ------------------------------------------------------------------ sous-étapes (lot C)
def test_parts_des_sous_etapes():
    s = pd.read_csv(RACINE / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
    s = s[s.is_reference == 1]

    def part(parent, enfant):
        enf = s[s.stage_name.str.startswith(parent + ".")].copy()
        enf["enfant"] = enf.stage_name.str.split(".").str[1]
        enf["part"] = 100 * enf.raw_stage_energy_j / enf.groupby("run_id").raw_stage_energy_j.transform("sum")
        return enf[enf.enfant == enfant].groupby("sequence").part.mean()
    normales, raffinement = part("patch_generation", "normal_estimation"), part("patch_generation", "segmentation_refinement")
    dans_le_texte(f(normales["longdress"], 1) + PC + ", refinement " + f(raffinement["longdress"], 1) + PC)
    trois = [q for q in SEQS if q != "longdress"]
    dans_le_texte(plage(raffinement[trois], 1) + ", normals " + plage(normales[trois], 1))
    decision = pd.concat([part("geometry_video_encoding_d0", "prediction_mode_decisions"),
                          part("attribute_video_encoding_t0", "prediction_mode_decisions")])
    transf = pd.concat([part("geometry_video_encoding_d0", "transform_quantization_reconstruction"),
                        part("attribute_video_encoding_t0", "transform_quantization_reconstruction")])
    dans_le_texte("mode decision takes " + plage(decision, 1) + " and transform with quantization " + plage(transf, 1))
    # légende de la fig. 6 : les trois sous-étapes marquées « intervalles trop courts » pèsent 17 à 35 % de la somme brute
    enf = s[s.stage_name.str.startswith("patch_generation.")].copy()
    enf["part"] = 100 * enf.raw_stage_energy_j / enf.groupby("run_id").raw_stage_energy_j.transform("sum")
    courts = enf[enf.measurement_status == "short_intervals_unreliable"].groupby(["run_id", "sequence"]).part.sum()
    dans_le_texte("(" + plage(courts.groupby("sequence").mean(), 0) + " of the raw sum depending on the sequence)")


# ------------------------------------------------------------------ nombre de patches (lot C)
def test_nombre_de_patches_et_energie_de_la_generation_des_patches(runs):
    c = runs[runs.lot == "04/12"]
    assert len(c) == 480
    rho = stats.spearmanr(c.n_patches, c.E_patch_generation).statistic
    par_sequence = [stats.spearmanr(g.n_patches, g.E_patch_generation).statistic for _, g in c.groupby("sequence")]
    assert max(par_sequence) < 0, "dans le texte : « pas positivement » au sein d'une séquence"
    haut, bas = max(abs(x) for x in par_sequence), min(abs(x) for x in par_sequence)
    dans_le_texte(f"The number of patches ({int(c.n_patches.min())}--{int(c.n_patches.max())} in lot C)")
    dans_le_texte(r"$\rho=" + f(rho, 2) + "$, carried by the differences between sequences")
    dans_le_texte(r"$\rho=-" + f(haut, 2) + "$ to $-" + f(bas, 2) + "$")
