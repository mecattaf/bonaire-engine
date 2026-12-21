# Pack of Pups sparse attention at 16K

The [native selector](../engines/loyal/index.c) and [NumPy trace](../references/loyal_index.py) implement the text-only Qwen4 indexer on one unpadded sequence. In a Strix CPU comparison, both selected the same token sets as the deterministic PyTorch reference on all **300 sampled queries**. The inputs combined the ten real indexer weight sets with seeded FP32 hidden states. The [Strix HIP full-model test](../kernels/loyal-graph-state/lab/recall16378.json) recovered one six-digit key after repeated filler at 16K. Broader recall and physical PS4 execution remain open.

## What changes at the attention boundary

[Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B#model-overview) has ten indexed attention layers at zero-based indices 3, 7, …, 39. The [pinned Loyal configuration](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/config.json) sets a **2,048-token budget**. A group has four consecutive tokens. Up to 512 complete groups compete for that budget. An unfinished group always remains visible, adding zero to three tokens.

| Visible tokens including current | Complete groups | Selected tokens |
|---:|---:|---:|
| 2,048 | 512 | 2,048 |
| 2,049 | 512 | 2,049 |
| 2,051 | 512 | 2,051 |
| 2,052 | 513 | 2,048 |
| 16,383 | 4,095 | 2,051 |
| 16,384 | 4,096 | 2,048 |

At the first sparse step, one entire group drops out. Its KV rows stay in memory and can return on the next query. At 16K, one eighth of the positions participate in the final attention reduction. That fraction measures the number of positions and says nothing about total model throughput.

The [Transformers QSA indexer](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1316-L1379) uses four 128-channel query heads and one 128-channel key from a single 640-row projection. Average each complete group of four raw keys before applying the learned RMS normalization. Rotate the first 64 channels at the group's starting position. A query uses its own position. Each group scores the sum of four positive parts of dot products divided by the square root of 128. [The donor selector](https://github.com/huggingface/transformers/blob/0012fdd57534259b2415c32ae0b7430bdf6bc4ea/src/transformers/models/qwen4_moe/modeling_qwen4_moe.py#L1099-L1201) expands the chosen groups into the KV mask. The native implementation emits those positions in ascending order for all 16 main query heads. MoE routing remains independent.

## Memory and numerical choices

* Main KV remains FP16 at all 16,384 positions, 335,544,320 bytes across ten layers. DeltaNet and convolution state remain FP32.
* [The conservative planner](../engines/loyal/plan.py) reserves 41,943,040 bytes for an unpooled index key per token in FP16. The [new native state](../engines/loyal/index.h) instead holds 4,096 complete group keys in FP32, at most three raw FP32 key rows, and a count. Ten layers take 20,986,920 bytes, saving 20,956,120 bytes against that reserve. Temporary query, rank and output buffers are separate. No extra slots were assumed in the old cache measurements.
* Rounding the pooled keys to FP16 would change the selected token set on 14 of the 300 sampled queries. The production candidate retains full FP32 index keys. This uses the model's own four-token grouping and leaves all published parameter bytes untouched.
* The selector uses a bounded heap with earlier groups winning ties. The donor's default PyTorch top-k differed from its stable helper on 57 sampled queries with 2,052–2,063 visible tokens. Every substitution had exactly zero group score. The comparison uses the donor's stable helper explicitly. Neither default tie ordering nor end-to-end logits are claimed identical.
* A reusable prefix needs the matching KV rows, index keys, unfinished group and sequence length. Discarding one to three pending keys changes the next pooled group. The [trace](../references/loyal_trace.py) also tracks recurrence, convolution and lexical history.

## Evidence and reproduction

[Selector receipt](../qualification/evidence/2026-12-21/loyal/index/selector.json) records 163,840 sequential C append operations. At 30 positions per layer the [checker](../references/loyal_index_check.py) compared selections to the pinned Qwen Team and Hugging Face Apache-2.0 definitions. All 30 tensor reads matched [Loyal's unpacker](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py). Maximum absolute differences were 1.44e-6 or less for pooled keys and 3.82e-6 or less for scores from identical prepared inputs. The checker verifies the pinned files before loading named definitions. It skips unrelated package imports and the deprecated argument alias. It samples query positions to avoid allocating a dense 16K-by-16K mask.

On compute, supply the verified model directory and the published Transformers file at the linked commit. The donor check uses CPU PyTorch, NumPy, safetensors and Clang. The offline unit tests require only NumPy and Clang.

```sh
runtime-test -- env OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python3 -m references.loyal_index_check "$DONOR" "$QWEN4_MODELING_PY"
runtime-test -- env OPENBLAS_NUM_THREADS=2 python3 -m unittest discover -s tests -p 'test_loyal_index*.py' -v
```

## Input embedding and output head

The [vocabulary preparation](../engines/loyal/inputs.py) verifies the pinned manifest and embeddings file, then writes a new directory. Each input record contains 32 scale bytes and 2,048 code bytes for one token. A resident table of 248,320 binary SHA-256 digests permits validation after each 2,080-byte logical read. Actual filesystem and network traffic can be larger. The head keeps the entire scale plane followed by the entire code plane. Every scale and code byte passed reread against the source in the [split receipt](../qualification/evidence/2026-12-21/loyal/index/inputs.json). The original safetensors file remains authoritative.

```sh
runtime-test -- python3 -m engines.loyal.inputs "$DONOR" "$NEW_DIRECTORY"
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_inputs.py -v
```
