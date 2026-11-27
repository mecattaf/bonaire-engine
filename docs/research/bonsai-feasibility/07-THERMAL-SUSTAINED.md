> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 07 - Sustained load, thermals and duty cycle

Scope: can a launch-era PS4 (CUH-1000 series, Aeolia southbridge) hold GPU + full-memory inference continuously on headless NixOS, or must it run in bursts. Covers Bonsai 2.5 27B (headline), Ternary-Bonsai-2-9B and Ornith-1.5-9B (same Qwen3.5-9B graph).

Tags: MEASURED (someone ran it), SOURCE (read in code at a pinned SHA), INFERRED (my arithmetic, shown), UNKNOWN (what settles it). Web figures are secondary unless stated; I could not fetch Eurogamer/Digital Foundry or consolemods (HTTP 403 / blocked), so those come through search-result summaries and are labelled that way.

## Answer

1. **Nobody has measured it, so no duty cycle can be justified yet, and a fixed "1 h in 6" is the wrong shape.** UNKNOWN: no thread in the Garlic ecosystem reports a temperature, wattage or multi-hour run (prior 03 file, section on sustained load; confirmed again here: Garlic's repo has no thermal text and ps4-ai-benchmarks has none either). The only signs are a Pro fan-ramp anecdote.
2. **Recommended envelope: continuous operation under a temperature-governed load-shedding service, with a measured duty cycle only as the fallback if soak gates fail.** What decides it: the steady-state APU temperature versus the fan setpoint on each specific aged unit (can the fan hold the setpoint at full load?), plus the one temperature nobody can read, the GDDR5. A fixed schedule is blind to both; a governor is not.
3. **"Resident memory makes no heat" holds only for the data, not for the machine.** DRAM cells holding weights cost refresh only. But on Linux the GPU clock never drops (SOURCE, below) and GDDR5's interface burns power whenever its clock runs, so the Linux idle floor is likely above Orbis's menu idle. Heat comes from traffic (decode), ALU (prefill) and the always-top clock. Resident 8 GB adds a small constant, not a load.
4. **Telemetry exists and is concrete:** the Strawberry kernel registers a `ps4_fan` hwmon with `temp1_input` (one APU temperature, integer deg C, 1 s cache) and a writable `temp1_crit` that is actually the **fan setpoint**, not a shutdown limit. Nothing else is exposed: no fan RPM, no GDDR5, no southbridge, no wattage.
5. **Linux does not run a fan loop.** The driver only reads a temperature and writes a threshold byte; the closed loop must therefore live in firmware behind the ICC mailbox (INFERRED, details below). Linux also installs a 75 C threshold at probe, lower than the 80 C that sources report as the Phat/Slim default.
6. **Nothing in Linux protects the hardware.** No thermal zone, no amdgpu DPM/thermal controller (powerplay block commented out), no reclocking. Whether the firmware has its own hard cutoff is UNKNOWN. So the governor in section 7 is the only OS-side protection and must fail safe.

## 1. Hardware thermal facts

| Fact | Tag | Source |
|---|---|---|
| Launch board: 16 x 512 MB Samsung GDDR5 (K4G41325FC), 8 per board side; iFixit lists 8 x K4G41325FC with the other side separate, 8 GB total implies 16 | SOURCE (secondary) + INFERRED | [iFixit teardown](https://www.ifixit.com/Teardown/PlayStation+4+Teardown/19493), [Electronic Design 8 top / 8 bottom](https://www.electronicdesign.com/technologies/embedded/article/21798714/sony-under-the-hood-of-the-playstation-4) |
| Fan: custom centrifugal, 85 mm; heatsink clings to the EMI shield; board sits between two metal plates | SOURCE | iFixit teardown above |
| Underside GDDR5 is cooled by thermal pads to the metal support plate, which is part of the heatsink assembly; pad per chip, 0.8-1 mm; a 2 mm pad stops the APU seating | REPORTED (forum, iFixit Answers) | [tronicsfixforum pads](https://www.tronicsfixforum.com/t/thermal-pads-ps4-cuh-1115a/4610), [iFixit CUH-12XXA assembly](https://www.ifixit.com/products/playstation-4-cuh-12xxa-heat-sink-and-support-plate-assembly) |
| Wall power in-game: CUH-1100 148.6 W, CUH-1200 122 W (Dragon Quest Heroes, one tester); rated 250 W / 230 W | MEASURED (secondary) | [Wccftech](https://wccftech.com/ps4-model-cuh1200-performance-power-differences/) |
| Launch PS4: 80 W (menu) to 140 W (demanding games), per Digital Foundry as summarised by Softpedia (not re-verified) | REPORTED | [Softpedia](https://games.softpedia.com/blog/PlayStation-4-Consumes-Between-80W-and-140W-Heats-Up-to-45-Degrees-Celsius-113F-400830.shtml) |
| Original PS4 idle 85.6 W, gaming ~120 W (another tester); connected standby 8 W (NRDC) | REPORTED | [ecocostsavings](https://ecocostsavings.com/?p=3233), [NRDC](https://www.nrdc.org/experts/noah-horowitz/new-ps4-and-xbox-one-game-consoles-mixed-bag-energy-efficiency) |
| Slim (CUH-2000): Sony claims 28 % less energy than CUH-1200 and 16 nm APU; DF early test: 23 % below CUH-1200. 230 W x 0.72 = 165 W, which matches the 165 W rated figure quoted for Slim | REPORTED + INFERRED | [TweakTown](https://www.tweaktown.com/news/53769/new-ps4-slim-features-shrunken-16nm-apu/index.html) |
| Sony operating ambient 5-35 C (User Guide, quoted by guides) | REPORTED | search summary of PS4 guides; verify against the Sony guide |
| Fat-model southbridge: CUH-1000/1100 early = Aeolia, late Phat (CUH-12xx) = Belize, Slim/Pro Belize or Baikal | SOURCE | [DionKill revisions.md @da488ea](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/revisions.md) |

Differences that matter for Tom's fleet. CUH-1000-series units (the permanent nodes) are the hottest design: 28 nm APU, no revision savings, ~10 years of dried paste and pad set. The CUH-1200 drew ~18 % less in the same game (MEASURED, one tester), and the Slim less again, so the borrowed Slim will **under-represent** the thermal load of the permanent nodes. Treat Slim results as a lower bound and never as qualification of a CUH-1000.

Per-chip DRAM sensing: UNKNOWN. No source shows the GDDR5 temperature being read by any Linux or Orbis path. The Samsung datasheet case-temperature limit was not checked (UNKNOWN; fetch the K4G41325FC datasheet). A generic analogue: GPU-reported die temperature can be far below GDDR junction temperature on discrete cards ([DEV article](https://dev.to/yaro_dev/why-your-gpu-reports-75degc-while-your-vram-is-cooking-at-105degc-the-telemetry-gap-that-kills-llm-30m7), anecdotal), so APU temperature alone is not a proof the memory is safe.

### Aged-unit failure modes (REPORTED, repair community; none quantified)

- Dried thermal paste and dust-clogged heatsink/fan: the standard overheating cause; fix is cleaning plus repaste ([iFixit Answers](https://www.ifixit.com/Answers/View/156972/PS4+Blue+light+of+death+fix), [guides](https://www.slashgear.com/1652947/how-to-fix-playstation-4-overheating)).
- Overheat path on Orbis: on-screen warning, then flashing red light, three beeps, shutdown ([guide summary](https://www.slashgear.com/1652947/how-to-fix-playstation-4-overheating)). That tells us a protective shutdown exists in the Orbis stack; it does not tell us where it lives (see section 3).
- Blue light of death: many causes (PSU rail, VRM, HDD, bad RAM chips, APU solder). One repair-forum poster places the failed BGA between the APU substrate and silicon core under epoxy, which would make reflow/reball ineffective ([repair.wiki](https://repair.wiki/w/Playstation_4_Pulsing_Blue_Light_of_Death), [badcaps](https://www.badcaps.net/forum/troubleshooting-hardware-devices-and-electronics-theory/troubleshooting-game-consoles-other-weird-devices/65456-reflow-on-ps4-worth-bothering?p=1273906)). Mechanism for our case (INFERRED): thermal-cycling fatigue of lead-free BGA joints is driven by delta-T per cycle, so large repeated swings (idle ~50 C to full load ~80 C) are not free; steady moderate load is gentler than on/off duty at the same average. This argues against coarse duty cycling as a safety measure.
- Fan wear: bearing noise/ramp; the 85 mm blower is the only active part. Rising fan RPM at constant load is the aging symptom, but RPM is not readable (section 4).

## 2. What inference does to power (decode vs prefill)

Inputs from prior files: Garlic 9B decode reads 4.069 GB/token at 47.6 ms = **85.5 GB/s, 48.6 % of 176 GB/s peak** and ~23 % VALU utilisation at ~1.4 VALU ops/weight (02 file, lines ~75 and ~105). Ternary 27B reads ~5.70 GB/token (02, table).

- **Decode memory traffic is set by the kernel's achieved GB/s, not by the model.** At the same ~85 GB/s, the 27B at about 15 tok/s and the 9B at about 21 tok/s generate the same DRAM traffic (INFERRED: 85.5 GB/s / 5.70 GB = 15.0 tok/s). Games peak at the full 176 GB/s only transiently. So decode is not a light load: it is a half-peak, nearly continuous GDDR5 stream across all 16 chips with nothing to idle in between.
- **Ternary decode is not purely bandwidth-bound.** The 27B payload is 5.70 GB for roughly 27 B weights, about 1.7 bits/weight (INFERRED; parameter count assumed ~27 B). At 85 GB/s that is ~405 G weights/s versus Garlic's 151 G weights/s. Even at 1 VALU op/weight that is 405 G lane-ops/s = 44 % of the 18 CU x 64 lanes x 0.8 GHz = 922 G lane-ops/s ceiling (that ceiling is the 02 file's figure), and 62 % at Garlic's 1.4 ops/weight. So ternary decode sits between "memory-bound" and "both units busy", closer to a game-peak mix than the 9B Q3/Q4 case. UNKNOWN until the ternary kernel's op count is measured (05 file gates this).
- **Prefill is the ALU-saturating phase.** Batched prefill amortises weight reads, leaving ~1 MAD per weight per token. Ceiling: 922 G lane-ops/s / 27 G weights = ~34 tokens/s; at ~50 % efficiency ~17 tok/s, so a 16K prompt is ~16384 / 17 = ~960 s of near-continuous full-VALU load (INFERRED). The 9B equivalent (922/9 = ~100 ceiling) is ~50 tok/s. Games never present such an unbroken ALU plateau (frame bubbles, CPU waits), so **prefill is the likeliest worst case for the APU die**, decode for the DRAM.
- **Wattage: UNKNOWN.** Bracket only: games 122-149 W at the wall on CUH-1200/1100 (MEASURED, secondary), rated ceiling 230-250 W. Plan as "game-heavy until measured" and replace with wall-meter numbers at gate T2. Linux-specific idle is also UNKNOWN but is expected above Orbis menu idle because the GPU holds top clock (SOURCE below).
- Why Linux idle is warm (SOURCE): Strawberry README "the gpu clock stays at its top speed, it does not clock down when idle" ([README#L28 @88f8f43](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/README.md#L28)); `cik.c` has the `pp_smu_ip_block` (DPM) commented out for `CHIP_LIVERPOOL` ([cik.c#L2763](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/cik.c#L2763)); `liverpool_sclk_set_top` pins SCLK at the fused top divider, 12800/top MHz ([liverpool_clk.c#L263-L280](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/liverpool_clk.c#L263)). The pre-kexec loader also programs 800 MHz and CU power-gate mask 0x12 (18 CUs) for Fat/Slim ([kexec.c#L138-L166 @de22b91](https://github.com/ps4-linux/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/kexec.c#L138)). **Corrects 06 G4's hedge:** SCLK is not "whatever Orbis leaves"; two independent SOURCE paths set 800 MHz, so G4 is a confirmation, not a discovery.
- Memory pstate: `liverpool_smu_mempstate` and a raw `liverpool_smu_cmd` mailbox are write-only sysfs attributes ([liverpool_smu.c#L248, L269](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/liverpool_smu.c#L248)). Which index is which memory clock is UNKNOWN (settle: write each index while running a bandwidth kernel and read the GB/s; do it only on the Slim first).

## 3. Who decides on overheating, and does Linux drive the fan like Orbis

- **Fan control is written over ICC (the southbridge's embedded-controller mailbox), not by the APU OS.** SOURCE: ICC major 0x0A, minor 0x07 reads a 0x52-byte config, minor 0x06 writes a 0x34-byte one, threshold at byte 5, range 20-85 C in the driver; temperature via major 0x0B minor 0x01, byte 3 ([ps4-fan.h#L8-L27](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/ps4/ps4-fan.h#L8), [ps4-fan.c#L31-L100](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/ps4/ps4-fan.c#L31)). The Orbis path writes the same structure via `/dev/icc_fan` ([Zer0xFF gist](https://gist.github.com/Zer0xFF/4aa38d836a5696ed1b6486bb8e782b4a)), and the Linux `send_icc_cmd 0xA 6` uses the identical bytes. So Orbis and Linux use the same fan interface (SOURCE + REPORTED).
- **The closed loop is in firmware (INFERRED, strong).** The Linux driver contains no polling, no PWM write and no curve: only a getter, a setter and a 75 C write at probe ([ps4-fan.c#L231](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/ps4/ps4-fan.c#L231)), yet the README lists the fan as working and the field reports show Linux consoles not running away. A user reports setting the threshold to 0 gives extreme fan speed immediately from userspace (REPORTED, gist), which is what a firmware setpoint does. The embedded controller (the README's TODO calls it "emc and icc") is the likely owner. UNKNOWN: its exact control law (P-only? curve?) and whether the setpoint is "begin ramping" or "hold at". Settle at T3 by sweeping the setpoint under fixed load and logging temperature.
- **Setpoint defaults disagree across sources:** 80 C Phat/Slim, 79 C Pro, 83 C one Pro firmware (GBAtemp thread via search summary, REPORTED); consolemods says 40-79 C, ps4fancontrol 45-85 C, the Strawberry driver accepts 20-85 C. Do not trust any range; the driver's range is what the kernel will accept, not what the firmware safely allows. Reported hazards: threshold 0 causes extreme fan speed; below ~60 C the fan runs during idle; the value survives reboot but a PSU unplug resets it ([gist](https://gist.github.com/Zer0xFF/4aa38d836a5696ed1b6486bb8e782b4a)).
- **Orbis's shutdown logic is gone, the firmware's is unknown.** kexec hijacks the ICC shutdown query and takes over the machine ([linux_boot.c#L449](https://github.com/ps4-linux/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L449)), so any thermal-warning popup that lives in Orbis does not run. Linux registers `ps4_fan` with plain `devm_hwmon_device_register_with_info` and no thermal-zone flag, and has no amdgpu thermal controller. If the EMC firmware has an independent cutoff (the red-light/three-beep sequence suggests a hardware-owned path), it is the only backstop; UNKNOWN. Settle by a persisted last-temperature ring buffer (section 7) so any unexpected power-off yields its cutoff temperature; do **not** deliberately overheat a node to find it.
- **Aeolia vs Belize vs Baikal:** the driver's module description says "Aeolia/Belize"; the README says tested on Aeolia, Baikal slim/pro, Belize fat/slim/pro. Whether `ps4_fan` registers and reads correctly on Baikal Slim is UNKNOWN (settle at T0 on the Slim). The permanent CUH-1000 nodes are Aeolia, the best-covered case for this driver.
- **Naming trap:** `temp1_crit` is the fan setpoint ([ps4-fan.c visibility 0644](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/ps4/ps4-fan.c)). Generic tools (lm-sensors alarms, monitoring defaults, any systemd/thermal policy keyed off `crit`) will misread it as a shutdown limit. Configure alerts from our own table, never from `temp1_crit`.
- **Persistence of our write:** Linux writes 75 C at every module probe. Because the setting survives reboot until PSU power is removed (REPORTED), record the value Orbis had before kexec and restore it on a clean shutdown if the Orbis fallback matters (UNKNOWN whether Orbis rewrites it at boot; settle by reading `temp1_crit` before and after an Orbis boot).

## 4. Telemetry to collect and thresholds

Collectable from Linux today (SOURCE for all): `ps4_fan/temp1_input` (APU, whole deg C, cached 1 s; poll no faster than 1 Hz); `ps4_fan/temp1_crit` (setpoint, read/write); raw ICC replies through `/dev/icc` (0x0B/0x01, 16 bytes; 0x0A/0x07, 82 bytes) - dump both and diff under load: other bytes may carry more sensors or the fan duty, UNKNOWN; CPU P-state via `ps4-cpufreq` MSRs; GPU: dmesg for amdgpu resets/ring timeouts, SCLK by the on-GPU tick method already in 06 G4; our runtime's tok/s and GB/s per request. Not available: fan RPM, GDDR5 temperature, southbridge temperature, PSU/board temperatures, wattage.

Therefore add **three outside-the-box measurements** (no console modification): a wall-power logger on each node (a metered smart plug), a thermocouple or IR probe on the rear metal plate over the memory pads (the only proxy for GDDR5 case temperature; this proxy is INFERRED, calibrate it at T2), and a microphone SPL logger at fixed distance (fan RPM proxy; because RPM cannot be read, a rising dB at constant load is the wear/clog signal).

Thresholds, **provisional and relative to the setpoint T_f**, because absolute safe values are UNKNOWN and sensor semantics (die vs package vs board) are unconfirmed. They are replaced by measured plateau values at gate T3:

| Level | Trigger (APU `temp1_input`) | Action |
|---|---|---|
| 0 normal | below T_f - 3 | full service |
| 1 warm | >= T_f - 3 sustained 60 s, or slope > 1 C/min after 10 min of load | stop admitting new long prefill (cap prefill chunk), keep decode |
| 2 hot | >= T_f + 2 sustained 60 s (fan not holding setpoint = it has saturated) | decode only at reduced rate: insert idle gaps between dispatches; route new work to a peer node |
| 3 pause | >= T_f + 5, or any hwmon read failure for 30 s, or amdgpu reset/ring timeout | stop all GPU work; remain up so fan and sensor stay live; resume below T_f - 8 |
| 4 stop | unclean: sensor frozen, or the service itself is unhealthy | runtime refuses new work (dead-man lease, section 7) |

Rationale: with a setpoint controller the fan should hold temperature near T_f; exceeding it means fan authority is exhausted, which is the clean "this unit cannot sustain this load" signal and is independent of knowing the absolute shutdown temperature. If T_f stays at the driver's 75 C, level 2 is 77 C; if raised to 85 C, 87 C. Prefer leaving T_f at 75 C (below the reported 80 C default, so more fan, more margin) unless noise forces otherwise; every degree of setpoint trades margin for acoustics.

Also alert on: plateau temperature drift upward at constant load/ambient between weekly soaks (paste/dust/fan degradation), wall-W drift, SPL drift, any deterministic-output mismatch (below).

## 5. Qualification and burn-in, ordered by dependency

Durations below are test parameters, not work estimates.

- **T0 Telemetry exists (no model, no GPU load).** Boot each node (Slim first), confirm `ps4_fan` hwmon, read `temp1_input`/`temp1_crit`, dump raw ICC replies, record Orbis-time setpoint before kexec. Gate: sensor readable, stable, monotonic with a hand-warmed heatsink. Needs nothing from the kernel/kernel-writing track; precedes everything below.
- **T1 Physical baseline per CUH-1000 unit (before any soak).** Open, clean heatsink and fan, replace APU paste, verify a pad on every one of the 16 memory chips (0.8-1 mm; contact with the plate, not thickness, is the check), photo-log, record fan noise. Do this before T2 on the permanent nodes, because any thermal result taken on dried paste is not the number to design from, and a change in paste invalidates earlier readings. Do T1 on a node only when its thermal result is going to be used; the Slim does not need it first.
- **T2 Synthetic load calibration (no model).** Needs only a GPU kernel runner: the 06 G-series microbenchmarks suffice. Four steps, each held until the temperature slope is below 0.5 C per 10 min: (a) read-only streaming kernel at maximum achieved GB/s (the DRAM stressor, ~85 GB/s class and a full-bandwidth one), (b) VALU-only dependent-chain kernel (die stressor), (c) both together, (d) idle at top SCLK. Record APU temp, plate temp, wall W, SPL, fan-visible bytes. Output: the **decode-like, prefill-like and worst-case** power and plate/APU temperatures per node, and a time constant (heat-up and cool-down curve). This replaces every wattage bracket in section 2 with a measurement. It does not depend on any Bonsai kernel, so it can run now, contradicting the 05 file's ordering ("thermal follows the first sustained kernel run") only in part: the synthetic stage can precede kernels; the model-shaped soak still follows them.
- **T3 Fan authority and governor tuning.** Under T2(c), sweep setpoint (for example 65, 75, 85 C) and record plateau, fan loudness, and whether the temperature stays near T_f. Output: the control law, the real margins, and absolute values for the section 4 table. Also run once at a deliberately elevated inlet temperature to land near the upper end of Sony's 35 C ambient rating (use a box inlet, not a sealed enclosure). Gate: at T_f 75 C and 30-35 C inlet, full-load temp holds <= T_f + 2 on each unit; otherwise that unit gets a duty ladder (T5).
- **T4 Model-shaped soak (after the first sustained real kernel, and after 06 G1-G5).** In order: Ternary-Bonsai-2-9B PTQ1_0 decode loop (same graph as Garlic; first thermal comparison to Garlic's 85 GB/s), then a 16K prefill loop, then Bonsai 27B at 16K with ~7 GB resident (decode and prefill alternating, the real mix). Each run held until plateau, then a continuous soak of a stated length (suggest 72 h at 100 % duty per node, then a 7-day governor-on run with realistic request traffic; test parameters). Record the 06 G6 set plus temperature, W, SPL, governor level histogram. **Add a silent-error check:** hot GDDR5 or marginal voltage can corrupt without crashing, so every loop runs a fixed greedy prompt and compares all token IDs and a checksum of the recurrent state to a golden run from a cool start; any mismatch fails the gate. (Mechanism: GDDR5 cell/interface errors would not trigger the GPU-reset path; settles whether the unread DRAM temperature matters.)
- **T5 Duty ladder (only for a node that fails T3/T4).** Use the measured heat-up/cool-down time constant to choose on-time/off-time that keeps the peak below the level-2 trigger, preferring many short gaps (token-level idle insertion) over long off periods because large slow swings are the BGA-fatigue case (section 1). A one-hour-in-six schedule is then a result of the measurement for that unit, not an input.
- **T6 Fleet drill.** Kill the service, unplug the sensor path (force hwmon read failure), block the fan intake partially (on the Slim only, short, watching the governor), confirm level 3/4 fire and that the runtime refuses work. Confirm that a power loss leaves the last temperature record.

## 6. Operating-envelope recommendation

- **Continuous with governor (default), per node, set by that node's T3 result.** Decode-heavy interactive use is the expected duty; prefill is the part to throttle first.
- **What decides continuous vs bursty:** (1) at full synthetic load, does temperature hold within T_f + 2 at the warm-inlet test, (2) does the plate/memory proxy stay under the DRAM limit once that is known, (3) does the T4 soak produce zero token mismatches and zero resets. A unit failing any of the three gets duty-ladder treatment (T5), which is a per-unit setting, not a fleet-wide rule.
- **Heterogeneity is expected:** the Slim will likely pass where an aged CUH-1000 does not. Do not ship one node's duty cycle to the fleet.
- **Bonsai 27B specifically:** 7 GB resident is irrelevant to heat; the 27B's heat is the 16K prefill plateau and the near-peak mixed decode. If the 27B is the limiting load, the fallback is to prefill the 27B at a throttled chunk size and give 9B work to the hotter node. Per-model divergence here is runtime policy, not a blocker.
- **One optional lever worth a measurement after the above (not before):** decode at 9B Q3/Q4 has ~23 % VALU utilisation, so lowering SCLK to a listed lower state (the loader's tables include 673 MHz, kexec.c#L146-L166) might cut power with small tok/s loss. INFERRED only; whether bandwidth also falls with SCLK on this part is UNKNOWN. Linux exposes no SCLK knob, only the write-only raw SMU mailbox, so this requires reverse-engineering the divider path in `liverpool_clk.c` (settle: build a debug sysfs on the Slim, measure GB/s and W at each divider). Not a first-wave item.

## 7. Fleet-side policy (NixOS)

A single small systemd service on each node ("thermal governor"), declared in the host module so it cannot be omitted, with these behaviors only:

1. Find the hwmon whose `name` is `ps4_fan`; read `temp1_input` at 1 Hz (more is pointless: 1 s kernel cache).
2. Compute the level from section 4 with hysteresis (enter on 60 s sustained, exit at T_f - 8) and write one line of state (level, temp, setpoint, W if a plug is read) to a small file the runtime watches and to the journal.
3. **Dead-man lease:** the governor renews a lease file every few seconds; the inference runtime refuses to dispatch GPU work without a fresh lease. If the governor, the hwmon read, or the ICC path dies, level 4 follows automatically. Tying the safe state to absence of a heartbeat is the fail-safe; there is no other OS-side protection.
4. Persist the last 10 minutes of temperature samples to disk every few seconds (a ring buffer) so an unexpected power-off yields the true firmware cutoff.
5. At boot set the setpoint explicitly (the module writes 75 C anyway); on clean shutdown restore the pre-kexec value if known.
6. Expose temperature, level and the lease as metrics so the fleet router can send new requests to the cooler node and shed to a peer at level 2. The router change is a routing hint only; the two nodes remain independent replicas (matches FLEET.md).
7. NixOS-specific: keep the service in the node's closure, set `Restart=always`, run it outside the model sandbox, and test it under `~/.local/bin/runtime-test` first per the agent-runtime rules because it touches `/dev/icc`.

Do not build more than this. No predictive model, no fan PID replacing the firmware, no custom SCLK scheduler until T3/T4 show the need.

## What this means for sequence

- T0 (sensor exists on Aeolia, Slim/Baikal behaviour) precedes any thermal conclusion and any later gate; it needs nothing else.
- T1 (clean + repaste + pad check) precedes T2/T3/T4 on each permanent CUH-1000, because a baseline measured on aged paste gets invalidated by later maintenance.
- T2 (synthetic soak) needs only a GPU kernel runner (06 microbenchmarks), not a Bonsai kernel, and must precede T3.
- T3 (setpoint sweep, fan authority) must precede fixing any threshold in the governor and precedes any decision between continuous and duty-cycled.
- T4 (model-shaped soak) follows the first sustained real kernel and 06 G1-G5; it is the gate for the 27B headline; the 9B ternary comes first.
- The governor with the dead-man lease (section 7) must exist before the first unattended multi-hour soak on any node, because Linux has no OS-side thermal protection.
- T5 (duty ladder) is derived from T2/T3 time constants and exists only for units that fail; it is not a default.
- Never run an overheating probe on the permanent nodes; shutdown temperature is learned only from the ring buffer after an unplanned event.
- The deterministic-output check belongs in every soak from T4 on and is the only detector of DRAM-heat corruption that does not show up as a GPU reset.

## Boundary: take / adapt / leave

| Donor | Take | Adapt | Leave |
|---|---|---|---|
| Strawberry kernel [rmuxnet/linux @88f8f43](https://gitlab.com/rmuxnet/linux/-/tree/88f8f4308079fa3b542988816b18f2510ad8ce37) (`drivers/ps4/ps4-fan.c`, `sb-icc.c`, `liverpool_clk.c`, `liverpool_smu.c`) | `ps4_fan` hwmon (temp, setpoint), `/dev/icc` ioctl for raw dumps, fixed top-SCLK behaviour | A debug sysfs for SCLK/mem pstate on the Slim; the 75 C probe-time write becomes an explicit boot setting | The `temp1_crit` meaning in any generic tool; the DPM/powerplay block (disabled) |
| ps4-linux-loader / ps4-kexec [@de22b91](https://github.com/ps4-linux/ps4-linux-loader/tree/de22b91e58ecbb7151cb622047e2786f9a9b9965) | Evidence that the loader sets 800 MHz, pstate 3 and 18 CUs for Fat/Slim before kexec | Record pre-kexec fan setpoint | Orbis-side popup logic (it is gone after kexec) |
| ps4fancontrol (JKeyRandom), Zer0xFF gist | ICC bytes and warnings (threshold 0, below 60 C, resets on PSU unplug) | Reimplement as the governor's setpoint write, not as a separate daemon | Unverified ranges (40-79 vs 45-85) and the gist's typo values |
| Garlic ([garlic-llm @0dbdb78](https://github.com/leonardo-alegria/garlic-llm/tree/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee)) | The 85.5 GB/s, 48.6 % of peak decode figure as the thermal reference load | Its kernels as the T2/T4 load generators once ported | Anything thermal: none exists in the repo |
| [ps4-ai-benchmarks @c224542](https://github.com/Scottcjn/ps4-ai-benchmarks) | MEASURED GTT write-combined read 159-167 GB/s on a PS4 Pro (so ~85 GB/s is not a hardware ceiling) | Use as the streaming-stressor target for T2 | Its Pro numbers as Fat/Slim thermal evidence; it records no temperature, wattage or soak |
| Repair sources (iFixit, tronicsfixforum, repair.wiki, badcaps) | Pad, paste and failure-mode inventory for T1 | Pad thickness per unit (0.8 vs 1 mm) measured at T1 | Cost/probability claims (unsourced) |

## Corrections to prior files

- 06 G4 / PLATFORM follow-ups: SCLK at the top state is set by two code paths (loader and `liverpool_sclk_set_top`), not left to Orbis; G4 becomes a confirmation. The `GPU clock stays at max when idle` known issue is thermally material: it raises the Linux idle floor versus Orbis.
- PLATFORM.md and the 03 file treat thermals as wholly unmeasured with no telemetry; telemetry does exist (hwmon + `/dev/icc`) and the fan is firmware-controlled, which this file establishes from source. Still no measurement of any kind exists.
- 05 item 8 ("thermal follows the first sustained kernel run") is only partly right: synthetic soak (T2) and fan authority (T3) can and should run before any Bonsai kernel; only the model-shaped soak (T4) waits for it.
- 02 estimates the 9B decode as bandwidth-bound with headroom (23 % VALU); the same arithmetic applied to the ternary 27B gives 44-62 % VALU utilisation at 85 GB/s (INFERRED above), so the ternary decode is thermally closer to a mixed game load than the 9B Q3/Q4 reference.

## Unknowns (what settles each)

| Unknown | Settled by |
|---|---|
| Wattage idle/decode/prefill on Linux, per unit | Metered plug at T2 |
| GDDR5 temperature and its limit | Plate thermocouple calibration at T2 plus the K4G41325FC datasheet; a token-mismatch soak at T4 |
| Firmware control law and any hard cutoff | Setpoint sweep (T3); persisted ring buffer after any unplanned off |
| What `temp1_input` measures (die, package, board) | Compare with IR/thermocouple on the heatsink and plate at T2 |
| Fan RPM / duty | Diff of raw ICC replies against loudness; otherwise the SPL proxy |
| `ps4_fan` on Baikal (Slim) and Belize | T0 on the Slim |
| Orbis setpoint and whether Orbis rewrites it | Read `temp1_crit` before/after an Orbis boot |
| Whether a lower SCLK saves power at no decode loss | Debug SCLK sysfs on the Slim, W and GB/s per divider |
| Setpoint defaults and valid ranges (80/79/83; 40-79 vs 45-85 vs 20-85) | Read back the firmware's reply on each unit; never write outside the range its reply shows |
