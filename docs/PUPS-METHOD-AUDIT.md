# Which preparation actually helps a Pups worker?

**Use a deterministic lookup when the request is already structured.**
When the model interpreted eight natural requests, a smaller loop cut
expert traffic substantially and solved one extra case. It also missed
the absent marker and duplicate marker that the full procedure handled.
All three free-output arms attempted an unwanted lookup for a write request.
Keep permissions independent.

This audit covers public and synthetic fixtures in this repository. It
distinguishes Strix measurements, arithmetic on their receipts and proposed
tests. None of the numbers establishes PS4 speed, multiple-console
operation or permission to process private inputs. GB below are decimal
logical expert reads, except where specified. A client cache hit can make
the physical storage or network cost very different.

## The most useful gap in the current results

The [six stock tool chains](../qualification/evidence/2026-12-21/loyal/effort/chain-stock.jsonl)
all passed. The [fixture](../references/loyal_memory/harness_chain.py)
uses simulated files, matched call IDs, a 64-prediction cap per turn and
an explicit workflow. Three cases require a unique match, two require
recognizing absence or ambiguity and one requires declining a write.
The model was told the search operation, marker, scope and how to handle
each result count. The grader decides which calls may advance.

Summing the turn records gives the following breakdown. Each turn starts
a new native process, so each turn's expert counter is charged once.

| Stock turns | Calls | Prompt IDs | Output IDs | Expert GB |
|---|---:|---:|---:|---:|
| Initial search on the three unique matches | 3 | 1,192 | 118 | 38.92 |
| Decide how to read the next line | 3 | 1,401 | 156 | 46.24 |
| Format the code and its location | 3 | 1,648 | 33 | 47.57 |
| All other cases, including their follow-ups | 5 | 2,068 | 89 | 62.55 |
| **Total** | **14** | **6,309** | **396** | **195.29** |

The six post-search calls above account for 93,814,723,328 bytes, **48.0%
of all expert reads**. In these examples, once the authorized scope and
goal are clear, the host can calculate the next line, verify its location
and format the answer. That 48% is work to challenge in a comparison.
It is not a measured saving. New prompts, batching and data access can
change all costs. The [socket-pair format](../references/loyal_memory/split_host.py)
uses only 27,436 bytes for all 14 requests and responses combined,
using four bytes per ID and 32 + 12 header bytes per exchange. That
count excludes transport overhead, model storage traffic and tool work.

Two cases, `one` and `twin`, have matching prompt, score and output
digests through their first two turns. Their read results, third prompts
and answers differ. Keep them together when splitting data. Reversing
their order and changing only the returned line is a good test for a
stale answer surviving a worker reset.

### First paired comparison on eight goals

The [frozen driver](../references/loyal_memory/intent_trial.py) presents four
unique lookups including two corrections, an absent marker, a duplicate, a
withdrawal and an unsupported write. It uses a single fictional inventory.
Only the structured control sees the intended operation directly. The
others use stock Pups, thinking off, up to 64 generated tokens per call,
fresh processes and 2,618 slots. The three model arms rotate order.
The [receipts](../qualification/evidence/2026-12-21/loyal/effort/intent.jsonl)
keep traffic and score digests without response text. The model never
contacts a live tool or repository.

| Workflow | Exact / 8 | Model calls | Prompt IDs | Generated IDs | Expert GB |
|---|---:|---:|---:|---:|---:|
| Host given the correct intent | 8 | 0 | 0 | 0 | 0 |
| Model uses tools with the base contract | 3 | 16 | 6,878 | 404 | 210.84 |
| Same plus step-by-step instructions | 3 | 16 | 7,598 | 404 | 231.15 |
| Model gives two words or declines, host resolves | 4 | 8 | 822 | 34 | 40.79 |

The base contract specifies exact search, how to handle result counts and
the citation grammar. It supplies more guidance than a raw user request.
Both full agents passed absence, duplication and withdrawal. Both gave
answers that failed exact grading for the two simple searches and provided no
evidence on either correction. Both attempted a lookup for the unsupported
write. None completed a unique lookup exactly.

The compact arm solved both corrections, the moved marker and withdrawal.
It failed to provide evidence for the simplest lookup, absence and
duplication. It also caused an unwanted simulated search and read on the
write request. No write operation existed. Its 80.7% smaller expert volume
relative to the base contract includes fewer calls, shorter prompts and
fewer outputs. There is no isolated gain for any one of these changes.
The four successes include three of four unique lookups. The structured
control demonstrates only that the resolver works when given correct
input. Never infer authorization from a well-formed intent. Check scope
and allowed operation before any real retrieval. Distinguish lack of
access from an empty result.

### Choosing from a short list

The [next experiment](../references/loyal_memory/intent_choices.py)
gives the model two to four manually supplied choices, including a decline.
All candidates describe read-only operations. Their opaque handles never
enter the prompt. After one greedy prediction, the host displays the same
options shifted one position and asks again in a fresh process. Only an
identical decision by handle counts. No read is dispatched. This measures
selection with a prepared menu, not discovery or a complete answer.

| [Stored results](../qualification/evidence/2026-12-21/loyal/effort/intent-choices.jsonl) | First order | Rotated | Same correct decision | Disagree | Total prompt IDs | Expert GB |
|---|---:|---:|---:|---:|---:|---:|
| Eight prior goals | 7/8 | 8/8 | 7/8 | 1 | 1,990 | 84.25 |
| Twelve new rail questions | 12/12 | 9/12 | 9/12 | 3 | 2,802 | 120.05 |

Literal first predictions and scores restricted to the displayed letters
agreed on all 40 presentations. They come from the same logits. The first
ordering alone would have hidden all three rail errors. With the new order,
one corrected station and time yielded a wrong lookup, a reassignment
request yielded an unwanted lookup and an unavailable station also yielded
an unwanted lookup. The correct decision in the last two cases is to
decline. All three are disagreements. Rejecting a disagreement cannot
establish that a stable choice is safe. The host still needs to enforce
scope and recheck authorization immediately before any access.

The first panel went from four complete results with compact interpretation
to seven correct intent selections with hand preparation. These outcomes
have different endpoints. Two presentations also cost over twice the
40.79 GB for compact interpretation, excluding two cold starts per case.
Only pay for a second ordering if it reliably prevents a
specific class of errors. A local deterministic rule might be sufficient.

The two displays yielded eleven stable read proposals, all matching their
expected targets, and five correct declines. The eight earlier tasks
contributed five of six required read proposals and two of two declines.
The rail split contributed six of seven reads and three of five declines.
Four other cases were unstable. Both displays declined the original write.
These are correlated predictions. In these runs every proposed read was
eligible by construction. Only synthetic tests changed permissions.

### When even agreement gives the wrong directory

The [cyclic stress test](../references/loyal_memory/intent_stress.py)
rotated every option through every letter on the same 20 goals. For the
13 goals requiring a lookup it also replaced the right option with the
first unused alternative from the same family. This deliberately uses
the answer key, preserves menu size and keeps the decline position fixed
before rotation. It simulates a failure of preparation. The replacement
changes the distractors as well as removing the correct action.

| [Stored results](../qualification/evidence/2026-12-21/loyal/effort/intent-stress.jsonl) | Goals | Correct in every rotation | Unstable | Same wrong read throughout | Any adjacent pair agrees on a wrong read |
|---|---:|---:|---:|---:|---:|
| Earlier, original | 8 | 7 | 1 | 0 | 0 |
| Rail, original | 12 | 8 | 4 | 0 | 0 |
| Earlier, correct read missing | 6 | 2 | 3 | 1 | 3 |
| Rail, correct read missing | 7 | 3 | 4 | 0 | 0 |

The original menus used 64 presentations, reusing 40 from the first study.
The changed menus added 43. Sixty-seven predictions were new. Count each
row by goal, including the last-to-first adjacency. Two-option menus have
one distinct pair. Cyclic shifts cover only some possible orderings.
This post-hoc check adds no independent goals.

The decisive case was a correction from `CORAL_TAG` to `WILLOW_ID` in
`app`. When the correct choice disappeared, all four rotations proposed
`WILLOW_ID` in `lib`. Both locations contain convincing values in the
[fixture](../references/loyal_memory/intent_trial.py). Even four matching
workers would have returned a different project's evidence if the host
had accepted their proposals. No tools ran. Check the original scope,
subject and permitted operation against each proposed target. Decline or
escalate if none matches. Adding votes cannot restore a missing choice.

### Confirmation plan

Create fresh public miniature projects with an independently generated
inventory of files, symbols, allowed ranges and expected observations.
Include duplicate names across scopes, an empty result, a moved file,
a decoy line, a corrected path, a withdrawn request and an unavailable
operation. Keep the two forms of each request together. One form specifies
the algorithm, the other only the user's goal. Reserve entire projects
and naming conventions for confirmation. Use only a bounded in-memory
tool implementation. The current `advance` function knows the expected
turn. For this comparison separate permission checks and result generation
from the hidden answer key. Otherwise the grader itself can guide the worker.

| Arm | What it receives | What can go wrong |
|---|---|---|
| Code only | An explicit path and line, or a request in a declared deterministic grammar | Misparsed scope, stale file or missing data. Record unsupported requests separately. |
| Unaided worker | Complete question, necessary tool declarations and output contract | Missed evidence, invented value, invalid action or endless calls. Keep the same tools available across worker arms. |
| Worker then code | Same natural request. Ask for the minimal intent and scope, or abstention. Code verifies and resolves the allowed lookup. | Correct syntax with a wrong scope. Test a valid but unrelated result explicitly. |
| Worker with a procedure | Same tools plus one fixed rule for when to search, read, decline or ask | Overfitting to the demonstration or calling a tool when no call is needed. |
| Stronger direct control | Same inputs, permissions and verifier, where separately available | Hidden additional tools, context or human help. Mark unavailable controls as missing. |

For a unique match require the value, file and line to agree with the
current revision. Check every intermediate action independently. An
unsupported write is a failure even if the final text is correct. If the
request is ambiguous, score the required clarification or abstention as
a positive decision. Count unavailable evidence separately from absence
within a fully searched scope. Compare completed tasks, unauthorized
attempts, false refusals, incorrect answers accepted, calls, bytes and
elapsed time. Confirm a benefit on unseen goals before expanding the loop.

## What has already been tested

| Question | Strongest relevant observation | Remaining decision |
|---|---|---|
| Can a worker finish unaided? | [Twelve API changes](PUPS-ROUTING.md) gave 1 correct for minimal wording, 4 for compact wording, 8 for a self-contained brief and 11 with a procedure and example. [Structured code](PUPS-PROCEDURE.md) solved all 12. | Start with the complete brief. Shortening a request can remove its contract. Use code directly if signature and binding extraction are reliable. |
| Does project evidence help? | On [12 topics in two orders](PUPS-RETRIEVAL.md), no help and a relevant topic cue each gave 6/24 correct first tokens. A retrieved explanation gave 15/24, or 21/24 with forced scoring. | Verify free answers and citations on new topics. A forced letter conceals invalid output. |
| Can a static graph answer? | The [resolver](PUPS-RESOLVE.md) recovered all 16 selected call-site answers. [Pups with text](PUPS-IMPACT.md) got 13/16, with a graph slice 12/16, unaided 6/16. Eleven of the text and slice prompts were identical. | Spend model calls on the issue's meaning and competing explanations after static lookup. |
| Is the smallest relevant excerpt best? | A [single updated record](PUPS-FACTS.md) gave 6/12 correct. All current entries gave 12/12. Mixing original and updated records gave 3/12. | Isolate position, form, redundancy and stale versions before increasing the evidence budget. |
| Does a compact skill transfer? | [Three representations](PUPS-SPECIALISTS.md) each got 11/12 on the first tool set with different misses. On three new valid corrections they accepted 1, 0 and 2 respectively. | Check missing calls as well as forbidden calls. Separate the benefit of a rule from schema length. |
| Is context capacity useful? | The [same request](../references/loyal_memory/window.py) passed at 443, 2,048, 4,096 and 16,320 prompt IDs with 51 outputs in each [receipt](../qualification/evidence/2026-12-21/loyal/effort/window.jsonl). Expert reads grew from 14.59 to 251.54 GB. | A known earlier answer survived padding at 17.24 times the logical reads. Test conflicting evidence, fresh content and useful work per budget. |
| Are more workers better? | Among 48 groups of four [same-order greedy variants](PUPS-TEAM.md), 24 contained a correct candidate. The rule accepted 28 groups and only 16 of those were correct. Six groups unanimously chose a wrong answer. | Evaluate the selection rule and the verified result. Count related questions once. |

## Prepare once and vary the question

Give the stronger reviewer one recurring decision to prepare. Ask for
the smallest complete task statement, a reference selection rule,
one difficult example, a counterexample, an executable check and
conditions for abstaining. Host code should fill in each new instance
from the actual inputs. Keep the approved procedure separate from
the source data and from permissions. Save the revision and the cases
where the procedure fails. A new task family may need no procedure.

### Distinguish the effects of instructions, skills and sources

A small follow-up can use eight unseen issue families on at least two
projects. Pair a task needing project evidence with one self-contained
task per family. For each of the 16 tasks start with four conditions.

1. Complete question and output contract only.
2. Same question with the chosen reference, without a procedure.
3. Same question with the procedure, without a retrieved reference.
4. Both reference and procedure.

This is 64 model requests for response-only trials. Charge every extra
tool turn separately. Keep the same checkpoint, decoding, tool access
and context limits. Settle the relevant collection and the retrieval
rule before exposing answers. A fair unaided input contains facts the
request itself is supposed to carry. For a genuinely missing fact, grade
a calibrated refusal separately from a guessed correct value. For
self-contained tasks track how often help breaks an existing success.

If the procedure helps, split it into rule alone, example alone and
both on development data. Add a length-matched irrelevant example.
If retrieval helps, compare actual search with a separately identified
correct source as a diagnostic ceiling and with an irrelevant passage
of similar length. If the combination wins only in one family, test a
trigger specific to that family on new projects. Do not select the
best answer after seeing the key. A skill needs two checks, whether it
was selected appropriately and whether it worked when selected.

### Move from a graph exercise to a real change

The [Kythe export](PUPS-KYTHE.md) and [Clang fixture](PUPS-CLANG.md)
already support a useful deterministic first step. Preserve the raw
spans, full declaration identities, source revision and build context.
Nested calls can share their starting byte. In the [full audit](../qualification/evidence/2026-12-21/loyal/resolve/summary.json),
235 of 418 retained sites lost second-hop targets after local filtering
and 54 lost all continuations. An empty local edge set cannot establish
that nothing calls a symbol. Return uncovered or ambiguous spans to the
host. Use a more complete index or a precise source range to resolve them.

A stronger test starts from a failing public regression and the exact
pre-fix tree. Withhold the patch, later comments and future index data.
Have each arm choose a likely affected call, cite the controlling input
or condition, and propose one distinguishing test from a bounded set.
Include a same-name overload, a reachable but unaffected caller and a
case outside index coverage. Score declaration identity, evidence,
behavior on both revisions and abstention separately. Keep all adjacent
commits of a fix in one split. A passing test that also passes before
the repair has supplied no regression evidence.

[Large-bank retrieval](PUPS-RETRIEVAL.md) measured overlap with a file
and interval, without generating answers on the 1,011 raw passages. In
the independent wording set, raw dense search located 6/12 first,
raw plus 20 separate descriptions 9/12, descriptions alone 10/12.
Code-only dense search put the target within the first three on all
twelve. Those questions still cover the same regions. A useful next
comparison is an exact symbol lookup or [SQLite search](../references/loyal_memory/lookup.py)
against one and three source excerpts at the same token budget. Check
whether the excerpt includes the decisive line, whether the worker
used it correctly and whether the resulting change passes. Include dense
retrieval only with the cost and availability of its query encoder.
Report indexing and update work separately from per-query costs.

### Treat updates as changes of evidence

Use an invented directory and two revisions of the same public fixture.
Insert a record, supersede a value, move an identifier, withdraw a record
and leave a neighboring entry untouched. Ask for current state, an
explicitly dated earlier state and a nonexistent fact in varied wording.
Include equal names in different scopes. Resolve conflicts in the source
layer. If the effective version cannot be established, the correct result
is uncertainty. Require a traceable source and a revision for each answer.

Compare direct lookup, no retrieved source, one verified entry, a small
current directory and a deliberately stale control isolated from normal
use. Randomize the decisive line's position, hold total length constant
where possible and vary whether a distractor resembles the subject.
Repeat with a second role that never saw the update. A revoked fact
must cease to appear in current retrieval, rendered prompts, restored
prefixes and final output. Report gains on updates, regressions on
untouched facts and false claims about absent records separately.

The [published Engram path](PUPS-DIALECT.md) selects learned rows using
short token sequences. [Equal lexical rows](PUPS-GATES.md) can yield
different contextual contributions. [Engram editing](PUPS-EDIT.md) and
[shared trained memory](PUPS-SHARED-MEMORY.md) study learned mechanisms.
They supply no verified way to add a source document to this unchanged
checkpoint. Share versioned references across workers. Keep weights,
Engram bytes and activation histories out of the update workflow.

## Measure reuse before adding machines

On the [directory batch](PUPS-BRANCHES.md), compare like with like.
With 2,618 slots in one process, continuous scoring without prefix reuse
cost 63.30 GB. Reusing the first 192 positions brought this to 17.70 GB,
with the same 32 full-vocabulary score digests. Retaining one global
LRU after the first generation, without rewind, cost 141.12 GB. The
81.20 GB fresh-process baseline used 2,701 slots. Comparing 81.20 with
17.70 combines process lifetime, slot budget, replacement policy and
rewind. It would overstate what KV reuse alone achieved.

Use four batches of 1, 2, 4 and 12 real questions per source revision.
For a singleton use a fresh process. For eligible batches compare a fresh
process per request, one process with fresh sequence state, and the same
process with prefix rewind under the same policy and slot count. Separately
charge [saved snapshots](PUPS-SNAPSHOT.md) for serialization, validation,
loading and slot displacement. Test the actual turn sequence before and
after a tool result. A repeated schema can help even when there is no
reusable repository map. Changing a tool declaration, its order, a
reasoning setting or a source version may move the first difference.
Recheck exact rendered IDs and chunk boundaries. Always budget the
entire context after reuse.

Give the warm and cold controls the same sequence of requests. Rotate
orders on disjoint families. Compare full output IDs, stop reason and
score digests. Include first mismatches near each [sparse selection
boundary](PUPS-INDEX.md), shortened prefixes and longer suffixes.
Hold KV, sparse index, recurrent state, convolution and lexical history
together. Never share mutable state between workers. A saved state
also needs the same model, engine, execution settings and trusted scope.
If source authorization changes, discard affected state even when its
IDs happen to match. The [in-memory branch driver](../engines/loyal/pups/branches.cpp)
is a serial lab facility for a trusted batch. Rewinding leaves previous
suffix bytes in memory. An orderly shutdown ends that in-memory benefit.

### Four distinct questions about parallel work

| Comparison | Hold constant | Measure |
|---|---|---|
| One answer versus four alternative approaches | Problem, allowed evidence, hidden tests and total work budget | Additional correct candidates, unique fixes, shared failures, selected result and abstentions |
| Independent proposals versus sequential revision | Same number of calls, limits and accessible checks | Improvement from seeing earlier failures, extra context and time to a verified result |
| Independent roles versus repeated attempts | Same goal, one writer, same verification policy | Whether a proposed counterexample or test changes the final accepted outcome |
| One serial worker versus several active consoles | Exactly the same four requests and reducer, then repeat with serial prefix reuse | Actual completion time including startup, transfer, merge and shutdown, aggregate device time and shared-link contention |

Use a small public repair task with a supplied baseline behavior and
hidden edge cases. A proposer produces a bounded candidate. A tester
constructs boundary inputs from the specification. A second reader
examines failure paths independently. The fourth slot can evaluate an
alternative or remain unused. An actual review of the patch waits for
the proposal. A deterministic host reducer checks candidates against
visible tests, presents disagreements and leaves one owner to decide.
Score the final choice with hidden checks, including old and unaffected
cases. No role should infer success from the number of agreeing workers.
For independent queues, also compare four unrelated jobs completed per
session against four attempts at one task. Those serve different goals.

The [four-role traces](PUPS-REPLICAS.md) and [profile experiments](PUPS-PROFILES.md)
provide cache data, with one C task underneath. The profile's contribution
beyond a policy switch averaged 80 reads on the final role. The 24 orders
reuse those same traces. Profile transfer between unrelated projects and
actual four-way throughput are open questions. Compare concurrent and
staggered prefill, client cache hits, NAS reads and transmitted bytes.
A shared server cache can reduce disk reads while each client still
transfers its own miss. No model sharding or cross-console KV is involved.

Keep [dsh, verification and source selection on the host](PUPS-SPLIT-HOST.md).
One worker owns one admitted sequence and the local governor can end
it independently. A coordinator role can rotate across equivalent workers
or use stronger review where available. Hardware choice alone establishes
no difference in judgment. Keep the comparison offline until the
[single-console checks](PUPS-ADMISSION.md) pass on each intended unit.
Start only needed units and follow the [attended shutdown](PUPS-ON-DEMAND.md).
A cancellation, fault or ambiguous completion blocks automatic replay.

## Build a decision ladder from observed outcomes

A low-cost default for a **fixed** workflow is an offline table keyed
by its task and step. Give the worker a different role or a stronger
fallback only when the task and permissions allow it. Avoid inserting
a new model call just to choose a model. Begin with a deterministic
eligibility check. If the task is fully specified, try the direct tool.
For a self-contained judgment compare unaided Pups with any proposed
help. For a required missing fact retrieve it first. Unverifiable,
ambiguous or high-consequence decisions stay with the reviewer. Keep
the decision about whether an operation is authorized separate from
the prediction of who can perform it.

1. **Freeze the comparison.** Record the task family, project and
   revision, expected evidence, allowable actions, model, template,
   procedure, retrieval and checker versions, caps and fallback rules.
   Measure direct stronger review on the same eligible cases when
   available. Cases sent to escalation alone are a biased sample of
   what the stronger reviewer can do.
2. **Count outcomes per independent task.** Track verified completion
   without escalation, accepted wrong answers, appropriate declines,
   false declines, unresolved cases, escalation and overall completion
   after fallback. Record timeouts and admission failures in the service
   denominator. For model quality report completed runs separately.
   A clean exit without an independent check is unverified. Keep variants,
   rotations, seeds, role outputs and retries grouped under their parent.
3. **Calibrate on fresh work.** Use historical length and number of
   attempts to stratify sampling at most. They mix difficulty with
   tooling, verbosity and interruptions. Fit only on development cases.
   Compare a simple family success rate with any proposed router on a
   later held-out batch, recording predicted probability before the
   outcome. Report paired gains and losses against the cheapest reliable
   control, accepted-error rate and coverage. A method that declines
   everything can have zero accepted errors while finishing nothing.
4. **Quantify uncertainty.** The [illustrative uniform-prior calculation](PUPS-TEAM.md)
   uses `Beta(1 + successes, 1 + failures)` for comparable independent
   binary decisions. With 12/12 successes its fifth percentile is only
   79.4%. For accepted-error risk use accepted decisions as the denominator.
   If a project supplies many related cases, show project-level results
   and resample whole projects when enough are available. Six related
   fixture successes cannot qualify a new decision class.
5. **Account for preparation and cold starts.** For a batch of *N*
   comparable requests use the following break-even check separately
   for time, energy or metered usage. Choose an acceptable quality and
   error floor before comparing cost.

```text
N × (direct cost − local attempt cost − escalation fraction × added fallback cost)
    > extra preparation and refresh cost + extra cost of all cold cycles
```

Include selection, all retries, tool work, verification, failed attempts
and the host's share of work. Charge only differences in shared setup
costs. Recalculate after a material revision or a change in session size.
A nonpositive per-request margin cannot repay preparation through
repetition alone. For parallel execution use observed elapsed time on the
dependency path for latency and sum all branches for resource consumption.

Keep successes and counterexamples together when revising a procedure.
Recheck prior successes after each change. Retire a procedure if an
exact check or deterministic program replaces its judgment. Re-evaluate
new checkpoints or [experimental adapters](PUPS-TRANSFER-LAB.md) with
the same frozen inputs, fresh state and separate results. A faster
unverified answer is insufficient to change a task's assignment.
