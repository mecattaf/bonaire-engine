# Do previous roles predict useful experts?

**The three earlier roles helped a little when their counts influenced which fetched experts to keep.** For the fourth role the profile saved an average 80 reads, or 68 MB, beyond a change in replacement policy alone. Preloading a fixed list wasted reads. The result comes from four versions of one C exercise. It does not show transfer to a new codebase, the short directory questions, or a PS4 speedup.

## The paid four-job comparison

The [replay](../references/loyal_memory/profiles.py) charges one shared 126-token prefix and runs four role prompts with 48 feedback positions each, in all 24 orders. The first three jobs use continuous scored admission. Trial arms diverge just before the final role instruction. They inherit exactly the same 2,618 resident slots and scores. The profile uses only the 144 feedback positions of the three completed jobs. It excludes every prompt and every position of the final job. No lookahead, extra expert slots or speculative reads are needed.

| Policy for the fourth role | Mean fourth-role feedback reads | Mean all four jobs, including prefix |
|---|---:|---:|
| Continue scoring throughout | 2,365.1 | 20,382.5 |
| Score prompt, switch to global LRU on first feedback | 2,278.4 | 20,295.8 |
| Same switch, double previous scores before prompt | 2,257.1 | 20,274.5 |
| Same switch, profile the most recent role’s feedback | 2,220.8 | 20,238.2 |
| Same switch, profile three roles including their instructions | 2,220.6 | 20,238.0 |
| **Same switch, profile three roles’ feedback only** | **2,198.3** | **20,215.7** |
| Same switch, shift the feedback profile by 128 expert IDs within every layer | 2,283.1 | 20,300.5 |

The shift keeps each layer’s count distribution while breaking expert identity. The comparison with a pure switch isolates the profile’s contribution. It saves 44–135 reads in all 24 orders, averaging **3.51% of the final feedback**. The combined profile and switch save 166.75 reads against continuous scoring, **7.05% of the final feedback and 0.82% of total reads**. The orders reuse the same four traces. They show order sensitivity, not 24 independent replications. Holding a fixed feedback bias throughout generation helped 17 of 24 orders against continuous scoring and hurt the implementation role on average.

The sequence implement → review → test → design costs 20,622 reads with continuous scoring, 20,458 with only the final switch and 20,412 with the feedback profile and final switch. The [earlier branch control](../qualification/evidence/2026-12-21/loyal/memory/branches.json) switched on the **first** role’s feedback. The existing [native policy replay](../engines/loyal/pups/replay.py) reproduces its 22,127 reads exactly. The alternative policies here are simulated.

## What the useful profile does

For each of 40 layers count every observed top-eight ID during the earlier feedback. Each counter can reach 144, so 10,240 unsigned bytes suffice for this experiment. Keep separate IDs for each layer. With the [cache’s half-life](../engines/loyal/pups/experts.h) of 12.271875 positions let `d = 0.5 ** (1 / 12.271875)`. Before the fourth prompt, add `count / (144 × (1 − d))` once to each existing score. This is the expected decayed count at a constant request rate. It decays during the new prompt. Only already resident or currently requested records can gain admission. The switch then orders residents by score and lets new feedback update a single global least-recently-used queue.

## Cold check with shared prefill removed entirely

Each role starts with zero residents and scores. Its 22–25 instruction tokens form one chunk, followed by 48 one-position requests. Each prior comes from the other three roles. Their collection cost is treated as sunk in this check. Across the four roles, each policy in the table incurs 9,782 instruction reads before the feedback counts below. These isolated jobs model a cold bank after a prefix restore.

| Role | Plain LRU | Continuous scores | Score then LRU | Feedback profile then switch |
|---|---:|---:|---:|---:|
| Implement | 2,690 | 2,644 | 2,555 | 2,526 |
| Review | 2,387 | 2,442 | 2,345 | 2,309 |
| Test | 2,427 | 2,437 | 2,352 | 2,301 |
| Design | 2,181 | 2,255 | 2,073 | 2,037 |
| **Feedback total** | **9,685** | **9,778** | **9,325** | **9,173** |

Across the four cold jobs, including their instructions, the profile and switch need 18,955 records (16.125 GB). The switch alone needs 19,107 (16.254 GB). An offline policy that knows the future retains the records needed soonest, allowing one-use reads to bypass the cache. It reaches the absolute cold floor of 16,955 distinct records summed across jobs. A different oracle that chooses the best *fixed* list per job requires 17,189 reads with initial fill.

### Why a fixed list disappoints

For the fixed-list test rank records by number of grouped accesses across the other roles’ instructions and feedback. A layer needs only one read per selected expert within a prompt chunk. Pin the top 2,618 records, using ID order to break ties. Other records always run from scratch. Although only 1,520 of the 16,955 distinct held-out records were unseen in training, 1,916 of 10,472 preload slots went unused. Four paid preloads cost 10,472 reads, followed by 18,709 misses. **29,181 total reads** cost 24.824 GB. Loading a chosen record only on first demand still costs 27,265 reads. This is why even high overlap can give a poor replacement policy.

## Limits and reproduction

[Results](../qualification/evidence/2026-12-21/loyal/profiles/study.json) count logical expert reads at 850,688 bytes each. Physical disk traffic, NFS cache hits, CPU cost and elapsed time remain unknown. The comparisons are exploratory. Verify the policy against fresh mixed tasks before deployment. An identical common prefix still influences hidden state and generated text even when removed from the profile.

The [fixture](../qualification/evidence/2026-12-21/loyal/profiles/routes.jsonl) stores only the native top eight for each layer in position order. Its first 126 rows represent the shared prefix once. To regenerate it, supply the matching full native rank and result directory. The exporter checks the [original rank digests](../qualification/evidence/2026-12-21/loyal/native/final.json), reconstructs layer-major chunks and checks each post-prefix full ranking against the [independently split controls](../qualification/evidence/2026-12-21/loyal/cycles/snapshot.json). The first command alone replays the public fixture. It also checks the offline oracle against exhaustive tiny schedules and tests that changing held-out and prompt routes cannot alter a feedback-only prior.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_profiles.py -v
work=$(mktemp -d /tmp/pups-profiles.XXXXXXXX)
runtime-test -- python3 -B -m references.loyal_memory.profiles "$work" --native "$MATCHED"
cmp "$work/routes.jsonl" qualification/evidence/2026-12-21/loyal/profiles/routes.jsonl
cmp "$work/study.json" qualification/evidence/2026-12-21/loyal/profiles/study.json
```

## Native check on one order

The [mock Jaguar build](../engines/loyal/pups/profile_lab.py) ran the actual weights for implementation, review, test and design in that order. The [recorded batches](../qualification/evidence/2026-12-21/loyal/profiles/native.json) match the trace predictions exactly. Continuing scores required 20,622 reads in the [baseline](PUPS-BRANCHES.md). Switching only the last answer to LRU required 20,458. Adding the first three answers’ observed frequencies before the final suffix required 20,412. This last change saves 46 records, or 39.13 MB, over switching alone. The counters use 20,480 bytes to cover the maximum bounded batch. No prefetch runs on the prediction. All full-vocabulary and continuation ranking digests matched. The profile code is compiled only into the dedicated test program.
