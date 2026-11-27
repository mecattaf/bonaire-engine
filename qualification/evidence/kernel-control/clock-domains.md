# Clock counter domains

SOURCE: AMD Sea Islands ISA, printed section 12, page 12-48, S_MEMTIME.
[AMD primary reference](https://www.amd.com/content/dam/amd/en/documents/radeon-tech-docs/instruction-set-architectures/sea-islands-instruction-set-architecture_0.pdf).
S_MEMTIME is based on the shader core clock. Its tick rate must not be
substituted with the separately calibrated EOP timestamp frequency.

The diagnostic's assembly preserves 64 dependent vector additions per loop
and two S_MEMTIME reads. The loop sizes provide slopes that remove fixed
dispatch overhead. For two cases, let `dE` be the EOP delta difference,
`dC` the S_MEMTIME delta difference, and `dW` the monotonic wall delta difference.
Then `EOP_Hz_candidate = dE / dW` and
`SCLK_Hz_counter_candidate = (dC / dE) * EOP_Hz_candidate`.

An independent dependent-chain candidate is
`dLoops * 64 * assumed_add_latency / dE * EOP_Hz_candidate`.
The four-cycle dependent-add assumption and the calibration overhead still
require console validation. Keep raw values, both candidates and their ratio.
Do not divide a shader-cycle count by an EOP frequency as if their units matched.

## Unknowns and proposed defaults

No console timing has been collected. Clock candidates remain unqualified until
counter calibration, chain agreement, and the MCLK bandwidth cross-check pass.
