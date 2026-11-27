> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# Garlic's Qwen 3.5 9B: execution path, introspected

Part 01 of the Bonsai-on-PS4 feasibility study. Read at Fanom2813/garlic-llm `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` (main, 2026-11-22). No console was touched; no kernel was executed by me. Tags: **MEASURED** (someone ran it; source linked), **SOURCE** (read in code at the pinned SHA), **INFERRED** (my arithmetic, shown), **UNKNOWN** (what would settle it).

Link prefix used below: `P = https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/`. Third-party logs: [base PS4 CUH-1115A, issue 11](https://github.com/leonardo-alegria/garlic-llm/issues/11); [Pro CUH-7215B, issue 5](https://github.com/leonardo-alegria/garlic-llm/issues/5); [Pro FW 9.00 full boot log, issue 18](https://github.com/leonardo-alegria/garlic-llm/issues/18) (same log also in [craft-anything 2286](https://github.com/storytold/craft-anything/issues/2286)); [Pro FW 12.52, issue 22](https://github.com/leonardo-alegria/garlic-llm/issues/22); [maintainer's 21 tok/s statement, issue 4](https://github.com/leonardo-alegria/garlic-llm/issues/4).

---

## 1. The answer

1. **Decode of the 9B is memory-system-bound, not ALU-bound, and the margin is not large.** On the Pro (36 CUs) the per-shape timings Garlic prints at start-up (MEASURED, issue 18) show every weight matrix streaming at 122-155 GB/s (56-71 % of the Pro's 218 GB/s), and moving from 1 to 3 tokens per weight read costs only +11 % in matrix time (29.2 -> 32.4 ms) although the VALU instruction count per weight read rises 1.7x. On the base console (18 CUs, ALU half to a third of the Pro's) my instruction counts put the ALU at about 31 % of the single-token step (41 % of its matrix time) and about 65 % of the 3-token verification matrix time (INFERRED, section 5). Decode is therefore bandwidth/latency-limited at N=1, and **ALU becomes co-binding at N>=3 on the base console**. Any new codec has to be sized against that crossover (sections 5.3 and 12).
2. **Where the 47.6 ms (21 tok/s) goes (INFERRED, section 5):** about 36 ms in the dense matrices (lm_head alone about 6 ms, gate/up 12.7 ms, down 7.3 ms), about 11 ms in roughly 370 small latency-bound dispatches (single-workgroup norms, DeltaNet with only 32 workgroups, attention, sampler). Per-dispatch fixed cost is small: MEASURED 0.012-0.013 ms for 4 dispatches in 2 submissions.
3. **The instruction recipe that makes it fast** is one design: a "lane = row pair" int4 x int8 SWAR matrix-vector with the activation vector delivered through scalar registers, each lane streaming 16 contiguous bytes, one `v_mad_i32_i24` doing two multiply-accumulates. Cost: **1.625 VALU per weight at N=1 for q4s (4.5 bits/weight), 1.875 for q3s (3.5 bits/weight), falling to 0.91-0.97 at N=4** (SOURCE-compiled counts, section 4). Roughly two thirds of the N=1 VALU is unpacking nibbles, not multiplying.
4. **MTP gives the largest end-to-end multiplier** (MEASURED on a base console: 34.9-42.8 tok/s at 1.87-2.49 tokens per cycle against the reported 21 tok/s without it), and it pays only because the verification pass is nearly free in bytes: one 3-row pass reads the weights once.
5. **Orbis-specific is a thin layer**: allocation (type-3 WC "Garlic" direct memory, GPU VA = CPU VA), a 256-dword opaque default-state blob, `sceGnmSubmitCommandBuffers`, a polled EOP label, TSC. All kernels, PM4 packets, layouts and the engine logic are portable in principle (section 9). The compile flags that matter (`-mcpu=bonaire`, `-flat-for-global` off, `-enable-ds128` off) are pinned in section 2.
6. **Two corrections to prior notes** (section 11): the int8-activation SWAR path is the only dense path of the shipped 9B, not "some fast paths"; and the 9B's shipped tile is 128 rows (a lane owns a row pair), not the 64-row q4i tile.

---

## 2. Method and fidelity of what I measured

**Compilation (SOURCE + my run).** The shipped bundle `chat/assets_9b/kernels.bin` is built from `shaders/chat_lab.cl` = `chat.cl` + `spec.h` ([chat_lab.cl](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/chat_lab.cl), [export_kernels_9b.py](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/export_kernels_9b.py)) with exactly these flags ([pc/gpu.py#L177-L182](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py#L177-L182)):

```
clang -x cl -cl-std=CL1.2 -cl-no-stdinc -target amdgcn-amd-amdhsa -mcpu=bonaire -nogpulib -O3 -ffast-math \
  -Xclang -target-feature -Xclang -flat-for-global     # FLAT hangs the PS4 GPU; use buffer addr64 ops
  -Xclang -target-feature -Xclang -enable-ds128         # ds_read/write_b128 give wrong LDS data (leading '-' = disable)
```
The compiler is Zig's bundled clang (build.py expects `toolchain/zig`; its LLVM version is not pinned in the repo, UNKNOWN). I ran the same command with clang 21.1.8 (nix store, BUILD_HOST; `/nix` had 519 GB free) with `-c` and `-S`. Outputs: `/tmp/bonsai-feas/chat_lab.asm` (208,401 lines, 130 kernels), `/tmp/bonsai-feas/chat_lab.o`, analysis scripts `/tmp/bonsai-feas/an/count.py`, build script `/tmp/bonsai-feas/build_k.sh`.

**Fidelity check against the shipped binary (MEASURED by me).** The shipped bundle has 130 kernels and 411,460 bytes of `.text`; my build has 130 kernels. Entry-to-entry (256-byte-padded) kernel sizes are identical for 99 of 130 kernels, including all 20 `swar_mv*` (q4s) kernels; 4 of the 16 `swar3_mv*` (q3s) differ by +256 bytes (mine larger), as do delta_step/attn_part variants by 256 bytes. **Instruction counts for the q3s path may therefore be over-stated by a few percent; the q4s counts match the shipped code size exactly.** I could not disassemble the shipped bytes directly: every LLVM available here (AOMP/ROCm 22 and 24) answers `llvm-objdump`/`llvm-mc -disassemble` for bonaire/gfx700/gfx704 with "disassembly not yet supported for subtarget" (UNKNOWN whether older LLVM supports it; this gates any binary-level audit, see section 13). Counts come from the compiler's `.s` output, parsed per loop (script counts VALU / SALU / SMEM / VMEM / LDS between a loop label and its back-branch). Bonaire is `gfx704` in LLVM even though comments in the repo say gfx701.

**Evidence quality.** The three throughput numbers I lean on: (a) per-shape kernel times are lines the app itself prints at start-up (`swar tune ...`), posted by a user from a **PS4 Pro in Neo mode** (36 CUs, 5120 MiB direct memory, firmware 9.08, issue 18); they are not base-console numbers. (b) The `spec:` stats lines are GPU-side time per cycle from EOP timestamps (SOURCE: [engine.c#L1086](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1073-L1093), 100 MHz timestamp). (c) The "21 tok/s without MTP" is a maintainer statement (REPORTED, issue 4) and I found no log of an MTP-off run; `/data/garlic_spec.txt` = `0` turns MTP off ([engine_spec.inc#L116-L129](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L116-L129)), so anyone with a console can produce the log.

---

## 3. One token through the engine (decode, N=1)

Model constants (SOURCE: I parsed `chat/assets_9b/model.idx`; header and 308 tensor records): 32 layers, hidden 4096, FFN 12288, 16 Q heads / 4 KV heads, head dim 256, RoPE 64 dims, theta 1e7, vocab 248,070 (lm_head 248,192 rows padded), full-attention mask `0x88888888` (layers 3,7,...,31 = 8 full-attention layers, 24 Gated DeltaNet), DeltaNet 16 key heads / 32 value heads / dk=dv=128, conv width 4. GPU-resident weights 4,068,630,528 B (3880.148 MiB) = 7.941 G matrix elements: 4.720 G in q4s, 3.221 G in q3s (INFERRED from the tensor table: gate/up of all 32 layers are format 8 = q3s, everything else format 6 = q4s). Embeddings stay on disk (545.6 MiB, CPU fetches a row per token, 4096-row cache; [fetch_row](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L624-L648)).

Order of dispatches is fixed by [`step()` engine.c#L842-L931](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L842-L931). Every dispatch is followed by `EVENT_WRITE CS_PARTIAL_FLUSH` plus an `ACQUIRE_MEM` that invalidates L1/scalar caches ([dispatch, L746-L767](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L746-L767)): **no two kernels overlap; every kernel boundary is a full drain.** 40 tokens are chained per submission with the next token taken on the GPU from `*last` (sampling is on the GPU), so the CPU is out of the loop between tokens ([STEPS_PER_SUBMIT](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L47), [engine_run L1279-L1290](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1228-L1297)).

"Matvec" below = `quant_x8` (1 group of 256 threads for 4096 columns, 2 groups for 12288) + `swar_mv1_*` (grid = rows/128 x split-K S, 64 x waves threads; variant chosen per shape at start-up, section 4.5) + `sum_split` when S>1.

**Gated DeltaNet layer (24x), 15 dispatches:**

| # | kernel | grid x threads | bytes read | bytes written | notes |
|---|---|---|---|---|---|
| 1 | `rmsnorm` | 1 x 256 | 32 KiB | 16 KiB | one workgroup does the whole 4096-vector |
| 2-3 | matvec `w_in` 12416x4096 (q4s) | 97 tiles x (4-8 waves) | 28,606,464 | 49,664 | q,k,v,z,b,a rows (12,352 real + 64 pad) |
| 4 | `conv_silu` | 32 x 256 | 32 KiB + 128 KiB w + 96 KiB state | 96 KiB + 32 KiB | 4-tap causal depthwise conv + SiLU on 8192 channels (q,k,v), state [8192][3] fp32, updated in place |
| 5 | `delta_step` | 32 x 256 (one group per value head) | 2 MiB S + ~50 KB | 2 MiB S + 16 KiB | **fused**: l2norm(q,k), q scale, beta=sigmoid(b), softplus+exp decay, S*=decay, delta=(v-S^T k)beta, S+=k delta^T, o=S^T q, RMSnorm(o)*w*silu(z); S held in 64 registers per thread (118 VGPRs) |
| 6-7 | matvec `wout` 4096x4096 | 32 tiles | 9,437,184 | 16 KiB | |
| 8 | `add` x+=o | 16 x 256 | 32 KiB | 16 KiB | residual is a separate dispatch in decode (folded into the product only in the batched paths) |
| 9 | `rmsnorm` | 1 x 256 | 32 KiB | 16 KiB | |
| 10-11 | matvec `wgu` 24576x4096 (**q3s**) | 192 tiles | 44,040,192 | 96 KiB | gate and up of one layer in one matrix |
| 12 | `silu_mul` | 48 x 256 | 96 KiB | 48 KiB | not fused into the product |
| 13-14 | matvec `wdown` 4096x12288 | 32 tiles (or split-K) | 28,311,552 | 16 KiB | |
| 15 | `add` | 16 x 256 | 32 KiB | 16 KiB | |

Weight bytes per DeltaNet layer 110,395,392 (105.3 MiB); recurrent state traffic 2.1 MiB read + 2.1 MiB written per layer.

**Full-attention layer (8x), 17 dispatches:** `rmsnorm`; matvec `wqkv` 10240x4096 (q 4096 + k 1024 + v 1024 + output gate 4096 rows; 23,592,960 B, 80 tiles); `qk_rope_cache_tq` (**fused**: q/k RMSnorm with weights, RoPE on 64 dims, sign-flip + 256-point Walsh-Hadamard rotation in LDS, 15-boundary quantizer to 4-bit codes, cache write; 24 groups x 64 threads = 24 waves in total); `attn_part_tq` (blocks = pos/64+1, grid blocks x 4 KV heads x 256 threads; per block of 64 positions: scores with codebook lookup from LDS, local softmax, weighted V; reads 1056 B per position per layer, writes 16 heads x 1 KiB per block); `attn_combine_tq` (16 x 256; merges blocks, applies the inverse rotation: the V cache and the output stay rotated until here); `mul_sigmoid` (output gate, 16 x 256); matvec `wo` 4096x4096; `add`; `rmsnorm`; matvec `wgu`; `silu_mul`; matvec `wdown`; `add`. Weight bytes 105,381,888 (100.5 MiB) plus KV reads.

**Tail (5 dispatches):** copy of the CPU-staged embedding row (16 x 256) at the head of the token; after the last layer `rmsnorm`, matvec `lm_head` 248192x4096 (q4s, 571,834,368 B, 1939 tiles), `sample` (1 group x 256 threads scans 248,192 logits twice: max for min-p, then Gumbel-max pick; the pick is exact sampling without reading logits back).

**Totals per token (INFERRED from the above):** 24 x 15 + 8 x 17 + 5 = **501 dispatches** (+ split-K sums); weights 4.069 GB; recurrent state 52.7 MB read + 52.7 MB written; KV (TQ) 8448 B per cached position (read at pos 16K: 138 MB). **Ceiling at the 176 GB/s peak: 4.17 GB/176 GB/s = 23.7 ms = 42 tok/s; reported 21 tok/s (47.6 ms) is 50 % of that.**

What is fused: DeltaNet math (one kernel), q/k norm+RoPE+rotation+quantize+cache write, flash-decode attention, token chaining and sampling on the GPU. What is not fused: residual adds, RMSNorms, SiLU-mul, activation quantization (`quant_x8` before every matvec), output gate, conv. (SOURCE: step() above.)

**Verification pass (N=1+K rows) and prefill** use `prefill`-style row kernels; their dispatch counts are about 559 for 3 rows (INFERRED: 3 embeds + 24x14 DeltaNet + 8x21 attention + 4 tail + 48 state-commit) and about 2,090 per 32-token prompt batch (65 per token).

---

## 4. The hot kernels: how weights are packed and decoded

### 4.1 Layout (SOURCE: [convert_9b_q4s.py header](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L1-L19), [spec.h#L1-L12](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L1-L12))

- **q4s:** tiles of 128 rows; lane `l` of a wave owns rows `A = l` and `B = 64 + l`. Per tile and 32-column block: two runs of 64 `uint4` (one run per half-block), so a wave reads **1 KiB of consecutive memory per load, 16 B per lane (`buffer_load_dwordx4`)**. Word k of a lane holds columns 4k..4k+3: nibble i = row A, nibble 4+i = row B. Scales: one dword per tile, block, lane = fp16 dA | fp16 dB << 16. Bytes per 64 weights per lane: 32 B nibbles + 4 B scales = **4.5 bits/weight**.
- **q3s:** same tiles; per block a run of 64 `uint4` + a run of 64 `uint2` (24 B per lane per block), 3-bit fields (row A at bit 3i, row B at 16+3i), columns 30 and 31 gathered from top bits; 32 columns x 2 rows in 24 B + 4 B scales = **3.5 bits/weight**. No 16-wave variant (spills).
- The activation vector is quantized once per matvec by `quant_x8`: per block of 32, `dx = max|x|/127`, `x8 = rint(x/dx)` stored as **int32** (a `v_mad_i32_i24` SGPR operand must be a 32-bit register), plus `init = -8 * sum(x8) * 65537` which pre-subtracts the zero point from both 16-bit halves ([spec.h#L17-L43](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L17-L43)).

### 4.2 Kernel anatomy ([SWAR_MVS, spec.h#L45-L112](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L45-L112); q3s [L134-L197](https://github.com/Fanom2013/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L134-L197))

- **Work assignment:** one workgroup = one 128-row tile (`GID / SPLIT`); a workgroup is WAVES (4, 8 or 16) waves; wave w takes blocks w, w+WAVES, ... of the K dimension (split-K S in {1,2,4} further divides the blocks across workgroups, with `sum_split` adding the fp32 partials). **No cross-lane reduction exists**: a lane owns its row pair, so the only reduction is across waves through LDS (`part[WAVES*2*N*64]` floats, 2-16 KiB), done once per tile after the main loop by wave 0.
- **x through the scalar unit:** `wv = readfirstlane(LID>>6)` makes the block index wave-uniform, so `x8[b*32..]` compiles to `s_load_dwordx8` (4 per block) and feeds `v_mad_i32_i24 v, v, s, v` directly from SGPRs. x costs no VGPRs and no VMEM slots.
- **Unpack:** per 32-bit word, `v_and 0x000F000F` (p0), then `lshr 4/8/12` + `and` for p1..p3: 7 VALU for 4 pair-products. Each product is one `v_mad_i32_i24 acc, p, x8, acc`: **one instruction does two weights' multiply-accumulates** (low 16 bits row A, high 16 bits row B). 24-bit operands suffice: p <= 0x000F000F, |x8| <= 127.
- **Accumulation precision:** integer, exact, per block: after the offset the 16-bit fields hold at most 32 x 8 x 127 = 32,512 (q4) or 16,256 (q3) in magnitude, so no overflow between fields. Epilogue per block: `lo = (a<<16)>>16`, `hi = a - lo`, then **fp32** `accA += float(lo) * (dA*dx)`, `accB += float(hi) * (dB*dx)` (row B carries a 65536 factor removed at the end). Cross-block and cross-wave sums are fp32. `-ffast-math` is on.
- **Numerics consequence (SOURCE):** every dense matrix of the 9B, including lm_head and the MTP head, multiplies int8-quantized activations (per-32 absmax scale). This is part of Garlic's published speed, not an option.
- **Occupancy (SOURCE: `.amdhsa_next_free_vgpr` in my asm):** `swar_mv1_w8` 20 VGPRs / 4 KiB LDS; `swar_mv3_w8` 27 / 12 KiB; `swar_mv4_w8` 32 / 16 KiB; `swar3_mv4_w8` 38 VGPRs; no kernel spills (loader rejects scratch). With 20 VGPRs a wave-slot limit of 10 waves/SIMD allows 5 8-wave workgroups per CU, 90 on 18 CUs: `w_in` with 97 tiles does not fit one round at w8, which is why the start-up tuner picks w4 for it (MEASURED pick, issue 18) and why the best variant is a per-console, per-shape choice (INFERRED).

### 4.3 Instruction counts per weight (SOURCE-compiled, clang 21.1.8, inner loop of one 32-column block per lane = 64 weights; script `/tmp/bonsai-feas/an/count.py`)

| kernel (N tokens per weight read) | VALU / block | of which `v_mad_i32_i24` | unpack+other VALU | SALU | SMEM | VMEM loads | **VALU per weight-token** |
|---|---:|---:|---:|---:|---:|---:|---:|
| q4s N=1 | 104 | 32 | 70 (+2 fma) | 13 | 6 | 3 | **1.625** |
| q4s N=2 | 145 | 64 | 77 | 19 | 12 | 3 | 1.133 |
| q4s N=3 | 186 | 96 | 84 | 29 | 18 | 3 | 0.969 |
| q4s N=4 | 232 | 128 | 96 | 31 | 24 | 3 | 0.906 |
| q3s N=1 | 120 | 32 | 86 | 14 | 6 | 3 | **1.875** |
| q3s N=2 | 161 | 64 | 93 | 29 | 12 | 3 | 1.258 |
| q3s N=3 | 202 | 96 | 100 | 30 | 18 | 3 | 1.052 |
| q3s N=4 | 248 | 128 | 112 | 35 | 24 | 3 | 0.969 |
| (contrast, not used by the 9B) fp32-FMA `matvec_q4i`, 32 weights | 83 | 0 (32 fma) | 51 | 11 | 5 | 2 | 2.59 |
| (contrast) fp32-FMA `matvec_q3i`, 32 weights | 108 | 0 (33 fma) | 75 | 11 | 5 | 2 | 3.38 |

Variants (w4/w8/w16, split-K) change only LDS reduction and grid, not the inner loop: counts are identical (verified for all 20 q4s and 16 q3s kernels).

Reading: the multiply floor of this scheme is 0.5 VALU per weight (one mad per weight pair); **N=1 sits at 3.25x that floor**, because unpacking costs 56 VALU (q4) or 70+ (q3) per 64 weights regardless of N. N tokens share one unpack, so the per-token cost falls to 0.906. SWAR beats the fp32 path by 1.6x (q4) and 1.8x (q3) at N=1 and far more at N=3, which is the property MTP verification needs.

Per-token totals (INFERRED: q4s elements 4.720 G x counts/64 + q3s 3.221 G x counts/64, matrices only):

| N | lane-instr per pass | per token | ms at base ALU peak (18 CU x 64 x 0.8 GHz = 0.9216 T/s) | ms at Pro Neo ALU peak (36 x 64 x 0.911 GHz = 2.10 T/s) |
|---|---:|---:|---:|---:|
| 1 | 13.71 G | 13.71 G | 14.9 | 6.5 |
| 2 | 18.80 G | 9.40 G | 20.4 | 9.0 |
| 3 | 23.88 G | 7.96 G | 25.9 | 11.4 |
| 4 | 29.59 G | 7.40 G | 32.1 | 14.1 |

(Peak rate assumes one VALU instruction per 4 cycles per SIMD, i.e. 64 lane-ops per CU-cycle, and that `v_mad_i32_i24` and `v_cvt` are full rate on GCN: INFERRED from the ISA, not measured here. 911 MHz/36 CU for the Pro is its public spec.)

### 4.4 Other kernels worth knowing (SOURCE-compiled)

| kernel | VALU | LDS ops | barriers | VGPR | LDS | comment |
|---|---:|---:|---:|---:|---:|---|
| `delta_step` | ~500 (190 fma) per thread | 137 | 21 | 118 | 2 KiB | only 32 workgroups: 18 base CUs get 1 or 2 each; ALU trivial, latency/occupancy-bound |
| `delta_rows` (prefill) | ~565 per token | 138 | 22 | **216** | 2 KiB | state in registers across the batch, loops tokens inside the workgroup |
| `attn_part_tq` | ~1290 | 337 | 18 | 121 | 26.7 KiB | LDS-limited to 2 groups/CU |
| `qk_rope_cache_tq` | ~340 | 66 | many | 33 | 2.3 KiB | WHT in LDS (6 stages, 2 barriers each) |
| `rmsnorm` | ~36 | 18 | 10 | 7 | 1 KiB | one workgroup |

### 4.5 Start-up autotuning is part of the technique

At boot, for every distinct (format, rows, cols) and N=1..4 the engine times the five variants (w4, w8, w16, split-K 2, split-K 4; 3 runs each), checks the result against the first variant at 1e-4 relative, and keeps the fastest ([swar_tune_shape, engine.c#L1366-L1425](https://github.com/Fanom2013/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1366-L1425)). MEASURED spread (Pro Neo, issue 18): `wdown` 4096x12288 at N=4 ranges 0.588 ms (w4) to 0.240 ms (s4), 2.45x; `wout` at N=4 0.199 -> 0.087, 2.3x; at N=1 the whole spread is <= 1.3x for every shape. Variant choice therefore matters for the verification and prompt paths and barely for plain decode.

---

## 5. Where decode sits: bandwidth-bound or ALU-bound?

### 5.1 MEASURED kernel times (Pro Neo, issue 18; best variant per shape, ms)

| shape (format, bytes incl. scales) | N=1 | N=3 | N=4 | achieved GB/s at N=1 |
|---|---:|---:|---:|---:|
| `w_in` 12416x4096 q4s, 28.6 MB | 0.209 | 0.213 | 0.250 | 137 |
| `wout`/`wo` 4096x4096 q4s, 9.4 MB | 0.066 | 0.081 | 0.087 | 143 |
| `wgu` 24576x4096 q3s, 44.0 MB | 0.320 | 0.341 | 0.347 | 138 |
| `wdown` 4096x12288 q4s, 28.3 MB | 0.183 | 0.234 | 0.240 | 155 |
| `wqkv` 10240x4096 q4s, 23.6 MB | 0.165 | 0.182 | 0.200 | 143 |
| `lm_head` 248192x4096 q4s, 571.8 MB | 4.682 | 4.859 | 4.563 | 122 |
| MTP draft rows 32768x4096 q4s, 75.5 MB | 0.613 | 0.647 | 0.648 | 123 |
| **whole-model matrix time** (24 DN + 8 FA layers + head) | **29.2 ms** | **32.4 ms** | **33.7 ms** | 139 avg |

(Sums are mine: 24 x (w_in+wout+wgu+wdown) + 8 x (wqkv+wo+wgu+wdown) + lm_head.) Achieved 122-155 GB/s is 56-71 % of the Pro's 218 GB/s (public spec). The same kernels at N=4 sit at 42 % of the Pro's ALU peak (14.1 of 33.7 ms), at N=1 22 %.

### 5.2 The argument (INFERRED from 5.1 + section 4.3)

- On the Pro, matrix time grows +11 % from N=1 to N=3 while VALU work grows 1.74x: the time is set by the memory side. At N=1 ALU utilization is 22 %.
- **Scaling to the base console.** DRAM bandwidth ratio 176/218 = 0.81, ALU ratio 0.44 (0.9216/2.10), clock ratio 0.88. Memory-bound matrix time at N=1 becomes 29.2 / 0.81 = **36.2 ms**; ALU time is 14.9 ms (**41 % of it**, or 31 % of the whole 47.6 ms step). At N=3 ALU time rises to 25.9 ms against a memory-bound ~40 ms (65 %): not yet ALU-bound, but within the range where imperfect overlap makes ALU co-binding.
- **Independent cross-check from the base console's own spec lines (MEASURED, issue 11):** run 1 averages 1 + 56/45 = 2.24 rows per verification (47.6 ms GPU), run 2 averages 1 + 274/152 = 2.80 rows (51.5 ms). The slope is 7.0 ms per extra row. The ALU model predicts 5.1 G lane-instr / 0.92 T/s = 5.5 ms per extra row at 100 % issue efficiency. Two different prompts (so low confidence), but the order matches, and it says **extra rows are charged at about the ALU rate on the base console while the first row is charged at the memory rate.**
- **The remaining time.** On the Pro the verification pass (n_avg 3.54 rows) is 44.3 ms GPU (issue 18) against 33.1 ms of matrix time: **11.2 ms (25 %) is outside the matrices**, about 430 non-matmul dispatches, roughly 26 us each. That cannot be launch overhead: MEASURED 0.012-0.013 ms for the 4-dispatch/2-submission self-test (issues 5, 11, 18) bounds fixed cost at about 3 us per dispatch. So it is real execution time of small, latency-bound kernels (single-workgroup norms and sampler, 24-wave rope/cache kernel, 32-workgroup DeltaNet, attention at modest block counts).
- **Reconstruction of 21 tok/s (INFERRED; assumptions stated):** base matrix time 36.2 ms + non-matrix about 370 dispatches x 26 us x 1.14 (clock) = 11 ms -> 47 ms = 21.3 tok/s. This is consistent with the maintainer's 21 tok/s and with the 47.6 ms V-pass of run 1, but it is a consistency check, not a measurement. The N=1 base number itself is **UNKNOWN until an MTP-off log exists.**

**Verdict:** at N=1, bandwidth/latency-bound (memory system at 50-64 % of peak, ALU at about 31 % of the step); the three biggest absolute contributors on the base console are lm_head about 5.8 ms (12 %), FFN gate/up about 12.7 ms (27 %), FFN down about 7.3 ms (15 %), then the ~11 ms small-kernel residual (23 %). At N>=3 ALU is within a factor of about 1.5 of binding.

### 5.3 The instruction budget this implies (INFERRED, for any new codec)

Balance point in VALU per byte: peak ALU / bandwidth = 0.9216 T / 176 GB/s = **5.2 VALU/byte at peak DRAM**, 8.2 at the 113 GB/s effective matrix bandwidth I estimate for the base console (4.07 GB / 36.2 ms). Garlic runs at: q4s N=1 104 / 36 B = 2.9 VALU/B; q3s N=1 120 / 28 B = 4.3; q4s N=3 186 / 36 = 5.2; q3s N=3 202 / 28 = 7.2. So **q3s at N=3 already sits at the peak-DRAM balance point**, which matches q3s being the least efficient format in the Pro log (gate/up at 138 GB/s vs down at 155 GB/s). A codec at 0.21875 B/weight (Bonsai PTQ1_0: 28 B per 128 weights, per [BONAIRE-PRINT.md](../BONAIRE-PRINT.md) section 5, not re-verified here) breaks even at **1.14 VALU/weight (peak DRAM) to 1.78 (113 GB/s)** at N=1. Garlic's q3s decode costs 1.875 at N=1 and q4s 1.625. A ternary kernel is ALU-bound unless its unpack+accumulate stays below roughly 1.1-1.8 VALU per weight, and each extra verified token adds its own multiply-accumulate on top.

---

## 6. Prefill path

SOURCE ([prefill() L965-L1049](https://github.com/Fanom2013/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L965-L1049), [engine_run L1228-L1297](https://github.com/Fanom2013/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1228-L1297)):

- Prompts of >= 4 tokens use batches of **PF_ROWS = 32 tokens (64 in Neo mode)**; the first batch is 8 so the CPU can read the next batch's embedding rows from disk while the GPU runs (two staging halves). One submission per batch.
- Each batch walks the layers once for all rows: `rmsnorm_rows`, matvec as **SWAR chunks of at most 4 tokens** (`quant_x8` once for the whole batch, then `swar_mv{c}` per 4-token chunk: so each weight matrix is read from DRAM 8 times per 32-token batch, i.e. 1.02 GB per token), `conv_silu_rows`, **`delta_rows`** (the batch's tokens are processed sequentially inside the workgroup of each of 32 value heads, state in registers, one load and one store per batch), `silu_mul_rows`, `mul_sigmoid_rows`, residual folded into the product's `acc` flag. Full attention is **not batched**: per token three dispatches (`qk_rope_cache_tq`, `attn_part_tq`, `attn_combine_tq`) in a loop over the batch; no flash-attention tiles over queries.
- Because the 9B has no format-3/5 matrices, the fp32-FMA `mm_q4i_*` prefill kernels (and `mm_tune`) exist in the bundle but are unused by this model; they serve the 4B ([load_index L301-L372](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L301-L372), [mmr L947-L962](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L947-L962)).
- **MEASURED prefill:** 86.3 tok/s (2421 tokens in 28.02 s, Pro in Neo-0/base-compat mode) and 117.1 tok/s (2209 in 18.86 s, Neo mode) ([issue 5](https://github.com/leonardo-alegria/garlic-llm/issues/5)); a Pro user estimates about 20 s for a 2,500-token prompt, roughly 125 tok/s ([issue 22](https://github.com/leonardo-alegria/garlic-llm/issues/22), the user's own estimate from log timings).
- **Consistency check (INFERRED):** the Pro log's N=4 matrix sum is 33.7 ms per 4-token chunk = 8.4 ms/token = **118.6 tok/s**, against the MEASURED 117.1 tok/s in Neo mode: prefill throughput is explained by the matrix kernels at N=4; attention and DeltaNet account for little at those context lengths. On the base console both limits are close: ALU 32.1 ms per 4 tokens (125 tok/s ceiling), bandwidth 1.02 GB/token at about 113 GB/s (9.0 ms, 111 tok/s). **No base-console prefill log exists in the sources I found (UNKNOWN).** Prefill is capped by the register budget of N=4 SWAR (accA/accB x N), not by a missing GEMM.

---

## 7. MTP speculative decoding

SOURCE ([engine_spec.inc#L1-L24](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L1-L24)):

- **Draft head** = Qwen3.5's own MTP module, 12 tensors, **130.6 MiB** (parsed `mtp.idx`): pre-norms for embedding and hidden, `fc` 4096x8192, **one full-attention layer** (wqkv 10240x4096, wo, gate/up 24576x4096 in **q4s** rather than q3s, down) with its own TurboQuant cache, a final norm. Output logits come from only the **first 32,768 rows of the frequency-ordered lm_head** (the draft table `q4row`, 72 MiB, doubles as the draft's embedding table). Total about 203 MiB plus 16.5 MiB cache.
- **Cycle = two submissions per accepted run** ([spec_verify L379-L475](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L379-L475), [spec_draft L344-L376](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L344-L376)):
  - **V (verify):** the 9B over `[tok, d1..dK]`, **n = K+1 rows** (K = 2 on base, 3 on Pro; `kmax = neo ? 3 : 2`, theta 0.5), through the SWAR kernels at N = 3 (base) or 4 (Pro); DeltaNet kernels `conv_silu_rows_v`/`delta_rows_v` do not store state (a copy of the pre-conv inputs `raw` and of the projections `xs` is kept); logits for every row; **`spec_accept` on the GPU** ([L335-L431](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L335-L431)): keep draft d_i with probability min(1, p/q), at first refusal sample from normalized max(0, p-q), else from p_{K+1}; a kept stop token ends the run; greedy uses an exact argmax check. Then `conv_commit` and `delta_rows_v(store=1)` advance each DeltaNet layer by the `j+1` tokens kept.
  - **D (draft):** the head over the `j+1` new pairs `(h_pos+r, x_pos+r+1)` as one batch, then the chain: up to K steps, each `draft_logits` (32,768-row matvec) + `draft_sample`, which stops the chain when the draft's top probability < theta, after which gated kernels skip the rest.
- **Verification batch shape:** the weights are read once for n rows (N = 3 uses `swar_mv3`), so bytes per cycle are about weights + one head pass per chain step: 3880 MiB + 2 x (130.6 + 71) MiB = about 4283 MiB, +10 % bytes for 1.9-2.5 tokens (INFERRED).
- **Acceptance accounting** (counters `cycles, proposed, kept, tokens` -> log line; [spec_stats L564-L576](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L564-L576)). MEASURED:

| console / run | cycles | tokens per cycle | drafts kept | V ms + D ms per cycle | tok/s in engine | rows per V |
|---|---:|---:|---:|---:|---:|---:|
| base CUH-1115A, prose ([issue 11](https://github.com/leonardo-alegria/garlic-llm/issues/11)) | 45 | 1.87 | 39/56 (70 %) | 47.6 + 4.1 | 35.0 | 2.24 |
| base CUH-1115A, code | 152 | 2.49 | 226/274 (82 %) | 51.5 + 4.6 | 42.8 | 2.80 |
| Pro Neo K=3, short ([issue 18](https://github.com/leonardo-alegria/garlic-llm/issues/18)) | 13 | 2.46 | 19/33 (58 %) | 44.3 + 6.0 | 48.0 | 3.54 |
| Pro Neo, 2 runs ([issue 5](https://github.com/leonardo-alegria/garlic-llm/issues/5)) | n/a | 2.07-2.99 | 81 % | n/a | 40.2-55.9 | n/a |

  The wall-clock gap between GPU time and engine rate (36.2 vs 35.0 tok/s computed from run 1) is about 3 % CPU/host overhead per cycle (INFERRED: 1.87 / 51.7 ms = 36.2 tok/s from the two GPU sums).
- **Why it pays:** cycle GPU time (51.7-56.1 ms) is only 1.1-1.2x the reported single-token time (47.6 ms) while yielding 1.87-2.49 tokens: speedup 1.7x-2.0x over the reported 21 tok/s (INFERRED; baseline REPORTED, section 2).
- D is cheap because the draft only sees 13 % of lm_head and one attention layer: D = 4.1-4.6 ms on base for about 400 MiB of reads (about 100 GB/s) (INFERRED from the table).

---

## 8. Prompt-state snapshots and the KV cache

**Snapshots** ([api_run.inc#L270-L411](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/api_run.inc#L270-L411), [engine_state_copy L1206-L1226](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1206-L1226)): a snapshot is **only the 24 DeltaNet layers' conv state (96 KiB) + fp32 S (2 MiB) each plus the MTP carry (16 KiB) = 50.27 MiB**, copied GPU-to-GPU with `copy_f32` dispatches. Attention K/V needs no snapshot because it is written by position and later positions are simply overwritten. Policy: the whole prompt is matched against the token ids already read (`raw_ids`); a prefix hit continues; otherwise it restores the snapshot taken at the end of the previous prompt (`raw_snap`) or at the end of the system prompt (`raw_sys`, first `<|im_start|>` after >= 512 tokens), whichever is latest not past the common prefix. Prompt reading is chunked at 256 tokens so the snapshots can be taken at `<|im_start|>` boundaries. Two slots = 100.5 MiB.

**TurboQuant 4-bit KV (SOURCE: [attn_tq.h](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/attn_tq.h#L1-L27), [cache layout engine.c#L411-L478](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L411-L478)):** each K and V head vector is sign-flipped, Walsh-Hadamard-rotated, scaled by |x|, and each coordinate replaced by the nearest of 16 fixed Lloyd-Max levels for N(0,1) (codebook of 16 levels + 15 boundaries + 8 sign words = 40 words, no calibration); one fp32 scale per vector; q is rotated the same way and the attention output is rotated back once per head in `attn_combine_tq`. K layout `[n_kv][32 words][8192]` with lane = position, V `[pos][n_kv][128 B]`; positions 8192+ live in a second block (`split` bytes away, the "lendable" block). Hard-coded to head_dim 256 and two blocks of 8192 positions.

| | per position per full-attn layer | per token (8 layers) | 16K context | read per decode token at pos 16K |
|---|---:|---:|---:|---:|
| TurboQuant 4-bit (Garlic) | 4 KV heads x 2 x (128 + 4) B = 1056 B | 8,448 B | 132 MiB | 138 MB |
| FP16 K and V (Bonsai 2 9B, same shape) | 4 x 2 x 512 B = 4096 B | 32,768 B | 512 MiB | 537 MB |
| **difference** | +3,040 B | **+24,320 B/token** | **+380 MiB** | **+399 MB (+9.8 % of 4.07 GB)** |
| FP16 for Bonsai 2.5 27B (16 full-attn layers, 4 KV heads, d=256, dims from [MODELS.md](../MODELS.md) line 106 and [BONAIRE-PRINT.md](../BONAIRE-PRINT.md)) | | 65,536 B | 1024 MiB | 1.07 GB (matches the 1.074 GB in LIMITS-EVIDENCE.md) |
| TurboQuant for the same 27B shape (not allowed) | | 16,896 B | 264 MiB | |

All INFERRED arithmetic from the formulas. The FP16 path in `attn.h` exists but is **not what Garlic ships for the 9B**: `qwen35.cl` defines `V_INT8` (int8 V + a scale) and `ATTN_SPLIT`, so the non-TQ path is fp16 K + int8 V; pure fp16 V is only the `#else` branch ([attn.h#L220-L268](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/attn.h#L154-L251)), uncompiled and untested in the 9B configuration (UNKNOWN: its correctness and speed). Its K loads are 2 bytes per lane (64 loads per lane per block), a poor vector width compared with TQ's 8 dword loads; whether that costs time at 16K is UNKNOWN until `attn_part` is timed at 16K positions.

---

## 9. Host services: Orbis-specific versus portable

| function | what Garlic uses (SOURCE) | class | Linux counterpart / note |
|---|---|---|---|
| allocation | `sceKernelAllocateDirectMemory(..., 2 MiB align, type 3 = "WC Garlic")`, `sceKernelMapDirectMemory(prot 0x33)`; as much as is free up to a **4608 MiB cap (4736 Neo)** less 64 MiB margin; one bump allocator `gpu_alloc` (256 B aligned) ([L147-L184](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L147-L184)) | **Orbis-specific** | DRM BOs with separate GPU VA; the memory type (WC, uncached, VRAM-carve-out vs GTT) decides whether the 122-155 GB/s reproduces. UNKNOWN until a weight-sized read microbenchmark (28-570 MB shapes) runs per domain |
| address model | CPU VA is passed as GPU address in every kernarg, code pointer and fence | **Orbis-specific assumption** | translate once at suballocation |
| submission | `sceGnmSubmitCommandBuffers` + `sceGnmSubmitDone` on the **graphics** queue with compute-bit packets; 4 MiB DCB, 4 MiB kernarg area ([L1051-L1071](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L1051-L1071)) | **Orbis-specific** | amdgpu IB on a gfx or compute ring |
| initial state | `sceGnmDrawInitDefaultHardwareState350` -> 256-dword blob replayed at the head of each submission | **Orbis-specific (opaque)** | replace with compute-only init |
| packets | `SET_SH_REG` (PGM_LO, RSRC1/2, NUM_THREAD_X, USER_DATA, STATIC_THREAD_MGMT, TMPRING), `DISPATCH_DIRECT`, `EVENT_WRITE CS_PARTIAL_FLUSH`, `ACQUIRE_MEM` (L1/K$ or L2 actions), `EVENT_WRITE_EOP` with 32-bit label + 64-bit timestamp ([L672-L767](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L672-L767)) | **portable** (standard CIK PM4) | ordering semantics must be preserved inside the IB |
| kernels | raw code from `.text`, entry 256 B aligned, RSRC1/2 from the kernel descriptor, 6 user SGPRs: private-segment buffer (zeros), kernarg pointer, workgroup id appended | **portable** | exact bytes can be uploaded unchanged |
| fences | CPU spins on a label written by EOP, then `usleep(200)` after 20 ms, 10 s timeout; L2 invalidated at submission start and written back before the label because "the GPU's L2 is write-back and does not see the CPU's writes" | mixed: mechanism Orbis-specific, cache-coherence requirement real | libdrm fences; the self-test (chained dispatches, rewrite at same addresses) is the portable acceptance test |
| clocks | none set by the app; GPU timestamp counter at 100 MHz | Orbis supplies state | UNKNOWN: the Linux GPU clock/DPM state at inference; a clock change moves the 0.92 T lane-instr/s ceiling and the small-kernel residual directly |
| hardware init | CP/MEC microcode, memory controller, VM state done by Orbis before the app starts | **Orbis-specific (outside the app)** | the exploit + kexec route is the prior notes' open item |
| Pro/Neo | `sceKernelIsNeoMode`, SE2/SE3 thread masks | Pro only | irrelevant for CUH-1000 |
| files | `read()` of the weights from `/app0/models` or `/data`; 32 MiB chunks | portable | |
| `/data/garlic_*.txt` toggles | tq, pf, selftest, spec | portable | handy switches for experiments |

Hardware-level constraints encoded in the compile flags (FLAT hang, ds128 bug) and in the loader (no scratch/spills, 6 user SGPRs) are not shown to be Orbis-caused (UNKNOWN; prior notes reach the same position).

---

## 10. What makes it fast, ranked by evidence

No ablation exists in the sources, so "contribution" below is ranked by the strength and size of the evidence that is available, not by a clean decomposition.

1. **MTP with K=2 and an exact acceptance rule (largest, MEASURED end-to-end):** 35-43 tok/s vs 21 reported without it = 1.7-2.0x on base; 48-56 on Pro. Enabled by the next two items.
2. **Packed low-bit weights streamed at 56-71 % of peak with a layout that gives one 1 KiB contiguous wave load per block (MEASURED 122-155 GB/s on Pro):** this is the floor on the 4.07 GB/token. 4.1 bits/weight average, all dense matrices, no fp16 copy.
3. **SWAR int4 x int8 with scalar-broadcast activations and amortized unpack (SOURCE counts; Pro MEASURED +11 % matrix time for 3 tokens):** cuts N=1 VALU 1.6-1.8x versus the fp32 path and makes verification of 2-3 extra tokens nearly free in bytes; this is what makes item 1 cheap. Costs int8 activation quantization everywhere (numerics owner decision for Bonsai).
4. **Per-shape start-up autotuning of wave count and split-K (MEASURED 2.3-2.45x on N=4 shapes, <= 1.3x at N=1):** matters for the verification and prompt paths, and is the mechanism that adapts to the console's CU count.
5. **Frequency-ordered lm_head + 32,768-row draft table (MEASURED 0.61 ms vs 4.68 ms on Pro):** keeps D at 4-6 ms.
6. **TurboQuant 4-bit KV (SOURCE):** primarily a fit technique (132 MiB vs 512 MiB at 16K), also 3.9x fewer attention bytes at long context; exact speed contribution UNKNOWN (no TQ-off run in the sources).
7. **GPU-resident token chain and sampling, 40 steps per submission (SOURCE):** removes per-token CPU round trips on a 1.6 GHz Jaguar; contribution not isolated. Spec cycles still need two CPU round trips each: about 3 % overhead (INFERRED, section 7).
8. **Fused DeltaNet and rope/rotate/quantize/cache kernels (SOURCE):** fewer dispatches, but the 32-workgroup DeltaNet and 24-wave rope kernels also create low-occupancy tails; the net is UNKNOWN until per-dispatch timestamps exist.
9. **Non-techniques worth noting:** no kernel overlap (every boundary drains), residual/norm/silu not fused, no flash-attention query batching in prefill. Headroom exists in the ~11 ms small-kernel residual.

---

## 11. Corrections to prior notes

1. **[BONAIRE-PRINT.md](../BONAIRE-PRINT.md) section 2** says "*Some* Qwen fast paths also use packed integer products and temporarily quantized activations." For the shipped 9B it is **every** dense matrix, including lm_head, the MTP head and the verification/prefill path: `matvec()` and `mmr()` route formats 6 and 8 through `swar_mm` ([engine.c#L825-L840](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L825-L840), [L947-L953](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L947-L953)) and my parse of `model.idx` finds no tensor in the 308-record index with format 3 or 5. The fp32-FMA q4i/q3i kernels and `mm_*` prefill kernels in the bundle are dead code for this model.
2. **[METHODOLOGY.md](../METHODOLOGY.md) line 69** ("Interleave 64 rows"): that is the q4i layout. The shipped 9B tile (q4s/q3s) is **128 rows with a lane owning rows l and 64+l**; the repack the converter does is `q4i -> q4s` with identical nibbles and scales.
3. **Activation quantization conflicts with the "published precision" principle** and was not flagged as a choice in the prior text: Garlic's speed rests on int8 activations with a per-32 absmax scale (relative step 0.4 % of the block maximum). Applying that to Bonsai changes numerics vs the reference runtime. **It is an owner decision; do not adopt silently** (an alternative with FP32 activations costs 2.6-3.4 VALU per weight at 4-bit, section 4.3).
4. The static ledger in [GARLIC.md](../GARLIC.md) is **confirmed by a runtime log**: "GPU memory used 4119 of 4512 MiB" ([issue 11](https://github.com/leonardo-alegria/garlic-llm/issues/11)) equals the ledger's 4119.449 MiB core total (MEASURED vs SOURCE). The same log shows free system RAM 433 MiB at launch.
5. GARLIC.md's "21 tok/s without MTP" is REPORTED only; I found MEASURED logs only for the MTP-on case. My consistency check (section 5.2) agrees with 21, but it is arithmetic.

---

## 12. Implications for Bonsai (9B first, then 27B)

- **Same graph, only the codec changes (Ternary-Bonsai-2-9B):** Garlic's DeltaNet (fp32 state), conv, attention geometry (4 KV heads, d=256), MTP structure, snapshot size (50.27 MiB) and swap points all carry over unchanged because the base model shape is identical (INFERRED from the prior notes' statement that Bonsai 2 9B is Qwen3.5-9B). The kernels that change are the matvec/matmul decode and (only if int8 activations are rejected) the whole SWAR scheme.
- **The new constraint is the instruction budget of section 5.3:** a 1.75 bit/weight codec can be ALU-bound at N=1 on the base console unless it costs below about 1.1-1.8 VALU per weight, and verification rows add ALU linearly. Garlic's own 4.5 bit path sits at 35 % of the balance point (2.9 of 8.2 VALU/byte); a 1.75 bit codec at the same VALU per weight would sit above it.
- **27B scale (INFERRED, [LIMITS-EVIDENCE.md](../LIMITS-EVIDENCE.md) line 61: about 25.6 G active matrix elements):** at the base ALU rate each token costs 25.6 G x (VALU per weight) / 0.9216 T/s = 27.8 ms x (VALU per weight), so even 1.0 VALU per weight gives an ALU time of 27.8 ms per token (36 tok/s ALU ceiling) against about 49 ms of weight streaming at 113 GB/s (5.6 GB). Both limits must be measured on a real ternary kernel before the headline target is judged (UNKNOWN).
- **FP16 KV cost over Garlic's TQ** is +24,320 B/token for the 9B (+380 MiB at 16K, +9.8 % bytes per decode token at 16K) and +48,640 B/token for the 27B shape (+760 MiB at 16K; 1.07 GB read per token at 16K), section 8.

---

## 13. Boundary: take / adapt / leave

**Fanom2813/garlic-llm@0dbdb78 (primary donor; Maple engine and UI/voice code not examined in this part)**

| take as is | adapt | leave |
|---|---|---|
| Compile recipe and flags (`-mcpu=bonaire`, flat-for-global off, ds128 off), PKRN bundle format and descriptor handling | `swar` lane-row-pair + scalar-x structure: re-derive the decode for the ternary codec (shape: 1 KiB/wave contiguous loads, no cross-lane reduce, LDS cross-wave reduce) | UI, audio, Parakeet, Chatterbox T3/S3Gen, MicroPython, video out |
| PM4 dispatch/barrier/cache sequence and the chained-dispatch + rewrite self-test | `quant_x8` int8 activation path: owner decision (section 11.3) | Orbis `sceKernel*`/`sceGnm*` calls, 256-dword default-state blob, Neo-mode code |
| Start-up autotuner harness (`swar_tune_shape`) incl. correctness gate | `step()` / `prefill()` / `spec_verify()` schedules: dims, tile counts, 48 value heads, 6 Q heads per KV head | the 4608 MiB cap and single bump allocator |
| `delta_step` / `delta_rows(_v)` structure (FP32 state in registers, fused gating) | TurboQuant -> FP16 K/V kernels (`attn.h` `#else` branch is the starting point, untested) | `V_INT8` path, hard-coded two 8192 blocks |
| `spec_accept` / `draft_sample` exact acceptance logic and stats | MTP head conversion and the frequency-ordered draft table (needs Bonsai's MTP variant) | disk-resident embedding fetch with 4096-row cache (reuse only if Bonsai's embedding needs it) |
| Snapshot policy (50.27 MiB state-only snapshots, `raw_snap`/`raw_sys`) | snapshot size for 48 value heads | fixed K for Pro/base, theta 0.5 as defaults |

**leonardo-alegria/garlic-llm (upstream; only the issue tracker examined here):** take its MEASURED logs and the maintainer's reports as evidence (issues 4, 5, 8, 11, 18, 22). No code examined in this part. Leave its releases/website claims unverified.

**storytold/craft-anything#2286:** evidence host only (contains the Pro boot log, duplicate of issue 18). Not a donor. Provenance of the log is a user post; internally consistent with the 3 other logs.

**LLVM/Zig toolchain:** take the amdgcn/bonaire target flags; leave Zig (any LLVM with gfx704 codegen works; disassembly of gfx7 is unavailable in the ROCm 22/24 builds I tried, so verify kernels from compiler `.s` output or find an LLVM with a gfx7 disassembler).

---

## 14. What this means for sequence

Dependencies and gates only; no durations.

1. **A gfx7-capable inspection path must exist before any claim about the shipped binary or a new kernel at instruction level.** Available LLVMs here cannot disassemble gfx7; until one is found, use the compiler's `.s` output and the entry-size match test of section 2.
2. **Unchanged-Garlic-kernels control on Linux comes before any codec work** (prior notes agree), and it must emit Garlic's own start-up `swar tune` lines on the **base** console, because (a) every number in section 5 is a Pro log scaled by ratios, (b) the tuned variant per shape depends on CU count, and (c) the N=1 vs N=3 gap on base is the quantity that decides whether MTP-style verification is worth porting.
3. **A per-dispatch GPU-timestamp profiling build precedes any kernel-fusion or scheduling work.** The ~11 ms (about 25 %) non-matrix residual is unattributed; EOP timestamp pairs around each dispatch (the engine already has the EOP/timestamp plumbing per submission) settle which small kernels own it.
4. **The activation-precision decision (int8 per-32 absmax vs FP32) precedes ternary kernel design for Ternary-Bonsai-2-9B**, because it fixes whether the SWAR integer-mad scheme (0.5 VALU/weight floor) or an FP32 scheme is the baseline, and therefore the instruction budget of section 5.3.
5. **A ternary matvec microbenchmark at N=1 and N=3 (VALU per weight, achieved GB/s) precedes building the MTP/verification path for Bonsai**: if its VALU per weight exceeds about 1.1-1.8, extra verified rows scale with ALU and the +11 % Pro figure will not transfer.
6. **The memory-domain read benchmark (28-570 MB weight-shaped streams) precedes comparing any Linux number to Garlic's 122-155 GB/s**; otherwise a slow memory mapping would be mistaken for a slow kernel.
7. **FP16 KV attention must be compiled, validated and timed at 16K before the 16K floor is declared reachable for any Bonsai model**; Garlic's TQ path is not a substitute (cache precision is fixed by the owner) and its FP16 branch has never been exercised on the 9B.
8. **Ternary-Bonsai-2-9B (same graph) precedes Ornith-1.5-9B and Bonsai 2.5 27B** in the one-variable stages: it reuses DeltaNet/attention/MTP unchanged and changes only the codec; the 27B additionally changes shapes (48 value heads, 6 Q heads per KV head, 64 layers) and memory (about 7 GB), which would confound a codec result if introduced at the same step.

---

## 15. Unknowns and what would settle each

| unknown | mechanism | settled by |
|---|---|---|
| Single-token decode time on a **base** console | only a maintainer statement exists | run with `/data/garlic_spec.txt` = `0`, read `api: N tokens in X s` |
| Base-console `swar tune` lines and prefill rate | all per-shape data is from a Pro in Neo mode | one base boot log; the app prints them |
| Which small kernels make the ~11 ms residual | latency-bound dispatches (single-workgroup norms/sampler, 32-WG DeltaNet, 24-wave rope) | per-dispatch EOP timestamps |
| Whether 56-71 % of peak is DRAM efficiency or concurrency limit | N=1 streams only 1-2 KiB per wave in flight | a streaming read kernel with varying in-flight depth |
| Quality impact of int8 activations on Bonsai | per-32 absmax step 0.4 % of block max, error accumulates over 64 layers | logit/perplexity comparison against FP32 activations on the same weights |
| Zig clang version used for the shipped bundle | not pinned | byte-compare after building with candidate LLVMs, or ask the maintainer |
| Whether `v_mad_i32_i24` is full rate on this GPU | ISA-based assumption in peak ALU rate | a microbenchmark with a dependent-free mad stream |
| Hardware cause of FLAT hang and ds128 bug | reported, not explained | independent test on Linux after the host works (prior notes) |
| Correctness and speed of the FP16 K / FP16 V attention branch | never compiled for the 9B configuration | compile, compare to a CPU reference, time at 16K |
