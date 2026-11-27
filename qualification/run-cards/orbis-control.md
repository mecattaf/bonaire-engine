# Orbis control golden traces

Class: safe, attended operator run. Gate: the Orbis reference portion of STAGE 0. This card does not qualify Linux or clocks. Never connect the console to the internet or update its firmware. The operator owns the exploit, fPKG installation and file transfer.

Preconditions: record the physical CUH, southbridge, supported firmware/HEN route and cycle identifier in a private operator receipt. The instrumented package's hash must match `orbis/garlic-instr/evidence/build-receipt.json`. Its packaged kernel hash must be `5e06cd28a07f37ed858bf77c9e1feee079a5d5cf8f953f93c053a62cee8e20fa`. Check the two control weight hashes against `orbis/garlic-instr/evidence/weights-receipt.json` before transfer.

The source weights on Strix are:

```text
/tmp/bonaire-orbis-bench/artifacts/control/extracted/uroot/models/qwen3.5-9b-q4s.bin
/tmp/bonaire-orbis-bench/artifacts/control/extracted/uroot/models/qwen3.5-9b-mtp.bin
```

The operator places them in Orbis `/data/` without conversion. Configure `/data/garlic_instr/max_seq.txt` to `8192` for C1/C2 or `16384` for the later matched 16K run, then start the app. Verify the startup hashes and exact allocated cap. Collect `/data/garlic_instr/rope.*.f32` and the `tuning.*.json` files named in the BGI1 acknowledgement. Linux must import those exact input fixtures or match their hashes; do not regenerate RoPE with another libm or independently choose tuning variants. The BGI1 client refuses a cap mismatch. Keep Orbis first in a same-cycle Orbis/Linux timing comparison.

On the link host, prepare `operator-identity.json` with the required unit/artifact fields documented in `bench/results.py` and `bench/run.py`. Use hashes of the actual installed runtime, model index, weights and kernel bundle; do not invent missing identity. Set the explicit endpoint URL in `BONAIRE_URL`. The Python harness performs no discovery.

From the source root, record greedy short and 4K traces, MTP off then on:

```sh
python3 -m bench.run --url "$BONAIRE_URL" --identity operator-identity.json \
  --prompt qualification/prompts/garlic-control/short.u32 --platform orbis \
  --mode parity --max-seq 8192 --max-new 128 --case short --run-key 1 \
  --out qualification/runs/ps4-dummy/UTC-STAGE-0-short-orbis

python3 -m bench.run --url "$BONAIRE_URL" --identity operator-identity.json \
  --prompt qualification/prompts/garlic-control/short.u32 --platform orbis \
  --mode parity --max-seq 8192 --max-new 128 --case short-mtp --run-key 2 --mtp \
  --out qualification/runs/ps4-dummy/UTC-STAGE-0-short-mtp-orbis

python3 -m bench.run --url "$BONAIRE_URL" --identity operator-identity.json \
  --prompt qualification/prompts/garlic-control/4k.u32 --platform orbis \
  --mode parity --max-seq 8192 --max-new 128 --case 4k --context-class 4k --run-key 3 \
  --out qualification/runs/ps4-dummy/UTC-STAGE-0-4k-orbis

python3 -m bench.run --url "$BONAIRE_URL" --identity operator-identity.json \
  --prompt qualification/prompts/garlic-control/4k.u32 --platform orbis \
  --mode parity --max-seq 8192 --max-new 128 --case 4k-mtp --context-class 4k --run-key 4 --mtp \
  --out qualification/runs/ps4-dummy/UTC-STAGE-0-4k-mtp-orbis
```

Replace each `UTC` component with the actual UTC run timestamp. Keep output directories unique. A golden trace must contain exactly 128 output token IDs, one full-row SHA/top-64 record per output token's source row, the final prompt row, acknowledged MTP settings and matching artifact identity. `run.json` is written before connecting. A golden-trace receipt leaves `passed_gate=false`; only comparison with the Linux result can settle token identity.

For fixed full-row capture, choose the position before the run with `--full-position <absolute-position>` and use a new `--run-key`. The server creates files exclusively. Copy `/data/garlic_instr/<eight-hex-run-key>/` unchanged with the rest of the results. Keep raw `.f32` bytes and their SHA256; host compression is a separate step.

For timing, use a new output directory and `--mode timing`; logit hashing/profile work must not enter tok/s cases. Use `--mode profile` only in its own run directory. It writes per-dispatch raw EOP ticks plus kernel/layer/position metadata to CSV; the ticks remain uncalibrated and tok/s fields are null. The frozen default package returns unsupported for `--clocks`. The separately built optional package is identified by `evidence/clocks-build-receipt.json`; its operator-supplied `/data/garlic_instr/diagnostic-kernels.bin` must have SHA256 `fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5`. Only that package supports `--clocks`, which preserves before/after raw EOP/S_MEMTIME/TSC samples in `clock_probes`. These frequency candidates remain uncalibrated and qualified SCLK fields stay null. Probe work is excluded from model timings. Do not claim cross-platform tok/s, calibrated dispatch timings or thermal qualification from these runs. Clock qualification is a separate prerequisite.

Abort on a mismatched hash, exit 20, governor level 3 or any unexpected reset/hang. Preserve the run directory and operator observations. Exit 30 means an explicitly missing capability; exit 40 means a governor stop. Do not retry a hang-inducing step without a new drop. Return the run directories, startup logs, raw row files and `operator.jsonl` unchanged.

## Unknowns and proposed defaults

Console app startup and numerical parity are untested. The first card records golden traces with fixed token IDs and explicit cap/MTP settings. No unattended long load is qualified by the host build or mock API tests.
