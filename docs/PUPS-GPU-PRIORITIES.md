# Pack of Pups GPU priorities on the original PS4

**Measure the cost of copying one expert in both directions.** Linux already lets a shader read a CPU-filled expert slot directly. The remaining question is how much Jaguar time the cache spends filling those slots and reading victims back. On the recorded generation traces the age-based policy trades **6,693 fewer reads for 5,688 extra writes**. Whether that trade helps is measurable without running the model.

This is a source review and calculation from existing traces. No hardware run, performance qualification, driver change or new model format.

## Which copy disappears?

| Path | What points at the same storage | What still moves |
|---|---|---|
| [Strix HIP control](../references/loyal_gpu/portable.py) | The CPU and GPU have addresses for the expert arena, readback and input allocated with mapped coherent host memory. | Ordinary host slots, file verification and staging still exist. Other model buffers use separate device allocations. |
| [Linux Bonaire arena](../engines/loyal/bonaire/arena.c) | Each expert buffer object has a CPU mapping and a GPU address within the contiguous shader span. [The kernels](../kernels/loyal/pups.cl) consume slot-relative descriptors directly. | The host still copies a verified file miss or a host hit into GPU-visible storage. A replacement can read a complete victim back into ordinary memory. |
| [Native age-based cache](../engines/loyal/cache.c) | A permanent GPU hit reuses its address. Eight transient slots serve the current route. | A file miss writes a host copy and a transient copy. A host hit can fill a free permanent slot, exchange with an aged victim via staging, or write a transient slot. [Grouped retirement](../engines/loyal/bonaire/age_tile.h) is an opt-in experiment with a different transient budget. |

The distinction is CPU caching. [HIP 7.2.3](https://rocm.docs.amd.com/projects/HIP/en/docs-7.2.3/how-to/hip_runtime_api/memory_management/host_memory.html) specifies mapping, coherence and write-combining independently. The [PS4 runtime](../device/runtime.c) requests write-combined GTT (USWC) for experts and reserves cached GTT for readback. [Upstream Linux 6.15 TTM](https://github.com/torvalds/linux/blob/v6.15/drivers/gpu/drm/amd/amdgpu/amdgpu_ttm.c#L1052-L1055) selects the CPU cache type from this flag. The [PS4 Pro donor's GPU read results](https://raw.githubusercontent.com/Scottcjn/ps4-rocm/eef5bccce2b0bf3a0027bae0b51518ecb77cf570/docs/FINDINGS.md) in §2d motivate retaining USWC. They cannot price a Jaguar CPU read from it on the original unit. A HIP port would need separate runtime support, placement, synchronization and device evidence.

### Can we map the entire host pool instead?

The [single-position arena](PUPS-NATIVE.md) already charges 3,512,209,408 bytes of GTT with 1,958 GPU-visible slots. Giving all 3,400 host slots GPU mappings at the same time would require another 2,892,339,200 bytes of GTT capacity even if no physical pages were duplicated. Against the [historical 3,623,415,808-byte limit](PUPS-ENGINE-AUDIT.md), that is **2,781,132,800 bytes over** before instruction buffers. The remaining 111,206,400 bytes could cover at most 130 slots by raw division. That is neither an allocation guarantee nor permission to exceed the current 1,958-slot cap. GTT consumes system memory. The original 7,260,979,200-byte MemTotal less this arena and 3,400 ordinary host slots leaves only 856,430,592 bytes for everything else in system memory.

The [storage reader](../engines/loyal/storage/storage.c) authenticates complete records in scratch before publication. Reading unverified input straight into a live GPU slot would also change fault isolation, hashing location and recovery. No copy-saving argument justifies that change without a separate verification and retirement contract.

## A decision threshold from the actual schedule

The [four-role replay](../qualification/evidence/2026-12-21/loyal/bonaire_review/replay.json) splits prefill and generated positions. Use `trials["lru/1"].four_roles` and `trials["age-tile/1"].four_roles`. The latter reproduces single-position Age32. Counts are 850,688-byte expert copies from the CPU's perspective. They exclude shader reads, ordinary RAM copies, verification and synchronization.

| Phase | Policy | USWC reads | USWC writes | File fills | USWC MB per position |
|---|---|---:|---:|---:|---:|
| 596 prompt positions | LRU | 35,014 | 42,846 | 23,371 | 111.13 |
| | Age32 | 11,960 | 58,950 | 23,327 | 101.21 |
| 192 generated positions | LRU | 12,692 | 12,692 | 4,062 | 112.47 |
| | Age32 | 5,999 | 18,380 | 3,911 | 108.02 |

Let R be the incremental time for one USWC-to-host copy and W for one host-to-USWC copy. Holding all other costs equal, the generation advantage is `6693 × R − 5688 × W`. Age32 wins the **copy component** when R/W exceeds **0.850** for generation or **0.699** for prefill. The combined threshold is 0.733. Generation also avoids 151 logical file fills. Price those separately using actual file-cache and network evidence. The [HIP comparison](../qualification/evidence/2026-12-21/loyal/native/transfer-native.json) has matching logits across placement arms on its two prompts. Its timings cannot establish R or W here.

Grouping eight known prompt positions introduces a different trade. Across both phases, relative to single-position Age32 it saves 542 reads and 5,500 writes but adds 76 file fills. If an incremental fill costs F, the isolated copy and file balance favors grouping only when `76 × F < 542 × R + 5500 × W`. At equal directional copy costs the break-even is 79.5 copies per extra fill. Filesystem hits, contention, verification and overlap change F. The [page study](PUPS-PAGE-LAB.md) covers a different CPU schedule and cannot supply it.

## First reversible measurement and a reason to stop

After separate hardware approval and [admission](PUPS-ADMISSION.md), the first proposed GPU-memory experiment uses **no GPU submission**. A reviewed measurement harness is still required. Keep this experiment outside the CPU field procedure.

1. With the verified device owner idle, budget a fresh, disposable USWC mapping and ordinary host buffers. A 64-slot ring is 54,444,032 bytes per copy. Charge all buffers and the rest of the live system first. Use synthetic, distinct full-slot patterns, matching alignment, the same Jaguar copy implementation and the existing CPU write and visibility protocol.
2. Alternate direction order across paired windows. Rotate through the ring. Include an ordinary-RAM control. Measure one record and eight-record batches, amortizing publication at the real route boundary. Time the entire victim exchange separately to capture its additional host staging copy. Verify every byte after each timed window, log the actual allocation flags, elapsed time, paired variability, sensors, CPU pressure and independent kernel faults. Use no model files or network transfers for this control.
3. **Falsifier.** If the paired generation estimate `6693R − 5688W` is consistently nonpositive, abandon the generation copy-saving claim. If it crosses zero, retain both policies as unresolved. If positive, require a matched real-cache replay before crediting a speedup. Any corrupt byte, fault, lost admission or ownership uncertainty ends the test. An idle CPU mapping cannot establish GPU visibility.

The next independent device gate would be a bounded producer/consumer check with fresh and replaced slots, known outputs and end guards. Require qualified code, a coverage-complete shape cost profile, live package and placement receipts, and successful retirement before any host access. The [executor](../engines/loyal/bonaire/executor.c) now checks the host cache's ordered CPU mapping bases and slot counts against the executing arena before qualification and again after planning. The [offline identity test](../engines/loyal/bonaire/test_host_identity.c) includes reversed, resized and substituted mappings. The [session owner](../engines/loyal/bonaire/executor.h) must still establish physical GPU backing, live allocation identity, uploaded contents and visibility. Reusing an address after freeing its storage cannot be detected from address equality.

## Why faster copies still leave GPU work

* **Wave size and vector width serve different roles.** The [gfx704 manifest](../kernels/loyal/manifest.json) records wave64, 31 VGPRs for gate/up and 21 for down. Each lane handles four values per 256-column block. Five XOR swizzles and a lane-32 read combine the halves in a fixed order. The [graph](../engines/loyal/bonaire/graph.c) launches 8,192 and 16,384 one-wave groups per layer, or 983,040 expert matrix waves per position. A wider host copy cannot reduce that work. Preserve the [Liverpool LDS width audit](../tools/compile/README.md) when trying alternative loads. Global vector loads and wide LDS instructions are different operations.
* **A mapped buffer still has a producer and a consumer.** Every ordinary position has 40 router boundaries plus the final boundary. Beginning at zero-based position 2,051, ten sparse selections raise this to 51. The [stream](../engines/common/stream.c) may subdivide further for cost or space. [PM4 dispatch](../device/pm4.c) emits a dependency barrier per kernel. The [executor](../engines/loyal/bonaire/executor.c) finishes and waits at each host boundary. A completed fence, clean reset query and correct ownership are essential before reading IDs or replacing their slots. Removing these waits on the strength of a shared address risks stale routes and overwritten experts.
* **Batching the host decisions and reusing weights are separate experiments.** At eight rows the [offline scheduler](PUPS-BONAIRE-REVIEW.md) reduced the prompt submission floor to 15,068 while retaining all 840,384 calls. For a later shader experiment, start with the [two-row dense projection](PUPS-DONORS-GPU.md) at 24 offline VGPRs versus 23 for one row and 64 for eight. Keep the reduction tree, compare complete logits and route sets, and measure device time separately from waits. The [static instruction counts](../kernels/loyal/cost.json) omit loop weights and supply no admissible timing profile.
