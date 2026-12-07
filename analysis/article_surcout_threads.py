#!/usr/bin/env python3
"""Lots D (nombre de threads) et E (coût de l'instrumentation) de l'article → results/article/*.csv.

    python analysis/article_surcout_threads.py
    python analysis/article_surcout_threads.py --threads-dir <dossier> --overhead-dir <dossier>

Lot D : 4 séquences × {1, 2, 4, 6} threads × 3 blocs, sondes natives coupées (énergie du processus entier).
Lot E : 4 séquences × sondes natives coupées / actives × 3 blocs (24 encodages, appariés par bloc).
Les effets sont des variations relatives APPARIÉES PAR BLOC (référence : 1 thread, ou sondes coupées),
moyennées sur les blocs, avec un intervalle de confiance de Student à 95 % sur les blocs (n = 3).

Garde-fous : la génération s'arrête si un encodage a échoué, si la grille est incomplète, si un flux binaire
diffère entre deux conditions ou du flux de référence du lot C, ou si le binaire n'est pas celui du lot C.

Sorties : results/article/threads_effets.csv, surcout_paires.csv, surcout_resume.csv
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "results" / "article"
LOT_C = RACINE / "data" / "native_substage_four_sequences_v1"
SEQS = ["longdress", "loot", "redandblack", "soldier"]
THREADS = [1, 2, 4, 6]
PARAMS = {"iterationCountRefineSegmentation": 10, "nnNormalEstimation": 16, "geometryQP": 24, "attributeQP": 32}


def ic95(x):
    x = np.asarray(x, float)
    return float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else float("nan")


def flux_reference():
    """Flux binaire de référence de chaque séquence dans le lot C (même binaire, mêmes paramètres)."""
    c = pd.read_csv(LOT_C / "results.csv")
    c = c[c.is_reference == 1]
    assert c.groupby("sequence").bitstream_sha256.nunique().eq(1).all(), "le lot C a plusieurs flux de référence"
    return c.groupby("sequence").bitstream_sha256.first().to_dict()


def binaire_du_lot_c():
    return json.loads((LOT_C / "manifest.json").read_text(encoding="utf-8"))["encoder_sha256"]


def lire(dossier, attendu):
    r = pd.read_csv(Path(dossier) / "results.csv")
    man = json.loads((Path(dossier) / "manifest.json").read_text(encoding="utf-8"))
    assert len(r) == attendu, f"{dossier} : {len(r)} encodages au lieu de {attendu}"
    assert (r.status == "success").all() and (r.return_code == 0).all(), f"{dossier} : encodage échoué"
    assert (r.parameter_validation == "ok").all(), f"{dossier} : paramètres effectifs ≠ demandés"
    assert man["encoder_sha256"] == binaire_du_lot_c(), f"{dossier} : binaire différent de celui du lot C"
    return r


# ---------------------------------------------------------------------------------------------- lot D
def threads(dossier, flux):
    r = lire(dossier, 48)
    for p, v in PARAMS.items():
        assert (r[p] == v).all(), f"{p} n'est pas à sa valeur de référence"
    grille = r.groupby(["sequence", "nbThread"]).block_id.nunique()
    assert len(grille) == 16 and (grille == 3).all(), "grille 4 séquences × 4 nombres de threads × 3 blocs incomplète"
    for q, g in r.groupby("sequence"):
        assert g.bitstream_sha256.nunique() == 1, f"{q} : le flux change avec le nombre de threads"
        assert set(g.bitstream_sha256) == {flux[q]}, f"{q} : flux différent de la référence du lot C"
    lignes = []
    for q in SEQS:
        base = r[(r.sequence == q) & (r.nbThread == 1)].set_index("block_id")
        for nb_ in THREADS:
            g = r[(r.sequence == q) & (r.nbThread == nb_)].set_index("block_id")
            ligne = {"sequence": q, "nbThread": nb_, "blocs": len(g), "flux_identiques": True,
                     "temps_moy_s": g.wall_s.mean(), "energie_moy_j": g.energy_j.mean(), "puissance_moy_w": g.power_w.mean()}
            for cle, col in (("temps", "wall_s"), ("energie", "energy_j"), ("puissance", "power_w")):
                d = (g[col] / base[col].loc[g.index] - 1) * 100
                ligne[f"d_{cle}_pct"], ligne[f"d_{cle}_ic"] = float(d.mean()), ic95(d)
            lignes.append(ligne)
    return pd.DataFrame(lignes)


# ---------------------------------------------------------------------------------------------- lot E
def surcout(dossier, flux):
    r = lire(dossier, 24)
    assert (r.nbThread == 1).all() and (r.energy_available == 1).all()
    assert set(r.profile_enabled) == {0, 1}
    for q, g in r.groupby("sequence"):
        assert set(g.bitstream_sha256) == {flux[q]}, f"{q} : les sondes changent le flux, ou flux ≠ lot C"
    paires = []
    for (q, b), g in r.groupby(["sequence", "block_id"]):
        assert len(g) == 2 and set(g.profile_enabled) == {0, 1}, f"{q} bloc {b} : paire incomplète"
        off, on = g[g.profile_enabled == 0].iloc[0], g[g.profile_enabled == 1].iloc[0]
        paires.append({"sequence": q, "bloc": b, "premier": "on" if g.sort_values("timestamp_utc").iloc[0].profile_enabled else "off",
                       "flux_identiques": off.bitstream_sha256 == on.bitstream_sha256,
                       "temps_off_s": off.process_wall_s_including_metrics, "temps_on_s": on.process_wall_s_including_metrics,
                       "energie_off_j": off.rapl_package_energy_j, "energie_on_j": on.rapl_package_energy_j})
    p = pd.DataFrame(paires)
    assert len(p) == 12 and p.flux_identiques.all()
    p["d_temps_pct"] = (p.temps_on_s / p.temps_off_s - 1) * 100
    p["d_energie_pct"] = (p.energie_on_j / p.energie_off_j - 1) * 100
    resume = []
    for q in SEQS:
        g = p[p.sequence == q]
        resume.append({"sequence": q, "paires": len(g), "d_temps_pct": g.d_temps_pct.mean(), "d_temps_ic": ic95(g.d_temps_pct),
                       "d_energie_pct": g.d_energie_pct.mean(), "d_energie_ic": ic95(g.d_energie_pct)})
    res = pd.DataFrame(resume)
    moy = {"sequence": "moyenne", "paires": int(res.paires.sum()), "d_temps_pct": res.d_temps_pct.mean(), "d_temps_ic": np.nan,
           "d_energie_pct": res.d_energie_pct.mean(), "d_energie_ic": np.nan}
    return p, pd.concat([res, pd.DataFrame([moy])], ignore_index=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--threads-dir", type=Path, default=RACINE / "data" / "tmc2_threads_v1")
    ap.add_argument("--overhead-dir", type=Path, default=RACINE / "data" / "native_instrumentation_overhead_v1")
    a = ap.parse_args()
    flux = flux_reference()
    t = threads(a.threads_dir, flux)
    p, res = surcout(a.overhead_dir, flux)
    SORTIE.mkdir(parents=True, exist_ok=True)
    t.to_csv(SORTIE / "threads_effets.csv", index=False)
    p.to_csv(SORTIE / "surcout_paires.csv", index=False)
    res.to_csv(SORTIE / "surcout_resume.csv", index=False)

    print("lot D (threads) : 48 encodages, flux identiques pour tous les nombres de threads et au flux du lot C")
    six = t[t.nbThread == 6]
    for _, x in six.iterrows():
        print(f"  1 -> 6 threads, {x.sequence:12} temps {x.d_temps_pct:+.1f} %  énergie {x.d_energie_pct:+.1f} % "
              f"[{x.d_energie_pct - x.d_energie_ic:+.1f}, {x.d_energie_pct + x.d_energie_ic:+.1f}]  puissance {x.d_puissance_pct:+.1f} %")
    print("lot E (surcoût) : 24 encodages, 12 paires, flux identiques sondes coupées / actives")
    for _, x in res.iterrows():
        print(f"  {x.sequence:12} temps {x.d_temps_pct:+.2f} %  énergie {x.d_energie_pct:+.2f} %")
    print("pire paire : temps %+.1f %%, énergie %+.1f %%" % (p.d_temps_pct.max(), p.d_energie_pct.max()))
    print("écrit", SORTIE / "threads_effets.csv", SORTIE / "surcout_paires.csv", SORTIE / "surcout_resume.csv")


if __name__ == "__main__":
    main()
