# Implementation frontier

## 28 December 2026 — Internal storage and model experiments

[Local model labs](docs/LOCAL-MODEL-LABS.md) cover Pups, Qwen4Exp and
[the two Granite image decoders](docs/IMAGE-LABS.md). The target is a single
original console using its internal drive for the OS and all inference data.
Earlier network-root measurements are historical. The new experiments run
on isolated compute. Physical local boot, disk service and execution of the
new graphs remain unverified. Keep the deployment and thermal gates intact.

## 22 December 2026 — Pups on one original machine

[PS4 paired inference measurements](docs/PUPS-PAIR-RESULTS.md) cover the
64-output coding comparison, the cost of expert misses, and exact prompt
restore. [Garlic transfer decisions](docs/PUPS-GARLIC-TRANSFER.md) distinguish
implemented work from open experiments.

**[Pups v2 completed a short GPU trial on the CUH-1003A](docs/PUPS-GPU-TRIAL.md).** The [field index](docs/PUPS-STUDIES.md)
separates three guarded CPU previews from the lab experiments. Keep Linux,
the existing NAS and the published v2 checkpoint. The GPU trial used the existing network root. Begin with [the visible controller rehearsal](docs/PUPS-HUMAN-REHEARSAL.md)
and review [admission](docs/PUPS-ADMISSION.md) before Linux work.

The [December 21 original](docs/PUPS-NATIVE.md) comes first, with separate
reviews after pages, bank and each CPU prediction. Compare the
[layer-only preview](docs/PUPS-LAYER-PREFILL.md) next. A matching result
is a prerequisite for the optional [grouped preview](qualification/evidence/2026-12-21/loyal/morning/drop/README.md).
Keep each manifest and [single-prediction receipt](qualification/pups_check/README.md)
separate. None of the three previews ships model weights.

| Question | Strongest result | What remains |
|---|---|---|
| Can prefill avoid repeated reads? | [One read per selected expert](docs/PUPS-LAYER-PREFILL.md) on prompts up to 16,320 IDs. At 443 IDs both later schedules require 7,689 expert fills. | [Compare three reviewed receipts](docs/PUPS-COMPARE.md) from the same boot. Count logical expert reads, NFS traffic and time independently. |
| Does grouping save time? | In the [six-round Strix comparison](docs/PUPS-CPU-CROSSOVER.md), grouping reduced median paired prompt time by 14.06% versus layer-only at 2,048 slots. Together the two changes cut prompt time by 35.79% versus the original, with 1.38% longer feedback. | The lab links use fixed capacity and synthetic admission. Measure actual slots and load time separately on the console. |
| Which memory savings matter? | The [Engram sweep](docs/PUPS-SWEEP.md) cut prompt page requests from 33,434 to 16,629 on the 16,320-ID log. In a separate experiment [growing the expert cache](docs/PUPS-GROWTH.md) saved 649 reads over 50 feedback positions. | Both are lab changes. The first prediction cannot measure a feedback improvement. |
| Where should four requests run? | [One model sharing prompt work](docs/PUPS-FOUR.md) and [verifying syntax](docs/PUPS-VERIFY.md) preserved all 1,084 greedy predictions across three panels. In a separate [project study](docs/PUPS-PROJECTS.md), grouping four requests cut logical expert reads by 55.8% with native tools at 1,920 slots. | Measure [NAS contention](docs/PUPS-UPLINK.md) before spreading related requests across machines. |
| Can the host trust a tool proposal? | [Compact instructions with a source index](docs/PUPS-COMPACT.md) gave 10/12 exact positive proposals and 5/6 correct declines on new projects. | On [harder corrections](docs/PUPS-CONTRAST.md) that fell to 4/12 and 3/6. [Selective context](docs/PUPS-SELECTIVE.md) needs independent host review. |
| Should we change the loader? | [Deferring first touch](docs/PUPS-COLD-BUFFERS.md) improved all twelve paired local starts. The biggest memory change was on early interruption. | The guarded path is unchanged. Check startup and sustained pressure on the target. |
| Which adaptation should ship? | [Stock low effort](docs/PUPS-DECISIONS.md) completed 10/12 short tasks by 64 outputs. The fitted specialist lost on held-out exact calls. | Retain one pass. Keep the host responsible for scope. [Four menu rotations](docs/PUPS-METHOD-AUDIT.md) agreed on one wrong directory. |
| Is the GPU ready? | [Short GPU run](docs/PUPS-GPU-TRIAL.md) matched the eight reference top fives. [Schedule simulation](docs/PUPS-EXECUTOR.md) reaches position 16,383. | Resolve the idle interrupt load and verify longer inputs, diverse prompts and sustained behavior. |

## 21 December 2026 — guarded Pack of Pups trial

[Native results and reproduction](docs/PUPS-NATIVE.md) cover CPU generation,
the Linux storage trial, 16K recall on Strix and the Bonaire executor.
The [new fork audit](docs/PUPS-FORK-AUDIT.md) includes native cache checks.
Start with one original PS4 using existing NAS storage and Linux.
No Pups console result, live cost profile or admission provider exists.

## 21 December 2026 — dense Loyal 6GB

[Dense 27B results](docs/LOYAL.md#original-loyal-6gb-on-one-machine) include
repeatable CPU generation, native vocabulary decoding, three dense gfx704 kernels
and a host memory replay of the exact 6.16 GB GGUF. The Strix lab used
real weights across every TQ1_0 shape. The full Bonaire graph and console
measurements are open. Control admission and thermal limits are unchanged.

## Earlier routing baseline — Loyal Pack of Pups

[Cache, routed kernels and short-prompt traces](docs/LOYAL.md) cover the
pinned Qwen4 MoE checkpoint. Six kernels build for gfx704. A sibling
build passed the routed branch check on Strix. The dense 27B GGUFs have
separate header and memory plans. No Loyal PS4 execution or throughput
measurement has occurred. The existing controls and admission gates stand.

## 5 December 2026: native MTP build and distinct 27B CPU slice

Qwen3.5-9B MTP now has an explicit package/CLI implementation with pinned
head loading, native draft/verify/accept/commit/carry and failure ownership.
264 donor trace cases match 84,937 dispatches byte-for-byte; the original
control's 182-case regression still passes. The full 16K plan fits the
recorded GPU map with 24,932,352 GTT bytes spare. 21 host C tests, eight
acceptance-source and three recurrent-source CPU tests, static Jaguar and
offline checks pass.
This is source/host evidence: no PS4 MTP execution or speed measurement.

The independent 27B PTQ/PQ slice validates its own 64 layers and 851 tensors.
Both actual full-vocabulary I/O protocols pass with zero head-weight bit
mismatches, exact top-10 IDs and worst head NMSE8.88e-14. Current GPU residency
does not fit; native GTT configuration yields an explicit PTQ capacity
hypothesis while preserving FP16 KV, FP32 state and the 16K floor.
No full 27B inference or GPU result is claimed. The live PS4 stayed idle and
factory fan/clock/boot settings stayed unchanged.
[Full overnight findings and proof boundaries](docs/operations/overnight-mtp-27b-2026-12-05.md).

## 4 December 2026: first physical Linux 9B inference

The original CUH-1003A now generates text through Bonaire on its live NixOS
boot. The first eight-token quantized Qwen3.5-9B control trial measured
25.19 tok/s over seven decode steps, after exact weight SHA validation and
16 actual per-BO GPU checksums. No GPU fault/reset/timeout occurred.
A subsequent 256-token run sustained 24.78 tok/s over 255 decode steps,
with coherent output and no GPU faults. The first 4K attempt correctly stopped
at the native 85 C thermal cutoff after 458 prompt tokens. No GPU fault
occurred; 4K/16K prompt correctness remains pending. The 16K
allocation fits the live 3.62 GB GTT / 1.06 GB VRAM map with mixed placement.
[Changes, limitations and receipts](docs/operations/live-linux-9b.md).

This explicit Linux source-input trial does not qualify exact Orbis input
parity, the MTP path, other prepared model families or the full console gates.
The earlier preparation-only statements below describe their original
checkpoint, before the live console was connected.

## 4 December 2026: original 2013 console preparation

Current operator entry point: [two distinct arrival phases](docs/operations/original-2013-arrival.md),
[headless test sequence](qualification/run-cards/original-2013-headless.md),
and [upstream research refresh](docs/operations/research-refresh-2026-12-04.md).
No PS4 has been contacted. Every console gate remains open.

Nine prepared variants now preserve 4,239 tensors and reconstruct
30,011,578,880 original GGUF bytes exactly. The converter and its complete
tool closure are frozen at `9c667c96a9fbf13275fc22b2788da8ceb5cc6767`.
`BONAIRE-PREPARED-WEIGHTS-1`/`BNR-WEIGHT-IDX-1` are offline formats, distinct
from an executable `BNR-MODEL-IDX-1` package. All inference and console
readiness flags remain false. See [prepared receipts](qualification/evidence/prepared/)
and the [publication record](preservation/prepared-2026-12-04/README.md).
The immutable November Preview repositories retain their no-weights contract.

The new actual-weight 9B I/O slice covers embedding decode/inverse transform,
final norm/transform and the complete 248,320-row vocabulary head on CPU.
Fourteen cases pass against the independent pinned Prism C oracle: zero
decoded weight/embedding bit mismatches, worst head NMSE 9.52e-14 and exact
top-10 identities. Wrong-row/scale controls are rejected. Independent review
also checks codec edge cases, actual header-bound signs/norm and native
40-byte kernel ABI. This is not a GPU execution or whole-model result.

The distinct 2B tied-table/Hadamard-v2 path now passes 15 actual-weight CPU
cases and six wrong-adaptation controls, with all 248,320 head rows decoded
exactly, exact top-10 identities and worst NMSE 8.93e-14. Independent review
adds 24 Walsh basis cases and two native ABI checks. Its block-512 transform
bundle only has offline build evidence. The [model roadmap](docs/MODEL-ROADMAP.md)
sequences tokenizer/template, graph, sampler and physical-device work without
treating 2B as a smaller drop-in 9B.

A separate zero-tensor GGUF component now preserves the exact shared 2B/9B
vocabulary and Jinja template. Native vocabulary-only/common-Jinja checks
pass 108 comparisons over 25 text and eight text-chat fixtures; independent
lookup checks cover all 248,320 IDs. The GGUF/Prism contract preserves UTF8
bytes, while the unmodified HF base JSON applies NFC; the original failed
comparison and explicit negative controls remain preserved. Unused rows
have lookup evidence only. No weights, inference context or model provider
is included. [Frontend evidence](qualification/evidence/tokenizer/README.md).

Runtime admission now rechecks the thermal lease immediately before GPU
submission and requires pending GTT plus 432 MiB OS/context headroom before
allocation/touch. The governor checks the actual fan target, synchronously
records telemetry before lease renewal, and uses an exclusive native flock.
Fourteen host C tests pass in isolated Strix runs. Hosted CPU/schema checks
also pass; [run 47335419997](https://github.com/mecattaf/bonaire-engine/actions/runs/47335419997)
records the source-binding checkpoint. Missing fan telemetry, expired leases
and memory uncertainty refuse admission; none establishes physical cooling.

Direct CLRX byte inspection now covers all 11 committed native bundles,
including the unchanged 130-kernel control. Its 411,460 text bytes decode into
84,780 instructions and reassemble exactly, with no FLAT, scratch or DS96/128
policy violation. LLVM-encoded forbidden instructions and an unknown word
are explicitly rejected. The pinned CPU-only CLRX package passes 30 upstream
tests; the strict audit/parser passes seven tests. These are static ISA
proofs, not shader numerical execution or physical qualification. See
[the source-bound audit](qualification/evidence/2026-12-04/direct-isa/README.md).

The universal NixOS image and guarded writer were rebuilt from dotfiles
PR819 source `326941685e1fb58938da82341ca357afdb8fc2a7`. Its actual production
kernel/initramfs/root pass the existing isolated generic-PC USB-root VM test.
That does not test Aeolia, Ethernet, GPU or fan hardware. Exact image/boot
identities and remaining firmware selection are in
[prepared-image.json](docs/operations/original-2013-prepared-image.json).
No USB disk was flashed, firmware updated or internal disk modified.

[Extension metadata](docs/EXTENSIONS.md) and [Gufo automation lessons](docs/GUFO-AUTOMATION.md)
now define pinned community preparation and review. Gufo-style organization
is welcome; the native runtime remains standalone with no mandatory Gufo
host, binary ABI or scheduler. Hosted checks execute no untrusted work on
the console. Maple's exact prepared weights pass; its full native donor
kernel build remains rejected for SGPR spills, with the rejection preserved.

The sections below retain the November baseline and its immutable receipts;
current additions above supersede its preparation, I/O and extension frontier.

## Preserved November baseline

Primary reference: Garlic upstream e8263d9cea086297d826092b668d5c86a89a793a. Orbis instrumentation donor: 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee. The final PS4 handoff and qualification/gates.json define the gates. No console has been contacted or qualified.

| Work | Evidence and frontier |
| --- | --- |
| Control package | Harvested unchanged PKRN: 130 kernels, six user SGPRs, kernarg at SGPR4, aligned entries, no scratch. Bundle/text hashes match the brief. The Clang 21.1.8 source rebuild is rejected for a speech-kernel spill; it never replaces the canonical control. |
| Device runtime | Builds on Strix for Jaguar with libdrm 2.4.125. CPU tests cover PM4 bytes, bindings, fences, allocation failures, leases, placement-aware ledgers and contiguous VA spans over smaller BOs. A2 GPU execution remains unverified. |
| Governor and diagnostics | Host-tested C tools, boot-bound atomic lease, telemetry, mock records and conservative submission guards. Real identity/EOP calibration, unchanged control self-tests, XOR coherence and capacity checksum code are prepared but untested on PS4. Clock candidates leave calibration/MCLK qualification explicit. Reset remains unsupported. |
| B0/R1 | Full-file Bonsai 9B and 27B PTQ/PQ checks pass on Strix CPU: zero trit, scale-bit, Prism C, MLX, numpy or repack mismatches. Half subnormals occur in both models and are preserved. Official Ornith K-quant scanning is reported separately in its receipts. |
| R2/R3 primitives | Native Bonaire packages build without scratch/FLAT/ds128. Strix wave64 correctness receipts cover PTQ arithmetic/LUT variants, ordered FWHT, small F32 gates, K-quants and ratio-4/6 FP16 attention. Synthetic, real-weight and published-sign evidence are distinguished in their receipts. None is a PS4 speed claim. |
| B1/B2 | Selected actual-weight 9B recurrent and attention block slices pass at 1/64/16384 under committed criteria. Stable FP32 decay math fixes the original preserved drift failure: state NMSE 4.10e-13 is below the unchanged 1e-12 ceiling; full-block endpoint output is 3.99e-13. Attention writes all 16384 KV positions and passes endpoint output NMSE 9.05e-12. These external-input fixtures check complete outputs at declared checkpoints; they do not establish whole-model generation. Actual 27B R10 passes all 48 recurrent layers/576 CPU cases, 36 GPU cases and 1920 required wrong-basis controls. Complete 27B blocks, whole-model logits/quality and full package gates remain open. |
| B4 | Exact repack/import and ledger machinery exists. Recipes fail closed on missing graph, convention, tokenizer and provider proofs. No published model package is advertised as ready for inference. |
| Common engine/control | Typed references, static bindings, fenced state guards, bounded loading, cost-bounded prompt drains and a reusable GPU checksum visibility adapter exist. Root static integration passes 13 tests; strict standalone common/control passes 9. Unchanged donor request batching matches 132926 dispatches across 182 host cases. Raw-token prompt execution is implemented; Linux inference is unexecuted. Readiness needs imported Orbis RoPE/tuning, actual GPU visibility and qualified cost/device evidence. MTP remains unsupported. |
| Orbis/harness | Instrumentation fPKG, weight extraction and index extents build/check on Strix. GRW1/BGI1 harness, fixed prompts, digest/full-row comparison and host tests exist. Only the receipt matching the complete patch series identifies the deliverable package. SCLK support is explicit, never inferred. |

Console gates A1-A5, STAGE 0, M1 and STAGES 1-3 remain open. The first console artifact is a preview, with abort conditions and prerequisites in qualification/run-cards/linux-preview.md. It does not qualify the full C1 drop or any throughput comparison.

Preserved Linux preview: `bonaire-console-fe7dd9d9be5e.tar.zst`, source `fe7dd9d9be5ee8cb642c9e82569d384546887b24`, SHA256 `1cd8ebacb31d61ff3de3030b890d768e710df5cba595120a73e374a2ae3a8b7c`. Static build passes 12 host tests, Jaguar ISA audit and four restricted-QEMU integration tests. All 27 archive manifest entries, embedded source revision, binary revision/hash, static linkage and dependency notices verify after extraction. The unchanged offline fixture snapshot at `102bb08` passes 67 tests. See qualification/evidence/linux-preview/ for raw logs and receipts.

Preserved Orbis instrumentation: default package SHA256 `d6c75514afaf2520c6c313048d27cb33866450add3b7bdaa67dc5360ebd8970c` under `ps4/drops/orbis-d6c75514afaf/`; optional raw-clock candidate SHA256 `614bdbeff135ad5c808030108e84e3147009991c0e2c5ec0ec049d223eccbda0` under `ps4/drops/orbis-clocks-614bdbeff135/`. Each builds and passes 29 file/package checks; hardware behavior remains unverified. Both preserve the canonical control bundle. Their full corresponding source archive is beside the drops. Control weights are hash/index-verified on Strix only, and are transferred separately by the operator.

Current stopping point: all owned numerical jobs are collected or explicitly stopped with preserved evidence. Original recurrent/candidate failures remain immutable. Latest offline fixture integration at `56c8278` passes all 67 tests. Source checkpoints are bundled in the PS4 journal; all model weights stay on Strix outside Git. Preview rollback point is `fe7dd9d`; later model work does not change that immutable drop.

The complete prior adaptation audit, numerical-preservation contract, donor-source method and next implementation sequence are in `ADAPTATION-COVERAGE.md`. The target is standalone Garlic-equivalent inference on Bonaire/Linux, bypassing Orbis, with versioned ready-to-load PS4 model packages on Hugging Face. Each published tensor retains its codec and logical values through reversible preparation. Executable published graphs, embedding/full head/sampling, batched FP32 prefill, physical cache ownership, lightweight Garlic-compatible serving and publication remain explicit work. Gufo is reference only; its host, extension API and framework are not requirements. Its buffer-lifetime audit informs our own retained-timeout/quarantine contract.

Rebuild the immutable preview on Strix after a fresh /nix free-space check:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-engine -- df -h /nix
fleet-exec strix-coordinator --cwd /tmp/bonaire-engine -- \
  nix build 'git+file:///tmp/bonaire-engine?rev=fe7dd9d9be5ee8cb642c9e82569d384546887b24#static'
```

Next operator action is to verify the preserved Linux archive and read its preview run card, then collect Linux A1 evidence. Archived Orbis tools remain available for reference comparisons; neither Orbis nor Gufo is part of the native runtime. Exact parity claims still require matching Garlic reference data. The developer has no console connection. Keep the node up and return evidence after an abort; never retry a hang, restart live services or change submission/job-timeout limits.

## Unknowns and proposed defaults

D1 is resolved: Tom authorized public `mecattaf/bonaire-engine`, at https://github.com/mecattaf/bonaire-engine. Source/history, tests, documentation and receipts are tracked there; compiled drops are release assets. GitHub CLI account is mecattaf; the project CLI is disabled at Tom's request. Boot-config V, first-line DPM arguments, southbridge/image selection and the isolated Orbis link belong to the boot thread/operator. Resolved boot-image configs include k10temp, but actual sensor readability and clocks remain per-unit measurements. Live Gufo, Herdr and the boot branch stay untouched.

Three public Hugging Face preparation previews now preserve kernels, descriptors, blocked recipes, source and evidence: Ternary-Bonsai 2 9B, Bonsai 2.5 27B and Ornith 1.5 9B under mecattaf. All 282 declared files were downloaded again and hash-verified. Immutable revisions are in `preservation/catalog.json`. These previews have contains_weights:false and inference_supported:false; no complete packed weights.bin/model.idx was produced. The five original GGUF files remain unchanged at pinned upstream URLs. Tom authorizes imperfect preservation publication; it does not waive inference or PS4 gates. The 27B is Qwen3.8-derived but GGUF qwen35.

The fresh-clone recovery work vendors the exact isolation wrapper, declares the optional HIP/LLD/Clang lab environment, preserves sanitized research context and archives exact historical lab binaries. An overwritten original DeltaNet module was recreated byte-for-byte in a separate public addendum. `docs/RECOVERY.md` and the catalog replace dependence on private notes or old /tmp trees. A fresh strict GCC check also exposed and fixed truncated governor sensor paths. Source 831f25a passes the static 13-test suite, restricted-QEMU checks and ISA audit; its offline checks run 78 cases with one deliberate opt-in namespace skip. Namespace integration is checked separately. Original numerical receipts remain bound to their original sources/toolchains.
