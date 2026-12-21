# Which parts of Engram can two sessions share?

**Cache lexical rows by identity. Resume model state only at an exact prefix.** In this [Strix experiment](../qualification/evidence/2026-12-21/loyal/gates/study.json), two passages ended in the same thirteen tokens. Even the Engram rows for every convolution tap matched. Yet the vector Engram added at the final token differed by **24.72%** relative to the first passage's vector norm.

## Two meanings of “bank”

| Pair | Passage A | Passage B |
|---|---|---|
| Short | We watched fish near the bank | We withdrew cash near the bank |
| Long | The river rose. We walked slowly for a while and then stopped near the bank | My card failed. We walked slowly for a while and then stopped near the bank |

The [v2 tokenizer](PUPS-DIALECT.md) put the final word at the same position in both halves of each pair. The last three IDs were 3043, 279, 5883. All 16 final row addresses matched, as did their 2,048 decoded features, four projected and normalized lexical keys, and shared projected value. Earlier words changed the state entering Engram. Its [four gates](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L824-L899) each use a dot product of a lexical key with the corresponding normalized residual stream.

| Final-token measurement | Short pair | Long pair |
|---|---:|---:|
| Second gate, A → B | 0.13421 → 0.12447 | 0.09435 → 0.06516 |
| Changed gates | 4 / 4 | 4 / 4 |
| Gated value change | 7.35% | 29.18% |
| Change in the complete Engram addition, including convolution | 8.65% | 24.72% |
| Changed elements in the first block's recurrent state | 524,288 / 524,288 | 406,817 / 524,288 |

The percentages use `||A − B||₂ / ||A||₂` at the named stage. They measure numerical sensitivity. They tell us neither the model's interpretation of “bank” nor its accuracy. The four gates scale different streams independently.

Across the long pair's 16 aligned positions, the last eleven have all 16 heads in common and the preceding position has eight. Those 184 matching rows correspond to 5,888 bytes of [row packets](../engines/loyal/storage/records.c), counting repeated uses. One complete set occupies 512 bytes. Caching four FP32 lexical keys and one projected value instead would need 40,960 bytes per complete set plus identity data. This comparison assumes the same model, precision and arithmetic. There is no projected-vector cache here.

Lexical key and value projections belong to this injection step. Attention builds its own keys and values from later contextual activations. Matching lexical rows place no equality constraint on those activations. The probe stops before the next attention computation. It measured no downstream KV entries, logits or answers.

## What must survive a prefix restore

* **Two previous IDs.** The [lookup history](../engines/loyal/storage/records.h) occupies eight bytes in RAM. The [lab snapshot](../engines/loyal/pups/snapshot.h) regenerates it from authenticated prefix IDs with EOS reset, so serialization adds zero extra bytes for this pair. The common 126-token prefix ends in 198, 92. Omitting both predecessors changed 16, 8 and 0 addresses on the first three new tokens in each role. Subsequent lexical addresses recover. Earlier computation can still affect later state.
* **Nine convolution inputs.** Four taps separated by three positions require the last nine normalized gated inputs for streaming. The [FP32 ring](../engines/loyal/pups/graph.h) occupies 9 × 8,192 × 4 = **294,912 bytes**. Holding the long passage A's current gate and value fixed, restoring the correct ring reproduced its addition exactly. Substituting B's history moved it by 0.259%, even though the lexical addresses at lags 3, 6 and 9 matched. Clearing the history moved it by 32.63%.
* **All remaining contextual state.** The recurrent matrices, their convolution histories, attention KV, sparse index, model identity and exact token history travel together. After a fork each branch needs its own mutable state. Matching only a suffix, role name or prompt template is insufficient.

| Lab file component in bytes | [126-token prefix](../qualification/evidence/2026-12-21/loyal/cycles/snapshot.json) | [16,349-token prefix](../qualification/evidence/2026-12-21/loyal/cycles/recall.json) |
|---|---:|---:|
| Identity and token IDs | 596 | 65,490 |
| Attention KV, FP16 | 2,580,480 | 334,827,520 |
| Index keys and partial group, FP32 | 168,960 | 20,930,560 |
| Recurrent state and its convolution histories, FP32 | 65,863,680 | 65,863,680 |
| Engram convolution, FP32 | 294,912 | 294,912 |
| **Total** | **68,908,628** | **421,982,162** |

## Should a snapshot also keep lexical rows?

The common prefix touched 1,840 distinct rows. Storing each once would cost 58,880 packet bytes plus 7,360 bytes for 32-bit IDs before any index or integrity data. **Zero** of those rows reappeared in any role-specific prompt suffix. Only later, during 48 feedback positions per role, did the four jobs revisit 120, 160, 136 and 24 distinct prefix rows respectively. Across the four there were 344 distinct revisited rows and none common to all four.

A replay with the [independent row cache model](../references/loyal_dialect.py) reproduced each native restored page-byte count. A cold prefix requested 7,532,544 bytes. Comparing four separate restores to four fresh passes, logical Engram page reads fell by 28,352,512 bytes. The gap to four full prefixes is 1,777,664 bytes across all jobs, consistent with starting the optional row caches empty on restore. This comparison excludes the snapshot transfer and other model reads. No packet cache persistence is justified for first prediction on these four inputs.

## Reproduction on compute

The [probe](../references/loyal_gate_probe.py) used 44 input tokens with no wrapper, one worker, NumPy 2.5.1 and tokenizers 0.22.2. It checked the [LoyalAI v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) manifest, dense source files, 92 selected expert slots and original lexical vectors against authenticated pages. The [CPU reference](../references/loyal_trace.py) and the instrumented Engram calculation agreed exactly. Both use the same local equations following Apache-2.0 Transformers and LoyalAI sources. The snapshot accounting reuses archived Strix trials. This is separate from console qualification.

Use the prepared `source`, `bank` and `pages` under `$PUPS`. The first command requires Clang on PATH or `BONAIRE_LOYAL_CLANG` set to its executable. Tests use only the receipts and NumPy.

```sh
/home/tom/.local/bin/runtime-test -- env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false \
  python3 -B -m references.loyal_gate_probe "$PUPS"
/home/tom/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_gate_probe.py -v
```
