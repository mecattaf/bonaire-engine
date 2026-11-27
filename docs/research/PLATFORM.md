> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 platform and headless deployment research

Research date: 2026-11-27. Scope: Tom's two first-generation 500 GB PS4s, one Japanese and one European. Tom accepts wiping both and using NixOS, with fully headless operation imperative; the preferred objective remains a native Garlic Bonsai runner or another strong extremely quantized model plus STT/TTS, each qualified by testing. Linux/NixOS is an alternative architecture rather than an assumption. No console or remote host was contacted. No exploit, payload, build, runtime test or installation was executed.

Evidence labels: **MEASURED** means inspected source or arithmetic from that source in this research; **REPORTED** means a project author or hardware vendor states it; **INFERRED** means engineering interpretation awaiting console validation. None of the performance figures below were measured on Tom's machines.

## Findings that change the prelude

1. **REPORTED / MEASURED:** Jaguar supports AVX and F16C, but not FMA or AVX2. The prelude says AVX + FMA more than once; that is wrong. LLVM's Jaguar target is `btver2`, and its feature list excludes FMA and AVX2. A binary built with Strix Halo's native CPU flags can therefore SIGILL on PS4. [LLVM target definition, pinned source](https://llvm.googlesource.com/llvm-project/+/fffc7fb7ad48d64d164565fdf54bec25267c9d22/llvm/lib/Target/X86/X86.td), [LLVM parser feature list](https://www.llvm.org/docs/doxygen/X86TargetParser_8cpp_source.html).
2. **REPORTED:** Linux does not require reserving 1 GiB or even 512 MiB for VRAM. Current loader supports 32, 64, 128, 256 and 512 MiB server variants. Current guide recommends 128 MiB for headless operation because 32/64 MiB can produce display issues. This does not enlarge the native Orbis application budget. [Loader README](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/README.md#server-use-low-vram-payloads), [guide server-payload source](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/_includes/payloads.md).
3. **MEASURED:** The current loader's E820 ordinary RAM entries total 8174.039 MiB before the VRAM carveout and Linux overhead. With 128 MiB carved out, they advertise 8046.039 MiB, approximately 7.857 GiB. The prelude's additional, permanent 256-512 MiB SAMU/hypervisor reservation is unsupported by this source. This is a source-map calculation, not `/proc/meminfo` from Tom's PS4. [Memory-map code, lines 91-113](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91).
4. **REPORTED / MEASURED:** NixOS already runs on a PS4, and a public configuration exists. Ritiek Malhotra reports a Baikal Slim on FW 9.00 and publishes `machines/nixstation`. It is integrated into a personal flake, not a ready-made minimal image for every console. [First-person account](https://ritiek.github.io/2026/11/14/navigating-linux-on-jailbroken-ps4-remotely/), [pinned configuration](https://github.com/ritiek/dotfiles/tree/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation).
5. **REPORTED:** Japanese launch models belong to the launch-generation design, but Japan's actual launch was 22 February 2014, not 2013. Sony specifies CUH-1000AB01 for the Japanese launch unit. Console labels and firmware, rather than remembered purchase year or region, decide the deployment path. [Sony Japan launch release](https://sonyinteractive.com/jp/press-releases/2013/130909a/).
6. **MEASURED:** Upstream Garlic's shader compiler targets `bonaire`, not the prelude's suggested `tahiti` or `pitcairn`. Those names are not interchangeable GPU targets. [Garlic compiler script](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/gpu.py).

## Hardware and the two different memory budgets

**REPORTED:** Sony's launch specification is an eight-core x86-64 AMD Jaguar CPU, a Radeon-derived GPU rated at 1.84 TFLOPS, 8 GB GDDR5, USB 3.0 and 10/100/1000 Ethernet. Sony describes 18 compute units and 176 GB/s total memory bandwidth. Those are physical hardware specifications, not guaranteed inference throughput or memory available to one app. [Sony launch specification](https://sonyinteractive.com/en/press-releases/2013/playstation4-ps4-launches-november-15-in-north-america-november-29-in-europe-and-latin-america/), [Sony system FAQ](https://blog.playstation.com/archive/2013/10/30/playstation-4-the-ultimate-faq).

**INFERRED:** A first-generation base PS4 has the relevant GPU instruction family for Garlic's existing base/Slim engine. Equal nominal hardware does not guarantee identical sustained speed: firmware, application memory entitlement, model format, cooling, current context and prompt batch shape all matter. The GPU is a customized Liverpool part; choosing a supported `bonaire` compiler ISA is a compatibility choice, not a claim that a PS4 is literally a retail Bonaire board.

There are two distinct budgets:

| Execution environment | What the budget means | What headless operation changes |
| --- | --- | --- |
| Native Orbis application / Garlic | Orbis grants memory to the process through its application allocation model; CPU, GPU weights, scratch and caches consume that allocation | Removing UI/audio and reducing surfaces saves application allocations; it does not automatically transfer every OS-owned byte to the app |
| Linux after kexec | Loader rebuilds the memory map and reserves a selected VRAM region; the rest becomes ordinary Linux RAM, subject to kernel/runtime use | A server payload can reclaim most of the old 1 GiB carveout for CPU RAM; a graphics server needs a different balance |

**REPORTED:** Upstream Garlic uses custom Q3 for gate/up matrices precisely because making all matrices Q4 would require another approximately 384 MiB that is unavailable. This is direct evidence against budgeting a casual 6.5-7 GiB native Garlic heap from the 8 GiB physical total. The exact native ceiling and whether a patched entitlement can safely raise it belong to the separate Garlic-engine audit. [Upstream memory explanation](https://github.com/leonardo-alegria/garlic-llm#how-it-runs-on-the-ps4).

**MEASURED:** Linux loader map arithmetic, before kernel/runtime allocations:

| VRAM carveout | Ordinary RAM in inspected map |
| ---: | ---: |
| 32 MiB | 7.951 GiB |
| 64 MiB | 7.920 GiB |
| 128 MiB | 7.857 GiB |
| 256 MiB | 7.732 GiB |
| 512 MiB | 7.482 GiB |
| 1024 MiB | 6.982 GiB |

The map itself says its base values originate from firmware 1.01. A real deployment must record kernel `MemTotal`, `MemAvailable`, VRAM/GTT budgets and allocation failures rather than treating this table as measured usable model capacity. The source also explicitly reclaims an old 16 MiB VRAM region. [Current map](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91), [original fail0verflow map](https://github.com/fail0verflow/ps4-kexec/blob/e79feb87311f79084ee63a354e5646135efc4ac5/linux_boot.c#L83).

## Firmware, boot and headlessness

Compatibility has three separate gates: an exploit chain for the actual installed firmware; a HEN/payload environment compatible with that firmware; and the chosen app or Linux loader's tested compatibility. A Linux loader listing a firmware does not itself jailbreak it, and a jailbroken firmware does not prove a particular Garlic build works there.

| Source / component | What current source establishes | Important limit |
| --- | --- | --- |
| Garlic upstream README | Author lists working firmware 9.00, 9.04, 11.00, 11.52, 12.02, 12.50, 13.52 and 14.00 | Other versions are explicitly untested; this is an app matrix, not an exploit matrix |
| ArabPixel Linux loader `de22b91` | Source and Makefile include firmware through 14.02; README still puts a question mark beside 14.02 | Treat latest entry as implementation plus residual documentation uncertainty, not measured on Tom's hardware |
| Archived ps4boot payload repository | Older firmware list through 12.02; title says 12.52 | It is an archive with inconsistent summary text; prefer current loader source |
| SiSTR0 PPPwn | Ethernet kernel exploit through 11.00, with a firmware list and adapted stage2 for HEN | Does not establish 12.x-14.x compatibility; original proof of concept alone prints a success marker |
| GoldHEN GitHub | Homebrew environment, FTP/binloader, rest-mode support | Public stable GitHub release is old; current beta distribution and app-specific compatibility must be checked independently |

Sources: [Garlic requirements](https://github.com/leonardo-alegria/garlic-llm#what-you-need), [current loader README](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/README.md), [current loader build table](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/Makefile), [archived payloads](https://github.com/ps4boot/ps4-linux-payloads-archive/blob/6ebcc6c8c482cd2c48b5d70b79f61732a9897da6/README.md), [PPPwn](https://github.com/SiSTR0/PPPwn), [GoldHEN](https://github.com/GoldHEN/GoldHEN).

**REPORTED:** Current community tooling has newer browser/exploit paths beyond PPPwn, including VueAfterFree's explicitly versioned userland/kernel combinations. Do not turn the phrase “up to firmware X” into advice to update. First inventory the installed firmware and preserve a known-working route. [VueAfterFree primary README](https://github.com/Vuemony/vue-after-free).

**REPORTED:** Linux boot remains a transition from an exploited Orbis session. Rebooting returns to Orbis, and Linux must be launched again. Declining dual boot as a product requirement does not remove that boot dependency. Internal Linux installation commonly uses a large backing file rather than replacing Orbis partitions. [Guide installation model](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/information.md), [original kexec design](https://github.com/fail0verflow/ps4-kexec#usage).

**INFERRED:** Native Garlic is useful as an existing implementation reference. Its headless label means a server without an interactive chat UI, and does not establish a reliable unattended cold-boot chain. The selected deployment is NixOS, with its own boot qualification. It still needs exploit/HEN, app launch, network recovery and foreground/suspension behavior to be proved on the target console. Keep one console as a known-working baseline before changing the other.

## Linux, GPU support and NixOS: a real alternative, with caveats

**REPORTED:** Current Strawberry 7.3.4 release was published 16 November 2026; its release note mentions dynamic VRAM. The 7.3.3 author release notes list GPU reset, rendering fixes, CPUFreq, RTC, CCP/TRNG and video-engine work. These are author claims, not tests performed here. Current guide offers General/Server variants across Aeolia, Belize and Baikal. Thus prelude claims treating late Baikal as permanently stuck on old kernels or treating Aeolia as unconditionally best-supported are stale. [Kernel releases](https://gitlab.com/rmuxnet/linux/-/releases), [guide kernel matrix](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/files.md), [southbridge guide](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/revisions.md).

**REPORTED / INFERRED:** Patched Mesa/libdrm remain relevant; upstream desktop compatibility is not automatic. The current tutorial still documents Vulkan/rendering issues, and a first-person November NixOS report observes graphical glitches. This does not prove every Vulkan compute workload is impossible. Conversely, a single successful llama.cpp comment is not a qualified Linux GPU-serving stack. `radeonsi` is the Gallium/OpenGL driver; RADV is the Vulkan driver. The prelude conflates these. [Driver packaging requirements](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/distrodiy.md), [current issue list](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/issues.md).

**REPORTED:** Discussion under Garlic's announcement includes a user's claim of Linux llama.cpp working after a compute-path workaround. I found no independently reproducible benchmark artifact establishing the prelude's 8.5 tok/s as a generally supported configuration. Preserve it as a lead, not a performance baseline. [First-person discussion](https://www.reddit.com/r/LocalLLaMA/comments/1xvbn2m/qwen359b_running_on_a_ps4s_gpu_offline_using_its/).

**MEASURED:** Ritiek's NixOS source disables NixOS's own kernel/initrd, disables GRUB, enables `boot.loader.initScript`, and places an executable `/sbin/init` bridge into the rootfs so the PS4 rescue initramfs can enter a NixOS generation. `sd-image.nix` creates a FAT boot partition plus a Btrfs root and fetches a pinned Strawberry Baikal kernel. This is much more concrete than the prelude's “copy /lib/modules” recipe. [NixOS boot integration](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/default.nix), [image integration](https://github.com/ritiek/dotfiles/blob/c957b2329655b27e27c47270bc0b694148a4d672/machines/nixstation/sd-image.nix).

**MEASURED / INFERRED:** That example explicitly notes its prebuilt kernel lacks CONFIG_NETFILTER, so it disables the firewall and Tailscale's netfilter mode. This directly refutes “any Linux container / Kubernetes stack runs cleanly” as a blanket claim. Kernel features, cgroups, overlayfs, namespaces, networking and container image CPU baselines still need inspection. NixOS is feasible and is the required fleet environment. The older kernel caveat must be checked against the selected current server kernel rather than copied forward as a permanent limitation.

If Linux CPU inference is investigated later, target Jaguar-compatible code, not Strix-native binaries. Current backend support, model architecture and quantization format must also match. AVX2/FMA-only prebuilt runtimes may not launch, even though the CPU is x86-64. No numerical CPU token/s claim from the prelude is validated by this research.

## Storage, Ethernet and operating behavior

**REPORTED:** Sony establishes Gigabit Ethernet and USB 3.0 for launch PS4 hardware. The tutorial identifies Fat/Slim internal SATA as SATA-II and Pro as SATA-III. A fast external NVMe SSD cannot exceed its USB bridge, USB link and console implementation. “110-115 MB/s Ethernet” and “350-400 MB/s USB” are plausible favorable outcomes, not observed values on Tom's machines. [Sony interfaces](https://sonyinteractive.com/en/press-releases/sony-computer-entertainment-inc-introduces-playstation4-ps4/), [storage guide](https://github.com/DionKill/ps4-linux-tutorial/blob/da488ea554c6409c0baf29ed6ab512767d5b4730/docs/installation.md).

**INFERRED:** Ethernet is appropriate for request/response APIs, model provisioning and independent replicas. It does not turn two consoles' RAM into a unified low-latency GPU pool. A native Garlic node and a Linux llama.cpp RPC server are different protocols; no interoperability follows from both using Ethernet. Avoid building a cluster before one console's model/long-context behavior is qualified.

**REPORTED:** Ritiek's actual Baikal Slim setup shows a workable remote-management route: nearby Pi, fixed LAN connection, remote Chiaki launch, then Linux's own Tailscale node. It also illustrates two operational limits: approximately 10-15% exploit attempts froze that unit, and wall power alone did not cold-start it. A paired-controller Bluetooth wake was implemented. None of those rates or power figures should be projected onto launch Fat hardware. [Remote-management account](https://ritiek.github.io/2026/11/14/navigating-linux-on-jailbroken-ps4-remotely/).

**INFERRED:** Before recommending 24/7 operation, measure this console's idle, prefill and decode power; watch sustained temperature, fan and error behavior. Do not substitute a power-supply maximum rating or another chassis's power measurements. A stable server needs a proven recovery route after app crash, exploit freeze, full shutdown and power loss. Rest-mode support in GoldHEN is not proof that Linux or an active inference API can suspend/resume reliably.

## Minimum validation sequence for actual consoles

This is a proposed sequence, not commands run in this research:

1. Record each console's full CUH label, actual firmware, HEN version/entrypoint, installed HDD/SSD and currently working network state. Do not update firmware to match a guide.
2. On one console, install and run the unchanged upstream Garlic package as the reference. Record app build, firmware, model artifact hash, free/allocation memory logs, and a short deterministic prompt result.
3. Establish the chosen native server fork separately. Verify its actual bind address/API, model identity, streaming and error responses; keep the reference console available.
4. Capture full allocation accounting during model load, prompt ingestion and generation. For long context, test at stepped prompt lengths with the same generation budget, distinguish nominal context setting from successful prefill, and record both prompt throughput/latency and decode speed.
5. Test disconnect/reconnect, app relaunch, warm restart and cold start; count successful automatic recoveries and cases requiring physical intervention. Test HDMI unplugged, since “headless server build” alone does not prove display-free boot behavior.
6. Run a sustained workload and record memory growth, temperatures, clock behavior, fan, power and crashes. Do not infer operational reliability from a short demo.
7. Only if Linux is useful for a distinct workload, choose a matching current kernel/initramfs and low-VRAM server payload. Record CPU flags, `MemTotal`, `MemAvailable`, GPU/GTT heaps and kernel config; start with SSH and a tiny architecture-supported CPU model before evaluating Vulkan or NixOS.

## Source pins inspected

- DionKill tutorial: `da488ea554c6409c0baf29ed6ab512767d5b4730`, 2026-11-24, “Big refactorization”.
- ArabPixel Linux loader: `de22b91e58ecbb7151cb622047e2786f9a9b9965`, 2026-11-14, “Add missing 1402 support”.
- ps4boot archived payloads: `6ebcc6c8c482cd2c48b5d70b79f61732a9897da6`.
- fail0verflow kexec: `e79feb87311f79084ee63a354e5646135efc4ac5`.
- Ritiek dotfiles: `c957b2329655b27e27c47270bc0b694148a4d672`.
- Strawberry release metadata read through [GitLab API](https://gitlab.com/api/v4/projects/rmuxnet%2Flinux/releases?per_page=2): `v7.3.4`, released 2026-11-16; `v7.3.3`, released 2026-11-10.

## Follow-up: reclaiming memory by wiping, Linux GPU memory, and a Garlic port

**INFERRED:** Wiping the gaming disk does not unlock the PS4's boot ROM or replace its signed boot chain. Native Garlic remains an Orbis application unless its execution environment is replaced or application memory entitlements are independently changed. For Linux, the practical known chain remains Orbis → exploit/HEN → kexec → Linux. The user's willingness to wipe removes a preservation requirement; it does not itself create permanent cold boot into an arbitrary OS. No disk-wipe action is warranted merely to gain RAM.

**REPORTED:** The current Strawberry maintainer says GPU compute, Vulkan/RADV and OpenGL/radeonsi work, including on tested Aeolia hardware. Known issues include no suspend/hibernate, GPU clock staying at maximum when idle, and an Aeolia Ethernet issue that can keep a CPU core busy. Thus Linux GPU inference deserves a fresh evaluation against current source, and older “Linux GPU cannot work” advice is insufficient. [Kernel README at inspected revision](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079/README.md).

**MEASURED:** Commit `135bf1113eb3058a55e25097d0b733dfdfdaa55a` changes Liverpool/Gladius GPU buffer allocation to apply `AMDGPU_GEM_CREATE_CPU_GTT_USWC` to a specific class of GPU-only VRAM/GTT buffers. The maintainer's title claims a dramatic GTT performance increase; the actual code change is a CPU mapping/cache-type choice, not a new memory chip or a measured inference result. [Commit diff](https://gitlab.com/rmuxnet/linux/-/commit/135bf1113eb3058a55e25097d0b733dfdfdaa55a).

**MEASURED / INFERRED:** Loader options stop at 4096 MiB static VRAM, but GPU-visible memory need not be limited to that carveout: amdgpu also manages GTT-backed system pages. Current amdgpu source derives its GTT budget from the TTM page limit, honors a deprecated explicit `gttsize`, caps an APU's GTT budget at physical system RAM, and can prefer GTT when that exceeds real VRAM. These are accounting ceilings and allocation policies, not proof that a 5.9 GB model plus scratch can be mapped and run at high bandwidth. Static VRAM and GTT consume the same physical GDDR5 pool and cannot be summed as independent capacity. [amdgpu TTM implementation, around lines 2186-2226](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079/drivers/gpu/drm/amd/amdgpu/amdgpu_ttm.c#L2186), [TTM limits](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079/drivers/gpu/drm/ttm/ttm_tt.c#L473).

**MEASURED:** Existing Garlic `pc/gpu.py` is a development client for a separate console-side host, not a Linux GPU backend. It explicitly says the host is outside the repository and invokes Orbis `sceGnmDrawInitDefaultHardwareState350`. A normal Linux compile does not provide those functions. [Upstream development client](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/gpu.py).

**INFERRED:** Porting Garlic's math kernels to Linux is credible because the GPU ISA remains the same, but the port must supply Linux buffer allocation/GPU virtual addresses, command submission, synchronization, cache maintenance and reset/recovery, replacing Orbis APIs. Two possible paths are direct libdrm/amdgpu command submission reusing relevant PM4/shader code, or a higher-level backend with recompiled kernels. Neither follows just from copying the C files; neither was demonstrated here. A source-level prototype should first validate one tiny buffer and one kernel on an isolated actual console before promising an entire model. Keep ROCm/HIP assumptions out of this: modern Strix Halo binaries do not become compatible with GCN1.1 merely because Linux is installed.

**INFERRED:** The meaningful comparison is native Garlic's smaller app allocation with known fast execution versus Linux's potentially larger accessible memory with an unfinished/less-qualified engine path. The exact Linux GPU-resident model budget, safe TTM/GTT tuning, cache bandwidth and current compute correctness are unresolved. The next specialist should inspect current kernel and Mesa rather than reuse a stale fixed 1 GiB/7 GiB split or assume 176 GB/s is delivered to all memory domains.

## Unknowns and proposed defaults

- Tom confirms two first-generation 500 GB PS4s, one Japanese and one European. Exact CUH labels, firmware, existing exploits and physical condition remain unknown. Default: preserve working firmware until the complete chosen boot/application chain is verified.
- Native application memory entitlement and the maximum safe headless allocation remain a separate engine-level question. Default: budget from real allocations and measured peak use; never assume 6.5-7 GiB simply because Linux can expose that much CPU RAM.
- Full unattended native server cold boot is unproved. Default: prove the Slim's exploit, NixOS boot, server startup and recovery sequence, then repeat hardware-specific qualification on the originals.
- Linux GPU inference speed and long-run correctness are unqualified. Default: investigate headless Linux/NixOS GPU execution as a primary route to the full physical-memory target, alongside useful Garlic kernels and source mechanisms.
- The latest firmware path may have implementation support without equivalent app testing. Default: preserve currently exploitable firmware and verify the exact installed version's complete chain.
- Storage throughput, power and thermal condition are unmeasured. Default: use wired Ethernet, existing storage for the first reference run, and collect evidence before buying or modifying hardware.
