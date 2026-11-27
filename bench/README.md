# Benchmark harness

Python standard library only. `grw1.py` preserves the fork's binary header and implements the explicit BGI1 extension described in `../serve/GRW1.md`. Importing or testing this package never discovers or contacts a console.

Generate fixed token-ID prompts with `make_prompts.py` and Garlic's pinned tokenizer. The generator runs on the build host, then copies only the resulting uint32 files and manifest to both platforms. Keep the same prompt hash, cache-layout cap, model bytes and greedy settings across platforms.

Run one case on the link host, supplying an operator-created identity file:

```sh
python3 -m bench.run --url http://LINK_HOST:PORT/v1/raw \
  --identity operator-identity.json --prompt qualification/prompts/garlic-control/short.u32 \
  --platform orbis --mode parity --max-seq 8192 --max-new 128 \
  --run-key 0x1 --out qualification/runs/ps4-dummy/UTC-STAGE-0-orbis
```

The command records a golden trace by default. Add `--reference <tokens.u32>` for a token-identity verdict, `--mtp` for a separate MTP-on case, or `--mode timing` for a case without logit hashing. Profile mode is its own run; tok/s fields are null and EOP ticks stay explicitly uncalibrated. The loaded KV codec must match `--kv-codec` (default `tq4`); KV and submission-cap settings come from the peer acknowledgement. An optional `--tokens-per-submission` asserts the expected observed cap. The model's `tq16` flag means 16K support, not 16-bit precision. `--clocks` requires the SCLK probe and fails unsupported when it is absent. Never compare tok/s across platforms until the external A5 clock gate passes.

Profile records stream into CSV as they arrive, so a long prompt does not retain
all dispatch dictionaries in memory. A disconnected run keeps its partial CSV
and records an infrastructure error. `--clocks` on the optional Orbis package
records raw before/after samples and frequency candidates in `clock_probes`;
qualified SCLK fields stay null until console calibration is reviewed.

Run unit tests on Strix:

```sh
fleet-exec strix-coordinator --cwd /tmp/bonaire-orbis-bench -- \
  nix develop path:/tmp/bonaire-engine --command \
  /home/tom/.local/bin/runtime-test -- python3 -m unittest discover -s bench/tests -v
```

Console exit meanings are 0 recorded/pass, 10 valid gate failure, 20 infrastructure error, 30 unsupported capability and 40 governor stop. A recorded golden trace is not a passed platform gate. Stop on exit 20, mismatched artifact hashes, governor level 3 or any amdgpu reset outside its dedicated reset card.

Compare two matched token/digest runs, optionally supplying raw full rows at the first divergent position:

```sh
python3 -m bench.compare --reference ORBIS_RUN --candidate LINUX_RUN \
  --prompt short --out LINUX_RUN/parity/parity.json
```

The comparator requires matching control artifacts, same-console facts, KV/MTP/stop settings and both MTP hashes when enabled. It reports token and F32 digest divergence separately. Identical top-1 tokens never stand in for identical logit bits. Missing full rows leave KL and maximum error null with the exact requested position.

## Unknowns and proposed defaults

The operator supplies CUH, firmware, southbridge, active CUs and artifact receipts. Endpoint addresses and private identifiers stay outside committed results. Full-row KL and timing qualification require operator-returned data.
