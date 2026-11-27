> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](../README.md).

# 10 - Capacity, platform and operating envelope (consolidation of lanes 02, 04, 06, 07, with 01, 03, 05)

27 November 2026. Consolidator report for the Bonsai-on-PS4 feasibility study. Inputs: lane reports 01-07 in this folder, prior docs `MEMORY.md`, `LIMITS-EVIDENCE.md`, `PLATFORM.md`, `LINUX-GPU.md`, `THEORETICAL-LIMITS.md`, `PARALLEL-LINUX.md`, plus my own targeted source checks in the clones under `/tmp/bonsai-feas/` (loader, Strawberry kernel, Scottcjn `ps4-rocm`, JUPI) and two Hugging Face API reads. Nothing ran on a PS4. The ledger arithmetic script is `/tmp/claude-1000/-home-tom-notes-journal-2026-11-27-ps4/5ab8604d-6b0a-4685-acbc-72ca5e8f3d95/scratchpad/ledger.py`.

Tags: **MEASURED** (someone ran it; link), **SOURCE** (read at a pinned SHA; link), **INFERRED** (my arithmetic or reasoning, shown), **UNKNOWN** (what settles it). `gemini-prelude.md` is not cited.

Pins used here (all clones verified with `git rev-parse HEAD`):

| Short | Repo | SHA |
|---|---|---|
| K | gitlab.com/rmuxnet/linux (Strawberry) | `88f8f4308079fa3b542988816b18f2510ad8ce37` |
| L | github.com/ArabPixel/ps4-linux-loader | `de22b91e58ecbb7151cb622047e2786f9a9b9965` |
| S | github.com/Scottcjn/ps4-rocm | `dc8658f054ee74992e33fbb001d98e32bf5e8ef9` |
| J | github.com/kamdog6414/jupi | `e76750add3f25514e75c0a045f67545fa6af9c35` |
| G | github.com/Fanom2813/garlic-llm | `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` |
| P | github.com/PrismML-Eng/llama.cpp | `43f31f400c66dd44ce52a044119db77c271fed06` |
| B27 / B9 | prism-ml Bonsai 2.5 27B / Bonsai-2-9B GGUF | `28a7093c...` / `82265ccc...` (lane 04) |

---

## 0. Answer first

1. **Capacity is sufficient for Bonsai 2.5 27B at 16K, tight at 24K, and short at 32K on one node, under the owner's precision rules.** The GPU-side need at 16K is **6674.0 MiB with the input embedding streamed, 6939.2 MiB with it resident** (itemized in section 3). On a 128 MiB-carveout boot, Linux has about **7789 MiB MemTotal** (INFERRED, cross-checked against two independent boots below), so after a 400 MiB OS budget the margin is **715 MiB (streamed) / 450 MiB (resident)**. At 24K the margin is **198 MiB, embedding streamed only**. At 32K it is **-319 MiB** in the all-GTT design and **-129 to -161 MiB** in the carveout designs. 32K is therefore a two-node configuration (layer split), not a single-node one.
2. **The "~3.9 GiB Linux GPU ceiling" reported on a Pro is TTM's 50% default, not hardware.** SOURCE: [`ttm_device.c#L88-L100`](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/ttm/ttm_device.c#L88-L100) halves total RAM; amdgpu sizes GTT from it ([`amdgpu_ttm.c#L2186-L2226`](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_ttm.c#L2186-L2226)). MEASURED fingerprints: Scottcjn's Vulkan heaps 2682 + 1341 = 4023 MiB = 128 MiB VRAM + 3895 MiB GTT ([S FINDINGS.md#L12](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md#L12)), and 3895 is exactly half of the 7789 MiB MemTotal my map model predicts for c = 128. JUPI's "3.37 GiB visible" is half of its 6904 MiB MemTotal ([J RESULTS-20261107.md#L17](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/RESULTS-20261107.md)). `ttm.pages_limit=` on the kernel command line lifts it. No one has yet booted a PS4 with a raised limit, so gate P1 still has to show it works.
3. **Placement default: everything in write-combined (USWC) GTT behind a 128 MiB carveout ("design A"), confirmed by one route measurement on Liverpool.** The only route measurement on any PS4 is on a Pro: USWC GTT reads at **167-176 GB/s**, the VRAM carveout at **161-164 GB/s**, CPU-cached (snooped) GTT at **18 GB/s** (MEASURED, [S FINDINGS.md#L207-L217](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md#L207-L217), libdrm BOs with `AMDGPU_GEM_CREATE_CPU_GTT_USWC`). Lane 06 had this as UNKNOWN. If Liverpool reproduces a USWC/VRAM ratio of at least 0.85, no loader patch is needed. Capacity is about the same in every design: all-GTT has 160-190 MiB *less* margin than the carveout designs, because GTT RAM carries struct pages and the carveout carries none.
4. **Two boot configurations cover every stage.** "V" uses `vram.txt=4096`, the largest power-of-two carveout, so the MTRR is exact. It runs the Garlic Qwen3.5-9B control and Ternary-Bonsai-2-9B entirely in VRAM, with no TTM in the path. "G" uses `vram.txt=128` with `ttm.pages_limit=1835008` (7 GiB), or `1900544` for 24K, and runs everything else. A patched loader with about 6 GiB of carveout ("design C") is needed only if P2 measures USWC below 50% of VRAM.
5. **Operate continuously under a temperature governor. Duty-cycle only units that fail soak.** Telemetry is concrete: Strawberry's `ps4_fan` hwmon, plus `k10temp`, which is compiled in (`CONFIG_SENSORS_K10TEMP=y`, [K config#L2958](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/config#L2958)) and which lane 07 missed. Linux has no OS-side thermal protection, so a dead-man lease is mandatory. The only base-console temperature log under Linux load is JUPI's CUH-1001A: k10temp **77.4 C at start, 82.25 C peak across a 42-minute benchmark suite** (MEASURED, [J RESULTS-20261107.md#L20](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/RESULTS-20261107.md)). It is not an inference soak.
6. **Which model clears which gate with the most margin.** Garlic's Qwen3.5-9B is the control for route bandwidth, coherence and clocks, because it is the only model with base-console Orbis timings (47.6 ms per weight pass). Ternary-Bonsai-2-9B clears capacity: 8 x 16K sessions put 6220 MiB in GTT with its own kernels. It also takes the first model-shaped soak. Bonsai 2.5 27B must qualify itself at 16K with its prefill, which is the worst thermal case.

---

## 1. Constants every ledger below rests on

| # | Fact | Value | Tag and source |
|---|---|---|---|
| C1 | Ordinary RAM the loader gives Linux before the carveout | **8174.04 MiB**: low 2046.04 MiB (below 2 GiB) + high region **6128 MiB** from 4 GiB | SOURCE [L linux_boot.c#L91-L113](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L91-L113): high region length `0x017f000000` = 0x17f0 MiB = 6128 MiB. MEASURED cross-check: Belize boot with c = 2048 shows `device reserved 0x100000000-0x17fffffff` (2048) + `System RAM 0x180000000-0x27effffff` (4080) = 6128 ([K flawless-bootlog.txt#L39-L40](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/docs/flawless-bootlog.txt#L39-L40)) |
| C2 | Physical DRAM never given to Linux | 17.96 MiB (16 MiB at 0x27f000000 plus about 2 MiB of low firmware/ACPI ranges) | INFERRED from C1 (8192 - 8174.04) |
| C3 | Largest possible carveout | **c <= 6128 MiB** (carved from the front of the high region) | SOURCE, same lines. **Corrects lane 06**, which wrote 6064 MiB and low RAM 2110 MiB |
| C4 | Linux kernel reserve R(c) (kernel image, struct pages, 64 MiB swiotlb, memblock) | **R(c) = 131.1 + (8174.04 - c)/64 MiB**: 256.9 at c=128, 194.9 at 4096, 164.9 at 6016 | INFERRED fit to the Belize log (`232300K reserved` at 6126.0 MiB RAM, [K bootlog#L184](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/docs/flawless-bootlog.txt#L184); swiotlb 64 MiB at [#L366](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/docs/flawless-bootlog.txt#L366)). Slope 1/64 = 64 B struct page per 4 KiB. Cross-checks: JUPI c=1024 measured MemTotal 6904.5 MiB vs model 6907.2 ([J AS-BUILT.md#L74](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/docs/AS-BUILT.md#L74)); Scottcjn c=128 GTT 3895 MiB = MemTotal/2 gives MemTotal about 7790 vs model 7789.2. The three kernels differ, so treat R as accurate to about 5 MiB |
| C5 | MemTotal(c) | 8174.04 - c - R(c): **7789.2** (c=128), 7852.2 (64), 3883.2 (4096), 1993.2 (6016), 1882.9 (6128) | INFERRED from C1, C4 |
| C6 | GTT budget | default = MemTotal/2; `ttm.pages_limit` (pages, boot-time) overrides; capped at physical RAM on APU | SOURCE (answer item 2). Exceeding the limit does not fail, it **swaps out other TTM BOs** (`ttm_global_swapout` loop, [K ttm_tt.c#L388-L395](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/ttm/ttm_tt.c#L388-L395)). The limit therefore needs headroom above the peak GTT use, and the node should have no swap device |
| C7 | GPU page tables live in VRAM on Liverpool | about 2 MiB per GiB mapped (8 B per 4 KiB PTE) | SOURCE [K amdgpu_vm_pt.c#L453-L460](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_vm_pt.c#L453-L460) (`!is_app_apu` gives VRAM). INFERRED size |
| C8 | Kernel BOs in VRAM | about 30 MiB at 6.7 GiB mapped: PTs 13-15 + GART table 1 + rings/MQD/IB pool/firmware about 8 (INFERRED) + fbdev framebuffer about 8 (UNKNOWN whether allocated headless with `amdgpu.dc=0`) | INFERRED. P0 reads `mem_info_vram_used` at idle to replace it |
| C9 | OS runtime budget O (everything in MemTotal that is not ours) | **400 MiB**: kernel dynamic about 100 + direct-map split for WC pages 14 + TTM page arrays 16 B/page about 27 + minimal systemd/networkd/sshd/journald about 80 + runtime host process about 40 (tokenizer 16 MiB, `MEMORY.md`) + governor about 10 + free-page floor 128 | INFERRED budget, UNKNOWN until P1 measures `MemAvailable` at the high-water mark. Every 100 MiB of error shifts every margin below by 100 MiB |
| C10 | Job timeout | **2000 ms on every ring** by default; `amdgpu.lockup_timeout` is boot-only | SOURCE [K amdgpu_device.c#L3595-L3597](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_device.c#L3595-L3597) |
| C11 | Workspace (GPU scratch) | 27B: **60 / 65 / 70 MiB** at 16K / 24K / 32K; 9B and Ornith: **40 / 48 / 64 MiB** at 16K / 32K / 64K | INFERRED by scaling Garlic's *measured* 26.55 MiB 9B scratch (02 section 5: cmd 4 + kernarg 4 + RoPE 4 + attention partials 4.03 + prompt buffers 8.85 + misc 1.67, confirmed by the `4119 of 4512 MiB` log): 27B = cmd+kernarg 16 (about 1000 dispatches/token vs 501) + RoPE 4/6/8 + split-KV partials 6.05/9.07/12.1 (24 heads x ctx/64 x 258 x 4 B) + prefill row buffers at R = 64 about 25 + split-K partials 4 + logits/sampling/code/labels about 3. Lane 06's 300 MiB scratch assumption is about 5x too high |

---

## 2. What the numbers mean physically (INFERRED from C1-C9)

```
physical 8192 MiB
 ├─ 17.96 MiB never mapped (C2)
 └─ 8174.04 MiB E820 RAM
     ├─ carveout c  (VRAM; no struct pages; kernel BOs ~30 MiB + any user BOs)
     └─ Linux RAM = 8174.04 - c
         ├─ R(c) kernel reserve (incl. 64 MiB swiotlb)
         └─ MemTotal
             ├─ O  OS runtime budget (400 MiB, to measure)
             ├─ GTT user BOs (USWC; counted against ttm.pages_limit)
             └─ margin
```

Carveout memory is cheaper than GTT memory by 1/64 (struct pages) and costs nothing in TTM page arrays. It is dearer if any of it is left unused, because a carveout cannot be returned to Linux at runtime. That is the whole capacity difference between designs. Their real difference is which bus each byte rides.

---

## 3. Authoritative ledger: Bonsai 2.5 27B PTQ1_0, one sequence (MiB)

Weights are MEASURED header bytes from lane 04 (851 tensors, 5,982,713,856 B). KV is 65,536 B per position: 16 attention layers x 4 KV heads x 256 x 2 (K, V) x 2 B. State is 48 layers x 48 heads x 128 x 128 x 4 B = 144 MiB, plus conv 5.625 MiB. Placement is shown for design A (c = 128).

| Item | Tag | 16K | 24K | 32K | Lives in |
|---|---|---:|---:|---:|---|
| FFN gate + up + down, 192 PTQ1_0 matrices | MEASURED | 3570.0 | 3570.0 | 3570.0 | USWC GTT |
| DeltaNet qkv / z / out, 144 PTQ1_0 | MEASURED | 1155.0 | 1155.0 | 1155.0 | USWC GTT |
| DeltaNet alpha + beta, F32 (must stay F32) | MEASURED | 90.0 | 90.0 | 90.0 | USWC GTT |
| DeltaNet conv1d / A / dt / gated norm, F32 | MEASURED | 7.5 | 7.5 | 7.5 | USWC GTT |
| Attention q+gate / k / v / out, 64 PTQ1_0 | MEASURED | 350.0 | 350.0 | 350.0 | USWC GTT |
| Norms (block, output, q/k), F32 | MEASURED | 2.6 | 2.6 | 2.6 | USWC GTT |
| Output head, untied PTQ1_0, all 248,320 rows (read every token; cannot stream) | MEASURED | 265.2 | 265.2 | 265.2 | USWC GTT |
| **Trunk decode read set** | MEASURED | **5440.3** | **5440.3** | **5440.3** | |
| Input embedding, PTQ1_0 (1120 B/row) | MEASURED | 265.2 resident / 0 streamed | 0 (streamed required) | 0 | GTT, or disk + 4.4 MiB host row cache |
| MTP block (not loaded in the base ledger) | MEASURED | 0 (227.9) | 0 | 0 | |
| FP16 KV cache | INFERRED | 1024.0 | 1536.0 | 2048.0 | USWC GTT (GPU-written) |
| FP32 DeltaNet state | INFERRED | 144.0 | 144.0 | 144.0 | USWC GTT (read+written per token) |
| FP32 conv state | INFERRED | 5.6 | 5.6 | 5.6 | USWC GTT |
| Decode workspace (split-KV partials, RoPE table, logits, sampling, split-K partials) | INFERRED (C11) | 15.6 | 20.6 | 25.6 | USWC GTT |
| Chunked-prefill row buffers, R = 64 | INFERRED | 25.0 | 25.0 | 25.0 | USWC GTT |
| Kernel code (about 1 MiB) + labels/timestamps/readback | INFERRED | 3.0 | 3.0 | 3.0 | code USWC GTT; readback in cached GTT |
| Command buffers + kernarg ring | INFERRED | 16.0 | 16.0 | 16.0 | USWC GTT (CPU-written, sequential) |
| **GPU user total, embedding streamed** | INFERRED | **6674.0** | **7191.0** | **7708.0** | counted against `ttm.pages_limit` |
| GPU user total, embedding resident | INFERRED | 6939.2 | 7456.2 | 7973.2 | |
| Kernel BOs: page tables, GART, rings, MQD, IB pool, firmware, fbdev | INFERRED (C7, C8) | 30.0 | 31.0 | 32.1 | carveout (c = 128) |
| Linux kernel reserve R(128) | INFERRED (C4) | 256.9 | 256.9 | 256.9 | Linux RAM |
| OS runtime budget O | INFERRED (C9) | 400 | 400 | 400 | MemTotal |
| **Margin, embedding streamed** (MemTotal 7789.2 - O - GPU total) | INFERRED | **+715.2** | **+198.2** | **-318.8** | |
| Margin, embedding resident | INFERRED | +450.0 | -67.0 | -584.0 | |
| Margin, streamed, if O = 300 / 500 | INFERRED | +815 / +615 | +298 / +98 | -219 / -419 | sensitivity |

Reading the table:
- **16K is safe either way.** Keep the embedding resident for the first 27B bring-up. That leaves 450 MiB, and it keeps the GPU-side token chain and MTP drafting free of CPU round trips. Garlic chains 40 tokens per submission using GPU-side sampling (lane 01).
- **24K needs a streamed embedding.** Fetching a cold row from the internal HDD is a random read on the critical path, about 1 row per token (UNKNOWN latency). Keep a GPU-resident hot-row table of the 32,768 most frequent tokens (35 MiB, the same idea as Garlic's 72 MiB MTP draft table) and put a USB SSD under the rest. With the table, the 24K margin is 163 MiB at O = 400 in design A, or 322 MiB in design B (357 without the table, section 6).
- **32K does not fit one node in any design.** The deficit is 129-319 MiB at O = 400, and O cannot shrink below the free-page floor. Every byte that could be dropped is forbidden: the output head is read each token, alpha/beta must stay F32, KV must stay FP16, state must stay FP32. The precision-preserving route is the two-node layer split in `THEORETICAL-LIMITS.md`, with per-node capacity about halved.

### 3.1 Shared-prefix branching: one 16K prefix plus two continuations of 512 tokens (MiB, c = 128)

| Item | Streamed embedding | Resident embedding | Tag |
|---|---:|---:|---|
| Weights | 5440.3 | 5705.6 | MEASURED |
| Shared 16K FP16 prefix KV (one copy) | 1024.0 | 1024.0 | INFERRED |
| Two writable recurrent + conv states (branch A takes the live state, branch B a copy) | 299.25 | 299.25 | INFERRED |
| Two private suffix KVs, 512 positions each | 64.0 | 64.0 | INFERRED |
| Workspace (two rows in flight: logits x2, partials x2) | 70.0 | 70.0 | INFERRED |
| **GPU total** | **6897.6** | **7162.8** | INFERRED (matches `THEORETICAL-LIMITS.md`'s 7092.81 plus workspace) |
| Margin at O = 400 | **+491.6** | +226.4 | INFERRED |
| Margin if the prefix-end state is also kept, to spawn more branches later (+149.6) | +342.0 | +76.7 | INFERRED |

So branching from a 16K prefix fits, and the stream-the-embedding decision decides whether a third retained state fits. For bandwidth, the attention kernel must read the shared prefix once per batched step (cascade). Otherwise each branch rereads 1.07 GB per token at 16K. That is a kernel property, UNKNOWN in every reference (lane 04), not a capacity one.

### 3.2 MTP on the 27B (MiB, c = 128, d = 2 drafts)

| Rollback mechanism | Streamed embedding (+35 MiB hot-row draft table) | Resident embedding | Tag |
|---|---:|---:|---|
| Garlic-style replay commit: verify kernels do not store state; projections and conv inputs are kept and the accepted tokens replayed, about 10 MiB of buffers. Adds block 227.9 + MTP-layer KV 64 (4 KiB/position) + 10 workspace | **+368.3** | +138.1 | SOURCE for the Garlic mechanism (lane 01: `conv_silu_rows_v`/`delta_rows_v`, 48 state-commit dispatches); INFERRED sizes |
| Prism-Vulkan-style snapshot planes, 2 x 149.6 MiB | +79.1 | -151.2 | SOURCE lane 04 ([P llama-memory-recurrent.cpp#L74-L86](https://github.com/PrismML-Eng/llama.cpp/blob/43f31f400c66dd44ce52a044119db77c271fed06/src/llama-memory-recurrent.cpp#L74)); INFERRED sizes |

This **corrects lane 04**, which said "MTP on the 27B does not fit 7168 MiB at 16K with snapshot rollback". That stays true for snapshot planes. With Garlic's replay commit and a streamed embedding, MTP fits with 368 MiB to spare against the real machine budget. MTP stays last in sequence for correctness reasons (lanes 02 and 04), not capacity.

---

## 4. Ternary-Bonsai-2-9B PTQ1_0 (compact; MiB)

Weights are MEASURED (lane 04): payload 1894.42, of which embedding 212.19 and head 212.19; trunk read set 1682.24 (FFN 1008, DeltaNet projections 336, attention 98, alpha/beta F32 24, small F32 4, head 212.2). KV is 32 KiB per position. State is 48 + 2.25 = 50.25.

| Context | GPU total, streamed / resident | Fits V (c=4096, VRAM only)? slack | Margin in design A (c=128, O=400), streamed | Independent sessions sharing one weight copy (A, streamed) | Shared-prefix branches (16K prefix, 1K-token suffix each) |
|---:|---:|---|---:|---:|---:|
| 16,384 | 2284.5 / 2496.7 | yes, 1790 / 1577 | 5104.7 | **10** (562.25 per session) | **62** (82.25 per branch) |
| 32,768 | 2804.5 / 3016.7 | yes, 1269 / 1056 | 4584.7 | **5** (1074.25) | n/a |
| 65,536 | 3844.5 / 4056.7 | streamed only, 227 | 3544.7 | **2** (2098.25) | n/a |

Against a strict 7 GiB (7168 MiB) budget instead of the machine: 9 / 5 / 2 sessions. This reconciles lane 04's 8 / 4 / 2, which used a resident embedding and a 512 MiB placeholder reserve. Memory does not limit the 9B. Aggregate throughput is bounded by per-session KV and state traffic: at 16K, each session adds 0.64 GB per step on top of the shared 1.76 GB weight pass (INFERRED, lane 04). It is also bounded by VALU, since every extra row costs its own multiply-accumulate (lane 01).

Reconciliation of the 9B figures in the lanes (all are the same arithmetic with different inclusions): 02 = 2271.1 (streamed + 26.55 scratch); 04 = 2456.7 (resident, no scratch); 06 = about 2466 (file bytes + KV + 48 MiB state, conv omitted). The authoritative figure is **2284.5 / 2496.7** with an explicit 40 MiB workspace.

Speculative options (lane 04, memory only): the published PQ2_0-MTP file is a 2.42 GB trunk plus a 246.6 MiB Q8_0 head, so it fits trivially. Recomposing the PTQ1_0 trunk with that head is an owner choice, not a default. DFlash2 adds about 1.5 GiB of weights and about 144 MiB of cache, which also fits.

## 5. Ornith-1.5-9B and the Garlic control (compact; MiB)

- **Smallest suitable published quant = official `Ornith-1.5-9B-Q4_K_M.gguf`, 5,780,090,816 B.** MEASURED today via the HF API: no Unsloth quant of Ornith-1.5-9B exists. Unsloth hosts Ornith-1.0-9B/35B/397B and Ornith-1.5-122B only. The official repo has Q4_K_M, Q5_K_M, Q6_K, Q8_0, BF16 and mmproj. Payload 5501.86, of which embedding Q4_K 545.62, head Q6_K 795.70 and MTP block 143.99 (lane 02).

| Ornith Q4_K_M, no MTP block | 16K | 32K | Tag |
|---|---:|---:|---|
| GPU total, embedding streamed / resident | 5414.5 / 5960.1 | 5934.5 / 6480.1 | INFERRED |
| Margin, design A, streamed / resident | **+1974.7** / +1429.1 | +1454.7 / +909.1 | INFERRED |
| Fits V (c = 4096, VRAM only)? | no: needs GTT (design A) or B | no | INFERRED |

It needs Q4_K and Q6_K kernels that Garlic lacks for these shapes; Q6_K is 32.6% of its bytes (lane 02). Owner option, flagged and not the default: Garlic's converter on the Ornith BF16 gives 3880 MiB of resident weights on existing kernels, but it is our own requantization.
- **Ornith-1.5-35B-A3B is excluded.** Smallest unmodified published quant: bartowski IQ2_XXS at 9780 MiB, plus 383 MiB of 16K state (lane 02). The official Q4_K_M is 21.7 GB.
- **Garlic Qwen3.5-9B control (the platform-only stage).** Its own core is 4119.45 MiB with TurboQuant KV (MEASURED log `4119 of 4512 MiB`, lane 02). Dropping the 96.5 MiB upper KV block (positions >= 8192) leaves 4022.9 MiB, which fits V with **about 48 MiB** of slack after about 25 MiB of kernel BOs (INFERRED). That makes it a pure-VRAM, TTM-free platform control for prompts up to 8191 tokens, with unchanged kernels and numerics. With FP16 KV at 16K it would be 4468.9 MiB and does not fit V. Run it in G for that variant.

---

## 6. Physical map per carveout option, Bonsai 2.5 27B at 16K and 24K (embedding streamed; MiB; O = 400)

| Option | `vram.txt` | Linux RAM | R(c) | MemTotal | VRAM holds (user) | GTT holds | `ttm.pages_limit` to set | 16K margin | 24K margin | Share of per-token bytes on the VRAM bus (16K) |
|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|
| A64 | 64 | 8110.0 | 257.9 | 7852.2 | none (kernel BOs ~30; 34 free) | everything (6674.0) | 1835008 (7 GiB) | **+778.2** | +261.2 | 0% |
| **A128 (default)** | 128 | 8046.0 | 256.9 | 7789.2 | none (kernel BOs ~30) | everything (6674.0) | **1835008**; 1900544 for 24K | **+715.2** | +198.2 | 0% |
| V / B4096 | 4096 | 4078.0 | 194.9 | 3883.2 | state 149.6 + workspace 60 + 3856 of weights | 1584 of weights + KV 1024 = 2608.0 | 786432 (3 GiB); 851968 for 24K | **+875.2** | +357.2 | 61% |
| C6016 (patched loader) | 6016 | 2158.0 | 164.9 | 1993.2 | all weights + state + workspace + 336 of KV | KV 688 | 393216 (1.5 GiB) | **+905.2** | +387.2 | 90% |
| C6128 (maximum) | 6128 | 2046.0 | 163.1 | 1882.9 | as C6016 + 448 of KV | KV 576 | 393216 | +906.9 | +388.9 | 92% |

All INFERRED from C1-C11. VRAM priority in B and C is by per-token traffic per resident byte: state (read and written: 2.0) > workspace > weights (1.0) > KV (at most 1.0, only at full context) > embedding (one row per token). The blended step time is `V_bytes/BW_vram + G_bytes/BW_gtt`.

The 9B stages need no GTT in V. Ornith needs A or B. The 27B fits A, B or C. The loader patch for C is justified only by P2. Notes on C (SOURCE L): `VRAM_MB_MAX=4096` is Makefile policy ([L Makefile#L95-L99](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/Makefile#L95-L99)); `main-aio.c` has 4609. An out-of-range `vram.txt` silently falls back to 1024 ([L main-aio.c#L416-L422](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/main-aio.c#L416-L422)). The single UC MTRR is correct only for powers of two ([L linux_boot.c#L164](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/linux_boot.c#L164)). That last point also hits the shipped 2560 and 3072 payloads. Lane 06 suggested 3072 for stage 1, so **use 4096 instead**. INFERRED: a wrong MTRR is harmless for mappings the driver makes PAT write-combining, because PAT WC dominates the MTRR type in the x86 combination tables. It still matters for any UC or WB CPU access. P2d checks it by measuring aperture write rate at 4096 vs 3072.

---

## 7. Placement decision, boot parameters, node settings

### 7.1 Buffer classes

| Buffer class | CPU access | GPU access | Design A (default) | Design B | Design C | Flags (libdrm) |
|---|---|---|---|---|---|---|
| Weights (trunk, head, MTP block) | write once at load | read every token | USWC GTT | VRAM first, rest USWC GTT | VRAM | GTT: `AMDGPU_GEM_DOMAIN_GTT` + `AMDGPU_GEM_CREATE_CPU_GTT_USWC`; VRAM: `DOMAIN_VRAM` + `CPU_ACCESS_REQUIRED`. BOs <= 256 MiB; the largest Bonsai tensor is 265.2 MiB, so split it or allow one 266 MiB BO |
| Recurrent + conv state | none (snapshots are GPU copies) | read + write every token | USWC GTT | VRAM (priority 1) | VRAM | as above |
| FP16 KV | none | write 1 position, read context | USWC GTT | USWC GTT | VRAM then GTT | as above |
| Workspace, prefill buffers | none | hot | USWC GTT | VRAM | VRAM | as above |
| Kernel code, IBs, kernarg ring | sequential writes | read by CP/SQ | USWC GTT | USWC GTT | USWC GTT | USWC |
| Readback (token ids, accept counts, logits slices, EOP labels and timestamps) | **read by CPU** | small writes | **cached (snooped) GTT** | same | same | `DOMAIN_GTT`, no USWC; a few MiB at most |
| Input embedding (if resident) | none | one row per token | USWC GTT | USWC GTT | GTT | USWC |
| Kernel BOs (PTs, GART, rings, MQD) | kernel | kernel | carveout (c = 128) | carveout | carveout | driver-owned |

Never place weights or state in userptr or plain (snooped) GTT: 18 GB/s on the Pro (MEASURED, [S FINDINGS.md#L213](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md#L213)). The PS4 auto-USWC rule (Strawberry commit `135bf111`) applies only to `NO_CPU_ACCESS` BOs whose preferred domain includes VRAM. A runtime that CPU-writes its weights must pass `CPU_GTT_USWC` itself (SOURCE, lane 06 section 3).

**Submission ring: the GFX ring only, as the default.** SOURCE/MEASURED: Garlic submits on the gfx queue under Orbis (lane 01). On the Pro under RADV, mixing compute-ring and GFX-ring work hung a compute ring at a fixed submission. Exposing no compute queue fixed it ([S FINDINGS.md#L112-L119](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md#L112-L119)). This **amends lane 06**, which proposed `AMDGPU_HW_IP_COMPUTE`. The compute ring is a P3 experiment, not the default.

### 7.2 Boot files (loader reads the **first line** of `bootargs.txt` *instead of* its default, [L main-aio.c#L395-L411](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/main-aio.c#L395-L411))

Config G (design A, all stages after the 9B VRAM controls):
```
vram.txt:     128
bootargs.txt: amdgpu.dc=0 console=uart8250,mmio32,0xd0340000 console=tty0 radeon.dpm=0 amdgpu.dpm=0 ttm.pages_limit=1835008 consoleblank=0 net.ifnames=0
```
For 24K use `ttm.pages_limit=1900544`. For a Baikal Slim, replace the UART address with `0xC890E000` (SOURCE, same lines).

Config V (Garlic control, Bonsai-9B VRAM-only, design-B experiments):
```
vram.txt:     4096
bootargs.txt: amdgpu.dc=0 console=uart8250,mmio32,0xd0340000 console=tty0 radeon.dpm=0 amdgpu.dpm=0 ttm.pages_limit=786432 consoleblank=0 net.ifnames=0
```

Deliberately absent: `amdgpu.gttsize` (deprecated and warns; [K amdgpu_ttm.c#L2190-L2201](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/amdgpu_ttm.c#L2186-L2226)). `amdgpu.lockup_timeout` is used only as the fallback in section 9. NixOS `boot.kernelParams` does not reach this externally loaded kernel (lane 06, `LINUX-GPU.md`), so the files above are the only place these settings take effect.

### 7.3 Node settings that protect the ledger (NixOS module; INFERRED unless tagged)

- No swap device, and `zramSwap.enable = false`. The kernel has `CONFIG_SWAP=y`, `CONFIG_ZSWAP=y`, `CONFIG_ZRAM=y` ([K config#L940-L941, L1961](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/config#L940)). With no swap, a TTM over-limit allocation fails with `-ENOMEM` instead of quietly swapping out weight BOs (C6).
- Do not run a restarting `serial-getty` on the UART console. JUPI lost about 5 of 6.9 GB to about 100,000 dying cgroups from that loop (MEASURED, lane 06). Mask `serial-getty@ttyS0` or make sure it cannot respawn-loop. The governor alerts on the dying-cgroup count.
- journald volatile with a small `RuntimeMaxUse`. No X, no Mesa in the runtime closure (own PM4 path). systemd-oomd off, or set to protect the runtime unit.
- The runtime refuses to start if `mem_info_gtt_total` differs from the `pages_limit` it expects, or if the plugin ledger exceeds `MemTotal - O_measured`. That is the fail-fast gate of the lane 02 ledger builder.

---

## 8. Single-copy load path

1. **Repack offline, not on the console.** The plugin build on BUILD_HOST emits `weights.bin` already in the GPU tile layout. The repack is exact; the per-tensor decoded digest must equal the published file's (lane 02 stage 4), and the manifest pins the source sha256. The console then streams bytes only and never holds a second representation.
2. **Allocate every destination BO before any I/O.** USWC GTT in A; VRAM with `CPU_ACCESS_REQUIRED` in V/B/C. The load either fits entirely or fails before the first byte moves.
3. **Stream in 64 MiB chunks** from the file straight into the BO's CPU mapping. Either use buffered `read()` into the WC mapping with `posix_fadvise(POSIX_FADV_DONTNEED)` per chunk, or use `O_DIRECT` into a single 64 MiB cached staging buffer followed by a streaming-store copy into the WC mapping. Do **not** `O_DIRECT` into a GEM mmap: `get_user_pages` fails on PFN mappings (INFERRED, lane 06). Peak transient outside the destination is at most 64 MiB of staging plus reclaimable page cache. Every 16K margin above covers it.
4. **Visibility.** Issue `sfence`, then start the first submission with an L2/K$ invalidate (`ACQUIRE_MEM`). For VRAM written through the aperture, also flush HDP. A GPU checksum kernel per BO against the manifest digest doubles as the P3a coherence test.
5. **Storage rate bounds load.** MEASURED: 67.9 MB/s sequential through the Aeolia USB-SATA bridge on a CUH-1001A (lane 06, JUPI). A USB 3 SSD at about 500 MB/s is REPORTED (linux-psx docs). AHCI is 31-bit DMA on Aeolia/Belize (MEASURED `DMA bits = 31`), so file pages above 2 GiB bounce through the 64 MiB swiotlb. That is a kernel copy, not a resident second copy.

---

## 9. Submission sizing against the 2 s job timeout

INFERRED from C10 and lane 01's measured step times:
- **The Garlic control's 40-token chain is 40 x 47.6 ms = 1904 ms per submission** on a base console. That is within 5% of the 2000 ms default and will trip on any slow start. For the control, either cap the chain at 10 tokens (about 0.48 s) or boot the control with `amdgpu.lockup_timeout=10000,2000,2000,2000`, which raises the GFX ring only and keeps the Orbis-identical submission shape. Choose the timeout route only after P3c has shown that a reset recovers cleanly.
- **Rule for every Bonsai plugin: each submission carries at most 0.5 s of GPU work**, sized by the runtime's per-kernel cost table.
  - 27B decode at 11-14 tok/s (lanes 04 and 05) chains 5-7 tokens per submission.
  - 27B prefill at R = 64 tokens per weight pass (about 3.8 s across all 64 layers at about 17 tok/s, INFERRED) is split by layer groups of about 8 layers per submission. At the measured 7.6-10.7 us per submission (MEASURED, pm4bridge, [S FINDINGS.md#L196-L203](https://github.com/Scottcjn/ps4-rocm/blob/dc8658f054ee74992e33fbb001d98e32bf5e8ef9/docs/FINDINGS.md)), splitting costs nothing measurable.
  - This also bounds how quickly a governor pause takes effect, to 0.5 s.

---

## 10. Operating envelope (thermal lane folded in)

**Decision: continuous operation under a per-node temperature governor. A duty cycle is a per-unit fallback derived from that unit's own soak, never a fleet constant.** The reasoning follows lane 07 and is not repeated here. Lane 07 settled four facts: the fan loop lives in southbridge firmware, Linux has no OS-side protection, prefill is the ALU-saturating worst case, and large on/off swings are the BGA-fatigue case.

What I add or correct:
- **Second sensor.** `k10temp` is built in ([K config#L2958](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/config#L2958)) and produced plausible readings on both a CUH-1001A and a Pro. MEASURED on the base console, kernel 6.15: 77.4 C at start, 82.25 C peak over a 42-minute GPU+CPU benchmark suite at 2 s sampling ([J RESULTS-20261107.md#L20](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/RESULTS-20261107.md)). MEASURED on the Pro: 66.0 rising to 79.8 C in a CPU-only llama-bench run, with no throttle or OOM ([J docs/jupi2/BENCHMARKS.md#L143-L156](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/docs/jupi2/BENCHMARKS.md)). This **corrects lanes 03 and 07** ("no sustained-load temperature exists for any PS4"): one exists, 42 minutes on a launch unit, but it is a benchmark suite, not an inference soak, and no wattage was recorded. Whether k10temp and the ICC `temp1_input` measure the same point is UNKNOWN. If they do, the launch unit ran 7 C above Strawberry's 75 C probe-time setpoint. That would mean fan authority can run out on aged CUH-1000s, which makes T1 (repaste) and T3 (setpoint sweep) essential, not optional (INFERRED, weak).
- **Clock.** SCLK is set to 800 MHz by the loader (section 13 item 1), and Linux never lowers it, so the idle floor is warm and constant. There is no SCLK knob to shed heat. Shedding is by load only.

**Telemetry that decides continuous vs duty-cycled** (each per unit):
1. `ps4_fan/temp1_input` (1 Hz; 1 s kernel cache) and `k10temp` Tctl, with an offset calibrated at T0/T2. The governor uses the hotter of the two after calibration.
2. Setpoint `temp1_crit` (it is the **fan setpoint**, not a shutdown limit), written explicitly at boot.
3. GPU health: amdgpu ring timeouts and resets from dmesg, plus the runtime's own submission errors.
4. Performance canaries: per-request GB/s and tok/s. GB/s falling at a constant clock signals a memory or route problem; tok/s falling at constant GB/s signals clock or ALU. Add the in-band SCLK probe (P4 method) between requests.
5. Correctness canary: a fixed greedy prompt plus a recurrent-state checksum, compared with a cool-start golden run every N requests. It is the only detector of heat-induced GDDR5 errors, which do not trigger a GPU reset.
6. External, at qualification: wall-power plug, thermocouple on the rear plate over the memory pads, and a fixed-distance SPL meter as the fan-speed proxy.
7. Memory hygiene: `MemAvailable`, dying-cgroup count.

**Shedding policy** (thresholds are provisional, relative to setpoint T_f, and replaced by T3 plateaus; levels follow lane 07, actions ordered by cost):

| Level | Trigger (hotter sensor) | Action | Why this order |
|---|---|---|---|
| 0 | < T_f - 3 | full service | |
| 1 warm | >= T_f - 3 for 60 s, or slope > 1 C/min after 10 min load | cap prefill chunk size; defer new long prefills; decode untouched | prefill is the full-ALU plateau (a 16K 27B prompt is about 16,384 tokens at about 17 tok/s of continuous VALU) |
| 2 hot | >= T_f + 2 for 60 s (fan saturated) | decode with idle gaps inserted between submissions (token-level); router sends new sessions to the peer node | short gaps, not long off periods (BGA fatigue) |
| 3 pause | >= T_f + 5, or either sensor unreadable for 30 s, or any GPU reset | stop GPU work, keep node up (fan and sensors live), resume below T_f - 8 | |
| 4 stop | governor dead (lease stale) | runtime refuses all submissions | dead-man lease is the only OS-side protection |

Because each submission is at most 0.5 s (section 9), a level change takes effect within 0.5 s. Persist a ring buffer of the last 10 minutes of temperatures, so any unplanned power-off reveals the firmware cutoff. Never probe for that cutoff deliberately on permanent nodes.

---

## 11. Ordered platform gates

The order is capacity -> bandwidth per route -> coherence/correctness -> achieved clocks -> sustained thermal, preceded by P0. P0 and P4a are measurements every later gate depends on, not performance claims. Run P0-P3 on the borrowed Slim first. Then repeat P0, P1, P2a/b and P4 on each CUH-1000. Thermal gates run per unit.

| Gate | Prerequisite | Pass criterion | What failure means | Fallback |
|---|---|---|---|---|
| **P0 Identity, map and telemetry baseline** (06 G0 + 07 T0) | booted configs V and G | Per unit, record: `ps4-hwinfo` board line, `active_cu_number`, `Detected VRAM`, GTT total, MemTotal, `/proc/cmdline`, MTRR/PAT lines, AHCI DMA bits, idle `mem_info_vram_used` (C8), `ps4_fan` and `k10temp` readable and monotonic with a warmed heatsink, the pre-kexec fan setpoint. **MemTotal within +-10 MiB of C5, and GTT total = pages_limit x 4096.** P4a: the EOP timestamp tick is 100 MHz against `CLOCK_MONOTONIC` at three durations | Map model wrong, so every margin above shifts; or a sensor is missing on that board | Re-derive the ledger from the measured MemTotal and kernel VRAM. No sensor means the unit gets no unattended operation |
| **P1 Capacity** (06 G1) | P0; config G with `pages_limit=1835008` | Allocate 256 MiB USWC BOs to 6.9 GiB, CPU-write a pattern, GPU-checksum, hold under a background OS workload. **No OOM, no TTM swapout, no GPU reset; `MemAvailable` >= 128 MiB at the high-water mark.** Record O = MemTotal - GTT used - MemAvailable_floor. Config V: fill VRAM to c - 64 MiB and checksum. Run one c = 64 boot to confirm page tables fit (expected pass) | O > 400 MiB, so 24K and the resident embedding go first; or TTM accounting differs from source (allocation fails below the limit); or a per-BO size limit | Recompute margins with the measured O; drop to design B (GTT need 2.6 GiB, within what JUPI and Scottcjn already ran at 3.6 GiB) |
| **P2 Bandwidth per mapping route** (06 G2/G3) | P1; P4a tick | Identical kernels, working set >= 1 GiB, EOP-timed. Kernels: read-sum (dword and dwordx4), copy, weight-shaped streams of 28-570 MB (lane 01), the real PTQ1_0 GEMV and Garlic `swar` matvec. **P2a** VRAM read >= 120 GB/s (base-console copy reference: 127-130 GB/s, JUPI). **P2b** USWC GTT / VRAM >= 0.85 adopts design A (Pro reference: >= 1.0); 0.5-0.85 adopts B; < 0.5 adopts C. **P2c** cached GTT, COHERENT and userptr recorded (expected about 18 GB/s). **P2d** CPU write rate into USWC GTT and into the VRAM aperture at c = 4096 vs 3072 (MTRR check). Model-level: **the Garlic control's per-pass matrix time in V vs G agrees within 3%** | USWC slow but cached also slow: the `SYSTEM` PTE path is the limit (fix = more carveout). USWC slow but cached much slower: snooping is the delta and USWC is right; the gap is the system path. Aperture writes slow: MTRR/PAT interaction | B or C (patched loader, c up to 6128); load through a USWC staging BO plus a compute copy into VRAM |
| **P3 Coherence and correctness** (06 G2f/G5 + 03 hazards) | P2 BO types chosen | **P3a** 1000 randomized CPU-write -> GPU-XOR -> CPU-readback rounds per BO type with zero mismatches; record the minimal flush sequence. **P3b** ISA built with `-flat-for-global` and `-enable-ds128` off (grep the `.s`); Garlic's chained-dispatch-plus-rewrite self-test passes; 10^5 submissions on the GFX ring with no timeout; then the compute ring tried alone, and mixed with GFX, as an experiment. **P3c** a no-op IB at 0.5x/1x/1.5x the timeout: reset recovers, carveout contents intact, mappings rebuilt. **P3d** Garlic control greedy tokens identical to an Orbis golden trace on the same console; Bonsai-9B logits vs the Prism CPU reference within the per-op tolerance | Missing cache flush (GPU L2 is write-back, lane 01); ring-concurrency hang (Scottcjn); reset loses state | GFX-ring-only; smaller IBs; the runtime rebuilds mappings after reset; no numeric parity claim until P3d passes |
| **P4 Achieved clocks** (06 G4, settled by 07 + this report) | P0 (P4a), P3b | **P4b** SCLK from a dependent `v_add_f32` chain plus an `s_memtime` cross-check = **800 MHz +-3%** on all three units, at start and after sustained load. **P4c** MCLK proxy: P2a read-sum consistent with full GDDR5 clock (127-130 GB/s copy class). **P4d** Garlic control decode pass within +-5% of the Orbis log (47.6 ms per pass on a base console; lane 01/02) | SCLK != 800: the loader's `set_gpu_freq`/`set_pstate` offsets did not apply on that firmware (per-firmware `kern_off_*` in [L magic.h](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/magic.h)). Low MCLK: memory P-state left low by Orbis | Fix the firmware offset table; on the Slim only, try `liverpool_smu_mempstate` with a written rollback; otherwise accept the measured clock and rescale every target |
| **P5 Sustained thermal** (07 T1-T6) | P0; the governor with dead-man lease installed; T1 clean, repaste and pad check on each CUH-1000 before its numbers count | **T2** synthetic stream, VALU and mixed soak, plus top-SCLK idle, each held until slope < 0.5 C per 10 min: wall W, plate, APU temps, time constants. **T3** setpoint sweep (for example 65/75/85 C) and 30-35 C inlet: at T_f = 75 C the full mixed load holds <= T_f + 2. **T4** model-shaped soak (Bonsai-9B decode, then a 16K prefill loop, then the 27B decode/prefill mix; for example 72 h at 100% duty, then 7 days governor-on): **zero token or state-checksum mismatches, zero resets, SCLK stable, no memory growth**. **T6** drill: kill the governor, fake a sensor loss, confirm level 3/4 | Fan authority exhausted on that unit, or heat-induced silent errors | T5 per-unit duty ladder from measured time constants (many short gaps); throttle 27B prefill chunk size; give 9B work to the hotter node |

### 11.1 Which roster model first proves each gate, with the most margin (INFERRED)

| Gate | First model proof | Margin it has | Why not the others first |
|---|---|---|---|
| P1 capacity beyond the Orbis arena | **Ternary-Bonsai-2-9B, 8 x 16K sessions in config G** (1722 + 8 x 562 = 6220 MiB of GTT, the same kernels as stage 1) | +1169 MiB (adjustable by session count) | Ornith Q4_K_M has more margin (+1975) but needs Q4_K/Q6_K kernels; the 27B has the least (+715 / +450) |
| P2 route bandwidth | **Garlic Qwen3.5-9B control**, unchanged kernels, in V vs G | 48 MiB VRAM slack in V (8K cap); about 3.1 GiB in G | The only model with a base-console Orbis timing; ternary kernels are ALU-sensitive and would confound the route ratio |
| P3 coherence/correctness | Garlic control (Orbis golden tokens), then Bonsai-9B vs Prism reference | large | Known-good kernels isolate host bugs from codec bugs |
| P4 clocks | Garlic control (47.6 ms per pass on Orbis) | n/a | Same reason |
| P5 thermal | **Bonsai-9B decode loop** first (lots of memory headroom for canaries), then **Bonsai 2.5 27B 16K prefill and decode**, which must qualify itself | n/a | 27B prefill is the ALU worst case; the 9B gives first plateaus without the 27B's capacity risk |

---

## 12. Corrections to prior docs and lanes

1. **Lane 06 section 4, "E820 high region 6064 MiB, low RAM 2110 MiB".** It is 6128 MiB (`0x17f000000`) and 2046 MiB. The Belize boot (2048 + 4080) confirms it. The maximum carveout is 6128 MiB.
2. **Lane 06 G4 / section 8 vs lane 07.** Both are partly right. Linux's `liverpool_clk_force_max` returns early on non-Baikal boards ([K liverpool_clk.c#L331](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/drivers/gpu/drm/amd/amdgpu/liverpool_clk.c#L331)), so 06 is right about the kernel. But the **loader**, still in Orbis kernel context, calls `set_pstate(3)` and `set_gpu_freq(0/3/4, 800)` for Fat/Slim before kexec ([L kexec.c#L138-L166](https://github.com/ArabPixel/ps4-linux-loader/blob/de22b91e58ecbb7151cb622047e2786f9a9b9965/linux/ps4-kexec-common/kexec.c#L138-L166)), resolved per firmware. So SCLK is expected at 800 MHz and P4 is a confirmation, as 07 says. Neither path sets MCLK, which remains UNKNOWN until P4c.
3. **Lane 06 "USWC vs VRAM bandwidth: no measurement exists".** One exists, on a Pro (answer item 3). It points to design A, pending Liverpool.
4. **Lane 03 "Linux GPU-visible ceiling ~3.9 GiB gates the 7 GB goal".** It is TTM's default half of MemTotal (answer item 2) and is tunable. Its real meaning is that nobody has yet *run* a PS4 above it, which is why P1 exists.
5. **Lane 06 section 6 margins (about 240-270 MiB at 16K).** They come out at 450-905 MiB once the scratch is sized from Garlic's measured 26.55 MiB (about 60 MiB for the 27B, not 300) and the struct-page cost of the carveout designs is counted. Lane 06's qualitative point stands: designs have similar slack; B/C have 160-190 MiB more.
6. **Lane 06 stage-1 carveout of 3072.** It is non-power-of-two and so hits the MTRR mask issue. Use 4096, which also holds the Garlic control.
7. **Lane 06 dispatch via `AMDGPU_HW_IP_COMPUTE`.** Default to the GFX ring (section 7.1).
8. **Lane 04 section 11.1 "27B MTP does not fit 7 GiB".** It does fit with Garlic-style replay commit and a streamed embedding, at +368 MiB (section 3.2). The snapshot-plane variant is still too tight (+79 MiB).
9. **Lanes 03 and 07 "no sustained temperature data".** JUPI's 42-minute CUH-1001A log exists, and `k10temp` is a second sensor (section 10).
10. **Lane 02 vs `PARALLEL-LINUX.md` on the control's KV cache.** 02 says the 9B stages use FP16 KV from the first run; PARALLEL-LINUX says keep the existing cache for host parity. Resolution: the **Garlic control** keeps Orbis numerics (TQ4 KV, int8 activations), so that only the platform changes and its timing compares to the Orbis logs. It is a control, not a deliverable. **Every Bonsai and Ornith stage** uses FP16 KV and FP32 state from its first run. An optional second control run with FP16 KV isolates the KV change (config G; 4468.9 MiB).
11. **9B ledger figures across lanes 02, 04 and 06** are reconciled in section 4.
12. **`MEMORY.md` / `LINUX-GPU.md` / `THEORETICAL-LIMITS.md` "remainder 1167 MiB at 16K (c = 128)".** It is computed against 8046 MiB before the kernel reserve (257 MiB), OS and workspace. The real 16K margins are 715 MiB (streamed) and 450 MiB (resident). Their 32K "remainder 143 MiB" is in fact -319 / -584 MiB, so 32K is not "close enough for exact engineering" on one node.
13. **`PLATFORM.md` "18 compute units".** The Belize boot prints `active_cu_number 16` ([K bootlog#L632](https://gitlab.com/rmuxnet/linux/-/blob/88f8f4308079fa3b542988816b18f2510ad8ce37/docs/flawless-bootlog.txt#L632)), while the loader writes CU gate `0x12` and JUPI's CUH-1001A reports 18. Still a P0 item. It scales prefill and VALU ceilings (921.6 G lane-ops/s at 18 CU, 819.2 G at 16 CU), not memory.

---

## 13. Boundary: take / adapt / leave

| Donor (examined) | Take | Adapt | Leave |
|---|---|---|---|
| **ArabPixel ps4-linux-loader** (L) | `vram.txt` and the first-line `bootargs.txt` override; E820 construction; the pre-kexec clock programming (`set_pstate(3)`, 800 MHz) as the reason SCLK is known; per-firmware offset tables | For design C only: raise `VRAM_MB_MAX`, add a size, fix the MTRR for non-power-of-two (two ranges); make an out-of-range `vram.txt` fail loudly | The 2560/3072 payloads for anything CPU-touches-VRAM until P2d; the silent fallback to 1024 |
| **Strawberry kernel** (K) | amdgpu Liverpool bring-up, GFX ring, GPUVM, USWC GTT, `ttm.pages_limit`, GPU reset, `ps4_fan` hwmon, `k10temp`, boot-log evidence | Appliance config overrides (no display/audio, no swap); optionally a read-only clock readback | `liverpool_smu_mempstate` and raw SMU access on permanent nodes; the deprecated `gttsize`; relying on the auto-USWC rule for CPU-written BOs |
| **Scottcjn ps4-rocm / ps4-ai-benchmarks** (S) | The WC-vs-cached-vs-VRAM bandwidth result and its `t_vrambw` method (libdrm USWC BOs, GPU-timed); the GFX-ring-only finding; pm4bridge dispatch costs (7.6-10.7 us); the heap-size numbers that fingerprint the TTM default | Re-run `t_vrambw`-style tests unchanged on the Slim and CUH-1000 as P2's reference | KFD/ROCm path (stock Strawberry has `HSA_AMD` off; KFD queue hangs under memory pressure, FINDINGS section 2g); Pro numbers as base-console predictions; Vulkan as production path |
| **JUPI** (J) | MemTotal at c = 1024 (cross-checks R(c)); base-console copy bandwidth 127-130 GB/s; k10temp thermal log method; dead-cgroup hazard; HDD rate | Its 2 s-sampled temperature logging becomes the T2 logger | Its FP32 TFLOPS and "1.24 GHz" clock inference |
| **Garlic** (G) | Arena discipline and named-allocation ledger; measured 26.55 MiB scratch as the workspace model; replay-commit verification (no state planes); GPU-side token chaining; EOP-timestamp profiling; chained-dispatch self-test | Chain length bounded by the 2 s job timeout (section 9); allocation from the plugin ledger against measured `MemTotal - O`; Orbis WC "Garlic" memory becomes USWC GTT | `reserve_garlic` probe/cap/margin (Orbis policy); TurboQuant KV for Bonsai/Ornith; the 4512 MiB arena as any Linux budget |
| **Prism llama.cpp** (P) | Recurrent-memory layout facts; bounded loader staging as precedent | | Snapshot-plane rollback for the 27B (too large); its Vulkan placement heuristics |
| **jim3692 ps4.nix** (via lane 06; not re-examined) | Kernel derivation emitting bzImage/config | Appliance config deltas | Treating it as a NixOS `kernelPackages` or a boot test |

---

## 14. What this means for sequence (dependencies and gates only)

1. **P0 before any ledger is trusted and before any GPU timing.** MemTotal, kernel VRAM use and the 100 MHz tick (P4a) are inputs to every later number.
2. **Boot configs V (c = 4096) and G (c = 128 with `ttm.pages_limit`) exist before P1/P2.** V is a power of two, which removes the MTRR question from the first stages.
3. **The Garlic control in V (VRAM-only, TQ4 KV, 8K cap, no MTP) precedes Bonsai-9B**, so the platform is the only variable. Its 40-token chain needs either a shorter chain or a raised GFX timeout, which in turn needs P3c first.
4. **Bonsai-9B in V precedes any GTT dependence.** Codec, graph, Hadamard and clock questions clear with TTM off the critical path (1.6 GiB VRAM slack at 16K).
5. **P1 in G precedes any model above about 4 GiB GPU-resident** (Ornith Q4_K_M, the 27B, 9B multi-session) and precedes committing to design A.
6. **P2 (same Garlic kernels in V and G) precedes choosing A, B or C.** A loader patch for C is justified only if P2b < 0.5. Building it earlier is waste.
7. **P3 precedes any numerical-parity claim** (Bonsai-9B vs Prism, Ornith vs reference) **and the load-path checksum.** P3c precedes any submission-size or timeout change.
8. **P4 precedes every tok/s comparison**, against Orbis, between units, and between stages.
9. **The plugin ledger builder (lane 02 stage 6) is gated on the P1-measured O** before Ornith or the 27B are scheduled.
10. **27B at 16K** follows P1-P4 and the embedding-residency decision (resident first). **24K** follows it and needs the streamed embedding with a hot-row table, plus a measured O <= about 550 MiB in design A (or design B). **32K** is a two-node layer-split item, not a single-node step.
11. **27B MTP** follows verified 27B decode and needs replay-commit rollback and a streamed embedding with a draft-row table. Snapshot planes are ruled out by capacity.
12. **Shared-prefix branching** follows single-sequence 16K. Keeping a third state needs the streamed embedding.
13. **Thermal:** the governor with dead-man lease precedes any unattended run. T1 repaste precedes T2 on each permanent node. T2/T3 need only the P2 microbenchmarks, so they can run as soon as P2 kernels exist. T4 follows the first sustained real kernel and P1-P4. A duty cycle exists only for units that fail T3/T4.
14. **Ornith-1.5-9B** needs design A or B (P1/P2) and either Q4_K/Q6_K kernels or the owner's decision on the requantizing converter. It is independent of the 27B path. **Ornith-35B-A3B** is off the path (no published quant fits).

---

## 15. Unknowns and what settles each

| Unknown | Mechanism | Settles it | Proposed default/fix |
|---|---|---|---|
| OS runtime O (400 MiB budget) | kernel dynamic + userspace + free floor | P1: `MemAvailable` floor at high water, `Slab`, process RSS | Keep 16K resident only if measured O <= 500; else stream the embedding |
| Kernel VRAM use (page tables, fbdev) | C7/C8 | P0 `mem_info_vram_used` at idle and with 7 GiB mapped | c = 128; try 64 in P1 |
| USWC GTT vs VRAM on Liverpool (Pro ratio >= 1.0) | `SYSTEM` PTE path vs FB path | P2b | A if >= 0.85, else B or C |
| Whether a raised `ttm.pages_limit` works on PS4 hardware | never run above the default | P1 | design B (GTT need about 2.6 GiB) |
| MCLK after kexec | not set by loader or kernel | P4c read-sum vs nominal; JUPI's 127-130 GB/s suggests full clock (INFERRED) | Slim-only `mempstate` trial |
| SCLK on each CUH-1000 firmware | per-firmware offsets for `set_gpu_freq` | P4b | fix the offsets; else rescale targets |
| Active CU count (16 vs 18) | fuse/register vs loader gate `0x12` | P0 `active_cu_number` | scale prefill targets |
| Compute-ring hazard on Liverpool | RADV evidence on Pro only | P3b | GFX ring only |
| Reset behaviour (carveout and GTT contents, mappings) | untested on Aeolia | P3c | rebuild mappings; re-verify checksums |
| Embedding cold-row latency (HDD) at 24K | synchronous row read per token | P2-era test: rows/s cold vs warm, HDD vs USB SSD | hot-row table + USB SSD |
| k10temp vs ICC sensor relation; firmware cutoff; GDDR5 temperature | different sensing points | T0/T2 calibration; ring buffer after any unplanned off; plate thermocouple | governor uses the hotter of the two |
| Wall power idle/decode/prefill per unit | no sensor | T2 metered plug | |
| Shared-prefix attention reading the prefix once | kernel design | two-branch run in the 27B stage | per-branch rereads cost 1.07 GB per token at 16K |
| PAT-WC over a malformed MTRR | x86 combination rule (INFERRED) | P2d at 4096 vs 3072 | use powers of two; two-range MTRR in a patched loader |

## 16. Left unverified (light pass, per the workflow rule)

- R(c) is fitted on one Strawberry boot and checked against two other boots on different kernels (JUPI 6.15, Scottcjn 7.3.4 Pro); intercept accuracy is about 5 MiB.
- The O = 400 MiB composition is a budget, not a measurement. No idle `/proc/meminfo` of a headless NixOS PS4 exists in any source I found.
- I did not re-read lane 07's `ps4-fan.c` line pins or fetch the AMD/Intel PAT/MTRR combination tables. The "PAT WC dominates" statement is INFERRED from the architecture rules as I know them and is checked by P2d.
- Scottcjn's bandwidth table is one Pro, one author, AI-assisted, with a miner co-running in some rows (lane 03). It is used only as the expected direction for P2b, not as a base-console number.
- The workspace figures (C11) scale Garlic's measured scratch. The real figure comes from the plugin ledger of the actual kernels.
