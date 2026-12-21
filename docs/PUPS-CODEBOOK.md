# What the Pack of Pups expert bytes represent

**Keep the two-bit ratio codes.** A ternary digit alone gives the sign or zero of a coordinate. A separate code changes its magnitude. The [pinned Apache-2.0 v2 decoder](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py#L55-L95) applies a scale, a step, signs and a normalized 512-point transform before export to BF16. Those operations make the final matrix more expressive than its three stored digits suggest.

The [read-only audit](../references/loyal_codebook.py) covers both routed projections in every shard of all 40 layers. It consumes the original safetensors, [verifies the manifest and files](../engines/loyal/prepare.py) and computes statistics. It writes no weights, changes no codec and performs no inference. The comparisons below describe weight space. They do not measure changes in answers, logits, activation error or PS4 throughput.

See the [whole-checkpoint comparison](PUPS-QUANTIZATION.md) for what came from Qwen, what Loyal published and which training choices remain unknown.

## Exact storage

There are 10,240 routed experts. Each contains a 1,024 × 2,048 combined gate and up projection, and a 2,048 × 512 down projection. Together they contain 32,212,254,720 entries.

| Plane | Packing | Bytes | Bits per entry |
|---|---|---:|---:|
| Trit stream | 5 base-three digits per byte, low digit first | 6,442,451,040 | 1.600000024 |
| Scale | 1 FP16 value per 256 entries | 251,658,240 | 0.0625 |
| Ratio | 2 bits per group of four entries | 2,013,265,920 | 0.5 |
| Total payload | All three planes | 8,707,375,200 | 2.162500024 |

The eight shard files total 8,707,544,480 bytes including shape records and headers. The [aligned bank](PUPS-NATIVE.md) uses 8,711,045,120 bytes, or 2.16341 bits per entry. It preserves boundary bytes and every plane. Shared layers, vocabulary, sign vectors, lookup tables, attention state and Engram are separate.

A cold expert carries 196,608 bytes of ratio data in 850,688 bytes. Across all 320 active selections the ratio plane accounts for 62,914,560 logical bytes, or 60 MiB, before reuse. An expert cache hit avoids refetching all three planes. The [Jaguar implementation](../engines/loyal/pups/simd/project.h) selects one of 81 four-trit patterns and four ratio codes in a 5,184-byte FP32 lookup table. This avoids computing the square root and division for each quartet at runtime.

## How a quartet decodes

Let `s` be the stored FP16 scale, `q` the vector of four trits, `k` its nonzero count and `c` its code. The pinned levels in [pack.json](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/pack.json) determine the step `t = clamp(1 + level[c] / sqrt(max(1, k)), 0.125, 2)`. The four coefficients are `s × t × q`. For an all-zero quartet all four codes produce zero. Each scale serves 64 quartets.

| Ratio code | Fraction of quartets | Step for 1 nonzero | 2 | 3 | 4 |
|---:|---:|---:|---:|---:|---:|
| 0 | 23.443% | 0.5213 | 0.6615 | 0.7236 | 0.7606 |
| 1 | 41.118% | 0.8916 | 0.9234 | 0.9374 | 0.9458 |
| 2 | 26.685% | 1.3103 | 1.2194 | 1.1791 | 1.1551 |
| 3 | 8.753% | 1.8389 | 1.5932 | 1.4844 | 1.4195 |

None of these levels needs clipping. Both 512-wide and 2,048-wide sign vectors contain only ±1. The 125,829,120 scales are finite and positive, ranging from 0.006226 to 0.306152. The first, median and 99th percentiles are 0.02237, 0.03006 and 0.04007.

### What the zeros can save

Negative, zero and positive digits occur in 33.5932%, 32.8125% and 33.5943% of entries. **Every audited 256-entry block has 84 zeros and 172 nonzeros.** This does not imply a third of SIMD work can disappear. Only 88,900,413 of 8,053,063,680 quartets (1.104%) are entirely zero. Each of those uses code 1. All 320 other possible nonzero pattern and step combinations occur. Preserving the physical trits, scale bits and ratio bytes makes the current lookup table a practical fit.

Measured zero-order entropies are 1.58487 bits per trit, 1.83398 bits per ratio code and 9.39016 bits per FP16 scale. The joint four-trit pattern and ratio code has entropy 8.14878 bits. Treating successive joint symbols and scale values independently gives an idealized 2.07387 bits per entry, about 4.1% below the present payload. This is a statistical reference, without random-access metadata, coding overhead, inter-symbol dependencies or decode cost. The audit applies no additional compression.

### Can the four trits predict the ratio?

The ratio still has 1.80935 bits of entropy given the four trits, a reduction of just 0.02463 bits per quartet. Code 1 is the most common code for every pattern. Predicting the modal code separately per pattern recovers only 41.1185% of codes, the same as always selecting code 1. This test considers the pattern alone, leaving aside scale values, nearby quartets, layers and activation statistics.

Even allowing a freely chosen real step for each of the 81 patterns, while preserving the original scales, would leave **5.1123%** relative squared weight error. The receipt gives the necessary sums. For each pattern, let `m[c]` be the sum of squared scales for ratio code `c` from `joint_ratio_quartet_sum_scale_squared`. The least-squares step is the mean of the four steps weighted by `m[c]`. The error energy for this pattern is `k × Σ m[c] (t[c] − mean)²`. Add across patterns and divide by the published energy. This is a separate calculation from fitting one scale per block below.

## What the two-bit steps contribute

| Weights | Unit-step squared error / published energy | Relative Frobenius distance | Lowest error fraction with one free scale per 256 fixed trits |
|---|---:|---:|---:|
| Gate and up | 5.1187% | 22.6245% | 5.1090% |
| Down | 5.1199% | 22.6273% | 5.1103% |
| All routed experts | **5.1191%** | **22.6254%** | **5.1095%** |

For unit steps the overall cosine similarity is 0.97407. Layer-level squared error fractions range from 5.1120% at layer 39 to 5.1224% at layer 33. Even the best single scale reduces the overall error fraction by only about 0.010 percentage point. Replacing the variable steps would change most quartets. The amount of error a particular prompt would encounter depends on routing and activations.

## What the error means

For each quartet the squared magnitude of the published coefficients is `s² k t²`. Replacing the step with one would create squared distance `s² k (t − 1)²`. The audit sums those quantities in FP64 with the donor's FP32 steps and the exact FP16 scale values. The relative Frobenius distance is the square root of the ratio of summed squared distance to summed squared magnitude.

Even if a single real scale could be chosen optimally for each fixed 256-trit block, one scalar cannot generally express all of its steps. The squared magnitude captured by the best scalar projection is `s² (Σ k t)² / Σ k`, summed over the block's 64 quartets, or zero when the entire block is zero. Subtract this from the block energy to obtain a lower bound on squared error for fixed digits and a single scale. No fitted scale or alternative weight is stored.

The original decoder multiplies each row by the stored signs before the Hadamard transform. The [CPU implementation](../references/loyal_kernel/routed.py) moves the transpose to the activation side, so signs follow the transform there. The audit checks both sign vectors and verifies the integer Hadamard Gram matrix equals `512 I`. Under exact normalized rotation the two error ratios are unchanged. The FP32 normalization coefficient introduces the same constant norm factor on both sides. The audit excludes rounding of individual products, accumulation and final BF16 export. It compares with the published Loyal checkpoint, without assuming the pre-quantization Qwen weights are identical.

## Reproduce

On compute in an isolated runtime, run from the source checkout with an existing verified donor directory and a fresh output filename.

```sh
runtime-test -- env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B -m references.loyal_codebook "$DONOR" "$OUT/stats.json"
```

The [receipt](../qualification/evidence/2026-12-21/loyal/codebook/stats.json) includes a combined histogram for all 324 stored (code, quartet) pairs and their sums of squared scales. The per-layer array follows zero-based layer order. The `used_by_code` tables index nonzero count by row, from zero to four, and code by column. Scale quantiles use the lower observed value. All statistics weight stored entries equally, regardless of how often the router selects an expert.
