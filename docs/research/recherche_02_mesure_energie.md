I have everything needed, including several findings that contradict the premises in the task.

# S1 Energy Measurement: Instrumentation Report for i5-1145G7 / Win11

## 0. Machine facts I verified by probing, not by assuming

These override several assumptions in the task brief. All run on the actual target machine:

| Probe | Result | Consequence |
|---|---|---|
| `Win32_Processor` | `11th Gen Intel Core i5-1145G7 @ 2.60GHz`, 4C/8T, MaxClock 2611 | Tiger Lake-UP3, confirmed |
| `wsl.exe --status` | **`Class not registered`, `Wsl/CallMsi/Install/REGDB_E_CLASS_NOT_REGISTERED`** | WSL is **broken/not installed**, not merely "unverified". Section 3 is moot in practice. |
| `whoami /priv` → `SeLoadDriverPrivilege` | **absent** | Current shell is **non-admin**. Every RAPL path needs an elevated session at least once. |
| `powercfg /srumutil` | **fails**: `0x1f ... SruUpdateStats failed`, status 5 | E3/SRUM is unusable here even before the granularity argument. |
| `root\wmi BatteryStatus` | works: `ChargeRate=5318`, `DischargeRate=0`, `Voltage=17380`, `RemainingCapacity=36660`, `PowerOnline=True` | Battery fallback is viable, in **mW** |
| Battery, 12 reads @1 s | values changed **once in 12 s** (5318→5166 at t=4s, then frozen 8 s) | **ACPI refresh ≈ 4-5 s.** This is the single most important number for the fallback. |
| `typeperf -q \| grep Energy\|Power` | no CPU energy counters (only NIC/PowerShell noise) | No perfmon route to energy. Rules out a "no-install" option. |
| `powercfg /a` | S0 Low Power Idle (Modern Standby), no S3 | Modern Standby laptop; background activity hygiene matters more |
| Python | 3.12.10, `perf_counter` resolution **100 ns** | Timing is a solved problem; only energy is hard |
| `clr` / `dotnet` | `ModuleNotFoundError: No module named 'clr'`; dotnet not installed | pythonnet needs `pip install`; .NET Framework 4.8.1 (release 533509) is present, which is what LHM needs |
| Active scheme | Balanced (`381b4222-…`) | Must be changed and documented per Annex C |

## 1. RAPL on Tiger Lake (i5-1145G7)

**Domains.** MSRs: `MSR_RAPL_POWER_UNIT 0x606`, `MSR_PKG_ENERGY_STATUS 0x611`, `MSR_PP0_ENERGY_STATUS 0x639` (cores), `MSR_PP1_ENERGY_STATUS 0x641` (uncore/iGPU), `MSR_DRAM_ENERGY_STATUS 0x619`, `MSR_PLATFORM_ENERGY_STATUS 0x64D` (PSys). Tiger Lake-L is explicitly handled in the Linux `intel_rapl` driver (added for 5.6, with TGL-L-specific PL4 support).

**Honest uncertainty you must resolve empirically.** The Linux MSR driver registers domains from a **static table and does not probe** — so "the kernel lists it" is *not* evidence the silicon populates it. On client/mobile parts, PKG and PP0 are reliable; **PP1 and DRAM are the doubtful ones** (DRAM is classically server-only, and client DRAM energy is frequently a hardcoded/garbage value), and **PSys often exists but is disabled by OEM firmware**. On a Lenovo, PSys may read zero. Treat this as **a measurement to make, not a fact to cite**: read each MSR once, then run a known heavy load and check the counter actually advances monotonically and plausibly. Report in the paper which domains you validated and which you discarded, with the evidence.

**Resolution and wrap.** Energy unit = `1/2^ESU` J where ESU = bits 12:8 of `0x606`; the usual client value is ESU=14 → **61.04 µJ**. Counters update **~1 ms (1 kHz)**. Wrap: 32-bit, no overflow interrupt, so **wraparound is normal operation** — `t_overflow = 2^32 × 61.04e-6 / P`. At a 15 W PKG that is **~17,500 s (~4.9 h)**; under a 28 W PL2 burst, ~2.6 h. Your runs are minutes, so a single wrap is unlikely but *not impossible across a batch* — always compute deltas in **unsigned 32-bit arithmetic** (`(new - old) & 0xFFFFFFFF`), exactly as LHM does with `unchecked`. Never subtract as signed int64.

## 2. Reading RAPL on Windows — ranked, skeptically

**Intel Power Gadget: dead, and wrong for this CPU.** Discontinued **October 2023**, all Intel download links removed. Last Windows build is **3.6 (2021-04-24)**, mirrored on the [Internet Archive](https://archive.org/details/intel-power-gadget-windows); its documented support is **2nd-10th gen only** — your 11th gen is outside it. It did ship `PowerLog3.0.exe` (CSV) and a C API (`IntelPowerGadgetLib`). **Do not build the project on it**: unsupported, unmaintained, unciteable as a current tool, and you cannot defend a number from a tool whose vendor says it does not support your silicon. If you use it at all, use it only as a *third* cross-check and say so.

**Intel PCM: works but is the heaviest install.** Windows requires either a **self-compiled and signed `msr.sys`** (needs `bcdedit /set testsigning on` + reboot) or a third-party **WinRing0** driver, plus **administrator rights**. You have **no cmake/MSVC**, so compiling `msr.sys` is out. PCM also reports mostly power/derived metrics via a sampling CLI. Rank: low, on install cost alone.

**LibreHardwareMonitor: the realistic winner.** I read the source: `IntelCpu.cs` reads exactly `MSR_PKG_ENERGY_STATUS`, `MSR_PP0_ENERGY_STATUS`, `MSR_PP1_ENERGY_STATUS`, `MSR_DRAM_ENERGY_STATUS`, `MSR_PLATFORM_ENERGY_STATUS`, derives the multiplier as `1.0f / (1 << ((eax >> 8) & 0x1F))` from `MSR_RAPL_POWER_UNIT`, and exposes sensors named **CPU Package / CPU Cores / CPU Graphics / CPU Memory / CPU Platform**. Latest release **v0.9.6 (2026-02-14)**, assets `LibreHardwareMonitor.zip` and `LibreHardwareMonitor.NET.10.zip`.

Two source-level gotchas that are decisive and that no blog post will tell you:
- **It converts energy to watts and throws the joules away**: `sensor.Value = EnergyUnitsMultiplier * unchecked(energyConsumed - lastEnergyConsumed[i]) / deltaTime`. So the GUI/API gives you **W, not J** — you must re-integrate, or better, call `ReadMsr` yourself through `LibreHardwareMonitorLib`.
- **`if (i == 2 && !OperatingSystem.IsUnix) continue;`** — the **CPU Graphics (PP1) sensor is deliberately skipped on Windows**. For a V-PCC project where iGPU involvement is a real question, this matters: you will not get PP1 from LHM's sensor list on Windows, even if the MSR works. Read `0x641` directly via the library's MSR interface instead.
- It also enforces `deltaTime >= 0.01` (10 ms) before updating — a hard floor on its native sampling.

Needs admin (it loads its own signed WinRing0-derived driver). Python binding: `pip install pythonnet` then `PyHardwareMonitor`, or `librehardwaremonitor-api`. .NET Framework 4.8.1 is already installed.

**Scaphandre + hubblo windows-rapl-driver: good signed driver, abandoned packaging.** There is a **direct contradiction in the sources** and you should know which side is right. The [v1.0 blog](https://hubblo.org/blog/scaphandre-v1-0-is-here/) says the installer "includes a signed driver, which means you don't need to enable Windows test mode anymore"; the [driver README](https://github.com/hubblo-org/windows-rapl-driver) still says "the driver is unsigned, so you need to put windows in test mode". The **releases resolve it**: driver **v0.0.4 (2023-10-19)** notes "Providing properly signed driver files", and **v0.0.5 (2024-05-10)** ships `ScaphandreDrv.sys` + `scaphandredrv.cat` + `ScaphandreDrv.inf` + `DriverLoader.exe`. The README is simply stale. However: Scaphandre's **latest release v1.0.3 (2026-07-17) has no assets at all**, and the only Windows installers are from **v1.0.0 (2024-02-12)** (`scaphandre_v1.0.0_installer.exe`) and v0.5.0. Its own docs still claim Windows 10 / Server 2016-2019 only, and the msr_rapl sensor page is largely "TODO". Verdict: usable as a **signed-driver source**, but do not make a 2-person student project depend on a stalled tool whose docs don't claim Win11.

**`WinPowerMonitor`** (Université Paris Nanterre, GPL-3.0-only, 2025) is a clean CLI over that same hubblo driver, printing CPU power once per second. 1 Hz is too coarse for per-stage work but it is an excellent **independent cross-check** of your PKG numbers.

**Windows E3 / SRUM: eliminated by test.** `powercfg /srumutil` **errors out on this machine** (`SruUpdateStats failed`). Even where it works it is per-app, mJ-granular, aggregated over long windows and OnBattery-dependent — unusable at stage granularity. Reject with the error message as evidence.

**powerstat** is Linux-only; **scaphandre** covered above; there is no usable MSR-over-perfmon path (confirmed by `typeperf -q`).

**Ranking** (works here × no exotic install × gives joules):

1. **LibreHardwareMonitorLib MSR access from Python** — works, admin-only (no reboot, no test signing), and gives **raw counters → true joules**.
2. **hubblo signed driver v0.0.5 + your own reader** — true joules, signed, no test mode; but stale project.
3. **LHM sensor values (watts) integrated over time** — easiest, loses accuracy at short stages.
4. **WinPowerMonitor** — cross-check only, 1 Hz.
5. **Battery `BatteryStatus` WMI** — independent whole-machine ground truth, ~4-5 s refresh.
6. **Intel PCM** — blocked by no compiler.
7. **Intel Power Gadget 3.6** — EOL and doesn't claim 11th gen. Avoid.
8. **E3/SRUM** — broken here.

## 3. WSL2 — answered precisely, and it's a dead end twice over

**Generically:** WSL2's Microsoft kernel is built **without `CONFIG_POWERCAP`/`CONFIG_INTEL_RAPL`**, so `/sys/class/powercap/intel-rapl` **does not exist** inside the guest — confirmed by [Ubuntu WSL bug #2022963](https://bugs.launchpad.net/bugs/2022963) ("powercap or intel-rapl not supported", still **New/Unassigned**, no fix, no Microsoft response) and [scaphandre #386](https://github.com/hubblo-org/scaphandre/issues/386). Consequently **`perf stat -e power/energy-pkg/` cannot work in WSL2**: that event is provided by the kernel's RAPL PMU, which isn't compiled in. Even the MSR route fails — WSL2 is a Hyper-V guest with no `/dev/cpu/*/msr` and no passthrough of MSR reads.

**On this machine specifically it's worse:** WSL doesn't even launch (`REGDB_E_CLASS_NOT_REGISTERED`). So option (b) is dead on both counts.

**Implication, which is actually a useful finding for your paper:** if you ever run the workload in WSL, energy must be measured **from Windows, outside the VM**. That means your measurement necessarily includes the **`vmmem`/Hyper-V utility VM overhead** and you can no longer attribute energy to the V-PCC process. For a per-stage attribution study this is fatal. **Run everything natively on Windows.** Since you have **no cmake/MSVC/gcc**, and the V-PCC reference software (TMC2) needs a C++ toolchain, your real blocker is a compiler, not WSL — install **Visual Studio Build Tools 2022** (MSVC + CMake, no WSL needed). Flag this to the team now; it's on the critical path.

## 4. Battery-based measurement — now quantified

Use **`root\wmi BatteryStatus`** (gives `ChargeRate`/`DischargeRate` in **mW**, `Voltage` in mV), *not* `Win32_Battery` (whose `DischargeRate` is widely broken, famously returning `-2147483648`). My 12-second test is the key evidence: **values updated once, at ~4 s, then held constant for 8 s** → effective **ACPI/EC refresh of ~4-5 s**, resolution ~1 mW nominal but quantized in practice (5318 → 5166 mW steps).

**Is it good enough for 1-10 min runs?** For a **10-minute** run, yes as a *whole-system* cross-check: ~120-150 independent samples, so a trapezoidal integral of mW·s → J is defensible to maybe ±5-10%. For a **1-minute** run, only ~12-15 independent samples — marginal. For **per-stage** attribution (tens of ms) it is **useless by three orders of magnitude**. Use it for exactly one job: validating that your RAPL PKG total is a sensible fraction of whole-machine energy.

**Forcing discharge:** unplug AC (`PowerOnline` must read `False` and `DischargeRate > 0`); start between ~80% and ~40% charge to avoid the non-linear top-of-charge and low-battery throttling regions; never measure while `ChargeRate > 0` (as it is right now — `online=True`, charging at ~5.3 W, which would swamp everything). Lenovo "Conservation mode"/charge thresholds must be noted. Screen brightness fixed, Wi-Fi and Bluetooth off, since battery measures the **whole machine including the panel**.

## 5. The granularity problem — which strategy is defensible

RAPL updates at **~1 ms**; literature finds readings **stable at ≥10 ms and sub-ms sampling only adds overhead without improving accuracy**. So the honest rule: **a stage shorter than ~10 ms cannot carry an individually trustworthy energy number.**

- **(ii) Read the counter at stage boundaries** — **this is your primary method.** It is the only approach that *attributes* energy rather than estimating it: one unsigned-32-bit delta per stage, no interpolation, no apportionment assumptions. Cost is ~1 MSR read per boundary. Valid only when `stage_duration ≫ 1 ms`; for voxelisation/segmentation/packing/atlas-encoding on real point clouds, most stages will be hundreds of ms to seconds, so this works. Record the duration alongside every energy value and **flag any stage under ~10 ms as unreliable.**
- **(iii) Repeat the stage in a loop to amplify it** — **primary method for the genuinely short stages.** Run stage *k* N times (N chosen so total ≥ 1 s), divide. Most defensible *provided* you report N and explicitly discuss the confound: cache/TLB now warm, DVFS state changed, so the looped per-iteration energy is a **lower bound** on cold-path cost. State that limitation; don't hide it.
- **(iv) Group short stages** — this is the **brief's own fallback and you should pre-commit to it**: define a "measurable resolution" threshold (I suggest 10× the 1 ms update = **10 ms**) and merge any contiguous stages below it into one reported block, documenting the grouping. This is a *stated* methodological choice, which is exactly what Annex C's "document the granularity" asks for.
- **(i) Background sampling thread + integrate** — **secondary/diagnostic only.** It gives you a nice power-vs-time trace for figures and for catching thermal drift, but attributing integrated power to stages requires aligning timestamps across threads and assuming power is constant between samples; at 10 ms sampling a 30 ms stage gets 3 samples and the attribution error is large. Also the sampler itself consumes energy you are measuring. Use it to *illustrate*, not to *quantify*.

**Recommended composite, and say this explicitly in the paper:** boundary reads as the primary estimator → loop-amplification for sub-10 ms stages → grouping as the documented fallback → background trace as a figure and a sanity check. Then **validate additivity**: Σ(stage energies) should reconcile with the whole-pipeline PKG delta; report the residual (unattributed) energy as its own number. A residual near zero is strong evidence your instrumentation is sound; a large one is an honest finding. Also report **idle baseline energy** separately (measure N seconds of idle, same protocol) so you can give both *total* and *active = total − idle×t* — Annex C demands that separation.

## 6. Hygiene on a Windows laptop (and how to document it)

- **Unhide and disable turbo**: `powercfg -attributes sub_processor perfboostmode -ATTRIB_HIDE`, then `powercfg -setacvalueindex scheme_current sub_processor PERFBOOSTMODE 0` + `-setdcvalueindex` + `powercfg -setactive scheme_current`. Alternative/extra: cap `PROCTHROTTLEMAX` to 99% to suppress Turbo. Fixing frequency massively cuts run-to-run variance, at the cost of not measuring the real end-user operating point — so **report both** configurations if time allows (that's the Annex C "trade-offs, not best point" requirement).
- **Power plan**: switch off Balanced (currently active, GUID `381b4222-f694-41f0-9685-ff5bb260df2e`) to High Performance, or better, clone a plan and pin min=max processor state. Record the GUID.
- **Thermal throttling** is the dominant threat to validity in a **15 W TDP, 4-core, fanless-ish Lenovo ultrabook**. Expect PL2 (~28-35 W) for ~28 s then decay to PL1 (~15 W). This means **run order changes the result**: a configuration run second is measured on a hot chip. Mitigations: fixed inter-run cooldown (60-120 s), log package temperature and PL throttle status every run, **randomize run order** (already mandated), discard the first warm-up run, and plot energy vs. run index to prove no drift.
- **AC vs battery**: measure on **AC** for RAPL runs (stable, no battery-saver DVFS caps), on **battery** only for the whole-machine cross-check. Never mix within a configuration. Note that on AC, `ChargeRate` activity perturbs whole-system power.
- **Background noise**: Modern Standby (S0 idle, confirmed) means background tasks run freely. Add a Defender exclusion for the dataset and working directories (real-time scanning of large .ply files will absolutely show up in your energy numbers), pause OneDrive — **note your project path is under `OneDrive\Desktop`, so OneDrive sync will touch your output files mid-run; move the working tree off OneDrive**. Disable Windows Update during measurement, close browsers, `powercfg /requests` to check for wake blockers.
- **Annex C documentation block** to emit automatically into every log: CPU model + microcode, `MaxClockSpeed`, RAM size/channels/speed, iGPU + Intel driver version, `winver` build (26300), power scheme GUID + PERFBOOSTMODE + PROCTHROTTLEMIN/MAX, AC-or-battery + charge %, measurement scope (**"PKG = CPU package only; excludes display, DRAM, SSD, Wi-Fi"**), RAPL ESU value read from `0x606`, tool versions, dataset + sequence hashes, seeds, **git commit of the measurement harness**, ambient temperature, and the idle baseline for that session.

Be explicit in the paper that **PKG ≠ whole machine**: on a 15 W-class laptop the panel, SSD and Wi-Fi are a large share of system power. Stating the scope is non-negotiable and is also your reason for the battery cross-check.

## PRIMARY recommended stack

**LibreHardwareMonitorLib v0.9.6 via pythonnet, reading RAPL MSRs directly, with boundary-delta joule accounting.**

- `LibreHardwareMonitor.zip` / `LibreHardwareMonitor.NET.10.zip` — https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/tag/v0.9.6 (v0.9.6, 2026-02-14)
- `pip install pythonnet` (then `PyHardwareMonitor`: https://github.com/snip3rnick/PyHardwareMonitor)
- .NET Framework 4.8.1 already present (release 533509) — nothing to install
- Run the harness from an **elevated** shell (one-time admin need; **no reboot, no test signing, no Secure Boot change**)

Read `0x606` once for ESU; then read `0x611` (PKG) and `0x639` (PP0) at every stage boundary; probe `0x641`/`0x619`/`0x64D` once and keep only those that advance plausibly. Compute `(new-old) & 0xFFFFFFFF` × ESU → joules. Pair every energy delta with `time.perf_counter()` (100 ns resolution, verified).

## FALLBACK stack

**hubblo signed Windows RAPL driver v0.0.5** (the signed `.sys`+`.cat`+`.inf`, so no test mode):
- https://github.com/hubblo-org/windows-rapl-driver/releases/tag/v0.0.5 (2024-05-24 era, v0.0.5 2024-05-10)
- `DriverLoader.exe install` / `start` as admin
- Optional CLI cross-check: `WinPowerMonitor` https://github.com/joular/WinPowerMonitor (GPL-3.0-only), 1 Hz
- Scaphandre Windows installer only if needed: `scaphandre_v1.0.0_installer.exe` from https://github.com/hubblo-org/scaphandre/releases/tag/v1.0.0 (note: v1.0.3 ships **no** assets)

**Independent cross-check (always do this, it's cheap):** `Get-CimInstance -Namespace root\wmi BatteryStatus` polled at 1 s on battery, trapezoid-integrate `DischargeRate` (mW) → J, for ≥5-minute runs only, acknowledging the measured ~4-5 s refresh.

## Brutally honest uncertainties

1. **Whether PP1/DRAM/PSys return real data on this specific Lenovo is unknown** and cannot be settled by any citation — OEM firmware decides. This is the first experiment to run. Budget for the possibility that **only PKG and PP0 are trustworthy**, which is still enough for S1.
2. **The 1 ms RAPL update is a hardware floor.** If a V-PCC stage is sub-10 ms, no tool choice fixes it — only loop-amplification or grouping does. Pre-commit to the 10 ms threshold.
3. **Admin rights are required and you do not currently have them** (`SeLoadDriverPrivilege` absent). If this is a locked-down university machine, **every RAPL option dies at once** and you fall back to battery + time-only profiling. Verify you can elevate *before* writing any code — this is the single biggest project risk.
4. **No C++ toolchain** means TMC2 isn't buildable yet; Build Tools 2022 is on the critical path, independent of energy.
5. Intel's own docs state RAPL is a **model-based estimate** (partly counter-driven), not a physical power meter; on client parts it's typically within ~5% of wall-plug for CPU-bound work but is not ground truth. Say so, and use the battery cross-check to bound it.
6. Scaphandre/hubblo are **stalled** (latest release assetless; README contradicts the blog). Fine as a fallback, wrong as a foundation.
7. **Thermal throttling in a 15 W chassis will likely be your largest source of variance** — larger than any tool-accuracy question. Randomized order + cooldowns + drift plots matter more than instrument precision here.

Sources: [Intel Power Gadget EOL discussion](https://www.insanelymac.com/forum/topic/358082-installing-intel-pcm-on-macos-12-intel-power-gadget-replacement/) · [IPG 3.6 archive](https://archive.org/details/intel-power-gadget-windows) · [IPG 3.6 specs/support range](https://www.majorgeeks.com/files/details/intel_power_gadget.html) · [Intel PCM Windows HOWTO](https://github.com/intel/pcm/blob/master/doc/WINDOWS_HOWTO.md) · [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) · [IntelCpu.cs source](https://raw.githubusercontent.com/LibreHardwareMonitor/LibreHardwareMonitor/master/LibreHardwareMonitorLib/Hardware/Cpu/IntelCpu.cs) · [PyHardwareMonitor](https://github.com/snip3rnick/PyHardwareMonitor) · [librehardwaremonitor-api](https://pypi.org/project/librehardwaremonitor-api/) · [Ubuntu WSL powercap bug #2022963](https://bugs.launchpad.net/bugs/2022963) · [scaphandre issue #386](https://github.com/hubblo-org/scaphandre/issues/386) · [hubblo windows-rapl-driver](https://github.com/hubblo-org/windows-rapl-driver) · [Scaphandre v1.0 blog](https://hubblo.org/blog/scaphandre-v1-0-is-here/) · [Scaphandre msr_rapl sensor docs](https://hubblo-org.github.io/scaphandre-documentation/references/sensor-msr_rapl.html) · [WinPowerMonitor](https://github.com/joular/WinPowerMonitor) · [CodeCarbon RAPL metrics](https://docs.codecarbon.io/latest/explanation/rapl/) · [RAPL in Action](https://www.researchgate.net/publication/322308215_RAPL_in_Action_Experiences_in_Using_RAPL_for_Power_Measurements) · [Cost of Energy Monitoring (RAPL overhead)](https://arxiv.org/html/2604.26815) · [EnergAt](https://arxiv.org/pdf/2307.05647) · [intel_rapl_msr.c](https://android.googlesource.com/kernel/common/+/ddd7e8b7b8483/drivers/powercap/intel_rapl_msr.c) · [Tiger Lake Mobile RAPL patch](https://lore.kernel.org/all/CAJZ5v0iXJjpw78rddpnyvr5zhpZAWMpWR+Wxz96Wiso36BpGKQ@mail.gmail.com/T/) · [PSys MSR 0x64D patch](https://lkml.iu.edu/hypermail/linux/kernel/1603.2/02415.html) · [Win32_Battery reference](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-battery) · [Win32_Battery DischargeRate issues](https://www.askwoody.com/forums/topic/wmi-battery-status-showing-discharge-rate-of-large-negative-number/) · [powercfg options / srumutil](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options) · [E3/SRUM dump](https://www.winhelponline.com/blog/generate-energy-usage-report-per-app-energy-estimation-engine-e3-dump-using-powercfg-exe/) · [HWiNFO 100 ms polling floor](https://www.hwinfo.com/forum/threads/sampling-polling-interval.10044/) · [powercfg PERFBOOSTMODE](https://gist.github.com/ehsan18t/268fa28f581e512a0a0df66b95daab88) · [i5-1145G7 specs](https://www.intel.com/content/www/us/en/products/sku/208660/intel-core-i51145g7-processor-8m-cache-up-to-4-40-ghz-with-ipu/specifications.html)