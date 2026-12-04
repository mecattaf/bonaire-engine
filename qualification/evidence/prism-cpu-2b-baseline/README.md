# Native CPU behavior baseline

The [frozen payload](payload/README.md) captures an unmodified pinned Prism
debug CLI evaluating the original Bonsai 2B GGUF on CPU. Its complete finite
248,320-logit row repeats byte-for-byte across two fresh processes. Eight
prompt tokens are committed; the pending greedy token is 279. No continuation
token was evaluated or committed.

Configured capacity is 16K with FP16 KV and FP32 convolution/recurrent state.
PTQ CPU dot products use Q8_0 activations. This is a native CPU behavior
baseline, not an FP32 activation oracle, Bonaire acceptance test, 16K-history
validation or console result. The separate [receipt](payload/receipt.json)
records those limits and full source/build/dependency/model identities.
Independent review checked manifest hashes, the raw row and recorded results
without another model run. Upstream source remains MIT under
[its retained licence](LICENSE.Prism.txt).
