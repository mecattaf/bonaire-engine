> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 00 - Feasibility: Ternary Bonsai 2.5 27B on a headless-NixOS PS4, with the staged roster

> **Ruling R-1, added after the study (Tom, 27 Nov): no model is ever split across consoles.**
> - There are no two-node candidates and no multi-console layer-split work. Tom: "there is NO two-node split work wit hte ps4's. thsi will simply be too slow. remove that from any consideration with a ruling".
> - Every mention below of a two-node split, E7, 32K on two nodes, bemor's layer sharding, or a split of Ornith-1.5-35B-A3B is void.
> - 32K is out of scope; 24K (E4) is the single-console ceiling.
> - A model that does not fit one console waits for a smaller model or a smaller published quant.
>
> The live plan is `../handoff-afternoon.md`.

27 November 2026. This is the final synthesis of the Bonsai-on-PS4 feasibility study, and the owner should read it first. It consolidates the seven evidence lanes (01-07) and the two consolidator reports (10 capacity/platform/envelope, 11 execution/performance) in this folder. It draws on the prior donor docs `FASTFLOW-DONOR.md`, `GUFO-PLUGIN-DONOR.md`, `UNIFIED-RUNTIME.md`, `STRIXFLERP-NOTE.md`, `METHODOLOGY.md`, `BONSAI-REPO-CONTRACT.md` and `AFTERNOON.md`. I also ran a few targeted checks of my own: I read the Prism graph at its pin and checked the Hugging Face listings today. **Nothing has run on a PS4.** No weights were downloaded, and no build or test touched a live runtime. `gemini-prelude.md` is not cited.

Tags used throughout: **MEASURED** (someone ran it; source linked), **SOURCE** (read at a pinned SHA, `file#line`), **SOURCE-compiled** (instruction counts taken from assembly compiled for Bonaire, never executed), **INFERRED** (arithmetic or reasoning, shown or referenced), **UNKNOWN** (with what settles it). A section reference such as "10 §3" means report `10-...md`, section 3, in this folder.

| Pin | Repo / artifact | SHA / revision |
|---|---|---|
| B27 | `prism-ml/Ternary-Bonsai-2.5-27B-GGUF`, `...-PTQ1_0.gguf` | `28a7093cc25bc151cc2b284c5570f12ce343fdcf`; file SHA-256 `929560ec...dbbe` |
| B9 | `prism-ml/Ternary-Bonsai-2-9B-gguf` | `82265ccc78ddaac4700286a35e9badcc32376dd9` |
| P | `PrismML-Eng/llama.cpp` | `43f31f400c66dd44ce52a044119db77c271fed06` |
| MLX | `prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit` | `aa432fd0e17612f6684e728d4d3c42b6656bcabb` |
| GU / G | `leonardo-alegria/garlic-llm` (upstream) / `Fanom2813/garlic-llm` (Maple, Garlic Server) | `e8263d9cea086297d826092b668d5c86a89a793a` / `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` |
| K / L | Strawberry kernel `gitlab.com/rmuxnet/linux` / `ArabPixel/ps4-linux-loader` | `88f8f4308079fa3b542988816b18f2510ad8ce37` / `de22b91e58ecbb7151cb622047e2786f9a9b9965` |
| S / J | `Scottcjn/ps4-rocm` / `kamdog6414/jupi` | `dc8658f054ee74992e33fbb001d98e32bf5e8ef9` / `e76750add3f25514e75c0a045f67545fa6af9c35` |
| Gufo / FFLM / SF | `gufo-org/gufo` / `ROCm/FastFlowLM` / `TheBeaninator/strixflerp` | `9faf2a84717aeb80930f9305f675f3c0c8dd3f40` / `c0d6198c38d107b42ab5f2896979ea0e8497dac6` / `229b1538b8354ef61af62d571bb32fa5a024f09e` |
| CC | clang on BUILD_HOST, Garlic's flags (`-mcpu=bonaire -O3 -ffast-math`, flat-for-global off, ds128 off) | `clang-21.1.8` (11 §header) |

---

## 0. Verdict (answer first)

**Bonsai 2.5 27B PTQ1_0 at its published precision, with 16K total context, FP16 KV and FP32 DeltaNet state, on one headless-NixOS launch PS4: capacity yes; useful decode speed likely, if one new kernel family works on silicon as compiled; sustained operation unproven but has a concrete qualification path.**

| Question | Answer | Confidence | The one or two facts it rests on |
|---|---|---|---|
| **Capacity** | **Fits at 16K on one node.** GPU-side need is **6674 MiB with the input embedding streamed, 6939 MiB resident**. Against about **7789 MiB MemTotal** at a 128 MiB carveout and a 400 MiB OS budget, the margin is **+715 / +450 MiB**. 24K fits only with the embedding streamed (+198 MiB). 32K does not fit any single-node design (-129 to -319 MiB), so it becomes a two-node layer split. 27B MTP also fits at 16K with Garlic-style replay commit and a streamed embedding (+368 MiB). (10 §0, §3, §3.2) | **Moderate-high** | (1) MEASURED tensor bytes: 851 tensors, 5,982,713,856 B, from a header range read of B27 (04 §1). Together with fixed FP16 KV (65,536 B per position, so 1024 MiB at 16K) and FP32 state (149.6 MiB), this gives the need. (2) INFERRED map model: R(c) = 131.1 + (8174.04 - c)/64 MiB, fitted to the Belize boot log and cross-checked against two independent boots (JUPI at c = 1024: 6904.5 measured vs 6907.2 modelled; Scottcjn at c = 128: GTT 3895 = MemTotal/2). The "3.9 GiB Linux ceiling" is TTM's 50% default, which `ttm.pages_limit` lifts (SOURCE, K `ttm_device.c#L88-L100`). No PS4 has yet booted with a raised limit (gate A3). Design B (4 GiB carveout plus about 2.6 GiB of GTT) is a second route with the same margin. |
| **Speed** | Decode at 16K: **6-9 tok/s at first light** (arithmetic kernel), **10-15 tok/s after the main kernel work** (LDS partial-sum LUT plus arithmetic hybrid, and residual fusion), **12-17 with MTP**. Prefill is the weak number: 10-14 tok/s at first light and 17-22 mature with FP32 activations, so a cold 16K prompt costs 745-965 s of console time. Exact prefix reuse makes a 512-token follow-up cost 23-30 s. (11 §0, §6, §7) | **Moderate-low**. All figures are INFERRED; no PS4 has run a ternary kernel. | (1) SOURCE-compiled Bonaire counts (11 §4.2). Every arithmetic PTQ1_0 decode costs **2.60-3.11 VALU per weight**, against a budget of **1.14 (peak) to 1.78 (113 GB/s) per weight**, so arithmetic decode is ALU-bound with a 13.3 tok/s ceiling for the matrices alone. The LDS LUT costs **0.72 VALU + 0.203 LDS reads per weight** and moves decode back to bandwidth-bound. This is corroborated by the MEASURED inversion on a Pro under Vulkan: Ternary-Bonsai-2-9B decodes at 14.2 tok/s as PQ2_0 against 10.8 as the smaller PTQ1_0 (03 §3.1 row 11-12). (2) Achievable matrix bandwidth on a base console is about 113-135 GB/s: Garlic's matrix kernels reach about 113 GB/s under Orbis (INFERRED, 01 §5), and Linux VRAM copy on a CUH-1001A reaches 127-130 GB/s (MEASURED, JUPI). |
| **Sustained operation** | Expected to run **continuously under a per-node temperature governor with a dead-man lease**. A duty cycle is only a per-unit fallback for units that fail soak. (10 §10, 07) | **Low**. It is a qualification plan, not evidence. | (1) No inference soak of any PS4 exists. The only Linux-load temperature record on a launch unit is JUPI's CUH-1001A: k10temp **77.4 C at start, 82.25 C peak over a 42-minute benchmark suite** (MEASURED, J `benchmarks/RESULTS-20261107.md#L20`). (2) The fan loop lives in southbridge firmware, Linux has no OS-side thermal protection, and Linux holds SCLK at 800 MHz even at idle (SOURCE, K `cik.c#L2763`, L `kexec.c#L138-L166`). The 27B's 16K prefill, which is near-continuous full VALU, is the worst case and must qualify itself on each CUH-1000. |

**The smaller roster, one line each:**

- **Ternary-Bonsai-2-9B (PTQ1_0, published): go first. It is the first usable published-precision model and retires most of the 27B's unknowns.** It fits entirely in a 4096 MiB VRAM carveout at 16K, 32K and 64K (2284.5 / 2496.7 MiB at 16K, streamed / resident; 10 §4). Memory allows 8-10 independent 16K sessions. Decode is 17-22 tok/s at first light and **25-37 tok/s** after the main kernel work, with a ceiling of 73 at 16K (INFERRED, 11 §6). Correction to the brief: it is not "codec only". It also changes the Hadamard transform (block 4096, signed), V-head order, separate F32 alpha/beta, a full 248,320-row head and folded norms (04 §0 item 4). Confidence: capacity high, speed moderate-low.
- **Ornith-1.5-9B (official Q4_K_M; no Unsloth quant exists, re-checked today): fits; it is the plugin-repeatability test.** Its config, 775 tensor names and tokenizer are identical to Qwen3.5-9B's (MEASURED, 02 §6.1). GPU need is 5414.5 / 5960.1 MiB at 16K, so it needs GTT, either design A or B. It needs new Q4_K and Q6_K kernels (Q6_K is 32.6% of its bytes and has no donor). Decode is 11-16 tok/s at first light, **13-19** after main work and 20-32 with its own MTP head (INFERRED, 11 §6). Q5_K_M and Q6_K also fit at 16K, with less margin and about 1/bytes slower. Running Garlic's converter on the BF16 weights would be our own requantization: an owner choice, not the default.
- **Ornith-1.5-35B-A3B: excluded.** No published quant fits about 7 GB. The official GGUF starts at Q4_K_M, 21.7 GB. The smallest unmodified third-party quant is bartowski IQ2_XXS at 9780 MiB, plus 383 MiB of 16K state (MEASURED, 02 §6.4; re-listed today). It would also need the Maple MoE path. It is off the critical path. A two-node split of a third-party 2-bit quant would be an owner choice outside the "Unsloth else official" rule.

**What changed from the prior docs (details in §7).**

- The prior 14 / 11 tok/s working point for the 27B holds only with the LUT/hybrid kernel.
- The 3.9 GiB Linux GPU ceiling is a TTM default, not hardware.
- 27B MTP fits with replay commit, so lane 04's "does not fit" no longer stands.
- Activation precision is not a gate for ternary at N=1. It is a 1.4-1.6x lever for batched prefill and verify only.
- A new catch from this report: folding the Hadamard signs into the RMSNorm weight, as lanes 05 and 11 propose, would silently corrupt the unrotated F32 alpha/beta gates unless their columns are flipped too (§7 item 16).

---

## 1. The reference, explained: what Garlic's 9B proves, what it does not, what the forks add

### 1.1 What Garlic's Qwen3.5-9B proves

| Proven fact | Tag and source | Why it matters for Bonsai |
|---|---|---|
| A 9B hybrid DeltaNet/attention model runs natively on a base PS4 GPU from clang-compiled Bonaire kernels and its own PM4 packets, with no Vulkan/OpenCL runtime: 130 spill-free kernels, 6 user SGPRs, kernarg at SGPR4, 256 B-aligned entries | SOURCE (GU `pc/gpu.py#L172-L183`, `pc/export_chat.py#L33`; 01 §2) | The execution model is real on this exact ISA. Only the host layer is Orbis-specific (01 §9) |
| MTP-on decode is **34.9 tok/s (chat) and 42.7 tok/s (code)** on a base CUH-1115A, at 1.87-2.49 tokens per cycle; 30-41 across base, Slim and Pro-in-base-mode | MEASURED, independent logs (GU issues 11, 8, 5; 03 §3.1 rows 1-3) | The quoted "31-39 with MTP" is confirmed |
| Decode is memory-side-bound at N=1. Matrix kernels stream at 122-155 GB/s per shape on a Pro, inferred at about 113 GB/s (64% of peak) on a base console. VALU issue is about 31% of the step | MEASURED Pro per-shape `swar tune` lines (GU issue 18); SOURCE-compiled counts; INFERRED base scaling (01 §5, 11 §2) | A hand-written gfx7 kernel can reach 60-70% of DRAM peak. It sets the bandwidth an ideal Bonsai kernel must match |
| Its int4 x int8 SWAR matvec costs **1.625 VALU per weight** (q4s, N=1), well under its 2.68 budget, which leaves room for verify rows | SOURCE-compiled (01 §4.3) | Explains why MTP pays Garlic 1.7-2.0x. Ternary has no such headroom (§0) |
| About 500 dispatches per token are affordable with its own submission: 0.012-0.013 ms for 4 dispatches in 2 submissions. About 11 ms (23%) of a step is latency-bound small kernels, not launch cost | MEASURED self-test; INFERRED residual (01 §3, §5) | The residual is the second optimisation target (§4) |
| Replay-commit verification keeps no state snapshot planes. GPU-side exact acceptance and residual sampling; 40-token GPU token chaining | SOURCE (G `chat/engine_spec.inc#L379-L475`, `shaders/spec.h#L12`) | This is what makes 27B MTP fit (10 §3.2) |
| The hardware rules no FLAT, no `ds_read/write_b128`, no scratch, non-coherent L1, L2 blind to CPU writes without an invalidate | SOURCE (GU `pc/gpu.py#L178-L183`) | First thing to carry into Linux (P3b) |
| The arena ledger matches the runtime log at 1 MiB resolution: "GPU memory used 4119 of 4512 MiB" | MEASURED (GU issue 11; 02 §5) | Garlic's ledger method is trustworthy, and its scratch (26.55 MiB) sizes our workspace (10 C11) |

### 1.2 What it does not prove

- **Nothing about Linux.**
  - The host is Orbis: type-3 write-combined "Garlic" direct memory, `sceGnmSubmitCommandBuffers` on the gfx queue, an opaque 256-dword default-state blob, CPU VA = GPU VA.
  - The route bandwidth, coherence, clocks, ring timeout and reset behaviour under amdgpu are all unmeasured (01 §9; 06).
- **Not the base single-token rate.**
  - "21 tok/s without MTP" is author-reported only (GU issues 4 and 16). The README's "~22" is voice mode (03 §3.2).
  - The 47.6 ms in the base log is a verify pass averaging about 2.24 rows. The honest base N=1 bracket is **21-26 tok/s** until an MTP-off log exists (11 §2).
- **Not FP16 KV.**
  - Garlic runs TurboQuant 4-bit KV (8,448 B per token).
  - Its non-TQ path is fp16 K + int8 V. Pure fp16 V is an uncompiled `#else` branch of `attn.h` that has never run on the 9B (01 §8).
- **Not published-quant fidelity.**
  - Its Q3/Q4 mix is Garlic's own uncalibrated round-to-nearest requantization of BF16, with no published evaluation (02 §3).
  - Under the owner's rules it is a control, not a served model, unless the owner decides otherwise.
- **Not ternary dense decode speed.** Also not ratio-6 attention, 64 layers, a Hadamard transform or more than 4.5 GiB resident.
- **Not FP32-activation numerics.**
  - Every dense matrix in the shipped 9B, the head and MTP included, runs with int8 per-32 activations. No tensor uses formats 3 or 5 (01 §4; 02 §2.1).
- **Not sustained thermals.** Neither the repo nor the issues contain any thermal data (07).

### 1.3 What the forks and the wider community add

- **Fanom2813 Maple (20B-A1B ternary MoE, G).** This is the only new architecture running through the Garlic engine.
  - Its converter repacks published TQ1_0 and Q4_K bits exactly into 64-row, dword-interleaved tiles, so each wave load fetches 256 contiguous bytes.
  - `mv_t1` decodes base-3 bytes correctly on real PS4s. Its comment records that "bigger groups and per-wave row loops gave wrong rows" (G `shaders/maple.cl#L38-L100`).
  - It adds a NumPy whole-model reference, on-console kernel checks, the `mp_mark` profiler and the `mp_lab` decomposition, FP16 KV at 16K, and prefix snapshots (03 §1.1; 11 §9).
  - The reported speed is about 104 tok/s on a base console with about 1B active parameters (author only). On a Pro, Maple sits at the ALU wall (INFERRED, 11 §4.2). That is a caution, not a predictor, for dense 27B.
  - Trap: the converter casts F32 routers to F16, a numerical change hidden behind "nothing requantized" (`METHODOLOGY.md`; G `pc/maple/convert_maple.py#L140-L150`).
- **bemor187 (DarkGarlic, never run).** It enumerates the 27B shape limits:
  - `GQ_MAX 4` against a GQA ratio of 6 (GU `attn.h#L39`);
  - a `uint32` `full_mask` against 64 layers (GU `engine.h#L146`, `engine.c#L291`);
  - a host-tested `layer_mask.h`.
  - Its cluster speeds are planner arithmetic (03 §1.2).
- **NickLabs** contributes a CPU-only NumPy converter and a shape gate. **DJTOMATO PR 24** contributes model folders, `engine_unload` and Pro Neo tuning.
- **Audio and app forks** contribute nothing for inference kernels:
  - paultm: a Home Assistant Wyoming server with Parakeet STT, Chatterbox TTS and openWakeWord on CPU;
  - germanf, sacksso, tails1154: task queues, agent and API layers.
  - Their value is only as proof that agent-built C layers pass host tests (03 §1).
- **Scottcjn `ps4-rocm` (S), not a fork, PS4 Pro under Linux.** This is the nearest Linux analogue of Garlic's execution model. MEASURED by one author on one Pro, AI-assisted, with a miner co-running in some rows (03 §4; 10 §7):
  - `pm4bridge` runs clang gfx701 kernels on KFD PM4 queues, at 7.6-10.7 us per dispatch;
  - USWC GTT reads at 167-176 GB/s, the VRAM carveout at 161-164, cached GTT at 18;
  - GFX-ring-only avoids a compute-ring hang;
  - Ternary-Bonsai-2-9B under Vulkan: PTQ1_0 10.8 and PQ2_0 14.2 tok/s.
- **JUPI (J), a CUH-1001A under Linux 6.15.** MEASURED (06 §11; 10 §10):
  - VRAM copy bandwidth 127-130 GB/s;
  - MemTotal at c = 1024;
  - the 42-minute k10temp log;
  - the serial-getty dying-cgroup memory leak (about 5 of 6.9 GB lost).
- **Nobody runs a dense 27B on a PS4 in any form** (03 §4).

---

## 2. Boundary: take / adapt / leave (the style-transfer donor map)

"Take" means used as is. "Adapt" means the same idea with new shapes, numerics or host. "Leave" means rejected, with the reason.

| Donor (pin) | Take | Adapt | Leave | Why |
|---|---|---|---|---|
| **Garlic upstream** (GU `e8263d9`, GPLv3) and its kernels as carried in G | Bonaire compile recipe and hazard flags; PKRN bundle and descriptor/ABI extraction that rejects scratch; PM4 dispatch, barrier and cache sequence (`CS_PARTIAL_FLUSH` + `ACQUIRE_MEM`); chained-dispatch self-test; `swar_tune` autotuner harness with correctness gate; register-resident `delta_step`/`delta_rows(_v)`; `conv_silu`; split-KV `attn_part`/`attn_combine`; two-stage GPU sampler; GPU token chaining; **replay-commit MTP** with exact acceptance; state-only snapshots; embedding row fetch with a row cache; arena and named-allocation ledger; `model.idx` index and exact relayout functions; NumPy-reference-first practice; the issue-tracker console logs as calibration | Orbis WC memory becomes USWC GTT/VRAM BOs; `sceGnmSubmit` becomes libdrm CS on the **GFX ring** with explicit GPU VAs; chain length capped at 0.5 s of GPU work per submission (2 s job timeout); attention to FP16 K+V and ratio 6 (a new schedule, not a macro change); 64-bit layer mask and per-layer type array; L2-norm epsilon to Prism's `1/max(sqrt,eps)`; state copy to 149.6 MiB; ledger checked against measured `MemTotal - O` | Orbis UI, app, fonts, MicroPython and video; default-state blob; `reserve_garlic` cap and margin, and the 4512 MiB arena as a budget (an Orbis grant, 02 §5.1); TurboQuant and `V_INT8` KV (FP16-KV rule); KV lending and context halving; fused `b\|a` `w_in` (it would quantize F32 gates); `pc/q3.py`/`q4.py` quantizers and the Modal stage (requantization); Garlic's RTN Q3/Q4 as a served model (owner choice); per-row verify attention at 16K | The execution model is proven on this ISA. Its numerics are its author's choices, not published precision |
| **Fanom2813 fork** (G `0dbdb78`): Maple 20B-A1B and Garlic Server | Exact-repack converter pattern (published bits verbatim, 64-row dword tiles); `mv_t1`/`mv_t1i` as a gfx7-proven ternary decode oracle, plus its recorded multi-row hazard; `mp_mark` profiler and `mp_lab`/`mp_lab2` decomposition (G `chat/engine_maple.inc#L294-L333`); on-console kernel self-checks; NumPy reference plus converter checker; Garlic Server snapshot policy (end of system prompt, end of last turn); model-folder mechanism (`asset_path`, `model.idx` magic) | `mv_q4ki` for Ornith Q4_K: hoist the 248 redundant x-sum adds per 1109 VALU and widen `xl[2048]` to 4096/12288 (11 §4.7); the trit-table method (d) as a donor for the layout only | F32-router-to-F16 cast; `check_converted.py`'s row-major assumption; `/v1/raw` Orbis server, Mac app, proxy, UDP discovery; `MP_MAX_LAYERS 32`; Maple's 104 tok/s as a dense-27B predictor | The only ternary-on-Garlic donor; correctness donor, not speed donor (its kernel class is ALU-bound) |
| **Other Garlic forks**: bemor187 `bf23600`, NickLabs `d7aeaea`, DJTOMATO PR 24; **audio/app forks**: paultm, germanf, sacksso, tails1154 | bemor's shape-limit list, `layer_mask.h` test and `cluster_plan.py` as a preflight; NickLabs' NumPy converter structure and shape gate; DJTOMATO's model-folder switching and `engine_unload`; paultm's converter + NumPy reference + C host tests pattern, for later small audio models | NickLabs' gate budget to the measured Linux budget; the 2-slot prefix cache idea to Gufo cache contracts; bemor's layer sharding as the 32K two-node option | DarkGarlic cluster protocol and its planner speeds (never run); PR 24 as a base (10k lines, unmerged); Neo mode; agent, task, search and voice layers (no kernel changes); abliterated derivatives | Useful process evidence, no new kernels for dense models. Speech models stay on the roster as separate future plugins (`AFTERNOON.md`) |
| **Prism llama.cpp** (P `43f31f4`) | PTQ1_0 codec (`ggml-common.h#L238`) and the scalar accessor as correctness oracle; `qwen35.cpp` as canonical op order, including **alpha/beta reading the unrotated normed input** (`src/models/qwen35.cpp#L447`, `#L456`); `build_hadamard_input` order perm, then signs, then H (`src/llama-graph.cpp#L1684-L1710`); `fwht.comp` and the CPU FWHT for R2; `l2_norm.comp` semantics; `test-backend-ops` PTQ1_0/Hadamard/GDN cases with the NMSE 1e-7 convention; recurrent-memory and branch facts; **Prism Vulkan with `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` set** as the secondary FP32-activation reference and as the Vulkan comparison point on the console | The pair-packed MUL3 recurrence of its Vulkan PTQ shaders becomes kernel (a)/(a') with `v_cvt_f32_ubyteN`; sibling-input sharing rules | q8_1 int-dot MMVQ (lossy, needs DP4A that gfx7 lacks); **Prism CPU as an FP32 reference** (its `vec_dot_type` is Q8_0, 11 §4.6); dense 4/64 MiB rotation matrices; F16 head expansion (2425 MiB); snapshot-plane rollback for the 27B; server defaults (32 checkpoints, 8 GiB cache); its runtime and allocator as the PS4 path (generic shaders: about 2.6 tok/s, 04 §9.3) | It is the exact numerical contract; its execution choices fit neither the ISA nor the precision rule |
| **Bonsai MLX runtime** (MLX `aa432fd`) | `codec.transcode` as a third independent decoder for R1; tiled-to-grouped `vperm`/`reorder`; FWHT and shared-rotation semantics | None at runtime (fixture generator only) | Affine 2-bit expansion (+1602 MiB); FP16 activation defaults; RMS+scale Q/K norm convention; `A_log` form | Independent cross-check, not a target |
| **Ternary-kernel prior art**: T-MAC, LUT-GEMM, BitNet TL1/TL2, BitBLAS/Ladder, llama.cpp TQ1_0/TQ2_0, fast-hadamard-transform (Dao), HadaCore, QuaRot/SpinQuant (05) | Activation partial-sum tables shared across rows (T-MAC, LUT-GEMM), which is design (b); the base-3 digit trick (TQ1_0); butterfly structure with 1/sqrt(n) (Dao); offline-permutation principle (BitBLAS); TL2 sign symmetry as an optional table halving (an exact byte remap, owner-flagged) | Table in LDS with FP32 entries, indexed by the published PTQ1_0 byte over its strided element groups; FWHT on wave64 via LDS/`ds_swizzle` | pshufb/tbl SIMD kernels; int8 activation tables; bit-plane and BCQ formats (requantization); tensor-core paths (HadaCore); learned rotations; Kronecker factors | GCN 1.1 has no dot, SDWA, DPP or `v_perm`; only the algorithmic idea transfers |
| **FastFlowLM** (FFLM `c0d6198`; orchestration MIT, NPU binaries separately licensed) | Four-layer separation: device runtime, then compiled kernel package, then model-family engine, then standard API; "unmatched engine, kernel and weights give wrong output or hangs", hence hash-checked compatibility before dispatch; pinned compiler versions; `model_list.json`/`model_info.json` manifest shape (revisions, sizes, hashes, sidecars); state API ownership (engine allocates snapshots, caller budgets and evicts); "Flash = same weights, faster kernels" product framing (`FASTFLOW-DONOR.md`) | Manifests to PKRN + ledger + fixtures; lifecycle (pull, tags, ps; drain, then fence, then release, then load) through Gufo | XDNA bitstreams and XRT; Q4NX conversion (requantization); AVX-512 host flags; 1K/single-turn package restrictions; its server | The product analogy: "FastFlowLM for PS4" is this packaging discipline over published weights |
| **Gufo** (published donor `9faf2a8`; local `12effe3` lacks `include/gufo/ext/`) | Registry, `TextProvider` GPU-free probe and factory, `TextModelRunner` contract (Descriptor, ResourceClaim, Prefill/SelectNext/Advance, cancellation, `DeviceUsable`); `cache::Adapter`/`ComponentCacheResources` contracts; `serving.hip:false` giving `uses_hip=false`; static Nix extension packaging; `models.lock` provenance (`GUFO-PLUGIN-DONOR.md`) | The DRM device implementation goes beneath providers; audit ASR/TTS selection and load-failure diagnostics that still call HIP; budgets sized for 8 GB | HIP backend (gfx1151-only build); 2 GiB prepared-backing and 32 GiB RAM-cache defaults; experimental dynamic modules first (no stable ABI); treating an arch-string change as a port | The serving and plugin seam; models arrive as providers |
| **Strixflerp** (SF `229b153`) and the **Strix Halo community** (kyuz0 toolboxes `00b6e5b`, Lemonade `a7e4434`, huppiflupp stride tests) | Provenance discipline that keeps harvested, compiled, numerically checked and benchmarked as distinct states; one stored layout serving decode and prompt kernels (our `[tile][block][7 dwords][lane]` repack is exactly this); wide aligned reads with preserved arithmetic; "profile before fusing" (SF rejected a predicted 0.9% gain and found no HIP-graph benefit); the stride/coalescing curve lesson | Staging sizes from the console ledger (64 MiB, not 256-512 MiB); the correctness gate must include an ISA scan (SF's own gate was corrected to FAIL for skipping it, `STRIXFLERP-NOTE.md`) | wave32/WMMA/BF16 kernels; catalog; HaloFPX/FPX formats (requantization); RADV env tuning; any Strix throughput as a PS4 predictor; Lemonade (not audited) | The method transfers; the ISA does not. The **Strix machine itself** is fixture generator, same-source gfx1151 wave64 correctness lab, build host and optional prefill-handoff producer, never a performance proxy (11 §10) |
| **PS4 Linux kernels and loaders**: Strawberry (K `88f8f43`), ps4-linux-loader (L `de22b91`), fail0verflow ps4-kexec, jim3692 `ps4.nix`, linux-psx/omarchy-psx | amdgpu Liverpool bring-up, GFX ring, GPUVM, `CPU_GTT_USWC`, `ttm.pages_limit`, GPU reset, `ps4_fan` hwmon plus `/dev/icc`, `k10temp` (`CONFIG_SENSORS_K10TEMP=y`); the boot logs; the loader's `vram.txt` and **first-line `bootargs.txt` override**, E820 construction, and pre-kexec SCLK 800 MHz/pstate 3; the `ps4.nix` kernel derivation | Appliance kernel config (no display or audio, no swap); optional read-only clock readback; for design C only: raise `VRAM_MB_MAX`, two-range MTRR, loud failure on an out-of-range `vram.txt` | `liverpool_smu_mempstate` and raw SMU access on permanent nodes; Baikal force-max on Aeolia; `amdgpu.gttsize`; relying on the auto-USWC rule for CPU-written BOs; 2560/3072 payloads for CPU-touches-VRAM (malformed MTRR); SDMA WRITE (broken on Liverpool); NixOS `boot.kernelParams` (it does not reach this kernel) | These set capacity, route and clocks; every gate in track A depends on them |
| **Community Linux GPU work**: Scottcjn S / `ps4-ai-benchmarks` `c224542`, JUPI J, FelipeSales18 `llm-ps4`, helloitu `aether-llm` | Scottcjn route table and `t_vrambw` method, pm4bridge dispatch costs, GFX-ring-only finding, TTM ceiling fingerprint, Bonsai-9B Vulkan rates as the comparison point; JUPI's base-console copy bandwidth, MemTotal, k10temp log method, dying-cgroup hazard, HDD 67.9 MB/s and failing-GEMM case; Felipe's matched GPU/CPU manifest method and long-run timeout disclosure | Re-run `t_vrambw`/`gpubench` unchanged on the Slim and each CUH-1000 as the A4 reference | KFD/ROCm AQL path (MEC firmware lacks AQL); the unpublished Mesa patch; Vulkan as production; Pro numbers as base predictions; JUPI's TFLOPS/clock claims and `-ub 1` default; aether's F32 expansion cache | Platform evidence, not runtime code |

---

## 3. What this means for sequence (staged roster ladder; dependencies and gates only)

### 3.1 Shape of the work: two independent tracks, four meeting points, one thermal track

```
TRACK A  PS4 Linux platform (borrowed Slim first; repeat A1, A3-A5, T1-T4 on each CUH-1000)
  A0 boot configs V and G ─ A1 identity/map/telemetry ─ A2 execution core ─ A3 capacity ─ A4 route + dispatch
       ─ A5 coherence/reset/clocks ─ STAGE 0 (Garlic 9B control on Linux)
                                         │
TRACK B  Bonsai/plugin development on Strix (needs nothing from A)
  B0 pins + codec/FWHT fixtures ─ B1 descriptor + convention table ─ B2 references + owner-choice KL
       ─ B3 Bonaire kernel library ─ B4 exact repack + plugin pipeline
                                         │
MEET     M1 kernel lab on console (needs A4 + B3 + B4)
         STAGE 1 Ternary-Bonsai-2-9B (needs STAGE 0 + M1 + B2 + B4)
         STAGE 2 Ornith-1.5-9B Q4_K_M  (needs STAGE 0 + A3/A4 design + B1 + B3 K-quants; repeatability is judged after STAGE 1)
         STAGE 3 Bonsai 2.5 27B @16K   (needs STAGE 1 + A3 measured O + A4 design + B3 ratio-6/64-layer)
         then E1-E7 (fusion, MTP, prefill paths, 24K, branching, handoff, 32K two-node)

TRACK T  thermal (alongside A): governor+lease before any unattended run; T1 repaste per CUH-1000;
         T2/T3 after A4 kernels exist; T4a after STAGE 1; T4b after STAGE 3
```

Tracks A and B do not wait on each other until M1. B can carry Ornith and 27B fixtures, conventions and kernels ahead of the console stages. That is what `AFTERNOON.md`'s two parallel workflows describe, minus its durations.

### 3.2 Steps: prerequisite, artifact, gate

Gate identifiers in brackets map to report 10 (P0-P5), report 11 (G0-G13) and lane 07 (T0-T6).

| Step | Prerequisite | Artifact it produces | Gate and pass criterion |
|---|---|---|---|
| **A0** Boot configs. V: `vram.txt=4096`. G: `vram.txt=128` with `ttm.pages_limit=1835008`, or `1900544` for 24K. Both use the full first-line `bootargs.txt` with `amdgpu.dc=0 radeon.dpm=0 amdgpu.dpm=0`, no swap or zram, and `serial-getty@ttyS0` masked (10 §7.2-7.3) | Headless NixOS boot via exploit + kexec on the Slim (owned by the parallel installation thread) | Two boot payload/argument sets; per-unit boot logs | Both configs boot; `/proc/cmdline` shows the arguments |
| **A1** Identity, map, telemetry [P0, P4a, T0] | A0 | Per-unit record: board, `active_cu_number`, `Detected VRAM`, GTT total, MemTotal, MTRR/PAT, AHCI DMA bits, idle `mem_info_vram_used`, pre-kexec fan setpoint | MemTotal within +-10 MiB of the model (7789.2 at c = 128; 3883.2 at c = 4096); GTT total = `pages_limit` x 4096; `ps4_fan` and `k10temp` readable; EOP tick = 100 MHz against `CLOCK_MONOTONIC` |
| **A2** Linux execution core: libdrm BO, separate CPU map and GPU VA, PKRN loader, CS on the GFX ring, fences, cache visibility [11 G1] | A1; pinned Garlic `kernels.bin` | Execution core plus kernel-package loader (the device layer under every plugin) | An unchanged Garlic copy/rmsnorm/q4s kernel gives bit-correct output under `runtime-test`; chained-dispatch self-test passes; `.s` contains no FLAT or ds128 |
| **A3** Capacity, synthetic [P1] | A2, config G | Measured O (OS runtime), kernel VRAM use, TTM behaviour above the default | 6.9 GiB of USWC BOs allocated, CPU-written, GPU-checksummed under background load: no OOM, no TTM swapout, no reset, `MemAvailable` >= 128 MiB at high water. Plus one c = 64 boot for page tables |
| **A4** Route bandwidth and dispatch cost [P2, 11 G2/G4] | A3 | Route table (VRAM, USWC GTT, cached GTT, userptr); per-dispatch cost; **design choice A/B/C** | VRAM read >= 120 GB/s. USWC/VRAM >= 0.85 selects A, 0.5-0.85 selects B, < 0.5 selects C (patched loader up to 6128 MiB). Garlic q4s at 9B shapes >= 110 GB/s from the placement that can hold 6.9 GiB. 500-1000 dispatches per token in one IB at <= about 30 us each |
| **A5** Coherence, reset, clocks [P3a-c, P4b-c] | A4 | Minimal flush sequence; reset-behaviour record; clock record | 1000 randomized CPU-write / GPU-XOR / CPU-read rounds with zero mismatches; 10^5 GFX submissions with no timeout; an over-long IB resets and recovers with mappings rebuilt and contents intact; SCLK 800 MHz +-3% from a dependent VALU chain cross-checked with `s_memtime`; read-sum consistent with full MCLK |
| **STAGE 0** Garlic Qwen3.5-9B control on Linux, config V: TQ KV, 8K cap, chain of at most 10 tokens per submission (or a raised GFX timeout once A5 has shown reset recovery); MTP off, then MTP on [P3d, P4d, 11 G5] | A5 | MTP-off log; per-dispatch timestamp profile; platform factor; Orbis golden trace | Greedy tokens identical to an Orbis golden trace on the same console; pass time within 5% of the Orbis log at matching rows; 17-25 tok/s short context; V vs G per-pass matrix time within 3% |
| **B0** Pins and codec/transform fixtures [11 G0, R0-R2] | None (HTTP range reads; heavy runs on BUILD_HOST after `df -h /nix` >= 25 GB) | SHA-256 and tensor tables for all four roster files; decoded trits and FP16 `d` bits; FWHT fixtures | R0 exact. R1: **0 mismatches** across Prism CPU dequant, MLX `codec.transcode` and the numpy decoder over all blocks. Full-file PTQ1_0 == PQ2_0 check (9B, 27B). Scan for subnormal or zero `d`. R2: FWHT bit-exact at blocks 1024 and 4096 against `fwht.comp` order |
| **B1** Graph descriptor and convention table for the qwen35 family (Garlic Qwen3.5-9B, Ternary-Bonsai-2-9B, Ornith-1.5-9B, Bonsai 2.5 27B): norm already 1+w; `ssm_a` already -exp; tiled-to-grouped V order applied once to V/z/alpha/beta/A/dt/conv/state/out; Q\|gate interleave; L2 epsilon; **sign placement**; head rows | B0 | Descriptor and convention files consumed by the plugin build | R3/R4 against NP64: one DeltaNet and one attention layer at T = 1, 64 and 16K steps; state error does not grow with T; the near-zero-norm fixture passes; **alpha/beta outputs equal the Prism graph** (catches the sign-fold trap) |
| **B2** Whole-model references: NP64 FP32-activation, plus Prism Vulkan float path; "quantized-like-PS4" KL tables [R5] | B1 | R5 logit fixtures per model; a KL table that prices each owner choice: int8 activations, (a') vs (b) summation order, 9B MTP recomposition | Fixtures generated; P-CPU vs NP64 spread recorded as the tolerance yardstick |
| **B3** Kernel library compiled for Bonaire with pinned clang and flags. Covers: PTQ1_0 (a'), (b) LUT and hybrid; RMSNorm + sign + FWHT at 1024 and 4096; FP16-KV attention at ratio 4 and **ratio 6, all 6 heads per KV read**; small-row F32 gate GEMV (32 rows on the 9B, 48 on the 27B; Parakeet `mm_f32t` gives zero tiles there); 64-layer mask and per-layer type array; Q4_K (hoisted) and Q6_K; Q4_0 and Q8_0 for MTP blocks | B1 (B0 for real bytes) | `kernels.bin` per family, each with a `count2.py` cost record | Spill-free; same-source gfx1151 wave64 lab passes R3 at real shapes; compiled VALU/LDS per weight within the roofline table (11 §1) |
| **B4** Exact repack `[tile][block][7 dwords][lane]` and the plugin build pipeline: pin, descriptor, conventions, roofline class, repack, kernel set, ledger gate, fixtures, performance gate (11 §11) | B0-B3; A3's measured O for the final ledger | Plugin folders (`model.idx`, `weights.bin`, `kernels.bin`, tokenizer, ledger, fixtures) | Byte-for-byte round trip on every tensor; ledger fits `MemTotal - O_measured` for the target config |
| **M1** Kernel lab: the Ternary-Bonsai-2-9B matrix diagnostic. (a'), (b) and the hybrid on real repacked bytes against Garlic q4s/q3s, identical 9B shapes, N = 1..4, per-dispatch timestamps; LDS physical-size probe; conflict cost; overlap coefficient k [11 G6, 11 §8] | A4; B3; B4 (repacked 9B bytes) | Measured cost table that replaces the compiled counts | Hybrid matrix time within 15% of bytes/route bandwidth (bandwidth-bound). Physical LDS (32 vs 64 KiB) known. If it fails: tune f, shrink tables to half a K-block, or accept the (a') ceilings |
| **STAGE 1** Ternary-Bonsai-2-9B PTQ1_0 end to end, config V (VRAM only), FP16 KV, FP32 state, 16K; then 8 x 16K sessions in config G [11 G8; P1 model proof] | STAGE 0; M1; B2; B4 | First published-precision plugin and its performance record | R1 on the console; R2 bit-exact; R3-R5 pass (top-1 >= 99%, KL <= Prism's own CPU-vs-NP64 spread); decode 25-37 tok/s at 16K after main work (17-22 at first light); 8 sessions run without cross-session contamination |
| **STAGE 2** Ornith-1.5-9B official Q4_K_M, config G (design A or B) [11 G7] | STAGE 0; A3 + A4 design; B1 conventions; B3 Q4_K/Q6_K. Its repeatability verdict is judged as the second model through the pipeline STAGE 1 exercised | Second plugin; Q6_K cost record | R3-R5 against NP64; decode 13-19 tok/s at 16K; built with **no change to the device core or pipeline code**, only descriptor, convention rows and kernel keys (the repeatability criterion) |
| **STAGE 3** Bonsai 2.5 27B PTQ1_0 at 16K, config G, embedding resident first [11 G9] | STAGE 1; A3 measured O; A4 design; B3 ratio-6 attention, 64-layer schedule and 48 V heads; B4 ledger | Headline plugin | Ratio-6 attention writes all 6 heads with one KV read; 64-layer R3-R5 pass; 16K state allocated and fully touched within margin; decode 10-15 tok/s at 16K (6-9 at first light) |
| **E1** Residual fusion [11 G12] | Per-dispatch profiles from STAGE 0 and later stages (it can start once STAGE 0 profiles exist) | Fused norm+sign+FWHT+table-build kernel, residual-add epilogues, DeltaNet with more than 32 WGs, batched-query verify attention | Residual <= 8-15 ms (27B), <= 7-11 ms (9B); every fused kernel re-passes R3 |
| **E2** MTP per model [11 G10] | That model's R5; owner decision on the 9B MTP source | Replay-commit verify; Q4_0 (27B) or Q8_0 (9B) block kernels; 27B uses a streamed embedding with a 32,768-row hot table | Committed state bit-identical to sequential; acceptance within noise of Prism's; gain 1.15-1.3x (ternary) or 1.5-1.9x (Ornith); otherwise MTP stays off, since nothing depends on it |
| **E3** Prefill paths and prefix reuse [11 G11] | STAGE 1/3; owner decisions on int8 activations and the Strix handoff | Batched (a') prefill; prefix snapshots; optional handoff import | Batched (a') at >= 70% of its formula (27B 17-22 tok/s); prefix restore gives bit-identical next logits; handoff logits within the declared tolerance |
| **E4** 24K on one node | STAGE 3; streamed embedding + hot-row table; measured O <= about 550 MiB in design A (or design B) | 24K configuration | Allocation, full touch and R5 at 24K within margin (+163 MiB design A with the table) |
| **E5** Shared-prefix branching (one 16K prefix, two continuations) | STAGE 3 single-sequence 16K | Cascade attention reading the prefix once per batched step | Independent writable states, no cross-branch contamination, cancel-one-keep-other; GPU total 6897.6 MiB streamed (+492) |
| **E6** Strix prefill handoff (owner choice) | E3; B2 tolerance | Exported FP16 KV + FP32 state import (1.23 GB for the 27B) | Console's last-token logits vs Strix's within the declared tolerance on every handoff |
| **E7** 32K: two-node layer split | STAGE 3 on both CUH-1000s | Split plan | Out of scope for one node (-129 to -584 MiB) |
| **Thermal**: governor + dead-man lease; T1; T2; T3; T4a; T4b; T5; T6 [P5] | Governor needs A1. T1 (repaste and pad check) on each CUH-1000 before its T2. T2 needs A4 microbenchmark kernels (stream, VALU, LDS-heavy, mixed). T3 after T2. T4a after STAGE 1. T4b after STAGE 3 | Per-unit thermal record: wall power, plate and APU temperatures, time constants, setpoint authority | T2: plateau slope < 0.5 C per 10 min. T3: full mixed load at <= T_f + 2 at T_f = 75 C, including a 30-35 C inlet. T4 burn-in parameters (proposal): 72 h at 100% duty, then 7 days governor-on, with zero token or state-checksum mismatches, zero resets, stable SCLK, no memory growth. T6 drill confirms the level 3/4 stops. T5 duty ladder only for failing units |

### 3.3 The ladder: one variable per rung, the unknowns each rung clears, and what becomes usable

| Rung | Variable changed | Unknowns it clears before the next rung | What becomes usable |
|---|---|---|---|
| **Stage 0**: Garlic Qwen3.5-9B on Linux | **Platform only.** Same kernels, weights, numerics (TQ KV, int8 activations) and graph | Execution ABI on amdgpu; route bandwidth at model level (V vs G); coherence (Orbis golden trace); achieved SCLK/MCLK (47.6 ms comparison); Linux per-dispatch cost; base N=1 rate (21-26 bracket); base prefill; job-timeout sizing; GFX-ring stability | A Linux-served Qwen3.5-9B over Ethernet as the control (17-25 tok/s short context; MTP 28-42). Serving it as a product is an owner choice, because its weights are Garlic's RTN requantization (neither Unsloth nor official) |
| **Stage 1**: Ternary-Bonsai-2-9B | **The codec** (PTQ1_0 kernels) on the same 32-layer shapes and ratio-4 attention. It also brings the Bonsai transform and conventions (04 §12.2). These are fenced off: M1 runs matrices alone on real bytes first, so the codec is isolated, and Strix fixtures (B0-B2) prove the FWHT and conventions before the console run | Ternary kernel class on silicon (LDS size, conflicts, k, hybrid f); FWHT-4096 parity; GGUF convention import (tiled V, folded norms, F32 gates); FP16-KV attention at 16K (ratio 4); the plugin pipeline end to end; the P1 model proof (8 x 16K sessions, 6220 MiB of GTT) | **First published-precision model on the console**: 25-37 tok/s at 16K after main work, up to 8-10 independent 16K sessions by memory. This is the first point where the appliance is usable under the owner's rules |
| **Stage 2**: Ornith-1.5-9B | **Weight family** (K-quants) on Garlic's own graph; first model above the 4 GiB carveout | A second plugin through an unchanged pipeline and core (repeatability); Q4_K/Q6_K kernel cost; GTT residency at speed; MTP on a bandwidth-bound published model with its own head (`blk.32`) | Second model family: 13-19 tok/s at 16K, 20-32 with MTP. It also proves that "models arrive as plugins" |
| **Stage 3**: Bonsai 2.5 27B | **Shapes and the memory envelope**: hidden 5120, 64 layers, 24 Q / 4 KV (ratio 6), 16 K / 48 V DeltaNet heads, FFN 17408 (split-K by about 4 for down), FWHT block 1024, 6.7-6.9 GiB resident | Ratio-6 attention schedule; 64-layer metadata; the 7 GB fit with a measured O; worst-case thermal (16K prefill) | **Headline target**: 10-15 tok/s at 16K; 12-17 with MTP after E2; 24K after E4 |

Notes on the ladder:

- **Stage 2 does not depend on the PTQ1_0 work.** Its kernels can be built in parallel inside B3. It is ranked after Stage 1 only because "repeatability" means a second model through a pipeline that already exists.
- The owner's alternative route for Ornith skips the K-quant kernels and runs right after Stage 0: Garlic's converter on the BF16 weights. It is our own requantization, so it must not be reported as a published quant.
- **Stage 1 is the cheapest place to learn the most.** Each 9B retires a strict subset of the 27B's unknowns (11 §14), and Stage 1 retires the ones the 27B's speed verdict depends on (M1).

### 3.4 Orderings the evidence forces

1. **A1 comes before any ledger or GPU timing is trusted.** MemTotal, kernel VRAM use, the CU count (16 vs 18) and the 100 MHz tick feed every later number.
2. **A2 comes before any console kernel number.** Until an unchanged Garlic kernel round-trips correctly, the submission ABI is the open question and work stays at that boundary.
3. **A3 comes before any model above about 4 GiB GPU-resident and before committing to design A.** That covers Ornith, the 27B and multi-session 9B. No PS4 has run TTM above its default.
4. **A4 comes before choosing design A, B or C, and before any loader patch.** It uses the same Garlic kernels in V and G. The patch for design C is justified only if USWC/VRAM is below 0.5.
5. **A5's reset test comes before any submission-size or timeout change.** Garlic's 40-token chain takes 1904 ms against the 2000 ms default timeout (10 §9), so the control caps its chain at 10 tokens until then.
6. **A5's clock check comes before any tok/s comparison** across platforms, units or stages.
7. **B0 (R1, R2) comes before any kernel runs on real bytes.** A misread codec or FWHT makes everything downstream meaningless.
8. **B1's convention table, including sign placement, comes before any GGUF-sourced plugin meets Garlic-derived grouped kernels.** Otherwise convention errors look like codec bugs (02 §10).
9. **M1 comes before Stage 1 integration, before (b)'s chunk sizes are locked, and before any ternary MTP or verify design.** Verify rows cost real VALU/LDS on ternary weights, so the cheap-verification property does not transfer (11 §4.4).
10. **Stage 0 comes before Stage 1, and Stage 1 before Stage 3**, so that each step changes one variable. FP16-KV attention is proven at ratio 4 before ratio 6.
11. **FP16 KV, the per-layer type array and the 64-bit layer mask come before any 27B run.**
12. **Per-dispatch profiles come before fusion work.** Fusion moves ahead of kernel work only if the Linux per-dispatch cost exceeds about 30 us (A4).
13. **MTP comes after each model's R5.**
    - 27B MTP needs replay commit plus a streamed embedding with a hot-row draft table; snapshot planes are ruled out by capacity (+79 MiB).
    - 9B MTP waits on the owner's choice of source.
14. **The thermal governor with its dead-man lease comes before any unattended run.**
    - T1 comes before T2 on each permanent node.
    - The Slim cannot qualify the CUH-1000s: its rated power is about 165 W versus about 230 W for a CUH-1200, and it has a different southbridge (07 §1).
15. **Each CUH-1000 repeats A1, A3, A4 (the VRAM read and USWC/VRAM ratio tests), A5 (clocks) and T1-T4 itself.** Passing on the Slim says nothing about Aeolia boot, network or thermals.
16. **Owner decisions sit at E2, E3 and E6 and at the Ornith route; none blocks a step before its gate.** The decisions are: int8 activations for batched paths, the 9B MTP source, the Strix handoff, the Ornith requantization route, serving Garlic's RTN 9B, and acknowledging FP32-reassociation equality (not bit-identity) for the LUT kernel. B2 prices each one in KL before the owner decides.

---

## 4. The all-in optimisations (choose these three)

All three follow report 11 §9, which I endorse after the consistency check. Each is stated with its mechanism, evidence, payoff, the gate that settles it and the fallback.

1. **The PTQ1_0 LDS partial-sum LUT and arithmetic hybrid kernel family, on one exact repack.**
   - **Mechanism.** At 0.219 B per weight the chip has 1.14-1.78 VALU per weight of headroom. Arithmetic decode spends 2.6-3.1 (SOURCE-compiled).
     - Kernel (b) builds, per token and per 5-activation group, a 256-slot table of partial sums in LDS. Each published byte then becomes one LDS lookup plus an add: 0.72 VALU + 0.203 LDS reads per weight.
     - About 20-25% of rows go to (a'), whose activations sit in SGPRs, so LDS and VALU finish together. Compute is about 33 ms against 42-50 ms of DRAM time on the 27B (11 §4.3-4.4).
     - One layout, `[tile][block][7 dwords][lane]`, serves both kernels and the batched prefill path. It is lossless and invertible (11 §4.4).
   - **Evidence.**
     - Compiled counts (11 §4.2).
     - The Pro PQ2_0-faster-than-PTQ1_0 inversion (MEASURED, 03).
     - Polaris GCN generic shaders reach only 12-20% of bandwidth (MEASURED community runs, 04 §9.2).
     - No one has yet run a partial-sum LUT for PTQ1_0 on a GPU. The RX 570 "LUT" in PR #252 is a byte-to-trit decode table, design (d), not (b).
   - **Payoff.** 27B: 6-9 becomes 10-15 tok/s. 9B: 17-22 becomes 25-37.
   - **Settled by** M1, then Stages 1 and 3.
   - **Fallback.**
     - If LDS is 32 KiB per CU or conflicts exceed 3.15 passes: tables cut to half a K-block (13 tables), raise f, or TL2 symmetry (owner-flagged).
     - Otherwise accept the (a') ceiling of 13.3 tok/s for the 27B's matrices alone.
2. **Profile-guided fusion of the small-kernel residual.**
   - **Mechanism.** With its own PM4, every dispatch boundary drains. About 370 small dispatches cost about 11 ms of Garlic's 47.6 ms pass (01 §3, §5). The 27B has twice the layers plus signs, FWHT and ratio-6 attention, which gives 18-25 ms unfused (11 §3).
   - **Targets:**
     - norm + sign + FWHT + table build in one kernel;
     - residual adds in matvec epilogues;
     - DeltaNet with more than 32 WGs;
     - **ratio-6 attention reading each KV block once for all 6 heads** (two 3-head passes would reread 1.07 GB per token at 16K);
     - batched-query verify attention.
   - **Tools.** Maple's `mp_mark` and `mp_lab` already exist in G.
   - **Payoff.** 8-12 ms per token on the 27B, 3-5 ms on a 9B.
   - **Settled by** E1 against the Stage 0 and later profiles. Profile first: Strixflerp rejected a predicted 0.9% fusion gain.
3. **State discipline that keeps 16K inside 8 GB and avoids re-prefill.**
   - **Components:**
     - FP16 KV (a rule, not an option);
     - replay-commit MTP with no state planes (about +305 MiB on the 27B, against 149.6 MiB per plane);
     - exact prefix-reuse snapshots at the end of the system prompt and of the last turn (149.6 MiB state plane, copied in about 1.3 ms);
     - embedding row streaming (-265 MiB, needed for 24K);
     - no F16 head expansion (-2425 MiB);
     - bounded workspaces (about 60 MiB on the 27B at 16K, not 300).
   - **Payoff.**
     - MTP fits at 16K.
     - A 512-token follow-up costs 23-30 s instead of a 745-965 s cold re-prefill.
     - 24K becomes reachable.
   - **Settled by** A3's measured O, plus Stage 3 and E2-E4.

What is deliberately **not** on the list:

- A loader patch for a large carveout. It is justified only by an A4 result.
- int8 activations. They are an owner lever for prefill, 1.4-1.6x.
- DFlash2. Its per-round read of 1.56 GB rivals the whole 9B trunk (04 §8.3).
- Bit-plane repack. The 27B PQ2_0 file is 7.25 GB and does not fit.

---

## 5. Risk register (mechanism, the measurement that settles it, the fix)

| # | Risk | Mechanism | Settling measurement | Fix |
|---|---|---|---|---|
| R1 | Ternary decode stays ALU-bound | Arithmetic PTQ1_0 decode costs 2.6-3.1 VALU/weight against a 1.14-1.78 budget | M1 matrix time vs bytes/route bandwidth at N = 1..4 | LUT/hybrid (§4.1); accept the (a') ceiling if the LUT fails |
| R2 | LUT kernel underperforms on silicon | Physical LDS may be 32 KiB per CU (ISA doc) or 64 KiB (the GCN norm, INFERRED; LLVM says 64 KiB addressable). Real bank conflicts may exceed the simulated 3.15 passes; overlap coefficient k is unknown | One-wave LDS sweep to 64 KiB; conflict microbenchmark on real 9B and 27B bytes; `mp_lab` decomposition | Half-K-block tables; raise f; symmetric table (owner); 2 rows per lane |
| R3 | USWC GTT slow on Liverpool | The `SYSTEM` PTE path may differ from the FB path on base silicon (the only data is from a Pro) | A4 USWC/VRAM ratio with identical kernels over >= 1 GiB | Design B (61% of bytes on VRAM) or C (patched loader, c up to 6128 MiB) |
| R4 | Raised `ttm.pages_limit` misbehaves | No PS4 has run above TTM's 50% default; over-limit swaps out BOs (K `ttm_tt.c#L388-L395`) | A3 at 6.9 GiB with checksums, no swap device | Design B (about 2.6 GiB GTT, the size class already run on a Pro and JUPI) |
| R5 | OS budget O above 400 MiB | Kernel dynamic plus userspace plus the free floor are a budget, not a measurement | A3 `MemAvailable` floor at high water | Stream the embedding; strip userland; design B/C (+160-190 MiB) |
| R6 | Job timeout kills submissions | 2000 ms default on every ring (K `amdgpu_device.c#L3595-L3597`); Garlic's chain takes 1904 ms | A5 reset test with an over-long IB | <= 0.5 s of GPU work per submission (27B: 5-7 decode tokens, about 8 layers per prefill chunk); raise the GFX timeout only after reset recovery is proven |
| R7 | Ring hang or GPU hazards | Compute+GFX mixing hung RADV on a Pro; FLAT hangs; ds128 returns wrong LDS data (found under Orbis) | A5: 10^5 GFX submissions; grep `.s`; rerun Garlic's hazard probes on Linux | GFX ring only; keep both compile flags; compute ring is an experiment only |
| R8 | Clocks not at nominal | Loader sets SCLK through per-firmware Orbis kernel offsets; MCLK is set by nobody | A5: dependent-VALU-chain SCLK; read-sum vs 127-130 GB/s class | Fix the offset table; `mempstate` trial on the Slim only, with rollback; otherwise rescale targets |
| R9 | CU count differs per unit | Belize log reports 16 active CUs, JUPI's CUH-1001A reports 18, loader writes gate 0x12 | A1 `active_cu_number` | Rescale ALU/LDS/prefill targets by about 11%; memory unaffected |
| R10 | **Sign fold corrupts alpha/beta** (new) | Lanes 05 and 11 fold Hadamard signs into the attn-norm weight. But Prism feeds alpha/beta the **same unrotated, unsigned** normed `cur` (P `qwen35.cpp#L443-L456`; signs applied only in `build_hadamard_input`, `llama-graph.cpp#L1707-L1710`). A fold silently sign-flips those F32 gate inputs | B1: alpha/beta outputs vs the Prism graph on a DeltaNet layer | Default: apply signs in the FWHT prologue (1 VALU per element, about 0 cost). If folding: also multiply alpha/beta columns by the same signs, which is exact because ±1 times F32 is exact and (W D)(D x) = W x term for term. FFN gate/up and the head may fold freely |
| R11 | Convention errors read as codec bugs | GGUF stores V heads tiled (`h mod 16`), Garlic expects grouped; norms already 1+w; `ssm_a` already -exp | B1 R4 layer and state tests; one representation end to end | Exact permutation at import, applied once to V/z/alpha/beta/A/dt/conv/state/out; no second norm fold |
| R12 | Recurrent drift | L2 norm `rsq(sum+1e-6)` (Garlic) vs `1/max(sqrt,eps)` (Prism) | B1 near-zero fixture; R4 state error over 16K steps | Adopt Prism's semantics |
| R13 | Ratio-6 attention wrong or slow | `attn_part` has 4 waves writing per-head metadata only where `wv < gq`, so widening `GQ_MAX` leaves 2 heads unwritten (`BONSAI-REPO-CONTRACT.md`) | R3 with all 6 heads, at 1, 4K and 16K positions | New schedule with all 6 heads per KV read; re-budget LDS (bemor estimates about 34 KiB) |
| R14 | FP16-KV attention untested | Garlic's fp16 V is an uncompiled `#else` branch | R3 at 16K on Strix, then Stage 1 on the console | Write and validate it in B3; Stage 1 runs FP16 KV from its first run |
| R15 | (a') precision | Telescoped decode cancels: \|z\| up to 4\|x\|, c up to 255 | R3 against NP64 at real activation ranges | Use (a) or (b) for any tensor that fails |
| R16 | FP16 scale subnormals mis-decoded | Garlic's `h2f` flushes subnormals | B0 full-file `d` scan | Correct half decode |
| R17 | Residual dominates the 27B | 64 layers times about 15 small dispatches each, at about 26 us | Per-dispatch EOP timestamps (Stage 0 onward) | §4.2 fusion |
| R18 | Cold prefill too slow for long prompts | Prefill is ALU-bound: 36 tok/s FP32 ceiling on the 27B, 17-22 mature | E3 measured rate | Prefix reuse (default); int8 batched path (owner, about 30 tok/s); Strix handoff (owner, effective 135-315 tok/s INFERRED) |
| R19 | MTP gain small or acceptance low | Verify rows cost real VALU/LDS on ternary weights; acceptance unpublished (only 61.2% on a BC-250 community head) | E2 accepted tokens per cycle vs Prism | Keep MTP off; prompt-lookup drafting |
| R20 | Thermal envelope on aged CUH-1000s | Firmware fan loop; no OS protection; 82.25 C peak in a 42-minute suite on a launch unit; dried paste | T0-T4 per unit with a plate thermocouple and a metered plug | Governor (prefill chunk cap, then token-level gaps, then pause, then dead-man stop); T1 repaste; per-unit duty ladder of short gaps (never coarse on/off: BGA fatigue) |
| R21 | Silent heat-induced GDDR5 errors | No ECC; a bit flip does not trigger a reset | Fixed greedy prompt plus state checksum against a cool-start golden run every N requests | Derate or retire that unit |
| R22 | Embedding row latency at 24K | Synchronous row read; HDD at 67.9 MB/s; AHCI 31-bit DMA bounces through SWIOTLB | Cold vs warm rows/s on HDD and USB SSD | Resident embedding at 16K; 32,768-row hot table plus USB SSD for 24K |
| R23 | Memory leak from the console getty | A restarting `serial-getty` on ttyS0 leaked about 5 of 6.9 GB into dying cgroups (JUPI) | A3 high-water test; governor tracks dying cgroups | Mask `serial-getty@ttyS0` |
| R24 | Reset loses state | Carveout/GTT contents and mappings after a lockup are untested on Aeolia | A5 reset test | Rebuild mappings; checksum weights against the manifest; reload if dirty |
| R25 | Toolchain drift | FastFlowLM warns that newer compilers can compile wrong numbers; ROCm LLVM builds refuse gfx7 disassembly | Fixture hashes per compiled bundle; `.s` inspection | Pin clang 21.1.8 and flags in the kernel manifest; inspect `.s`, not disassembly |
| R26 | Licensing contamination | Garlic is GPLv3; Gufo is MIT; weights carry their own terms | Provenance record per file | Keep the Garlic-derived kernel and engine code GPL-compatible; record donor notices (`BONSAI-REPO-CONTRACT.md`) |

---

## 6. Open unknowns, ranked by how much they move the verdict

| Rank | Unknown | Moves | Settled by |
|---|---|---|---|
| 1 | Physical LDS per CU, real conflict cost, overlap k for the LUT kernel | 27B speed: between 6-9 and 10-15 tok/s (about 1.6x) | M1 |
| 2 | Base-console matrix bandwidth under Linux (113-135 GB/s assumed) and the USWC/VRAM ratio | Every bracket scales with it; picks design A/B/C | A4 |
| 3 | Whether a raised `ttm.pages_limit` is stable, and the measured O | 27B capacity margin (+450 to +715 MiB) and the 24K and MTP fits | A3 |
| 4 | Sustained thermal behaviour of each aged CUH-1000 under 27B prefill | Continuous vs duty-cycled operation | T2-T4b |
| 5 | Linux per-dispatch cost with own PM4 in one IB (about 26 us on Orbis) and the residual's composition | 27B by about 10-20%; whether fusion moves ahead | A4, Stage 0 profile |
| 6 | SCLK/MCLK after kexec per firmware; CU count per unit | ALU/LDS by up to about 11% (CUs); everything if MCLK is low | A1, A5 |
| 7 | Base-console prefill rate for ternary batched kernels | Usability of cold long prompts | E3 |
| 8 | MTP acceptance per model (Bonsai 27B, 9B by source, Ornith) | 1.15-1.3x (ternary), 1.5-1.9x (Ornith) | E2 |
| 9 | (a') error budget at real activation ranges | Whether the hybrid partner is available | B2/R3 |
| 10 | Kernel VRAM use (page tables, fbdev with `dc=0`) | Carveout size (64 vs 128) | A1, A3 |
| 11 | Q6_K kernel cost (no donor) | Ornith speed only | B3 count, Stage 2 |
| 12 | Garlic's base N=1 rate (21 vs 26) | Only the control's anchor | Stage 0 MTP-off log |
| 13 | Strix prefill rate and handoff tolerance | Only the owner-optional handoff | `llama-bench` pp on Strix; R5 on imported state |
| 14 | Contents of the paid Garlic guide (147 pages) | Possibly the maintainer's dead ends | Owner decision to buy it |

---

## 7. Consistency check across reports 01-11

This was a light pass: I read reports 10 and 11 in full, the lane reports where they conflict, and the Prism source at P.

| # | Disagreement | Resolution |
|---|---|---|
| 1 | Garlic base no-MTP rate. 02 and 03: 21 tok/s from the 47.6 ms pass. 11: 21-26 | **11 holds.** 47.6 ms is a verify pass averaging about 2.24 rows; the 7.0 ms-per-row slope extrapolates to about 39 ms at one row. The bracket is 21-26 until Stage 0's MTP-off log |
| 2 | Garlic VALU share: 23% (02, 07), 31% (01), 40-43% (05) | **01 holds**: compiled 13.71 G lane-instructions per token, 31% of the step. 02/07 used a hand count; 05 assumed the FP32 path |
| 3 | 85 vs 113 GB/s | Both are right about different things. 85 GB/s is the whole-step average; about 113 is the matrix-kernel rate. Brackets must use 113-135 for matrices plus a separate residual (11 §12.2) |
| 4 | Ternary LUT ceiling: 05 gives 28.0 tok/s (LDS) vs 28.9 (DRAM); 11 gives 41 ms of LDS on the 27B | **11 holds.** 05 omitted table build and split-K partial traffic. Split-K must walk K-ranges, or traffic rises 29% |
| 5 | 27B weights per token: 26.08 G (05) vs 25.6 G (04) | **25.6 G.** 05 counted the F32 tensors as weights |
| 6 | Activation precision as a gate: 01 says it must precede kernel design; 11 says it is not a gate at N=1 | **11 holds for ternary.** (b) is FP32 anyway, and (s) at 2.60 vs (a') at 2.71 makes no difference. 01's point stands for the Garlic control (int8 is integral to it) and for batched paths, where it is an owner lever |
| 7 | "3.9 GiB Linux ceiling gates 7 GB" (03) vs "capacity is not the limit" (06) | **It is TTM's 50% default, tunable** (10 §0 item 2). It remains unrun above the default, hence A3 |
| 8 | E820 high region: 6064 MiB (06) vs 6128 MiB (10) | **6128 MiB**, confirmed by the Belize boot (2048 + 4080) |
| 9 | Stage-1 carveout: 3072 (06) vs 4096 (10) | **4096.** Non-power-of-two sizes give a malformed UC MTRR mask |
| 10 | SCLK: left by Orbis, UNKNOWN (06) vs set to 800 MHz (07) | **Both partly right.** The Linux force-max returns early on non-Baikal boards, but the loader sets pstate 3 and 800 MHz before kexec. MCLK stays UNKNOWN (10 §12 item 2) |
| 11 | Submission ring: compute (06) vs GFX (10) | **GFX ring by default.** Garlic uses the gfx queue; Scottcjn's mixed-ring hang. Compute is an experiment |
| 12 | 27B MTP fit: no (04, snapshot planes) vs yes (10, 11, replay commit) | **Fits with replay commit and a streamed embedding** (+368 MiB). Snapshot planes give only +79. 04's op-map row 21 is wrong. 10 and 11 differ by about 20 MiB in their MTP totals (different buffer inclusions); immaterial |
| 13 | "No sustained temperature data" (03, 07) vs a JUPI 42-minute log (10) | **10 holds.** One benchmark-suite log exists (77.4-82.25 C); still no inference soak |
| 14 | 16K margins: about 240-270 MiB (06) vs "remainder 1167" (prior docs) vs 450-905 MiB (10) | **10 holds.** 06's scratch was about 5x high (300 vs 60 MiB); the prior docs omitted kernel reserve, OS and workspace. Their 32K "remainder 143" is really -319 to -584 |
| 15 | Ternary-Bonsai-2-9B "only the codec differs" (owner brief; 03 sequence item 4) vs refuted (04) | **04 holds.** Also new are the signed FWHT-4096, tiled V order, separate F32 alpha/beta (32 rows, needing a small-row guard), the full 248,320-row head and folded norms. The ladder isolates the codec through M1 on real bytes and proves the rest on Strix fixtures first (§3.3) |
| 16 | **Sign fold into the norm weight** (05 "zero ops"; 11 op-map row 2) vs alpha/beta reading the unrotated input (11 row 5; contract doc) | **New finding: the two statements conflict in DeltaNet layers.** Prism applies signs only on the Hadamard path (P `llama-graph.cpp#L1707-L1710`), and alpha/beta read the raw `cur` (P `qwen35.cpp#L447`, `#L456`). Fix as in R10. Not caught by any lane |
| 17 | Ornith Q6_K: "marginal against 7168 MiB" (02) vs "fits" (11) | Both are right under different budgets. Against design A's `MemTotal - O` = 7389 MiB, Q6_K's 6991 MiB (02's figure) leaves about 400 MiB (INFERRED). Q8_0 does not fit |
| 18 | Bonsai-9B 16K ledger: 2271 (02), 2457 (04), 2466 (06) | **2284.5 streamed / 2496.7 resident** with an explicit 40 MiB workspace (10 §4) |
| 19 | Thermal timing: T2 before kernels (07) vs after the first sustained kernel (05) | **10 holds.** T2/T3 need only A4 microbenchmarks; model-shaped T4 needs real kernels; T4 must use the shipping (LDS-heavy) kernel family |
| 20 | Ornith order: after Bonsai-9B (03, owner) vs independent (11) | **Both, for different reasons.** There is no technical dependency on PTQ1_0, so its kernels can be built in parallel. Its repeatability verdict needs the pipeline Stage 1 built (§3.3) |
| 21 | Garlic control KV: FP16 from the first run (02) vs TQ for host parity (`PARALLEL-LINUX.md`) | **The control keeps Orbis numerics** (TQ4 KV, int8 activations) so only the platform changes. Every Bonsai and Ornith stage uses FP16 KV and FP32 state from its first run (10 §12 item 10) |
| 22 | Maple's bound: "dispatch/ALU-bound at about 41 GB/s" (03) vs "at the ALU wall on the Pro" (11) | Consistent: both reject DRAM-bound. 03's byte count assumed a vocab of 151,936 and is approximate |
| 23 | Generic Prism Vulkan on PS4: about 2.6 tok/s for the 27B (04) vs 10.8 tok/s measured for the 9B on a Pro (03) | Consistent. INFERRED: Pro 2.10 T lane-ops/s against 7.94 G weights x 14-21 ops gives 12.6-19 tok/s, a ceiling consistent with 10.8 measured. Scaled to a base console, the 9B would run at about 5 tok/s under Vulkan, the comparison point the owner asked to keep |

---

## 8. What was not verified

This study ran one evidence pass (lanes 01-07) and one consolidation pass (10, 11, and this report), with **no separate verification wave**, under the owner's light-verification rule. The claims below carry weight in the verdict and nobody checked them independently.

- **Every instruction count is compiled, never executed.**
  - The counts are 2.60-3.11 VALU per weight for arithmetic decode, 0.72 + 0.203 LDS reads for the LUT, 1.625 for Garlic q4s and 4.33 for Maple `mv_q4ki` (01 §4.3; 11 §4.2).
  - Each comes from one counting script per lane (`count.py`, `count2.py`), and nobody re-ran another lane's counter.
- **The LDS conflict factor of 3.15 passes** is a bank simulation over one 4 MiB range of the 9B file. The 27B was never sampled (05).
- **Every tok/s bracket is INFERRED** from those counts, from Pro per-shape timings scaled by 176/218, and from assumed bandwidths. No ternary kernel and no FP16-KV attention kernel has run on any PS4.
- **The map model R(c)** is fitted to one Strawberry boot and checked against two boots on different kernels, to about 5 MiB. The 400 MiB OS budget is not a measurement (10 §16).
- **The workspace sizes** (60 MiB for the 27B) scale Garlic's measured scratch; they are not a ledger of the real kernels.
- **Scottcjn's route table and Bonsai-9B Vulkan rates** come from one Pro and one author, are AI-assisted, have a miner co-running in some rows, and rely on an unpublished Mesa patch. They are used only as direction (03 §4).
- **Garlic's "21 tok/s without MTP"** is author-only. Maple's 104 tok/s is author-only on a base console. The 7.0 ms-per-row slope comes from two prompts.
- **PTQ1_0 == PQ2_0** was checked on 4 tensors, not whole files. The FP16 `d` subnormal scan was not done (04).
- **GGUF header facts** were read once per file with one parser per lane. The Ornith weights were never dequantized (02 §11).
- **"PAT write-combining dominates a malformed MTRR"** is INFERRED from x86 rules that were not fetched (10 §16).
- **Lane 07's power and thermal figures** come partly from search-result summaries, because the pages could not be fetched. They are labelled secondary.
- **Donor contracts** (Gufo `9faf2a8`, FastFlowLM `c0d6198`, Strixflerp `229b153`) come from the prior docs. I did not re-read them at their pins for this report.
- **My own checks in this report:**
  - The Prism alpha/beta input path and sign application (P `qwen35.cpp#L443-L456`, `llama-graph.cpp#L1684-L1710`, read at the pin).
  - Hugging Face listings today. Unsloth hosts only `Ornith-1.0-9B/35B/397B` and `Ornith-1.5-122B`, so there is no Unsloth Ornith-1.5-9B or 35B-A3B. ornith-ai also publishes an `Ornith-1.5-9B-DFlash` drafter, which nobody examined.
  - Nothing else was re-derived. I did not re-run lane 04's tensor ledger, lane 01's per-shape timings, or report 10's ledger script.

---

## Files

- This report: `/path/to/00-FEASIBILITY.md`
- Consolidator inputs: `10-CAPACITY-PLATFORM-ENVELOPE.md`, `11-EXECUTION-PERFORMANCE.md`. Lane inputs: `01-` to `07-*.md` (same folder).
- Report 11 artifacts (PTQ1_0 micro-kernels, Bonaire `.s`, counter): `artifacts/k11/` in this folder (copied from the session scratchpad; the BUILD_HOST copy under `/tmp/bonsai-feas/k11/` is on a RAM disk and does not survive a reboot)
- Report 10 ledger script: `artifacts/ledger.py` in this folder
- Clones used for my checks: `/tmp/bonsai-feas/prism-llama.cpp` (at P).
