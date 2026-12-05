# From prepared Bonsai weights to an executable extension

The Bonsai 2.5 / Qwen3.8-derived 27B target is active alongside Garlic 9B
feature parity, including MTP. Its distinct 64-layer/851-tensor path now has
actual PTQ/PQ full-vocabulary CPU I/O and source-bound capacity proofs.
Complete 27B execution remains unimplemented; the current live GPU map does
not fit full residency. The exact kernel's native TTM configuration provides
a PTQ capacity hypothesis to test with an attended future boot before
introducing a streaming runtime. See the
[overnight findings](operations/overnight-mtp-27b-2026-12-05.md).

The next executable graph should build on the 9B descriptor and its existing
actual-weight layer fixtures. The 2B model is a useful parallel target because
its state and KV allocations are smaller, but its tied head and Hadamard-v2
contract require their own implementation. Both now have actual-source CPU
embedding/head evidence. Neither has executed a complete model here.

This work targets the original 2013 PS4 running Linux, Liverpool and the
repository's gfx704 contract. Source checkpoint `9c667c96` and its nine v4
prepared artifacts remain immutable preparation evidence. A new graph, kernel
or tokenizer creates new evidence; it does not change those historical proofs.

## The actual two models

The pinned [2B inventory](../packages/inventories/bonsai-2b-ptq.json) and
[9B inventory](../packages/inventories/bonsai-9b.json) contain these dimensions.
GGUF matrix dimensions below are `[input columns, output rows]`.

| Property | Ternary Bonsai 2 2B PTQ1_0 | Ternary Bonsai 2 9B PTQ1_0 |
| --- | --- | --- |
| Pinned HF revision | `a6032a5089ac27e96be3a80c7b42d1ad0bd89887` | `82265ccc78ddaac4700286a35e9badcc32376dd9` |
| Tensor count / transformer layers | 320 / 24 | 427 / 32 |
| Recurrent / full-attention layers | 18 / 6 | 24 / 8 |
| Hidden / FFN width | 2048 / 6144 | 4096 / 12288 |
| Full-attention query / KV heads | 8 / 2 | 16 / 4 |
| Full-attention head width / rotary width | 256 / 64 | 256 / 64 |
| Recurrent key / value heads, each width 128 | 16 / 16 | 16 / 32 |
| Hadamard version / block | v2 / 512 | v1 / 4096 |
| Explicit sign-vector widths | 2048, 6144 | 4096, 12288 |
| Vocabulary table | `token_embd.weight [2048,248320]`, also the head | Separate embedding and `output.weight`, each `[4096,248320]` |
| Norm and alpha/beta weights | F32 | F32 |

For example, recurrent block 0 uses `attn_qkv.weight [2048,6144]` on 2B and
`[4096,8192]` on 9B; `attn_gate.weight` has output width 2048 or 4096. Its
`ssm_alpha.weight` and `ssm_beta.weight` are F32 `[2048,16]` or `[4096,32]`
and read unsigned, unrotated normalized input. Block 3 is full attention:
`attn_q.weight` outputs 4096 or 8192 because each query head includes its gate;
K and V each output 512 or 1024. The Q/gate view must preserve that interleave.

The existing descriptor and assembler deliberately reject the 2B branch:
24 layers, block 512, version 2 and an absent `output.weight` each need explicit
support. Their current folded-output import also requires grouped metadata
before considering equal key/value head counts. On 2B the head permutation
has repetition factor 1, so it is identity; that fact needs a model-specific
convention receipt rather than an invented `gdn_v_grouped:true` field.

Prism's pinned loader makes v2's output alias the latent embedding table.
Lookup applies inverse `D(H512 x)` after decoding a row. The head applies
forward `H512(Dx)` after final normalization, then multiplies by that same
stored table. `H512` acts independently on each contiguous block and uses
the F32 normalization constant for 512. Keep one physical table allocation.
[Loader and tied-table binding](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2089),
[input/output transform order](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L1684).

## Current evidence and its boundary

- The [9B CPU I/O receipt](../qualification/evidence/io/actual-9b-io-cpu-final.json)
  covers eight embedding rows and three complete 248320-row head fixtures.
  Worst head NMSE is 9.52e-14 against its frozen 1e-7 limit, with exact top-10
  IDs. The runner shares original norm weights as fixture input; a separate
  [prepared-norm comparison](../qualification/evidence/io/independent-norm.json)
  checks their prepared bytes. Its native embedding kernel is `builds` only.
- The separate [2B CPU protocol](../qualification/evidence/bonsai2b-io/protocol.json)
  and [actual receipt](../qualification/evidence/bonsai2b-io/actual-cpu.json)
  cover the tied table, prepared/source norm reads, eight embedding rows,
  block 512 transforms and three complete heads. All 15 cases and six negative
  controls pass; the worst numerical NMSE is 8.93e-14 against 1e-7 and top-10
  IDs match. Original blocks use the independent pinned Prism C decoder;
  transforms also use a dense parity-matrix reference with FP64 accumulation.
- The [2B native transform bundle](../kernels/qwen35/basics-v2/README.md)
  contains `fwht_512` and `ifwht_512`. Its offline compiler/resource audit
  passes. Native GPU numerical execution remains pending.

These are external-input I/O fixtures. No hidden vector in those head tests
was produced by a complete 24-layer or 32-layer transformer. Exact packing,
CPU I/O parity, native compilation, model-logit parity and console qualification
remain different claims. See [the full coverage map](../ADAPTATION-COVERAGE.md)
for the existing 9B recurrent and attention block evidence.

## One tokenizer implementation, separately bound identities

The [actual archived-header comparison](../qualification/evidence/bonsai2b-io/model-metadata.json)
finds identical tokenizer arrays and template for both sources: 248320 tokens,
247587 merges, GPT2 BPE with `pre=qwen35`, and a 7756-character Jinja template
whose UTF8 SHA256 is
`a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715`.
The exact arrays remain in each archived GGUF header; inventory JSON contains
their encoded digests, not enough data to instantiate a tokenizer.

The implementation sequence is:

1. Extract or bind an immutable tokenizer asset from the exact published
   source. Preserve token byte strings, order, merges, token types, the Qwen35
   pretokenizer and special-token policy. Define the actual `tokenizer.json`
   schema before populating the runnable recipe's currently null hash.
2. Use the pinned upstream vocabulary implementation as an independent
   oracle. Its public API has `vocab_only`, `llama_tokenize` and
   `llama_token_to_piece`; test the selected artifact and build rather than
   assuming a metadata-only GGUF will load. A Hugging Face tokenizer JSON is
   acceptable only after exact parity with these GGUF arrays and behavior.
3. Use the existing full upstream Jinja path for the exact template, or prove
   another implementation byte-identical. The public
   `llama_chat_apply_template` API only supports predefined templates and
   cannot establish full Jinja equivalence by its name. Preserve the explicit
   `enable_thinking` option and generation suffix.
4. Freeze byte/token fixtures: empty and leading spaces, repeated newlines,
   contractions, combining marks, emoji, Japanese, numeric runs, literal
   special-token text with parsing on/off, system/user/assistant turns and
   both thinking modes. Test malformed roles/content as rejection cases.
5. Test incremental detokenization across incomplete UTF8 pieces. Preserve raw
   output token IDs separately from displayed text and reasoning fields.

The source-specific pretokenizer includes combining marks; substituting the
older Qwen2 regex is a real compatibility change. Special IDs measured in
both source headers include `<|endoftext|>` 248044, `<|im_start|>` 248045, `<|im_end|>` 248046,
`<think>` 248068 and `</think>` 248069. `add_bos_token` is false. Use the pinned
vocabulary's complete end-of-generation set rather than assuming that a
single EOS field describes every stop condition.
[Vocabulary](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-vocab.cpp#L400),
[public API](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/include/llama.h#L1280),
[Jinja implementation](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/common/chat.cpp).

Start with text messages. The template's image/video placeholders do not
implement a vision projector, multimodal positioning or tool execution.
Declare unsupported input types explicitly before formatting a prompt.
NAS may own this text preparation while the console consumes raw token IDs;
the exact tokenizer/template identity still belongs to the model package.

## Graph and runtime work in dependency order

| Slice | Concrete implementation | Required validation before the next slice |
| --- | --- | --- |
| Model conventions | Keep 9B's existing descriptor; add a separate 2B 24-layer/v2/tied-head descriptor and import branch after its convention audit. Preserve published norm multipliers, negative A, signs and F32 gates. | Exact source/header identity; wrong version, sign order, double fold, duplicate head and double permutation fail. Do not edit historical v4 prepared artifacts. |
| Prepared-data loader | Consume `BNR-MODEL-IDX-1` through a published-model C loader. Resolve named tensors to typed buffer references; allocate all destinations before reading, and alias the 2B head to its embedding allocation. | Bounded streaming, whole-file and per-piece identities, absent/extra/overlapping records, unload/fence ownership and GPU visibility. `BNR-WEIGHT-IDX-1` is an offline preparation format. |
| I/O device path | Bind the existing generic PTQ gather to the correct width, model-specific inverse transform, final norm, forward transform and complete head projection. | CPU receipts above plus exact native ABI/resource evidence; device qualification additionally needs kernel execution. Full 248320 row identity; no Garlic reduced-vocabulary map. Both scalar and batched consumers preserve packed codes/scales. |
| Single-token graph | Implement a published-model family engine over the existing common sink. Compose three recurrent blocks followed by full attention, then repeat through all 24/32 layers. Record intermediate named tensors and state. | Actual token inputs against pinned graph reference; per-block and final-logit checks, zero/nonzero initial state, known wrong basis/head-order controls. External hidden-state head fixtures alone cannot satisfy B2/R5. |
| Prompt and state frontier | Begin with serial-token equivalence, then bounded multi-token prefill. Carry FP16 K/V, FP32 convolution and recurrent state through the existing session/fence boundary. | One-pass versus chunked prefixes; final logits and every persistent state component; positions and lengths around 1/64/16384 and batch boundaries. A partial failure poisons the model state. |
| Sampling and text | Expose complete logits and committed frontier before adding configured sampling. Keep the pending sampled token distinct from tokens whose model state has completed. | Frozen candidate distributions, seeded draws, stop tokens, penalty-window history and continuation. Verify the sampler independently of model logits first. |
| Runnable package | Bind selected providers, descriptor, tokenizer/template, capacity ledger and named proofs into the existing assembler. | B0/R1, B0/R2, B1 conventions, B1/R4, B2/R5, convention-import receipt and all provider parity. Original-console gates and capability-specific operations remain separate. |

For the single-token graph, preserve attention Q/gate separation, per-head
normalization, text MRoPE, causal cache writes and sigmoid gating. Recurrent
blocks require four-tap causal convolution, the published L2 epsilon rule,
gate activation, FP32 state update and gated output normalization. FFN uses
separate gate/up projections and SiLU multiplication before down projection.
Keep the original normalized input alive for F32 alpha/beta while transformed
inputs serve folded PTQ projections. [Pinned model graph](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L180).

The current C package path is the Garlic control with its own PMQ5 index,
numerics and sampler. Reuse its ownership and submission machinery after
matching their contracts; changing its model name cannot implement Bonsai.
Keep existing frozen block tolerances. Freeze any new whole-model criteria
before the run, including reference backend/precision, checkpoints and
negative controls; CPU matmul with quantized activations is not the sole
oracle for an intended F32 execution path.

## Sampling is an explicit model policy

The source GGUF stores temperature 1, top_k 20, top_p about 0.95, min_p 0 and
repeat penalty 1 for both models. It omits the recommended presence penalty.
The pinned 2B card specifies thinking-mode presence penalty 1, and non-thinking
temperature 0.7/top_p 0.8/presence penalty 1.5, over the last 64 tokens.
[Pinned 2B recommendations](https://huggingface.co/prism-ml/Ternary-Bonsai-2-2B-gguf/blob/a6032a5089ac27e96be3a80c7b42d1ad0bd89887/README.md#best-practices).

Implement an explicit supported sampler configuration, preferably using the
pinned upstream CPU chain as the reference before considering a GPU sampler.
Record operation order, history window, prompt-token acceptance, RNG algorithm
and seed. Matching only temperature/top_p is insufficient; library RNG and
floating reductions can alter seeded draws. A greedy diagnostic path can help
logit parity, while model-card behavior remains a separate tested policy.
The control's min_p 0.05 sampler and reduced row map do not supply this policy.
[Chain construction](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/common/sampling.cpp#L378),
[sampler defaults and order](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/common/common.h#L240).

## Keep source interfaces and native build compatibility distinct

A model adaptation owns the descriptor, loader, graph, tokenizer/template,
sampling policy, independent references and fixtures. Compile that source
with the standalone engine, using [`bne_sink`](../engines/common/engine.h),
buffer IDs/offsets and statically selected numeric interfaces. The first
published-model API needs raw-token evaluation, complete logits, exact state
frontier, reset and explicit failure/capability results. Reuse the common
loader, fences, governor and bounded stream; do not introduce a model daemon.

The native kernel contract separately fixes PKRN bytes, target, resource
registers, kernarg offsets/types, local size, wave width, numerical interface,
compiler and source hashes. A Linux host executable has its own CPU ABI and
must target the PS4's CPU, not inherit the build machine's `-march=native`.
An extension source API floor can be versioned when a real second provider
needs it. A downloadable native module would additionally need exact host
build compatibility; the current declarative catalogue promises none of that.

Contributions can therefore arrive as small, reviewable source slices with
independent receipts: tokenizer parity; 2B conventions/transforms; published
loader; 9B single-token graph; 2B actual blocks; prefill; sampling; device proof.
Use the [existing extension manifest](EXTENSIONS.md) and
[Gufo automation lessons](GUFO-AUTOMATION.md). Commit implementation first,
then bind catalogue source pins and evidence in a later commit. Hosted checks
cover source/metadata and small fixtures; attended original-PS4 runs remain
explicitly selected operations.

## Capacity is a later measured gate

The actual metadata gives these useful allocation components at 16384 tokens.
They preserve FP16 K/V and FP32 state and count the tied 2B table once.

| Calculated component, bytes | 2B | 9B |
| --- | ---: | ---: |
| Weight tensors, each aligned to 256 bytes | 418191360 | 1986453504 |
| Full-attention FP16 K+V | 201326592 | 536870912 |
| FP32 recurrent state | 18874368 | 50331648 |
| Three-token FP32 convolution history | 1327104 | 2359296 |

This excludes working buffers, code/arguments/readback, allocator maps,
tokenizer/text memory, OS, snapshots and load transients. It is not a loader
plan, a memory-fit result or a thermal qualification. A model-specific ledger
must include those costs and measured per-unit limits before loading. Keep
the 16K floor; a smaller diagnostic input cannot establish the advertised
context capacity. Follow the [arrival and headless plan](operations/original-2013-arrival.md)
and its gated thermal sequence before any console execution.

## Tokenizer follow-up on 4 December

The [frontend qualification](../qualification/evidence/tokenizer/README.md)
now preserves an exact zero-tensor native GGUF tokenizer component shared by
the actual 2B and 9B sources. It keeps all 248320 token rows and the exact
7756-byte template, with source licences/notices attached. CPU-only native
CLI/vocabulary and full common Jinja fixtures are separate from model execution.

The investigation found three real incompatibilities: the upstream file named
`ggml-vocab-qwen35.gguf` has the wrong vocabulary; base HF JSON omits 250 GGUF
rows; and base2B's template has a different default for thinking. It also found
an input-normalization difference: HF JSON uses NFC, while pinned Prism43
qwen35 BPE preserves the original bytes. The failed HF-NFC run remains
preserved. The qualified reference explicitly implements the GGUF/Prism
contract with normalizer=None and the exact GGUF added-token policy; it makes
no unmodified-HF-pipeline parity claim.

That gives the next frontend implementation a concrete asset and behavior
contract. It does not satisfy the blocked graph recipe's `tokenizer.json`
format/loader integration. Preserve native prompt-part input-origin semantics
before adding a serving interface, and keep tool/multimodal behavior outside
the text-only qualification until separately implemented and tested.
