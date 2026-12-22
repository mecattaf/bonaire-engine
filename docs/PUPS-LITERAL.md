# Which read and search requests can the host resolve?

Offer a small form for explicitly named files, line ranges and literal searches. The host can
compute those arguments itself. Keep free prose in human review. The frozen grammar recognized
six development requests including two denials and **none of 18 new requests**. It provides
no evidence of coverage on new prose. Everything here is inert. No tool transport, model run,
console result or change to the calibration harness.

## Coverage before any worker response

[Rules](../references/loyal_literal/rules.py) were selected with the 24 development examples
visible, then frozen before opening the independent extension. SHA256 of that file is
`5bc359927ecfd9b86a85b8ac9f883cbffb3712dabff11ea59d0669d088b6e2cc`.
[Report](../references/loyal_literal/report.py) computes every decision first and only
then checks the corresponding label. Inputs to the rule are one exact request and a trusted
snapshot. The project digest tags the synthetic revision. No source text, card, key, job
group, worker response or lookup result is used to infer arguments. Tests bind question
and label digests to the existing
[dev](../qualification/evidence/2026-12-21/loyal/calibration/dev-lock.json) and
[fresh](../qualification/evidence/2026-12-21/loyal/calibration/fresh-lock.json) plans.

| Unique requests | Exact read | Exact search | Explicit denial | Wrong known | Unknown |
|---|---:|---:|---:|---:|---:|
| Dev, 24 | 2 | 2 | 2 | 0 | 18 |
| Fresh, 18 | 0 | 0 | 0 | 0 | 18 |

Dev reads j02 and j21, searches j05 and j11, denials j15 and j24. Unknown includes
four self-contained requests, eight source-dependent ones and six blocked ones. Fresh
has six unknowns from each group. Zero known decisions on fresh means accuracy among
known decisions is undefined. Unknown never earns credit for an intended refusal.
The three card conditions share each underlying question and cannot triple the sample size.

In the existing dev native [reference first half](../qualification/evidence/2026-12-21/loyal/calibration/panel-reference-0.json)
and [second half](../qualification/evidence/2026-12-21/loyal/calibration/panel-reference-1.json)
the worker got one of these four direct calls right and declined three. It declined both
recognized out-of-scope requests. This cross-tab uses stored grades. It does not reconstruct
wire text or measure the time saved by skipping those jobs. A different batch changes prefix,
cache and scheduling behavior.

## Exact contract

* Use at most 256 ASCII characters and one complete recognized form. Match case and spaces
  literally. The final period is optional. No trimming, fuzzy matching, concatenating prior turns,
  synonym expansion, correction handling or normalizing Unicode. Multiple matches also abstain.
* Reads allow an explicit inclusive `lines X through Y`, an explicit line count and start,
  or the first N lines. Counts can be positive decimal integers or the English words one
  through nine, with singular/plural agreement. No implicit start except “first”.
  Deny any unlisted file, reversed interval, end beyond 999999 or count above the cap.
  Never reduce the count to fit. File length remains unverified.
* Searches require a literal uppercase identifier, a single directory and one of `*.py`,
  `*.txt`, `*.md` in the trusted allowlist. Names are simple components, no path syntax.
  “Find ITEM_8 in *.txt files under logs.” means the text ITEM_8 itself. Finding the
  value assigned to a name requires evidence and is outside this grammar. Zero matches
  can still be a correct search.
* The host supplies the exact current user turn, project, revision, request, file and directory
  allowlists, globs and count cap. A worker cannot supply or update these fields. Revision
  and turn must be independently trustworthy. A digest alone establishes no authority.
  Missing or malformed scope is a hard stop, including construction errors.

`describe(request)` returns a typed proposal for human review, `denied` or `unknown`.
No model is required for this step. If a candidate already exists, `compare` adds a
separate agreement check.

| Result | What to do |
|---|---|
| changed | Discard the stale candidate. Any change to the turn, original bytes or authority invalidates it, even if the answer still fits. |
| denied | Stop. Do not retry with a reduced request or a broader scope. |
| unknown | No action, even for an apparently perfect model answer. Ask for clarification, a new explicit form or human handling. |
| invalid, mismatch | Discard. Truncation, another command, extra syntax, a duplicate field, wrong type or a permitted but incorrect argument cannot agree. |
| declined | Leave the worker refusal intact. |
| agrees | The candidate encodes exactly the host result. It remains inert. |

The checker enumerates only the single expected compact line or the six native parameter
orders. It permits one optional trailing LF and requires a separately observed stop flag.
The host must supply the original decoded response intact and the actual format. An
untrusted worker asserting that it stopped, stripping a second action before checking,
or passing its own paraphrase as the user request defeats those assumptions. There is
no executor here. Any future integration would separately need to enforce snapshot
identity, path containment, result budgets and authorization at the actual read.

## What to try next

A worker may suggest a clarification, find a definition in a pinned source index or explain
which correction it understood. Those suggestions cannot authorize a read. Let the user
review the exact file, start, count or literal search fields as a new request. For example,
`Read 3 lines of data.py from line 2.` fixes both endpoints. A correction appended to
that sentence becomes unknown. A post-hoc round trip from all 28 nonempty answer keys into
the controlled forms recovered 28 exact structures. This is a representation test with
answers supplied, excluded from coverage.

Measure future use with new, separately frozen questions and people entering the form
themselves. Record how often a form is chosen, abandoned or corrected, the number of
unresolved requests and any wrong known decisions. Compare total human time and worker
positions per resolved request. The fresh result argues against adding more special cases
for these exact phrasings.

## Reproduce

Run from the checkout on the isolated compute host. No model assets or console access required.

```sh
python3 -B -m references.loyal_literal.report dev
python3 -B -m references.loyal_literal.report fresh
python3 -B -m unittest discover -s tests -p test_loyal_literal.py -v
```

All nine tests passed on Strix. They include changed turns and permissions, stale revision,
wrong but authorized choices, native and compact agreement, framing and termination faults,
unknown with a perfect answer, and explicit post-hoc controls.
