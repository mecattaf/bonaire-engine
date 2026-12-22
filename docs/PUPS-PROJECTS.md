# Reusing a project header for four requests

**Keep four related, already available requests together on one worker.** With 1,920 expert slots on Strix, processing a shared project header once and grouping the four remaining prompts cut logical expert reads by **55.8% with native tools** and **56.9% with compact instructions**. Every accepted prediction matched the corresponding serial control. The scheduling change preserved both good and bad proposals.

The [capacity replay](../qualification/evidence/2026-12-21/loyal/calibration/project-budget.json) asks whether serial execution could close the gap with a larger cache. Giving each schedule the most slots that fit its own synthetic memory budget still yielded **50.6% and 51.6% fewer logical bytes**, respectively. All eight Strix reruns reproduced the projected fill counts. This comparison leaves PS4 performance, physical disk reads, network traffic and safe operating margins unmeasured.

## What changes on a worker

The [development panel](PUPS-CALIBRATION.md) contains six fictional Python projects with four requests apiece. Each request includes the trusted source index. Both [prompt formats](PUPS-COMPACT.md) present the same 24 tasks. Each schedule runs two independent processes per format, each handling three projects in the same order. Every process starts with an empty expert cache. The model is unchanged Loyal v2, with greedy decoding, thinking off, up to 64 predictions per request and simulated admission. No tools run.

* **Serial** saves the common instructions once per process. For each request, the worker returns to that state, processes the whole remainder and completes one answer.
* **Nested** also saves the exact shared beginning of each project's four requests. It processes the four remaining prompt segments together by layer. The segments share expert reads while retaining separate attention, recurrent and lexical state. The worker installs each state and generates that answer in sequence. One worker holds the requests, with no cross-machine state sharing.

The [driver](../references/loyal_calibration/nested.py) compares token IDs. The [grouped path](../engines/loyal/pups/suffix_wave.h) takes at most 128 additional shared positions and requires every remaining segment to fit 64 positions. It leaves at least one separate token per request. A project name alone cannot establish equivalence. The actual extra shared lengths were 70, 70, 70, 72, 70 and 70 tokens in both formats. Saving three repetitions of each removes **1,266 prompt positions**. This experiment combines that saving with joint processing of the suffixes. It cannot attribute the full traffic reduction to header reuse alone.

## Matched cache measurements

Each row totals both processes for all 24 jobs, including declined, malformed and incorrect answers. Peak memory is the larger of the two process peaks. GB are decimal. A fill is a logical request for one 850,688-byte expert record. A low-scoring expert can be used directly from a temporary buffer without becoming resident.

| Format and schedule | Prompt positions | Predictions | Feedback positions executed | Fills | Expert GB | Peak process RSS, MiB |
|---|---:|---:|---:|---:|---:|---:|
| Native serial | 3,143 | 166 | 142 | 137,595 | 117.05 | 4,436.0 |
| Native nested | 1,877 | 166 | 142 | 60,790 | 51.71 | 4,697.1 |
| Compact serial | 2,659 | 164 | 140 | 137,578 | 117.04 | 4,371.6 |
| Compact nested | 1,393 | 164 | 140 | 59,262 | 50.41 | 4,632.1 |

The main savings occur before feedback. The [phase counts](../qualification/evidence/2026-12-21/loyal/calibration/project-budget.json) separate fills for the shared root, project and request text, and generated feedback. Each root is charged twice, once per process.

| Format | Root fills, either schedule | Project and request fills, serial → nested | Feedback fills, serial → nested |
|---|---:|---:|---:|
| Native | 14,632 | 112,832 → 37,567 | 10,131 → 8,591 |
| Compact | 12,470 | 113,560 → 37,669 | 11,548 → 9,123 |

The cache retains expert records across requests in both schedules. Grouping changes when each expert is requested and which records remain in the cache, so it can also change feedback misses. At matched capacity, the project and request phases account for 98.0% of saved native fills and 96.9% of saved compact fills.

Compare schedules **within a format**. The common instructions occupy 448 tokens for native and 206 for compact. Both native schedules use [greedy tag verification](PUPS-VERIFY.md) and accepted all 62 proposed syntax tokens. Compact used single-token generation. No blocks were rejected on these jobs. Every answer stopped, so the final prediction of each request required no further feedback position. The original quality study used a different 2,618-slot executable and served as a numerical reference.

### What stayed equal

The two schedules match the original run on each prompt digest, accepted router rankings after restoring token order, chained hashes of the full score vectors, prediction count and stop status. These checks cover all 24 requests per format. The [original grades](../qualification/evidence/2026-12-21/loyal/calibration/calibration-summary.json) still apply. Native produced 2 exact proposals for 16 positive requests and declined all 8 blocked requests. Compact produced 11 exact proposals and declined 6 blocked requests. Four compact proposals were permitted but wrong. An independent host must still check intent and permissions.

The [expert replay](../references/loyal_calibration/project_replay.py) follows each executed block, including any discarded guesses and rewind work. Verification restores sequence state while the expert cache keeps changing. The replay matched the expert-byte counters in every phase. For nested runs it also matched the [native submission-order digest](../qualification/evidence/2026-12-21/loyal/calibration/project-replay.json) for each process, hashing little-endian 32-bit expert IDs in order. The serial executable emitted counters only for this check. Per-project miss digests are computed by replay. Rejection handling is covered by [synthetic tests](../tests/test_loyal_project_replay.py).

## If each schedule spends its own cache budget

The [verifier](../engines/loyal/pups/verify.cpp) uses a 5,632 MiB simulated envelope. Set aside 3,440 MiB for the base runtime and guards, then subtract the schedule's extra reserve. Nested reserves 228 MiB for the four suffixes and 68 MiB for the additional project snapshot, **296 MiB more** than serial within each format. Matching slot counts leaves that much additional memory unused by serial. The following projection divides the remaining bytes by 850,688 and rounds down separately for each schedule.

| Schedule | Extra MiB | Free at 1,920 slots, MiB | Projected slots | Unspent bytes | Projected fills | Projected expert GB |
|---|---:|---:|---:|---:|---:|---:|
| Native serial | 262 | 372.34 | 2,378 | 815,616 | 120,392 | 102.42 |
| Native nested | 558 | 76.34 | 2,014 | 87,552 | 59,532 | 50.64 |
| Compact serial | 220 | 414.34 | 2,430 | 620,032 | 118,511 | 100.82 |
| Compact nested | 516 | 118.34 | 2,065 | 742,656 | 57,303 | 48.75 |

The [capacity calculation](../references/loyal_calibration/project_budget.py) first reproduces the matched fill counts, order and peak slots. It then varies both the layer quotas and the score half-life with capacity. During root prefill, 256 slots are reserved for the active layer. All slots become available to the following requests. Projected savings fall to 51.77 GB for native and 52.07 GB for compact. The maximal sizes have less than one expert record left over. Real admission needs measured free memory, independent operating limits and room for variation. These sizes are sensitivity checks only.

### Checking the projection on Strix

The driver's `--maximum` option reads the recorded budget and verifies the 1,920-slot control receipt before changing the slot count. It runs the same executable for that schedule and checks the predicted fill counts by phase. It also checks the entire router trace digest, per-job score digests and stop decisions against the matched run. The nested process must reproduce the predicted submission order as well. This is a separate numerical check from projecting cache demand on a fixed trace.

| Maximum-capacity run | Part 0 fills | Part 1 fills |
|---|---:|---:|
| Native serial | [59,603](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-native-reference-0-serial.json) | [60,789](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-native-reference-1-serial.json) |
| Native nested | [29,686](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-native-reference-0-nested.json) | [29,846](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-native-reference-1-nested.json) |
| Compact serial | [58,063](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-compact-reference-0-serial.json) | [60,448](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-compact-reference-1-serial.json) |
| Compact nested | [28,124](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-compact-reference-0-nested.json) | [29,179](../qualification/evidence/2026-12-21/loyal/calibration/capacity-projects-compact-reference-1-nested.json) |

All eight reruns reproduced the predicted phase counts and preserved their control's scores and router traces. The four nested runs also matched the predicted order of expert requests. These are repeat measurements of the same requests. They add no new evidence about accuracy on unfamiliar projects.

## Limits and reproduction

The [serial](../qualification/evidence/2026-12-21/loyal/calibration/projects-compact-reference-0-serial.json) and [nested](../qualification/evidence/2026-12-21/loyal/calibration/projects-compact-reference-0-nested.json) receipts include phase times. Their sum excludes model load, parts of answer verification and teardown. Some component timers overlap, and only the nested build instruments the ordered miss digest. No end-to-end speedup or first-answer latency is established. A future admitted comparison should include queue delay, first and last verified answers, physical traffic and memory pressure. A lone request cannot benefit from four-way sharing. Waiting for more work may increase latency.

The comparison assumes one trusted batch with the same model, source revision and permission context wherever state is shared. Keep request state private and discard a shared prefix when its token IDs or trust context change. This lab path does not implement a service or qualify a console.

To regenerate the two reports, use isolated compute from the private trial directory with the checkout on `PYTHONPATH`, the verified tokenizer and template under `../source`, and the original JSON, JSONL and rank streams present. The commands only replay saved data. They do not generate answers or execute proposals.

```sh
runtime-test -- python3 -B -m references.loyal_calibration.project_replay --arm reference
runtime-test -- python3 -B -m references.loyal_calibration.project_budget --arm reference
```

The [capacity tests](../tests/test_loyal_project_budget.py), [receipt checks](../tests/test_loyal_project_receipts.py) and synthetic replay tests run from the checkout without model inputs.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p 'test_loyal_project_*.py'
```
