# Bonaire engine

A Linux amdgpu runtime and offline model-extension toolchain for the original
2013 PS4's Liverpool GPU, using Bonaire/gfx704 kernels. Garlic upstream is
the primary kernel and numerical reference; the implementation expresses
its scheduling on an explicit BO/GPU-VA/GFX-ring boundary.

The target is standalone Garlic-equivalent inference on Linux, bypassing
Orbis. The [extension catalogue](docs/EXTENSIONS.md) follows Gufo's pinned
source, component and contribution contracts while retaining Bonaire's own
constrained runtime. Gufo and FastFlowLM are references, not required hosts.

## Pack of Pups on one original PS4

[PS4 paired inference measurements](docs/PUPS-PAIR-RESULTS.md) cover the
64-output coding comparison, the cost of expert misses, and exact prompt
restore. [Garlic transfer decisions](docs/PUPS-GARLIC-TRANSFER.md) distinguish
implemented work from open experiments.

**Pack of Pups v2 completed GPU inference on an original CUH-1003A.**
See [GPU trials, limits and reproduction](docs/PUPS-GPU-TRIAL.md).
The [field index](docs/PUPS-STUDIES.md)
separates Strix measurements, offline replays and operator instructions.
Start with [the visible controller rehearsal](docs/PUPS-HUMAN-REHEARSAL.md).
Review
[attended admission](docs/PUPS-ADMISSION.md) before Linux work.

There are three guarded CPU previews. Begin with the [December 21 original](docs/PUPS-NATIVE.md).
The [layer-major preview](docs/PUPS-LAYER-PREFILL.md) comes next under separate
review. Only after a matching layer comparison consider the optional
[grouped preview](docs/PUPS-CPU-CROSSOVER.md). Keep the three extractions
separate. Check [each receipt](qualification/pups_check/README.md) before
[comparing the same 443 IDs](docs/PUPS-COMPARE.md) on one boot.

On Strix, layer-major processing of a 15,916-ID code prompt reduced
logical expert reads from 508.18 GB to 8.64 GB over the prompt and
four predictions, with 2,048 slots on both paths.
All observed router rankings and vocabulary hashes matched. Console time,
network transfer and cooling still need measurement. Separate experiments
cover [startup](docs/PUPS-COLD-BUFFERS.md), [Engram page reuse](docs/PUPS-SWEEP.md)
and [expert cache growth after prefill](docs/PUPS-GROWTH.md).

[Four related requests on one model](docs/PUPS-FOUR.md) can share prompt
work and [verify predictable syntax](docs/PUPS-VERIFY.md). The [network study](docs/PUPS-UPLINK.md)
simulates four machines sharing one gigabit NAS uplink. Both studies count
expert requests. The [compact prompt study](docs/PUPS-COMPACT.md),
[contrasting inputs](docs/PUPS-CONTRAST.md), [selective context](docs/PUPS-SELECTIVE.md)
and [project batches](docs/PUPS-PROJECTS.md)
explore which work to give each model and how to check the answers.

[Choosing how much help to give Pups](docs/PUPS-RESEARCH.md) collects
the unaided, retrieval, dependency lookup and prefix-reuse experiments.
[Specializing Pups](docs/PUPS-SPECIALISTS.md) compares tool selection
and a frozen-model experiment with separate low-rank adjustments.
[The matched trials](docs/PUPS-DECISIONS.md) compare stock Pups, dsh-specific
LoRA, a fitted readout and repeated layers at two answer budgets.
The [engine audit](docs/PUPS-ENGINE-AUDIT.md) and [workflow review](docs/PUPS-METHOD-AUDIT.md)
map the remaining gaps. [The fork audit](docs/PUPS-FORK-AUDIT.md) covers
61 Garlic descendants, DarkGarlic and Vampyre. The [GPU schedule](docs/PUPS-EXECUTOR.md)
still needs physical validation. The [dense Loyal 6GB 27B](docs/LOYAL.md#original-loyal-6gb-on-one-machine)
is a separate single-console candidate.

## Garlic control and prepared model families

The first package is the unchanged Garlic Qwen3.5-9B control. Published-precision Ternary-Bonsai-2-9B, Ornith-1.5-9B and Bonsai 2.5 27B follow in gate order. The design assigns each whole model to one console.

The first [physical Linux 9B engineering trial](docs/operations/live-linux-9b.md)
generates text on the original PS4 GPU. Full console qualification, exact
Orbis parity and the other prepared model families remain open. See STATUS.md
for the measured frontier and operator entry points.

Source, tests, donor provenance, numerical receipts and the adaptation map live in this public repository. Compiled diagnostic drops and exact laboratory binaries are preserved as release assets. Incomplete preparation work is public on Hugging Face; runnable model packages remain gated. Weights stay outside this Git repository.

The [original-console diagnostic preview](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-original-2013-2026-12-04)
contains the hardened host tools and source. Its console gates remain open.
The [initial November release](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-2026-11-27)
remains preserved with its original identities.

Start with the [two-phase original-console arrival plan](docs/operations/original-2013-arrival.md),
[supervised headless run card](qualification/run-cards/original-2013-headless.md),
[extension guide](docs/EXTENSIONS.md),
[Gufo automation lessons](docs/GUFO-AUTOMATION.md),
[package formats and current outputs](docs/PACKAGES.md),
[recovery instructions](docs/RECOVERY.md), the
[pinned public artifact catalog](preservation/catalog.json) and the
[archived research context](docs/research/README.md).

Nine variants now have actual reversible prepared weights. Eight are public
across the five families below; all 114 remote files were independently
downloaded and all eight original GGUFs reconstructed exactly. These are
offline preparation artifacts with inference disabled. Ornith's local
preparation passed, but its weight publication is held for licence material.
[Immutable revisions and recovery receipts](preservation/prepared-2026-12-04/README.md).

| Prepared family | Published variants |
|---|---|
| [Bonsai 2 2B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared) | PTQ1_0, PQ2_0; tied head and block-512 conventions have separate proofs |
| [Bonsai 2 9B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-9B-Bonaire-Prepared) | PTQ1_0, PQ2_0 |
| [Bonsai 2.5 27B](https://huggingface.co/mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Prepared) | PTQ1_0, PQ2_0; no console-fit claim |
| [Maple Preview](https://huggingface.co/mecattaf/Maple-Preview-Bonaire-Prepared) | TQ1_0 / Q4_K head; full native bundle remains blocked |
| [Qwen3 0.6B](https://huggingface.co/mecattaf/Qwen3-0.6B-Bonaire-Prepared) | Q8_0 |

The [model roadmap](docs/MODEL-ROADMAP.md) defines the remaining graph and
frontend work. [Contributing](CONTRIBUTING.md) explains the source/receipt
binding and the separate hosted versus attended-console review path.
The [shared exact text component](preservation/text-components-2026-12-04/README.md)
is also published and fully recovered, with native CPU frontend evidence.
For arrival, use the [one-page checklist](docs/operations/ARRIVAL-CHECKLIST.md)
alongside the full two-phase guide.
The older no-weight preservation previews remain unchanged:

| Preparation preview | Current scope |
| --- | --- |
| [Ternary-Bonsai 2 9B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-9B-Bonaire-Preview) | Kernels, descriptors, source and selected numerical proofs; no weights. |
| [Bonsai 2.5 27B](https://huggingface.co/mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Preview) | Kernels, descriptors, source and actual gate-basis proof; no weights. |
| [Ornith 1.5 9B](https://huggingface.co/mecattaf/Ornith-1.5-9B-Bonaire-Preview) | K-quant groundwork, source identity and receipts; no weights. |

## Unknowns and proposed defaults

Whole-model qualification and runnable package publication remain open for the prepared families. Device execution and performance require operator-returned results. Existing PS4-journal Git bundles remain recovery snapshots.
