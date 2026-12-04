# Independent I/O review protocols

These are verbatim historical CPU/static protocols for the adjacent
`independent-*.json` receipts, run on Strix on 4 December 2026. Preserve their
bytes: each receipt records its protocol SHA-256. No script opens a GPU,
contacts a console, downloads models, or proves full-model inference.

| Protocol | Receipt | SHA-256 |
|---|---|---|
| `io-review-independent.py` | `../independent-cpu.json` | `5f4b708c7649c8831b269c0ccaa651b6502f0a99803269686c46875acf13e1da` |
| `io-review-native.py` | `../independent-native.json` | `9e5510ee45832aedfe74e3f8ac29c34097d26d2064d9b315333be57c928eb6b6` |
| `io-review-inventory.py` | `../independent-inventory.json` | `512154fbd72a58bd254b05baaf95ceae97035ef1bb8fa44bf56631046264cb29` |
| `io-review-norm.py` | `../independent-norm.json` | `ad4ba4ba9a0af74575e50d39ae9ad46afac5c6bd7333425f981227d28d855afd` |

The original private lane was `/tmp/bonaire-io-review-dec04`. Its Python was
`/nix/store/l82gv351b9akxnmhqlxj3a931gnyijd6-python3-3.14.7-env/bin/python3`
(NumPy 2.5.1). Every execution used the on-target `runtime-test` wrapper.
Run all substantive reconstruction or validation on Strix, retaining a new
output directory and receipt. Changing a protocol, dependency, source path or
input creates a new run identity; do not overwrite these historical receipts.

`io-review-independent.py` expects sibling `references/io_paths.py` and
`references/fwht.py` with the identities recorded in `independent-cpu.json`.
Stage those files from the corresponding source revision. It uses
`/tmp/bonaire-io-lab-dec04/dequant.so` and `dequant.json`. The adjacent
`../dequant.json` records the exact C source, compiler, flags and libm.
Rebuild that shared library from `references/prism/dequant_oracle.c` with the
recorded command and verify every recorded hash before treating it as the
same oracle. A fresh build's sidecar must truthfully identify its own binary
and dependencies. This protocol independently scatters PTQ bytes and derives
Walsh basis expectations; it does not import the converter's inverse.

`io-review-native.py` accepts six path arguments:

```text
kernels.o kernels.s kernels.bin manifest.json io.cl OUTPUT.json
```

The original compiler object/assembly were under
`/tmp/bonaire-io-native-shape-dec04`; the source was
`/tmp/bonaire-models-dec04/kernels/qwen35/io.cl`. Their individual hashes are
in `independent-native.json`. Rebuild using the pinned compiler command in
the kernel manifest and retain the object/assembly from that same compiler
pipeline. Pass the original or independently regenerated paths explicitly.
This verifies static object/bundle identity and ABI, not GPU behavior.

`io-review-inventory.py` and `io-review-norm.py` retain their original explicit
staging paths. They expect the reviewed checkout at
`/tmp/bonaire-models-dec04`, the prepared object at
`/tmp/bonaire-prepared-dec04-v4/ternary-bonsai-2-9b-ptq`, and the norm check's
published source at `/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf`.
The inventory check accepts the actual archived GGUF header, then rejects a
one-sign mutation without changing source identity fields. The norm check
reads all prepared F32 norm bytes directly and compares them with original
GGUF bytes. These small checks rely on the separately recorded complete
prepared/source reconstruction and deliberately do not hash the whole model
again. Neither turns `inference_supported:false` into a readiness claim.
