# Pups routing on a slow local drive

These opt-in Strix labs test a different model policy. They leave the source weights and the default runner unchanged. All measured routes execute eight real experts, preserving Pups v2 trits, scales, activations, FP16 KV and FP32 recurrent state. The router can choose a different set, so this is unsuitable for a precision or parity claim. The study never sends commands to a console.

## What changes

Start with the exact prompt and a cold expert cache. Hold 1,958 GPU slots including 16 transients and 2,048 host slots. Inspect real residency in the native write-only age-128 cache after the previous GPU consumers retire. The router's ordinary eight IDs and normalized weights are available first.

* The mass settings consider the least likely missing experts first. They remove up to the specified **sum** of the original top-eight weights at this layer and position. Keep the remaining choices eligible and allow all currently resident experts. Call the ordinary GPU router again with other logits masked to the smallest finite FP32 number. This picks the strongest replacements and recomputes probabilities.
* The cold settings allow up to zero or one previously absent expert, in descending score order. In contrast the top settings allow missing experts only in the first few ranks, counting resident experts as ranks too. The band experiment restricts resident-only routing to one eight-layer band.
* An optional retry first runs the layer stack with resident-only routing. A small gap between the two best vocabulary logits triggers a re-evaluation of that input token with the ordinary or mass-limited route. This conditional retry does **not** make an approximate sequence exact. Prior hidden state can already differ. A separate always-retry control must match the ordinary trajectory bit for bit.

Production cache mutations still use verified reads. The experiments count successful bank pread calls and verified 850,688-byte records individually. Operating system page hits, engram traffic, host copies and actual drive latency are separate. A resident-only step still has lookup requests.

The in-process comparison copies the mapped Strix arena, cache metadata and CPU slots once per exact prompt, then restores them at the same addresses between independent policies. This requires extra lab RAM, roughly 3.4 GB for expert snapshots alone. Synchronization and the same allocation lifetimes are essential. Never transplant the snapshot machinery to write-combined console mappings. The much smaller optional per-token retry saves 66,158,592 bytes on device plus ten index tails on the host. A retry leaves immutable cache contents and ages warm. KV cells beyond the restored cursor are overwritten before becoming live.

## Reproduce

Use the Strix lab toolchain from the repository. Prepare the pinned LoyalAI/Pack-of-Pups v2 source, bank and pages locally, with native/coding.u32 and native/review.u32 containing the archived 54- and 164-token inputs. The tokenizer challenge also requires tokenizers 0.22.2 and the pinned tokenizer.json. Use an isolated compute checkout with no model downloads during execution. Follow the repository's placement rules, including runtime-test. These are off-console lab commands only. Run the following in a fresh staging copy from the repository root on the build host. Set MODEL and BONAIRE_LOYAL_CLANG to absolute paths before entering the isolated environment.

```bash
export OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
r=research/pups-routing
for file in loyal-graph/projection loyal-graph-state/state loyal-activation/activation loyal-router/router loyal/pups loyal-fused/fused loyal-graph-index/index
do
  python3 -B tools/compile/compile_lab.py kernels/"$file".cl --out "$r"/lab/"${file%/*}"
done
"$BONAIRE_LOYAL_CLANG" -fPIC -shared -pthread -O3 -march=btver2 -std=c11 -Wall -Wextra -Werror -I. -Icommon "$r"/routing.c engines/loyal/bank.c engines/loyal/readers.c common/hash.c -o "$r"/routing.so
cd "$r"
python3 -B probe_routing.py "$MODEL" main
python3 -B ablate.py "$MODEL" coverage
python3 -B holdout.py "$MODEL" holdout
python3 -B rescue.py "$MODEL" rescue
python3 -B check_results.py
```

The main and block experiments use the same fixed inputs following the prompt. The free modes consume their own outputs. The challenge stops at EOS or 80 output tokens and scores full ordered lists, ignoring case, punctuation and whitespace. The small prompt set is a diagnostic sample. Never infer general language or task quality from it. Store outputs privately outside source control.
