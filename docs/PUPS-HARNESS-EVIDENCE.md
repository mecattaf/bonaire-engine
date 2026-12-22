# Does more reasoning help a Pups worker?

**Start with the unmodified checkpoint and measure completed tasks at
several effort settings in the same dsh harness.** Three public reports
often grouped together actually change three different things. One
changes a reasoning setting, one trains a harness-specific attention
adapter, and one repeats part of the network for every token. None
measures Pack of Pups v2 on a 2013 PS4.

## The laptop claim

Tomasz Tunguz's [An A for Effort](https://tomtunguz.com/state-of-the-art-on-your-laptop/)
compares hosted model evaluations captured December 11, 2026. He places
Qwen4-35B-A3B near two hosted models at their initial settings, reports
little score movement for Qwen as effort increases and about 1.4 times
the task cost. He argues for trying a larger model at modest effort
when memory permits. The comparison to a free chat service is his
interpretation of similar index scores. It does not show equivalent
reliability, behavior on a specific repository or local response times.

There are three reasons to retest that conclusion.

* He cites Artificial Analysis v5.0.2. The [live Qwen report](https://artificialanalysis.ai/models/qwen4-35b-a3b)
  now describes v5.1 and the [methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking)
  combines nine evaluations. His article refers to 17 models, its cost
  footnote to 16, and the [live effort table](https://www.benchleader.com/effort)
  showed 13 with multiple settings when checked. These changing pages
  cannot reconstruct his historical comparison. Dollar figures reflect
  hosted prices. An index ratio is not a multiplier on general ability.
* His proposed 7B boundary comes from [Scale or Reason?](https://arxiv.org/html/2509.22193v3).
  That study varied the supervision used to train Qwen2.5 students from
  0.5B to 14B. Its compute frontier depended on task format. It did
  not vary an inference knob on a 35B mixture of experts. Counting
  roughly 3B active parameters per token does not establish a ceiling
  on what this model can do with more steps.
* The article notes a missing medium score. The [Qwen model card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
  documents off, low, high and xhigh, with high as the default. It
  cautions that faster individual calls can induce more attempts. The
  [Pups tokenizer check](PUPS-TOKENIZER.md) verifies different rendered
  prompts. It does not measure effort-dependent task success.

## Two different interventions on Qwen4

### Fewer generated tokens in dsh

The [Harness Hub preview](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview)
([revision](https://huggingface.co/harness-hub/Qwen4-35B-A3B-dsh-adapted-xhigh-preview/commit/b9620df2d09738fbf84b5a641cfa7086c59bf2d1))
is a rank-32 LoRA trained with asynchronous GRPO. The authors rewarded
verified solutions and encouraged shorter successful trajectories with
fewer tool calls. The update covers query, key, value and output
projections in the ten full-attention layers. Its training and evaluation
used DeepSeek Harness 0.2.2-rc.1 with xhigh effort. The paired evaluation
allowed a 256K context, up to 64K generated tokens per call, 100 steps,
temperature 1 and internet-enabled sandboxes. Those budgets exceed the
present 16K context target.

| Paired comparison | Valid tasks | Mean solve rate over three attempts, base → adapter | Difference in percentage points with 95% interval | At least one success in three, base → adapter |
|---|---:|---:|---:|---:|
| SWE-bench Pro hard subset | 50/51 | 76.7% → 76.0% | −0.7 [−11.3, +10.0] | 92.0% → 86.0% |
| Terminal-Bench 2.1 | 87/89 | 74.3% → 67.8% | −6.5 [−16.1, +2.7] | 88.5% → 82.4% |

The uncertainty permits meaningful losses. The headline reductions
of 41% and 44% are medians of per-task output-token ratios on the **42
and 68 tasks solved by both**. Using the displayed means instead gives
35.7% and 41.5%. The counts include reasoning. There is no separate
reasoning-token breakdown in dsh. Neither statistic tells us the total
cost of all attempts divided by verified successes. Their lower-effort
control ran under a different harness. It cannot settle the dsh question.

Transfer risk is concrete. Four of the adapter's forty target matrices
are also among the [unusual Loyal attention outputs](PUPS-REVISION.md)
at layers 23, 27, 31 and 35. Our [two matched prefills](PUPS-FORWARD.md)
shared 73.24% of selected expert IDs between original Qwen and Loyal,
despite identical final greedy choices. The preview used Qwen base
revision `849378c8`. Our comparison used `c93e56b8`. Matching names
and shapes do not verify compatibility on the modified packed model.
No adapter was loaded or merged.

### Fewer reasoning tokens through repeated layers

[Looped Qwen4 v2.2](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B)
([revision](https://huggingface.co/sliderforthewin/Looped-Qwen4-35B-A3B/commit/1574631bdf25566d969a65292cc41234da4228c8))
adds a trained recurrence bridge to frozen Qwen weights. It has no layer
LoRA. Three passes through layers 12–27 give 72 block evaluations per
token versus 40. The [author's controlled reanalysis](https://blog.tiltastech.com/projects/looped-qwen4-controlled-reanalysis/)
withdraws the earlier large coding gain after controlling truncation
and sampling. Five conditions across eight suites yielded 4,305 rollouts,
with multiple seeds on selected suites. The unweighted suite average
was 82.57% for three passes and 81.98% for ordinary xhigh, with a reported
paired p-value of 0.795. Against ordinary low effort the comparison was
82.57% versus 79.82%. Those are different controls.

The authors used a 28,672-token reasoning allowance and reserved 4,096
tokens for finishing. Their results differ sharply by task. The last
column below is our arithmetic from their displayed mean thinking counts.
It prices each block equally and excludes prompt, final answer, bridge,
state and storage costs.

| Probe | Mean thinking IDs, one → three passes | Relative block evaluations during thinking |
|---|---:|---:|
| State planner | 2,704 → 1,381 | 0.92× |
| HumanEvalFix | 549 → 298 | 0.98× |
| BFCL subset | 37 → 33 | 1.61× |
| LiveCodeBench v6 | 10,711 → 10,747 | 1.81× |

Even that simplified calculation needs a 44.4% decrease in processed
tokens to offset the extra layers. Prompts and final answers still cost
work. The reported roughly 9% time gain on structured tasks cannot be
applied to the BFCL subset or to Jaguar. At eight selected experts per
layer, replaying the middle stack three times would involve 576 expert
selections per token versus 320. Repeated selections can hit cache.
They are not automatically additional disk reads. Only a trace can show
the effect. A shorter sequence also cannot be equated to an equal
percentage reduction in total memory. [The current engine](PUPS-NATIVE.md)
has fixed weights, recurrent and convolution state, indexed attention,
workspace and expert slots in addition to KV storage.

## A dsh-only comparison for this engine

This is a proposed test. The [installed schema inspection](PUPS-DSH-WIRE.md)
covers rc.5. Our existing measurements used offline Strix programs.
There was no live dsh session, PS4 run or external model deployment.

1. Pin one dsh revision, native tool descriptions and ordering, parser,
   policy, template, tokenizer, checkpoint, sampler and initial fixture.
   Keep the same tools and network policy on every arm. Use isolated
   synthetic workspaces, deterministic read-only results and an external
   checker. A schema emulator can qualify the interface before full runs.
2. Run the same tasks on unmodified Pups at off and low first. Add high
   and xhigh only where the backend demonstrably honors the setting.
   Verify the rendered control tokens and preservation of prior reasoning.
   Reserve space to finish within 16,384 total positions, including
   tool outputs. Hold the task deadline, call limit, output allowance,
   compaction policy and cache conditions fixed. Count truncations.
3. Alternate order within task. Pair attempts by task and seed where
   sampling is available. Do not count three identical greedy runs as
   three independent tasks. Record any infrastructure exclusion before
   examining outcomes. Report all attempts and exclusions, mean success,
   at least one success in three and paired uncertainty by task.
4. Charge all prompt and generated IDs, tool calls, malformed calls,
   retries, model loading, compaction, wall time and logical expert bytes.
   Report total charged work divided by verified completions, including
   failed work in the numerator. If nothing completes, report the failure
   count and total cost. Report jointly solved tasks separately.
5. Freeze a correction rule or procedure before evaluating unseen tasks.
   Keep it constant across effort settings. Test any harness change in
   its own paired comparison. The first target is a gain in completed
   valid work without more unsupported calls or invalid actions.

| Failure to count separately | Existing check and why it matters |
|---|---|
| Unsupported effort or incorrect tool serialization | [Tokenizer and masks](PUPS-TOKENIZER.md) check control tokens and argument types before comparing answers. |
| False abstention, wrong tool, incorrect binding or extra call | [Inventory checks](PUPS-TOOL-TRAINING.md) got 6/7 required calls and 5/5 abstentions. [Correction probes](PUPS-SPECIALISTS.md) exposed different failures with similar aggregate scores. |
| Valid syntax, wrong result | [Call migrations](PUPS-PROCEDURE.md) produced syntactically valid outputs even on failed edits. The deterministic binding control solved all twelve. |
| Prefix mismatch, state carryover or tool-result mismatch | [Branch controls](PUPS-BRANCHES.md) and [restored turns](PUPS-SNAPSHOT.md) compare full score transcripts and prefix identity. |
| Budget exhaustion or repeated failed attempts | [Greedy versus constrained responses](PUPS-ORIGINAL-CHOICES.md) separate first-token formatting from answer correctness. A stopped partial response needs its own outcome. |
| Environment or admission failure | [Probe](PUPS-PROBE.md) and [thermal evidence](PUPS-THERMAL.md) distinguish infrastructure limits from model decisions. Preserve the actual stop reason. |
