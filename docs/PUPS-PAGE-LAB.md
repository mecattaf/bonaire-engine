# When an expert cache already exists, how much does a second copy help?

**Keep the verified expert slots.** Across three recorded panels, assigning the grouped verifier's entire spare 54.5 MiB to expert file pages saved just **0.1003%** of page reads. Only **four of 115,233** records were completely cached. Grouping four known suffixes in the engine saved **24,874 whole records** at the same 2,048 expert slots.

This [CPU replay](../engines/loyal/page_lab/replay.py) on Strix measures reuse in the expert bank after the verifier has served its own hits. No model execution, network requests, changes to mounts or console measurements. Leave ordinary Linux caching, boot options and I/O policy unchanged. A page cache can still help program startup, dense tensors, Engram, repeated sessions and other readers. This study covers only the residual reads of `experts.bin` during one process per panel.

## What was replayed

The [residency receipts](../qualification/evidence/2026-12-21/loyal/residency/replay.json) bind three tag-mode panels to raw ranks, verification blocks and output hashes. Off and low have 12 jobs each. Specialist has 16. The replay starts each panel cold, reads a 374-position prefix once, and includes every actual proposal, rejection and rewind. There were 1,084 emitted IDs. No route depends on the hypothetical page-cache size.

* **Release** retains the active-layer reserve across the six chronological prefix chunks, releases those 256 slots for subsequent admission and completes each job in order. The new implementation reproduced the [release counts](../qualification/evidence/2026-12-21/loyal/morning/release.json), each phase count, the framed per-layer miss digest and the saved natural-order list digest.
* **Grouped** gathers each prefix layer, then four independent known suffixes per cohort. Feedback stays serial. This is the [four-suffix schedule](PUPS-SEEK.md) on one host. Every cohort, suffix and job count and both the length-framed list and little-endian uint32 miss digests match the [saved order](../qualification/evidence/2026-12-21/loyal/seek_lab/replay.json). We also reran [four_jobs](../engines/loyal/seek_lab/replay.py) against the original traces.

Each application miss requests 850,688 bytes at offset `expert_id × 850688`. With 4 KiB pages a record touches 208 or 209 pages. Adjacent records often share a partially used boundary page. At 2,048 slots the following figures use all remaining budget for the page cache. Each panel starts independently.

| Panel | Release records | Grouped records | Grouped page requests | Grouped page hits | Fully cached grouped records |
|---|---:|---:|---:|---:|---:|
| Off | 40,235 | 33,281 | 6,943,380 | 7,815 | 1 |
| Low | 52,253 | 46,571 | 9,716,174 | 8,264 | 3 |
| Specialist | 47,619 | 35,381 | 7,381,521 | 8,038 | 0 |
| Total | 140,107 | 115,233 | 24,041,075 | 24,117 | 4 |

**23,289 of the 24,117 hits** were on boundary pages. A hit on one such page usually leaves hundreds of pages of the same record to fetch. Even a completely cached record still goes through the verified reader on an application miss.

## Charge both caches to the same available memory

The [native verifier](../engines/loyal/pups/verify.cpp) uses a synthetic 5,632 MiB available fixture. Its release arm charges 3,440 MiB including the 432 MiB system allowance, plus 16 MiB for six prefix chunks and margin, 68 MiB for the shared branch and 84 MiB for verification. The grouped arm adds the [228 MiB branch allowance](../engines/loyal/pups/suffix_wave.h) and an 80 MiB routed workspace. At 2,048 slots the bank consumes 1,661.5 MiB. That leaves **362.5 MiB** in release and **54.5 MiB** grouped.

First, hold the exact saved miss sequences fixed. Negative margin means the hypothetical cache would exceed the available fixture. Percentages are hits across all three panels weighted by the number of page requests.

| File pages, MiB | Release page hits | Release margin, MiB | Grouped page hits | Grouped margin, MiB |
|---:|---:|---:|---:|---:|
| 0 | 0% | 362.5 | 0% | 54.5 |
| 64 | 0.0678% | 298.5 | 0.1006% | −9.5 |
| 128 | 0.0942% | 234.5 | 0.1090% | −73.5 |
| 256 | 0.2165% | 106.5 | 0.2087% | −201.5 |
| 512 | 1.3290% | −149.5 | 1.2649% | −457.5 |
| 1,024 | 6.3259% | −661.5 | 6.6818% | −969.5 |

The exact remaining 362.5 MiB for release saved 145,309 of 29,230,661 page reads (0.4971%) and 564 complete records. The corresponding 54.5 MiB for grouped is the first table.

Second, **pay for each page allocation**. After subtracting file pages and fixed allowances, use as many whole expert slots as fit. Recompute the [native scoring half-life](../engines/loyal/pups/experts.h), layer quotas, admission and record order for every allocation. These are counterfactual simulations on the same recorded ranks. The zero row means no page retention between logical requests. It does not imply enabling direct I/O. Bytes below are decimal GB of missing 4 KiB pages.

| File pages, MiB | Release slots | Release GB | Grouped slots | Grouped GB |
|---:|---:|---:|---:|---:|
| 0 | 2,494 | 102.74 | 2,115 | 96.31 |
| 64 | 2,415 | 105.48 | 2,036 | 98.73 |
| 128 | 2,337 | 108.28 | 1,957 | 101.31 |
| 256 | 2,179 | 114.25 | 1,799 | 106.52 |
| 512 | 1,863 | 126.04 | 1,484 | 116.89 |
| 1,024 | 1,232 | 143.09 | 852 | 130.66 |

All six individual panel and schedule pairs had their fewest missed pages in the zero row on this grid. Giving grouped 64 MiB of file pages raised misses **2.51%** against that row. Giving it 1 GiB raised them **35.66%**. The second cache has to recover extra misses caused by shrinking the first. These allocations consume nearly all nominal margin beyond the fixed reserves. Real Linux memory pressure, metadata and concurrent users can further reduce room. The table is a sensitivity test, with no change to default slot counts or memory gates.

## What to measure over Ethernet

Using the nominal margin at 2,048 slots, split each contiguous stretch of missing pages within one record by an ideal maximum request length. Do not combine adjacent records. The exact counts below are for that rule.

| Schedule | 4 KiB spans | 64 KiB spans | 1 MiB spans |
|---|---:|---:|---:|
| Release, 362.5 MiB page cache | 29,085,352 | 1,885,556 | 139,543 |
| Grouped, 54.5 MiB page cache | 24,016,958 | 1,555,011 | 115,229 |

The [recorded original PS4 NFSv3 root](PUPS-STORAGE.md) negotiated 4 KiB. Larger reads could reduce fragmentation while transferring the same missing pages. These are **logical spans**. A kernel can readahead, merge requests, reclaim pages or complete concurrent reads in a different order. The server may already have the data in RAM. The model omits metadata, other files, cross-process sharing and protocol overhead. A fixed cold LRU cannot certify actual Linux hit rates, RPC counts, physical disk reads or throughput.

For field work first use the [existing observer](PUPS-PROBE.md) with the admitted bank trace. Keep the actual negotiated read size, server READ bytes, operation count, timeouts, retransmissions, RX bytes and application timings together. Compare a cold process and a separately admitted repeat. A high application miss count with little READ traffic is positive evidence for client caching in that workload.

## Reproduction

The [saved report](../qualification/evidence/2026-12-21/loyal/page_lab/replay.json) contains individual counts and hashes. The compact replay splits the file at shared edge pages. Every wholly internal run recurs in the same ascending order with no other record touching it. Each page in that run sees the other pages of the run plus the distinct pages accessed between visits. A weighted Fenwick tree over last visits therefore gives an exact LRU threshold for the entire run. The [tests](../tests/test_loyal_page_lab.py) compare against a literal per-page stack, including partial edges, exact-capacity boundaries, evictions, budget arithmetic and the archived digests.

From the repository root on compute, supply the existing morning archive. The three stems are `off-1`, `checked-low-1` and `checked-specialist-1`, with `.json`, `.jsonl` and `.ranks` files. The output must be new.

```sh
python3 -B -m engines.loyal.page_lab.replay "$MORNING" "$OUT"
cmp "$OUT" qualification/evidence/2026-12-21/loyal/page_lab/replay.json
python3 -B -m unittest discover -s tests -p test_loyal_page_lab.py -v
```
