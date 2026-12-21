# Which Pack of Pups projections stand out?

**Exactly 22 of the 40 attention output matrices separate from the rest** when comparing Qwen4 BF16 to the published Loyal v2 reconstruction. This is a candidate list for the publisher's reported factuality edit. The comparison measures all changes since Qwen. It cannot isolate the effect of the edit or verify that the edit improved any answer.

## Candidate layers

Layer numbers start at zero. Each matrix has 8,388,608 values and uses Loyal's shared unsigned-byte format with an FP16 scale per 128 entries.

| Name after `model.language_model.layers.{i}.` | Layers with higher differences | Count |
|---|---|---:|
| `linear_attn.out_proj.weight` | 16, 17, 18, 20, 21, 22, 24, 25, 26, 28, 29, 30, 32, 33, 34, 36, 37, 38 | 18 |
| `self_attn.o_proj.weight` | 23, 27, 31, 35 | 4 |

The other outputs are layers 0 through 15, 19 and 39. The largest relative distance is 14.3923% at layer 27. The smallest in the candidate set is 1.4405% at layer 36. These cover the output projection in each attention layer. The split does not establish a general threshold for input projections, separate recurrent controls or non-attention weights.

## How the groups separate

I inspected the [matched Qwen and Loyal comparison](../qualification/evidence/2026-12-21/loyal/pair/all.json). The original tensors for all 40 attention outputs are in [Qwen shards 31, 32 and 33](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json). The [comparison code](../references/loyal_pair/compare.c) uses the [Loyal decoder formula](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py#L107-L118) and rounds the reconstructed values to BF16. These matrices use neither expert steps nor a Hadamard transform.

For each matrix, count entries where the Qwen and reconstructed Loyal values have strictly opposite signs. Zeros on either side are excluded. Sorting by this count, the largest multiplicative gap between consecutive positive counts goes from **9 to 15,021**, a factor of 1,669. Splitting there gives 18 and 22 matrices without requiring a target count. Relative distance and exact numeric matches separate the same two groups. These statistics share inputs and are descriptive checks.

| Metric | Other 18 outputs | 22 candidate outputs |
|---|---:|---:|
| Entries | 150,994,944 | 184,549,376 |
| Opposite signs, total | 17 | 3,487,519 |
| Opposite signs per matrix | 0–9 | 15,021–401,387 |
| Numerically equal entries per matrix | 16.066–19.187% | 1.783–13.266% |
| Relative L2 range | 0.7813–0.9818% | 1.4405–14.3923% |
| Median relative L2 | 0.8312% | 6.3384% |
| Pooled relative L2 | 0.8550% | 7.2830% |

Relative L2 divides the Euclidean norm of the flattened difference by the norm of the original Qwen matrix. Pooled relative L2 uses sums of squared errors and sums of original energies over the entire group. The higher group contributes **99.053%** of total squared difference across these forty output matrices.

Rounding an original coefficient directly to the nearest point of a zero-centered grid with a positive scale can turn it into zero. It cannot turn a positive value into a negative one or the reverse. The large sign changes therefore need an explanation beyond this simple rounding model. Training, edits and quantizer compensation can all change signs. The statistics do not identify which happened.

## Why this remains an inference

The [earlier visible model card](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/8eebc94097fdae7e118df13ae9187e68de80773d/README.md) and [current card](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/README.md) both describe the updated model. Both the [earlier manifest](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/8eebc94097fdae7e118df13ae9187e68de80773d/SHA256SUMS) and [current manifest](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/SHA256SUMS) have SHA-256 `ba793eeceadd148d380ef3508f729cffa56b3bbf9aac36b3d57ad579f739123e`. Both versions of `pack.json` hash to `048334d6b7a723d9db3a65e4144795882855d3b39f3005f2f40fb781df437520`. The two visible commits do not provide the two distinct checkpoints needed for attribution.

Conclusive identification requires a pinned pre-edit tensor comparison or a publisher list of affected keys. The earlier benchmark scores cannot quantify this update. No earlier model was downloaded and no weights were edited. See the [quantization notes](PUPS-QUANTIZATION.md) for the scope of the Qwen comparison.

## Reproduce from the receipt

Save this as `outputs.py` and run `python3 -B outputs.py qualification/evidence/2026-12-21/loyal/pair/all.json` from the checkout. The script reads summary metadata only.

```python
import json, math, sys
from pathlib import Path
from statistics import median

d = json.loads(Path(sys.argv[1]).read_text())
rows = []
for i in range(40):
    key = "self_attn.o_proj" if i % 4 == 3 else "linear_attn.out_proj"
    a = d["detail"][f"model.language_model.layers.{i}.{key}.weight"]
    assert a["group"] == "u8" and a["entries"] == 8388608
    rows.append((a["sign_flips"], i, a["relative_l2"], a["sse"], a["original_energy"]))

rows.sort()
ratio, cut = max((b[0]/a[0], j) for j, (a, b) in
                 enumerate(zip(rows, rows[1:]), 1) if a[0])
print("largest multiplicative gap between positive counts", ratio)
for group in [rows[:cut], rows[cut:]]:
    flips, layers, distances, sse, energy = zip(*group)
    print(sorted(layers), min(flips), max(flips), sum(flips))
    print("relative L2", min(distances), median(distances), max(distances))
    print("pooled", math.sqrt(sum(sse) / sum(energy)))
print("higher group's share of SSE", sum(r[3] for r in rows[cut:]) / sum(r[3] for r in rows))
```
