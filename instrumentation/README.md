# Instrumentation of TMC2 and HM

Our changes to the MPEG TMC2 encoder and to the HM video library it links, which make the encoder report the **package energy of each stage and sub-stage** while it runs. The article's measurements were made with the encoder built from these sources.

## Contents

| Path | What it is |
|---|---|
| [`tmc2/tmc2-native.patch`](tmc2/tmc2-native.patch) | Changes to **5 upstream TMC2 files** (stage markers, native probes, one compile fix, CMake). Against upstream commit `d47e6ce879206b8a7881ecabce9e1ad2e8254a38` (release 25.0). |
| [`tmc2/EnergyMapNative.cpp`](tmc2/EnergyMapNative.cpp), [`.h`](tmc2/EnergyMapNative.h) | The probe library: reads the RAPL counter, accumulates per-stage and per-category energy, prints `ENERGYMAP_NATIVE` records. New files, copied to `<tmc2>/instrumentation/`. |
| [`hm/hm-probes.patch`](hm/hm-probes.patch) | **Our whole change to HM: 21 added lines in six files**, none removed. Against HM-16.20+SCM-8.8 plus TMC2's own `with_RDO` HM patch. |
| [`hm/`](hm/README.md) | The **16 HM source files** of the lot C build, exported on 8 Dec 2026 and checked against the lot manifest: six carry our probes, ten are byte-identical to HM + TMC2's patch. |
| [`MANIFEST.json`](MANIFEST.json) | Every instrumented file with the SHA-256 it had in the lot C build. This is what `verify` checks against. |
| [`instrumentation_files.py`](instrumentation_files.py) | `apply`, `apply-hm`, `verify`, `export-hm`. Tested in [`tests/test_instrumentation_files.py`](../tests/test_instrumentation_files.py). |

## What was verified, and what was not

- **Verified:** applying `tmc2-native.patch` and the two new files to upstream commit `d47e6ce` reproduces the instrumented TMC2 sources of the lot C build. The two files whose hash the lot manifest records (`PCCEncoder.cpp`, `PCCPatchSegmenter.cpp`) match exactly; the others are checked against the hashes of the instrumented copy.
- **Not verified:** that a build from a fresh clone gives the same binary as the lot C one (`encoder_sha256` in the lot manifest). The build was done once, on the measuring machine (Fedora, GCC). Binary hashes also depend on the compiler and paths.
- **Verified (HM side):** TMC2 clones HM at configure time into `dependencies/HM-16.20+SCM-8.8/`, so our probes there were only on the measuring machine until Mohamed exported the 16 HM files listed by the lot manifest (8 Dec 2026, commit `9ea5ef7`). All 16 match the lot C hashes, and the files are stored with the hash of their LF form. Six of them contain our probes; the other ten contain no probe of ours.
- **Replayed on fresh upstream trees (8 Dec 2026):** upstream TMC2 at `d47e6ce` → `apply` → HM cloned at its tag and patched with TMC2's `with_RDO` patch as `hm.cmake` does it → `verify` flags exactly the six probe files → `apply-hm` → all 23 files match the manifest. The ten other files were already byte-identical to HM + patch, and `hm/hm-probes.patch` turns the six others into the exported files byte for byte. This is covered by tests that need two environment variables (see [`tests/README.md`](../tests/README.md)).
- **Not replayed:** the compilation itself. This machine has no C++ compiler, and the encoder was built once, on the measuring machine.

## Build the instrumented encoder

```sh
# 1. upstream TMC2, at the commit used for every measurement (clone in full: a partial clone breaks CMake)
git clone https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2 && git checkout d47e6ce879206b8a7881ecabce9e1ad2e8254a38 && cd ..

# 2. our TMC2 changes (also checks every file against MANIFEST.json)
python vpcc-energymap-project/instrumentation/instrumentation_files.py apply --tmc2-root mpeg-pcc-tmc2

# 3. configure once so that CMake clones HM, then overlay our HM files and build
cmake -S mpeg-pcc-tmc2 -B mpeg-pcc-tmc2/build-native -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_CXX_FLAGS=-Wno-changes-meaning -DCONFORMANCE_TRACE=OFF
python vpcc-energymap-project/instrumentation/instrumentation_files.py apply-hm --tmc2-root mpeg-pcc-tmc2
cmake --build mpeg-pcc-tmc2/build-native --target PccAppEncoder -j 4
```

The compatibility flags let the bundled old TBB build with a current CMake and GCC. HM is linked as a library and the harness selects `HMLIB` by name. TMC2's option `USE_HM_PCC_RDO` is `TRUE` by default, so CMake applies the `with_RDO` HM patch, which is the one our changes sit on. Steps 1 and 2, the HM overlay and the final check are tested on real upstream trees; the compilation in step 3 is the procedure used on the measuring machine and has not been replayed from a clean clone.

### Exporting the HM files (done once, on the measuring machine)

This was done on 8 December 2026. The command is kept for a future campaign with another build:

```sh
python instrumentation/instrumentation_files.py export-hm --tmc2-root <tmc2 tree used for the lot>
```

It checks each of the 16 HM files against `MANIFEST.json`, copies them to `hm/` (LF line endings, as Git stores them) and marks them `in_repo`. It is all-or-nothing: if any file was edited after the lot was measured, it exports nothing and says which one.

## Measurement semantics

`ENERGYMAP_NATIVE=1` enables profiling; without it the probes read no counter and create no thread.

- **Parent stages** (the ten top-level stages) are bracketed by direct counter reads.
- **Patch generation** has five children (spatial preparation, normal estimation, segmentation and refinement, connected components, patch construction), also read directly.
- **HM encodings** (geometry and attribute) have five categories each: preparation and finalization, prediction and mode decision, transform and quantization with local reconstruction, final entropy coding, reconstruction filtering. HM runs millions of very short category intervals, so reading a counter at each one would perturb the encoder. A background thread instead samples package energy and process CPU about every 5 ms and splits each sample over the categories in proportion to their exclusive wall time. **HM child energies are therefore estimates** (`sampled_time_attribution`), not direct measurements; the children add up to the parent by construction, which does not validate the split.
- RAPL reports the whole package, including other CPU work and the profiler's own cost. Keep other work low and use one encoder thread (the harness enforces it and checks the logged parameters).

## Hardware access

The package counter must be readable by the user running the encoder. The harness checks this before encoding and never falls back to `sudo`. On the measuring machine an administrator grants read access once per boot:

```sh
sudo chmod a+r /sys/class/powercap/intel-rapl:0/energy_uj
```

On AMD processors the counter is a model, not a measurement (see the article's validity section).

## Running campaigns

See [`harness/README.md`](../harness/README.md). The native runners write `results.csv`, `stage_energy.csv`, `manifest.json` (with the source and binary hashes) and the other files described there.

The original specification of this folder (October 2026, before the patch existed) is archived in [`docs/History/INSTRUMENTATION_SPEC_A3_2026-10.md`](../docs/History/INSTRUMENTATION_SPEC_A3_2026-10.md).
