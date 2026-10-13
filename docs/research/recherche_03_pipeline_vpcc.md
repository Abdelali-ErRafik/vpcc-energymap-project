Research complete. All source-level claims below are verified against TMC2 release-25.0 (commit `d47e6ce8`), which I cloned to `C:\tmp\tmc2probe`.

---

# V-PCC / TMC2 Encoder Pipeline Map — Instrumentation Report (Project S1)

## 0. Verification status and method

I cloned the MPEG reference software and read the source. Everything marked **[V]** below is quoted/derived from actual code; **[I]** is inference; **[L]** is from literature.

- Repo: `https://github.com/MPEGGroup/mpeg-pcc-tmc2`, `release-v25.0`, commit `d47e6ce879206b8a7881ecabce9e1ad2e8254a38` (2025-01-16).
- Local sparse clone (source + doc + cfg): `C:\tmp\tmc2probe`
- Encoder lib is small and tractable: `PCCEncoder.cpp` = 8967 lines, `PCCPatchSegmenter.cpp` = 1922, `PCCNormalsGenerator.cpp` = 597, `PCCVideoEncoder.cpp` = 472. **[V]**

### Three findings that change your plan — read these first

1. **TMC2 contains ZERO OpenMP.** The task brief assumes OpenMP; it is wrong. `grep -c 'omp parallel'` over `source/` returns **0**. Parallelism is **Intel TBB**, gated by CMake option `ENABLE_TBB` (default `TRUE`), and `tbb::parallel_for` appears in exactly: `PCCEncoder.cpp` (5), `PCCPatchSegmenter.cpp` (6), `PCCNormalsGenerator.cpp` (3), `PCCCodec.cpp` (2), `PCCGroupOfFrames.cpp` (2). **[V]**
2. **TMC2 already reports a free CPU-vs-HEVC time split** — see §5. You get the project's headline number on run #1 with no code edits.
3. **The default build makes that split collapse to zero**, and you must change one parameter to recover it — see §5.3. This is the single most important configuration decision in your project.

---

## 1. Verified execution order (from `PCCEncoder::encode`)

`PCCEncoder::encode()` is at `source/lib/PccLibEncoder/source/PCCEncoder.cpp:71`. Signature: **[V]**

```cpp
int PCCEncoder::encode( const PCCGroupOfFrames& sources, PCCContext& context, PCCGroupOfFrames& reconstructs )
```

Top-level call sequence, in literal source order, with the comments TMC2's own authors wrote: **[V]**

| # | Source comment in `encode()` | Call |
|---|---|---|
| 1 | `// Segmentation` | `generateSegments( sources, context )` |
| 2 | `// Init context and tiles` | `params_.initializeContext( context )` |
| 3 | `// Segment Placement` | `placeSegments( sources, context )` |
| 4 | `// updatePartitionInformation` | `placeTiles(...)` / `replaceFrameContext(...)` (conditional) |
| 5 | `// GENERATE OCCUPANCY MAP` | `generateOccupancyMap( context, true )` |
| 6 | `// ENCODE OCCUPANCY MAP` | `generateOccupancyMapVideo(...)` then `videoEncoder.compress(...)` |
| 7 | — | `generateBlockToPatchFromOccupancyMapVideo(...)` |
| 8 | `// Generate GEOMETRY IMAGE & dilation` | `generateGeometryVideo( sources, context )` |
| 9 | `// ENCODE GEOMETRY IMAGE` | `videoEncoder.compress(...)` (D0; optionally D1) |
| 10 | `// RECONSTRUCT POINT CLOUD GEOMETRY` | `generatePointCloud(...)` per frame/tile |
| 11 | `// GENERATE ATTRIBUTE` | `generateAttributeVideo( sources, reconstructs, context, params_ )` |
| 12 | `// ATTRIBUTE IMAGE PADDING` | `dilate` / `dilateSmoothedPushPull` / `dilateHarmonicBackgroundFill` |
| 13 | — | `videoEncoder.compress(...)` (attribute) |
| 14 | — | `createPatchFrameDataStructure( context )` → atlas/metadata |

**Critical structural fact for your profiling design:** the pipeline is **not** one frame-at-a-time loop. It is **stage-major over a whole Group-Of-Frames** (`groupOfFramesSize_ = 32` by default **[V]**). Segmentation runs for all 32 frames, *then* occupancy for all 32, *then* geometry for all 32. So a per-stage probe naturally yields **one measurement per stage per GOF**, each covering 32 frames — which is excellent news for energy measurement (§7), because every stage is already aggregated into a long interval.

Note also: **occupancy is encoded before geometry images are generated** (step 6 before step 8), because geometry generation consumes the *reconstructed* occupancy map. And **geometry is fully encoded and the cloud reconstructed (step 10) before attributes are generated (step 11)**, because attribute transfer needs the reconstructed geometry. These data dependencies mean you cannot reorder or independently time stages by skipping them.

---

## 2. Stage-by-stage: computation, cost drivers, parallelism

### Group A — Patch generation (inside `PCCPatchSegmenter3::compute`)

Entry: `PCCEncoder::generateSegments` (GOF variant) → per-frame `generateSegments` → `segmenter.compute(...)`. The per-frame variant does: **[V]**
```cpp
PCCPatchSegmenter3 segmenter;
segmenter.setNbThread( params_.nbThread_ );
segmenter.compute( source, frame.getFrameIndex(), segmenterParams, patches,
                   frame.getSrcPointCloudByPatch(), distanceSrcRec );
```

`compute()` is at `PCCPatchSegmenter.cpp:53`. **It already prints a human-readable marker before every sub-stage** — these strings are your zero-cost stage boundaries: **[V]**

| Sub-stage | TMC2 stdout marker | Function | Cost drivers | Parallel |
|---|---|---|---|---|
| **A0. Voxelisation** (optional) | `"  Converting points to voxels... "` | `convertPointsToVoxels` (`:152`) | N points; `geometryBitDepth3D_`; `voxelDimensionGridBasedSegmentation_` | no `parallel_for` in this fn **[V]** |
| **A1. KD-tree build** | (none — folded into next marker) | `PCCKdTree kdtree( geometryVox )` | N points | `PCCKdTree.cpp` has 0 `parallel_for` **[V]** |
| **A2. Normal estimation** | `"  Computing normals for original point cloud... "` | `PCCNormalsGenerator3::compute` | N × `nnNormalEstimation_` (kNN count); surface noise | **yes**, 3× `tbb::parallel_for` **[V]** |
| **A3. Initial segmentation** | `"  Computing initial segmentation... "` | `initialSegmentation` (`:217`/`:226`) | N points; `orientationCount` (6/10/18) | **[I]** cheap O(N·K) dot products |
| **A4. Refine segmentation** | `"  Refining segmentation (grid-based)... "` **or** `"  Refining segmentation... "` | `refineSegmentationGridBased` (`:1386`) / `refineSegmentation` (`:1322`) | N × `maxNNCountRefineSegmentation_` × `iterationCountRefineSegmentation_` — **a product of three terms, so this is the classic hot spot** | **yes** (segmenter has 6× `parallel_for`) **[V]** |
| **A5. Apply voxel data back** (optional) | `"  Applying voxels' data to points... "` | `applyVoxelsDataToPoints` (`:183`) + `kdtree.init( geometry )` | N points | **[I]** |
| **A6. Patch segmentation / connected components** | `"  Patch segmentation... "` | `segmentPatches` (`:542`, ~780 lines — the largest function) | N; surface complexity → **number of patches**; `minPointCountPerCCPatchSegmentation_`; `maxNNCountPatchSegmentation_`; `surfaceThickness_` | **yes** **[V]** |

Two branch flags you must log, because they switch *which* algorithm runs: `gridBasedSegmentation_` (default **false**) and `gridBasedRefineSegmentation_`. **[V]** Grid-based refine is the published fast path; with the default you get the slower exhaustive kNN refine.

Other segmenter functions reachable from `segmentPatches`: `computeAdjacencyInfo` (`:267`), `computeAdjacencyInfoInRadius` (`:293`), `computeAdjacencyInfoDist` (`:320`), `resampledPointcloud` (`:362`), `getPatchSurfaceThickness` (`:472`), `generatePatchD0` (`:1700`), `separateHighGradientPoints` (`:1572`), `calculateGradient` (`:1758`), `determinePatchOrientation` (`:1687`). **[V]**

### Group B — Packing / placement (`PCCEncoder::placeSegments`)

Verified call sites inside `placeSegments`: **[V]**
- `generateTilesFromImage` / `generateTilesFromSegments` (tiling)
- `generateScaledGeometry( tile )` — if `levelOfDetailX_/Y_ > 1`
- `refineOccupancyMap( tile )` — if `occupancyMapRefinement_`
- **First frame or unconstrained packing:** `packFlexible( tile, packingStrategy_, ... )` if `packingStrategy_ < 2`, else `packTetris( tile, ... )`
- **Subsequent frames (temporal consistency):** `spatialConsistencyPackFlexible(...)` or `spatialConsistencyPackTetris(...)`, preceded by `findMatchesForGlobalTetrisPacking( tile, prevTile )` when `globalPatchAllocation_ == 2`
- **Global allocation (GPA):** `performDataAdaptiveGPAMethod( context, tileIdx, ... )` if `globalPatchAllocation_ == 1`; `doGlobalTetrisPacking(...)` if `== 2`

Cost drivers: **number of patches** (dominant — packing is a 2D bin-packing search, superlinear in patch count), patch area distribution, atlas width/height, `safeGuardDistance_`, and `globalPatchAllocation_` (GPA does cross-frame matching over the GOF, so cost also scales with GOF size). Not point count directly. **[I]**
Parallelism: **[I]** I found no `parallel_for` in the packing functions; treat packing as single-threaded. This matters — it will not benefit from `nbThread`, which is a clean, publishable scaling result.

### Group C — Occupancy map

- **C1. Build full-resolution occupancy:** `generateOccupancyMap( PCCContext&, bool copyToFrame )` loops frames → tiles → `generateOccupancyMap( tile )`, plus `modifyOccupancyMapEOM( tile )` if `enhancedOccupancyMapCode_`, then blits tile maps into the frame map. **[V]**
- **C2. Downscale to video resolution:** `generateOccupancyMapVideo( imageWidth, imageHeight, occupancyMap, videoFrameOccupancyMap )`. Verified mechanism: `blockSize0 = occupancyResolution_ / occupancyPrecision_`, i.e. **16/4 = 4** with defaults (`occupancyResolution_ = 16`, `occupancyPrecision_ = 4`) **[V]**. It is a 4-deep nested loop over the atlas marking a block "full" if any pixel is occupied.
- Cost driver: **atlas area** (W×H), not N. This is the key reason to log atlas dimensions as a content variable.
- Other related: `modifyOccupancyMap`, `preFilterOccupancyMap`, `refineOccupancyMap`, `markRawPatchLocationOccupancyMapVideo`. **[V]**

### Group D — Geometry image generation + padding

`generateGeometryVideo( const PCCGroupOfFrames&, PCCContext& )`. Verified body: per frame, resize the video, then per map `f`: **[V]**
```cpp
generateIntraImage( frameInfos[i], f, geoImage );
dilate3DPadding( sources[i], frameInfos[i], frame, geoImage, videoOccupancyMap.getFrame( i ) );
```
- `generateIntraImage( PCCAtlasFrameContext&, size_t mapIndex, PCCImageGeometry& )` — projects patch depths into the atlas. **[V]**
- `dilate3DPadding(...)` + helper `adjustDepth3DPadding(...)` — background fill. **[V]**
- Variants: `singleMapPixelInterleaving_` interleaves two maps by `(x+y)%2`; `multipleStreams_` emits D0/D1 separately with `predictGeometryFrame`; `dilateGroupGeometryVideo` averages D0/D1 in unoccupied pixels. **[V]**
- Also here: `resizeGeometryVideo`, `resizeTileGeometryVideo`, `relocateTileGeometryVideo`, `generateRawPointsGeometryVideo/Image`, `generateScaledGeometry`. **[V]**
- Cost drivers: **atlas area × mapCount**; padding mode. `mapCountMinus1_` directly doubles this stage. **[I]**

### Group E — Attribute (texture) image generation + padding

- `generateAttributeVideo( const PCCGroupOfFrames& sources, PCCGroupOfFrames& reconstructs, PCCContext&, params )` plus a per-tile overload returning `size_t`. **[V]**
- **Padding** is a `switch( params_.attributeBGFill_ )` over three verified kernels: **[V]**
  - `0` → `dilate(...)` (simple)
  - `1` → `dilateSmoothedPushPull(...)` (uses `pushPullMip`, `pushPullFill`, `createCoarseLayer`, `mean4w`)
  - `2` → `dilateHarmonicBackgroundFill(...)` (uses `regionFill(...)` — a sparse-matrix Poisson solve; note the `SparseMatrix`/conjugate-gradient scaffolding at the top of `PCCEncoder.h`, lines 60–103)
  - `≥3` → `"Warning: no attribute padding applied!"`
- Plus `groupDilation_` averaging across two maps. **[V]**
- **This padding block is the one place TMC2 already wraps in its own stopwatch** — `PCCEncoder.cpp:352`: `pcc::chrono::Stopwatch<std::chrono::steady_clock> clockPadding;` **[V]** Confirms the TMC2 authors themselves considered attribute padding expensive enough to time. It is also wrapped in `tbb::parallel_for` over frames when TBB is on. **[V]**
- Cost drivers: atlas area × mapCount; `attributeBGFill_` mode (harmonic ≫ push-pull > simple). Attribute transfer additionally depends on N and on nearest-neighbour search in the reconstructed cloud. **[I]**

### Group F — Video sub-encoding (occupancy, geometry, attribute)

`PCCVideoEncoder::compress(...)` in `PCCVideoEncoder.cpp`, called 3–6× per GOF from `encode()`. Verified parameters include `encoderPath_`, `codecId`, QP, config file, `internalBitDepth`, and `keepIntermediateFiles`. **[V]** Internally: optional RGB→YUV conversion (`video.write( srcRgbFileName/srcYuvFileName )` when keeping intermediates), encode, then optional reconstruction write-back. **[V]**

Cost drivers: atlas area × frame count × mapCount, QP, and the HEVC config (AI vs RA, SCM tools). Essentially independent of N except through atlas size. **[I]**

### Group G — Atlas / metadata bitstream

`createPatchFrameDataStructure( PCCContext& )` and the per-tile overload; SEI builders `createGeometrySmoothingSei`, `createAttributeSmoothingSei`, `createCodecComponentMappingSei`, `createHashSEI`; logging `createHlsAtlasTileLogFiles`. Writing is in `PccLibBitstreamWriter`. **[V]**
Cost: **[I]** negligible (patch-count-proportional syntax writing). Expect ≪1%. Group it away; do not try to measure its energy.

### Group H — In-loop reconstruction + smoothing (encoder-side decoder)

In `encode()` under `// RECONSTRUCT POINT CLOUD GEOMETRY`: `setGeneratePointCloudParameters`, `context.allocOneLayerData()`, then per frame/tile `generatePointCloud( tileReconstrct, context, frameIdx, tileIdx, gpcParams, partitions[frameIdx], false )`, and `pointLocalReconstructionSearch(...)` when `pointLocalReconstruction_` is on. **[V]**

`generatePointCloud` and the smoothing kernels live in **`source/lib/PccLibCommon/source/PCCCodec.cpp`** (shared encoder/decoder, 2× `tbb::parallel_for`) **[V]**. This is a commonly-missed cost: the encoder runs a decoder. `pointLocalReconstructionSearch` is an RDO-style search and is **[I]** potentially very expensive when enabled; `pointLocalReconstruction_` is one of your highest-leverage factors.

---

## 3. What dominates? Evidence, and how to reconcile the contradictory literature

Your task calls this the central expected finding, so here is the evidence honestly — **the literature appears to contradict itself, and resolving that contradiction is itself a publishable contribution for your report.**

### Claim 1 — HEVC dominates total time
Liu et al., *A Comprehensive Study and Comparison of Core Technologies for MPEG 3D Point Cloud Compression* (IEEE Trans. Broadcasting; arXiv 1912.09674). I extracted their Table II text directly from the PDF: **[L, verified by direct PDF text extraction]**

> "the average coding time of TMC13 and TMC2 are 8.28 and 7443.66 seconds respectively, when the geometry and color are losslessly compressed. **The high complexity of TMC2 is mainly due to the complexity of the HEVC encoder.**"

Their measured TMC2 Case-1 coding times (seconds), on an **Intel Core i7-8700K @3.7 GHz, 64 GB, Windows 10**, TMC2 V5/V6:

| Sequence | TMC2 time (s) | TMC13 (s) |
|---|---|---|
| Andrew | 50.98 | 2.30 |
| Ricardo | 38.24 | 1.66 |
| David | 58.09 | 2.64 |
| Phil | 67.40 | 3.03 |
| Sarah | 51.16 | 2.40 |
| Longdress vox10 1300 | 177.87 | 7.10 |
| Loot vox10 1200 | 159.74 | 6.44 |
| Redandblack vox10 1550 | 161.09 | 6.13 |
| Soldier vox10 0690 | 219.87 | 8.73 |
| Queen 0200 | 186.66 | 8.00 |
| Egyptian mask vox12 (sparse) | 4598.19 | 2.80 |
| Staue Klimt vox12 | 11143.30 | 5.07 |
| Facade 00009 vox12 | 13938.20 | 15.83 |
| Frog 00067 vox12 | 21472.60 | 35.07 |
| Arco Valentino Dense vox12 | 33309.60 | 14.91 |
| Shiva 00035 vox12 | 33465.60 | 10.37 |
| **Average** | **7443.66** | **8.28** |

Two things to take from this table beyond the headline. First, these are *lossless* runs — the most HEVC-heavy operating point, so the HEVC share is an upper bound. Second, note the enormous spread: the dense "8i"-style sequences (Longdress, Loot, Soldier ≈ 160–220 s) versus the sparse vox12 ones (4,600–33,500 s). **Sparse clouds explode because V-PCC must allocate a huge, mostly-empty 2D atlas** — the paper says exactly this ("TMC2 requires to generate a large 2D plane for large scale sparse point clouds"). This is a direct, strong prediction your cost model can test: **atlas area, not point count, is the dominant predictor.** Pick your 4 sequences to span this axis deliberately.

### Claim 2 — Patch generation dominates "self" time
From the *Improved Patch Packing and Refining Segmentation for the V-PCC Standard* line of work (Appl. Sci. 14(4):1405): **[L, via search-result extraction — I could NOT fetch the full text; MDPI returned HTTP 403, so treat the exact wording as second-hand]**

> "the patch image generation process ... accounting for about **70% of the encoder's self-running time** in **TMC2 v13.0**."

### Claim 3 — the number that reconciles them
From *Tool Space Exploration of the V-PCC Patch Generation for Practical Point Cloud Encoding* (PCS 2024, DOI 10.1109/PCS60826.2024.10566350): **[L, second-hand via search; IEEE blocked both PDF and abstract fetches — 418/403]**

> "in the V-PCC encoder, the patch generation **self-time accounts for on average 15.9% and a maximum of 48.2% of the total encoding time**."

### The reconciliation — and why it is an instrumentation artefact, not a disagreement

These are not in conflict; they measure different denominators, and the distinction is **exactly** TMC2's `user.self` vs `user.children` split (§5):

- **"self time"** = CPU burned inside the `PccAppEncoder` process = the point-cloud-specific preprocessing.
- **"total time"** = self + the **child HEVC process**.

So: patch generation is ~70% *of the preprocessing*, and preprocessing is ~15.9% *of the whole run* ⇒ patch generation ≈ **0.70 × 0.159 ≈ 11%** of total encode time, with the HEVC sub-encoder taking roughly **~84%** on average. **[I — my arithmetic combining two second-hand sources]**

### Your defensible expected finding

**[I]** State it as a conditional, not a constant: *video sub-encoding dominates (order 60–90% of total CPU time), the single largest point-cloud-specific stage is patch generation (dominated by refine-segmentation and connected-components), and the split moves systematically with QP, `mapCount`, atlas occupancy and sparsity.* Because it is a *ratio of two measured quantities*, you can report it with a proper CI — which is precisely what Annex C demands. And because no single published source gives this split on a 15 W mobile part, **your measurement is a genuine contribution, not a replication.**

Be explicit about the three caveats: (a) the 70% and 15.9% figures are second-hand (paywalled), (b) they come from TMC2 v13/v18-era code while you run v25, and (c) i7-8700K/desktop ≠ i5-1145G7/15 W. On a 4-core 15 W part that thermally throttles, the HEVC share may rise further, since HEVC is the most sustained-load stage. **Note this as a confound, not a finding, unless you log clock frequency.**

---

## 4. Where to put timers — concrete, verified anchors

All paths relative to `source/lib/PccLibEncoder/source/`.

| Stage | File : symbol | Verified? |
|---|---|---|
| Whole encode | `PCCEncoder.cpp:71` `PCCEncoder::encode` | [V] |
| Patch generation (all frames) | `PCCEncoder.cpp` `generateSegments(const PCCGroupOfFrames&, PCCContext&)` | [V] |
| Patch generation (one frame) | `PCCEncoder.cpp` `generateSegments(const PCCPointSet3&, PCCAtlasFrameContext&, const PCCPatchSegmenter3Parameters&, size_t, float&)` | [V] |
| Segmenter sub-stages | `PCCPatchSegmenter.cpp:53` `compute`; `:152` `convertPointsToVoxels`; `:183` `applyVoxelsDataToPoints`; `:217`/`:226` `initialSegmentation`; `:542` `segmentPatches`; `:1322` `refineSegmentation`; `:1386` `refineSegmentationGridBased` | [V] |
| Normal estimation | `PCCNormalsGenerator.cpp` `PCCNormalsGenerator3::compute` | [V] |
| Packing / placement | `PCCEncoder.cpp` `placeSegments`; `packFlexible`; `packTetris`; `spatialConsistencyPackFlexible`; `spatialConsistencyPackTetris`; `findMatchesForGlobalTetrisPacking`; `performDataAdaptiveGPAMethod`; `doGlobalTetrisPacking` | [V] |
| Tiling | `PCCEncoder.cpp` `generateTilesFromImage`, `generateTilesFromSegments`, `placeTiles`, `replaceFrameContext` | [V] |
| Occupancy build | `PCCEncoder.cpp` `generateOccupancyMap(PCCContext&, bool)` and `generateOccupancyMap(PCCFrameContext&)` | [V] |
| Occupancy downscale | `PCCEncoder.cpp` `generateOccupancyMapVideo(size_t, size_t, std::vector<uint32_t>&, PCCImageOccupancyMap&)` | [V] |
| Geometry image gen | `PCCEncoder.cpp` `generateGeometryVideo`, `generateIntraImage`, `predictGeometryFrame` | [V] |
| Geometry padding | `PCCEncoder.cpp` `dilate3DPadding`, `adjustDepth3DPadding`, `dilateGroupGeometryVideo` | [V] |
| Attribute image gen | `PCCEncoder.cpp` `generateAttributeVideo` (both overloads) | [V] |
| Attribute padding | `PCCEncoder.cpp` `dilate`, `dilateSmoothedPushPull`, `dilateHarmonicBackgroundFill`, `regionFill`, `pushPullMip`, `pushPullFill`, `createCoarseLayer` | [V] |
| **Video sub-encode** | `PCCVideoEncoder.cpp` `PCCVideoEncoder::compress` — **one probe here captures all of occupancy+geometry+attribute HEVC; switch on `PCCVideoType`** | [V] |
| Reconstruction / smoothing | `../../PccLibCommon/source/PCCCodec.cpp` `generatePointCloud`; `PCCEncoder.cpp` `pointLocalReconstructionSearch` | [V] |
| Atlas / metadata | `PCCEncoder.cpp` `createPatchFrameDataStructure`, `create*Sei`, `createHashSEI` | [V] |

**Not verified / do not assume:** the task brief's example name `generateGeometryVideo` **is** real [V], but `PCCPatchSegmenter` is actually the class **`PCCPatchSegmenter3`** in file `PCCPatchSegmenter.cpp` [V]. I did not open `PCCCodec.cpp` line-by-line, so exact line numbers for `generatePointCloud` are unverified. I did not verify the internals of `PCCVideoEncoder::compress` beyond its parameter list and the `keepIntermediateFiles` write sites.

### Recommended probe technique

Reuse TMC2's own timer rather than importing anything — it is already included in `PCCEncoder.cpp` (line 45: `#include "PCCChrono.h"` **[V]**):

```cpp
pcc::chrono::Stopwatch<std::chrono::steady_clock> sw;   // wall clock, steady
pcc::chrono::StopwatchUserTime                   swu;   // user self + children
```

Emit one CSV line per (GOF, stage) with: stage name, wall ns, user-self ns, user-children ns, plus the content variables (N, atlas W/H, patch count, frame count, mapCount) and the parameters (QP, `nbThread_`, `occupancyPrecision_`, `attributeBGFill_`, `globalPatchAllocation_`, `pointLocalReconstruction_`, `gridBasedSegmentation_`). Flush with a git commit hash. That single CSV is your whole dataset and satisfies Annex C's artifact requirement.

---

## 5. Existing instrumentation — use it before touching any code

### 5.1 Built-in process timers [V]
`PccAppEncoder.cpp:1133–1148` already produces the headline split:
```cpp
pcc::chrono::Stopwatch<std::chrono::steady_clock> clockWall;
pcc::chrono::StopwatchUserTime                    clockUser;
clockWall.start();
int ret = compressVideo( encoderParams, metricsParams, clockUser );
clockWall.stop();
...
std::cout << "Processing time (wall): "           << totalWall      / 1000.0 << " s\n";
std::cout << "Processing time (user.self): "      << totalUserSelf  / 1000.0 << " s\n";
std::cout << "Processing time (user.children): "  << totalUserChild / 1000.0 << " s\n";
std::cout << "Peak memory: " << getPeakMemory() << " KB\n";
```
**`user.self` = point-cloud preprocessing; `user.children` = external video encoder.** That is literally the project's central ratio, printed for free, plus peak memory for a bonus axis.

### 5.2 Windows child-time accounting is real and correct [V]
`PCCSystem.cpp` implements `pcc::system()` on `_WIN32` with `CreateProcessW` → `WaitForSingleObject` → `GetProcessTimes`, accumulating child user time into `pcc::chrono::detail::g_cumulative_time_children`. The in-source comment states the caveat precisely: *"a first order approximation may be made if a process launches a child process that does not itself create any further child processes."* HM satisfies that. So `user.children` is trustworthy on your Windows 11 target.

### 5.3 THE TRAP — default build makes `user.children` identically zero [V]

`CMakeLists.txt` defaults: `USE_HMLIB_VIDEO_CODEC TRUE`, `USE_HMAPP_VIDEO_CODEC TRUE`, `ENABLE_TBB TRUE`. And `PCCVirtualVideoEncoder<T>::getDefaultCodecId()` resolves **HMLIB first**:
```cpp
#ifdef USE_HMLIB_VIDEO_CODEC
  return HMLIB;
#endif
```
with `PCCEncoderParameters.cpp:114–116` assigning that default to occupancy/geometry/attribute codec ids.

**Consequence:** by default HEVC is linked **in-process**, so its cost lands in `user.self` and `user.children == 0`. The free split vanishes.

**Fix — and make it an explicit experimental factor:** build with HM as an external application and set `codecId = 1` (`HMAPP`) plus `videoEncoderOccupancyPath` / `videoEncoderGeometryPath` / `videoEncoderAttributePath`. Then the HEVC cost is isolated in `user.children` with **zero source modification.** Note `doc/README.build.md` has an inconsistency: line 72 says HMAPP ⇒ `codecId = 1` (consistent with the enum `HMAPP = 1` **[V]**), but line 74 says HMLIB ⇒ `codecId = 3`, whereas the enum gives `HMLIB = 4` and `JMLIB = 3` **[V]**. **Trust the enum, not the README**, and verify at runtime.

**Measure both builds.** HMLIB-vs-HMAPP is a legitimate, cheap, and interesting comparison: it quantifies the I/O and process-spawn overhead of the file-based pipeline (YUV dumps, process creation) versus in-process encoding — and it gives you your **naive baseline vs strong baseline** pair that Annex C mandates, essentially for free.

### 5.4 Other existing facilities [V]
- **`keepIntermediateFiles`** (default `false`): dumps RGB/YUV/bin. Confirmed write sites at `PCCVideoEncoder.cpp:349, 357, 398, 412, 414`. Use it **once** to inspect atlases and confirm your atlas-area variable, then **turn it off** — it adds large disk writes that would pollute energy measurements on a laptop SSD. (It is, separately, a nice disk-energy micro-experiment.)
- **`nbThread` default = 1** [V] (`PCCEncoderParameters.cpp:137`). Important: the out-of-the-box run is effectively **single-threaded for the TBB-parallel stages**, which makes the baseline cleaner but is *not* the fastest configuration. `nbThread` is your main parallelism factor; sweep it 1/2/4/8 on your 4C/8T part.
- **`PCCLogger`** [V] (`PCCLogger.h:42`) emits `LOG_DESCR .txt`, `LOG_TRACE .trc`, `LOG_HLS`, `LOG_ATLAS _atlas_log.txt`, `LOG_TILES _tile_log.txt`, `LOG_PCFRAME`, `LOG_RECFRAME`, `LOG_PICTURE`, `LOG_BITSTRMD5`, `LOG_PATCH`, `LOG_SEI`, `LOG_CODEC`. The atlas/tile/patch logs give you **patch counts and tile geometry per frame — your cost-model regressors, for free.**
- **Per-stage stdout markers** — the `std::cout` strings in `compute()` (§2 Group A) and `printf("generateOccupancyMap frame %zu: entireFrameSize:%zux%zu\n", ...)` plus the `****TileInfo***Summary***` block (which prints per-tile `patchCount`, `regPoints`, `rawPatch`, `rawPoints`, `eomPatch`, `eomPoints`) **[V]**. **A timestamping stdout wrapper gives you a complete first-pass per-stage profile with no recompilation at all.** Do this on day one.
- **PAPI hooks** [V]: `ENABLE_PAPI_PROFILING` (default `FALSE`) with `PAPI_PROFILING_INITIALIZE` / `PAPI_PROFILING_RESULTS` macros (`PCCCommon.h:263–303`) reporting instructions, cycles, L2/L3 accesses, L1/L2 misses. **Not usable on Windows** — PAPI is Linux-centric. Record as rejected with a reason.
- **Trace options** [V]: `BITSTREAM_TRACE`, `CODEC_TRACE`, `SEI_TRACE` (all default `FALSE`), `CONFORMANCE_TRACE` (`TRUE`). `TRACE_PICTURE(...)` calls are visible in `encode()`. Keep all traces **off** for timed runs — they are heavy I/O and will corrupt energy numbers.

### 5.5 Build feasibility on your target machine — a real risk [V]
`cmake_minimum_required(VERSION 3.17)`, `CMAKE_CXX_STANDARD 14`, project languages `CXX C`. Your machine has **no cmake, no MSVC `cl`, no gcc/g++, no ninja, no make** and an unverified WSL. `dependencies/` in my sparse clone was **empty**, and I found **no `ExternalProject`/`FetchContent`/`GIT_REPOSITORY`** in the top-level or dependencies CMake — so **TBB and HM are not auto-downloaded**; `doc/README.build.md` documents cloning HM manually from `https://vcgit.hhi.fraunhofer.de/jvet/HM.git` into `dependencies/HM-16.20+SCM-8.8` and applying `dependencies/hm-modification/pcc_me-ext_and_namespace_for_HM-16.20+SCM-8.8.patch`.

**Budget real time for toolchain setup before any measurement.** You need: VS 2022 Build Tools (MSVC + Windows SDK), CMake ≥3.17, and a built HM. Two people, limited time — **this is your schedule risk, not the profiling itself.** Mitigations, in order of preference: (1) MSVC Build Tools + CMake, build HM and TMC2, run natively on Windows so your battery/RAPL measurements match the declared reference machine; (2) `ENABLE_TBB=FALSE` to drop the TBB dependency and fix `nbThread=1` — this *shrinks your experimental design* (no thread-scaling factor) but is a legitimate documented scope reduction; (3) WSL2 — **avoid for energy work**, since the VM layer breaks the clean mapping between the process and host power counters and would undermine your Annex C energy perimeter.

---

## 6. Energy measurement on the i5-1145G7 — a warning that shapes §7

Your brief asks for a "1 ms-resolution counter," so be precise about what you actually have on Tiger Lake under Windows 11:

- **No `nvidia-smi`** (Iris Xe), as your brief says.
- **Intel RAPL** (CPU package energy, ~1 ms update, ~61 µJ granularity) is the right instrument, but on Windows it is **not** exposed by a standard CLI. Reaching it needs a signed MSR driver or Intel Power Gadget (discontinued) / `pcm`. **Verify access early** — this is a go/no-go for package-level energy.
- **Battery-based whole-system energy** is the reliable Windows fallback: Win32 `GetSystemPowerStatus` / WMI `Win32_Battery`, or `powercfg /batteryreport` (which reports energy drain but at **coarse, ~minutes granularity**).

**Implication for your protocol:** if you fall back to battery, your effective resolution is **seconds-to-minutes, not 1 ms**. Then **per-stage energy is simply not directly measurable** — and the correct, defensible response is exactly the subject's fallback: measure **per-stage *time*** with the fine-grained timers, measure **whole-run energy** on the battery counter, and build the energy model as `energy ≈ Σ (stage_time × stage_power)`, where stage power is estimated from **long single-stage-dominant runs**. Annex C's "explicitly separate active vs idle vs whole-system" then becomes mandatory: measure idle draw for ≥10 min, subtract it, and state plainly that your perimeter is **whole machine (battery), not CPU package**.

Design each configuration to run **long enough to be measurable** — target **≥60 s per repetition**, with an idle baseline before/after each. On a 15 W laptop also **log CPU frequency and temperature**; thermal throttling across a long randomized run is a genuine threat to validity, and it belongs in your "Menaces à la validité" section.

---

## 7. Recommended stage grouping (7 groups)

Chosen so each group is (a) a real boundary in `encode()`, (b) long enough to measure, and (c) driven by a *distinct* cost variable — which is what makes the cost model identifiable rather than collinear.

| # | Group | Covers | Probe point | Primary cost driver |
|---|---|---|---|---|
| **G1** | **Patch generation** | voxelisation, KD-tree, normals, initial seg, refine seg, patch seg | `generateSegments` (GOF) | N × kNN × iterations |
| **G2** | **Packing & placement** | tiling, packFlexible/Tetris, spatial consistency, GPA | `placeSegments` (+ `placeTiles`) | **patch count** |
| **G3** | **Occupancy generation** | full-res build, EOM mod, downscale, block-to-patch | `generateOccupancyMap` + `generateOccupancyMapVideo` + `generate*BlockToPatch*` | atlas area |
| **G4** | **Geometry image + padding** | `generateIntraImage`, `dilate3DPadding`, scaling, raw-points images | `generateGeometryVideo` | atlas area × mapCount |
| **G5** | **Attribute image + padding** | attribute transfer, dilate / push-pull / harmonic, group dilation | `generateAttributeVideo` + padding block | atlas area × mapCount, fill mode |
| **G6** | **Video sub-encoding** | HEVC for occupancy + geometry + attribute | all `PCCVideoEncoder::compress` calls (tag by `PCCVideoType`) | atlas area × frames, QP |
| **G7** | **Reconstruction, smoothing & bitstream** | `generatePointCloud`, PLR search, smoothing, atlas/SEI/bitstream writing | reconstruction loop + `createPatchFrameDataStructure` | N, patch count |

Rationale for the groupings that merge things:
- **G3 merges build+downscale** because the downscale is a tight 4-deep loop over the atlas — **[I]** almost certainly single-digit ms, far below any energy counter's resolution.
- **G7 merges reconstruction with metadata** because the atlas/SEI/bitstream work is **[I]** negligible alone; attaching it to reconstruction keeps the interval measurable while leaving ~0 unattributed time.
- **G1 stays monolithic for energy** but you should still record its **six internal sub-timers for *time* only** (the stdout markers make this nearly free). That is the honest expression of the subject's fallback: fine granularity where timers permit, coarse grouping where the energy counter rules.
- **G6 must stay separate at all costs** — it is the project's headline quantity and, per §3, likely the largest single group.

Sanity-check the grouping with a **closure test**: Σ(G1…G7) should recover the wall time from `PccAppEncoder` to within a few percent. Report the residual explicitly as "unattributed" — an auditable completeness check that reviewers respect, and a cheap way to catch a misplaced probe.

---

## 8. Honest limits of this report

- **Verified [V]:** all file names, class names, function signatures, call order, default parameter values, TBB-not-OpenMP, the built-in `Stopwatch`/`StopwatchUserTime` reporting, Windows child-time accounting, the HMLIB default-codec trap, logger types, CMake options, and the Liu et al. timing table (extracted from the PDF myself).
- **Inferred [I]:** cost-driver attributions, relative stage magnitudes, packing being single-threaded, and the ~11% / ~84% arithmetic in §3.
- **Second-hand [L], could not fetch full text:** the "70% of self-running time" (MDPI 403) and "15.9% / 48.2% self-vs-total" (IEEE 418/403) figures, and the uvgVPCCenc "26 fps / 700× faster than TMC2 on an i7-12700" claim (ACM 403, ResearchGate 403). **Get these through your university's IEEE/MDPI subscription before citing them in the report**, and quote them as reported-by-others until you do.
- The uvgVPCCenc "700×" figure is **not** a per-stage breakdown and should not be used as one; it compares a different, optimised encoder against TMC2 end-to-end.

**Sources:**
- [MPEGGroup/mpeg-pcc-tmc2 (release-v18.0 tree)](https://github.com/MPEGGroup/mpeg-pcc-tmc2/tree/release-v18.0)
- [mpeg-pcc-tmc2 README](https://github.com/MPEGGroup/mpeg-pcc-tmc2/blob/master/README.md)
- [mpeg-pcc-tmc2 README.build.md](https://github.com/MPEGGroup/mpeg-pcc-tmc2/blob/master/doc/README.build.md)
- [mpeg-pcc-tmc2 README.options.md](https://github.com/MPEGGroup/mpeg-pcc-tmc2/blob/master/doc/README.options.md)
- [Liu et al., A Comprehensive Study and Comparison of Core Technologies for MPEG 3D Point Cloud Compression (arXiv 1912.09674)](https://arxiv.org/pdf/1912.09674)
- [Improved Patch Packing and Refining Segmentation for the V-PCC Standard (Appl. Sci. 14(4):1405)](https://www.mdpi.com/2076-3417/14/4/1405)
- [Tool Space Exploration of the V-PCC Patch Generation for Practical Point Cloud Encoding (PCS 2024)](https://ieeexplore.ieee.org/abstract/document/10566350)
- [uvgVPCCenc: Practical Open-Source Encoder for Fast V-PCC Compression](https://dl.acm.org/doi/pdf/10.1145/3712676.3718336)
- [ultravideo/uvgVPCCenc](https://github.com/ultravideo/uvgVPCCenc)
- [An overview of ongoing point cloud compression standardization activities: V-PCC and G-PCC](https://www.emerald.com/atsip/article/9/1/1/1349680/An-overview-of-ongoing-point-cloud-compression)
- [MPEG PCC software page](https://mpeg-pcc.org/index.php/software/)

Local artifacts: TMC2 source clone at `C:\tmp\tmc2probe` (commit `d47e6ce879206b8a7881ecabce9e1ad2e8254a38`); extracted paper text at `C:\Users\abdel\.claude\projects\c--Users-abdel-OneDrive-Desktop-Master-S3-2--Traitement-De-Donn-es-Multim-dia-Avanc--Project\d4d0139b-2b98-4728-8394-733b87db62c2\tool-results\cs.txt`.