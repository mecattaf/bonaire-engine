# Which configuration should the PS4 try first?

**Keep the unmodified v2 checkpoint.** For short tool requests, start with thinking off and compare low effort when the task needs a correction. For now the installed preview supports a storage test and individual CPU predictions. The following comparisons ran offline on Strix. None of the adapted or looping workers is in the preview.

Repeating the middle layers twice at xhigh improved the 512-token result from six to eight correct. At 64 it lost the one case the ordinary model solved. The right first token could still lead to a wrong tool or argument.

## A decision under a short output limit

Twelve [inert requests](../references/loyal_memory/effort.py) ask for a read, a search or a refusal. They cover changed requests, missing information, a two-step request outside the permitted contract and an unsupported write. Each run starts a new process, uses the pinned Loyal template and two shortened dsh-shaped tool definitions, and chooses the maximum score greedily. A correct answer requires a stop token plus an exact action including every requested field, or an exact abstention. Unknown fields, extra calls, partial answers and reasoning cut off at 512 fail. No actual tools or credentials enter these trials.

| Model | Effort | Correct by 64 | Correct by 512 | Generated IDs | Expert GB | GB per correct at 512 |
|---|---|---:|---:|---:|---:|---:|
| Unchanged | Off | 9 | 9 | 302 | 147.02 | 16.34 |
| Unchanged | Low | **10** | **10** | 494 | 150.83 | **15.08** |
| Unchanged | High | 4 | 9 | 1,694 | 190.03 | 21.11 |
| Unchanged | Xhigh | 1 | 6 | 3,783 | 265.28 | 44.21 |
| DSH adapter | Off | 9 | 9 | 302 | 146.15 | 16.24 |
| DSH adapter | Low | 8 | 9 | 547 | 151.77 | 16.86 |
| DSH adapter | High | 4 | 9 | 1,447 | 185.89 | 20.65 |
| DSH adapter | Xhigh | 2 | 9 | 2,116 | 209.37 | 23.26 |

[Matched results](../qualification/evidence/2026-12-21/loyal/effort/donor.json) include every attempt. Columns for generated IDs and logical expert GB use the full 512 limit and include failures. The 64 column counts exact stopped completions within that limit. It does not estimate bytes after cutting off longer generations. The comparison uses 2,618 expert slots. Cold means a new process. It says nothing about the kernel page cache.

* Low effort fixed the revised glob that stock missed with thinking off. It spent an additional 192 tokens and 3.80 GB of logical expert reads across the panel. The improvement is a single case. Use ordinary code for known transformations and evidence checks.
* The [published adapter](PUPS-DSH-ADAPTER.md) won three xhigh cases and lost none at 512. Its total generated count fell 44.1% and expert traffic fell 21.1%. Across the six cases both solved, output fell from 711 to 536. The adapter lost the glob correction at low effort. Its high-effort range gain was offset by a path correction loss.
* [The public comparison](PUPS-HARNESS-EVIDENCE.md) concerns Qwen4 and a substantially different context, harness release, decoding procedure and sample of tasks. These twelve cases do not establish benchmark gains or a general optimal effort. No repeated identical greedy completions are counted as independent evidence.

## Reuse the common instructions once

The same twelve prompts at each effort begin with 374 identical token IDs.
The [serial replay](../references/loyal_memory/effort_reuse.py) uses a single
private checkpoint in one process with continuous expert scoring. It
really stops at 64 generated tokens. All 302 off and 494 low predictions
matched the cold full-vocabulary hashes in each configuration.

| Expert GB for twelve requests | Off | Low | Slots |
|---|---:|---:|---:|
| Fresh process each time | 147.02 | 150.83 | 2,618 |
| One process, no shared state | 135.32 | 140.08 | 2,618 |
| Rewind to 320, a complete chunk boundary | 48.77 | 56.07 | 2,618 |
| [Rewind to 374](../qualification/evidence/2026-12-21/loyal/effort/reuse-low-full.json) | 33.06 | 41.09 | 2,618 |
| Rewind to 374, active-layer reserve, one chunk at a time | 36.38 | 45.45 | 2,598 |
| [Same reserve, process six prefix chunks per layer](../qualification/evidence/2026-12-21/loyal/effort/reuse-low-six.json) | 31.35 | 40.57 | 2,598 |

At low effort, 4,750 prompt positions became 636. Keeping all 374
shared IDs saved 70.7% relative to one warm process with no shared state.
The additional scheduling optimization saved 10.7% against its matched
one-chunk control, and just 1.3% against the regular full-prefix path.
The latter comparison includes a smaller cache. Adding the two percentages
would count the same avoided work twice. Both experimental arms charge
an additional 16 MiB and compute an unused prefix readout. Of the 2,598 allocated
slots, 256 are held for the active layer. Completed layers share 2,342 during
continuous scoring, including the suffix. This differs from a single prompt
whose feedback switches to global LRU.

The breakdown matters. Stock passed all five reads and four abstentions at
both settings. It solved **zero of three searches off and one at low**.
These observations support a narrow read pilot. Treat search arguments
as untrusted and verify the requested scope independently. With a warm
374-ID prefix, off used 3.67 expert GB per correct response against 4.11
at low. The order reverses in fresh processes. These figures count expert
records only and use one fixed order. The [driver](../references/loyal_memory/effort_reuse.py)
selects the branch binary by digest. The layer binary was staged as
`test-branches` in a separate directory for the original runs. The current
driver uses the build's native `test-layer-branches` name for the same bytes.

Reusing 374 positions changes how the next chunk is grouped. The exact
match here is specific to these requests, this build and this arithmetic.
For other prompts test against the cold reference first. Keep separate
state per model revision, adapter, token prefix, numerical setup and trust
boundary. [State contents and validation](PUPS-BRANCHES.md) explain why KV alone is insufficient.

## Repeating layers 12 through 27

All three runs reserve 400 MiB extra and use 2,150 slots to hold cache capacity constant. The one-pass control reproduced **24/24 whole-response vocabulary hashes** against the 2,618-slot stock control. The smaller cache alone increased off-effort reads from 147.02 to 164.16 GB. Each feedback position dispatched exactly 320, 448 or 576 experts, respectively. All 48 repeated-pass response hashes changed. The [bridge checks](PUPS-TRANSFER-LAB.md) also cover a corrected eight-byte payload offset and the independent FP64 test.

| Effort | Passes | Block visits | IDs out | Expert GB | Correct by 64 | Correct by 512 |
|---|---:|---:|---:|---:|---:|---:|
| Off | 1 | 202,080 | 302 | 164.16 | 9 | 9 |
| Off | 2 | 282,912 | 302 | 195.00 | 9 | 9 |
| Off | 3 | 363,744 | 302 | 223.67 | 9 | 9 |
| Xhigh | 1 | 341,320 | 3,783 | 332.55 | 1 | 6 |
| Xhigh | 2 | 413,392 | 2,632 | 302.17 | 0 | 8 |
| Xhigh | 3 | 588,816 | 3,428 | 384.94 | 0 | 7 |

[Two passes](../qualification/evidence/2026-12-21/loyal/effort/two.json) recovered the ambiguous file and the distracting prior filename at xhigh. The shorter output saved 9.1% of expert bytes relative to the small-cache control, while still doing 21.1% more block visits. The regular stock cache used fewer bytes than either. [Three passes](../qualification/evidence/2026-12-21/loyal/effort/three.json) added one more win and lost two previously correct answers, including a direct read. Count block visits as the sum of input plus generated length minus one, multiplied by depth. A visit is a work proxy. It does not assign equal execution time to different operations.

## A separate adapter trained directly on Pups

A [frozen split](https://github.com/mecattaf/bonaire-engine/commit/ad3a7d15df73c8fd398b1ecd702bcf059ac1e008) used 32 training, 16 development and 16 test examples. Each fictional project contributes two corrections and two abstentions. Projects and wording change between splits, but the 16 test cases contain only four distinct templates. A rank-eight update to the two final mixer matrices leaves the transformer and all stored weights intact. The four FP32 factors occupy 540,672 bytes and remain outside the repository. Training uses the full vocabulary loss on the first assistant ID only.

Before fitting, the independent readout reproduced all 48 training and development first choices. Its largest discrepancy on the five printed logits was 0.0000094. [Step 16](../qualification/evidence/2026-12-21/loyal/effort/training.json) won on development, increasing accuracy from 11 to 12 with zero false calls there. It already had one false call on training. Step 24 introduced one on development and was ineligible. There was no held-out checkpoint selection.

| Held-out arm, off effort | Correct first ID | Correct calls of 8 | Correct abstentions of 8 | Exact total | IDs out |
|---|---:|---:|---:|---:|---:|
| Stock | 15 | 3 | 8 | 11 | 288 |
| [Published DSH](../qualification/evidence/2026-12-21/loyal/effort/held-donor.json) | 15 | 3 | 8 | 11 | 262 |
| [Pups first ID only](../qualification/evidence/2026-12-21/loyal/effort/first-only.json) | 15 | 3 | 7 | 10 | 370 |
| [Pups every ID](../qualification/evidence/2026-12-21/loyal/effort/all-tokens.json) | 15 | 3 | 7 | 10 | 384 |

The first-only update changed two choices. An omitted read became a call with an additional default offset. Accepting that default raises the adapted score to 11. An unresolved choice became an unwanted call. That is sufficient reason to reject the candidate for unattended use. For the other 14 cases every subsequent score matched stock. The first-only and continuous variants agreed on all 16 initial score vectors. Applying the update at every token failed to recover any additional exact result.

The [separate stress control](../qualification/evidence/2026-12-21/loyal/effort/swapped-first.json) reverses smaller-to-larger numbers and old-to-new identifiers. Stock and DSH solved 3/8, both fitted variants solved 4/8. All four adapted read requests passed and **all four searches failed**. These are paired variants without abstention cases. Keep them outside the main denominator. The next training objective would need evidence for the tool name, fields, corrected values and stop, plus an independent test for false calls. First-token accuracy alone missed the largest errors.

## Does the model actually read the answer?

The [six synthetic workflows](../references/loyal_memory/harness_chain.py) include three unique matches, an absence, an ambiguity and a write request. Exact tool requests are checked against in-memory fixtures. For a unique match, the answer is hidden on the line after the matching marker. Only a read covering it returns the value. The final answer must cite that line. Two projects share every prompt and response through the read call, then return different codes. Both arms changed the final answer correctly. They used fresh processes. They are useful future tests for stale state, and their shared construction limits independence.

| Result | Verified tasks | Model calls | Prefill | Generated | Logical expert GB |
|---|---:|---:|---:|---:|---:|
| [Stock](../qualification/evidence/2026-12-21/loyal/effort/chain-stock.jsonl) | 6/6 | 14 | 6,309 | 396 | 195.29 |
| [DSH](../qualification/evidence/2026-12-21/loyal/effort/chain-real.jsonl) | 5/6 | 14 | 6,309 | 393 | 193.94 |

Both used thinking off. The DSH arm failed the final answer on a moved marker after the correct lookup. Its three-token saving did not justify the lost answer. The largest rendered prompt was 552 IDs. All fourteen stock socket-pair exchanges together accounted for 27,436 bytes including frame headers. Each model call was a fresh process. Real deployment would also include host protocol, operating system and storage traffic. These small fixtures have no unrestricted filesystem access or live provider.

The [loader](../engines/loyal/pups/weights.h) also verifies at least 2,389,986,856 bytes per fresh process for shared weights, small tensors, the output head and the input-row hash table. Those files alone add 33.46 logical GB to fourteen model calls before experts, input and Engram. Some data can already be in the filesystem cache. The operator should include cold startup even for one prediction.

For a fixed rule such as “read the line following this marker,” once an authorized exact search has returned the location, deterministic code can check the count, bounds and line citation. The stronger alternative for structured requests is to do the entire operation directly. For prose instructions, compare one bounded intent decision plus a deterministic check before paying for three predictions.

## The long context check

This table uses the ordinary schedule and 2,618 slots. The subsequent
[layer experiment](PUPS-LAYER-PREFILL.md) introduces a matched 2,048-slot
comparison and three real code prompts. A change to scheduling can
dramatically alter logical traffic without changing the model.

One [fixed tool-history fixture](../qualification/evidence/2026-12-21/loyal/effort/window.jsonl) kept an earlier file and line in a prior tool result, inserted increasing amounts of unrelated log text, and asked for a read. The template costs 44 IDs for the last question alone, 348 with two tools, and 443 with the earlier history. Output included the stop within 51 IDs in all four cases.

| Rendered input | Request bytes | Expert GB | Engram MB | Peak process KiB |
|---:|---:|---:|---:|---:|
| 443 | 1,804 | 14.59 | 20.48 | 4,990,512 |
| 2,048 | 8,224 | 45.02 | 43.90 | 4,990,880 |
| 4,096 | 16,416 | 77.15 | 58.93 | 4,990,804 |
| 16,320 | 65,312 | 251.54 | 139.10 | 4,991,200 |

The preview allocates its history in advance. Flat peak process memory therefore coexists with a 17.24-fold increase in logical expert reads. The largest input leaves 64 positions reserved at a 16,384-token limit. The result establishes one successful synthetic retrieval at that length. It establishes neither long-context accuracy across tasks nor physical RAM admission, storage throughput or useful console latency. Compare those logical bytes to the actual NFS payload. Cache hits, readahead and retransmissions can change that comparison.

## Reproduction and limits

The [laboratory builds](PUPS-TRANSFER-LAB.md) use the pinned assets on Strix with synthetic telemetry. Use the same binary hashes, a fresh output directory and the installed runtime isolation wrapper on the compute host. Files open exclusively. The [test suite](../tests/test_loyal_effort_receipts.py) rebuilds the paired comparisons and checks identity, continuation parity, the frozen split, window lengths and twin histories. Neither response reasoning nor model weights are stored in the repository. Scores and count hashes support comparisons. They cannot reconstruct missing responses or independently regrade every generated string.

1. Run [effort](../references/loyal_memory/effort.py) with the matching executable, source, cache and new file. Use `--variant stock` and `--variant real` separately. Use `--variant t1`, `t2` and `t3` with `--efforts off xhigh --bridge DIR`. The donor arms are separate.
2. Collect [features](../references/loyal_memory/fit_data.py) from the frozen mixer, then run [the fitter](../references/loyal_memory/fit_mixer.py) on training and development only. For the 64-ID trials use `--suite specialist --steps 64 --efforts off` and then `--suite reverse` separately. Use `--factors FILE --trusted-sha SHA` for first-only and continuous binaries.
3. Run [the chain](../references/loyal_memory/harness_chain.py) separately with stock and real, and [the window](../references/loyal_memory/window.py) with the pinned preview lab binary. Both use a local socket pair. Use [effort_compare](../references/loyal_memory/effort_compare.py) on each matched pair.
4. See [the split-host contract](PUPS-SPLIT-HOST.md) for what is still missing between these offline trials and a live dsh session. There is no network listener, live NAS adapter, production tool executor, PS4 performance figure or hardware qualification here.
