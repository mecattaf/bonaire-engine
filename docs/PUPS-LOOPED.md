# What repeated Qwen4 layers would cost on one PS4

**Keep the single pass as the default.** The most promising test is
whether a second or third pass can shorten *correct* planning and bug
repair answers enough to repay the extra work. The upstream results
depend heavily on task and hardware. Repeating the middle of the
decoder leaves the same 16K context ceiling and increases its state.

## What was trained

Jason Titus's [Looped Qwen4 release](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/blob/1574631bdf25566d969a65292cc41234da4228c8/README.md)
adds a learned feedback path to a frozen Qwen4-35B-A3B. The v2.2
[step-180 checkpoint](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/blob/1574631bdf25566d969a65292cc41234da4228c8/ckpt_best.json)
turns off LoRA on the decoder and gates. Its feedback path still uses
five learned rank-128 projections. The card declares MIT for the
adapter. The [code license](https://github.com/jasontitus/loopedqwen/blob/24e130a42d1dab0196c242be71f6c8ae3f6ffb43/LICENSE)
is MIT too. [Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/LICENSE)
and [Loyal v2](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/LICENSE)
have separate Apache 2.0 licenses.

Follow the [cached forward pass](https://github.com/jasontitus/loopedqwen-next/blob/00fbcb878cb99119cfd39672d380fdee4a91664e/src/looped_qwen_next/infer_cache.py#L882-L971)
with zero-based layer numbers and contrastive adjustment disabled.

1. Run layers 0–11 once. Save their output as the anchor. Run 12–27
   once and retain the output of layer 27.
2. For each of the remaining *T*−1 passes, mix the anchor with the
   previous exit to form the new input to layer 12. Execute 12–27
   again. Immediately before each of 15, 19, 23 and 27, mix in that
   same previous exit. Keep the new exit for the next pass.
3. Run 28–39 and the output head once. One input position advances
   the sequence once. Apply this same schedule during prompt processing
   and generation.

T=1 bypasses the bridge. T=2 and T=3 have trained gates. The metadata
allows eight passes but gives no evidence that longer schedules work.
The gates depend on how many passes remain. T=3 diverges from T=2 at
the start of the first repeat. Each repeat operates on four streams of
2,048 values per position. See the [numerical check](PUPS-BRIDGE.md)
for equations, the verified FP32 checkpoint size and synthetic results.

## What the public measurements support

The author's [five-arm evaluation](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/blob/1574631bdf25566d969a65292cc41234da4228c8/eval_v22/SCORECARD_QWEN4_35B.md)
used vLLM and FP8 Qwen4 on H100. It reserved 4,096 of 32,768 generated
tokens for an answer, forcing a transition after 28,672 thinking
tokens. Even the generation allowance alone exceeds our entire context.

I recomputed the unweighted mean of the eight budgeted suite percentages
from the [40 summary files](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/tree/1574631bdf25566d969a65292cc41234da4228c8/eval_v22).

| Setting | Mean accuracy |
|---|---:|
| Stock xhigh | 81.98% |
| Stock low | 79.82% |
| T=2 | 81.03% |
| T=3 | 82.57% |
| T=3 with contrastive adjustment | 81.70% |

The author reports 31 wins and 28 losses for T=3 against stock xhigh
(p=.795) and 55 wins and 30 losses against stock low (p=.0088).
The pooled paired tests and the suite averages weight cases differently.
Some problems have multiple samples. The evidence leaves the overall
advantage over xhigh unresolved. The author withdrew the earlier claim
of a large LiveCodeBench improvement.

There is a count discrepancy. Grouping by `arm` and summing `n` gives
681 items per arm. Summing `n * k_reps` adds two repeats on each of
60 LiveCodeBench and 30 + 30 AIME items, giving **921 per arm and
4,605 overall**. The report states 861 and 4,305. These are counts
implied by the summaries. I did not recount raw answers or rerun the
tests.

| Suite | Mean generated tokens, xhigh → T=3 | Suite wall seconds, xhigh → T=3 |
|---|---:|---:|
| State planner | 3,111.5 → 1,788.7 | 124.85 → 123.16 |
| HumanEvalFix with thinking | 726.8 → 465.9 | 107.73 → 76.65 |
| BFCL tool calling | 154.2 → 151.1 | 8.96 → 15.97 |
| LiveCodeBench v6 | 11,400 → 11,416 | 585.78 → 1,354.09 |

These are `mean_tokens` including the answer and `wall_sec` for each
batch. The planner used 42.5% fewer output tokens at 97.5% accuracy
in both arms, saving only 1.35% of batch time. HumanEvalFix saved 28.9%
of batch time. Across all eight suites, summing `total_tokens` gives
4,579,723 → 4,450,855 while summed seconds rise from 1,753.49 to
3,276.87. None of these figures measures Jaguar latency.

## Mapping to the packed graph

The [native graph](../engines/loyal/pups/graph.h) has the right stream
shape. Its [append loop](../engines/loyal/pups/trial.cpp) applies Engram
at layer 1. Engram lookup, token history and its convolution therefore
run once. The repeated core adds no Engram page requests of its own.
[Matched Qwen and Loyal traces](PUPS-FORWARD.md) shared only 73.24% of
selected expert IDs on two prompts. A bridge trained on Qwen sees a
different distribution of activations on Pups even when all shapes fit.

Reuse frozen weights by physical layer, as in the
[vLLM implementation](https://github.com/jasontitus/loopedqwen/blob/24e130a42d1dab0196c242be71f6c8ae3f6ffb43/vllm_looped_qwen38/vllm_looped_qwen38/modeling_looped_qwen4_exp.py#L102-L171).
Allocate separate history for each visit at a given depth. In the
[16K index layout](../engines/loyal/index.h) each extra pass needs
four attention histories of 33,554,432 FP16 KV bytes plus 2,098,692
index bytes apiece. Add twelve linear attention histories each carrying
2,097,152 FP32 state bytes and 98,304 convolution bytes. This adds
**168,957,968 bytes per repeat**.

| T | Block visits | Indexed / linear histories | History payload MiB | Expert selections per position |
|---|---:|---:|---:|---:|
| 1 | 40 | 10 / 30 | 402.83 | 320 |
| 2 | 56 | 14 / 42 | 563.96 | 448 |
| 3 | 72 | 18 / 54 | 725.09 | 576 |

Payload excludes Engram, object overhead, weights, work buffers and
allocator effects. Shorter answers leave the full KV allocation in
place. The retained anchor and exit each take 2 MiB for a 64-position
chunk. If the extra histories and 48.875 MiB FP32 bridge come entirely
out of [expert cache space](PUPS-NATIVE.md), reserve at least 259 fewer
slots at T=2 or 458 fewer at T=3, before additional scratch.

Each repeat adds 128 selections. At 850,688 bytes per cache miss, those
visits alone can request 108,888,064 logical bytes per position. A
reselected resident expert costs no read. Changed routes and evictions
can alter misses elsewhere too. Count actual fills, exposed waits and
physical traffic separately. Keep [snapshots](../engines/loyal/pups/snapshot.h)
and [branch restores](../engines/loyal/pups/branch_point.h) isolated by
model, bridge digest, schedule and state layout. Restoring a single-pass
history into an extra pass loses that pass's entire prefix.

## Decision test

For equal cost per block visit, T=2 needs 28.6% fewer processed positions
to break even and T=3 needs 44.4% fewer. Even ignoring prompt work, the
planner proxy gives 1,788.7 × 72 versus 3,111.5 × 40, about 3.5% more
visits. This rough comparison omits the final unconsumed output token,
bridge math, output head savings, cache effects and variable layer cost.

Start with the [isolated lab schedule](../references/loyal_memory/loop.cpp).
Require T=1 parity and check one repeat with gates held at zero against
the same baseline. Check incremental versus chunked evaluation around
2,048 and 16,384 positions, including rejection beyond capacity. For
quality, pair identical planning and repair prompts under the same total
context, stopping rules, cache budget and scoring. Track tests passed,
truncation, peak memory, read stalls and time to a correct answer.
Require a benefit on fresh tasks and a measured console memory margin
before considering a deployment change.
