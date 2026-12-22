# Bonaire engine

A Linux amdgpu runtime and offline model-extension toolchain for the original
2013 PS4's Liverpool GPU, using Bonaire/gfx704 kernels. Garlic upstream is
the primary kernel and numerical reference; the implementation expresses
its scheduling on an explicit BO/GPU-VA/GFX-ring boundary.

The target is standalone Garlic-equivalent inference on Linux, bypassing
Orbis. The [extension catalogue](docs/EXTENSIONS.md) follows Gufo's pinned
source, component and contribution contracts while retaining Bonaire's own
constrained runtime. Gufo and FastFlowLM are references, not required hosts.

The [Pack of Pups field index](docs/PUPS-STUDIES.md) links the studies,
decisions and operator material. [Pack of Pups on one original PS4](docs/PUPS-NATIVE.md) now has a guarded
CPU trial, a native GPU schedule and a 16K recall result on Strix.
The [separate layer-major CPU experiment](docs/PUPS-LAYER-PREFILL.md)
cut long-prompt expert traffic from 329.31 GB to 10.57 GB at equal
slot counts. On 15,916 IDs of repository code, the same change reduced
508.18 GB to 8.64 GB and preserved every observed router ranking and
vocabulary hash. These are application reads measured on Strix. The
[loader tests](docs/PUPS-COLD-BUFFERS.md) separately cover interrupted
starts. The [same-input receipt checks](qualification/pups_check/README.md#the-separate-seven-chunk-comparison)
distinguish the two guarded previews.
[The fork audit](docs/PUPS-FORK-AUDIT.md) covers 61 Garlic descendants,
DarkGarlic and Vampyre. PS4 execution is unverified. The
[dense Loyal 6GB 27B](docs/LOYAL.md#original-loyal-6gb-on-one-machine)
is a separate single-console candidate.

[Choosing how much help to give Pups](docs/PUPS-RESEARCH.md) collects
the unaided, retrieval, dependency lookup and prefix-reuse experiments.
[Specializing Pups](docs/PUPS-SPECIALISTS.md) compares tool selection
and a frozen-model experiment with separate low-rank adjustments.
[The matched trials](docs/PUPS-DECISIONS.md) compare stock Pups, dsh-specific
LoRA, a fitted readout and repeated layers at two answer budgets.
The [engine audit](docs/PUPS-ENGINE-AUDIT.md) and [workflow review](docs/PUPS-METHOD-AUDIT.md)
map the remaining gaps. Start with [the human rehearsal](docs/PUPS-HUMAN-REHEARSAL.md)
to record controller actions and observed screens before considering automation.
[Check attended admission first](docs/PUPS-ADMISSION.md) before console work.

The first package is the unchanged Garlic Qwen3.5-9B control. Published-precision Ternary-Bonsai-2-9B, Ornith-1.5-9B and Bonsai 2.5 27B follow in gate order. Every model runs whole on one console.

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

Whole-model inference and runnable model publication remain open. Device execution and performance require operator-returned results. Existing PS4-journal Git bundles remain recovery snapshots.
