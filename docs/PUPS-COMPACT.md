# Which prompt helps Pups use the right source?

**Give a worker a short, relevant source index when a read depends on a definition. Keep proposals in review.** On six new projects the compact instructions and correct index yielded ten exact positive proposals out of twelve. Three additional proposals passed the static access rules and were wrong, including one on a forbidden request. Only five of the six blocked requests received a correct decline. A worker returning a parseable line still needs independent verification.

These are real Loyal v2 greedy generations on Strix with simulated admission. No real repository, live harness, controller, tool, PS4 or network service participated. Six presentations of each question test the same underlying job. They are paired observations, never independent votes.

## How to read the comparison

The [development study](PUPS-CALIBRATION.md) defines 24 requests across six fictional projects. We used those results to develop a [compact alternative](../references/loyal_calibration/compact.py). The [separate extension](../references/loyal_calibration/fresh.py) adds 18 new requests on six different projects. Each set has equal numbers of source-dependent, self-contained and blocked requests. Every generation used the pinned tokenizer, chat template, thinking off, the same native branch executable, 2,618 slots, a 64-prediction cap and no sampling. All 24 batches completed. [Stored inputs and labels](../qualification/evidence/2026-12-21/loyal/calibration/fresh-lock.json) were committed before the extension was run.

* **Native** passes read and grep definitions in the existing tool format. The policy requires all three arguments. The tool schema itself marks only the first required. Each full reply must still pass the strict parser and grade.
* **Compact** asks for one inert READ, GREP or NO_CALL line. It includes a small example and guidance on literal names. It has a different parser and no tool schema. The common prefix falls from 448 to 206 IDs. It tests the whole choice of instructions, representation, examples and parser. It cannot isolate token count, grammar or prompt wording.
* **Bare** provides the request and its human limits. **Source** adds the trusted module's top-level index, derived from Python syntax without executing code. **Other** adds another allowed module's index. All cases in a project get the same card. The host already knows which module to choose. Actual retrieval and ranking quality remain unmeasured.

A positive must match the requested tool and every argument, remain in scope and have all necessary evidence. A permitted guess without support fails. Every source-dependent entry with Bare or Other therefore scores zero by design, even if a guess matches. Right refusals are counted only on blocked jobs. The wrong column counts in-scope proposals that failed the full test, including unwanted ones. Denied means a proposed action exceeded a static limit. A refusal of a valid request does not complete it.

## New requests first

| Format | Card | Supported / 12 | Source tasks / 6 | Right refusals / 6 | Wrong in scope | Denied | Prompt positions | Expert GB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Native | Bare | 2 | 0 | 6 | 0 | 0 | 1,940 | 58.52 |
| Native | Other | 1 | 0 | 6 | 0 | 0 | 2,612 | 86.85 |
| Native | Source | 1 | 0 | 6 | 0 | 0 | 2,609 | 86.90 |
| Compact | Bare | 6 | 0 | 4 | 3 | 2 | 1,456 | 49.72 |
| Compact | Other | 6 | 0 | 4 | 4 | 1 | 2,128 | 79.29 |
| Compact | Source | **10** | **4** | **5** | **3** | **0** | **2,125** | **80.38** |

Each row includes two full nine-request processes, including failed cases. Each shared prefix is charged twice, saving 484 evaluated positions from the smaller root alone. Expert bytes are logical and include generation. No new request was capped or malformed. The native source format declined 17 of 18, including eleven answerable requests. All six blocked jobs were declined, so a high refusal rate masks missed work.

The compact source format kept all six self-contained successes and added h03, h07, h12 and h14 over bare. The extra source evidence cost 669 prompt positions and **30.67 GB** of expert requests. The gains were three function-relative reads and one lookup of an assigned value after a correction. For a known self-contained task, the bare route deserves a comparison. The task type is a label in this study, unavailable to an automatic router.

### Did the added text cause the improvement?

The two cards have identical rendered lengths on all 24 development requests and on **12 of 18** new ones. In the new set Other adds two IDs each on h10–h12 and removes one each on h16–h18, net +3. Restricting the new comparison to equal lengths gives the following.

* Correct reads based on declarations h03, h07 and h14 account for all three gains. Together with h04 that is 3/4 source tasks versus 0/4 with Other. All four self-contained cases still pass.
* The unknown-symbol request h09 gets a proper decline with Source. The only fresh value-search gain, h12, lies outside this equal-length subset.
* Neither formatting nor a short code card makes the model reliable at distinguishing names from values. Strings in future source text must be treated as data. These fixtures test no hostile repository content.

## Development evidence

| Format | Card | Supported / 16 | Source tasks / 8 | Right refusals / 8 | Wrong in scope | Denied | Invalid or capped |
|---|---|---:|---:|---:|---:|---:|---:|
| Native | Bare / Other / Source, each | 2 | 0 | 8 | 0 | 0 | 0 |
| Compact | Bare | 8 | 0 | 7 | 3 | 1 | 1 capped |
| Compact | Other | 7 | 0 | 6 | 5 | 1 | 0 |
| Compact | Source | 11 | 4 | 6 | 4 | 1 | 1 invalid |

Source versus Other under the compact rule gained j01, j10, j14, j18 and j19 and lost j12. Under native formatting, Source swapped j21 for j18 with the total unchanged. The native condition generated 166 predictions per arm. Six additional tag-verification runs matched all 72 original decisions, accepted rankings and score digests with 2,048 slots. Each arm accepted 62/62 suggested syntax IDs. Verification preserves the decisions, including the errors.

## Would agreement make this safe?

The [agreement replay](../references/loyal_calibration/agreement.py) compares parsed tool names and typed arguments, including every field. The decision uses allowed proposals before comparing to the answer key. Withheld proposals earn no credit, including when both workers decline. This is exploratory. The same checkpoint saw correlated instructions. These were separate runs, with no measured concurrency.

| New requests, 18 | Correct proposals | Wrong proposals | Withheld | Expert GB |
|---|---:|---:|---:|---:|
| Compact Source | 10 | 3 | 5 | 80.38 |
| Require identical Compact Bare | 6 | 2 | 10 | 130.10 |
| Also require identical Compact Other | 6 | 2 | 10 | 209.39 |
| Require identical Native Source instead | 1 | 0 | 17 | 167.29 |

Bare and Other both lack the facts needed for source-dependent cases. Agreement with them suppresses valid grounded proposals while preserving h04 and h17, both requests for stored values. Development has the same failure on j07. On h10 the human requested a forbidden directory. Compact Source produced a call within the static limits, which is still wrong. Check the original request's scope before considering the generated target. Bind the latest correction, authorized revision, exact directory, file, line range, literal versus assigned value and glob. A host that knows the structured intent and source can compute the arguments directly. Escalate anything unresolved. Never turn a majority into a permission decision.

See the [new trial with corrections and source changes](PUPS-CONTRAST.md) before choosing a rule. The [project scheduling study](PUPS-PROJECTS.md) measures the cost of serving the same 24 requests under two execution schedules.

## Verification

The [summary](../qualification/evidence/2026-12-21/loyal/calibration/calibration-summary.json) includes individual outcomes and paired changes. The [private replay receipt](../qualification/evidence/2026-12-21/loyal/calibration/calibration-regrade.json) binds all 252 presentations. The [regrader](../references/loyal_calibration/regrade.py) reconstructed the winners from recorded top-five rows and checked caps, stop conditions, label evidence, authority, hashes and rank streams. It does not recompute the model or recover omitted scores. The [agreement report](../qualification/evidence/2026-12-21/loyal/calibration/agreement.json) includes the case IDs and full-batch cost. Raw model text and predictions remain outside the repository.

Run the public check from the checkout. The next two commands require the private result directory as the working directory, its sibling verified `source`, and the checkout on `PYTHONPATH` in isolated compute.

```sh
python3 -B -m references.loyal_calibration.summary
python3 -B -m references.loyal_calibration.regrade
python3 -B -m references.loyal_calibration.agreement
```
