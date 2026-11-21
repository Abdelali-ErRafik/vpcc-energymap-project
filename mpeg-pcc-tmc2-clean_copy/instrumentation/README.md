# Native parent and sub-stage profiling

This copy is instrumented independently of `mpeg-pcc-tmc2-clean` and
`mpeg-pcc-tmc2`. The inherited `build/` cache points to the original source;
use the new `build-native/` directory instead.

## Build

From the project root:

```sh
cmake -S mpeg-pcc-tmc2-clean_copy -B mpeg-pcc-tmc2-clean_copy/build-native \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_CXX_FLAGS=-Wno-changes-meaning -DCONFORMANCE_TRACE=OFF
cmake --build mpeg-pcc-tmc2-clean_copy/build-native --target PccAppEncoder -j 4
```

The compatibility settings support the bundled old TBB with the current
CMake/GCC. HM is linked as a library. The harness explicitly selects `HMLIB`
(the option accepts the name, not the numeric codec ID).

## Measurement semantics

`ENERGYMAP_NATIVE=1` enables profiling. Without it, new instrumentation does
not read counters or create sampling threads. Existing `ENERGYMAP_STAGE`
parent markers remain available for older harnesses. The new harness reads
`ENERGYMAP_NATIVE` records, whose energy is calculated inside C++, not when
Python receives stdout.

All existing parent stages have direct package-counter measurements.
Patch generation adds five children: spatial preparation, normal estimation,
segmentation/refinement, connected components, and patch construction/finalization.
Their disjoint intervals use direct counter reads. Short individual intervals
are flagged; raw results remain available but accepted energy stays empty.

Geometry and attribute coding each add preparation/finalization,
prediction/mode decisions, transform/quantization/local reconstruction,
final entropy coding, and reconstruction filtering. HM categories are nested
in code but their accounting is **exclusive**: a nested category pauses the
outer one. Repeated intervals are accumulated across the encoding.

HM has millions of very short category intervals. Counter reads and process-CPU
clock system calls at every interval would substantially perturb the encoder.
Instead, lightweight timestamps track exclusive category wall time, and a
background thread reads package energy and process CPU approximately every
5 ms. Within each sample, changes in energy/CPU are distributed in proportion
to the exclusive category durations since the previous sample.

**HM child energy and CPU values are estimates** (`sampled_time_attribution`),
not independent direct function measurements. This assumes sufficiently uniform
power/CPU activity within each sample and can be biased when categories switch
faster than hardware updates. Children summing to the parent is true by
construction and does not validate the allocation. Local reconstruction coverage
includes the intra TU reconstruction paths used by this all-intra campaign and
forward/inverse transform calls; extension to other prediction modes needs a
separate coverage audit. Prediction includes trial rate estimates; final entropy
coding refers to the final slice-writing pass.

RAPL reports whole-package activity during measured intervals, including other
CPU work and profiler overhead. Keep other work low and use one encoder thread.
The harness enforces one thread and verifies logged parameter values.

## Hardware access

The package counter must be readable by the same user running the encoder.
The harness fails its energy preflight before encoding if access is unavailable
or the counter does not advance. It never falls back to `sudo cat`.

On the current machine, an administrator can grant read access in a terminal:

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj
```

Grant access to every package energy counter if there are multiple packages.
This sysfs permission can reset after reboot. No password is stored or passed
through the harness. Counter wraparound is tracked; an unsampled gap long enough
to hide multiple wraps invalidates the measurement.

## Three-run pilot

```sh
python3 harness/run_tmc2_native_substages.py --mode pilot \
  --output-dir data/native_substage_pilot_energy
```

Exactly three single-frame longdress encodings are planned:

1. Reference, profiling enabled.
2. Identical reference, profiling disabled (bitstream/overhead control).
3. `nnNormalEstimation=8`, profiling enabled.

Pilot encodings are not the three repetitions of the full experiment. One
on/off pair is only an exploratory overhead check. `pilot_checks.json` checks
that instrumentation does not change the reference bitstream. Do not interpret
energy changes when instrumentation overhead is material.

For timing/quality diagnostics with unavailable hardware energy, explicitly use
`--allow-no-rapl`. Energy fields then stay empty and the manifest marks energy
unavailable. Such a pilot does not validate hardware energy measurement.

## Full sweep — run only after the energy pilot is satisfactory

```sh
python3 harness/run_tmc2_native_substages.py --mode full --repetitions 3 \
  --output-dir data/native_substage_full_v1
```

The defaults retain the original three values and add the six requested values:

| Parameter | Values | Reference |
|---|---|---:|
| Refinement iterations | 1, 2, 4, 5, 10, 20, 25, 35, 50 | 10 |
| Normal-estimation neighbours | 5, 6, 7, 8, 16, 32, 40, 48, 64 | 16 |
| Geometry QP | 10, 12, 14, 16, 24, 32, 34, 36, 38 | 24 |
| Attribute QP | 16, 18, 20, 22, 32, 42, 44, 46, 48 | 32 |

This is **4 parameters × 9 values × 2 sequences × 3 blocks = 216 encodings**.
The selected sequences are **longdress** (frame 1300) and **soldier** (frame 690).
The full experiment runs continuously in one invocation, with the existing
cooldown between encodings.
Each block contains a reference for each parameter/sequence. Order is randomized
within blocks; only the selected parameter changes. The default cooldown is
120 s. This remains a **lossy sweep around r3**, not a lossless experiment or a
joint r1–r5 preset sweep. All QP offsets are forced to zero and occupancy precision
is fixed at 4. `--iterations`, `--neighbors`, `--geometry-qps`, and
`--attribute-qps` accept custom comma-separated lists including each reference.

Use `--dry-run` to write the plan without encoding. Use a fresh output directory
for each campaign; no existing results are overwritten. Failed encodings stop
the campaign. `--analyze-only --output-dir ...` rebuilds summaries.

## Outputs

- `results.csv`: whole-process package energy (including metric calculation),
  wall/user/system/total CPU times, point count, component/total bitstream sizes
  and bpp, geometry PSNR, Y/U/V PSNR, settings, paths, and bitstream SHA-256.
- `stage_energy.csv`: parent and sub-stage timings, raw and accepted energy,
  method/status, occurrence counts, short-interval counts, and CPU method.
  Analysis also supplies average power, an estimate flag, and accepted child
  energy as a percentage of its parent. These fields stay empty when energy
  is unavailable; power derived from estimated energy is also an estimate.
- `parent_child_checks.csv`: structure and accounting checks. Parent/child
  values must never be added together for pipeline totals.
- `substage_summary.csv`: means and optional 95% Student-t confidence intervals,
  separated by sequence, parameter/value, stage, and measurement method.
- `run_summary.csv`, `sequence_means.csv`: per-sequence run means, then
  equal-weight means across available sequences (sequence count is explicit).
- `paired_savings.csv`, `confidence_intervals.csv`: within-block reference
  differences and optional unadjusted 95% Student-t intervals. Estimated energy
  remains estimated. SciPy is optional; without it, CI fields stay empty.
- `manifest.json`, `plan.csv`, `commands.jsonl`, `config_snapshot/`, logs and
  bitstreams: provenance and reproducible configuration. Source and binary
  hashes are recorded. `psnr_p2plane=0` is preserved from the encoder and should
  not be interpreted as a usable point-to-plane measurement without normals.

Tests (synthetic counters are isolated in temporary test directories):

```sh
python3 -m unittest discover -s tests -p test_native_substages.py -v
```
