# What Loyal compressed and what we can reproduce

**Pack of Pups inherits the sparse architecture and n-gram table from
Qwen4-35B-A3B. Loyal changed the weights and compressed different parts
at different precisions.** The public decoder specifies how to read those
weights. Rebuilding the same checkpoint from Qwen requires decisions the
decoder does not specify. The PS4 work preserves the published codes,
scales, rotations and lookup contents.

## Which checkpoint is which

| Release | Source and format | License stated by its publisher |
|---|---|---|
| [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README.md) | Post-trained multimodal model with routing, n-gram embeddings and multi-token prediction (MTP) | [Apache 2.0](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/LICENSE) |
| [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/README.md) | Text variant of Qwen4-35B-A3B with ternary routed experts, ternary Engram and mixed-precision shared weights | [Apache 2.0](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/LICENSE) |
| [Loyal 6GB](https://huggingface.co/LoyalAI/loyal-6gb/blob/5a1e0aadca6e25468146e0ef18e1f191102de693/README.md) | Separate dense Qwen3.8-27B derivative. Rotated TQ1_0 decoder, Q3_K head and Q2_K embeddings. 6.16 GB GGUF with its own runtime patch. | Apache 2.0 |
| [Underdog Saluki 27B 1.0](https://huggingface.co/LoyalAI/Underdog-Saluki-27B-1.0/blob/d258ed882da9a5105cc9dfce55af15b6cb63ae62/README.md) | Qwen3.8-27B via [ISTA-DASLab GSQ-RCO](https://huggingface.co/ISTA-DASLab/Qwen3.8-27B-GSQ-RCO-GGUF), mixed IQ2 GGUF for stock llama.cpp. 7.89 GB. | CC BY-NC 4.0 for Saluki |

[Saluki's release article](https://loyal.ai/saluki) describes evaluation and
credits the 2-bit starting point. That lineage supplies no evidence for
using GSQ-RCO on Pups. The [CHiPS derivative](https://huggingface.co/Kujirachan/Loyal-6GB-CHiPS-Abliterated-GGUF)
edits the separate Loyal 6GB model. Its author describes a targeted
behavioral intervention. It does not document Loyal's Pups training
procedure or establish a coding improvement on this checkpoint.

## What is inherited

I compared the parsed [Qwen configuration](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/config.json)
and [Loyal configuration](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/config.json)
at the listed revisions. They agree, including fields for components
absent from the packed release. The [Qwen tensor index](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json)
contains 1,466 names. The [Loyal output map](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/pack.json)
contains 1,102, all present in Qwen. The difference is exactly 333
`model.visual.*` and 31 `mtp.*` tensors. An MTP option in the configuration
alone cannot supply a trained draft head. The name comparison establishes
correspondence only. Values require a separate numerical comparison.

* All 40 layers retain 256 routed experts, eight selected per token,
  plus the shared path. One expert has 3 × 2,048 × 512 coefficients.
  The routed component touches 1,006,632,960 coefficients per token
  before counting shared computation. It has 32,212,254,720 in total.
  The advertised roughly 3B active includes more than the routed portion.
* Qwen already had the bigram and trigram embeddings at its second
  layer. Loyal stores 128 shards of 1,250,028 rows × 128 coefficients,
  or 20,480,458,752 entries including padding. A token selects sixteen
  rows, eight for each order. These 2,048 values depend on recent token
  IDs. They can be requested before the second layer. The corresponding
  routed expert IDs depend on hidden states that evolve through the model.
* Qwen documents a hybrid stack of 30 recurrent layers and ten sparse
  attention layers. Published context capacity does not certify the
  memory footprint or numerical quality of a given PS4 implementation.

## Where the 6.9× figure comes from

The following totals use the 149 files named by the pinned
[SHA256SUMS](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/SHA256SUMS).
The manifest itself, repository art and separate engine caches are excluded.

| Group | Stored bytes | Why it occupies that space |
|---|---:|---|
| Routed experts | 8,707,544,480 | Four packed shard files and four additional step files |
| Everything else except Engram | 2,922,695,508 | Shared layers, input and output matrices, small tensors, configuration, tokenizer, decoder and other metadata |
| Subtotal | 11,630,239,988 | The 11.6 GB headline |
| Engram | 4,416,098,944 | Ternary codes and one FP16 scale per row |
| Total | 16,046,338,932 | About 16.05 decimal GB |

Loyal's [unpacker](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py)
emits the retained 55,518,065,827 tensor entries, including 35 int64
indexing constants. At two bytes per remaining entry the payload is
111,036,131,864 bytes before container headers. Dividing by the packed
download gives 6.92×. Qwen's complete index reports 113,646,523,896 bytes,
including the omitted components. The 111.04 GB denominator describes
expanded Pups. Expansion produces **Loyal's** approximate BF16 matrices.
It cannot recover values discarded or changed during compression and training.

### The routed expert decoder

1. Read five base-three digits from each byte, least significant first,
   and subtract one from each digit. This takes 1.6 bits per coefficient
   before shard padding.
2. Each 256-coefficient group shares one FP16 scale, adding 0.0625 bits per
   coefficient. Within it, every group of four uses one two-bit selector,
   adding another 0.5. **The total is 2.1625 bits per routed coefficient**
   before padding and metadata. The step files alone occupy 2,013,308,128
   bytes. Removing them would change the model.
3. For a quartet with `k` nonzero trits and selector `c`, compute
   `step = clamp(1 + levels[c] / sqrt(max(k, 1)), 0.125, 2)`.
   Multiply each trit by the group scale and step. Use the exact four
   levels in the published manifest. The same trit can have different
   magnitudes in different quartets.
4. Multiply by the stored sign vector for the input width. Apply a
   normalized 512-wide Walsh-Hadamard transform to each block of the row.
   The reference rounds the reconstructed matrix to BF16. The resulting
   coefficients in the original basis need not be ternary.

A runtime can move the signed rotation onto the input activation so the
dot product uses the compact coefficients. For a row `w = a D H`, one
computes `w x = a (D (H x))`, with diagonal sign matrix `D` and normalized
Hadamard matrix `H`. This equivalence holds in real arithmetic. Rounding
the matrix first and changing reduction order can alter logits and even
routing near a tie. Test these cases independently of byte preservation.

### Other tensors

* Engram uses five trits per byte and an FP16 scale for each 128-entry row.
  This costs about 1.725 bits per entry. There is no expert step selector
  or rotation in the table decoder. One token's logical lookup needs
  sixteen rows, with 4,096 bytes if the selected values are expanded to
  BF16. [Page packing](../engines/loyal/engram.py) can require up to sixteen
  separate 4 KiB reads. These are three different quantities.
* The shared and embedding files hold 426 unsigned-byte matrices with
  FP16 scales per 128 coefficients. The decoder subtracts 127 from the
  stored code, scales and rounds to BF16. The small-tensor file retains
  465 BF16 tensors and three int64 arrays. Calling every parameter ternary
  would give the wrong storage and compute budgets.

## What a matched comparison can establish

The [earlier public manifest](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/8eebc94097fdae7e118df13ae9187e68de80773d/SHA256SUMS)
and current one contain identical hashes for all 149 entries. Both cards
already describe the factuality revision. Loyal says it updated 22
attention projections. These two commits cannot isolate those edits or
supply the earlier benchmark checkpoint.

Compare the same retained tensor names and shapes across three boundaries.

1. **Qwen versus Loyal's official BF16 expansion.** Measure original
   differences by matrix family, scale and relative error. A difference
   combines any training, editing and quantization effects. It cannot
   assign a cause to any one of them.
2. **Loyal BF16 versus native packed execution.** Reuse identical token
   IDs, input activations, chunk shapes and summation precision. Record
   projection error, router logits, distance between ranks eight and nine,
   selected expert sets and output rankings. Qwen explicitly warns that
   compatible chat templates can produce different IDs for the same text.
3. **Runtime versus runtime.** Verify [expert planes](../engines/loyal/prepare.py),
   row data and [release hashes](../qualification/evidence/2026-12-21/loyal/native/MODEL.sha256)
   before attributing differences to kernels. Compare [native results](PUPS-NATIVE.md)
   separately from hardware qualification.

The published files specify decoding. They do not specify a reproducible
encoder, the objective used to choose trits, signs, scales and levels,
the calibration data, or any optimizer, distillation or quantization-aware
training schedule. Inferring such a recipe from the decoder is an open
experiment. The developers' linked Pups landing page was inaccessible
during this review. No model or runtime change was made for this analysis.

## Quality and memory claims

Loyal's published scores belong to its first checkpoint. Dividing each of
the seven listed scores by its Qwen baseline and averaging gives 91.88%.
The first three rows concerning tasks and tools average 95.50% to two
decimals. The launch post's 96% is compatible with a narrower grouping
and rounding. Its exact aggregation was not documented in the card.
MBPP+ was 65.3 versus 70.9. No matching PS4 benchmark has established
retention for the factuality revision.

The launch claim of 3.4 GB concerns active parameters during generation.
It is neither the complete file footprint nor a measured amount of memory
left over for context. At 850,688 bytes per prepared slot, 320 cold expert
requests alone would read 272,220,160 logical bytes for one token. Cache
reuse changes that workload. A real operating budget must include runtime
state, the selected context, I/O buffers, resident shared weights, cached
experts and OS memory. No extra quantization is needed to test that budget.
