# Implementation frontier

Primary reference: Garlic upstream e8263d9cea086297d826092b668d5c86a89a793a. Orbis instrumentation donor: 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee. The final PS4 handoff and qualification/gates.json define the gates. No console has been contacted or qualified.

| Work | Evidence and frontier |
| --- | --- |
| Control package | Harvested unchanged PKRN: 130 kernels, six user SGPRs, kernarg at SGPR4, aligned entries, no scratch. Bundle/text hashes match the brief. The Clang 21.1.8 source rebuild is rejected for a speech-kernel spill; it never replaces the canonical control. |
| Device runtime | Builds on Strix for Jaguar with libdrm 2.4.125. CPU tests cover PM4 bytes, bindings, fences, allocation failures, leases, placement-aware ledgers and contiguous VA spans over smaller BOs. A2 GPU execution remains unverified. |
| Governor and diagnostics | Host-tested C tools, boot-bound atomic lease, telemetry, mock records and conservative submission guards. Real identity/EOP calibration, unchanged control self-tests, XOR coherence and capacity checksum code are prepared but untested on PS4. Clock candidates leave calibration/MCLK qualification explicit. Reset remains unsupported. |
| B0/R1 | Full-file Bonsai 9B and 27B PTQ/PQ checks pass on Strix CPU: zero trit, scale-bit, Prism C, MLX, numpy or repack mismatches. Half subnormals occur in both models and are preserved. Official Ornith K-quant scanning is reported separately in its receipts. |
| R2/R3 primitives | Native Bonaire packages build without scratch/FLAT/ds128. Strix wave64 correctness receipts cover PTQ arithmetic/LUT variants, ordered FWHT, small F32 gates, K-quants and ratio-4/6 FP16 attention. Synthetic, real-weight and published-sign evidence are distinguished in their receipts. None is a PS4 speed claim. |
| B1/B2 | Actual-weight DeltaNet layer checkpoints at 1/64 steps pass. The 16K run fails its predeclared state-drift criterion: state NMSE 3.02e-10 exceeds 1e-12, while final-output NMSE is 1.87e-12. The failure is preserved for diagnosis. Full-history attention and whole-model logit/quality gates remain open. No R4/R5 promotion follows. |
| B4 | Exact repack/import and ledger machinery exists. Recipes fail closed on missing graph, convention, tokenizer and provider proofs. No published model package is advertised as ready for inference. |
| Common engine/control | Typed symbolic references, static kernel bindings, fenced state guards, bounded loading and cost-bounded prompt drains exist. Unchanged donor request batching is covered by host recording parity. The raw-token prompt wrapper is implemented; Linux inference is unexecuted. Readiness needs imported Orbis RoPE/tuning, GPU visibility and qualified cost/device evidence. MTP remains unsupported. |
| Orbis/harness | Instrumentation fPKG, weight extraction and index extents build/check on Strix. GRW1/BGI1 harness, fixed prompts, digest/full-row comparison and host tests exist. Only the receipt matching the complete patch series identifies the deliverable package. SCLK support is explicit, never inferred. |

Console gates A1-A5, STAGE 0, M1 and STAGES 1-3 remain open. The first console artifact is a preview, with abort conditions and prerequisites in qualification/run-cards/linux-preview.md. It does not qualify the full C1 drop or any throughput comparison.

Preserved Linux preview: `/home/tom/today/ps4/drops/linux-fe7dd9d9be5e/bonaire-console-fe7dd9d9be5e.tar.zst`, source `fe7dd9d9be5ee8cb642c9e82569d384546887b24`, SHA256 `1cd8ebacb31d61ff3de3030b890d768e710df5cba595120a73e374a2ae3a8b7c`. Static build passes 12 host tests, Jaguar ISA audit and four restricted-QEMU integration tests. All 27 archive manifest entries, embedded source revision, binary revision/hash, static linkage and dependency notices verify after extraction. The unchanged offline fixture snapshot at `102bb08` passes 67 tests. See qualification/evidence/linux-preview/ for raw logs and receipts.

Preserved Orbis instrumentation: default package SHA256 `d6c75514afaf2520c6c313048d27cb33866450add3b7bdaa67dc5360ebd8970c` under `ps4/drops/orbis-d6c75514afaf/`; optional raw-clock candidate SHA256 `614bdbeff135ad5c808030108e84e3147009991c0e2c5ec0ec049d223eccbda0` under `ps4/drops/orbis-clocks-614bdbeff135/`. Each builds and passes 29 file/package checks; hardware behavior remains unverified. Both preserve the canonical control bundle. Their full corresponding source archive is beside the drops. Control weights are hash/index-verified on Strix only, and are transferred separately by the operator.

Active work: recurrent numerical diagnosis, full-history attention fixtures and reusable GPU weight-visibility adapter. Source checkpoints are bundled in the PS4 journal; all model weights stay on Strix outside Git. Preview rollback point is `fe7dd9d`; later model work does not change that immutable drop.

Rebuild the immutable preview on Strix after a fresh /nix free-space check:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-engine -- df -h /nix
fleet-exec strix-coordinator --cwd /tmp/bonaire-engine -- \
  nix build 'git+file:///tmp/bonaire-engine?rev=fe7dd9d9be5ee8cb642c9e82569d384546887b24#static'
```

Next operator action is to verify the preserved archives and read the Orbis and Linux preview run cards, then collect Orbis golden inputs and Linux A1 evidence in their prescribed order. The developer has no console connection. Keep the node up and return evidence after an abort; never retry a hang, restart live services or change submission/job-timeout limits.

## Unknowns and proposed defaults

D1 remains the local Git-bundle fallback; no GitHub repo was created. GitHub CLI account is mecattaf; the project CLI is disabled at Tom's request. Boot-config V, first-line DPM arguments, southbridge/image selection and the isolated Orbis link belong to the boot thread/operator. Resolved boot-image configs include k10temp, but actual sensor readability and clocks remain per-unit measurements. Live Gufo, Herdr and the boot branch stay untouched.
