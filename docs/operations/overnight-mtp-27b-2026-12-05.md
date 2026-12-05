# Overnight Bonaire MTP and 27B build

Garlic capability parity includes its Qwen3.5-9B MTP path. That was an
implementation gap, not an operator scoping omission. This build adds the
native MTP path and tests it on Strix. It also advances the distinct published
Bonsai 2.5 / Qwen3.8-derived 27B path. Neither new path ran on the PS4 tonight.
The console remained idle after its thermal cutoff, with its factory 80 C
fan target, clocks and existing boot unchanged.

## Qwen3.5-9B MTP implementation

The package now accepts the exact PMTP index and MTP weights explicitly.
It allocates the complete head/cache/workspace before reading weights,
validates the whole file SHA256, and requires actual GPU checksums for both
head/model and draft-table BOs before execution. The original source-file,
memory, thermal-lease and fence-ownership checks remain enforced.

The runtime implements the donor's prompt/head carry, draft, verify, exact
acceptance, recurrent commit and stop handling. The committed model frontier
advances by **accepted drafts + 1**, never all proposed rows. The original
console policy uses K2. A partial failure poisons continuation and retains any
outstanding accepted fence. MTP is opt-in; ordinary scalar execution remains
the default. The strict Orbis-input qualification gate remains intact, and
the Linux source-input trial remains explicitly unqualified. The qualified
MTP path explicitly refuses admission: a main-model Orbis tuning recipe
cannot establish the extra MTP shapes, replay and carry proof.

The full 16K MTP plan requires 3,598,483,456 GTT bytes against the recorded
3,623,415,808-byte usable map: a **24,932,352-byte margin**. VRAM remains
939,524,096 bytes and host accounting is 82,813,976 bytes. The mock allocation
exercises 108 physical BOs and 93 GPU-VA reservations. This fit is a ledger
and host-allocation result, not a physical MTP allocation or sustained-load
measurement on the console.

Validation:

- 264 independent donor trace cases, **84,937 byte-identical dispatches**,
  including kernel identities, geometry and every packed argument byte.
- Original control regression: 182 cases, **132,926 matching dispatches**.
- Eight CPU workgroup-source acceptance tests, including greedy ties,
  rejection/residual sampling, truncated/strided vocabularies, stop/frontier
  handling and confidence-based draft stopping, against an independent
  categorical reference. These use host libm, not GPU fast-math.
- Three further recurrent source tests cover 24 verification fixtures and
  84 prefix-state commits with bitwise equality to ordinary decoding; 60
  wrong-full-commit controls detect rejected proposals entering state.
- 21 host C tests, full static Jaguar instruction audit, offline checks and
  six diagnostic and three control restricted-QEMU tests pass. Failure tests cover governor refusal,
  incorrect acceptance receipts, and real mock-driver accepted-timeout
  ownership that stays poisoned after retirement.

Hosted CI caught missing format arguments in the new receipt identity fields.
They were corrected; format warnings are now fatal, and a real C-plan-to-JSON
contract parses both scalar and MTP output. The corrected Debug build and
21 C tests pass. No warning-bearing binary was released.

[MTP source/build receipts](../../qualification/evidence/2026-12-05/mtp-native/).
The exact canonical GPU kernel bundle remains unchanged; its separately
audited Linux-VM descriptor variant was already preserved in the first trial.

There is **no PS4 MTP throughput result**. The earlier **24.780024 tok/s**
measurement over 256 output tokens remains a non-MTP result. Garlic's
31–39 tok/s MTP claim has not been matched or exceeded by a measured Bonaire
MTP run. Full numerical and thermal admission still require an attended run.
The next comparison uses the [frozen matched-run protocol](../../qualification/mtp-matched-protocol.json).
It requires the same greedy prompt/weights/context, exact generated IDs,
accepted-prefix state, complete decode timing and native governor policy.
The exact MTP data and index have been staged read-only on NAS-backed model
storage; they were not loaded or GPU-verified by the PS4 tonight.

## Bonsai 2.5 / Qwen3.8-derived 27B

The new source-bound 27B slice validates its own 64 layers and 851 tensors;
it does not reuse Garlic's 9B shape. It provides separate PTQ1_0/PQ2_0
embedding and full-vocabulary head consumers with the correct H1024 block
transform, full 248,320-row vocabulary, FP16 KV and FP32 recurrent state.

Both actual published variants pass 14 positive CPU I/O cases and four
negative controls each. Complete head weight decoding has zero bit
mismatches, all greedy/top-10 IDs match, and worst head NMSE is
**8.879926011394808e-14** against the frozen 1e-7 limit. Prepared final-norm
bytes and ordered inverse-transform bits match. Wrong block size, changed
scale, wrong token row and an invalid tied-head alias are rejected. Ten host
tests pass.

These are external-input embedding/head fixtures, not a complete 64-layer
execution, GPU result or 27B throughput benchmark. Source and proof:
[27B implementation](../../engines/bonsai27b/README.md),
[actual receipts](../../qualification/evidence/2026-12-05/bonsai27b/).

## 27B capacity and native configuration

Neither variant fits fully resident in the **current** GPU map. The 16K
precision-preserving plan needs 1,073,741,824 KV bytes, 150,994,944 recurrent
state bytes and 5,898,240 convolution state bytes. Fourteen complete KV-layer
allocations use 896 MiB VRAM, retaining the 64 MiB reserve.

| Full-resident plan | PTQ1_0 | PQ2_0 |
| --- | ---: | ---: |
| Required GTT bytes | 6,345,134,080 | 7,604,654,080 |
| Current usable GTT bytes | 3,623,415,808 | 3,623,415,808 |
| Fits current map | false | false |
| Fits hypothetical 6 GiB usable GTT and physical budget | arithmetic only | false |
| Physical margin with that hypothetical layout | 362,196,992 | -897,323,008 |

The physical arithmetic includes 432 MiB OS, 60 MiB workspace, 8 MiB runtime
auxiliary, 64 MiB host staging and 32 MiB metadata/control reserves. The
published PTQ variant is smaller than PQ2 here; no extra quantization was
introduced.

The exact running-kernel source defaults TTM's page limit to about half of
Linux MemTotal, then snapshots that value into amdgpu's GTT manager at driver
initialization. It has a native `ttm.pages_limit` parameter; the older
`amdgpu.gttsize` override is explicitly deprecated in this version. This is a
configuration candidate to evaluate before adding a streaming runtime.
Changing a parameter after initialization does not resize the existing GTT
manager. A future boot would need fresh queries and actual allocation proof;
6 GiB nominal is not automatically 6 GiB usable after kernel reservations.

No parameter or boot configuration changed. The alternative bounded host/file
streaming layouts remain arithmetic proposals, not implemented inference.
[Exact kernel-source inspection](../../qualification/evidence/2026-12-05/native-gtt-policy/source-inspection.json).

## Ethernet/thermal constraint

The exact live-kernel source lacks a proposed upstream Aeolia IRQ mask/rearm
fix associated with the existing sky2 softirq spin. Source review found that
the supplied patch's spurious-IRQ branch lacks a corresponding Aeolia rearm
under its own stated mask semantics; another initialization write to the same
register also needs hardware interpretation. The later boot-regression patch
does not modify sky2. The patch applies to isolated copies but is **not
approved for hardware use**. No kernel image, driver replacement, NIC write
or reboot was performed. [Source-only investigation](../../device/ps4-kernel/README.md).

The previous 4K run's 85 C cutoff and failed clock cross-check remain
preserved. No existing console gate is promoted by this overnight build.
