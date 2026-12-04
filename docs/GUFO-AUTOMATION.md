# Gufo extension and automation lessons for Bonaire

Checked 4 December 2026. Gufo source snapshot
[`acb3d058e3d4ed0e999b40f11d754ad961ab628a`](https://github.com/gufo-org/gufo/tree/acb3d058e3d4ed0e999b40f11d754ad961ab628a),
registry snapshot
[`787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2`](https://github.com/gufo-org/gufo-extension/tree/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2).

Gufo separates extension ownership, source review, numerical qualification,
artifact publication and installation. Bonaire can reuse those contracts
without adopting Gufo's larger runtime. Its declarative catalogue now fixes
source and weight identities and distinguishes research from prepared bytes;
full model execution and original-console qualification remain explicit gates.

Gufo and its registry distribute the inspected source under MIT licenses.
The Bonaire catalogue implementation is written here; the path/NUL/content
digest format and contribution/review split follow those upstream contracts.
The existing Bonaire kernel, model and dependency licenses remain separate.
[Gufo license](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/LICENSE),
[registry license](https://github.com/gufo-org/gufo-extension/blob/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2/LICENSE).

## What Gufo automates

| Stage | Current upstream behavior | Direct use for Bonaire |
| --- | --- | --- |
| Extension definition | `extension.json` declares providers, capabilities, dependencies, options and model components. Build configuration rejects conflicting IDs and undeclared links. | Keep model-specific work together. Use exact numeric interfaces for statically bound providers; add a public runtime interface only when a second actual provider needs it. |
| Weight acquisition | `tools/models/lock.py` resolves pinned model components to exact file paths, sizes and hashes. Offline checks compare the lock with the declaration; installation uses locked files. | Pin the published GGUF and prepared payload separately. Preserve local whole-file verification as distinct from a publisher's LFS hash. |
| Registry review | Registry pull requests check manifest identity, source revision/tree digest and the generated index. A maintainer reviews the pinned source before merging. Automation does not author registry entries. | Use the declarative catalogue's mechanical checks, followed by source review. Neither a green check nor a fluent answer establishes numerical quality. |
| Hosted checks | Repository checks exercise the functional harness and run Nix checks on hosted workers. Superseded jobs use native Actions concurrency. | Keep no-device metadata, resource and numerical fixture checks cheap. Do not send every community push to the console. |
| Hardware validation | A hosted authorization job pins PR head, merge and base. It plans affected suites, builds candidate/baseline artifacts and dispatches selected hardware shards. | Bind each attended run to exact source, plan and artifact hashes. Use a single original-PS4 queue after its physical and thermal qualification. |
| Reporting | Hardware reports are artifacts. A separate hosted job publishes status/comments; fork reporting never executes candidate code with a write token. | Keep GitHub and model-hosting credentials on NAS. The PS4 returns sanitized evidence and has no publishing token. |
| Release | The current release workflow is manually dispatched. Release Please owns version changes; it waits for title, repository and functional checks before the release merge, then dispatches the exact tag to packaging and documentation repositories. | Publish an exact tested revision with its readiness label. Add release automation after a runnable graph and original-console evidence exist. |
| Catalogue and docs | Registry merges and documentation changes use GitHub `repository_dispatch` with the exact source SHA. No independent polling service is needed. | Generate a future public catalogue from the existing index and native Actions events if demand warrants it. |

The relevant source is spread across the
[extension guide](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/docs/writing-extensions.md),
[model lock tool](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/tools/models/lock.py),
[registry checker](https://github.com/gufo-org/gufo-extension/blob/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2/tools/registry.py),
[registry CI](https://github.com/gufo-org/gufo-extension/blob/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2/.github/workflows/check.yml),
[repository checks](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/.github/workflows/checks.yml),
[Linux validation](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/.github/workflows/devlab-linux.yml),
[fork report publisher](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/.github/workflows/devlab-comment.yml),
[release workflow](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/.github/workflows/release-please.yml)
and [catalogue dispatch](https://github.com/gufo-org/gufo-extension/blob/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2/.github/workflows/website.yml).

## Guarantees to preserve

Gufo extensions own loading, tokenization, model execution and tests; the core
owns serving policy and common resource management. Its manifest also records
the source API floor. Source compatibility is versioned independently from
Gufo releases, while native modules require the exact host build. Bonaire's
version 1 contract is deliberately an offline package contract, with no native
module ABI claim. [Extension API](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/docs/extension-api.md),
[module compatibility](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/docs/extensions.md).

Keep three statuses independent: source reviewed, weights prepared, and
inference qualified on an identified original PS4. Gufo itself distinguishes
official, reviewed-community and community support; registry review promises
reviewed source rather than model quality. Bonaire needs that distinction
before it needs a module installer. [Support policy](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/docs/internal/extension-distribution.md),
[review policy](https://github.com/gufo-org/gufo-extension/blob/787c38208c05bb78eb7f8a88a9b3fdb9ce207ee2/REVIEW.md).

The current Bonaire checker derives `research` or `prepared` from hash-bound
records and leaves inference and console qualification false. A prepared
record must bind the reconstructed entire GGUF to its published hash and
size, not merely report a successful converter exit. Existing complete-package
proofs are unchanged. This allows contributions to accumulate useful exact
preparation work without prematurely presenting a working inference engine.

For numerical changes, preserve an independent reference, affected shapes and
real weights. Gufo's conformance contracts separately cover tokenizer/operator
agreement, numerical quality, HTTP/session behavior and continuation/cache
restoration. A missing-weight skip does not pass them. Apply those contracts
when Bonaire implements the corresponding feature; do not advertise HTTP,
cancellation recovery or cache reuse just because a manifest names them.
[Conformance](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/docs/internal/extension-conformance.md).

Gufo's kernel-resource checker detects compiler-introduced scratch and fails
when no kernels were found. Bonaire's stricter existing GFX7 audit also forbids
FLAT and LDS96/128, so reuse the fail-closed method while retaining the actual
console restrictions. A compiler upgrade needs new resource evidence even if
the source is unchanged. [Resource checker](https://github.com/gufo-org/gufo/blob/acb3d058e3d4ed0e999b40f11d754ad961ab628a/tools/ci/check-kernel-resources.py).

## Recent community failures worth testing here

- **An unusable template pin.** Gufo's template declared API 0.3 but pinned a
  host exposing 0.1. Tom's merged [PR 1616](https://github.com/gufo-org/gufo/pull/1616)
  corrected it and exercised actual isolated installation. Every Bonaire
  template should be exercised against its exact declared source revision,
  not only schema-checked against development main.
- **Partial extension selection.** [Issue 1615](https://github.com/gufo-org/gufo/issues/1615)
  identifies tests registered for excluded model targets. Its fix remained
  open during this audit. Preserve a minimal no-model build and each selected
  model's focused tests as the extension system grows.
- **Withdrawal visibility.** [Issue 1620](https://github.com/gufo-org/gufo/issues/1620)
  shows a synthetic installed release absent from the registry still being
  described as ready/up to date. Before Bonaire gets installation or update
  commands, test removed, withdrawn and incompatible entries explicitly.
  Keep the last installed bytes for recovery rather than silently deleting
  them. The current metadata-only catalogue has no installed-store behavior.
- **Excessive hardware work.** Open [PR 1612](https://github.com/gufo-org/gufo/pull/1612)
  proposes label-controlled reruns after the first ready revision; it is not
  the current workflow. Its author reports substantial superseded DevLab
  work. Start Bonaire with hosted checks and manual attended console runs,
  adding hardware scheduling only when its precise operational contract is
  demonstrated.

## Contribution to release sequence

1. The contributor pins source, weight codec and intended original-console
   target, and publishes preparation blockers and independent numerical tests.
2. Hosted pull-request CI checks schemas, source/evidence references, resource
   budgets and cheap fixtures. It does not download all model weights or
   submit GPU commands to the PS4.
3. The maintainer reviews the exact source delta and licenses. Off-console
   conversion on compute produces hash-bound payloads and reconstruction
   receipts. Prepared artifacts may be published with inference disabled.
4. Once a full graph exists, the operator selects its exact immutable build
   and runs the console's dependency-ordered thermal, capacity and numerical
   run card. An abort retains evidence and the node; it does not authorize an
   automated reset/retry.
5. Hardware evidence binds CUH, firmware, kernel/driver, fan setting, source,
   model and context. Each advertised feature gets the relevant qualification.
   Another region's unit needs its own hardware receipt.
6. A reviewed release fixes the complete runnable payload identities and
   matching engine contract. Publication re-downloads and hashes the payload;
   later changes create a new release. Catalogue review, quality and hardware
   status stay separately visible.

The contribution infrastructure can start with ordinary pull requests,
generated JSON, hosted GitHub Actions and explicit operator run cards. A
separate service, automatic registry writer and unattended console runner
have no demonstrated missing contract at this stage.
