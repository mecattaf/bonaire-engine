# Which thirty tokens help a coding worker?

**Give a worker a short, verified explanation when the task depends on a project fact.** On twelve Bonaire questions asked in two answer orders, an unassisted first token was correct 6 times out of 24. A short topic cue also scored 6. Supplying the best Qwen-ranked passage from twenty curated references scored 15. When the interface explicitly permits only four choices, taking the highest-scoring allowed letter gave 21. These are multiple-choice reading results on a small development set. They do not measure free-form coding, learned knowledge or console speed.

## Answer quality and work

Each question includes four choices and requests one letter. A second presentation shifts the options by two positions. A nonletter first token counts as a failure, even if a later token might contain the answer. The constrained score uses the four recorded logits, without generating a second response. Retrieval sees only the question. The [catalog](../references/loyal_memory/catalog.py) and key are hand authored against [one fixed C++ tree](https://github.com/mecattaf/bonaire-engine/tree/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups). A card is a short plain-language account of cited source lines. The citation stays in the retrieval record.

| Input | Added tokens, mean | Valid letters | Correct first token | Correct under A–D | Correct in both orders, of 12 | Expert GB charged across 24 |
|---|---:|---:|---:|---:|---:|---:|
| Unaided | 0 | 24 | 6 | 6 | 1 | 93.04 |
| Unrelated topic cue | 7.0 | 22 | 7 | 7 | 2 | 102.18 |
| Relevant topic cue | 7.1 | 20 | 6 | 6 | 2 | 101.84 |
| Unrelated passage | 29.1 | 22 | 4 | 5 | 1 | 122.24 |
| SQLite FTS5 with BM25 | 28.3 | 19 | 7 | 10 | 3 | 120.11 |
| Reciprocal rank fusion | 27.6 | 19 | 12 | 16 | 5 | 118.88 |
| Qwen3-Embedding-8B cosine | 29.8 | 17 | 15 | 21 | 7 | 120.11 |

[Answer records](../qualification/evidence/2026-12-21/loyal/rag/answers.jsonl) cover 136 distinct prompts. Identical prompts across arms share one result. Each distinct input used a fresh Jaguar-targeted Strix process with synthetic admission, 2,701 slots and the pinned Pups chat template with thinking disabled. The limits were 48 extra tokens and 160 total input tokens. Unrelated passages were selected by nearest length outside the target and retrieved cards. They differed by at most nine tokens from the dense passage, and unrelated cues by at most one token. There was no PS4, network traffic measurement or additional quantization.

The [paired scores](../qualification/evidence/2026-12-21/loyal/rag/summary.json) show ten gains and one loss for the dense passage against no help, versus two gains and two losses for its cue. The correct letter’s logit margin over the strongest competitor increased on all 24 dense presentations relative to unrelated passages. This tests useful evidence versus a topic hint. It cannot show that a word unlocked a particular latent memory. A passage can directly supply the missing fact. The two presentations are correlated, and the twelve topics are familiar to the card author.

## What happens as the bank grows?

The [small bank](../qualification/evidence/2026-12-21/loyal/rag/ranks.json) returned the target first on 6/12 lexical, 9/12 fused and 12/12 dense queries. Rank fusion gives each result in the first twenty of each list a score of 1/(60 + rank), with ranks starting at one. A useful dense-only hit can lose to an inferior hit on both lists. Renormalizing just the first 1,024 coordinates still got 12/12. At 256 coordinates all twelve remained in the top three but only ten ranked first. These projections are retrieval experiments on separate vectors. Pups is untouched.

The [larger test](../qualification/evidence/2026-12-21/loyal/rag/full.json) uses 1,011 text passages from 34 Markdown files and 12 source files in the same revision. C++ windows cover 12 lines with a stride of eight. Each Markdown paragraph contributes at most six lines per window. Long records are further split. We count a location hit when the winning passage **overlaps** the designated file and line interval. This is a deliberately permissive locator metric. The winner may omit the specific fact or overlap only at the boundary. For example, a window ending at graph.h line 20 omits the tap calculation on line 23. The reviewers asked about the same twelve regions. No large-bank answers were generated.

| Dense search pool | Design questions | Independent phrasing | Detail questions |
|---|---:|---:|---:|
| All raw text | 2/12 | 6/12 | 6/12 |
| C++ only | 4/12 | 7/12 | 7/12 |
| Add local descriptions to 51 overlapping windows | 7/12 | 8/12 | 5/12 |
| Raw text plus 20 separate cards | 7/12 | 9/12 | 6/12 |
| Twenty cards alone | 12/12 | 10/12 | 8/12 |

The independent reader saw only the designated source excerpts. The detail author had seen some of the design questions. [All rankings](../qualification/evidence/2026-12-21/loyal/rag/cross.json) include lexical, dense and fused controls. For the independent phrasing, code-only dense retrieval located the target in its first three on all twelve questions. For twelve additional guide questions on the raw bank, full-size dense retrieval found the designated paragraph first on eight and within five on all twelve. The fixed, deliberately overlapping questions do not establish which ranker works best on unseen projects.

One strong model can write an explanation once, verify it against a known revision and keep the original file and exact location attached. The [contextual retrieval technique](https://www.anthropic.com/research/contextual-retrieval) supplies a related indexing strategy. [Aider](https://aider.chat/docs/repomap.html) ranks a subset of a repository map. [GraphCoder](https://arxiv.org/abs/2406.07003) uses structured code context and [RepoCoder](https://arxiv.org/abs/2303.12570) iterates retrieval and completion. Here the inexpensive first decision is which collection to search. Use a [static call lookup](PUPS-RESOLVE.md) for precise relationships, local cards for repeated questions, and the original source for details. Keep the final prompt small. Newly added cards can interfere with other lookups. Preserve failing queries and retest after each revision.

## Run locally

The [optional encoder](../references/loyal_memory/encode.py) used the existing Strix loopback endpoint with [Qwen3-Embedding-8B Q8_0](https://huggingface.co/Qwen/Qwen3-Embedding-8B-GGUF/tree/69d0e58a13e463cd99a9b83e3f5fee7c10265fab), SHA-256 `d20ddc71e8a5c4344f2343481e242233a997dc5eaff442427a945836c97b4deb`. One explicit retrieval instruction prefixes each query only, following the [model card](https://huggingface.co/Qwen/Qwen3-Embedding-8B). The full-bank embedding pass, including 24 study queries, reported 102,014 input tokens across 259 requests in 132.46 summed seconds. These are lab calls including model loading and concurrent work. The portable full-text database took 868,352 bytes, with another 15,730,255 bytes for the compressed FP32 vector study archive. Only document vectors participate in search. Neither database nor vectors are committed.

From the repository root, set D to a new private output directory and SRC to an extracted copy of the [46 pinned public files](../references/loyal_memory/sources.json). Build and query SQLite without a running model.

```sh
runtime-test -- python3 -m references.loyal_memory.rank "$D/bank.db" --build
runtime-test -- python3 -m references.loyal_memory.bank "$D/full.db" "$SRC" --build
runtime-test -- python3 -m references.loyal_memory.lookup "$D" 'Weights::embed' --limit 1
runtime-test -- python3 -m references.loyal_memory.lookup "$D" 'snapshot prefix' --collection project
```

With the authorized local Strix encoder available, use the following order. A fresh semantic question still requires a query embedding. The lookup tool requires the archived vector fingerprints for semantic recall. Newly generated matrices that differ can be evaluated separately by the studies. Default lexical recall is read-only and has no network calls. Use trusted local files. The interactive project lookup skips bare Markdown headings and code fences, while the study preserves the raw rankings.

```sh
runtime-test -- python3 -m references.loyal_memory.encode "$D/vectors.npz"
runtime-test -- python3 -m references.loyal_memory.rank "$D/bank.db" --vectors "$D/vectors.npz" > "$D/ranks.json"
runtime-test -- python3 -m references.loyal_memory.bank "$D/full.db" "$SRC" --encode "$D/full.npz"
runtime-test -- python3 -m references.loyal_memory.bank "$D/full.db" "$SRC" --score "$D/full.npz" > "$D/full.json"
runtime-test -- python3 -m references.loyal_memory.curate "$SRC" "$D" --encode
runtime-test -- python3 -m references.loyal_memory.curate "$SRC" "$D" > "$D/cross.json"
runtime-test -- python3 -m references.loyal_memory.lookup "$D" 'Which build identity must match to restore a prefix snapshot?' --method dense --limit 1
```

To repeat the 136 cold answers, use the [Strix test binary](PUPS-NATIVE.md) and verified source and cache. Keep each experiment in its own directory. The checked-in records can be rescored offline with the last command using the evidence directory instead of D.

```sh
runtime-test -- python3 -m references.loyal_memory.answers "$LAB/test-pups" "$CACHE/source" "$CACHE" "$D/ranks.json" "$D/answers.jsonl"
runtime-test -- python3 -m references.loyal_memory.outcomes "$D"
```
