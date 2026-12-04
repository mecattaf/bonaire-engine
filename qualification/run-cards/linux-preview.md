# Linux platform preview, operator only

Class: bounded diagnostic candidates; capacity is heavy. Source and binaries
are host-tested candidates. No PS4 execution has been qualified. This card
does not authorize flashing, rebooting, kernel changes or a reset test.

For the original 2013 CUH-10xx/Liverpool/Aeolia unit, complete the matched
universal/Aeolia external Linux boot and management/cooling checks in
[Phase A](../../docs/operations/original-2013-arrival.md) first. Use the exact
kernel, modules, initramfs, root and first-line loader arguments recorded for
that unit. Do not mix the former psX image with this candidate or infer
compatibility from another unit. Record CUH, southbridge, firmware, exploit
route, boot-set hashes, boot ID and observed fan setpoint in the private
operator receipt. Keep Orbis off the Internet.

Use a current candidate drop whose release receipt binds this guide and its
source revision. It must include the fan-target check and exclusive lease
lock, repeated live-lease admission checks and capacity preflight described
below. A successful build alone does not publish or qualify that drop.
The immutable November preview has older behavior and cannot supply these
guarantees; preserve its archive and receipts unchanged.

The archive contains a top-level `bonaire/` directory. The operator extracts it
under `/var/lib/`, producing the install prefix `/var/lib/bonaire`; use a new
destination and preserve any earlier drop. From `/var/lib/bonaire`, verify
`sha256sum -c SHA256SUMS` before execution. Create the absolute output parent
`/var/lib/bonaire/qualification/runs/ps4-dummy/` first. Replace UTC in each output
name with its actual UTC timestamp. Every diagnostic output directory must be
new. Use the declared on-console runtime-test version with `--allow-render`
support, and verify that it can create its private runtime/PID/IPC namespaces.
An absent or incompatible wrapper blocks the stage; do not bypass it.

Every uppercase placeholder below must be replaced from the reviewed private
unit/run record before execution. `RENDER_NODE` is the actual qualified
`/dev/dri/renderD<number>` path, passed both to runtime-test and the diagnostic.
`EXPECTED_GTT_BYTES` is the exact byte count derived from this boot's reviewed
loader/kernel memory map and checked against its queried GTT. Do not reuse an
old example, convert a nominal reservation by guesswork or choose a value just
to make admission pass. The examples describe the reviewed G configuration;
a different configuration needs its own plan. Replace `UTC` with a new run's
actual timestamp and `SETPOINT` with the observed target in degrees Celsius.

Keep installed binaries owned by root. Make only the new result directories
writable by the console's `tom` account:

```sh
sudo install -d -m 0750 -o tom -g users \
  /var/lib/bonaire/qualification \
  /var/lib/bonaire/qualification/runs \
  /var/lib/bonaire/qualification/runs/ps4-dummy
```

After the read-only H0 and cooling H1 checks, start the current governor in
its own attended terminal. The observed `ps4_fan/temp1_crit` is the firmware
fan setpoint, not a shutdown temperature. It must be 40–85 °C and exactly
match `--setpoint`; do not substitute the default 75 °C. The governor reads
the target and does not change fan control:

```sh
/home/tom/.local/bin/runtime-test -- \
  /var/lib/bonaire/bin/bonaire-governor \
  --lease /var/lib/bonaire/qualification/C1.lease \
  --telemetry /var/lib/bonaire/qualification/UTC-governor.telemetry.csv \
  --setpoint SETPOINT
```

The current governor latches level 4, revokes its lease and exits on a missing,
invalid or changed target. It takes an exclusive native lock on the stable
`C1.lease.lock` inode. Keep that file in place: deleting it can permit two
producers to lock different inodes. A competing producer exits without
altering the active lease; startup after acquiring ownership revokes a dead
predecessor's lease. Normal termination also revokes the lease. Keep the
absolute lease path shared between the separately isolated processes.

Wait for valid readings from both sensors, matching target telemetry and
governor level 0. Complete H2 review before GPU admission. In a separate
terminal collect identity, using the same actual render node in both places:

```sh
/home/tom/.local/bin/runtime-test --allow-render RENDER_NODE -- \
  /var/lib/bonaire/bin/bonaire-diag identity \
  --render-node RENDER_NODE \
  --out /var/lib/bonaire/qualification/runs/ps4-dummy/UTC-identity-linux \
  --boot-config G --expected-gtt-bytes EXPECTED_GTT_BYTES \
  --cuh-model CUH --southbridge BOARD --firmware FW \
  --lease /var/lib/bonaire/qualification/C1.lease
```

Identity records caps and memory; with a fresh lease it also attempts no-shader EOP calibration. Exit 30 leaves A1 incomplete pending the joined boot/MTRR/PAT/AHCI evidence. Return that collection for review before advancing to shader execution. MemTotal must match the map model, expected GTT must match the actual loader first-line pages_limit, both sensors must work, and EOP must calibrate before A1 can close.

After A1 has been reviewed, run the unchanged control self-test:

```sh
/home/tom/.local/bin/runtime-test --allow-render RENDER_NODE -- \
  /var/lib/bonaire/bin/bonaire-diag selftest \
  --render-node RENDER_NODE \
  --out /var/lib/bonaire/qualification/runs/ps4-dummy/UTC-selftest-linux \
  --kernels /var/lib/bonaire/share/bonaire/garlic-control/kernels.bin \
  --boot-config G --expected-gtt-bytes EXPECTED_GTT_BYTES \
  --cuh-model CUH --southbridge BOARD --firmware FW \
  --lease /var/lib/bonaire/qualification/C1.lease
```

This exercises exact copy, chained add plus CPU rewrite, an exact power-of-two RMSNorm fixture, and a complete Q4S tile with independent logical-matrix expectations. Its criterion is zero mismatches. It preserves the canonical kernel bytes and uses deliberately different CPU/GPU addresses.

After the self-test passes, the same wrapper and identity arguments apply to `clocks`, `coherence` and `capacity`. Replace `--kernels` with:

```sh
--diag-kernels /var/lib/bonaire/share/bonaire/diagnostic/kernels.bin
```

Use new output directories. Run coherence separately with `--domain uswc`, `--domain cached` and `--domain vram`; require `--rounds 1000` and zero mismatches. Cached GTT is diagnostic readback only. The recorded flush sequence is conservative; a minimal-sequence claim remains open.

Capacity defaults to 64 MiB. Begin with that small request only after A1/A2
review, then return to the headless card's H4 review before increasing it.
Each larger `--target-mib REVIEWED_TARGET_MIB --domain uswc` needs an explicit
per-stage budget and completed prior run. The accepted CLI ceiling of 7066
MiB is not a safe default or permission for an initial seven-GiB request.

Current admission requires `MemAvailable` to cover pending GTT backing plus
400 MiB OS reserve and 32 MiB diagnostic-context budget before allocation.
The capacity probe rechecks this 432-MiB headroom plus remaining backing
before each allocation, and rechecks the headroom before touching buffers.
These are snapshots, not a reservation against unrelated processes. VRAM
uses a separate backing ledger; it is not subtracted as system GTT backing.
The older 128-MiB post-touch/high-water floor is still an absolute failure
criterion, not the current admission budget. Do not weaken the new check to
reproduce an old archived capacity attempt.

Every destination is allocated before touch and every dword enters the
GPU-read checksum. The checksum is `mix-sum32-xor32-v1`; it is not a
cryptographic model identity. A3 additionally needs reviewed high-water,
background-load, OOM, TTM-swapout and reset observations. Allocation alone
does not pass A3.

The clock command reports raw EOP/s_memtime data and independent clock candidates. Exit 30 keeps A5 open for console validation and the MCLK route cross-check. No cross-platform tok/s comparison is qualified by a driver-reported clock.

Collect `dmesg.txt`, boot logs and the private cycle operator.jsonl alongside all untouched run directories. The diagnostic writes run.json first and captures meminfo.before/after. Keep the governor telemetry and its termination receipt. Review private identifiers before committing any returned data.

Abort on any new ring timeout/reset, governor level 3 or higher, missing or
stale lease, mismatched hash/numerical result, exit 20, lost management or
abnormal physical behavior. This card does not admit a dedicated reset
probe. Preserve in-flight fence/ownership evidence and submit no further
work. Keep the node up if it remains responsive and return the evidence.
Do not replay an interrupted command, retry a hang-inducing step, restart
Herdr/user manager, change the job timeout or raise submission caps.

## Unknowns and proposed defaults

The console has not run this code. Config V, changed DPM/loader arguments,
another board family and a different network policy need their own reviewed
plan. Reset and mempstate experiments are outside this card. No model is
split across consoles.

The [November preservation catalogue](../../preservation/catalog.json) fixes
the earlier preview identities. Its psX image assumptions, fixed example
GTT value, older governor and 128-MiB capacity floor describe those historic
artifacts only. This guide updates the current candidate procedure; it does
not upgrade an old binary or rewrite any historical receipt.
