# A small-context worker on one original PS4

**Start with the least expensive route that can be checked.** A self-contained question may need no help. A project question may need one fact that the model cannot know. A repetitive job may need a procedure. Give a deterministic tool the work it can prove, including exact source lookups. Keep the existing Linux path, published model and factory disk unchanged.

The [LoyalAI checkpoint](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) is Qwen4-35B-A3B derived. The [6GB dense model and CHiPS](LOYAL.md) are separate Qwen3.8-derived 27B candidates. In Pups the 256 experts per layer are numerical functions. Eight are routed per token per layer. Multiple agents require separate sessions, tasks and verification.

## Choose a route for the task

| Evidence at dispatch | First route | What to check |
|---|---|---|
| Everything needed is in the request | Send only the task and output contract | A test, a parser with semantic checks or a known answer |
| Fully specified static fact | [Direct lookup](PUPS-RESOLVE.md) | Source revision, exact span and completeness. Stop on unresolved ambiguity. |
| One local detail, unfamiliar wording | [Cited reference](PUPS-RETRIEVAL.md) or source lines | Confirm the returned passage actually contains the missing fact. A similarity score cannot establish it. |
| Repeated transformation | [Brief or distilled procedure](PUPS-PROCEDURE.md) | Compare with trusted tooling. Check bindings, side effects and output format. |
| Related questions, same revision | [One prepared prefix](PUPS-BRANCHES.md), changing suffix | Match exact tokens, keep requests in one trust boundary and charge setup. |
| Stable set of known tools | [Compare a compact contract and the native schema](PUPS-SPECIALISTS.md) | Validate arguments, corrections and abstentions. Keep authorization external. |
| Missing prerequisites or failed verification | Get the missing evidence, then escalate or decline | Do not keep resampling the same prompt and treating agreement as proof. |

[When to add context](PUPS-ROUTING.md) compares unaided prompts and selective escalation. [Reading a call graph](PUPS-IMPACT.md) and [answering factual questions](PUPS-FACTS.md) show different tradeoffs. There is no single best context length. These are small offline studies with fixed tasks and explicit scoring. No PS4 inference has been measured.

The first useful product of a stronger model is a reusable task definition, a relevant source selection, an example if needed, a failure detector and an escalation rule. This follows the procedure-building approach in [Tunguz’s skill distillation essay](https://tomtunguz.com/the-pi-agent-skill-distillation/). Every reference needs an owner and revision. Keep active facts in the reference bank. Keep the procedure and its tests separately versioned. An API change should invalidate only the dependent material after rechecking the dependency graph. Any changed token within a saved prefix invalidates that state.

## Seven saved reports ranked for this machine

Priority reflects present usefulness on one original console with no purchases and unchanged weights. The operator supplied the posts. The linked primary sources and local experiments have different evidentiary weight. None of the forum hardware timings is our benchmark.

| Priority | Post | Decision and evidence |
|---|---|---|
| 1 | [utsapoddar/engram](https://github.com/utsapoddar/engram/tree/0846b89605e96a558524c06bf67ad54ce4e8e89d), Markdown retrieval | Most immediately useful. Carry forward [FTS5, provenance and rank fusion](PUPS-RAG.md). Precompute the bank on Strix. Short cited explanations improved first-token choices from 6/24 to 15/24 in the [small study](PUPS-RETRIEVAL.md). A topic hint alone scored 6/24. |
| 2 | Qwen4 IQ4_XS with Q4, Q8 and BF16 lookup | The reported GPU decode rates were close with nearly all experts resident. [Fixed lookup IDs](PUPS-WIDTH.md) gave 11,386 requests in four page-contained layouts. Keeping Loyal’s exact scales beside the trits reduced the original separate-plane count from 22,719. This is a placement result, without a precision change. |
| 3 | Lossless Btrfs/Zstd on BF16 n-grams | Our [frame samples](PUPS-PACKSIZE.md) reproduce about 22% savings on original BF16 with 128 KiB frames. Prepared Pups at 4 KiB and level 15 saved 2.09% before alignment. Cold 128 KiB level 15 replay amplified logical bytes 30.35 times. Keep the page layout. |
| 4 | [EngramEdit](https://arxiv.org/abs/2610.10533) | The paper edits a LongCat model using a [separate exact-key correction](PUPS-EDIT.md). With Pups-like short keys, 10 of 12 similar names matched an unwanted key in our [read-only pilot](PUPS-FACTS.md). Use qualified symbols and revision checks today. Learned updates require separate validation. |
| 5 | [Shared memory](https://github.com/2134321/SharedEngramMemorySite) and [XMemTransfer](https://arxiv.org/abs/2608.17050) | Readers need training. Our [recount](PUPS-SHARED-MEMORY.md) found a 26.67-point forward multiple-choice gain but only 0.19 points in reverse on the plain paragraph confirmation. The follow-up’s 16× estimate concerns update compute. Share references and procedures across workers first. |
| 6 | Qwen3.8 Next 51B n-gram Q8 substitution | Different model, memory and hardware, with no supplied quality control. The [linked gist](https://gist.github.com/komikndr/b17955e1a80ce6ede9a3115f16216bc5) did not supply the claimed stitching script in the versions reviewed. Our [activation substitution](PUPS-PROPAGATION.md) changed the highest token on only 6/108 positions yet affected every full-attention layer. Keep model-specific state separate. |
| 7 | Small OLMo decoder with a large Engram | Valuable [training precedent](PUPS-SMALL.md) for a future model. The reported early coherence also involved teacher targets, transferred embeddings and output projection. None isolates a gain for this frozen checkpoint. |

## Three different kinds of reuse

* **Published lexical memory.** Sixteen addressed rows per position. The [paired weight study](PUPS-PAIR.md) reproduced every logical trit and scale of the Pups lookup table from the original BF16 table with a four-update rule. This is an observed match. The publisher’s calibration process and [expert exceptions](PUPS-BOUNDARY.md) remain unresolved. No model files were changed.
* **Sequence state.** Identical lexical rows can still produce [different contextual additions](PUPS-GATES.md). A saved prefix carries KV, recurrent, convolution and sparse-index state. [Restart across processes](PUPS-SNAPSHOT.md) can survive model unloading with a private authenticated receipt. The faster in-process path expires on exit. Both are lab-only.
* **Expert residency.** [Observed demand](PUPS-PROFILES.md) helped slightly in one four-role trace. A static expert preload was worse. [Paired routing](PUPS-FORWARD.md) and [answer comparisons](PUPS-ORIGINAL-CHOICES.md) show why to profile the deployed checkpoint itself.

## Where the memory goes

The advertised 3.4 GB active set is insufficient to size the application. The [CPU budget](PUPS-NATIVE.md) reserves 3,008 MiB for fixed arrays, state and workspace and 432 MiB for the system. The model stays on storage and requested records occupy bounded cache slots. Each expert miss costs 850,688 logical bytes. One uncached position can require 320 experts, 272.22 MB. The existing 16K FP16 attention allocation is 320 MiB, or 20 KiB per position across ten layers. Thirty additional layers carry recurrent state. A shorter prompt saves work immediately. It does not release that preallocated KV capacity in this build. Reducing the allocation would need a separate validated operating mode.

The [existing disk](PUPS-LOCAL-DISK.md) could eventually store an offline text bank. It has no approved writable space in this plan. Keep the bank on the NAS, query there or on Strix, and send only the selected evidence. [Attended admission](PUPS-ADMISSION.md) precedes any console run. [Multiple independent workers](PUPS-TEAM.md) are a later question of verified throughput, boot costs and shared Ethernet capacity. No model sharding or always-on service is required.
