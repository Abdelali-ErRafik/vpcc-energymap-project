I have the complete picture. Report below.

---

# S1 — V-PCC EnergyMap: Test Sequence Selection Report

All links below were **probed live on 2026-10-06** with HTTP HEAD; byte sizes are the actual `Content-Length` returned, not quoted figures.

## 0. One blocking issue you must read first (affects dataset choice)

The *canonical* V-PCC reference software, **mpeg-pcc-tmc2**, cannot be built on your machine as currently provisioned. Its README mandates `cmake .. && cmake --build .` plus MSVC/g++, and its CMake auto-clones and patches **HM** (HEVC reference encoder) and **HDRTools**. You have no cmake, no compiler, no make/ninja. Budget a day for the toolchain (CMake + Visual Studio Build Tools, both free) **before** committing to a sequence list, because the fallback encoder changes which dataset is optimal:

| Path | Toolchain | Implication for dataset |
|---|---|---|
| **A. TMC2** (canonical, recommended) | CMake + MSVC Build Tools + HM + HDRTools | Any CTC sequence. `cfg/sequence/*.cfg` gives you the official per-sequence parameters. |
| **B. uvgVPCCenc** (Ultra Video Group) | CMake + g++, **Linux only** (Windows not supported) — needs WSL2, whose status you flagged as unverified | Favours UVG-VPC; its own presets are built for vox9/10/11 |

Path A is the defensible one for a paper, and it runs natively on Windows. Two facts make it tractable on a 15 W Tiger Lake:
- `--frameCount` is a **first-class CLI parameter** (shown in the official README example as `--frameCount=1`). Frame subsetting is therefore a documented encoder feature, not a hack.
- `groupOfFramesSize: 32` in *every* CTC sequence config — 32 frames is the natural GOF unit, so a 32-frame run is one complete inter-coded structure, not a truncation artifact.

---

## 1. CTC categories, and which sequences are actually dynamic

MPEG PCC splits content three ways: **Cat1** static surfaces, **Cat2** dynamic surfaces, **Cat3** dynamically-acquired LiDAR. **V-PCC targets Cat2** (and Cat1 for single-frame). Within Cat2 the literature sub-labels by complexity: Cat2-A (*loot, redandblack, soldier, queen*), Cat2-B (*longdress*), Cat2-C (*basketball_player, dancer*).

The **authoritative** definition of the V-PCC CTC sequence set is the `cfg/sequence/` directory of TMC2. It contains exactly seven sequences — this is the ground truth, cite it directly:

| CTC config | Source dataset | Bit depth | frameCount | startFrameNumber | GOF |
|---|---|---|---|---|---|
| `longdress_vox10.cfg` | 8iVFBv2 | 10 | 300 | 1051 | 32 |
| `loot_vox10.cfg` | 8iVFBv2 | 10 | 300 | 1000 | 32 |
| `redandblack_vox10.cfg` | 8iVFBv2 | 10 | 300 | 1450 | 32 |
| `soldier_vox10.cfg` | 8iVFBv2 | 10 | 300 | 536 | 32 |
| `queen.cfg` | Technicolor | 10 | 250 | 0 | 32 |
| `basketball_player_vox11.cfg` | Owlii | **11** | 64 | 1 | 32 |
| `dancer_vox11.cfg` | Owlii | **11** | 64 | 1 | 32 |

Note `exercise` and `model` from Owlii are **not** in the CTC. Note also that the Owlii CTC configs specify `frameCount: 64`, not 600 — MPEG itself only uses a 64-frame window.

**MVUB** (andrew/david/phil/ricardo/sarah) is dynamic (4 frontal RGBD cameras, 30 fps, 7–10 s) but is **not** in the V-PCC CTC — it is a JPEG Pleno / G-PCC-era set. It is also **frontal-capture only** (upper body, 4 cameras vs 42 for 8i), which gives it a very different patch/occlusion profile. Useful as a deliberate out-of-distribution probe, not as a CTC-compliant pick.

---

## 2. Distribution format and frame counts — confirmed

Yes, **per-frame PLY files**, one file per frame, named `<seq>_vox10_<frame>.ply`. The TMC2 configs confirm the printf patterns: `loot_vox10_%04d.ply`, `soldier_vox10_%04d.ply`, `redandblack_vox10_%04d.ply`, and — note the inconsistency, which will bite you — `longdress_vox10_%i.ply` (`%i`, not `%04d`).

Frame ranges follow from `startFrameNumber` + 300: longdress 1051–1350, loot 1000–1299, soldier 0536–0835, redandblack 1450–1749.

**Standard CTC encoding length: 32 frames.** `groupOfFramesSize: 32` is in all seven configs, and the published V-PCC literature consistently reports "the first 32 frames of each sequence ... in strict accordance with the V-PCC CTC." You are safe. 300 frames on a 15 W laptop would be absurd; 32 is the *standard*, not a concession.

---

## 3. Download links — verified live, with real byte counts

### 8iVFBv2 — JPEG Pleno (**LIVE, no registration**)

Base: `http://plenodb.jpeg.org/pc/8ilabs/`

⚠️ **TLS caveat:** `https://plenodb.jpeg.org` presents an incomplete certificate chain ("unable to verify the first certificate"). Browsers may warn. Use HTTP, or `curl -k`. The content is fine; document this.

| File | URL | Bytes | GiB |
|---|---|---|---|
| **longdress.zip** | `http://plenodb.jpeg.org/pc/8ilabs/longdress.zip` | 1,635,191,404 | **1.52** |
| **loot.zip** | `.../loot.zip` | 1,201,242,833 | **1.12** |
| **redandblack.zip** | `.../redandblack.zip` | 1,241,096,174 | **1.16** |
| **soldier.zip** | `.../soldier.zip` | 1,748,391,289 | **1.63** |
| (full bundle 8iVFBv2.7z) | `.../8iVFBv2.7z` | 5,943,803,179 | 5.54 |
| license.pdf | `.../license.pdf` | 277,556 | — |

**Take the four per-sequence ZIPs, not the .7z** — you have no 7-Zip guaranteed, and ZIP extracts natively on Windows (`Expand-Archive`).

License: 8i Labs, non-commercial research use, governed by `license.pdf`, which must accompany any copy. Required citation: d'Eon, Harrison, Myers, Chou, *"8i Voxelized Full Bodies - A Voxelized Point Cloud Dataset,"* ISO/IEC JTC1/SC29 WG11M40059/WG1M74006, Geneva, Jan 2017.

### UVG-VPC — Ultra Video Group (**LIVE, no registration**) ⭐

Base: `https://ultravideo.fi/UVG-VPC/`. Per-sequence **and per-bit-depth** tarballs — uniquely valuable for you, because it gives a clean resolution factor sweep on *identical content*.

Measured (all HTTP 200):

| File | GB |
|---|---|
| `BlueSpin_vox9.tar.gz` | 0.36 |
| `BlueSpin_vox10.tar.gz` | 1.48 |
| `BlueSpin_vox11.tar.gz` | 5.52 |
| `BlueSpin_vox12.tar.gz` | 14.50 |
| `Gymnast_vox10.tar.gz` | 1.22 |
| `ElegantDance_vox10.tar.gz` | 1.72 |
| `FlowerDance_vox10.tar.gz` | 1.97 |
| `BlueBackpack_vox10.tar.gz` | 2.28 |
| `ReadyForWinter_vox10.tar.gz` | 1.72 |
| `CasualSquat_vox10.tar.gz` | 1.55 |
| `HelloGoodbye_vox10.tar.gz` | 1.41 |
| `BlueSquat_vox10.tar.gz` | 1.56 |
| `CasualSpin_vox10.tar.gz` | 1.51 |
| `ElegantWave_vox10.tar.gz` | 1.47 |
| `FlowerWave_vox10.tar.gz` | 1.79 |

Also `_vox{9,10,11,12}normal.tar.gz` (normals, needed only for D2 metric — **skip, you are not measuring quality**), plus `_raw`, `_mesh`, `_sampled_mesh`.

250 frames @ 25 fps, 9/10/11/12-bit geometry, 8-bit RGB. Non-commercial license: `https://ultravideo.fi/UVG-VPC/licence.pdf`. Cite: Gautier, Mercat, Fréneau, Pitkänen, Vanne, *"UVG-VPC: Voxelized Point Cloud Dataset for Visual Volumetric Video-based Coding,"* QoMEX 2023. The paper states the pipeline's last three steps were explicitly designed "to make our sequences matching the format of the sequences from CTC for V-PCC."

⚠️ `HelloGoodbye` has documented capture artefacts at start and end (and min=133,276 pts — the subject is partly out of frame). Avoid.

### MVUB — JPEG Pleno (**LIVE, no registration**)

Base: `http://plenodb.jpeg.org/pc/microsoft/`. Same TLS caveat.

| File | Bytes | MB/GB |
|---|---|---|
| `ricardo9.zip` | 199,396,337 | 190 MB |
| `sarah9.zip` | 200,576,879 | 191 MB |
| `david9.zip` | 334,570,915 | 319 MB |
| `phil9.zip` | 457,572,286 | 436 MB |
| `andrew9.zip` | 513,116,320 | 489 MB |
| `ricardo10.zip` | 779,616,564 | 744 MB |

depth9 = 512³, depth10 = 1024³. Microsoft non-commercial license.

### Owlii — ⚠️ **PROBLEMATIC, DO NOT USE**

Three separate problems, all confirmed:

1. **`mpeg-pcc.org` has moved.** `http://mpeg-pcc.org/` now **301 → `https://mpeg.expert/pcc/`**. HTTPS to `mpeg-pcc.org` is **ECONNREFUSED** (217.70.184.38:443). Every `https://mpeg-pcc.org/...` link in the literature is **dead as written**.
2. **Dataset pages are 404 on the new host.** `https://mpeg.expert/pcc/index.php/pcc-content-database/owlii-dynamic-human-textured-mesh-sequence-dataset/` → **404**. Only the index page survives; it is a static archived mirror whose detail links point at `../../index.html%3Fp=...html`. I recovered the original download URL from the Wayback Machine.
3. **Decisive: the official Owlii distribution is MESHES, not voxelized PLY.** The archived page states: *"A mesh sequence is a set of mesh files with each mesh file containing a .obj file representing geometry, a .mtl file representing material and a .png file representing texture ... around 40K triangles ... Texture maps are with the resolution of 2048×2048."*

The archive **does** still download: `https://mpeg.expert/pcc/Downloads/Owlii/Owlii.zip` → HTTP 200, **42,377,841,584 bytes = 42.4 GB**.

So to get `basketball_player_vox11_%04d.ply` you would download 42 GB of OBJ meshes and then **re-implement MPEG's mesh→vox11 voxelization yourself**. That is an uncontrolled confound injected directly into your predictor variables, on a machine with 15.7 GB RAM. **Excluded.** (The `gdown 1OdqwXKmvnpxFI4LC8ckI0eV6r9EZ64ZV` Google-Drive ID circulating in compression repos is an unverified third-party redistribution with no provenance — do not cite it.)

### Technicolor `queen` — ⚠️ uncertain

In the CTC (`queen.cfg`, 250 frames, vox10, `frame_%04d.ply`) and reportedly CC0, but there is **no stable public download**; it has historically been distributed via MPEG member access. **Do not plan around it.**

### 8iVSLF — live, vox12, mostly single-frame

Recovered via Wayback, re-verified on the new host:

| File | Bytes | Size |
|---|---|---|
| `https://mpeg.expert/pcc/Downloads/8i/8iVSLF.zip` | 26,235,931,027 | **24.4 GiB** |
| `.../8i/single%20frame/Thaidancer_viewdep_vox12.zip` | 95,355,117 | 91 MB |
| `.../8i/single%20frame/boxer_viewdep_vox12.zip` | 125,263,381 | 119 MB |

Also `longdress_`, `loot_`, `redandblack_`, `soldier_viewdep_vox12.zip`. Contents: 1 dynamic 300-frame sequence + 6 single-frame clouds at 4096³ (vox12), with normals. The single frames are **Cat1 static** — not usable for inter-frame V-PCC profiling, but excellent cheap vox12 probes.

---

## 4. Per-sequence predictor variables (concrete numbers)

### 8iVFBv2 — 42 RGB cameras / 14 clusters, 30 fps, 10 s, 1024³ (vox10), RGB present

Voxel pitch ≈ 1.8 m / 1024 ≈ **1.75 mm**.

| Sequence | Points, frame 1 | ZIP GiB | Relative character |
|---|---|---|---|
| longdress | **765,821** | 1.52 | Cat2-**B**; flowing dress → high geometric complexity, high patch count |
| loot | **784,142** | 1.12 | Cat2-A; rigid, compact, simple surface → low patch count |
| redandblack | **729,133** | 1.16 | Cat2-A; moderate |
| soldier | **1,059,810** | 1.63 | Cat2-A; **densest**, accessories/rifle → occlusions |

⚠️ These are **first-frame** counts from the DPCD paper, not 32-frame means. **Compute your own per-frame counts from the PLY headers** — it is a one-line parse of `element vertex N`, it is your core predictor variable, and it must be measured not cited.

### UVG-VPC — vox10, 250 frames @ 25 fps, with authoritative per-frame distributions

From Table III of the QoMEX paper (points/frame at 10 bits):

| Sequence | Avg | Min | Max | Spread |
|---|---|---|---|---|
| BlueBackpack | 1,051,399 | 799,322 | 1,302,904 | **±24%** |
| ReadyForWinter | 794,317 | 730,913 | 883,642 | ±9% |
| ElegantDance | 771,714 | 579,917 | 1,098,016 | **±34%** |
| FlowerDance | 755,299 | 650,961 | 913,621 | ±17% |
| BlueSquat | 718,167 | 667,024 | 741,177 | ±5% |
| FlowerWave | 691,334 | 659,972 | 708,898 | ±4% |
| BlueSpin | 685,044 | 679,347 | 693,684 | **±1%** |
| ElegantWave | 661,405 | 650,731 | 674,383 | ±2% |
| HelloGoodbye | 639,807 | 133,276 | 929,588 | artefacts |
| CasualSquat | 614,419 | 602,150 | 629,416 | ±2% |
| CasualSpin | 599,669 | 588,394 | 619,662 | ±3% |
| Gymnast | **523,078** | 509,576 | 551,604 | ±4% |

And Table IV — a **published, orthogonal factor matrix**. This is the single most valuable asset in this whole report for a cost-model paper:

| Sequence | Speed | Motion field | RGB texture | 3D geometry | Surface occlusion |
|---|---|---|---|---|---|
| BlueBackpack | Fast | Medium | Simple | **Complex** | Plenty of |
| BlueSpin | Medium | Dense | Simple | Simple | Little |
| BlueSquat | Fast | Dense | Simple | Medium | Medium |
| CasualSpin | Medium | Dense | Medium | Simple | Little |
| CasualSquat | Fast | Dense | Medium | Medium | Medium |
| ElegantDance | Fast | Dense | Simple | **Complex** | Plenty of |
| ElegantWave | **Slow** | **Sparse** | Simple | Simple | Little |
| FlowerDance | Fast | Dense | **Complex** | **Complex** | Plenty of |
| FlowerWave | **Slow** | **Sparse** | **Complex** | Simple | Little |
| Gymnast | Medium | Medium | Simple | Simple | Medium |
| HelloGoodbye | Medium | Medium | Simple | Medium | Plenty of |
| ReadyForWinter | Medium | Medium | Medium | **Complex** | Plenty of |

The paper states *"no two sequences sharing the same set of features"* and that some *"were specifically designed to contrast with each other in terms of one or more of these criteria."* That is a pre-built factorial design — you get near-orthogonal factor variation instead of the collinear mess you'd get from 8i alone.

### Why this matters: 8i alone is nearly degenerate for regression

longdress/loot/redandblack sit at 729k–784k points — a **7% spread**. Four points clustered in a 7% band cannot identify a point-count coefficient. You need deliberate spread, which is exactly what the selection below buys.

---

## 5. FINAL SELECTION

Design intent: span **point count**, **geometry bit depth** (the dominant driver of atlas resolution and therefore video-encode cost), **geometric/patch complexity** (drives segmentation and packing), and **motion** (drives inter-frame cost) — while keeping every sequence CTC-formatted and the download under a sane budget.

### Training / profiling set (4 sequences)

| # | Sequence | Dataset | Vox | Points/frame | DL (GB) | Role in the factor space |
|---|---|---|---|---|---|---|
| **T1** | **loot** | 8iVFBv2 | 10 | 784,142 | 1.12 | **CTC anchor + naive baseline.** Cat2-A, rigid, simple surface, low patch count. The reference point every V-PCC paper reports. Your "easy" extreme. |
| **T2** | **longdress** | 8iVFBv2 | 10 | 765,821 | 1.52 | **Complexity isolated from point count.** ~Equal points to loot (−2%) but Cat2-**B** flowing dress ⇒ many more patches. Any Δenergy between T1/T2 is *attributable to patch count, not size* — a controlled contrast your regression can actually exploit. Note `%i` not `%04d`. |
| **T3** | **soldier** | 8iVFBv2 | 10 | **1,059,810** | 1.63 | **High-density extreme.** +35% points over T1 at the same resolution ⇒ identifies the point-count slope. Accessories ⇒ occlusion. |
| **T4** | **Gymnast** | UVG-VPC | 10 | **523,078** | 1.22 | **Low-density extreme + 25 fps.** 0.52 M vs 1.06 M against T3 gives a **2.03× point-count lever**, turning a 7%-wide 8i cluster into a genuine regression range. Simple geometry, Medium occlusion, modest file size. |

**Training-set point-count range: 523k → 1,060k (2.03×).** That is a real design, not four samples of the same thing.

### Held-out validation sequence (1)

| # | Sequence | Dataset | Vox | Points/frame | DL (GB) | Why this is the right held-out set |
|---|---|---|---|---|---|---|
| **V1** | **ElegantDance** | UVG-VPC | 10 | **771,714** avg (580k–1,098k) | 1.72 | Avg sits **inside** the training range (interpolation, not extrapolation — the honest test). But it is Fast / Dense / **Complex geometry** / **Plenty of occlusion**, a combination no training sequence has. Crucially, its **±34% intra-sequence point-count swing** means your model is validated across 250 frames of *varying* input, frame by frame — a far stronger test than one aggregate number. |

**Total training + validation: 7.21 GB compressed.** Uncompressed PLY will be substantially larger; see §6 for the disk plan.

### Optional extensions (only if time allows — explicitly the "extension," not the minimal core)

| Sequence | Vox | GB | Adds |
|---|---|---|---|
| `BlueSpin_vox9` | 9 | **0.36** | **Resolution factor, cheapest possible.** Same content as vox10/11/12 ⇒ bit depth varied with content held *constant*. The single highest-value add-on. |
| `BlueSpin_vox10` | 10 | 1.48 | middle of that ladder |
| `BlueSpin_vox11` | 11 | 5.52 | top of the ladder — only with disk to spare |
| `ElegantWave_vox10` | 10 | 1.47 | Slow / **Sparse** motion — the motion-field floor |
| `FlowerDance_vox10` | 10 | 1.97 | Complex **texture** AND geometry — separates attribute-encode from geometry-encode cost |
| `ricardo9.zip` (MVUB) | 9 | 0.19 | 512³ + frontal-only capture: deliberate out-of-distribution probe. Expect your model to fail here — **and that failure, well characterized, is a legitimate result** under S1's "no algorithmic gain required" clause. |
| `Thaidancer_viewdep_vox12.zip` | 12 | 0.09 | 4096³ single frame, 91 MB. Cat1 static ⇒ **intra-only**, no inter-frame stages. Cheapest way to touch vox12. |

**A caution on the vox11 ladder:** `BlueSpin_vox11` is 5.52 GB compressed; vox12 is 14.5 GB. With 15.7 GB RAM, vox11/vox12 V-PCC encoding risks swapping, which would **contaminate your energy measurements with pagefile I/O**. If you run vox11, you must report resident memory alongside energy and state whether swapping occurred. This belongs in *Menaces à la validité*.

### Download commands

```powershell
$dst = "D:\pcc"   # NOT OneDrive - see §6
New-Item -ItemType Directory -Force $dst | Out-Null

# 8iVFBv2 (HTTP: the HTTPS cert chain is incomplete)
"longdress","loot","soldier" | ForEach-Object {
  curl.exe -L --retry 3 -o "$dst\$_.zip" "http://plenodb.jpeg.org/pc/8ilabs/$_.zip"
}
curl.exe -L -o "$dst\8i_license.pdf" "http://plenodb.jpeg.org/pc/8ilabs/license.pdf"

# UVG-VPC
"Gymnast_vox10","ElegantDance_vox10" | ForEach-Object {
  curl.exe -L --retry 3 -o "$dst\$_.tar.gz" "https://ultravideo.fi/UVG-VPC/$_.tar.gz"
}
curl.exe -L -o "$dst\uvgvpc_licence.pdf" "https://ultravideo.fi/UVG-VPC/licence.pdf"

# Optional: cheapest resolution lever
curl.exe -L -o "$dst\BlueSpin_vox9.tar.gz" "https://ultravideo.fi/UVG-VPC/BlueSpin_vox9.tar.gz"
```

Then record checksums as artifacts (Annex C): `Get-FileHash $dst\*.zip,$dst\*.tar.gz -Algorithm SHA256 | Export-Csv $dst\checksums.csv`.

---

## 6. Is frame-subsetting / downsampling defensible? Yes — with the right framing

**Frame subsetting: fully defensible, and it is the standard.** Not a limitation to apologize for.

- `groupOfFramesSize: 32` is in all seven CTC configs. 32 frames = one complete GOF = a self-contained inter-coded unit. You are not truncating a structure; you are encoding exactly one of them.
- Published V-PCC work routinely states it used "the first 32 frames ... in strict accordance with the V-PCC CTC."
- `--frameCount` is an official encoder parameter, documented in TMC2's own README.

**Recommended protocol:** encode **32 frames** starting at each sequence's CTC `startFrameNumber` (longdress 1051, loot 1000, soldier 536; UVG-VPC from 0). Report it as *"first GOF (32 frames) per CTC `groupOfFramesSize`"* — a positive methodological statement.

For the held-out V1, consider **two disjoint 32-frame windows** (frames 0–31 and 100–131). ElegantDance swings 580k→1,098k points, so two windows give you two genuinely different operating points from one download — a real generalization test for near-zero extra disk.

**Spatial downsampling: do NOT decimate the PLYs yourself.** Writing your own decimator injects an uncharacterized transformation into the variable you most need to trust. Instead, get your resolution factor from **UVG-VPC's officially-provided vox9/10/11/12 versions of identical content** — same subject, same motion, same pipeline, author-generated voxelization, four bit depths. That is a clean controlled factor; a homemade decimator is a confound.

**What to document regardless** (Annexe C artifacts + *Menaces à la validité*):

1. Exact frame window per sequence (start + count) and the `--frameCount` value used.
2. **Energy perimeter.** On Tiger Lake you will most likely read **RAPL via Intel Power Gadget or `powercfg /energy`/ETW**, which reports **CPU package** (PP0 cores + PP1 iGPU + DRAM depending on domain) — *not* whole machine, *not* battery. State which domain. Measure and subtract **idle** baseline. Never conflate instantaneous watts, integrated joules, and battery drain — this is Annex B's named failure mode.
3. **Battery/thermal is your biggest threat to validity.** A 15 W Tiger Lake in a Lenovo chassis will thermally throttle during sustained V-PCC encoding, so run order contaminates results. Mitigations, all documented: mains power connected, fixed Windows power plan, battery charge threshold pinned, **randomized run order** (Annex C), a fixed cooldown between runs, and per-run logging of package temperature + achieved clock. Report mean ± 95% CI over ≥5 repetitions **plus raw values**.
4. **Granularity fallback (S1's own clause).** Packing in particular may be too short to isolate at your timer resolution. If so, group into `{voxelisation+normals} / {segmentation+refine} / {packing+atlas-gen} / {video-encode}` and **state the measured granularity floor and why**. S1 explicitly permits this; the honest statement of a resolution limit is a result.
5. **Avoid OneDrive.** Your cwd is under `OneDrive\Desktop`. Writing thousands of PLYs and encoder logs there triggers continuous sync, which will **steal CPU and distort both time and energy**. Stage data and outputs on a non-synced path (e.g. `D:\pcc`) and say so in the reproducibility section.
6. Record: TMC2 git commit, HM commit + patch applied, HDRTools version, exact cfg chain (`ctc-common.cfg` → `ctc-random-access.cfg` → `<sequence>.cfg` → `ctc-r3.cfg`), thread count, CPU/driver/OS build (26300), and SHA-256 of every input archive.

**Your parameter sweep is already specified for you** — these are the `runtime parameters` factors S1 asks for, straight from the CTC:

- **Rate:** `ctc-r1…r5` — r3 is `geometryQP: 24`, `attributeQP: 32`, `occupancyPrecision: 4`.
- **Condition:** `ctc-all-intra` vs `ctc-random-access` vs `ctc-low-delay` — **this is your strongest single factor**, because all-intra removes inter-frame motion cost entirely and isolates the per-frame stages.
- **Segmentation cost knobs (directly target your bottleneck hypothesis):** `iterationCountRefineSegmentation` (CTC default 10; longdress overrides to **50**, Owlii to 20), `maxNNCountRefineSegmentation: 1024`, `searchRadiusRefineSegmentation: 192`, `nnNormalEstimation: 16`, `voxelDimensionRefineSegmentation: 4`.
- **Packing knobs:** `occupancyResolution: 16`, `minimumImageWidth/Height: 1280` (redandblack overrides height to 1344, Owlii width to 2560), `maxPatchSize: 1024`.
- **Threads:** `--parallel` / thread count — 1, 2, 4, 8 on your 4C/8T part.

Note that longdress's `iterationCountRefineSegmentation: 50` versus the default 10 is a **5× cost multiplier on exactly the stage you hypothesize dominates**. That is nearly a free experiment sitting in the official configs, and a strong candidate for your ablation section.

---

## Dead / uncertain links — explicit flags

| Resource | Status |
|---|---|
| `https://mpeg-pcc.org/**` (any HTTPS) | 🔴 **DEAD** — ECONNREFUSED on 443. Literature-cited URLs do not resolve. |
| `http://mpeg-pcc.org/**` | 🟡 301 → `https://mpeg.expert/pcc/` (follow redirects) |
| Owlii dataset page (old + new host) | 🔴 **404** on `mpeg.expert`; recoverable only via Wayback |
| `https://mpeg.expert/pcc/Downloads/Owlii/Owlii.zip` | 🟡 **LIVE (42.4 GB)** but **meshes, not PLY** — unusable for you |
| Owlii `basketball_player_vox11` / `dancer_vox11` PLY | 🔴 **No public source found.** CTC configs reference them; the voxelized PLYs are not publicly distributed. |
| Owlii `gdown` Google-Drive ID | 🟡 Unverified third-party redistribution, no provenance — do not cite |
| Technicolor `queen` | 🟡 In CTC, reportedly CC0, **no stable public download** |
| `https://plenodb.jpeg.org` TLS | 🟡 Incomplete cert chain — use HTTP or `curl -k` |
| 8iVFBv2 per-sequence ZIPs | 🟢 **LIVE**, verified byte counts |
| UVG-VPC (all 15 probed) | 🟢 **LIVE**, verified byte counts |
| MVUB (all 6 probed) | 🟢 **LIVE**, verified byte counts |
| 8iVSLF on `mpeg.expert` | 🟢 **LIVE** (24.4 GiB full; single frames 91–119 MB) |
| TMC2 `cfg/sequence/*.cfg` | 🟢 **LIVE** on GitHub — your primary CTC citation |

---

## Why this selection serves the cost model specifically

Your hypothesis is that energy is non-uniform across modules and **explainable by a small number of measurable factors**. A regression needs *spread* and *orthogonality* in those factors, and four 8i sequences give you neither (7% point-count range, all vox10, all 42-camera full-body). The selection above fixes that on three axes at once:

- **Point count:** 523k → 1,060k, a 2.03× lever (Gymnast ↔ soldier)
- **Complexity at fixed size:** longdress ↔ loot, equal point counts, very different patch counts — isolates the segmentation/packing term from the size term
- **Resolution at fixed content:** BlueSpin vox9/10/11 — isolates atlas-resolution cost from content entirely

And the held-out sequence is chosen so that it interpolates in magnitude while extrapolating in *character* (Fast/Dense/Complex/Plenty-of-occlusion, a combination absent from training), with a ±34% internal point-count swing giving you per-frame validation across 250 frames. That is the honest version of "reasonably validated predictive model" in your success criterion.

**Act on the toolchain first.** Install CMake and Visual Studio Build Tools and get TMC2 compiling before you spend 7 GB of bandwidth — if Path A proves infeasible you pivot to uvgVPCCenc under WSL2, and the selection shifts toward UVG-VPC-only (which that encoder's vox9/10/11 presets target natively, and which would still support the whole design above).

**Sources:** [8iVFBv2 / JPEG Pleno](http://plenodb.jpeg.org/pc/8ilabs/) · [MVUB / JPEG Pleno](http://plenodb.jpeg.org/pc/microsoft/) · [TMC2 reference software](https://github.com/MPEGGroup/mpeg-pcc-tmc2) · [UVG-VPC dataset](https://ultravideo.fi/UVG-VPC/index.html) · [UVG-VPC paper (arXiv 2504.05888)](https://arxiv.org/pdf/2504.05888) · [uvgVPCCenc](https://ultravideo.fi/uvgvpccenc.html) · [MPEG PCC content database (new host)](https://mpeg.expert/pcc/index.php/pcc-content-database/) · [Owlii page, archived](https://web.archive.org/web/2023/http://mpeg-pcc.org/index.php/pcc-content-database/owlii-dynamic-human-textured-mesh-sequence-dataset/) · [8iVSLF page, archived](https://web.archive.org/web/2023/http://mpeg-pcc.org/index.php/pcc-content-database/8i-voxelized-surface-light-field-8ivslf-dataset/) · [DPCD (arXiv 2505.12431)](https://arxiv.org/html/2505.12431) · [V-PCC overview, Graziosi et al., APSIPA](https://www.cambridge.org/core/journals/apsipa-transactions-on-signal-and-information-processing/article/an-overview-of-ongoing-point-cloud-compression-standardization-activities-videobased-vpcc-and-geometrybased-gpcc/56FCAF660DD44348BCB1BCA9B5EC56CF)