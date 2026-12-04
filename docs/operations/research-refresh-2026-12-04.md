# Original 2013 PS4 investigation: 4 December 2026

This refresh covers the original CUH-10xx Aeolia/Liverpool machine. The
incoming unit and both machines already at home need individual receipts.
No console has been connected or tested during this work. Repository state,
reported hardware results and our offline engineering results are separate.

Start with the [two-phase arrival plan](original-2013-arrival.md) and its
[headless run card](../../qualification/run-cards/original-2013-headless.md).
Do not update system software before identifying the existing version.

## Recovered investigation

The November investigation lives in Tom's journal under
`journal/2026/11/27/ps4/`, particularly `end-spike-day.md`,
`implementation-status-55ae9bc5c5ca.md` and `handoff-afternoon.md`. Its Codex
thread is `01a21ccf-5877-72d1-8b60-36fd59fbf189`. Those transcripts were read
without modification. The new bookmark source is
`journal/2026/12/01/wednesday-tab-annotation/ps4-new/README.md`; its old
hardware wording is superseded by the original-2013 scope of this refresh.

At source revision `fe25829b35ee89eb0747693754441ccfb842ef92`, Bonaire had
selected real-weight numerical fixtures, exact codec checks, GPU control
replay and a conservative Linux diagnostic/runtime. It did **not** have a
complete executable model, tokenizer/chat integration, whole-model inference
or PS4 hardware qualification. The existing public Preview repositories
preserve that incomplete state and deliberately contain no model weights.

## What changed upstream

| Source checked | Change or current state | Implication for this machine |
|---|---|---|
| [Garlic](https://github.com/leonardo-alegria/garlic-llm/tree/ce3c1497d35d) | Five main commits since the prior `e8263d9` baseline; experimental 1.21 startup/settings/web-chat work, stable 1.19 | Useful native implementation and donor, not an already completed Linux port |
| [Garlic issue 9](https://github.com/leonardo-alegria/garlic-llm/issues/9) | CUH-1001A, firmware 13.52, Garlic 1.20 works with supplied and converted Qwen3.5-9B | Exact original-console report; conversion retains model architecture/tokenizer constraints |
| [JUPI](https://github.com/kamdog6414/jupi/tree/20a5b195d3637a07fe2fa272d9c46178c8bb4010) | Newly published Liverpool compiler and Aeolia Ethernet results | Strongest new Linux donor evidence; inspect the exact patches and test limits below |
| [llm-ps4](https://github.com/FelipeSales18/llm-ps4/tree/264577222fc45d50ba71f16ea337d9573da89d72) | No change since November 23; original-console Qwen3-1.7B Q4_K_M measured 8.93 CPU / 11.93 GPU tokens/s in the application, with long-run hangs | Vulkan can execute useful inference; reliability still needs qualification |
| [multiboot beta 9](https://github.com/blue0x1/ps4-multiboot/releases/tag/v1.5.0-beta.9) | December 1 release; December 4 display troubleshooting updates | Contemporary boot fallback, selected for exact firmware and boot files |
| [Strawberry](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/README.md) | Relevant default remains the November 22 `88f8f430…` pin | Recent project activity does not establish a new PS4 kernel release |
| [linux-psx](https://github.com/meerzulee/linux-psx/tree/886e35141787c26c2eb5df0558109d3ac35d38ad) | Same source pin; universal series includes Aeolia support but upstream calls it compile-tested | Our universal image is a candidate until it boots on this unit |
| [Mesa packaging issue 11](https://github.com/DionKill/ps4-video-archlinux/issues/11) | Active December 4 discussion, no newly qualified package; newer Mesa versions have reported Vulkan breakage | Do not replace the pinned working stack solely on a generic upstream fix |

JUPI's [no-DS128 benchmark](https://github.com/kamdog6414/jupi/tree/20a5b195d3637a07fe2fa272d9c46178c8bb4010/benchmarks/2026-11-22-fc-nods128)
reports a two-hunk ACO change on its CUH-1001A: synthetic Qwen3 0.6B
Q4_K_M prompt processing at 512 tokens rose from 56.18 to 796.57 tokens/s;
generation stayed approximately 75 tokens/s. Its narrower 60-minute model
run checked 1,380 outputs byte-for-byte without faults. A broad operator
stress test still hung the original machine with both stock and patched
stacks, and GPU reset failed. These are one-unit results, not permission to
run a broad stress sweep or a prediction for Bonsai.

The separate [Aeolia PHY patch and results](https://github.com/kamdog6414/jupi/blob/20a5b195d3637a07fe2fa272d9c46178c8bb4010/benchmarks/2026-11-24-freed-core/RESULTS.md)
reduced idle interrupts from roughly 3,590/s to 14/s and released a core
stuck in softirq. `sky2.aeolia_poll_phy=1` masks the faulty PHY indication,
retains RX/TX interrupts and uses the existing link watchdog. The older
interrupt-mask/rearm patch already in our universal kernel has a different
purpose. Porting the new patch from JUPI's 6.15.4 base to our kernel and
testing link lifecycle remain future work; it is not silently included.

## Jailbreak and Linux boot contingencies

The Wednesday [X-F1REBALL-X host](https://github.com/X-F1REBALL-X/ps4-jb)
contains real Afterglow tables for 13.52/14.00/14.02 and matching GoldHEN
2.4b18.14 payload hashes. Its main revision remains `9cba392` from November
14. [Afterglow upstream](https://github.com/well0nez/afterglow-web/tree/587c00a564c4765b78ab413e400a392efdd9a780)
documents exact supported firmware and a syscall-11 kexec gate. It is not
persistent across power-off, and its own failure/recovery instructions must
be followed rather than repeatedly triggering the browser exploit.

[WebKitty](https://github.com/ArabPixel/WebKitty/tree/21b24736b22f926310776c2e1880b790f5716799)
is maintained through December 1 and selects existing exploit chains by
firmware. Its [new minimum-VRAM recommendation](https://github.com/ArabPixel/WebKitty/pull/54)
depends on newer dynamic-GTT kernels. Do not apply a smaller carveout to an
older kernel without verifying that contract.

There is an exact [CUH-1004A Aeolia A2 / firmware 14.02 Linux success report](https://github.com/blue0x1/ps4-multiboot/issues/18),
acknowledged by the maintainer. Use the firmware-specific
`linux-2048mb-14.02.bin` route rather than assuming a generic payload works.
Binary FTP mode matters: ASCII mode corrupts kernel/initramfs bytes.
[Issue 30](https://github.com/blue0x1/ps4-multiboot/issues/30) has a December 4
1080p60 timing fix and repeated boots on an original Aeolia machine at
10.50. [Issue 25](https://github.com/blue0x1/ps4-multiboot/issues/25) still
distinguishes a working TV from a monitor failing at a display-mode change
on CUH-1003A / 13.52. A desktop black screen alone does not establish that
Linux failed to boot; check SSH and logs while still at the TV.

The old canonical `ps4-linux/ps4-linux-loader` and
`ArabPixel/ps4-linux-payloads` locations returned 404 during live API checks.
Indexed READMEs are not proof that their binaries can still be downloaded.
WebKitty/multiboot carry contemporary alternatives; our pinned loader was
recoverable from the Nix cache. Firmware above 14.02 is outside the checked
compatibility evidence. Preserve lower versions and choose their exact
supported chain; updating to reach a convenient recipe is not the plan.

## Fork and issue coverage

The audit enumerated 42 visible Garlic forks (the metadata count was 43),
54 Afterglow forks, eight X-F1REBALL-X forks, seven multiboot forks, nine
Strawberry forks and the relevant older Linux lineages. Counts are an
observation at this check, not a claim that inaccessible or future work was
examined. Active forks were compared for actual code changes, not just push
timestamps.

* [Fanom2813](https://github.com/Fanom2813/garlic-llm) remains the November
  `0dbdb782` donor, including Maple codec/kernel work.
* [robcqm-bot's proposal](https://github.com/leonardo-alegria/garlic-llm/issues/37)
  is a relevant December 3 headless Linux appliance RFC. Its native
  experiments are not Linux execution evidence, and its firmware matrix is
  behind the newer original-console boot reports above.
* `mindfox`'s Linux-host build produces an Orbis package; it does not supply
  a Linux GPU backend. `bemor187`'s PC vision fixture and test packages do
  not establish a working PS4 vision encoder or distributed inference.
* [Context PR 25](https://github.com/leonardo-alegria/garlic-llm/pull/25)
  remains an unqualified proposal for our target. Bonaire's existing 16K
  validation floor, published codec bits and precision policy remain.
* The active Strawberry fork change concerned Android display formats and
  an unrelated radio namespace flag. No new original-console inference
  qualification was found there. Older kernel forks and the seven Mesa
  packaging forks added no newer relevant result in the audited set.

## Bookmark models and actual work completed

[Maple's source](https://huggingface.co/deepgrove/maple-preview) is a useful
20B/A1B ternary model donor, with a different architecture and codec.
Its custom CUDA/Triton implementation is not a drop-in Liverpool backend.
The pinned official GGUF, including its Q4_K head, has now actually been
prepared and reconstructed exactly. Native donor compilation still has an
SGPR-spilling kernel; no complete Maple bundle or inference result is
promoted.

[Inkling's files](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/tree/8078d149286eec7193795413b9e0643da6d11fa1)
change the interpretation of the Wednesday claim: UD-Q3_K_XL is
13,631,779,296 bytes, while even IQ1_S is 7,764,293,056 bytes before KV,
workspace and the OS. An 8GB GPU in a PC can use separate host RAM for
expert offload. That is not equivalent to this console's unified memory.
The linked [Unsloth build](https://github.com/unslothai/llama.cpp/releases/tag/b12651-mix-c7059d6)
does not establish an original-console result. Inkling is therefore a
research lead rather than the first fully resident qualification model.

The new source checkpoint
[`9c667c96a9fbf13275fc22b2788da8ceb5cc6767`](https://github.com/mecattaf/bonaire-engine/tree/9c667c96a9fbf13275fc22b2788da8ceb5cc6767)
contains nine final prepared variants: Bonsai 2 2B PTQ/PQ2, Bonsai 2 9B
PTQ/PQ2, Bonsai 2.5 27B PTQ/PQ2, Maple TQ1, Qwen3 0.6B Q8 and Ornith 9B
Q4_K_M. In total 4,239 tensors and 30,011,578,880 original source bytes were
reconstructed exactly. This preserves codecs and scale bits; it does not
create a complete inference graph. The 2B architecture/conventions are not
silently treated as a smaller 9B. Ornith publication is held pending actual
licence material. Memory fit is not inferred from successful conversion.

See [extension contracts](../EXTENSIONS.md), [Gufo automation lessons](../GUFO-AUTOMATION.md)
and the [publication record](../../preservation/prepared-2026-12-04/README.md).
Metadata/source checks and hosted CPU tests precede manual, attended,
per-console admission. Community submissions never automatically execute on
the console or acquire a trusted hardware-qualified status.
