# Reusing a Pack of Pups prompt on one worker

**Keep the last useful question on the worker that read it.** A 126-token prefix cost 68,908,032 bytes of saved tensors on the Strix CPU reference. Restoring it skipped 40,320 expert selections per subsequent request. All five [continuation checks](../qualification/evidence/2026-12-21/loyal/prefix/prefix.json) matched fresh executions bit for bit at the outputs tested. The prototype is private to one process. It cannot transfer a conversation to another console or survive power-off.

## What the donors actually implement

| Source and license | Directly useful mechanism | Boundary for this engine |
|---|---|---|
| [Garlic 1.23](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/api_run.inc#L25-L40), GPLv3 | Retain a question and a more recent tool boundary. [Compare the exact token IDs](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/api_run.inc#L889-L925) and use the longest matching saved state. | Garlic relies on surviving attention rows and model-specific work memory. Pups also needs sparse index keys and lexical history. The [fork survey](GARLIC-UPDATE.md) covers template stability and other changes. |
| [llama.cpp hybrid index memory](https://github.com/ggml-org/llama.cpp/blob/3432cc9afa7624e8ce6bf6d6da65f7cf05a40f41/src/llama-memory-hybrid-idx.cpp#L261-L318), MIT | Restore attention, recurrence and the index as a single transaction. The index adopts the attention slot layout. Discard all three on failure. [Sequence copies](https://github.com/ggml-org/llama.cpp/blob/3432cc9afa7624e8ce6bf6d6da65f7cf05a40f41/src/llama-memory-hybrid-idx.cpp#L205-L217) invalidate derived pool state. | Do not assume compatible serialized layouts. Restoring a KV prefix alone cannot reconstruct a recurrent boundary. |
| [balrog4arc checkpoints](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/engine.hpp#L633-L651), Apache-2.0 | Separate cheap rewind while earlier rows survive from parking an entire conversation. [Qwen4-specific state](https://github.com/balrogbob/balrog4arc/blob/f308c34e669ad6b7f98ce19618f29bab31bcc737/src/engine.hpp#L517-L528) includes lexical and raw key rings and, for full copies, completed group keys. | Retain our FP16 KV and FP32 group keys. No foreign KV encoding, SYCL runtime or speculative decoder. A rewind needs uninterrupted ownership of append-only rows. |
| [vLLM Router](https://github.com/vllm-project/router/blob/9376b606809c6a789052fdbd7d8f3bfc91d48b65/src/policies/sticky_least_loaded.rs#L202-L282), Apache-2.0 | Return an existing session to its healthy worker. New or expired sessions use least active session count with deterministic tie breaking. | A session ID is a placement hint. Require fresh boot identity and lease, then exact local validation before skipping work. |
| [llm-d Router](https://github.com/llm-d/llm-d-router/blob/ecc6e224386b4f3248d1d53f8ca735f7d6c2292e/pkg/epp/framework/plugins/scheduling/filter/prefixcacheaffinity/plugin.go#L286-L367), Apache-2.0 | Its load gate can release prefix affinity when delay outweighs reuse. | With one worker per independent request, compare queue delay against measured local prefill and startup costs. Do not copy deployment-specific thresholds or route to a thermally refused device. |
| [vLLM Metal parity test](https://github.com/vllm-project/vllm-metal/blob/c11c48b49b985710690868979eab0dba202d9fff/tests/e2e/test_hybrid_prefix_caching_e2e.py#L45-L94), Apache-2.0 | Verify both a real cache hit and matching continuation output. | Its test targets Qwen3.5 on Metal. This probe uses the pinned Pups v2 model on CPU. |

These are design references. No donor runtime or service is required.

## Lab check

[PrefixLab](../references/loyal_prefix.py) binds an immutable snapshot to the verified model revision, one live reference instance, template identity, execution profile, exact token IDs and exact prefill chunk boundaries. It chooses the longest strict match. One chunk always runs because logits and sampler state are absent. A mismatch starts a fresh trace or uses an earlier matching boundary. A damaged snapshot raises an error before any model step.

At capture the trace must have all 40 layers, the exact length and matching last two lexical IDs, plus finite tensors with the expected shapes and dtypes. A digest covers metadata and ordered tensor bytes. Restore builds a private cache, copying mutable DeltaNet state. Other rows remain read-only until append replaces them. No pickle, network input or disk restore is accepted. This digest checks accidental damage within a trusted process. A portable checkpoint would need a separate trust and privacy design.

The [checker](../references/loyal_prefix_check.py) verified all 149 pinned source files and used the prepared expert bank. In each comparison the baseline recomputed the entire token sequence with the same chunk boundaries. For every appended position it checked all routed IDs in order. At the final position it compared residual bytes after each of 40 layers and all 248,320 logits. The top five and final complete state digest also agreed.

| Request | Reused tokens | Executed tokens | Skipped expert selections |
|---|---:|---:|---:|
| Implement | 126 | 22 | 40,320 |
| Review | 126 | 22 | 40,320 |
| Test | 126 | 23 | 40,320 |
| Design | 126 | 25 | 40,320 |
| One greedy continuation after implementation prompt | 148 | 1 | 47,360 |

The 126-token state includes two unfinished index rows per attention layer. The follow-up selected the longer matching boundary. The other roles rejected that longer boundary and reused the shared question. The [earlier CPU comparison](PUPS-REPLICAS.md#four-roles-on-one-input) found route differences when changing chunk boundaries. No equivalence across chunk plans, engines, builds or longer inputs is inferred.

## What fits

Each full copy stores FP16 main KV, FP32 pooled index keys and unfinished rows, 30 FP32 DeltaNet states, three rows of input history per linear attention block and nine rows for the dilated PLE convolution once available. The [indexer](PUPS-INDEX.md) keeps even currently unselected KV rows. Sequence length and token IDs supply position and the two lexical IDs. Counts below cover the extra tensor bytes only. The live 16K allocation must remain intact.

| Length | Full saved tensors | Extra tensors if completed KV and index rows remain valid |
|---:|---:|---:|
| 126 | 68,908,032 | 66,168,832 |
| 148 | 69,379,072 | 66,158,592 |
| 2,051 | 110,799,872 | 66,173,952 |
| 16,384 | 422,674,432 | 66,158,592 |

Only the two short rows were exercised by full-model restore. The other rows are shape calculations. At capacity there is no room to append. A future native live rewind must fence GPU users and invalidate every affected checkpoint before any prefix overwrite, reallocation, reset or partial restore. The lab stores full immutable copies. No live rewind or PS4 checkpoint is implemented.

## Does the space pay for itself?

A [separate replay](../references/loyal_prefix_replay.py) used the recorded 126-token question, separate role instructions and 48 generated positions per role. One simulated worker ran implement, review, test and design in sequence. With a saved question the other three roles skipped **378 positions**, or 120,960 expert selections. A single full copy displaces 82 of the original 5,583 nominal resident expert slots at 850,688 bytes each. The replay charged that space from the start. Only the shared question was saved.

| Strategy | Slots per worker | Simulated expert file reads | Range over all 24 orderings |
|---|---:|---:|---:|
| Four independent cold workers, aggregate | 5,583 | 23.45 GB | 23.45 GB |
| One warm worker, repeated prefill | 5,583 | 16.78 GB | 16.77–17.10 GB |
| One warm worker, exact question restore | 5,501 | 8.05 GB | 7.74–8.23 GB |

These are decimal GB. The [recorded replay](../qualification/evidence/2026-12-21/loyal/prefix/prefix-replay.json) uses one physical-order sweep per prefill chunk and ordered decode with exclusive LRU. The first table case charges every worker for its own prefix. Separate prefix and suffix batches account for differences from the combined prompts in the [replica replay](PUPS-REPLICAS.md). A second simulation capped batches at 64 positions, holding all recorded routes fixed. That changed warm repeated reads to 15.74 GB and snapshot reads to 7.95 GB. It only tests sensitivity to read ordering.

This estimates misses in an expert cache. It omits OS cache hits, other files, snapshot copies, metadata, I/O overlap, readahead, power, and elapsed time. The serial strategy gives up parallelism. A question shared across four workers still has to be processed on each. Keep continuations local and measure time to result before choosing how many original consoles to [start](PUPS-ON-DEMAND.md).

## Reproduce on compute

Use the [verified source and prepared bank](LOYAL.md#reproduction-on-compute) and the committed role fixtures. The checker uses expanded shared weights in the Strix CPU reference. Its process memory use is unrelated to a PS4 runtime budget.

```sh
runtime-test -- env OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 BONAIRE_LOYAL_THREADS=2 \
  python3 -m references.loyal_prefix_check "$DONOR" "$BANK"
runtime-test -- python3 -m references.loyal_prefix_replay
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_prefix.py -v
```
