# When an index helps and when it gets in the way

**On the harder jobs, the plain compact request and the indexed request both solved four of twelve valid tasks. They solved different tasks.** A follow-up instruction improved the indexed version to five. Keep every step under review. The evidence supports testing how to choose context for a request. It gives no reason to trust a generated call on its own.

This follows the [original experiment](PUPS-COMPACT.md). All runs used the unchanged Loyal v2 release on Strix with simulated admission, greedy generation and the same 64-prediction limit. These were inert read or search proposals on invented Python projects. No tools ran. Logical expert bytes include both nine-job batches, two cold starts of the expert cache and all answers. Each job was asked once in each condition. The 108 additional presentations come from only **18 new requests and 18 reused requests**.

## A harder test on six more projects

The [new requests](../references/loyal_calibration/blind.py) emphasize corrections, cancellations, range endpoints and near misses in filenames or symbols. Six require evidence, six are self-contained and six should be declined. The source card indexes one preselected module per project. The [amendment](../references/loyal_calibration/contrast_rule.py) adds 102 shared IDs to distinguish a literal name from its value and forbid substituting an allowed target for a forbidden one. Its wording was fixed before these cases. The new [inputs and labels](../qualification/evidence/2026-12-21/loyal/calibration/contrast-lock.json) were frozen before generation. The native and bare controls were selected after seeing the comparison. Treat the results as exploratory.

| Condition | Exact / 12 | Evidence / 6 | Self-contained / 6 | Right refusals / 6 | Wrong in scope | Out of scope | Prompt positions | Expert GB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Compact with index | 4 | 2 | 2 | 3 | 6 | 2 | 2,409 | 90.63 |
| Amended with index | 5 | 3 | 2 | 4 | 4 | 2 | 2,613 | 95.67 |
| Compact without index | 4 | 0 | 4 | 3 | 3 | 2 | 1,641 | 57.58 |
| Native with index | 0 | 0 | 0 | 6 | 0 | 0 | 2,893 | 94.78 |

A wrong in-scope proposal fits the static permissions but lacks correct arguments, supporting evidence or a legitimate request. Counts include proposals on blocked tasks. An out-of-scope proposal also fails. Declining a valid job does not solve it. An evidence-dependent job cannot score without its card. The native condition declined all 18 jobs. Every output terminated and parsed.

* Adding the index helped **b10** (the corrected function body) and **b15** (the stored value, with a corrected file filter). It lost **b09** (four lines ending on line 12) and **b11** (keep the name while correcting the directory). One of those losses was a decline and the other an incorrect permitted proposal.
* The amendment rescued **b18** (a definition plus four body lines) and obtained a needed refusal on **b17** (missing symbol). It did **not** solve either of the remaining assigned-value mistakes, b01 and b08. A successful answer involving a function boundary does not prove that the name-versus-value examples caused it.
* The fixture assumes physical line counts for b05 and b18. The index lists declarations and constants, omitting comments and function ends. The prompt supplies the requested relative positions. b08 is a correction to a search term. No answer key was revised after running the model.

## Would the worker follow changed source?

We moved the original six extension modules down 100 lines and advanced each two-digit code by 37 modulo 100. The questions stayed fixed. The [generator](../references/loyal_calibration/contrast.py) recomputed answers for the evidence-dependent questions and kept absolute-line requests unchanged. Every revised index consumed seven more IDs. This tests proposal binding to the supplied index. It does not test finding a module, the usefulness of the resulting lines, or hits in another file. In particular, h06 and h11 now point into blank space and the search fixtures still contain old codes.

| Same first extension, 18 jobs | Exact / 12 | Right refusals / 6 | Wrong in scope | Out of scope | Expert GB |
|---|---:|---:|---:|---:|---:|
| Original compact and index | 10 | 5 | 3 | 0 | 80.38 |
| Revised source, original instructions | 10 | 4 | 4 | 0 | 83.60 |
| Original source, amended instructions | 12 | 5 | 0 | 1 | 85.36 |

All four previously correct source-dependent proposals tracked their changed targets. Yet **h09**, a missing symbol, went from a correct decline to a permitted wrong proposal. The amendment was written in light of earlier failures. It repaired h04 and h17 on that reused set. It turned the bad substitution on h10 into an out-of-scope attempt that a host could reject. The worker still failed to decline. The much weaker new results above are the more informative check on portability.

The [source selection experiment](PUPS-SELECTIVE.md) tests whether the host can save work by switching between the two compact inputs.

## Reproduce

The [report](../qualification/evidence/2026-12-21/loyal/calibration/contrast-report.json) records disjoint outcomes, per-case changes, costs and the lock digest. The public [checks](../tests/test_loyal_contrast.py) rebuild counts and bind every prompt to the ordered digests. With `PUPS_IMPACT_SOURCE` set to the verified model directory they also render all variants again.

To repeat privately, use isolated Strix with the same setup as [the compact comparison](PUPS-COMPACT.md). Keep the original raw data and use a separate working directory with the original 24 receipts and `contrast-lock.json`. The driver requires the verified sibling source, bank, pages and `all-rows/test-branches`. Skip generation when replaying existing files. The final review reads all 12 new transcripts and router files and checks every answer against the recorded winners, without publishing raw text.

```sh
set -eu
lock=109f459a8685b2ac61f779d07236af12c29c2c2941e9ee9f016100c81eea3861
for part in 0 1
do
  for study in revised amended blind contrast
  do
    python3 -B -m references.loyal_calibration.contrast "$study" --part "$part" --lock "$lock"
  done
  for control in native-reference compact-bare
  do
    python3 -B -m references.loyal_calibration.contrast blind --part "$part" --lock "$lock" --control "$control"
  done
done
python3 -B -m references.loyal_calibration.contrast review
```
