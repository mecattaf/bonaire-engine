# When should Pack of Pups use another worker?

**Start with one worker and a checkable answer.** First test whether a second approach fixes a failure. Then ask whether another PS4 gets the verified result sooner than running the same requests sequentially. Start extra consoles only for independent work that earns the cost of startup and shared network traffic.

## What we know about this checkpoint

[LoyalAI's model card](https://huggingface.co/LoyalAI/Pack-of-Pups) identifies the Qwen4-35B-A3B base. The [pinned Apache-2.0 v2 files](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) include the update to 22 attention projections. The published 65.3 MBPP+ and 70.4 BFCL v4 scores cover the earlier checkpoint. The card's H200 serving recipe and recommended sampling differ from the [preview CPU trial](https://github.com/mecattaf/bonaire-engine/blob/b7eb3d61520e1156c50cd2c50033b9183ab4aafb/engines/loyal/pups/trial.cpp), which consumes token IDs and returns up to 64 greedy predictions. It has no tool loop. Test its ability to produce a valid, useful answer separately from startup and numeric parity.

Each of the 40 layers combines the outputs of eight routed experts and a shared expert. Each **worker** needs the entire graph, its own sequence state and an external task. Four sessions can share immutable files. The NAS can distribute a revision, inputs and acceptance checks, record outputs and send verification work to compute. Keep console admission, thermal limits and shutdown under existing operator control.

[Loyal Research](https://loyal.ai/lab) formerly used the Conway name. Its MIT-licensed Automaton [planner](https://github.com/Conway-Research/automaton/blob/d8f816881fd24b6f5e3d616e59edec387a447667/src/orchestration/planner.ts#L263-L282) and [coordination tests](https://github.com/Conway-Research/automaton/blob/d8f816881fd24b6f5e3d616e59edec387a447667/src/__tests__/integration/multi-agent-coordination.test.ts#L58-L246) illustrate independent assignments, result collection and blocked dependencies. These sources document a design precedent. They establish no current Loyal app integration or PS4 result. [Kim et al.](https://arxiv.org/abs/2512.08296v3) found teamwork helped some decomposable tasks and hurt sequential planning under controlled budgets. Measure both classes here.

## How much work overlaps?

The [four Strix CPU reference traces](../qualification/evidence/2026-12-21/loyal/roles) cover one C reader example. Each role starts with the same 126 tokens and takes 48 greedy feedback steps. We counted a distinct key for every (layer, expert ID) pair. The last column is the smallest pairwise intersection divided by the corresponding union.

| Phase | Sum of four distinct counts | Union | Common to all four | Minimum pairwise overlap |
|---|---:|---:|---:|---:|
| Prompt with role instruction | 23,208 | 6,263 | 5,499 | 92.6% |
| Feedback alone | 13,354 | 5,629 | 1,306 | 42.3% |

At 850,688 bytes per record the four prompt sets total **19.74 GB when summed and 5.33 GB after removing duplicates across workers**. A NAS page-cache hit can spare storage work. Each NFS client still needs its own copy on a local miss. These are distinct-key counts. Actual fills include evictions. The separate [native CPU experiment](../qualification/evidence/2026-12-21/loyal/native/final.json) counted 28,168 prompt fills and 9,280 feedback fills at 2,701 slots. That is 41.12 MB per feedback position. If all those feedback bytes crossed one gigabit uplink, four workers at one position each per second would require 164.5 MB/s before overhead, beyond 125 MB/s. Measure client cache hits, actual NFS bytes and contention before sizing a team. Engram accounted for just 46.64 MB of logical reads across all 788 positions.

The first 64 tokens alone touch 4,116 distinct keys. Reusing the first complete 64-token chunk for four branches saves 192 prompt positions. With cold caches, three extra passes would read 10.50 GB of expert records. Later reads and snapshot memory can offset this saving. Compare one worker reusing its prefix, four separate cold sessions, and independent consoles with concurrent versus staggered prefill. Keep the token prefix and chunk boundaries identical. The [indexer](PUPS-INDEX.md), KV, recurrent state, convolution rings and lexical history must all agree. Reuse only identical prefix tokens with a matching template, model and execution configuration. A role suffix can diverge after that boundary.

Reproduce the overlap table from the repository root on compute using the checked-in Python reference traces. They predate the native implementation. Near ties can change individual selections across implementations.

```sh
runtime-test -- python3 -B - <<'PY'
import json
from itertools import combinations
from pathlib import Path

root = Path("qualification/evidence/2026-12-21/loyal/roles")

def read(name):
    rows = (root / (name + ".jsonl")).read_text().splitlines()
    return [{(layer, e) for layer, ids in enumerate(json.loads(row)) for e in ids}
            for row in rows]

prefix = read("prefix")
print(len(prefix), len(set.union(*prefix[:64])), len(set.union(*prefix)))
prompts, feedback = [], []
for name in ("implement", "review", "test", "design"):
    ids = json.loads((root / (name + ".json")).read_text())
    rows, n = read(name), len(ids["suffix_ids"])
    assert len(rows) - n == len(ids["generated_ids"]) == 48
    prompts.append(set.union(*prefix, *rows[:n]))
    feedback.append(set.union(*rows[n:]))
for group in (prompts, feedback):
    overlap = min(len(a & b) / len(a | b) for a, b in combinations(group, 2))
    print(sum(map(len, group)), len(set.union(*group)),
          len(set.intersection(*group)), round(100 * overlap, 1))
PY
```

## What happened on twelve development questions

[The fixture](../references/loyal_choices.py) covers byte arithmetic, programming, cache state and workflow dependencies. Each question has four options with one correct answer. The program rotates the options and changes only the final instruction in four ways. There is no abstention option in the prompt. Scoring can abstain if fewer than three of the four normalized votes agree. All runs used the Strix CPU lab, the same checkpoint and a one-token answer with thinking off.

The [192-run panel](../qualification/evidence/2026-12-21/loyal/cycles/decision.json) includes all four rotations and all four wordings on every question. The [raw scores](../qualification/evidence/2026-12-21/loyal/cycles/decision.jsonl) cover 19,728 prompt positions and 899.83 GB of logical expert reads from independent cold processes. Repeated prompts could benefit from [prefix reuse](PUPS-SNAPSHOT.md). The [earlier 48-run diagonal](../qualification/evidence/2026-12-21/loyal/cycles/choices.json) reproduced all normalized greedy decisions and expert byte counts with a separate lab binary.

| Decision from a single prediction | Correct / 192 | Outside A–D | Original wording and order |
|---|---:|---:|---:|
| Literal first token | 70 | 52 | 5 / 12 |
| Highest of the four letter logits | 87 | 0 by construction | 6 / 12 |

An invalid first token may begin a valid explanation. A forced choice obscures that failure. Letter B won 94 of the 192 forced choices, even though each letter was correct exactly 48 times. The questions are development examples and the repeated decisions are correlated. Never use 192 as the independent sample size.

| Four-way grouping | Groups | Correct candidate existed | Accepted | Correct among accepted | All wrong and unanimous |
|---|---:|---:|---:|---:|---:|
| Vary wording, greedy | 48 | 24 | 28 | 16 | 6 |
| Rotate answers, greedy | 48 | 32 | 13 | 10 | 2 |
| Vary wording, forced | 48 | 27 | 39 | 19 | 15 |
| Rotate answers, forced | 48 | 43 | 16 | 12 | 3 |

The two groupings reuse the same runs. A correct candidate is an oracle upper bound, since the selector cannot see the key. Use a checker when possible. The [arithmetic experiment](PUPS-SNAPSHOT.md#a-calculator-turn) shows one bounded tool call can make the answer verifiable. Four same-order voters had shared errors. Priority goes to task decomposition, verifiers and reusing exact inputs before adding more samples.

A separate [dense pair](../references/loyal_dense/choices/README.md) tried the original ordering and wording with each model's dense chat protocol. Loyal 6GB and CHiPS agreed on all twelve winners and both scored five. This test has no power to establish general coding superiority or equivalence.

To reproduce the panel, use the native lab setup and a fresh output directory on compute. Run from the repository root with the pinned tokenizer installed.

```sh
runtime-test -- python3 -m references.loyal_choices "$work/native/test-pups" "$work/source" "$work" "$out/choices.json"
runtime-test -- python3 -m references.loyal_panel "$work/native/test-pups" "$work/source" "$work" "$out/decision"
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_panel.py
```

## Twelve approaches with one unchanged model

Use a small, objectively scored task first. Given a specification, a short reader and four candidate repairs, return one option ID or `?`. Include a fifth option for no valid repair and test it separately from abstention. Keep the specification and options first. Change only the final instruction. Rotate option order across tasks, hold it fixed across variants of a given task, and test order sensitivity separately. Repeating identical greedy prompts is a reproducibility check.

| Variant | Instruction before the common output requirement |
|---|---|
| 1 | Choose the repair that meets the specification. |
| 2 | Derive the condition a valid result must satisfy. Pick the repair that enforces it. |
| 3 | Check the first and last legal records and the next record beyond the end. |
| 4 | Try to find a counterexample to each candidate. |
| 5 | Trace the arithmetic using the actual types and units. |
| 6 | Check what happens when the source provides fewer bytes than requested. |
| 7 | Follow the error paths. Determine whether a failed read can expose stale data. |
| 8 | Identify the strongest remaining alternative and try to disprove it before choosing. |
| 9 | Work backwards from the consumer's assumptions to the required checks. |
| 10 | Compare each candidate against a simple reference implementation. |
| 11 | Apply one validated checklist from a different development case. |
| 12 | Use one worked example with different data and a different option order. |

Variants 10–12 need supplied material. Include it in the prompt budget and screen it for answer leakage. A role only earns a place if its answers fix failures the other roles miss. The [earlier four roles](PUPS-REPLICAS.md) generated different kinds of text, so their outputs cannot be voted on. For a real patch, ask one worker to propose the change, another to supply boundary inputs, a third to look for failure cases, then give one owner the validated findings. Keep a single writer. A critic who needs the patch must wait for it.

## A small, paired trial

1. **Screen on compute.** Use four development problems covering distinct failure modes. Twelve variants cost 48 calls. Freeze four complementary instructions, a single best baseline, the answer parser and the selection rule before opening the test split. Include easy controls and tasks that require a sequence of dependent decisions. Keep related mutations and paraphrases in the same split.
2. **Compare on fresh tasks.** Start with 12 distinct held-out problems. For each, allow one baseline call of up to 64 predictions and four independent calls of up to 16 each. Use the first 16 predictions of the baseline run to score its short version too. This comparison costs 60 calls. For tiny outputs, count actual tokens, including repeated prompts and examples. A common generation ceiling alone does not equalize compute. Measure total processed positions, elapsed time and logical reads. Compare against a sequential four-call strategy using visible feedback within the same limits before claiming a benefit from collaboration.
3. **Select without hidden answers.** Reject malformed outputs. Use visible examples to eliminate failing candidate IDs. Take a strict majority of all four votes for an eligible ID, otherwise abstain. Score against a separate, hidden reference after selection. Report the single best frozen variant, selected answer, any-correct upper bound, abstention rate and unique fixes. A large gap between selected accuracy and the any-correct upper bound points to selection trouble. [EvalPlus](https://arxiv.org/abs/2305.01210v3) illustrates how inadequate tests can misrank coding systems.
4. **Separate content from hardware.** Replay exactly the same four requests sequentially and concurrently after each original console passes [individual qualification](../qualification/run-cards/original-2013-headless.md). Rotate assignments across consoles and alternate run order. Separate cold launches from warm runs. Compare elapsed time to a verified result, startup and shutdown, network traffic, memory, peak temperatures, refusals and total console time. Include incomplete jobs in the operational denominator. A thermal stop ends the trial. A serial Strix result cannot predict contention or authorize a console trial.

Keep one record per task and method with checkpoint, engine, prompt and verifier revisions, token IDs, limits, output, stop reason, validation result and resource counts. Distinguish invalid answers, abstentions, wrong choices, infrastructure failures and admission refusals. Publish only synthetic fixtures or approved, sanitized data.

### How to move a task down the cost ladder

A stronger model can develop the procedure. Run the cheaper method in parallel with established review on new cases, compare against independent checks, and move fully specified operations such as multiplying record counts into tested code. Keep unverified tasks with the reviewer. Separate model reliability on completed jobs from end-to-end success per request.

For a fixed task class and frozen method, a simple starting estimate with a uniform prior is `Beta(1 + passes, 1 + failures)`. Count one verified decision per independent task, even if twelve workers attempted it. For illustration, after 12 successes in 12 trials the posterior fifth percentile is only `0.05^(1/13) ≈ 79.4%`. Reaching 90% on that measure takes at least 28 straight successes. This assumes comparable independent tasks. It is an illustration, never a device admission rule. Track paired wins and losses against the baseline. Use a fresh confirmation set after tuning. Keep a rollback path if a new skill, model revision or task mix changes performance.

## What to improve before training

* **Distill a procedure into text.** [Tomasz Tunguz](https://tomtunguz.com/the-pi-agent-skill-distillation/) describes a stronger model writing short skills for a local model. [SKILL-KD](https://arxiv.org/abs/2607.28048v4) compares a failed student attempt with a successful teacher attempt. Extract one reusable rule, test it on fresh cases and check previous successes for regressions. For this reader, a useful rule is to check index bounds, widen *before* multiplication, and publish a record only after exact length and verification. Keep only relevant instructions in the prompt.
* **Optimize prompts against test feedback.** [GEPA](https://arxiv.org/abs/2507.19457v2) provides a precedent for refining procedures from failures. Keep a versioned shortlist by verified success and cost. Reject changes that merely memorize an option label or add excessive prefill.
* **Consider a separate adapter only as a future model experiment.** [LoRA](https://arxiv.org/abs/2106.09685v2) can freeze the files while changing effective projections and routing. A rank-eight FP16 update takes `2 × 8 × (input + output)` bytes per matrix. For the ten [full-attention output projections](../engines/loyal/pups/graph.h) of shape 4,096 to 2,048 that is 983,040 bytes total. Applying it to the three matrices of every routed expert instead takes 1,258,291,200 bytes. Both estimates exclude metadata, training state and execution cost. [QLoRA](https://arxiv.org/abs/2305.14314v1) studied a different 4-bit format. It supplies no drop-in training recipe for these ternary codes, rotations and scales. No merging, requantization or adapter loading is part of this plan.
* **Keep reinforcement learning separate.** [GRPO](https://arxiv.org/abs/2402.03300v3) updates a policy from grouped samples. Choosing among fixed prompt variants using verified outcomes only changes dispatch. Training would need a separate approved target, repeatable rewards resistant to test leakage, genuinely varied rollouts and independent regression checks. Deterministic greedy duplicates supply no useful within-group reward contrast. None of the cited papers measures this specific checkpoint on PS4.
