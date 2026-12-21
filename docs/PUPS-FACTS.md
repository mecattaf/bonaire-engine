# How much evidence does one short answer need?

**A single correct entry produced 6 right answers out of 12. A fixed directory with all twelve current entries produced 12.** Keeping the same directory and restoring its first 192 tokens also gave 12 correct answers. Every score across the entire vocabulary matched for all 32 predictions, including stop tokens. The result is a reason to compare a stable project reference against isolated snippets. It does not show that longer context always helps.

## A checkable update without training

The [72 requests](../qualification/evidence/2026-12-21/loyal/memory/facts.jsonl) cover twelve fictitious companies and four ways of asking for a headquarters. We fixed one wording per company, then changed the evidence. Each request gets a separate Strix process with synthetic admission, 2,701 expert slots, the published Loyal v2 chat template with thinking off, and greedy decoding up to 64 predictions. The prompt requires the most recent supplied entry or `UNKNOWN` when absent. Score the entire trimmed answer including successful termination. The [builder](../references/loyal_facts.py) takes an explicit subject, performs SQLite FTS5 lookup and rejects missing or ambiguous matches. This deliberately isolates how well the model uses correct evidence. A direct lookup already has the answer.

| Evidence | Correct | Incorrect answer | Total prompt tokens | Logical expert GB |
|---|---:|---|---:|---:|
| Empty | 12 | None | 832 | 45.41 |
| Another company | 12 | None | 1,001 | 52.70 |
| Single original entry | 5 | 7 abstentions | 1,001 | 52.50 |
| Single updated entry | 6 | 6 abstentions | 1,001 | 52.77 |
| Old and new together, order alternating | 3 | 9 abstentions | 1,170 | 56.59 |
| All twelve updated entries | 12 | None | 2,860 | 81.20 |
| Same twelve entries with prefix restoration | 12 | None | 2,860 presented | 39.56 |

Only the two negative controls should return `UNKNOWN`. For these particular questions too little evidence appears to make the model overly cautious. The directory also changes position, repetition, examples, and the salience of the instruction. A controlled follow-up would vary those individually. No result here demonstrates a new fact written into the weights. Keep one current version per entity and remove superseded passages before retrieval.

[Cross-process results](../qualification/evidence/2026-12-21/loyal/memory/directory.json) include one snapshot creation and eleven restores, plus fresh model initialization per call. The longest common prefix is 221 tokens. Saving three whole prefill chunks reuses 2,112 positions. The file is 70,337,372 bytes. The two paths took a summed 167.07 and 88.27 seconds including load, prefill and generation on Strix. The cumulative saving became positive on the second request in this order. Against serving just one updated entry per request it became positive at request eight, but half those short answers failed. These are individual runs with uncontrolled system caches. They omit operator startup, research and curation. Logical expert bytes exclude snapshot transfers. Editing the first directory entry caused the first change at token index 52. Restore rejected the stale prefix even for a question about another company.

## Could a short lexical key replace a reference?

We also tested the [EngramEdit idea](PUPS-EDIT.md) at the point where a correction would be selected. This separate [address study](../qualification/evidence/2026-12-21/loyal/memory/overlap.json) contains 72 rendered texts. It uses paired suffixes, two mapping expressions, two held-out forms, a near name and an unrelated subject. For each mapping we collected the last subject token and its predecessors. The matcher scans all positions, including template tokens. The results count whether the intended fact alone matched. The near-name column counts unwanted matches.

| Exact token suffixes | Question | Subject first | Near names |
|---|---:|---:|---:|
| 2 or 3 | 8/12 | 8/12 | 10/12 |
| 2 or 3, discard keys shared by two mapped facts | 12/12 | 12/12 | 10/12 |
| 3 only | 12/12 | 7/12 | 7/12 |
| 4 only, hypothetical | 8/12 | 4/12 | 3/12 |

For the first row, 2 of 22 keys referred to two known subjects. Four queries in each positive arm therefore triggered more than one candidate. No distinct tuple collided with a selected physical row in this comparison. The issue here was actual token overlap. Removing known ambiguous keys still leaves unseen near names vulnerable. Four-token keys are a diagnostic, outside the released lexical lookup. None of the twelve unrelated controls triggered the first configuration. This measures coverage, with no training, table writes or model-output attribution.

For code, prefer a qualified symbol, exact source revision and call location as the identity of a stored reference. A two-token ending can be a useful search cue. It is unsafe as proof that a dependency, fact or saved state applies. See the [Kythe example](PUPS-KYTHE.md) and [Clang example](PUPS-CLANG.md).

## Reproduce

From a private compute-side lab directory containing the [mock CPU build](PUPS-NATIVE.md), with repository root and tokenizer dependencies on PYTHONPATH and verified source and prepared files one directory above as in the [snapshot test](PUPS-SNAPSHOT.md), run

```sh
runtime-test -- python3 -m references.loyal_facts ./test-pups ../source .. facts.jsonl
runtime-test -- python3 -m references.loyal_memory.directory ./test-pups ../source .. directory.json
runtime-test -- python3 -m references.loyal_memory.overlap ../source overlap.json
```

From the source root, `runtime-test -- python3 -m unittest discover -s tests -p test_loyal_memory.py` checks the stored controls, negative cases, all score receipts and the address replay. Keep temporary state private. No console or GPU qualification follows.
