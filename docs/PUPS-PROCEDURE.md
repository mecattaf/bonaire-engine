# A reusable procedure for an API change

A Python function still takes the same parameters, but their order
has changed. Update one positional call while preserving each binding.
Given `label(key, value)` changing to `label(value, key)`, the old call
`label(row.value, row.key)` must become `label(row.key, row.value)`.
The names of the local expressions can be misleading.

## What changed on Strix

**Pack of Pups produced 8 of 12 correct calls from the brief and 11 of
12 with a reusable procedure and one example. The deterministic tool
produced all 12.** Both prompts handled the two unchanged controls.
Among the ten actual migrations the scores were 6, 9 and 10 respectively.
The procedure corrected three calls without losing any of the eight
earlier successes.

| Call | Brief alone | Brief plus procedure | Required binding |
|---|---|---|---|
| `write` | Invented `req.offset` | Correct | Keep `req.pos` |
| `crop` | Invented `r.left` | Correct | Keep `r.x` |
| `fetch` | Returned the old order | Correct | `fetch(span, ctx.pool, stride, idx)` |
| `route` | Swapped two arguments | Same error | `route(team, rank, job, lane)` |

Every [model response](../qualification/evidence/2026-12-21/loyal/procedure/calls.jsonl)
was a complete, well-formed call. Syntax alone would have accepted all
four errors. Both prompts returned `route(team, lane, job, rank)` on the
last example. Even checking that the right names appeared exactly once
would have missed that wrong binding.

The [paired totals](../qualification/evidence/2026-12-21/loyal/procedure/summary.json)
count twelve independent requests per prompt condition. The procedure
cost exactly 102 extra prompt tokens per request. Output counts include
the stop IDs.

| Quantity | Brief alone | Brief plus procedure |
|---|---:|---:|
| Prompt tokens | 1,170 | 2,394 |
| Output tokens | 113 | 113 |
| Logical expert reads, decimal GB | 58.88 | 86.01 |
| Model load, seconds | 44.35 | 45.07 |
| Prompt processing, seconds | 110.80 | 188.91 |
| Generation after the first token, seconds | 25.00 | 23.97 |

These are single observations on a shared Strix host under load.
Logical reads can hit the file cache. The deterministic tool took
0.135 ms in one warm in-process pass over all twelve already structured
inputs. That timer excludes finding call sites, extracting signatures,
startup and validation. No end-to-end speed ratio follows from it.

The intervention combines a procedure, a worked example and a longer
prompt. The result cannot isolate those factors, establish a general
gain or show any persistent learning. Every model process started fresh.
The successful procedure helps where the operator already has enough
information to automate the rewrite.

## Reuse the instructions across twelve calls

The [warm replay](../qualification/evidence/2026-12-21/loyal/procedure/warm.json)
kept one model process per condition. For each batch we compared the
fully rendered token sequences, then reused the longest whole number
of 64-token chunks shared by all twelve. The common text alone cannot
guarantee the same token boundary. Each query kept a nonempty suffix.
Rounding down preserved the chunk boundaries of the cold trials.

| Quantity | Brief alone | Brief plus procedure |
|---|---:|---:|
| Identical leading IDs | 64 | 166 |
| IDs processed once | 64 | 128 |
| Repeated prompt positions avoided | 704 | 1,408 |
| Prompt positions still computed | 466 | 986 |
| Logical expert reads, decimal GB | 15.05 | 26.71 |
| Model load, seconds | 2.66 | 3.68 |
| Shared prefix and state capture, seconds | 4.79 | 11.28 |
| Suffixes including state reset, seconds | 22.37 | 61.38 |
| Generation after the first token, seconds | 19.70 | 30.51 |
| Sum, seconds | 49.52 | 106.85 |

The procedure now required 520 additional prompt positions across
twelve requests, down from 1,224. Its last 38 identical IDs were still
processed on every request. Reuse reduces computation. Every request
still has the original full prompt in context.

All 24 generated sequences matched their cold controls, including every
stop ID. The complete sequence of full-vocabulary FP32 score digests
also matched independently for each call. There were 226 predicted
positions. The answers and the 8/12 and 11/12 grades stayed the same.
These checks do not compare internal routes with the cold trial, which
had no saved route digests.

The [in-memory state](../engines/loyal/pups/branch_point.h) accounted
for 66,175,712 bytes in each batch. The runtime keeps the common attention
history and rewinds its cursors. It restores recurrent matrices, convolution
history, partial index groups and lexical history for each new request.
A previous generated answer cannot be part of the next query's prefix.
This is one trusted batch with fixed inputs in a local lab process.
There is no persistent state or cross-user service.

### How much the shared prefix saves

The [zero-prefix control](../qualification/evidence/2026-12-21/loyal/procedure/zero.json)
also loaded the model once per twelve calls, retained the same expert
cache and restored the starting state before each subsequent query.
Both runs used 2,618 slots and the same continuous admission policy.
Only the number of prefix IDs computed once changed. The earlier cold
comparison had 2,701 slots and one model load per prompt, so it cannot
isolate the effect of this prefix.

| Batch of twelve | Expert GB with zero prefix | Expert GB with reuse | Reads saved | Seconds with zero prefix | Seconds with reuse |
|---|---:|---:|---:|---:|---:|
| Brief | 42.95 | 15.05 | 64.96% | 116.96 | 49.52 |
| Procedure | 72.37 | 26.71 | 63.09% | 207.47 | 106.85 |

In this batch the reusable procedure with prefix sharing read fewer
expert bytes than the short brief without sharing. When both shared
their prefixes, the longer procedure still required 11.66 GB more
expert reads to obtain three more correct calls. The zero-prefix runs
also matched every cold score digest and output ID. Both timings are
single passes under shared Strix load, with no system cache flush.
This comparison measures logical reads and lab timings. It does not
estimate console throughput or change the deterministic tool result.

## Where the deterministic tool fits

For a known signature permutation, let the language bind the arguments.
The [reference tool](../references/loyal_memory/procedure.py) builds an
`inspect.Signature` from the trusted old parameter list and calls
`bind` on inert strings. It emits those strings in the new order. It
rejects signatures that lose or add parameters and expressions outside
the fixture grammar. No target function or generated code runs.

The caller supplies complete, accurate metadata, already identified
calls and stable, side-effect-free reads. A production migration needs
to establish those assumptions. Python properties and descriptors can
run code when read. Argument evaluation order can matter. Callbacks,
defaults, unpacking, renamed parameters, mixed positional and keyword
calls and overloaded functions are outside this experiment.

For a real patch, use deterministic rewriting where the prerequisites
hold. Send uncertain matches to an agent with the definitions and
surrounding code to explain which assumption is missing. Require
independent validation before editing the project. This study measures
only the narrow rewrite after identification. It leaves the agent's
ability to resolve ambiguous cases open.

## What the smaller model received

Both prompts contained the same exact old signature, new signature and
call, along with a one-line output contract. The second prompt inserted
this fixed procedure written by the supervising Codex agent. The model
received no answer choices or verifier feedback.

```text
Procedure
1. Pair each OLD parameter with the actual argument at that position. Local names may be misleading.
2. Read the NEW parameters left to right. Copy each paired argument exactly, including any field access.
3. Check every binding against OLD. Leave a correct call unchanged.
Example
OLD paint(shade, canvas, opacity)
NEW paint(canvas, opacity, shade)
CALL paint(palette.red, board, fade)
OUTPUT paint(board, fade, palette.red)
```

All twelve synthetic test cases use identifiers distinct from the example.
There are four each with two, three and four arguments. Two unchanged
signatures test whether the model makes unnecessary edits. Before model
generation a fixture test caught one changed answer appearing literally
in the old signature. We renamed one argument and reran the tests. The
resulting [design](../qualification/evidence/2026-12-21/loyal/procedure/design.json)
records every prompt, the running script hash and hand-written keys.
The prompt builder never reads the key. We wrote and hashed the plan
before generating the first response. The example and prompts stayed
fixed across all calls.

## Independent checks

A bounded ASCII recognizer accepts one function call with two through
four arguments, each a name or one-level attribute. Outer whitespace
and spaces or tabs at separators are immaterial. The model must finish
within 64 IDs with the normal end token. The checker compares the
normalized call to a separately written literal answer. It rejects
incorrect order, altered arguments, changed functions, explanations,
Markdown, incomplete responses and trailing executable text. The same
checker scores the deterministic baseline. There is no execution,
compilation, repair, selection among samples or retry of model output.

The [tests](../tests/test_loyal_procedure.py) cover misleading names,
bad signatures, malformed and extra output, label isolation, pair order
and incomplete comparisons. This is a fixed synthetic exercise by one
author. No production edits or unseen-repository accuracy are claimed.

## Reproduction on Strix

Use the verified Pack of Pups v2 source, bank and pages under a common
cache root. The [driver](../references/loyal_memory/procedure.py) checks
the specific lab binary and receipt hashes. It uses the published text
template, no tools, thinking off, greedy output, 2,701 slots and one
fresh process per prompt. Order alternates by case. Every call runs
serially on a shared compute host with other jobs active. Cache state
and timing can vary. The PS4 was absent.

Use tokenizers 0.22.2, Jinja2 3.1.6 and a fresh output directory.

```sh
export TOKENIZERS_PARALLELISM=false
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_procedure.py -v
runtime-test -- python3 -B -m references.loyal_memory.procedure \
  "$LAB/test-pups" "$CACHE/source" "$CACHE" "$RESULT"
```

To reproduce the warm comparison, use the **published** cold transcripts
from this checkout. Their pinned digests include timings and therefore
differ on a fresh cold run. Use the matching lab build of
[`test-branches`](../engines/loyal/pups/branches.cpp) one level under
the cache root and include the checkout in `PYTHONPATH`. Both output
paths must be fresh. The [warm driver](../references/loyal_memory/procedure_warm.py)
checks the plans, rendered IDs, binary and cache receipts before using
the [branch trial](../engines/loyal/pups/branches_lab.py).

```sh
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
ORIGINAL="$PWD/qualification/evidence/2026-12-21/loyal/procedure"
cd "$BRANCH_LAB"
runtime-test -- python3 -B -m references.loyal_memory.procedure_warm \
  "$ORIGINAL" "$RESULT/warm.json"
runtime-test -- python3 -B -m references.loyal_memory.procedure_warm \
  "$ORIGINAL" "$RESULT/zero.json" --zero-prefix
```
