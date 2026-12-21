# Can Pups read a static call graph?

**Use the resolver for exact source lookups.** In this exercise the model
could read all eight selected C++ questions correctly with a short graph
slice. It answered four of the eight TypeScript questions with the same
procedure. The [deterministic resolver](PUPS-RESOLVE.md) recovered all 16
answers within the selected graphs and identified a genuine ambiguity in
the original TypeScript export. The exercise tests reading supplied
evidence. It does not measure whether Pups can infer a call graph from
source or plan a safe code change.

## The reading exercise

[The question builder](../references/loyal_memory/prepare.py) uses 19
selected [Kythe records](PUPS-KYTHE.md) and 50 [Clang records](PUPS-CLANG.md).
Each language has four pairs of source locations. Three pairs ask about
one static hop, one pair about two hops. Each pair is asked twice, changing
which declaration is named while keeping the candidate order fixed.
The expected reply is the call site's **line number alone**. All 16
questions appear under each of four evidence conditions.

* **None** gives the instructions and the question without graph rows.
* **Text** uses SQLite FTS5 with BM25 over the card descriptions. The
  query uses the question's distinct alphanumeric terms. The number of
  returned rows equals the graph slice size. The selected rows are then
  presented in text order.
* **Slice** includes both candidate sites. For two hops it also includes
  every local continuation of both first targets. Between two and five
  rows are shown. Selection uses neither the answer nor the changed
  declaration to favor a candidate.
* **Map** gives the same ten distinct rows to all eight questions in
  each language. The row set is the union of the exercise's slices.
  It is selected with knowledge of this workload and covers only a small
  part of the project.

The [runner](../references/loyal_memory/impact.py) uses the pinned
Pups template with thinking disabled and greedily decodes up to 12 tokens.
One process handles each group of eight prompts serially. It reuses the
exact common prefix and restores the branch state between questions.
Traffic from earlier branches can influence expert cache hits. The
instructions and shared prompt consume 56 reused tokens in the first
three conditions and 320 for the map. All 64 v1 outputs reached a stop
token.

## V1 observations on Strix

[The original receipt](../qualification/evidence/2026-12-21/loyal/impact/impact.jsonl)
contains eight batches. Each pair counts as solved only if both versions
are correct. A valid reply is one of the two allowed line numbers after
trimming whitespace and reaching a stop token. Expert traffic is the
sum of engine byte counters across the two language batches in decimal GB.

| Evidence | TypeScript /8 | C++ /8 | One hop /12 | Two hops /4 | Both directions /8 | Valid /16 | Expert GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 3 | 3 | 4 | 2 | 0 | 14 | 55.769 |
| Text | 5 | 8 | 9 | 4 | 5 | 16 | 119.124 |
| Slice | 4 | 8 | 9 | 3 | 4 | 16 | 118.704 |
| Map | 6 | 6 | 9 | 3 | 4 | 14 | 93.612 |

The text and slice conditions produced **11 identical prompts out of 16**.
All eleven had matching generated IDs and score hashes. Five prompts
differed, but only one changed the answer. For the two-hop query targeting
`utf8.ts:32`, text retrieval produced the expected `710` while the slice
produced `383`. The text condition omitted part of the competing path.
A one-answer lead provides little basis for picking a retrieval strategy.

On TypeScript the slice returned the same answer for each question in a
pair. Four correct answers therefore represent zero solved pairs. In C++,
line 148 is especially revealing. Its call at column 19 targets
`Mix::add` on graph.h line 99. Column 40 targets `Attention::run` on
graph.h line 164. The map produced `148:19` when the expected line was
`132` and `148:40` when it was `148`. Both replies violate the requested
format. Stripping the column would silently change one score.

With the map, the engine processed 1,945 prompt positions counting each
shared prefix once, compared with 2,197 for the slices. Expert traffic
fell about 21.1% with the same 12/16 aggregate score, hiding opposite
changes by language. The conditions differ in context and generated
outputs as well as prefix reuse. These counts measure requested expert
bytes. OS cache hits, physical HDD traffic, and PS4 latency remain
unmeasured. Strix used mock telemetry, 2,618 slots and 66,175,712 bytes
of branch state. The saved timings come from single runs and should
not be used as hardware speedup estimates.

### Where a local answer becomes ambiguous

At `indexer.ts:710:35` the local lookup and an outer conversion start
at the same byte. Only the lookup survives local filtering. The two
questions involving that location have unique answers under the stated
local graph. A lookup against the full raw export needs the exclusive
end byte to identify the intended call. The [resolution audit](../qualification/evidence/2026-12-21/loyal/resolve/summary.json)
shows both outcomes. This is a reason to retain exact source spans even
when a model is asked for a short answer.

## Check the archived run

The v1 binary digest begins `9df4bd0b987bcd83`. This build predates
the extra branch budget check and the continuous scoring option.
The current runner and binary have evolved. Keep new runs in separate
files. The original Kythe receipt had `joined` set to 398. Correcting a
binding span rule raised it to 418 without changing any of the 19 selected
records, questions or prompts. The [tests](../tests/test_loyal_impact.py)
reconstruct that single historical metadata difference in memory, check
both digests and require the current loader to reject the old receipt.

From the engine checkout in an isolated compute runtime, set
`PUPS_IMPACT_SOURCE` to the verified Pups directory with the original
tokenizer and chat template. The Strix check used tokenizers 0.22.2 and
Jinja2 3.1.6.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_impact.py -v
```

All five tests passed, including re-rendering and hashing every prompt
as little-endian 32-bit token IDs and decoding each output. Without the
source assets that test skips. The other checks verify the archive digest,
answer keys, grouping, exact grading, byte accounting and repeated-prompt
agreement. The archived per-answer hashes commit to the sequence of score
hashes. The tests verify those recorded digests and cannot reconstruct
the raw float arrays from them.

## Replay with the current binary

[Default](../qualification/evidence/2026-12-21/loyal/impact/default.jsonl) and [continuous admission](../qualification/evidence/2026-12-21/loyal/impact/continuous.jsonl) used the corrected source records and the same 2,618-slot executable. The [paired checks](../tests/test_loyal_impact_policies.py) require the same rendered input digest, output IDs, score-chain digest and grading per request in the three streams. The default continues with global LRU after the first feedback. Continuous scoring preserves per-layer admission. It lowers logical reads for all eight batches here. The map uses 12.6% fewer expert bytes than the slices under continuous scoring. This is a relative traffic saving on the same exercises.

| Mode | Default GB | Continuous GB | Correct out of 16 |
|---|---:|---:|---:|
| None | 55.77 | 30.37 | 6 |
| Text | 119.12 | 67.57 | 13 |
| Slice | 118.70 | 67.74 | 12 |
| Map | 93.61 | 59.22 | 12 |

From the [private lab build](PUPS-BRANCHES.md), use a fresh output file for each run. The default receipt was recorded before adding the optional flag to the Python driver. Its missing continuous field means false.

```sh
runtime-test -- python3 -m references.loyal_memory.impact "$EV" default.jsonl
runtime-test -- env PUPS_BRANCH_SCORE=1 python3 -m references.loyal_memory.impact "$EV" continuous.jsonl
```
