> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# Incorporating the stopped PS4 support session and psX lineage

27 November 2026. Source reconciliation. Private harness provenance was omitted from this public copy; no transcript is included. Public source findings follow.

## The conclusions converge

The stopped session's final answer states the same target as this research: retain Garlic's optimized Qwen9B implementation as the reference, develop Bonsai-specific execution, and replace the active Orbis host with lean NixOS. It explicitly corrected an earlier conflation with the current Strix Gufo deployment. Its platform findings do not establish an active-Orbis requirement inside the kernels or a general Linux speed penalty.

Its early Agency/Cordis/harness compatibility branch is separate context. The current inference project remains the hardware-specialized runtime and model roster. Do not silently add harness/browser requirements or memory budgets to it.

## Boot and administration details worth retaining

Tom can perform initial display/controller setup but cannot keep display and Ethernet connected simultaneously. A prepared USB is acceptable. The installation plan should establish saved network/boot settings before the console moves to the Ethernet-only stage. Actual firmware/CUH identity and boot/recovery behavior remain hardware handoff information; do not infer unattended cold boot from a working headless Linux session.

The support session records a preference for Tailscale on the PS4 itself. Its kernel/network requirements belong in the installation and administration configuration. Heavy compilation and numerical reference work remain on Strix; NAS keeps the interactive agent sessions.

## Model switching and the original cache concept

The session resurfaced Tom's repository-map concept: prefill a stable beginning once, then change the task-specific tail. It also inspected the existing dotfiles' llama-swap lifecycle. That outer process/readiness/switching arrangement is reusable once the PS4 executable exists.

Persistent prompt state belongs inside the new backend. Saving text alone does not preserve prefill; hybrid state includes attention and recurrence at a coherent token frontier. Restoring a checkpoint still requires loading the weights and does not remove generation or long-context attention work.

Do not copy a large RAM-cache default from Strix. Snapshot identity must include artifact, tokenizer/template, graph, precision and state layout. Streaming restore avoids a second full host copy. Cross-device Strix-to-PS4 checkpoints remain a distinct compatibility test; local save/reload is an earlier useful capability. The stopped session itself withdrew its recommendation to enable current Gufo cache flags as though that implemented the future PS4 backend.

## Platform findings: precise implications

The half-RAM GPU backing ceiling is a configurable policy. Useful GPU bandwidth over reclaimed memory is a different question. Clocks, cache visibility, actual shader execution and physical memory must be measured separately.

The main agent independently checked the pinned `liverpool_clk_force_max` source: it returns without changing clocks on non-Baikal boards. This confirms a control-path distinction, not achieved underclocking. Original consoles and the Slim require separate observations. [Kernel source, 88f8f430](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/liverpool_clk.c#L296).

The newer Linux-psx record is useful instruction-level evidence. It reports guarded buffer fills executing as MUBUF stores and successful bounded readbacks. The document explicitly says the original FLAT-only fill was not itself measured failing in that comparison; instruction choice also changed scheduling/register allocation. It is a reusable diagnosis/test pattern, not proof of a universal hardware defect. [Pinned patch and hardware record](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/docs/MESA-TESTING.md).

## What psX lineage adds

The supplied handoff identifies recent original-PS4 and Slim owner reports, distinguishes Omarchy distributions from their kernel lineage, and points to the working Ritiek NixOS image/init bridge. Adopt the relevant kernel/firmware/boot integration without importing a desktop into the appliance. Pin successful artifact sets rather than treating all forks as one kernel.

The main agent additionally inspected `jim3692/ps4.nix` at `27370f39dc3977187e122c3bda73a529541cd547`. It exports Strawberry kernel package sets and NixOS modules selecting General/Server and LTO profiles. This is concrete kernel packaging to reuse; it is not another demonstrated installation or a replacement for the PS4 external-loader/init bridge. Its module sets `boot.kernelPackages`, while the selected boot flow must still consume the produced kernel. [Module](https://github.com/jim3692/ps4.nix/blob/27370f39dc3977187e122c3bda73a529541cd547/nix/modules.nix), [flake](https://github.com/jim3692/ps4.nix/blob/27370f39dc3977187e122c3bda73a529541cd547/flake.nix).

The handoff's backend distinction is retained: Bonaire is a compiler target; direct submission and specialized Vulkan both run native GPU instructions through the Linux driver. Vulkan remains a production optimization candidate. Direct submission is valuable for unchanged binary controls and measured advantages. A working OpenGL desktop does not establish a preferable Bonsai OpenGL implementation.

## Unknowns and proposed defaults

- Keep both full eight-hour workflows: Linux/Qwen9B host on Slim and Bonsai kernel/model lab on Strix. These new sources refine their inputs without serializing them.
- Actual Slim/original memory bandwidth, clocks, coherence and final allocation peaks remain unmeasured here.
- Reuse existing boot, Nix packaging, lifecycle and cache concepts with their versions and ownership explicit; do not assume they deploy the new inference backend automatically.
- Retain the full roster and community-extension design. Model-specific differences are repeatable integration work, with tested operators and fixtures accumulating over time.
