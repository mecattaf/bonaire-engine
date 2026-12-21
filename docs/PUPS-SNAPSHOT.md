# Exact prefix reuse across processes

**Reusing a completed tool call saved 51.67 GB of logical expert reads over eight follow-up requests.** Each new process started without cached experts. All 80 predictions on the follow-up turns matched full prefill across the entire vocabulary, including the stop predictions. This is a Strix CPU experiment using the Jaguar build with synthetic admission. The attended PS4 preview has no state import or export.

## What to keep

A [snapshot](../engines/loyal/pups/snapshot.h) binds the static executable, original prefix IDs, prefix length and chunk limit. The binary pins the model and prepared layouts. The body contains live FP16 attention keys and values, completed sparse index groups and the partial tail, FP32 recurrent state, convolution rings and position. The last two lexical IDs are reconstructed with EOS handling. [Why the history matters](PUPS-GATES.md) shows what breaks when two different stories end the same way.

The snapshot skips experts, input and Engram row caches, thread scheduling, pointers and sampling state. The continuation must have at least one new input. A new request supplies its own sampler. This is unsuitable for resuming a random stream mid-generation. All comparisons use the same lab executable on both sides. Different experiments carry their own binary digests.

The lab writes a new private file, checks exact length and synchronizes it. Restore requires a separate trusted SHA-256 receipt, exact header, matching owner, single link, private regular file and a fresh model instance. A failed transfer discards the process. Six trials rejected a different prefix, chunk limit, digest, one-bit mutation, extra bytes and truncation. Files contain sensitive input and model state. Use private isolated scratch and discard them with the experiment. No external sharing, untrusted cache service or persistent console directory has been qualified.

## Four roles from one brief

[Measurements](../qualification/evidence/2026-12-21/loyal/cycles/snapshot.json) use 2,701 slots and four separate jobs, each with a 126-token common prefix. Both arms split prefill at this boundary. The first implementation pass includes snapshot creation. The middle row below counts it once and uses the other three resumed results. Times are sums over jobs, excluding executable startup. No cache flush or CPU isolation.

| Path | Expert bytes through first prediction | Prompt seconds | Feedback seconds |
|---|---:|---:|---:|
| Four fresh | 24,223,340,800 | 37.701 | 36.784 |
| One creator and three restores | 12,270,323,712 | 17.365 | 36.788 |
| Four restores of an existing prefix | 8,321,430,016 | 11.339 | 36.991 |

The mixed path also writes 68,908,628 bytes and reads that many three times. This reduces repeated prefill. Generation costs barely moved. The 196 predictions cover 48,670,720 float scores. Their digests and every ordered continuation router ranking agree. The jobs consume a common input and independent states. Starting four consoles together could create contention or require a wait for the first snapshot.

[One long synthetic case](../qualification/evidence/2026-12-21/loyal/cycles/recall.json) reached position 16,384. A 16,349-token prefix occupied 421,982,162 bytes. The two processes recovered 728491 and the stop token with identical score and route digests. Expert prompt bytes fell from 62.71 GB to 2.43 GB. Prompt times including save or restore were 545.49 s and 4.58 s. Startup took another 2.69 and 2.85 s. Repeated filler creates unusually favorable reuse. This case checks state integrity at the context limit. It supplies no general long-context accuracy or PS4 speed estimate.

## A calculator turn

[The first experiment](../qualification/evidence/2026-12-21/loyal/cycles/calculator.jsonl) asked four multiplication questions based on real record counts and sizes. Direct greedy generation satisfied the exact digits-only contract zero times. One response had the right number inside an equation. With the [published template](PUPS-TOKENIZER.md), thinking disabled, a single bounded multiply function and a second model call, four greedy and four sampled attempts passed. Sampling used temperature one, top 20, top-p 0.95 on that set, no min-p and independent MT19937 seeds 37 and 38. [The parser](../references/loyal_calculator.py) accepts only two bounded positive integers in the expected call. It never evaluates model code. Direct and tool prompts differ and have different costs. This small fixture checks a protocol.

[The second experiment](../qualification/evidence/2026-12-21/loyal/cycles/turns.jsonl) ran those eight calls again. The model saved after choosing its stop token, before consuming it. The next rendered request matched every prior token including the stop at the boundary. The restored call therefore had only 20–23 positions of new prefill. The control reread the entire 282–293 token prompt. The harness alternates which arm runs first within each question.

| Follow-up work, eight requests | Fresh | Restored |
|---|---:|---:|
| Logical expert bytes, including answer | 66,224,359,424 | 14,551,868,928 |
| Engram page bytes | 121,602,048 | 11,403,264 |
| Prompt seconds | 112.63 | 17.78 |
| Feedback seconds | 11.87 | 13.23 |
| Startup seconds | 21.56 | 22.37 |

The first turns still needed 67.31 GB of expert reads in aggregate. Snapshot creation added 4.85 s and 575,716,400 bytes written. Restore read the same total and took 1.68 s already included in the prompt column. A live process could keep its state through a tool call. Use persistence when an actual interruption, handoff or repeated prefix warrants the cost. The first optimization for a deterministic task is to have the controller compute and validate it directly when it already knows the operands.

## Buffered reads and lookahead

The optional [fused reader](../engines/loyal/storage/storage.c) lets a buffered POSIX worker verify and copy its own completed read before returning. The owner still checks admission, drains the whole batch and rejects it on any failed read or digest. Direct I/O and native AIO are excluded. [Fault tests](../engines/loyal/storage/test_fused.c) cover corruption, truncation and cancellation. The optional [prefetch](../engines/loyal/pups/trial.cpp) starts the next known prompt chunk's embeddings and Engram fetches after current injection. It stops at state boundaries. Future routes remain unknown.

[Four balanced blocks](../qualification/evidence/2026-12-21/loyal/cycles/network.json) followed one baseline warmup on Strix with the NAS over NFSv4.2. The warmup took 76.80 s of prompt time. Each configuration read 6,361,444,864 logical expert bytes over 157 positions with identical output and route hashes. Medians follow.

| Buffered mode | Prompt ms | Input wait ms | Expert wait ms | Voluntary switches |
|---|---:|---:|---:|---:|
| Baseline | 9,618 | 2.08 | 3,579 | 88,999.5 |
| Lookahead | 9,561 | 0.83 | 3,567 | 88,824 |
| Fused | 9,046 | 2.01 | 3,290 | 79,256 |
| Both | 9,770 | 0.87 | 3,619 | 79,371 |

The fused median improved by 5.95%. Combining both lost the gain. The warm baseline spent just 2 ms waiting for prompt inputs. Only the baseline saw the initial read conditions. Keep both options experimental until paired console tests include actual NFS counters, system caching and thermal telemetry.

## Reproduction on Strix

Use the [native setup](PUPS-NATIVE.md#reproduction-on-compute), its exported repository PYTHONPATH, and private output paths. The tokenizer and calculator exercises also need tokenizers and Jinja2. Set NET to a read-only prepared copy, including source, for the network experiment. Use the same binary on each side.

```sh
cd "$work/native"
cp "$work"/admit/role-*.u32 .
runtime-test -- python3 -m engines.loyal.pups.snapshot_lab snapshot.json
runtime-test -- python3 -m engines.loyal.pups.snapshot_recall >recall.json
runtime-test -- python3 -m references.loyal_calculator ./test-pups ../source .. calculator.jsonl
runtime-test -- python3 -m references.loyal_turn ./test-pups ../source .. turns.jsonl
runtime-test -- python3 -m engines.loyal.pups.pipeline_lab ./test-pups "$NET/source" "$NET" role-test.u32 network.json
```

All optional flags and synthetic admission are for the isolated lab harness. Keep lab binaries off the console.
