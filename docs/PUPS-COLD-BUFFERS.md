# Cold startup under changing memory pressure

**The next loader candidate should let verified reads touch destination pages as they arrive.** On Strix the median paired reduction in startup time was 10.3% on warm local files. When synthetic admission disappeared very early in loading, the deferred path stopped before touching most of a 1.81 GB allocation. Successful runs still need the same data and roughly the same peak memory. This is a lab result only. Both guarded previews retain their previous load behavior.

## One change to the allocation

The [ordinary loader](../engines/loyal/pups/weights.h) creates three initialized byte vectors before reading into them. Those buffers together span 2,382,040,616 bytes. The first is a 1,806,824,480-byte shared file. Zeroing all those pages first is unnecessary if only a complete verified read can publish the contents.

The opt-in build allocates uninitialized, owned byte arrays for those three destinations only. No tensor receives a pointer into an unfinished buffer. A short read, failed digest or cancellation throws, and the owner frees the buffer. Paths, counts, file sizes, complete digest roots and four-reader schedule stay unchanged. The separate input-row hash table still uses the original verified path. This preserves weight and scale bits.

The [reader](../engines/loyal/cold/cold.c) checks one MiB chunks with up to eight in a submission. It combines chunk digests in file order. The expected root is available at the end of the file. A corrupted byte early in a file can cost the entire read. Nothing here interrupts a blocked NFS request.

## What happens during a failed start

Both [test links](../engines/loyal/pups/test_first_touch.c) use synthetic telemetry and an instrumented pread. The fault is injected on the ninth read of size 1 MiB. Reader ordering within the batch can differ. The pressure case reports one byte below the existing 432 MiB floor and briefly holds that read while the monitor observes the condition. No memory pressure is imposed on the machine. The corruption case changes one byte of a private buffer. No file is changed.

| [Observed child peak KiB](../qualification/evidence/2026-12-21/loyal/layer/first-touch.jsonl) | Zero first | Deferred | Exit on both | Output |
|---|---:|---:|---:|---|
| Pressure during second batch | 1,763,900 | 39,284 | 40 | No prediction |
| Short read | 1,763,644 | 39,284 | 3 | No prediction |
| Corrupt data | 1,762,364 | 1,761,084 | 3 | No prediction |
| One prediction after 443 inputs | 4,884,292 | 4,884,212 | 0 | All rankings and scores equal |

Peaks come from wait4 on each child. Process startup can contribute to the high-water mark. The early pressure case reduced minor faults from 441,180 to 4,150. An isolated injected refusal is evidence of a specific path. Sampling does not reserve pages, provide instantaneous revocation, predict a future reclaim storm or turn the 16K arithmetic floor into hardware evidence.

## Successful startup

The [initial run](../engines/loyal/pups/first_touch.py) compared both links with one and 443 input IDs. All full vocabulary hashes and all 256-way router permutations matched within each input. A second [balanced comparison](../qualification/evidence/2026-12-21/loyal/layer/first-touch-pairs.jsonl) launched 24 new processes, each with a one-ID prompt, 2,618 slots and one prediction. Odd-numbered pairs began with the initialized buffer. Even-numbered pairs reversed order.

| Quantity | Observed |
|---|---:|
| Median ordinary load | 3,638.02 ms |
| Median deferred load | 3,260.23 ms |
| Median of the twelve paired differences | 379.05 ms |
| Median paired fractional reduction | 10.31% |
| Pairs with smaller deferred time | 12 / 12 |

These are the executable's reported load intervals, including model construction and pressure sampling. The smallest paired difference was 0.547 ms. The host was shared. No page cache was dropped. Treat the pairs as repeated diagnostics on a common machine. A cold console reading a network root could spend most of its time receiving the same bytes. This result cannot be added to the savings from prefill reordering.

## Reproduction on compute

Use the [native prerequisites](PUPS-NATIVE.md#reproduction-on-compute), including the exact prepared files, verified source and Jaguar musl compiler. In an isolated Strix build set `PUPS_BUILD_LAYER=1 PUPS_BUILD_FIRST_TOUCH=1`. Run [the fault driver](../engines/loyal/pups/first_touch.py) in its own new build folder alongside `layer-build`, `stripe`, `source`, `bank`, `pages` and `emb`. The [layer study](PUPS-LAYER-PREFILL.md) provides the required 443 trace. The following Python reproduces the order of the successful-load study from that folder. Run through the compute-side runtime wrapper with the repository on PYTHONPATH.

```python
from engines.loyal.pups.first_touch import trial
for i in range(12):
    arms = ["zero", "deferred"]
    if i % 2:
        arms.reverse()
    print([trial(arm, "", "one") for arm in arms], flush=True)
```

The internal driver compares a private link to another private link. Neither can be used as evidence of actual admission. The full build also reproduced the original guarded layer executable byte for byte. Keep the two previews separate. Measure real load time, physical traffic, free memory and sustained safety on the original path before considering any change.
