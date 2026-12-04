# Firmware 14.02 entrance and external-root contracts

Checked 4 December 2026 for original CUH-10xx/Aeolia consoles only. This is
source and payload-byte inspection. No payload was executed, no USB was
written, and no console combination is hardware qualified by this review.

The prepared NixOS route already builds a loader with explicit 14.02 source
support. A separately named community 14.02 payload is not required merely
because the packaged filename lacks `14.02`. However, correct source tables,
native payload format and root contract still leave the physical HEN/Linux
handover untested. Keep the attended Phase A procedure and stop on a mismatch.

## The packaged Nix loader

Dotfiles source `326941685e1fb58938da82341ca357afdb8fc2a7` pins ArabPixel's
loader to `de22b91e58ecbb7151cb622047e2786f9a9b9965`, the 14 November commit
named *Add missing 1402 support*. Its Makefile includes the 1402 kexec build;
the AIO selector has a 1402 branch; the offset table and kernel headers
include that version. Its README still marks 14.02 with a question mark:
that inconsistency is a reason to preserve the physical qualification gap,
not to ignore the actual source or claim a successful boot.
[Commit](https://github.com/ArabPixel/ps4-linux-loader/commit/de22b91e58ecbb7151cb622047e2786f9a9b9965),
[Makefile](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/Makefile#L14),
[offset table](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/fw_offsets.h#L53)

The loader reads `bzImage`, `initramfs.cpio.gz`, `bootargs.txt` and `vram.txt`.
It checks USB0, USB1, then two internal fallback directories independently
for each file. It truncates command-line text at the first newline, and a
valid `vram.txt` overrides the payload's compiled default. Thus all four
active files must be present, nonempty and checked together on the selected
boot medium; an omitted file can silently come from another location.
[Pinned AIO file/argument loading](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/main-aio.c#L381)

This is a generic kernel/initramfs handover, not a multiboot root-image
selector. The Nix stage 1 consumes `root=LABEL=ps4-nixos`, requires the
prepared two-partition USB and NixOS marker, mounts its Btrfs root, preserves
the console-extracted AMDGPU firmware, and switches to its `/sbin/init` bridge.
The source-level file and argument contracts therefore match the packaged
Nix loader. This does not prove execution on an actual 14.02 console.
[Nix stage 1](https://github.com/mecattaf/dotfiles/blob/326941685e1fb58938da82341ca357afdb8fc2a7/pkgs/ps4-platform/init),
[loader firmware archive](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/firmware.c#L384)

## Concrete branch and fallback table

| Actual condition | Route and status |
|---|---|
| Original unit, exactly 14.02, recorded working HEN/native launcher; packaged de22 loader and complete universal Nix boot set match their receipt | **Source-contract-matched candidate.** Use the genuine packaged ELF through the selected documented local launcher, retain the Nix four-file set and its actual VRAM value, then perform attended Phase A. This is the project's first candidate, not an already qualified boot. |
| Lower supported firmware already has a working entrance | Preserve it. Match the exact source table, launcher and complete boot set; do not update merely to use this 14.02 branch. |
| WebKitty Linux ELF chosen instead of the packaged Nix loader | Available separately identified payload, but **not a drop-in qualified Nix combination**. This review did not reproduce its bytes from the packaged source or execute it with the Nix image. Stop substitution under the existing receipt; first create a separate payload-only candidate record with its exact bytes and explicit loader/root contract. |
| Multiboot beta 9 normal `linux-2048mb-14.02.bin` with its complete community kernel/initramfs/root procedure | **Separate community baseline candidate.** Original CUH-1004A/14.02 success is reported in that lineage; it is not NixOS or project GPU evidence. Review its external-USB and storage behavior as a separate recipe before use. |
| Multiboot initramfs or kernel copied into the prepared Nix image, or Nix `root=` arguments reused as a multiboot root recipe | **Stop.** The initramfs contracts differ. Beta 9 parses `ps4_root=`/`kali_root=` and mounts external roots as ext4; Nix uses its own Btrfs/root-label/stage-2 bridge. No mixed combination is established. |
| A 512/2048-named payload selected while Nix `vram.txt` still contains 128 | The override still requests 128. It is not a tested new memory configuration. Preserve the current identity or prepare a complete separately reviewed boot set and memory budget. |
| Firmware, HEN compatibility, payload source/hash, native format or complete file origin cannot be established; version above 14.02 | **Stop before launch.** A firmware-looking filename and a network listener do not establish this missing contract. |

The chosen GoldHEN LaunchPad route uses an actual ELF. The pinned integration
guide recommends ELF there for success rate; it does not establish that
GoldHEN universally rejects BIN. It explicitly says Payload Guest cannot
load ELF. Multiboot separately documents its genuine BIN route. Follow the
selected route's documentation; renaming an extension does not convert it.
[Pinned launcher guide](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/_includes/payloads.md#local-payloads-setup-goldhen-payloader)

## Exact external payload identities and observed limits

WebKitty is pinned here to `21b24736b22f926310776c2e1880b790f5716799`.
Multiboot beta 9 resolves to source `186447ce849deb72c577b9775b7b242c81320040`.
The table's downloaded bytes were checked on Strix through `runtime-test`.

| File | Bytes | SHA-256 |
|---|---:|---|
| WebKitty `includes/payloads/Linux/linux-128mb.elf` | 530104 | `d5d4c06b05c7bcb6d278a1f7138ab4744b04593116809fe19e789e9d31825d9a` |
| WebKitty `includes/payloads/Linux/linux-2048mb.elf` | 530104 | `9cd6d5958f12c15618aee76cd6458b78348378e4ae5fb2e1651306fe69ba0eda` |
| Multiboot beta 9 normal `linux-2048mb-14.02.bin` | 538048 | `a2d752ce4102667257c746ccaebcc409a159ba2d4b545185033a0735b6c60f03` |

The multiboot build script pins the WebKitty 2048 ELF's exact SHA, extracts
521664 bytes at ELF offset 4096, and embeds them after its normal wrapper.
The released normal BIN was independently checked: bytes from offset 16384
are exactly that extracted loader, SHA
`218332cbabf493a8d3e99b458763ceb9eca7c7cee8914862fcab3641f322107c`.
This proves the wrapper's embedded loader identity, not a Nix boot result.
[Pinned build script](https://github.com/blue0x1/ps4-multiboot/blob/186447ce849deb72c577b9775b7b242c81320040/scripts/build-payload.sh),
[release](https://github.com/blue0x1/ps4-multiboot/releases/tag/v1.5.0-beta.9)

The beta 9 complete community set has kernel SHA
`c820e78ecf171c4a4c8740f2c5c0540b4b8024e183ffa3655560ecda922ee2e8`,
initramfs SHA `711e4a2a27b98130c00821b025662ba5c2f6f6e5bdf27b0d9ba027e20d603e43`,
and bootargs SHA `cf41a4660a40236219919625c62b409e4ba7b21a9a71dc13f2fbbab3919581f6`
in the release's published asset metadata. Those three assets were not
redownloaded or booted by this narrow review. Keep them separate from the
Nix candidate's kernel, modules, initramfs and root.
[Different beta 9 initramfs contract](https://github.com/blue0x1/ps4-multiboot/blob/186447ce849deb72c577b9775b7b242c81320040/initramfs/init#L35),
[original-unit report](https://github.com/blue0x1/ps4-multiboot/issues/18)

A community fallback must not accidentally boot the Nix USB still inserted:
USB file precedence and its `vram.txt` remain effective regardless of which
payload launched them. Choose and hash one complete active boot set while
powered down. Do not mix initramfs, overwrite the internal Sony disk, retry
an unexplained shutdown automatically, or infer unattended cold boot.

Raw protocol and receipt are preserved under
`qualification/evidence/2026-12-04/firmware-entrance-review/`. Printable
strings in all three payloads include the same four boot filenames and
USB/internal search paths; this is supporting byte inspection, not proof
that any unexecuted combination works. No changed source, image, loader
argument or console qualification is implied by this report.
