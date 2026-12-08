# HM files of the lot C build

The **16 files of HM-16.20+SCM-8.8** (under `source/Lib/TLibEncoder/` and `source/Lib/TLibCommon/`) that the lot C manifest lists with their SHA-256, exported from the measuring machine on 8 December 2026 and checked against that manifest (16 of 16 match; see [`../MANIFEST.json`](../MANIFEST.json)). CMake clones HM (tag `HM-16.20+SCM-8.8`, from the Fraunhofer HHI GitLab) the first time TMC2 is configured, so these files cannot come from TMC2's own sources.

**Six of them carry our probes**, which split each HM encoding into categories (prediction and mode decision, transform and quantization, entropy coding, filtering):

`TEncCu.cpp`, `TEncSearch.cpp`, `TComTrQuant.cpp`, `TEncSlice.cpp`, `TComLoopFilter.cpp`, `TEncSampleAdaptiveOffset.cpp`.

The other ten (`TEncGOP`, `TEncTop`, `TEncSbac`, `TEncCavlc`, `TEncEntropy`, `TEncBinCoderCABAC`, `TEncBinCoderCABACCounter`, `TEncPic`, `TEncPreanalyzer`, `TEncRateCtrl`) contain no probe of ours. The lot manifest hashes them together with the six probe files; all 16 are also files touched by TMC2's own HM patch, which CMake applies. Why exactly these ten were listed was not investigated.

`python instrumentation/instrumentation_files.py apply-hm --tmc2-root <tmc2>` overlays them onto the HM tree after the first CMake configure.
