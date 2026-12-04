# Physical original PS4 Linux 9B trial

These are actual CUH-1003A / amdgpu results, not a simulator or Strix GPU run.
`takeover-20261204-qwen9b-generation/run.json` records 256 output tokens and
255 measured decode steps at 24.780024 tok/s, without MTP. Its `response.txt`
and `tokens.u32` preserve the output. `steps.jsonl` includes scalar prompt
processing, separately timed from generation. The first run's eight-token
result is also retained. Neither run establishes a long-context claim.

`weight-visibility.jsonl` lists all 16 resident physical weight pieces, exact
file ranges, SHA256s and actual GPU-checksum success. The entire pinned file
was SHA-verified before any visibility shader. `checksum-cost/` measurements
are represented by the longer `takeover-20261204-checksum-cost/` name: actual
256 MiB GTT and VRAM checksums plus independently calibrated EOP timing.
The recorded cost profile is tied to this boot UUID/device/map; it is evidence,
not an interchangeable profile for a new boot.

Kernel deltas show no fault, hang, timeout or reset in either inference run.
The fan-module receipt records a normal matching-vermagic load and actual
native telemetry. No fan target, PWM or factory PID setting changed.

The clocks probe is a **preserved failed cross-check**, exit 10. Its
dependent-add timing model did not agree with the other counter measurements.
Full A1/A5 qualification remains open. Initial core-2 softirq spin, exact
Orbis RoPE/tuning parity, MTP and the other model families are unresolved.

`summary.json` binds executed runner binary hashes. Runner v1 produced the
first and 256-token runs. Runner v2 adds per-step raw GPU EOP timing and a
500 ms measured work-cap check; it passes 16 host C tests, the offline fixtures,
six restricted-QEMU tests and full Jaguar instruction auditing. These host
checks do not add physical inference or numerical proof.

Adapted diagnostic/control bundles have separate fixed identities and complete
CLRX disassembly/reassembly proof. Canonical shader arithmetic remains intact;
only the Linux graphics-VM descriptor ATC bit changes. See the
[implementation and limitations](../../../../docs/operations/live-linux-9b.md).
