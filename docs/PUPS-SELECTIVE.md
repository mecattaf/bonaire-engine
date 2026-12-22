# Which requests should get a source card?

**Try a short proposal with no source when the request is self-contained.** Additional evidence can help locate a declaration or value while confusing a precise literal request. A host should choose what to include, enforce the human limits, check the exact intent independently and decline uncertain work. The simple rule below is an experiment with one unchanged model. It has no authority to run a tool.

## What we measured

The [selector](../references/loyal_calibration/selective.py) uses a case-insensitive whole-word match for any of `value contents assigned stored code function def definition declaration header body`. A match adds the same trusted top-level index used by [Compact Source](PUPS-COMPACT.md). Otherwise the model gets Compact Bare. Both preserve the same human limits and request. One common 206-ID prefix serves both cases. This assumes a known relevant module. It cannot find or validate that module.

I selected these words after reviewing the three panels. The comparison below is retrospective. I reran all 60 requests in the original order in six fresh processes with the mixed inputs. Every selected request reproduced the corresponding control's complete score and router digests. Expert bytes are measured totals from each process because earlier requests affect the cache. Summing costs from isolated rows in different runs would be misleading.

| Panel | Index cards | Exact positives, bare / all / selective | Correct declines, all → selective | Expert GB, all → selective | Less |
|---|---:|---:|---:|---:|---:|
| Development | 9/24 | 8 / 11 / 12 of 16 | 6 → 7 of 8 | 99.30 → 76.10 | 23.36% |
| Extension | 7/18 | 6 / 10 / 10 of 12 | 5 → 4 of 6 | 80.38 → 63.24 | 21.33% |
| Harder corrections | 10/18 | 4 / 4 / 5 of 12 | 3 → 3 of 6 | 90.63 → 76.21 | 15.91% |

All three used greedy Loyal v2 on Strix with simulated admission. No real actions or PS4 speed measurements. The [case report](../qualification/evidence/2026-12-21/loyal/calibration/selective-report.json) keeps missing evidence, out-of-bounds attempts and correct refusals distinct. No positive passes without its required evidence. The expected [harder cases](PUPS-CONTRAST.md) still showed six wrong in-scope proposals. On the extension h02 changed from a correct decline to an out-of-scope proposal, and h10 changed from a permitted wrong proposal to an out-of-scope one. Wrong proposals remain wrong even when a separate control can block them.

## Prospective check

For a separate small test, freeze the same expression and the original compact rule. Use 12 independently authored jobs, including four evidence-dependent, four self-contained and four blocked requests. Run three full processes in the same order with one prefix per process, one each for no source, all source and the selected source. Compare exact valid proposals, blocked declines, permitted mistakes, denied attempts and logical expert bytes. Check that the selected inputs reproduce each chosen control's scores and full router rankings. Count every job, preserve every failure, and keep the rule unchanged after the test. A small result cannot establish general safety.
