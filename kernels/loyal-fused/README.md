# Optional SiLU and signed Hadamard fusion

`loyal_silu_fwht` replaces one `loyal_silu_up` and the following `loyal_fwht` with `blocks=1`. The initial input transform before `loyal_gate_up` is unchanged. This package remains separate from the control. It preserves the [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) trits, steps, scales and signs (Apache 2.0).

Use eight groups of 256 lanes for a single token. Each group consumes the 512 gate values and 512 up values of one expert, applies SiLU(gate) × up, executes nine normalized Hadamard butterfly stages, then multiplies by the shared 512-element sign vector. Normalization is applied once at the last stage. The input, signs and output must be disjoint.

| Pointer offset | Buffer | Layout |
| --- | --- | --- |
| 0 | gate_up | FP32 [8, 1024], 8-byte aligned for paired reads |
| 8 | signs | FP32 [512] from signs-512.f32 |
| 16 | y | FP32 [8, 512], ready for loyal_down |

| Per token and layer, activation and transform only | Separate | Fused |
| --- | ---: | ---: |
| Dispatches | 2 | 1 |
| Groups of 256 lanes | 24 | 8 |
| Logical global reads and writes | 96 KiB | 64 KiB |
| Intermediate allocation | 16 KiB | 0 |

Counts include a 32 KiB gate/up read, 16 KiB signs read across eight groups and 16 KiB output. The removed write and read save 32 KiB per layer, or 1.25 MiB and 40 dispatches across 40 layers. These are static counts. Cache behavior, latency and speed on PS4 remain unmeasured.

The [Strix receipt](lab/receipt.json) compares both paths on the same GPU gate/up result using eight actual layer-zero experts and one synthetic input. The maximum difference over 4096 elements was 4.77e-7. The outputs differ at FP32 rounding precision. The receipt includes separate comparisons to an independent dense FP64 calculation. Only the gfx1151 wave64 modules ran. The gfx704 package passed the offline assembly checks with zero scratch and 4096 bytes of LDS. Clang 21.1.8 warns about local memory in the generated non-kernel helper for this source and the baseline FWHT.

For reproduction, build each original source and fused.cl separately with tools/compile/compile_lab.py. Run compare_hip.py in the Strix GPU test environment with the projection, activation and fusion lab directories followed by the donor and prepared cache directories. The comparison uses the control checker in ../loyal/check_hip.py.
