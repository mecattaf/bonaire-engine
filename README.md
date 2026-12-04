# Bonaire engine

A Linux amdgpu runtime and offline model-extension toolchain for the original
2013 PS4's Liverpool GPU, using Bonaire/gfx704 kernels. Garlic upstream is
the primary kernel and numerical reference; the implementation expresses
its scheduling on an explicit BO/GPU-VA/GFX-ring boundary.

The target is standalone Garlic-equivalent inference on Linux, bypassing
Orbis. The [extension catalogue](docs/EXTENSIONS.md) follows Gufo's pinned
source, component and contribution contracts while retaining Bonaire's own
constrained runtime. Gufo and FastFlowLM are references, not required hosts.

The first package is the unchanged Garlic Qwen3.5-9B control. Published-precision Ternary-Bonsai-2-9B, Ornith-1.5-9B and Bonsai 2.5 27B follow in gate order. Every model runs whole on one console.

This repository is under implementation. No console qualification has been performed. See STATUS.md for the measured frontier and exact next commands.

Source, tests, donor provenance, numerical receipts and the adaptation map live in this public repository. Compiled diagnostic drops and exact laboratory binaries are preserved as release assets. Incomplete preparation work is public on Hugging Face; runnable model packages remain gated. Weights stay outside this Git repository.

The [initial lab preview release](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-2026-11-27) preserves compiled drops, source and checksums. It is unqualified on PS4 and is not a complete model-inference release.

Start with the [two-phase original-console arrival plan](docs/operations/original-2013-arrival.md),
[supervised headless run card](qualification/run-cards/original-2013-headless.md),
[extension guide](docs/EXTENSIONS.md),
[Gufo automation lessons](docs/GUFO-AUTOMATION.md),
[package formats and current outputs](docs/PACKAGES.md),
[recovery instructions](docs/RECOVERY.md), the
[pinned public artifact catalog](preservation/catalog.json) and the
[archived research context](docs/research/README.md).

| Preparation preview | Current scope |
| --- | --- |
| [Ternary-Bonsai 2 9B](https://huggingface.co/mecattaf/Ternary-Bonsai-2-9B-Bonaire-Preview) | Kernels, descriptors, source and selected numerical proofs; no weights. |
| [Bonsai 2.5 27B](https://huggingface.co/mecattaf/Ternary-Bonsai-2.5-27B-Bonaire-Preview) | Kernels, descriptors, source and actual gate-basis proof; no weights. |
| [Ornith 1.5 9B](https://huggingface.co/mecattaf/Ornith-1.5-9B-Bonaire-Preview) | K-quant groundwork, source identity and receipts; no weights. |

## Unknowns and proposed defaults

Whole-model inference and runnable model publication remain open. Device execution and performance require operator-returned results. Existing PS4-journal Git bundles remain recovery snapshots.
