# How concentrated are the differences between Qwen4 and Pups?

In the [22 attention outputs that stood out](PUPS-REVISION.md), a best rank-8 approximation per matrix accounts for **46.04%** of their pooled squared weight difference. In the other 18 it accounts for **4.51%**. The first group has more of its change concentrated into a few directions. A single direction per matrix would leave over four fifths of even that group's difference unexplained.

| Rank per projection | Higher sign-change group, 22 | Lower group, 18 | FP32 factors for the 22 |
|---:|---:|---:|---:|
| 1 | 18.25% | 0.85% | 528 KiB |
| 2 | 24.37% | 1.54% | 1,056 KiB |
| 4 | 33.31% | 2.66% | 2.0625 MiB |
| 8 | 46.04% | 4.51% | 4.125 MiB |
| 16 | 62.91% | 7.36% | 8.25 MiB |
| 32 | 81.33% | 11.78% | 16.5 MiB |
| 64 | 92.91% | 18.32% | 33 MiB |

These percentages measure a mathematical approximation to an existing difference. They provide no task-accuracy estimate. They also give no evidence that the publisher used LoRA. The [release card](https://huggingface.co/LoyalAI/Pack-of-Pups) reports a factuality change to 22 attention projections. Both visible revisions in the earlier investigation have identical weight manifests. Our difference includes **everything** between the Qwen4 parent and the released Pups reconstruction, including compression. We cannot separate a factuality edit from other effects.

## Reproduction and interpretation

[The Strix calculation](../references/loyal_pair/spectrum.py) checks the released Pups manifest and Qwen index and the three original shards touched. For each of 40 output matrices, reconstruct Loyal through its unsigned-byte path and BF16 rounding. Form the FP64 difference D from the original BF16 values. Check the opposite-sign count and the total squared difference against the [paired comparison](../qualification/evidence/2026-12-21/loyal/pair/all.json). Use that study's largest multiplicative gap in positive sign-change counts to split layers. This grouping was already known. It is an exploratory comparison.

For each matrix, the sum of the top r eigenvalues of D Dᵀ is the squared Frobenius energy captured by the best rank-r approximation. Divide the sum across the group by the sum of all squared differences in the group. Larger changes carry proportionately more weight. At rank 8 the higher group ranges from 25.21% at layer 36 to 62.80% at layer 23. See the [complete receipt](../qualification/evidence/2026-12-21/loyal/pair/spectrum.json). No singular vectors, factor files or altered checkpoints were produced.

```sh
runtime-test -- env OPENBLAS_NUM_THREADS=4 python3 -B -m references.loyal_pair.spectrum \
  "$QWEN" "$PUPS" spectrum.json
```

All 40 matrices are 2,048 by 4,096. A [low-rank residual](https://arxiv.org/abs/2106.09685) costs r × 6,144 scalars per projection. The table charges four bytes per scalar and excludes runtime scratch and training memory. The [roster comparison](PUPS-ROSTER.md) also prices FP16. No existing codec is changed.

My first experiment would still be the [final mixer](PUPS-ADAPTERS.md). A rank-8 mixer and a rank-1 residual on all 22 outputs each cost 135,168 FP32 parameters. The mixer can use features collected once. Changing attention outputs requires running downstream blocks on the changed states and can change which experts execute. If testing internal adaptation later, compare equal parameter budgets, include a control set of layers selected without using the sign split, and score independent tasks. Copying a low-rank approximation of the parent difference back into Pups could reverse useful adaptations.
