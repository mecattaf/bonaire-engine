# Following a change in Engram through all 40 blocks

**Preserve the exact lexical values.** Switching the lookup source changed at least one selected expert in 70.83% of the Python decisions and 46.16% of the prose decisions. The highest-scoring token still agreed at 102 of 108 positions. The change reached every full-attention layer. The results illustrate how two sequences can make similar next-token predictions while requiring different contextual state.

![Block-by-block changes in residuals and expert selections for the two prompts](../qualification/evidence/2026-12-21/loyal/propagation/layers.svg)

## A controlled, single-variable comparison

Both arms run Pack of Pups v2 from identical unpadded IDs. One takes all published Loyal weights. For the other, the [probe](../references/loyal_pair/propagate.py) computes one replacement **activation in RAM** at the start of block 1. Its sixteen lexical rows per position come from the corresponding original Qwen BF16 table. All projection, gate, convolution and residual operations are Loyal's. The same Loyal expert bank, router, shared tensors, embeddings and output head serve both arms at every layer. The earlier [lexical experiment](PUPS-LEXICAL.md) isolates the direct effect at the injection point.

Each position is teacher-forced. The predicted next token never enters either input. All 54 positions produce scores. Only position 53 predicts a token beyond the prompt. The arithmetic functions and river narrative use the exact [token sequences and row digests](../qualification/evidence/2026-12-21/loyal/lexical/study.json) from that experiment. The Python program differs from the coding fragment in the [two-checkpoint comparison](PUPS-FORWARD.md).

## Output and routing

| Across all 54 positions per prompt | Python arithmetic | English prose |
|---|---:|---:|
| Positions with a different highest-scoring token | 2 | 4 |
| Mean shared IDs in top five | 4.46 | 4.59 |
| Mean output TV | 0.02235 | 0.06249 |
| Median output TV | 0.00149 | 0.05357 |
| Mean output KL, nats | 0.01143 | 0.01903 |
| Final position TV | 0.07867 | 0.13281 |
| Expert sets changed / 2,160 | 1,530 | 997 |
| Ordered expert lists changed / 2,160 | 2,032 | 1,812 |
| Highest-ranked expert changed / 2,160 | 310 | 185 |
| Common selections / 17,280 | 14,879 (86.11%) | 16,098 (93.16%) |

At the last Python newline, the original-rows intervention favored `def` over `#` by 0.0873 logits. The published arm favored `#` over `def` by 0.0903. Both returned the same five IDs in different orders. Both prose runs favored a space followed by `The`. Two continuations cannot establish correctness, task performance or which checkpoint to deploy.

The [summary](../qualification/evidence/2026-12-21/loyal/propagation/summary.json) includes a distribution over position-wise total variation distances and KL divergences. Both use a temperature-one softmax over all 248,320 logits. TV is half the sum of absolute probability differences. KL is in nats with the original-rows intervention as the reference. The [arithmetic](../qualification/evidence/2026-12-21/loyal/propagation/arithmetic.jsonl) and [prose](../qualification/evidence/2026-12-21/loyal/propagation/prose.jsonl) records include the top five logits per arm, each arm's score for the other arm's first choice, and every ordered top-eight expert selection.

The first expert set changes appear in block 1. Across blocks 1–39 the average Python boundary gap was 0.0279 for changed sets and 0.0545 for unchanged sets. In prose the corresponding means were 0.0332 and 0.0747. The averages weight each position and block equally.

A changed set can mean a single replaced expert. Reordering also counts in the stricter order metric. Each layer has 256 candidates of its own. Router TV compares probabilities across all candidates. Selected TV compares the top-eight coefficients renormalized within each selected set, with zero mass on absent experts. The boundary gap uses the published arm's eighth minus ninth router score before softmax. It is descriptive, with no arbitrary small-gap cutoff.

## State and attention

| Point in the graph | Python relative L2 | Prose relative L2 |
|---|---:|---:|
| End of block 0 | 0% | 0% |
| Immediately after Engram | 8.72% | 6.39% |
| End of block 1 | 9.46% | 6.84% |
| End of block 3 | 11.41% | 8.47% |
| End of block 7 | 27.00% | 10.11% |
| End of block 19 | 21.32% | 14.73% |
| End of block 39 | 18.62% | 11.44% |

Each ratio divides the L2 norm of the difference by the norm of the corresponding stream with original BF16 lexical rows. Both norms span all four streams and 54 positions. The difference can grow and shrink across the stack. For each prompt **all 540 position-layer pairs** had changes in both stored attention keys and stored values. In block 39, relative differences in keys and values were 15.62% and 13.12% for Python, 8.45% and 6.79% for prose.

FP32 recurrent and residual computations use private histories. The ten full-attention layers at indices 3, 7, …, 39 retain FP16 keys and values. The probe counts changed stored bit patterns separately for each. A changed position means at least one of its 512 elements differed in that layer. The comparison never replaces a contextual KV entry or a recurrent state with another sequence's state. No long-context index pruning is exercised at 54 tokens.

## Numerical checks and reproduction

* The [input audit](../references/loyal_pair/lexical.py) requires all eleven original lookup-file comparison receipts and 128 named tensors. It checks the original directory before and after the run. The same prior SHA-256 verification, path and immutable files must apply. See [checkpoint identities and licensing](PUPS-QUANTIZATION.md).
* The driver pins the full lexical receipt and its proof and row digests. It recomputes both additions and compares lookup, addition and residual summary values with absolute tolerance `1e-10` for the FP64 statistics. Block 0 router scores and output match bitwise. The states immediately after adding the two lexical activations must match the corresponding freshly computed intervention arms bitwise.
* A third independent execution follows the [ordinary Python equations](../references/loyal_pair/forward.py), including its inline Loyal Engram calculation. The published-row replay must equal this control byte for byte for every post-block residual, router score, ordered selection and vocabulary logit. This checks the intervention mechanism within the CPU reference. No independent framework parity, generation quality or PS4 timing follows.
* Logit digests cover C-order FP32 scores in position, vocabulary order. Router digests cover unsigned bytes in position, layer, rank order. Only summaries, hashes, small ranked outputs and selected IDs are persisted. No weight, KV, residual or other model state files are emitted.

Run from the isolated compute checkout with the same prepared Loyal directories and read-only Qwen source used for the lexical probe, the prior per-shard comparison receipts and a fresh output directory name. Tests use the archived results and NumPy only.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 BONAIRE_LOYAL_THREADS=2
export BONAIRE_LOYAL_CLANG="$(command -v clang)"
runtime-test -- python3 -B -m references.loyal_pair.propagate "$PUPS" "$QWEN" "$RECEIPTS" "$OUTPUT"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_propagate.py -v
```
