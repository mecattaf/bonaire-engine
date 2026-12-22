# Which Pups mistakes merit a specialist?

**Start the roster with tested procedures and validators.** I would train a separate adapter only for a recurring decision that a procedure, a source lookup or a deterministic tool still fails to settle. The first decision worth studying here is whether the user has supplied a clear correction, left two alternatives unresolved or withdrawn a value. Even a perfectly formatted response can get this wrong.

All results below use the same pinned [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) and [Strix CPU lab](PUPS-NATIVE.md). No training, tool dispatch, PS4 execution or changes to released weights, Engram or cache precision occurred.

## The same score hid different mistakes

Twelve fictional inventory requests included seven that required a single exact call and five that required `NO_CALL`. We tested the [native template with three tool declarations](PUPS-TOOL-TRAINING.md), then specified three one-line forms to the same template with no tool declarations. The compact response `stock_count T80 P42` binds the item before the bin. All output is inert text. A strict checker verifies the exact field bindings, types, decision and turn ending. Greedy generation, thinking off, up to 64 output IDs per request. Each cold request starts a new process.

| Rendering | Required calls correct | Correct abstentions | Total input / output IDs | Logical expert GB, cold | Miss |
|---|---:|---:|---:|---:|---|
| [Native schema](../qualification/evidence/2026-12-21/loyal/tool-eval/tools.jsonl) | 6/7 | 5/5 | 4,634 / 256 | 153.83 | Old location mentioned |
| [Compact](../qualification/evidence/2026-12-21/loyal/tool-eval/compact-calls.jsonl) | 6/7 | 5/5 | 1,297 / 66 | 63.84 | Corrected bin ID |
| [Compact with correction rule](../qualification/evidence/2026-12-21/loyal/tool-eval/clarified.jsonl) | 6/7 | 5/5 | 1,453 / 69 | 66.91 | Old location mentioned |

Compact cut input IDs by 72.0% and output IDs by 74.2%. This changes the interface, descriptions, field encoding and output syntax together. The results only cover these three known functions. Generic tool use still needs verified schema handling. Across all three renderings the errors were false abstentions. Adding 13 input tokens per case to say that a clear correction supersedes the obsolete value moved the error again. A new task family is needed before adopting any of these prompts.

### A second attempt looks deceptively good

Replaying the cold records, start compact and ask the clarified version only after `NO_CALL`. Six requests qualify. This would give 12/12 for 18 attempts, 2,027 input IDs, 90 output IDs and 96.84 GB of logical expert reads. The other five retries repeat a correct abstention. This policy was selected **after seeing the misses**. A later model answer must never overrule a missing permission, a validation failure or an unresolved user decision. Never retry an already performed action on the basis of model text.

## Did the rule transfer?

We wrote [six more probes](../references/loyal_memory/compact_calls.py) after seeing the first errors. Three correct a bin, item or number of scans. The paired controls leave an unresolved choice, withdraw an ID or request too many scans. The same three tools are still present. These are exploratory variations within one schema family.

| Rendering | Accepted valid corrections | Correctly declined invalid cases | Input / output IDs |
|---|---:|---:|---:|
| [Native schema](../qualification/evidence/2026-12-21/loyal/tool-eval/transfer-schema.jsonl) | 1/3 | 3/3 | 2,342 / 43 |
| [Compact](../qualification/evidence/2026-12-21/loyal/tool-eval/transfer.jsonl) | 0/3 | 3/3 | 674 / 18 |
| [Compact with correction rule](../qualification/evidence/2026-12-21/loyal/tool-eval/transfer-rule.jsonl) | 2/3 | 3/3 | 752 / 27 |

The rule recovered the revised item and bin. All three interfaces returned `NO_CALL` for “Get the last 2 scans for bin D18. Make that 6 scans.” The compact-then-clarified policy would spend two attempts on every follow-up here, reach the same five correct answers as the clarified version alone and still miss this case.

[Five follow-up checks](../qualification/evidence/2026-12-21/loyal/tool-eval/limits.jsonl) isolated the wording under the compact rule. The uncorrected requests for 2 and for 6 scans both worked. “Correction: use 6 scans instead.” worked, as did repeating the full corrected request. Reversing the original wording to go from 6 to 2 with “Make that” still gave `NO_CALL`. This suggests sensitivity to an implicit correction. It rules out a general inability to emit these two numbers in this context. It does not show how often this happens in other domains.

My candidate for a future specialist is the distinction between **a replacement, a cancellation and an unresolved alternative** in short follow-ups. For an explicit replacement, preserve unchanged arguments and replace exactly the revised field. For a cancellation or unresolved alternative, stop. A good test would include unrelated distractors and requests spanning multiple turns. The experiment above tests a single user message only.

## How much shared work can the engine skip?

The [warm replay](../references/loyal_memory/calls_warm.py) runs each condition as its own trusted batch. Its [native branches](PUPS-BRANCHES.md) reuse only an identical token prefix rounded down to a whole 64-token chunk. Every generated ID and every full-vocabulary score digest matched the corresponding cold run across **36 responses and 391 output positions**. Each batch charged the initial prefix, all suffixes and all subsequent generation. The recurrent, convolution, index and KV snapshot used 66,175,712 bytes in each batch.

| Batch | Shared / reused prefix IDs per repeat | Prompt positions actually evaluated | Logical expert GB |
|---|---:|---:|---:|
| [Native](../qualification/evidence/2026-12-21/loyal/tool-eval/warm-tools.json) | 364 / 320 | 1,114 | 43.16 |
| [Compact](../qualification/evidence/2026-12-21/loyal/tool-eval/warm-compact.json) | 86 / 64 | 593 | 21.78 |
| [Compact with rule](../qualification/evidence/2026-12-21/loyal/tool-eval/warm-clarified.json) | 99 / 64 | 749 | 25.33 |

Here the full schema with reuse read fewer expert bytes than compact without reuse. The cold path has 2,701 slots. The warm batch has 2,618 and also retains cached experts. This comparison combines prefix reuse, cache residency and a different slot count. All byte counts are logical requests. Filesystem caches, transfer size and the actual PS4 network root determine physical I/O. The 16K KV allocation stays fixed. Shorter inputs save computation and available sequence positions. There is no console speed estimate.

## Where I would spend a training budget

1. **Check whether code can solve the problem.** A verified positional binder already scored 12/12 on [the API migration task](PUPS-PROCEDURE.md). Pups reached 8/12 with a brief and 11/12 with a worked procedure. A consistent failure on a pure permutation is a reason to use the binder. For [local facts](PUPS-RETRIEVAL.md), source selection and versioned references avoid teaching transient facts to an adapter.
2. **Collect failures on fresh tasks.** Keep the examples here for development. Build a separate simulator with new tools, IDs, paraphrases, correction types and negative controls. Split by schema and request family before generating variants. Score correct calls, false abstentions, unwanted calls, exact values and final simulated state separately. Predefine the allowed failure rates for each task before evaluating. Require repeated success on held-out families, no increase in invalid actions and a measured improvement over the best matched prompt. Include unrelated tasks, multiple seeds and free generation.
3. **Try the [final mixer](PUPS-ADAPTERS.md) first.** A separate rank-8 FP32 residual on its two projections costs 528 KiB. Ten distinct sets would total 5.15625 MiB in raw factors with one active at a time. This excludes the base, file metadata, scratch and state. The [native probe](PUPS-MIXER.md) recovered all 248,320 logits bit-for-bit from a 32 KiB terminal feature with zero adjustment. That was one position. The next requirement is parity at every supervised position, correct masks, full-vocabulary loss and a verified gradient. All 40 blocks and the Engram table can remain frozen. An output adjustment can change the next token, hence every subsequent state.
4. **Escalate only if the feature lacks the needed signal.** The [weight comparison](PUPS-SPECTRUM.md) gives a reason to test attention output adapters later. Those require downstream recomputation. Keep [one immutable configuration per job](PUPS-ROSTER.md). The specialist must clear memory, 16K correctness, latency and heat checks before deployment. No learned adapter or console loader is available.

## Reproduce

Use the verified Strix lab with tokenizers 0.22.2 and Jinja2 3.1.6. Set an absolute, empty output directory and use [the pinned lab binaries](PUPS-BRANCHES.md). Run from the branch lab directory with the checkout on PYTHONPATH, `../source` as Pups v2, and the prepared cache in its parent. The two binaries below can be in separate lab directories. Set LAB to the absolute directory holding test-pups. No network service is needed.

```sh
set -eu
runtime-test -- python3 -B -m references.loyal_memory.tool_eval "$LAB/test-pups" ../source .. "$OUT/tools.jsonl"
for arm in compact-calls clarified transfer transfer-rule transfer-schema limits
do
  case "$arm" in
    compact-calls) set -- ;;
    clarified) set -- --clarify ;;
    transfer) set -- --transfer ;;
    transfer-rule) set -- --transfer --clarify ;;
    transfer-schema) set -- --transfer --schema ;;
    limits) set -- --limits --clarify ;;
  esac
  runtime-test -- python3 -B -m references.loyal_memory.compact_calls "$LAB/test-pups" ../source .. "$OUT/$arm.jsonl" "$@"
done
for arm in tools compact-calls clarified
do
  runtime-test -- python3 -B -m references.loyal_memory.calls_warm "$OUT" "$arm" "$OUT/warm-${arm%-calls}.json"
done
```
