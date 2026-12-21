# Five storage implementations reviewed for Pack of Pups

On the four recorded role continuations a **296,960-byte cache of verified Engram rows** avoided 514 of 3,072 page reads, or 16.7%. All 12,608 lookup IDs and 403,456 packet bytes across the four complete sequences matched the Python GPU graph. The selected experts, original trits and original FP16 scales are unchanged. The cache reduces small reads. Transporting missed experts remains the larger problem.

The [source snapshot](../qualification/evidence/2026-12-21/loyal/storage/donor-pins.json) records the exact commits, file blobs and default branch heads checked on December 21. vLLM and 1bit-MONSTER had newer heads with identical selected files. The other three heads matched the pins. Each transfer below uses original code in this repository. No third-party runtime was benchmarked here.

## Engram

**[balrog4arc, Apache-2.0](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/ngram.hpp#L24-L45)** uses overlapped Windows reads in a bounded queue, checks completion lengths, drains failures and handles two-token lexical history. The [Linux path](../engines/loyal/storage/storage.c) accepts at most eight distinct pages per call and uses one, two or four simultaneous reads. Each is authenticated before scatter. On the [Strix NFS run](../qualification/evidence/2026-12-21/loyal/storage/bench.jsonl), 768 page reads with four POSIX participants took 66.41 ms for the direct fetch phase. The liburing fetch took 65.43 ms. Server cache state was uncontrolled. The donor's 64-deep queue, Windows APIs and GGUF packing are specific to its environment.

**[vLLM Qwen4Exp, Apache-2.0](https://github.com/vllm-project/vllm/blob/563128bbcd65b283dbf71c8ae3aaa7f307ee4746/vllm/models/qwen4_exp/nvidia/ngram_embedding.py#L150-L195)** gathers unique IDs, advises adjacent page runs, then scatters with an inverse index. Our [native packet builder](../engines/loyal/storage/records.c) groups by physical page for up to 64 already known tokens. One page can supply multiple distinct rows. Each retained row contains 26 or 27 original packed bytes, trit phase and scale in the graph's 32-byte packet. The 8,192-entry, four-way cache checks full row IDs, resets with the page handle and checks admission even for all-hit batches. History advances only on complete success. Both the [CPU graph](../engines/loyal/pups/graph.h) and [Bonaire host](../engines/loyal/bonaire/host.c) enable it. No speculative WILLNEED calls were added.

| [Real pages on Strix](../qualification/evidence/2026-12-21/loyal/storage/records.json) | Full sequence, one token per call | Full sequence, known chunks of 64 | Full sequence, cached single tokens | Cached reads in last 48 positions |
|---|---:|---:|---:|---:|
| Implement | 3,136 | 3,023 | 2,794 | 602 |
| Review | 3,136 | 3,039 | 2,794 | 602 |
| Test | 3,152 | 3,062 | 2,833 | 625 |
| Design | 3,184 | 3,087 | 2,969 | 729 |

Each role started with an empty row cache. The last column compares against 768 single-token reads per role before caching. Multi-token replay used the already recorded sequence. New generation knows only the next input token. The Python reference read the same local files first, so these checks establish bytes and read counts. Network savings depend on client caching. Boundary fixtures covered EOS resets, maximum token ID and repeated tokens.

## Experts

**[llama.cpp per-layer fork, MIT](https://github.com/alexschiltmans/llama.cpp-per-layer-experts/blob/a66501a998a307b432eb69080f7efee427a1da04/src/llama-moe-cache-io.h#L159-L211)** groups consecutive fills into staging waves. [Native prefill](../engines/loyal/cache.c) caps each run at four slots and verifies every member. A [real prefill replay](../qualification/evidence/2026-12-21/loyal/coding-prefill.json) reduced 2,919 calls to 2,117. [Offline replay on the four roles](../qualification/evidence/2026-12-21/loyal/storage/donor-study.json) estimates 23,208 to 11,194 calls for one batched cold prefill per worker. In decode only 27 of 4,778 calls could merge even after sorting within each layer. Keep demand reads simple there.

**[1bit-MONSTER, Apache-2.0 file header](https://github.com/1bit-MONSTER/engine/blob/8486b8518cbc43aaacf1830a1f8d50bd4e371341/moe/expert_cache.cpp#L1-L53)** uses [aligned worker scratch](https://github.com/1bit-MONSTER/engine/blob/8486b8518cbc43aaacf1830a1f8d50bd4e371341/moe/expert_cache.cpp#L188-L218). Our reader rounds both file boundaries outward without repacking the bank. For the implementation role this added 5,131,264 bytes, 0.45% of the logical expert bytes. The [storage study](PUPS-STORAGE.md) separates fetch cost from verification and copying. No expert substitution or donor thread count is assumed.

**[Palm-Infra, Apache-2.0](https://github.com/TencentYoutuResearch/Palm-Infra/blob/f49b5f819908395b617be3cbe00a764a976c7f0b/storage/moe_expert_cache/io.cpp#L402-L468)** prioritizes demand jobs over bounded speculative hints. [The local experiment](../engines/loyal/storage/donors.py) tested a simple historical predictor independently of Palm's predictors. It chose at most one previously observed, nonresident expert per layer by frequency and recency before seeing the next route. Assuming a separate staging slot, every matched hint ready on time and no effect on eviction, only 33 of 1,582 hints helped immediately. Discarding unused hints after each layer cost 1,317,715,712 extra logical bytes. Thresholds of two and four prior uses barely changed the result. Keep demand-only dispatch. This experiment cannot exclude better predictors.

## Reproduction on Strix

Use the verified directories and isolated compute runtime from [the storage study](PUPS-STORAGE.md). No GPU or console is required. The C library is a local test fixture for Python.

```sh
s=engines/loyal/storage
roles=qualification/evidence/2026-12-21/loyal/roles
cc -std=c11 -O3 -march=btver2 -Icommon -Iengines/loyal -fPIC -shared \
  common/hash.c engines/loyal/{bank,readers}.c "$s/"{storage,records}.c \
  -pthread -lm -o "$OUT/librecords.so"
python3 -m engines.loyal.storage.verify_records "$OUT/librecords.so" "$DONOR" "$PAGES" "$roles"
python3 -m engines.loyal.storage.donors "$roles"
```
