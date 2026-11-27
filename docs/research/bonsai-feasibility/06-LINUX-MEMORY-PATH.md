> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 06 - Linux memory path: how the GPU reaches ~7 GB at Garlic-like bandwidth, plus clocks and dispatch

Part 06 of the Bonsai-on-PS4 feasibility study. Written 27 Nov 2026. Nothing here was run on a PS4; "MEASURED" means someone else's console run or a boot log I can link, "SOURCE" means read at a pinned SHA, "INFERRED" is my arithmetic or reasoning, "UNKNOWN" names the measurement that settles it.

Pins used throughout (clones under `/tmp/bonsai-feas/`):

| Short | Repo | SHA |
| --- | --- | --- |
| K | gitlab.com/rmuxnet/linux (Strawberry, branch ps4/7.3.4) | `88f8f4308079fa3b542988816b18f2510ad8ce37` |
| L | github.com/ArabPixel/ps4-linux-loader | `de22b91e58ecbb7151cb622047e2786f9a9b9965` |
| F | github.com/fail0verflow/ps4-kexec | `e79feb87311f79084ee63a354e5646135efc4ac5` |
| P | github.com/meerzulee/linux-psx | `886e35141787c26c2eb5df0558109d3ac35d38ad` |
| N | github.com/jim3692/ps4.nix | `27370f39dc3977187e122c3bda73a529541cd547` |
| G | github.com/Fanom2813/garlic-llm (Garlic fork) | `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` |
| J | github.com/kamdog6414/jupi | `e76750add3f25514e75c0a045f67545fa6af9c35` |

---

## 1. Answer first

1. **Capacity is not the problem; the route is.** The loader gives Linux 8174.039 MiB of ordinary RAM minus the carveout (SOURCE, L `linux_boot.c#L91-L112`). A real Belize Slim boot with a 2048 MiB carveout printed `6273060K` total RAM, which is exactly 6126.0 MiB = 8174.039 - 2048, with 232300K (227 MiB) kernel-reserved (MEASURED, K `docs/flawless-bootlog.txt#L184`). So the loader arithmetic from the earlier reports is confirmed against a console. For any carveout `c`, Linux has about `8174 - c - 227` MiB, and the CPU/GPU split of that is free. The sum available to model + KV + OS is therefore the same ~7.9 GiB whatever `c` is. **What `c` changes is which bus the weights ride.**
2. **There are exactly two GPU-addressable memory kinds, and they differ in one PTE bit.** VRAM (the carveout, reached through the memory controller's FB window, no SYSTEM flag) versus GTT (system pages, PTE `SYSTEM`, plus `SNOOPED` if the backing is CPU-cached). The only PS4-specific change to which GTT pages are non-snooped is Strawberry commit `135bf111` (USWC for a narrow BO class). The route taken by "SYSTEM without SNOOPED" pages on Liverpool is **UNKNOWN** and is the first thing to measure (Gate G2).
3. **The only measured PS4-Linux GPU bandwidth is 127.3-129.8 GB/s read+write copy on a launch CUH-1001A (Aeolia) with buffers in the 1 GiB VRAM carveout** (MEASURED, J `benchmarks/RESULTS-20261107.md#L36`, `#L71`). That is 74% of 176 GB/s and is the right "Garlic-like" yardstick. No clpeak, vkpeak, mixbench or llama-bench result for any PS4 under Linux exists that I could find (searched GitHub code/issues and the web); the nearest is one llama.cpp Vulkan run on a PS4 Pro with Qwen3-0.6B at 75.88 tok/s.
4. **For Bonsai 2.5 27B the key arithmetic**: tensor payload 5705.56 MiB (published file 5716.2 MiB), minus the 265.23 MiB input embedding that need not be read per token = 5.7046 GB read per decode step. Weights-only ceiling = bandwidth / 5.7046 GB: 22.8 tok/s at 129.8 GB/s, 15.8 at 90, 3.5 at 20, 1.75 at 10 (INFERRED). So **the Onion-class figure (about 10 GB/s on the sibling Trinity APU) would make the project pointless; a Garlic-class figure is what makes it usable.** Everything in this part exists to find out which one USWC GTT gives, and to fall back to a bigger VRAM carveout if it does not.
5. **Ordered recommendation (80/20):** (a) run the smaller models first with every buffer in the VRAM carveout so GTT is not in the loop at all (Ternary-Bonsai-2-9B PTQ1_0 is 1905 MiB; carveout 3072 holds it with KV); (b) measure USWC GTT against VRAM with the same kernel (G2); (c) if USWC GTT is within ~15% of VRAM, use design A (small carveout, everything USWC GTT); if not, use design B (carveout 4096) for 9B-class models and a **loader patch to a ~6 GiB carveout** for 27B (design C), because 4096 MiB cannot hold 5.7 GiB of weights.
6. **Clocks are the least known quantity.** On non-Baikal boards (all Aeolia and Belize, i.e. both of your launch nodes) the force-to-maximum routine returns without touching anything, DPM is disabled, and no clock sensor exists in this kernel. The real SCLK is whatever Orbis left. It must be measured from the GPU's own counters (Section 8), not read from sysfs.

---

## 2. Garlic vs Onion vs Onion+: what is actually published

| Claim | Tag | Source |
| --- | --- | --- |
| "Onion Bus and Garlic Bus: CPU and GPU can access both, but at different bandwidths. Onion = fast CPU access, Garlic = fast GPU access." Flexible memory (512 MB pre-allocated by OS) is mapped to Onion; Direct memory is mapped by the allocator to Onion or Garlic. | SOURCE (Sony engineer, GDC 2016, slides on Onion/Garlic and Flexible/Direct) | [GDC 2016 MacDougall PDF](https://media.gdcvault.com/gdc2016/Presentations/MacDougall_Aaron_Building_A_Low.pdf) (I read the text extraction; slides 10-11 and 16 per the earlier report) |
| Orbis lets an app choose the bus per direct-memory allocation: `sceKernelAllocateDirectMemory(..., 3 /* WC Garlic */, ...)` for the model arena; `0 /* WB Onion */` for CPU-cached UI copies. | SOURCE | G `chat/engine.c#L168`, `chat/ui.c#L383` |
| Garlic's authors wrote a test of whether the GPU may read/write Orbis "flexible" (Onion) memory and print a 32 MiB copy bandwidth versus Garlic memory, i.e. they themselves distrusted the Onion route for weights. The result lines are not in the repo. | SOURCE; result UNKNOWN | G `chat/engine.c#L1755-L1803` |
| On Trinity (AMD's pre-PS4 APU with the same Onion/Garlic structure): Garlic "lets the GPU saturate DRAM bandwidth", GPU traffic hit DRAM at "over 24 GB/s of reads and writes"; Onion "tops out at just under 10 GB/s" with about 320 ns extra latency; Garlic bypasses the northbridge coherency logic and cannot snoop CPU caches. | MEASURED (sibling APU, not Liverpool) | [Chips and Cheese, Trinity northbridge](https://old.chipsandcheese.com/?p=36714) |
| PS4 Onion about 10 GB/s, Onion+ about 20 GB/s, Garlic 176 GB/s. | UNKNOWN as a primary figure. These recur in forum threads and leak summaries (Beyond3D, NeoGAF); I could not retrieve a Sony or AMD primary page. Treat as order-of-magnitude only. | search results only |
| Sony's 176 GB/s is the nominal GDDR5 interface (256-bit x 5.5 Gbps; `default_mclk = 137500` in 10 kHz units = 1375 MHz is the driver's own constant). | SOURCE | K `drivers/gpu/drm/amd/amdgpu/cik.c#L2603`; [Sony press release](https://sonyinteractive.com/en/press-releases/2013/playstation4-ps4-launches-november-15-in-north-america-november-29-in-europe-and-latin-america/) |

**INFERRED mapping to Linux.** Orbis "WC Garlic" direct memory is physical DRAM that the GPU addresses without CPU-cache probes. The Linux counterpart is (i) the VRAM carveout, addressed through `MC_VM_FB_LOCATION`/`FB_OFFSET`, a path with no `SYSTEM` PTE bit, and (ii) possibly non-snooped system pages. Orbis "Onion WB" corresponds to snooped system pages. Which of (ii) behaves like Garlic is exactly what G2 decides.

---

## 3. Which Linux mapping takes which route (SOURCE, pinned K)

| BO kind | How the kernel builds it | PTE flags | Expected route | Tag |
| --- | --- | --- | --- | --- |
| VRAM carveout | `AMDGPU_GEM_DOMAIN_VRAM`. `real_vram_size = CONFIG_MEMSIZE`; on APU with `real_vram_size > aper_size`, `aper_base = MC_VM_FB_OFFSET << 22`, `aper_size = real_vram_size`, so the whole carveout is CPU-visible. | VRAM placement, `SNOOPED` only if `bus.caching == ttm_cached` | FB/Garlic-equivalent | `gmc_v7_0.c#L378-L394`, `amdgpu_ttm.c#L1457-L1459` |
| GTT, default | `amdgpu_ttm_tt_create`: caching = `ttm_cached` unless the BO has `CPU_GTT_USWC` | `SYSTEM` + `SNOOPED` | Onion-class (coherent) | `amdgpu_ttm.c#L1212-L1215`, `#L1447-L1455` |
| GTT with `AMDGPU_GEM_CREATE_CPU_GTT_USWC` | `ttm_write_combined` pages (set to WC in the direct map) | `SYSTEM`, **no** `SNOOPED` | UNKNOWN: either Garlic-like or still the slow system path | same lines |
| GTT, `AMDGPU_GEM_CREATE_COHERENT` | cached | `SYSTEM` + `SNOOPED` | Onion-class | `amdgpu_object.c#L684-L695` (excluded from the USWC rule) |
| userptr (`CONFIG_DRM_AMDGPU_USERPTR=y` in the shipped `config`) | page-cache/anon pages, cached | `SYSTEM` + `SNOOPED` | Onion-class; **do not use for weights** | K `config#L3315` |
| KFD/HSA | Source has `CHIP_LIVERPOOL` cases in amdkfd, but `# CONFIG_HSA_AMD is not set` | n/a | not available | K `config#L3332` |

The GFX7 PTE hook only strips `EXECUTABLE` and `PRT`; it does not rewrite `SYSTEM` (K `gmc_v7_0.c#L507-L516`). So the one PTE difference between cached GTT and USWC GTT is the `SNOOPED` bit. **INFERRED consequence:** any bandwidth gap between cached and USWC GTT is attributable to snooping; any gap between USWC GTT and VRAM is attributable to the `SYSTEM` (non-FB) path itself. Gate G2 separates those two.

**Which allocations the PS4 patches mark write-combined.** Exactly one rule, commit `135bf111` ("swap up gtt mapping types to dramatically increase performance", no numbers in the message; [commit](https://gitlab.com/rmuxnet/linux/-/commit/135bf1113eb3058a55e25097d0b733dfdfdaa55a)), now at K `amdgpu_object.c#L684-L695`: on Liverpool/Gladius, user-type BOs (`ttm_bo_type_device`) whose preferred domains are VRAM or VRAM|GTT only, whose allowed set includes GTT, which carry `NO_CPU_ACCESS` and none of `CPU_ACCESS_REQUIRED/COHERENT/EXT_COHERENT`, get `CPU_GTT_USWC`. Consequences for our runtime (INFERRED from the code):
- Kernel BOs (rings, page tables, MQDs, IB pool) are never touched by it.
- A BO that userspace creates directly in `GTT` is **not** auto-USWC. Our runtime must pass `AMDGPU_GEM_CREATE_CPU_GTT_USWC` explicitly.
- A BO created as VRAM-only falls back to GTT (allowed set gets GTT for non-kernel BOs) and then lands USWC, but only if it has `NO_CPU_ACCESS`; the CPU then cannot map it. Weights are written by the CPU, so we want explicit USWC GTT or real VRAM, not fallback.
- `amdgpu_bo_support_uswc` needs `CONFIG_X86_PAT`; the shipped config has it (K `config#L441`; the Belize log shows the PAT table with WC at index 1, `flawless-bootlog.txt#L53`).

Corrections to the earlier reports: `DIRECT-DRM.md`/`VULKAN-AND-DRM.md` say USWC "does not remove SYSTEM". I agree, and add the sharper statement above that `SNOOPED` is the single discriminating bit, with exact line pins.

---

## 4. Static carveout options and ceilings (loaders)

| Loader | VRAM size handling | Tag |
| --- | --- | --- |
| fail0verflow `ps4-kexec` (F) | Fixed: `vram_size = 1024*1024*1024`, base `0x100000000`; E820 high region `0x17f000000` minus VRAM; MTRR UC mask for the VRAM span. No runtime option. | SOURCE F `linux_boot.c#L21-L23`, `#L103-L105`, `#L156` |
| ArabPixel (L) | `vram.txt` in MB. Payload family built for `32 64 128 256 512 1024 2048 2560 3072 4096` (Makefile `SIZES_MB`), compiled with `VRAM_MB_MIN=32`, `VRAM_MB_MAX=4096`. README table lists 32...4096. A `vram.txt` outside min/max is **not clamped; it silently falls back to the payload's default**. `main-aio.c` has a vestigial default `VRAM_MB_MAX 4609`. Default if no file is 1024. | SOURCE L `linux/Makefile#L8-L12`, `#L95-L99`; `linux/main-aio.c#L292-L299`, `#L416-L422`; README `#L50-L66` |
| meerzulee/linux-psx (P) | Uses the same family; its own tooling pins `vram.txt` to exactly 1024 for diagnostics. A written "dynamic RAM/VRAM" proposal exists but is status "proposed research", and states no memory-layout change was made. | SOURCE P `docs/PS4-DYNAMIC-MEMORY.md`, `diagnostics/ps4/fpkg/README.md#L17` |
| Strawberry (K) release v7.3.4 | Release note says "Dynamic VRAM support exists now". I found no corresponding code in K at the 7.3.4 branch head, nor in L. | REPORTED only; mechanism UNKNOWN. Settle by reading the v7.3.4 diff once the author names a commit, or by booting a payload and reading `Detected VRAM` and `MemTotal`. |
| jim3692 `ps4.nix` (N) | Packages the Strawberry patch series into a kernel derivation (`nix build .#linux-ps4`). Not a loader; no carveout logic. Builds a standalone bzImage, "not a `boot.kernelPackages` package". | SOURCE N `README.md` |

**Why 4096 and what the real ceiling is** (SOURCE L `linux_boot.c`):
- The 4096 limit is **policy in the Makefile**, not hardware. The things that actually bound a carveout are:
  1. The E820 "high memory" entry is `0x17f000000` = 6064 MiB starting at `0x100000000`. The carveout is carved from its front, so `c <= 6064` MiB with zero high RAM left (L `linux_boot.c#L111-L112`). Low RAM is 2110 MiB (8174 - 6064).
  2. `MTRR_MASK(3) = (0xffffffffff - size + 1) | 0x800` only expresses a valid MTRR range for **power-of-two** sizes, and the source says so ("Current code assumes it's a power of two", `#L25`, `#L164`). For 2560 MiB the mask evaluates to `0xff60000000`, which matches 4 GiB+[0,512M) and 4 GiB+[2G,2.5G) rather than [0,2.5G) (INFERRED, my bit arithmetic). The 2560 payload has shipped regardless; whether the CPU view of the mis-covered span degrades is **UNKNOWN**, and it matters for CPU writes into VRAM (Section 7).
  3. The packed kexec argument stores VRAM in 16 bits (`KEXEC_VRAM_MASK 0xFFFF`), enough for any value here.
  4. FB registers: `fb_top>>24` is written into a 16-bit field; for 6 GiB the value is `0x107F`, fits (INFERRED from `#L123-L137`). MC address space is 40-bit (`mc_mask 0xffffffffff`, K `gmc_v7_0.c#L1034`); VRAM MC base is `0xF00000000` per the boot log (`flawless-bootlog.txt#L614`).
- **INFERRED:** a loader patch to a ~6 GiB carveout (non-power-of-two) needs two MTRR variable ranges instead of one, the Makefile max and size list changed, and a payload build; nothing else visible in the source blocks it. This has not been tried by anyone I could find.

**The 4096 carveout leaves 8174 - 4096 = 4078 MiB ordinary RAM** (INFERRED; formula confirmed by the 2048 boot above).

---

## 5. GTT on this APU: TTM budget, `gttsize`, GART

All SOURCE at K unless stated.

- TTM page budget defaults to **50% of total RAM** (`ttm_device.c#L88-L100`); `ttm.pages_limit` (pages, `ulong`, mode 0644) overrides it (`ttm_tt.c#L52-L55`, `#L480-L481`). amdgpu sizes the GTT manager from it (`amdgpu_ttm.c#L2189`), caps it at physical RAM on APUs (`#L2203-L2213`), and `amdgpu.gttsize` (MiB) is a deprecated override that warns (`#L2190-L2201`). MEASURED confirmation on the Belize boot: 5894 MiB available, `2951M of GTT memory ready` (`flawless-bootlog.txt#L619`).
- A separate TTM `dma32_pages_limit` (2 GiB max) applies only to DMA32-restricted devices; amdgpu sets a 40-bit DMA mask here (`gmc_v7_0.c#L1039`) so it does not bind (INFERRED).
- `gtt_size` is an **accounting** budget: `amdgpu_gtt_mgr_new` says "Dummy, allocate the node but no space for it yet" (`amdgpu_gtt_mgr.c#L131-L147`). User BOs mapped through GPUVM do not consume the 512 MiB GART window (`gmc_v7_0.c#L404`, GART table lived at `0xF00100000` in VRAM per the log). The 512 MiB GART is **not** a model-size ceiling. GPUVM is 64 GB, 2-level, 10-bit blocks, 9-bit fragments (MEASURED log `#L613`).
- `apu_prefer_gtt` is set when `gtt_size > real_vram_size` (`amdgpu_ttm.c#L2224-L2227`); in this tree it is read only on KFD paths and `AMDGPU_SG_THRESHOLD` applies only to Carrizo/Stoney (`amdgpu_object.c#L1639-L1649`). So neither silently moves Liverpool graphics/compute BOs (INFERRED from grep; correction to nothing earlier, but it removes a suspected hidden placement policy).

**Page-table residency in VRAM** (INFERRED, important for tiny carveouts): kernel BOs cannot fall back to GTT; page tables for a 7 GiB mapping with 4 KiB leaf entries are 7 x 1024 x 256 x 8 B = 14 MiB, plus the 1 MiB GART table and misc. So `c = 32` is borderline, `c = 64` workable, `c >= 128` comfortable. The earlier reports' "32/64 MiB as qualification experiments" stands; this gives the mechanism.

**Boot parameters.** `ttm.pages_limit` is a built-in-module parameter (`CONFIG_DRM_AMDGPU=y` in K `config#L3312`), so `ttm.pages_limit=N` works on the kernel command line; it must be present at amdgpu init because the GTT manager is sized once. The loader reads the **first line** of `bootargs.txt` and uses it **instead of** its default command line (L `main-aio.c#L395-L411`), so the file must repeat the southbridge defaults: Aeolia/Belize `amdgpu.dc=0 console=uart8250,mmio32,0xd0340000 console=tty0`, Baikal `...0xC890E000...`. Strawberry's own boot also passes `radeon.dpm=0 amdgpu.dpm=0` (`flawless-bootlog.txt#L18`); keep those. A NixOS `boot.kernelParams` entry does not reach the kernel in the external-kernel arrangement (earlier report; consistent with N's bzImage-only output).

Page counts (4 KiB pages, `GiB x 262144`): 3.25 GiB = 851968; 3.5 GiB = 917504; 6.5 GiB = 1703936; 7 GiB = 1835008; 7.25 GiB = 1900544.

---

## 6. The three placement designs (exact settings)

Memory budgets use the measured 227 MiB kernel reserve (Belize, 2048 boot; it scales with `struct page` count so it is about right for other `c`) and the 27B envelope from the earlier reports: weights 5705.56 MiB, FP16 KV at 16K 1024 MiB, FP32 recurrent 144 MiB, conv 5.6 MiB, scratch assumed 300 MiB, OS userland assumed 400 MiB (INFERRED budget figures; scratch and userland are assumptions to be measured).

| Design | `vram.txt` | `ttm.pages_limit` | Weights live in | KV, state, scratch in | Ordinary RAM left after kernel | GPU-side need from GTT | Margin |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| A: all USWC GTT | 128 | 1900544 (7.25 GiB) | USWC GTT | USWC GTT (state written by GPU: see G2d) | 8174-128-227 = 7819 MiB | 5705.6+1024+150+300 = 7180 | ~240 MiB after 400 MiB OS... (7819-7180-400) |
| B: carveout 4096 | 4096 | 851968 (3.25 GiB) | ~4000 MiB of weights in VRAM, 1706 MiB in USWC GTT | KV 1024 + state 150 + scratch 300 in GTT (3180 MiB total) | 8174-4096-227 = 3851 MiB | 3180 | ~270 MiB after OS |
| C: patched carveout ~6016 | 6016 | 524288 (2 GiB) | all weights in VRAM (5705.6 + ~40 MiB tables) | KV, state, scratch in GTT (~1480 MiB) | 8174-6016-227 = 1931 MiB | ~1480 | ~50 MiB after OS (too tight for 16K KV; shrink OS, or put KV in VRAM and run c = 6400) |

(INFERRED arithmetic; the margins are small by nature, 6879 MiB minimum live payload is stated in LINUX-GPU.md.) The design choice reduces to: **all of A/B/C have about the same slack; they differ only in the fraction of weight bytes that ride the VRAM bus.** C is only worth building if G2 says USWC GTT is materially slower than VRAM. For 9B-class models (Section 9) B and a 3072 carveout are comfortable and need no loader patch.

Userspace flags for A and for the GTT part of B (INFERRED from Section 3): `amdgpu_bo_alloc` with `preferred_heap = AMDGPU_GEM_DOMAIN_GTT`, `flags = AMDGPU_GEM_CREATE_CPU_GTT_USWC` (not `NO_CPU_ACCESS`, so the CPU can write it), map into a GPUVM range with `AMDGPU_VM_PAGE_READABLE|WRITEABLE` (no snoop bit exists at the userspace ABI level: it follows the BO caching). For the VRAM part: `AMDGPU_GEM_DOMAIN_VRAM`, `AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED` if the CPU will fill it through the aperture. Keep each BO below 1 GiB (earlier report's reasoning on per-allocation limits stands; the largest Bonsai tensor is 265 MiB).

---

## 7. Loading about 5.5 GB without a transient second copy

Facts (SOURCE unless noted):
- Page cache is reclaimable; a buffered `read()` leaves clean cache that does not count against the model budget, but it competes for RAM during the load. `posix_fadvise(POSIX_FADV_DONTNEED)` per chunk after each copy bounds it (INFERRED standard behaviour).
- **O_DIRECT into a GEM `mmap` will not work**: the mapping is a `VM_PFNMAP/IO` style mapping, so `get_user_pages` for direct I/O fails (INFERRED kernel behaviour; verify in G3). Buffered `read()` into a USWC mapping works (CPU does a `copy_to_user` into WC memory; sequential stores combine).
- AHCI on Aeolia/Belize is restricted to 31-bit DMA (`ahci.c#L2056-L2063`; MEASURED log line `ahci 0000:00:14.2: DMA bits = 31`, `flawless-bootlog.txt#L678`) and `CONFIG_SWIOTLB=y` with `SWIOTLB_DYNAMIC` off (K `config#L5108-L5109`). Any SATA I/O to pages above 2 GiB is bounced through the swiotlb pool (INFERRED). The default pool is small; consider `swiotlb=` only if G3 shows bounce exhaustion. This is a kernel-side copy, not a resident second copy.
- Storage speed is a separate limit: MEASURED 67.9 MB/s sequential read through the Aeolia USB-SATA bridge on a CUH-1001A (J `benchmarks/RESULTS-20261107.md` storage section; and in P `docs/PS4-STORAGE-COMPARISON.md` the numbers 69 MB/s HDD at 1.5 Gb/s link and 500 MB/s for a USB 3 SSD). A 5.7 GB load streams at storage speed; a USB SSD is the practical source.
- Mesa/Prism's own loader already avoids a full second copy (bounded staging, earlier report); the Garlic-style runtime must do the same by design.

Recommended path (INFERRED): create the VRAM BO and the USWC GTT BOs up front; `read()` the GGUF in 64-256 MiB chunks directly into the CPU mapping of the target BO (aperture for VRAM, USWC mapping for GTT); `fadvise(DONTNEED)`; after the last chunk issue `sfence` and a submission whose first packet is an HDP/cache flush so the GPU sees the writes (see G3). Alternative for VRAM when the CPU aperture write is slow: write to a 256 MiB USWC staging BO and copy to VRAM with a trivial compute kernel (the SDMA ring has a documented broken `WRITE` opcode on Liverpool, `cik_sdma.c#L632`, so do not plan on SDMA copies without testing). **UNKNOWN:** CPU write bandwidth into the VRAM aperture. The loader marks the whole carveout UC via MTRR while the driver maps it with PAT WC, and the effective type of PAT-WC over MTRR-UC is not something I will assert. G3 measures it.

---

## 8. Clocks, power management and how to measure the real clock

### What the source says (SOURCE, K)

- `liverpool_clk_force_max` is called once, from `cik_common_hw_init` for Liverpool and Gladius (`cik.c#L2618-L2622`), **not on resume** (`#L2634`). Its first statement is `if (!ps4_is_baikal()) return 0;` (`liverpool_clk.c#L331`). So on **Aeolia and Belize boards it does nothing**. On a Baikal Slim (CHIP_LIVERPOOL) it calls `liverpool_sclk_set_top` which reads the fused SCLK levels (`12800 / divider` MHz, so divider 16 = 800 MHz), raises VID first if needed, then writes the divider through the SAMU proxy (`#L216-L296`). On Gladius (Pro, Baikal) it drives an SPLL sequence for 911 MHz (`gladius_spll_911`, `#L68-L107`).
- The default clock constants are `default_sclk = 80000` (800 MHz) and `default_mclk = 137500` (1375 MHz) for Liverpool; `91100`/`170000` for Gladius (`cik.c#L2601-L2608`). These are labels, not readbacks.
- The Liverpool IP-block list has the power-play block **commented out** (`//amdgpu_device_ip_block_add(adev, &pp_smu_ip_block);`, `cik.c#L2763`), and the Strawberry command line sets `amdgpu.dpm=0`. Consequence (INFERRED): no `pp_dpm_sclk`, no `gpu_busy_percent`, no SCLK/MCLK sensor. MEASURED corroboration: the JUPI author states "no pp_dpm_sclk, no gpu_busy_percent in this kernel/driver build" (J `benchmarks/RESULTS-20261107.md#L21`).
- Strawberry's README says "the gpu clock stays at its top speed, it does not clock down when idle" (K `README.md#L28`). It is a statement for the supported hardware and is not a per-model measurement; for non-Baikal boards the explanation is simply that nothing ever lowers it after Orbis hands over, which means **the clock is whatever the system software left at the moment of kexec** (INFERRED; UNKNOWN value).
- A memory P-state control exists as a write-only sysfs file `liverpool_smu_mempstate` with message table `{0x58, 0x57, 0x59}` (`liverpool_smu.c#L32-L36`, `#L227-L248`). Its meaning (which state is the full GDDR5 clock) is not documented. The file header warns that a raw SMC_IND access to the mailbox "powers a Baikal Pro off" (`liverpool_smu.c#L1-L8`; `#L141-L153`); the supported path goes through the SAMU proxy. **Do not touch this file on a permanent node. If it is ever tried, do it on the borrowed Slim first.** Whether the mailbox works the same way on Aeolia is UNKNOWN.

### The three southbridges

| Board | Consoles | `ps4_is_baikal()` | Clock routine | Consequence |
| --- | --- | --- | --- | --- |
| Aeolia | CUH-1000/1100/1200 (your two permanent nodes) | false | none | clock = inherited state |
| Belize | Slim, early | false | none | same; the Belize boot log shows the identification line `ps4-hwinfo: GPU: Liverpool [1002:9923] southbridge: Belize B0` (`flawless-bootlog.txt#L399`) |
| Baikal | later Slim, Pro | true | top-divider set for Liverpool; SPLL 911 for Gladius | "force max" only here |

PCI ID is **not** the southbridge: the Belize Slim above reports `9923`, the same ID the code uses for its `slim` flag (`liverpool_clk.c` `slim = adev->pdev->device == 0x9923`). Identify boards from the `ps4-hwinfo` line, not from the ID.

### Measuring the real clock under load (Gate G4)

No sensor exists, so measure with the GPU's own counters, reusing machinery Garlic already has: Garlic timestamps dispatches with `EV_BOTTOM_OF_PIPE_TS` and divides by 100 MHz (G `chat/engine.c#L1052`, `#L1089`; `chat/engine_maple.inc#L46`). On Linux the same release-mem/EOP packet is available, and `AMDGPU_INFO_TIMESTAMP` returns a GPU counter (`amdgpu_kms.c#L782`). Design:

1. **Reference tick calibration.** Submit a dispatch that spins on a known amount of scalar work, bracketed by EOP timestamps, while the CPU brackets it with `CLOCK_MONOTONIC`. Assert the tick rate is 100 MHz by repeating at several durations (a different ratio would corrupt every later conclusion; the JUPI report's FP32 figure of 2.86 TFLOPS exceeds the hardware's 1152 lanes x 2 x 0.8 GHz = 1.843 TFLOPS by 55%, and an "apparent 7 TFLOPS" variant is 3.8x over peak, which strongly suggests a timing or compiler artefact, so **do not use JUPI's Vulkan FP32 numbers or their "1.24 GHz inference" as clock evidence**).
2. **Core clock.** A VALU kernel with one wavefront per SIMD performing a long dependent chain of `v_add_f32`; on GCN a dependent VALU op issues once per 4 cycles per wave. Elapsed reference time T gives `SCLK = ops x 4 / T`. Run at ~1 s, repeated, and again after a sustained load so thermal behaviour shows. Cross-check by reading `s_memtime` (the shader clock counter) at start and end inside the kernel against the reference timestamp delta (INFERRED: on gfx7 `s_memtime` counts shader clock; confirm that the ratio agrees with the VALU-chain estimate, else distrust one).
3. **Memory clock.** Not directly readable. Use the VRAM read-sum kernel (G2); a clock near the 1375 MHz nominal gives 176 GB/s peak and the measured 127-130 GB/s copy on the CUH-1001A; a result far below with healthy access patterns points at a lower memory P-state.
4. **Pass criteria:** SCLK within 3% of 800 MHz on both Aeolia nodes (or a documented value if Orbis leaves a different state), identical at start and after sustained dispatch, and the 100 MHz reference confirmed.

---

## 9. Per-model memory facts for the staged roster

All from HF metadata (read through the HF tree API and raw `config.json`, no weights downloaded). Sizes in MiB.

| Model | Published file(s) | Size | Architecture facts | Live payload at 16K (INFERRED) | Fits one carveout? |
| --- | --- | ---: | --- | ---: | --- |
| Ternary-Bonsai-2-9B PTQ1_0 (primary) | [`PTQ1_0`](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf) | 1905.0 | base Qwen3.5-9B (same shapes as Garlic's 9B, see next row) | 1905 + KV 512 + state ~48 = ~2466 | **yes with c = 3072**; no GTT needed |
| Qwen3.5-9B config (Garlic's base) vs Ornith-1.5-9B config | [`Qwen/Qwen3.5-9B`](https://huggingface.co/Qwen/Qwen3.5-9B) / [`ornith-ai/Ornith-1.5-9B`](https://huggingface.co/ornith-ai/Ornith-1.5-9B) | n/a | **identical fields** for both: 32 layers, hidden 4096, FFN 12288, 8 full-attention layers (interval 4), 4 KV heads x 256, 16 key / 32 value linear heads x 128/128, vocab 248320 | KV per token = 8 layers x 2 x 4 x 256 x 2 B = 32 KiB (16K = 512 MiB); DeltaNet FP32 state = 24 layers x 32 x 128 x 128 x 4 B = 48 MiB | n/a |
| Garlic Qwen3.5-9B (mixed Q3/Q4) | Orbis app | core 4119.449 | earlier report | 4119 core | **no with c = 4096** (spills ~25+ MiB plus margin); needs design B or c > 4096 |
| Ornith-1.5-9B Q4_K_M | [`Ornith-1.5-9B-GGUF`](https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF) | 5512.3 | Qwen3_5 family | 5512 + 512 + 48 = ~6073 | design B or C only |
| Ornith-1.5-35B-A3B | [`35B-A3B-GGUF`](https://huggingface.co/ornith-ai/Ornith-1.5-35B-A3B-GGUF) smallest published = Q4_K_M | 20707.6 | MoE | weights alone 2.6x the machine | **does not fit; excluded**, no further analysis |
| Bonsai 2.5 27B PTQ1_0 | [`27B-GGUF`](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) | 5716.2 (payload 5705.56) | 64 layers, qwen35 | 6879 (earlier report) | design A/B/C per G2 |

The Ornith-1.5-9B base is **MEASURED (config comparison) to equal Qwen3.5-9B's shapes**; this supports "plugin repeatability on the same graph". The quant is Q4_K_M (Unsloth would be preferred under the owner's rule; Ornith's own official Q4_K_M is what exists at that repo, so flag that choice to the owner if Unsloth GGUFs for this model are wanted).

Decode ceilings by bandwidth (weights only, INFERRED = bandwidth / bytes per step; excludes embedding where it is skippable, KV and state traffic, unpacking):

| Model | bytes/step | 10 GB/s (Onion-class) | 20 | 90 (Garlic 21 tok/s class) | 129.8 (VRAM copy measured) | 176 (nominal) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bonsai-2-9B PTQ1_0 | 1.997 GB | 5.0 | 10.0 | 45 | 65 | 88 |
| Ornith-1.5-9B Q4_K_M | 5.780 GB | 1.7 | 3.5 | 15.6 | 22.5 | 30.4 |
| Bonsai 2.5 27B PTQ1_0 | 5.705 GB | 1.75 | 3.5 | 15.8 | 22.8 | 30.9 |
| Bonsai 27B + 16K KV + state (7.08 GB, earlier report) | 7.08 GB | 1.4 | 2.8 | 12.7 | 18.3 | 24.9 |

Cross-check on the "90" column: Garlic's reported 21 tok/s without MTP against its 4119.449 MiB core = 4.32 GB gives 90.7 GB/s if every core byte is read once per token (INFERRED lower-level plausibility check on a reported number, not a measurement). It sits between the Linux VRAM copy result (129.8) and nothing else, which is what a Garlic-memory kernel should do.

The key staging consequence: **Bonsai-2-9B at 2466 MiB fits a 3072 MiB carveout with no GTT buffers for weights, KV or state**, so its first run measures the Garlic-class route, the codec and clocks only, with the TTM/USWC unknowns removed.

---

## 10. Dispatch, compute queues, ring timeouts

- Compute rings: `num_mec = 2` for Liverpool/Gladius, 4 pipes per MEC, 8 queues per pipe (K `gfx_v7_0.c#L5681-L5694`); queue allocation loops across all of them (`#L5746-L5760`); the Belize boot reports `SE 2, SH per SE 1, CU per SH 9` (MEASURED log `#L632`). Firmware names `amdgpu/liverpool_{pfp,me,ce,rlc,mec,mec2}.bin` are required (`gfx_v7_0.c#L288-L293`); K's `extra_firmware/` ships them. `AMDGPU_HW_IP_COMPUTE` submission through the normal CS ioctl is therefore supported by the tree; this is what a Garlic-style dispatcher would use, with its own PM4 packets in an IB. Orbis GNM default state cannot be replayed (earlier report).
- **Job timeouts.** Default for every ring is **2000 ms** (`amdgpu_device.c#L3595-L3597`; the module-parameter help says the same, `amdgpu_drv.c#L359-L371`). `lockup_timeout` is mode 0444, so boot-time only. Format `[GFX,Compute,SDMA,Video]`; 0 keeps the default; negative means infinite and taints the kernel. A single IB that holds one 27B decode step (64 layers of dispatches) is far below 2 s if the bandwidth gate passes; prefill chunks are the risk, so the first rule is to **bound each submission by chunk size**, not to raise the timeout. If a longer compute window is needed use `amdgpu.lockup_timeout=2000,20000,2000,2000` (compute only), keeping the GFX ring short so a runaway still resets. Hitting the timeout triggers GPU reset, which Strawberry 7.3.3 notes as working "on LVP systems" (REPORTED, release notes). The carveout is DRAM and survives a reset; mappings must be rebuilt (INFERRED).
- **CU count.** The Belize boot log says `active_cu_number 16` (MEASURED, `flawless-bootlog.txt#L632`), computed from `CC_GC_SHADER_ARRAY_CONFIG | GC_USER_SHADER_ARRAY_CONFIG` (`gfx_v7_0.c#L4969-L4980`, `#L6448-L6495`). Earlier reports and the JUPI as-built both assume 18 ("18 active CUs, observed", J `docs/AS-BUILT.md`, on a CUH-1001A running a 6.15 kernel). The two numbers are for different boards and kernels and disagree. This is a correction request for any text claiming 18 on every unit: read the line on each of the two permanent nodes in Gate G0. It matters for prefill (compute-bound) and for Garlic's tuned wave counts, not for bandwidth-bound decode.
- Garlic's kernels avoid `ds_read_b128`/`ds_write_b128` because they return wrong LDS data on this GPU (J `benchmarks/2026-11-19-full-offload/README.md`, crediting G `pc/gpu.py` lines 181-183). That is a compiler flag the Linux backend must carry over; it also explains why RADV's batched matmul is wrong on PS4 until patched.

---

## 11. Collected measurements (every PS4-Linux GPU number found)

| Number | Platform | What | Tag | Source |
| --- | --- | --- | --- | --- |
| 127.3 / 127.9 GB/s copy (r+w), 896.2 / 881.0 GFLOPS FP32, 111.2 / 111.9 FP64 | CUH-1001A (Aeolia), Linux 6.15.4, Clover OpenCL, 1 GiB carveout | `gpubench.c`: 256 MiB src + 256 MiB dst, CPU wall time, best of 5; counted as 2xN bytes | MEASURED (third party); buffers in VRAM carveout is INFERRED (default OpenCL device memory) | J `benchmarks/RESULTS-20261107.md#L65-L72`; J `benchmarks/gpubench.c#L33-L34` |
| 129.8 GB/s copy, FP64 113.4 GFLOPS | same unit, RADV Mesa 21.3.2 | `vkprobe2`: `DEVICE_LOCAL` buffers (`vkprobe2.c#L227`) | MEASURED; DEVICE_LOCAL = VRAM carveout INFERRED | J `RESULTS-20261107.md#L29-L36` |
| FP32 2,805-2,861 GFLOPS (and 7,050 "anomaly") | same | RADV FP32 chain | MEASURED but **invalid as a clock or throughput claim**: exceeds 1.843 TFLOPS peak; the author flags the 7 TF case as unexplained | J `#L38-L55` |
| Clocks not exposed | same | no `pp_dpm_sclk`, no `gpu_busy_percent` | MEASURED | J `#L21` |
| 75.88 tok/s tg, 94.9 pp (median), 54.2 at 2048 ctx; CPU reference 19.34 | PS4 Pro "JUPI 2", llama.cpp Vulkan commit `3b4d6ab`, Qwen3-0.6B Q4_K_M, `-ngl 99 -ub 1 -b 2` | all layers + KV on GPU; VRAM 759 of 1024 MiB, GTT 112 MiB | MEASURED. Weight-read-equivalent = 0.5226 GB x 75.9 = 39.7 GB/s, so it is overhead-bound, not a bandwidth figure (INFERRED) | J `benchmarks/2026-11-19-full-offload/README.md` |
| VRAM 2048M, GTT 2951M, 16 active CUs, `DMA bits = 31`, Passthrough IOMMU | Belize B0 Slim, Strawberry boot | boot log | MEASURED | K `docs/flawless-bootlog.txt` |
| 67.9 MB/s seq read via USB-SATA bridge; 15.4 MB/s write | CUH-1001A internal HDD | fio direct | MEASURED | J `RESULTS-20261107.md` storage section |
| about 5 GB of 6.9 GB held by kernel via ~100,000 dying cgroups (serial-getty restart loop on `console=ttyS0`) | JUPI and JUPI 2 | `/proc/meminfo`, `cgroup.stat` | MEASURED. **Capacity hazard for any long-lived node: do not run a restarting getty on the UART console.** | J `benchmarks/2026-11-19-full-offload/memory/DEAD-CGROUPS.md` |
| Garlic 31-39 tok/s MTP, up to 43 on code, 22 in voice mode; Pro 45, native Pro mode 60 | Orbis | Qwen3.5-9B chat | REPORTED | G `README.md` |
| clpeak, vkpeak, mixbench, llama-bench | any PS4 under Linux | - | **none found** | gh code/issue search and web search returned nothing; the owner-named kamdog6414 repo is `jupi`, above |

Corrections to prior work from these: the "GPU compute works on Aeolia" statements are now backed by a launch CUH-1001A data point, but under an older Psxitarch/6.15 kernel and Mesa 21.3.2, not Strawberry 7.3.4. The earlier "nominal 176 GB/s is not an achieved number" is still right; 74% (127-130) is now the best on-console measurement and applies to VRAM-resident buffers only.

---

## 12. First experiments, ordered, with pass criteria

Each gate must pass or be explicitly resolved before the next. Run them on the borrowed Slim first for Gates G0-G3 where noted, then repeat G0 and G4 on each Aeolia node. Runtime-sensitive tests on the NAS side go through `runtime-test`; the PS4 is a separate target.

**G0. Identity and baseline capture** (no performance claim).
Capture `ps4-hwinfo` line, `Detected VRAM`, `of GTT`, `active_cu_number`, `MTRR map`, PAT line, `iommu: Default domain type`, `ahci DMA bits`, `/proc/cmdline`, `/proc/meminfo`, `mem_info_vram_total`, `mem_info_gtt_total`, `/sys/kernel/debug/dri/*/amdgpu_gtt_mm` if debugfs exists.
Pass: every field recorded for the Slim and both Aeolia nodes; `MemTotal` equals `8174 - c - reserve` within the reserve spread; CU count recorded per unit.

**G1. Capacity.** Boot with `vram.txt = 128` and `ttm.pages_limit=1900544`, then with `vram.txt = 4096` and `ttm.pages_limit=851968`.
Pass: `mem_info_gtt_total` equals pages x 4096; allocate GTT BOs cumulatively to the limit (USWC, 256 MiB each), CPU-write a counter pattern into every page, GPU-checksum all of it; VRAM: allocate `c - 96` MiB in BOs and checksum; no OOM, no reset, `MemAvailable` never below 300 MiB at the high-water mark. Also run `vram.txt = 64` once to test the page-table residency estimate (Section 5); expected pass at 64, expected ambiguous at 32.

**G2. Bandwidth per mapping route** (the decisive gate). Identical kernels over identical working sets, only the BO type changes: (a) VRAM, (b) GTT cached, (c) GTT USWC, (d) GTT cached + `COHERENT`, (e) userptr over anonymous memory. Working set at least 1 GiB (far above any cache), 8 repeats, report best and median. Kernels: pure read-sum with dword and 16-byte vector loads (the primary number), copy within the same type (count r+w correctly), and the real packed-GEMV of the target model's largest projection (the practical number). Use the 100 MHz EOP stamps, not wall time.
Pass criteria (each stated against the decode arithmetic above):
- G2a baseline: VRAM read-sum at least 100 GB/s on the borrowed Slim and each Aeolia node; copy at least 120 GB/s (reproduces the 127-130 measured on the CUH-1001A).
- G2c decision: if USWC GTT read-sum is at least 85% of VRAM, adopt **design A**. If it is between 50% and 85%, adopt **design B** and quantify the blended time per token as `V/BW_vram + G/BW_gtt`. If below 50%, adopt **design C** (patched loader) for 27B and keep 9B-class models in the carveout.
- G2b/G2d/G2e: record, expected to be Onion-class (about 10-20 GB/s); a result near VRAM would overturn Section 2 and is a significant finding.
- G2f: GPU-written, CPU-read coherence for each type (below).
Mechanism if G2c is slow and G2b is also slow: the `SYSTEM` PTE route is the limit, not snooping; fix = more carveout (design C), not a PTE patch, because the `SYSTEM` bit cannot be cleared for system pages. If G2c is slow but G2b is much slower: snooping is the delta, USWC is the right flag and the residual gap is the `SYSTEM` path.

**G2f. Coherence.** CPU writes pattern into a USWC BO (with `sfence`), submit with the HDP/cache flush packet first, GPU reads and writes the XOR into a second BO, fence, CPU reads back. Repeat with 1000 randomised changed-pattern iterations on cached GTT, USWC GTT, VRAM-via-aperture. Pass: zero mismatches; document the minimal flush sequence that achieves it, and CPU read bandwidth from USWC (expected very low; only logits and counters are read by the CPU).

**G3. Loader path.** On the target storage (USB SSD first, internal HDD second): `read()` in 64-256 MiB chunks into the destination BO mappings with `fadvise`; record peak `MemAvailable` drop, swiotlb usage, and CPU write bandwidth into (i) the VRAM aperture and (ii) USWC GTT. Repeat with a 256 MiB USWC staging BO plus a compute-kernel copy into VRAM.
Pass: peak resident overhead outside the destination BOs below 400 MiB; model BO checksums equal the file checksums; the aperture write rate is recorded for both power-of-two (4096) and non-power-of-two (2560) carveouts, resolving the MTRR/PAT question in Section 4. If aperture writes are UC-slow, use the staging path.

**G4. Clocks** (Section 8). Pass: reference tick confirmed at 100 MHz; SCLK measured on both Aeolia nodes and the Slim; same value after sustained dispatch; value recorded as the clock for every later throughput table. Fail action: if SCLK is lower than 800 MHz on the Aeolia nodes, the SAMU-proxy divider routine for Liverpool (`liverpool_sclk_set_top`) is the candidate donor, but its Aeolia behaviour is untested and raw SMC access is dangerous (Section 8); do that only on the Slim and only after a written rollback.

**G5. Dispatch at length.** Submit a no-op loop IB sized to 0.5x, 1x, 1.5x the job timeout on the compute ring with the default `lockup_timeout`, then with `2000,20000,2000,2000`. Pass: the first reproduces the reset cleanly and recovers (carveout contents intact, mappings rebuilt); the second completes. Then one real layer of the target model repeated N times to a full-token IB size.

**G6. Soak.** Only after G1-G5: one-sequence decode at 16K FP16 KV for a stated number of consecutive tokens with a stated duty cycle, recording temperature, SCLK (G4 method), reset count, `MemAvailable`, dying-cgroup count, and `dmesg` clean. Pass: zero resets, SCLK stable, no memory growth beyond the allocated budget.

---

## Boundary: take / adapt / leave

| Donor | Take | Adapt | Leave |
| --- | --- | --- | --- |
| **ArabPixel/ps4-linux-loader (L)** | The `vram.txt` mechanism and the payload family; E820 construction; the first-line `bootargs.txt` override; per-southbridge default command lines. | Raise `VRAM_MB_MAX`/size list; replace the single power-of-two MTRR with two ranges for non-power-of-two sizes; build a ~6 GiB payload for design C. | The vestigial 4609 default; the silent fallback to default on out-of-range values (make it fail loudly); anything gaming-oriented. |
| **fail0verflow/ps4-kexec (F)** | Historical reference for the E820 map and FB register programming (`MC_VM_FB_LOCATION`, `HDP_NONSURFACE_BASE`, `CONFIG_MEMSIZE`). | Nothing: it is fixed 1 GiB and superseded by L. | Use as a loader. |
| **rmuxnet/linux, "Strawberry" (K)** | Kernel (GFX7 Liverpool bring-up, MEC/compute, USERPTR, `CPU_GTT_USWC` rule, GDDR5 detection, GPU reset), boot-log evidence, firmware set, `config`. | Expose a clock/occupancy readback for Aeolia and Belize (read-only, SAMU-proxy); add the `lockup_timeout`/`ttm.pages_limit` defaults for the appliance profile; optionally add a VRAM-or-fail BO flag for weights. | The Baikal-only force-max routine on Aeolia (it exits early and its raw SMC paths are hazardous); `liverpool_smu_mempstate` on permanent nodes; display/bridge/video/audio drivers; the DRM display stack. |
| **meerzulee/linux-psx and omarchy-psx (P)** | Hardware experiment records, storage measurements, the dynamic-memory problem statement and its limits (USERPTR/HSA disabled there), the Mesa metadata-fill patch idea as a precedent for bounded compiler fixes. | The staged "smaller carveout as one boot variable" procedure, with the 64/128 MiB page-table finding from Section 5. | Desktop distribution packaging; Baikal-hybrid experiments; UVD token work. |
| **jim3692/ps4.nix (N)** | The Nix derivation that applies the Strawberry series to `nixpkgs` kernel source and emits `bzImage`/`config`/`System.map`; the 7.3.4 compatibility-patch mechanism. | Add the appliance `config` deltas (no display, no audio/wifi) as an override; pin the patch manifest SHA we test. | Treating it as a NixOS kernel package or as a loader; trusting a build as a boot test ("A successful build does not verify booting on PS4 hardware"). |
| **Garlic LLM (G)** | The Orbis memory-type facts (WC Garlic vs WB Onion), 100 MHz EOP-timestamp profiling, per-stage bandwidth probe, the `ds_*_b128` workaround, the flex/Onion read test as a template for G2(b). | Re-host its allocation and dispatch layer on libdrm_amdgpu (BO type chosen per Section 6); port the profiling to Linux EOP packets. | Orbis `sceKernel*` calls; the 4608 MiB arena cap (a policy of the Orbis app, not a Linux limit); UI/Python/TTS/ASR. |
| **kamdog6414/jupi (J)** | Its measured copy bandwidth and its method (hash-gated source, CPU-timed and GPU-timed benches), the dead-cgroup finding, the `-ub 1` LDS lesson credited to Garlic. | Re-run its `gpubench`/`vkprobe` copy test unchanged on the Slim as a regression baseline before trusting any new kernel. | Its FP32 TFLOPS and "inferred clock" claims; its unverified CPU-GEMM hypotheses. |

---

## What this means for sequence

Dependencies and gates only.

1. **G0 (identity, CU count, board type) precedes everything**, because the clock routine, the CU count and the PCI-ID-to-board mapping differ between Aeolia, Belize and Baikal, and the Slim cannot stand in for the Aeolia nodes without it.
2. **The stage-1 model must not depend on GTT.** Ternary-Bonsai-2-9B PTQ1_0 (1905 MiB; with KV and state 2466 MiB) in a 3072 MiB carveout can be run before G2c is known. That puts the codec, graph and clock questions ahead of the USWC question, and removes TTM from the critical path of the first usable system.
3. **G1 (capacity) precedes G2 (bandwidth)**: bandwidth on GTT is meaningless until a multi-GiB USWC allocation is shown to exist, be page-resident, and survive a checksum.
4. **G2 precedes any loader work for design C and any commitment to design A.** The choice between A, B and C is a function of the G2c ratio and nothing else; building a 6 GiB payload before G2c is wasted effort.
5. **G2 precedes G3's final loader design**, because the loader's destination (aperture vs staging copy, VRAM vs USWC) depends on which memory holds which tensors; G3's aperture-write measurement also needs the 4096 (power-of-two) vs 2560 (non-power-of-two) comparison from G1's boots.
6. **G4 (clock) precedes every tokens-per-second comparison**, including "Garlic's Qwen 3.5 9B on Linux changes only the platform", because a clock difference between Orbis and Linux would otherwise be mistaken for a platform or codec effect.
7. **G5 (timeouts/reset) precedes any prefill chunk sizing and the soak.** The submission size policy (chunking vs timeout raise) is set by what a timeout-triggered reset does to the carveout and the mappings.
8. **Ornith-1.5-9B Q4_K_M (5512 MiB) needs design B (or C)**, so it follows G2c; it must not be scheduled before the bandwidth gate. The 35B-A3B model is excluded on capacity alone.
9. **Bonsai 2.5 27B follows G1 to G5 and the resolution of design A/B/C**; it additionally needs the loader patch only if G2c lands below 50%.
10. Any use of `liverpool_smu_mempstate` or a clock-setting routine on the Aeolia nodes follows a successful, reversible trial on the borrowed Slim; they are not part of the default path.

## Unknowns and what settles each

| Unknown | Mechanism | Measurement | Proposed fix if bad |
| --- | --- | --- | --- |
| USWC GTT bandwidth vs VRAM | `SYSTEM` PTE path vs FB path | G2c vs G2a | design B/C (bigger carveout) |
| Cached GTT (Onion-class) really slow on Liverpool | `SNOOPED` route | G2b | none needed; confirm and never use for weights |
| CPU write speed into VRAM aperture; effect of non-power-of-two MTRR | PAT WC over MTRR UC; mis-covered range | G3 aperture write | stage through USWC BO and copy by compute kernel; two-range MTRR in the loader |
| Actual SCLK on Aeolia and Belize | nothing sets it after Orbis | G4 | SAMU-proxy divider write, Slim first |
| Memory P-state at kexec | unknown mailbox state | G2a vs 176 GB/s nominal | investigate `mempstate` on the Slim only |
| 16 vs 18 CUs | register read vs fuse, per-unit | G0 `active_cu_number` | account in prefill plans; no effect on decode bound |
| Whether "Dynamic VRAM" in 7.3.4 changes the carveout rules | release note only | read the v7.3.4 diff or boot and read `Detected VRAM` | none until named |
| Primary PS4 Onion/Onion+ numbers | forum/leak only | G2b on the console | none; the measurement replaces the citation |
| Whether a reset preserves mappings and the carveout contents | untested on Aeolia | G5 | rebuild mappings after reset in the runtime |
