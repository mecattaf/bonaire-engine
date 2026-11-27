> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 04. Bonsai 2.5 27B and Ternary-Bonsai-2-9B: exact inventory, exact codec, numerical contract, references and calibration

27 November 2026. Part 04 of the Bonsai-on-PS4 feasibility study. Evidence: HTTP range reads of eleven published GGUF headers (no weights downloaded; the largest single payload read was a 11 MB tensor), pinned-SHA source reading, one local numpy decoder, Hugging Face API, `gh` for issues and PRs, and arithmetic. Nothing was built on the NAS; nothing ran on a PS4. `gemini-prelude.md` is not cited.

Tags: **MEASURED** (someone ran it; link), **SOURCE** (read in code/config at a pinned SHA; link), **INFERRED** (my arithmetic, shown), **UNKNOWN** (what would settle it).

Pins:

| Item | Pin |
|---|---|
| Prism llama.cpp (`P`) | `PrismML-Eng/llama.cpp@43f31f400c66dd44ce52a044119db77c271fed06` (clone `/tmp/bonsai-feas/prism-llama.cpp`) |
| Bonsai 2.5 27B GGUF repo (`B27`) | `prism-ml/Ternary-Bonsai-2.5-27B-GGUF@28a7093cc25bc151cc2b284c5570f12ce343fdcf` |
| Ternary-Bonsai-2-9B GGUF repo (`B9`) | `prism-ml/Ternary-Bonsai-2-9B-gguf@82265ccc78ddaac4700286a35e9badcc32376dd9` |
| MLX 27B pack (`MLX`) | `prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit@aa432fd0e17612f6684e728d4d3c42b6656bcabb` |
| Qwen3.5-9B config | `Qwen/Qwen3.5-9B@c202236235762e1c871ad0ccb60c8ee5ba337b9a` |
| Garlic (`G`) | `Fanom2813/garlic-llm@0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` (clone `/tmp/bonsai-feas/garlic-llm`) |
| Bonsai-demo | `PrismML-Eng/Bonsai-demo@534484e6ac9a9c2264c9c67f68d272b6d4fd7915` (clone `/tmp/bonsai-feas/bonsai-demo`) |

Reproducibility: header parser and analysis scripts are in the session scratchpad (`.../scratchpad/s/gguf_hdr.py`, `an.py`, `stats.py`, `dec.py`); parsed header JSONs for all eleven files are beside them. Header JSONs were not written into the study folder (it is another session's).

---

## 0. Answer first

1. **Bonsai 2.5 27B PTQ1_0 is, byte for byte, the file the prior notes describe, and the prior notes' tensor totals are right.** 851 tensors, 5,982,713,856 B of tensor payload (5705.5605 MiB) plus a 11,120,992 B header = 5,993,834,848 B (MEASURED, range read of `B27`). 402 PTQ1_0 matrices carry 5,605.47 MiB; 449 F32 tensors carry 100.09 MiB. **Bytes a decode step must read, excluding the embedding table (rows are fetched singly): 5,704,595,456 B = 5.30 GiB**, of which the full 248,320-row output head is 278,118,400 B (4.9%), FFN 65.6%, DeltaNet projections 21.2%, full-attention projections 6.4%, F32 alpha/beta 1.65%. Per generated token the recurrent state adds 313.8 MB read+write, and the FP16 KV cache adds 65,536 B per context position read (1.0737 GB at 16K). INFERRED totals in section 2.

2. **PTQ1_0 is confirmed, with one nuance on "5 trits per byte".** 128 weights per 28-byte block: 24 bytes `qs` at 5 base-3 digits per byte (120 weights), 2 bytes `qh` at 4 digits per byte (8 weights), then the FP16 scale **last**. Digit order is interleaved, not consecutive (16-byte stage: byte j holds elements 16t+j; 8-byte stage: elements 80+8t+j; `qh`: 120+2t+h). Weight = (trit-1) x d, trit in {0,1,2}, no sign bit, no bias. I wrote an independent numpy decoder from the C source, decoded the same tensors from the **PTQ1_0 and PQ2_0 files**, and the trit codes and the FP16 scale bits are **identical** on all four tensors tried (two 9B tensors of 4.2 M and 50.3 M trits, two 27B tensors of 5.2 M and 89.1 M trits). MEASURED. So the published PQ2_0 and PTQ1_0 files carry the same ternary weights and PTQ1_0 is an exact repack of PQ2_0 (this matters for the 9B, whose MTP head only ships on PQ2_0; section 8).

3. **The Hadamard contract differs between the two models and the prior notes should not generalise from the 27B.** 27B: block **1024**, sign widths [5120, 6144, 17408], 401 folded tensors plus latent token embedding with inverse transform. **9B: block 4096**, sign widths [4096, 12288], 201 folded tensors plus the same inverse-embedding rule. Transform name, axis (`input-last-dimension`), sign mode (`explicit`), version (1) and `gdn_v_grouped=true` are identical (MEASURED, header diff). The 27B sign vectors are **bit-identical to Bonsai 2 27B's** (MEASURED, compared metadata arrays), so Bonsai 2 community benchmarks are valid shape-and-arithmetic proxies for 2.5.

4. **Ternary-Bonsai-2-9B is the same graph shape as Garlic's Qwen3.5-9B, but "only the codec differs" is refuted.** Every shape field matches Qwen3.5-9B's config and Garlic's engine parameters (section 12). What else changes: the folded weights need a **4096-wide signed block Hadamard on activations** (new op), the GDN V-head order is "tiled" in the GGUF (Garlic uses grouped), alpha/beta are separate F32 projections (Garlic fuses `b|a` into one quantized input matrix), the output head is the full 248,320 rows (Garlic trims to 248,070 padded to 248,192), norms are final multipliers, and the packing needs a new trit decode kernel. All are integration work, none is a blocker. 9B PTQ1_0 is 1,986,447,360 B of tensors; **1,763,952,640 B per decode step**.

5. **The central performance fact is not bandwidth, it is decode ALU.** Published community runs of the same architecture on wave64 GCN with generic Prism Vulkan shaders (RX 580: 5.50 tok/s PTQ1_0; RX 570 with a LUT decode: 7.15) use only 12 to 20% of memory bandwidth, while NVIDIA/RDNA2 reach 50 to 70% (MEASURED, section 9). At 1.75 bit/weight a PS4 has 921.6 G lane-ops/s against 790 G weights/s at 100% bandwidth, so **anything above about 1.2 to 2.3 VALU ops per weight is ALU-bound** (INFERRED, section 10). Part 05 designs the kernel; this report supplies the exact numbers it must hit and the calibration data.

6. **MTP is cheap for the 27B and relatively expensive for the 9B.** 27B MTP file = trunk + one full-attention block with Q4_0 matrices (238,983,168 B = 227.912 MiB, MEASURED), unfolded (no Hadamard), sharing the trunk's full output head. Per draft step: 239.0 MB + 278.1 MB head = 517 MB = 9.1% of a trunk pass. 9B MTP head = 258,557,952 B Q8_0, shipped **only** on the PQ2_0 file, and a draft step is 27% of a 9B trunk pass (head 222.5 MB + block 258.6 MB vs 1764 MB). No acceptance rate is published for either official head; the one published acceptance number is 61.2% for a community Bonsai 2 27B head on a BC-250 (section 8). Speculative verification on a recurrent trunk needs state rollback: snapshot planes of 144 MiB (27B) / 48 MiB (9B) each, or replay.

---

## 1. Published files and exact tensor inventory

### 1.1 Bonsai 2.5 27B: every variant (MEASURED, header range reads of `B27`)

| File | File bytes | Tensors | Types | Tensor payload B | Hadamard names |
|---|---:|---:|---|---:|---:|
| PTQ1_0 | 5,993,834,848 | 851 | 402 PTQ1_0, 449 F32 | 5,982,713,856 | 401 fwd + 1 inv |
| PTQ1_0-mtp | 6,232,818,944 | 866 | 402 PTQ1_0, 8 Q4_0, 456 F32 | 6,221,697,024 | 401 fwd + 1 inv |
| PQ2_0 | 7,253,354,848 | 851 | 402 PQ2_0, 449 F32 | 7,242,233,856 | 401 + 1 |
| PQ2_0-mtp | 7,492,338,944 | 866 | 402 PQ2_0, 8 Q4_0, 456 F32 | 7,481,217,024 | 401 + 1 |
| Q2_0 | 7,673,194,848 | 851 | 402 Q2_0, 449 F32 | 7,662,073,856 | 401 + 1 |
| Q2_0-mtp | 7,912,178,944 | 866 | 402 Q2_0, 8 Q4_0, 456 F32 | 7,901,057,024 | 401 + 1 |
| mmproj Q8_0 / BF16 | 629,246,976 / 931,145,856 | not parsed | vision tower, not needed | | |

Header (GGUF metadata + tensor table + alignment) is 11,120,992 B for the 851-tensor files and 11,121,947 B for the MTP files; this is the data offset. File sizes are the HF tree sizes ([tree](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/tree/28a7093cc25bc151cc2b284c5570f12ce343fdcf)); tensor payload + data offset reproduces them exactly (5,982,713,856 + 11,120,992 = 5,993,834,848). Block sizes used: PTQ1_0 28 B/128, PQ2_0 34 B/128, Q2_0 18 B/64, Q4_0 18 B/32 ([ggml-common.h#L205-L244](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-common.h#L205-L244)).

The three non-MTP files hold the same ternary weights (the PTQ1_0/PQ2_0 equality is measured in section 3.3; Q2_0 has group 64 scales and was not compared).

### 1.2 Bonsai 2.5 27B PTQ1_0: totals by role (MEASURED header; sums are mine)

Metadata (SOURCE, `B27` PTQ1_0 header): `general.architecture=qwen35`, `block_count=64`, `embedding_length=5120`, `feed_forward_length=17408`, `attention.head_count=24`, `head_count_kv=4`, `key_length=value_length=256`, `rope.dimension_count=64`, `rope.dimension_sections=[11,11,10,0]`, `rope.freq_base=1e7`, `layer_norm_rms_epsilon=9.99999997e-7`, `ssm.conv_kernel=4`, `ssm.state_size=128`, `ssm.group_count=16`, `ssm.time_step_rank=48`, `ssm.inner_size=6144`, `full_attention_interval=4`, `context_length=262144`, vocab 248,320 (`tokenizer.ggml.model=gpt2`, `pre=qwen35`), `general.file_type=143`. The card's base is `Qwen/Qwen3.8-27B`; the GGUF architecture is `qwen35` (HF tags on `B27`).

| Role | Count | Type | Shape per tensor (ne0 x ne1, ne0 = input) | Bytes total | MiB |
|---|---:|---|---|---:|---:|
| Token embedding | 1 | PTQ1_0 | 5120 x 248320 | 278,118,400 | 265.234 |
| Output head (untied) | 1 | PTQ1_0 | 5120 x 248320 | 278,118,400 | 265.234 |
| Output norm | 1 | F32 | 5120 | 20,480 | 0.020 |
| Block pre-norm / post-attention norm | 64 + 64 | F32 | 5120 | 1,310,720 each | 1.250 each |
| DeltaNet qkv projection | 48 | PTQ1_0 | 5120 x 10240 (q 2048, k 2048, v 6144) | 550,502,400 | 525.000 |
| DeltaNet z (gate) projection | 48 | PTQ1_0 | 5120 x 6144 | 330,301,440 | 315.000 |
| DeltaNet out projection | 48 | PTQ1_0 | 6144 x 5120 | 330,301,440 | 315.000 |
| DeltaNet alpha / beta | 48 + 48 | **F32** | 5120 x 48 | 47,185,920 each | 45.000 each |
| DeltaNet conv1d | 48 | F32 | 4 x 10240 | 7,864,320 | 7.500 |
| DeltaNet A / dt bias | 48 + 48 | F32 | 48 | 9,216 each | 0.009 each |
| DeltaNet gated norm | 48 | F32 | 128 | 24,576 | 0.023 |
| Attn q+gate projection | 16 | PTQ1_0 | 5120 x 12288 (per head: 256 q then 256 gate) | 220,200,960 | 210.000 |
| Attn k / v projection | 16 + 16 | PTQ1_0 | 5120 x 1024 | 18,350,080 each | 17.500 each |
| Attn out projection | 16 | PTQ1_0 | 6144 x 5120 | 110,100,480 | 105.000 |
| Attn q-norm / k-norm | 16 + 16 | F32 | 256 | 16,384 each | 0.016 each |
| FFN gate / up | 64 + 64 | PTQ1_0 | 5120 x 17408 | 1,247,805,440 each | 1190.000 each |
| FFN down | 64 | PTQ1_0 | 17408 x 5120 | 1,247,805,440 | 1190.000 |
| **Total tensor payload** | 851 | | | **5,982,713,856** | **5705.561** |

Layer map (SOURCE: [qwen35.cpp#L17-L23](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L17-L23)): layer i is recurrent when `(i+1) % 4 != 0`, so layers 3, 7, ..., 63 are full attention (16) and 48 are DeltaNet. Bytes per row for the embedding: 5120/128 x 28 = **1,120 B**.

Counts that matter downstream (INFERRED from the table): ternary weights excluding the embedding 25,598,361,600; F32 gate weights (alpha+beta) 23,592,960; **MACs per decoded token 25,621,954,560, FLOPs 51.24 G**. Trit entropy is balanced: -1/0/+1 fractions 0.346/0.328/0.346 on a 27B sample (MEASURED, my decode of `blk.63.ffn_down`), so there is no sparsity to exploit.

### 1.3 Variant sizing by role (MEASURED sums)

| Variant | Tensor payload | Embedding | Decode bytes/token (no embedding) |
|---|---:|---:|---:|
| PTQ1_0 | 5,982,713,856 (5705.56 MiB) | 278,118,400 | 5,704,595,456 (5440.33 MiB) |
| PQ2_0 | 7,242,233,856 (6906.73 MiB) | 337,715,200 | 6,904,518,656 (6584.66 MiB) |
| Q2_0 | 7,662,073,856 (7307.12 MiB) | 357,580,800 | 7,304,493,056 (6966.11 MiB) |

PQ2_0 and Q2_0 do not fit the roughly 7 GB budget with a 16K FP16 cache (section 6); PTQ1_0 is the only 27B packing that does.

### 1.4 MTP variant: what is added (MEASURED; diff of PTQ1_0 vs PTQ1_0-mtp)

Trunk tensors are unchanged in name, shape and type (all 851 common names compared; metadata differs only in `block_count` 64 to 65 and `nextn_predict_layers=1`). Fifteen tensors are added as layer 64:

| Tensor | Shape | Type | Bytes |
|---|---|---|---:|
| `blk.64.nextn.eh_proj` | 10240 x 5120 | Q4_0 | 29,491,200 |
| `blk.64.attn_q` (q+gate) | 5120 x 12288 | Q4_0 | 35,389,440 |
| `blk.64.attn_k`, `attn_v` | 5120 x 1024 each | Q4_0 | 2,949,120 each |
| `blk.64.attn_output` | 6144 x 5120 | Q4_0 | 17,694,720 |
| `blk.64.ffn_gate`, `ffn_up`, `ffn_down` | 5120x17408 / 17408x5120 | Q4_0 | 50,135,040 each |
| 7 F32 vectors (`enorm`, `hnorm`, `shared_head_norm`, `attn_norm`, `post_attention_norm`, `q_norm`, `k_norm`) | 5120 / 256 | F32 | 20,480 x5 + 1,024 x2 |
| **Total added** | | | **238,983,168 B = 227.912 MiB** |

The MTP block is **not** in `prism.hadamard.weight_names` (all 401 names are trunk tensors), so its Q4_0 matmuls run in the primal basis with no signs or FWHT. It carries no draft head of its own: logits use the trunk's Hadamard-folded `output.weight` through `build_lora_mm`, normalized with `nextn.shared_head_norm` (SOURCE: [qwen35.cpp#L1066-L1100](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L1066)). An optional FR-Spec-style trimmed draft head (`nextn.draft_head` + `draft_head_ids`) is supported by the loader but **no published GGUF contains it** (no such tensor in either parsed MTP file). Head provenance: initialised from Qwen3.8-27B's own MTP head via Unsloth's UD-Q4_K_M conversion and fine-tuned by Prism ([NOTICE.txt](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/NOTICE.txt)).

MTP graph (SOURCE, [qwen35.cpp#L706-L1100](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L706)): input = embedding row of the last token (with the same inverse Hadamard as the trunk) and the trunk's post-`output_norm` hidden state `h`; `concat(RMS(tok_embd; enorm), RMS(h; hnorm))` (order: embedding first, then hidden) -> `eh_proj` (10240 -> 5120) -> one full-attention block (same Q+gate / Q-norm / K-norm / MRoPE / sigmoid gate as trunk full layers, own KV cache layer) + SwiGLU FFN with residuals -> `shared_head_norm` -> trunk head.

---

## 2. Bytes and FLOPs per decoded token (INFERRED from section 1; arithmetic shown)

27B PTQ1_0, one sequence, batch 1:

| Term | Bytes per token | Derivation |
|---|---:|---|
| Weights (no embedding) | 5,704,595,456 | section 1.3 |
| Embedding row | 1,120 | 5120/128 x 28 |
| DeltaNet matrix state read+write | 301,989,888 | 2 x 48 layers x 48 heads x 128 x 128 x 4 B (144 MiB each way) |
| Conv state read+write | 11,796,480 | 2 x 48 x 10240 x 3 x 4 B (5.625 MiB each way) |
| KV read at context n | 65,536 x n | 16 layers x 4 kv heads x 256 x 2 B x 2 (K and V) |
| KV write | 65,536 | one position |
| Total at n = 0 | 6,018,383,360 | weights + state r/w |
| Total at n = 16,384 | 7,092,125,184 | + 1,073,741,824 KV read |

Peak-bandwidth ceilings at 176 GB/s: n = 0: 29.2 tok/s; n = 16K: 24.8 tok/s (INFERRED; the 176 GB/s figure is the task's). Every FP32 state byte is mandatory under the owner's constraint.

FLOPs per token: 51.24 G for projections and head; attention QK+AV = 16 layers x 24 heads x 256 x 4 x n = 393,216 n flops (6.44 G at 16K, +12.6%); delta rule ~ 48 layers x 48 heads x 16,384 x ~7 = 0.26 G; Hadamard 2.17 M activation elements x ~12 ops = 26 M (negligible, section 5.4). Prefill at a PS4's 18 CU x 64 x 2 x 800 MHz = 1.843 TFLOPS peak (800 MHz is the public Liverpool figure, not re-verified here) is at most 36 tok/s in the 27B's projection arithmetic, so a realistic sustained 50% gives about 18 tok/s (INFERRED).

9B PTQ1_0 (same method; section 12.2): weights 1,763,952,640 B; state r/w 100,663,296 B + conv 4,718,592 B; KV 32,768 B/position (8 attention layers); 7,929,331,712 ternary weights + 6,291,456 F32 gate weights = **15.87 GFLOP/token**.

---

## 3. PTQ1_0 pinned exactly

### 3.1 Layout (SOURCE)

[`block_ptq1_0`, ggml-common.h#L234-L245](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-common.h#L234-L245):

```
struct block_ptq1_0 {        // QK_PTQ1_0 = 128, 28 bytes, 1.75 bits/weight
    uint8_t qs[24];          // 5 trits per byte -> 120 weights
    uint8_t qh[2];           // 4 trits per byte ->   8 weights
    ggml_half d;             // FP16 scale, LAST (bytes 26..27, little endian)
};
```

Group scale is per 128 **input** elements of one row (row-major, rows = output features; ne0 is the input dimension, so a 5120-input row is 40 blocks = 1,120 B). Codec generalises upstream TQ1_0 (type 34) whose scale is per 256 and whose `qs` is 48 B; stages are `{32,16,8}` ([ggml-quants.c#L2319-L2405](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-quants.c#L2319-L2405)). Of the stages only 16 and 8 fit in 24 bytes (32 does not), so:

| Source | Elements it carries (e = position within the 128-block) |
|---|---|
| `qs[j]`, j = 0..15, trit level t = 0..4 | e = 16t + j |
| `qs[16+j]`, j = 0..7, level t = 0..4 | e = 80 + 8t + j |
| `qh[h]`, h = 0..1, level t = 0..3 | e = 120 + 2t + h |

Digit extraction (identical in C dequant, GLSL accessor and MLX codec): level t of byte v is `((v * 3^t) & 0xFF) * 3 >> 8`, value in {0,1,2}; the **first** (t = 0) trit is the most significant base-3 digit. The encoder stores `ceil(q * 256 / 243)` so digit extraction by multiply-by-3 recovers exactly. Weight = (trit - 1) x d. [GLSL accessor, ptq1_0.glsl](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/ptq1_0.glsl); [independent MLX transcode, codec.py#L33-L46](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/codec.py#L33).

Verdict on the question asked: **"base-3, 5 trits per byte, 28 bytes per 128 weights" is confirmed with the qualifier that 8 of the 128 weights use 4-trit bytes (`qh`) and the FP16 scale occupies the last two of the 28 bytes.** (24 x 5 + 2 x 4 = 128.) 24+2+2 = 28 B -> 1.75 bpw; the cards quote 1.76 because F32 tensors and metadata are included.

### 3.2 Scale type and placement; sign handling

Scale: one FP16 per 128 weights, little-endian at bytes 26..27, non-negative in every block sampled (MEASURED, below). There is **no sign bit and no bias**: sign comes from the trit (0 -> -d, 1 -> 0, 2 -> +d). The Vulkan float mat-vec evaluates `sum_e w_e y_e = d (sum_e trit_e y_e - sum_e y_e)` and gathers the activation sum once ([mul_mat_vec_ptq1_0.comp](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/mul_mat_vec_ptq1_0.comp)); MLX uses scale = d, bias = -d. The CUDA/Vulkan integer-dot path quantizes **activations** to q8_1, which is an additional approximation not part of the published weight contract; on a GFX7 target it is not reachable (Prism requires `integerDotProduct4x8BitPackedSignedAccelerated`, [ggml-vulkan.cpp#L4357](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L4357); Bonaire has no DP4A, INFERRED from the ISA generation; RADV's actual report on gfx7 UNKNOWN, settled by `vulkaninfo` on the Slim). Owner choice if ever wanted; not a default.

### 3.3 Measured decode (MEASURED, my numpy decoder, range-read tensors)

Method: read one tensor's bytes from the PTQ1_0 file and the same tensor from the PQ2_0 file by HTTP range, decode both with independent code written from the C source (PTQ: stages 16/8 + qh; PQ2: byte j/4, shift 2(j%4), value q-1), compare.

| Tensor | Blocks | Trit codes equal | Scale bits equal | Scale min / max | zero / negative / subnormal scales |
|---|---:|---|---|---|---|
| 9B `blk.3.attn_k` (4096x1024) | 32,768 | yes | yes | 0.00394 / 0.03976 | 0 / 0 / 0 |
| 9B `blk.31.ffn_down` (12288x4096) | 393,216 | yes | yes | 0.00710 / 0.04892 | 0 / 0 / 0 |
| 27B `blk.3.attn_k` (5120x1024) | 40,960 | yes | yes | 0.00817 / 0.03574 | 0 / 0 / 0 |
| 27B `blk.63.ffn_down` (17408x5120) | 696,320 | yes | yes | 0.00637 / 0.05255 | 0 / 0 / 0 |

PQ2_0 code value 3 (+2) never occurs (0 occurrences). Caveat: four tensors out of 851, not every tensor; extending to all tensors is a bounded job for compute (settles "PTQ1_0 == PQ2_0 everywhere"). Garlic's `h2f` flushes denormal halves to zero ([common.h#L139](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/common.h#L139)); no sampled scale is subnormal, but a full scan of all scale bytes is cheap and should gate reuse of that helper (UNKNOWN for the unsampled tensors).

---

## 4. The normalized signed Sylvester-Walsh-Hadamard transform

### 4.1 What is stored and what is applied (SOURCE + MEASURED metadata)

Rule ([llama-model.cpp#L2184-L2186 comment](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2184)): a folded weight is `W_f = W D H`, with D = diag(+/-1) and H the normalized Hadamard of size `block_size`, H H = I, D D = I, so `W x = W_f (H (D x))`. The graph applies **D first, then H**, to the matmul **input**, blockwise along the last (input) dimension.

H is the Sylvester matrix `H[r][c] = (-1)^{popcount(r & c)} / sqrt(block)`, natural (Hadamard) order, scale 1/32 for block 1024 and 1/64 for 4096 ([llama-model.cpp#L2352-L2366](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2352); `scale = 1/sqrt(src->ne[0])` in [ggml_vk_fwht, ggml-vulkan.cpp#L7313](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L7313)). A width W activation is reshaped to `[block, W/block]` and each block is transformed independently; the signs are one vector per **width**, not per tensor: every tensor whose input width is 5120 shares one 5120-sign vector, etc. ([llama-model.cpp#L2378-L2410](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2378)). Signs are stored in metadata as `prism.hadamard.sign_values` (concatenated by width order of `sign_widths`), values validated to be exactly +/-1 ([llama-model.cpp#L2127-L2160](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2127)).

| Field | 27B (`B27`) | 9B (`B9`) |
|---|---|---|
| `prism.hadamard.version` | 1 | 1 |
| `block_size` | **1024** | **4096** |
| `transform` / `axis` / `sign_mode` | normalized-sylvester-walsh-hadamard / input-last-dimension / explicit | same |
| `sign_widths` | [5120, 6144, 17408] (28,672 signs) | [4096, 12288] (16,384 signs) |
| `weight_names` (forward-folded) | 401 = all 402 PTQ tensors except `token_embd` | 201 = all 202 PTQ tensors except `token_embd` |
| `inverse_weight_names` | `token_embd.weight` | `token_embd.weight` |
| `gdn_v_grouped` | true | true |
| MTP block | not folded | (9B MTP head: Q8_0, not folded; same name list as base) |

Widths of 5120/6144/17408 are 5/6/17 blocks of 1024; 4096/12288 are 1/3 blocks of 4096. The 9B whitepaper agrees: "block width 512 for the 2B and 4B, 4096 for the 9B" ([Bonsai 2 small whitepaper, Table 1](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/bonsai-2-small-whitepaper.pdf)) while the 27B paper says "n = 1024" ([bonsai-2-27b-whitepaper.pdf, section 2.4](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/bonsai-2-27b-whitepaper.pdf)). **A backend must read block size per model, not hardcode 1024; the MLX loader accepts 512/1024/2048/4096 ([runtime.py#L169](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L169)) and Prism's Vulkan FWHT pipelines cover 64..8192 ([ggml-vulkan.cpp#L7256](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L7256)).**

### 4.2 Which tensors and which activations

Forward transform (D then H) is applied to the input of: DeltaNet qkv and z (one shared transformed copy of the normalized block input), DeltaNet out (input = gated-normed recurrence output, 6144), attention q+gate, k, v (one shared copy), attention out (6144), FFN gate and up (one shared copy of the post-attention-normed input), FFN down (input = silu(gate) * up, 17408), and the output head (input = `output_norm(h)`). The transform is memoised per (input tensor, rotation) so siblings reuse it ([build_hadamard_input, llama-graph.cpp#L1684-L1712](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L1684)). **Not** transformed: F32 `ssm_alpha`/`ssm_beta` (they read the plain normalized input; they are not in the manifest). Embedding: inverse order, **H first then D**: `row_primal = D (H z)` after decoding the latent row ([build_embd_rows, llama-graph.cpp#L2676-L2690](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L2676)).

`ssm_out` special case (`gdn_v_grouped=true`): the recurrence output arrives in llama.cpp's tiled V-head order `[hd=128, nk=16, rep=3]` (head index = k + 16 r); the folded `ssm_out` was folded in grouped order `[hd, rep, nk]`, so the graph permutes the 6144-vector tiled -> grouped **before** applying D and H ([build_hadamard_input perm, llama-graph.cpp#L1696-L1707](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L1696); [set_gdn_v_perm, llama-model.h#L692](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.h#L692)). For the 9B the same flag holds with 32 V heads over 16 K heads (rep 2).

### 4.3 Where it is fused (SOURCE) and what it costs

Prism lowers `mul_mat(rot, x)` with hint `SRC0_IS_HADAMARD` to a shader butterfly (`fwht.comp`) when the input is F32/F16 contiguous; the dense `rot` tensor is still allocated (F32 block x block: **4 MiB for 1024, 64 MiB for 4096**, per backend buffer type; [llama-model.cpp#L2352-L2370](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2352)). The sign multiply is fused into the FWHT's load by `fwht_signed_f32` (pattern MUL -> RESHAPE -> MUL_MAT, [ggml_vk_can_fuse_fwht_signed, ggml-vulkan.cpp#L7326](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/ggml-vulkan.cpp#L7326)). [fwht.comp](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/fwht.comp): each lane holds N/BLOCK_SIZE registers; first log2(BLOCK_SIZE) stages use `subgroupShuffleXor`, the remaining stages are register butterflies; `reg = x * sign * scale` on load. A custom backend needs no dense matrix.

Cost: per layer 4 transforms over 5120 + 6144 + 5120 + 17408 = 33,792 elements; 64 layers + head + embedding = 2,172,928 elements per token, x about 12 ops (10 butterfly adds + sign + scale) = 26 M lane-ops, against 25.6 G weights x >= 2 ops: **about 0.05%**. For the 9B the butterfly has 12 stages instead of 10 but the same order of cost. Not an optimisation target; correctness fixtures matter.

---

## 5. MLX runtime: layout and what it expands (SOURCE)

Files: `runtime/{runtime,codec,artifact,vision_artifact,mtp_artifact}.py`; pins `mlx==0.32.0`, `mlx-lm==0.31.3`, `mlx-vlm==0.6.3`; the MLX pack is exported from the **PQ2_0** file ([README, MLX section](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/README.md)).

- **Codec** ([codec.py](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/codec.py)): PQ2_0 -> `uint32` words reinterpreting the same 32 `qs` bytes (element 16w+lane at bit 2 lane: PQ2_0's `byte j/4, shift 2 (j%4)` equals this, so it is a zero-copy view), scales = FP16 d, biases = -d. PTQ1_0 -> decode the digits in the order 16-byte stage (5 levels), 8-byte stage (5), 2-byte tail (4), pack to 2-bit codes. **Expansion:** 36 B per 128 weights (32 code + 2 scale + 2 bias) versus 28: +28.6% resident, about 1,602 MiB over PTQ1_0 for the 27B (INFERRED: 5605.47 MiB x 8/7 - 5605.47). It is an oracle, not a PS4 representation.
- **Transform** ([runtime.py#L82-L95](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L82)): `mx.hadamard_transform(x.reshape(-1, block), scale=1/sqrt(block))` in FP32 with signs multiplied before (forward) or after (inverse); result cast back to the activation dtype (**FP16 by default**, a numerical difference from Prism's F32 activations). Shared-rotation linking for QKV/Z, Q/K/V, gate/up requires identical signs and block ([runtime.py#L29-L80](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L29)).
- **Embedding**: dequantizes only the selected rows (`weight[indices]`) then inverse transform ([runtime.py#L102-L118](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L102)).
- **Head-order permutation (the most useful part for a port):** `vperm(unit)` reshapes `arange(nv*unit)` as `(nv/nk, nk, unit)` and transposes to `(nk, nv/nk, unit)`: **tiled (GGUF) -> grouped (HF/MLX)** ([runtime.py#L252-L277](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L252)). Applied to: the V rows of `attn_qkv` (rows after the first 2 x nk x hk = 4096), all rows of `attn_gate` (z), `ssm_alpha`, `ssm_beta`, `ssm_a`, `ssm_dt.bias`, and the V channels of `ssm_conv1d`; the `ssm_out` input is handled by the folded `gdn_v_grouped` assumption. It is a lossless row permutation (also of the scale rows). `ssm_a` is stored negative in the GGUF (`-exp(A_log)`); MLX takes `log(-a)` ([runtime.py#L330-L333](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit/blob/aa432fd0e17612f6684e728d4d3c42b6656bcabb/runtime/runtime.py#L330)); Garlic's `delta_step` wants the negative form directly (`exp(A*softplus)`), so it needs no conversion.
- **What it does not do for the numerical contract:** pinned `mlx-lm` normalizes Q/K by RMS-plus-scale, Prism by L2 with epsilon (section 6); MLX uses FP16 activations. Use MLX for codec, layout and transform checks, Prism for the numeric control.

MLX numbers: 21.7 tok/s decode, 348 tok/s pp512 on an M5 Pro versus 30.2 and 416 for llama.cpp PQ2_0 on the same machine; mean KL vs llama.cpp 4e-6 to 3e-5 per chunk, same top token at all 1,020 positions checked ([README](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/README.md)).

---

## 6. The full numerical contract a new backend must reproduce

All sources are [qwen35.cpp @P](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp) unless noted. Activations F32. Dimensions given for 27B (9B in parentheses).

**Embedding.** `h0 = D5120 (H1024 z_tok)` where `z_tok` = decoded PTQ1_0 row (1,120 B; 9B: `D4096 (H4096 z)`, 896 B per row).

**Per block i** (`il`): `r = h; x = RMSNorm(h; w_attn_norm); y = mixer(x); h = r + y; r2 = h; x2 = RMSNorm(h; w_post_norm); h = r2 + FFN(x2)`.

- **RMSNorm** (all norms, including per-head Q/K norms): `x * rsqrt(mean(x^2) + eps) * w`, eps = 9.99999997e-7 (stored as `layer_norm_rms_epsilon`), `w` used as a **final multiplier** (the GGUF holds the folded value: measured `blk.0.attn_norm` mean 0.9705, `output_norm` mean 1.936, `blk.3.attn_q_norm` mean 1.237, `ssm_norm` mean 0.862, MEASURED by range-reading the F32 vectors; do not add 1 again). `post_attention_norm.weight` has minimum 0 in layer 0 (so exact zeros exist).
- **FFN:** `a = H(D x2)` (one shared transform), `g = W_gate a`, `u = W_up a`, `s = silu(g) * u`, `out = W_down H(D17408 s)`. SiLU(g) = g / (1 + exp(-g)).
- **Full attention (layers 3, 7, ..., 63):** `a = H(D5120 x)`; `qg = W_q a` (12288 = 24 heads x [256 q | 256 gate], interleaved per head), `k = W_k a` (4 x 256), `v = W_v a`. Per head: `q = RMSNorm256(q; q_norm)`, `k = RMSNorm256(k; k_norm)`; **RoPE on the first 64 dims of each 256-dim head, NEOX/half-split pairing (dim j with j+32), theta base 1e7**; `v` unrotated. K (post-norm, post-RoPE) and V stored FP16. Scores `q.k / sqrt(256)` (`kq_scale = 1/sqrt(n_embd_head)`), causal softmax, 24 query heads over 4 KV heads (ratio 6, query head h uses KV head h/6). Output `o = attn * sigmoid(gate)` (gate from the same `qg`), `y = W_o H(D6144 o)`.
  - **rope sections [11,11,10,0]:** IMRoPE ([ggml-cpu ops.cpp mrope cache, #L6346-L6400](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/ops.cpp#L6346)) picks the position channel by `sector % 3` with sector = pair index mod 32 (sections sum 32). For text tokens Prism feeds three equal position channels and the fourth 0 ([llm_graph_input_mtp_chain, qwen35.cpp#L663](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L663)), so **for text-only the rotation reduces to plain NEOX RoPE over 64 dims with theta 1e7**; sections matter only for image/video tokens (INFERRED from the code, one-hop).
- **DeltaNet (layers with (i+1)%4 != 0):**
  1. `a = H(D5120 x)`; `qkv = W_qkv a` (10240 = q 16x128, k 16x128, v 48x128), `z = W_z a` (6144); `beta_raw = W_beta x`, `alpha_raw = W_alpha x` (F32, 48 each, **plain x, not a**).
  2. Causal depthwise conv, kernel 4: for each of 10240 channels `y_t = sum_{i=0..3} w[c][i] * s[t+i]` where `s` is the oldest-first window of `[state(3), inputs]` (tap 3 multiplies the current input; Garlic's `conv_silu` has the same tap order), then SiLU. State = last 3 raw inputs per channel, F32, zero at sequence start ([ggml_compute_forward_ssm_conv_f32, ops.cpp#L10241-L10290](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-cpu/ops.cpp#L10241); [qwen35.cpp#L521-L535](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L521)). `w` layout `[channel][4]` (ne0 = 4).
  3. Split conv output into q (2048), k (2048), v (6144). **L2-normalize q and k per 128-vector: `x / max(sqrt(sum x^2), eps)` with eps = 1e-6** ([qwen35.cpp#L570-L576](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L570); [l2_norm.comp#L42](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/l2_norm.comp#L42)); `q *= 1/sqrt(128)` ([delta-net-base.cpp#L45](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/delta-net-base.cpp#L45)). The code comment states Prism deliberately keeps this contract rather than upstream's RMS+scale rewrite. Garlic's `delta_step` uses `rsq(sum + 1e-6)`, a different small-norm behaviour (a trap the repo contract already notes).
  4. `beta = sigmoid(beta_raw)`; `g = A * softplus(alpha_raw + dt_bias)` with `A` stored negative; decay = `exp(g)` per V head. Measured parameter ranges (layer 0): A in [-0.340, -0.0038], dt_bias in [-5.72, 19.25] (softplus saturates for large inputs; Garlic switches at 20).
  5. Per V head h (48 heads), key head `k = h mod 16` (**tiled** mapping, [gated_delta_net.comp: `iq1 = head_id % neq1`](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/ggml/src/ggml-vulkan/vulkan-shaders/gated_delta_net.comp)); state S in F32, 128 x 128, stored `[v col][k]`: `S *= decay; kv = S . k; delta = (v - kv) * beta; S += k delta^T (outer product over k and v); o = S . q` (q already scaled). Garlic uses `kh = h / (n_vh/n_kh)` (grouped); equality requires the row reorder of section 5.
  6. Gated RMS norm: `o' = RMSNorm128(o; ssm_norm) * silu(z)` per head (`ggml_swiglu_split(gate=z, normalized)`).
  7. `y = W_out H(D6144 perm_tiled_to_grouped(o'))`.
- **Final:** `x = RMSNorm(h; output_norm)`, logits = `W_head H(D5120 x)` over all 248,320 rows (no trimming), sampling per card (`temp 1.0, top_p 0.95, top_k 20, min_p 0` recommended; the GGUF defaults `min_p 0.05`). Prefill computes the head only for rows whose logits are needed.
- **9B differences:** hidden 4096, FFN 12288, 16 query / 4 KV heads (ratio 4), 32 V heads over 16 K heads (tiled `h mod 16`; Garlic grouped `h/2`), conv channels 8192, block 4096 and sign widths [4096, 12288], V-head `rep=2`.

---

## 7. Per-token traffic summary and KV/state at 16K, 24K, 32K (INFERRED, section 2 arithmetic)

| Quantity | 27B | 9B |
|---|---:|---:|
| FP16 KV per position (K+V, all attention layers) | 65,536 B (64 KiB) | 32,768 B (32 KiB) |
| KV at 16,384 / 32,768 / 65,536 | 1024 / 2048 / 4096 MiB | 512 / 1024 / 2048 MiB |
| FP32 DeltaNet matrix state per sequence | 144.000 MiB | 48.000 MiB |
| FP32 conv state per sequence | 5.625 MiB | 2.250 MiB |
| KV read per token at 16K | 1.074 GB (18.8% of weight bytes) | 0.537 GB (30.4%) |
| State read+write per token | 313.8 MB (5.5%) | 105.4 MB (6.0%) |

---

## 8. Speculative decoding as shipped

### 8.1 How Prism runs MTP
`--spec-type draft-mtp --spec-draft-n-max N --spec-draft-n-min 0 --spec-draft-p-min P` on `llama-server` ([README](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/README.md); [SPECULATIVE.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/SPECULATIVE.md)). The head is inert unless drafting is enabled. The draft graph consumes the trunk's `h_nextn` (post-`output_norm` hidden state) plus the sampled token's embedding; the trunk then verifies the whole draft in one batched pass, keeping only matching tokens (lossless up to batched-kernel rounding: mean KL drafting on vs off 5.2e-5 on an H200, "no higher than a control that accepts every guess", README). Presets (all from the card's `presets/llama.cpp/mtp-*.json`, MEASURED by Prism; copies under `scratchpad/s/mtp-*.json`): CUDA `n_max=3, p_min=0.1` (RTX 4090 `p_min=0`), Metal `n_max=1, p_min=0.6`, SYCL `n_max=8, p_min=0.6`, Hexagon `n_max=1`. The Hexagon preset notes "the head drafts over the 65,536 most frequent tokens only" (an FR-Spec trimmed head, a drafting-only change; not in the published GGUFs).

**Rollback is the memory cost.** A recurrent trunk must restore the FP32 state to the last accepted token. Prism's default allocates `1 + n_rs_seq` state planes ([llama-memory-recurrent.cpp#L79](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-memory-recurrent.cpp#L79)): 144 MiB per extra plane for the 27B, 48 MiB for the 9B; and `gated_delta_net.comp` writes K per-token snapshots in the verify pass. A replay-based variant (only 2 planes plus per-token `H(2S+1)` float records) exists but is **gated to SYCL**; Vulkan gets the snapshot path (SOURCE, same file, comment at L74-L86). Embedded in the ledger below.

### 8.2 Published numbers (MEASURED by Prism unless noted)
27B PTQ1_0 MTP on-vs-off decode: H200 194 -> 296 (1.53x), H100 184 -> 282, B200 191 -> 296, A100 105 -> 171 (1.63x), RTX PRO 6000 158 -> 277 (1.76x), RTX 5090 174 -> 305 (1.75x), RTX 4090 111 -> 204 (1.83x), **Core Ultra laptop (SYCL iGPU, bandwidth-poor) 11.1 -> 23.1 (2.08x)**, M4 Pro PQ2_0 22.9 -> 25.3 (1.10x), Galaxy S26 Ultra 6.34 -> 8.79 ([README, MTP table](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/README.md)). Pattern: the gain is largest where weight traffic dominates and decode of several tokens per pass is cheap, smallest where Metal is compute-limited. Prefill with MTP is 2 to 23% slower (the head also reads the prompt).
**Acceptance rate: not published for Bonsai 2.5.** Only decode ratios exist. A community report on the earlier Bonsai 2 27B PQ2_0-MTP (community head) on an AMD BC-250: **31.1 tok/s at 61.2% accept**, vs 22.7 without (MEASURED by a third party; [PrismML llama.cpp PR #188 thread](https://github.com/PrismML-Eng/llama.cpp/pull/188), comment by `renovys`; draft depth not stated; different head from 2.5's v2 head).

Model of the bandwidth-bound speedup (INFERRED; per-position acceptance a, d drafts, draft step bytes B_m, trunk pass bytes B_t):
27B: B_t = 5.705 GB + state, B_m = 0.239 + 0.278 = 0.517 GB. With a = 0.61: d = 1 gives E = 1.61 tokens per cycle and cost 6.22 GB: **1.47x**; d = 2 gives E = 1.98 and cost 6.74 GB: **1.67x** (matches the published 1.5 to 1.8x on bandwidth-bound devices). 9B (MTP head only on PQ2_0): B_t = 1.764 GB, B_m = 0.259 + 0.222 = 0.481 GB; a = 0.6, d = 2: E = 1.96, cost 2.73 GB: **1.27x**. The 9B head is Q8_0 (8.5 bpw) on a model whose trunk is 1.75 bpw, which is why the relative cost is 3x the 27B's. Verification also amortizes decode ALU over the accepted tokens (INFERRED: one weight decode serves d+1 token columns; Prism's multi-column mat-vec measured 38.1 tok/s at 1 sequence vs 60.8 at 2 and 75.3 at 3 on an RX 6750 XT, [PR #188](https://github.com/PrismML-Eng/llama.cpp/pull/188)). For a VALU-bound PS4 that ALU amortization may be worth more than the bandwidth effect.

### 8.3 9B: MTP, DFlash2, prompt lookup (MEASURED headers; use per `B9` README/USAGE.md)

| Option | File | Bytes | Content | How Prism uses it |
|---|---|---:|---|---|
| MTP | `Ternary-Bonsai-2-9B-PQ2_0-MTP-Q8_0.gguf` | 2,675,410,720 (trunk PQ2_0 + head) | `blk.32` full-attention block, Q8_0 matrices, F32 norms: **258,557,952 B (246.58 MiB)** added to the PQ2_0 trunk | `--spec-type draft-mtp --spec-draft-n-max 2 --spec-draft-n-min 0 --spec-draft-p-min 0` (depth 2 "works best") |
| DFlash2 | `Ternary-Bonsai-2-9B-DFlash2-Q8_0.gguf` | 1,574,233,856 (tensors 1,563,285,504) | separate model, arch `dflash`, 6 blocks (5 sliding-window 4096, 1 global), hidden 4096, FFN 12288, 32 heads / 8 KV, head dim 128, **block_size 16 tokens**, `fc` 32768 -> 4096 over captured hidden states of target layers [2,6,10,14,18,22,26,30], selector (rank 256, top_k 16) with two 256 x 248320 Q8_0 matrices | `-md <file> --spec-type draft-dflash`; "helps on copy-heavy work, slower than plain on general chat" (card) |
| Prompt lookup | none | 0 | n-gram match against the prompt, all sizes | "MTP with prompt lookup is the default" (whitepaper) |

Whitepaper (9B, [Table 4](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/bonsai-2-small-whitepaper.pdf)): everyday prompts 1.3x to 1.4x on GPUs and M5 Pro, copy-heavy 1.5x to 1.7x; on the iPhone "plain decoding is as fast or faster". **For a bandwidth-bound PS4 a DFlash round reads 1.56 GB (its whole weight set) against a 1.76 GB trunk pass (INFERRED), so DFlash pays only above roughly one extra accepted token per round; it is the last speculative option to qualify, MTP and prompt lookup first.** No acceptance figures are published for the 9B.

---

## 9. Every published Bonsai benchmark found, with bandwidth calibration

Bandwidth values for hardware are vendor peak specs recalled from memory (UNKNOWN until checked per device); "bytes/token" is file size minus the embedding table (the decode read set). Efficiency = tok/s x bytes / peak bandwidth. **Bonsai 2 27B shares shapes, sign vectors and F32/PTQ types with 2.5 (only alpha/beta are BF16 instead of F32, 47,185,920 B less; MEASURED header diff `b2-27b.json`), so Bonsai 2 runs are valid proxies.**

### 9.1 Bonsai 2.5 27B, official (Prism, llama-bench tg128 plain, `PTQ1_0`; [README](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF/blob/28a7093cc25bc151cc2b284c5570f12ce343fdcf/README.md))

| Device | tok/s | Peak BW (GB/s, unverified) | Efficiency vs 5.70 GB/token |
|---|---:|---:|---:|
| RTX 4090 | 112 | 1008 | 63% |
| L40S | 95 | 864 | 63% |
| RTX 5090 | 163 | 1792 | 52% |
| H100 / H200 / B200 | 186 / 189 / 192 | 3350 / 4800 / 8000 | 32% / 22% / 14% (launch/ALU-limited, not bandwidth) |
| M5 Pro (Metal, **PQ2_0**) | 30.2 | 307 | 68% (6.9 GB/token) |
| M4 Pro (Metal, PQ2_0, server) | 22.9 | 273 | 58% |
| Core Ultra laptop (SYCL iGPU), server | 11.1 | not stated | 66 GB/s absolute |
| Galaxy S26 Ultra (Q2_0, NPU) | 6.34 | not stated | |

### 9.2 Bonsai 2 27B, community (Bonsai-demo `community-benchmarks`, PrismML Vulkan fork; [dir](https://github.com/PrismML-Eng/Bonsai-demo/tree/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2)) and PR/issue threads

| Device (arch, BW) | Format | tok/s | Efficiency | Source |
|---|---|---:|---:|---|
| **RX 580 8 GB** (Polaris10 GCN4, wave64, GDDR5 256 GB/s, no int-dot, RADV) | PTQ1_0 | **5.50** | **12%** | [vulkan-amd-radeon-rx-580-linux.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/vulkan-amd-radeon-rx-580-linux.md) |
| RX 580 | PQ2_0 | 7.26 | 19.5% (6.87 GB) | same |
| **RX 570** (Polaris10, 224 GB/s) | PTQ1_0 with byte->5-trit LUT in shared memory (generic Vulkan shader) | **7.15** | 18% | [PR #252](https://github.com/PrismML-Eng/llama.cpp/pull/252), [issue #185 comment](https://github.com/PrismML-Eng/llama.cpp/issues/185) |
| RX 570 | PTQ1_0 stock generic dequant | 1.58 | 4% | #185 comment |
| Tesla P40 (GDDR5 346 GB/s, CUDA) | PTQ1_0 / PQ2_0 | 19.86 / 23.16 | 32% / 46% | [cuda-teslap40-24gb-linux.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/cuda-teslap40-24gb-linux.md) |
| RTX 2060 Super (GDDR6 448 GB/s, CUDA) | PTQ1_0 / PQ2_0 | 48.1 / 28.5 | 61% / 28% | [cuda-rtx2060super-8gb-windows.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/cuda-rtx2060super-8gb-windows.md) |
| RX 6750 XT (RDNA2, 432 GB/s) | PTQ1_0 int-dot | 40.8 (34.1 at 8K ctx) | 54% | [PR #188](https://github.com/PrismML-Eng/llama.cpp/pull/188) |
| RX 7600 XT (GDDR6 288 GB/s, community build) | PTQ1_0 | 33.6 | 70% | [vulkan-rx7600xt-16gb-windows.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/vulkan-rx7600xt-16gb-windows.md) |
| **BC-250** (RDNA1 gfx1013, unified GDDR6, no int-dot) | PQ2_0 | 24.1 | about 37% (BW UNKNOWN, 448 assumed) | [vulkan-bc250-linux.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/vulkan-bc250-linux.md) |
| BC-250 | PTQ1_0 (no int-dot) | 4.0 to 8.2 | 10% | [issue #231](https://github.com/PrismML-Eng/llama.cpp/issues/231), PR #188 thread |
| BC-250, PQ2_0-MTP | MTP | 30.2 to 31.1 (61.2% accept) | | PR #188 thread, #229 |
| Strix Halo 8060S (LPDDR5X, unified) | PQ2_0 | 24.3 | about 65% (256 GB/s assumed) | [vulkan-strix-halo-8060s-linux.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/vulkan-strix-halo-8060s-linux.md) |
| Radeon 860M iGPU | PTQ1_0 int-dot | 9.5 to 9.7 | | [issue #185](https://github.com/PrismML-Eng/llama.cpp/issues/185) |
| Arc B390 iGPU | PTQ1_0 int-dot | 12.9 to 13.3 (MMVQ off: 1.5) | | [PR #238](https://github.com/PrismML-Eng/llama.cpp/pull/238), #252 |
| Arc 140T iGPU | PTQ1_0 | 6.53 | | [vulkan-arc-140t-windows.md](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/community-benchmarks/bonsai2/vulkan-arc-140t-windows.md) |
| Intel i3-7100 CPU, 4 threads | 27B Q1_0 (older 1-bit family) | 1.05 | | `bonsai/cpu-i3-7100-linux-proxmox.md` |

### 9.3 What the data says (INFERRED)
1. **Bandwidth efficiency of 50 to 70% is achievable only where the decode loop is cheap per weight (CUDA, RDNA2 int-dot, Metal).** The only two wave64 GCN data points, Polaris, are at 12 to 20%: converting tok/s to decoded weights per second (26.9 G weights per token x 5.5 = 148 G/s on the RX 580's 3.09 T lane-ops/s at 1.34 GHz x 36 CU x 64 lanes) gives about **21 lane-ops per weight** for the generic Prism shader, and about 14 for the RX 570's LUT variant (7.15 x 26.9 = 192 G/s; 2.55 T lane-ops/s). INFERRED from boost clocks recalled from memory; the order of magnitude is what matters.
2. **Prism's generic Vulkan shaders would run the 27B at about 2.6 tok/s on a PS4** (921.6 G lane-ops/s / (25.6 G weights x 14 ops) = 2.6; INFERRED; assumes the RX 570 ops/weight carries over). A hand-written decode kernel is therefore not an optional polish; it is the mechanism that makes the project exist. This agrees with part 05's (a)/(b) analysis.
3. **PQ2_0 beats PTQ1_0 wherever int-dot is absent** (RX 580 7.26 vs 5.50, P40 23.2 vs 19.9, BC-250 24 vs 4 to 8) because the 2-bit decode costs fewer ops; it loses wherever bandwidth dominates (2060S, 4090). The PS4 is in the first group for arithmetic and the second for capacity (PQ2_0 27B does not fit; section 10).
4. **Context depth costs real throughput:** RX 6750 XT 40.8 -> 34.1 tok/s at 8K; an Xe iGPU user reports 11 -> about 6 tok/s at 30K ([PR #188 comment by `rofl0r`](https://github.com/PrismML-Eng/llama.cpp/pull/188)). Consistent with section 2's 18.8% KV-read share at 16K, not larger.

### 9.4 9B published speeds (Bonsai 2 9B; whitepaper Table 3, [PDF](https://github.com/PrismML-Eng/Bonsai-demo/blob/534484e6ac9a9c2264c9c67f68d272b6d4fd7915/bonsai-2-small-whitepaper.pdf)): tg128, fastest pack per device
iPhone 17 Pro Max (Metal PQ2_0) 22.3; M5 Pro (Metal PQ2_0) 76.5 (MLX Swift 91.7); RTX 4090 (CUDA PTQ1_0) 248.6; RTX 5090 325.2; RTX PRO 6000 330.5; L40S 217.4; A100 205.2; H100 347.4; H200 354.2; B200 347.2. At 2.42 GB per token the M5 Pro's 76.5 is about 185 GB/s (60% of an assumed 307 GB/s). No low-bandwidth or GCN 9B run was found (searched GitHub issues/PRs and the demo's community directory; the 9B appears there only as an evaluation request on other projects). UNKNOWN: 9B throughput on GCN; settled by the same microbenchmark as the 27B.

### 9.5 Garlic's 9B anchor (for ratios)
Garlic's GPU-resident 9B prefix is 3880.148 MiB (part 02's parse of `chat/assets_9b/model.idx`); 21 tok/s x 4.069 GB = about 85 GB/s = 48% of 176 GB/s (INFERRED, assumes 21 tok/s and no overlap). That is the realised bandwidth efficiency of a hand-compiled GCN kernel with ~3 ops/weight Q3/Q4 decode on this chip; a ternary kernel at <= 2 ops/weight could match it, one at 3 to 4 ops/weight cannot.

---

## 10. What Garlic's kernel balance implies, and the three optimisations

Arithmetic (INFERRED): PS4 VALU peak = 18 CU x 4 SIMD x 16 lanes x 800 MHz = 921.6 G lane-ops/s. 27B weights per token 25.6 G.

| VALU ops per weight | VALU-bound tok/s (27B) | (9B, 7.93 G weights) |
|---:|---:|---:|
| 1 | 36.0 | 116 |
| 2 | 18.0 | 58 |
| 3 | 12.0 | 38.7 |
| 4 | 9.0 | 29.0 |
| 5 | 7.2 | 23.2 |

Bandwidth-bound at a given efficiency (weights + state, 176 GB/s): 27B 29.2 tok/s at 100%, 14.6 at 50%, 17.5 at 60%; at 16K context divide by 1.18: 12.4 at 50%, 14.9 at 60%. 9B: weights+state 1.869 GB -> 94 tok/s at 100%, 47 at 50%; at 16K (2.406 GB) 73 / 36.5. **The crossover is at about 2.3 VALU ops/weight for 50% bandwidth on the 27B** (790 G weights/s at 100% bandwidth; 921.6/395 = 2.3). Arithmetic decode (extract trit, convert, FMA) is about 3 ops/weight at best (INFERRED: mask/shift pairs, `v_cvt_f32_ubyte1` on the multiply-by-3 product, FMA), putting the 27B at about 12 tok/s VALU-bound even before bandwidth. The per-weight cost must be driven toward 1 by moving work from per-weight to per-5-weights (a table of partial sums over 243 trit patterns, built per K-chunk and consumed one lookup per packed byte; designed in part 05) or by amortising decode across batched columns.

Concern -> mechanism -> measurement -> fix, for the three optimisations (80/20):

1. **PTQ1_0 decode kernel (FFN + projections + head = 94% of bytes).** Mechanism: 1.75 bpw puts the chip at 1.2 to 2.3 ops/weight for bandwidth parity; generic shaders cost 14 to 21. Measurement: ISA listing (`clang -mcpu=gfx701`) giving ops/weight, then a GEMV microbenchmark on the Slim for achieved GB/s per PTQ tensor shape (5120x17408, 17408x5120, 5120x10240, 6144x5120, 5120x12288, head 5120x248320). Fix: LUT/split-K scheme of part 05; fall back to batched-column arithmetic decode for prefill and verification.
2. **Speculative verification (MTP) as the amortiser for both bytes and ALU.** Mechanism: one trunk pass serves d+1 tokens; 27B draft cost is only 9.1% extra bytes. Measurement: accepted tokens per cycle on the Slim for the 27B head (UNKNOWN today). Fix: snapshot planes or replay for rollback; memory cost in section 11.
3. **Memory/state/KV discipline so 16K fits with the head resident.** Mechanism: 27B at 16K is 6,879 MiB for weights, FP16 KV and FP32 state alone (section 11). Measurement: physical ledger from the PS4 loader (part 06). Fix: stream embedding rows (subtract 265.2 MiB), no dense rotation tensors, no host snapshots.

Prefix sharing and branch replicas (the owner's third idea) are a service-level feature built on 3; they do not change per-token kernel work.

---

## 11. Memory ledger: 27B at 16K/24K/32K, 9B at 16K/32K/64K, replicas

Budget: "about 7 GB". I use 7 GiB = 7168 MiB for weights + KV + state + scratch; the prior notes' 8046 MiB is the whole Linux map. Rows are INFERRED sums of MEASURED tensor bytes and the section 7 per-position numbers; Prism's dense Hadamard tensors (4 MiB for 27B, **64 MiB for the 9B at block 4096**) are omitted because a custom FWHT needs none.

### 11.1 27B PTQ1_0 (full-resident weights, FP16 KV, FP32 state; MiB)

| Context | Weights | KV | State | Sum | vs 7168 | If embedding streamed (-265.2) |
|---:|---:|---:|---:|---:|---:|---:|
| 16,384 | 5705.6 | 1024.0 | 149.6 | **6879.2** | +288.8 | +554.0 |
| 24,576 | 5705.6 | 1536.0 | 149.6 | 7391.2 | -223.2 | +42.0 |
| 32,768 | 5705.6 | 2048.0 | 149.6 | 7903.2 | -735.2 | -470.0 |
| 65,536 | 5705.6 | 4096.0 | 149.6 | 9951.2 | -2783.2 | -2518.0 |

Decimal: 6,879.2 MiB is 7.21 GB, so "about 7 GB" holds only loosely at 16K and **no scratch is yet included** (prefill graph, KV scratch, Vulkan-or-native workspaces, command buffers). Add MTP (d drafts): + 227.9 MiB block, + 64 MiB MTP KV at 16K, + d x 144 MiB snapshot planes: d = 1: 7,315 MiB (7,050 with embedding streamed); d = 2: 7,459 MiB (7,194 streamed). **MTP on the 27B does not fit 7168 MiB at 16K with snapshot rollback; it fits only against the 8046 MiB total with streamed embeddings, or with a replay-based rollback (INFERRED).** Two 16K independent sequences add 1,173.6 MiB each; they do not fit.

### 11.2 9B PTQ1_0 (weights 1894.42 MiB incl. embedding 212.19 MiB; MiB)

| Context | KV | State | Sum | vs 7168 | Independent sequences that fit* | Shared 16K prefix + 1K-token suffix per branch (32 + 50.25 MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 16,384 | 512.0 | 50.25 | 2456.7 | +4711.3 | 8 | 51 |
| 32,768 | 1024.0 | 50.25 | 2968.7 | +4199.3 | 4 | n/a |
| 65,536 | 2048.0 | 50.25 | 3992.7 | +3175.3 | 2 | n/a |

\* floor((7168 - 1894.4 - 512 scratch/OS reserve) / (state + KV)), reserve is my placeholder (UNKNOWN; settled by the measured scratch peak of the real runtime): 16K: 4761.6/562.25 = 8.5; 32K: /1074.25 = 4.4; 64K: /2098.25 = 2.3. Shared-prefix: shared KV 512 MiB once, branches (4761.6-512)/82.25 = 51 (capacity only). Streaming the embedding rows adds 212 MiB (one more sequence at 64K). **Memory is not the limit for the 9B; decode bandwidth is:** N independent 16K sequences each read their own KV (0.54 GB) and state (0.10 GB) per step on top of a shared 1.76 GB weight pass, so aggregate throughput ~ N / (1.76 + 0.64 N) GB-steps, saturating near 1.6 tokens per GB (INFERRED), about 2.8x the single-stream tokens per byte at N = 8. Prefix sharing removes the duplicate KV only if the attention kernel reads the shared prefix once per batch (cascade attention); otherwise each branch reads it (UNKNOWN in any reference). DFlash2 adds 1,490.9 MiB weights + about 144 MiB of its own cache at 16K (INFERRED: 5 sliding layers x 4096 x 4 KiB + 1 global layer x 16K x 4 KiB); 9B MTP adds 246.6 MiB + one attention layer of KV (4 KiB per position: 64 MiB at 16K) + d x 48 MiB planes.

---

## 12. Ternary-Bonsai-2-9B

### 12.1 Files and inventory (MEASURED headers of `B9`)

| File | File bytes | Tensors | Types | Payload B |
|---|---:|---:|---|---:|
| PTQ1_0 (primary) | 1,997,486,976 | 427 | 202 PTQ1_0, 225 F32 | 1,986,447,360 |
| PQ2_0 | 2,416,851,840 | 427 | PQ2_0 + F32 | 2,405,812,224 |
| Q2_0 | 2,556,640,128 | 427 | Q2_0 + F32 | 2,545,600,512 |
| PQ2_0-MTP-Q8_0 | 2,675,410,720 | 442 | PQ2_0 + 8 Q8_0 + F32 | 2,664,370,176 |
| DFlash2-Q8_0 | 1,574,233,856 | 96 | Q8_0 + F32 | 1,563,285,504 |
| mmproj Q8_0 / BF16 | 624,229,664 / 921,704,864 | not parsed | | |

Totals by role, PTQ1_0 (MEASURED sums; header 11,039,616 B):

| Role | Count | Type | Shape | Bytes | MiB |
|---|---:|---|---|---:|---:|
| Token embedding / output head | 1 + 1 | PTQ1_0 | 4096 x 248320 | 222,494,720 each | 212.188 each |
| DeltaNet qkv | 24 | PTQ1_0 | 4096 x 8192 | 176,160,768 | 168.000 |
| DeltaNet z | 24 | PTQ1_0 | 4096 x 4096 | 88,080,384 | 84.000 |
| DeltaNet out | 24 | PTQ1_0 | 4096 x 4096 | 88,080,384 | 84.000 |
| DeltaNet alpha / beta | 24 + 24 | F32 | 4096 x 32 | 12,582,912 each | 12.000 each |
| DeltaNet conv1d / A / dt / norm | 24 each | F32 | 4x8192 / 32 / 32 / 128 | 3,145,728 / 3,072 / 3,072 / 12,288 | 3.000 / ... |
| Attn q+gate / k / v / out | 8 each | PTQ1_0 | 4096x8192 / 4096x1024 / 4096x1024 / 4096x4096 | 58,720,256 / 7,340,032 / 7,340,032 / 29,360,128 | 56 / 7 / 7 / 28 |
| Attn q-norm / k-norm | 8 each | F32 | 256 | 8,192 each | |
| FFN gate / up / down | 32 each | PTQ1_0 | 4096x12288 / 12288x4096 | 352,321,536 each | 336.000 each |
| Block norms (pre, post) | 32 + 32 | F32 | 4096 | 524,288 each | 0.5 each |
| **Total** | 427 | | | **1,986,447,360** | **1894.424** |

Decode read set (no embedding): **1,763,952,640 B (1682.24 MiB)**: FFN 59.9%, head 12.6%, DeltaNet projections 20.0%, attention projections 5.8%, F32 gates 1.4%. The output head is a much larger share of the 9B (12.6% vs 4.9%) because the vocabulary is the same.

### 12.2 Metadata diff against Qwen3.5-9B and Garlic's 9B

| Field | Qwen3.5-9B config ([config.json](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/config.json)) | Bonsai 2 9B GGUF | Garlic 9B ([engine.h#L141-L148](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/chat/engine.h#L141), [convert_9b_q4s.py](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/pc/convert_9b_q4s.py)) | Same? |
|---|---|---|---|---|
| layers / interval | 32 / 4 (8 full, 24 linear) | 32 / 4 | same layer_types | yes |
| hidden / FFN | 4096 / 12288 | 4096 / 12288 | 4096 / 12288 | yes |
| heads / KV heads / head_dim | 16 / 4 / 256 | 16 / 4 / 256 | same | yes |
| DeltaNet K heads / V heads / dims | 16 / 32 / 128 | `group_count 16`, `time_step_rank 32`, `state_size 128`, `inner_size 4096` | `n_kh 16, n_vh 32, dk=dv=128` | yes |
| conv kernel | 4 | 4 | 4 | yes |
| rope | theta 1e7, partial 0.25 (64 dims), mrope_section [11,11,10], interleaved | theta 1e7, 64 dims, sections [11,11,10,0] | rope_dim 64 | yes |
| RMS eps | 1e-6 | 9.99999997e-7 | per `eps` field | yes |
| vocab | 248,320 | 248,320 | **248,070 rows kept, padded to 248,192** | **no (Garlic trims head)** |
| tied embedding | false | untied | untied (separate lm_head, disk embedding) | yes |
| Attention output gate | `attn_output_gate: true` | q+gate fused tensor | `q | k | v | gate` layout in Garlic | layout differs |
| V-head order | HF grouped (`h/2`) | **tiled** in GGUF (`h mod 16`), `gdn_v_grouped=true` | grouped `h/(n_vh/n_kh)` | **no** |
| alpha/beta | `in_proj_a/b` | separate F32 matrices | fused into `w_in` (qkv, z, b, a quantized) | **no** |
| Weight codec | BF16 | PTQ1_0, group 128, ternary | Q4 / Q3 group 32 | no (expected) |
| Activation basis | plain | **Hadamard block 4096 with explicit signs, widths [4096, 12288]** | none | **no** |
| Norm weights | zero-centred in the HF checkpoint per the repo contract note (not re-verified here) | final multipliers in GGUF (MEASURED means near 1) | Garlic's converter applies its own fold | handle once, not twice |

Verdict: **shapes, schedule and recurrences are identical, so Garlic's graph scaffolding, `conv_silu`, `delta_step` (after head-order alignment and a normalization decision), attention kernels and KV layout carry over unchanged in shape.** "Only the codec differs" is refuted: the 4096-wide signed Hadamard, the tiled head order, the F32 separate gates, the full head and the final-multiplier norms also differ. Each is a bounded, testable integration item, which is the owner's stated stance on per-model divergence.

### 12.3 Does its codec/Hadamard metadata equal Bonsai 2.5's?
Same codec (PTQ1_0, type 143, 28 B / 128), same transform name, axis, sign mode, version, inverse-embedding rule and grouped-GDN flag (MEASURED). **Different:** block size (4096 vs 1024), sign widths ([4096, 12288] vs [5120, 6144, 17408]), tensor counts (201 vs 401), and the sign vectors are necessarily different vectors (widths differ). The MTP block (Q8_0, unfolded) has the same non-folded status as the 27B's Q4_0 block. An implementation parameterised by `(block, signs-by-width)` read from the file handles both.

### 12.4 Memory ledger at 16K / 32K / 64K and replicas
Section 11.2 (weights 1894.4 + FP16 KV 512 / 1024 / 2048 + FP32 state 50.25 MiB = 2456.7 / 2968.7 / 3992.7 MiB). Replicas by memory alone: 8 / 4 / 2 independent sessions in 7 GiB with a 512 MiB reserve; shared-prefix branches about 51 at a 16K shared prefix.

### 12.5 Speculative options and published speed
Section 8.3 and 9.4. Garlic's own 9B MTP head is Qwen's (0.20 GiB at Q4); Prism's 9B head is a different artefact (Q8_0, 246.6 MiB). Provenance of Prism's 9B MTP head is not stated in the 9B NOTICE (it only credits z-lab for DFlash): UNKNOWN. Qwen3.5-9B's config carries `mtp_num_hidden_layers: 1`.
**Owner choice (flagged, not recommended as a default):** the MTP file's trunk is PQ2_0 (2.42 GB; fits 7 GiB trivially). Combining the **PTQ1_0 trunk with the MTP block** requires reading the Q8_0 block out of the MTP file; it needs no requantization (the PTQ1_0 trunk is an exact repack of PQ2_0, section 3.3), but it is a plugin-side file recomposition. Running the published PQ2_0-MTP file as is reads 0.37 GB more per token than the PTQ1_0 trunk (PQ2_0 trunk decode read set 2,405,812,224 - 270,172,160 embedding = 2,135,640,064 B vs 1,763,952,640 B, +21%), while PQ2_0 decode is cheaper in ALU; which wins on a PS4 is a measurement (UNKNOWN), not a default.

---

## 13. Op-by-op map: Bonsai op -> best reference -> Garlic has / new

`G` = Garlic at `0dbdb78`, paths under `shaders/`. "Prism" = PrismML llama.cpp at `43f31f4`.

| # | Bonsai op | Best reference implementation | Garlic 9B analogue | Status |
|---|---|---|---|---|
| 1 | PTQ1_0 row decode (embedding gather) + inverse H, then D | Prism `get_rows_ptq1_0` + `build_embd_rows`; MLX `Packed` embedding branch | `embed_q4i` / disk row fetch (`common.h`, `engine.h` `cpu_embed`) | **New** decode (1,120 B / 896 B rows), inverse FWHT; row streaming mechanism exists |
| 2 | RMSNorm (eps 1e-6, final multiplier) | Prism `build_norm` | `rmsnorm`, `rmsnorm_rows` | Have; weights are already folded, do not re-fold |
| 3 | Signed block FWHT (D then H; 1024 / 4096), shared across siblings | Prism `fwht.comp` signed (algorithm), MLX `fwht` (clear); fixtures from `test-backend-ops` | none | **New** (small, 0.05% of ALU) |
| 4 | PTQ1_0 GEMV (decode) over all matrices and the head | Prism `mul_mat_vec_ptq1_0.comp` (semantics), PR #252 LUT (idea); part 05 design | `matvec_q4i` / `mvq3i` wave64 tiling, scalar-register x broadcast (`common.h#L223-L330`) | **New decode inner loop, reuse tiling and waves** |
| 5 | PTQ1_0 GEMM (prefill, verify) | Prism `mul_mm` via `ptq1_0.glsl` | `mm_q4i_rows`, `mm_q3i_rows` (`prefill.h`) | Reuse tiling, new decode |
| 6 | F32 alpha/beta GEMV (48 / 32 rows, input = plain x) | Prism F32 mat-vec | parakeet F32 matmul donor (`mm_f32t` with `rows/64` tiling; 48 rows gives zero tiles, see repo contract) | **Adapt**: guarded 48/32-row path; do not quantize |
| 7 | Causal conv1d k=4 + SiLU (10240 / 8192 channels), F32 `[c][3]` state | Prism `ggml_ssm_conv` + silu | `conv_silu`, `conv_silu_rows` | Have (tap order identical); retarget channel count |
| 8 | q/k L2 norm (eps 1e-6 via `x/max(sqrt(s),eps)`), q scale 1/sqrt(128) | Prism `l2_norm.comp` | inline in `delta_step` with `rsq(s+1e-6)` | **Adapt**: pick one contract; fixtures at near-zero norms |
| 9 | Gates: sigmoid(beta), `exp(A*softplus(alpha+dt))` | Prism graph / raw-gates op | in `delta_step` | Have |
| 10 | Delta-rule recurrence (48 / 32 V heads, key head `h mod 16` tiled) | Prism `gated_delta_net.comp` (fixture) | `delta_step`, `delta_rows` (register-resident, grouped `h/3`; `h/2` at 9B) | Have; **adapt** head mapping (reorder rows at load, MLX `vperm`) and 48 heads |
| 11 | Gated RMSNorm (ssm_norm * silu(z)) | Prism `ggml_swiglu_split` | in `delta_step` tail | Have |
| 12 | `ssm_out` input permutation tiled -> grouped + FWHT + GEMV | Prism `perm_rep` path | n/a (Garlic groups natively) | **New/avoid**: import-time reorder makes it unnecessary if the whole GDN path is grouped |
| 13 | Attention q+gate / k / v GEMV with shared transformed input | Prism `build_qkv` | `matvec_*` on fused `q|k|v|gate` | **Adapt**: per-head interleaved Q|gate layout, separate K and V; no requantization |
| 14 | Per-head Q/K RMSNorm (256), RoPE first 64 dims NEOX, theta 1e7 | Prism `ggml_rope_multi` (text path = NEOX) | `qk_rope_cache` (`attn.h#L77`) | Have; remove V_INT8/TurboQuant |
| 15 | FP16 K and V cache store/read | Prism FA path | `attn_part`/`attn_combine` use FP16 K and INT8/TQ V | **Adapt**: FP16 V |
| 16 | Attention softmax over 24 Q / 4 KV heads (ratio 6; 9B: 16 / 4, ratio 4), split-KV merge | Prism `flash_attn` | `attn_part` (4 waves, `GQ_MAX=4`), `attn_combine` | 27B: **new schedule** for ratio 6; 9B: unchanged (ratio 4 equals Garlic's) |
| 17 | Sigmoid output gate, residuals | Prism graph | `mul_sigmoid`, `add` | Have |
| 18 | SwiGLU FFN (silu(gate)*up, FWHT before down) | Prism `build_ffn` | `silu_mul`, `silu_mul_rows` | Have + FWHT |
| 19 | Output norm + full-vocab head GEMV + sampling | Prism | `matvec_q4i`, `argmax`/`sample` (trimmed head) | Adapt: full 248,320 rows |
| 20 | MTP block (eh_proj concat, full-attention layer, shared head) | Prism `graph_mtp` | `spec.h` + `qwen3.5-9b-mtp.bin` (Qwen head, INT8 SWAR) | **New** for Bonsai heads; do not take SWAR INT8 activation path |
| 21 | Spec verify with state rollback / replay | Prism snapshot planes (K slots) in `gated_delta_net.comp`; SYCL replay | Garlic spec uses its own prompt-state machinery | **New**; gated on memory |
| 22 | Prefix sharing, COW recurrent state | Prism unified KV + recurrent COW | prompt-state save/restore | Service-level, later |

---

## 14. Corrections and sharpenings to prior notes

1. **Hadamard is not "block 1024, widths 5120/6144/17408" for every Bonsai.** True for 2.5 27B; the 9B is block **4096**, widths [4096, 12288], 201 tensors (BONSAI-ADAPTATION.md, BONSAI-REPO-CONTRACT.md are 27B-only and consistent; the staged-roster extension must not copy them). Prism's dense rotation allocation is 64 MiB for the 9B, not 4 MiB.
2. **"The shared accessor is correct" and the PTQ layout statements in the prior notes are confirmed** against an independent decode of the published bytes (section 3.3); not just a source reading.
3. **The MTP size claim (227.912 MiB, eight Q4_0 + seven F32) is confirmed**; add that the MTP block is **outside** the Hadamard manifest and reads the trunk's Hadamard-folded head.
4. **Prism's integer-dot MMVQ path quantizes activations to q8_1.** The prior note's "scalar PTQ matrix/vector paths" are the float path (`mul_mat_vec_ptq1_0.comp`); the faster int-dot kernel is an additional approximation and is unreachable on GFX7 (INFERRED).
5. **Garlic's "21 tok/s" calibrates a ~3 ops/weight Q3/Q4 kernel at 48% bandwidth.** A ternary port inherits that only if its per-weight cost is similar; the generic Vulkan shaders on GCN4 are 4 to 7x worse (section 9.3). This sharpens the "main optimization" ranking: the decode kernel is first.
6. **Bonsai 2 and 2.5 share sign vectors and shapes** (new, MEASURED); community Bonsai 2 data is a valid proxy. They differ in alpha/beta dtype (BF16 -> F32), 47,185,920 B.
7. **Garlic trims the 9B head to 248,070 rows** (padded to 248,192), a quality-neutral-in-practice but not-exact change; Bonsai at published precision uses the full head. 278 MB (27B) / 222 MB (9B) must be read every decode step.
8. **FWHT cost is negligible,** which agrees with the prior note and part 05; the dense matrix allocation is the only memory item.

---

## 15. Boundary: take / adapt / leave

**PrismML llama.cpp `43f31f4` (Prism).**
- Take: the PTQ1_0 codec as the decoder oracle (`ggml-common.h`, `ggml-quants.c`, `ptq1_0.glsl`); the exact graph (`qwen35.cpp`) as the numerical control, including L2 normalization with eps; Hadamard metadata validation rules (`load_hparams_hadamard`); `test-backend-ops` Bonsai shape cases as parity fixtures; the `fwht.comp` butterfly as the algorithmic template; recurrence conventions (`gated_delta_net.comp`).
- Adapt: the decode kernel to gfx7 ISA (part 05); fuse sign multiply into the FWHT load; parameterise block size (1024 / 4096); GDN head mapping; FP32 state with K snapshot slots or replay.
- Leave: dense rotation matrices (4 / 64 MiB), the q8_1 integer-dot MMVQ path (activation quantization, no DP4A on GFX7), CUDA/Metal/SYCL paths, host-RAM prompt snapshots and 32 checkpoints / 8 GiB cache defaults, the generic Vulkan float shader as a performance path (2.6 tok/s estimate), optional FR-Spec draft head (not in published GGUFs; owner choice only).

**MLX runtime `aa432fd`.**
- Take: `codec.transcode` as a second independent decoder; the tiled -> grouped `vperm` and `reorder` row permutations; sign/FWHT semantics in `fwht`; shared-rotation rules.
- Adapt: nothing runtime; used as a numerical cross-check on a Mac or in a fixture generator.
- Leave: the 36 B/128 affine expansion (+1,602 MiB), FP16 activation default, RMS+scale Q/K normalization at the pinned mlx-lm, `A_log` conversion (Garlic wants negative A), vision loader casts.

**Garlic `0dbdb78` (and Maple fork methods).**
- Take: wave64 tiling and scalar-x broadcast (`mvq4i`/`mvq3i`), register-resident `delta_step`, split-KV `attn_part`/`attn_combine`, F32 conv state, row-streamed embedding, PM4 submission and allocation discipline, `h2f` structure (after a subnormal check).
- Adapt: `GQ_MAX=4` four-wave attention to ratio 6; 32-bit `full_mask` to 64 layers; `delta_step` to 48 heads and the chosen normalization; F32 gate path; FP16 V.
- Leave: Q3/Q4 decode, `spec.h` SWAR INT8-activation verification (changes activation numerics), TurboQuant/INT8 V cache (KV quantization forbidden), trimmed 248,192-row head, fused `w_in`, the `pc/q*.py` quantizers (no requantization).

**Bonsai-demo community benchmarks and Prism PRs (#188, #238, #252, #187/#229, #230).**
- Take: shapes and perf-case lists for microbenchmarks; the byte->5-trit LUT-in-shared-memory evidence; the MTP-Hadamard inverse-embedding bug note (#230: the draft graph must apply the same inverse transform as the trunk embedding; Prism's pinned tree already has it at `qwen35.cpp#L745-L757`); calibration rows in section 9.
- Adapt: the batched multi-column decode structure (measured 38 -> 60 -> 75 tok/s at 1/2/3 columns on RDNA2) for verification.
- Leave: int-dot shaders; BC-250-specific tuning; MMVQ routing heuristics.

**DFlash2 / z-lab DFlash.** Leave until MTP and prompt lookup are measured; its per-round weight read (1.56 GB) rivals the 9B trunk pass.

---

## 16. What this means for sequence

Dependencies and gates only.

1. **Frozen fixtures precede all kernel work.** Decoded trits/scales from the exact artifacts (27B and 9B PTQ1_0, cross-checked against the PQ2_0 file and the MLX transcode), FP32 intermediates from Prism for one layer of each type (recurrent and full), and signed-FWHT impulse tests at block 1024 **and** 4096. Gate: a backend op may be benchmarked only after it matches its fixture.
2. **The PTQ1_0 decode kernel microbenchmark (ISA ops per weight, GB/s achieved) gates every throughput claim, every memory-vs-ALU decision, and the choice between decode schemes.** If it cannot reach about 2 ops/weight the 27B is bounded near 9 to 12 tok/s regardless of memory; the 9B stays above Garlic's 21 tok/s only if it reaches about 4 ops/weight or better. It must run on a PS4 (the Slim) before any model is called "usable".
3. **9B before 27B for the first end-to-end token stream.** The 9B shares Garlic's graph shapes (attention ratio 4 matches `GQ_MAX=4`), needs only block 4096 FWHT, and exposes the new pieces (decode kernel, FWHT, GDN head mapping, F32 gates, full head) with the fewest memory interactions. The 27B adds ratio-6 attention, 48 V heads, 64-layer metadata and the 6.9 GiB memory ledger on top.
4. **GDN head-order decision precedes weight import:** either reorder V/z/alpha/beta/A/dt/conv rows tiled -> grouped at load (MLX `vperm`, and the `ssm_out` permutation disappears) and keep Garlic's `h/(n_vh/n_kh)`, or adopt `h mod 16` everywhere. One choice, applied to every related tensor, state and output. L2-norm convention is decided in the same step.
5. **FP16 KV/FP32 state allocation and the embedding-streaming decision precede MTP.** 27B MTP at 16K needs 7,315 to 7,459 MiB with snapshot rollback; it is only possible with streamed embeddings against the 8046 MiB map, or with replay-based rollback. So: unchanged text path at 16K measured first, then rollback mechanism, then MTP.
6. **MTP precedes DFlash2 precedes anything with a second model resident.** MTP's draft step is 9.1% (27B) / 27% (9B) of a trunk pass; DFlash2 reads 1.56 GB per round.
7. **9B MTP depends on an owner decision:** use the PQ2_0-MTP file as published, or recompose a PTQ1_0 trunk with the Q8_0 MTP block (exact by section 3.3, but a file recomposition). Neither requires requantization; verify full-file PTQ1_0 == PQ2_0 equality on compute first.
8. **Prefix sharing/branch replicas come after the single-sequence path is correct and measured**; for the 9B memory permits 8 independent 16K sequences or tens of shared-prefix branches, but aggregate throughput is bounded by KV and state traffic, so it depends on the attention kernel's ability to share prefix reads.
9. **Part 06's physical ledger and part 05's kernel results set the final 27B 16K go/no-go:** the section 11 sum leaves 288.8 MiB (554.0 MiB with streamed embedding) of a 7 GiB budget for all scratch.

---

## 17. Unknowns and what settles each

| Unknown | Settled by |
|---|---|
| VALU ops per weight of a gfx7 PTQ1_0 kernel; achieved GB/s | `clang -mcpu=gfx701` listing, then Slim microbenchmark per tensor shape |
| Whether PTQ1_0 == PQ2_0 for all 402 / 202 matrices and scale bits | stream both files on compute, decode all, compare (bounded read, no download to NAS) |
| Any subnormal/zero FP16 scales in the whole files | one pass over the scale bytes of every block |
| Official MTP acceptance rate (27B v2 head, 9B head) | run Prism `draft-mtp` on a GPU host and read `draft_n`/`draft_accepted`; none published |
| 9B MTP head provenance | Prism clarification or head tensor comparison against Qwen3.5-9B's MTP weights |
| Physical LDS size and bank layout on Liverpool | one-wave LDS probe on the Slim (part 05 lists it) |
| Whether RADV on gfx7 reports integer-dot (decides whether Prism's q8_1 path could ever run) | `vulkaninfo` on the Slim; irrelevant to the native kernel path |
| Scratch peak, shared-prefix attention behaviour, state-rollback cost on PS4 | part 06 ledger plus a branch run |
| Hardware peak bandwidths in section 9 | vendor datasheets or measurement; only the ratios among Polaris/RDNA/CUDA rows matter for the conclusions |
| GPU clock under sustained load on the original consoles | sustained-decode burn-in with a clock read (burn-in length is a test parameter) |
