> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Strix Halo donor methods for the PS4/Garlic work

27 November 2026. Research only: source inspection and arithmetic; no builds, model runs or PS4 access. Performance figures below are **reported measurements on Strix Halo**, not PS4 predictions. The targets remain headless NixOS, published Bonsai 2.5 weights, FP16 KV, FP32 recurrent state and at least 16,384 total text tokens.

## 1. Make the memory access pattern the optimization target

Huppiflupp measured 229 GB/s sequential GPU reads on a nominal 240 GB/s machine. Across-lane strides of 512/1024/2048/4096 bytes retained only 27/12/6/2.4% of sequential bandwidth. This illustrates why the PS4’s nominal 176 GB/s cannot predict model speed. The Halo channel mapping is hardware specific; the useful transfer is the stride/working-set experiment, followed by a layout change. [Pinned measurement report](https://github.com/huppiflupp/strix-halo-deepseek-v4/blob/c69ecae6e62984b44c0494190239a97081088668/STRIX-HALO-KERNELS.md).

Two unusually clean before/after results show the opportunity:

| Same model and workload | Change and measured result | Quality/limits |
| --- | --- | --- |
| Qwen3.6-35B-A3B UD-IQ4_XS, FlashAttention, microbatch 2048 | Replace a transpose-fed CONCAT’s 40,960-byte strided reads with tiled transpose: pp2048 **1120 → 1839 tok/s**; at depth 16K **994 → 1291** | KLD zero; perplexity identical; tg32 **62.8 → 62.7**. This fixes prefill, not decode. |
| Qwen3-30B-A3B IQ4_XS, pp2048, three repetitions | Contiguous FP16 KV baseline plus transposed-V scratch and 32-wide attention: at depth 16K **636.04 → 891.61**; at 32K **375.04 → 557.90 tok/s** | Decode essentially unchanged. Independent ROCm comparison finds KL unchanged within error. |

The first kernel was credited to Nathanw1014 and ported unchanged into the lab build. [Transpose A/B and correctness log](https://github.com/huppiflupp/strix-halo-deepseek-v4/blob/c69ecae6e62984b44c0494190239a97081088668/messungen/2026-09-22/E040/port-result.txt), [patch series and base revisions](https://github.com/huppiflupp/strix-halo-deepseek-v4/blob/c69ecae6e62984b44c0494190239a97081088668/patches/2026-09-22/README.md), [raw attention A/B](https://github.com/huppiflupp/strix-halo-deepseek-v4/blob/c69ecae6e62984b44c0494190239a97081088668/messungen/2026-09-22/E049/result.txt).

**PS4 application, inferred:** profile Garlic’s actual Bonsai tensor shapes, including the 16K continuation path; eliminate redundant layout passes and coalesce packed-weight reads. Preserve every decoded weight and FP32 state operation. GCN 1.1 needs its own wave64/vector-ALU/LDS implementation: the donor’s wave32 and cooperative-matrix instructions do not transfer. Persistent packing is promising only with a complete memory ledger: this same lab’s dense FP16 packing increased residency from 29 to 76 GiB, so that implementation is unsuitable for an 8 GB target.

## 2. Treat UMA allocation and component ownership as performance work

Gufo isolated an allocation-placement regression: the same uncached repetitive text history fell from about 73 to **42.53 tok/s** after preparing its vision sidecar in the device heap. Moving the same 903,984,064 bytes of read-only weights into coarse managed storage restored **73.77 tok/s**; maximum token gap fell **1353.69 → 82.98 ms**. Arithmetic, readiness and accounted resident bytes were unchanged. The driver’s underlying stall mechanism remains unknown. [Pinned experiment record](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/internal/models/qwen3.8-flash-next/EXPERIMENTS.md).

Gufo’s allocator distinguishes a device-heap cap from the shared physical pool and requests coarse-grain caching for managed weights. That is a useful ownership model, not a HIP prescription for PS4 Linux. [Allocator source](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/src/core/hip/managed_alloc.hpp).

**PS4 application, inferred:** measure Linux-visible RAM and GPU mappings, then keep one authoritative resident weight representation and explicitly budget staging, KV, recurrent snapshots and scratch. Do not add CPU/GTT/GPU counters together as separate physical capacity. Avoid loading unused model components: Gufo’s ASR decoder excludes audio-tower weights and saves **606 MiB** while preserving the complete reference transcript. This removes duplication, not model parameters used by inference. [ASR evidence](https://github.com/gufo-org/gufo/blob/9faf2a84717aeb80930f9305f675f3c0c8dd3f40/docs/internal/models/qwen3-asr/BENCHMARKS.md).

## 3. Amortize work only after exact resident inference works

Gufo’s request-local prompt proposals, fully verified by the target, improved prepared pp2048/tg128 repetitive C1 decode **73.18 → 115.77 tok/s** with the same weights/toolchain; repetitive C6 aggregate **177.98 → 231.31**, ordinary C6 **108.74 → 109.54**. Outputs and expected cache work remained exact. This is a workload-specific reuse win, not universal speed. The same experiment record above retains rejected variants and regressions.

**PS4 application, inferred:** bounded exact prefix/state reuse is a plausible third major win for repeated generative requests and conversation turns. Typed decisions require their own trained attention masks and question-packing rules; noncausal d3 prompts cannot assume ordinary generative prefix reuse. Benchmark cold requests separately. Speculation is conditional on Bonsai support, acceptance and rollback-memory cost; it must not consume the 16K FP16-KV/FP32-state budget. HaloFPX’s faster custom weight formats and TurboQuant tables are excluded from unchanged-weight/cache comparisons. [Pinned benchmark settings](https://github.com/julianmb/halofpx/blob/d9ec975b059a5895224fdedfe451cdf270a598d9/docs/BENCHMARKS.md).

## Unknowns and proposed defaults

The PS4’s effective access roof, addressability, kernel bottleneck and thermal sustained rate remain unmeasured. Default to three work packages: **resident memory ownership; shape-specific packed/layout kernels; exact reuse**. Require finite logits, matched-history distributions and recurrent/KV replay across 16K before accepting speed gains. The Halo report caught three faster-but-wrong variants; one flag produced NaNs on all 48 probes while benchmarking 9–28% faster. Kernel microbenchmarks, whole-request latency and serving throughput need separate results. No PS4 tok/s estimate follows from these donor numbers.
