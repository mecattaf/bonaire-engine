# Reconstructing the Pack of Pups Engram decisions

**A four-update rule reproduces all 160,003,584 stored scales and 20,480,458,752 logical ternary digits from the original Qwen BF16 table.** This includes the values in padding rows. The comparison reads both checkpoints and writes statistics. It establishes a sufficient numerical procedure for this pair of releases. It cannot identify unpublished training steps, the authors' actual code or the complete expert encoder.

The [LoyalAI v2 public decoder](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py) defines how to interpret the packed bytes. We worked in the other direction, using [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) as a candidate input. The original model already contains this table, its addressing parameters and the learned reader. See [the file inventory](PUPS-QUANTIZATION.md) for what the size claims include.

## The row test

Take one 128-entry row from the original BF16 file. Convert its magnitudes to FP32. For these inputs the following scalar calculation suffices.

1. Initialize the step to 1.5 times the mean of all 128 magnitudes.
2. Keep the magnitudes strictly above half the step. Replace the step with their mean. Repeat this update four times in total, using FP32 arithmetic with sums in column order. All measured groups were nonempty.
3. Round the step to IEEE binary16 and promote that rounded value to FP32 for the final comparison.
4. Predict zero at or below half the rounded step. Otherwise predict the original sign. Compare the predicted scale and every digit directly to the release. A scale match is exact because all observed scales are finite and positive.

The [native checker](../references/loyal_pair/hypothesis.c) computes the step without reading the published scale into any update. It counts exact rows only if both that scale and all 128 assignments agree. Each byte holds five base-three digits, low digit first. The comparison excludes the unused digit in the last byte of each packed shard. It does not claim to reconstruct incidental file padding, serialization, or unrelated tensor data.

### Controls and held-out rows

The developer sample comprised the first 8,192 rows of lookup shard zero. We explored mean-absolute and RMS starts, multiple multipliers, update counts and intermediate FP16 rounding. We froze the 1.5 / four-update rule before testing the other 127 shards. Earlier descriptive statistics on the table and a larger window within shard zero informed the investigation. This is a retrospective reconstruction, with a split by shard within one model.

| Number of updates | Exact scale matches on 158,753,556 rows outside shard zero |
|---|---:|
| 0 | 1,225,904 |
| 1 | 52,559,128 |
| 2 | 106,675,094 |
| 3 | 139,071,378 |
| **4** | **158,753,556** |
| 5 | 152,075,986 |

The [full receipt](../qualification/evidence/2026-12-21/loyal/pair/hypothesis.json) includes the totals and all 128 per-shard checks. Using the last FP32 step for the final decision before rounding disagrees on **2,033,363 coordinates**. There are **3,780,832 exact half-step ties** at the rounded scales. Every one maps to zero. A fifth iteration changes 6,730,259 scales across the entire table, including 6,677,570 outside shard zero. Intuitively, the zero/nonzero decision updates the step and the new step changes which entries survive. Stopping and rounding are part of the observed representation.

With the [separate FP64 calculation on stratified windows](../references/loyal_pair/assignments.py), sorted magnitudes give an optimistic bound. For fixed count k the best equal-magnitude approximation keeps the k largest magnitudes with the original signs. Their mean minimizes squared error. The energy captured is their squared sum divided by k. Maximizing over k gives the minimum possible row error under this model. Across 262,144 rows in four windows per shard (including the first 512 rows of discovery shard zero), 79.28% had an optimal count within numerical tolerance and 94.76% used the nearest FP16 scale to the mean of the final surviving entries. Aggregate squared error was just **0.01515% above** the free-scale optimum. The fitted bound excludes BF16 output rounding. This helps explain why running another iteration or changing a codec is a poor first lever for the engine.

## How much changed in the whole checkpoint?

The [complete tensor comparison](../qualification/evidence/2026-12-21/loyal/pair/all.json) verifies all 33 original weight files by [SHA-256](../references/loyal_pair/shards.json), the pinned Qwen index and all 149 Loyal source files. It compares all 1,102 shared tensor names, including **55,518,065,792 floating-point entries** and 35 identical integer addressing constants. The Qwen vision and multi-token prediction tensors have no counterparts in this Loyal release.

| Family | Entries | Cosine | Relative L2 difference |
|---|---:|---:|---:|
| Engram | 20,480,458,752 | 0.901659 | 43.2449% |
| Routed experts in model coordinates | 32,212,254,720 | 0.922617 | 38.6028% |
| Shared matrices stored in U8 | 2,796,027,904 | 0.999857 | 1.6933% |
| Other retained BF16 tensors | 29,324,416 | 0.999996 | 0.2717% |

Each row pools dot products and squared norms across that entire family. Relative L2 divides the difference norm by the original norm. These are geometric measurements. Accuracy, retention of knowledge and the share attributable to quantization require separate evidence. Even the retained BF16 family differs. [Twenty-two attention outputs](PUPS-REVISION.md) have a distinct pattern consistent with the number in the factuality announcement. The older public manifest already points to the same bytes, so it cannot isolate that edit.

The original lookup has no zeros. The reconstruction has 9,337,168,943 zeros and no opposite nonzero signs. Mean per-row cosine is 0.901587. Every row reaches 0.80 and 92,280,039 reach 0.90. A row is a learned vector indexed by token combinations. These numbers do not give a capacity in facts.

For experts the [native comparison](../references/loyal_pair/compare.c) reconstructs the signed 512-wide Walsh–Hadamard transform in FP32, then rounds to BF16. Its summation order differs from dense matrix multiplication near rounding boundaries. The byte-exact Engram conclusion uses a separate integer-code and scale check. No exact dense GEMM claim is needed for it.

## A weaker result for routed experts

The [complete packed audit](PUPS-CODEBOOK.md) found 84 zeros in every block of 256. The [stratified comparison](../qualification/evidence/2026-12-21/loyal/pair/assignments.json) samples 16 windows of 64 rows per tensor in all 40 layers. In original-to-code coordinates, apply normalized 512-point transforms to the original BF16 values and multiply by the published signs. The analysis below conditions on the **published support and FP16 block scale**, so it cannot regenerate the expert planes from Qwen alone.

In a discovery sample from the first layer, the transition points grouped by nonzero count. Let μ be the mean absolute transformed value over the 172 retained coordinates of a block. Let a be the corresponding mean over the retained coordinates of the quartet and s the published block scale. Test how many of the three cutoffs are below `1.02 × (a − μ) / s`. Use code 1 for an empty quartet.

| Retained in quartet | First cutoff | Second | Third |
|---:|---:|---:|---:|
| 1 | −0.375 | 0.075 | 0.675 |
| 2 | −0.225 | 0.075 | 0.525 |
| 3 or 4 | −0.225 | 0.075 | 0.375 |

Excluding the entire first layer leaves 399,360 sampled blocks and 25,559,040 quartets. The rule disagrees with **16** codes, all within 0.00001 of a boundary. Simply choosing the nearest published decoding level at the stored scale matches 86.44% of nonempty quartets within numerical tolerance. All sampled nonzero signs agree. Only 98.80% of these blocks have every retained magnitude at least as large as every omitted one under this FP64 transformation. Treat strict top-172 as approximate. The mean ratio s / μ is 1.02513 with standard deviation 0.01166. The original scale selection, tie decisions and any calibration remain unresolved. Keep the real weights, signs, ratio bits and scales.

## Consequences for runtime and memory

* [The fixed-input gate probe](PUPS-LEXICAL.md) isolates the table in four short sequences. Its larger relative difference shrinks after addition to the much larger residual stream.
* [The downstream test](PUPS-PROPAGATION.md) measures all 40 blocks and actual FP16 KV under the two lookup activations. Small output changes can coexist with different internal state. Key snapshots by exact model and prompt identity.
* [Row placement](PUPS-WIDTH.md) and [lossless compression](PUPS-PACKSIZE.md) address the storage question separately. Storage savings, read amplification, decode cost and output quality need different controls.
* [Exact restart](PUPS-SNAPSHOT.md) demonstrably cuts repeated work on the original packed model. No further quantization is used.

## Reproduce

On compute, stage only the two pinned input sets, including the original safetensors index and read-only shards. Set `QWEN`, `SOURCE`, and an empty private `OUT` to absolute paths. Use the same immutable originals across the three commands. The comparison uses resumable, per-file receipts. Use new scratch whenever any inputs, compiler or source change. Downstream probes rely on the prior verified run. The numerical tests use GCC 16.2, Python 3.14 and NumPy on Strix. No donor Python code is required.

```sh
runtime-test -- gcc -std=gnu11 -O3 -march=native -ffp-contract=off -fopenmp -fno-math-errno -fno-strict-aliasing -Wall -Wextra -Werror -fPIC -shared references/loyal_pair/compare.c -lm -o "$OUT/compare.so"
runtime-test -- gcc -O3 -march=native -ffp-contract=off -fopenmp -fPIC -shared -std=c11 -Wall -Wextra -Werror references/loyal_pair/hypothesis.c -o "$OUT/hypothesis.so" -lm
runtime-test -- env OMP_NUM_THREADS=5 python3 -m references.loyal_pair.compare "$QWEN" "$SOURCE" "$OUT/compare.so" "$OUT/results" --final "$OUT/all.json"
runtime-test -- env OMP_NUM_THREADS=3 python3 -m references.loyal_pair.hypothesis "$QWEN" "$SOURCE" "$OUT/hypothesis.so" "$OUT/steps" "$OUT/hypothesis.json"
runtime-test -- python3 -m references.loyal_pair.assignments "$QWEN" "$SOURCE" "$OUT/results" "$OUT/assignments.json"
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_pair.py
```

All three programs write metrics only. Keep original data, binaries and temporary outputs outside version control. The measurements have no PS4 execution or training component.
