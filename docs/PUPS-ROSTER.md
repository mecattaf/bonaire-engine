# A roster of specialists on one PS4

**Start with one immutable Pups checkpoint, one request at a time and
named procedures.** A code reviewer and a test writer can use different
instructions and tools today. A learned specialist would additionally
need compatible adapter weights, an execution path and independent
quality checks. No learned Pups adapter is established by this study.

A roster entry should tell the coordinator which base revision, procedure,
tools, context limit and validation checks apply. For a future learned
entry, add the adapter digest, target tensors, rank, factor orientation,
scaling rule, precision and activation policy. A name is a convenient
selector. Resolve it to an immutable version before constructing a
prompt. Pin that version through the last generated token.

## Storage, residency and execution

A separate full checkpoint incurs its own file footprint. To change
between Pups and dense Loyal 6GB, finish the job, drain I/O, release the
previous model and admit the next from scratch. Their architectures and
packed layouts differ. Never reuse their recurrent state or KV cache.
[CHiPS](PUPS-QUANTIZATION.md) is a derivative of the dense checkpoint.
Its published GGUF alone supplies no drop-in adapter for Pups.

[LoRA](https://arxiv.org/abs/2106.09685) can instead leave a compatible
base frozen and apply a low-rank residual. For an input of width *d*,
output of width *m*, and rank *r*, the additional calculation is
`scale × B(Ax)`. A has shape *r × d* and B has shape *m × r*. With FP16
factors the payload is `2 × r × (d + m)` bytes. Each use adds
`r × (d + m)` multiply-accumulates per token, plus scaling, addition,
conversion and any dispatch costs. Keeping these factors separate
preserves the original packed weights. A nonzero residual changes
predictions and can also change the subsequent expert routes.

The [pinned Pups map](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/pack.json)
has 30 linear-attention `out_proj` and ten full-attention `o_proj` tensors,
each with 2,048 rows and 4,096 columns. The
[22 numerical outliers](PUPS-REVISION.md) are an illustrative subset.
The [rank study](PUPS-SPECTRUM.md) measures the differences from Qwen.
It cannot establish whether Loyal used LoRA. The following are arithmetic examples with rank 8 and
separate FP16 factors.

| Target set | One adapter | Eight stored | Extra MACs per token, one active |
|---|---:|---:|---:|
| One output | 96 KiB | 768 KiB | 49,152 |
| 22 outputs | 2.0625 MiB | 16.5 MiB | 1,081,344 |
| 40 outputs | 3.75 MiB | 30 MiB | 1,966,080 |

Eight files on disk can cost one adapter's factor memory if only one
is loaded. Eight resident sets still occupy eight times the payload
with only one selected. If all eight residuals run at every target,
their arithmetic multiplies by eight. This estimate excludes container
metadata, alignment, work buffers, page cache, temporary overlap during
replacement and prompt state. Separate factors for every routed expert
would scale with all stored experts, even though only eight per layer
run for a given token.

The [native trial](../engines/loyal/pups/trial.cpp) reserves 432 + 3,008
MiB before allocating 256 to 4,096 [expert slots](../engines/loyal/cache.h)
of 850,688 bytes. The [branch lab](../engines/loyal/pups/branches.cpp)
reserves another 68 MiB. A 3.75 MiB payload is equivalent to 4.62 slots
in raw bytes. Charge the real peak before sizing the cache and retain
all admission and thermal checks. On a constrained host, a smaller
expert cache can raise HDD traffic. A resident base saves repeated
initialization only if the runtime keeps it alive. Current separate
trial invocations must pay their actual reload costs.

## Which serving ideas transfer?

| Primary source | Practical lesson |
|---|---|
| [Transformers PEFT integration](https://huggingface.co/docs/transformers/main/en/peft) | `set_adapter` selects a named adapter. Deactivated adapters remain resident. Use explicit unloading or budget them all. |
| [vLLM named LoRAs](https://docs.vllm.ai/en/stable/features/lora/) and [configuration](https://docs.vllm.ai/en/stable/api/vllm/config/lora/) | An adapter name can be served as the requested model. The number cached on CPU and the number allowed per batch are separate limits. Use a preapproved local list and avoid exposing a dynamic loader. |
| [S-LoRA](https://arxiv.org/abs/2311.03285) and [Punica](https://arxiv.org/abs/2310.18547) | S-LoRA budgets adapters and KV together. Punica batches heterogeneous residuals on CUDA. These are useful design precedents. Neither establishes throughput on Jaguar or Bonaire. |
| [RouteLLM](https://arxiv.org/abs/2406.18665) | Select the least expensive qualified option for a whole request using measured preferences and cost. Its strong/weak model results require fresh calibration for a Pups roster. |
| [PEFT Arrow](https://huggingface.co/docs/peft/package_reference/lora#arrow) | Token-wise routing can combine several trained adapters. It would require scoring and executing selected residuals during generation. Start with one choice per job. |

These interfaces are references for behavior. They do not make a
Transformers or vLLM adapter executable by the custom Pups decoder. The
[projection code](../engines/loyal/pups/weights.h) has both named and
matrix-only overloads. For output-only adapters the two return sites
in [the attention implementations](../engines/loyal/pups/graph.h) carry
the layer prefix and the correct input vector. Check shapes and identity
there before any future residual. A generic matrix shape alone cannot
distinguish the forty targets.

## Which state could survive a switch?

The strongest candidate for sequential use here is the
[final mixer experiment](PUPS-ADAPTERS.md). A rank-8 pair of projections
there uses 135,168 parameters, or 528 KiB with FP32 factors.
[Model::append](../engines/loyal/pups/trial.cpp) finishes every decoder
layer, advances position and returns on a non-final chunk **before**
running the final mixer. For fixed token IDs and identical chunking, an
adjustment confined to this mixer has no path back to the stored
recurrent or attention state. It can change the next token.

That structure suggests a specific test. Keep an authenticated common
prefix ending before the final prompt token, then evaluate the remaining
token and selected readout separately per branch. Compare each branch
with its own fresh run using the identical chunk schedule. A later
variant could retain the last 8,192 FP32 values before the mixer
(32 KiB) and evaluate each candidate mixer and vocabulary projection
from the same feature vector. The present snapshot omits that vector.
Never reuse the previous specialist's logits. Once generated IDs
diverge, keep each continuation separate. Require a verified readout-only
target list and parity checks before enabling cross-adapter reuse.

[vLLM's prefix cache](https://docs.vllm.ai/en/stable/design/prefix_caching/)
includes adapter identity in block keys and supports an isolation salt.
For this engine keep the exact prefix IDs, chunk size and executable
identity already checked by [snapshots](../engines/loyal/pups/snapshot.h).
Also bind the adapter digest and execution settings, base release,
tokenizer and template version, activation boundary and authorization
scope. A binary digest cannot distinguish external adapter files selected
by the same executable. A reused display name cannot distinguish updates.

* **One base, different roles.** If the token IDs are identical up to
  the branch point and the access scope and execution identity match,
  [branch rewind](../engines/loyal/pups/branch_point.h) can reuse that
  prefix. Put the varying instruction after the common input when the
  task permits. Count shared work once in a serial batch.
* **Decoder-block adapter A to B.** End the first request. Drain outstanding
  work and discard its prompt state. Start B from a clean prefill even
  for identical text. A changed output can affect later layers, recurrent
  matrices, convolution rings, indexed keys, incomplete groups and KV.
  Matching token IDs only recover the lexical address history. Immutable
  base expert bytes may be reusable under their own identity if a future
  loader retains them. Never treat a warm expert cache as a valid prefix.
* **A possible future exception.** [Activated LoRA in PEFT](https://huggingface.co/docs/peft/v0.22.0/package_reference/lora)
  requires an adapter designed to start at a specified invocation sequence.
  A clean prefix ending strictly before that sequence can be shared.
  Keep the original clean state and isolate each adapted continuation.
  This would require native support and a fresh equivalence test across
  every recurrent and indexed state component. Delaying an ordinary
  adapter changes its semantics.

## How to qualify the roster

1. Give [exact graph lookups](PUPS-RESOLVE.md) to deterministic code.
   For explanation or synthesis, route by task type and authorized tools.
   A changed procedure, model or adapter starts a new calibration record.
2. On held-out projects, compare the base alone, base with procedure and
   the proposed specialist with the same evidence, context and generation
   budget. Measure exact task passes, tests, regressions on unrelated
   tasks and abstentions. Retain the cheaper path when evidence of a gain
   is weak. Escalate unresolved tasks according to measured risk.
3. Alternate A, B and base on identical prompts and compare each run with
   an isolated reference. Require rejection of stale snapshots and
   same-name replacements. Include failed loads and interrupted switches.
   A zero residual can check numerical preservation. It cannot establish
   that a nonzero adapter is correctly trained, routed or isolated.
4. Measure cold start, time to first token, repeated prefill cost, peak
   memory, requested bytes and physical reads separately. Test grouped
   and alternating jobs with the same order controls. The
   [existing role replay](PUPS-PROFILES.md) concerns cache replacement on
   unchanged prompts. Its read savings cannot be assumed after an adapter
   changes hidden states.

Four consoles could each hold a different approved role and execute
independent jobs. Exchange bounded task inputs and checked results.
Each console still needs to pass single-machine admission with its own
active footprint. No additional hardware or permanent server is assumed.
