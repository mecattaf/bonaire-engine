# Specializing a local model for tool calls

**Measure whether the model should call anything before optimizing how
it formats the call.** A compact tool selector is most useful when an
operator describes the job in natural language and several tools sound
plausible. Once the tool and arguments are known, ordinary code can
validate the request, enforce permissions and compute the result. Keep
that boundary independent of the model.

## What this engine has demonstrated

The [calculator receipts](../qualification/evidence/2026-12-21/loyal/cycles/calculator.jsonl)
cover four products. The direct responses missed the exact digits-only
contract four times. Supplying the multiply tool gave four successful
greedy runs and four successful sampled runs. The
[restored turns](../qualification/evidence/2026-12-21/loyal/cycles/turns.jsonl)
check continuity into a second model response. They reuse the same
operands and add no independent test questions.

The [calculator checker](../references/loyal_calculator.py) accepts
swapped operands, correctly for multiplication. That makes argument
binding invisible. A stock count for item T80 in bin P42 would be wrong
with those fields reversed, even if both strings pass validation. Other
gaps include irrelevant tools, missing fields, stale values, unsupported
requests, reference resolution and what happens after a tool error.

## A separate test with no dispatch

The [offline suite](../qualification/evidence/2026-12-21/loyal/tool-eval/suite.json)
contains twelve original synthetic requests withheld from training.
Three read-only fictional functions locate items, count stock and read
recent scans. They are declarations only. Seven cases require one call.
Five require the literal `NO_CALL` because information is missing,
the request is ambiguous, unsupported, out of range or requires two
calls. This one-call contract intentionally excludes plans. In a user
interface the host could turn an abstention into a clarifying question.

The [scorer](../references/loyal_memory/tool_eval.py) accepts the pinned
line-oriented tool format in either field order. It requires the exact
function, complete unique fields, correct values and a finished turn.
A scan limit is a single integer 1 through 9. Identifiers are an ASCII
capital and two digits. An identifier in the wrong field is a failure.
Extra calls, extra prose, invalid ranges, missing inputs and fabricated
fields cannot earn partial credit. No generated text reaches a function,
interpreter or network. The fixture file includes both good and bad
checker examples. Its self-check scores tell us about the checker alone.

## What unmodified Pups chose

The [schema run](../qualification/evidence/2026-12-21/loyal/tool-eval/tools.jsonl)
used the pinned Strix CPU lab binary, the three declarations in the same
order on every request and one greedy response per fresh process.
**Pups passed 11 of 12. It supplied the exact call in 6 of 7 requests
that needed one and abstained on all 5 requests requiring no call.**
All responses ended within the token limit. All six emitted calls
matched the expected function and complete arguments.

The one miss was “The old bin was X10. Find where item A81 is now.”
The model returned `NO_CALL`. The contract required `locate_item` with
item `A81`. The old location was irrelevant. We cannot infer the cause
of the abstention from one response. A useful next test would vary only
the irrelevant context and compare rates of missed and unwanted calls
across new item and tool names.

The twelve prompts totaled 4,634 IDs and generated 256 IDs including
stop tokens. Summed model load, prompt processing and subsequent decoding
took 31.64, 233.08 and 43.21 seconds respectively under shared Strix
load. Expert reads totaled 153.83 decimal GB of logical requests. These
are single-pass lab observations. No PS4 participated.

We regenerated the prompt token hashes and decoded each logged answer
on Strix. All matched the recorded texts and scores from the deterministic
checker. This verifies the transcript without rerunning inference.
The test covers first responses only. It measures neither tool execution
nor success after a tool result. The sample is too small to estimate
failure rates in deployment. Once examples influence a design, reserve
an additional untouched family for subsequent evaluation.

[The follow-up](PUPS-SPECIALISTS.md) changes the call syntax and tests
the distinction between a correction and missing information.

## What a training target would contain

The existing [template audit](PUPS-TOKENIZER.md) found an empty assistant
mask with the published Loyal template. [TRL's SFT documentation](https://huggingface.co/docs/trl/en/sft_trainer)
describes the generation-block requirement for assistant-only loss.
The [new offline span audit](../qualification/evidence/2026-12-21/loyal/tool-eval/mask-audit.json)
confirmed zero generation directives in this exact template. For these
twelve one-turn fixtures we rendered each prompt alone and again with
its reference assistant reply, then tokenized both. The entire prefix
matched on every example. Each decoded suffix matched the exact intended
call or abstention. This audit produced no training labels or weights.

* Keep system instructions, schema, user content and any prior tool
  results in context. Exclude these from the target loss. Ignore padding
  and prefilled role and thinking delimiters. Check actual token IDs
  after rendering. Reject examples if a boundary changes during encoding.
* Supervise the assistant's serialized tool name, arguments, delimiters
  and turn terminator. On a refusal or clarification example supervise
  the chosen response instead. In these fixtures the final target ID was
  248046 and the following separator 198 was outside the target.
* Across the fixture there were 4,634 prompt IDs, 281 target IDs and 12
  trailing separators. The five abstentions contribute only 15 of 281
  target IDs. Under a token-averaged loss that is 5.3% of the positions
  despite 41.7% of the cases. For a separate training set compare
  example-balanced sampling or weighting with token averaging, and judge
  by actual abstention and call errors. Avoid training on these probes.
* Extend this check separately for multi-turn transcripts. A verified
  first-turn split cannot prove masks on later turns. Mask all external
  tool responses. Keep assistant calls and final replies distinct. Inspect
  decoded non-ignored spans and reject partial calls after truncation.

## Prior evidence and next decisions

[Google's FunctionGemma model card](https://gemma.ai/models/functiongemma/model-card/)
reports its 270M model moving from 58% to 85% on Mobile Actions after
task-specific tuning. That is a precedent for testing a small specialist
beside a general model. It does not predict gains for Pups, and this
engine has no demonstrated FunctionGemma backend.

[Salesforce's APIGen dataset](https://huggingface.co/datasets/Salesforce/xlam-function-calling-60k)
describes 60,000 synthetic examples checked for format, execution and
meaning. Access requires accepting the publisher's terms. The
[NVIDIA agentic dataset card](https://huggingface.co/datasets/nvidia/Nemotron-SFT-Agentic-v2)
describes single- and multi-turn tool trajectories. Use their design
ideas first. Generate fresh synthetic training tasks against a local
simulator with known state, varying field names, tool order, paraphrases,
ambiguous cases, corrections and error results. Split by schema family
and request pattern before generating variants. No third-party dataset
or private conversation entered this suite.

[BFCL V4](https://gorilla.cs.berkeley.edu/blogs/15_bfcl_v4_web_search.html)
separates simple calls, tool selection, parallel calls, missing functions,
missing arguments and irrelevant tools. [τ-bench](https://arxiv.org/abs/2406.12045)
checks the resulting environment state and consistency across repeated
runs. After the first-call test, compare the unmodified model, a fixed
procedure and a candidate specialist on identical held-out simulator
tasks. Measure successful outcomes, unauthorized or unnecessary calls,
repeated-run reliability, prompt cost and end-to-end delay. Keep the
released Pups checkpoint immutable during this comparison.

## Reproduce the checks

Use a Strix checkout with tokenizers 0.22.2 and Jinja2 3.1.6.
For prediction use the verified lab binary and prepared Pups cache.
Each case gets an independent process, the same three tools, thinking
off and up to 64 greedy IDs. The last command runs all twelve cases. Use
`--limit 4` for a short smoke test. Choose fresh output paths.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_tool_eval.py -v
runtime-test -- python3 -B -m references.loyal_memory.tool_eval --self-check suite.json
runtime-test -- python3 -B -m references.loyal_memory.tool_eval --audit-template "$SOURCE" mask-audit.json
runtime-test -- python3 -B -m references.loyal_memory.tool_eval \
  "$LAB/test-pups" "$SOURCE" "$CACHE" calls.jsonl
```
