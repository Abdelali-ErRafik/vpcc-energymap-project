#!/usr/bin/env python3
"""Modèle de coût de l'encodeur V-PCC, validé sur une séquence tenue à l'écart.

    python analysis/article_modele_cout.py

Protocole fixé AVANT les calculs : docs/article/PROTOCOLE_MODELE_COUT.md.

Données : lot du 04/12 (480 encodages, 4 séquences, 3 répétitions). Validation : leave-one-sequence-
out (4 plis), groupée par séquence. Contrôle externe : variations RELATIVES du lot du 15/11 (les
joules ne se comparent pas d'un lot à l'autre).

Modèles :
  M0 naïf       : moyenne des séquences d'apprentissage pour la même configuration.
  M1 linéaire   : une régression linéaire par cible sur (N, k, itérations, QP géo, QP attr).
  M2 structuré  : une régression par étape, avec la forme que dicte le code de TMC2 :
                  génération des patches ~ N, N·k, N·itérations (boucles sur les points) ;
                  encodages vidéo ~ QP, QP² (taille d'image fixe : 1280 x 1280 ou 1344) ;
                  autres étapes ~ N. L'encodeur est la somme des étapes prédites.
  M3 non linéaire : gradient boosting sur les mêmes variables que M1.

Sorties : results/article/modele_*.csv (lues par analysis/article_figures.py et l'article).
"""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression

warnings.filterwarnings("ignore", category=RuntimeWarning)
RACINE = Path(__file__).resolve().parents[1]
DOSSIER = RACINE / "results" / "article"

SEQS = ["longdress", "loot", "redandblack", "soldier"]
X_BRUT = ["n_points", "nnNormalEstimation", "iterationCountRefineSegmentation", "geometryQP", "attributeQP"]
GRANDES = ["E_patch_generation", "E_geometry_video_encoding_d0", "E_attribute_video_encoding_t0",
           "E_attribute_video_generation"]
PETITES = ["E_geometry_video_generation", "E_occupancy_video_encoding", "E_point_cloud_reconstruction"]
ENC7 = GRANDES + PETITES            # la somme de ces 7 colonnes = E_enc_j (vérifié plus bas)


def variables_m2(d, cible):
    """Variables de la forme physique, propres à chaque étape."""
    n = d.n_points / 1e6
    if cible == "E_patch_generation":
        return np.column_stack([n, n * d.nnNormalEstimation, n * d.iterationCountRefineSegmentation])
    if cible == "E_geometry_video_encoding_d0":
        return np.column_stack([d.geometryQP, d.geometryQP ** 2])
    if cible == "E_attribute_video_encoding_t0":
        return np.column_stack([d.attributeQP, d.attributeQP ** 2])
    return np.column_stack([n])


def predire(modele, train, test, cible):
    if modele == "M0":
        cle = ["parameter", "parameter_value"]
        moy = train.groupby(cle)[cible].mean()
        return test.set_index(cle).index.map(moy).to_numpy(float)
    if modele == "M1":
        m = LinearRegression().fit(train[X_BRUT], train[cible])
        return m.predict(test[X_BRUT])
    if modele == "M3":
        m = GradientBoostingRegressor(n_estimators=300, max_depth=3, learning_rate=0.05,
                                      subsample=0.8, random_state=0)
        m.fit(train[X_BRUT], train[cible])
        return m.predict(test[X_BRUT])
    if modele == "M2":
        if cible == "E_enc_j":
            return sum(predire("M2", train, test, c) for c in ENC7)
        m = LinearRegression().fit(variables_m2(train, cible), train[cible])
        return m.predict(variables_m2(test, cible))
    if modele == "M4":
        # Post hoc (voir le protocole) : calibration sur les encodages de la séquence testée à la configuration
        # de référence dans le bloc 1 (quatre encodages dans les données), puis variations relatives apprises
        # sur les autres séquences.
        cle = ["parameter", "parameter_value"]
        rel = []
        for _, g in train.groupby("sequence"):
            ref = g[g.is_reference == 1][cible].mean()
            rel.append(g.groupby(cle)[cible].mean() / ref)
        facteur = pd.concat(rel, axis=1).mean(axis=1)
        calib = test[(test.is_reference == 1) & (test.block_id == 1)][cible].mean()
        return calib * test.set_index(cle).index.map(facteur).to_numpy(float)
    raise ValueError(modele)


def erreurs(y, p):
    rel = np.abs(p - y) / y
    return dict(mape=100 * rel.mean(), rmse_j=float(np.sqrt(np.mean((p - y) ** 2))),
                biais_pct=100 * np.mean((p - y) / y), n=len(y))


def loso(d):
    lignes, preds = [], []
    for test_seq in SEQS:
        train, test = d[d.sequence != test_seq], d[d.sequence == test_seq]
        evalue = ~((test.is_reference == 1) & (test.block_id == 1)).to_numpy()   # hors calibration de M4
        for cible in ["E_enc_j", "T_enc_s"] + GRANDES:
            for modele in ["M0", "M1", "M2", "M3", "M4"]:
                if modele == "M2" and cible == "T_enc_s":
                    continue
                p = predire(modele, train, test, cible)
                lignes.append(dict(modele=modele, cible=cible, sequence_test=test_seq,
                                   **erreurs(test[cible].to_numpy()[evalue], p[evalue])))
                if cible == "E_enc_j":
                    preds.append(pd.DataFrame(dict(modele=modele, sequence=test_seq, run_id=test.run_id,
                                                   parameter=test.parameter, parameter_value=test.parameter_value,
                                                   calibration=~evalue,
                                                   mesure=test[cible].to_numpy(), prediction=p)))
    return pd.DataFrame(lignes), pd.concat(preds, ignore_index=True)


def classement(d):
    """Le classement des étapes est-il le même dans chaque pli, mesuré et prédit (M2) ?"""
    out = []
    for test_seq in SEQS:
        train, test = d[d.sequence != test_seq], d[d.sequence == test_seq]
        mes = {c: test[c].mean() for c in GRANDES}
        pre = {c: predire("M2", train, test, c).mean() for c in GRANDES}
        out.append(dict(sequence_test=test_seq,
                        ordre_mesure=" > ".join(sorted(mes, key=mes.get, reverse=True)),
                        ordre_predit=" > ".join(sorted(pre, key=pre.get, reverse=True))))
    t = pd.DataFrame(out)
    t["identique"] = t.ordre_mesure == t.ordre_predit
    return t


def puissance(d):
    """E = a + P·T par étape (tous les encodages du lot) : P = puissance moyenne, R² de la relation."""
    out = []
    for st in [c[2:] for c in ENC7] + ["enc", "run"]:
        e = d[f"E_{st}_j"] if st in ("enc", "run") else d[f"E_{st}"]
        t = d[f"T_{st}_s"] if st in ("enc", "run") else d[f"T_{st}"]
        fit = stats.linregress(t, e)
        out.append(dict(etape=st, puissance_moy_w=float((e / t).mean()), puissance_ic95=float(
            stats.t.ppf(0.975, len(e) - 1) * (e / t).std(ddof=1) / np.sqrt(len(e))),
            pente_w=fit.slope, ordonnee_j=fit.intercept, r2=fit.rvalue ** 2,
            energie_moy_j=float(e.mean()), temps_moy_s=float(t.mean())))
    return pd.DataFrame(out)


def sensibilite(d):
    """Étendue de l'effet de chaque paramètre sur l'énergie de l'encodeur (balayage un à un), en %
    de la référence de la séquence : c'est l'« importance des facteurs » directement mesurée."""
    out = []
    for q in SEQS:
        g = d[d.sequence == q]
        ref = g[g.is_reference == 1].E_enc_j.mean()
        for p, gp in g.groupby("parameter"):
            m = gp.groupby("parameter_value").E_enc_j.mean()
            out.append(dict(sequence=q, parametre=p, min_pct=100 * (m.min() / ref - 1),
                            max_pct=100 * (m.max() / ref - 1), etendue_pct=100 * (m.max() - m.min()) / ref,
                            valeur_min=m.idxmin(), valeur_max=m.idxmax()))
    return pd.DataFrame(out)


def importance_permutation(d, repetitions=30):
    """Importance par permutation de M3, mesurée sur la séquence tenue à l'écart (jamais sur
    l'apprentissage), moyennée sur les 4 plis."""
    rng = np.random.default_rng(0)
    out = []
    for test_seq in SEQS:
        train, test = d[d.sequence != test_seq], d[d.sequence == test_seq]
        m = GradientBoostingRegressor(n_estimators=300, max_depth=3, learning_rate=0.05,
                                      subsample=0.8, random_state=0).fit(train[X_BRUT], train.E_enc_j)
        base = erreurs(test.E_enc_j.to_numpy(), m.predict(test[X_BRUT]))["mape"]
        for v in X_BRUT:
            hausses = []
            for _ in range(repetitions):
                x = test[X_BRUT].copy()
                x[v] = rng.permutation(x[v].to_numpy())
                hausses.append(erreurs(test.E_enc_j.to_numpy(), m.predict(x))["mape"] - base)
            out.append(dict(sequence_test=test_seq, variable=v, hausse_mape=float(np.mean(hausses))))
    return pd.DataFrame(out)


def relatif_15_11(d, ancien):
    """Le modèle appris sur TOUT le lot du 04/12 prédit-il les variations relatives du 15/11 ?
    Variation = énergie de la configuration / énergie de la référence de la même séquence - 1."""
    out = []
    for modele in ["M1", "M2", "M3"]:
        p = predire(modele, d, ancien, "E_enc_j")
        a = ancien.assign(pred=p)
        for (q, par, val), g in a.groupby(["sequence", "parameter", "parameter_value"]):
            ref = a[(a.sequence == q) & (a.parameter == par) & (a.is_reference == 1)]
            out.append(dict(modele=modele, sequence=q, parametre=par, valeur=val,
                            mesure_pct=100 * (g.E_enc_j.mean() / ref.E_enc_j.mean() - 1),
                            predit_pct=100 * (g.pred.mean() / ref.pred.mean() - 1)))
    t = pd.DataFrame(out)
    return t[t.valeur != t.merge(ancien.groupby(["sequence", "parameter"]).apply(
        lambda g: g[g.is_reference == 1].parameter_value.iloc[0], include_groups=False).rename("ref").reset_index(),
        left_on=["sequence", "parametre"], right_on=["sequence", "parameter"]).ref.values]


def main():
    runs = pd.read_csv(DOSSIER / "runs.csv")
    d = runs[runs.lot == "04/12"].reset_index(drop=True)
    ancien = runs[runs.lot == "15/11"].reset_index(drop=True)
    ecart = (d[ENC7].sum(axis=1) - d.E_enc_j).abs().max()
    assert ecart < 1e-6, f"la somme des 7 étapes ne redonne pas l'énergie de l'encodeur ({ecart})"

    res, preds = loso(d)
    res.to_csv(DOSSIER / "modele_loso.csv", index=False)
    preds.to_csv(DOSSIER / "modele_predictions.csv", index=False)
    classement(d).to_csv(DOSSIER / "modele_classement.csv", index=False)
    puissance(d).to_csv(DOSSIER / "modele_puissance.csv", index=False)
    sensibilite(d).to_csv(DOSSIER / "modele_sensibilite.csv", index=False)
    importance_permutation(d).to_csv(DOSSIER / "modele_importance.csv", index=False)
    relatif_15_11(d, ancien).to_csv(DOSSIER / "modele_relatif_15_11.csv", index=False)

    pd.set_option("display.width", 200)
    print("MAPE (%) sur la séquence tenue à l'écart, énergie de l'encodeur :")
    print(res[res.cible == "E_enc_j"].pivot(index="sequence_test", columns="modele", values="mape").round(1))
    print("\nMAPE (%) temps de l'encodeur :")
    print(res[res.cible == "T_enc_s"].pivot(index="sequence_test", columns="modele", values="mape").round(1))
    print("\nMAPE (%) moyenne des 4 plis, par étape :")
    print(res.pivot_table(index="cible", columns="modele", values="mape").round(1))
    print("\n", classement(d).to_string())


if __name__ == "__main__":
    main()
