# Read-only 14.02 payload inspection

`payload-byte-review.py` is preserved verbatim; its SHA is recorded in
`payload-byte-review.json`. The original Strix lane was
`/tmp/bonaire-firmware-entrance-review-dec04`, run through `runtime-test`
with the pinned Python environment used by the I/O reviews. No payload was
executed. Reproductions must retain a fresh result identity.

Stage these three public files beside the protocol, preserving these local
names, and require the exact byte counts/SHA-256 values in the receipt:

- `WebKitty-linux-128mb.elf` from the pinned WebKitty source's
  `includes/payloads/Linux/linux-128mb.elf`.
- `WebKitty-linux-2048mb.elf` from the same source's
  `includes/payloads/Linux/linux-2048mb.elf`.
- `multiboot-beta9-linux-2048mb-14.02.bin` from the normal 14.02 BIN in the
  beta 9 release.

Source pins, full artifact hashes, primary links, and the limitations of
strings/embedded-byte comparison are in
`docs/operations/firmware-entrance-review.md`. The actual downloaded payload
files are not added to this repository. A matching embedded loader does not
qualify a mixed distro/root/kernel/initramfs or hardware boot.
