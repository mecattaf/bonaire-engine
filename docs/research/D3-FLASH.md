> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# d3-flash on a headless NixOS PS4

Status: deprioritized from the immediate roster at Tom's request; retained as source evidence. A llama.cpp path exists, but smaller decision models are preferred for the current shortlist.

27 November 2026. Targeted source research, with no model execution, build or console access. **SOURCE-DERIVED** means inspected code, configuration, metadata or checkpoint headers; **REPORTED** means an author's result; **INFERRED** means an engineering deduction requiring qualification. The target remains NixOS with access to nearly all physical GDDR5. Published quants of this new candidate are allowed; nothing here changes Bonsai 2.5 weights or cache precision.

## Verdict

**SOURCE-DERIVED / INFERRED:** d3-flash is a credible **dedicated decision-service candidate** for an 8 GB PS4 using an existing published Q4 GGUF and a bounded whole-prompt input. Its source configuration is supported by the inspected Prism 43f31 and upstream ed2153 converters and `/v1/systemone` implementation. Unquantized Semantic Router/Python deployment does not fit: the source checkpoint is about 16.8 GB at BF16, before runtime. File fit does not prove that PS4 Vulkan can execute the whole decision graph within memory or useful latency.

The existing files differ materially even when both say `Q4_K_M`: ggml-org's is 6.603 GB, while prithivMLmods' is 5.629 GB. That distinction and the unusually large padded readout are more useful than borrowing FastFlow's NPU memory figures.

## Exact model and contract

**SOURCE-DERIVED:** Current source is [`vllm-sr/d3-flash@67e03e1bc157961c582ee7c6a35d9b15fada3dec`](https://huggingface.co/vllm-sr/d3-flash/tree/67e03e1bc157961c582ee7c6a35d9b15fada3dec), created 10 October 2026 and last modified 2 November. The model is Apache 2.0. The original four safetensors shards total 16,785,478,976 bytes, plus a 4,178,000-byte readout file. [Exact file metadata](https://huggingface.co/api/models/vllm-sr/d3-flash?blobs=true).

The [text configuration](https://huggingface.co/vllm-sr/d3-flash/blob/67e03e1bc157961c582ee7c6a35d9b15fada3dec/config.json) is a Qwen3.5-style 32-layer model: 24 gated DeltaNet layers and 8 full-attention layers; hidden 4096, FFN 12288, 16 query heads, 4 KV heads, head dimension 256; DeltaNet 16 key heads and 32 value heads at 128 dimensions; convolution width 4 and vocabulary 248320. The 27-layer vision tower is separate from the text decision function. The author's 8.39B loaded-parameter count includes its approximately 0.46B vision encoder; the 9B label is a family name rather than a resident-byte calculation.

**SOURCE-DERIVED:** [`decision_config.json`](https://huggingface.co/vllm-sr/d3-flash/blob/67e03e1bc157961c582ee7c6a35d9b15fada3dec/decision_config.json) specifies `format_id=d3-code-readout-v1`, `attention_mode=noncausal_full_attention`, `pooling=last`, FP32 readout and temperature 1.0. Only the full-attention layers are bidirectional; DeltaNet remains causal. Each question normally requires its own prompt forward over the state. This is not turbo/ultra's `prefix_bidir` state-once contract.

It returns caller-defined `choice`, `noul` P(yes), or ordinal `score` distributions with zero generated tokens. It does not generate a transcript, a tool-call argument object or free text. Its `score` is the probability-weighted expected level, and `confidence` is one minus normalized entropy. These confidence values are not calibrated probabilities that a downstream action is correct. [Reference readout](https://huggingface.co/vllm-sr/d3-flash/blob/67e03e1bc157961c582ee7c6a35d9b15fada3dec/d3_runtime.py).

## Published deployment artifacts

**SOURCE-DERIVED:** Exact sizes below come from Hugging Face API metadata. GiB means 2^30 bytes. These are language GGUF files; optional image projectors are additional.

| Publisher and file | Bytes | GiB |
|---|---:|---:|
| ggml-org Q4_K_M | 6,603,024,896 | 6.150 |
| ggml-org Q8_0 | 9,527,503,360 | 8.873 |
| ggml-org BF16 | 17,920,698,880 | 16.690 |
| prithivMLmods Q4_K_M | 5,629,110,784 | 5.243 |
| prithivMLmods Q4_K_S | 5,351,631,360 | 4.984 |
| prithivMLmods Q3_K_M | 4,623,526,400 | 4.306 |
| prithivMLmods Q3_K_L | 4,925,516,288 | 4.587 |
| ggml-org optional Q8 projector | 624,229,792 | 0.581 |
| ggml-org optional BF16 projector | 921,704,992 | 0.858 |
| prithivMLmods optional BF16 projector | 921,704,960 | 0.858 |

[ggml-org files@1307737011b75c2d1f389243484296d9d6c54a4f](https://huggingface.co/ggml-org/vllm-d3-flash-GGUF/tree/1307737011b75c2d1f389243484296d9d6c54a4f), [community files@1cbf166e8ffc35cc3a7041220c2637f9945033de](https://huggingface.co/prithivMLmods/d3-flash-GGUF/tree/1cbf166e8ffc35cc3a7041220c2637f9945033de).

**SOURCE-DERIVED:** ggml-org's `.src_sha` identifies the same current HF source revision 67e03e1b. Its Q4_K_M is not uniformly 4-bit: parsed tensor types include 153 Q8_0, 97 Q4_K and 177 F32 tensors. The community Q4_K_M contains 217 Q4_K, 33 Q6_K and 177 F32 tensors. Both inspected headers retain `qwen35.decision.type=vllm-d3`, `attention.causal=false`, per-type temperature 1, 32 layers and matching dimensions. Therefore the filenames do not imply the same precision policy or numerical answers. Community quant quality remains to be established against the source model.

**INFERRED:** For a PS4, text-only community Q4_K_M/Q4_K_S offer more working headroom than ggml-org's conservative Q4_K_M. Q3 variants are additional existing published operating points, not proven quality-equivalent replacements. Test task quality before selecting one. Optional vision should be added as a separately qualified combination, rather than assumed to fit because the text file does.

## Existing runtime path, including this Flash model

**SOURCE-DERIVED:** Both Prism[`43f31f400c66dd44ce52a044119db77c271fed06`](https://github.com/PrismML-Eng/llama.cpp/tree/43f31f400c66dd44ce52a044119db77c271fed06) and upstream[`ed2153e708de813c35559102aed43b3085179c27`](https://github.com/ggml-org/llama.cpp/tree/ed2153e708de813c35559102aed43b3085179c27) contain `conversion/vllm_d3.py`. It detects the exact code-readout format, selects QWEN35 architecture, accepts Flash's `noncausal_full_attention`/`last` contract, writes noncausal attention metadata and the typed systemone template. The inherited converter explicitly drops MTP. This is direct Flash compatibility by its actual configuration, not an inference from Edge working. [Prism converter](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/conversion/vllm_d3.py), [shared readout converter](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/conversion/pplx_decider.py).

The server recognizes `COMMON_DECISION_TYPE_VLLM_D3`, evaluates named questions and returns `/v1/systemone` answers with zero output tokens. General context loading honors `attention.causal=false`; the full-attention mask is noncausal while the DeltaNet graph retains its scan. [Prism decision server](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/tools/server/server-decision.cpp), [Qwen35 graph](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L182), [context attention selection](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-context.cpp#L330).

**SOURCE-DERIVED:** Every noncausal decision prompt must fit inside one microbatch. `llama-context.cpp` asserts `n_ubatch >= n_tokens_all` for noncausal operation. Lowering microbatch size cannot turn a long bidirectional question into valid causal chunks. Unlike LFM3 d1's specialized no-cache decision graph, this pinned Qwen35 path still instantiates hybrid KV/recurrent storage. Its F16 attention allocation is 32 KiB per configured context token, plus approximately 50.25 MiB of F32 DeltaNet/convolution state per sequence before scratch. [Whole-pass requirement](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-context.cpp#L2323), [hybrid allocator](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L3254).

**INFERRED:** Qualify CPU correctness first, then Vulkan matrix products, RoPE, noncausal attention, normalization, DeltaNet, convolution and selected-code readout on the actual console. Short 330/1024-token decisions are sensible initial workloads. The generative 16K minimum does not require a decision model to use 16K inputs. A 16K hidden activation alone is 256 MiB at 4096-wide F32, and one FFN intermediate is 768 MiB; a materialized 16-head F32 attention score matrix would be 16 GiB. Tiled/fused attention can avoid that quadratic allocation, but the effective backend graph and buffers must be measured. No arbitrary decision-throughput prediction is justified.

**SOURCE-DERIVED / REPORTED:** FastFlow's separate NPU package is GPTQ Q4_K and reports about 5.7 GiB including a 0.96 GiB vision tower, with substantially larger whole-process peaks at 32K. It uses XDNA-specific execution and AVX512-BF16 host kernels. Neither its package size nor its memory/latency results are a measurement of these GGUFs or the PS4. [FastFlow Flash documentation](https://fastflowlm.com/docs/models/d3/), [NPU engine](https://github.com/FastFlowLM/FastFlowLM/blob/c0d6198c38d107b42ab5f2896979ea0e8497dac6/flm-dev-kit/FLM_DLL/detail/d3_npu/README.md).

## A substantial lossless-layout opportunity

**SOURCE-DERIVED:** The original readout is only 255×4096 F32 values, or 4,177,920 tensor bytes. The GGUF converter scatters these rows into a 248320-row LM head and fills all other rows with zero. The inspected ggml-org Q4_K_M stores this padded head in Q8_0, taking **1,080,688,640 bytes = 1030.625 MiB**; the community Q4_K_M uses Q6_K and **834,355,200 bytes = 795.703 MiB**. [Actual padding implementation](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/conversion/pplx_decider.py#L88).

**INFERRED:** A bespoke decision-only loader/graph could retain only the 255 active head rows and map code IDs to those rows. Retaining the ggml-org head's existing Q8_0 row bytes would require 1,109,760 bytes, saving about 1029.566 MiB without requantizing its learned values. Using the original FP32 readout would cost 3.984 MiB and save 1026.641 MiB, with a precision change upward rather than byte-identical quantized values. This is a **layout/graph optimization**, not another Bonsai quantization proposal.

This requires a new compact output tensor and server/readout index mapping; simply deleting zero rows from the current GGUF will not satisfy its declared tensor shape. Validate logits and probabilities against the full-head artifact because changing matrix shape/kernel can alter rounding. It is a worthwhile later optimization if the stock published file is too constrained. Text-only stock Q4 remains the initial compatibility test.

## What supports the quality claim

**REPORTED:** The source model card reports 55.8 on Jev Decision Index 0.3.2 text and 66.9 on its vision board, using the 12 October 2026 leaderboard snapshot. It reports first place among comparable-size entries and a Pareto-frontier position, not best overall model regardless of size. It lists Bespoke Nimble 9B at 54.7 on the same text board. These support “strong decision model for its size,” not an unqualified claim of current state-of-the-art. The card's 95 requests/s and 19.2 ms short-request results are MI325X results. [Author evaluation and methodology](https://huggingface.co/vllm-sr/d3-flash/blob/67e03e1bc157961c582ee7c6a35d9b15fada3dec/README.md).

**REPORTED:** Corresponding author cards give d3-mini 52.6, nano 38.9, lite 32.3 and edge 20.2 on that text index. Flash buys a smaller improvement over Mini than Mini buys over Nano, so include Mini as a memory/quality control if Flash is costly. Those are original-model board results; neither Q4 GGUF inherits them without evaluation. [Mini](https://huggingface.co/vllm-sr/d3-mini), [Nano](https://huggingface.co/vllm-sr/d3-nano), [Lite](https://huggingface.co/vllm-sr/d3-lite), [Edge](https://huggingface.co/vllm-sr/d3-edge).

**SOURCE-DERIVED:** The Semantic Router card explicitly says built-in questions have no calibrated thresholds. Default 0.5 and normalized-entropy confidence do not establish domain reliability. [Runtime qualification notes](https://vllm-sr.ai/docs/model-runtime/supported-models/decision-3/d3-flash/).

**INFERRED qualification:** Freeze model/runtime hashes and labelled examples; compare CPU/source probabilities with each published quant, then Vulkan. Record choice accuracy, probability error, calibration/Brier score and abstention at meaningful operational costs. Exercise option order, JSON/Unicode, question count, exact input limits and state-as-data behavior. Benchmark warm and cold 330/1024/4096-token jobs with 1/4/16 questions, actual peak RSS/GTT/VRAM and CPU fallbacks. Measure throughput and tail latency separately. Keep a small, bounded queue and make Flash a dedicated model service when loaded; coexistence with Bonsai is not presumed.

## Unknowns and proposed defaults

- No PS4 model run establishes Vulkan correctness, latency or allocation peaks. Default: short text-only CPU/reference parity followed by Vulkan qualification under the NixOS systemd service.
- Published Q4 files use different tensor policies, and their downstream calibration is unmeasured. Default: test prithivMLmods Q4_K_M and the ggml-org Q4_K_M control before selecting a smaller existing quant.
- Input-length feasibility is unknown. Default: begin with bounded 330/1024-token decision workloads, then 4K; do not impose a generative 16K requirement on this non-generative service or promise 32K.
- Compact-head support is not implemented. Default: retain it as a concrete optimization with exact byte savings and a parity gate, rather than assume the current loader accepts trimmed matrices.
- Current dated leaderboard claims are not a fresh all-model ranking. Default: describe the original Flash model as strong for its size and measure the exact deployed quant on Tom's decisions.
