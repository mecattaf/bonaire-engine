Unqualified build and numerical-lab checkpoint for the standalone Bonaire/Linux engine.

The source snapshot includes the device/common runtime, model package tooling, unchanged Garlic control kernels, adapted published-model kernels, source-pinned references, host tests, numerical receipts and the complete adaptation map. Gufo is reference only. No model weights are included.

Attached artifacts:

- `bonaire-console-fe7dd9d9be5e.tar.zst`: static Jaguar diagnostic/governor preview, run cards, prompts, pinned kernels, corresponding engine source and dependency notices. Binary source revision is `fe7dd9d9be5ee8cb642c9e82569d384546887b24`; this is independent of the release's newer documentation/source-history tip.
- The two `garlic-server-instr-*.pkg` files are archived Orbis comparison tools, with separate receipts. The clocks variant adds raw, uncalibrated clock observations. Neither is part of the Linux runtime.
- `garlic-corresponding-source-d6fbb0ee57d5.tar.gz` preserves the complete source for those reference builds.
- `lab-preview-2026-11-27.json` identifies every payload's SHA256, size and evidence state; companion build, source and verification receipts are attached separately.

Validation includes 13 current host tests, 67 offline fixtures, Jaguar instruction checks, restricted-CPU QEMU checks, selected actual-weight 9B recurrent/attention layer endpoints through 16K, and actual 27B alpha/beta basis controls. Original failed numerical variants remain preserved in Git.

**No PS4 execution or performance has been qualified. This is not a complete inference model release.** The Linux drop has `ready_for_c1=false`; follow its preview run card and abort conditions. Whole-model graphs, published embedding/head/sampling, bounded prefill and lightweight native serving remain open. Prepared model packages will target Hugging Face once their package gates pass.
