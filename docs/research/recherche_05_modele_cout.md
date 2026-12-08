All numbers verified. The design is feasible (6-16h, runnable overnight), and I have measured power curves for every statistical claim. Here is the report.

---

# S1 — V-PCC EnergyMap: Statistical & Modeling Methodology

**Scope note on the platform.** No `nvidia-smi`, no RAPL via Linux `powercap`. On Windows 11 + Tiger Lake your only credible energy sources are (a) Intel Power Gadget / `pcm` style package-energy via the MSR driver, (b) `powercfg /batteryreport` + ETW `energy-estimation-engine`, or (c) battery discharge delta via `Win32_Battery.RemainingCapacity` while on DC power. **Pick (a) if the MSR driver installs; otherwise declare the perimeter as whole-machine-on-battery and say so.** Every claim below is designed to survive the weaker instrument. All simulation code backing the numbers is in `C:\Users\abdel\AppData\Local\Temp\claude\c--Users-abdel-OneDrive-Desktop-Master-S3-2--Traitement-De-Donn-es-Multim-dia-Avanc--Project\d4d0139b-2b98-4728-8394-733b87db62c2\scratchpad\` (`simcheck.py`, `sim2.py`, `sim3.py`, `sim4.py`, `sim5.py`).

I ran Monte-Carlo simulations to check the standard advice before recommending it. **Three recommendations below contradict the methodology implied by the task brief.** They are flagged ⚠ and justified with measured numbers.

## 1. Experimental design

**Factor/level choice.** Drop the pretense of a clean factorial over content: content is not a manipulable factor, it is a **block**. Treat it as such.

| Factor | Type | Levels | Rationale |
|---|---|---|---|
| Sequence | block (not factor) | 4 train + 1 held-out | Cannot be randomized or crossed; enters as fixed effect / block |
| `geometryQP` | fixed, 2 levels | e.g. 28, 40 | Spans useful rate range; 2 levels suffice for screening |
| `occupancyPrecision` | fixed, 2 levels | 2, 4 | Known to drive occupancy-map and patch cost |
| `threads` | fixed, 3 levels | 1, 4, 8 | 1 = serial reference, 4 = physical cores, 8 = SMT. Non-linear by construction, so 3 levels are required |

**Recommended design: full factorial per sequence, not fractional.** 2×2×3 = 12 configs × 4 train sequences = 48 configs. With 5 repetitions: **240 runs**.

Measured wall-clock (`sim5.py`): at 90 s/run → **6.0 h**; at 240 s/run → **16.0 h**. Both fit in one or two overnight batches. A half-fraction saves only 3h→8h and costs you every interaction term.

⚠ **Do not use a fractional factorial here.** Fractional designs exist to economize when factors are many (≥5) and runs are expensive. You have 3 factors and runs cost minutes. A 2^(3-1) half-fraction aliases main effects with two-factor interactions — and `threads × QP` interaction is *precisely* a likely scientific finding (parallel speedup depends on block/patch count, which depends on QP). Aliasing away your most interesting effect to save 5 hours of unattended overnight compute is a bad trade. Full factorial on 3 factors is only 12 cells; take it.

⚠ **Do not use one-factor-at-a-time (OFAT).** OFAT cannot estimate interactions at all and is strictly dominated by the full factorial at this size. Mention in the paper that you rejected it, and why — that is a methodology point in your favor.

**Per-stage decomposition is free.** Each run instruments all four modules (voxelisation, patch generation, packing, atlas encoding), so one run yields 4 stage observations. You get 240 runs → 960 stage-level measurements. State this explicitly: the stage dimension is *within-run*, which makes stage comparisons **paired** (see §2).

**Pilot first.** Before the 240-run batch, run a 1-day pilot: 1 sequence × 12 configs × 3 reps = 36 runs. Purpose: (i) measure actual per-run duration to fix the budget, (ii) measure σ of each stage to confirm the repetition count, (iii) verify the shortest stage is resolvable at all (fallback trigger, §6).

## 2. Repetitions, randomization, and confidence intervals

### Repetitions: 5 minimum, 7 preferred

Justification from coverage simulation under right-skewed runtimes (lognormal σ=0.08 + 8% throttle outliers at ×1.35), `simcheck.py` / `sim2.py`:

| n | t-interval coverage | width (% of mean) |
|---|---|---|
| 3 | 0.936 | 47.6% |
| 5 | 0.925 | 26.4% |
| 7 | 0.915 | 20.3% |
| 10 | 0.915 | 16.4% |
| 20 | 0.922 | 11.0% |

n=3 gives nominal coverage but a ±24% interval — useless for ranking bottlenecks. n=5 halves the width; n=7 gets you to ~20%. Beyond n=10 returns diminish (width falls as 1/√n). **Use 5 for the main grid, and 7–10 for the specific configurations you make headline claims about.**

### ⚠ Use the t-interval, NOT the percentile bootstrap

The brief asks "bootstrap vs t-interval" and the instinct for skewed data is bootstrap. **The simulation says that is wrong at your sample size.** Measured 95% CI coverage:

| scenario | n | t | percentile boot | BCa |
|---|---|---|---|---|
| mild skew | 5 | **0.941** | 0.811 | 0.798 |
| moderate | 5 | **0.927** | 0.781 | 0.777 |
| moderate | 10 | **0.922** | 0.870 | 0.860 |
| heavy throttle tail | 10 | **0.852** | 0.814 | 0.811 |

The percentile bootstrap **undercovers severely** (0.78 actual vs 0.95 nominal at n=5) because it cannot see distribution mass beyond the observed sample range; its intervals are narrower but *wrong*. BCa does not rescue it at this n. The t-interval is mildly conservative — exactly the failure direction you want in a paper.

**Recommendation:** report `mean ± t₀.₉₇₅,ₙ₋₁ · s/√n` as the primary interval. Use the bootstrap only for statistics with no closed-form SE (e.g. CI on a *ratio* of stage shares, or on R²), and when you do, say n is small and the interval is anti-conservative. Also report the **median and full raw values** (Annex C requires raw values anyway) — with n=5 you can simply print all five numbers, which is the most honest possible presentation.

### ⚠ Randomized order is not a formality — it is the difference between a valid and an invalid paper

This is your strongest methodology result. Simulating a 25% thermal slowdown across a session with **no true effect** between configs A and B (`sim3.py`):

| n per config | blocked order (all A, then all B) | interleaved/randomized |
|---|---|---|
| 5 | **FP = 0.502** | 0.013 |
| 10 | **FP = 0.842** | 0.016 |
| 15 | **FP = 0.954** | 0.012 |

Run all of config A then all of config B on a 15 W throttling laptop and you have an **84% chance of "discovering" a significant difference that does not exist** at n=10. The error rate *increases* with more data, which is the signature of bias rather than noise. Randomization restores the nominal 5% (measured 1.3%).

Put this table in the paper. It converts "we randomized because Annex C said to" into "we randomized because the alternative has a measured 84% false-positive rate on this hardware."

**Implementation:** generate the full run list (config × rep), shuffle with a **recorded seed**, execute in that order, log `run_index` and wall-clock timestamp for every run. One shuffle over the whole batch — not shuffled within config.

**Also: use paired/blocked analysis where possible.** Same simulation, detecting a true 3% effect under drift: paired test on log-ratio has power 0.115 at n=10 vs 0.030 unpaired. Both are low — a 3% effect is near-undetectable at this n, which is itself worth stating — but pairing gives ~4× the power. For stage-vs-stage comparisons (within-run), always pair.

### Drift detection (mandatory diagnostic)

Three checks, all on the randomized batch:

1. **Plot metric vs `run_index`**, overlay LOWESS. This is a required figure in your reproducibility section.
2. **Spearman rank correlation** of residuals vs `run_index`: `scipy.stats.spearmanr`. Non-parametric, no linearity assumption. Report ρ and p.
3. **Mann–Kendall trend test** on residuals, or equivalently regress residual on `run_index` and t-test the slope.

If drift is detected: include `run_index` (or a measured temperature/frequency covariate) as a nuisance regressor in the model, and report effects *adjusted* for it. Add a fixed cooldown (e.g. 60 s idle) between runs and log idle power during it — that cooldown idle measurement is also your idle-energy baseline for Annex C.

**Log per run:** CPU package temperature, achieved frequency (`Get-Counter '\Processor Information(_Total)\% Processor Performance'`), AC/DC state, and battery %. Fix the Windows power plan, disable turbo-variability sources you can (Lenovo Vantage thermal mode), and keep the machine on AC at a fixed charge level if measuring package energy — or on DC if measuring battery delta. **Never mix.**

## 3. The cost model

### Model forms

Fit three, in increasing complexity, and report all three (the comparison *is* the contribution):

**M0 — naive baseline (required by Annex C "baseline naïve"):**
```
E_stage = mean(E_stage)          # content-independent constant
```
Any model that cannot beat this is not a model. Report its MAPE.

**M1 — linear in content:**
```
E_stage = β₀ + β₁·N_points + β₂·N_patches + β₃·threads⁻¹ + ε
```

**M2 — log-log power law (strong baseline, and the physically motivated one):**
```
log E_stage = α + γ₁·log N_points + γ₂·log N_patches + γ₃·log(resolution) + ε
```
γ are **scaling exponents** with direct interpretation: γ₁≈1 means linear in point count (streaming/scan-bound), γ₁≈2 means pairwise/neighborhood-bound, γ₁≈1.33 suggests surface-vs-volume effects. This is the form most likely to both fit well and *mean* something — V-PCC stages are dominated by per-point and per-patch loops, which are power laws by construction. It also stabilizes the right-skewed residuals (multiplicative noise → additive in log space), which fixes the heteroscedasticity that would otherwise break M1's standard errors.

**M3 — non-linear alternative:** gradient boosting (`HistGradientBoostingRegressor`) or random forest.

⚠ **Be realistic about M3.** With 4 training sequences you have **4 distinct content points**. A tree ensemble cannot learn a content law from 4 values of `N_points` — it will interpolate within the 4 observed levels and fail flat on the held-out sequence. Fit it, report that it loses to M2 on LOSO, and present that as a finding: *at this sample size the non-linear model's extra capacity buys nothing and costs generalization.* That is a legitimate, publishable negative result and directly satisfies the brief's "simple linear vs non-linear" comparison. Use M3's **within-sequence** performance (where parameters vary and n is larger) to show it is not broken — just over-parameterized for the content dimension.

Better use of M3: apply it to the *parameter* dimension (QP × occPrec × threads), where you have 12 real cells per sequence and genuine interactions/non-monotonicity. There it may legitimately win.

### Multicollinearity — this is worse than the brief suggests, and the fix is structural

**Critical finding** (`sim4.py`, using real 8i/MPEG sequence figures: longdress, loot, redandblack, soldier, basketball):

```
logD = logN - 2·logR     (residual: 8.3e-16)
VIF(logN, logR, logD) = [inf, inf, inf]
```

Density is not merely *correlated* with point count and resolution — if you define density as `N_points / resolution²` (the natural surface-density proxy), it is an **exact linear combination** of the other two in log space. The design matrix is **singular**. OLS will either fail or silently return an arbitrary member of a solution family, and `statsmodels` will report nonsense SEs on whichever coefficients survive.

This is a *definitional* problem, not a statistical one, and no amount of VIF-pruning or ridge regularization fixes the interpretation. **You must choose 2 of the 3 and say so.** Recommended: keep `log N_points` and `log resolution`, drop density (or report density only as a descriptive content statistic, never as a regressor alongside both others).

Even after dropping one, collinearity remains serious: **VIF(logN, logR) = 13.3**, above the conventional threshold of 10, because 4 of 5 standard sequences share resolution 1024 (corr(logN, logR) = 0.962). Consequences and mitigations:

- **Center and scale** all predictors (z-score, or center on log-mean). Removes the spurious intercept/slope correlation and makes coefficients comparable.
- **Report that you cannot separate N and resolution**, and be explicit that the coefficient on either is not individually identified. State it as a threat to internal validity.
- **Fix it by design where you can:** deliberately *subsample* sequences to break the correlation. Voxel-downsample each sequence to e.g. 25%/50%/100% of its points at fixed resolution, and/or re-voxelize at 512/1024 at fixed point count. This is cheap, fully under your control, and **decorrelates N from resolution by construction** — turning an un-identified observational model into a designed one. **This is the single highest-value methodological improvement available to you.** Do it.
- Prefer **ridge** over OLS only if you must keep collinear predictors; report that coefficients are then biased and not interpretable individually.

### Feature importance (required figure: "importance des facteurs")

Report **three** views; agreement across them is the defensibility argument:

1. **Standardized coefficients** (z-scored predictors) from M2, with 95% CI from **heteroscedasticity-robust SE (HC3)**. In log-log form these *are* the scaling exponents — most interpretable.
2. **ANOVA variance decomposition** — partial η² or Type-II sums of squares from the factorial part (QP, occPrec, threads, and their interactions). This is the right tool for the *designed* factors, since the design is balanced and orthogonal, so the decomposition is unambiguous. Use `statsmodels.stats.anova.anova_lm(..., typ=2)`.
3. **Permutation importance** on the held-out sequence (`sklearn.inspection.permutation_importance`, `n_repeats=30`), for M3.

⚠ Do **not** report tree-based `feature_importances_` (Gini/impurity) — it is biased toward high-cardinality continuous features and is known-unreliable; permutation importance on held-out data is the defensible replacement. Say this in the paper.

Caveat to state: under VIF=13.3, permutation importance *splits* credit arbitrarily between collinear predictors and can show both as unimportant. This is another reason to do the decorrelating subsample above.

## 4. Validation with n≈5 sequences

### Use Leave-One-Sequence-Out CV *and* the held-out sequence — they answer different questions

- **LOSO-CV over the 4 training sequences** = model selection (choose M1 vs M2 vs M3, choose predictors). 4 folds.
- **The 5th held-out sequence** = a single, never-touched confirmatory estimate. Touch it **once**, at the end, after all choices are frozen. The brief and Annex B both require it; Annex C's "aucun réglage sur le test" makes this binding.

Grouping must be **by sequence**, never by run — repetitions of the same sequence in train and test leak content identity and will produce fraudulently low error. Use `sklearn.model_selection.LeaveOneGroupOut` with `groups = sequence_id`. State this explicitly; random k-fold over 960 rows is the single most likely way for this project to produce a wrong answer.

### The CV estimate itself is unstable — report it as an interval

Simulated LOSO-MAPE at n=5 with a true power law and realistic noise (`sim4.py`):

```
LOSO MAPE: mean 11.6%, sd 6.6%, 95% range [3.0%, 28.3%]
```

The point estimate of your validation error has a **±10-point** spread. **Never report "MAPE = 11.6%" as a number.** Report the per-fold errors individually (4 numbers — just print them) plus the range. With 4 folds, a table of 4 rows is more honest and more informative than any summary statistic.

### Error metric

Use **MAPE as primary**, because energy spans orders of magnitude across stages and sequences, relative error is what a cost model is *for* (predicting the cost of an unseen sequence), and it is scale-free across stages.

Report **RMSE in joules alongside** it — Annex B's checklist explicitly forbids a relative figure without the absolute value and variability. Also report **per-stage MAPE**, since a model can be excellent on the dominant stage and hopeless on a short one, and the aggregate hides this.

Avoid R² as a headline: with 4 content points it is near-meaningless and trivially inflated.

### What counts as "reasonably validated" for a student paper

Define the bar *before* seeing the test sequence, and write it in the protocol section:

- M2 beats the naive M0 baseline on **every** LOSO fold (direction consistency matters more than magnitude at n=4).
- Held-out MAPE **< 25%** for the stages that dominate energy, with the per-fold spread reported.
- Scaling exponents γ have the **physically expected sign** and plausible magnitude (γ₁ ∈ [0.5, 2]).
- Bottleneck **ranking** (which is the actual deliverable) is **stable** across all folds and all repetitions. A model that mispredicts magnitude by 30% but ranks stages correctly every time has achieved the project's stated goal.

Rank stability is the honest success criterion here, not predictive accuracy. Make that argument explicitly.

### Threat-to-validity text (use close to verbatim)

> Our content model is estimated from four sequences. The effective sample size for content-dependent effects is therefore n=4, not the 240 executed runs: repetitions reduce measurement noise but add no information about content variation. Consequently (i) confidence intervals on content coefficients are wide and the LOSO error estimate has itself a simulated 95% range of roughly ±10 percentage points at this sample size; (ii) `log N_points` and `log resolution` are collinear (VIF 13.3; corr 0.96) because four of five sequences share a 1024³ grid, so their coefficients are not individually identified; (iii) density is an exact log-linear combination of the other two under the standard definition and was therefore excluded as a regressor rather than retained. We report the bottleneck ranking, which is stable across folds, as our primary result, and the numerical cost model as indicative. No claim is made that the exponents transfer to other codecs, other implementations, or non-Tiger-Lake hardware.

## 5. The energy/time relationship

**Expect E ≈ P̄·T with P̄ roughly constant.** On a 15 W TDP part running a mostly-CPU-bound pipeline, the package sits near its sustained power limit whenever it is busy. This is the most likely headline finding. Treat it as a result to be *established*, not a disappointment.

### How to test it, concretely

**Step 1 — regress E on T per stage and test the intercept.** Fit `E = a + b·T`. Two physically distinct questions:
- `b` = average power (W) for that stage.
- `a` ≠ 0 ⟹ a fixed per-invocation energy overhead (process/thread setup, I/O, cache warm-up) that is *not* proportional to time.

Measured detectability of the intercept (`sim5.py`, n=30, 5% noise, true power 12 W):

| true offset | detected at p<0.05 | estimate |
|---|---|---|
| 0 J | 0.009 ✓ (correct Type-I) | −0.00 J |
| 5 J | 0.374 | 5.03 J |
| 20 J | 1.000 | 20.10 J |

So a ~20 J fixed overhead is reliably detectable; a 5 J one is not at n=30. Report the intercept with its CI either way, and say what you could and could not resolve.

**Step 2 — compare per-stage average power P̄ = E/T across stages.** This is the test that distinguishes "stages differ only in duration" from "stages differ in intensity." Measured power to detect a difference in P̄ (`sim5.py`):

| n | 9 W vs 14 W | 11 vs 12 W | 11.5 vs 12 W |
|---|---|---|---|
| 5 | 1.000 | 0.540 | 0.168 |
| 8 | 1.000 | 0.776 | 0.264 |
| 10 | 1.000 | 0.854 | 0.331 |

A **large** intensity difference (memory-bound voxelisation ~9 W vs compute-bound atlas encoding ~14 W) is detected with certainty even at n=5. A 1 W difference needs n≈10. A 0.5 W difference is out of reach — **state that as your resolution limit**, not as "no difference."

Because stages are measured within the same run, use a **paired** test on per-run P̄ differences (`scipy.stats.ttest_rel` or Wilcoxon signed-rank), which is strictly more powerful than the unpaired figures above.

**Step 3 — report R² of E on T.** If R² > 0.98 and stage-level P̄ values overlap within CI, you have established constant power.

### Why this is a scientifically interesting result, not a failure

Write the finding as a **reduction**:

> On this platform, per-stage energy is predicted by per-stage time to within X%, because the package operates at a thermally-pinned near-constant average power. The energy cost model therefore *reduces* to a timing model, with a single measured platform constant P̄ = ... W (95% CI ...).

Why this is a genuine contribution:

1. **It is practically valuable.** If it holds, practitioners can profile with a timer — no MSR driver, no root, no power meter — and get energy estimates. That is a *portable cost table*, which is the stated project extension. The reduction makes the result *more* usable, not less.
2. **It is a falsifiable claim with a measured scope.** It is a property of this 15 W thermally-limited platform, and you can predict where it breaks: on a 45 W desktop part with headroom, or on GPU-offloaded stages, power varies and the reduction should fail. That is a concrete, testable prediction — exactly what Annex A §12 asks for as "prochaine étape."
3. **The interesting result is any stage that violates it.** A stage with distinctly lower P̄ is memory-bandwidth-bound and *idling the CPU* — which is precisely the information an optimizer needs, and it is invisible to a pure timing profile. Searching for violations is the scientific content; finding few is a clean answer.
4. **It makes the energy-vs-time distinction an empirical finding rather than an assumption.** Most papers in this space assume one or the other. You measured it.

Required framing discipline (Annex B, "Interprétation"): separate **observation** (E and T are proportional, R²=...), **inference** (the package is power-limited during these stages), and **speculation** (this likely generalizes to other low-TDP mobile parts). Do not let the third sentence borrow the confidence of the first.

## 6. Negative results to prepare for

Pre-commit to reporting these. Annex B penalizes "supprimer les expériences défavorables"; pre-registering them protects you.

1. **A stage too short to resolve.** Packing may be ~10 ms against a sampling interval of 50–100 ms. Report the measured instrument resolution, the stage duration, and invoke the brief's own fallback: **group stages to a measurable granularity and document the grouping.** Quantify the floor (e.g. "stages below 200 ms cannot be separated from sampling jitter at 10 Hz"). Consider amortizing instead: run the stage N times in a loop and divide, stating the cache-warming caveat.
2. **No significant difference between parameter configurations.** Likely for `occupancyPrecision` and for 4 vs 8 threads (SMT on 4 physical cores rarely helps compute-bound code). Report as an equivalence statement with the CI: "the difference is within ±X%; we can exclude effects larger than X% but cannot exclude smaller ones." **Never write "no difference" for "not significant."**
3. **M3 does not generalize to the held-out sequence.** Expected (§3). Report alongside M2 and M0 as evidence about sample size, not about non-linearity per se.
4. **Energy adds nothing over time** (§5). Reframed as a reduction, with the platform constant.
5. **The N-vs-resolution coefficients are not separately identifiable** (§3) — report the VIF and the exclusion of density as a definitional finding.
6. **Thermal drift detected and not fully removable.** If the Spearman test on residuals is significant even after cooldowns, report the magnitude and the adjustment, and flag it as a limit of consumer laptop measurement.
7. **SMT (8 threads) is slower or less efficient than 4.** Common and counterintuitive; a nice result if you find it. Report energy-per-run, not just time.

## 7. Python tooling

`statsmodels` is **not installed** (verified: pandas 3.0.3, numpy 2.4.6, scipy 1.17.1, sklearn 1.9.0, matplotlib 3.10.9 are present). Install it — you need HC3 robust SEs and `anova_lm`:

```bash
python -m pip install statsmodels
```

### Data schema (one row per run × stage — tidy, long)

```
run_id, run_index, timestamp, seed, git_commit,
sequence, n_points, resolution, density, n_patches,
geom_qp, occ_precision, threads,
stage, time_s, energy_j, avg_power_w,
cpu_temp_c, cpu_freq_pct, power_source, idle_power_w
```
Keep raw per-run rows forever (Annex C). Derive all summaries from this one file so figures regenerate from a single script.

### Randomized run list with recorded seed

```python
import itertools, json, numpy as np, pandas as pd

SEED = 20261006
rng = np.random.default_rng(SEED)
grid = list(itertools.product(SEQS, [28, 40], [2, 4], [1, 4, 8], range(5)))
order = rng.permutation(len(grid))
plan = pd.DataFrame([grid[i] for i in order],
                    columns=["sequence","geom_qp","occ_precision","threads","rep"])
plan["run_index"] = range(len(plan))
plan.to_csv("run_plan.csv", index=False)
json.dump({"seed": SEED, "n_runs": len(plan)}, open("run_plan_meta.json","w"))
```

### t-interval (primary) and bootstrap (secondary)

```python
from scipy import stats
import numpy as np

def t_ci(x, conf=0.95):
    x = np.asarray(x, float); n = len(x)
    h = stats.t.ppf(1-(1-conf)/2, n-1) * x.std(ddof=1)/np.sqrt(n)
    return x.mean(), x.mean()-h, x.mean()+h

def boot_ci(x, stat=np.mean, B=10000, seed=0):
    # secondary only: anti-conservative at small n (see sim2.py)
    rng = np.random.default_rng(seed); x = np.asarray(x, float); n = len(x)
    bs = stat(x[rng.integers(0, n, (B, n))], axis=1)
    return np.percentile(bs, [2.5, 97.5])
```

### OLS with robust SE + VIF

```python
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.anova import anova_lm

d = df.query("stage=='atlas_encoding'").assign(
        lE=np.log(df.energy_j), lN=np.log(df.n_points),
        lR=np.log(df.resolution), lP=np.log(df.n_patches))

m2 = smf.ols("lE ~ lN + lR + lP + C(threads)", data=d).fit(cov_type="HC3")
print(m2.summary())            # HC3 = heteroscedasticity-robust

X = d[["lN","lR","lP"]].assign(const=1.0)
print([variance_inflation_factor(X.values, i) for i in range(X.shape[1]-1)])

# ANOVA variance decomposition on the designed factors (balanced -> Type II ok)
mf = smf.ols("np.log(energy_j) ~ C(geom_qp)*C(occ_precision)*C(threads)",
             data=d).fit()
tbl = anova_lm(mf, typ=2)
tbl["eta_sq_partial"] = tbl.sum_sq / (tbl.sum_sq + tbl.sum_sq.iloc[-1])
print(tbl)
```

For repeated measures across sequences, a mixed model with sequence as random intercept is the textbook choice — but with 4 sequences the variance component is unestimable. **Use sequence as a fixed effect / block instead** (`+ C(sequence)`) and say why.

### Leave-one-sequence-out CV + permutation importance

```python
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

logo = LeaveOneGroupOut()
groups = d.sequence.values                  # group by SEQUENCE, never by run
Xd, yd = d[["lN","lR","lP","threads"]].values, d.lE.values

for name, mdl in [("M2 loglog", make_pipeline(StandardScaler(), LinearRegression())),
                  ("M3 gbm",    HistGradientBoostingRegressor(max_iter=300))]:
    pred = cross_val_predict(mdl, Xd, yd, groups=groups, cv=logo)
    mape = np.abs(np.expm1(pred - yd)).mean()*100
    print(name, "LOSO MAPE %.1f%%" % mape)
    # and ALWAYS print the per-fold errors, not just the mean:
    for (_, te), s in zip(logo.split(Xd, yd, groups), np.unique(groups)):
        print("   fold", s, "%.1f%%" % (np.abs(np.expm1(pred[te]-yd[te])).mean()*100))

r = permutation_importance(fitted_m3, X_heldout, y_heldout,
                           n_repeats=30, random_state=0)
```

### Drift diagnostics

```python
from scipy.stats import spearmanr
rho, p = spearmanr(d.run_index, m2.resid)
print(f"drift: rho={rho:.3f} p={p:.4f}")      # report in reproducibility section
```

### Required figures

Load the `dataviz` skill before writing the plotting code. Five figures:

1. **Stacked energy decomposition per module** — one bar per sequence (or per config), segments = 4 stages, in joules; annotate % share. Add error bars on total.
2. **Time per module** — same layout in seconds, so energy-vs-time structure is visually comparable. Place adjacent to Fig. 1.
3. **Factor importance** — grouped horizontal bars: standardized coefficients (±95% HC3 CI), partial η², permutation importance, side by side.
4. **Prediction error on held-out sequence** — predicted vs actual, log-log, y=x reference, per-stage markers; annotate per-stage MAPE.
5. **Energy vs time scatter** per stage with fitted lines — the §5 evidence; slope = average power, visually shows whether stages share a slope.

Plus two diagnostics for the reproducibility/threats sections: **metric vs run_index** (drift), and **a measured-resolution plot** showing which stages fall below the instrument floor.

---

## Priority ordering

If time is short, these are the items that most change whether the paper is defensible:

1. **Randomize the run order with a recorded seed** — the alternative has a measured 84% false-positive rate (§2). Non-negotiable.
2. **Group CV by sequence, not by run** (§4) — the most likely source of a silently wrong result.
3. **Drop density as a regressor**; it is an exact log-linear combination of N and resolution (§3).
4. **Subsample/re-voxelize sequences to decorrelate N from resolution** (§3) — converts an unidentified observational model into a designed one. Highest-value single improvement.
5. **t-intervals, not percentile bootstrap**, at n=5 (§2).
6. **Pre-commit to the §6 negative results** and the §4 success bar before looking at the held-out sequence.

The two results most worth putting in the paper as methodology contributions are the **randomization false-positive table** (§2) and the **energy-reduces-to-time finding with its measured platform constant** (§5).