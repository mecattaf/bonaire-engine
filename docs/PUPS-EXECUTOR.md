# Pack of Pups execution boundaries

[`loyal_execute_one`](../engines/loyal/bonaire/executor.c) connects one causal position of the [graph](../engines/loyal/bonaire/graph.c) to the existing [BNE stream](../engines/common/stream.c) and [host state](../engines/loyal/bonaire/host.c). It is library code. **No live session is qualified here.** There is no console entrypoint, timing profile, qualification provider or device-opening path in this adapter. Testing used a CPU double on Strix. No PM4 work was submitted.

## Required caller contract

A single owner supplies [the execution record](../engines/loyal/bonaire/executor.h), including an already initialized arena, matching bindings, host state and BNE session, a measured profile and a read-only qualification callback. Missing qualification or cost estimation returns unsupported. The owner must independently verify package identity, immutable model layout, completed weight uploads, GPU visibility, device and memory placement, clocks, launch-specific costs, lease and state identity. An arbitrary digest cannot establish any of these facts.

The arena, profile, mappings and bindings must stay fixed throughout the call. Only one owner can advance or close the session. A BNE session tracks the committed position. Restoring it alone cannot reconstruct expert cache contents, lexical history, attention indices, convolution history or recurrent state. The caller must coordinate any complete reset or restore. There is no retry or state reconstruction in this adapter.

## One position

1. Check the current frontier, input ID, 16K context, arena mappings and idle executor. Require owner qualification before planning. Walk the full graph with the BNE plan-only path. Every stream ends at a host boundary. This validates call packing, geometry and cost coverage before changing any host history. A rejected preflight leaves the position uncommitted and the host untouched.
2. Recheck qualification and arena ownership, begin one BNE session transition, acquire writable input memory and run `loyal_host_begin`. Publish the CPU writes. Execute the graph with identical limits. The existing stream retains control of submission sizing, per-submission governor policy, ownership and waits. A stream can split into several device submissions.
3. At each index selection, expert route and final boundary, finish the active stream. Only a successful wait with no retained fence, active submission or executor poison permits host access. Compare call count, submission count, total estimate and maximum estimate against the corresponding planned stream. Before input or expert writes, check the relevant CPU mappings, including every physical expert segment. Publish changed bytes before continuing.
4. Pass the retired boundary to `loyal_host_after_wait`. Commit the position once, after the final boundary succeeds. Without logits, one prefill position produces no output count. With logits, only the last submission accounts one output. The caller may consume logits until the next position. Token sampling is outside this adapter.

A failure after session begin poisons both the host and session because host history may already have changed. If a fence is retained, the pending transition, buffers and resources remain owned by the session. Never free or reuse them until the existing device owner has established retirement. Without an outstanding fence, discard any unfinished CPU-side command buffer and close the failed transition without advancing the frontier.

## CPU evidence

[The isolated test](../engines/loyal/bonaire/test_executor.c) exercises actual graph emission, BNE argument-schema checks, session transitions and discard behavior. It substitutes stream, host, binding and mapping operations. Its cost sentinel lacks a digest and overhead, and its estimator returns unsupported. It cannot authorize a real stream. The test binary links no device library or PM4 encoder. These checks cover ordering and ownership only. Hardware timing, numerical results, visibility and the governor on a console remain unverified.

| Zero-based positions checked | Calls without logits | Calls with logits | Expert route boundaries | Index selection boundaries | Final boundary |
|---|---:|---:|---:|---:|---:|
| 0 and 2,050 | 1,410 | 1,416 | 40 | 0 | 1 |
| 2,051 and 16,383 | 1,410 | 1,416 | 40 | 10 | 1 |

Every test position starts with an independent fixture. These counts describe the graph for one position. There was no 16K sequence execution. Faults include qualification withdrawal after planning, missing cost coverage at the last projection, active and retained fences, a retained fence after twenty successful routes, an unexpected successful wait with a fence still present, divergent plan statistics, rejected input writes and host failure at the final boundary.

On Strix, both liburing build configurations passed. The same isolated test passed AddressSanitizer and UndefinedBehaviorSanitizer, then static musl under restricted QEMU. The Jaguar instruction scan found no prohibited instructions in that test executable. Run only the isolated test in a private compute-side runtime with the repository build dependencies.

```sh
cmake -S . -B "$OUT/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build "$OUT/build" --target loyal_graph loyal_executor_test
ctest --test-dir "$OUT/build" -R '^loyal_executor_retirement$' --output-on-failure
```
