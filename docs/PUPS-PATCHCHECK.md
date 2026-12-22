# Which patch can a host safely recognize?

**Use the host binder directly for a known positional API migration.** The checker derives the entire answer from a trusted source snapshot and the old and new parameter orders. On this narrow task it can produce the required edit without calling a model. This study tests a stricter question. Could a host reject all but a fully correct proposal even when several independent workers agree on a mistake?

## A closed project, a fixed change and a byte comparison

The [checker](../references/loyal_patchcheck/checker.py) accepts an in-memory project, the original and current human grants, a completion flag and an untrusted byte string. It never uses a proposed path for I/O. It never parses or runs generated code. It returns a Boolean and applies nothing.

1. The host supplies the exact root, revision digest, target symbols, writable relative paths and requested wire format. There must be exactly one matching root and both grants must match. The digest covers all source files, including read-only ones, and the trusted signature table. A stale base or revoked grant blocks acceptance.
2. Scan all files in that root. Resolve explicit imports from the migrating or stable module, including local aliases. Require every requested symbol to be observed. Rewrite every affected positional call by locating the old argument for each new parameter. Preserve already correct calls, other symbols, stable imports, aliases and comments. Refuse the entire project if any required edit falls outside the writable set.
3. Serialize the complete change in the requested style. One option uses Python's `difflib.unified_diff`, two context lines, sorted paths and no dates. The other specifies sorted `ROOT/PATH:LINE CALL` edits at the original 1-based line numbers. No changes require an explicit `NO_CHANGE` line. Both conventions require a final LF. Only a completed, byte-identical response can pass.

The host must attest completeness and supply current trusted inputs. A payload cannot grant itself access. This finite language accepts up to eight ASCII source files per project, 4,096 bytes and 64 lines per file, 160 characters per line, up to three path components, and at most 8,192 reply bytes. Only blank lines, comments, explicit imports and one simple positional call per line are supported. The fixture guarantees stable side-effect-free arguments, two to four per call, each a name or simple field access. Real Python can have descriptors, mutable reads, shadowing, import side effects and dynamic dispatch. This checker has no coverage for arbitrary projects, symlinks, filesystem races or general program equivalence. A valid alternate diff layout or incidental whitespace change can be refused.

## Check the checker first

The [twelve original API tasks](PUPS-PROCEDURE.md) supply one-file development controls. Eight [new projects](../references/loyal_patchcheck/fixtures.py) exercise aliases, duplicate values, unrelated and read-only files, equal basenames, multiple sites and unchanged calls. Each suite has two no-op controls. Source and expected edits are authored independently. An [independent baseline](../references/loyal_patchcheck/study.py) traverses the trusted fixture ASTs and uses the existing `inspect.Signature` binder. Both methods agree with the hand-written edits. They share the original signature contracts.

| [Host results](../qualification/evidence/2026-12-21/loyal/patchcheck/check.json) | Development | Project challenge |
|---|---:|---:|
| Canonical representations accepted, two per project | 24 | 16 |
| Changed lines | 10 | 12 |
| Wrong value-preserving orders per format | 116 | 423 |
| Missing single required line, both formats | 20 | 24 |
| Strict truncations rejected | 1,723 | 2,192 |
| Single-bit changes rejected | 13,784 | 17,536 |

Every combination of distinct argument permutations across all bound sites was enumerated. The checker rejected all 539 wrong combinations in **each** representation. A multiset check would retain the wrong arguments in the wrong positions. Other probes changed a path, root, revision, permission or unrelated line, inserted extra bytes or withheld completion. The truncation and bit tests exercise the final byte check. Counts overlap across test categories and describe deterministic coverage. Zero observed false approvals here supplies no statistical guarantee for other tasks.

## Could the exact wire fit in 64 predictions?

Test feasibility before attributing a miss to reasoning. The [target audit](../qualification/evidence/2026-12-21/loyal/patchcheck/targets.json) encoded the manual keys with the pinned v2 tokenizer. It also checked the shortest segmentation over every distinct nonempty ASCII piece in its vocabulary, excluding stop tokens. The pinned ByteLevel decoder concatenates bytes. A non-ASCII byte cannot be part of an exact ASCII answer. Dynamic programming tries every matching piece at every boundary and verifies the shortest witness by decoding. The 127,817-piece check found the same lengths as ordinary encoding in this exercise. Counts include the required LF and one stop.

| Exact answer, IDs | Unified patch | Compact lines |
|---|---:|---:|
| Longest of 12 development targets | 61 | 20 |
| Parcel | 127 | 41 |
| Palette | 79 | 31 |
| Queues | 81 | 32 |
| Frames | 115 | 35 |
| Archive | 59 | 14 |
| Rows | 84 | 32 |
| Each of two unchanged challenge projects | 4 | 4 |

Five of six actual changes on the new projects cannot fit the chosen unified encoding. The two-context requirement is part of this test. A different diff protocol can have a different budget.

## What stock Pups actually returned

The [free-output trial](../references/loyal_patchcheck/trial.py) used the same project and signature instruction in both formats, changing the requested representation. Each batch used one fresh mock-telemetry process on Strix with the stock [branch binary](../engines/loyal/pups/branches.cpp), 2,618 slots, 124 shared input IDs, continuous scoring, greedy output, thinking off and at most 64 predictions. No model or codec changes occurred. The host checked the entire native response structure, cache counters and routing-stream extent before decoding. It kept only hashes, grades, counts and logical bytes. No proposal reached a tool, interpreter or project file.

| Batch | Exact | Missing final LF only | Other mismatch | Capped | Evaluated input IDs | Output IDs | Expert GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Development unified](../qualification/evidence/2026-12-21/loyal/patchcheck/development-unified.json) | 0/12 | 2 | 9 | 1 | 790 | 277 | 34.18 |
| [Development lines](../qualification/evidence/2026-12-21/loyal/patchcheck/development-lines.json) | 0/12 | 0 | 12 | 0 | 694 | 329 | 35.19 |
| [Challenge unified](../qualification/evidence/2026-12-21/loyal/patchcheck/challenge-unified.json) | 0/8 | 2 | 2 | 4 | 871 | 268 | 35.86 |
| [Challenge lines](../qualification/evidence/2026-12-21/loyal/patchcheck/challenge-lines.json) | 0/8 | 0 | 7 | 1 | 807 | 242 | 32.92 |

Removing the required LF would recover only four unchanged projects. A separate [post-hoc digest comparison](../references/loyal_patchcheck/summary.py) matched seven further unified responses to the explicit no-change reply despite a required edit. It compared canonical IDs for specific alternative strings with either accepted stop. The other 23 mismatches remain unresolved. The checks included omitted root, zero-based line numbers, calls alone and incorrect permutations. Different tokenizations can miss these checks. Exact rejection does not establish that every proposed change was semantically wrong. The earlier [single-call task](PUPS-PROCEDURE.md) had different instructions, examples and output requirements.

## What changes if the host offers complete edits?

The [choice probe](../references/loyal_patchcheck/choices.py) is a separate, post-hoc exercise designed after early strict failures. It asks for one literal decision, without expecting a generated patch or a stop. The host resolves every bound site, represents the edit as old argument positions in new order, deduplicates equivalent edits and supplies the candidate list. Each project has two to four options. Identity means leave every site alone. All zeroes mean no offer works. These two answers are graded separately.

**The host already knows the answer.** It uses the direct binding result to guarantee one correct option on each ordinary project, always includes identity and fills remaining slots from distinct permutations. It ranks distractors and presentation order with different fixed labels. The hand-written key never enters the prompt builder. The one negative control replaces the correct nonidentity proposal for `queues` with another wrong permutation, retaining four options and the same prompt length. The only correct response there is the all-zero decline.

The proposal scheme, all 77 tokenized inputs and the negative control were frozen before any choice inference. Within a project every displayed option was checked for identical token length at each letter position. All cyclic shifts have identical lengths. Each proposal occupies every label exactly once. This addresses order sensitivity without covering all noncyclic permutations. The two-option `echo` case has no distinct reordered values and is an easier control.

Each menu runs in a separate branch process that reuses the longest identical rendered prefix within the rotations. A literal first prediction outside the displayed letters invalidates the group. Otherwise every rotation must identify the same proposal. On agreement the host checks its own complete bytes for that proposal against the project reference. The host never treats a letter as a full model completion or an authorization. Rotations, alternative formats and the negative control are repeated observations on the same projects.

| [Literal votes](../qualification/evidence/2026-12-21/loyal/patchcheck/choice.jsonl) | Projects | Right positions | Stable correct edit | Disagree | False decline | Evaluated input IDs | Expert GB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 12 | 26/44 | 1 | 11 | 0 | 2,297 | 72.57 |
| Project challenge | 8 | 13/29 | 0 | 7 | 1 | 2,007 | 53.96 |
| Missing answer, repeated project | 1 | 0/4 | 0 | 1 | 0 | 298 | 7.23 |

Every first prediction was a displayed letter. Only one ordinary project yielded a consistently correct choice. The complete `queues` menu gave two right choices out of four. After removal the worker never chose the all-zero answer. The host cannot recover a missing target by checking a wrong selection. A stable false decline also loses work. These panels give no evidence for trusting a valid ID as a correct edit.

The choice study spent **126.53 GB** across the 20 ordinary projects to select a single stable verified edit. That total includes repeated presentations and 20 separate process-local expert caches. The free-output trials used two processes per format, different instructions and different outputs. These totals cannot isolate a speed effect of compact answers. The host had already solved all projects to construct the menus. Use that result directly here. A meaningful future trial would involve a real decision left unresolved after deterministic preparation, a realistic candidate generator with measured omissions and a verifier independent of that generator.

## Reproduce

From an isolated compute checkout, the portable checks use Python 3.11+ and the standard library. The second pass uses tokenizers 0.22.2, Jinja2 3.1.6 and only the pinned Loyal v2 tokenizer and chat template in `SOURCE`. It rechecks prompts, exact known-response digests and the held formats. It does not reconstruct unknown outputs.

```sh
set -eu
out=$(mktemp -d /tmp/bonaire-patchcheck.XXXXXXXX)
results=qualification/evidence/2026-12-21/loyal/patchcheck
runtime-test -- python3 -B -m references.loyal_patchcheck.study > "$out/check.json"
cmp "$out/check.json" "$results/check.json"
runtime-test -- python3 -B -m references.loyal_patchcheck.study --source "$SOURCE" > "$out/targets.json"
cmp "$out/targets.json" "$results/targets.json"
runtime-test -- python3 -B -m references.loyal_patchcheck.summary --source "$SOURCE"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_patchcheck.py -v
```

For a separate native reproduction use the verified Strix stock build and a fresh private directory containing the just-verified `check.json`. Set `CACHE` to the prepared absolute lab prefix containing `source`, `bank`, `pages` and `all-rows/test-branches`. Keep the absolute checkout on `PYTHONPATH` along with the pinned Python dependencies. Use this example only on Strix with CPUs 16–21 available. Individual native JSONL and rank streams stay private. The sanitized receipts in the repository contain no proposed code.

```sh
set -eu
cd "$out"
run_patch_trial() {
  runtime-test -- taskset -c 16-21 python3 -B -m references.loyal_patchcheck.trial "$CACHE" "$1" "$2"
}
run_patch_trial challenge lines
run_patch_trial challenge unified
run_patch_trial development unified
run_patch_trial development lines
runtime-test -- taskset -c 16-21 python3 -B -m references.loyal_patchcheck.choices "$CACHE" \
  --run-plan b1b601582780891e23652049b3f3f31f7b9236610dd33cf6483286f87403411d
runtime-test -- taskset -c 16-21 python3 -B -m references.loyal_patchcheck.summary --folder . --source "$CACHE/source"
```

The [regression tests](../tests/test_loyal_patchcheck.py) check hand labels, alternate spellings, permission changes, closed scope, byte mutations, malformed native receipts, rotation cases and stored decision counts. Future worker comparisons need separately authored projects and an independently defined behavior check. Do not spend a worker call where the host can already prove and construct the transformation. No PS4 performance, real repository access or deployment follows from this experiment.
