> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 11 - Execution strategy and performance model (consolidation of lanes 01-05, with 06, 07 and part 10)

27 November 2026. Consolidator part 11 of the Bonsai-on-PS4 feasibility study. The owner widened the scope: Bonsai 2.5 27B stays the target, and Ternary-Bonsai-2-9B and Ornith-1.5-9B join the same process, because they fit with fewer unknowns and the method is identical. This report covers the execution side: how fast each model can run, why, and in what order the work has to happen.

**Inputs.**

- Lane reports 01-05 (the focus), plus 06, 07 and consolidator part 10, all in this folder.
- Prior docs: `TEXT-THROUGHPUT.md`, `BONSAI-ADAPTATION.md`, `BONSAI-REPO-CONTRACT.md`, `METHODOLOGY.md` (partly read) and `STRIX-LAB.md`.
- My own checks:
  - I compiled PTQ1_0 micro-kernels and Garlic's Maple kernels for Bonaire on BUILD_HOST, with Garlic's own flags, and counted the inner loops.
  - I read source in the Garlic fork and in Prism llama.cpp.

**Limits of this study.** Nothing ran on a PS4. No weights were downloaded. No build or test touched a live runtime.

**Tags.**

| Tag | Meaning |
|---|---|
| **MEASURED** | Someone ran it; the source is linked. |
| **SOURCE** | Read at a pinned SHA, cited as `file#line`. |
| **SOURCE-compiled** | Instruction counts from assembly I compiled at a pinned SHA. |
| **INFERRED** | My arithmetic, which is shown. |
| **UNKNOWN** | Not yet settled; the entry says what would settle it. |

`gemini-prelude.md` is not cited.

**Pins used for my own checks.**

| Short | Repository | SHA |
|---|---|---|
| G | github.com/Fanom2813/garlic-llm (fork carrying Maple and Garlic Server; the upstream is leonardo-alegria/garlic-llm) | `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` |
| P | github.com/PrismML-Eng/llama.cpp | `43f31f400c66dd44ce52a044119db77c271fed06` |
| S | github.com/Scottcjn/ps4-rocm (as pinned by part 10) | `dc8658f054ee74992e33fbb001d98e32bf5e8ef9` |
| CC | clang on BUILD_HOST | `/nix/store/546z2n8r63az6sbi68gddc9pz62p7mxa-clang-21.1.8/bin/clang` |

The clang flags are Garlic's: `-target amdgcn-amd-amdhsa -mcpu=bonaire -O3 -ffast-math`, with `-flat-for-global` and `-enable-ds128` turned off.

**My artifacts.** All are in the scratchpad (`$SP` = `/tmp/claude-1000/-home-tom-notes-journal-2026-11-27-ps4/5ab8604d-6b0a-4685-acbc-72ca5e8f3d95/scratchpad/k11`), with copies on strix under `/tmp/bonsai-feas/k11/`.

| File | What it is | sha256 (prefix) |
|---|---|---|
| `$SP/tern.cl` | PTQ1_0 micro-kernels: designs (a), (a'), (a') batched, (b), (s) | `97483663...c216a` |
| `$SP/tern.s` | Bonaire assembly of `tern.cl` | `637432d8...` |
| `$SP/maple.s` | Bonaire assembly of G `shaders/maple.cl` | `9c12e31c...` |
| `$SP/count2.py` | Per-loop instruction counter for the assembly | `dc55e0c6...` |

---

## 0. Answer first

1. **Garlic's 9B is fast because it is bandwidth-bound with ALU headroom.**
   - Its weights cost 0.51 B each (4.069 GB for 7.94 G weights). At peak DRAM that leaves a budget of **2.68 VALU instructions per weight**, and 4.2 at the 113 GB/s its matrix kernels actually reach.
   - Its SWAR int4 x int8 kernel spends **1.63 per weight at N=1** (SOURCE-compiled, lane 01).
   - VALU issue is therefore about 31% of the 47.6 ms pass. The matrices take about 36 ms at about 113 GB/s, which is 64% of peak. About 11 ms goes to roughly 370 small dispatches.
   - MTP verify rows cost Garlic only extra VALU, which it has spare. That is why MTP pays it 1.7-2.0x (section 2).
2. **Bonsai turns this upside down.**
   - PTQ1_0 weights cost 0.219 B each, so the budget is **1.14 VALU per weight at peak** and 1.78 at 113 GB/s.
   - Every arithmetic decode I compiled costs **2.60-3.11 VALU per weight** (section 4). Arithmetic Bonsai decode is therefore ALU-bound.
   - The 27B's best arithmetic kernel caps the matrices alone at **13.3 tok/s**.
   - Ternary-Bonsai-2-9B has Garlic's weight count with 2.3x fewer bytes. With arithmetic decode it would run at *Garlic's* speed, not 2.3x faster.
   - Community data already shows the inversion. On a Pro under Vulkan, Bonsai-9B decodes faster as PQ2_0 (more bytes) than as PTQ1_0: 14.2 against 10.8 tok/s (MEASURED, lane 03).
3. **Kernel choice: use an LDS partial-sum table (LUT) indexed by the published PTQ1_0 byte, design (b), as a hybrid with the telescoped arithmetic kernel (a').**
   - (b) costs 0.72 VALU and 0.203 LDS reads per weight (SOURCE-compiled).
   - Sending about 20-25% of rows to (a') at 2.71 VALU per weight makes LDS and VALU finish together.
   - That gives the 27B a compute ceiling of about 33 ms, below its 42-50 ms DRAM time, so decode becomes bandwidth-bound again.
   - One exact repack layout, `[tile][block][7 dwords][lane]`, serves both kernels.
   - Bit-plane repacking (PQ2_0 style) would take 7.25 GB on the 27B, which does not fit. It is not the default.
4. **Decode tok/s at 16K total context, under the owner's precision rules** (FP16 KV cache, FP32 DeltaNet state, published quants). All INFERRED; arithmetic in section 6.

   | Model (published file) | Ceiling: all bytes once at 176 GB/s | First light | After main kernel work | With MTP |
   |---|---|---|---|---|
   | **Bonsai 2.5 27B** PTQ1_0 | 24.8 | **6-9** | **10-15** | **12-17** |
   | **Ternary-Bonsai-2-9B** PTQ1_0 | 73 | **17-22** | **25-37** | **28-48** (needs an MTP source; owner choice) |
   | **Garlic Qwen3.5-9B**, Garlic's own RTN Q3/Q4 (control only), Linux host | 40.8 (TQ KV) / 37.4 (FP16 KV) | **17-25** (unchanged, TQ KV) | **17-24** (FP16 KV, fused) | **28-42** |
   | **Ornith-1.5-9B** Q4_K_M (official file) | 30.9 | **11-16** | **13-19** | **20-32** |

5. **Prefill is the weakest number.**
   - A cold 16K prompt on the 27B runs at 10-14 tok/s at first light, 17-22 when mature, and about 30 with optional int8 activations (an owner choice). At the mature rate a cold 16K prompt takes **12-16 minutes** of console time.
   - **Exact prefix reuse** removes that cost for continuing conversations. Garlic Server already snapshots at the end of the system prompt and of the last prompt.
   - A **Strix-side prefill handoff** is the large lever: 1.23 GB of FP16 KV plus FP32 state, about 11 s on GbE, plus Strix's own prefill time. It gives tolerance parity, not bit parity, so it is an owner decision.
6. **MTP is worth less on ternary weights.**
   - The gain is 1.15-1.3x for Bonsai, because verify rows cost real ALU and LDS work, against 1.5-1.9x for Ornith and Garlic.
   - Garlic's replay-commit verify keeps no state snapshot planes. The 27B's MTP extra is therefore about 305 MiB, and it fits. This corrects lane 04.
7. **Three all-in optimisations.**
   1. The LUT/hybrid PTQ1_0 kernel family on the exact repack.
   2. Fusion of the small-kernel residual, guided by a per-dispatch profile: about 11 ms on a 9B and about 2x that on the 27B. This includes ratio-6 attention that reads each KV once, and batched-query verify attention.
   3. State discipline: FP16 KV, replay-commit MTP, exact prefix reuse and embedding streaming.
8. **Order follows dependencies only** (section 14).
   1. The Garlic control on Linux.
   2. A kernel lab on 9B shapes. This is the Ternary-Bonsai-2-9B diagnostic in section 8.
   3. Two 9B models, which do not depend on each other:
      - **Ornith-1.5-9B**: a published Q4_K_M on Garlic's own graph. It adds only K-quant kernels and the published GGUF conventions.
      - **Ternary-Bonsai-2-9B**: PTQ1_0, FWHT and the Bonsai conventions on 9B shapes.
   4. The 27B, which adds ratio-6 attention, the 64-layer schedule, the capacity fit and the Q4_0 MTP block.

   Each 9B retires a strict subset of the 27B's unknowns. The Ornith-1.5 35B-A3B does not fit: its smallest unmodified quant is 9780 MiB (lane 02).
9. **Parity ladder.**
   - The rungs are: codes and scales bit-exact; FWHT bit-exact; each op within NMSE 1e-7 of an FP64 numpy reference; layer states; logits (KL and top-1).
   - The ops are also checked against Prism with its float path forced.
   - **Prism's CPU path is not an FP32-activation reference**: it quantizes activations to Q8_0.
   - The Strix machine generates every fixture and is never used as a performance proxy.

---

## 1. Machine constants and the roofline

| Item | Value | Tag |
|---|---|---|
| Base console GPU (CUH-1000/1100/1200) | GCN 1.1 (gfx7; LLVM `bonaire` = gfx704). 18 CUs x 64 lanes x 0.8 GHz = **921.6 G lane-instructions/s**. One CU issues one wave64 VALU instruction per cycle across its 4 SIMDs. | SOURCE (lanes 01, 05). The loader programs 800 MHz and 18 CUs (lane 07). |
| Slim (Belize, the borrowed first test machine) | Its boot log reports `active_cu_number 16`. If that holds under load, ALU and LDS are about 11% lower. | MEASURED log (lane 06). UNKNOWN under load until gate G3. |
| DRAM | 176 GB/s peak, GDDR5 | SOURCE |
| Achieved matrix-kernel rate, Garlic under Orbis | Base: about **113 GB/s** (36.2 ms for 4.069 GB). Pro: 122-155 GB/s. | INFERRED / MEASURED (lane 01) |
| Linux route | Pro: USWC GTT reads **167-176 GB/s**, VRAM carveout 161-164, snooped GTT 18. Base CUH-1001A: VRAM copy 127.3-129.8 GB/s. | MEASURED (part 10, citing S `docs/FINDINGS.md#L207-L217`; lane 06) |
| LDS | 32 banks. Per-work-group allocation limit 32 KiB. Physical size per CU (64 KiB expected on GCN) is UNKNOWN. A conflict-free wave64 `ds_read_b32` takes 2 cycles. | SOURCE (ISA) / UNKNOWN until gate G6 |
| Missing ISA | No DP4A, SDWA, DPP or `v_perm`. Present: `v_cvt_f32_ubyte0-3`, `v_mul_u32_u24`, `v_mad_i32_i24`, `v_bfe_u32`. | SOURCE (lane 05) |
| Balance point | 921.6 / 176 = **5.24 VALU per byte** at peak; 8.16 at 113 GB/s | INFERRED |

**VALU budget per weight before a kernel becomes ALU-bound.** The budget is 921.6 G / (bandwidth / bytes per weight). The table compares that budget with what each kernel costs.

| Weight format | Bytes per weight | Budget at 176 / 113 GB/s | Kernel cost, VALU per weight at N=1 | Class |
|---|---|---|---|---|
| Garlic Q4/Q3 mix (4.069 GB / 7.94 G) | 0.512 | 2.68 / 4.18 | q4s **1.625**, q3s 1.875 (int8 SWAR); q4i 2.59, q3i 3.38 (FP32) (SOURCE-compiled, lane 01) | Bandwidth-bound with headroom |
| Q4_K (Ornith; 4.5 bits) | 0.5625 | 2.95 / 4.59 | Maple `mv_q4ki` **4.33** as written; about 3.4 with the x-sum hoist; about 2.6-2.8 decoded q4i-style (SOURCE-compiled, mine; section 4.7) | Co-bound as written; bandwidth-bound after the fix |
| Q6_K (Ornith head and some tensors; 6.5625 bits) | 0.8203 | 4.30 / 6.69 | No kernel in Garlic. About 3-3.5 is expected (INFERRED). | Bandwidth-bound |
| Q8_0 (9B MTP) / Q4_0 (27B MTP) | 1.0625 / 0.5625 | 5.56 / 8.67; 2.95 / 4.59 | New and simple: about 2 / about 2.6 (INFERRED) | Bandwidth-bound |
| **PTQ1_0** (Bonsai) | 0.21875 | **1.14 / 1.78** | (a) **3.11**, (a') **2.71**, (s) **2.60**, (b) **0.72 VALU + 0.203 LDS reads** (SOURCE-compiled, mine) | **ALU-bound (a, a', s); LDS/DRAM co-bound (b)** |

---

## 2. Why Garlic's 9B is as fast as it is: bandwidth share against issue share

These figures come from lane 01 (01 sections 0, 5, 7 and 8), with my reading of them.

- **Bytes.** About 4.07 GB of weights per token. Garlic quantizes Qwen3.5-9B itself: an uncalibrated RTN Q3/Q4 (lane 02). The FFN gate/up matrices take about 12.7 ms, FFN down 7.3 ms and lm_head 5.8 ms (INFERRED, lane 01 section 0).
- **Issue.** 13.71 G lane-instructions per token at N=1 is 14.9 ms of issue at base peak (SOURCE-compiled count x shapes; lane 01). That is **41% of matrix time and 31% of the step**.
- **Bandwidth.** The base console's matrix time is about 36.2 ms, which is the Pro's 29.2 ms scaled by 176/218 (INFERRED, lane 01 section 5). That is about 113 GB/s, **64% of peak**, and about 76% of the step.
- **Residual.** About 11 ms (23%) goes to roughly 370 single- or low-workgroup dispatches out of 501 per token: norms, DeltaNet with only 32 workgroups, attention and the sampler. Each costs about 26 us including the drain (INFERRED, lane 01). The fixed per-dispatch cost is small: 0.012-0.013 ms for 4 dispatches in 2 submissions (MEASURED, lane 01).
- **Overlap is imperfect.** The base console's own MTP logs give a slope of **7.0 ms per extra verify row**, against 5.5 ms predicted from ALU issue at 100% efficiency (MEASURED, two prompts, low confidence; lane 01 section 5).
  - Extra VALU therefore shows up in wall time almost one for one, even while the kernels are nominally memory-bound.
  - I model this as `T = max(B, I) + k * min(B, I)` with **k in [0, 0.5]** (INFERRED). The kernel lab (gate G6) measures k.
- **Pro scaling confirms the class.** Pro matrix time at N=1/3/4 is 29.2/32.4/33.7 ms: nearly flat in N. ALU use is 22% at N=1 and 42% at N=4 (SOURCE-compiled x MEASURED per-shape timings, lane 01). The kernels are bandwidth-bound, and ALU comes within 1.5x of binding at N >= 3.
- **MTP pays because verify rows are nearly free.** Cycle GPU time is 51.7 ms (K=1) and 56.1 ms (K=2), against the 47.6 ms reported single-token pass, while delivering 1.87 or 2.49 tokens. That is **35.0 and 42.8 tok/s**, or 1.7-2.0x over 21 (MEASURED logs, issue 11; lane 01 section 8).
  - Verify uses **replay-commit**: `delta_rows_v` runs with `store=0` during verify, then `conv_commit` and `delta_rows_v(..., cnt, 1u)` run over the kept tokens. No state snapshot planes exist. The replay buffers are (KMAX+1) x ld x 4 B per layer (SOURCE, G [`chat/engine_spec.inc#L379-L475`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L379-L475); [`shaders/spec.h#L12`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L12): "the verification does not store the states").
  - Verify attention runs **per row** (`for r<n dispatch k_attn_tq`, same file). That is cheap with TQ KV and expensive with FP16 KV at 16K (section 6).
- **The base N=1 rate is itself UNKNOWN.** The 47.6 ms V-pass averages 2.24 rows. The maintainer reports 21 tok/s. Extrapolating the 7 ms slope back to one row gives about 39 ms, or 26 tok/s. So the honest base figure is **21-26 tok/s at short context** until an MTP-off log exists. Gate G5 produces one.

**In one line:** Garlic is fast because it pairs a small, cheap-to-decode weight format with an integer trick that keeps VALU per weight (1.6) well under the bandwidth budget (2.7), and an own-PM4 submission path that makes 500 dispatches per token affordable.

## 3. What that predicts

**For Bonsai (INFERRED from sections 1 and 2):**

1. **The arithmetic port is ALU-bound.**
   - The 27B has 25.6 G ternary weights per token (lane 04). Kernel (a') at 2.71 VALU per weight needs 69.4 G lane-instructions, which is **75 ms of issue**. That is 1.6x its 47.5 ms DRAM time at 120 GB/s.
   - The 9B: 7.93 G weights x 2.71 is 23.3 ms of issue, against 14.7 ms of DRAM.
2. **"Fewer bytes, same speed" is the default outcome for the 9B** unless the decode itself changes. Fixing it means a table, not cleverer arithmetic. The floor is about 1 FMA per weight plus shared decode work, and the budget is 1.14.
3. **MTP's free lunch shrinks.** Verify rows add VALU on (a') and LDS on (b). Neither resource is idle at N=1. Expect 1.15-1.3x, not 1.7-2.0x.
4. **Prefill is ALU-bound in every mode**, and its ceiling is the FP32 FMA rate: 27B at 51.24 GFLOP per token / 1.843 TFLOP/s = **36 tok/s** absolute.
5. **The residual roughly doubles on the 27B.** It has 64 layers against 32, and adds signs, FWHT and ratio-6 attention. The residual becomes a first-order cost: 18-25 ms unfused against 45-55 ms of matrices.

**For Ornith-1.5-9B (INFERRED).** Its config, tensor names and tokenizer are identical to Qwen3.5-9B (SOURCE, lane 02).

- With Q4_K at 0.5625 and Q6_K at 0.82 B per weight, it is a Garlic-class bandwidth-bound model that reads 24% more bytes per token (5.046 GB).
- Its MTP head is in the official file: blk.32, 144 MiB (lane 02). MTP behaves Garlic-like, minus a heavier Q6_K draft head.
- The only new kernels are Q4_K (decoded in FP32) and Q6_K. The FP32 activation path costs nothing extra here, because Q4_K FP32 decode stays under budget after the fix in section 4.7.

## 4. PTQ1_0 decode kernel choice on GCN 1.1

### 4.1 Codec facts that shape the kernel (SOURCE, lane 04; P `ggml-common.h`)

- **Block layout.** 28 B per 128 weights: 24 `qs` bytes, then 2 `qh` bytes, then a trailing FP16 `d`.
- **Element order.** `qs[j<16]` level t maps to element 16t+j; `qs[16+j]` level t maps to 80+8t+j; `qh[h]` level t maps to 120+2t+h. The groups are strided, not five consecutive elements.
- **Trit extraction.** `trit_t = ((v * 3^t) & 0xFF) * 3 >> 8`, and the weight is `(trit - 1) * d`.
- **Hadamard rotation.** The 27B uses block 1024 with widths {5120, 6144, 17408}. The 9B uses block 4096 with widths {4096, 12288}. The signs fold exactly into the preceding norm weights, because multiplying by +-1 is exact.
- **V heads** are stored tiled (`h mod 16`). Garlic expects them grouped.
- **Data statistics.** Measured on real tensors via range reads: trits are 33.7/32.7/33.6% for -1/0/+1; byte entropy is 7.92 bits; the LDS bank-conflict factor is **3.15 passes** per half-wave (MEASURED on data, simulated banks; lane 05).

### 4.2 Candidates with compiled counts

All rows below are SOURCE-compiled by me with CC and Garlic's flags, counted per inner loop by `count2.py`.

| Design | What a lane does | Per 128 weights | **VALU per weight** | Other | Verdict |
|---|---|---|---|---|---|
| (a) arithmetic, pair-packed | Two 8-bit codes packed in 16-bit lanes of a dword; `v_mul_u32_u24` by 3^t; `cvt_ubyte1/3`; mask; FMA with FP32 activations from SGPRs | 398 VALU (128 `v_mac`, 64 `v_mul_u32_u24`, 128 `cvt`, 65 `and`), 63 VGPRs | **3.11** | none | 27B matrices alone: 86 ms (11.6 tok/s) |
| (a') telescoped | `c_n = byte1(P * 3^(n+1))` against `z_n = x_n - 3 x_(n+1)`, so masks disappear (14 `and` left) | 347 VALU | **2.71** | Caveat: cancellation error from \|z\| up to 4\|x\| and c up to 255, so it must pass rung 3 | 27B: 75 ms (13.3); 9B: 23.3 ms. **First-light kernel, hybrid partner, batched path** |
| (s) int8 SWAR ternary, two rows per lane, Garlic-style | int8 activations per 32, `v_mad_i32_i24` on pairs | 666 VALU per 256 weights | **2.60** | Needs int8 activations (owner choice) | No gain at N=1. Gains about 1.4-1.6x per weight-token only when batched |
| (b) **LUT of partial sums** | Per token and 5-activation group, a table of 256 (3^5 used) partial sums in LDS; each published byte is one LDS lookup plus an add | 92 VALU + 26 `ds_read` + 7 VMEM, 26,624 B LDS, 85 VGPRs | **0.72** | **0.203 LDS reads per weight** | **Main N=1 kernel** |
| (c) bit-plane repack (PQ2_0 style, 2 bits per trit) | Exact repack, cheap 2-bit decode | n/a | about 2.3 (FP32) or 0.9 (int8) (INFERRED) | 27B: **7.25 GB, does not fit**; 9B: about 2.1 GB, 19% more bytes | Not the default. A 9B-only option at best |
| (d) Maple-style trit-decode table (the TQ1_0 donor) | Activation-independent table `lo[byte]` = 4 trits + 1 as bytes and `hi[byte]` = the fifth; `cvt_ubyteN` plus `v_mac` per weight; x in SGPRs | Maple `mv_t1i` loop bodies: 97 VALU / 34 `v_mac` / 32 `cvt` / 9 LDS, scaling linearly with unroll | **about 2.4-3.0** | About 0.25-0.4 LDS reads per weight | Same class as (a'). Its LDS reads conflict like (b)'s. A donor for layout and method, not a better N=1 kernel |

Sources for (d): Maple `mv_t1i` at G [`shaders/maple.cl#L236-L250`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L236-L250) for the layout and method, and `#L317` for the kernel; the counts are mine.

**Cross-check (INFERRED).** Maple's profiler on the Pro shows 142-157 GB/s (MEASURED, lane 03).

- At 0.211 B per weight (TQ1_0) that is about 710 G weights/s. At about 2.85 VALU per weight it needs about 2.0 T lane-instructions/s, which is about 97% of the Pro's 2.10 T peak.
- So Maple on the Pro already runs at the ALU wall.
- On a base console, the same class of kernel delivers about 921.6/2.85 = 323 G weights/s, which is about **68 GB/s worth of ternary bytes, under 40% of peak**.
- Two independent sources (compiled counts and a Pro measurement) agree: arithmetic ternary decode is ALU-bound on base GCN.

### 4.3 The LUT cost model, completed (INFERRED)

- **LDS read cost.** One wave64 `ds_read_b32` with 3.15 conflict passes takes about 2 x 3.15 = **6.3 CU cycles**. The CU issues one wave VALU instruction per cycle, so one LDS read equals about 6.3 VALU slots. The LDS rate is 18 x 32 x 0.8 G / 3.15 = **146 G lookups/s**.
- **Table build.** `tb_mv` builds 26 tables x 256 entries per K-block, which is 6,656 entries. Spread over R rows per work-group (WG), that adds about 6,656/(128R) VALU and the same number of conflict-free LDS writes (2 cycles each) per weight. The kernel as I wrote it rebuilds with 5 FMAs per entry. An incremental build needs one add per entry.
- **Split-K traffic.** As compiled, `tb_mv` uses one WG per K-block and writes one FP32 partial per (row, K-block): 4 B written and 4 B read back per 28 B of weights, **+29% DRAM traffic**.
  - **Fix:** each WG walks a K-range of k >= 8 blocks (1024 columns) and rebuilds the table for each block, accumulating in registers. The partials then cost <= 3.6%.
  - A WG of R = 512 rows (2 rows per lane) brings the table build to 0.10 VALU + 0.10 writes per weight.
  - Occupancy then needs rows/512 x K-ranges >= 36 WGs for 2 WGs per CU. The 27B FFN down (5120 rows, K = 17408) needs split-K by about 4. Gate/up and the head are fine.
- **Per weight at R = 512:**
  - LDS: 0.203 x 6.3 + 0.10 x 2 = **1.48 cycles per wave-weight**.
  - VALU: 0.72 + 0.10 = **0.82**.
- **27B:** 25.6 G / 64 = 0.40 G wave-weights.
  - LDS: 0.40 G x 1.48 / (18 x 0.8 G) = **41 ms**.
  - VALU: 0.40 G x 0.82 / 14.4 G = 23 ms.
  - DRAM: 5.705 GB at 120 GB/s = **47.5 ms**; 42.3 ms at 135 GB/s.
  - **LDS and DRAM are co-bound**, with VALU half idle.
- **Occupancy.** 26,624 B of LDS per WG allows 2 WGs per CU only if the CU has 64 KiB (UNKNOWN, gate G6). 85 VGPRs allow 2 waves per SIMD, so 8 waves per CU. Latency hiding is plausible but unmeasured.

### 4.4 Hybrid (the decision)

Send a fraction f of rows (whole 64-row tiles) to (a'), which uses no LDS because its x values sit in SGPRs, and the rest to (b).

- **N=1, 27B.** LDS takes (1-f) x 41 ms. VALU takes f x 75 + (1-f) x 23 ms. These balance at **f of about 0.2-0.25, giving about 33 ms**. That is below the 42-50 ms DRAM time, so decode becomes bandwidth-bound again (INFERRED).
- **N=1, 9B.** The same ratios give about 10 ms of compute against 13-15.6 ms of DRAM.
- **N=2 verify.** (b) needs one table set per token, so LDS doubles. In the 27B, (a') batched costs (1.6+N) per weight: 3.6 VALU for both tokens, about 100 ms. The balance becomes 82(1-f) = 45.6 + 54.4f, so f is about 0.27, giving **about 60 ms** against 47.5 ms at N=1. That is the arithmetic behind the small MTP gain.
- **Layout.** One exact permutation of the published bytes serves both kernels: tiles of 64 rows, and per tile and 128-weight block, 7 runs of 64 dwords (lane = row). Dword k < 6 holds `qs[4k..4k+3]`, and dword 6 holds `qh[0] | qh[1] << 8 | d << 16` (`$SP/tern.cl` L2-L4).
  - It is lossless and invertible. Gate G7 proves a byte-for-byte round trip on every tensor.
  - Each wave load fetches 256 contiguous bytes, which is Garlic and Maple's tile-interleave idea.
- **Rejected:**
  - (c), which does not fit for the 27B and costs bytes.
  - Requantization, which is forbidden.
  - A full F16 or F32 expansion of any matrix, which is forbidden and does not fit.

### 4.5 Batched N > 1 (prefill and verify)

- **Activations must not live in SGPRs.** My `ta2_mv2/4/8` variants made the compiler shuttle activations through `v_readlane`/`v_writelane` (335/1311/4609 instructions), and `mv8` spilled to scratch (SOURCE-compiled). Garlic's exporter rejects scratch spills (contract doc). Batched kernels must stage x in LDS and read it at uniform addresses (a broadcast, so no bank conflicts), or `s_load` one dword group at a time.
- **Cost model per weight-token:**
  - FP32 (a'): (1.6 + N)/N, which is 1.2 at N=8.
  - int8 SWAR: (2.1 + 0.5N)/N, which is 0.76 at N=8.
  - (b) does not batch beyond N=1 inside the 32 KiB WG limit, because it needs one table set per token.

### 4.6 Activation precision

- **Not a gate for ternary at N=1.** (s) at 2.60 against (a') at 2.71 makes no difference, and the main kernel (b) is FP32 anyway.
- **It matters about 1.4-1.6x for batched prefill and verify**, and for Ornith's Q4_K/Q6_K verify.
- **What the reference implementations do (SOURCE, P):**
  - CPU PTQ1_0 uses `.vec_dot = ggml_vec_dot_ptq1_0_q8_0, .vec_dot_type = GGML_TYPE_Q8_0` ([`ggml-cpu.c#L253-L256`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/ggml-cpu.c#L253-L256); generic at [`quants.c#L339`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/quants.c#L339)). Activations are int8 per 32.
  - CUDA uses `vec_dot_ptq1_0_q8_1` ([`mmvq.cu#L50`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cuda/mmvq.cu#L50)). Activations are int8.
  - Vulkan takes the q8_1 integer-dot pipeline only when packed int8 dot is accelerated. `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` forces the float path (`ggml-vulkan.cpp#L4159`, `#L4357`, `#L3010`).
  - Metal uses `kernel_mul_mv_ptq1_0_f32_impl`, with float activations (`mul_mv.metal#L1030`).
  - MLX runs FP16.
- **So 8-bit activations are what two of Prism's own reference paths already do.** It stays an **owner choice**. The default is FP32 activations on Bonsai and Ornith. The Garlic control keeps its shipped int8 SWAR path.

### 4.7 Ornith kernels and the MTP-block kernels

- **Q4_K: adapt Maple's `mv_q4ki`** (G [`shaders/maple.cl#L441-L492`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L441-L492)).
  - Its compiled loop costs 1109 VALU per 256-weight super-block, **4.33 VALU per weight** (SOURCE-compiled, mine): 272 `cvt_f32_ubyte0`, 256 `v_mac`, **248 `v_add`** and 204 `v_bfe`.
  - The 248 adds are the per-lane `x0s/x1s` sums. They are identical for every lane and every row.
  - Hoist them to one per-group pass in LDS. That gives about 3.4, and a q4i-style nibble decode gives about 2.6-2.8.
  - The kernel is also fixed at `xl[2048]`, so it needs widening to 4096 or 12288 columns.
- **Q6_K: new** (no Garlic kernel). It is under budget at any sane decode.
- **27B MTP block:** Q4_0, 227.9 MiB, unfolded, using the trunk head (lane 04). It needs a new, simple Q4_0 decode kernel. Garlic's own Q4 kernels read its own RTN format.
- **9B MTP:** Q8_0, 246.6 MiB, published only inside the PQ2_0-MTP file (lane 04). It needs a new, simple Q8_0 decode kernel.

## 5. Op-by-op map: Garlic to Bonsai (Ornith noted)

**Classes.** Reuse means the computation is unchanged once the Linux host supplies the dispatch ABI. Adapt means the same algorithm with new shapes, layout or numerics. New means it does not exist in Garlic.

**References.** P-CPU is Prism CPU at P. P-VKf is Prism Vulkan with `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1`. NP64 is a numpy FP64 reference run from bit-exact decoded weights. MLX is the published MLX runtime.

**Default parity check.** Without other stated tolerance, NMSE <= 1e-7, which is Prism's own op-test default (SOURCE, P [`tests/test-backend-ops.cpp#L1237-L1239`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/tests/test-backend-ops.cpp#L1237-L1239)). Prism's test file already contains PTQ1_0 matmul cases (L6470, L6567, L6654) to reuse as shapes.

| # | Op | Garlic donor | Bonsai class | Reference | Parity check | Ornith |
|---|---|---|---|---|---|---|
| 1 | Token embedding gather | Row cache (Maple caches rows in RAM) | **New** PTQ1_0 row decode + inverse transform D(Hx); **adapt** the row cache (1120 B per row on the 27B; streaming saves 265 MiB) | P-CPU `get_rows` + inverse FWHT; MLX | Decoded row bit-exact against NP64; after the inverse FWHT, NMSE | Q4_K/Q6_K row decode: adapt |
| 2 | RMSNorm (pre-mixer, pre-FFN, final) | `common.h rmsnorm` | **Reuse.** The GGUF norms are already 1+w, so do not fold them again. Fold the Hadamard signs into the weights. | P-CPU `rms_norm` | NMSE, and the signs bit-exact | Reuse |
| 3 | Forward signed FWHT on the PTQ inputs | none | **New**: blocks 1024 (27B) / 4096 (9B), normalized, one shared rotation per input identity | P-CPU `ggml_compute_forward_fwht_impl` ([`ops.cpp#L12816`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/ops.cpp#L12816)); P-VK `fwht.comp` | **Bit-exact** with the same butterfly order; otherwise a stated ulp bound | n/a |
| 4 | DeltaNet QKV and Z projections | Q3/Q4 SWAR matvec | **New** PTQ1_0 kernel family, (b) + (a') | NP64; P-VKf | NMSE at the real shapes (27B 5120 to 10240 and 6144) | Q4_K/Q6_K: adapt |
| 5 | DeltaNet alpha/beta (F32, 5120 to 48) | Garlic packs these into `w_in`; Parakeet `mm_f32t` has zero tiles at 48 rows | **Adapt**: a 48-row guard; consumes the **unrotated** normed input | P-CPU `mul_mat` F32 | NMSE | Garlic graph as-is |
| 6 | Causal conv1d (4 taps) + SiLU | `qwen35.cl conv_silu`, `prefill.h conv_silu_rows` | **Adapt** the layout: 10240 channels and the tiled-to-grouped V order applied once | P-CPU `ssm_conv` | NMSE, plus the history after T steps | Reuse (import the V order) |
| 7 | L2 norm of Q/K | `rsq(sum + 1e-6)` inside `delta_step` | **Adapt** to `1/max(sqrt(sum), eps)` (contract doc) | P `l2_norm.comp` | Near-zero-norm fixture | Same fix |
| 8 | Gated delta-rule update | `delta_step`, `delta_rows`, `delta_rows_v` | **Reuse** the register-resident state organisation; **adapt** the heads (27B: 16 K / 48 V) | P-CPU gated DeltaNet op | State NMSE per step; drift over 16K steps non-growing | Reuse |
| 9 | Gated RMSNorm x SiLU(z) | `mul_sigmoid` / `silu_mul` | Reuse | P-CPU | NMSE | Reuse |
| 10 | DeltaNet out projection (6144 to 5120) + FWHT on its input | Q4 matvec | **New** (PTQ1_0) + **new** FWHT, 6 blocks of 1024 | NP64 / P-VKf | NMSE | Q4_K/Q6_K |
| 11 | Attention Q\|gate (interleaved per head), K, V projections | Garlic expects q\|k\|v\|gate | **New** kernel + **adapt** the views (de-interleave) | NP64 / P-VKf | NMSE plus a per-head view check | Reuse |
| 12 | Q/K head norm + partial RoPE (64 of 256 dims) + cache write | `attn.h qk_rope_cache` | **Adapt**: FP16 K and V; remove TQ and `V_INT8`; >= 16K storage | P-CPU `rope` | NMSE, and the cached bits match | Same adaptation (FP16 KV) |
| 13 | Attention (blocked online softmax, merge) | `attn.h attn_part/attn_combine`, 4 waves, gq <= 4 | **27B: substantial adapt**. GQA ratio 6 (24 Q / 4 KV) must keep **all 6 heads per KV read**; two 3-head passes would add +1.07 GB at 16K, about 9 ms. **9B: ratio 4, reuse** with FP16 KV | P-CPU `flash_attn_ext` | NMSE at 1, 4K and 16K positions, with all 6 heads written | Reuse + FP16 |
| 14 | Output gate sigmoid(g) x attn | `mul_sigmoid` | Reuse | P-CPU | NMSE | Reuse |
| 15 | Attention o_proj (6144 to 5120) + FWHT | Q4 matvec | **New** | NP64 / P-VKf | NMSE | Q4_K/Q6_K |
| 16 | Residual add | `add` | Reuse; **fuse** into the matvec epilogue | P-CPU | bit-exact | Reuse |
| 17 | FFN gate/up (5120 to 17408 x2) + SiLU x mul | Q4 SWAR, `silu_mul` | **New** kernel; reuse the activation function | NP64 / P-VKf | NMSE | Q4_K/Q6_K |
| 18 | FFN down (17408 to 5120) + FWHT (17 blocks) | Q4 SWAR | **New**; split-K by about 4 | NP64 / P-VKf | NMSE | Q4_K/Q6_K |
| 19 | LM head (vocab 248,320) | Q4 head + two-stage sampler | **New** PTQ1_0 kernel. Never expand it to F16 (that would be 2425 MiB). | NP64 | Top-k ids identical; logits NMSE | Q6_K head kernel (new) |
| 20 | Sampling | `sample_part/sample_fin` | Reuse | P-CPU sampler (greedy) | Greedy ids identical | Reuse |
| 21 | MTP draft block + verify | `spec.h`, `engine_spec.inc` replay-commit | **Adapt**: the 27B block is Q4_0 with the trunk head; the 9B is Q8_0 (source file is an owner choice); **reuse** replay-commit. (Lane 04's op-map row 21, "prompt-state machinery", is wrong.) | P-CPU MTP; acceptance from Prism runs | Drafted ids equal under greedy; committed state equal to the sequential state (bit-exact replay) | Own blk.32: adapt |
| 22 | KV and state ownership, snapshots, 64-layer schedule | `engine.c` 32-bit `full_mask`, `engine_state_copy` (50.25 MiB) | **Adapt**: the 64-layer mask; one state plane of 149.6 MiB; no KV lending | P server checkpoints | Restore yields bit-identical next logits | Reuse |

## 6. Decode brackets at 16K (INFERRED; method and arithmetic)

**Model.** step = T_matrix + T_attn + T_state + T_resid.

- T_matrix = max(B, I/eta_I) + k x min(B, I/eta_I).
  - B = matrix bytes / route bandwidth, with the route at 113-135 GB/s.
  - I = compiled VALU per weight x weights / 921.6 G. I take the LDS-equivalent where it binds.
  - eta_I (issue efficiency) = 0.75-0.9.
  - k = 0-0.5 (section 2).
- T_attn: FP16 KV is 32,768 B per position on the 9B models and 65,536 B on the 27B. At 16K that is 0.537 GB and 1.074 GB, read at 100-120 GB/s, plus compute.
- T_state: the DeltaNet state read plus write. 9B: about 105 MB per step. 27B: 313.8 MB.
- T_resid: from Garlic's measured 11 ms. It scales with layers and dispatches, and drops after fusion.

| Model | Bytes per step (matrices) | First light: T_matrix | After main work: T_matrix | T_attn @16K | T_state | T_resid unfused / fused | Step (first / after) | tok/s (first / after) |
|---|---|---|---|---|---|---|---|---|
| Bonsai 27B | 5.705 GB | (a'): I = 75 ms, giving 83-119 ms | Hybrid: compute about 33 ms, B = 42-50.5 ms, giving 42-67 ms | 10-14 | 4-7 | 18-25 / 8-15 | 115-165 / 64-103 ms | **6-9 / 10-15** |
| Ternary-Bonsai-2-9B | 1.764 GB | (a'): I = 23.3 ms, giving 26-37 ms | Hybrid: compute about 10 ms, B = 13-15.6 ms, giving 13-20.6 ms | 5-6 | 1.5-2.5 | 12-14 / 7-11 | 44.5-59.5 / 26.5-40 ms | **17-22 / 25-37** |
| Garlic 9B (RTN control) | 4.069 GB | As shipped: N=1 step 39-47.6 ms (section 2), at 16K with TQ KV +1-2 ms, times a platform factor of 0.85-1.0 | FP16 KV adds +3.3 ms net of TQ; fusion takes off 2-4 ms | (incl.) | (incl.) | (incl.) | 40-58 / 42-58 ms | **17-25 / 17-24** |
| Ornith-1.5-9B Q4_K_M | 5.046 GB | Maple-class Q4_K at 4.33 + naive Q6_K: I = 36 ms; B = 37.4-44.7 ms; giving 42-66 ms | Hoisted Q4_K at about 2.7: I = 24 ms; giving 37.4-56.7 ms | 5-6 | 1.5-2.5 | 11-14 / 8-11 | 60-88 / 52-76 ms | **11-16 / 13-19** |

**With MTP (INFERRED).**

- **27B, K=1.**
  - Verify matrices take 60-66 ms (section 4.4), with k widening the range.
  - Batched-query attention takes 12-13 ms; the per-row version would be 24 ms.
  - The two-row replay-commit state work takes 6-9 ms.
  - The residual grows 1.2x, to 10-18 ms.
  - Each draft reads 517 MB (MTP block plus trunk head), 5-7 ms.
  - The cycle is **93-125 ms** for 1 + alpha tokens. With alpha = 0.5-0.65 (BC-250 measured 61.2%, lane 04), that is **12-17 tok/s**: a 1.15-1.3x gain.
  - Memory: 228 MiB block + 64 MiB of draft KV at 16K + about 13 MiB of replay buffers, about **305 MiB**. Part 10 puts the 27B at 16K with a 450-715 MiB margin.
- **Ternary-Bonsai-2-9B, K=1.**
  - Verify matrices take 16.8-25 ms; attention 5.5-6.5; state 2-3; residual 9-13; draft 5-6. The cycle is 38.5-53.5 ms.
  - With alpha = 0.5-0.87, that is **28-48 tok/s**.
  - **The MTP source is an owner choice.** Options:
    - The published PQ2_0-MTP file used whole. It is a different, 2-bit published quant, so it needs a PQ2_0 trunk kernel.
    - A **recomposition**: the PTQ1_0 trunk plus the Q8_0 MTP tensors copied byte-identical from the PQ2_0-MTP file. Nothing is requantized, but the head was paired with a different trunk, so acceptance must be measured.
    - Prompt-lookup drafting, which changes no model.
- **Garlic 9B.** The short-context logs give 35.0 and 42.8 tok/s.
  - At 16K with FP16 KV, per-row verify attention re-reads 0.537 GB per row: +3.3 ms net per row, over 2.24-2.8 rows. That gives 59-65 ms cycles and **28-38 tok/s**.
  - Batched-query attention reads the KV once, giving 55-59 ms and **up to 42 tok/s**.
- **Ornith.**
  - K=1: verify N=2 costs I = 31 ms against B = 37-45, giving a T_matrix of 37-63 ms. Add 5.5-6.5 attention, 2-3 state, 9-13 residual and 4-9 for a draft through the Q6_K head (796 MiB). The cycle is 58-94 ms for 1.6-1.87 tokens.
  - K=2: cycles of 74-109 ms for 2.2-2.5 tokens.
  - That gives **20-32 tok/s**. Acceptance must be re-measured, because Ornith is not the Qwen3.5 checkpoint Garlic measured.

**Other published Ornith quants scale with bytes.** Q5_K_M (6246 MiB at 16K) and Q6_K (6991 MiB) both fit (lane 02). Bandwidth-bound decode scales about 1/bytes: about 12-17 and 11-15 tok/s after main work (INFERRED).

## 7. Prefill (INFERRED unless tagged)

**Cold prefill rates (tok/s).**

| Model | First light | Mature, FP32 activations (a' N=8 at about 70% of the formula) | int8 activations (owner choice) | Cold 16K prompt, mature |
|---|---|---|---|---|
| Bonsai 27B | 10-14: (a') N=4 at about 50% gives 25.6 G x 1.4 / 921.6 G = 39 ms ideal, 25.7 tok/s | **17-22**: 25.6 x 1.2 is 33 ms ideal, 30 tok/s, minus attention and other ops | **28-33**: 0.76 per weight-token | **12.4-16 min**; first light 19.5-27 min |
| Ternary-Bonsai-2-9B | 35-45 | **55-70** (97 ideal) | 90-105 | 3.9-5.0 min |
| Garlic 9B (control, int8 SWAR as shipped) | 75-90 short; 65-85 at 16K FP16 | same | same | 3.2-4.2 min |
| Ornith-1.5-9B | 14-22: N=1-class kernels, about 1.3x decode | **55-75** (Q4_K FP32 batched; the head is skipped except on the last token) | 75-90 (a Q8_K-style path, which is what llama.cpp's CPU K-quant path does) | 3.6-5.0 min |

Notes on the table:

- **Ceilings at the FP32 FMA rate:** 27B 36 tok/s; 9B 116 tok/s.
- **Garlic's base prefill is UNKNOWN.** The Pro measures 117.1 tok/s (MEASURED, lane 01). The base ceilings are 125 (ALU) and 111 (bandwidth).

**Exact prefix reuse.** It is bit-exact and the default.

- KV is append-only, so a continuing conversation re-prefills only its new suffix.
- Snapshots are a state plane of 149.6 MiB (27B) or 50.3 MiB (9B), copied in about 1.3 ms or 0.4 ms. They are taken at the end of the system prompt and at the end of the last turn, which is exactly Garlic Server's prompt-cache policy (SOURCE, G commit `a930e58` message).
- A 512-token suffix costs **23-30 s on the 27B** and 7-9 s on a 9B.
- Restoring a *different* conversation needs its KV back as well: 1.07 GB on the 27B. The source is disk or Strix.

**Strix-side prefill handoff.** Owner choice, giving tolerance parity.

- **What Strix sends:** after prefilling 16,383 tokens, it exports the FP16 KV and FP32 state.
  - 27B: 65,536 B x 16,383 + 149.6 MiB = **1.23 GB**, which is 10.5-11.2 s on GbE at 110-117 MB/s.
  - 9B models: 0.59 GB, about 5.3 s.
- **What the console does:** it imports the state, then computes the last token itself.
  - Its logits against Strix's logits for that token are a free tolerance check on every handoff.
- **Rates.** Strix's prefill rate is UNKNOWN. INFERRED: for the 27B, 150-400 tok/s, from 51.24 GFLOP per token at 15-35% of the gfx1151's FP16 peak. That gives an effective 16K-prompt rate of about **135-315 tok/s on the 27B**, 8-20x the console's own. For a 9B, about 430-1000 tok/s.
- **Lane 06's GbE figure** of about 11-13 s agrees (TEXT-THROUGHPUT.md).

## 8. The diagnostic: Ternary-Bonsai-2-9B on Garlic's graph

The two models have the same 7.94 G weights per token and identical shapes. Garlic's model reads 4.069 GB per token; Bonsai's reads 1.764 GB. The residual is identical apart from the FWHT and sign dispatches. Run Bonsai's matrices through (a'), (b) and the hybrid, and Garlic's through q4s/q3s, **on identical shapes at N = 1, 2, 3, 4**, inside one Linux host, with per-dispatch timestamps.

| Hypothesis | Predicted 9B Bonsai matrix time, N=1 | Predicted time ratio, Bonsai (a') / Garlic q4s | dT/dN (N = 1 to 4) |
|---|---|---|---|
| Bandwidth-bound | 1.764 GB / 113 = **15.6 ms**, about 35 tok/s at short context | 0.43 (byte ratio) | Flat: Garlic on the Pro goes 29.2 to 33.7 ms (+15%) |
| ALU-bound | 23.3 ms / eta: **27-33 ms**, about 23 tok/s, which is Garlic parity | 1.67 x eta ratio (VALU ratio 2.71/1.625) | Steep: (a') costs (1.6+N), so x2.15 from N=1 to N=4 |
| Co-bound | In between. The measured position gives k directly | | |

- **What it settles.**
  - Whether the platform, the route and the kernels behave as modelled.
  - The value of k.
  - The real LDS conflict cost of (b) on silicon. The 3.15 figure is from data simulated against banks.
  - Whether the hybrid's f lands at 0.2-0.25.
- **Why it is the cheapest experiment.** It needs only the codec and the matrix kernels, not FWHT parity or a full model. The matrices can run on synthetic inputs with real weight bytes.
- **Supporting evidence (MEASURED, lane 03; Scottcjn, Pro, Linux Vulkan).** Bonsai-9B decodes at 14.2 tok/s as PQ2_0 against 10.8 as PTQ1_0, so the larger file decodes faster. CPU: 1.8 and 2.8.
- **Same class of evidence from Prism's CUDA path.** The PTQ1_0 mat-vec loses to the tile path at 5+ columns on Ada, because "the PT kernel's per-column arithmetic does not depend on the column count" (SOURCE, P [`mmvq.cu#L333-L343`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cuda/mmvq.cu#L333-L343)). Ternary decode arithmetic is a first-order cost even on hardware with far more bandwidth per CU.

## 9. All-in optimisations (choose these three)

1. **The PTQ1_0 LUT/hybrid kernel family on one exact repack.**
   - Mechanism: it moves decode from VALU (2.7 per weight) to LDS lookups (0.2 per weight) and balances the two with (a').
   - Evidence: section 4, compiled.
   - Payoff: the 27B goes from 6-9 to 10-15 tok/s; the 9B from 17-22 to 25-37.
   - Settled by gates G6 and G8: the measured matrix time is within 15% of B.
   - If LDS turns out to be 32 KiB per CU or conflicts cost more: reduce tables to half a K-block per WG (13 tables), raise f, and fall back to (a') at its 13.3 tok/s ceiling.
2. **Fusion of the small-kernel residual, guided by a per-dispatch profile.**
   - Mechanism: dispatches drain fully at each boundary (own PM4), so many tiny dispatches cost latency, not bandwidth.
   - Evidence: 11 ms of a 47.6 ms pass in about 370 dispatches (lane 01). The 27B has twice the layers.
   - Targets:
     - norm + sign + FWHT + table build in one kernel;
     - the residual add in matvec epilogues;
     - ratio-6 attention that reads each KV block once for all 6 heads;
     - batched-query verify attention;
     - DeltaNet with more than 32 workgroups.
   - Tools that already exist in G: Maple's `mp_mark` profiler and `mp_lab`/`mp_lab2`, which split each kernel's cost into loads only, math only, setup only, a 16-byte stream, and the cost of small kernels (G [`chat/engine_maple.inc#L294-L333`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_maple.inc#L294-L333)).
   - Payoff: 8-12 ms per token on the 27B, 3-5 ms on a 9B.
3. **Memory and state discipline that keeps 16K inside 8 GB and avoids prefill.**
   - Components:
     - FP16 KV, required by the owner's rules;
     - replay-commit MTP, which needs no state planes: a +305 MiB extra on the 27B against 149.6 MiB x K snapshot planes;
     - exact prefix-reuse snapshots;
     - embedding row streaming, which saves 265 MiB on the 27B;
     - no F16 head expansion, which saves 2425 MiB;
     - bounded workspaces (part 10: 60 MiB at 16K on the 27B).
   - Evidence: part 10 gives a 450-715 MiB margin at 16K.
   - Payoff: a fit with MTP, and a 512-token suffix in 23-30 s instead of a 12-16 min re-prefill.

## 10. Numerical-parity ladder and the Strix machine's role

| Rung | Unit | Reference | Pass | Failure means |
|---|---|---|---|---|
| R0 Identity | Artifact SHA-256 at the pinned revision; tensor table (851 tensors on the 27B), types and shapes | HF API + a local header parse | Exact | Wrong file. Stop. |
| R1 Codes and scales | Every PTQ1_0 block decoded to trits and FP16 `d` bits; the exact repack round trip | P-CPU dequantize at P; MLX codec transcode; independent numpy decoder | **0 mismatches** over all blocks; repack-then-unpack equals the original bytes | Codec or ordering misunderstood. Nothing downstream is meaningful. |
| R2 Transforms | Sign vectors, forward and inverse FWHT at blocks 1024 and 4096 | P-CPU `ops.cpp#L12816`; P-VK `fwht.comp` | **Bit-exact** with the same butterfly order (otherwise a declared ulp bound) | Basis mismatch; it would silently corrupt every projection |
| R3 Ops | Each row of section 5 at real shapes, random and real inputs | NP64 primary; P-VKf secondary (on Strix the int-dot path must be disabled, because Strix has it); P-CPU only for the int8 option | NMSE <= 1e-7, or a declared bound for `-ffast-math` builtins (`rsq`, `exp`) | A kernel bug, or (a')'s telescoped cancellation exceeding its error budget, in which case use (a) or (b) for that tensor |
| R4 Layer and state | One DeltaNet layer and one attention layer: outputs and state after T = 1, 64, 16K steps | NP64 driving the same token stream; P-CPU | NMSE per step; state error **not growing** with T | Recurrent drift, typically from the L2-norm epsilon or a head grouping applied twice |
| R5 Logits | Full model, teacher-forced, short prompts and 16K | NP64 (FP32 activations) and P-VKf; P-CPU shown as the reference-implementation spread | Top-1 agreement >= 99%; mean KL <= the P-CPU-vs-NP64 KL (our deviation no larger than Prism's own spread) | Accumulated error, or a missing op convention |
| R6 Behaviour | Greedy continuation, MTP acceptance, snapshot and restore, handoff import | Prism server / MLX | Greedy ids identical for N tokens; acceptance within noise of Prism's; restore gives bit-identical next logits | State ownership bug |

**Strix's role.**

- **What it does:**
  1. Generate the R0-R5 fixtures: NP64, P-CPU, P-VKf and the MLX codec. It is also the only place heavy references run.
  2. Run a **gfx1151 wave64 same-source lab**: compile the same OpenCL C in wave64 mode and run it for *correctness* before any console time (`STRIX-LAB.md`). shadPS4 is a probe only.
  3. Run a **"quantized-like-PS4" KL test**: the reference with the exact console choices (int8 activations, (a') versus (b) accumulation order). It measures the KL cost of each owner choice *before* the owner decides.
  4. Act as the handoff producer for section 7.
  5. Serve as the build host for every `nix build`, after checking `df -h /nix` for at least 25 GB free.
- **What it is not:** a performance proxy. Its LDS, cache, wave scheduler and memory are all different.

## 11. Making this a repeatable model-plugin process

This is lane 02's seven stages (02 section 7.4), with two performance stages added (marked +). Each stage produces a file that the next stage consumes.

1. **Pin**: artifact repository, revision, SHA-256; reference runtime SHAs.
2. **Graph descriptor**: the qwen35 family is one parameterised graph covering Qwen3.5-9B, Ornith-1.5-9B, Ternary-Bonsai-2-9B and Bonsai 2.5 27B. Parameters:
   - layer schedule;
   - head counts and GQA ratio;
   - widths;
   - transform blocks;
   - MTP block type.
3. **Convention table**:
   - whether the norm is already 1+w;
   - whether `ssm_a` is already -exp;
   - V tiled or grouped;
   - Q|gate interleave;
   - RoPE dims and theta;
   - L2 epsilon semantics;
   - where the Hadamard signs sit.
4. **+ Roofline class**: bytes per weight for each tensor type against the compiled VALU and LDS cost of each kernel in the library (the section 1 table). This decides the kernel, predicts the MTP value, and produces the bracket in section 6.
5. **Exact repack** with a round-trip proof (R1).
6. **Kernel set compile**: Bonaire, pinned clang and flags, resource metadata, no scratch spills. The `count2.py` per-loop count is attached as the cost record. The kernel library is keyed by quant type: Q3/Q4-RTN (control), Q4_K, Q6_K, Q4_0, Q8_0, PTQ1_0, F32, F16, and PQ2_0 if the owner picks it.
7. **Ledger gate**: 16K FP16 KV and FP32 state fit with margin (part 10's method).
8. **Verification vectors**: R2-R6 from Strix.
9. **+ Performance gate**: measured tok/s inside the predicted bracket. Outside it, run the Maple-style lab decomposition (loads only, math only, setup only, stream) to name the limiter. Then fix the model or the kernel, not the bracket.

**What generalises:** a new qwen35-family model adds only a descriptor, a convention table and a parity run. A new quant type adds one kernel plus its cost record. A new architecture adds ops to the graph.

## 12. Corrections and contradictions resolved

1. **Garlic VALU utilisation.**
   - Lane 01's compiled count is authoritative: 13.71 G lane-instructions per token, which is 31% of the step and 41% of matrix time.
   - Lanes 02 and 07's 23% used a 1.4 ops-per-weight hand count without overhead.
   - Lane 05's 40-43% assumed the FP32 path at 2.2-2.4.
2. **85 GB/s against 113 GB/s.**
   - 85 GB/s is the whole-step average (4.07 GB / 47.6 ms). 113 GB/s is the matrix-kernel rate.
   - Lane 05 and TEXT-THROUGHPUT applied 85 GB/s to matrix time.
   - This model uses 113-135 GB/s for matrices and counts the residual separately.
3. **27B weight count.** 25.6 G (lane 04), not 26.08 G. Lane 05 counted F32 tensors.
4. **27B MTP memory.** Lane 04's "does not fit with snapshot planes" assumed snapshots. Garlic's replay-commit needs none, so the extra is about 305 MiB, about 7184 MiB in all (6919 with the embedding streamed). Lane 04's op-map row 21 is wrong, as noted above.
5. **The "3.9 GiB Linux GPU ceiling"** is TTM's 50% default. `ttm.pages_limit` lifts it (part 10, SOURCE).
6. **Activation precision is not a gate at N=1 for ternary.**
   - (s) at 2.60 against (a') at 2.71.
   - This overrides lane 01 sequence item 4.
   - It is a 1.4-1.6x lever for batched prefill and verify only.
   - Prism's CPU and CUDA paths already quantize activations to 8 bits.
7. **Parity reference.** Prism CPU is not an FP32-activation reference. Use NP64, plus Prism Vulkan with `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` set on Strix.
8. **Garlic's base single-token rate** is not a measured 47.6 ms. That figure is a 2.24-row V-pass. The bracket is 21-26 tok/s (section 2).
9. **TEXT-THROUGHPUT's 14/11 tok/s working point for the 27B** falls inside this report's 10-15 band only with the LUT/hybrid kernel. With arithmetic decode the ceiling is 13.3 for the matrices alone, and realistic first light is 6-9.
10. **Lane 05's (b) ceiling** of LDS 28.0 against DRAM 28.9 left out the table build and the split-K partial traffic. With both included (section 4.3), the LDS time is 41 ms on the 27B. The split-K must walk K-ranges, or traffic rises 29%.
11. **The Linux route is not expected to be slower than Orbis for matrices.** Pro USWC GTT reads at 167-176 GB/s, above Garlic's 122-155 GB/s matrix rate on Orbis (part 10). For the base console this remains UNKNOWN until gate G2.

## 13. Boundary: take / adapt / leave

| Donor (pin) | Take | Adapt | Leave |
|---|---|---|---|
| **Garlic upstream** (leonardo-alegria, `e8263d9` per the contract doc) and the **Fanom2813 fork** (G `0dbdb78`: Maple, Garlic Server) | Generic primitives (`copy`, `add`, `rmsnorm`, `silu_mul`, `mul_sigmoid`); register-resident delta-rule organisation; `conv_silu`; blocked attention with merge; **replay-commit MTP**; tile-interleaved layout (lane = row, 256 B per wave load); the compiler flags and exporter (resource metadata, no spills); two-stage sampler; Maple's **`mp_mark` profiler and `mp_lab` decomposition**; Garlic Server's snapshot policy | Attention to ratio 6 and FP16 KV; L2-norm epsilon; 64-layer mask and state copy; Maple `mv_q4ki` (x-sum hoist, width) for Ornith; `mv_t1i` trit-table method as donor for (d) and the layout | Orbis host and UI; TQ KV and `V_INT8` (they break the FP16-KV rule); KV lending and context halving; **Garlic's own RTN Q3/Q4 as a served model** (we would be quantizing; control only, unless the owner decides otherwise); per-row verify attention at 16K |
| **Prism llama.cpp** (P `43f31f4`) | Codec definitions (`ggml-common.h`); CPU FWHT and Vulkan `fwht.comp` as R2 references; `l2_norm.comp` semantics; `test-backend-ops` PTQ1_0 cases and the NMSE 1e-7 convention; the graph (`src/models/qwen35.cpp`) as the canonical op order | Vulkan PTQ1_0 shaders as readable decode references only | Its runtime, allocator and server defaults (32 checkpoints, 8 GiB cache); int-dot paths as the FP32 reference; dense 1024x1024 Hadamard matrices; F16 head expansion |
| **MLX runtime** (`aa432fd`, contract doc) | An independent codec, layout and transform reading for R1 and R2 | none | FP16 defaults; affine 2-bit expansion as a resident format |
| **Scottcjn ps4-rocm** (S `dc8658f`) and community benchmarks | MEASURED Pro and Linux data: Vulkan PTQ1_0/PQ2_0 rates, the USWC GTT route, the TTM ceiling fingerprint | pm4bridge-style probes as an inspiration for route microbenchmarks | Its Vulkan stack as a runtime; any conclusion drawn from generic-shader tok/s about our kernels |
| **JUPI** (`e76750a`, part 10) | Base CUH-1001A temperatures and failing-GEMM evidence as a compiler and driver regression case | none | `-ub 1` as a default |
| **T-MAC / BitNet.cpp / LUT-GEMM / BitBLAS** (lane 05) | The idea: activation-sum LUTs indexed by weight codes, (b) | Table shape to PTQ1_0's 5-trit byte and strided groups; the GCN LDS bank model | CPU SIMD shuffle (`tbl`/`pshufb`) implementations (absent on GCN); their own weight formats (requantization) |
| **llama.cpp TQ1_0/TQ2_0** (upstream) | The base-3 byte decode trick, shared with PTQ1_0 | none | The TQ formats themselves (Bonsai ships PTQ1_0) |
| **fast-hadamard-transform / HadaCore / QuaRot / SpinQuant** (lane 05) | Butterfly scheduling ideas for the FWHT kernel; folding the signs into the norm weights | Block sizes 1024 and 4096 in LDS on wave64 | Tensor-core paths; any rotation we would learn or apply to weights (forbidden) |
| **Strix lab (gfx1151 wave64) / shadPS4** | Same-source correctness runs; all fixtures; handoff producer | none | Any performance inference for Liverpool |
| **Published quant sources** (Prism for Bonsai; official Ornith files; Unsloth when one exists) | Q4_K_M (default), Q5_K_M and Q6_K Ornith files, which all fit; PTQ1_0 Bonsai | none | Self-made quants; KV quantization |

## 14. What this means for sequence (dependencies and gates only)

```
G0 Strix fixtures (R0-R2 codec, FWHT, NP64)  ─────────────────────────────┐
G1 Slim Linux platform: BO/VA/CS/fence with an unchanged Garlic op         │
 └─ G2 route bandwidth (VRAM vs USWC GTT) with Garlic q4s at 9B shapes     │
     ├─ G3 clock and CU count under load; thermal baseline (lane 07 T-gates)│
     ├─ G4 dispatch cost: 500-1000 dispatches per token in one IB          │
     └─ G5 Garlic 9B control end to end on Linux (gives the platform factor)│
         └─ G6 kernel lab = section 8 diagnostic: (a'), (b), hybrid, q4s/q3s,│
               Q4_K; LDS size and conflict cost; k                         │
               ├─ G7 Ornith-1.5-9B: Q4_K/Q6_K + convention import → R3-R5 → perf │
               └─ G8 Ternary-Bonsai-2-9B: PTQ1_0 on GPU (R1 on console), FWHT (R2),
                     Bonsai conventions → R3-R5 → perf  ◄───────────────────┘
                     └─ G9 Bonsai 27B: ratio-6 attention, 64 layers, 16K ledger (boot config "G"),
                           R3-R5 at 27B shapes → perf
                           └─ G10 MTP per model (replay-commit; Q4_0 / Q8_0 blocks; owner: 9B MTP source)
G11 prefill paths (batched a', prefix reuse; owner: int8 activations, Strix handoff), after G8/G9
G12 residual fusion, driven by the G5/G9 per-dispatch profiles (starts as soon as G5 profiles exist)
G13 sustained soak at the worst case (27B prefill) under the governor (lane 07, part 10)
```

- **The 9B models come before the 27B** because each 27B unknown is retired in a smaller setting first:
  - platform and route by Garlic (G5);
  - kernel class by the diagnostic (G6);
  - K-quant import and published conventions by Ornith (G7);
  - codec, FWHT and Bonsai conventions by the Bonsai 9B (G8).
- **G7 and G8 do not depend on each other.**
- **The 27B adds only what is specific to it:** ratio-6 attention, 64 layers, capacity and the Q4_0 MTP block.
- **Owner decisions sit at G10 and G11** and block nothing before them.

## 15. Unknowns (each with what settles it)

1. **Physical LDS per CU** (32 or 64 KiB) and the real bank-conflict cost of (b). Settled by G6: occupancy and timing with 2 x 26.6 KiB WGs, plus a conflict microbenchmark using real bytes.
2. **The VALU/LDS/VMEM overlap coefficient k.** Settled by G6, with Maple's `mp_lab` decomposition on each kernel.
3. **Base-console route bandwidth under Linux** (USWC GTT against VRAM) for matrix kernels. Settled by G2.
4. **Slim CU count and clock under load** (16 or 18 CUs; 800 MHz). Settled by G3.
5. **Linux per-dispatch cost** with own PM4 in one IB, against Orbis's roughly 26 us. Settled by G4. If it is much higher, fusion (section 9.2) moves ahead of the kernel work.
6. **Garlic's base N=1 rate** (21-26 tok/s). Settled by an MTP-off log at G5.
7. **MTP acceptance**: Bonsai 27B (alpha about 0.61 measured on a BC-250), Bonsai 9B (depends on the source file), Ornith (not Garlic's checkpoint). Settled by G10 against Prism runs.
8. **(a')'s telescoped error budget** at real activation ranges. Settled by R3 on Strix (NP64).
9. **Strix prefill rate** for the 27B and 9B, and the handoff tolerance. Settled by `llama-bench` pp on Strix plus R5 on imported state.
10. **Garlic base prefill** (75-90 INFERRED). Settled by G5.
11. **Q6_K kernel cost** (no donor). Settled by compiling and counting at G7.
12. **Sustained thermals at the prefill worst case.** Settled by G13 (lane 07 T-gates).

## 16. What was left unverified (light pass, per workflow rule R7)

- **Compiled, never run.** Every instruction count here comes from assembly compiled for Bonaire, never executed. Real issue efficiency, LDS conflicts and overlap are UNKNOWN until G6.
- **Bracket inputs.** Every tok/s bracket is INFERRED from those counts, lane timings and stated bandwidths. None comes from a console run.
- **What I did not do:**
  - re-derive lane 01's per-shape timings or lane 04's tensor ledger;
  - check the 3.15 conflict figure against lane 05's script;
  - read `METHODOLOGY.md` in full.
- **Draft brackets.** The Ornith and Bonsai-9B MTP brackets rest on assumed acceptance ranges.
- **No verify pass.** Following the owner's light-verification rule, no second agent checked these findings.
