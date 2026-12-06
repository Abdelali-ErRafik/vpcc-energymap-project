#!/usr/bin/env python3
"""Ablations et analyse d'erreurs de l'article (annexe A, sections 8 et 9 du sujet).

    python analysis/article_ablations.py

1. Ablation du modèle calibré M4 : on retire ses composants un par un.
     M4 complet       : 1 encodage de calibration + effets relatifs par configuration (3 séquences)
     sans effets      : la calibration seule, prédite pour toutes les configurations
     sans calibration : effets relatifs appliqués à la moyenne des séquences d'apprentissage (= M0 relatif)
     1 seule séquence : effets relatifs appris sur UNE séquence d'apprentissage (moyenne des 3 choix)
     calibration ailleurs : calibration sur une configuration tirée au hasard au lieu de la référence
2. Ablation du protocole de mesure : largeur de l'IC 95 % d'un effet (k = 8) apparié par bloc contre
   non apparié, pour montrer ce que l'appariement apporte.
3. Analyse d'erreurs : les cellules où M4 se trompe le plus, et où.
4. Médianes et valeurs brutes (annexe C) : écrit results/article/valeurs_brutes_reference.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "results" / "article"
SEQS = ["longdress", "loot", "redandblack", "soldier"]
CLE = ["parameter", "parameter_value"]


def facteurs(train, cible="E_enc_j"):
    rel = []
    for _, g in train.groupby("sequence"):
        ref = g[g.is_reference == 1][cible].mean()
        rel.append(g.groupby(CLE)[cible].mean() / ref)
    return pd.concat(rel, axis=1).mean(axis=1)


def mape(y, p):
    return 100 * float(np.mean(np.abs(p - y) / y))


def ablation_m4(d, cible="E_enc_j", seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for q in SEQS:
        train, test = d[d.sequence != q], d[d.sequence == q]
        calib_mask = ((test.is_reference == 1) & (test.block_id == 1)).to_numpy()
        ev = ~calib_mask
        y = test[cible].to_numpy()
        idx = test.set_index(CLE).index
        f3 = facteurs(train, cible)
        calib = test[calib_mask][cible].mean()
        variantes = {
            "M4 complet": calib * idx.map(f3).to_numpy(float),
            "sans effets relatifs": np.full(len(test), calib),
            "sans calibration": train[train.is_reference == 1].groupby("sequence")[cible].mean().mean()
                                * idx.map(f3).to_numpy(float),
        }
        uns = [calib * idx.map(facteurs(train[train.sequence == s], cible)).to_numpy(float)
               for s in train.sequence.unique()]
        for n, p in variantes.items():
            out.append(dict(variante=n, sequence_test=q, mape=mape(y[ev], p[ev])))
        out.append(dict(variante="effets appris sur 1 séquence", sequence_test=q,
                        mape=float(np.mean([mape(y[ev], p[ev]) for p in uns]))))
        # calibration sur une configuration au hasard (bloc 1), non référence
        autres = test[(test.block_id == 1) & (test.is_reference == 0)]
        essais = []
        for _ in range(20):
            c = autres.iloc[rng.integers(len(autres))]
            k = (c.parameter, c.parameter_value)
            base = c[cible] / f3.loc[k]
            m = ~((test.run_id == c.run_id).to_numpy())
            essais.append(mape(y[m], base * idx.map(f3).to_numpy(float)[m]))
        out.append(dict(variante="calibration sur une autre configuration", sequence_test=q,
                        mape=float(np.mean(essais))))
    return pd.DataFrame(out)


def ablation_appariement(d):
    """IC 95 % de l'effet k = 8 sur l'énergie de l'encodeur : apparié par bloc contre non apparié."""
    out = []
    for q in SEQS:
        g = d[(d.sequence == q) & (d.parameter == "nnNormalEstimation")]
        ref = g[g.is_reference == 1].set_index("block_id").E_enc_j
        x = g[g.parameter_value == 8].set_index("block_id").E_enc_j
        rel = 100 * (x / ref - 1)
        n = len(rel)
        apparie = stats.t.ppf(0.975, n - 1) * rel.std(ddof=1) / np.sqrt(n)
        # non apparié : IC de la différence de deux moyennes indépendantes, en % de la référence
        se = np.sqrt(x.var(ddof=1) / n + ref.var(ddof=1) / n)
        non = 100 * stats.t.ppf(0.975, 2 * n - 2) * se / ref.mean()
        out.append(dict(sequence=q, effet_pct=rel.mean(), ic95_apparie=apparie, ic95_non_apparie=non,
                        ratio=non / apparie if apparie > 0 else np.nan))
    return pd.DataFrame(out)


def erreurs_m4(d, cible="E_enc_j"):
    out = []
    for q in SEQS:
        train, test = d[d.sequence != q], d[d.sequence == q]
        f3 = facteurs(train, cible)
        calib = test[(test.is_reference == 1) & (test.block_id == 1)][cible].mean()
        t = test.groupby(CLE)[cible].mean().reset_index()
        t["pred"] = calib * t.set_index(CLE).index.map(f3).to_numpy(float)
        t["erreur_pct"] = 100 * (t.pred / t[cible] - 1)
        t["sequence"] = q
        out.append(t)
    t = pd.concat(out, ignore_index=True)
    return t.reindex(t.erreur_pct.abs().sort_values(ascending=False).index)


def valeurs_brutes(runs):
    a = runs[(runs.lot == "15/11") & (runs.is_reference == 1)]
    stades = [c for c in runs.columns if c.startswith("E_") and c not in ("E_run_j",)]
    lignes = []
    for q, g in a.groupby("sequence"):
        for c in stades + ["E_run_j", "T_run_s", "T_enc_s"]:
            v = g[c].to_numpy(float)
            lignes.append(dict(sequence=q, mesure=c, n=len(v), moyenne=v.mean(), mediane=np.median(v),
                               ecart_type=v.std(ddof=1), ic95=stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v)),
                               minimum=v.min(), maximum=v.max()))
    return pd.DataFrame(lignes)


def main():
    runs = pd.read_csv(DOSSIER / "runs.csv")
    d = runs[runs.lot == "04/12"].reset_index(drop=True)
    ab = ablation_m4(d)
    ab.to_csv(DOSSIER / "ablation_m4.csv", index=False)
    ap = ablation_appariement(d)
    ap.to_csv(DOSSIER / "ablation_appariement.csv", index=False)
    er = erreurs_m4(d)
    er.to_csv(DOSSIER / "erreurs_m4.csv", index=False)
    valeurs_brutes(runs).to_csv(DOSSIER / "valeurs_brutes_reference.csv", index=False)
    pd.set_option("display.width", 200)
    print(ab.pivot(index="variante", columns="sequence_test", values="mape").round(1))
    print(ap.round(2).to_string(index=False))
    print(er.head(10).round(2).to_string(index=False))
    print("cellules |erreur| > 5 % :", int((er.erreur_pct.abs() > 5).sum()), "sur", len(er))


if __name__ == "__main__":
    main()
