# First-token engineering choices on Qwen4 and Pack of Pups

This comparison uses the twelve development questions already in the
[native decision panel](../qualification/evidence/2026-12-21/loyal/cycles/decision.json).
There is one response per model per question. These prompts are known
examples with choices supplied. There is no free-form programming, tool
use or generated reasoning. A change of one answer moves the total by
8.3 percentage points.

## Matched results on Strix

**Both models got 5 of 12 greedy answers right. They agreed on only
three correct answers.** The top token differed in eight of the twelve
cases. Under the letter constraint, Qwen got 7 right and Loyal got 6.
Both got five of those right, and both missed the page count, list
aliasing, buffer bounds and cache-miss questions. Even a unanimous
pair can be wrong.

| Score from the [paired run](../qualification/evidence/2026-12-21/loyal/original-choices/paired.json) | Qwen4 | Pack of Pups | Earlier native Pups |
|---|---:|---:|---:|
| Greedy correct | 5 | 5 | 5 |
| Greedy invalid | 3 | 1 | 1 |
| Forced correct | 7 | 6 | 6 |

The following letters are the highest-ranked A–D options. A parenthesis
shows the actual first token when full-vocabulary greedy selection gave
an invalid answer. This means only that the model missed the requested
one-letter format. Longer responses were never evaluated.

| Case | Key | Qwen4 | Pack of Pups |
|---|---|---|---|
| Bank size | D | D | B |
| KV size | A | A (`**`) | A |
| Wire time | B | B (`#`) | A |
| Page count | C | D (`The`) | B |
| Python slice | D | B | D |
| Python alias | A | B | D |
| Integer width | B | B | B |
| Buffer bounds | C | D | A |
| Write retry | D | D | D |
| Lease deadline | A | A | A |
| Dependency chain | B | B | B (`**`) |
| LRU misses | C | D | D |

The packed Python reference reproduced all twelve native top IDs and
all twelve forced decisions. Scores can differ between implementations.
For example, the winning A–D margin on the deadline question was 1.72 in
Python and 2.18 in the native run. Across Qwen and Loyal the mean
full-vocabulary TV was 0.5443 and the mean KL was 1.2151 nats. These
describe predictions under this fixed format, without a population
accuracy estimate.

## Matching the inputs

The [fixture](../references/loyal_choices.py) supplies lane 0 (“Answer
directly.”), rotation 0 and thinking off. Rotation 0 retains the case's
own offset. The correct letter cycles D, A, B, C three times. No model
receives the key. We check the [native rows](../qualification/evidence/2026-12-21/loyal/cycles/decision.jsonl)
against their SHA-256 and revalidate all 192 cells using the same
[panel rules](../references/loyal_panel.py) before aligning these twelve
cells by name, lane, rotation, offset and prompt length.

The original Qwen tokenizer in `tokenizer-compat/` and Loyal's tokenizer
have the same SHA-256. Encoding each literal prompt independently using
each file produced identical IDs at all 1,221 positions. The prompt
strings already contain the system and assistant wrappers. Both tokenizers
encode A, B, C and D as single IDs 32 through 35 in that order. The
receipt stores every prompt's IDs and a SHA-256 for the text. The native
panel saved prompt lengths and answer data, so only the Python pair has
a recorded token-by-token comparison.

## What counts as an answer

**Greedy** uses the highest logit among all 248,320 output IDs. Any
non-letter is invalid and counts as a miss. **Forced** uses the largest
of just the four letter logits from that same prediction. The constraint
can turn an invalid format into a selection. It cannot change which
letter ranks highest. Ties favor the earlier ID.

The receipt gives the raw top five and A–D logits, letter ranking, gap
between the first two letters and model scores for the other's leading
ID. The numeric `greedy` and `forced` fields are option indices after
undoing the case offset. Zero means correct. A null means invalid.
Probability distances use the full vocabulary at temperature one. One
pair of identical choices can still have different probabilities.

## Reproduction and limits

Use the [same verified checkpoints and comparison receipts](PUPS-FORWARD.md)
and the [same math](../references/loyal_pair/forward.py) as the two-prompt
diagnostic. Both Python references use one unpadded chunk for each
prompt. They keep separate attention and recurrent histories, group
routed projections by expert across the twelve prompts, and reuse each
vocabulary weight tile for twelve independent final-position products.
The Qwen reader gives the kernel a random-access hint only while reading
input and n-gram embedding rows, then restores the normal hint. This
changes neither row selection nor weights.

The earlier native panel uses a different CPU implementation and chunks.
Its scores serve as a separate check on the packed reference. These
development cases do not establish benchmark retention, general skill
or console performance. They cannot separate the effects of model edits
from compressed weights and arithmetic.

Run from the Strix checkout with NumPy, Clang and tokenizers 0.22.2.
Use a fresh output directory and keep the original files read-only.

```sh
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 BONAIRE_LOYAL_THREADS=4
export TOKENIZERS_PARALLELISM=false BONAIRE_LOYAL_CLANG="$(command -v clang)"
runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_original_choices.py -v
runtime-test -- python3 -B -m references.loyal_pair.choices \
  "$SOURCE" "$BANK" "$QWEN" "$RECEIPTS" "$RESULT"
```
