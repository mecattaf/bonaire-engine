# Original 2013 PS4 supervised headless qualification

Scope: one original CUH-10xx, Liverpool/Aeolia unit already through
[Phase A](../../docs/operations/original-2013-arrival.md). No console result
is claimed by this card. Record the exact source/drop, private unit receipt,
boot ID and command line before a run. Keep one serial workload active.

The final-location H0–H2 evidence collected at the end of Phase A may be
reused only for that same uninterrupted Linux boot and unchanged placement.
A clean shutdown, another exploit/Linux launch or a change to the cooling
arrangement requires fresh H0–H2 evidence before any GPU submission.

Codex runs on NAS, and uses the existing pinned SSH identity to the PS4.
Compilation/model conversion runs on Strix. The PS4 runs only the named
bounded stage. A network drop does not authorize an automatic replay.

## Before each stage

Create a new private result directory. Preserve the previous run verbatim.
Record the command argv, source/binary/kernel/model hashes, start/end UTC,
boot ID, observation boundary and expected numerical output. Copy the
criterion into the result before execution; do not loosen it after a failure.
The caller must inspect the exit code and receipt, not just generated text.

Keep the physical recovery path and operator available for the initial
device stages. No reboot, reset, suspend, internal-disk write, fan-control
write, voltage/clock change or submission-limit change is part of this card.
Do not clear failure logs or restart NAS/PS4 user managers or unrelated
services to obtain a passing run.

The on-target runtime-test wrapper is required for runtime-sensitive tests
and GPU diagnostics, including SSH execution. Verify its declared version
and supported options; absence is a stop, never permission to run against
the live runtime. Keep governor lease/evidence paths absolute so the
private `/run/user` trees do not accidentally separate producer and consumer.

## Stop conditions

Stop submitting new work immediately on a missing/stale/foreign-boot lease,
governor level 3/4, missing/implausible sensor, recorded fan-target mismatch,
unexpected rising temperature, lost management, any wrong checksum/token,
OOM/swapout, or a new amdgpu ring timeout/reset. Lower governor levels still
require their chunk cap and idle-gap action; reading a lease alone does not
implement them.

If an accepted bounded submission is in flight, stopping further work is not
proof it can be preempted. Preserve its fence/ownership record and do not
free in-use buffers or submit another copy. The fresh-lease check, bounded
submissions and retained-resource policy are complementary controls.

If there is smoke, an electrical smell, a stopped/grinding fan, a thermal
warning or abnormal physical behavior, the operator stops use and follows
the hardware safety instructions. Software should not keep testing merely
because a reported temperature remains below a policy threshold.

## H0 Management and identity

With no inference or desktop workload, collect `ps4-host-check --json`,
kernel release/command line, boot ID, `findmnt /`, `MemTotal`, `MemAvailable`,
DRM PCI identity, module/firmware status, route, link status and boot log.
Confirm the wired MAC and reserved address match the private receipt, and
that a second new SSH login succeeds. Resolve actual render node identity;
do not infer `card0` or `renderD128` solely from the filename.

Check deltas in `/proc/interrupts` and CPU softirq use at idle. Aeolia has a
documented PHY interrupt storm that can occupy one core. If present, retain
the sample and keep compute qualification blocked pending the smallest
reviewed kernel repair. JUPI's opt-in PHY-polling patch is source evidence,
not a switch available in every kernel. Do not add a polling daemon to
reimplement its driver contract.
[Aeolia repair and measurements](https://github.com/kamdog6414/jupi/blob/20a5b195/benchmarks/2026-11-24-freed-core/RESULTS.md)

H0 is preliminary read-only admission: it does not issue GPU commands or
close A1. Retain the memory-map, MTRR/PAT/AHCI and source evidence for the
later A1 review. H1 establishes sensors and physical cooling observations;
H2 establishes the governor lease. Only then can H3 run no-shader EOP
calibration and close A1. Use actual expected GTT values from this boot's
loader arguments, not an old example's number.

## H1 Sensor and physical fan observations

Identify hwmon entries by `name`, then record raw values and units for
`ps4_fan/temp1_input`, `ps4_fan/temp1_crit` and
`k10temp/temp1_input`. The first is APU temperature; `temp1_crit` is the
firmware fan **setpoint**, not a shutdown temperature. The pinned Strawberry
driver caches readings for roughly one second and sets a 75 °C target at
probe; those source facts do not prove this boot has that driver or target.
[Pinned fan driver](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/ps4/ps4-fan.c)

The operator observes that the blower runs and that exhaust flows without
obstruction. Record abnormal bearing noise or unexpected surging. No fan
RPM or GDDR5-temperature reading exists in this interface; leave those
fields unavailable. Never fill them with an inferred number.

Take a fixed 300-s idle trace at 1 Hz with inlet temperature and placement
recorded. This is a test window, not a setup-time estimate. Require all
samples, stable management, no new kernel faults and no abnormal continuing
temperature rise. Review raw sensor offsets; do not calibrate two sensors
by forcing them to agree. Missing/implausible readings, read failures or a
large unexplained disagreement keep the gate open. The pinned fan driver
reports whole-Celsius temperature steps: equal samples at idle alone cannot
distinguish a stable temperature from a stuck measurement. Preserve the raw
trace and investigate unexplained lack of response during later ordinary,
qualified load; do not heat or obstruct the intake to force a change. Idle
plausibility is not proof of loaded cooling or live sensor refresh.

After those initial observations, the installed C7 governor can collect the
bounded trace using its existing option. Use the verified versioned prefix
and a new UTC-labelled path:

```sh
/home/tom/.local/bin/runtime-test -- \
  /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/bin/bonaire-governor \
  --lease /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/qualification/H1-UTC.lease \
  --telemetry /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/qualification/H1-UTC.telemetry.csv \
  --setpoint OBSERVED_SETPOINT_C --samples 301
```

Require exit 0, all 301 valid samples and at least 300 seconds between the
first and last `monotonic_ns` fields, alongside the physical/thermal criteria.
The first sample is immediate. The bounded process revokes its lease at
exit; it supplies no ongoing H2 admission. Start a fresh continuous governor
after reviewing the trace. This command is source-reviewed; no real-console
trace has been collected here.

No setpoint sweep or fan PWM test is authorized here. Retain the observed
target. The governor reads and checks it; it does not replace the firmware's
fan loop. If fan authority is still unproven, remain attended and do not
admit a sustained unattended workload.

## H2 Lease and supervisor behavior

Run the current governor with the observed setpoint, new telemetry path
and absolute lease path; inspect its `--help` from the exact installed drop.
The existing invocation shape is:

```sh
/home/tom/.local/bin/runtime-test -- \
  /var/lib/bonaire/bin/bonaire-governor \
  --lease /var/lib/bonaire/qualification/C1.lease \
  --telemetry /var/lib/bonaire/qualification/NEW-RUN.telemetry.csv \
  --setpoint OBSERVED_SETPOINT_C
```

Do not substitute 75 because it is a default. The recorded target must be
40–85 °C and exactly match the actual fan target. Missing, invalid or changed
target latches level 4, terminates the current governor and revokes work.
Telemetry records the observed target and is flushed to disk before lease
renewal. Verify continuous valid readings, agreement and level 0 before GPU
admission.

The existing relative policy is provisional per-unit operating policy,
not a table of Sony silicon limits. For a recorded target T:

| Level | Current policy | Required action |
|---|---|---|
| 0 | Below higher-level conditions | Normal bounded work, prefill cap 64 |
| 1 | At least T−3 for 60 s, or rising more than 1 °C/min after the initial 600 s | Prefill cap 16; review continuing rise |
| 2 | At least T+2 for 60 s | Cap 16 and at least 10-ms idle gap between admitted submissions |
| 3 | T+5 immediately, missing sensor, or reset policy | No new GPU submissions; preserve evidence and end this qualification run |
| 4 | Invalid/changed target, invalid time/configuration, or explicit revocation | No new GPU submissions; investigate before a new governor |

Sensor loss refuses work immediately; prolonged loss and reset handling
retain the pause policy. Even if a thermal pause later clears through
hysteresis, this qualification run does not automatically resume. Normal
governor termination explicitly revokes its lease.

The standalone governor reads hwmon and memory counters, not the kernel's
GPU-error log. Device/caller reset observations must still reach admission
policy, and NAS supervision must review new ring-fault/reset evidence. A
fresh temperature lease by itself does not attest that no reset occurred.
It also attests only the software's recent successful sensor reads: it is
not an independent fan watchdog, fan-RPM measurement or hardware shutdown
guarantee. Read timestamps cannot prove that a physically stuck sensor has
changed its measurement. Keep the physical and natural-load response gates.

Review the exact-drop host evidence for missing sensors, stale/foreign/future
leases, NaN and policy/lifecycle behavior as a prerequisite. Those compiled
unit-test programs are not installed in the preview; do not invent commands
or build them on the console.

For the prepared Nix image, [the verified standalone H2 recipe](../evidence/2026-12-04/h2-fixtures/h2-fixtures.sh)
repeats three available governor-only integration methods. From NAS, transfer
that exact script from the pinned guide checkout over the already trusted SSH
connection. Its SHA256 is
`ba6aa7112ae294155b37f211666108be5d6ca491c82acf270b5b68f0cbc9e6ad`.
As unprivileged `tom`, inspect and hash it, then execute it as a complete
standalone script with `sh`; do not source a fragment. It verifies the C7
binaries/source, extracts only two hash-bound stdlib files into a new private
directory, and invokes the three selected methods through the on-target
runtime-test wrapper. It uses the exact Python runtime of the pinned host
checker, so Python is not assumed to be on PATH. Missing/mismatched tools or
hashes leave H2 open.

[The recipe's generic USB-root VM evidence](../evidence/2026-12-04/h2-fixtures/README.md)
passed 3/3 with the actual image and C7 binaries. This proves neither PS4
hardware nor real cooling. The tests cover fake fan-target handling,
revocation and producer ownership; they do not replace the other host policy
tests. Never run the whole test module or its DRM methods as a shortcut.
Retain the printed fixture directory and complete result log. Do not rename
live hwmon files, unload fan drivers, block intake or deliberately kill a busy
GPU process. Keep synthetic evidence separate from console thermal evidence.

The current governor acquires a native exclusive lock for its lease path.
Keep its stable `<lease>.lock` file in place: deleting it can create a second
lock inode and break exclusivity. A competing producer exits without
changing the active lease; startup after acquiring ownership first revokes
any lease left by a dead predecessor. These changes require the new binary,
not the immutable November preview.

## H3 First GPU execution

After reviewed H0–H2, run A1's no-shader EOP calibration and join its result
to the retained memory-map, MTRR/PAT/AHCI and identity evidence. Review and
close A1 before running any shader. The exact commands and exit-30 boundary
are in [linux-preview](linux-preview.md).

Then run the unchanged tiny A2 control self-test from that card, with exact canonical kernel bytes,
the qualified render node and a fresh lease. It covers copy, chained add
with CPU rewrite, exact RMSNorm and a Q4S tile. Require zero mismatches,
zero new GPU faults and complete fence termination. An exit 20 or any fault
stops the ladder; an exit 30 leaves the named gate incomplete.

Keep the first workload deliberately small. A rendered triangle, successful
allocation or fluent sentence does not pass the numerical/control gate.
Do not run a broad operator stress sweep: the original-console community
has recorded hangs with failed GPU resets on both stock and patched drivers.

## H4 Coherence and bounded capacity

After A2, test the documented small coherence path before any large model.
Use `uswc` for production weights/state/code; cached GTT is a readback
diagnostic, not the weight allocation policy. Follow the existing separate
domain tests and zero-mismatch requirements; preserve their flush sequence.

Increase allocation only after the previous run completes and telemetry,
free memory, TTM counters and correctness are reviewed. Freeze a safe
per-stage headroom budget before each command. The current capacity probe
requires actual `MemAvailable` for pending GTT backing plus the existing
400-MiB OS reserve and 32-MiB diagnostic context budget before allocation.
It rechecks those snapshots before each allocation and touch; these checks
do not reserve pages against unrelated processes. VRAM backing retains its
separate ledger and is not subtracted from system `MemAvailable`.

A3's historical 128-MiB minimum remains an
absolute criterion in the old capacity probe, not permission to consume
all but 128 MiB during first bring-up. Small-stage qualification does not
admit a seven-GiB request. The final target requires the separate reviewed
A3 plan with all buffers resident, no OOM/swapout/reset and exact checksum.

## H5 Bounded load and cooling response

Repeat only a workload already numerically qualified at the current stage.
Freeze a short initial run of at most 60 s or its smaller work-count limit,
then return idle and review the temperature curve, physical fan response
and exact outputs before any expansion. Increase one variable at a time:
work count, residency or prompt length. Do not combine a new kernel,
compiler, memory policy and longer load in one test.

Longer fixed windows require a new admitted run record. Continue 1-Hz
telemetry and inlet observations through load and recovery. Reject a rising
plateau, recirculated exhaust, accumulating thermal offset, repeated
governor intervention, checksum drift or new driver fault. A measured fan
response under natural load is evidence only for that placement and unit;
quiet fan behavior far below its target is not a failed forced-ramp test.

Do not intentionally induce an overheat, blocked intake, abrupt power cut,
GPU reset or fan failure. A synthetic fixture checks safety policy without
creating the hazard. Do not decide a safe duty cycle from a temperature
snapshot or from another original console.

## H6 Model and H7 service admission

Prepared weight payloads must retain `inference_supported:false` until their
graph, tokenizer/template, embedding/head/sampler, provider and numerical
proofs are complete. A preparation manifest passing its hash check does
not authorize inference. The 16K validation floor, published tensor values,
FP16 KV and FP32 recurrent state remain unchanged.

For a complete candidate, start with the frozen short reference prompt and
greedy token/logit criterion. Then admit continuation/cache and progressively
longer prompts, reaching 16K only after the smaller run and memory budget
pass. Record time to first token, prompt/decode timing separately, peak
physical backing, temperature and exact software/model identities. A cold
run and warm continuation are different evidence.

Before routine service, prove clean cancellation between bounded work units,
client disconnect behavior, no reply from an unready provider, resource
ownership after timeout, and preserved results after a service-process exit.
Use the native service manager only once a real serving executable and its
shutdown contract exist. Do not invent an always-running supervisor to
compensate for missing runtime guarantees.

Routine service remains one admitted workload at a time. NAS owns routing
and schedules; the local lease and admission checks remain authoritative if
the NAS connection disappears. Keep public API exposure off until a real
authenticated service is qualified. A remote restart of that service, once
qualified, is distinct from rebooting the console.

## Recovery record

After a software failure, keep Linux and management up if they still work,
stop new dispatches and retain raw logs. Do not repeatedly submit the last
hanging operation. After management loss, mark the run interrupted and ask
the physical operator to inspect the console; do not infer completion or
replay it on reconnection.

Cold boot still requires the recorded physical Orbis/HEN/Linux sequence.
Never treat power-on, a router DHCP lease, SSH, service health and successful
inference as interchangeable readiness signals. Each has its own receipt.
