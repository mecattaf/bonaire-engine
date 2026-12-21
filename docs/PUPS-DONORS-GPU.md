# Pack of Pups GPU results and donor kernels

**The largest measured opportunity is reusing dense weights across prompt positions.** At eight positions, one 8,192 × 2,048 projection took 13.77 µs per position on Strix, down from 37.13 µs. A second probe shared a key across eight query heads and cut the sparse score kernel from 23.04 to 10.13 µs at 16K. These are isolated HIP results. Both probes leave the published weight bytes untouched. Neither is in the pinned single-position Bonaire packages.

## Full graph first

The [graph and reproduction instructions](../kernels/loyal-graph/README.md) cover one GPU-driven 40-layer text path on Strix. The CPU resolves Engram pages, stages experts and selects sparse positions. The GPU computes the route internally. Each comparison passes the same input IDs to the packed CPU oracle and the GPU, with independent state, activations and routing. All 248,320 logits are compared at each position. The coding case includes four further GPU-selected tokens.

| Trial | Positions | Ordered expert IDs that differ | Changed layer route sets | Top one matches | Ordered top five matches | Worst logit relative L2 |
|---|---:|---:|---:|---:|---:|---:|
| [Coding, dense attention](../kernels/loyal-graph-state/lab/receipt.json) | 58 | 0 / 18,560 | 0 / 2,320 | 58 | 58 | 0.0000605 |
| [Coding, indexed attention](../kernels/loyal-graph-state/lab/indexed.json) | 58 | 2 / 18,560 | 0 / 2,320 | 58 | 58 | 0.0000619 |
| [Independent review, indexed](../kernels/loyal-graph-state/lab/review.json) | 164 | 63 / 52,480 | 6 / 6,560 | 164 | 162 | 0.0652 |

The indexed coding difference is one reorder at position 32, layer 39. In review, position 16 changes route sets at layers 27, 31, 33, 34 and 39. Position 24 changes one set at layer 35. These are zero-based. Both prompts fit inside the selection budget, so neither omitted history. The two attention reductions accumulate values in different orders. Preserving weights does not guarantee bitwise equivalence or stable rankings. Investigate the first differing layer's margin around eighth place before changing numerical policy.

A [separate synthetic recall trial](../kernels/loyal-graph-state/lab/recall16378.json) used 16,378 prompt tokens and six free greedy tokens. It returned the six correct digits from an early key with the query starting at position 16,349. That run exercised 23,101,482 GPU launches and 143,330 sparse selections. The repetitive filler made the slot cache unusually effective, with only 8,125 verified expert slot reads. Compare 6,065 reads for just 164 review positions. Never extrapolate this recall workload to coding throughput.

## Source survey, 21 December 2026

The [fork census](GARLIC-UPDATE.md) covers the wider network. These are the kernel and scheduling leads rechecked against branch tips for this graph. They are implementation references. No new donor runtime is required.

| Donor and license | Useful mechanism | Decision |
|---|---|---|
| Garlic 1.23, GPL-3.0, [prompt rows](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/prefill.h#L1-L21), [long attention](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/attn_long.h#L1-L21) | Reuse matrix decoding across prompt rows and cache data across query heads. | Both ideas tested below. Retain U8 × FP16, native BF16, FP32 inputs, FP16 KV and the exact selected positions. The [masked-difference study](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/shaders/tern_msad.cl#L1-L17) uses a different ternary format and activation precision. |
| [DarkGarlic branch](https://github.com/bemor187/garlic-llm/tree/264360a2b2a7d708544cdabef8a9bf61ebdcb1ca), [latest sync](https://github.com/bemor187/garlic-llm/tree/b604e185c25e0851021f405a3e138153cbb2ae08), GPL-3.0 | Compared Git blob IDs for files under shaders/, chat/engine* and chat/api_run.inc. | All 43 files in that sync match the Garlic pin above. No second set of GPU optimizations to port. |
| Vampyre, GPL-3.0, [Bullsai7](https://github.com/Bullsai7/vampyre/blob/6960e37fc64207ba3e2786a16bc6a2e8c4910364/chat/engine.c#L1734-L1748), [shahrooz1397](https://github.com/shahrooz1397/vampyre/blob/a05a3d7b9c9d969866f4decbfe416ff4e7f9426b/shaders/q27.cl#L1-L29) | Split host wall time from GPU time per submission. Both trees change q27.cl and tern.h relative to current Garlic. | Adopt separate measurements. Neither tree's [Bonsai transform and ternary table](https://github.com/Bullsai7/vampyre/blob/6960e37fc64207ba3e2786a16bc6a2e8c4910364/shaders/tern.h#L1-L14) preserves the Pups H512 post-sign and per-quartet levels. |
| [Fanom Maple](https://github.com/Fanom2813/garlic-llm/blob/0dbdb782c57c2e686d8e2320cbd1dc78231a48ee/shaders/maple.cl#L40-L58), GPL-3.0 | One wave per expert output row and slot-relative addressing. | The [Pups kernels](../kernels/loyal/pups.cl) retain that work split with one wave per group. Original trit phases, ratios and scales replace any assumption of TQ1_0 packing. |
| balrog4arc, Apache-2.0, [H512](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/kernels_fold.hpp#L1-L20), [indexed attention](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/kernels_qwen4.hpp#L106-L149), [Engram](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/ngram.hpp#L29-L45) | Confirms post-transform signs, four-token group means, ordered selection and a bounded queue of lookup reads that drains on failure. | Pups already uses the sign order and [stable selector](PUPS-INDEX.md). Time overlapping lookups with layer zero on actual storage. The [Arc result](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/results-pups-a770m.txt#L1-L12) uses converted weights, INT8 cache and resident experts in 13.70 GiB. |
| Ironbark, [MIT or Apache-2.0](https://github.com/russellwmy/ironbark/blob/22f7c016498e857ad7692f9fa008f2fb9ccaeb0b/Cargo.toml#L19), [expert streaming](https://github.com/russellwmy/ironbark/blob/22f7c016498e857ad7692f9fa008f2fb9ccaeb0b/crates/ironbark-engine/src/prefill.rs#L261-L324) | Group prompt pairs by expert, stage distinct records up to capacity, then return results in original order. | Use the [bounded native prefill cache](../engines/loyal/cache.c) and retain original token and top-eight order. Its [kernel-selection warning](https://github.com/russellwmy/ironbark/blob/22f7c016498e857ad7692f9fa008f2fb9ccaeb0b/crates/ironbark-engine/src/prefill.rs#L356-L360) matters because batch shape alone can change reduction order. |

## Prompt projections

The [lab kernel](../kernels/loyal-graph/lab/prompt.cl) decodes one quartet and uses it for two, four or eight independent vectors. Every output uses the original reduction tree. The [measurement](../kernels/loyal-graph/lab/prompt.json) used one real donor matrix per shared U8 shape with seeded synthetic activations. All outputs were bit-identical to single-position calls on those inputs.

| Positions per launch | 8,192 × 2,048 per position, µs | 256 × 8,192 per position, µs | Weighted projection estimate per position, ms | Offline Bonaire VGPRs |
|---|---:|---:|---:|---:|
| 1 | 37.13 | 7.16 | 4.98 | 23 |
| 2 | 21.22 | 3.85 | 2.80 | 24 |
| 4 | 20.02 | 7.42 | 2.83 | 47 |
| 8 | 13.77 | 3.78 | 1.77 | 64 |

Weight each shape's median by its matrix count and divide by the number of positions. The nine shapes cover 422 layer matrices totaling 1,802,444,800 bytes of packed codes and scales per pass. The estimate omits cold traffic, the final head, recurrences, grouping, cache updates, routing, unrelated kernels and fences. Width four regresses on the narrow 256-row projection. Width two is the conservative first native test given its one extra VGPR. A real prompt scheduler must run layer by layer and preserve causal updates in position order. This optimization cannot batch future autoregressive tokens.

## Sharing keys in indexed attention

The [second kernel](../kernels/loyal-graph-index/lab/grouped.cl) divides the 16 query heads into sets of two, four or eight within each KV head. It reads a selected key once per set and writes the same 16 × N scores. The [measurements](../kernels/loyal-graph-index/lab/grouped.json) cover seven context sizes with synthetic FP16 keys and legal sorted groups. Scores matched byte for byte.

| Queries per key load | 64 visible, µs | 512 visible, µs | 16,384 visible, 2,048 selected, µs | Offline Bonaire VGPRs |
|---|---:|---:|---:|---:|
| 1 | 2.80 | 5.67 | 23.04 | 9 |
| 2 | 2.79 | 4.36 | 14.02 | 13 |
| 4 | 2.79 | 4.14 | 10.32 | 20 |
| 8 | 2.78 | 4.00 | 10.13 | 21 |

At 16K the eight-head variant requests 2 MiB of logical key values per layer instead of 16 MiB. Cache reuse means physical traffic may differ. The ten score kernels together save an estimated 129 µs on these warm Strix inputs. That leaves the value gather, merge and CPU selector untouched. Recheck short contexts and full-layer timings before selecting a width on Bonaire.

## Reproduction and limits

Both tests use HIP events around 48 consecutive launches, one warmup round and nine measured rounds in shuffled order. The medians include queue gaps. Other work on a shared machine can affect them. The [offline compiler report](../kernels/loyal-graph/lab/pressure.json) records zero scratch and zero forbidden instructions for these sources. The compiler warns that it could not unroll the baseline attention-part loop as requested. Offline resource counts cannot predict console timings.

Use the [Strix setup](../kernels/loyal-graph/README.md#reproduce-on-strix) and retain the same pinned packages. The two probes are isolated from the main lab modules.

```bash
python3 tools/compile/compile_lab.py kernels/loyal-graph/lab/prompt.cl --out "$LAB/loyal-graph/lab"
python3 tools/compile/compile_lab.py kernels/loyal-graph-index/lab/grouped.cl --out "$LAB/loyal-graph-index/lab"
python3 -m references.loyal_gpu.prompt "$SOURCE" "$LAB"
python3 -m references.loyal_gpu.grouped "$LAB"
python3 -m references.loyal_gpu.pressure
python3 -m unittest discover -s tests -p 'test_loyal_graph*.py' -v
```
