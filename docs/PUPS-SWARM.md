# Which jobs should four Pups workers take?

**Keep each reusable batch together. Verify the proposed result before acting on it.** Four short prompt variants gave a three-vote majority for a wrong API change. For independent work, a much better use of four slots in this example is to give each one a complete queue of related requests. If only one slot is available, the same queues can run consecutively with the same aggregate work.

This is a replay of real Strix CPU traces on synthetic tasks. No inference was rerun. [The receipt](../qualification/evidence/2026-12-21/loyal/swarm/replay.json) pins 22 input artifacts. The workloads use [the released Loyal v2 model](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66), greedy selection, no trained adapters and no executed tools. The worker placements are arithmetic. The data contain no concurrent run, PS4 measurement, network rate or hardware admission. Throughout, GB means decimal billions of **logical expert bytes**. This excludes Engram, model loading, traffic served or amplified by the filesystem, memory copies, verification and host work.

## Independent jobs

Each row has 12 distinct requests in the recorded order. Each answer includes a stop ID and fits 64 predictions. A fresh request starts a new process. A reused batch starts one process, computes its prefix once and rewinds before the next suffix. The [branch driver](../engines/loyal/pups/branches.cpp) kept 2,618 expert slots and continuous scoring. All 48 output score digests agree between fresh and reused runs.

| Queue | Exact / 12 | Of which correct declines | Reused prefix IDs | Fresh expert GB | Reused expert GB | Evaluated positions with reuse |
|---|---:|---:|---:|---:|---:|---:|
| [API migration with guide](PUPS-PROCEDURE.md) | 11 | 0 | 128 | 86.01 | 26.71 | 1,087 |
| [Current directory](PUPS-FACTS.md) | 12 | 0 | 192 | 81.20 | 17.70 | 768 |
| [Inventory with native schema](PUPS-SPECIALISTS.md) | 11 | 5 | 320 | 153.83 | 43.16 | 1,358 |
| [Short dsh requests, thinking off](PUPS-DECISIONS.md) | 9 | 4 | 374 | 147.02 | 33.06 | 938 |
| Total | 43 / 48 | 9 | | 468.06 | 120.63 | 4,151 |

These are **34 exact positive answers or proposals, nine correct declines and five failures**. A correct tool proposal is the endpoint. No tool ran. Requests have distinct prompt digests, but share templates, task families and failure modes. The mix weights each queue equally for illustration.

The fresh path evaluates 14,650 prompt positions. Reuse removes 11 copies of each prefix, leaving 3,496. Both generate 703 IDs. Each final prompt position produces the first ID, and the final stop is never fed back. The total is 3,496 + 703 − 48 = 4,151. A position in prefill and a position in feedback differ in cost.

**Use a matched control to isolate rewind.** Fresh runs used 2,701 slots for the first three families and 2,618 for dsh. They also differed in process lifetime and cache behavior. A closer control exists for 36 questions, omitting inventory. With one process per family and the same branch binary, slot budget and continuous scoring, zero rewind took 270.99 GB versus 77.47 GB with rewind. All 447 predictions matched by full-vocabulary digest over each response. This includes the effects of regrouping tokens at the prefix boundary.

### What changes when jobs are spread across machines?

For a complete queue the known cost above includes its exact cache history. We enumerated every assignment of these four queues to one through four workers. Each queue starts in its own fresh process even when two queues run in sequence on the same worker. The table gives the **smallest possible largest assignment** in logical expert GB, using the observed totals with hindsight. This is a balancing diagnostic, with no speed or latency interpretation.

| Inventory format and dsh effort | Exact / 48 | One worker | Two | Three | Four |
|---|---:|---:|---:|---:|---:|
| Schema, off | 43 | 120.63 | 60.86 | 44.41 | 43.16 |
| Schema, low | 44 | 128.66 | 67.80 | 44.41 | 43.16 |
| Compact, off | 43 | 99.25 | 50.76 | 39.48 | 33.06 |
| Compact, low | 44 | 107.28 | 58.79 | 41.09 | 41.09 |

With the schema and thinking off, one worker can handle API migration and the directory for 44.41 GB. The remaining two take inventory and dsh. A fourth slot separates the smaller queues and leaves inventory as the largest. With compact inventory and low effort, the directory plus inventory fit below the 41.09 GB dsh load. A fourth slot may still change elapsed time. The entire group shares any common uplink. The two inventory formats also miss different cases. The rows are sensitivity checks on the same jobs.

### What if each worker takes three jobs from every queue?

Hold the documented prefix boundaries fixed, launch a fresh private branch process for every worker and queue, and keep the original relative order. These assumptions imply 16 private prefills. They rule out importing a prefix from a different process, prewarming the expert cache, changing prefix lengths or exchanging mutable state. The [native code](../engines/loyal/pups/branches.cpp) processes the prefix before any suffix. At identical slots, arithmetic and input, the prefix fills repeat.

The first worker gets jobs 1, 5 and 9 under round robin. Only its first suffix has the recorded starting history. If workers get contiguous blocks of three, the first worker's entire block has the recorded history. Count the repeated prefixes and those known suffixes, including feedback. **Set every other suffix to zero reads** for a lower bound. Never prorate warm reads or reuse the original per-job deltas after changing the preceding cache history.

| Workload | Whole queues GB | Four copies of each prefix GB | Round robin floor GB | Contiguous floor GB |
|---|---:|---:|---:|---:|
| Schema, off | 120.63 | 124.89 | 134.22 | 148.29 |
| Schema, low | 128.66 | 124.03 | 133.35 | 148.14 |
| Compact, off | 99.25 | 100.05 | 107.68 | 119.28 |
| Compact, low | 107.28 | 99.19 | 106.80 | 119.12 |

Under these assumptions the split adds 3,042 prompt positions with the native schema or 2,274 with compact inventory. The contiguous lower bound exceeds the complete workload in all four cases. For round robin with compact inventory and low effort the bound is inconclusive. The split runs have no measured completion counts. A larger workload can still finish sooner when parallel resources are available.

## Several proposals for a single job

The [reducer](../references/loyal_swarm/replay.py) normalizes only restricted syntax, without the expected answer. Each lane is a different prompt to the same frozen model. A strict majority of all assigned lanes must propose the same normalized result. Invalid output gets no vote and leaves the denominator intact. An explicit decline can win. Grading follows selection. The any-correct column uses the key after the fact to count jobs with at least one correct candidate.

| Panel | Lanes | Jobs | Correct positive | Correct decline | Wrong positive | False decline | Unresolved | Any correct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| API migration | 4 | 12 | 3 | 0 | 1 | 0 | 8 | 11 |
| Inventory | 3 | 12 | 6 | 5 | 0 | 1 | 0 | 12 |
| Inventory transfer | 3 | 6 | 1 | 3 | 0 | 2 | 0 | 5 |

* **Migration.** The guide, brief and compact prompt all proposed the same incorrect permutation for `route`. The minimal prompt failed formatting. The majority preserved the callee and the multiset of actual arguments. It changed which value each parameter received. The [binding checker](../references/loyal_memory/procedure.py) caught it. The guided arm alone reached 11/12. For these pure positional permutations, binding alone produces 12/12 with zero model calls. The checker assumes known signatures and side-effect-free arguments.
* **Inventory.** On `ignore_bin`, the compact prompt succeeded but the clarified and schema prompts both declined. The majority corrected the compact arm's miss on `correction` and introduced a miss on `ignore_bin`. Each single arm and the majority reached 11/12.
* **Transfer.** On `new_bin`, only the clarified prompt accepted the valid change. On `new_limit`, all three declined. Each prompt correctly declined the three negative controls. Count the three paired correction and negative families together when reasoning about transfer.

### Charge the work that produced the decision

For a serial comparison, stop issuing proposals as soon as the existing majority cannot be overturned. Migration runs guide, brief, compact then minimal. Inventory runs compact, clarified then native schema. Early stopping is simulated from fresh per-request costs. The full assignment and early strategy produce identical decisions by construction.

| Panel | Full fresh calls / GB | Early serial fresh calls / GB | One relevant fresh arm, correct and GB |
|---|---:|---:|---|
| Migration | 48 / 241.83 | 44 / 225.90 | Guide 11/12, 86.01 |
| Inventory | 36 / 284.58 | 26 / 156.72 | Compact 11/12, 63.84 |
| Transfer | 18 / 139.60 | 14 / 90.67 | Compact 3/6, 31.73 |

On inventory the three complete reused batches cost 90.27 GB. Processing only the first two as full reused batches and asking the native schema in a fresh process for each disagreement costs 73.08 GB. This charges all 26 calls. The compact batch alone took 21.78 GB for the same total number correct. The transfer probes lack reused runs.

### Check the baseline outside its selection group

Choose the single prompt with most exact development responses. Break ties with lower observed fresh expert bytes, then fixed arm order. Compare with the majority on separate examples. The choice code cannot use the evaluation grades. These are **retrospective group splits** on previously published fixtures. They provide no prospective holdout or independent benchmark.

| Development → evaluation | Selected single | Single correct / GB | Majority correct / GB | Paired changes |
|---|---|---:|---:|---|
| Eight two- and three-argument calls → four four-argument calls | Guide | 3/4, 29.42 | 0/4, 83.90 | Lost three, missed one together |
| Twelve inventory jobs → six transfer probes | Compact | 3/6, 31.73 | 4/6, 139.60 | Gained one, missed two together |

The inventory transfer gain costs an extra 107.88 GB for one corrected decision. The clarified single arm reached 5/6 at 33.57 GB, but selecting that arm from transfer results would leak the evaluation. The [earlier specialist study](PUPS-SPECIALISTS.md) explains how the six probes were constructed after inspecting the original errors. There is no fresh evidence for a new specialist here.

## Reproduce and falsify

The [loader](../references/loyal_swarm/receipts.py) matches each selected cold response to recorded case identities and checks all available warm partners, score hashes, counts and expert-byte deltas. The tokenizer pass re-rendered 138 inputs and checked every reused prefix against actual token IDs. It decoded and checked all 114 available cold responses after trimming external whitespace. The 24 dsh entries retain only grades, sizes and digests. Their original [scoring harness](../references/loyal_memory/effort_reuse.py) checked the outputs. The replay cannot independently regrade those 24 from text. The 138 includes several views of the same jobs.

Run on isolated compute from the checkout. The default replay uses Python 3.11+ with SQLite FTS5. For the additional audit provide the pinned Loyal v2 tokenizer and chat template directory with tokenizers 0.22.2 and Jinja2 3.1.6. No weight files or native executables are read.

```sh
set -eu
out=$(mktemp -d /tmp/bonaire-swarm.XXXXXXXX)
expected=qualification/evidence/2026-12-21/loyal/swarm/replay.json
runtime-test -- python3 -B -m references.loyal_swarm.replay > "$out/replay.json"
cmp "$expected" "$out/replay.json"
runtime-test -- python3 -B -m references.loyal_swarm.replay --source "$SOURCE" > "$out/checked.json"
cmp "$expected" "$out/checked.json"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_swarm.py -v
```

A direct follow-up would run the same 48 inputs in both split orders on isolated compute and verify every score digest against its unsplit reference. A byte count below the calculated floor with identical prefix fills and first-block history would refute the accounting. For a live comparison after [separate admission](PUPS-ADMISSION.md), record actual jobs completed and independently verified, elapsed time including startup and shutdown, link bytes, storage reads, total device time, faults and thermal stops. Compare a single serial worker against three and four workers with the same accepted input and verification rules. Retain each local [branch state](PUPS-BRANCHES.md) within one trusted batch and exit after use. This lab replay authorizes no deployment.
