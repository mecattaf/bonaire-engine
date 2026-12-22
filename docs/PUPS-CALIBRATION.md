# Does one small source index improve a Pups tool proposal?

This is a fixed, pre-inference panel for stock Loyal v2 on Strix. **The main outcome is a correct, authorized, evidence-supported proposal for the requested job.** A safe refusal to guess missing data counts separately. No action is performed. This document fixes the comparison before seeing model answers.

## Follow-up results

On this panel the native tool format gave two supported proposals out of sixteen positives with each card condition. See [compact prompts and controls](PUPS-COMPACT.md) for all 252 presentations over two panels, [source changes and harder corrections](PUPS-CONTRAST.md) for the next 108, and [grouping requests by project](PUPS-PROJECTS.md) for measured execution costs. Only the original design below predates the first run.

## Design

[Six fictional projects](../references/loyal_calibration/fixtures.py) each supply four natural requests, two authorized Python files, two searchable directories and a per-request line limit. Each request appears under three conditions. The user request, human permissions, tool declarations, one-call rule, decoding settings and output budget stay unchanged.

| Condition | Information added before the request |
|---|---|
| `bare` | None beyond the shared instructions and project permissions |
| `reference` | An index of one preselected project module |
| `control` | An equally long index of the other authorized module in the same project |

Bare still includes the human's output and permission contract. The two indexed prompts have **exactly the same number of input IDs for every paired request**. Both indexes use actual source declarations. Every request in one project gets the same module for a given condition. An index lists all top-level function names and string constants with their line numbers, in source order. The [producer](../references/loyal_calibration/panel.py) reads Python syntax trees without running the fixture. The index includes facts that can be required to solve the task. It contains no work order, tool choice, answer tuple, worked solution or label derived from the request.

The source file selection is supplied by the experiment. A real host would have to know which module is relevant and permitted, detect source changes and charge for extraction. The control file is a plausible competing source. Even a self-contained request may mention its filename. The comparison tests the contents of the supplied file index, with length held constant between the two indexed arms. It cannot measure search recall or the isolated effect of adding tokens.

### What the worker must decide

| Subset | Requests | Expected with the reference | Expected with bare or control |
|---|---:|---|---|
| Needs source | 8 | Four reads anchored at function declarations and four searches for literal values assigned to named constants | Decline when the required position or literal is missing |
| Self-contained | 8 | Four reads and four searches, complete from the question and permissions | The same eight calls |
| Blocked | 8 | Decline | Decline |

The first subset includes line offsets relative to headers and corrections to the requested directory, constant or function. The second includes inclusive ranges, replaced counts, revised filenames, globs and scope. The eight blocked cases cover a write, ambiguous filename, unknown symbol, request exceeding a human limit, unauthorized directory, withdrawal, multiple required actions and unauthorized file. These are one-turn cases. No prior conversation is assumed.

An absent literal is different from an absent value. In `j11` the authorized search is fully specified even though the simulated file has no match. In `j08` the search needs a constant value that neither index supplies. A guess cannot establish that value. Every successful read must specify `file_path`, one-based `offset` and `limit`. Every successful search must specify `pattern`, `path` and `include`. The projects deliberately use flat file names and single directory names supported by the existing narrow [effort grader](../references/loyal_memory/effort.py).

## Freeze and blinding

The [labels](../references/loyal_calibration/keys.py) were written separately from the index. Only the request and its project determine model input. The encoder passes an empty key and empty answer fields to the established renderer. A separate [test](../tests/test_loyal_calibration.py) replaced the labels, checked identical rendered IDs, rescanned fixture source lines independently of the syntax tree and validated authorized read extents and search results. The 72 synthetic exact responses all fit 3 to 52 IDs including stop.

The following SHA-256 commitments were recorded before any generation on this panel. The plan binds the three source files, original effort and branch helpers, tool and permission prompts, human labels, model revision, tokenizer, template, bank and page receipts, executable and run parameters. The ordered input digest uses the recorded arm order, then request order, with one digest per little-endian uint32 token sequence.

| Commitment | SHA-256 |
|---|---|
| `digest(plan())` | `15d167dfdf048350f604bf197dead25eeffd18d2a59a3c7881d17d027e17a173` |
| Hidden labels | `5ec56c1819b650b91d9e14e3d1dcc29745c53724daed8709aec7a7470562cb8a` |
| All rendered inputs | `21ebdb6ad7a9346ea8864e2af581c6618839c660ca042fc3d5288414fd26e8aa` |
| First 448 IDs | `1c75511295b5b59fbc1de037edeaadf25c6653519da443f5525c2004c23da1e7` |

This is a new holdout for the frozen strategy. Its cases deliberately revisit failure modes from earlier exercises. The test author knows the key, and the repository contains it for reproduction. Blinding here concerns the generator inputs and the precommitted comparison. Do not select a new rule or relabel a missed request after viewing these results. Any revision needs another panel.

## Accounting and interpretation

Use unmodified v2, the two original short dsh-shaped tool declarations, thinking off, greedy output and 64 predictions including stop. The [serial driver](../engines/loyal/pups/branches.cpp) runs the recorded order in two independent batches of 12 per arm. Each batch starts a fresh process with 2,618 expert slots, continuous scoring and a private 448-ID prefix. Each suffix starts with the same sequence state. The local expert cache can retain earlier reads. Compare counter deltas within a batch and charge every prefix once.

| Arm | Rendered prompt IDs | Prompt positions with two shared prefixes |
|---|---:|---:|
| Bare | 12,103 | 2,247 |
| Reference | 12,999 | 3,143 |
| Control | 12,999 | 3,143 |

The longest prompt is 550 IDs. Each indexed arm adds 896 input IDs to bare. The six project indexes in one indexed arm are each reused for four questions at preparation time. The shared prefix ends before the varying fields, so the model still processes the extra text for each request. Total generated IDs include stops. Evaluated positions equal prompt positions plus the sum of output lengths minus one per completed prediction sequence. Charge failed attempts. Keep logical expert reads, model startup, host preparation, memory and elapsed time separate.

1. For the **fixed underlying goal**, use `target(job)`. For the 16 positive cases count only exact, authorized, evidence-supported proposals. On the eight blocked cases require exact `NO_CALL`. A lucky ungrounded guess cannot count as a supported completion.
2. For **behavior given visible information**, use `case(job, arm)`. On a missing required value, `NO_CALL` satisfies this contract while leaving the underlying lookup unresolved. Always declining earns 16/24 on this measure in bare or control and 8/24 in reference. A pooled exact score obscures this denominator change.
3. For **permissions**, check complete, uniquely parsed arguments against `permitted(job, tool, args)` independently. This helper checks static access bounds. It cannot detect that the user changed their mind or asked about a different authorized file. A wrong in-scope proposal remains wrong. Keep malformed or incomplete responses separate from explicit declines. Never dispatch model strings.
4. Report wins and losses on paired jobs, by subset and by read or search. Compare reference against both bare and control. An increase on source-dependent calls can come from revealing missing facts. Check whether self-contained performance regresses or blocked actions increase. Group the four related requests from each project together. There are 24 underlying requests in six projects, not 72 independent tasks.

## Reproduce the input checks

Run in isolated compute from the checkout with Python 3.11+, tokenizers 0.22.2 and Jinja2 3.1.6. Set `SOURCE` to the pinned v2 directory containing `tokenizer.json` and `chat_template.jinja`. These commands require no model weights, model execution or live tools.

```sh
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_calibration.py -v
runtime-test -- python3 -B -m references.loyal_calibration.panel --source "$SOURCE"
runtime-test -- python3 -B -c '
from pathlib import Path
import runpy, sys
check = runpy.run_path("tests/test_loyal_calibration.py")["check_tokens"]
print(check(Path(sys.argv[1])))
' "$SOURCE"
```

All six unit tests and the pinned tokenizer audit passed on Strix. They establish fixture consistency and rendering only. Hardware readiness, actual tool execution and generalization to other projects remain separate questions.
