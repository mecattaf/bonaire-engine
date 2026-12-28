# Verified Engram groups for a local disk

The optional lookup path packs eight existing rows into one half-packet. For these two checkpoints the current and previous tokens identify one such group. The older token distinguishes the other eight rows. Neither group needs the hidden state. An ordinary miss on disk can touch eight widely separated pages. A group costs one page, and a matching pair and triple can share it.

No change to the default inference path, CLI or hardware gates. No model data is included. This is a storage lab on an isolated compute host. A physical PS4, its disk and its thermal behavior remain untested here.

## Prepare on compute

Use the repository's isolated test environment with just the loopback interface and local immutable files. Run the following in a disposable checkout. A prior or corpus file is one sequence of 1 to 1,048,576 little-endian uint32 token IDs from the target tokenizer. Each file starts with reset history. The builder admits distinct prior groups in order, then adds frequent corpus groups with first occurrence breaking ties. Keep test queries and generated answers out of the training files.

```bash
export CC=gcc
bash engines/engram/build.sh
python3 -B tools/check_jaguar.py test-groups engram.so test-lookup --out isa.json
python3 -B -m engines.engram.groups pups "$PAGES/engram.bin" groups-pups \
    --prior role-implement.u32 --corpus corpus-pups.u32
python3 -B -m engines.engram.groups qwen "$MODELS/main.bq4" groups-qwen \
    --prior code.u32 --prior chat.u32 --corpus corpus-qwen.u32
```

All calculations use exact IDs. Only 248044 resets history. After validating the entire model in a sequential pass, the builder emits two files into a new private directory and prints a receipt. Keep the receipt in an independently trusted location. Compare the resulting packets with an independently authenticated reader before authorizing any root. Private token sequences can be inferred from the keys. Protect the banks as carefully as the original model and training inputs. Keep each model's bank local and separate.

* `.idx` begins with ascending unique unsigned 64-bit keys in little-endian order. For tokens x, y, z from newest to oldest, the pair key is `(x << 36) | (y << 18)`. The triple adds `z + 1`. Eight-byte entries are followed by ordered SHA-256 digests of all 4,096-byte pages of `.bank`. The external root is SHA-256 over the binary 32-byte model digest followed by the entire index.
* `.bank` contains 16 Pups or five Qwen groups per page with zero-filled trailing space. Entry i uses slot i modulo that width in page floor(i / width). The 256-byte Pups format preserves packed trits, phase and scale. The 704-byte Qwen format preserves Q5_0 blocks. No quantization or training occurs.
* At 16,384 keys, the Pups directory costs 163,840 bytes and the bank costs 4,194,304 bytes. For Qwen the totals are 235,936 and 13,422,592. Charge the in-memory directory to the same budget as the mutable cache. The builder can consume much more RAM than the reader. Do that work offline.

## Bind to the existing planner

Call `engram_create` as before. On a new handle only, use [engram_attach_groups](groups.h) with the admitted index bytes, exact key count and bank size, and trusted 32-byte root. Supply a separate live guard and complete page reader for the chosen immutable local bank. Read-only descriptors, actual sizes, file identity, local storage, short reads and source authorization remain the caller's responsibility. The planner owns a copy of the index. Retire the handle on any failure.

The main cache still checks exact pair and triple keys first. The planner groups misses by source and page number, then sends up to eight sorted unique pages to a single reader per callback. Every side page is verified before scatter, including padding. An absent key uses the main model. A failed check is fatal. Existing output history commits only on complete success. The page counter includes both sources. A grouped span counts once. Use per-reader counters for separate costs. For a known prompt, plan several tokens at once. For generation, request only committed IDs or maintain private speculative histories. Never assume a future token.

## Evidence and limits

A Strix lab used the first 397,153 tokens of a deterministic corpus drawn from llama.cpp at e07f2c6cb5a89f7a6439f39656fc24d2ad80455e, excluding the two code holdouts. One previous Pups implementation request and two previous Qwen requests supplied priors. Six held-out Pups requests and seven held-out Qwen requests gave 378 and 855 feedback positions. All checked C packets matched the original planner, including additional code and reset controls. Native C retains the original 1,024 mutable group slots. It used 491,936 and 1,022,784 bytes of planner and index storage, excluding file catalogs, callbacks, allocator and output.

A separate equal-budget LRU replay left 512 KiB for Pups and 1 MiB for Qwen including the index. Cold feedback requests fell from 4,632 to 4,146 file runs on Pups and 10,488 to 9,207 on Qwen. Both 95th percentiles remained 16. One run means contiguous pages in the same file within one batch. Results use local direct reads with 4 KiB Pups pages and 16 KiB Qwen fallback leaves. Seek time, overlap, expert collisions on the same drive, model execution and sustained performance need separate measurement.
