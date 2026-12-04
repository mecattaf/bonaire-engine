# Recovery from a fresh clone

The public source, committed kernels, tests, references and qualification
receipts survive deletion of every temporary checkout. A complete model is
still under implementation. Rebuilding tools or restoring a model file does
not establish inference readiness or repeat a hardware qualification.

The source remote is `https://github.com/mecattaf/bonaire-engine`. The portable
work contract is `AGENTS.md`, `STATUS.md` and `ADAPTATION-COVERAGE.md`.
The original PS4 journal and its Git bundles are supplementary history; they
are not required source inputs. Gufo and FastFlowLM are references, not build,
server or runtime dependencies.

## What must be restored

| Item | Recovery source | Meaning of an old absolute path |
| --- | --- | --- |
| C runtime, model tooling, host tests | Public Git commit, including `flake.lock` | Build paths are disposable; no previous build directory is needed. |
| Native kernel bytes, resource manifests and mathematical sources | `kernels/`, `references/`, pinned donor notices in Git | A manifest's compiler/workspace path records the historical experiment. It is not an installation instruction. |
| Compiler, libdrm, libc, Python/numpy and host tools | Locked Nixpkgs input; libdrm additionally has a source URL/hash in `flake.nix` | Nix store locations are generated dependency identities, not portable hand-written paths. |
| Runtime isolation wrapper | `tools/runtime-test`, provenance in `docs/recovery/runtime-test.json`, Nix package `#runtime-test` | No home-directory script or boot-branch checkout is required. Bubblewrap/user namespaces must work; failure has no unsafe fallback. |
| Strix HIP lab runtime/linker | `#gpuLab`, `#lab-runtime`, `#lab-linker` | The declared shell exports existing paths. Old receipt paths remain usable only while present. |
| Published source model files | Repository/revision/file/size/SHA in `references/download_models.py` and inventories | `/tmp/bonaire-models` is a default staging directory, not the sole copy or source. |
| Actual prepared weight files | Five immutable Hub family revisions and full recovery receipts in `preservation/prepared-2026-12-04/` | Eight public variants restore exactly; local prepared directories are disposable. Ornith publication remains held. |
| Historical `.so`, `.hsaco`, objects and build sidecars | Exact lab archive and recovery addendum in `preservation/catalog.json`; new builds use committed sources and declared tools | Restore archived bytes for historical identities; rebuilding creates a separately identified experiment. |
| Linux diagnostic preview and archived Orbis reference tools | Public release `lab-preview-2026-11-27`, checked against `releases/lab-preview-2026-11-27.json` | Journal drop paths are local mirrors of these assets. |
| Optional Orbis rebuild inputs | Pinned fork, OpenOrbis release/hash and offline PkgTool dependency in `orbis/garlic-instr/` | SDK and extracted weights are external inputs with recovery identities. They are not Linux runtime dependencies. |
| Orbis golden RoPE/tuning or actual PS4 results | Operator-collected, hash-bound artifacts | No real golden inputs or console qualification can be regenerated from a mock or inferred from a path. Archive operator evidence separately before deleting its staging tree. |

`docs/recovery/dependencies.json` records these classifications. Historical
receipts remain immutable even when a dependency is rebuilt at another store
path. A new compiler, linker, runtime or libm identity requires fresh evidence;
do not relabel a previous run.

Recovery was checked against public source commit `831f25a`: all 427 tracked
files matched, a fresh strict GCC build passed all 13 CTest entries, dependency
checks passed 7/7, and explicit namespace integration passed 4/4. The declared
lab tools also compiled and linked a diagnostic module without opening a GPU.
See the [fresh-clone receipt](recovery/fresh-clone-831f25a/receipt.json).
Separate [Nix checks](recovery/nix-checks.json) passed the static suite,
restricted-QEMU checks and ISA audit; the offline suite ran 78 cases with one
intentional namespace skip covered by that explicit integration run. These
checks establish recovery of the development tools, not model inference or
PS4 qualification.

## Restore the CPU build

Clone the public repository into a temporary checkout and select the intended
published source commit. No previous `.git` directory or donor worktree is
needed for the ordinary C build: the recording oracle and required kernel
bytes are checked in.

On Tom's NAS, all compilation and substantial tests still go to
`strix-coordinator`; never override its zero-local-build policy. Stage the
checkout there first. On the compute host, before **every** `nix build`, inspect
`df -h /nix` and stop below 25 GB free. Then:

```sh
df -h /nix
nix build .#static --out-link result-static
df -h /nix
nix build .#checks.x86_64-linux.offline-fixtures --out-link result-fixtures
```

For a manual development build on compute:

```sh
nix develop --command sh -c '
  cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS=-Werror &&
  cmake --build build --parallel 4 &&
  runtime-test -- ctest --test-dir build --output-on-failure
'
```

The shell includes the repository's guarded `runtime-test` command and its
dependencies. To use it without the development shell:

```sh
nix shell .#runtime-test --command runtime-test -- command arguments
```

The source script is copied unchanged from the pinned public source recorded
in its provenance file. It isolates `/run/user` and PID/IPC namespaces while
leaving the checkout writable. It is not a filesystem sandbox. Do not replace
it with a plain command when bubblewrap or user namespaces are unavailable.
`--allow-render` exposes one selected DRM render node without KFD;
`--allow-gpu` exposes KFD plus that node for the Strix HIP lab. Neither flag
authorizes a new hardware experiment.

`fleet-exec` is a site convenience, not a product dependency. A fixed-command
SSH equivalent preserves strict host-key checking and does not forward an
agent or copy credentials:

```sh
ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ForwardAgent=no \
  strix-coordinator \
  'cd /tmp/bonaire-engine && exec nix develop --command runtime-test -- ctest --test-dir build --output-on-failure'
```

For variable arguments, retain the helper's argv-preserving behavior; do not
interpolate untrusted text into a remote shell command. SSH identities and
known host keys belong to the host configuration.

## Restore the offline compiler and Strix lab

The `gpuLab` shell declares Clang 21.1.8, CLR 7.2.3 and ROCm LLD 22.0.0 from the
locked Nixpkgs input. It exports `BONAIRE_KERNEL_COMPILER`,
`BONAIRE_HIP_LIBRARY` and `BONAIRE_LAB_LINKER`. Entering the shell or compiling
an object does not open a GPU:

```sh
nix develop .#gpuLab
python3 tools/compile/compile_bundle.py kernels/deltanet/prism.cl \
  --clang "$BONAIRE_KERNEL_COMPILER" --out /tmp/bonaire-native-rebuild
python3 tools/compile/compile_lab.py kernels/deltanet/prism.cl \
  --out artifacts/deltanet-lab
```

The native compiler keeps its explicit `--clang` override. The lab compiler
prefers explicit command-line paths, then declared environment variables;
historical defaults are accepted only if the files exist. HIP fixtures honor
`BONAIRE_HIP_LIBRARY` before their historical constructor defaults. A missing
override fails clearly; no runtime is installed or downloaded by a fixture.

Rebuild each required lab module with `compile_lab.py` and the output folder
named by the fixture: `ptq-lab`, `qwen35-basics-lab`, `deltanet-lab`,
`layer-primitives-lab`, `attn-f16-lab` and `attention-prepare-lab` are used by
the complete 9B block fixtures. Diagnostic candidates remain separate sources
and artifacts. Native PS4 PM4 must never be submitted to a Strix GPU.

The Prism C/MLX oracle sources are already in `references/prism/`; a separate
Prism checkout is unnecessary for the included oracles. Rebuild the RoPE and
gate shared objects and their identity sidecars with `build_rope.py` and
`build_gate.py`. Their fixed temporary defaults are regenerated outputs, not
unrecoverable source dependencies. GPU fixture execution remains restricted
to the declared compute host and must use `runtime-test --allow-gpu`.

## Restore models and release artifacts

Model bytes deliberately stay outside Git. On compute, the explicit staging
tool verifies pinned byte counts and whole-file SHA before publishing a name:

```sh
nix develop --command python3 references/download_models.py \
  bonsai-9b-ptq bonsai-9b-pq2 --destination /tmp/bonaire-models
```

The same table names the 27B PTQ/PQ and official Ornith sources. Prepared
Hugging Face preparation previews are already public. Their exact repository,
revision and checksum manifests are in `preservation/catalog.json`; see
`docs/PACKAGES.md` for the difference between these snapshots and a complete
packed model. For example, choose an empty output directory and restore the
pinned 9B preview:

```sh
hf download mecattaf/Ternary-Bonsai-2-9B-Bonaire-Preview \
  --revision 8e8b4b944eb0d082022409c961e17340f6b01568 \
  --local-dir /tmp/bonaire-9b-preview
```

Validate the downloaded files against `checksums.json`. These previews contain
no model weights. Original GGUFs are unchanged external inputs; the complete
prepared `weights.bin`/`model.idx` pair has not yet been emitted.

Those statements describe the immutable November previews. The December 4
`Bonaire-Prepared` families contain actual reversible weight payloads using
the distinct offline `BNR-WEIGHT-IDX-1`; they still contain no complete
runnable `model.idx`. The [publication record](../preservation/prepared-2026-12-04/README.md)
fixes every family revision, file checksum and original-source identity.
All 114 public files were independently downloaded and the C3 inverse
verifier reconstructed all eight original GGUFs exactly. For example:

```sh
hf download mecattaf/Ternary-Bonsai-2-2B-Bonaire-Prepared \
  --revision 5b553614eaf042f714d513da700b440c466b1fbf \
  --local-dir /tmp/bonaire-2b-prepared
```

Compare every downloaded file with the root `checksums.json`. From exact
preparation source `9c667c96a9fbf13275fc22b2788da8ceb5cc6767`, run
`packages/prepare_weights.py verify` on each variant directory on compute.
That restores and checks preparation; it does not run inference. Tokenizer,
graph, runtime and physical-console qualification remain separate.

The newer original-console diagnostic release is
[`lab-preview-original-2013-2026-12-04`](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-original-2013-2026-12-04),
bound to source `a3a4b3b25dec0d3c18a1cd49a17d09f3de179d59` and
[its build manifest](../releases/lab-preview-original-2013-2026-12-04.json).
All three release assets were downloaded again and hash-checked. Its 107
archive entries and core operator-document links pass extraction checks.
Use the [current arrival guide](operations/original-2013-arrival.md) for the
attended installation supplement and current complete boot-image identities;
the immutable embedded guide retains its own source date.

The shared archive preserves historical lab modules/oracles with hashes and
source. One overwritten original DeltaNet module was recovered byte-for-byte
in a separate addendum. Both public asset URLs, sizes and SHA256 values are in
the catalog. Some original C-oracle build commands were not captured; the exact
binaries and sources survive, but a later rebuild must record its own identity.

Release assets are downloadable from
`https://github.com/mecattaf/bonaire-engine/releases/download/lab-preview-2026-11-27/<asset-name>`.
Verify each asset's SHA and size against the committed release manifest before
extraction. The Linux preview embeds its own older source revision; it does
not acquire later features merely because the current repository has them.
The Orbis corresponding-source archive includes a pinned donor bundle and
both patch series. `orbis/garlic-instr/README.md` and `evidence/sdk-source.json`
declare the SDK and PkgTool dependency needed for a reference rebuild.

## Remaining boundaries

The current recoverability contract needs Linux/Nix, upstream dependency
availability and an appropriate compute host; it is not an air-gapped archive
of every dependency. `flake.lock`, immutable donor/model revisions and hashes
make those external dependencies explicit. Credentials, site SSH setup and
operator-returned console evidence are not source inputs to reconstruct.
Full published-model execution and PS4 qualification remain separate gates.
