# When should the worker go unaided?

**Use the whole request and a short output contract first when the task is self-contained.** The shortest wording can remove important constraints. On project work, retrieve a missing fact. On repetitive work, compare a procedure against cheaper checks and direct tools. Never force a choice when the evidence is absent.

## What removing help did

Twelve synthetic API migrations, same signatures, same actual arguments and same frozen answer keys. All four versions used the unmodified model with the same template, greedy decoding, no thinking and a fresh process. Only the procedure arm added a worked example. All three other arms required no project retrieval, vector encoder, previous session, example or larger model at request time.

| Request | Mean / max input tokens | Correct whole calls | Wrong format | Wrong values | Wrong order | Expert GB |
|---|---:|---:|---:|---:|---:|---:|
| [Minimal](../qualification/evidence/2026-12-21/loyal/procedure/bare.jsonl) | 63.5 / 72 | 1 | 10 | 0 | 1 | 48.52 |
| [Compact, explicit Python and no labels](../qualification/evidence/2026-12-21/loyal/procedure/compact.jsonl) | 68.5 / 77 | 4 | 0 | 5 | 3 | 48.43 |
| [Self-contained brief](PUPS-PROCEDURE.md) | 97.5 / 106 | 8 | 0 | 2 | 2 | 58.88 |
| [Procedure plus one example](PUPS-PROCEDURE.md) | 199.5 / 208 | 11 | 0 | 0 | 1 | 86.01 |

The minimal version sometimes repeated the input label `CALL` or wrapped its reply in a code block. We added the compact prompt after seeing that failure. Several things change at once, including wording and the instruction order. Each answer gets its first failing category. Format failures can hide other errors. A perfect format score alone accepted eight bad answers in the compact arm. The brief gave the positional syntax, side-effect and value-preservation constraints. Its extra 29 tokens on average were useful here. The exact solution for this restricted case is still a [deterministic binding operation](../references/loyal_memory/procedure.py) with 12/12 correct and zero inference.

## Choose before dispatch or retry?

We [replayed](../references/loyal_memory/choose.py) candidate policies against the saved complete responses. Each attempted request is charged its observed cold reads and token counts. The decision to retry sees a parser, the input values or a deterministic binding verifier. It never uses the handwritten answer. These are simulated combinations of measured calls, without an estimate of batch timing.

| Policy | Model calls | Prompt tokens | Expert GB | Correct | Wrong accepted | Unresolved |
|---|---:|---:|---:|---:|---:|---:|
| Brief, trust syntax | 12 | 1,170 | 58.88 | 8 | 4 | 0 |
| Brief, escalate on changed argument multiset | 14 | 1,578 | 73.65 | 10 | 2 | 0 |
| Brief, escalate on failed exact check | 16 | 1,987 | 88.17 | 11 | 0 | 1 |
| Procedure for every call, exact check | 12 | 2,394 | 86.01 | 11 | 0 | 1 |
| Procedure for four arguments, brief otherwise, exact check | 12 | 1,578 | 67.97 | 10 | 0 | 2 |
| Procedure for three or more arguments, brief otherwise, exact check | 12 | 1,986 | 77.06 | 11 | 0 | 1 |

The last two rules were chosen **after** observing the twelve examples. Their [ledger](../qualification/evidence/2026-12-21/loyal/procedure/routing.json) is exploratory. Fresh projects and independent task families must establish transfer. One expensive guide can beat two cheaper prompts on expert reads. For a known run of repeated tasks a shared prefix changes the comparison again. The same twelve guided outputs with 128 prefix positions reused needed **26.71 GB** versus 72.37 GB in a single process without prefix reuse. The brief with 64 reused positions needed **15.05 GB** versus 42.95 GB. All predictions and vocabulary digests agreed. Compare at the same process lifetime and admission policy.

An application can enforce a finite token cap, omit unavailable arms, and report a failure if none fit. Count rendered template IDs and reserve room for output before choosing. The replay accepts a smaller application budget. It does not change the 16K allocation or loosen any admission requirement. The unaided case avoids a live embedding dependency.

## Reproduce

From the same isolated Strix build folder used by the [procedure test](PUPS-PROCEDURE.md), point D at a fresh copy of the cold design and calls. The following commands add the two non-assisted experiments. Do not execute generated text.

```sh
runtime-test -- python3 -m references.loyal_memory.bare "$D/bare.jsonl"
runtime-test -- python3 -m references.loyal_memory.bare "$D/compact.jsonl" compact
runtime-test -- python3 -m references.loyal_memory.choose "$D" > "$D/routing.json"
```

All counts are Strix laboratory results. A real repository needs separate verification of signature resolution, evaluation order, side effects and tests.
