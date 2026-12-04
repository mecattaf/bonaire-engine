# Read-only arrival metadata review

`arrival-metadata-check.py` is the verbatim protocol pinned by
`arrival-metadata-check.json`, SHA-256
`40b4a24a6890f11e33f2340b3555551abf1cd021af1f86160a0398fa7edeb663`.
It checked the eight boot-file sizes/hashes, first-line arguments, VRAM text,
matching module release, and explicit unqualified-console state. It did not
write a USB, run a payload, boot a PS4, or validate cooling.

The original lane was `/tmp/bonaire-arrival-review-dec04` on Strix. Stage the
exact `docs/operations/original-2013-prepared-image.json` and
`qualification/templates/original-2013-unit.json` beside the protocol and run
it with the on-target `runtime-test` wrapper. The metadata hash is recorded
in the receipt; retain changed metadata or reruns as distinct evidence.
The referenced Nix-store boot set must exist with the recorded identities.
Python was the existing Nix environment
`/nix/store/l82gv351b9akxnmhqlxj3a931gnyijd6-python3-3.14.7-env/bin/python3`.
