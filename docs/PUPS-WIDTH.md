# Does Engram row width predict inference speed?

**With the same 8,192 row slots, four layouts all requested 11,386 pages.** They were the prepared Loyal pages, two hypothetical page-contained Q4 and Q8 layouts, and page-aligned BF16. Useful payload ranged from 441.6 to 4,096 bytes per token. Sixteen scattered lookups can still require sixteen separate 4 KiB reads. The clearest gain came from putting each Loyal scale on the same page as its original trits. This reduced the replay from 22,719 requests to 11,386 without changing any weights.

## Interpreting the reported GPU tests

Two operator-supplied reports motivated this study. We have no independent reproduction or raw trial logs for either.

* A Qwen4 35B test used RustingStrata 1.7.0, IQ4_XS, a 9070 XT and 3080 over Vulkan, and reported about 99.9% expert hits with a 200K context configuration. For 128 generated tokens after 512 / 4,096 prompt tokens the reported rates were 239.5 / 233.5 for Q4 lookup, 240.9 / 234.3 for Q8 and 241.7 / 232.0 for BF16, in tokens/s. The ordering changed, the spread stayed below 1% in each column, and prefill was noisy.
* A separate Qwen3.8 Next 51B account described Q4 to Q8 lookup, roughly 90 to 115 GB of reported storage or state, and roughly 10 tokens/s on a Xeon, 96 GB RAM and a 3090. The sample lengths differed. There is no comparable measurement here of the working set, page faults or placement on that host.

The reports suggest a useful hypothesis. When lookup traffic is already hidden behind other work, or all variants require the same small number of reads, doubling row size may have little visible effect on generation. GPU residency, transfers, prefill, expert misses and numerical differences can each change that conclusion. No result below assumes the reports' exact codecs or modifies a table.

## Hold the IDs and cache capacity constant

The [replay](../references/loyal_width.py) uses the [four-role trace](PUPS-LOCALITY.md). It covers 596 prompt positions in twelve batches of up to 64 and 192 single-token feedback positions. Each role starts cold in the application. We keep the 4-way cache, 2,048 sets, row identity, eviction order and batch size of the [current reader](../engines/loyal/storage/records.c). Each batch collapses repeated page keys. A page key comprises a file and an aligned 4 KiB offset. A request can still hit a lower cache. These are counts of addressed pages, with no physical device measurement.

| Layout | Useful bytes per token | Table GB | Prompt requests | Feedback requests | Distinct pages across all roles |
|---|---:|---:|---:|---:|---:|
| Published Loyal, separate trit and scale regions | 441.6 | 4.42 | 17,602 | 5,117 | 10,549 |
| Prepared Loyal, co-located scales | 441.6 | 4.43 | 8,828 | 2,558 | 5,356 |
| Q4, scale per row | 1,056 | 10.56 | 8,915 | 2,600 | 5,439 |
| Q8, scale per row | 2,080 | 20.80 | 9,129 | 2,630 | 5,544 |
| Q4, scale per 32 values | 1,152 | 11.52 | 8,958 | 2,587 | 5,444 |
| Q8, scale per 32 values | 2,176 | 21.76 | 9,088 | 2,625 | 5,521 |
| Q4, scale per 32, rows contained in pages | 1,152 | 11.70 | 8,828 | 2,558 | 5,370 |
| Q8, scale per 32, rows contained in pages | 2,176 | 21.85 | 8,828 | 2,558 | 5,371 |
| BF16 at actual Qwen tensor offsets | 4,096 | 40.96 | 9,344 | 2,709 | 5,693 |
| BF16 with aligned starts | 4,096 | 40.96 | 8,828 | 2,558 | 5,374 |

Each of the sixteen row IDs supplies 128 values. Q4 and Q8 are illustrative byte widths only. Each scale is two bytes. A single scale makes a row 66 or 130 bytes. Four scales make it 72 or 136. The contained versions place 56 or 30 complete rows per page. The remaining controls pack rows tightly. Table sizes include 160,003,584 stored rows and any illustrated page padding, before external metadata. Loyal's useful payload uses its five-trits-per-byte density. Its 32-byte verified packet includes phase and padding.

We read the [pinned Qwen file metadata](PUPS-QUANTIZATION.md) under the prior comparison receipts without fetching new tensor payloads. Of 128 lookup tensors, 12 start at offset 144 modulo 256, 84 at 160, 24 at 168 and 8 at 240. All split one of every sixteen consecutive 256-byte rows across pages. This caused exactly 667 additional requests in this trace compared with aligned BF16. The placement control assumes the same dimensions and row IDs with a page-aligned table. No aligned BF16 file was created.

## Hold the cache memory budget constant

The current [296,960-byte row cache](../engines/loyal/storage/row_cache.h) uses four payloads plus four 32-bit tags and one replacement byte per set. Each alternate layout fits the largest power-of-two set count within that budget. This can leave space unused. The dense-set column uses as many whole sets as fit, scaling the same multiplicative hash to a non-power-of-two range. That remaps conflicts, so a larger cache can occasionally miss more often.

| Layout | Slots, power-of-two sets | Requests | Slots, dense sets | Requests, dense sets | Synthetic warm median ms |
|---|---:|---:|---:|---:|---:|
| Published Loyal | 8,192 | 22,719 | 8,192 | 22,719 | 73.91 |
| Prepared Loyal | 8,192 | 11,386 | 8,192 | 11,386 | 35.77 |
| Q4, scale per row | 4,096 | 11,584 | 4,224 | 11,588 | 37.08 |
| Q8, scale per row | 2,048 | 12,030 | 2,208 | 12,007 | 39.59 |
| Q4, scale per 32 | 2,048 | 11,811 | 3,892 | 11,617 | 38.39 |
| Q8, scale per 32 | 2,048 | 11,981 | 2,116 | 11,975 | 37.07 |
| Q4, scale per 32, contained | 2,048 | 11,650 | 3,892 | 11,457 | 36.78 |
| Q8, scale per 32, contained | 2,048 | 11,650 | 2,116 | 11,644 | 36.36 |
| BF16 at actual offsets | 1,024 | 12,544 | 1,140 | 12,507 | 39.52 |
| BF16 aligned | 1,024 | 11,849 | 1,140 | 11,812 | 36.65 |

The [receipt](../qualification/evidence/2026-12-21/loyal/width/study.json) includes no-row-cache controls, per-role counts, distinct pages by phase and all ten raw timing passes. The prepared trace reproduces each native byte count. We also verified all 5,356 distinct prepared pages against the pinned checksum table on Strix.

The final column measures **only** Python `pread` and SHA-256 for the power-of-two traces. Each layout maps its distinct addresses onto a deterministic permutation of the same anonymous, warm 64 MiB Linux memfd filled with synthetic bytes. This preserves reuse and request order while discarding physical distances. One warm-up precedes ten passes with rotating order. No checkpoint data enters the timing buffer. The measurements include Python and host overhead and omit model math, decompression, cache bookkeeping, NFS, drive latency and GPU transfers. Small timing differences cannot establish an inference speed ranking.

For Bonaire, keep the current layout and precision. Compare actual page requests and time blocked per phase against expert traffic before allocating more memory. The [controlled propagation study](PUPS-PROPAGATION.md) shows why swapping lexical values would also change the workload itself.

## Reproduce

Use the prior verified [Loyal and Qwen inputs](PUPS-LEXICAL.md) on compute. The probe reads Qwen headers and the index only. It emits JSON. The tests use archived offsets and IDs without accessing either checkpoint.

```sh
runtime-test -- python3 -B -m references.loyal_width "$PUPS" "$QWEN" "$RECEIPTS"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_width.py -v
```

## More verified rows on real code

The [capacity replay](../engines/loyal/storage/row_capacity.py) feeds actual prompt and feedback IDs back through the [native reader](../engines/loyal/storage/records.c). Each input starts a new process. The test keeps original trits and scale bits, four ways per set, 64-ID chunks followed by single feedback steps, and the same page layout. It counts every verified 4 KiB page requested, including repeats. A page may be served locally. The model's predicted stop never becomes input.

| [Requests](../qualification/evidence/2026-12-21/loyal/layer/row-capacity.jsonl) | No cache | 8,192 rows | 32,768 rows | 131,072 rows | 262,144 rows |
|---|---:|---:|---:|---:|---:|
| Log 443 | 6,710 | 5,000 | 4,990 | 4,990 | 4,990 |
| Log 2,048 | 23,106 | 10,718 | 10,266 | 10,260 | 10,260 |
| Log 4,096 | 43,290 | 14,386 | 12,477 | 12,452 | 12,452 |
| Log 16,320 | 160,854 | 33,959 | 17,618 | 17,086 | 17,083 |
| C++ 3,306 | 49,010 | 37,844 | 34,348 | 33,697 | 33,682 |
| C++ 8,810 | 126,923 | 94,221 | 83,159 | 78,010 | 77,633 |
| C++ 15,916 | 226,535 | 168,534 | 146,882 | 132,163 | 129,879 |

All five cache sizes produced identical packet hashes within each input. At the original size, the prompt and total bytes separately matched the full CPU runs. The long source fixture needed 690.32 MB of Engram reads compared with 139.10 MB for the long log. Increasing the cache fourfold saved 88.69 MB on code and 66.93 MB on the log. The relative savings were 12.85% and 48.12%. The apparent gain depends on the text.

A set costs 145 bytes. The step from 2,048 to 8,192 sets adds 890,880 bytes. Conservatively charge two 850,688-byte expert slots, since a single slot is 40,192 bytes short. Even one extra expert miss can dominate small Engram gains. In particular, the short 443-ID fixture saves only ten 4 KiB page requests. The [full evaluation](../engines/loyal/storage/row_layer.py) checks this competition separately.

### When the two caches compete

The [three full CPU runs](../qualification/evidence/2026-12-21/loyal/layer/row-layer.json) exchanged two expert slots for the 32,768-row cache. All router rankings, full vocabulary hashes and printed top five predictions matched the corresponding 8,192-row runs. Positive savings count fewer total requested bytes for experts and Engram combined.

| Input | Engram pages saved | Change in expert misses | Net bytes saved |
|---|---:|---:|---:|
| Log 443 | 10 | +1 | −809,728 |
| C++ 3,306 | 3,496 | 0 | 14,319,616 |
| Log 4,096 | 1,909 | −1 | 8,669,952 |

These are small changes against more than 8 GB of expert reads in each trial. A smaller expert cache can shift which entries survive the transition to feedback. Do not rely on that one favorable miss at 4,096 IDs. The main reason to revisit the larger row cache on Linux is the possibility of avoiding thousands of small waits. Measure blocked time and NFS calls before changing the default. The two longest inputs above have storage replay only at the larger sizes.

The first standalone reader builds used different compiler flags from the integrated build. Replaying all seven traces with the integrated binaries reproduced every packet digest, page count and capacity field byte for byte. The archived header identifies the integrated builds.

### Reproduce on the compute host

Use [the layer fixtures](PUPS-LAYER-PREFILL.md#reproducing-the-laboratory-comparisons) and an empty build folder next to `stripe` and `code-tests`. On Strix use `PUPS_BUILD_LAYER=1 PUPS_BUILD_ROWS=1` in the [native build](../engines/loyal/pups/build.sh). Run `python3 -B -m engines.loyal.storage.row_capacity` in that folder with the repository on PYTHONPATH. This requires the prepared page bank. The [storage-only executable](../engines/loyal/storage/test_row_capacity.c) receives the already verified prompt followed by actual generated IDs, excluding the last token. The result hashes the 512 bytes of lookup packets per input position in order.

For inference, invoke `test-row-layer` with full layer width and both trace instruments. Use 2,616 slots and 64 predictions for 443, 2,046 slots and 64 predictions for 4,096, and 2,046 slots and 16 predictions for the one-file 3,306-ID C++ request. Preserve each exit status, stdout as `wider-N.jsonl` and stderr as `wider-N.ranks`. Use `python3 -B -m engines.loyal.storage.row_layer` to check every ranking, score digest, printed prediction and page counter. The test link takes a laboratory slot override. Its operator must deduct the two slots explicitly. Both guarded binaries retain the original 8,192-row cache.
