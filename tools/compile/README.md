# Offline original PS4 kernel compilation

Compile on the declared compute host from a staged source checkout. These
programs create and inspect files; they do not open a GPU or prove execution
on an original PS4. The target is Liverpool's selected `gfx704`/`bonaire`
instruction contract, not the build host's GPU.

Use the unwrapped Clang 21.1.8 supplied by the declared `gpuLab` shell and
pass its `BONAIRE_KERNEL_COMPILER` path explicitly. A Nix host compiler
wrapper may inject x86-only hardening flags; it is not an equivalent cross
compiler. The exact executable hash and arguments go into every new manifest.
See [compiler recovery](../../docs/RECOVERY.md#restore-the-offline-compiler-and-strix-lab)
for the declared tools. On NAS, compilation still goes to Strix.

Inside that shell on compute, select a new output directory:

```sh
python3 tools/compile/compile_bundle.py kernels/diagnostic/diag.cl \
  --clang "$BONAIRE_KERNEL_COMPILER" --out /tmp/NEW-KERNEL-EXPERIMENT
```

Keep each successful or rejected experiment in its own directory. Do not
reuse an old bundle merely because another invocation left files there;
inspect the command's exit status and the new artifact identities.

## Compiler and resource contract

The compiler uses native `-save-temps=obj`: the saved assembly and object
come from the same compiler-driver pipeline. LLVM names the saved assembly
after the source stem; the tool renames it to `kernels.s` to retain the
package contract. `kernels.s.log` and `kernels.o.log` record that one
compilation's diagnostics. A missing saved assembly refuses export.

The assembly guard excludes FLAT, scratch, `ds_read_b96`, `ds_write_b96`,
`ds_read_b128` and `ds_write_b128`. In LLVM 21.1.8, disabling `enable-ds128`
controls only the 128-bit selection; a local float3 fixture still emits b96.
The output audit is therefore required even when the expected flags appear
in a manifest. The Liverpool width restriction follows the published
[JUPI workaround](https://github.com/kamdog6414/jupi/blob/20a5b195d3637a07fe2fa272d9c46178c8bb4010/benchmarks/2026-11-22-fc-nods128/FC-NODS128-aco.patch).

Export also requires an AMDGPU relocatable ELF with the exact gfx704 target,
nonempty in-range aligned kernel entries, 64-byte descriptors, no scratch or
spills, wave64, explicit local dimensions and the existing six-user-SGPR /
kernarg-at-SGPR4 ABI. Unsupported external references and relocations fail.
New numerical operations need an explicit interface and argument schema;
a generic control label does not qualify a new model operation.

This is a compiler-output and ABI audit. A mnemonic scan does not certify
arbitrary byte streams, and LLVM 21.1.8 does not disassemble GFX7. Source
review, independent numerical references and the original console's device
qualification remain separate requirements.

The optional pinned `#clrx` package now supplies a native Bonaire disassembler
and assembler. `audit_bundle.py` requires complete byte-checked disassembly,
entry boundaries, the same instruction bans and exact reassembly. All 11
current bundles, including the unchanged canonical control, pass this static
inspection; LLVM-encoded forbidden instructions and unknown data are rejected.
[The direct audit](../../qualification/evidence/2026-12-04/direct-isa/README.md)
records source/tool hashes, raw proofs, independent controls and reproduction.
This separate byte audit does not promote source rebuilds or console gates.

## Retained control and new builds

The canonical Garlic control is harvested immutable data. Its source rebuild
was rejected and must never replace it. A clean assembly audit of a rebuild
is not proof of the unchanged binary's instruction identity.

The 4 December host records under
[the kernel contract evidence directory](../../qualification/evidence/2026-12-04/kernel-contract/)
show that eight existing native source bundles, containing 24 kernels, retain
byte-identical PKRN instructions and ABI/resources with the one-pipeline
option. They do not promote the canonical control or any PS4 gate.

Focused tests on the execution host use the private runtime wrapper:

```sh
runtime-test -- python3 -m unittest discover -s tests -p test_kernel_package.py -v
runtime-test -- python3 -m unittest discover -s tests -p test_compile_pipeline.py -v
```
