# Harness

Runners that drive TMC2, read the RAPL package counter and write the raw measurements in [`../data/`](../data/README.md). They run on the **measuring machine** (Linux, readable RAPL counter, built TMC2); see [`../instrumentation/`](../instrumentation/README.md) for the build.

Run `python3 harness/<runner>.py --help` for the options of a runner. The two **native** runners (lots B and C) and the BD-rate campaign take the TMC2 tree with `--tmc2-root`, write to the folder given with `--output-dir`, offer `--dry-run` (write the plan without encoding), and contain no `sudo` fallback. In addition, the native runners write to a **fresh** folder (an existing campaign is never overwritten), randomize the order of encodings within blocks, record the exact configuration of every run, and check the energy counter **before** encoding.

## Runners of the article's lots

| Runner | Campaign | Lot |
|---|---|---|
| [`run_tmc2_repeated_energy_ci.py`](run_tmc2_repeated_energy_ci.py) | single-frame parameter sweep, 4 sequences × 12 configurations in 5 randomized blocks, whole-run and stage energy, counter read directly | **A** (15 Nov, 240 encodings) |
| [`run_tmc2_native_substages.py`](run_tmc2_native_substages.py) | native RAPL parents and patch children, HM children estimated; 2 sequences, 3 blocks | **B** (21 Nov, 216) |
| [`run_tmc2_native_four_sequences.py`](run_tmc2_native_four_sequences.py) | the same on four lossy r3 sequences, one parameter at a time | **C** (4 Dec, 480) |
| [`run_tmc2_k_bdrate_campaign.py`](run_tmc2_k_bdrate_campaign.py) | `k` = 8 against 16 over rate points r1–r5, for the BD-rate; resumable | *not yet run* (see [`../docs/CAMPAGNE_BDRATE_K.md`](../docs/CAMPAGNE_BDRATE_K.md)) |

## Building blocks

| File | Role |
|---|---|
| [`rapl_linux.py`](rapl_linux.py) | reads the RAPL counters through `/sys/class/powercap` |
| [`runner.py`](runner.py) | randomized run plan |
| [`stage_probe.py`](stage_probe.py) | per-stage timing profile without recompiling TMC2 |

## Earlier or auxiliary runners

`run_tmc2_energy_modules.py` and `_v2.py` (first stage-level campaigns), `run_tmc2_paper_experiments.py` and `run_liu_protocol.py` (protocol inspired by Liu et al.), `run_tmc2_parameter_energy_v1.py` and `run_parameter_sweep.py` (one-factor sweeps), `run_rate_sweep.py` (rate points), `run_short_stages.py` (energy of the short stages), `run_quality_validation.py` and `run_decoder_validation.py` (encoder/decoder round trip), `run_energymap.py` (whole run plus per-stage records).

These were written for the first campaigns and do **not** all share the conventions above. Several fall back to reading the counter with `sudo cat` when it is not readable by the user, which is slower and adds its own cost to the measurement; each file documents this near the top. Prefer the native runners for new campaigns.

## Enabling the counter

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj     # once per boot, by an administrator
```

The native runners check before encoding that the counter is readable and advances, and refuse to start otherwise.
