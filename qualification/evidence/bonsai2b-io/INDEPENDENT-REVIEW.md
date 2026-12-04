# Independent tied-v2 I/O review

4 December 2026. No blocking issue found in the frozen 2B CPU slice or native
512-point transform ABI. No GPU or PS4 execution and no full graph claim.

Pinned Prism `43f31f400c66dd44ce52a044119db77c271fed06` requires Hadamard
version 2 and `tied_output=true` to reuse the latent token table for output.
It registers that table for inverse-after-lookup and forward-before-head,
selects signs by full input width, and uses the normalized parity matrix.
The reviewed code applies `D(H512 x)` after lookup and `H512(Dx)` before
the tied head, block-diagonally across 2048 features. It retains all 248,320
rows, performs no vocabulary remap or second table allocation, and reads
candidate F32 norm bytes from prepared data separately from the source
oracle. Header binding rejects shared wrong-basis metadata. Existing 9B and
C3 converter sources remain unchanged.

The source owner's frozen actual receipt `actual-cpu.json` passes 15 cases
and six negative controls, with zero table-weight bit mismatches and exact
top-10 IDs. Its dense parity oracle and original C codec do not call the
packed inverse. Ordered F32 butterflies provide the separate bit criterion.
The metadata and source identities recorded by that receipt were inspected.

Independent review ran on Strix through `runtime-test`. Four focused tests
passed. The additional verbatim protocol
`protocols/bonsai2b-independent-review.py` produced `independent-review.json`:
24 direct Walsh-parity basis cases across both widths, both sign orders,
within-block and cross-block boundaries; plus two independent ELF64/PKRN
checks. It imports no compile/ELF parser helper and compares native object
text exactly with the shipped bundle.

Both native kernels have 28-byte arguments at offsets 0/8/16/24, 256 threads,
wave64, 2048-byte LDS and no scratch. Object descriptors, entry offsets,
symbol sizes, manifest and bundle agree. The exact F32 normalization bits
are `0x3d3504f3`; invalid-width source checks precede input/sign reads.
The caller still owns complete buffer extents, exact group count, valid
sign data and dispatch synchronization; the kernel guard alone cannot
establish those future runtime bindings. Native status remains `builds`.

The protocol retains its original staging paths:
`/tmp/bonaire-models-dec04` and `/tmp/bonaire-2b-native-dec04`. Its receipt
pins every source/object/assembly/bundle hash and the protocol's own bytes.
Run adaptations or source changes as a new protocol/receipt identity.
The private run directory was `/tmp/bonaire-2b-review-dec04`, with the same
pinned Python/NumPy environment as the actual-weight receipt.

Primary anchors: [tied output registration](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2251),
[normalized parity matrix](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-model.cpp#L2355),
[embedding inverse](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-graph.cpp#L2796),
[output path](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/models/qwen35.cpp#L287).
