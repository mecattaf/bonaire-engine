# Garlic Server instrumentation

The GPL patch targets Fanom2813/garlic-llm `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee`. Garlic upstream `e8263d9cea086297d826092b668d5c86a89a793a` remains the primary numerical and kernel reference. The fork supplies the headless server and GRW1 transport. This patch preserves the checked-in control kernel bytes and model bytes.

MEASURED on Strix: the patched Jaguar app compiles, links and packages as a 41,156,608-byte fPKG. OpenOrbis PkgTool validates its package hashes and signatures. The packaged `kernels.bin` is `5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa`. `evidence/build-receipt.json` records the exact package and tool hashes. No console has loaded or run this package.

The patch adds:

- Startup SHA256 logs for the model index, MTP index, kernel bundle, trunk weights and MTP weights, plus firmware identity.
- Explicit BGI1 capability acknowledgement on GRW1. MTP off/on and stop suppression are scoped to one request; the prior draft setting is restored. Explicit MTP changes invalidate prefix reuse so an unpopulated head cache cannot be reused.
- SHA256 of the unmodified F32 logit row and stable top-64 token/value pairs. The final prompt row and every emitted token's source row are captured, including MTP verification rows. Requested full rows go to `/data/garlic_instr/<eight-hex-run-key>/logits.<position>.f32` with exclusive creation.
- An initialization override from `/data/garlic_instr/max_seq.txt`, limited to the control's 8192/16384 layouts. Every BGI1 request must match the allocated cap exactly.
- GPU-busy observations and MTP cycle/proposal/keep counters. Unknown clocks, SoC temperature and peak memory remain explicit nulls.

Profile mode adds two EOP timestamp packets around each original dispatch. With the profile flag clear, the original dispatch's 35 dwords are byte-identical to the pinned donor. Timestamp storage is bounded to 32,768 dispatches per submission: 512 KiB of GPU-visible storage and a bounded CPU metadata array. The final completion label fences readback. Storage is retained after a pending submission, and later model work refuses to reuse it. Overflow fails explicitly instead of truncating a trace.

Each profile event includes kernel, layer, absolute position/span, phase, submission/dispatch IDs, groups/local dimensions and raw start/end ticks. Real layers are 0..31, the MTP head is layer 32, and embedding/final/head/sampler/copy work uses -1. MTP head positions name the carry/pair index; embedding records identify the input token, and GPU-controlled commit spans are candidate upper bounds. EOP tick frequency is nominally 100 MHz from the donor and remains marked uncalibrated. Profile runs carry no tok/s or GPU-seconds claim in the harness.

The shared SCLK probe is **unsupported**. Requesting its flag returns exit 30 before the request moves model state. This package cannot qualify clocks or measured dispatch performance. Logit hashing uses the CPU after completed GPU work; parity, profile and timing requests stay separate.

The original fork's API test scaffold lacks the fields added by its own raw endpoint. `test_host.py` repairs only those mock declarations and adds BGI1 tests while including the real patched `api_run.inc`. MEASURED on Strix: protocol tests 57 checks and API job tests 151 checks pass, both natively and in QEMU with AVX2/FMA/FMA4/BMI2 disabled. These are host API tests, not model parity.

The handshake reports observed KV mode and compiled submission cap. `tq16` denotes the split-capable 16K layout, not 16-bit KV; actual TQ K/V remains 4-bit. If TurboQuant is off, the pinned control kernel bundle uses F16 K and V_INT8. That declaration is made only when its exact kernel hash matches; unknown bundles report null. The client checks the loaded codec against `--kv-codec` (default `tq4`) and records the peer's cap, leaving it null when unreported. `--tokens-per-submission` is an optional expectation, never a label substituted for observation.

Patch `0002-exact-input-fixtures.patch` exports the actual generated F32 RoPE table after initialization to `/data/garlic_instr/rope.<sha256>.f32`, and exports canonical SWAR/MM tuning JSON before every raw request after all startup/MTP tuning. BGI1 `input_fixtures` carries each SHA, filename and byte count; RoPE also records positions and dimensions. The harness records `rope_sha256` and `tuning_sha256`, and nonmock comparisons require both to match. Existing fixture files are verified, never overwritten on corruption. These fixtures are inputs to import on Linux: regenerating RoPE with Linux libm or independently retuning kernel variants can change bits. No console fixture has been captured yet.

The tuning JSON contains `schema_version`, `swar_fixed`, `pf_rows`, `yp_rows`, `swar` entries keyed by rows/cols/fmt with four variants, and `mm` entries keyed by rows/cols/fmt with two row-group sizes and kernel names. It serializes values and names, never pointers or struct padding. `test_inputs.py` independently checks exported bytes/hashes/shapes, repeated export and corruption refusal on a private host fixture tree.

The source overlays are review aids; the ordered patches in `series` are the distributable change. `evidence/build-receipt.json` names every patch SHA and the ordered patch-set SHA; the first patch remains frozen at the profile checkpoint. Regenerate it only in a clean disposable checkout:

```sh
python3 orbis/garlic-instr/make_patch.py \
  --donor /tmp/clean-garlic-fork \
  --out orbis/garlic-instr/patches/0001-bgi1-instrumentation.patch
```

The NAS drops also preserve the full corresponding source archive
`garlic-corresponding-source-d6fbb0ee57d5.tar.gz`, SHA256
`d6fbb0ee57d5affdacbb01d6206b552c061d8f9db31ece7f5fda4e6240fe1e7d`.
It contains the pristine tracked donor snapshot, a complete Git bundle at the
exact pin, both ordered patch series, rebuild recipe and notices, plus optional
diagnostic source and code. It excludes weights, SDK, credentials, caches and
app build products. `evidence/corresponding-source-receipt.json` records its
hashes. A clean host extraction cloned that bundle at the exact pin and applied
all three patches successfully. Generate any replacement with `archive_source.py`
on Strix; it never archives an arbitrary checkout or home directory.

Build on Strix, after staging this repository and the pinned fork there. Download and verify OpenOrbis `v0.5.4` `toolchain-llvm-18.tar.gz` against `evidence/sdk-source.json`, then extract it under `/tmp/bonaire-orbis-bench/toolchain/`. The SDK's self-contained .NET PkgTool requires OpenSSL 1.1.1w; its exact Nix donor is pinned in that receipt. Fetch it on Strix using:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-orbis-bench -- \
  env NIXPKGS_ALLOW_INSECURE=1 nix shell --impure \
  github:NixOS/nixpkgs/205fd4226592cc83fd4c0885a3e4c9c400efabb5#openssl_1_1 \
  --command openssl version
```

That library is used by the offline build/extraction tool and is not shipped in the console runtime. Before any `nix build`, check `/nix` free space on Strix and require at least 25 GB. The actual fPKG recipe is:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-orbis-bench -- \
  nix develop path:/tmp/bonaire-engine --command \
  /home/tom/.local/bin/runtime-test -- \
  python3 orbis/garlic-instr/build.py --source donor --toolchain toolchain \
  --clang /nix/store/546z2n8r63az6sbi68gddc9pz62p7mxa-clang-21.1.8/bin/clang \
  --lld /nix/store/40b0f6fagcxizyl7ljhib7975mbxjqfw-lld-24.0.0-rocm/bin/ld.lld \
  --runtime-library-dir /nix/store/nfhkpnvlv8nfhad4aqms2bn5zwbs93gw-openssl-1.1.1w/lib \
  --out artifacts/orbis
```

The recipe makes a disposable source/SDK copy, applies the ordered patch series, preserves the donor's CPU flags, and substitutes explicit Clang/LLD for Zig's compiler subcommands. It never calls the donor's upload option. On Nix, the .NET app's interpreter is replaced in place through a short private loader symlink, preserving embedded bundle file offsets. Ordinary ELF rewriting moved those offsets and failed the bundle header check; the offset requirement is documented by the [.NET single-file bundle format](https://github.com/dotnet/designs/blob/main/accepted/2020/single-file/bundler.md). The SDK input remains unchanged.

An early package-build attempt aborted with SIGABRT because PkgTool could not load libssl; OpenSSL 3 also failed. Both failures are retained beside the successful build under Strix `artifacts/orbis/pkgtool-*-abort*`. No live service or GPU was touched. The fixed recipe selects OpenSSL 1.1 explicitly.

The original Garlic 1.19 weights have also been extracted and checked on Strix. `evidence/weights-receipt.json` records the full package hash, 308 exact trunk tensor records, both weight hashes and 12 MTP records. The q4s file is exactly 4,641,752,088 bytes. The packaged model index is byte-identical to the pinned donor index. Full files remain on Strix under `artifacts/control/extracted/uroot/models/`; no weights are committed or downloaded to NAS.

Recheck the gate after any acquisition or extraction:

```sh
python3 orbis/garlic-instr/verify_control_weights.py \
  --package artifacts/control/Garlic-LLM-1.19.pkg \
  --extracted artifacts/control/extracted --donor donor \
  --out artifacts/control/weights-receipt.json
```

## Unknowns and proposed defaults

Actual firmware compatibility, app startup, logit parity, clocks, thermal behavior and all console performance remain unverified. The operator owns installation, firmware isolation, uploads and attended runs. Use the matched control bytes and exact cap; stop on hash mismatch or infrastructure error. The complete C1 drop still needs platform qualification. The pre-profile package and patch are preserved by `evidence/baseline-build-receipt.json` and `evidence/baseline-before-profile.patch`; the current receipt must match the current patch SHA before using the new package.

## Optional clock diagnostic

The default two-patch package remains frozen. `series-clocks` adds patch 0003;
select it explicitly with `build.py --series series-clocks` and a separate output
directory. Its receipt is `evidence/clocks-build-receipt.json`, with package
validation in `evidence/clocks-package-validation.log`. It does not replace or
extend the control kernel table. The operator supplies the exact secondary
diagnostic bundle at `/data/garlic_instr/diagnostic-kernels.bin`:

```text
SHA256 fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5
source kernels/diagnostic/diag.cl
compiler Clang 21.1.8, manifest kernels/diagnostic/manifest.json
```

With `bench.run --clocks`, the optional package loads that bundle into bounded
temporary arena storage, checks its full hash and `clock_chain` descriptor, and
executes exactly one wave64 at 32768/65536/131072 loops, 64 dependent adds per
loop. These are the same code bytes and loop envelope as the Linux diagnostic.
The first case must finish within 250 ms before larger cases can proceed. A
timeout retains arena storage and blocks subsequent raw requests until the
operator stops the app. Missing or different diagnostic bytes return explicit
unsupported. Requests without `--clocks` do not load or execute the diagnostic.

Before/after `k` events carry raw EOP start/end, S_MEMTIME start/end, startup-TSC
wall observations and frequency candidates. EOP and S_MEMTIME are distinct clock
domains. Their candidates remain `calibrated:false`; no console SCLK or MCLK gate
passes from a build or host emulation. Probe work is excluded from the model's
prefill/decode times, dispatch profile and accumulated GPU time. Whole-request
wall time still includes it. The Python harness stores all raw `clock_probes`
and leaves qualified `sclk_before_mhz`/`sclk_after_mhz` null.

`test_clocks.py` runs the actual loader with CPU submit emulation, in a private
fixture directory: exact ABI/counter serialization, corruption rejection and
timeout storage retention. `test_packets.py` confirms that the original 35
dispatch dwords remain identical when profiling is off. These are host tests;
no render node is opened or GPU command submitted.
