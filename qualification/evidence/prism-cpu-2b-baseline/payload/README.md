# Native Prism CPU 2B behavior baseline

This is a full-model **native Prism CPU behavior capture**, using the original
published Bonsai 2B PTQ GGUF and unmodified pinned debug CLI. It is not Bonaire
execution, an F32 activation oracle, model parity, GPU evidence or PS4 proof.
PTQ CPU dot products use Q8_0 activations. Existing NP64/forced-float numerical
requirements remain required for the intended Bonaire F32 path.

The plain completion prompt is `The largest planet in our solar system is`.
No chat template was applied: the pinned native debug CLI's tokenize call uses
its default parse_special=false. This avoids presenting a chat wrapper as
control token IDs. Eight actual token IDs/positions are retained. The final
complete 248320-row F32 logit vector is finite, and two fresh processes produce
identical bytes. The pending greedy token is recorded; no continuation token
was evaluated or committed.

The run configured 16384-token capacity, four CPU threads, no warmup, no GPU
backend/offload and no weight repacking. Logs observe 192 MiB F16 KV and F32
convolution/recurrent state. A short eight-token prompt does not validate
16K state history, console memory fit or thermal behavior. Runtime and RSS
are preparation-host observations, not console performance measurements.

`receipt.json` binds model hashes before/after, full source/build/dependency
identities, input IDs, precision, complete-logit hash and scope. `protocols/`
contains the exact bounded capture/analysis scripts; `upstream/` preserves
unaltered source files that establish the native logit writer and precision.
The pinned source is PrismML-Eng/llama.cpp43f31f400c66dd44ce52a044119db77c271fed06.
No new inference daemon, GPU route or application runtime was introduced.
