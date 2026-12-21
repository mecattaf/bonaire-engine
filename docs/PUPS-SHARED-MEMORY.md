# Sharing knowledge across independent Pups replicas

**Keep the checkpoint immutable.** A useful first experiment shares an authorized, versioned reference between agents. That lets us test whether an answer travels to a different role and survives a rewording. All four consoles can use the same release of Pups without learning a reader. Their prompt state still belongs to each individual run.

## Why the papers matter

[XMemTransfer, table 11](https://arxiv.org/pdf/2608.17050v6#page=26) reports relative test perplexity reductions of 1.6–15.7% across nine source/target pairs. A new target learns to read a frozen source memory. [The implementation](https://github.com/OLAResearch/XMemTransfer/tree/f54b2320fe19d11a0042473d6c9c43355eaab035) aligns keys across tokenizers. Even random memory with a trained reader can help in some conditions. Compare a learned table to a same-size random one and scramble addresses separately. Perplexity alone gives no estimate of success recalling a new fact.

[User as Engram](https://arxiv.org/abs/2606.19172v1) combines shared training with user-specific edits. On its synthetic schema the three-seed comparison with per-user LoRA gives 41.2% vs 7.3% on [indirect_any](https://arxiv.org/pdf/2606.19172v1#page=42), which accepts a [substring anywhere in the completion](https://arxiv.org/pdf/2606.19172v1#page=38). Direct scores are 100% and 98.8%. The abstract's 33,000× storage claim conflicts with the body. The latter uses that ratio for [excess loss on unrelated text](https://arxiv.org/pdf/2606.19172v1#page=5). Budget from the [per-user storage figures](https://arxiv.org/pdf/2606.19172v1#page=22) of about 88 KB vs 14.2 MB, roughly 160×, excluding shared components. Those bytes describe a different model and training scheme.

## What the public records actually show

The [SharedEngramMemorySite experiment](https://github.com/2134321/SharedEngramMemorySite/tree/7c8df4e183c700354147fd5f5e41081cd60fe160) gives frozen Qwen3.5-4B, Nemotron 3.5 Bolt and Nemotron 3 Nano 4B a [new shared table](https://github.com/2134321/SharedEngramMemorySite/blob/7c8df4e183c700354147fd5f5e41081cd60fe160/smem.py) with 12 heads of 65,536 rows × 64 values. It addresses lowercased words and word pairs and triples. After setup, one model supplies gradients for a ten-fact update and two others answer questions about fictitious companies and cities.

We independently paired the saved correctness flags on Strix. Each entry below is a percentage-point change from the same questions before writing. There are 1,080 paired answers per cell across six sequences, three writers, two other readers, ten facts and three prompts. The observations share facts, readers and setup runs. Forced and reverse questions use the state immediately after the relevant writer. Free responses use the state after all three writes.

| Training and write format | Choose city | Generate city | Choose company given city |
|---|---:|---:|---:|
| Initial setup, fixed sentences | +62.69 | +50.46 | — |
| Initial setup, paragraphs | +3.80 | +0.46 | — |
| Paragraph confirmation, plain | +26.67 | +19.07 | +0.19 |
| Paragraph confirmation, extra STEM | +20.00 | +17.78 | +0.09 |
| Paragraph confirmation, extra general text | +26.85 | +19.44 | −0.19 |

The plain confirmation recovered 296 previously missed forced choices and lost eight. Reversing the relation gained 21 and lost 19. Even the strong result in one direction gives little reason to infer a usable reverse index. [Replaying the writes](https://github.com/2134321/SharedEngramMemorySite/blob/7c8df4e183c700354147fd5f5e41081cd60fe160/after_para.py) changed 59 of 1,620 post-write correctness flags for plain and 26 for STEM, counting the writers too. Both matched all pre-write flags.

After 200 writes, the oldest 20 batches still gained 58 points on the selected forced questions. General performance fell. The following averages give equal weight to MMLU (pooled), WinoGrande, HellaSwag, ARC-Challenge and PIQA, using length-normalized accuracy for the last three. Pairing is by question and seed. The 200-write and paragraph studies are separate.

| Change in points | Qwen | Bolt | Nano |
|---|---:|---:|---:|
| Initial setup vs memory off | −4.55 | −1.15 | −5.69 |
| After 200 writes vs off | −5.93 | −1.70 | −7.86 |
| Plain paragraph replay vs off | −1.23 | −0.35 | −2.00 |
| Same replay vs plain setup | −0.16 | −0.22 | −0.01 |
| STEM replay vs off | −0.38 | −0.13 | −0.50 |

Setup accounts for much of the observed loss. Always keep both baselines. These estimates are descriptive, with no new confidence intervals or equivalence claim.

A [separate single-seed trial](https://github.com/2134321/SharedEngramSite2/tree/f757a536f8ff2b8d195cecf1a570cf399a66fcaf) changed the key scheme to include single words, increased table count from eight to twelve, added dropout and retuned strength. Comparing the two written conditions on 60 facts per direction with three held-out templates, TinyLlama → Qwen3.5-2B forced accuracy went from 6.1% to 72.8%, the opposite direction from 8.3% to 38.9%. On familiar phrasing, scores fell from 88.3% to 80% and 93.3% to 55%. TinyLlama WikiText perplexity with the revised scheme was 21.91 off, 41.34 after setup and 38.69 after writing. The bundled changes and checkpoint selection limit causal conclusions.

## What 16× buys

The [November 12 field note](https://www.rhino.ai/insights/field-notes/model-memory) reports a different trial. Qwen3-1.7B writes ten synthetic company facts in 80 gradient steps. A previously trained reader injects values into two layers of frozen Qwen3.8-27B. On 60 fresh facts, ten-way city selection improved by 62.2 points (reported 95% interval +51 to +73). Two readers achieved that gain. Their five-task average changes were zero and −1.1 points. These are author reports. Neither repository above contains the matching 27B trial in the records audited here.

The estimated **update compute** ratio is 26.9/1.72 ≈ 15.6. Reported elapsed speedup on H100 hardware was 2.4×. At roughly 22 vs 1.4 PFLOP per ten facts, a 120 PFLOP reader setup takes about six such updates to recover before other costs. No PS4 inference speedup follows from that calculation.

## A bounded experiment for Pups

Keep [Pups' own addressing and packed rows](PUPS-DIALECT.md) unchanged. The learned interfaces above require training and a different memory layout. [An address overlap](PUPS-EDIT.md) does not identify a safe place to store a fact.

1. Prepare 20 synthetic, unambiguous owner/project pairs, ten withheld pairs, two conflicting versions and two user scopes. Keep procedural skills separate from facts. Assign a source, scope, revision and expiry to each fact.
2. Hold questions and context budgets fixed across no reference, matched-length unrelated brief, correct brief and stale brief. Test both directions, new wording, free generation, forced choice and abstention. Score retrieval misses separately from reading failures.
3. Give each replica the same authorized revision through a read-only lookup. Require source and revision in the answer. Reject stale or mixed revisions before prompting, invalidate affected [snapshots](PUPS-SNAPSHOT.md), then exercise rollback and reconnect. Require zero cross-user disclosures and zero stale answers. Record harm on unrelated prompts, extra prompt tokens and latency. This protocol remains unqualified on console.

## Recount

[The reader](../references/loyal_shared.py) verifies selected code and config files against three upstream locks and separately pins seven compressed score files and two JSON results. Locks alone cannot authenticate later outcomes or establish registration chronology. We did not run donor code, re-grade text or repeat training. With the two source trees at the linked commits in `SHARED` and `SITE2`, run on compute from this checkout.

```sh
~/.local/bin/runtime-test -- python3 -B -m unittest discover -s tests -p test_loyal_shared.py -v
~/.local/bin/runtime-test -- python3 -B -m references.loyal_shared "$SHARED" "$SITE2" > "$OUT/summary.json"
cmp "$OUT/summary.json" qualification/evidence/2026-12-21/loyal/shared/summary.json
```

[The saved recount](../qualification/evidence/2026-12-21/loyal/shared/summary.json) includes file digests, paired gains and losses, per-task changes and both directions for each key scheme.
