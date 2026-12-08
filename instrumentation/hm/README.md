# HM files of the lot C build

Our whole change to HM is **21 added lines in six files**, nothing removed: the include of `EnergyMapNative.h` in each file and eight scoped probes (`energy_map::Category …`) that split an HM encoding into categories (prediction and mode decision, transform and quantization, entropy coding, filtering). It is written out in [`hm-probes.patch`](hm-probes.patch) (132 lines with context), against `HM-16.20+SCM-8.8` **plus TMC2's own HM patch in its `with_RDO` variant**. That variant is the one CMake applies, because the option `USE_HM_PCC_RDO` is `TRUE` by default in TMC2's `CMakeLists.txt`.

The folder also holds the **16 HM source files** that the lot C manifest lists with their SHA-256, exported from the measuring machine on 8 December 2026 (16 of 16 match, see [`../MANIFEST.json`](../MANIFEST.json)):

| Files | Relation to HM + TMC2's patch |
|---|---|
| `TEncCu`, `TEncSearch`, `TComTrQuant`, `TEncSlice`, `TComLoopFilter`, `TEncSampleAdaptiveOffset` (`.cpp`) | **six with our probes**: identical to HM + patch, plus the added lines of `hm-probes.patch` |
| `TEncGOP`, `TEncTop`, `TEncSbac`, `TEncCavlc`, `TEncEntropy`, `TEncBinCoderCABAC`, `TEncBinCoderCABACCounter`, `TEncPic`, `TEncPreanalyzer`, `TEncRateCtrl` (`.cpp`) | **ten without any change of ours**: byte-identical to HM + TMC2's patch |

This was checked on a fresh clone of HM (tag `HM-16.20+SCM-8.8`, Fraunhofer HHI GitLab) with the `with_RDO` patch applied as CMake does it. With the other variant of TMC2's patch the files differ much more (for example `TEncCu` by 243 lines), which is also how we know the lot C build used `with_RDO`. The test `test_hm_probes_patch_on_real_hm_reproduces_the_exported_files` replays this when `HM_PRISTINE_RDO` points to such a tree.

Why the lot manifest lists exactly these ten unchanged files was not investigated; all 16 are files touched by TMC2's own HM patch.

`python instrumentation/instrumentation_files.py apply-hm --tmc2-root <tmc2>` overlays the 16 files onto the HM tree after the first CMake configure. On a real HM tree, `verify` before the overlay reports exactly the six probe files as different, and 23 of 23 files match after it.
