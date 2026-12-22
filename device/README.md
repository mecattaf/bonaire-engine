# Device boundary

The C device library implements Linux libdrm BOs, explicit CPU mappings and GPU virtual addresses, GFX-ring IB submission, fence retention, cache packets, EOP labels/timestamps, ledger checks and the governor callback. It builds for Jaguar with `-march=btver2`.

`bonaire_device.h` is the runtime boundary. `bnr_query_caps` only queries capabilities. `bnr_device_open` opens a Liverpool render node and creates a context. Submissions require a configured ledger and a live lease callback. Callers supply the exact package budget, expected GTT capacity and measured MemTotal; the OS reserve remains provisional until A3.

BOs carry independent `cpu` and `gpu_va` values. Kernarg pointers, code addresses and EOP destinations use GPU addresses. Cached GTT is restricted to readback. Weight, state, code, argument and IB buffers use explicit USWC GTT or CPU-visible VRAM. Allocation is bounded to 256 MiB per BO; larger tensors must be split. The runtime checks both domain capacity and the physical-memory ledger.

The PM4 builder emits only audited compute SH registers and ordinary GFX-ring packets. It preserves Garlic's six-user-SGPR ABI, kernarg at SGPR4, dispatch group interpretation, CS_PARTIAL_FLUSH and dependent cache invalidation. The initial sequence replaces Sony's opaque default state and invalidates the instruction cache after code upload. Linux owns firmware, GPUVM, TLB/HDP synchronization and context scheduling. No userspace MMIO or compute-ring submission is used.

Every submission validates packet bounds, the permitted register set, scratch prohibition, workgroup dimensions, mandatory dependent barriers, code/argument/readback BO bindings and the final EOP event. Kernel argument pointer fields still require the package's ABI schema; the device layer cannot infer them from ISA. The package loader must verify hashes and descriptor identity before constructing a kernel record.

Submissions accept at most 10 tokens and 500000000 ns of estimated GPU work. Only one fence may be outstanding. Every submitted BO, including the internally allocated command buffer, remains retained until completion is known. BO/device destruction refuses outstanding resources. Timeout or reset poisons the device and blocks new submissions. A later completion query can establish safe release; no automatic context reset, manager restart or model reload occurs.

The real backend accepts only Liverpool PCI IDs 0x9920, 0x9922 and 0x9923, GFX7, advertised GFX ring 0 and a plausible nonzero CU count. Gladius/Neo and Strix are explicitly unsupported. No hand-built PM4 has been submitted to Strix.

The serial `bnr_device_reserve_ib` path also retains one AMDGPU resource list. Only an exact match of the ordered live handles, including the reserved IB, can reuse it. Every submission still validates PM4 and both lease checks, uploads the current IB and retains all resources through fence release. Replacement and retirement of a member destroy the list first. A failed destruction blocks new work and leaves the list available for teardown retry, consistent with [libdrm 2.4.125](https://dri.freedesktop.org/libdrm/libdrm-2.4.125.tar.xz) in `amdgpu/amdgpu_bo.c`. One-shot IB callers keep their original submission path.

[Native Garlic 1.23](https://github.com/leonardo-alegria/garlic-llm/blob/6b7dee70698a2dd21d0e9509316a23bff6e1557c/chat/engine.c#L1294-L1343) submits a command buffer through GNM and waits on an end-of-pipe label. Linux uses explicit BO lists, DRM fences and reset checks. For 41 submissions with unchanged handles, reuse removes 40 list creations and 40 destructions over that interval including teardown. All 41 GPU submissions and waits remain. The saved wall time requires measurement on the console.

`bonaire_mock.h` provides a CPU driver double with distinct GPU VAs, operation fault injection, completion/reset injection and an immutable copy of the last accepted padded IB. It executes no shaders and never qualifies console numerics. The mock tests check complete golden packet arrays, rejected CPU/unlisted addresses, bad resource ABI, allocation rollback, destruction retries, ledger/lease refusal, fence lifetimes, repeated submissions and retained reset evidence.

## Validation

On strix-coordinator, stage this checkout and use the root flake's development shell. The library target is `bonaire_device`; the optional CPU mock target is `bonaire_mock`; `device_test` is registered as `device_mock_and_pm4` when `BUILD_TESTING` is enabled. Execute tests through `/home/tom/.local/bin/runtime-test --` on the execution host.

The first implementation passed the CPU mock tests on Strix after strict C11 compilation with `-Wall -Wextra -Werror -Wpedantic -march=btver2`. This is host/packet evidence, not A2 hardware parity, a calibrated EOP clock or reset-recovery evidence.

## Provenance

- Primary packet/numerics donor: Garlic upstream `e8263d9cea086297d826092b668d5c86a89a793a`, `chat/engine.c`, GPLv3. The packet boundary is re-expressed in bounded C; no Sony default-state blob is included.
- Register offsets: Strawberry Linux `88f8f4308079fa3b542988816b18f2510ad8ce37`, `drivers/gpu/drm/amd/include/asic_reg/gca/gfx_7_2_d.h`.
- Liverpool PCI IDs: linux-psx `886e35141787c26c2eb5df0558109d3ac35d38ad`, `platforms/ps4/patches/7.2-ps4/0011-feat-amdgpu-patches.patch`.
- libdrm: public `libdrm_amdgpu` API. The final shared build shell reports the handoff's pinned 2.4.125; the host compiler reports GCC 15.3.0.
- Scottcjn `ps4-rocm@dc8658f054ee74992e33fbb001d98e32bf5e8ef9` was inspected for packet and route context. Its KFD ring mechanism was not copied.

## Unknowns and proposed defaults

The operator must establish unchanged-kernel A2 output parity, cache/HDP visibility, EOP tick calibration, memory/route behavior and reset recovery on each console. PM4 correctness cannot be established from byte tests alone. The device layer exposes no reset probe, raised timeout, longer submission chain, GPU checksum loader or model schedule by itself; those depend on the diagnostic/package/engine layers and their committed gates.
