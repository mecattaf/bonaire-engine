# Original PS4 Linux 9B engineering trial

[Downloadable static trial and exact build sources](https://github.com/mecattaf/bonaire-engine/releases/tag/linux-trial-qwen9b-2026-12-04).
[Preservation identities](../../preservation/live-linux-qwen9b-2026-12-04.json).
The final tools and audited bundles are installed on the live PS4 under
`/var/lib/bonaire/candidates/qwen9b-20261204`. Its native `--help` and memory-only
`plan` check passed after installation, without GPU allocation or submission.
The final optional batched path still has host-only evidence.
The later [MTP and 27B overnight build](overnight-mtp-27b-2026-12-05.md)
is published separately and has not been installed or executed on the PS4.

On 2026-12-04, a live original CUH-1003A running NixOS and amdgpu generated
text through Bonaire using the exact Garlic Qwen3.5-9B Q4/Q3 control weights.
The first short run returned `El número secreto es 735` at 25.187538 tok/s
over seven measured decode steps. It deliberately stopped at eight output
tokens, before the answer finished. This is physical GPU inference evidence,
not an exact Orbis parity or complete console qualification claim.

[Raw receipts](../../qualification/evidence/2026-12-04/live-linux-9b/)
include the pinned weight identity, every GPU visibility check, token IDs,
per-step timings and the preserved failed clock cross-check.

## Runtime changes

The live map exposes 3,623,415,808 bytes usable GTT and 1,055,588,352 bytes
usable carveout VRAM. A page-aligned 896 MiB weight prefix is placed in VRAM,
with the remainder in GTT under one contiguous GPU VA span. The 16K plan uses
3,352,264,704 GTT bytes, 939,524,096 VRAM bytes and 82,797,592 host bytes.
No tensor codec, scale, shader arithmetic or control KV/state precision changes.

Linux's graphics VM needs ATC clear in the donor's buffer descriptors. The
explicit `linux_vm_bundle.py` adapter validates the exact pinned source and
complete CLRX disassembly, then clears only bit 24 in decoded descriptor
literals: eight diagnostic and 495 control edits. New fixed SHA identities
select these variants; the canonical bundles and qualified path remain.
Both variants disassemble and reassemble exactly with pinned CLRX.

The loaded matching-kernel native fan module makes the real hwmon telemetry
available to the unchanged governor. The actual fan target remains 80 C.
See [module source and provenance](../../device/ps4-telemetry/README.md).

The runner's explicit `run-linux-trial --allow-linux-source-inputs` mode uses
the source RoPE formula and donor-default SWAR choices. It leaves
`bq_package_ready`'s Orbis-input requirements intact. The recorded December 4
scalar trial receipts report
`console_qualified:false`, `orbis_input_parity:false` and `mtp:false`.
Pinned whole-file hashes, every resident BO's actual GPU checksum, live
memory/thermal leases and fence ownership rules still apply. The loader
accepts only a checksum cost profile measured on this boot/device/map.

## Comparison boundaries

The donor's 31–39 tok/s text claim uses speculative MTP; its voice-mode
non-speculative description is about 22 tok/s. Bonaire's current measured
path has no MTP. Its seven-step 25.2 tok/s result is consistent with the
project's 17–25 non-MTP range but is too short to establish sustained speed.
A subsequent 256-token generation run measured **24.780024 tok/s** across
255 decode steps, with coherent text and no GPU faults/reset/timeout. Actual
4K/16K prompt recall is still pending here.
16K allocation alone does not establish 16K inference correctness.

The first 4K attempt loaded and GPU-verified every weight piece, then stopped
after 458 prompt positions when both sensors reached 85 C. The native governor
entered level 3 and refused the next submission. The process exited 40 with
no GPU fault/reset/timeout. Its raw failed run and thermal trace are retained;
this is not a 4K correctness pass. The cooldown latch remains in force.

Tom's placement is fixed for this run, with airflow rated 5/10 and possible
dust. He explicitly retained factory fan/clock behavior. The actual fan
target remains 80 C; no fan-control or clock write is authorized or performed.
The recorded governor requires both sensors below 72 C before clearing its
thermal latch. Do not start a fresh governor merely to evade that cooldown.
At wrap-up the test governor exited through its normal SIGTERM handler,
returned 40 for the thermal intervention and revoked the lease at level 4.
No inference or test governor process remains running.

The final source additionally exposes the existing donor prefill kernels as
explicit `--prefill-batch 4|8|16` trials and offers
`--prefill-idle-ms 0..1000` to reduce workload duty. Both default to the original
scalar/unpaced path. These additions pass host checks but have **no physical
GPU execution evidence** after the thermal stop. They do not relax any
thermal, memory, fence, chunk or 500 ms GPU-work cap. Generation timing remains
separate from any intentional prefill pacing. Long-context and sustained
thermal qualification remain open.

The clock probe's dependent-add cross-check failed and remains preserved.
Shader-free EOP calibration independently passed at about 100 MHz; do not
substitute the reported 27 MHz counter for EOP timing. The initial core-2
softirq spin is unresolved. Full A1/A5, Orbis parity and long thermal/correctness
gates remain open. No GPU fault, timeout or reset occurred in the first run.

## Operator entry points

`bonaire-control --help` documents `plan`, `calibrate` and `run-linux-trial`.
Use the installed `bonaire-governor` with its real fan target and a bounded
foreground sample count, then pass its fresh lease explicitly to both
commands. Calibration measures 256 MiB checksums in GTT and VRAM and emits
`checksum.cost` beside its actual EOP and checksum receipts. Every trial
requires a new output directory; no retry or background inference service is
installed. Run through `runtime-test --allow-render /dev/dri/renderD128 --`.
Model weights and the pinned tokenizer asset must be supplied outside Git.
