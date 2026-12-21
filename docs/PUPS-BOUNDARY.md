# Which Pups experts break magnitude order?

**Four layers account for 4,800 of 4,801 inversions in the sample.** Rounding
the rotated magnitudes to FP16 or BF16 cannot explain all of them. The
two-bit ratio decisions show a much smaller discrepancy, consistent with
numerical sensitivity. Preserve both the released ternary assignments and
the two-bit codes.

## The support of the ternary weights

We repeated [the original assignment probe](../references/loyal_pair/assignments.py)
on its 399,360 held-out expert blocks. Each block contains 256 weights. The
published trits select exactly 172. In the rotated original Qwen BF16
weights, call the smallest magnitude selected by Loyal *L* and the largest
magnitude it dropped *H*. In FP64, 394,459 blocks had *L > H* (98.773%),
100 had a tie, and 4,801 had *L < H*. The [earlier count](../qualification/evidence/2026-12-21/loyal/pair/assignments.json)
of 98.798% includes ties.

| Zero-based layer | Blocks | Inversions | Rate | Ordered after excluding the two extrema |
|---|---:|---:|---:|---:|
| 9 | 10,240 | 909 | 8.88% | 905 |
| 19 | 10,240 | 1,087 | 10.62% | 1,079 |
| 29 | 10,240 | 1,239 | 12.10% | 1,234 |
| 39 | 10,240 | 1,565 | 15.28% | 1,540 |
| Other sampled layers | 358,400 | 1 in layer 32 | 0.00028% | 1 |

We noticed the ten-layer spacing after inspecting the data. The
[configuration](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/config.json)
uses linear attention in 9 and 29 and full attention in 19 and 39.
Attention type alone does not distinguish these layers. Both expert
projections have inversions, 969 in down and 3,832 in combined gate/up.

In 4,759 cases (99.1%) the inversion reduces to a single pair. The median
gap *(H − L) / L* is 0.213%, the 99th percentile is 1.54% and the largest
gap is 3.66%. The smaller retained value appears first in 2,422 cases.
Only 49 pairs share a quartet.

### Could rounding create a tie?

* Using FP32 for the nine butterfly stages and final normalization leaves
  the inversion status unchanged for every block. One exact tie becomes
  strictly ordered.
* Rounding the two FP64 extrema directly to FP16 places them in the same
  bin in only 443 inversions. Casting to FP32 and then BF16 with ties to
  even gives 2,532. Even granting arbitrary tie breaking, 2,269 inversions
  remain unexplained by that BF16 rule. A common bin is a necessary
  condition for a tie explanation, insufficient to identify the encoder.

This rules out simple rounding of the final scores as a complete account.
The result is compatible with a different ranking objective, changes to
the input weights, or a layer-specific processing step. It cannot
distinguish those causes or establish a training schedule.

## Two-bit decisions are a separate question

We held the published support and FP16 scales fixed, repeated the inferred
quartet rule in both precisions and measured distance to the nearest
decision cutoff in normalized score units.

| Calculation | Disagreements in 25,559,040 quartets | More than 0.00001 from cutoff |
|---|---:|---:|
| FP64 | 16 | 0 |
| FP32 | 17 | 0 |

All 16 FP64 discrepancies occurred in ordered blocks. The greatest
cutoff distance was 3.11 × 10⁻⁷. FP32 resolved two and introduced three.
These observations are consistent with differences in accumulation or
threshold arithmetic. They do not identify a bit-exact encoder.

## Reproduction on compute

The [reader](../references/loyal_pair/boundary.py) verifies the Loyal
manifest, Qwen index and prior shard receipts, requires read-only original
shards and uses bounded `slice_bf16` reads. For each of two projections in
layers 1–39 it visits four shard quarters with experts 0, 21, 42 and 63
within each, using one 64-row window per expert. The diagnostic uses
previously inspected windows and makes no out-of-sample claim. It runs
without changing weights, generating text or contacting a console.

Set `ORIGINAL` to the verified Qwen folder, `PUPS` to the original Loyal
release, `RECEIPTS` to the folder of per-shard comparison results and
`OUT` to a fresh directory. From the checkout on Strix, run

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
~/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_boundary.py -v
~/.local/bin/runtime-test -- python3 -B -m references.loyal_pair.boundary \
  "$ORIGINAL" "$PUPS" "$RECEIPTS" "$OUT/summary.json"
```

[The saved Strix results](../qualification/evidence/2026-12-21/loyal/boundary/summary.json)
include both source revisions, NumPy version, full layer counts, projection
counts and quantiles. The four synthetic tests cover ties, inverted pairs,
cutoffs and projection arithmetic.
