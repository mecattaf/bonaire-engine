# MTP sampling source-functional CPU reference

This test compiles only the named sampling and reduction functions from the
pinned Garlic shader sources. The generator verifies both complete source
SHA256s before extracting bounded function definitions. Address spaces are
erased and workgroup-local arrays become shared static arrays. A serial test
harness provides 256 pthread lanes and barriers for one workgroup at a time.
No allocator, device API, GPU code, model weights or console is involved.

Eight tests compare the extracted acceptance code with an independent FP64
categorical reference. Cases cover greedy ties, acceptance/rejection, a kept
stop token, the committed frontier, truncated draft vocabulary, seeded residual
draws, confidence-based draft stopping and malformed proposal refusal. An
analytic distribution check verifies the residual correction and rejects a
plain-target fallback after rejection when it changes the distribution.
Strided non-power-of-two vocabularies, cross-lane ties and K3 source bounds
are checked separately from the original-console runtime's K2 policy.

Three additional source-functional recurrent tests compare the unchanged
ordinary and MTP convolution/DeltaNet functions. Across 24 verification
fixtures, speculative verification leaves persistent state bitwise unchanged;
84 prefix commits match ordinary prefix state exactly. Sixty wrong-full-commit
controls detect rejected proposals incorrectly entering persistent state.
Rows 1–4, zero/nonzero initial state, a 257-channel convolution tail and
malformed/NaN bounds are covered. The CPU harness explicitly maps `rsq` to
`1/sqrtf`; these relative CPU results do not prove GFX7 fast-math equality.

```sh
python3 references/mtp/build_oracle.py --out /tmp/mtp-cpu
BONAIRE_MTP_ACCEPTANCE_SO=/tmp/mtp-cpu/libmtp-acceptance-cpu.so \
  python3 -m unittest discover -s tests -p test_mtp_acceptance.py -v
BONAIRE_MTP_ACCEPTANCE_SO=/tmp/mtp-cpu/libmtp-acceptance-cpu.so \
  python3 -m unittest discover -s tests -p test_mtp_recurrent.py -v
```

Run compilation and tests on the designated compute host through runtime-test.
The CPU harness uses host libm and pthread ordering. It is not proof of GFX7
fast-math equality, compiled GPU arithmetic, end-to-end model logits, actual
MTP speed or console qualification. Source/dispatch, numerical and physical
evidence remain separate.

Source: `kernels/garlic-control/source/common.h` and `spec.h`, Garlic upstream
e8263d9cea086297d826092b668d5c86a89a793a, GPL-3.0-only. Original bodies are
extracted unchanged except address-space/storage/thread annotations; source
pins and exact selected names are in `build_oracle.py`.
