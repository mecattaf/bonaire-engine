# Which lookup differences reach the residual stream?

**The projected value carried most of the measured change.** Across four short prompts, substituting Loyal's lexical vectors for Qwen's at identical addresses changed the full Engram addition by 33.28% relative L2. Changing only the projected values produced 32.99%, while changing only the gates produced 6.14%. These results support preserving the exact lookup values and scales when optimizing storage. They quantify one internal computation on Strix.

## One variable changes

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8) and [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) both supply a learned table. We held the [Loyal lexical addresses](PUPS-DIALECT.md) fixed. For each of 216 positions, the experiment selected sixteen rows of 128 features from each table.

1. Process each of four independent prompts through Loyal's first block once, retaining its four residual streams at each position. All prompts are 54 tokens without a chat wrapper. Two are Python and two are English. One example of each repeats a pattern.
2. Build the reference arm with the original BF16 lexical rows. Use Loyal's fixed incoming residual, projection matrices, normalization and convolution. Only the table comes from Qwen. The other arm uses Loyal's published trit and scale reconstruction rounded to BF16. Compute the [Engram branch](PUPS-GATES.md) in FP32 in both cases.
3. At each stage compare outputs at corresponding positions. Check both computed Engram additions against the [local PLE reference](../references/loyal_trace.py), and check that both use the same unchanged input. Stop after adding the result to the four incoming streams.

The [receipt](../qualification/evidence/2026-12-21/loyal/lexical/study.json) contains all four texts, token IDs, hashes of the requested row IDs and per-stage statistics. The prompts here are independent of the two inputs in the [full forward comparison](PUPS-FORWARD.md). Model edits as well as compression can affect learned parameters. This experiment cannot identify how a difference arose or predict later routing, attention KV, output quality or console speed.

## Measurements

| Pooled stage | Relative L2 | Cosine | Median token L2 ratio |
|---|---:|---:|---:|
| Retrieved features | 43.18% | 0.90195 | 43.17% |
| Normalized lexical keys | 12.50% | 0.99216 | 11.93% |
| Shared projected value | 36.48% | 0.93311 | 39.87% |
| Four gate coefficients | 7.34% | 0.99770 | 5.63% |
| Direct gated values | 40.14% | 0.91602 | 39.98% |
| Convolution output | 17.72% | 0.98420 | 17.96% |
| Complete Engram addition | 33.28% | 0.94304 | 26.95% |
| Full stream after addition | 7.20% | 0.99741 | 5.03% |

Relative L2 means `||Loyal rows arm − Qwen rows arm||₂ / ||Qwen rows arm||₂` at that stage. Each pooled number concatenates all positions and includes repetitions. This weights high-energy outputs more heavily. The receipt also gives the median and maximum of individual token ratios. Cosine measures direction. A high cosine can coexist with a change in magnitude.

The absolute difference across 864 gate coefficients averaged 0.00143 and peaked at 0.02168. No gate crossed 0.5. This is a descriptive midpoint only. The model uses a continuous sigmoid. The largest observed single-token relative change after residual addition was 16.31%.

| Independent prompt | Distinct rows / 864 requests | Lookup relative L2 | Complete addition | After addition |
|---|---:|---:|---:|---:|
| Python arithmetic functions | 504 | 43.06% | 33.04% | 8.72% |
| Python list construction and sorting | 824 | 43.19% | 33.17% | 7.76% |
| English refrain | 416 | 43.33% | 33.42% | 6.61% |
| English narrative | 856 | 43.17% | 33.47% | 6.39% |

The code examples showed a larger relative shift after addition, despite a slightly smaller shift in the Engram addition itself. Each percentage has its own denominator. Two prompts per category cannot establish a systematic code effect or a coding benchmark result.

## Separate the gate and value pathways

Each of the four normalized lexical keys controls a gate through its interaction with a fixed contextual query. The shared projected value supplies the vector that each gate scales. Two extra passes mix the arms to isolate each pathway. Both replay the full sequence from an empty convolution history. They keep the same reference for the denominator.

| Source of gates | Source of values | Change in complete addition | Cosine |
|---|---|---:|---:|
| Loyal rows | Qwen rows | 6.14% | 0.99821 |
| Qwen rows | Loyal rows | 32.99% | 0.94422 |
| Loyal rows | Loyal rows | 33.28% | 0.94304 |

The two effects need not add. The branch multiplies the gate by the value, normalizes the product and applies a nonlinear convolution path. At residual addition, the incoming streams are identical in both arms. The absolute difference survives up to FP32 rounding, even when the much larger residual makes the relative error smaller.

## Reproduce on compute

Use the [pinned Apache-2.0 checkpoints](PUPS-QUANTIZATION.md) and [paired comparison receipts](../references/loyal_pair/compare.py) from a full hash pass over the same read-only files. The [probe](../references/loyal_pair/lexical.py) checks matching original hashes and Loyal revision for files 1–11 and all 128 lookup tensors before opening the original files. It checks the index digest, retained tensor names and file permissions, then checks the original files' identities and timestamps through the run. It relies on the prior full verification of these exact files. Regenerate those receipts if the source changes.

The Loyal side verified 197 selected first-block expert slots. It uses the verified `source`, `bank` and `pages` in the prepared directory, cross-checking each raw lexical vector against authenticated pages. The [Transformers PLE equations](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L824-L899) are Apache-2.0. The run used NumPy 2.5.1, tokenizers 0.22.2, Clang 21.1.8 and one worker. Tests use no weight files.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export BONAIRE_LOYAL_CLANG="$(command -v clang)"
runtime-test -- python3 -B -m references.loyal_pair.lexical "$PUPS" "$QWEN" "$RECEIPTS"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_lexical.py -v
```
