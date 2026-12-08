I have enough verified material. Final report:

---

# S1 — Obtaining & building a working V-PCC encoder on the i5-1145G7 / Win11 machine

## 0. Machine facts I verified live (not assumed)

| Check | Result |
|---|---|
| `cmake` | **Not installed** (not on PATH) |
| `git` | `C:\Program Files\Git\cmd\git.exe` ✅ |
| `python` | 3.12 at `...\Python312\python.exe` ✅ |
| `winget` | **Works** — `v1.29.380` at `C:\Users\abdel\AppData\Local\Microsoft\WindowsApps\winget.exe` (not on PATH for plain `winget`, but callable by full path) |
| Visual Studio / MSVC | **None.** `vswhere.exe` absent → no VS or Build Tools of any edition |
| **WSL** | **BROKEN, not merely absent.** `wsl --status` and `wsl --list` both fail: `Class not registered / Error code: Wsl/CallMsi/Install/REGDB_E_CLASSNOTREG` |
| Free disk C: | **~76 GiB free** (81.7 GB) — enough |

The WSL result changes the recommendation. `REGDB_E_CLASSNOTREG` is a broken/partial WSL install (COM registration damaged), which typically needs admin repair, possibly `VirtualMachinePlatform` feature enablement and a reboot. I could **not** confirm the `VirtualMachinePlatform` feature state — `Get-WindowsOptionalFeature` and `dism /get-featureinfo` both need elevation and returned nothing useful. **Treat WSL2 as an unknown-cost repair task, not a ready escape hatch.**

## 1. Repo, releases, license

- **Authoritative upstream:** `https://git.mpeg.expert/MPEG/3dgh/v-pcc/software/mpeg-pcc-tmc2` (MPEG-internal).
- **Public read-only mirror (use this):** `https://github.com/MPEGGroup/mpeg-pcc-tmc2`
- **Tags confirmed via GitHub API:** `release-v25.0` (latest, published **2025-01-31**), v24.0, v23.0, v22.1, v22.0, v21.0 … back to v8.0.
- **License: BSD (ISO/IEC, 2017–2018)** — in `COPYING`. 3-clause-style: retain notice, no use of the ISO/IEC name for endorsement, "as is" no warranty. **A student can legally clone, build, modify and publish results.** Standard academic use is squarely within it. (Separate issue, worth one line in your report: the *patents* behind V-PCC are not licensed by this BSD grant — irrelevant for a profiling study, relevant if you ever shipped a product.)

**Pin your clone.** For reproducibility (Annex C demands a git commit):
```
git clone https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2
git checkout release-v25.0
git rev-parse HEAD        # record this in the paper
```

## 2. Exact build requirements (read from the actual files, not from memory)

From `CMakeLists.txt` on master:
- **`cmake_minimum_required(VERSION 3.17 FATAL_ERROR)`**
- **`CMAKE_CXX_STANDARD 14`**
- Project version **25.0**
- MSVC-specific: `/wd5105` warning suppression; TBB linker flags `/NODEFAULTLIB:tbb_debug.lib`, `/NODEFAULTLIB:tbb.lib`

**Default codec options** (this is the part most people get wrong):

| Option | Default |
|---|---|
| `USE_JMAPP_VIDEO_CODEC` | **TRUE** (codecId 0, needs external JM exe) |
| `USE_HMAPP_VIDEO_CODEC` | **TRUE** (codecId 1, needs external HM exe) |
| `USE_HMLIB_VIDEO_CODEC` | **TRUE** (codecId 3, **linked in, no external exe**) |
| `USE_SHMAPP / JMLIB / VTMLIB / VVLIB / FFMPEG` | FALSE |
| `USE_HM_PCC_RDO` | TRUE |
| `ENABLE_TBB` | TRUE |
| `USE_HDRTOOLS` | FALSE |

### Does it need a separately-built HEVC encoder? — The important nuance

**No, not if you use the library backend.** README.build.md states verbatim: *"By default according the the CMake options, the dependencies are cloned and patched by the cmake process."*

- `dependencies/cmake/hm.cmake` clones **`https://vcgit.hhi.fraunhofer.de/jvet/HM.git`** at tag **`HM-16.20+SCM-8.8`**, applies **`dependencies/hm-modification/HM-16.20+SCM-8.8_with_RDO.patch`** (or the non-RDO variant per `USE_HM_PCC_RDO`), and **builds it automatically** as targets `TLibCommon`, `TLibVideoIO`, `TLibDecoder`, `TLibEncoder`, `libmd5`.
- APP codecs (`...APP...`) call an **external `TAppEncoder.exe`**; you must then pass `--videoEncoderGeometryPath` / `--videoEncoderAttributePath` / `--videoEncoderOccupancyPath`.
- LIB codecs (`USE_HMLIB_VIDEO_CODEC`, default TRUE) are **linked into `PccAppEncoder` itself** — no external binary, no path flags.

**For S1 this matters methodologically, not just practically: use the HM *library* backend (codecId 3).** An external-process codec forces you to measure HEVC as an opaque subprocess; linked-in means the HEVC stage runs inside your process where your instrumentation can see it. Recommend configuring with `-DUSE_JMAPP_VIDEO_CODEC=FALSE -DUSE_HMAPP_VIDEO_CODEC=FALSE -DUSE_HMLIB_VIDEO_CODEC=TRUE` to drop the two APP codecs you won't use (less to build, fewer clones).

Vendored in-tree (no download): `tbb`, `nanoflann`, `program-options-lite`, `libmd5`, `PccLibHevcParser/AvcParser/ShvcParser`, plus the `*-modification` patch sets.

### ⚠️ The blocker nobody warns you about: CMake 4.x will fail this build

winget's current CMake is **4.4.4**. But `dependencies/tbb/CMakeLists.txt` declares:
```
cmake_minimum_required (VERSION 2.8.12 FATAL_ERROR)
```
CMake 4.0 **removed** compatibility below 3.5 — per the CMake 4.0 release notes, such calls "now issue an error." With `ENABLE_TBB=TRUE` (the default), **installing the latest CMake gives you a hard configure error in the vendored TBB.** The cloned HM is likely to have the same problem (I could not fetch HM's `CMakeLists.txt` — the Fraunhofer GitLab raw URL 404'd for me, so **treat HM's declared minimum as unconfirmed**).

**Fix: install CMake 3.31.8, not 4.x.** I verified via `winget show --versions` that 3.31.8 is available. Fallback if you're stuck on 4.x: `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` (documented 4.0 escape hatch), or `-DENABLE_TBB=FALSE` — but note disabling TBB changes the parallelism you're trying to study, so **don't** do that for S1.

## 3. Installer story from zero compiler

Run **as Administrator**. `winget` isn't on PATH, so use the full path (or add `%LOCALAPPDATA%\Microsoft\WindowsApps` to PATH).

```powershell
$wg = "C:\Users\abdel\AppData\Local\Microsoft\WindowsApps\winget.exe"

# 1) MSVC C++ toolchain (package ID verified live: 17.14.41)
& $wg install --id Microsoft.VisualStudio.2022.BuildTools --exact `
  --accept-package-agreements --accept-source-agreements `
  --override "--passive --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"

# 2) CMake 3.31.8 — NOT 4.x (see blocker above); version verified available
& $wg install --id Kitware.CMake --exact --version 3.31.8 `
  --accept-package-agreements --accept-source-agreements
```

Key points:
- **Workload name: `Microsoft.VisualStudio.Workload.VCTools`** ("Desktop development with C++" for Build Tools). `--includeRecommended` is **required** — without it the workload can be non-functional (missing MSVC toolset / Windows SDK).
- A bare `winget install BuildTools` installs only the *shell*, no compiler. The `--override` string is what actually installs MSVC.
- **Sizes (approximate, flag as estimates — I did not verify by downloading):** VCTools workload ≈ **2–3 GB** download, **~6–8 GB** on disk; CMake ≈ 100 MB. Your ~76 GiB is ample.
- Build Tools bundles its own older CMake, which is why the explicit 3.31.8 install matters — make sure the right `cmake` wins on PATH (`cmake --version` before configuring).
- No choco needed. (`choco` is also not installed here.)

## 4. The four paths, honestly compared

**(a) Native Windows + MSVC — ✅ RECOMMENDED**
Officially supported (README documents the Windows `md build / cd build / cmake .. / cmake --build . --config Release --parallel 8` flow). Everything needed is installable by two verified winget commands. `git` already present supplies `patch.exe` via MinGW, which the dependency patching needs. Cost: ~8 GB, maybe 1–2 h including the dependency clone+build. Risk: the CMake-4 trap above, plus MSVC strictness on this older codebase.

**(b) WSL2 + gcc — ❌ DEMOTED, was my prior expectation**
Normally the smoothest route (gcc tolerates this code better than MSVC; upstream develops on Linux). **But WSL on this machine is actively broken** (`REGDB_E_CLASSNOTREG`), not just missing. You'd be debugging a Windows component repair before writing a line of the project, possibly needing feature-enablement + reboot + admin, with no guarantee. Also costs a second full toolchain + dataset copy. **Not for a time-boxed 2-person project.** Keep as plan B only if (a) stalls on MSVC errors.

**(c) Prebuilt binary — ❌ does not legitimately exist**
No official MPEG prebuilt `PccAppEncoder`. Random third-party binaries are unverifiable provenance and would destroy Annex C reproducibility (you must publish the commit you built). Don't.

**(d) Lighter alternative: uvgVPCCenc — ❌ as primary, ✅ as optional extension**
`https://github.com/ultravideo/uvgVPCCenc`, BSD-3-Clause-Clear, genuinely fast (0.8–43.4 FPS vs TMC2's seconds-per-frame). But I confirmed: **Linux-only, g++, no Windows/MSVC support**, and v1.0 implements "only essential coding tools," omitting geometry reconstruction and some lossless tools. It exposes only `--threads` and a bitstream-FPS display — **no per-stage timing**, which is precisely what S1 needs to measure. It cannot be your profiling subject. It *would* make an excellent "strong baseline" for Annex C's required strong-vs-naive baseline pair, if you ever get a Linux box.

### Most common build failure reported for TMC2
The recurring, best-documented failure is **the video-codec backend not being present/found**, surfacing as `Unknown option 'videoEncoderPath'` plus config-validation failure at *runtime* (GitHub community discussion #60596, Ubuntu 20.04) — caused by external HM/HDRTools not built, and/or by using the obsolete flag name. Two traps bundled in it:
1. **`--videoEncoderPath` is obsolete.** It was split into `--videoEncoderOccupancyPath`, `--videoEncoderGeometryPath`, `--videoEncoderAttributePath`. The widely-copied old command line (and the repo's own `test/runme_linux.sh`, which still uses `--videoEncoderPath=$HMENCODER`) will therefore fail against v25.0. Using the **HM library** backend sidesteps this entirely.
2. On Windows specifically, the dependency **`patch` step** needs a `patch` binary — supplied here by Git's MinGW, so configure from a shell where Git's `usr/bin` is reachable if patching fails.

## 5. Runtime feasibility — read this before committing to the subject

Published TMC2 measurements (these are the load-bearing numbers for your go/no-go):
- **~101 s per frame** average reported for TMC2 processing.
- Full 300-frame sequences: **loot ≈ 27,634 s**, **longdress ≈ 30,789 s** (≈7.7–8.6 h each). Another study: loot 2,766 s, longdress 4,256 s (avg 3,550 s) — the spread reflects different configs/machines/frame counts.
- Per-stage breakdown reported for loot: **patch segmentation 5,798 s, 2D image generation 782 s, 2D (HM) encoding 49 s** of 6,628 s total.
- One paper notes TMC2 runs **~3,040× slower than real-time playback**.

**Two conclusions, and the second one is good news for S1:**

1. **Order of magnitude on your 4-core 15 W laptop: expect roughly 100–400 s wall-clock per frame** for a vox10 8i sequence at CTC settings — my extrapolation, since published figures come from bigger desktop CPUs. A 15 W Tiger Lake part will also **thermally throttle** under sustained all-core load, which is a genuine confound you must measure and report (log clocks/temps; it directly threatens Annex C's repeatability requirement). **Flag as estimate, not confirmed.**

2. **Therefore: never run full 300-frame sequences.** Use **`--frameCount=1` to `4`**. At ~2–7 min/frame, a 4-sequence × 3-rate × 3-repetition design ≈ 36 encodes ≈ 2–8 h — **feasible overnight, and the project is viable.**

3. **The published breakdown already supports your hypothesis.** Patch segmentation ≈ 87% of time vs HEVC encoding ≈ 0.7% in that loot measurement — strongly non-uniform, exactly what your testable hypothesis predicts. Note this *contradicts* the common claim that "TMC2 cost is dominated by the HEVC encoder" (also found in the literature). **That disagreement is your paper's hook**: resolve it on one well-characterized machine. It also means your Annex C "negative/honest result" framing is safe either way.

One caution: the dominance of segmentation is partly a *configuration* artifact — `iterationCountRefineSegmentation` is 10 in `ctc-common.cfg` but **50** in `longdress_vox10.cfg` (sequence configs override). Document which wins; it's a factor, not a constant.

## 6. Config files and the mapping to the subject's "V-PCC parameters" factor

`cfg/` subfolders confirmed: `common`, `condition`, `sequence`, `rate`, `hm`, `jm`, `vtm`, `shm`, `vvenc`, `hdrconvert`. Configs **cascade — later `--config` overrides earlier**.

- `cfg/common/ctc-common.cfg` — segmentation, packing, colouring, occupancy, smoothing
- `cfg/condition/ctc-all-intra.cfg` — contains `constrainedPack: 0`, `globalPatchAllocation: 0`, and points at `hm/ctc-hm-geometry-ai.cfg`, `hm/ctc-hm-attribute-ai.cfg`, `hm/ctc-hm-occupancy-map-ai-main10.cfg`
- `cfg/rate/ctc-r1..r5.cfg` — e.g. **`ctc-r3.cfg` = `geometryQP 24`, `attributeQP 32`, `occupancyPrecision 4`** (verified verbatim)
- `cfg/sequence/` — `longdress_vox10.cfg`, `loot_vox10.cfg`, `redandblack_vox10.cfg`, `soldier_vox10.cfg`, `queen.cfg`, `basketball_player_vox11.cfg`, `dancer_vox11.cfg` (+ `-lossless` variants). `longdress_vox10.cfg` verified: input `8i/8iVFBv2/longdress/Ply/longdress_vox10_%i.ply`, `frameCount 300`, `startFrameNumber 1051`, geometry bitdepth 10, GOF size 32.

**Exact option spellings, verified against `doc/README.options.md` — with corrections to the names in the task brief:**

| Factor (subject) | **Exact flag** | Note |
|---|---|---|
| geometry quantization | **`geometryQP`** | ✅ as briefed |
| texture quantization | **`attributeQP`** | ⚠️ **brief said `textureQP` — the current name is `attributeQP`** |
| occupancy precision | **`occupancyPrecision`** | ✅ "Occupancy map B0 precision" |
| min points per CC | **`minPointCountPerCCPatchSegmentation`** | ⚠️ brief's `minPointCountPerCC` is **not** the full name |
| threads | **`nbThread`** | ✅ "Number of thread used for parallel processing" |
| level of detail | **`levelOfDetailX`**, **`levelOfDetailY`** | ⚠️ **no scalar `levelOfDetail`** — two separate axes, each must be > 1 |
| codec selection | **`videoEncoderOccupancyCodecId`**, **`videoEncoderGeometryCodecId`**, **`videoEncoderAttributeCodecId`** | ⚠️ **no single `codecId`** flag |
| frames | `frameCount`, `startFrameNumber` | |
| I/O | `uncompressedDataPath`, `uncompressedDataFolder`, `compressedStreamPath`, `configurationFolder`, `reconstructedDataPath` | |
| **instrumentation** | **`keepIntermediateFiles`** | "Keep intermediate files: RGB, YUV and bin" — your per-stage ground truth |

Also in `ctc-common.cfg` and directly useful as content/cost factors: `occupancyResolution 16`, `surfaceThickness 4`, `iterationCountRefineSegmentation 10`, `maxNNCountPatchSegmentation 16`, `nnNormalEstimation 16`, `minimumImageWidth/Height 1280`, `gridSize 8`.

**Data:** 8iVFB v2 (longdress, loot, redandblack, soldier) — 1024³ (depth 10), 30 fps, 10 s — from **`http://plenodb.jpeg.org/pc/8ilabs/`**, **~5.5 GB** full package. That's your "4 sequences" minimal core, and the filenames match the shipped sequence cfgs exactly.

## 7. Concrete command sequence

```powershell
# --- after installing BuildTools + CMake 3.31.8, in a *new* shell ---
cmake --version    # MUST print 3.31.x, not 4.x

git clone https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2
git checkout release-v25.0
git rev-parse HEAD > ..\BUILD_COMMIT.txt

mkdir build; cd build
cmake .. -G "Visual Studio 17 2022" -A x64 `
  -DUSE_HMLIB_VIDEO_CODEC=TRUE `
  -DUSE_HMAPP_VIDEO_CODEC=FALSE `
  -DUSE_JMAPP_VIDEO_CODEC=FALSE `
  -DENABLE_TBB=TRUE
cmake --build . --config Release --parallel 4
```
Generator string **`"Visual Studio 17 2022"` with separate `-A x64`** (2022 dropped the old `... Win64` suffix form). Use `--parallel 4` not 8 — 4 physical cores, 15 W.

Then a single smoke test (expect minutes, not seconds):
```powershell
.\bin\Release\PccAppEncoder.exe `
  --configurationFolder=..\..\cfg\ `
  --config=..\..\cfg\common\ctc-common.cfg `
  --config=..\..\cfg\condition\ctc-all-intra.cfg `
  --config=..\..\cfg\sequence\longdress_vox10.cfg `
  --config=..\..\cfg\rate\ctc-r3.cfg `
  --uncompressedDataFolder=<path-to-8i-data>\ `
  --frameCount=1 `
  --nbThread=4 `
  --keepIntermediateFiles=1 `
  --compressedStreamPath=test_r3.bin
```
I have **not** executed this (no compiler installed yet), so the exact `bin\Release\` output path is my expectation from the MSVC multi-config layout — verify after the build.

## 8. Explicitly NOT confirmed

- Cloned HM's own `cmake_minimum_required` (Fraunhofer raw URL 404'd) → whether HM *also* trips CMake 4.x is **unverified**; installing 3.31.8 makes it moot.
- Download/disk sizes for VCTools — **estimates**, not measured.
- Per-frame time on *this specific* i5-1145G7 — **extrapolated** from desktop-CPU literature; measure it first, and expect throttling.
- `VirtualMachinePlatform` / WSL feature states — needed elevation; unknown.
- Exact repair procedure for the `REGDB_E_CLASSNOTREG` WSL fault on build 26300.
- Whether `vcgit.hhi.fraunhofer.de` allows anonymous clone from your network — **test this early**, the whole automatic-dependency flow depends on it:
  `git clone --depth 1 https://vcgit.hhi.fraunhofer.de/jvet/HM.git tmp-hm-test`

## 9. Bottom line

Path **(a) native MSVC** is the one most likely to work, because WSL on this machine is broken rather than absent — which inverts the usual advice. Two winget commands, one critical deviation from the obvious (**CMake 3.31.8, not 4.x**, because vendored TBB declares 2.8.12), one architectural choice that serves the research goal (**HM as linked library**, so the HEVC stage is inside your instrumented process and you avoid the single most common reported failure). The subject is feasible **only** at `frameCount=1–4`; at full 300-frame sequences it is not. And the literature's existing per-stage split (segmentation ~87%, HEVC <1%) both supports your non-uniformity hypothesis and hands you a genuine published contradiction to resolve.

Sources: [MPEGGroup/mpeg-pcc-tmc2](https://github.com/MPEGGroup/mpeg-pcc-tmc2) · [README.build.md](https://github.com/MPEGGroup/mpeg-pcc-tmc2/blob/master/doc/README.build.md) · [README.options.md](https://github.com/MPEGGroup/mpeg-pcc-tmc2/blob/master/doc/README.options.md) · [TMC2 install discussion #60596](https://github.com/orgs/community/discussions/60596) · [HM reference software](https://vcgit.hhi.fraunhofer.de/jvet/HM.git) · [CMake 4.0 release notes](https://cmake.org/cmake/help/latest/release/4.0.html) · [cmake_minimum_required docs](https://cmake.org/cmake/help/latest/command/cmake_minimum_required.html) · [uvgVPCCenc](https://github.com/ultravideo/uvgVPCCenc) · [uvgVPCCenc paper](https://dl.acm.org/doi/10.1145/3712676.3718336) · [8iVFB v2 dataset](http://plenodb.jpeg.org/pc/8ilabs/) · [ETRI low-complexity patch projection](https://onlinelibrary.wiley.com/doi/full/10.4218/etrij.2023-0242) · [Transcoding V-PCC in Real-time](https://dl.acm.org/doi/10.1145/3682062) · [winget VS BuildTools](https://winget.run/pkg/Microsoft/VisualStudio.2022.BuildTools) · [winget VC++ workloads gist](https://gist.github.com/robotdad/83041ccfe1bea895ffa0739192771732) · [mpeg-pcc.org software](https://mpeg-pcc.org/index.php/software/)