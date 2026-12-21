# When the graph can answer without a model

**Answer a source-location question by looking up its static declaration.**
Require an exact source snapshot and a unique site. Keep competing
locations visible until resolved. If the index lacks the declaration,
return the missing evidence and expand coverage before asking a worker
to explain a change.

[This resolver](../references/loyal_memory/resolve.py) ran on Strix with
no model calls. It checks full Kythe VNames, or the C++ path, declaration
span, qualified symbol and type signature. A two-hop query follows all
calls made by the first target. An answer requires exactly one of the
two candidate sites to reach the named declaration in the requested
number of hops. The resolver consumes only the question string from
[the reading exercise](../references/loyal_memory/prepare.py). It uses
the expected line only for scoring.

## Results

| Static evidence available | Correct | Abstained |
|---|---:|---:|
| 50 selected Clang calls | 8/8 | 0 |
| 19 selected Kythe calls | 8/8 | 0 |
| 418 joined Kythe calls | 8/8 | 0 |
| Same local graph, checking all 747 raw call starts | 6/8 | 2 |
| Same check with the intended end byte supplied | 8/8 | 0 |

These are constructed questions about the indexed declarations. The
rows reuse the same eight Kythe questions. Each pair of locations is
queried in both directions. The final row uses a post hoc clarification
of the intended span. None of these scores measure general coding
ability, execution order, PS4 performance or the effect of a real edit.

The [complete audit](../qualification/evidence/2026-12-21/loyal/resolve/summary.json)
shows why the raw check matters. The 747 call expressions have 735
distinct start locations. Eleven starts identify multiple expressions.
After requiring two local, unambiguous endpoints, all 418 surviving
starts look unique. Three still have a competing expression in the
original data.

For example, [indexer.ts line 710](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L710)
has a nested lookup and conversion. Both begin at column 35, absolute byte
27080. The inner span ends at 27109 and targets `OffsetTable#type.lookupUtf8`.
The outer span ends at 27120 and targets `Number.toString`, which has no
local declaration. The resolver refuses to choose from the start alone.
Both two-hop questions pairing lines 383 and 710 encounter this ambiguity.
Lines 712 and 2075 also have a hidden competing call.

## What disappears when calls are filtered

* The raw export references 226 distinct semantic targets. The joined
  view retains 104. Every retained call still has the same target when
  matched on its exact source span.
* Of the 418 retained sites, **235 have a smaller set of two-hop targets**
  in the local view, and 54 lose every continuation. The missing second
  hops include 116 distinct target VNames. A dependency outside the index
  can still change program behavior.
* Comparing those 418 calls to the 19 selected records, 18 of the 19 keep
  the same local two-hop targets. The [call on line 2746](https://github.com/kythe/kythe/blob/26056edfc953b5d4ea0ed8e94db072caa7f7d4c7/kythe/typescript/indexer.ts#L2746)
  reaches five further targets through the visitor in the larger view and
  none in the smaller view. The prepared questions use this call only for
  a direct lookup.
* Even inside the local view, both lines 710 and 712 lead to
  `Scanner#type.scan` in two hops. Neither line 505 nor 687 reaches that
  method in one. The resolver abstains on these controls and on an absent
  declaration. In C++, two overloads of `Weights::project` have different
  signatures. The forwarding call changes target even though both names
  match.

## Reproduction and direct lookup

Use the [Kythe export](PUPS-KYTHE.md) and [Clang archive](PUPS-CLANG.md)
from their pinned runs. Set `KYTHE_TS_EXPORT` to the directory containing
the two original JSONL streams and their source tree, and
`PUPS_CLANG_ROOT` to the pinned C++ archive with its generated layout.
Run from the engine checkout in an isolated compute runtime with a
fresh output path.

```sh
set -eu
evidence=qualification/evidence/2026-12-21/loyal
python3 -B -m unittest discover -s tests -p test_loyal_resolve.py -v
python3 -B -m references.loyal_memory.resolve audit \
  --engine . --clang-root "$PUPS_CLANG_ROOT" --root "$KYTHE_TS_EXPORT" \
  --entries "$KYTHE_TS_EXPORT/project2.jsonl" --out "$OUT/summary.json"
cmp "$OUT/summary.json" "$evidence/resolve/summary.json"

python3 -B -m references.loyal_memory.resolve lookup \
  --cards "$evidence/kythe/cards.json" \
  --sha256 3fb1907326c7e22e21e3def5bd4756c92a1ec051a8d27347772ab05da2ed3dd1 \
  --revision 26056edfc953b5d4ea0ed8e94db072caa7f7d4c7 \
  --root "$KYTHE_TS_EXPORT" --entries "$KYTHE_TS_EXPORT/project2.jsonl" \
  --path kythe/typescript/indexer.ts --line 710 --column 35 --end 27109

python3 -B -m references.loyal_memory.resolve lookup \
  --cards "$evidence/clang/cards.json" \
  --sha256 09eb095b0bc7660db9955675262c1d64ee10a46e06d95bf88a2abab8222bbb2e \
  --revision 85248336684ca28e0c2c5ca3793bfc66df551d67 \
  --root "$PUPS_CLANG_ROOT" --path engines/loyal/pups/trial.cpp --line 132 --column 21
```

The two lookups return the inner lookup and `Engram::add`. Paths are
project-relative. Lines and byte columns start at one. Optional `--end`
is an exclusive absolute byte offset starting from zero. Only a
`resolved` response with exit code zero supplies a card. Omit the
TypeScript end to reproduce the ambiguous response with exit code two.
Stale pins and source mismatches fail before returning an answer.

Use independently trusted receipt digests and revision pins. Kythe
requires the full raw export, verifies its source text and rebuilds the
local joins. The Clang path reuses its extractor's source and layout
checks. Its coverage is restricted to the selected methods of one
translation unit. Unindexed alternatives cannot be excluded. Seven tests
passed on Strix. The full audit test skips without both native inputs.
