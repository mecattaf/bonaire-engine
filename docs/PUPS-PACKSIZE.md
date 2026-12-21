# Would lossless Zstandard compression help Engram?

**Keep the prepared 4 KiB page file for inference.** Every requested 4 KiB frame still needs one aligned 4 KiB read with a raw fallback. Larger independent frames save more space per byte but fetch many unused rows. In the four real role traces, the 128 KiB level 15 stream required **30.35 times** the current logical read volume even before alignment.

These are Strix CPU experiments. All compressed frames were decoded in memory and checked against the exact input bytes. No weights, model layout, filesystems, console or kernel settings changed. Lossless storage compression adds no quantization.

## What compresses

The [sample receipt](../qualification/evidence/2026-12-21/loyal/packsize/study.json) records bytes saved and CPU cost. Each cell below is the reduction in bytes including the Zstd frame itself, before external metadata and alignment.

| Input | Sample | 4 KiB level 3 | 4 KiB level 15 | 128 KiB level 3 | 128 KiB level 15 |
|---|---:|---:|---:|---:|---:|
| Published ternary codes | 32 MiB | 1.86% | 1.95% | 3.50% | 3.42% |
| Published FP16 row scales | 16 MiB | 29.06% | 29.13% | 30.63% | 30.82% |
| Published table, weighted estimate | Both planes | 3.83% | 3.92% | 5.47% | 5.40% |
| Prepared Engram pages | 16 MiB | 1.90% | 2.09% | 3.62% | 4.32% |
| Original Qwen BF16 rows | 8 MiB | 20.70% | 20.48% | 22.29% | 22.15% |

The published [v2 table](PUPS-DIALECT.md) packs five ternary digits per byte. Scales are more compressible but occupy only 320,007,168 of 4,416,098,944 bytes. We sampled two 128 KiB code windows and one scale window per logical shard, rotating offsets across all 128 shards. The weighted estimate uses the actual lengths of the two planes and excludes short final frames. Even the best sampled estimate would save only about 241 decimal MB on the full table. It estimates archive size, with no speed claim.

One globally aligned 128 KiB prepared-file window per shard samples the runtime layout with codes and scales on each page. The BF16 control used exactly 1 MiB from the center of each of eight evenly spaced original tensors, after the [prior file audits](PUPS-LEXICAL.md). It serves as a reference for a different representation. None of these sample estimates is a measured full-file ratio.

## What the actual prompts would read

The [locality replay](PUPS-LOCALITY.md) matches the [native totals](../qualification/evidence/2026-12-21/loyal/native/final.json) after Engram row-cache hits. For each prompt chunk or generated token we merge requests for the same aligned unit. A cold read here means the requested unit is absent from any lower cache. This is a calculation with real file contents and request IDs. Filesystem caches, readahead and the network can change physical traffic.

| Stream | 4 KiB pages | 128 KiB units |
|---|---:|---:|
| Prompt requests | 8,828 | 8,730 |
| Feedback requests | 2,558 | 2,558 |
| Total uncompressed bytes | 46,637,056 | 1,479,540,736 |
| Zstd level 3 bytes | 45,751,742 | 1,425,770,484 |
| Zstd level 15 bytes | 45,664,404 | 1,415,468,325 |
| Level 15, round each frame to 4 KiB and allow raw fallback | 46,637,056 | 1,433,120,768 |

The [128 KiB receipt](../qualification/evidence/2026-12-21/loyal/packsize/blocks.json) covers all 4,957 distinct blocks touched. We authenticated every constituent page, compressed each block once, then weighted by the 11,288 cold requests. To tie the present 4 KiB payload, the larger frames would need to save 96.85%. Even retaining every previously touched block within each role would require 10,922 initial block loads. With aligned level 15 frames that is 1,386,655,744 bytes, **29.73 times** today's cold page volume.

Average process CPU time per frame for the actual requests was 3.76 µs at level 3 and 4.07 µs at level 15 for 4 KiB decodes. For the distinct 128 KiB blocks the corresponding figures were 77.30 and 90.93 µs. Single passes include Python call and allocation costs. The figures exclude storage, hash verification and output comparison. They cannot establish Jaguar costs.

The aligned calculation permits falling back to plain bytes for expanding frames. Tightly concatenating frames instead would require locating each start, and an individual small frame may span two physical pages. The replay excludes navigation metadata, frame authentication overhead and any dictionary training. Keep existing row reuse and exact prompt prefetch. No filesystem compression trial is needed to interpret this evidence.

## Reproduce

The [script](../references/loyal_packsize.py) uses [Python's in-memory Zstd API](https://docs.python.org/3.14/library/compression.zstd.html#compressing-and-decompressing-data-in-memory) with no dictionary. Measured on Python 3.14.6 with Zstandard 1.5.7. Supply the prepared Loyal directory on compute. The optional BF16 comparison requires the exact immutable [pinned source](PUPS-QUANTIZATION.md) and prior matching comparison receipts. Omit the option for a Loyal-only run. The two commands print small JSON reports, and tests replay archived counts without weights.

```sh
runtime-test -- python3 -B -m references.loyal_packsize "$PUPS" --bf16 "$QWEN" "$RECEIPTS"
runtime-test -- python3 -B -m references.loyal_packsize "$PUPS" --cold-blocks
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_packsize.py -v
```
