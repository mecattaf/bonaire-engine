# Aeolia Ethernet IRQ source investigation

**Source evidence only. This patch is not approved for hardware use. No kernel
image or deployment derivation is supplied.**

The earlier original CUH-1003A session observed a sky2/NET_RX softirq loop
occupying one CPU core near 95%. It remained unresolved when the 4K Qwen
trial reached the native thermal cutoff. This investigation performs no PS4
contact, live NIC configuration, register write, driver reload, reboot or
thermal-setting change.

## Exact source inspected

The running release identifies `6.15.4-crashnt-2`. Its source input is
`feeRnt/ps4-linux-12xx` at `d70956c5002f1872343eaffd3276ba11b0a229cb`, pinned
by the existing fan-module derivation. The captured config has
`CONFIG_X86_PS4=y` and `CONFIG_SKY2=y`: sky2 is built into that kernel.
The inspected source does not contain `AEOLIA_SP_ICR` or explicit Aeolia
mask/unmask operations in `sky2_intr` and `sky2_poll`.

`aeolia-sky2-irq.patch` is the **verbatim** upstream rmux patch
`be47dca76248c2a8704aeaffbb07972f10e56708`, retrieved from
`meerzulee/linux-psx` at `886e35141787c26c2eb5df0558109d3ac35d38ad`, file
`platforms/ps4/patches/rmux-7.1.7/0045-net-sky2-fix-interrupt-storm-on-PS4-Aeolia-CXD90025G.patch`.
Its original author, signed-off mail envelope and license context remain.
The Linux driver is GPL-2.0-only. No shader, model or Bonaire runtime code is
modified by these retained source inputs.

On an isolated Strix source copy, the patch dry run and actual application
succeeded with `--fuzz=0`; the C hunks use a two-line offset, and the header
hunk applies without an offset. Before/after SHA256s are in `source-review.json`.
This proves source applicability only. No driver build or hardware test was
performed by this investigation.

## Why it is a plausible lead

The unpatched IRQ handler assumes reading `B0_Y2_SP_ISRC2` masks interrupts;
the NAPI completion path reads `B0_Y2_SP_LISR`. The upstream patch says Aeolia
does not implement those standard Yukon side effects. It adds writes to
`0x0068`: `2` before the status read and `1` after NAPI completion. That is a
concrete source difference consistent with investigating an IRQ storm.
The patch's register semantics are its author's claim, not a measured result
from this session.

## Unresolved paths prevent hardware admission

1. The patch writes `0x0068 = 2` at IRQ entry, then the `status == 0 ||
   status == ~0` branch writes only the standard `B0_Y2_SP_ICR = 2` at
   `0x002c` and returns `IRQ_NONE`. That branch schedules no NAPI callback
   and contains no `0x0068 = 1` rearm. Under the patch's own stated semantics,
   the Aeolia interrupt can remain masked. No unspecified read side effect,
   watchdog or later interrupt may be assumed to rescue it.
2. The exact existing `sky2_reset` already writes `0x0068 = 0x63b9c` during
   Sony Aeolia initialization. Source inspection alone does not establish
   how that initialization value relates to the proposed command values.
3. The added writes are compile-time `CONFIG_X86_PS4` guarded, rather than
   runtime Sony/Aeolia-device guarded. The precise device applicability and
   interactions with netpoll and NAPI completion need review.
4. Later supplied rmux patch `0166-ps4-fix-Aeolia-boot-regressions.patch`
   (`e66b4f3790ae2d796f8834801e9329bc3b11a1cb`) changes ACPI, IOMMU, xHCI and
   IRQ-domain code. It does **not** change sky2 or repair that spurious-IRQ
   branch. No other patch in the inspected rmux series references
   `AEOLIA_SP_ICR`.

Consequently this is a retained upstream candidate and an unresolved driver
finding. It is not a validated interrupt-storm fix, a proven heat reduction,
a livepatch proposal or a boot-ready kernel. The source concern should be
resolved with primary hardware/driver evidence before an attended maintenance
boot, especially because this console currently boots its root filesystem
through the affected Ethernet interface. No alternate register sequence is
invented here.
