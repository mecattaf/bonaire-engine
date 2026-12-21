# Reuse one prefix across a bounded batch

**A common prefix and a cache policy that survived several prompts reduced logical expert reads from 81.20 GB to 17.70 GB for twelve directory questions.** The old baseline launches a fresh process for each prompt. The new path loads the model once, takes one private in-memory checkpoint and runs the suffixes one at a time. All output scores matched. There is no console speed measurement.

## Separate the effects

| Path for the same twelve inputs | Slots | Shared positions | Expert GB | Sum of reported Strix phases, seconds |
|---|---:|---:|---:|---:|
| [Fresh processes](PUPS-FACTS.md) | 2,701 | 0 | 81.20 | 167.07 |
| [File restore across processes](PUPS-FACTS.md) | 2,701 | 192 | 39.56 | 88.27 |
| [One process, global LRU after first feedback](../qualification/evidence/2026-12-21/loyal/memory/branches.json) | 2,618 | 0 | 141.12 | 216.20 |
| Same policy, rewind | 2,618 | 192 | 36.75 | 81.48 |
| [One process, continuous scoring](../qualification/evidence/2026-12-21/loyal/memory/scored.json) | 2,618 | 0 | 63.30 | 196.14 |
| Same policy, rewind | 2,618 | 192 | 17.70 | 62.48 |

The single-process baseline resets all sequence state between requests while keeping the model and expert slots. Its first generation moves the cache from per-layer scoring to one global LRU. A subsequent long scan can evict useful entries before the next request reuses them. Simply keeping the process running increased traffic. Continuing admission scoring throughout short answers solved much of that problem here. Reusing the prefix on top of that saved another **45.60 GB** and 2,112 positions. Both trials allocate the checkpoint even with a zero-length prefix. The same 32 predictions, including stops, matched full-vocabulary digests. Wall times include model load once per process, prefill and generation on a shared Strix host. Other work, page cache and thread scheduling differed. Compare bytes first. Physical HDD and Ethernet traffic were not measured.

The four longer C roles agree on all 196 predictions and continuation router rankings across the two policies. Read volume fell from 18.82 to 17.54 GB, but feedback alone rose from 8.14 to 8.30 GB. Elapsed phases grew from 63.73 to 76.59 seconds in these individual runs. The [feedback history experiment](PUPS-PROFILES.md) tests a way to restore LRU for the last answer.

## State and limits

The [serial driver](../engines/loyal/pups/branches.cpp) accepts two to sixteen related prompts, each with a nonempty suffix. It checks every ID, the shared prefix, 16K context and 64-step limit before loading. The mock binary adds 68 MiB to the reserve before calculating the number of expert slots. The [checkpoint](../engines/loyal/pups/branch_point.h) accounts for 66,175,712 bytes of objects and array contents, excluding allocator overhead. The highest recorded process peak among the four directory batches was 5,056,952 KiB. It keeps existing FP16 KV and completed index keys in place. It copies FP32 recurrence, convolution history and cursors, lexical history and the unfinished index group. Rewinding the position and index counts makes the old suffix unreachable. This operation does not erase it. Use one trusted batch and exit. It provides no cross-user isolation, disk persistence or sampler resume.

[Boundary replay](../qualification/evidence/2026-12-21/loyal/tail/replay.json) uses the real checkpoint and selector with synthetic projections and a stub model. Prefixes of 2,049, 2,050 and 2,051 tokens exercise all partial row counts at the sparse transition. All 180 layer-steps per build matched fresh state, on x86-64 and btver2. Deliberately restoring only the count failed in all 30 cases at position count 2,052. Separate full-model tests exercise the shorter prefixes 126 and 192. The harness rejected a different prefix, an empty suffix, invalid IDs, simulated high temperature at entry and a simulated trip before branch two. These laboratory executables require mock telemetry. The attended single-sequence executable is unchanged.

## Reproduce

Follow the [native build](PUPS-NATIVE.md) and [snapshot setup](PUPS-SNAPSHOT.md). Use a private lab folder one level below the prepared cache, with the four role inputs, `../source`, Python dependencies and repository on PYTHONPATH. Set EV to the absolute path of the published Loyal evidence directory.

```sh
runtime-test -- python3 -m engines.loyal.pups.branches_lab "$EV" branches.json
runtime-test -- env PUPS_BRANCH_SCORE=1 python3 -m engines.loyal.pups.branches_lab "$EV" scored.json
runtime-test -- python3 -m engines.loyal.pups.profile_lab "$EV" native.json
```

From the source root, `runtime-test -- python3 -m unittest discover -s tests -p test_loyal_branch_tail.py` reproduces the sparse transition check. The harness includes no new PS4 deployment route.
