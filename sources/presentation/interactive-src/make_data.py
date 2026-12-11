"""Données des graphiques vivants de la présentation HTML : recalculées depuis les CSV du dépôt (mêmes calculs que les figures de l'article).

    python make_data.py <racine du dépôt> <sortie.json>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(sys.argv[1])
OUT = Path(sys.argv[2])
ART = ROOT / "results" / "article"
SEQS = ["longdress", "loot", "redandblack", "soldier"]
STAGES = ["patch_generation", "patch_packing", "occupancy_map_generation", "occupancy_video_generation",
          "geometry_video_generation", "attribute_video_generation", "occupancy_video_encoding",
          "geometry_video_encoding_d0", "attribute_video_encoding_t0", "point_cloud_reconstruction"]
PARAMS = ["nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]


def r(x, d=3):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), d)


runs = pd.read_csv(ART / "runs.csv")
D = {"seqs": SEQS}

# ---------------------------------------------------------------- 1. carte énergie / temps (lot A, configuration de référence)
a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
carte = {}
for q in SEQS:
    g = a[a.sequence == q]
    carte[q] = {"n": int(len(g))}
    for pref, nom in (("E_", "energie"), ("T_", "temps")):
        st = {s: r(g[pref + s].mean()) for s in STAGES}
        carte[q][nom] = {"total": r(g[[pref + s for s in STAGES]].sum(axis=1).mean()), "etapes": st}
D["carte"] = carte

# ---------------------------------------------------------------- 2. sous-étapes + part de la décision de mode (lot C)
s = pd.read_csv(ROOT / "data" / "native_substage_four_sequences_v1" / "stage_energy.csv")
s = s[s.is_reference == 1]


def parts(parent):
    enf = s[s.stage_name.str.startswith(parent + ".")].copy()
    enf["enfant"] = enf.stage_name.str.split(".").str[1]
    enf["part"] = 100 * enf.raw_stage_energy_j / enf.groupby("run_id").raw_stage_energy_j.transform("sum")
    return enf, enf.groupby(["enfant", "sequence"]).part.mean().unstack()


enf_p, m_p = parts("patch_generation")
_, m_g = parts("geometry_video_encoding_d0")
_, m_a = parts("attribute_video_encoding_t0")
m_h = (m_g + m_a) / 2
courts = sorted(set(enf_p[enf_p.measurement_status == "short_intervals_unreliable"].enfant))
D["sous"] = {
    "patches": {e: {q: r(m_p.loc[e, q], 2) for q in SEQS} for e in m_p.index},
    "hm": {e: {q: r(m_h.loc[e, q], 2) for q in SEQS} for e in m_h.index},
    "courts": courts,
}
# énergie de la décision de mode (géométrie + attributs) rapportée à l'énergie des dix étapes, par exécution de référence
top = s[~s.stage_name.str.contains(r"\.") & (s.stage_name != "whole_process_including_metrics")]
tot10 = top.groupby("run_id").raw_stage_energy_j.sum()
md = s[s.stage_name.str.endswith(".prediction_mode_decisions")].groupby("run_id").raw_stage_energy_j.sum()
pg = s[s.stage_name == "patch_generation"].set_index("run_id").raw_stage_energy_j
seq_of = s.drop_duplicates("run_id").set_index("run_id").sequence
share = pd.DataFrame({"md": 100 * md / tot10, "pg": 100 * pg / tot10, "seq": seq_of}).dropna()
D["mode_part"] = {q: {"decision_mode_pct": r(share[share.seq == q].md.mean(), 2), "patches_pct": r(share[share.seq == q].pg.mean(), 2)} for q in SEQS}

# ---------------------------------------------------------------- 3. sensibilité aux quatre paramètres
sens = pd.read_csv(ART / "modele_sensibilite.csv")
D["sensibilite"] = {}
for p in PARAMS:
    g = sens[sens.parametre == p]
    D["sensibilite"][p] = {"lo": r(g.min_pct.mean(), 2), "hi": r(g.max_pct.mean(), 2), "lo_min": r(g.min_pct.min(), 2), "hi_max": r(g.max_pct.max(), 2),
                           "etendue": r(g.etendue_pct.mean(), 1), "par_seq": {row.sequence: [r(row.min_pct, 2), r(row.max_pct, 2)] for row in g.itertuples()}}

# ---------------------------------------------------------------- 4. courbes énergie / qualité / débit selon chaque paramètre (lot C), avec prédiction M4
c = runs[runs.lot == "04/12"]
ref = c[c.is_reference == 1].iloc[0]
ref_vals = {p: float(ref[p]) for p in PARAMS}
err = pd.read_csv(ART / "erreurs_m4.csv")
curves = {}
for q in SEQS:
    curves[q] = {}
    for p in PARAMS:
        sel = c[(c.sequence == q) & (((c.parameter == p)) | (c.is_reference == 1))]
        vals = sorted(set(err[(err.sequence == q) & (err.parameter == p)].parameter_value))
        pts = []
        for v in vals:
            g = sel[sel[p] == v]
            if p in PARAMS:
                g = g[(g.parameter == p) | (g.is_reference == 1)]
            e = err[(err.sequence == q) & (err.parameter == p) & (err.parameter_value == v)].iloc[0]
            # effets APPARIÉS par bloc, comme analysis/article_figures.py (fig. 6) : dans le groupe (séquence, paramètre),
            # la référence de chaque bloc est la moyenne de ses exécutions de référence ; l'effet = moyenne sur les blocs
            g_all = c[(c.sequence == q) & (c.parameter == p)]
            if v == ref_vals[p]:
                dE = dB = dPg = dPy = 0.0
            else:
                gv = g_all[(g_all.is_reference == 0) & (g_all.parameter_value == v)]
                def eff(col, diff=False):
                    refb = g_all[g_all.is_reference == 1].groupby("block_id")[col].mean(); x = gv.groupby("block_id")[col].mean()
                    return float(((x - refb.loc[x.index]) if diff else 100 * (x / refb.loc[x.index] - 1)).mean())
                dE, dB, dPg, dPy = eff("E_enc_j"), eff("total_bpp"), eff("psnr_p2point", True), eff("psnr_y", True)
            gv = g_all[(g_all.parameter_value == v)]
            pts.append({"v": float(v), "E": r(e.E_enc_j, 2), "pred": r(e.pred, 2), "err": r(e.erreur_pct, 2),
                        "dE": r(dE, 3), "dB": r(dB, 3), "dPg": r(dPg, 4), "dPy": r(dPy, 4), "n": int(len(gv))})
        curves[q][p] = pts
D["courbes"] = curves
D["ref_vals"] = ref_vals

# ---------------------------------------------------------------- 5. threads
t = pd.read_csv(ART / "threads_effets.csv")
D["threads"] = {q: [{k: (r(v, 3) if isinstance(v, (float, np.floating)) else (bool(v) if isinstance(v, (bool, np.bool_)) else int(v) if isinstance(v, (int, np.integer)) else v))
                     for k, v in row._asdict().items() if k not in ("Index", "sequence")} for row in t[t.sequence == q].sort_values("nbThread").itertuples()] for q in SEQS}

# ---------------------------------------------------------------- 6. modèle de coût (validation croisée par séquence) et ablation de M4
lo = pd.read_csv(ART / "modele_loso.csv")
lo = lo[lo.cible == "E_enc_j"]
D["modeles"] = {m: {q: r(lo[(lo.modele == m) & (lo.sequence_test == q)].mape.iloc[0], 2) for q in SEQS} for m in ["M0", "M1", "M2", "M3", "M4"]}
ab = pd.read_csv(ART / "ablation_m4.csv")
D["ablation"] = {v: {q: r(ab[(ab.variante == v) & (ab.sequence_test == q)].mape.iloc[0], 2) for q in SEQS} for v in ab.variante.unique()}

# ---------------------------------------------------------------- 7. surcoût des sondes
sc = pd.read_csv(ART / "surcout_resume.csv")
D["surcout"] = [{k: (r(v, 2) if isinstance(v, (float, np.floating)) else v) for k, v in row._asdict().items() if k != "Index"} for row in sc.itertuples()]

# ---------------------------------------------------------------- 7 bis. compromis énergie / temps / débit / qualité (lot C, effets appariés par bloc, moyenne des 4 séquences)
def eff_move(par, val, col, diff=False):
    out = []
    for q in SEQS:
        g = c[(c.sequence == q) & (c.parameter == par)]
        refb = g[g.is_reference == 1].groupby("block_id")[col].mean()
        gv = g[(g.is_reference == 0) & (g.parameter_value == val)].groupby("block_id")[col].mean()
        out.append(float(((gv - refb.loc[gv.index]) if diff else 100 * (gv / refb.loc[gv.index] - 1)).mean()))
    return out


comp = []
for par, val, label, de, a_ in (("nnNormalEstimation", 8, "k : 16 → 8", 16, 8), ("iterationCountRefineSegmentation", 5, "itérations : 10 → 5", 10, 5),
                                ("geometryQP", 32, "QP géométrie : 24 → 32", 24, 32), ("attributeQP", 42, "QP attribut : 32 → 42", 32, 42)):
    E, Tm, B = eff_move(par, val, "E_enc_j"), eff_move(par, val, "T_enc_s"), eff_move(par, val, "total_bpp")
    Pg, Py = eff_move(par, val, "psnr_p2point", True), eff_move(par, val, "psnr_y", True)
    comp.append({"label": label, "E": r(np.mean(E), 2), "Emin": r(min(E), 1), "Emax": r(max(E), 1), "T": r(np.mean(Tm), 2), "B": r(np.mean(B), 2), "Pg": r(np.mean(Pg), 3), "Py": r(np.mean(Py), 3)})
th6 = [row for q in SEQS for row in D["threads"][q] if row["nbThread"] == 6]
comp.append({"label": "6 threads (au lieu de 1)", "E": r(np.mean([x["d_energie_pct"] for x in th6]), 2), "Emin": r(min(x["d_energie_pct"] for x in th6), 1), "Emax": r(max(x["d_energie_pct"] for x in th6), 1),
             "T": r(np.mean([x["d_temps_pct"] for x in th6]), 2), "B": 0.0, "Pg": 0.0, "Py": 0.0, "P": r(np.mean([x["d_puissance_pct"] for x in th6]), 2)})
D["compromis"] = comp

# ---------------------------------------------------------------- 8. lots
D["lots"] = {k: int(v) for k, v in runs.lot.value_counts().items()}
OUT.write_text(json.dumps(D, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

# ---------------------------------------------------------------- contrôles : les nombres annoncés dans l'article
print("octets", OUT.stat().st_size)
print("lots A/B/C :", D["lots"])
for q in SEQS:
    e = carte[q]["energie"]; tt = e["total"]
    g = {n: sum(e["etapes"][x] for x in grp) / tt * 100 for n, grp in [("patches", ["patch_generation"]), ("HM geo", ["geometry_video_encoding_d0"]), ("HM att", ["attribute_video_encoding_t0"])]}
    print(f"  carte {q:12s} E={tt:6.1f} J  patches {g['patches']:.1f} % | HM géo {g['HM geo']:.1f} % | HM att {g['HM att']:.1f} %  | trio {sum(g.values()):.1f} %")
print("décision de mode (part des 10 étapes) :", {q: D["mode_part"][q]["decision_mode_pct"] for q in SEQS}, " patches :", {q: D["mode_part"][q]["patches_pct"] for q in SEQS})
print("sensibilité (étendue moyenne) :", {p: D["sensibilite"][p]["etendue"] for p in PARAMS})
k = {q: {pt["v"]: pt for pt in curves[q]["nnNormalEstimation"]} for q in SEQS}
print("k 16 -> 8 (effets appariés) : énergie", {q: round(k[q][8.0]["dE"], 2) for q in SEQS}, " moyenne", round(np.mean([k[q][8.0]["dE"] for q in SEQS]), 2), "%")
print("  débit 16 -> 8 :", {q: round(k[q][8.0]["dB"], 2) for q in SEQS}, "| PSNR géo (dB) :", {q: round(k[q][8.0]["dPg"], 3) for q in SEQS})
print("  PSNR géométrie, écart maximal sur toute la plage de k :", round(max(abs(pt["dPg"]) for q in SEQS for pt in curves[q]["nnNormalEstimation"]), 3), "dB ; couleur :", round(max(abs(pt["dPy"]) for q in SEQS for pt in curves[q]["nnNormalEstimation"]), 3), "dB")
print("  énergie : plage de k 5 -> 64, moyenne :", round(np.mean([k[q][5.0]["dE"] for q in SEQS]), 1), "->", round(np.mean([k[q][64.0]["dE"] for q in SEQS]), 1))
print("MAPE M4 :", D["modeles"]["M4"], " | M0 :", D["modeles"]["M0"])
print("threads 1->6 (temps, énergie, puissance %) :", {q: [D["threads"][q][-1][x] for x in ("d_temps_pct", "d_energie_pct", "d_puissance_pct")] for q in SEQS})
print("surcoût :", [(x["sequence"], x["d_temps_pct"], x["d_energie_pct"]) for x in D["surcout"]])
print("valeurs de référence :", ref_vals)
print("compromis :", [(x["label"], x["E"], x["T"], x["B"], x["Pg"], x["Py"]) for x in D["compromis"]])
