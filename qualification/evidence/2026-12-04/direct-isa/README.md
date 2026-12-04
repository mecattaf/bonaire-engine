# Direct Bonaire byte inspection

All 11 committed PKRN bundles pass complete static instruction inspection.
The unchanged canonical control's 130 entries and 411,460 text bytes decode
into 84,780 instructions, cover every byte and entry boundary, and reassemble
byte-for-byte. No FLAT, scratch or DS96/128 instruction violates the existing
policy. This closes the earlier direct-inspection gap left by LLVM's missing
GFX7 disassembler. It does not qualify shader numerics, resource occupancy,
memory coherence, performance or any PS4 gate.

The inspector uses unmodified [CLRX source](https://github.com/CLRX/CLRX-mirror/tree/fb8fbf972e19ea1fb1f7a9c8d84fdef1bf7cc3df),
whose [native disassembler](https://github.com/CLRX/CLRX-mirror/wiki/ClrxDisasm)
supports Bonaire/GCN1.1 raw code. The optional
[Nix package](../../../../tools/compile/clrx.nix) fixes that source's unpacked
SHA and Clang 21.1.8. All 30 upstream CPU tests pass in
[the Nix build log](clrx-nix-build.log). This build has no OpenCL wrapper,
GPU backend or GPU execution.

[The frozen protocol](protocol.py) runs the
[strict auditor](../../../../tools/compile/audit_bundle.py) on all 11 bundles.
CLRX's displayed little-endian words must match the original text at every
contiguous address; unknown words, extra data/directives, gaps, changed bytes
and entries inside an instruction fail. Native CLRX reassembly must reproduce
the entire text. Installed binary hashes are compared with post-fixup package
checksums and declared source metadata. That consistency check does not
independently attest arbitrary copied tool provenance; the separate pinned
Nix build supplies the reviewed build boundary. Manual copies remain
inspection-only and return nonzero.

The independently LLVM-encoded [negative source](forbidden.s) contains all
four banned DS96/128 operations and both FLAT load/store. All six are
detected even though their bytes round-trip correctly. A separate unknown
word is rejected. Scratch-family parser controls and hostile metadata/byte
fixtures are covered by seven focused tests. The negative bundles below are
rejection fixtures; never submit them to a GPU.

[Results and exact receipt identities](results/summary.json) retain each
bundle's original hash. Each result directory contains a receipt and a
losslessly compressed `disassembly.s.zst`; its decompressed SHA must match
the receipt for completed inspections. [The storage manifest](storage.json)
also retains the failed unknown-word disassembly, whose parser refuses an
instruction result, and binds every compressed file. Original uncompressed
outputs remain in the temporary compute run.
No historical compiler or model receipt was rewritten.

On the build host, with at least 25 GiB free in `/nix`:

```sh
df -h /nix
nix build .#clrx --out-link /tmp/bonaire-clrx
runtime-test -- python3 tools/compile/audit_bundle.py \
  kernels/garlic-control/kernels.bin \
  --disassembler /tmp/bonaire-clrx/bin/clrxdisasm \
  --assembler /tmp/bonaire-clrx/bin/clrxasm \
  --out /tmp/bonaire-isa-NEW-RUN
```

Run the full protocol on compute with explicit `--source`, `--clrx-prefix`,
the declared unwrapped Clang 21.1.8 `--clang` and a fresh `--out`. No previous
private `/tmp` directory is required. Model conversion's frozen C3 tool
closure is unchanged.
