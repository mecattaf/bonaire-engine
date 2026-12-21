# Pack of Pups CPU checks

These checks use the [Pack of Pups v2 release](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66) under Apache 2.0. The calculation in [unpack.py](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/unpack.py) defines the weight-side reference. All runs use CPU arithmetic.

Run from the checkout root on the compute host with Clang and NumPy. Set `BONAIRE_LOYAL_CLANG` to the Clang executable. The two test files use synthetic inputs and synthetic packed bytes. The last command requires the verified cache from `engines.loyal.prepare` and the matching donor directory.

```sh
export OPENBLAS_NUM_THREADS=1
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_reference.py -v
runtime-test -- python3 -m unittest discover -s tests -p test_loyal_emulation.py -v
runtime-test -- python3 -m references.loyal_kernel.check "$CACHE" "$DONOR" --clang "$BONAIRE_LOYAL_CLANG"
```

`check.py` compiles the two GEMVs in `kernels/loyal/pups.cl` with C replacements for the GPU builtins. The host replays each wave to propagate six lane exchanges. NumPy supplies separately rotated synthetic input vectors for the two projections. The checked-in Strix CPU receipt uses eight layer-zero experts covering all four shards and all five trit offsets. For each vector, errors compare the compiled result with the following calculations in `references/loyal.py`.

* `fast` uses input-side butterflies followed by signs and a packed quartet dot product.
* `fp32` applies signs and a dense normalized Hadamard matrix to the decoded weights.
* `bf16` additionally rounds the rotated weights to BF16, mirroring the donor export. Matrix-vector accumulation remains FP32.

`routed.py` and `routed.c` provide a separate batched CPU reference for generating route traces. They group tokens by expert, decode one row at a time, apply SiLU to the gate, multiply by the up projection, project down and combine in the caller's top-eight order. The caller supplies router weights and handles the shared expert. `BONAIRE_LOYAL_THREADS` selects the worker count (default 12). This path uses the original packed streams and input-side rotation.

The numerical checks establish projection accuracy for the sampled inputs. They leave full-model logit parity, task quality, GPU execution and console performance unverified.
