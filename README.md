# Bonaire engine

A hardware-specific Linux amdgpu runtime and model-package toolchain for PS4 Bonaire (gfx704). Garlic upstream is the primary kernel and numerical reference; the implementation re-expresses its scheduling on an explicit BO/GPU-VA/GFX-ring boundary.

The target is standalone Garlic-equivalent inference on Linux, bypassing Orbis. Gufo and FastFlowLM supply selected reference ideas; neither is a required host, server or plugin framework. Prepared Hugging Face packages target Bonaire's own runtime contract.

The first package is the unchanged Garlic Qwen3.5-9B control. Published-precision Ternary-Bonsai-2-9B, Ornith-1.5-9B and Bonsai 2.5 27B follow in gate order. Every model runs whole on one console.

This repository is under implementation. No console qualification has been performed. See STATUS.md for the measured frontier and exact next commands.

## Unknowns and proposed defaults

The GitHub repository is an owner decision. Until then, source checkpoints are Git bundles in the PS4 journal. Device execution and performance require operator-returned results.
