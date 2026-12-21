# Verified Pups startup reads

The [reader](cold.h) loads the original shared and small safetensors files and the [losslessly split head](../../../docs/PUPS-INDEX.md#input-embedding-and-output-head) directly into their final CPU-visible destinations. It checks each file's type and exact length. A short read, failed check or cancellation invalidates **all** destination spans. No extra copy of a model chunk is allocated.

[pins.py](pins.py) verifies the published checksum manifest and whole-file digests, including the separately prepared head's known SHA-256. For each file it derives a second identity by hashing consecutive 1 MiB chunks, then hashing their concatenated 32-byte digests in file order. The last chunk is unpadded. [These three constants](../../../qualification/evidence/2026-12-21/loyal/cold/pins.json) are built into [cold.c](cold.c). A runtime load checks the ordered root. It needs no external checksum file. This is a different digest construction from the source file's SHA-256. The whole-file checks remain part of preparation.

The existing [reader pool](../readers.c) handles groups of up to eight chunks with one, two or four participants including the caller. A group holds just 256 bytes of digests plus worker and hash state. Destination spans must be disjoint, exclusively owned CPU-readable and writable mappings. Each worker checks cancellation around every pread. A blocked kernel read can delay the drain. The caller must recheck the governor and satisfy mapping and GPU visibility rules before publication. Host arrays passed here do not prove that a particular GPU mapping permits direct pread.

## Strix lab

[Eight runs](../../../qualification/evidence/2026-12-21/loyal/cold/cold-times.jsonl) read 2,382,040,616 bytes per process on an AMD Ryzen AI Max+ 395 using GCC 16.2 targeting Jaguar. The source files were already read during preparation. Filesystem cache and competing work were uncontrolled. Each process allocated fresh destinations with malloc and retained them through all three reads. The interval includes read, validation and worker start and drain. It omits process launch, C++ vector initialization, the vocabulary row checksum table, other banks and inference.

| Mode | Verified read time, s | Peak RSS, KiB |
|---|---:|---:|
| 0, original full-file SHA-256 | 7.546, 7.352 | 2,325,876 and 2,326,856 |
| 1, ordered root | 7.366, 7.247 | 2,326,128 and 2,326,052 |
| 2, ordered root | 3.800 | 2,325,872 |
| 4, ordered root | 2.059, 2.037 | 2,325,104 and 2,324,596 |
| s, four workers and four spans per file | 2.091 | 2,325,620 |

Four participants reduced the measured interval by about 3.64× relative to the original mean. The small peak RSS differences are within run variation. The scatter trial also recomputed the original file digests outside the timed interval across unaligned, reversed destinations. This test used regular host memory. No console, cold disk, NFS or boot performance is established.

## Reproduce

Use the repository's compute build with testing enabled. The ordinary CTest exercises refusal, cancellation, overlap, length, guard bytes and wrong content without weights. GCC and Clang builds passed those checks, including a separate GCC AddressSanitizer and UndefinedBehaviorSanitizer run. For timing, use the same release optimization and target as the recorded command from the source directory.

```sh
runtime-test -- python3 -m engines.loyal.cold.pins "$DONOR" "$EMB"
runtime-test -- cc -Icommon -Iengines/loyal -Wall -Wextra -Wpedantic -Werror \
  -O3 -march=btver2 -mtune=btver2 -std=c11 -pthread \
  engines/loyal/cold/test_cold.c engines/loyal/cold/cold.c \
  engines/loyal/readers.c common/hash.c -o "$OUT/cold-test"
runtime-test -- "$OUT/cold-test"
for mode in 0 1 4 2 4 1 0 s; do
  runtime-test -- "$OUT/cold-test" "$mode" "$DONOR/shared.safetensors" \
    "$DONOR/small.safetensors" "$EMB/head.bin"
done
```
