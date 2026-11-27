# Diagnostic kernels

These kernels support platform qualification independently of the unchanged Garlic control bundle. Their identities, resources and ABI are pinned by the generated manifest. They provide a bounded XOR coherence operation, a full-buffer GPU-read checksum, and an auditable dependent-add clock probe.

The checksum uses two independent unsigned reductions, sum and index-salted XOR. It detects test-pattern corruption; source and package identity still use SHA256. It must never be labeled a GPU SHA256 verification of model weights.

The clock kernel is a measurement candidate. Its dependent-add count must match compiled assembly, and counter ticks must be calibrated against EOP and the monotonic clock on the console. Nominal clock values reported by the driver do not pass A5.

## Unknowns and proposed defaults

All kernels require console correctness and calibration evidence. No Strix timing qualifies PS4 execution or speed.
