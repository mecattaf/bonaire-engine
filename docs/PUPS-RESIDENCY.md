# Give back the active-layer reserve after the shared prefix

The [serial verifier](../engines/loyal/pups/verify.cpp) allocates 2,048 expert slots. Its shared-prefix path can use only **1,792** after saving the branch point. The [frozen replay candidate](../engines/loyal/residency/replay.py) returns 256 already budgeted slots to scored retention once, after the last layer-major chunk. Predicted expert reads fall by 7.73–9.12% including the unchanged prefix across six runs. This page reports a CPU trace replay. It predicts neither physical NFS reads nor tokens per second on PS4.

## Where the capacity goes

[Layer prefill](../engines/loyal/pups/layer_prefill.h) runs six consecutive chunks per layer for a 374-token prefix. Before that layer's final chunk the cache must be able to hold all 256 of its possible experts. The [admission code](../engines/loyal/pups/experts.h) protects this working space by sharing 2,048 − 256 slots between completed layers. On the final chunk each layer trims to 45 slots for layers 0–31 or 44 for layers 32–39.

After saving the [branch point](../engines/loyal/pups/branch_point.h), each job restores model state and retains the verified expert cache. In this specific shared-prefix verifier `m.prompt=true` persists through generation, so even single-token feedback continues the scored policy with that smaller allowance. Ordinary paths that already switch to global decode LRU can use the full budget. This change targets the persistent scored path.

Release the reserve **only after the last layer is trimmed and no further layer-major hold can occur**. Every following layer can then retain up to 52 records for layers 0–7 or 51 for layers 8–39. Keep the existing 9.6-token score half-life, slot order, score updates and verified staging. This is a one-way transition. It must not be used between layer-major stripes or followed by another active-layer hold. Prefix, cache contents, model state and branch point remain unchanged at the transition. Availability of a new slot never triggers a speculative read.

The address space for 2,048 records remains 1,742,209,024 bytes. The formerly reserved 217,776,128 bytes (207.6875 MiB) can now hold reusable records. Actual resident memory can **increase** when those pages are first touched. The base replay already peaked at 1,906 occupied slots for off and specialist or 1,893 for low during prefill. The candidate reaches 2,048 and stays there in these runs. Occupied slots do not measure RSS. Keep the entire original memory allowance, staging, branch reserves and thermal checks. Compare peak RSS, MemAvailable and reclaim with matched native jobs before considering promotion.

## Measured inputs and predicted reads

The [results](../qualification/evidence/2026-12-21/loyal/residency/replay.json) bind each run to the original verifier digest, receipt, raw ranks and trial log. Each miss costs one 850,688-byte expert read, including records used directly from staging and then bypassed. All 166 original phase byte totals match exactly. The replay's ordered miss hashes are reproducibility checks. The original logs contain phase totals, so agreement alone cannot verify each native miss ID.

| Run | Jobs | Cold prefix | Measured base records | Predicted suffix | Predicted feedback | Predicted total | Saved GB | Reduction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off serial | 12 | 6,943 | 44,811 | 16,529 | 17,611 | 41,083 | 3.171 | 8.32% |
| Low serial | 12 | 6,851 | 58,597 | 17,548 | 28,852 | 53,251 | 4.548 | 9.12% |
| Specialist serial | 16 | 6,943 | 52,805 | 23,924 | 17,641 | 48,508 | 3.655 | 8.14% |
| Off tags | 12 | 6,943 | 43,645 | 16,529 | 16,763 | 40,235 | 2.901 | 7.81% |
| Low tags | 12 | 6,851 | 57,295 | 17,553 | 27,849 | 52,253 | 4.289 | 8.80% |
| Specialist tags | 16 | 6,943 | 51,609 | 23,943 | 16,733 | 47,619 | 3.394 | 7.73% |

Each run starts independently. Across 160 suffix and feedback phases the candidate improves 154 and ties the first suffix of each run, where the incoming cache is identical. A one-off prompt with no feedback would have no opportunity to benefit from later residency. These runs pair two ways of processing many of the same prompts, so the percentages cannot be interpreted as six independent samples.

## Causality and rejected work

1. Reconstruct the layer-major prefix in chronological blocks of at most 64. For each job replay suffix chunks in their recorded order, then complete feedback blocks. The verifier obtains its first output from prefill. Only `output − 1` feedback positions are actually consumed.
2. Within each layer and block, read each distinct top-eight miss once and update scores for all routed uses, including repetitions. The score for a previous block decays by `d^n`, where `d = 0.5^(1/9.6)` and `n` is the current block width. A routed use at zero-based position `t` adds `d^(n−1−t)`. Retain the best resident or currently requested records, with smaller IDs winning ties. Finish computing hits before retiring their addresses. Nonresident scores alone cannot fetch a record.
3. Tag verification processes **every** proposed position. The model restores context on rejection and repeats the accepted input positions. The expert cache persists, so both executions contribute to read counts, score decay and admission. Low tags executed 485 positions for 482 accepted with one rejection. Specialist tags executed 278 for 272 accepted with two rejections. Off tags executed 290 for 290. The replay checks every full rank permutation, compares the rewind to the consumed slice and verifies the accepted rank and score chains agree across modes.
4. Only the current request and preceding state are available to admission. The replay never consults an answer, grade, future route or model output to rank a candidate. The same allocation change was frozen on off/low serial before inspecting the specialist and tag runs. The latter check transfer to those settings. They provide no estimate of success on unseen repositories.

For an independent comparison, `panels[].results.full.phase_records` contains `prefix`, then `0.suffix`, `0.feedback` and so forth, all in records. Compare each to the corresponding prefix, prefill and decode byte totals divided by 850,688. Require matching prompt, score, termination and accepted router evidence. Verify adverse cancellation and memory behavior separately.

## Development controls

The only selected change is release of the 256 slots. To check whether simply forgetting faster or slower might suffice, the off and low serial traces also tried changing the half-life **after** release. A separate control counts a whole suffix chunk as one update per distinct expert. All figures include prefix reads.

| After-prefix scoring | Off records | Low records |
|---|---:|---:|
| Unchanged, 9.6 positions | 41,083 | 53,251 |
| 4.8 positions | 41,717 | 53,621 |
| 19.2 positions | 40,602 | 54,154 |
| 38.4 positions | 40,613 | 56,171 |
| One update per suffix chunk | 41,167 | 55,319 |

Longer memory helps some repeated suffixes and costs more during low-effort feedback. No alternate score consistently outperforms release alone in these two traces.

## Does a previous call's position predict the next experts?

A [separate development-only test](../engines/loyal/residency/positions.py) keeps the last observed eight expert IDs in each layer at each feedback position. This would require 20,160 packed bytes plus validity and indexing metadata for 63 positions. Each job starts again at position zero after the shared prefix and its single suffix chunk. Writing the current position replaces only that position. Short jobs leave older history beyond their own lengths.

The test adds one temporary point to **already eligible** records found in the next four historical positions. It leaves the score accumulator unchanged. Only older jobs can populate those positions. No direct read is issued for a historical expert. The control rotates the remaining prior positions halfway around their available range, preserving the number of consulted rows. The reversed-order replay checks order sensitivity with an empty history at each new run.

| Serial panel | Release alone | Next four | Displaced four | Next one | Next eight |
|---|---:|---:|---:|---:|---:|
| Off | 41,083 | 40,193 | 41,080 | 40,782 | 39,633 |
| Off reversed | 40,731 | 39,775 | 40,506 | 40,427 | 39,189 |
| Low | 53,251 | 52,998 | 53,346 | 53,144 | 53,409 |
| Low reversed | 53,007 | 52,763 | 53,003 | 52,895 | 53,146 |

[Per-phase results](../qualification/evidence/2026-12-21/loyal/residency/positions.json) show four historical positions saved another 890 reads on off and 253 on low in recorded order. Seven of the twelve low jobs individually worsened. The eight-position arm regressed in aggregate on low. These results leave the frozen choice unchanged. The positional study uses neither specialist jobs nor tag verification and makes no generalization claim.

## Reproduction

On isolated Strix compute with a fresh output path and the six recorded [verifier](../engines/loyal/pups/verify_lab.py) triplets, use the commands below. The replay requires the exact pinned `.json`, `.jsonl` and `.ranks` inputs. Stems are `checked-{off,low,specialist}-0`, `off-1`, `checked-low-1` and `checked-specialist-1`. Recomputed timings would change the pinned receipts. No checkpoint, inference, prompt text or raw ranks are included here.

```sh
taskset -c 0-5 python3 -B -m engines.loyal.residency.replay "$PUPS/morning" "$OUT/replay.json"
taskset -c 0-5 python3 -B -m engines.loyal.residency.positions "$PUPS/morning" "$OUT/positions.json"
taskset -c 0-5 python3 -B -m unittest discover -s tests -p test_loyal_residency.py -v
```

[Eight tests](../qualification/evidence/2026-12-21/loyal/residency/tests.txt) cover chunk order, rank and receipt corruption, rewind work, capacity, phase transitions, prior-only history, eligibility and the stored report. Tests need no private traces. This replay neither changes cache defaults nor authorizes a console run.
