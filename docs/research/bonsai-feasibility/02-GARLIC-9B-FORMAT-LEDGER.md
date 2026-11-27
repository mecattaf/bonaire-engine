> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 02 - Garlic's Qwen 3.5 9B format, converter and memory ledger; Ornith 1.5 fit

27 November 2026. Part 02 of the Bonsai-on-PS4 feasibility study. Source reading, HF API reads, HTTP range reads of safetensors/GGUF headers, and one small local numpy run. No weights downloaded; no console contacted; nothing built on the NAS.

Tags: **MEASURED** = someone ran it (link), **SOURCE** = read in code/config at a pinned SHA, **INFERRED** = my arithmetic/reasoning (shown), **UNKNOWN** = what would settle it. `gemini-prelude.md` is not cited anywhere here.

Pins used throughout:
- Garlic: `Fanom2813/garlic-llm@0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` (call it `G@0dbdb78`; clone `/tmp/bonsai-feas/garlic-llm`, `git rev-parse HEAD` confirmed). Base URL: `https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/`.
- Garlic HF package: `garlic-llm/garlic-llm-ps4@b822be026e37053bf2000ff31a759028e650f59b` (only file: `Garlic-LLM-1.19.pkg`, 5,662,572,544 B).
- Ornith: `ornith-ai/Ornith-1.5-9B@489cb97981b8654bcfcf30ce1f94ed1b62e07b53`, `ornith-ai/Ornith-1.5-9B-GGUF@abdd624b12ebf020b767fff532ff44fe552b28c3`, `ornith-ai/Ornith-1.5-35B-A3B@10fbf86fed7ecee4a061f8b499a618f46001cac1`, `ornith-ai/Ornith-1.5-35B-A3B-GGUF@12393612fd4f730ff5aadc23e9b8f9648aa49ceb`.
- Ternary-Bonsai-2-9B: `prism-ml/Ternary-Bonsai-2-9B-gguf@82265ccc78ddaac4700286a35e9badcc32376dd9`. Prism llama.cpp `43f31f400c66dd44ce52a044119db77c271fed06` (`P@43f31f4`).

---

## 0. Answer first

1. **Garlic's 9B "mixed Q3/Q4" is Garlic's own post-training round-to-nearest quantization of the BF16 Qwen3.5-9B, with no calibration or importance data** (SOURCE: [`pc/q4.py#L12-L25`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/q4.py#L12-L25), [`pc/q3.py#L17-L40`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/q3.py#L17-L40); `grep -i "imatrix|calibrat|hessian|gptq|awq"` over `pc/`, `docs/`, `README.md` finds only the TurboQuant KV note "no training, no calibration data"). Gate/up (MLP) matrices are 3.5 bits/weight "q3s" in all 32 layers (1344.000 MiB); every other matrix including the 248,192-row output head is 4.5 bits/weight "q4s" (2532.094 MiB); 177 small tensors are FP32 (4.049 MiB). Total GPU-resident file prefix 4,068,630,528 B = 3880.148 MiB (SOURCE, parsed from `chat/assets_9b/model.idx`, reproduces the prior ledger exactly).
2. **That quantizer is not reusable for Bonsai; the layout/relayout/index/ledger machinery is.** `to_q4s`/`to_q3s` are bit-exact repacks (round trip verified locally: nibbles and scales equal). The "converter" for a Bonsai plugin is the same shape of program with the quantize step deleted and a published-codec repack in its place. Garlic already contains the precedent: the Maple converter keeps published TQ1_0 and Q4_K bits unchanged and only re-tiles rows ([`pc/maple/convert_maple.py#L1-L18`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/maple/convert_maple.py#L1-L18)).
3. **The "4.5 GiB" stop is the Orbis direct-memory grant, not the code cap, on a base console.** Hardware log (MEASURED, [issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11), CUH-1115A, fw 13.50): `direct memory 4608 MiB`, `GPU memory used 4119 of 4512 MiB`. The `4608` in `reserve_garlic` equals what the OS reports, so on base it never binds; it binds only on Pro (Neo), where the OS reports 5120 MiB and the arena is 4704 MiB ([issue #5](https://github.com/leonardo-alegria/garlic-llm/issues/5)). This **corrects** the prior reports' "4544 MiB arena" illustration (measured: 4512) and their framing of 4608 as the limiting policy (section 5).
4. **Ornith-1.5-9B is a drop-in for Garlic's 9B graph** (MEASURED by me via HF: config text_config identical to Qwen3.5-9B on all 54 shared keys; 775-tensor safetensors name set identical incl. the 15 `mtp.*` tensors; tokenizer.json byte-identical, sha256 `4b565170...85edda`). It is **not** a drop-in for Garlic's numerics: its published quants are Q4_K/Q6_K (and Q5_K/Q8_0), which Garlic's 9B kernels do not read. At 16K under Linux the official Q4_K_M fits comfortably (5545 MiB with FP16 KV), Q5_K_M fits (6246 MiB), Q6_K is marginal (6991 MiB), Q8_0 does not.
5. **Ornith-1.5-35B-A3B: no published quant fits about 7 GB with 16K state.** Smallest unmodified published quant found is 9780 MiB (bartowski IQ2_XXS); smallest anywhere is a 7137 MiB IQ1_S of a third-party abliterated derivative, which alone is the whole budget before 383 MiB of state.

---

## 1. Artifact inventory (what exists to inspect)

| Artifact | Where | What it is |
|---|---|---|
| `Garlic-LLM-1.19.pkg` | HF `garlic-llm/garlic-llm-ps4` | MEASURED (HF tree API): one 5,662,572,544 B PS4 PKG (`\x7fCNT` magic read by range). Weights are inside the PKG; there is no separate weights file to range-read. Inferred contents from `build_chat.py#L34`: `qwen3.5-9b-q4s.bin`, `qwen3.5-9b-mtp.bin`, Parakeet, Chatterbox T3/S3Gen. |
| `chat/assets_9b/model.idx` (11,312 B) | repo | SOURCE: PMQ5 index; 308 tensor records. Parsed locally (`/tmp/bonsai-feas/ornith-meta/tools/idx.py`). |
| `chat/assets_9b/mtp.idx` (588 B) | repo | SOURCE: PMTP index; 12 records. |
| `chat/assets_9b/kernels.bin` (418,232 B) | repo | SOURCE: `PKRN` file, ELF `.text` of `shaders/chat_lab.cl` compiled with `-mcpu=bonaire` (below). |
| `models/qwen3.5-9b-q4s.bin` (4,641,752,088 B) | not in repo | INFERRED: 4,640,759,808 (idx `ids` record offset) + 992,280 (`ids`). Built by the converter, shipped in the PKG. |
| `models/qwen3.5-9b-mtp.bin` | not in repo | SOURCE: `wsize` 136,923,136 B + `tsize` 75,497,472 B from `mtp.idx`. |

Kernel compile flags (SOURCE, [`pc/gpu.py#L177-L183`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/gpu.py#L177-L183)): `zig clang -x cl -cl-std=CL1.2 -target amdgcn-amd-amdhsa -mcpu=bonaire -O3 -ffast-math`, with `-flat-for-global` disabled ("FLAT instructions hang the PS4's GPU") and `-enable-ds128` disabled ("ds_read_b128 ... read and write the wrong LDS data"). `export_chat.py#L35-L50` extracts `.text` + one 36-byte record per `.kd` descriptor (entry, RSRC1/2, user SGPRs). These two hardware workarounds are first-class facts for any Linux/amdgpu port that reuses the ISA (Linux hardware may or may not share them: UNKNOWN until tested on the same silicon under Linux).

---

## 2. The format, tensor by tensor

### 2.1 Which tensor uses which type (SOURCE, parsed from `model.idx`)

| Role (Qwen3.5-9B tensor) | Count | Rows x cols as stored | Codec | MiB | bits/weight |
|---|---:|---|---|---:|---:|
| `w_in` DeltaNet input proj: `in_proj_qkv` 8192 + `in_proj_z` 4096 + `in_proj_b` 32 + `in_proj_a` 32 rows, padded 12352 to 12416 | 24 | 12416 x 4096 | q4s | 654.750 | 4.5 |
| `wout` DeltaNet `out_proj` | 24 | 4096 x 4096 | q4s | 216.000 | 4.5 |
| `wqkv` full attn: q 4096 + k 1024 + v 1024 + gate 4096 rows (q_proj de-interleaved per head) | 8 | 10240 x 4096 | q4s | 180.000 | 4.5 |
| `wo` full attn `o_proj` | 8 | 4096 x 4096 | q4s | 72.000 | 4.5 |
| **`wgu` MLP gate+up concatenated** | **32** | 24576 x 4096 | **q3s** | **1344.000** | **3.5** |
| `wdown` MLP down | 32 | 4096 x 12288 | q4s | 864.000 | 4.5 |
| `lm_head` (untied output head) | 1 | 248192 x 4096 (248,070 real rows, padded to a multiple of 128) | q4s | 545.344 | 4.5 |
| norms, conv (4 taps x 8192 ch), A, dt_bias, gnorm, q/k norm | 177 | - | f32 | 4.049 | 32 |
| **GPU-resident prefix total** | 308 records minus embed/ids | | | **3880.148** (4,068,630,528 B) | |
| `embed` input embedding (disk, read by CPU) | 1 | 248320 x 4096 | q4row | 545.625 | 4.5 |
| `ids` row-to-token map | 1 | 248,070 x u32 | ids | 0.946 | - |

Reconciliation: 654.750+216+180+72+1344+864+545.344+4.049 = 3880.143, within rounding of 3880.148 (norm tensors are 256-B aligned). Q3 share of GPU bytes = 1344/3880.148 = 34.6 percent (INFERRED). Mixed average over GPU matrices = 4.099 bits/weight (INFERRED: 4,068,630,528 B * 8 / 7,941.3 M padded weights). With embedding: 4.144 bits/weight, matching the prior report's 4.14.

The shipped file uses the converter defaults `--q3=0-31 --gu3=q3s`: **all 32 layers are Q3 for gate/up** ([`convert_9b_q4s.py#L214-L220`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L214-L220)). The idx confirms: 32 `q3s` records. No tensor is stored above 4.5 bits except the FP32 small tensors and the 4-bit-quantized head. There is **no 5/6/8-bit tensor** in the 9B (contrast Ornith's Q4_K_M, which uses Q6_K for 35 tensors).

### 2.2 Block layouts and scale formats

All weight codecs are **per-row, 32 weights per scale block, one FP16 scale per block per row, no zero-point/min array**:

- **Q4 quantization** (SOURCE, `pc/q4.py#L12-L25`): `d = peak / -8` where `peak` is the signed element of largest magnitude in the block, so the largest element lands exactly on q=0 (value -8d); `q = clip(rint(w/d)+8, 0, 15)`; dequant `(q-8)*d`; floor on |d| of 6.2e-5. Stored 4.5 bits/weight (16 B nibbles + 2 B scale per 32).
- **Q3 quantization** (SOURCE, `pc/q3.py#L17-L40`): `q in 0..7`, dequant `(q-4)*d`; per block the scale is the best (least squared error) of 7 candidates `peak/-4 * {1, .95, .9, .85, .8, .75, .7}`. 12 B per 32 weights + 2 B scale = 3.5 bits/weight. (The Q4 path has an unused `quantize_q4_mse`; the converter calls plain `quantize_q4`, so Q4 is peak-scaled RTN, Q3 is MSE-searched RTN.)
- **q4s GPU layout** (SOURCE, [`convert_9b_q4s.py#L45-L58`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py#L45-L58) and the docstring L8-L19): tiles of 128 rows; wave lane `l` owns rows `l` and `64+l`; per tile and 32-column block, two runs of 64 `uint4` (8 dwords per lane); dword `k` holds columns `4k..4k+3` as 4 nibbles for row A in bits 0-15 and 4 nibbles for row B in bits 16-31; scales are one dword per (tile, block, lane) = `fp16 d_A | fp16 d_B << 16`; rows zero-padded to a multiple of 128 with q=8, d=6.2e-5.
- **q3s layout** (`to_q3s`, L107-L129): same tiling; 3-bit fields, 5 weights per 16-bit half (15 bits), the top bit of each half carries bits of columns 30/31; 384 dwords per tile-block. Same 2-rows-per-dword SWAR idea.
- **q4row** (embedding): per row 2048 B nibbles then 128 FP16 scales (2304 B per token); row `r` at `offset + r*2304`.
- **Activation side** (SOURCE, [`shaders/spec.h#L1-L14`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/spec.h#L1-L14), `quant_x8`): activations are quantized to int8 per 32-block (`dx = max|x|/127`, `x8 = rint(x/dx)`), and the product is `v_mad_i32_i24` on two weights packed 16 bits apart (two products per instruction), with `init = -8 * sum(x8) * 65537` folding the zero point. **This is an extra numerical approximation beyond the weights.** It is not "weight requantization", but any exactness claim for a plugin must either keep it (and measure logit drift against an FP16-activation reference) or replace it (UNKNOWN cost; settled by instructions/weight and GB/s microbenchmarks on Bonaire).

### 2.3 Instruction budget (INFERRED, to size what a ternary SWAR could look like)

Per 32-column block per 2 rows: 8 weight dwords unpack to 32 pair-fields (1 AND + 3 shift+AND per dword, about 7 ops x 8 = 56) plus 32 `v_mad_i32_i24` = about 88 VALU ops per 64 weights = **about 1.4 VALU ops per weight**. At the logged cycle time (47.6 ms per weight pass over 4.07 GB, section 4) the kernel streams about 151 G weights/s, so about 212 G VALU lane-ops/s. If the GPU is 18 CU x 64 lanes x 0.8 GHz = 922 G lane-ops/s (public spec, not from the sources), VALU utilization is about 23 percent: the 9B decode is bandwidth-bound with headroom. The float-activation Q4_K kernel Garlic uses for the Maple head (`mv_q4ki`, `maple.cl#L440`) does per-nibble convert + FMA + a second FMA for the min-sum, about 4 ops/weight (INFERRED from reading the loop), which at the same weight rate would be about 65 percent utilization: plausible compute-bound. UNKNOWN until measured.

---

## 3. How the maintainer produced it (converter, source, calibration)

Pipeline (SOURCE; maintainer's own description, [issue #4](https://github.com/leonardo-alegria/garlic-llm/issues/4): "you only convert the weights with the two scripts in pc/ (modal_qwen35_9b.py, then convert_9b_q4s.py)"):

1. **Source checkpoint**: `Qwen/Qwen3.5-9B` BF16 safetensors (HF). `modal_qwen35_9b.py` runs on Modal (16 CPU, 64 GB, 7200 s timeout; `snapshot_download` of all safetensors), reads text_config, and writes `models/qwen3.5-9b-mix.bin/.json` ([`modal_qwen35_9b.py#L36-L130`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/modal_qwen35_9b.py#L36-L130)). Per tensor: norms `1 + w` as FP32 (Qwen3.5 norm convention); `A = -exp(A_log)`; conv1d reshaped to `[channels, 4]`; `q_proj` reshaped `[heads, 2, hd, in]` and split into q and gate rows; projections concatenated (`wqkv = q|k|v|gate`; `w_in = qkv|z|b|a`; `wgu = gate|up`); matrices quantized by `quantize_q4` (q4i, 64-row tiles) except `wgu` by `quantize_q3` (q3i); `lm_head` Q4; input embedding as q4row, kept after `gpu_size` (4096-aligned).
2. **Relayout/final** (`convert_9b_q4s.py main`, L222-L295): reads the intermediate `.bin`, converts every q4i to q4s (nibbles and scales untouched: "bit for bit the same weights"), q3i to q3s (`read_q3i` + `to_q3s`), pads rows to 128, reorders `lm_head` rows by `pc/vocab_order.npy` (a permutation of all 248,070 token ids, most frequent first; SOURCE: `np.load` shows 248,070 unique ids 0..248069), appends the embedding rows unchanged and an `ids` array, and writes `model.idx` (`write_index`, L297-L330). With `--q3=a-b` narrower than 0-31, the out-of-range layers' gate/up are re-quantized to Q4 from BF16 fetched by HTTP range reads (`hf_tensor`, L159: parses the safetensors header with a Range request, fetches a single tensor; the model is not downloaded whole). Default does not use this.
3. **MTP head** (`convert_9b_q4s.py --mtp`, L358-L395): reads `mtp.*` tensors from the BF16 checkpoint, quantizes everything incl. gate/up at **Q4** (not Q3), norms `1+w`, packs the draft table (embedding rows of the first `ND = 32768` kept tokens, q4row) into `qwen3.5-9b-mtp.bin`.
4. **Kernels** (`export_kernels_9b.py`): compile `chat_lab.cl` (= `chat.cl` + `spec.h`) to `kernels.bin`.

**Importance/calibration data: none.** **Validation**: `--check` compares a few converted tensors against the source nibbles/scales and one gate row against BF16 (relative error printed); `modal_qwen35_9b.py::quantized_like_ps4` puts exactly the PS4's dequantized weights into a transformers model for a logit/greedy reference (`reference_remote`), which is the closest thing to a quality gate. **No published perplexity/benchmark of the Q3/Q4 mix against BF16 exists in the repo** (UNKNOWN; settle by KL/top-1 agreement on a fixed prompt set between BF16, `quantized_like_ps4`, and Ornith Q4_K_M, which BUILD_HOST can host).

Local measurement (MEASURED by me; `/tmp/bonsai-feas/ornith-meta/tools/rt.py`, N(0,0.02) synthetic 256x4096, no real weights): `to_q4s -> from_q4s` round trip equal in both nibbles and scales; relative RMS error of Garlic Q4 = 0.0860, Garlic Q3 = 0.1643, the unused `quantize_q4_mse` = 0.0829. Synthetic Gaussian only; says nothing about real-weight quality, only that Q3 gate/up carries about 1.9x the weight error of Q4 and that Q4 uses a sub-optimal scale rule.

---

## 4. Embedding streaming, output head, MTP

**Embedding table** (SOURCE `engine.c#L606-L616`, `#L624-L645`): the weights file is opened again and kept open (`e->fd`); `fetch_row` seeks to `t->off + tok*2304`, reads one row, dequantizes on the CPU (`(nibble-8)*fp16 scale`), and caches in a direct-mapped `ROW_CACHE = 4096` rows (`engine.c#L51`) = 4096 x 2304 B = 9.0 MiB plus tags. The 545.625 MiB table is therefore not GPU- or RAM-resident; the CPU feeds one row per input token (and, in prompt batches, `staging` buffers of `2*pf_rows` rows). Throughput evidence: [issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11) logs 34.9-42.7 tokens/s with MTP, so on that console row fetch does not bound decode (INFERRED; the file system cache behaviour behind it is UNKNOWN).

**Output head** (SOURCE): **all** 248,070 vocabulary rows are kept; `vocab_order.npy` only reorders them (most frequent first) with an `ids` table. Padded to 248,192 rows. Every decode step reads the whole 545.344 MiB head (14.0 percent of the 3880 MiB per-token traffic; INFERRED 545.344/3880.148). The "trimmed lm_head" in the docstring is a capability (`--keep`), not what shipped. The *draft* uses only the first 32,768 rows (`ND`), and `engine_row_of` is a linear scan over `ids` (`engine.c#L769-L775`).

**MTP head** (SOURCE `mtp.idx`, [`engine_spec.inc#L135-L165`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine_spec.inc#L135-L165)): one Qwen3.5 attention+MLP layer + `fc` (8192 to 4096) + pre-norms, all q4s: `fc` 18.0, `wqkv` 22.5, `wo` 9.0, `wgu` 54.0, `wdown` 27.0 MiB, norms about 0.04 = **130.580 MiB of tensors** (`wsize` 136,923,136 B), plus a **72.000 MiB draft embedding table** (32768 rows x 2304 B). `spec_layout` adds a 16.5 MiB TurboQuant K/V cache for the one layer (`4*kb`, `kb = 4*8192*132`) and working buffers (E, Hc, X, x, xn, O, att at R=32 rows = 4.5 MiB; Q 0.375; L 3.787; raw 3.0; xs 4.547 MiB). Sum **= 234.8 MiB** (INFERRED, my arithmetic over `spec_layout` with `SPEC_KMAX=3`, R=32, 248,192-row head). Hardware log agrees: `spec: MTP head ready (234 MiB of the 273 lent ...)` ([issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11)). The server build tries a 256 MiB block down to 224 MiB (`main.c#L2335-L2342`), so the "256 MiB" in the prior ledger is a reservation with about 21 MiB slack, not the head's size.

**Performance anchors** (all about 9B on Orbis):
- REPORTED ([issue #4](https://github.com/leonardo-alegria/garlic-llm/issues/4)): about 21 tokens/s without MTP, 31-39 with. The HF card says 31-39, up to 43 on code.
- MEASURED (third-party console log, [issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11)): chat 84 tokens in 2.4 s = 34.9 tokens/s at 1.87 tokens per cycle (70 percent of drafts kept); code 378 tokens in 8.9 s = 42.7 tokens/s at 2.49 tokens/cycle; `GPU 47.6 + 4.1 ms per cycle` and `51.5 + 4.6 ms`.
- INFERRED: one verification cycle reads the weights once (SWAR groups of up to 4 rows), so 47.6 ms per pass is the no-MTP token time: 1000/47.6 = **21.0 tokens/s**, independently reproducing the maintainer's 21. Effective traffic = 4,068,630,528 B / 47.6 ms = **85.5 GB/s = 48.6 percent of the 176 GB/s peak**. Ceiling at peak = 176/4.0686 = 43.3 tokens/s.
- MEASURED ([issue #5](https://github.com/leonardo-alegria/garlic-llm/issues/5)): cold prefill about 86 tokens/s on base (2421 tokens in 28.02 s), about 117 on Pro.

---

## 5. The complete GPU-arena ledger, reconciled

`evidence/garlic-native-ledger.json` (prior) lists 79 named allocations; I regrouped them (MEASURED by arithmetic on that JSON) and checked against the source allocation order (`engine.c#L373-L600`):

| Group | MiB | Source anchor |
|---|---:|---|
| Weights (`e->model = gpu_alloc(weights_size)`) | 3880.148 | `engine.c#L569` |
| Attention cache, TurboQuant 4-bit: 66.000 lower block (all 8 full layers, positions 0..8191; K = 4-bit words + scales, V = 4-bit codes + scales) + 96.500 upper block `kv_hi` (positions 8192.., lendable to S3Gen/T3) | 162.500 | `engine.c#L439-L478` |
| DeltaNet state 24 x 2.000 MiB (FP32 `[32][128][128]`) + conv state 24 x 0.094 MiB (FP32 `[8192][3]`) | 50.250 | `engine.c#L432-L478` |
| Command buffer DCB 4 MiB; kernel-argument ring 4 MiB; RoPE table `16384 x 64 x 4` 4 MiB | 12.000 | `engine.c#L45-L46`, L398, L417 |
| Attention partials (16 heads x 256 blocks x 258 x 4) | 4.031 | `engine.c` |
| Prompt-batch (R=32) buffers, int8 activations x8/dx8/init8, split-K, staging | 8.852 | `engine.c#L521-L565` |
| Kernel text 0.392, label/stamps, hw-init, activations, logits 0.947, history | 1.667 | |
| **Core arena use** | **4119.449** | |
| Server MTP block (lent 256 down to 224; actual need 234.8) | 256.000 | `main.c#L2339` |
| Two prompt-state copies (50.25 + 0.016 MTP carry each) | 100.531 | `main.c#L2349-L2352` |
| **Server total** | **4475.980** | |

**Hardware confirmation (MEASURED):** the Base-console log prints `GPU memory used 4119 of 4512 MiB` after the model is ready, equal to my 4119.449 core total at 1 MiB resolution; the Neo (Pro) log prints 4127 of 4704 MiB, consistent with the doubled prefill batch (pf_rows 64: about +8.9 MiB; the 1 MiB difference from 4128 is within the log's integer floor and my estimate; I did not chase it). After T3 and MTP init the Base log reads 4494 of 4512 MiB, with 36 MiB system RAM free ([issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11)). So the prior static ledger is validated; what it did not have was the arena total, which is now measured.

**What the 162.5 MiB cache means for our constraints (INFERRED):** Garlic's 9B stores K and V at 4 bits (TurboQuant, [`engine.c#L411-L478`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L411-L478)), which our fixed constraint forbids. Honest need at 16K with this graph: FP16 K+V = 8 layers x 4 KV heads x 256 x 2 (K,V) x 2 B = 32 KiB/token = **512 MiB** (versus TQ4 132 MiB of actual 16K payload + 30.5 MiB of unused upper-block slack). The non-TQ branch (`engine.c#L479-L498`) is fp16 K + int8 V, also not allowed. So the cache is a replace, not a take; recurrent state (FP32) already matches the constraint.

### 5.1 Why the app stopped near 4.5 GiB (code + margins + the rest of the box)

SOURCE [`engine.c#L154-L183`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.c#L154-L183): `top = (sceKernelGetDirectMemorySize() >> 20) & ~31; cap = neo ? 4736 : 4608; top = min(top, cap)`; try `sceKernelAllocateDirectMemory` + `MapDirectMemory(0x33)` of `m` MiB for `m = top, top-32, ...`; the first success is released, then re-taken at `m - eng_margin_mb`. `main.c#L2323`: `eng_margin_mb = 64 - ui_screen_pool_mb()`, i.e. 32 when the 32 MiB UI screen pool was obtained.

MEASURED console lines: Base ([issue #11](https://github.com/leonardo-alegria/garlic-llm/issues/11)): `direct memory 4608 MiB, system RAM free 433 MiB`; arena `4512`. Pro ([issue #18](https://github.com/leonardo-alegria/garlic-llm/issues/18), [issue #5](https://github.com/leonardo-alegria/garlic-llm/issues/5)): `direct memory 5120 MiB`; arena `4704`.

INFERRED reconciliation (my arithmetic, reproduces both logs exactly):
- Base: `top = min(4608, 4608) = 4608`. Direct memory already taken by the two 1080p framebuffers (16 MiB) and the screen pool (32 MiB) = 48 MiB, so free = 4560; first 32 MiB-stepped size that allocates = 4544; minus margin 32 = **4512** (matches).
- Pro/Neo: `top = min(5120, 4736) = 4736`; free = 5072 so 4736 allocates; minus 32 = **4704** (matches).

Consequences: (a) on Base the OS grant (4608 MiB direct) is the real ceiling and the cap is coincident with it; raising or removing the cap in source gains nothing on a Base/Slim/CUH-1000 console (the prior "cap may remain the limiting step" and the "4544 MiB illustrative arena" are both off; measured is 4512). (b) The cap binds only on Pro, deliberately: the comment in the source says it keeps 512 MiB free "for flexible memory (Parakeet ASR, Python, network)". (c) "What else occupies the box": of 8192 MiB physical, 4608 MiB is the app's direct pool; the log shows only 433 MiB flexible memory free at boot, falling to 36-37 MiB after Parakeet/Chatterbox load. The remaining physical memory is held by Orbis (kernel, GPU/display reservations, system processes); **the split of those roughly 3.2 GiB is UNKNOWN** (no log prints it; would be settled by a kexec'd Linux `memblock`/`/proc/iomem` dump on the same console, which the prior loader-map arithmetic of about 8046 MiB mapped RAM already approximates: INFERRED 8046 - 4608 = 3438 MiB potentially reclaimable under Linux). None of this limit applies under headless NixOS; Linux's own budget (section 7.3) replaces it.

---

## 6. Ornith 1.5

### 6.1 Is Ornith-1.5-9B a Qwen3.5-9B-shaped model? Yes (MEASURED, HF reads)

`config.json` of `Ornith-1.5-9B@489cb97` vs `Qwen/Qwen3.5-9B` (flat-key diff by script; only metadata differs): architecture `Qwen3_5ForConditionalGeneration`, `model_type qwen3_5`, 32 layers, `layer_types` = 3 linear_attention then 1 full_attention x 8 (same bitmap as Garlic's `0x88888888`), hidden 4096, intermediate 12288, 16 query / 4 KV heads, head_dim 256, linear conv kernel 4, 16 key heads / 32 value heads, key/value head dim 128, `partial_rotary_factor 0.25` (rope dims 64), `rope_theta 1e7`, mrope sections [11,11,10], vocab 248320, `mtp_num_hidden_layers 1`, untied embeddings, `attn_output_gate true`, `mamba_ssm_dtype float32`. Safetensors index: 775 tensors, **name set identical** to Qwen3.5-9B, including 15 `mtp.*` tensors and 333 `visual.*` tensors; BF16, 9,653,104,368 parameters. Tokenizer: `tokenizer.json` sha256 identical (`4b565170da5b...5edda`). Chat template differs in one place (Ornith keeps `<think>` reasoning for every historical assistant turn; Qwen only after the last user turn): Garlic's token server handles templating on the host in the Fanom design, so this is a host-side fixture, not a kernel issue (INFERRED).

Garlic's idx special tokens (eos 248046, endoftext 248044, im_start 248045, `</think>` 248069) match Ornith's config (`eos_token_id 248046`, `pad 248044`) (SOURCE `write_index` L297 vs config).

**Weights are a real fine-tune, including the MTP head** (MEASURED: byte hashes of range-read tensors; `mtp.norm`, `mtp.pre_fc_norm_*`, `mtp.layers.0.input_layernorm`, `...q_norm`, plus the main `norm`, `layers.0.input_layernorm`, `layers.3.q_norm`, `layers.0.linear_attn.A_log` all differ from Qwen3.5-9B; `dt_bias` is identical). So Ornith ships its own `mtp.*` values (UNKNOWN whether trained jointly; the maintainer's own warning in [issue #4](https://github.com/leonardo-alegria/garlic-llm/issues/4) applies: re-measure draft acceptance).

The official GGUF Q4_K_M header (range read of 10.97 MB; `/tmp/bonsai-feas/ornith-meta/orn9-q4km.hdr.json`): `general.architecture = qwen35`, `block_count 33` (32 + one `blk.32.nextn.*` MTP layer, `qwen35.nextn_predict_layers = 1`), embedding 4096, FFN 12288, heads 16/4, key_length/value_length 256, `ssm.conv_kernel 4, state_size 128, group_count 16, time_step_rank 32, inner_size 4096`, `full_attention_interval 4`, `rope.dimension_count 64`, `rope.freq_base 1e7`, `tokenizer.ggml.pre = qwen35`, 248,320-entry vocab, `file_type 15`, with `quantize.imatrix.*` present (calibrated: `chunks_count 3636`, `entries_count 248`). 442 tensors, payload 5,769,121,792 B (equals file size minus data start 10,969,024 exactly).

**Convention differences between the GGUF and Garlic's converter inputs (MEASURED by range read, important for plugin repeatability):** (1) GGUF norms already hold `1+w` (`blk.0.attn_norm[0] = 1.1387` vs safetensors `0.1387`); Garlic's converter adds 1 itself: **do not double-fold.** (2) GGUF `ssm_a` already holds `-exp(A_log)` (`-0.0713` vs `A_log -2.6406`); Garlic's converter computes `-exp(A_log)` itself. (3) **V-head order differs**: GGUF `ssm_a[1] = -0.00921` equals `-exp(A_log[2])`, i.e. GGUF stores value heads in tiled (`h mod 16`) order, whereas Garlic's kernels assume HF grouped order (`h/2`). Any plugin sourced from a llama.cpp-converted GGUF must apply an exact V-head row permutation (to V rows of `in_proj_qkv`, `z`, a/b, A, dt_bias, conv channels, state layout, out_proj columns) before Garlic's grouped kernels; or the plugin chooses the tiled contract. This is exactly the "grouped GDN" issue the prior Bonsai note identifies (`prism.hadamard.gdn_v_grouped = True` in the Bonsai-2-9B header); it is now seen to be a property of every GGUF source, not only Bonsai.

### 6.2 Every published quant of Ornith-1.5-9B, with the 16K Linux ledger

Unsloth: **no Unsloth quant of Ornith-1.5-9B exists** (HF author search: `unsloth/Ornith-1.0-9B-GGUF` is the previous version, a different checkpoint; Unsloth has `Ornith-1.5-122B-GGUF` only). By the owner's rule (prefer Unsloth, else official) the official `ornith-ai/Ornith-1.5-9B-GGUF` files are the default. Sizes are exact bytes from the HF tree API.

**Official `ornith-ai/Ornith-1.5-9B-GGUF` (5,086,272 downloads):**

| File | Bytes | Tensor payload MiB | Embedding type (MiB) | Output type (MiB) | MTP block (MiB) |
|---|---:|---:|---|---|---:|
| Q4_K_M | 5,780,090,816 | 5501.86 | Q4_K (545.62) | Q6_K (795.70) | 143.99 |
| Q5_K_M | 6,642,544,576 | 6324.36 | Q5_K (666.88) | Q6_K (795.70) | 166.49 |
| Q6_K | 7,558,901,696 | 7198.27 | Q6_K (795.70) | Q6_K (795.70) | 190.39 |
| Q8_0 | 9,786,060,384 | 9322.25 | Q8_0 (1030.62) | Q8_0 (1030.62) | 246.58 |
| BF16 | 18,407,321,184 | - | - | - | - |
| mmproj BF16 (vision) | 921,704,672 | - | - | - | - |

Q4_K_M mix (MEASURED from the header): 223 tensors Q4_K = 3701.25 MiB, 35 tensors Q6_K = 1796.48 MiB (output head, `attn_qkv` of the DeltaNet layers, `ffn_down`, `attn_v`), 184 F32 = 4.13 MiB. Q5_K_M: Q5_K 4523.8 + Q6_K 1796.5 MiB. Q6_K/Q8_0 are uniform.

Other published GGUF quants with real usage (HF API, downloads in parentheses): `bartowski/Ornith-1.5-9B-GGUF` (51,656; 27 files: IQ2_M 3,769,426,816 ... Q4_K_M 5,910,782,848, Q5_K_M 6,852,928,384, Q6_K 7,700,259,712, Q8_0 9,545,982,848, imatrix 5,150,208), `mradermacher/Ornith-1.5-9B-GGUF` (3,330; plain, Q2_K 3,827,262,496 ... Q8_0 9,527,501,856) and `-i1`, `protoLabsAI/Ornith-1.5-9B-MTP-GGUF` (7,194; MTP-enabled files with a separate `mtp-head Q8_0` 2,430,895,232), `AtomicChat`, `Mungert`. Many abliterated/uncensored derivatives exist with higher downloads (`mradermacher/Ornith-1.5-9B-uncensored-GGUF` 1.71 M); those are modified models and not candidates under "published quants only, as published".

**Memory ledger at 16,384 total tokens, Linux, FP16 KV, FP32 state** (INFERRED, my arithmetic, script in this session; "resident" = payload minus the input embedding, which stays on disk and is row-streamed as in Garlic's design; KV = 16384 x 32 KiB = 512 MiB; recurrent+conv state = 50.25 MiB; scratch = 26.55 MiB, i.e. Garlic's measured non-weight/non-state/non-KV work buffers 4+4+4+4.03+8.85+1.67; Linux driver/kernel/process overhead is **not** included):

| Official file | Resident weights (with MTP blk) | + KV 512 + state 50.25 + scratch 26.55 | vs 7 GiB (7168 MiB) | vs 7e9 B (6675.7 MiB) | If embedding also resident |
|---|---:|---:|---:|---:|---:|
| Q4_K_M | 4956.2 | **5545.0** | +1623 free | +1131 free | 6090.7 |
| Q5_K_M | 5657.5 | **6246.3** | +922 free | +429 free | 6913.2 |
| Q6_K | 6402.6 | **6991.4** | +177 free | -316 over | 7787.1 |
| Q8_0 | 8291.6 | 8880.4 | -1712 over | -2205 over | 9911.1 |
| (without the MTP layer: -144.0 / -166.5 / -190.4 / -246.6 MiB) | | | | | |

For comparison, **Garlic's own format applied to the same graph** (shapes identical so bytes identical): 3880.148 + 512 + 50.25 + 26.55 = **4468.9 MiB** with FP16 KV (4088.9 with its TQ4 cache; plus 234.8 for its MTP head).

Per-token weight traffic (INFERRED: resident minus MTP layer): Q4_K_M 5.046 GB, Q5_K_M 5.758, Q6_K 6.514, Garlic format 4.069. Applying Garlic's demonstrated 85.5 GB/s: **16.9 / 14.8 / 13.1 / 21.0 tokens/s** (MTP excluded); at the 176 GB/s peak ceiling 34.9 / 30.6 / 27.0 / 43.3. These assume the same effective-bandwidth fraction (48.6 percent) transfers to Q4_K/Q6_K kernels, which is exactly what is unproven (their ALU cost per weight is higher, section 2.3).

### 6.3 What loading a published Q4_K-family file needs from Garlic's kernels

- **Already in Garlic (Bonaire-compiled, SOURCE):** a Q4_K GEMV for single-token decode with float activations: `mv_q4k`, `mv_q4ki` (rows interleaved in 36-dword blocks) and `mv_q4kh` ([`shaders/maple.cl#L99`](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L99), `#L440`, `#L494`), used for Maple's output head, and the Maple converter keeps GGUF Q4_K rows verbatim (`convert_maple.py#L165`). Q4_K layout (SOURCE, `P@43f31f4 ggml-common.h`): 256-weight super-blocks of 144 B = `d`, `dmin` FP16 + 12 B of 6-bit sub-block scales/mins (8 sub-blocks of 32) + 128 B nibbles; dequant `d*sc_j*q - dmin*m_j`.
- **Not in Garlic:** (a) Q4_K kernels for the 9B shapes: `mv_q4ki` has `local float xl[2048]` and loops for 2048 columns, while the 9B needs 4096 and 12288 columns; (b) batched/prefill Q4_K matmul (Garlic's prompt path is `mm_q4i_rows`/`mm_q3i_rows` and SWAR; none for Q4_K); (c) **any Q6_K kernel** (6.5625 bpw: `ql[128]` + `qh[64]` + `scales int8[16]` + `d` = 210 B per 256; no occurrence in `shaders/` or `engine_maple.inc`); Q4_K_M needs it for 35 tensors totalling 32.6 percent of its bytes; Q5_K needs Q5_K too; (d) the MTP head from GGUF (`blk.32.nextn.*`) re-mapped to Garlic's `mtp.idx` roles; (e) the V-head permutation and fold conventions of section 6.1; (f) engine changes for non-SWAR matrices (`e->swar` is keyed on `fmt==6||fmt==8`, `engine.c#L352`).
- **Exact-repack option for Q4_K into the SWAR kernel (INFERRED):** per 32-weight sub-block the Q4_K value is `s_b*q - m_b` with `s_b = d*sc_b`, `m_b = dmin*mn_b`. The SWAR kernel already has `sum(x8)` per block (it is in `init`), so `dot = dx*(s_b*sum(q*x8) - m_b*sum(x8))`. This is numerically exact apart from the already-present int8 activation quantization, but the per-row-per-block scale and min need FP32 (11-bit mantissa of `d` times 6-bit `sc` needs 17 bits), i.e. 8 B instead of 2 B per 32 weights (about 6 bits/weight if expanded), or in-kernel decode of the 6-bit fields from the original 12 bytes (more ALU). Mechanism and measurement: microbenchmark both on Bonaire for GB/s and VALU ops/weight. That is the proposed fix for the "does Q4_K fit Garlic's engine without requantizing" question; it is engineering work, not a blocker.
- **Owner-decision option (flag, not a default): run Garlic's converter on the Ornith BF16 safetensors** (`Ornith-1.5-9B@489cb97`, which `modal_qwen35_9b.py` accepts unchanged since the tensor names and shapes match; change `REPO`, the `HF` base URL in `convert_9b_q4s.py#L40`, and reuse `vocab_order.npy`/`tokenizer.bin`). Result: a 3880.148 MiB resident Garlic-format model that runs on the existing kernels with no kernel work, **but it is our own requantization**: RTN, uncalibrated, Q3 gate/up (about 16 percent relative RMS weight error on synthetic data, section 3), versus the publisher's imatrix-calibrated Q4_K_M (5501.86 MiB payload, 3636-chunk imatrix). Quality difference between the two is UNKNOWN (no measurement exists); decide using KL divergence/top-1 agreement versus BF16 on Ornith's own eval prompts, computed on BUILD_HOST using `quantized_like_ps4` for the Garlic side. The default recommendation under the owner's rule remains: load the official Q4_K_M (or Q5_K_M) via a Q4_K/Q6_K kernel set.

### 6.4 Ornith-1.5-35B-A3B fit check

- **Shape** (SOURCE, `config.json@10fbf86`): `Qwen3_5MoeForConditionalGeneration`, 40 layers (30 linear_attention + 10 full), hidden 2048, 16 query / 2 KV heads, head_dim 256, **256 experts, 8 per token, expert FFN 512, plus a 512-wide shared expert**, linear heads 16 key / 32 value x 128, vocab 248,320, `mtp_num_hidden_layers 1`. 35,951,822,704 BF16 parameters (HF safetensors metadata). GGUF arch `qwen35moe`, `block_count 41`.
- **Active vs total** (MEASURED from the Q4_K_M header element counts): expert tensors 33.018 B parameters; non-expert 2.488 B. Active per token (8/256 of experts + all non-expert) = **3.519 B**, or **3.011 B** excluding the input-embedding rows (a lookup). Matches the "A3B" name.
- **Official quants** (`ornith-ai/Ornith-1.5-35B-A3B-GGUF`, bytes): Q4_K_M 21,713,463,040; Q5_K_M 25,347,532,544; Q6_K 29,208,731,392; Q8_0 37,802,149,280; BF16 71,066,994,400. Q4_K_M mix: Q4_K 16,353 MB + Q6_K 5,258 MB (expert down matrices Q6_K) + F32 91 MB; embedding Q4_K 286,064,640 B, head Q6_K 417,177,600 B.
- **Smallest published quants found** (HF search over all `Ornith-1.5-35B*` GGUF repos, 59 scanned): unmodified model: `bartowski` IQ2_XXS 10,255,140,512 B = **9780.2 MiB**. Third-party derivatives: abliterated `i1-IQ1_S` 7,484,142,496 B = **7137.4 MiB** (several abliterated/heretic repos), `i1-IQ1_M` 8,239,209,376 B; REAP-pruned variants (a different, pruned model) Q4_K_M 11.4 GB and up.
- **State at 16K FP16 KV / FP32 recurrent** (INFERRED): 10 full layers x 2 KV heads x 256 x 2 x 2 B = 20 KiB/token = **320 MiB**; recurrent 30 x 2 MiB = 60 MiB + conv 2.81 MiB = **62.8 MiB**; total **382.8 MiB**.
- **Verdict (plain): no published quant fits about 7 GB.** Cheapest unmodified: 9780.2 + 382.8 = 10,163 MiB against 7168 (over by 2995 MiB). Cheapest anywhere: 7137.4 + 382.8 = 7520 MiB, over 7168 by 352 MiB with nothing left for scratch, and it is a 1-bit-class quant of an abliterated derivative (quality UNKNOWN, not the same model). A resident-expert design is closed; the remaining option is expert paging from the 500 GB drive: per token 8 experts x 40 layers = 320 expert fetches, each (gate+up Q4_K + down Q6_K) about 1.87 MiB, so about 597 MiB of expert traffic per token plus 1326 MiB resident non-expert, versus a cold-cache worst case. Whether expert reuse across tokens makes that viable is UNKNOWN; settle by logging per-token expert ids over a representative 16K workload and computing hit rate for a given RAM cache. It also needs a new MoE engine: Garlic's only MoE engine (Maple, `PMAP`) has 24 layers, no DeltaNet, no shared expert, and is shape-locked to hidden 2048 / 256 experts / expert width 512 / top-8 (matching on those three, differing on everything else).

---

## 7. Transfer analysis for a Bonsai plugin (PTQ1_0 kept as published)

### 7.1 What PTQ1_0 looks like next to Garlic's codecs (SOURCE `P@43f31f4 ggml-common.h#L238-L244`; MEASURED sizes from Ternary-Bonsai-2-9B header)

PTQ1_0: 128 weights per block = 24 B `qs` (5 trits/byte, 120 values) + 2 B `qh` (4 trits/byte, 8 values) + FP16 scale = 28 B = **1.75 bits/weight**; base-3 packing, no per-weight bit-planes. `Ternary-Bonsai-2-9B-PTQ1_0.gguf` (1,997,486,976 B; header range read): `qwen35`, 32 layers, same dims as Qwen3.5-9B, **no MTP layer**, 202 PTQ1_0 tensors = 1866.4 MiB (including both the 4096 x 248,320 input embedding and the untied output head at 222,494,720 B = 212.2 MiB each) + 225 F32 tensors = 28.0 MiB (including `ssm_alpha`/`ssm_beta` as separate F32 `[4096,32]`, norms, `ssm_a`, conv), `prism.hadamard.block_size = 4096`, explicit sign vectors, `inverse_weight_names = [token_embd.weight]`, `gdn_v_grouped = True`.

### 7.2 Take / replace table

| Garlic mechanism | Carries over? | Why / what changes |
|---|---|---|
| 256-B-aligned flat weights file, GPU prefix then embedding rows then `ids` | **Take** | Layout is codec-agnostic; embedding rows stay row-addressable (`rowbytes` fixed) |
| `model.idx` record (`<QQIIQI`: offset, size, rows, cols, aux offset, fmt) + fmt registry | **Adapt** | Add codec ids (ptq1_0, q4k, q6k); replace the 32-bit `full_mask` with a per-layer array (`engine.h#L139-L155`); carry the Hadamard block size, sign vectors, `gdn_v_grouped` as header fields |
| Row-exact transforms: concat (qkv\|z, gate\|up), q/gate de-interleave, V-head permutation, row padding to the tile | **Take** | PTQ1_0 groups run along the input dimension, so row permutation/concat/padding is lossless; padding rows must decode to exactly zero (ternary zero trit with any scale) |
| Alpha/beta folded into `w_in` as 32+32 Q4 rows | **Replace** | In Bonsai they are separate F32 tensors that must stay F32 (and, being unfolded, consume untransformed activations while PTQ tensors consume `H(Dx)`; INFERRED from the F32 type in the header and the prior note's Hadamard contract) |
| q4s/q3s tile layout and SWAR decode (`spec.h`) | **Adapt** | The tiling/two-rows-per-dword idea carries; the nibble unpack does not. Ternary codes are base-3 (`/3`, `%3` or multiply-by-243 tricks); Garlic has the donor decode in Maple's TQ1_0 kernels (`maple.cl#L1-L95`, `mv_t1`, with a Bonaire-proven layout of 4 rows/group, one row/wave) at 256-wide groups with 54 B blocks; PTQ1_0 is 128-wide with 28 B blocks, so tile/stride constants change. A ternary SWAR could accumulate small int sums in 16-bit fields: per 32-column block sum |q*x8| <= 2*127*32 = 8128 < 2^15, so two rows per `v_mad_i32_i24` still works (INFERRED); three rows per word does not |
| int8 per-32 activation quantization | **Decide** | Not weight requantization but a numerical approximation; keep only if logit drift versus an FP16-activation reference is acceptable (UNKNOWN) |
| Quantizers `quantize_q4`, `quantize_q3` | **Leave** | Forbidden (requantization); also the wrong codec |
| `modal_qwen35_9b.py` BF16-to-intermediate stage | **Leave** | Bonsai arrives already quantized; the only input is the published GGUF |
| Hadamard (signed FWHT, forward on activations; inverse on the embedding row) | **New** | Not in Garlic. TurboQuant's 256-point WHT in `attn_tq.h`/`turboquant.py` is a useful working Bonaire WHT donor but at width 256, not 1024/4096 with explicit signs |
| Embedding-row streaming (`fetch_row`) | **Adapt** | Rows are PTQ1_0 (about 1120 B for width 5120; 4096-wide Bonsai-2-9B rows = 4096/128 x 28 = 896 B), need inverse Hadamard after lookup |
| Output head full-vocab GEMV with frequency-order `ids` | **Take** | Bonsai head is an ordinary untied PTQ matrix: 248,320 rows, no trimming needed; the reorder trick is codec-agnostic and reduces nothing unless the draft head is wanted |
| MTP head conversion (`--mtp`) | **Replace** | Bonsai-2-9B PTQ1_0 has none; the PQ2_0 and 2.5-27B MTP files carry Q4_0/F32 heads that need their own layout; Garlic's draft head is tied to its own checkpoint and Q4 layout |
| TurboQuant 4-bit KV | **Leave** | Constraint says FP16 KV. Keep the allocation structure (block split, lendable region idea is irrelevant headless) but allocate `tokens x 32 KiB` (9B) or `x 64 KiB` (27B) |
| FP32 DeltaNet state/conv (24 or 48 layers) | **Take** | Already FP32 per layer; sizes scale with value heads (27B: 48 x 128 x 128 x 4 = 3 MiB per layer) |
| Allocation ledger as an emitted artifact (named allocations, requested vs aligned bytes) | **Take** | The prior JSON shows the right shape; the builder should emit it and fail the build if the sum exceeds the budget |
| Build-time `swar_tune`/`mm_tune` kernel-variant autotune per shape | **Take** | Keeps per-model divergence out of source |
| Compiled-ISA kernel pipeline (`clang -mcpu=bonaire`, extract `.text`, PKRN) | **Take** | Shapes (`MAX_SEQ`, `GQ_MAX`, head counts) are compile-time constants today; the plugin build must regenerate `kernels.bin` per plugin |
| Host sampling/prefix-snapshot/API machinery | **Out of scope** | Other parts |

### 7.3 Memory arithmetic for the staged roster that this part can ground (INFERRED, resident = payload minus streamed embedding; 16K; FP16 KV; FP32 state; scratch 26.55 MiB)

| Model | Resident weights | KV 16K | State | Sum | Note |
|---|---:|---:|---:|---:|---|
| Garlic 9B (own Q3/Q4) | 3880.1 | 512.0 | 50.25 | 4468.9 | existing kernels; own requant |
| Ornith-1.5-9B Q4_K_M | 4956.2 | 512.0 | 50.25 | 5545.0 | needs Q4_K+Q6_K kernels |
| Ternary-Bonsai-2-9B PTQ1_0 | 1866.4 + 28.0 - 212.2 = 1682.2 | 512.0 | 50.25 | 2271.1 | same graph, only codec changes; no MTP; per-token traffic about 1.76 GB, so ceiling about 100 tokens/s at 176 GB/s and about 48 at Garlic's 85.5 GB/s fraction (INFERRED, ignores Hadamard cost) |
| Bonsai 2.5 27B PTQ1_0 (prior notes: 5705.561 MiB payload, 265.234 MiB embedding) | 5440.3 | 1024.0 | 149.6 | 6640.5 | per-token traffic about 5.70 GB: ceiling 30.9, about 15.0 at 85.5 GB/s |

(The 27B row combines the prior study's payload figures with this part's scratch allowance; its own report owns the derivation.)

### 7.4 The converter generalised as a repeatable "model plugin build"

Garlic's two scripts become one deterministic builder with fixed stages. Everything is derived from the published artifact; no stage re-rounds a weight.

1. **Intake and pin.** Inputs are `(repo, revision, file)` plus sha256 (as Prism publishes in `SHA256SUMS`). The builder reads only headers by HTTP range (Garlic's `hf_tensor` already does this for safetensors; a GGUF header reader like `tools/gguf.py` does the rest) and emits a *source manifest*: tensor name, shape, dtype/codec, byte range. That manifest is the build input and the audit record.
2. **Graph descriptor.** From config/GGUF metadata derive the family record (`qwen35` dense, `qwen35moe` later): layer-type array (not a 32-bit mask), dims, heads, dk/dv, rope dims/theta, EOS ids, Hadamard block size/signs, `gdn_v_grouped`, tied/untied head. Fail on any value the compiled kernel set does not support (Garlic's `head_dim == 256`, `n_heads/n_kv <= 4` shape rejection at `engine.c#L411-L428` becomes a manifest check, not a runtime `fail`).
3. **Role mapping with a per-source convention table** (the part section 6.1 shows is needed): source norm folding (`1+w` present or not), `A` sign/exp, V-head order (HF grouped vs GGUF tiled), q/gate interleave, conv layout. Each entry is an exact transform (permute, concat, widen BF16/F16 to FP32, pad with zero-valued rows) and each is tested by a byte-level or decoded-value round-trip (Garlic's `from_q4s` and `q3s_emulate` tests are the pattern).
4. **Codec repack** (exact only): published codec to the tile layout the kernel set reads. Examples already in the repo: q4i to q4s bit-identical; TQ1_0 to t1p; Q4_K rows verbatim. New: PTQ1_0 to a row-tiled form (28 B blocks preserved), Q4_K/Q6_K to interleaved. Output includes a decoded-value digest per tensor equal to the source's.
5. **Kernel set selection and compile**: from (graph descriptor, codec ids) pick shader templates and compile-time constants, run the Bonaire clang line, emit `kernels.bin`. Kernel set identity (source hash + flags) is recorded in the manifest.
6. **Ledger and gate**: emit the named-allocation ledger (as in `garlic-native-ledger.json`) for target context/KV/state/branch policy and compare with the platform budget (Orbis: grant minus margin; Linux: measured GTT/VRAM budget); fail the build when over.
7. **Verification vectors**: CPU reference outputs for row dot products, one layer, and full logits for fixed prompts (Garlic's `--check`, `maple/check_converted.py`, `maple_ref.py`, `quantized_like_ps4` are the existing instances). Gate: decoded weights equal to the source decode, then per-kernel parity, then logits.

Plugin directory (Garlic already uses this shape for Maple via `engine_model_dir`, `engine.c#L83-L124`: model folder first, package second): `manifest.json` (pins, hashes, graph descriptor), `model.idx`, `weights.bin`, `embed.bin`, `kernels.bin`, `tokenizer.bin`, `ledger.json`, `verify/`. This is a **design** (INFERRED); the existing code covers stages 2-5 for Qwen9B/Maple separately and stage 7 only partially.

**Where Garlic's flow bakes in the model:** `Q3_LAYERS` default, the `KEEP` vocab order, `HF` base URL (L40), `ND = 32768`, `PF_ROWS = 32`, `SWAR_SPLIT_ROWS = 12416` (hard-coded to the DeltaNet input-projection row count), `max_seq == 8192` blocks, `GQ` limits. Each becomes a descriptor field in the plugin build; none is a blocker (per-model divergence is integration work).

---

## 8. Boundary: take / adapt / leave

| Donor | Take | Adapt | Leave |
|---|---|---|---|
| **Garlic converter + format** (`pc/modal_qwen35_9b.py`, `convert_9b_q4s.py`, `q3.py`, `q4.py`, `model.idx`, `mtp.idx`) | Index record format and 256-B aligned file layout; exact relayout functions (`to_q4s`, `from_q4s`, `pad128`); range-read tensor fetch (`hf_tensor`); `--check` style source-vs-output tests; frequency-ordered head with `ids` map; embedding-row file layout | `write_index` to a per-layer type array and codec registry; `pad128` to zero-decoding padding for ternary; `--mtp` to the published MTP form of each model | `quantize_q4`/`quantize_q3` and the whole Modal stage (they requantize); `vocab_order.npy` reuse without recomputing for new tokenizers; HF base URL constants |
| **Garlic engine allocator + ledger** (`engine.c`, `main.c`, `engine_spec.inc`) | Arena discipline with named, aligned allocations; ledger as data; weights read in 32 MiB chunks; embedding `fetch_row` with direct-mapped cache; one-state-per-snapshot policy | Allocation list generated from the plugin ledger; FP16 KV allocation; per-layer type array; Linux backend replaces `sceKernel*` | `reserve_garlic` probe/cap/margin (Orbis-specific; the 4512 MiB result is a property of Orbis, not of the model); TQ4 cache; TurboQuant lend/borrow for voice; UI/margin coupling |
| **Garlic compiled kernels** (`shaders/*.cl`, `kernels.bin`, `pc/gpu.py`) | Bonaire clang line and its two hazard workarounds (no FLAT, no ds128); SWAR 2-rows-per-`mad_i24`; wave64 reductions; per-shape autotune | SWAR decode for ternary/Q4_K; shapes (hidden 4096/5120, 24 Q / 4 KV heads); FWHT | q3s/q4s decode as is for Bonsai; `GQ_MAX = 4` attention assumption for the 27B |
| **Garlic Maple path** (`convert_maple.py`, `maple.cl`, `engine_maple.inc`) | Published-bits-verbatim conversion discipline (TQ1_0, Q4_K kept as published); Bonaire-proven base-3 ternary decode (`mv_t1`) and Q4_K head kernels as direct donors for PTQ1_0 and Q4_K | Group size 256 to 128, block 54 B to 28 B; columns 2048 to 4096/12288; add batched/prefill and SWAR | MoE routing/expert batching (Ornith-35B is a different MoE shape) |
| **Garlic HF package** (`garlic-llm-ps4`) | Nothing executable | Its 21/31-39/43 tokens/s figures as reported anchors only | The PKG as a delivery vehicle (weights are inside the PS4 package; a plugin must be a plain folder) |
| **Maintainer issue threads** (#4, #5, #11, #18) | Their console logs as the only hardware evidence of arena size, MTP size, cycle times | - | The 4.5 GB prose as a physical limit (it is the Orbis grant) |
| **Ornith HF repos** (safetensors, GGUF, quant ecosystem) | Official GGUF Q4_K_M/Q5_K_M as the plugin source; imatrix-calibrated quants as the quality reference; identical tokenizer and tensor names | Convention table (norm fold, A, V-head order); MTP mapping from `blk.32.nextn.*` | Garlic-converter-on-BF16 as a default (owner decision); abliterated/uncensored/REAP derivatives; any 35B quant for the 7 GB target |
| **Prism llama.cpp / MLX runtime** (referenced for PTQ1_0 layout, Hadamard) | PTQ1_0 block definition, decoded-value reference, Hadamard semantics | Port FWHT to wave64 at 1024/4096 with signs | Its Vulkan runtime as the execution path (comparison only) |

---

## 9. Corrections to prior documents (explicit)

1. **`GARLIC.md` conclusion 1 and `MEMORY.md`/`THEORETICAL-LIMITS.md` ("4608 cap is a software policy ... may remain the limiting step"; illustrative arena 4544).** Hardware logs show the OS itself reports `direct memory 4608 MiB` on a Base console and the arena is **4512 MiB**, not 4544. On Base the cap coincides with the OS grant and is not the binding step; it binds only on Pro (5120 reported, 4736 cap, 4704 arena). The qualitative point of the prior reports (do not add the 48 MiB display saving mechanically) stands, and is made stronger: the grant, not the cap, is the ceiling.
2. **`GARLIC.md` line 41 ("reordered/trimmed output rows").** The shipped 9B head is reordered, not trimmed: 248,070 of 248,070 tokens are kept (padded to 248,192 rows). Only the MTP draft uses a 32,768-row prefix. (`LIMITS-EVIDENCE.md` line 33 already says this correctly.)
3. **`THEORETICAL-LIMITS.md` line 45 ("converter defaults preserve the mixed Q3 gate/up matrices").** "Preserve" is correct only for the second script, which repacks a quantization made by the first (Garlic's own RTN from BF16 on Modal). The mixed Q3/Q4 numerics are Garlic's own requantization of Qwen3.5-9B with no calibration data, not a published artifact; it must not be treated as "published quants" in this study.
4. **Server ledger's 256 MiB MTP block** is a reservation; the head's real need is 234.8 MiB (logged: 234 MiB). Not an error in the total but relevant for any exact budget.
5. **Prior Bonsai note's "PTQ Hadamard / grouped GDN"** is reinforced: GGUF sources store V heads in tiled order for every Qwen3.5-family file, as measured on Ornith's `ssm_a`; Garlic's grouped kernels need an exact permutation for all of them.
6. No other prior numbers disagreed: the 3880.148 / 162.5 / 50.25 / 26.55 / 4119.449 / 4475.980 ledger is reproduced and now confirmed at 1 MiB by a hardware log.

---

## 10. What this means for sequence (dependencies and gates only)

1. **Platform before codec.** Garlic's Qwen 3.5 9B format running unchanged on the Linux backend is the only configuration that isolates the platform variable (existing kernels, existing Garlic-format weights). Nothing about the 9B Garlic file needs reconverting for that gate. This comes before any Bonsai codec work because every later gate compares against it.
2. **Ledger builder before any model beyond the first.** The allocation ledger must be emitted by the plugin build (section 7.4 stage 6), because the Orbis arena result (4512 MiB) is not available as a budget oracle under Linux; the Linux budget must be measured (GTT/VRAM placement on the same console) before any ledger is trusted.
3. **Convention table before the second model.** The GGUF-versus-safetensors differences (norm fold, `A` form, V-head order) must be settled before any GGUF-sourced plugin (Ornith Q4_K_M, every Bonsai file) is run through Garlic's grouped kernels; otherwise wrong outputs look like codec bugs. Gate: decoded `ssm_a` and a one-layer output versus a reference.
4. **Codec kernels gate each model, in this order of dependency:** (a) Garlic q4s/q3s (exists) then (b) PTQ1_0 decode plus Hadamard (needed by every Bonsai variant, so it precedes both Bonsai-2-9B and Bonsai 2.5 27B; Bonsai-2-9B comes first because it changes only the codec on the Garlic graph and has no MTP) then (c) Q4_K and Q6_K (needed only by Ornith official GGUF; independent of Bonsai, so it can proceed in parallel with (b) but must not delay it) then (d) shape changes of the 27B (64 layers, GQA 6, 48 value heads) which depend on (b).
5. **FP16 KV and per-layer type array precede any Garlic-engine reuse** for our constraints: TQ4 KV and the 32-bit full-attention mask must be replaced (the first is a constraint violation, the second breaks at 64 layers) before the 27B; the 9B stages can use the 32-layer mask unchanged but must use FP16 KV from the first run to keep results comparable.
6. **Ornith as plugin-repeatability test depends on the convention table and on (c) or on the owner's decision.** If the owner declines the requantizing converter option, Ornith waits for Q4_K/Q6_K kernels; if the owner accepts it, Ornith can follow immediately after step 1 with no new kernels, but its result must not be reported as "published quant" and must be compared with the official Q4_K_M for quality first.
7. **MTP is last, not first.** Garlic's MTP head is tied to Qwen's own checkpoint, Ornith ships different `mtp.*` weights (draft acceptance must be re-measured), and Bonsai-2-9B PTQ1_0 has none. MTP work depends on the base model being numerically verified.
8. **Ornith-35B-A3B is not on the path** until a RAM-fit or expert-paging result exists; no gate depends on it.

---

## 11. Unknowns and what settles each

| Unknown | Mechanism | Measurement that settles it | Proposed fix/default |
|---|---|---|---|
| Quality of Garlic's RTN Q3/Q4 mix versus BF16 and versus imatrix Q4_K_M | No calibration; Q3 error about 1.9x Q4 on synthetic data | KL and top-1 agreement on a fixed prompt set: BF16 vs `quantized_like_ps4` vs Ornith Q4_K_M (runs on BUILD_HOST) | Treat Garlic-format Ornith as an owner-decision comparison point, never a baseline |
| Does int8-activation SWAR hold for ternary Bonsai within tolerance? | Per-32 absmax int8 quantization of Hadamard-transformed activations | Logit KL versus FP16-activation reference on PTQ1_0 | Keep int8 only if drift is within tolerance; else FP16-activation kernel |
| VALU ops/weight and GB/s of Q4_K and Q6_K on Bonaire | Garlic's float-activation Q4_K is about 4 ops/weight | Microbenchmark `mv_q4ki` generalised to 4096/12288 columns, plus an exact-repack SWAR variant | Pick the variant by measured GB/s per weight byte |
| Orbis memory split of the roughly 3.2 GiB outside the app grant | Not logged | Linux `/proc/iomem` or `memblock` dump on the same console after kexec | None needed for Linux planning; matters only for the Orbis fallback |
| Embedding row fetch latency on Linux with a cold cache | `fetch_row` is a synchronous `lseek+read` per token | Prefill rows/s with cold and warm page cache on the 500 GB disk | Keep page cache warm; PTQ1_0 rows are 896 B (Bonsai-2-9B), 212 MiB total |
| `vocab_order.npy` corpus provenance | File only in repo | Ask maintainer or recompute frequencies on a chosen corpus | Reuse for Qwen3.5-vocab models; it only reorders |
| Whether Ornith's MTP acceptance is comparable to Qwen's | MTP weights differ; draft rows are Qwen's frequency order | Drafts kept / tokens per cycle on Ornith prompts | Leave MTP off until the base path is verified |
| Ornith-35B expert reuse | 597 MiB of expert traffic per token cold | Expert-id trace over 16K of real use, cache hit-rate curve | Out of the path until measured |

---

## Files and scratch

- Report: `/path/to/02-GARLIC-9B-FORMAT-LEDGER.md`
- Garlic clone (pinned `0dbdb78`, unchanged): `/tmp/bonsai-feas/garlic-llm`
- Saved headers/configs: `/tmp/bonsai-feas/ornith-meta/` (`orn9-*.hdr.json`, `orn35-q4km.hdr.json`, `tb9.hdr.json`, configs, index files)
- Helper scripts: `/tmp/bonsai-feas/ornith-meta/tools/` (`gguf.py` range-read GGUF header parser, `summ.py` payload summariser, `idx.py` PMQ5 parser, `cmp.py` tensor hash compare, `rt.py` converter round trip)
- Left unverified (light pass, per workflow rule): the 9B-specific GGUF header facts were read once per file, not cross-checked by a second parser; the Neo 4127-vs-4128 MiB difference was not chased; the PKG internal file list was not parsed; no weight value of Ornith or Garlic was dequantized.
