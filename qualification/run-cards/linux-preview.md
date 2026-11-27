# Linux platform preview, operator only

Class: safe probes; capacity is heavy. Source and binaries are host-tested candidates. No PS4 execution has been qualified. This card does not authorize flashing, rebooting, kernel changes or a reset test.

Use the unchanged psX boot image for the first G-config collection. Record the CUH label, southbridge, firmware, exploit route, boot-image receipt and pre-kexec fan setpoint in the private operator receipt. Keep Orbis off the Internet. The engine developer does not contact the console.

The archive contains a top-level `bonaire/` directory. The operator extracts it
under `/var/lib/`, producing the install prefix `/var/lib/bonaire`; use a new
destination and preserve any earlier drop. From `/var/lib/bonaire`, verify
`sha256sum -c SHA256SUMS` before execution. Create the absolute output parent
`/var/lib/bonaire/qualification/runs/ps4-dummy/` first. Replace UTC in each output
name with its actual UTC timestamp. Every diagnostic output directory must be
new. Use the console's PR #819 runtime-test, which supports `--allow-render`.
Do not substitute the NAS wrapper's older options.

Keep installed binaries owned by root. Make only the new result directories
writable by the console's `tom` account:

```sh
sudo install -d -m 0750 -o tom -g users \
  /var/lib/bonaire/qualification \
  /var/lib/bonaire/qualification/runs \
  /var/lib/bonaire/qualification/runs/ps4-dummy
```

Start the governor in its own attended terminal. Replace SETPOINT with the recorded fan setpoint; the governor does not change it:

```sh
/home/tom/.local/bin/runtime-test -- \
  /var/lib/bonaire/bin/bonaire-governor \
  --lease /var/lib/bonaire/qualification/C1.lease \
  --telemetry /var/lib/bonaire/qualification/C1.telemetry.csv \
  --setpoint SETPOINT
```

Wait for valid readings from both sensors and governor level 0. In a separate terminal collect identity, replacing the three identity placeholders from the operator receipt:

```sh
/home/tom/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- \
  /var/lib/bonaire/bin/bonaire-diag identity \
  --out /var/lib/bonaire/qualification/runs/ps4-dummy/UTC-identity-linux \
  --boot-config G --expected-gtt-bytes 7784628224 \
  --cuh-model CUH --southbridge BOARD --firmware FW \
  --lease /var/lib/bonaire/qualification/C1.lease
```

Identity records caps and memory; with a fresh lease it also attempts no-shader EOP calibration. Exit 30 leaves A1 incomplete pending the joined boot/MTRR/PAT/AHCI evidence. Return that collection for review before advancing to shader execution. MemTotal must match the map model, expected GTT must match the actual loader first-line pages_limit, both sensors must work, and EOP must calibrate before A1 can close.

After A1 has been reviewed, run the unchanged control self-test:

```sh
/home/tom/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- \
  /var/lib/bonaire/bin/bonaire-diag selftest \
  --out /var/lib/bonaire/qualification/runs/ps4-dummy/UTC-selftest-linux \
  --kernels /var/lib/bonaire/share/bonaire/garlic-control/kernels.bin \
  --boot-config G --expected-gtt-bytes 7784628224 \
  --cuh-model CUH --southbridge BOARD --firmware FW \
  --lease /var/lib/bonaire/qualification/C1.lease
```

This exercises exact copy, chained add plus CPU rewrite, an exact power-of-two RMSNorm fixture, and a complete Q4S tile with independent logical-matrix expectations. Its criterion is zero mismatches. It preserves the canonical kernel bytes and uses deliberately different CPU/GPU addresses.

After the self-test passes, the same wrapper and identity arguments apply to `clocks`, `coherence` and `capacity`. Replace `--kernels` with:

```sh
--diag-kernels /var/lib/bonaire/share/bonaire/diagnostic/kernels.bin
```

Use new output directories. Run coherence separately with `--domain uswc`, `--domain cached` and `--domain vram`; require `--rounds 1000` and zero mismatches. Cached GTT is diagnostic readback only. The recorded flush sequence is conservative; a minimal-sequence claim remains open.

Capacity defaults to a small allocation. Only after A1/A2 review, request the G-config target with `--target-mib 7066 --domain uswc`. Every destination is allocated before touch, every dword enters the GPU-read checksum, and MemAvailable must remain at least 128 MiB. The checksum is `mix-sum32-xor32-v1`; it is not a cryptographic model identity. A3 additionally needs external background-load, OOM, TTM-swapout and reset observations. Do not call allocation alone an A3 pass.

The clock command reports raw EOP/s_memtime data and independent clock candidates. Exit 30 keeps A5 open for console validation and the MCLK route cross-check. No cross-platform tok/s comparison is qualified by a driver-reported clock.

Collect `dmesg.txt`, boot logs and the private cycle operator.jsonl alongside all untouched run directories. The diagnostic writes run.json first and captures meminfo.before/after. Keep the governor telemetry and its termination receipt. Review private identifiers before committing any returned data.

Abort on any ring timeout/reset outside its dedicated reset probe, governor level 3 or higher, a mismatched hash, or exit 20. Keep the node up and return the evidence. Do not retry a hang-inducing step, restart Herdr/user manager, change the job timeout, or raise submission caps.

## Unknowns and proposed defaults

The console has not run this code. Config V, DPM arguments, image/southbridge selection and the isolated link remain boot-thread/operator work. Reset and mempstate experiments are outside this card. No model is split across consoles.
