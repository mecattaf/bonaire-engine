# Which expert decisions change between Qwen4 and Pack of Pups?

The comparison uses identical token IDs at every scored position. The
[coding input](../qualification/evidence/2026-12-21/loyal/coding.json)
has 54 positions and the
[review input](../qualification/evidence/2026-12-21/loyal/review.json)
has 164. Each model sees the same prefix at each position. Predictions
never become inputs. Only the final position predicts the first token
beyond each prompt.

## Matched results on Strix

**The first prediction agreed on both prompts even though most layers
selected different sets of experts.** The coding prompt stops at
`return a /`. Both models chose token 292, a space followed by `b`. The
review prompt ends at the assistant turn. Both chose token 248068,
`<think>`. At just those two positions, 37 of 40 and 36 of 40 expert
sets differed. Neither prediction demonstrates that the model can
finish the requested work.

The [summary](../qualification/evidence/2026-12-21/loyal/forward/summary.json)
and the two per-position traces below capture the full run. Each row of
the following table counts all positions in one prompt.

| Prompt | Expert IDs in common | Changed sets | Changed first expert | Mean selected TV | Changed top output | Mean output TV | Mean output KL |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Coding](../qualification/evidence/2026-12-21/loyal/forward/coding.jsonl) | 12,331 / 17,280 | 1,968 / 2,160 | 656 | 0.2810 | 1 / 54 | 0.0688 | 0.0646 |
| [Review](../qualification/evidence/2026-12-21/loyal/forward/review.jsonl) | 38,762 / 52,480 | 5,831 / 6,560 | 1,797 | 0.2555 | 57 / 164 | 0.3177 | 0.5163 |

At coding position 29, Qwen's leading token was `(` and Loyal's was
`(a`. Even a single changed ID can represent different lengths of
the same character prefix. At the final coding position four of the
five leading IDs matched and the top logits were 24.222 and 23.202.
For review three of five matched and the top logits were 37.952 and
35.448. The corresponding final output TV values were 0.00265 and
1.34 × 10⁻¹⁰.

**Controlling the router input matters.** When both gate matrices
scored Qwen's activation, the two selected sets shared 63,507 of
69,760 IDs (91.04%). With each model following its own trajectory,
that fell to 51,093 (73.24%). The number of rows with any substitution
rose from 4,741 to 7,799. These are paired counts. Subtracting them
cannot attribute all additional changes to a particular component.
Even layer 0 at position 0 differs on both prompts, before the first
Engram read. Mean post-layer residual cosine fell from 0.9945 to 0.8898
between layers 0 and 39 for coding, and from 0.9927 to 0.8764 for review.
A cache trace from the parent checkpoint would therefore misrepresent
the packed model's expert requests.

**Historical control.** The current Loyal pass matched the archived
final five IDs in order for both prompts and all 2,160 coding route sets.
For review it matched 6,548 of 6,560 route sets. The first changed set
was layer 27, position 16, where the current eighth and ninth logits
were separated by 0.00000143. The current unmodified
`loyal_trace.trace()` independently produced the same review route
digest (`e190b56853e8c49bb05c0ff39c01c66336cda0a2886aac84ab265008d198c7ad`)
as this driver. The cause of the historical difference remains unresolved.
The two-checkpoint figures above compare live passes. Peak resident
memory on the compute host was 3,174,268 KiB including mapped pages.
File cache and other system memory are outside that metric.

## How to read the measurements

* Each of 40 layers makes an independent selection at each position.
  There are 8,720 rows of decisions and 69,760 selected expert IDs per
  model. Overlap ignores order. A set change can be a single substitution.
  An order change includes both substitutions and pure permutations.
  A top-one change means the first ID differs.
* `same_input_overlap` scores the two router matrices on Qwen's own
  pre-MLP activation. This controls for upstream activation differences
  at that decision. The actual forward passes each use their own
  activations, routing weights and experts. The controlled calculation
  leaves both passes untouched.
* `router_tv` and `router_kl` compare the full 256-way softmax. The MLP
  uses only eight entries. `selected_tv` compares the actual normalized
  weights on the union of the selected IDs, with zeros for absent IDs.
  Equal sets can have different weights.
* Residual cosine and relative L2 compare the four post-layer streams
  flattened together per token. Relative L2 divides the norm of the
  difference by the Qwen norm. The residual includes prior layers,
  attention, shared and routed experts and, from layer 1, Engram.
* Output TV and KL use all 248,320 logits via temperature-one softmax.
  TV is half the L1 distance between the probabilities. KL is
  `KL(Qwen || Loyal)` in nats. The top-five lists contain raw model
  logits. Positions and layers start at zero.

## What this checks

This is a Strix CPU diagnostic with the
[local text equations](../references/loyal_trace.py), derived from
[Transformers Qwen4 MoE](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py)
under Apache 2.0. See the [checkpoint revisions and licenses](PUPS-QUANTIZATION.md).
The [driver](../references/loyal_pair/forward.py) reads original Qwen BF16
bits directly and expands selected rows and experts to FP32 for arithmetic.
Loyal uses its packed expert reference with input-side rotations and the
shared and lexical BF16 reconstruction. Neither pass writes weights.

Both use FP32 state and accumulation, FP16 K/V storage and one unpadded
chunk per independent prompt. Qwen groups requests to the same expert
across the two prompts for projection reads. Each position retains its
own coefficient vector and reduction order. Attention and recurrent
history stay private to each sequence. The short prompts never invoke
long-context key pruning.

Model edits, weight precision and differences in arithmetic can all affect
these measurements. The experiment cannot identify a training recipe,
isolate the factuality edits, rank coding ability, establish parity with
official GPU inference or predict PS4 performance. It excludes sampling,
vision, multi-token prediction and correctness scoring. No PS4 participated.

## Reproduce on compute

Use the verified Loyal v2 release and its reversible expert bank. First
run the [paired tensor audit](../references/loyal_pair/compare.py) over
the read-only Qwen directory. Use its per-shard JSON receipts from that
same directory and run. The driver requires all 33 matching SHA-256
values, the pinned index, the Loyal revision, retained tensor names and
read-only file modes. It checks file identity, size and timestamps
through the run. The receipts depend on the prior full hash pass. If
files have changed or come from another source, regenerate the receipts.
The driver also verifies all 149 Loyal source files and the packed expert
slots used. Use a fresh result path.

```sh
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 BONAIRE_LOYAL_THREADS=4
export BONAIRE_LOYAL_CLANG="$(command -v clang)"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_forward.py -v
runtime-test -- python3 -B -m references.loyal_pair.forward \
  "$SOURCE" "$BANK" "$QWEN" "$RECEIPTS" "$RESULT"
```

The two JSONL files contain one record per position with both top-five
lists, cross-scores at each other's first choice, all forty ordered
top-eight lists and per-layer metrics. Route digests hash consecutive
unsigned bytes in position, layer, rank order. The summary distinguishes
the fixed historical Loyal traces from the live matched comparison.
