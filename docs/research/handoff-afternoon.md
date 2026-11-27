> Historical research snapshot, 27 November 2026. Private operator/harness locators were removed or replaced with portable placeholders. Original technical claims and superseded proposals are retained as research history. Current repository status, package manifests and qualification records take precedence. See [snapshot policy](README.md).

# PS4 common engine: handoff to the Codex run in ~/today/ps4

27 November 2026, **final**. The planning chat wrote this for a fresh Codex session with no memory of the planning work. It is the whole brief. Start building.

- Relative project-document paths in this public copy resolve under `docs/research/`.
- Tom's rule: no durations or time estimates anywhere, including in your reports. Order work by dependency and gate, and report the same way. The only time quantities below are hardware limits (the amdgpu job timeout and the per-submission cap) and Tom's own words.
- Nothing has run on a PS4. Every performance figure in the study is INFERRED or comes from someone else's console.

---

## 0. Tom's words (verbatim, typos kept)

Message 1:

> so the procedure the way i see it is: 1) lift from baseline full port so that we have parity floor to start with (untested code). lets me benchmark same-model parity. all of this is handled by claude code supervising direct eternet connection t the ps4, it does the flashing etc. as needed. partitioning is clearly viable here at least for the parity test on same hardware benchmarks. start with orbis then nixos straight in that sense. 2) once baseline is achieved, iterate on models and also capture benchmarks as we go for those wrt tokens per second etc. 3) consolidate into reusable implementation with one canonical model per featre (text, code, sst, tts etc.) ; with iterated improvements made so that the ps4 can integrate the fleet and run dedicated workflows.

Message 2:

> here's the state of this right now: we will get the ps4 slim "ps4-dummy" to test on; and in 3 weeks or so will upgrade to the dual "classic" ps4 setup.
> we could have subsequent codex runs thta focus on implementing the ternary amd orinth models; along with the qwen sst and tts models; for the target (underlying what is on garlic). recreating the "common engine" (fastflowllm / gufo inspired runtime) ; as we work to achieve parity on nixos versus orbis.
> i would be willing to dedicate cycles of this with a codex run later today, so working in the "ps4" subfolder of ~/today is a good bet

Standing stance:

> it's hardware, and hardware has its optimized runtime. for us its BONAIRE which sits BELOW garlic. this is what the fastflow llm point-soluteition layering resolves for us.

> what i want to be 80:20 on is reproducing the existing garlic implementation unshackled by orbis; and see if we can get similar performance on nixos.

Message 3, after the first draft of this handoff (kernel choice, then the engine's starting point, then his correction):

> yes i prefer linux-psx kernel, don't you think it's better?

> as i mentioned, we are gong for bonaire right away without the amdgpu.

> without the garlic sorry (not without the amdgpu)

Message 4:

> i m not 100% dead-set on this one. but i feel like having the bonaire-engine biult in a way that work exactly as if garlic was present, preserving (full styletransfer onto bespoke runtime on linux that relies on the standard linux-psx kernel )

Message 5:

> and for that we keep going deep on the reference implementation on github that inspired all this work (the one that has qwen q3-q4). this is confirmed right? as a primary reference?

Confirmed: upstream `leonardo-alegria/garlic-llm` is the primary reference; the fork is a donor (see Reference below and D3).

Message 6. Tom pasted three posts as material:
- an offline PS4 jailbreak host for firmware 13.52, 14.00 and 14.02;
- a Garlic summary: "about 4.5GB", 4- and 3-bit weights, 31 to 39 tokens a second, built-in draft-and-verify, voice, Python on the console, needs GoldHEN;
- an Inkling 2 Mini decode run on an 8 GB RTX 4060.

His own words:

> so we are ready for this small compressed model as well, to add to theroster

> now we have a full aperature of the project, we can fialize the handoff so that codex starts building

Message 7, a **ruling**:

> there are NO TWO-node candidaes whatsoever. please clarify. if you find tat the inikling doesnt't fit, we'll go for a smaller model at a later oint in time. i expect more quantization.
> there is NO two-node split work wit hte ps4's. thsi will simply be too slow. remove that from any consideration with a ruling

**Ruling R-1 (Tom, 27 Nov): no model is ever split across consoles.**
- Every model runs whole on one console. There are no two-node candidates and no multi-console layer-split work.
- E7 (the 32K two-node split) and decision D9 are struck. 32K is out of scope; 24K (E4) is the single-console ceiling.
- The two classics are independent nodes with their own roles (§6.3).
- A model that does not fit one console waits for a smaller model or a smaller published quant.

Below: §2.2 and §9 cover the jailbreak host, and §6.1 covers Inkling 2 Mini. The Garlic summary matches the measured logs (30-42 tok/s with MTP on base, Slim and Pro-in-base consoles; a 4608 MiB arena) and changes nothing.

How this handoff reads Messages 3 and 4. Tom holds this as a lean, not a ruling.
- **Garlic-equivalent behaviour on a bespoke runtime.** `bonaire-engine` is written for Bonaire from the first line. It is not a wholesale port of Garlic's engine or server code. It behaves exactly as if Garlic were present: the same kernels, weights, numerics and dispatch schedule, the same MTP, sampler, token chaining and prompt-cache semantics, and the same GRW1 `/v1/raw` interface, so the same tokens come out. That is a full style transfer: Garlic is harvested and re-expressed, and the Garlic 9B control is the engine's first package. "As if Garlic were present" covers the inference engine and its API. Garlic's app features (on-screen UI, controller, fonts, MicroPython execution) are out of scope; speech arrives later as its own packages (§6.2).
- **Kernel.** The runtime relies on the standard linux-psx kernel and its amdgpu driver. This run adds no kernel or driver patches; it configures through boot arguments only.
- **Reference.**
  - Upstream Garlic is the primary reference (Message 5): `leonardo-alegria/garlic-llm`, GU `e8263d9`, the original Qwen3.5-9B Q3/Q4 implementation.
  - On Orbis, the parity reference runs as the Fanom2813 fork's headless Garlic Server, G `0dbdb78`. That fork is upstream at `22bb871` (19 Nov) plus six commits (headless server, `/v1/raw`, Maple, companions).
  - Both carry the same Qwen path: `chat/assets_9b/kernels.bin` is byte-identical in both, sha256 `5e06cd28…`. The engine code differs by the fork's model-folder lines.
  - Upstream's 45 later commits are 1.21 app features (languages, voices, Nemotron ASR dictation, API additions, a models folder), and 1.21 was withdrawn on 23 Nov.

How the plan reads them:

- **Step 1** is STAGE 0 of the settled plan: Garlic's Qwen3.5-9B with unchanged kernels, weights and numerics, run on Orbis first and then on NixOS, on the same console. On NixOS it runs as the first package of our own Bonaire engine, not as a port of Garlic's code (Message 3).
- **Step 2** is the model ladder (Stages 1-3, E1-E6; E7 is struck by R-1), with the same benchmark protocol at every rung.
- **Step 3** is consolidation: one canonical package per feature, served through Gufo, and joining the fleet.
- "Partitioning" means Orbis stays on the internal disk and Linux boots from USB. PR #819 already does this.
- This run is the first of several Codex runs. Go as far down the dependency order as the gates allow, and leave clean stopping points.

---

## 1. Mission and boundary

**Mission.** Build the common engine: a Bonaire (GCN 1.1, LLVM `gfx704`) runtime on Linux amdgpu, with FastFlowLM's layering. Model packages sit on top as plugins. Write the code that cannot be tested without a console untested, but build it and check it against fixtures on BUILD_HOST wherever possible. Then hand the console operator a defined set of deliverables.

```
  Gufo API on the console (non-HIP build), provider per model family   <- step 3; this repo ships the Gufo extension
  ----------------------------------------------------------------------
  Model-family engines                                                 <- this repo
    qwen35 family: one parameterised graph
      Garlic Qwen3.5-9B control | Ternary-Bonsai-2-9B | Ornith-1.5-9B | Bonsai 2.5 27B
    later: Qwen3-ASR, Qwen3-TTS
    each model arrives as a package: model.idx, weights.bin, kernels.bin,
    tokenizer, ledger, fixtures, manifest with hashes
  ----------------------------------------------------------------------
  Compiled kernel package (PKRN bundle plus manifest)                  <- this repo
    pinned clang 21.1.8, -mcpu=bonaire, no FLAT, no ds128, no scratch,
    resource and ABI records, sha256, count2 cost record
  ----------------------------------------------------------------------
  Device runtime (libdrm amdgpu render node)                           <- this repo
    BOs; CPU map kept separate from GPU VA; own PM4 in IBs on the GFX ring;
    fences; cache visibility; EOP timestamps; reset handling; ledger gate
  ----------------------------------------------------------------------
  Linux amdgpu                                                         <- PR #819 / boot thread, not this run
    psX kernel kexec'd by ps4-linux-loader; args from the first line of bootargs.txt
  ----------------------------------------------------------------------
  Bonaire GPU in the Liverpool APU, 8 GB GDDR5 shared with the Jaguar CPU   <- hardware

  Parity reference beside the stack: Garlic Server on Orbis (GNM), same kernels.bin, same weights
```

| This run owns | This run does not own |
|---|---|
| Device runtime, kernel compile pipeline, kernel library, model-family engines, plugin build pipeline | Operating the console: exploit/HEN, kexec, flashing USB, rebooting, running anything on it. Claude Code does that over the direct Ethernet link |
| Diagnostic ladder, benchmark harness, results format, thermal governor and lease | The boot images, kernel, loader, `bootargs.txt`, NixOS host config and fleet registration (draft PR mecattaf/dotfiles#819, branch `feat/ps4-dummy`). Request changes through Tom or the operator; do not push to that branch |
| Orbis instrumentation build of Garlic Server (patch series plus build recipe) | The projects tracker (`project` CLI, dotfiles T-191, desk T-207). Report in your final message; Tom files |
| Strix-side fixtures and references (NP64, Prism, MLX), the gfx1151 wave64 lab | The live Gufo service at `http://BUILD_HOST:8731`. Do not restart or load it; it shares the Strix GPU with your lab |
| Gufo provider/extension for the console (step 3) | Fleet routing, gateway auth, dsh. Those stay on the fleet side |

---

## 2. Current state

### 2.1 Done

- **The feasibility study is settled.**
  - `bonsai-feasibility/00-FEASIBILITY.md` is the plan; reports 10 and 11 consolidate it; lanes 01-07 hold the evidence.
  - Kernel micro-artifacts are in `bonsai-feasibility/artifacts/k11/`: `tern.cl` holds the PTQ1_0 designs (a), (a'), (b) and (s); `tern.s` and `maple.s` are their Bonaire assembly; `count2.py` is the per-loop counter.
  - The ledger script is `bonsai-feasibility/artifacts/ledger.py`.
- **Boot preparation is pushed as draft PR mecattaf/dotfiles#819** (branch `feat/ps4-dummy`, HEAD `326941685e1fb58938da82341ca357afdb8fc2a7`, worktree `/tmp/ps4-dummy-dotfiles`). Three USB images were built and passed isolated VM boot and fleet checks. Linux runs from external USB, `libata.force=disable` keeps the internal Orbis disk untouched, and Orbis stays intact. Evidence is in `evidence/ps4-dummy-20261127/`. What the images give the engine:

| Item | State in the images (source in `/tmp/ps4-dummy-dotfiles/`) |
|---|---|
| Kernel | **psX `meerzulee/linux-psx`, not Strawberry.** Two variants: Baikal `7.2.11-psx-ps4-dummy3`, and universal (Aeolia/Belize/Baikal) `7.2.11-psx-ps4-dummy-universal3`, which is gregkh `a2de78ee` plus 176 psX patches from `886e3514`. See `pkgs/ps4-platform/default.nix`, `pkgs/ps4-platform/universal.nix`. DRM_AMDGPU and DRM_AMDGPU_CIK are asserted, and NETFILTER/nftables are on. `CONFIG_SENSORS_K10TEMP` is not determined (the resolved config exists only in the strix build outputs) |
| Loader | ArabPixel ps4-linux-loader `de22b91`, built as `linux-128mb`/`linux-1024mb` payloads |
| `bootargs.txt` (single line) | `root=LABEL=ps4-nixos rootfstype=btrfs rootwait rw pci=nocrs intremap=off amdgpu.dc=0 amdgpu.cik_support=1 radeon.cik_support=0 ttm.pages_limit=1900544 libata.force=disable firmware_class.path=/run/ps4-firmware systemd.gpt_auto=0 console=tty0` |
| `vram.txt` | `128`; the recovery set uses `1024`. An assertion allows only 32-1024 |
| Units and memory | `serial-getty@ttyS0` disabled; no swap; no zram |
| Userland | libdrm, `ps4-host-check` and `ps4-memory-probe` are installed. The probe is a libdrm GTT allocation with a CPU touch and no shader; it is invoked as `runtime-test --allow-render /dev/dri/renderD128 -- ps4-memory-probe ...` (`docs/ps4-memory-qualification.md`). `runtime-test` is in the home profile. There is no clang on the console, and Python only inside host-check. `/etc/ps4/appliance.json` records `gfx704` and `inferenceQualified=false` |
| Network | Hostname `ps4-dummy`; DHCP through NetworkManager; SSH only from `192.0.2.0/24` and `tailscale0`; fleet role `ps4-inference`; the console builds nothing locally |

[Private harness/session locator omitted from this public snapshot; no transcript is included.]

### 2.2 Gaps between the images and plan step A0

These are boot-thread changes. Raise them in your report; the console work in §5 accounts for them.

| A0 item (`bonsai-feasibility/00-FEASIBILITY.md` §3.2, `bonsai-feasibility/10-CAPACITY-PLATFORM-ENVELOPE.md` §7.2) | Images | Consequence for the engine |
|---|---|---|
| Config G: `vram.txt=128`, `ttm.pages_limit=1835008` (16K) or `1900544` (24K) | Present, with `1900544` | Fine for every G-config step |
| Config V: `vram.txt=4096` | **Missing**; the assertion in `pkgs/ps4-platform/default.nix` rejects 4096 | STAGE 0 as specified, the V half of A4 and Stage 1's VRAM-only run all wait for it. STAGE 0 first light may run in G, recorded as such |
| `radeon.dpm=0 amdgpu.dpm=0` on the first line | **Missing** | The A1 identity probe records `/proc/cmdline`. The A5 clock probe decides whether it matters. Do not claim cross-platform tok/s comparisons until A5 clocks pass |
| Strawberry kernel `88f8f43` (the source of every `K` citation in the study) | psX 7.2.11 instead, and Tom prefers it (Message 3). Its README qualifies it on one Baikal B1 Slim only; Aeolia and Belize are untested (`meerzulee/linux-psx` @`886e351`). Its universal `7.2-ps4` target ports Strawberry's Aeolia/Belize series (`platforms/ps4/patches/rmux-7.1.7`, from Strawberry `zaebiz/7.1.7-Stable`). The code exists but is unqualified on 7.2. Strawberry 7.1.7 has a CUH-1000A desktop report, so keep it pinned as the fallback for the classics. The amdgpu Liverpool patches are shared, so the engine does not depend on which of the two kernels runs | Re-check the source facts the engine relies on in the psX tree: TTM limit and swapout behaviour, auto-USWC rule `135bf111`, the default job timeout, `liverpool_clk`, `k10temp`, `ps4_fan` |
| Console off the internet on a direct link | Docs describe a DHCP LAN via the BE550, plus Tailscale | Operator and Tom's concern. The Orbis side must never reach an update server. An offline jailbreak host fits this exactly: it is served from the link host on an isolated network (§9, exploit routes) |
| ps4-dummy southbridge: this brief says Belize | The default image is the Baikal kernel; the universal one covers Belize. The CUH label is not yet recorded | The operator picks the image. A1 records the board |

### 2.3 Measured anywhere (none of it on ps4-dummy)

- Garlic under Orbis on a base CUH-1115A: MTP-on decode of 34.9 tok/s (chat) and 42.7 (code), per-pass GPU timings in its `spec:` log lines, and "GPU memory used 4119 of 4512 MiB" (Garlic upstream issue 11).
- Scottcjn's PS4 Pro under Linux: USWC GTT reads 167-176 GB/s, VRAM 161-164, snooped GTT 18. Ternary-Bonsai-2-9B under Vulkan: 10.8 tok/s as PTQ1_0, 14.2 as PQ2_0. A compute-ring/GFX-ring mix hung the GPU.
- JUPI's CUH-1001A under Linux: VRAM copy 127-130 GB/s, a k10temp log, and the serial-getty memory leak.

### 2.4 Inferred only

Everything about this engine on a PS4: route bandwidth on a base console, a raised `ttm.pages_limit` actually working, Linux per-dispatch cost, clocks after kexec, the CU count (16 in one Belize log, 18 on JUPI's unit), ternary kernel speed, LDS size and conflict cost, and every tok/s bracket. `00-FEASIBILITY.md` §8 lists what nobody verified.

### 2.5 What supersedes what

Several earlier docs in this folder predate `00-FEASIBILITY.md`. Where they disagree, 00 and Tom's messages win:

| Earlier guidance | Superseded by |
|---|---|
| `AFTERNOON.md`, `PARALLEL-LINUX.md`, `STRIX-LAB.md`, `GUFO-PS4-SCOPE.md`: two parallel workflows with clock-based milestones | Same two tracks (00 §3.1 says so), with every clock-based allocation dropped. Gates only |
| `AFTERNOON.md` workflow B and `BONSAI-REPO-CONTRACT.md` milestones: go straight to the 27B | The ladder: STAGE 0, then Ternary-Bonsai-2-9B, then Ornith-1.5-9B, then the 27B. Each 9B retires a strict subset of the 27B's unknowns (00 §3.3) |
| `BONSAI-REPO-CONTRACT.md`, `GUFO-PS4-SCOPE.md`, `ORBIS-DEPENDENCIES.md`: "a complete Qwen9B port is not a prerequisite" | Tom's step 1 and 00 STAGE 0: the Garlic 9B model running on our engine **is** the parity floor. That means its kernels, weights, numerics and dispatch schedule, unchanged. Garlic's engine and server code are donors; neither is ported wholesale (Message 3) |
| `DIRECT-DRM.md`, `ORBIS-DEPENDENCIES.md`, lane 06: submit on a compute ring | **GFX ring only** (00 §7 item 11, 10 §7.1). The compute ring is an experiment |
| `AFTERNOON.md`, `STRIX-LAB.md`: shadPS4 emulator as the first Strix lab | The gfx1151 wave64 same-source lab, for correctness only (11 §10). shadPS4 is an optional probe |
| `PARALLEL-LINUX.md` vs lane 02 on the control's KV | The control keeps Orbis numerics (TQ4 KV, int8 activations). Every Bonsai and Ornith stage uses FP16 KV and FP32 state from its first run (00 §7 item 21) |
| `QWEN3-AUDIO.md`, `AUDIO.md`: qualify GGML Vulkan speech first; write GFX7 kernels only after a measured bottleneck | Tom's direction: speech packages run on the common engine. Vulkan llama.cpp/qwentts on the console becomes the comparison point, as Prism Vulkan is for text |
| `MEMORY.md`, `LINUX-GPU.md`: "remainder 1167 MiB at 16K", "18 CUs" | 10 §12: the real margin is 450-715 MiB at 16K, and the CU count is per unit (A1) |
| `FLEET.md`, `MEMORY.md`, `LINUX-GPU.md`: Prism llama-server as the console's server | The common engine plus a Gufo provider. Prism Vulkan stays as the numerical control and as a benchmark comparison point |
| `gemini-prelude.md` | Unreliable; ignore it |

---

## 3. Where the code lives

**No engine repository exists.** `gh repo list mecattaf` shows nothing matching ps4, bonsai, garlic, gufo or bonaire. The prior run created none, and `BONSAI-REPO-CONTRACT.md` says its paths are only proposed. Creating the GitHub repo (owner, name, visibility, license) is Tom's call (decision D1 in §7).

- **Recommended:** private `mecattaf/bonaire-engine`, licensed GPL-3.0 because Garlic-derived kernels and engine code are GPLv3. Gufo (MIT), FastFlowLM orchestration (MIT; NPU binaries are licensed separately) and the model weights keep their own notices in `NOTICE`/`LICENSES/`.
- **Fallback, so work can start now:** `git init /tmp/bonaire-engine`. At each stopping point, create `/path/to/bundles` if needed, run `git bundle create /path/to/bonaire-engine-<stop>.bundle --all`, and tell Tom. Once the repo exists, push and delete the bundles. Never commit weights.

Proposed layout. It merges `BONSAI-REPO-CONTRACT.md` "Repository ownership" with FastFlowLM's four layers. Keep it as small as the first implementation needs.

```
bonaire-engine/
  device/              layer 1: libdrm amdgpu device runtime (BO/VA/IB/fence/visibility/timestamps/reset, ledger gate)
    lab-hip/           Strix-only backend: same OpenCL C compiled for gfx1151 wave64, thin HIP module host, correctness only
  kernels/             layer 2: OpenCL C sources + per-family manifests
    garlic-control/    unchanged Garlic 9B bundle (kernels.bin) + provenance, GPL
    common/ qwen35/ ptq1_0/ kquant/ attn/ fwht/ (later: speech/)
  tools/compile/       pinned clang 21.1.8 recipe, PKRN export, descriptor/ABI checker, .s scan, count2 cost records
  engines/qwen35/      layer 3: one parameterised graph for the qwen35 family (descriptor + convention table per model);
                       first package is the Garlic 9B control, its dispatch sequence identical to Garlic's
  packages/            plugin build pipeline (11 §11): pin -> descriptor -> conventions -> roofline -> repack -> kernels -> ledger -> fixtures -> perf gate
  references/          NP64, Prism and MLX adapters, fixture generators (run on Strix)
  serve/               upstream Garlic's API preserved exactly (/v1/chat/completions, /v1/models, /health at GU e8263d9), plus the
                       fork's GRW1 /v1/raw as the parity transport; Gufo extension is the fleet API later
  gufo/                layer 4: Gufo extension (TextProvider/TextModelRunner; later ASR/TTS), HIP off
  diag/                diagnostic ladder, one binary, one subcommand per probe
  bench/               harness client, prompt sets (token-ID files), results schema
  governor/            temperature governor + dead-man lease, telemetry logger
  orbis/garlic-instr/  patch series against Garlic Server + build recipe for the instrumented fPKG
  nix/                 flake outputs: console bundle, packages, NixOS module for later
  qualification/       run cards, model cards, runs/<unit>/<run-id>/ results
  patches/             empty by default: the engine relies on the standard linux-psx kernel. A fix that seems needed
                       goes to Tom with a reproducer, not into the boot images
  STATUS.md            short progress record (§10)
```

---

## 4. Work in dependency order for this run

The two tracks of `00-FEASIBILITY.md` §3.1 do not wait on each other until M1. Everything in 4.1 and 4.2 can be built and checked on BUILD_HOST now. Gate identifiers follow 00 §3.2; R0-R6 are the parity ladder in 11 §10.

### 4.1 Track B on Strix (needs nothing from the console)

| Step | Artifact | Gate on Strix |
|---|---|---|
| **B0** Pins and codec/transform fixtures | SHA-256 and tensor tables for all four text files; decoded trits and FP16 `d` bits; FWHT fixtures. Start with HTTP range reads; download full files on Strix only | R0 exact. R1: **0 mismatches** across Prism CPU dequant, MLX `codec.transcode` and an independent numpy decoder over all blocks. Full-file PTQ1_0 == PQ2_0 (9B, 27B). Scan for subnormal or zero `d`. R2: FWHT bit-exact at blocks 1024 and 4096 in `fwht.comp` order |
| **B1** Graph descriptor and convention table for the qwen35 family | Descriptor and convention files the pipeline consumes. Conventions: norm already 1+w; `ssm_a` already -exp; tiled-to-grouped V order applied once; Q\|gate interleave; L2 epsilon; sign placement; head rows | R3/R4 against NP64 on one DeltaNet and one attention layer at T = 1, 64 and 16K. State error does not grow with T. The near-zero-norm fixture passes. **alpha/beta outputs equal the Prism graph** (catches the R10 sign-fold trap) |
| **B2** Whole-model references | NP64 FP32-activation logits, Prism Vulkan with `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` set, and the "quantized-like-PS4" KL tables that price each owner choice | Fixtures generated; Prism-CPU vs NP64 spread recorded as the tolerance yardstick |
| **B3** Bonaire kernel library | `kernels.bin` per family plus a `count2.py` cost record. Contents: PTQ1_0 (a'), (b) LUT and hybrid; RMSNorm + sign + FWHT at 1024/4096; FP16-KV attention at ratio 4 and **ratio 6 with all 6 heads per KV read**; small-row F32 gate GEMV (32 rows on the 9B, 48 on the 27B); 64-layer mask and per-layer type array; Q4_K (hoisted) and Q6_K; Q4_0/Q8_0 MTP blocks. Start from `bonsai-feasibility/artifacts/k11/tern.cl` | Spill-free; `.s` free of FLAT and ds128; same-source gfx1151 wave64 lab passes R3 at real shapes; compiled VALU/LDS per weight within the 11 §1 roofline table |
| **B4** Exact repack and plugin pipeline | `[tile][block][7 dwords][lane]` repack; package folders (`model.idx`, `weights.bin`, `kernels.bin`, tokenizer, ledger, fixtures, `manifest.json` with every hash) | Byte-for-byte round trip on every tensor. The ledger fits `MemTotal - O`; use 400 MiB for O until A3 measures it, and mark the result provisional |

Ternary-Bonsai-2-9B goes through first. Ornith's Q4_K/Q6_K kernels can be built in parallel inside B3, since nothing in Stage 2 depends on PTQ1_0. 27B-specific kernels (ratio 6, 64 layers, 48 V heads) come after the 9B versions pass R3.

### 4.2 Track A code on Strix (written untested; checked wherever Strix allows)

| Item | What to write | Check on Strix |
|---|---|---|
| **Kernel package tooling** | PKRN parser and exporter (header `<4sII>`, 52-byte records `<32sIIIII>`, `.text` follows); sidecar manifest with kernarg size/schema, LDS, scratch, local dims, compiler identity, sha256, interface name and ladder rung (§4.3); recipe that compiles with Garlic's exact flags | Parse the control bundle `chat/assets_9b/kernels.bin` (sha256 `5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa`): 130 kernels, 411,460 `.text` bytes, all with six user SGPRs, kernarg at SGPR4, 256-byte entries and no scratch. Rebuild the `.s` from `shaders/chat_lab.cl` with clang 21.1.8 and compare (lane 01 §2 found 99 of 130 entry sizes identical). Grep `.s` for FLAT and ds128 |
| **Device runtime** (A2's code) | Render-node open and caps query; BOs carrying handle, CPU map, GPU VA, domain and flags; GFX-ring IBs of own PM4 (`SET_SH_REG` program/resources/user data, `DISPATCH_DIRECT`, `EVENT_WRITE CS_PARTIAL_FLUSH` + `ACQUIRE_MEM` between dependent dispatches, `EVENT_WRITE_EOP` labels and timestamps); BO lists; fences; timeout and reset reporting; per-submission GPU-work cap. Replace the Sony 256-dword default-state blob with an audited compute-only init (`ORBIS-DEPENDENCIES.md` table). Donors: Garlic `chat/engine.c` `dispatch`/`begin`/`submit_go` (L672-L767), Scottcjn `pm4bridge`, `allbilly/amdgpu` scaffolding, the `ps4-memory-probe` libdrm code in PR #819 | Builds with `-march=btver2`. Unit tests: IB byte sequences against expected packets, using register offsets from the kernel's CIK headers; a mock DRM layer for BO and fence lifetimes. The same dispatch schedule runs on the `lab-hip` backend. **Never submit hand-built PM4 to the Strix GPU**: the live Gufo shares it, and a bad IB resets it |
| **Diagnostic ladder** (`diag`) | One subcommand per probe in §5.2, each writing the results format in §5.6 | Builds for Jaguar; `--dry-run` against the mock device produces valid result files |
| **Control package on the qwen35 engine** | Write the qwen35-family engine for the Bonaire runtime, and make the Garlic 9B control its first package. Harvest Garlic's graph schedule, replay-commit MTP, GPU sampler and token chaining, TQ KV and prompt cache as donors (GU `chat/engine*.c`, `*.inc` at `e8263d9`), with numerics and dispatch order unchanged. Serve upstream Garlic's API exactly (GU `chat/api.c`, `chat/api_run.inc`). Add the fork's GRW1 `/v1/raw` (G `chat/api.c` L138-L146, `chat/api_run.inc` L269-L283) with the §5.4 instrumentation flags as the parity transport. Do not port Garlic's engine or server code wholesale (Messages 3 and 4): re-express them on the bespoke runtime. Garlic Server on Orbis is only the external parity reference. Chain at most 10 tokens per submission until A5's reset test passes | Build Garlic's own engine host code against a recording stub of its `dispatch`/`submit`. Require the new engine to emit the identical per-token sequence (kernel, kernargs, grid, barriers) for the same prompt and settings. Garlic's API host tests (`tests/api_proto_test.c`, `tests/api_run_test.c`, present upstream and in the fork) pass against the engine's server. Where the lab can run Garlic's kernels in wave64 on gfx1151, the full control graph runs there and matches a reference. A kernel whose wave64 semantics differ on RDNA is recorded and skipped, not treated as a blocker |
| **Orbis instrumentation build** | Patch series against Garlic Server, plus the build recipe (§5.4) | The patched Garlic Server builds with the OpenOrbis toolchain into an fPKG. Its `kernels.bin` hash equals the one the Linux port loads |
| **Benchmark harness and prompt sets** | One GRW1 client for both sides: the instrumented Garlic Server on Orbis and the engine's GRW1 server on Linux speak the same protocol. Python stdlib only, so it runs on whatever host has the link without a build. Prompt token-ID files per model family; results writer | Runs against a mock GRW1 server and produces the full results format |
| **Governor and lease** | Telemetry logger (`ps4_fan/temp1_input`, `k10temp`, MemAvailable, GTT/VRAM used, dying-cgroup count); level 0-4 shedding from 10 §10; dead-man lease the runtime checks before every submission | Unit tests against a fake sysfs tree; the runtime refuses submissions when the lease is stale |
| **Load path** | Allocate every destination BO first; stream in 64 MiB chunks; `sfence` + `ACQUIRE_MEM`; GPU checksum per BO against the manifest (10 §8) | Mock-device tests; checksum kernel numerics in the lab |

### 4.3 Kernel-package vocabulary (borrowed from Strixflerp; its machinery stays behind)

This is how B3, B4 and the kernel package tooling name and record things. It is not a separate workstream. The source is Strixflerp at `229b153`, cloned at `/tmp/bonsai-feas/strixflerp`: `SPEC.md` §1 (fact 5), §2 "Vocabulary" and §3 "Module kinds", plus the README sections "Recipes and their gates" and "Cross-engine swaps". Take the four ideas below. Leave out the 1,473-module catalogue, the `flerp` CLI, its licence tooling and everything specific to HIP or WMMA.

1. **Interface names carry the numeric contract.** The form is `<family>.<op>/<weight-or-kv-format>/<activation-dtype>[.tag]`, for example:
   - `linear.decode/q4s/i8.garlic` (the control);
   - `linear.decode/ptq1_0/f32.lut` (B3 kernel (b));
   - `attn.decode/kv-f16/f32.ratio6` (the 27B).

   Each kernel's manifest entry carries its name. Two providers are interchangeable only when the full name matches. The name without its tag is the **overlap class**: the same job with a known numeric gap (summation order, a rounding point, an edge rule) that the gate has to account for.
2. **Every kernel or module has a status ladder:** harvested → builds → parity → benched → verified. Record the rung in its manifest, and record where it was shown (lab or console) next to it. No one claims a rung its gate did not show. Here, the rungs mean:
   - **builds:** pinned clang, spill-free, `.s` free of FLAT and ds128;
   - **parity:** the R level reached, named;
   - **benched:** console EOP timings under the §5.3 protocol;
   - **verified:** the console gate for its stage passed.

   A Strix lab result reaches parity (lab) at most.
3. **A model package is a recipe.** It picks one provider per interface, and B4 assembles it statically at build time. `manifest.json` lists the interface-to-kernel bindings. There is no run-time dispatch layer, because at one row every extra launch costs real time (SPEC fact 5, measured on gfx1151; A4 measures the Bonaire per-dispatch cost).
4. **Gate criteria are committed before the run and never edited to pass.** Commit each criterion with its run card or manifest before the run.
   - **Token identity** applies where the arithmetic is unchanged: an exact repack, or the unchanged Garlic control against its Orbis golden trace.
   - **Token agreement plus the declared fidelity tolerance** applies where the summation order changes, as with the LUT kernel against (a'). Report where the tokens first leave the reference, request by request. Never call them identical when they are not.

### 4.4 Waits on the console (Claude Code runs it; you supply the drop and read the results)

A1 identity, then A2 execution core, then A3 capacity, then A4 route and dispatch, then A5 coherence, reset and clocks, then STAGE 0 MTP off and on. After that comes M1, the kernel lab on repacked 9B bytes (needs A4 + B3 + B4), then STAGE 1, 2 and 3, then E1-E6 (00 §3.2; E7 is struck by R-1). The run order and drops are in §5.5.

### 4.5 Orderings you must not break (00 §3.4, abbreviated)

1. Trust no ledger or GPU timing before A1.
2. No console kernel number before A2 round-trips an unchanged Garlic kernel.
3. No model above about 4 GiB GPU-resident before A3.
4. No design A/B/C choice and no loader patch before A4.
5. No submission-size or timeout change before A5's reset test.
6. No tok/s comparison before A5's clock check.
7. No kernel on real bytes before B0 (R1, R2).
8. No GGUF-sourced plugin meeting Garlic-derived grouped kernels before B1's convention table, sign placement included.
9. M1 before Stage 1 integration and before locking (b)'s chunk sizes.
10. One variable per rung.
11. Per-dispatch profiles before fusion.
12. MTP only after that model's R5.
13. The governor and its lease before any unattended run.

---

## 5. The console interface

Claude Code operates the console: exploit/HEN, the Orbis-side runs, kexec, USB writes, every reboot. You never contact the console. Your side of the interface is a **console drop** of deliverables and a **results format**. The operator's side is executing the drop's run cards and returning the result directories untouched.

### 5.1 Deliverables in each console drop

| Deliverable | Form |
|---|---|
| `diag`, `serve`, governor, harness | Flake outputs built on BUILD_HOST for Jaguar (`-march=btver2`). Also a self-contained tarball `bonaire-console-<rev>.tar.zst` (binaries, run cards, prompt sets, `SHA256SUMS`) for when `nix copy` to the console is not available. Proposed install path on the console: `/var/lib/bonaire/` |
| Kernel bundles | `kernels.bin` plus manifest per family; the runtime refuses any bundle whose hash or descriptors do not match the manifest |
| Model packages | Package folders from the pipeline, plus `manifest.json` (source pin, file sha256, decoded-tensor digests, ledger). Weights move by rsync, never through git |
| Orbis instrumentation | `garlic-server-instr.pkg` (fPKG) with the control weights `qwen3.5-9b-q4s.bin` and `qwen3.5-9b-mtp.bin`, all with sha256 |
| Run cards | One per probe and stage in `qualification/run-cards/`: exact command lines, `safe` or `disruptive` marking, expected outputs, abort conditions, and the gate it settles, with the criterion committed before the run (§4.3) |
| Prompt sets | Token-ID files and their hashes, per model family |

On the console, every engine command runs as `~/.local/bin/runtime-test --allow-render /dev/dri/renderD128 -- <command>`, the form PR #819 already uses. The wrapper does not contain a GPU-wide hang, so the run cards order disruptive probes last.

**Exit codes for every console command:** 0 gate passed; 10 gate failed (a valid measurement); 20 infrastructure error; 30 unsupported capability (explicit, never a silent CPU fallback); 40 stopped by the governor.

**Abort rule for the operator:** stop the session, collect and report on any of these: an amdgpu ring timeout or GPU reset in `dmesg` outside the reset probe, governor level 3 or higher, a mismatched hash, or exit code 20. Never retry a hang-inducing step without a new drop.

### 5.2 Diagnostic ladder

| Probe | Gate (00 §3.2) | Measures and checks | Class |
|---|---|---|---|
| `identity` | A1 | Board line, `active_cu_number`, `Detected VRAM`, GTT total, MemTotal, `/proc/cmdline`, MTRR/PAT, AHCI DMA bits, idle `mem_info_vram_used`, `ps4_fan` and `k10temp` readable, kernel release. Checks MemTotal within ±10 MiB of the model (7789.2 MiB at c=128; 3883.2 at c=4096), GTT total = `pages_limit` × 4096, EOP tick = 100 MHz against `CLOCK_MONOTONIC` | safe |
| `selftest` | A2 | Unchanged Garlic `copy_f32`, `rmsnorm`, then a q4s matvec, bit-correct against CPU. Garlic's 16,384-element chained-add self-test, including the second submission after the CPU rewrites the same addresses. Deliberately different CPU and GPU addresses | safe |
| `clocks` | A5 (P4b, P4c) | SCLK from a dependent `v_add_f32` chain cross-checked with `s_memtime` (800 MHz ±3%); MCLK proxy from read-sum bandwidth. Run before and after every benchmark case too | safe |
| `capacity` | A3 | 256 MiB USWC BOs up to 6.9 GiB, CPU-written, GPU-checksummed under background load: no OOM, no TTM swapout, no reset, `MemAvailable` ≥ 128 MiB at high water. Records O. In config V: fill VRAM to c − 64 MiB and checksum | safe, heavy |
| `coherence` | A5 (P3a) | 1000 randomized CPU-write → GPU-XOR → CPU-read rounds per BO type, zero mismatches; records the minimal flush sequence | safe |
| `route` | A4 | Read-sum (dword, dwordx4), copy, weight-shaped streams, Garlic `swar` matvec at 9B shapes and the PTQ1_0 GEMV once B3 exists. Run over VRAM, USWC GTT, cached GTT and userptr, with working sets of at least 1 GiB, EOP-timed. VRAM read ≥ 120 GB/s; the USWC/VRAM ratio selects design A (≥ 0.85), B (0.5-0.85) or C (< 0.5). Also run Scottcjn's `t_vrambw` unchanged as the cross-check | safe, heavy |
| `dispatch` | A4 | 500-1000 dispatches per token in one IB, each within the A4 per-dispatch threshold in 00 §3.2 | safe |
| `submissions` | A5 (P3b) | 10^5 GFX-ring submissions with no timeout | safe |
| `reset` | A5 (P3c) | No-op IBs at 0.5×, 1× and 1.5× the job timeout. Passes if reset recovers, carveout contents are intact and mappings are rebuilt. Only this result unlocks longer chains or a raised GFX timeout | **disruptive**: last in its power cycle |
| `kernel-lab` | M1 | PTQ1_0 (a'), (b) and hybrid on real repacked 9B bytes, against Garlic q4s/q3s at identical shapes, N = 1..4; LDS physical-size probe; conflict cost; overlap coefficient k (11 §8) | safe, heavy |

### 5.3 Benchmark protocol (fixed once, reused for every model)

- **Prompts.** Fixed token-ID prompts per model family at three context classes: short, about 4K and about 16K total context. Garlic's `kv_case` (G `chat/main.c` L790-L800) is a ready deterministic generator for the 16K needle prompt. Store token IDs, not text, so neither side's tokenizer enters the comparison.
- **Generation.** Fixed `max_new` with stop tokens disabled for timing cases. Greedy (temperature 0). Fixed seed.
- **Per case, record:**
  - prefill tok/s and decode tok/s;
  - MTP off, then on, with cycles, proposed, kept and the acceptance rate (Garlic's `spec_stats` counters);
  - peak memory: `MemAvailable` floor, peak `mem_info_gtt_used`/`mem_info_vram_used`, and process `VmHWM`;
  - GPU clock: `clocks` probe before and after;
  - temperature: governor log for the whole case.
- **Parity.**
  - Greedy token IDs and logits against the reference: the Orbis golden trace for the control; NP64 and Prism for everything else.
  - For each generated position and the last prompt position, keep the sha256 of the full F32 logit row plus the top-64 (id, value) pairs.
  - For the control the expectation is **bit identity**: same ISA, kernels, weights and inputs. On a digest mismatch, dump the full rows at the first divergent position.
  - For the other models, keep full rows at a fixed set of teacher-forced positions for KL and top-1 against B2's references.
- **Identity.**
  - Hashes for the runtime (binary or store path), `kernels.bin` (plus `.text`), `model.idx` and the weights, the prompt set and the engine commit.
  - The settings: KV codec, context cap, MTP, tokens per submission.
- **Profile mode.** Per-dispatch EOP timestamps go in separate runs, never mixed with tok/s timing.
- **Optional comparison point** (the owner asked to keep it, 00 §7 item 23): Prism llama.cpp at `43f31f4`, built for Jaguar with Vulkan, running on the console's PS4 Mesa. It is a benchmark target only, never the product.

### 5.4 Orbis instrumentation build (part of step 1)

- **Base.** Garlic Server from the Fanom2813 fork at `0dbdb78`, built with `python build_chat.py --server`. It needs the OpenOrbis PS4 Toolchain, Zig and PkgTool, per `build.py`. Build it on BUILD_HOST under `/tmp`. The weights stay in `/data` rather than inside the package, and greedy decoding is already the `temperature == 0` path in `engine_run`.
- **Patches, kept as a GPL patch series in `orbis/garlic-instr/`:**
  1. At load, log the sha256 of `kernels.bin`, `model.idx`, `mtp.idx` and the weights file, plus the firmware version.
  2. GRW1 flag bits: return per-position logit digests and top-k; dump full rows at requested positions to `/data/garlic_instr/<run>/`; MTP on or off per request (instead of the global `/data/garlic_spec.txt`); stop tokens off; a profile mode with an EOP timestamp after every dispatch.
  3. A `max_seq` override, so Orbis and Linux run the same KV cap. The attention split may depend on capacity, and bit identity needs the same layout.
  4. The same SCLK probe kernel as `diag clocks`, dispatched before and after each case.
  5. SoC temperature in the log, if the OpenOrbis libkernel exposes it; otherwise record `unavailable`.
- **Control weights.**
  - Extract `qwen3.5-9b-q4s.bin` and `qwen3.5-9b-mtp.bin` from `Garlic-LLM-1.19.pkg` (HF `garlic-llm/garlic-llm-ps4@b822be026e37053bf2000ff31a759028e650f59b`, 5,662,572,544 B) with PkgTool on Strix.
  - Gate: the q4s file is 4,641,752,088 B, and its tensor offsets agree with G's `chat/assets_9b/model.idx` (sha256 `a941bdaf4d031af36f8010aa5e56ab9f9991785401c64519f2f53f5d2d880295`).
  - If either check fails, stop and report (decision D4). The same bytes go to Orbis `/data` and to the Linux USB root; both sides log the hashes.

### 5.5 Run order on ps4-dummy

**The same-boot A/B.** Linux is reached only from an exploited Orbis session. So one power cycle can run Garlic on Orbis, then kexec into NixOS, then run the port, on the same console with the same model hash. Kexec is one-way within a cycle, so Orbis always comes first. Every Linux timing compared against Orbis starts with an Orbis timing pass in the same power cycle. Token identity needs only the same console, weights and settings.

The table orders work by gate. The operator may split or merge cycles.

| Cycle | Needs from you | Orbis part | Linux part (boot config) | Gates settled |
|---|---|---|---|---|
| C1 | Drop v1: `identity`, `selftest`, `clocks`, `capacity`, `coherence`, governor/logger. Orbis instr fPKG + control weights + prompt sets | Firmware identity; golden traces at short and 4K, MTP off then on; pull `/data/garlic_instr/` | As shipped (c=128, `pages_limit=1900544`): `identity`, `selftest`, `clocks`, `coherence`, `capacity` | A1, A2, A3, A5 coherence and clocks |
| C2 | Drop v2: engine with the control package (STAGE 0), `route`, `dispatch`, `submissions`. Config V from the boot thread | Timing pass at the cap V can hold (TQ KV, 8K) | Config V: `identity`, `selftest`, `route` (V half), `dispatch`, `submissions`, STAGE 0 MTP off, then on | A4 V half, STAGE 0 first light |
| C3 | Same drop | Timing pass at 16K | Config G: `route` (G half, then design A/B/C), STAGE 0 at 16K | A4 design choice, V vs G per-pass matrix time within 3% |
| C4 | Same drop | None needed | `reset` last | A5 reset; unlocks the chain-length or timeout decision |
| C5 | Drop v3: `kernel-lab` + B3 kernels + repacked Ternary-Bonsai-2-9B | None | Config V | M1 |
| C6 onward | Stage packages | None, or a Garlic timing pass for platform factors | V, then G | STAGES 1-3, then E1-E6; thermal T-gates alongside |

If config V is not available yet, run STAGE 0 in config G at the same cap, label it as such, and keep the V/G comparison open.

**STAGE 0 gates** (00 §3.2):
- greedy tokens identical to the Orbis golden trace on the same console;
- pass time within 5% of the Orbis log at matching rows;
- 17-25 tok/s at short context with MTP off;
- V vs G per-pass matrix time within 3%.

**Thermal T-gates** (00 §3.2 last row; 10 §10-§11) involve hardware work (repaste, thermocouple, metered plug). That is Tom's and the operator's job; you supply the governor and logger.

**Per-unit repeats.** The Slim does not qualify the classics. On each CUH-1000, repeat A1, A3, A4 (VRAM read and USWC/VRAM ratio), A5 (clocks) and T1-T4. The CU count can differ (16 vs 18), so rescale ALU-side targets by unit.

### 5.6 Results format (plain files)

One directory per run: `qualification/runs/<unit>/<run-id>/`, where `run-id` = `<UTC timestamp>-<stage or probe>-<orbis|linux>`.

| File | Contents |
|---|---|
| `run.json` | Schema version. Unit: hostname, CUH model, southbridge, firmware, `active_cu_number`, boot config V or G, `/proc/cmdline`, kernel release. Platform. Engine commit, runtime hash, `kernels.bin` and `.text` hashes, model-package hashes, prompt-set hash. Settings: KV codec, context cap, MTP, tokens per submission, temperature, seed. Probe or stage name, exit code, gate verdict. Write it first, so a crash still leaves identity |
| `bench.jsonl` | One line per case: prompt id, context class, prompt and generated token counts, prefill and decode tok/s, MTP counters and acceptance, peak memory fields, SCLK before and after, GPU-busy vs wall split |
| `telemetry.csv` | Governor samples: both temperature sensors, governor level, MemAvailable, GTT/VRAM used, dying cgroups |
| `parity/` | `tokens.<prompt>.u32`, `digests.<prompt>.jsonl` (position, logit sha256, top-64), `parity.json` (first divergence, top-1 agreement, max abs diff, KL vs reference), full rows `logits.<prompt>.<pos>.f32.zst` only where §5.3 asks for them |
| `dispatch.<prompt>.csv` | Profile mode only: kernel symbol, layer, start and end ticks at 100 MHz |
| `probe.json` | Diagnostic-ladder probes: measured values and their thresholds |
| `dmesg.txt`, `meminfo.before`, `meminfo.after` | Collected by the runner |

No serial numbers, MACs or IP addresses in committed results; those stay in the operator's private receipt. Never commit weights. Keep full logit rows to the fixed position set.

### 5.7 What comes back from the operator

- The run directories, untouched.
- The Orbis-side `/data/garlic_instr/` files, pulled over FTP.
- Boot logs.
- An `operator.jsonl` per cycle: steps taken, deviations from the run card, observations such as a hard power-off, display messages or fan noise.
- Identity facts for `run.json`: CUH, southbridge, firmware.

You then ingest the results, update the gates in `STATUS.md`, and prepare the next drop.

---

## 6. Model ladder to step 3

### 6.1 Text packages

| Package | Role | Source (pin) | Numerics | Stage and gate |
|---|---|---|---|---|
| `garlic-qwen35-9b-control` | Parity floor; **control only, never served** (its weights are Garlic's own RTN requantization) | Weights from `Garlic-LLM-1.19.pkg` (§5.4); GU `e8263d9` `kernels.bin` `5e06cd28…` (byte-identical in G `0dbdb78`) | Orbis numerics unchanged: TQ4 KV, int8 activations, Q3/Q4 SWAR | STAGE 0 (§5.5) |
| `ternary-bonsai-2-9b` | First published-precision model; first usable appliance | `prism-ml/Ternary-Bonsai-2-9B-gguf@82265ccc78ddaac4700286a35e9badcc32376dd9`, PTQ1_0 | FP16 KV, FP32 DeltaNet state, 16K floor, signed FWHT block 4096, separate F32 alpha/beta, full 248,320-row head | STAGE 1: R1-R5 pass (top-1 ≥ 99%, KL ≤ Prism's own spread); decode 17-22 tok/s at 16K at first light and 25-37 after main kernel work; 8 × 16K sessions in config G without contamination |
| `ornith-1.5-9b` | Plugin repeatability test | `ornith-ai/Ornith-1.5-9B-GGUF@abdd624b12ebf020b767fff532ff44fe552b28c3`, official Q4_K_M; there is no Unsloth quant | FP16 KV, FP32 state | STAGE 2: R3-R5; 13-19 tok/s at 16K; **no change to device core or pipeline code**, only descriptor, convention rows and kernel keys |
| `bonsai-2.5-27b` | Headline text model | `prism-ml/Ternary-Bonsai-2.5-27B-GGUF@28a7093cc25bc151cc2b284c5570f12ce343fdcf`, PTQ1_0, file sha256 `929560ec9d37cf3cadd4b00cc87b51c570082a628dd830b4692dc0b2ed18dbbe` | FP16 KV, FP32 state, 16K, config G, embedding resident first | STAGE 3: ratio-6 attention writes all 6 heads per KV read; 64-layer R3-R5; 16K state allocated and touched within margin; 10-15 tok/s at 16K after main work |

After those come E1-E6 (00 §3.2): residual fusion, MTP per model, prefill paths and prefix reuse, 24K, shared-prefix branching, Strix prefill handoff. E7, the 32K two-node split, is struck by R-1. 24K (E4) is the single-console ceiling. The three all-in optimisations are 00 §4: the LUT/hybrid PTQ1_0 kernel on one exact repack; profile-guided fusion; and state discipline. Ornith-1.5-35B-A3B is excluded; no published quant fits.

**Inkling 2 Mini does not fit one console, so it is not on the roster (R-1).** A smaller model or a smaller published quant comes later; Tom expects more quantization.
- **Model.** `thinkingmachines/Inkling-2-Mini`, Apache-2.0. MoE with 26.4B parameters, 3.4B active, 128 experts with 8 selected. 24 physical layers, of which the middle 12 are repeated three times (`MODELS.md` L171).
- **Quants.** Unsloth `unsloth/Inkling-2-Mini-GGUF@8078d149286eec7193795413b9e0643da6d11fa1`, checked 27 Nov. The smallest file is UD-IQ1_S at 7.23 GiB, then IQ1_M 7.47, IQ2_XXS 7.90, Q2_K_XL 8.51, and Q3_K_XL 12.70 (the quant in Tom's post).
- **Why it does not fit.** Every file exceeds the single-console GPU budget before KV and state: about 7.0-7.4 GiB after the OS (10 §3). The posted 8 GB run keeps half the layers' experts in the PC's separate system RAM. A PS4 has no separate pool: CPU and GPU share the same 8 GB.
- **Reopen only if** a published quant leaves room on one console for 16K FP16 KV, state and workspace. Check that against the ledger in 10 §3.

### 6.2 Speech packages (after the text ladder)

`AUDIO-ROSTER.md` (L7, L78) and `AFTERNOON.md` keep speech off the text critical path: prepare recipes and fixtures alongside, execute after. Nothing in the docs makes text depend on speech. The first speech package should follow STAGE 1, because it reuses the engine, the pipeline and FP16-KV attention.

**What the docs settle.**
- Artifacts are pinned in `QWEN3-AUDIO.md` (L31, L48-L73).
- Rule (`QWEN3-AUDIO.md` L152): "preserve original 1.7B quality as the reference; never silently replace it with 0.6B or Q4 to make a fit claim."
- No canonical size is chosen yet (decision D7).

**STT: Qwen3-ASR.**
- Original checkpoints: `Qwen/Qwen3-ASR-1.7B@7278e1e70fe206f11671096ffdd38061171dd6e5` and `Qwen/Qwen3-ASR-0.6B@5eb144179a02acc5e5ba31e748d22b0cf3e303b0`.
- Unsloth GGUF: `unslothai/Qwen3-ASR-1.7B-GGUF@1431d09faeae0a214b46e4f3f74f7569c8e69ea4` and `…-0.6B-GGUF@9045ad9c16021af1f08a4862a9a13d56177eec24`. Each is a text model plus an mmproj (audio tower and projector), offered in BF16 and Q8.
- Graph: 128-bin log-mel on the CPU, three stride-2 Conv2D + GELU, a windowed audio transformer and projector, an audio-prefix splice, then a 28-layer dense Qwen3 decoder (GQA, 8 KV heads, head dim 128).

**TTS: Qwen3-TTS-12Hz.**
- Checkpoints: `-0.6B-CustomVoice@85e237c12c027371202489a0ec509ded67b5e4b5`, `-0.6B-Base@5d83992436eae1d760afd27aff78a71d676296fc`, `-1.7B-CustomVoice@0c0e3051f131929182e2c023b9537f8b1c68adfe`, `-1.7B-Base@fd4b254389122332181a7c3db7f27e918eec64e3`. Codec: `Qwen/Qwen3-TTS-Tokenizer-12Hz@7dd38ad4e9bad454aae9cd937d0cd577604fe229`, F32.
- There is no Unsloth export. The only GGUF is third-party: `Serveurperso/Qwen3-TTS-GGUF@b7ee2e8c7459c3bea99da23e3d178125a7d1713c`.
- Graph: a 28-layer talker (codebook 0); a 5-layer predictor run fifteen times per frame; a codec of RVQ, causal conv, a sliding-window transformer, ConvNeXt upsamplers, and a DAC/Snake/transposed-conv decoder to 24 kHz. Realtime needs 12.5 frames/s.

**Porting under the same engine.**
- *Reused:* the device runtime, package pipeline and attention kernels at new shapes (dense, not hybrid).
- *New kernel keys:* BF16 → F32 widening GEMV (exact, so no new quantization), Conv2D/im2col + GELU, Snake, transposed conv/col2im, the sliding-window attention mask, and RVQ gather. Q8_0 already exists from the MTP work.
- *CPU side (Jaguar):* PCM/resample, log-mel, BPE and prompt framing; Gufo's CPU code can be reused. Precompute speaker and reference encoders on Strix.
- *Oracles:*
  - the original-precision models served by the fleet's Gufo on Strix;
  - stage dumps from `ServeurpersoCom/qwenasr.cpp@1680f455c20712d2fe3c4284ee412ed457ca42c8` and `ServeurpersoCom/qwentts.cpp@2edb35f87b709a070b2d5379f77e5c52a1daa585`;
  - the pure-C CPU oracle `antirez/qwen-asr@924694251d9e0f18e5d86bbd06aa3ab5f870002d`.
- *Console comparison point:* the GGML Vulkan route on PS4 Mesa.
- *Gates:* WER/CER against the Strix original on matched clips; complete intelligible waveforms; RTF; peak memory (`AUDIO-ROSTER.md` trial plan). The throughput envelopes in `SPEECH-THROUGHPUT.md` are INFERRED.
- *Kept on the roster but not canonical:* Garlic's own Parakeet + Chatterbox (the existing Orbis speech baseline) and LFM3-Audio-2B.

### 6.3 Step 3: one canonical package per feature, roles across the two classics

Proposed defaults, settled by measurement and decision D8:

| Feature | Canonical package (default) | Node |
|---|---|---|
| text | `bonsai-2.5-27b` at 16K | Classic A, exclusively; its 6.7-6.9 GiB GPU need leaves no room for co-residents |
| code | Decided after STAGE 2 between `ornith-1.5-9b` and `ternary-bonsai-2-9b`, by measured quality and tok/s | Classic B |
| stt | `qwen3-asr` (size per D7) | Classic B |
| tts | `qwen3-tts` (size and variant per D7) | Classic B |

- **Classic B co-residency** is decided by each package's ledger against the measured `MemTotal - O`. If they do not all fit, packages role-switch: drain, then fence, then release, then load.
- **Serving.** Each node runs a non-HIP Gufo build with this repo's extension, and exposes the Gufo API over Ethernet. Fleet routing to the nodes stays with the fleet.
- **Independent nodes.** Each classic runs its own packages whole. No model is ever split across consoles (R-1).

---

## 7. Open owner decisions (default in bold; none blocks work before its gate)

| # | Decision | Default |
|---|---|---|
| D1 | Engine repo: owner, name, visibility, license | **Private `mecattaf/bonaire-engine`, GPL-3.0; local `/tmp` repo plus bundles until Tom creates it** |
| D2 | Boot-config deltas for PR #819: config V (`vram.txt=4096`), `radeon.dpm=0 amdgpu.dpm=0`, the image for ps4-dummy's southbridge, direct link with no internet path for Orbis | **Ask the boot thread for all four before C2; run C1 on the shipped image** |
| D3 | Garlic source | **Settled by Tom (Message 5): upstream GU `e8263d9` is the primary reference** for the Qwen 9B engine, kernels, numerics and API. Fork G `0dbdb78` is a donor: the headless Garlic Server that hosts the Orbis instrumentation build, `/v1/raw`, Maple `mv_t1`, `mp_mark`/`mp_lab`, prefix snapshots. Its Qwen path is upstream's (identical `kernels.bin`). If the instr build moves to upstream itself, it needs a headless start (GARLIC.md conclusion 5) |
| D4 | Control weights source | **Extract from `Garlic-LLM-1.19.pkg`**; if the size or index check fails, the operator pulls the installed files from the console. Never requantize |
| D5 | Serving Garlic's RTN 9B as a product | **No; control only** |
| D6 | 00 §3.4 item 16 list: int8 activations for batched paths, the 9B MTP source, the Strix prefill handoff, Ornith via Garlic's requantizing converter, and accepting FP32-reassociation equality (not bit identity) for the LUT kernel | **No int8, no handoff, official Ornith Q4_K_M with K-quant kernels, MTP off until E2. Treat the LUT's reduction order as an equivalent operation gated by R3/R5.** B2 prices each one in KL before Tom decides |
| D7 | Canonical speech sizes and sources | **STT: Qwen3-ASR-1.7B through the Unsloth GGUF (BF16 reference, Q8 where co-residency needs it). TTS: Qwen3-TTS-12Hz-0.6B-CustomVoice, official BF16 + F32 codec, with 1.7B as the quality reference.** The third-party Serveurperso Q8 talker is outside "Unsloth else official", so it needs Tom's approval |
| D8 | Role assignment across the two classics, and which 9B is "code" | **The §6.3 table; choose "code" after STAGE 2** |
| D9 | 32K two-node split (E7) | **Struck by R-1.** No model is split across consoles; 32K is out of scope |
| D10 | Gufo host revision for the console provider | **Pin `gufo-org/gufo@9faf2a84717aeb80930f9305f675f3c0c8dd3f40` (extension API 0.3), HIP off, static extension.** The local `/path/to/gufo` is at `12effe36` without `include/gufo/ext/`; the tree is on branch `origin/model-extensions` |
| D11 | Disruptive tests on the borrowed Slim: the `reset` probe, and the `liverpool_smu_mempstate` trial that 00 allows on the Slim only, with rollback | **Run `reset` (A5 needs it); no mempstate trial without Tom's approval** |

---

## 8. First actions on turn one

1. **Read, in order:**
   - this file;
   - `bonsai-feasibility/00-FEASIBILITY.md` §3, §4 and §5 (R10);
   - `bonsai-feasibility/11-EXECUTION-PERFORMANCE.md` §1, §4, §5, §10 and §11;
   - `bonsai-feasibility/10-CAPACITY-PLATFORM-ENVELOPE.md` §7-§9;
   - `PARALLEL-LINUX.md` (the shared contract table: PKRN, buffer, dispatch and fixture records);
   - `ORBIS-DEPENDENCIES.md` (native → Linux table);
   - `BONSAI-REPO-CONTRACT.md` (change map and numerical traps).
2. **Check or re-clone the pins.** For each clone in Appendix A, run `git -C /tmp/bonsai-feas/<dir> rev-parse HEAD` and compare it with the pin. `/tmp` is ephemeral, so if one is missing, `git clone` the URL into `/tmp/bonaire-src/<dir>` and `git checkout <pin>`. Clone upstream Garlic (`leonardo-alegria/garlic-llm@e8263d9`), FastFlowLM and Gufo `9faf2a8` fresh.
3. **Start the repo:** `gh repo view mecattaf/bonaire-engine` (in case Tom created it), else `git init /tmp/bonaire-engine`. Add the §3 skeleton, `NOTICE`, a `pins.json` of Appendix A, and `STATUS.md`.
4. **Stage on Strix.**
   - Run `rsync -a /tmp/bonaire-engine/ BUILD_HOST:/tmp/bonaire-engine/`. Strix's `/` and `/tmp` are a RAM disk wiped at boot; `/nix` is on disk.
   - Then run `fleet-exec BUILD_HOST --cwd /tmp/bonaire-engine -- df -h /nix` before any `nix build`, and stop if it shows under 25 GB free.
   - The pinned clang is `/nix/store/546z2n8r63az6sbi68gddc9pz62p7mxa-clang-21.1.8/bin/clang` on BUILD_HOST. Confirm it exists there and pin it in the flake.
5. **First code, in parallel:**
   - Kernel package tooling (§4.2 first row) against the control bundle: the quickest real gate and the base of everything else.
   - B0's R0 identity tables, from HTTP range reads.
   - The device runtime skeleton with IB-byte tests.
   - The Orbis instrumentation patch series and the OpenOrbis build on Strix.
6. **Push or bundle at the first stopping point (§10).** Drop v1 (§5.5, C1) is the first deliverable the operator can use.

---

## 9. Rules and traps

**Tom's rulings on numerics.**
- No further quantization of Bonsai, weights or KV.
- FP16 KV and FP32 DeltaNet state for every Bonsai and Ornith stage.
- A 16K context floor.
- Headless NixOS with Orbis inactive (dual boot is fine).
- Prefer Unsloth quants, except for Bonsai; use the official file when no Unsloth quant exists (there is none for Ornith-1.5-9B).
- 80/20, with one to three all-in optimisations.
- Model divergence is repeatable work, so models arrive as plugins.
- The Garlic control keeps Orbis numerics, so that only the platform changes.

**Hardware.**
- Now: one PS4 Slim, ps4-dummy, borrowed.
- Later: two classic CUH-1000-series consoles (Aeolia), the permanent fleet nodes.
- The Slim does not qualify the classics; see the per-unit repeats in §5.5.
- Firmware must never update. The console stays off the internet; that is the operator's job, but never design anything that needs the console online.
- **Exploit routes by firmware.** These are the operator's to run. Record which route each unit used in `run.json`.
  - PPPwn over Ethernet works up to 11.00.
  - For 13.52, 14.00 and 14.02 there is an offline browser jailbreak host: `X-F1REBALL-X/ps4-jb` @`9cba392a`, AGPL-3.0, created 2 Nov, Afterglow + GoldHEN 2.4b18.14. It is a static page served on the isolated network and opened in the PS4 browser. It is third-party exploit code: pin it, and read the host code before serving it.
  - Garlic's README lists firmware up to 14.00; 14.02 is not listed. The Orbis reference needs a firmware Garlic supports, so check the console's firmware against that list before C1.

**Port details.**
- **GFX ring only.** Never mix in compute-ring work; the compute ring is an experiment.
- **Submission cap.** At most 10 tokens, or about 0.5 s of GPU work, per submission until A5's reset test passes. The amdgpu job timeout is 2 s, and Garlic's 40-token chain takes 1904 ms. Raise the GFX timeout (`amdgpu.lockup_timeout`, boot-time only) only after reset recovery is proven.
- **Kernel arguments go on the first line of the loader's `bootargs.txt`.** NixOS `boot.kernelParams` does not reach this kernel.
- **Mask `serial-getty@ttyS0`** (memory leak; already done in PR #819).
- **Host code:** build for Jaguar with `-march=btver2`, never `-march=native` on Strix. No AVX2, FMA, BMI2 or AVX-512. Scan the binaries for those instructions, and run host tests under QEMU user mode with a CPU model that lacks them.
- **Kernels:**
  - pinned clang 21.1.8, `-mcpu=bonaire` (`gfx704`, not gfx701), `-O3 -ffast-math`, `-flat-for-global` and `-enable-ds128` both disabled;
  - inspect the `.s`, because ROCm LLVM refuses to disassemble gfx7;
  - reject scratch;
  - keep the six-user-SGPR ABI with kernarg at SGPR4, and 256-byte entry alignment;
  - pin the compiler in the manifest, since newer compilers can silently compile wrong numbers (R25).
- **R10, the sign-fold trap.** Prism feeds alpha/beta the unrotated, unsigned normed input. Folding Hadamard signs into the attn-norm weight silently flips those F32 gates. Default: apply the signs in the FWHT prologue. If you fold, flip the alpha/beta columns too. FFN gate/up and the head may fold freely.
- **Conventions (R11, R12).**
  - GGUF stores V heads tiled; apply the permutation once, to V/z/alpha/beta/A/dt/conv/state/out.
  - Norms are already 1+w and `ssm_a` is already -exp; never fold twice.
  - Adopt Prism's L2 norm, `1/max(sqrt,eps)`, not Garlic's `rsq(sum+1e-6)`.
- **PTQ1_0 is not Maple TQ1_0.**
  - Layout: 28 B per 128 weights, made of 24 low-trit bytes, 2 tail-trit bytes and an FP16 scale last.
  - Element order runs in 16-byte, 8-byte and 2-byte stages.
  - Decode FP16 subnormals correctly; Garlic's `h2f` flushes them.
- **Ratio-6 attention.** Widening `GQ_MAX` leaves 2 heads unwritten; write a new schedule. Garlic's 32-bit `full_mask` cannot represent 64 layers.
- **F32 gate GEMV.** Parakeet's `mm_f32t` gives zero tiles at 32 or 48 rows; add a guarded small-row path.
- **References.** Prism CPU is not an FP32-activation reference (its `vec_dot_type` is Q8_0). Use NP64, plus Prism Vulkan with `GGML_VK_DISABLE_INTEGER_DOT_PRODUCT` set. Do not copy Maple's F32→F16 router cast.
- **Memory.**
  - CPU-written weight BOs must request `AMDGPU_GEM_CREATE_CPU_GTT_USWC` themselves; the auto-USWC rule covers only `NO_CPU_ACCESS` VRAM-preferred BOs.
  - Never put weights or state in snooped GTT or userptr (18 GB/s on the Pro).
  - Keep BOs at 256 MiB or less; the largest Bonsai tensor is 265.2 MiB, so split it or allow one 266 MiB BO.
  - Never `O_DIRECT` into a GEM mmap.
  - No `amdgpu.gttsize`.
- **Runtime gate.** The runtime refuses to start if `mem_info_gtt_total` differs from the expected `pages_limit`, or if the package ledger exceeds `MemTotal - O`.
- **Strix is never a performance proxy**, and never the target of hand-built PM4.
- **Licence.** Garlic is GPLv3: keep Garlic-derived code GPL-compatible and record every donor's revision, notice and patch purpose.

**Provenance states.** In `STATUS.md` and in reports, use the §4.3 ladder (harvested → builds → parity → benched → verified) and say where each rung was shown, lab or console. A gate passed on Strix never stands in for one on the console. Interface names, recipes and pre-committed gate criteria are also in §4.3.

**Tom's global rules that this work touches:**
- **Location.** Worktrees and clones go under `/tmp`, never in `~/`. Push or bundle at each stopping point.
- **Heavy compute** goes through `fleet-exec BUILD_HOST --cwd <remote checkout> -- …`. Stage the checkout first; the helper copies no credentials. `DORMANT_BUILD_HOST` is dormant: send nothing to it.
- **Builds.** Run `df -h /nix` on the build host before every `nix build`, and stop if it shows under 25 GB free. No builds on the NAS.
- **Isolation.** Runtime-sensitive tests run under `~/.local/bin/runtime-test`, on Strix for the lab and on the console through the operator. Do not suppress coredumps or service failures, and never restart Herdr, the user manager or Gufo.
- **Transcripts.** Never write to chat transcripts, including the prior Codex transcript above.
- **Credentials.** Never put credentials, serial numbers or addresses in the repo.

---

## 10. Stopping points: what to push, what to report

At each stopping point:
- commit and push the branch, or bundle it (§3);
- update `STATUS.md` with the pins and commit, the last passing case per gate with its provenance state, the active experiment, the next exact command and the rollback point;
- report to Tom by gate, never by duration.

| Stop | Contents | Gate evidence |
|---|---|---|
| S1 | Repo skeleton, `pins.json`, kernel package tooling, B0 R0 tables | Control bundle parsed (130 kernels, ABI facts); rebuilt `.s` compared; no FLAT or ds128 |
| S2 | B0 R1/R2 fixtures; B1 descriptor and convention table; device runtime and `diag` (probes for C1) built for Jaguar; governor; harness, prompt sets and results schema; Orbis instr fPKG | R1 0 mismatches; R2 bit-exact; R10 alpha/beta check; IB-byte tests; mock-device result files valid. **Drop v1 ready for C1** |
| S3 | qwen35 engine with the control package; `route`, `dispatch`, `submissions`; control graph in the lab where it runs | Dispatch sequence identical to Garlic's recorded sequence; Garlic's GRW1 host tests pass against the engine; lab control graph against its reference. **Drop v2 ready for C2/C3** |
| S4 | B2 references; B3 PTQ1_0/FWHT/FP16-KV ratio-4 kernels; B4 repack and pipeline for Ternary-Bonsai-2-9B; `kernel-lab` | R3 in the lab at real shapes; repack round trip; ledger. **Drop v3 ready for C5 (M1)** |
| Later | Ornith K-quants (S5); 27B ratio-6 and 64-layer (S6); Gufo provider (S7); speech recipes and fixtures (S8) | Per §6 |

**Final message to Tom:**
- what exists, and its provenance state;
- which drops are ready, and what each needs from the boot thread (D2);
- every owner decision you hit;
- what stayed unverified;
- the exact next command.

Pass along anything the operator must not do. Keep it short and plain, and include no time estimates.

---

## Appendix A: pins and re-clone URLs

Local clones live under `/tmp/bonsai-feas/` (ephemeral). Those marked ✓ were checked at the pin on 27 November 2026.

| Item | URL | Pin | Local |
|---|---|---|---|
| Garlic fork (control, Garlic Server) | https://github.com/Fanom2813/garlic-llm | `0dbdb782c57c2e686d8e2320cbd1dc78231a48ee` | `garlic-llm` ✓ |
| Garlic upstream (**primary reference**) | https://github.com/leonardo-alegria/garlic-llm | `e8263d9cea086297d826092b668d5c86a89a793a` | remote `upstream` in `garlic-llm` ✓ |
| Garlic package (control weights) | https://huggingface.co/garlic-llm/garlic-llm-ps4 | `b822be026e37053bf2000ff31a759028e650f59b` | — |
| Prism llama.cpp | https://github.com/PrismML-Eng/llama.cpp | `43f31f400c66dd44ce52a044119db77c271fed06` | `prism-llama.cpp` ✓ |
| Bonsai 2.5 27B GGUF | https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF | `28a7093cc25bc151cc2b284c5570f12ce343fdcf` | — |
| Bonsai 2.5 MLX (codec oracle) | https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-mlx-2bit | `aa432fd0e17612f6684e728d4d3c42b6656bcabb` | — |
| Ternary-Bonsai-2-9B GGUF | https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf | `82265ccc78ddaac4700286a35e9badcc32376dd9` | — |
| Ornith-1.5-9B GGUF / BF16 | https://huggingface.co/ornith-ai/Ornith-1.5-9B-GGUF / https://huggingface.co/ornith-ai/Ornith-1.5-9B | `abdd624b12ebf020b767fff532ff44fe552b28c3` / `489cb97981b8654bcfcf30ce1f94ed1b62e07b53` | — |
| psX (kernel in the boot images) | https://github.com/meerzulee/linux-psx | `886e35141787c26c2eb5df0558109d3ac35d38ad` | `linux-psx` ✓ |
| Strawberry kernel (source of the study's `K` citations) | https://gitlab.com/rmuxnet/linux | `88f8f4308079fa3b542988816b18f2510ad8ce37` | `rmuxnet-linux` ✓ |
| ps4-linux-loader | https://github.com/ArabPixel/ps4-linux-loader | `de22b91e58ecbb7151cb622047e2786f9a9b9965` | `ps4-linux-loader` ✓ |
| ps4-rocm (pm4bridge, route table) | https://github.com/Scottcjn/ps4-rocm | `dc8658f054ee74992e33fbb001d98e32bf5e8ef9` | `ps4-rocm` ✓ |
| ps4-ai-benchmarks (`t_vrambw`) | https://github.com/Scottcjn/ps4-ai-benchmarks | `c224542c2528f9bff36117d79df7dfe2adde0cbd` | `ps4-ai-benchmarks` ✓ |
| JUPI | https://github.com/kamdog6414/jupi | `e76750add3f25514e75c0a045f67545fa6af9c35` | `jupi` ✓ |
| Raw PM4 libdrm example (Renoir) | https://github.com/allbilly/amdgpu | `d0f11604a305eccc262e05fd60330e85095f941c` | — |
| libdrm | https://gitlab.freedesktop.org/mesa/drm | tag `libdrm-2.4.125` | — |
| Gufo (extension donor) | https://github.com/gufo-org/gufo | `9faf2a84717aeb80930f9305f675f3c0c8dd3f40` | `/path/to/gufo` is `12effe36`, read-only reference |
| FastFlowLM | https://github.com/ROCm/FastFlowLM | `c0d6198c38d107b42ab5f2896979ea0e8497dac6` | — |
| Strixflerp | https://github.com/TheBeaninator/strixflerp | `229b1538b8354ef61af62d571bb32fa5a024f09e` | `strixflerp` ✓ |
| Boot prep (PR #819) | https://github.com/mecattaf/dotfiles/pull/819 | `326941685e1fb58938da82341ca357afdb8fc2a7` on `feat/ps4-dummy` | `/tmp/ps4-dummy-dotfiles` ✓, read-only for you |
| shadPS4 / guest tests (optional probe only) | https://github.com/shadps4-emu/shadPS4 / https://github.com/kaaburgh/shadps4-open-test | `340f07801568b0923fd3ffcd4b26374632e37510` / `eb1f2fefb1afc01baa2e2fa15265c81135b1c8e9` | — |
| Speech checkpoints and oracles | see §6.2 | pinned there | — |

## Appendix B: reading map

| Need | Read |
|---|---|
| The plan, gates, risks, consistency resolutions, what was not verified | `bonsai-feasibility/00-FEASIBILITY.md` |
| Capacity ledgers, boot files, buffer classes, load path, timeout sizing, governor | `bonsai-feasibility/10-CAPACITY-PLATFORM-ENVELOPE.md` §3-§11 |
| Roofline, kernel choice, op map, brackets, M1 diagnostic, parity ladder, plugin pipeline | `bonsai-feasibility/11-EXECUTION-PERFORMANCE.md` |
| Garlic 9B execution (dispatch order, PM4, MTP, timings) | `bonsai-feasibility/01-GARLIC-9B-EXECUTION.md` |
| Garlic format, Ornith facts, converter reuse | `bonsai-feasibility/02-GARLIC-9B-FORMAT-LEDGER.md` |
| Bonsai graph and conventions | `bonsai-feasibility/04-BONSAI-REFERENCE.md` |
| Ternary kernels on GCN | `bonsai-feasibility/05-TERNARY-KERNELS-GCN.md` |
| Linux memory path | `bonsai-feasibility/06-LINUX-MEMORY-PATH.md` |
| Thermal | `bonsai-feasibility/07-THERMAL-SUSTAINED.md` |
| Source change map and numerical traps | `BONSAI-REPO-CONTRACT.md` |
| Native → Linux dependency table | `ORBIS-DEPENDENCIES.md`, `DIRECT-DRM.md` |
| Shared PKRN, buffer, dispatch and fixture contract | `PARALLEL-LINUX.md` |
| Layering, packaging, Gufo extension seams, provenance method | `UNIFIED-RUNTIME.md`, `FASTFLOW-DONOR.md`, `GUFO-PLUGIN-DONOR.md`, `STRIXFLERP-NOTE.md`, `METHODOLOGY.md` |
| Strix lab details | `STRIX-LAB.md` |
| Kernel-package vocabulary (§4.3) | `/tmp/bonsai-feas/strixflerp/SPEC.md` §1-§3; `/tmp/bonsai-feas/strixflerp/README.md` "Recipes and their gates", "Cross-engine swaps" |
| Speech | `QWEN3-AUDIO.md` (canonical accounting), `AUDIO-ROSTER.md` (latest roster), `SPEECH-THROUGHPUT.md`, `AUDIO.md` (earlier; defers to QWEN3-AUDIO) |
| Boot images | `/tmp/ps4-dummy-dotfiles/docs/ps4-dummy-install.md`, `/tmp/ps4-dummy-dotfiles/docs/ps4-omarchy-donors.md`, `/tmp/ps4-dummy-dotfiles/docs/ps4-memory-qualification.md`, `/tmp/ps4-dummy-dotfiles/hosts/ps4-dummy/default.nix` |
| Platform and fleet background (older; see §2.5) | `PLATFORM.md`, `FLEET.md`, `LINUX-GPU.md`, `psx-lineage.md`, `MEMORY.md` |
