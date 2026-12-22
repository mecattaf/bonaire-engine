# Pack of Pups on Bonaire, grouping known prompt rows

**An eight-row CPU replay saved 5.14 GB of transfers between the CPU and write-combined memory across four cold jobs. It added 64.65 MB of logical expert file reads.** In the 21 December baseline, with the same 840,384 prompt dispatches, the minimum number of device submissions under the tested stream geometry fell from 24,436 to 15,068. Either file access or the execution cost limit could erase the benefit on a console.

The [experiment](../references/loyal_bonaire_review/schedule.c) ran on a Strix CPU. It consumes recorded expert IDs, emits the actual single-position BNE graph, repacks its arguments with synthetic labels and moves identity tags through the cache. It never loads weights, executes shader math, generates PM4 or accesses a GPU. A separate [native cache experiment](../engines/loyal/bonaire/age_tile.h) implements post-wait slot reclaim behind a build flag. The [live adapter](../engines/loyal/bonaire/executor.c) remains single-position and unqualified. No console, model, kernel, deployed runtime or launch setting changed.

## What carried over from Garlic

On 22 December the public [upstream](https://github.com/leonardo-alegria/garlic-llm) displayed 61 forks and the [README](https://raw.githubusercontent.com/leonardo-alegria/garlic-llm/main/README.md) described version 1.23. All four [open PR numbers](https://github.com/leonardo-alegria/garlic-llm/pulls), 25, 40, 50 and 55, appear in the [saved PR list](../qualification/evidence/2026-12-21/loyal/fork-audit/pulls.json). [PR 55](https://github.com/leonardo-alegria/garlic-llm/pull/55) concerns an unused extra-memory worker on application shutdown. The Linux adapter has no such worker. This pass reread selected public sources. The web interface did not return the full fork list, so branch-level coverage comes from the [21 December audit](PUPS-FORK-AUDIT.md) of 96 heads, 14 PR heads and 38 related heads. Matching counts cannot establish unchanged tips.

| Source reviewed | Transfer to this test |
|---|---|
| [Garlic 1.23](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine.c#L1623-L1656), [current loop](https://raw.githubusercontent.com/leonardo-alegria/garlic-llm/main/chat/engine.c) and [DarkGarlic sync](https://github.com/bemor187/garlic-llm/blob/b604e185c25e0851021f405a3e138153cbb2ae08/chat/engine.c#L1623-L1656), GPL-3.0 | A short first group, alternating input staging and subdivision at layer boundaries. Test eight rows first, then up to 32. Restrict grouping to known prompt IDs. Here all host accesses wait for a simulated retirement. |
| [Bullsai7 Vampyre](https://github.com/Bullsai7/vampyre/blob/6960e37fc64207ba3e2786a16bc6a2e8c4910364/chat/engine.c#L1627-L1654) and [shahrooz1397 Vampyre](https://github.com/shahrooz1397/vampyre/blob/a05a3d7b9c9d969866f4decbfe416ff4e7f9426b/chat/engine.c#L1620-L1645), GPL-3.0 | Both stage upcoming rows while a whole batch runs and drain outstanding work on fetch failure. A Pups router still needs host service each layer. Count host decisions and device submissions separately. |
| [Ironbark](https://github.com/russellwmy/ironbark/blob/22f7c016498e857ad7692f9fa008f2fb9ccaeb0b/crates/ironbark-engine/src/prefill.rs#L252-L312), MIT or Apache-2.0 | Bound distinct expert storage for the whole group. Reuse an identical staged ID through the last consumer without sorting or changing the top-eight reduction. |
| [Garlic Inference](https://github.com/NikolayBlagoev/garlic-inference/blob/5b937261e1772e7e162a156b6616aee3ef92c8a7/src/moe-managers/lru-cache.h#L49-L91), MIT | Distinguish readiness from residency. A hit alone cannot authorize an overwrite. Bonaire still needs its own [visibility and retirement checks](PUPS-EXECUTOR.md). |

For Jaguar, [riir-infer-watch](https://github.com/riir-ai/riir-infer-watch/blob/3bfbbc562a007c53f9b45653f00941b238fae91c/src/pack.rs#L943-L975) ([MIT](https://github.com/riir-ai/riir-infer-watch/blob/3bfbbc562a007c53f9b45653f00941b238fae91c/LICENSE)) independently decodes the step for each four-trit group. The [llama.cpp x86 loop](https://github.com/ggml-org/llama.cpp/blob/30b3543c9438d7a05f3e085a2e232e2b071ad974/ggml/src/ggml-cpu/arch/x86/quants.c#L1491-L1515) (MIT) pairs TQ2_0 with Q8_K and its displayed fast path requires AVX2. Keep the existing [AVX1/F16C Pups kernels](PUPS-DONORS-CPU.md) and original activation precision. The new host-side opportunity is eliminating whole-slot copies. CPU dot-product microbenchmarks cannot predict the cost of those copies.

## What the replay actually checks

1. Emit [graph.c](../engines/loyal/bonaire/graph.c) with the pinned schemas and production argument and shape checks. Each token keeps its own call order, dependency flags and scalars. Traverse the resulting segments by host boundary, then by increasing position. Only the last row of the prompt computes logits. Every recorded decode position remains separate with its own logits.
2. Keep the token-specific inputs, readback fields and six live work fields private across waits. The latter are `x`, `h`, `inject`, `weights`, `q` and `qg`. Share intermediate scratch between consecutive segments and the final vocabulary buffer. Check logical field ownership before reads. These checks cover named fields and their declared access patterns. They cannot detect an out-of-bounds access within a shader.
3. Enforce monotone position order on each of 81 persistent updates per position, covering recurrent and Engram convolution, delta state and FP16 K/V. Run the [native host index](../engines/loyal/index.c) ten times per position with zero query/key values. Split the group before zero-based position 2,051. From there each full layer requires an extra selection wait. Even if a later row has already stored K/V, the selected IDs must be strictly ascending and no greater than the consuming position.
4. Pack each call with BNE using symbolic buffer labels. The [stream](../engines/common/stream.c) reserves 64 words each for begin, dispatch and end in the [4,096-word arena](../engines/loyal/bonaire/arena.c). At most 62 calls fit. The replay also charges 64-byte argument alignment against 16 KiB. It closes the stream at every host boundary and simulates a wait for every chunk. Real costs and the per-submission governor can force further splits or reject work entirely.
5. After a successful simulated wait, stage all eight choices per row and check all returned planes against the slot identity after the **last** row was staged. Audit resident identities, ownership, disjoint slots and cache accounting after each group. Advance the BNE session frontier only when the entire group retires.

The [cache prototype](../references/loyal_bonaire_review/tag_cache.h) uses the existing replacement code with a four-byte identity in place of each 850,688-byte slot. Plain grouped LRU uses `loyal_cache_prefill`. With the current spans constructor, that path uses the single-slot reader for misses. For the eight-row role prompts this means 23,384 single callbacks. The age-based prototype preserves the native many-reader callback, with 12,152 batches covering 23,397 misses. Callback counts do not measure disk requests.

The public [age32 contract](../engines/loyal/cache.h) rejects grouped prefill. Repeating single-row routes and retaining their offsets overwrote the first row in a negative control. The experimental private operation instead reserves up to eight transient slots per row, retaining the original eight and withholding the extra slots at the end of the GPU pool. It binds a transient address to each unique local expert in the current group and layer. A repeated write to that address with the same identity can be omitted. This uses a host-side identity table. Production would need verified input and a valid lifetime for every reused entry. A permanent resident touched in this group cannot age through the 1,280-visit replacement threshold in at most 32 visits. After the final prompt wait, the extra slots return to the permanent pool and the protected host quota is adjusted.

At width eight the additional page-rounded work, input and readback allocations cost 696,320 bytes. Reducing the GPU pool from 1,958 to 1,957 slots keeps modeled arena GTT at 3,512,053,760 bytes, just below the single-row 3,512,209,408. Of those 1,957 slots, 64 are transient during prefill and eight during decode. Host capacity stays at 3,400. The fixed 896 MiB VRAM placement and 16K state allocation stay intact. These counts describe the modeled arena. CPU trace buffers, the driver, host state and system reserves require separate accounting.

## Native cache test, disabled by default

Only a separate compilation of [cache.c](../engines/loyal/cache.c) with `-DLOYAL_AGE_TILE_EXPERIMENT=1` exposes the [tiled owner](../engines/loyal/bonaire/age_tile.inc). The ordinary cache test passes with the flag absent and enabled. The ordinary build exports no `loyal_tile_*` symbols. No build target sets this flag. The owner uses real spans and verified-read callbacks. It discards every intermediate single-row offset and resolves the final tables from permanent residency or an exclusively held transient slot. This does not relax the ordinary age32 API.

* The caller must retire the router work, validate every row and observe all device visibility and policy gates before use. The owner stages layers 0 through 39 in order with a fixed row count per group. It returns a ticket after all rows stage successfully. It cannot verify a hardware fence itself.
* A pending ticket blocks another stage, transition to decode and destruction. The owner needs a matching report after **every reader of those slots** has retired. A retained or unknown wait poisons reuse and keeps the ticket outstanding. Confirmation after that only permits teardown. A failed read can leave partial cache changes but publishes no offsets and poisons reuse.
* Once the caller has retired the last prompt group, `loyal_tile_begin_decode` returns the reserved suffix exactly once. It preserves the allocation cursor, adjusts the protected host quota and restricts subsequent calls to one row. Releasing the slots before the last prompt consumer retires would make those offsets unsafe.

The [full-byte fixture](../engines/loyal/bonaire/test_age_tile.c) writes and compares synthetic 850,688-byte payloads across three separately allocated mappings. It checks promotion into the reclaimed suffix across a physical split, stale tickets, retained and failed waits, partial input failure and teardown. A separate [metadata comparison](../qualification/evidence/2026-12-21/loyal/bonaire_review/native.json) checked 2,253,440 selected slot identities across 42 combinations of six traces and seven policies or widths. File fills, reads, writes and batch counts matched the graph experiment during prompt processing and after decode. The all-distinct case also exercised 256 experts per layer at the minimum 264-slot capacity for 32 rows.

## Executor and shared KV safety

The [single-position executor](../engines/loyal/bonaire/executor.c) now rejects overlapping logical buffers on the same BO or the same GPU address span before qualification. A deny-only CPU probe previously reached the qualification callback with work and small weights sharing one BO, or state and experts sharing a span. The normal arena allocates these independently. The [range checks](../engines/loyal/bonaire/buffer_ranges.h) use subtraction to reject arithmetic overflow and undersized BOs. Adjacent ranges do not overlap. The executor retains its original zero-offset arena contract. Multiple fields within a single state buffer, including K and V, remain valid. Physical backing of opaque spans still depends on BNE initialization and planning.

The [isolated boundary fixture](../engines/loyal/bonaire/test_age_boundary.c) connects the real executor to the existing CPU stream double and test host callbacks. It carries the same BNE session, state allocation, native index and cache owner across each pair of positions. It checks sentinel values at both ends of each referenced 512-element KV row. Across 0–1, 2,050–2,051 and 16,382–16,383, the fixture inspected 164,020 KV references and 3,840 expert references. Artificial prior history is zero. It also checks retained and failed waits, stale tickets, invalid mappings, overflowing allocations and the 16K frontier. This exercises one position at a time. Production host wiring stays unchanged.

The [host](../engines/loyal/bonaire/host.c) and the executor receive their expert maps separately. Matching sizes alone could let the host write to another arena while returning plausible offsets. The executor now compares the immutable mapping copy inside the cache against the arena before qualification and again immediately before session begin. Every base, slot count and part order must match. A [CPU fixture](../engines/loyal/bonaire/test_host_identity.c) exercises the real predicate and cache with adjacent mappings, a reversed array, a resized or substituted part, a flat allocation and actual synthetic promotions. The [executor double](../engines/loyal/bonaire/test_executor.c) also changes the binding after planning and verifies refusal before any write. The owner remains responsible for allocation lifetime, physical GPU backing and content verification.

A device trial would also need room outside the arena totals above. The [device runtime](../device/runtime.c) allocates a separate instruction buffer on submission, rounded for the queried alignment and physical pages. A GTT budget equal to the arena alone would leave no room for that allocation.

## Four cold roles

Each [recorded role](PUPS-REPLICAS.md) pays for its full prompt and starts empty. Together they contain 596 prompt rows followed by 192 serialized decode rows across the four jobs. The [receipt](../qualification/evidence/2026-12-21/loyal/bonaire_review/replay.json) includes a 1–32 width sweep, per-job detail for selected widths and two independent prompts. Both one-row policies matched the [earlier replay](../qualification/evidence/2026-12-21/loyal/fork-audit/readback.json) for all six inputs. The first two numeric columns cover prompt work only. The remaining columns count whole slots across prompt **and** decode. Reads and writes describe the CPU side of write-combined GTT.

| Policy and rows | Host boundaries | Submission floor | File fills | USWC reads | USWC writes |
|---|---:|---:|---:|---:|---:|
| LRU 1 | 24,436 | 24,436 | 27,433 | 47,706 | 55,538 |
| LRU 8 | 3,116 | 15,068 | 27,473 | 48,672 | 56,500 |
| LRU 32 | 820 | 14,202 | 27,413 | 59,965 | 67,781 |
| Age32 1 | 24,436 | 24,436 | 27,238 | 17,959 | 77,330 |
| Grouped age 7 | 3,608 | 13,890 | 27,281 | 18,082 | 72,912 |
| Grouped age 8 | 3,116 | 15,068 | 27,314 | 17,417 | 71,830 |
| Grouped age 15 | 1,681 | 14,441 | 27,357 | 16,246 | 69,980 |
| Grouped age 16 | 1,640 | 14,996 | 27,486 | 16,907 | 70,582 |
| Grouped age 31 | 820 | 13,978 | 27,748 | 14,180 | 66,427 |
| Grouped age 32 | 820 | 14,202 | 27,651 | 16,154 | 69,278 |
| First 8 then 32 | 984 | 14,284 | 27,510 | 16,083 | 69,657 |

* At width eight, 5,550 repeated prompt writes were avoided within groups. Including changes in admission and subsequent decode, the difference versus single-row Age32 was 542 fewer reads and 5,500 fewer writes. The extra 76 file fills matter on slow storage. The separate coding trace actually rose from 5,104 to 5,114 USWC transfers at the same 2,919 file fills.
* Seven rows fit the stream geometry better than eight for these prompts. Fifteen improved all three traffic counts and the submission floor versus sixteen. Thirty-one minimized combined USWC transfers across the sweep but added 510 file fills relative to one row. The switch in the winner depends on which cost dominates. No threshold here selects a live default.
* Decode still has 7,872 host boundaries, 7,872 minimum submissions and 271,872 calls across the four jobs. Cache contents can change decode traffic. An unknown next token cannot be grouped with known inputs.

## Remaining gates

The two synthetic interior windows use zero prior key history and all-distinct within-layer routes. Positions 2,048–2,055 split three early and five sparse rows, with 11,286 calls, 92 host boundaries and 214 minimum submissions. Positions 16,352–16,383 take 45,126 calls, 51 boundaries and 764 minimum submissions. These are isolated windows. No full-context generation or numerical parity follows from them.

The [Strix HIP review](PUPS-DONORS-GPU.md) found six different top-eight sets in 6,560 decisions between its GPU and CPU runs. This replay conditions on recorded IDs and cannot resolve that discrepancy. Keep the same single-row kernels when first validating schedule order. Compare actual routes, index selections, logits, state and fence behavior before combining this with any multi-row projection or sparse-score shader.

A live implementation would need a separate qualified multi-row host transaction handling ordered embedding and Engram history, valid router readbacks, authenticated file failures, preflight and execution agreement, pending resource ownership, poison and recovery, measured kernel costs and governor rechecks on every submission. The [historical PS4 run](operations/live-linux-9b.md) achieved 24.780024 tokens/s with a different 9B model and later stopped a long prefill at 85 °C. That measurement supplies neither Pups speed nor approval for additional thermal load. Preserve the [current admission gates](PUPS-ADMISSION.md).

## Paired projections, 22 December

The [new replay](../qualification/evidence/2026-12-22/loyal/bonaire_review/replay.json) uses the same recorded inputs with [71 fewer dispatches per position](PUPS-GARLIC-KERNELS.md). Across 90 combinations of input and schedule, only call count and minimum submissions changed. The [native check](../qualification/evidence/2026-12-22/loyal/bonaire_review/native.json) again matched all 2,253,440 expert slot identities. The earlier tables and sanitizer results refer to the unpaired graph.

| Work across four roles | Original | Paired |
|---|---:|---:|
| Dispatches for 596 prompt positions | 840,384 | 798,068 |
| Minimum prompt submissions at width 8 | 15,068 | 15,067 |
| Minimum prompt submissions at width 15 | 14,441 | 13,273 |
| Dispatches for 192 decode positions | 271,872 | 258,240 |
| Minimum decode submissions | 7,872 | 7,872 |

Grouping changes how many calls fit between two host decisions. Pairing alone leaves every route decision intact. The replay measures no elapsed device time. The tag adapters force the ordinary copy path so that every simulated transfer passes through the identity check. The full-payload tests still exercise the production cache. On Strix the seven tests passed with GCC 15.3 and musl. The static Jaguar build reproduced the new receipts and [passed the instruction audit](../qualification/evidence/2026-12-22/loyal/bonaire_review/jaguar-audit.json) for all eight binaries.

## Reproduce on a compute host

Use a C11 compiler with Linux section garbage collection. Set `BONAIRE_LOYAL_CLANG` or `CC` to the compiler if needed. The program reserves sparse virtual address ranges for the cache and touches identity tags only. Run from a staged checkout in a private runtime.

```sh
~/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_bonaire_review.py -v
~/.local/bin/runtime-test -- python3 -B references/loyal_bonaire_review/review.py > replay.json
cmp replay.json qualification/evidence/2026-12-22/loyal/bonaire_review/replay.json
~/.local/bin/runtime-test -- python3 -B -m references.loyal_bonaire_review.native > native.json
cmp native.json qualification/evidence/2026-12-22/loyal/bonaire_review/native.json
```

On 21 December the original six tests passed on Strix. A separate undefined-behavior sanitizer run covered 36 graph cases, all 42 native cases and the eight negative controls. The full-byte fixture also passed AddressSanitizer. Controls reject aliased work, input or readback, reversed state updates, future attention IDs, unsupported native age batching, expired offsets and a retained simulated wait.

The original replay used Clang 21.1.8. A second build using GCC 16.2.0 and static musl reproduced every counter and negative control on the same host. The [Jaguar ISA audit](../qualification/evidence/2026-12-21/loyal/bonaire_review/jaguar-audit.json) found no prohibited instructions in eight host test executables. None contains a console entrypoint.

With `CC` set to the musl compiler, `BONAIRE_LOYAL_CLANG` unset and `OBJDUMP` pointing to GNU objdump, use a fresh compute-side scratch checkout.

```sh
~/.local/bin/runtime-test -- python3 -B - <<'PY'
import json
from pathlib import Path
from references.loyal_bonaire_review import native, review
flags = ("-static", "-march=btver2", "-mno-avx2", "-mno-fma", "-mno-bmi2")
review.build("jaguar-review", flags=flags)
native_result = native.check(native.build(Path.cwd(), flags=flags))
assert native_result == json.loads((review.RECEIPTS / "native.json").read_text())
result = review.replay(Path.cwd() / "jaguar-review")
assert result == json.loads((review.RECEIPTS / "replay.json").read_text())
PY
~/.local/bin/runtime-test -- python3 -B tools/check_jaguar.py jaguar-review default enabled full metadata executor boundary identity --objdump "$OBJDUMP"
```
