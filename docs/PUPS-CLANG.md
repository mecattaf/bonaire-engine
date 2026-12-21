# Which C++ definition does this call use?

**For one small project, a compiler pass on Strix is practical.** The [extractor](../references/loyal_memory/clang_edges.py) resolved **50 member calls** across 36 lines of the Pups program, yielding 22 distinct caller and callee pairs when signatures are included. Seven calls occur inside lambdas. The NAS can look up a call by source location and send the PS4 one cited answer candidate at a time. This pass needs no Kythe deployment or new console storage.

## Why line numbers and names alone fail

The [cards](../qualification/evidence/2026-12-21/loyal/clang/cards.json) bind each identifier to a UTF-8 byte interval, source line and signature. Here are several answers for [85248336](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups). Columns are one-based.

| Source location | Enclosing method | Resolved definition |
|---|---|---|
| [trial.cpp:132:21](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L132) | Model::append | [Engram::add, graph.h:62](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L62) |
| [trial.cpp:148:19](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L148) | Model::append | [Mix::add, graph.h:99](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L99) |
| [trial.cpp:148:40](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L148) | Model::append | [Attention::run, graph.h:164](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L164) |
| [trial.cpp:151:38](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L151) | Model::append | [Delta::run, graph.h:107](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L107) |
| [graph.h:64:19 and :55](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L64) | Engram::add | [Weights::project taking a string, weights.h:147](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/weights.h#L147) |
| [weights.h:149:16](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/weights.h#L149) | Weights::project taking a string | [Weights::project taking a matrix, weights.h:151](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/weights.h#L151) |
| [trial.cpp:170:22](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L170) | Model::append | [Weights::project taking a matrix, weights.h:151](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/weights.h#L151) |

The two calls on line 148 need different answers. Grouping by name alone would also turn the forwarding call at weights.h:149 into apparent recursion. For an exact location, answer directly from the card. For “how is Engram used?” retrieve one hop, then include the relevant source around [trial.cpp:127–143](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/trial.cpp#L127-L143) and [graph.h:62–81](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/graph.h#L62-L81) within the [prompt budget](PUPS-RAG.md). Preserve version and location in the answer. Reject stale source digests.

## Cost and limits

[Three repeated Strix runs](../qualification/evidence/2026-12-21/loyal/clang/timing.json) took 2.38, 2.06 and 2.17 seconds. Each produced the same 55,643 bytes. An initial unfiltered Clang dump occupied 820,579,165 bytes. The extractor streams that output and parses only top-level class records. No AST or compiler process needs to persist on the console. These timings include Python, Clang and verification on an already staged checkout. They exclude data preparation, network transit and model evaluation. The Nix compiler wrapper emitted unused linker-flag warnings during syntax checking.

The [production translation unit](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/build.sh#L9-L23) was parsed with C++17 and Jaguar instruction flags on the Strix host using Clang 23.1.5 and host headers. The lab define was absent. This is a source study without the musl link, execution or hardware validation. No weights went into the cards.

The extractor joins each direct member call to its referenced declaration ID within **one** AST, includes only eight selected top-level classes and verifies the identifier bytes against pinned sources. Definition ranges and token offsets use zero-based half-open intervals. Lambdas retain their enclosing lexical method with `in_lambda=true`. These edges alone cannot prove execution order or dynamic dispatch. Free functions, templates outside this subset, constructors, callbacks through function pointers and other translation units are outside this test. [Clang warns about JSON format stability](https://clang.llvm.org/doxygen/JSONNodeDumper_8h_source.html). Keep the fixture for regression checks. A larger mixed-language codebase needs broader indexing and consistent identities across compilations.

## Reproduce

From the checkout on compute, set `SOURCE` to the verified Loyal v2 directory and `CXX` to the Clang++ executable. Use a fresh scratch directory. The pinned [layout generator](https://github.com/mecattaf/bonaire-engine/blob/85248336684ca28e0c2c5ca3793bfc66df551d67/engines/loyal/pups/layout.py) reads only metadata. The tests verify every source anchor when `PUPS_CLANG_ROOT` is set.

```sh
set -eu
rev=85248336684ca28e0c2c5ca3793bfc66df551d67
work=$(mktemp -d /tmp/pups-clang.XXXXXXXX)
mkdir "$work/src"
git archive "$rev" -- engines/loyal/pups 'engines/loyal/*.h' 'governor/*.h' 'common/*.h' >"$work/source.tar"
tar -xf "$work/source.tar" -C "$work/src"
runtime-test -- python3 -B "$work/src/engines/loyal/pups/layout.py" "$SOURCE" >"$work/src/layout.inc"
runtime-test -- python3 -B -m references.loyal_memory.clang_edges "$work/src" "$work/cards.json" --clang "$CXX"
cmp "$work/cards.json" qualification/evidence/2026-12-21/loyal/clang/cards.json
runtime-test -- env PUPS_CLANG_ROOT="$work/src" python3 -B -m unittest discover -s tests -p test_loyal_clang_edges.py -v
```
