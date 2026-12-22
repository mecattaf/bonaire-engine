# Running dsh on a host with one Pups worker on Linux

**Keep the conversation, model formatting, tools and permissions on the
NAS or another trusted host.** Send a complete vector of prompt token IDs
to one admitted PS4 per generation request. Return generated token IDs
and completion status. The PS4 can remain off between sessions. A host
agent can keep its conversation while the worker is off.

This is an integration plan. The [offline framing exercise](../references/loyal_memory/split_host.py)
uses a local socket pair with no listening port. Parsing messages and
moving IDs through a socket pair cannot establish a working dsh provider,
a Linux service, PS4 performance or permission to send private prompts.
No such deployment is required for the exercise.

## Division of work

| Owner | Responsibilities |
|---|---|
| Host running dsh | Own the workspace, approvals, tool executor, messages, call IDs, retrieval, user interface and any session persistence. Give a test profile only the synthetic fixtures it needs. |
| Host translation | Resolve one pinned model and protocol. Convert messages, render the Loyal template, tokenize once, check budgets, send IDs, validate the result, then decode and parse on the host. |
| PS4 worker | Validate the bounded request against local limits and live admission, run one sequence, own the expert cache and sequence state, select the next IDs locally, stop and drain. |
| Independent operator control | Verify the physical unit, pinned Linux identity, boot and placement. Observe governor and faults independently of generated output. Keep power and boot actions outside the inference API. |

The PS4 still needs the entire verified packed model available on its
storage path. At 16,384 input IDs the ID payload is **65,536 bytes**.
At 64 predictions the response IDs take **256 bytes**, excluding framing.
The [Strix CPU study](PUPS-NATIVE.md) averaged 41.12 MB of logical
expert fills per feedback position at 2,701 slots. NFS and client page
caching determine actual traffic. Moving dsh off the console changes
neither expert demand nor the allocated KV size. A single exchange for
each generation keeps network round trips out of the token feedback loop.

## Host API choice

First prove the pinned [dsh tool fixture](PUPS-DSH-WIRE.md) against an
inert transport. For a future host with an existing chat-completions
endpoint, the installed [dsh-llm-pi-ai 0.2.2-rc.5](https://www.npmjs.com/package/@deepseek-ai/dsh-llm-pi-ai/v/0.2.2-rc.5)
supports a provider-specific `baseURL`, `api` set to
`openai-completions`, and an explicit model list. Restrict it to a
local host endpoint, one text-only model and the real context window.
Implement the provider's streaming contract on that host before calling
this compatible. A plain response of integer IDs cannot satisfy it.

Three details matter in this version. I inspected packaged source
only, without loading profiles or running the harness. These dsh and
pi-ai packages declare MIT.

* [pi-ai 1.5.2](https://www.npmjs.com/package/@earendil-works/pi-ai/v/1.5.2)
  checks for a key or authorization header in `getClientApiKey` in
  `dist/api/openai-completions.js`. An intentionally keyless local
  endpoint would still need an inert, public placeholder at that seam.
  Terminate it on the host. No upstream credential, header or account
  data belongs on the worker link. For a strict no-header design, the
  [native dsh-llm interface](https://www.npmjs.com/package/@deepseek-ai/dsh-llm/v/0.2.2-rc.5)
  exposes `LlmAdapter` via `ctx.llm.registerAdapter` in `src/index.ts`.
  A non-HTTP implementation can directly use a confined byte stream.
  This is the smaller interface if no host HTTP endpoint already exists.
* In `dsh-llm-pi-ai/src/adapter.ts`, the SDK gets `maxRetries: 0` and
  the watchdog signal. The optional [dsh-llm-retry plugin](https://www.npmjs.com/package/@deepseek-ai/dsh-llm-retry/v/0.2.2-rc.5)
  can still retry a failed agent step. The default in
  `dsh-llm/src/retry-policy.ts` allows five retries, including transport
  failures and timeouts. Omit recovery for this route or configure
  `retryPolicy: {mode: normal, maxRetries: 0}` inside its provider
  profile. A top-level provider `maxRetries` is rejected in
  `dsh-llm-pi-ai/src/config.ts`. Check this with a counted failed call.
* Catalog capacities alone do not set a request cap. Supply an explicit
  output bound and enforce it after rendering and again on the worker.
  Reject unsupported sampling, modalities and overlength requests.
  Disable provider fallback, auxiliary model calls and private routing
  for the proof. Token IDs are recoverable content. Never route a real
  transcript, private repository, secret, personal memory or arbitrary
  tool output through a synthetic test endpoint.

## One request, one owner

The archived [GRW1 specification](../serve/GRW1.md) and
[benchmark client](../bench/grw1.py) describe a Garlic/Orbis parity
endpoint. Its stop token is transmitted but excluded from its final
count. Its flags, profiler and model assumptions have no established
Pups counterpart. Reuse the idea of bounded little-endian IDs and
an explicit terminal event. Reserve the GRW1 name for that contract.
No Gufo host, Orbis runtime or always-on daemon is required.

A first candidate for a future attended link is a single supervised
byte stream over the existing pinned SSH connection to an independently
qualified fixed executable. Keep the executable, model roots, governor
path, runtime wrapper and enforced limits under operator control.
Never construct a command from model input. Keep management access
independent. The following are acceptance criteria for that candidate.

1. Bind one request to a specific boot, verified binary, model layout,
   tokenizer, template and output policy. Check the agreed identity
   before accepting data. The proof uses a fixed 32-byte PUP1 header
   with model revision, count and limit. Its 12-byte END1 response
   header carries status and count, including the final stop ID on
   success. Validate sizes, reject missing or extra bytes and refuse a
   second request. Check JSON fields for duplicates on the host.
2. Validate every little-endian uint32 ID and count before expensive
   work. [pups-trial](../engines/loyal/pups/trial.cpp) currently takes
   a regular prompt file and emits diagnostic JSON lines, including
   top-five scores. Its greedy CPU limits are IDs 0–248,319, prompt
   length *P* ≥ 1 and output bound *M* from 1 through 64. It processes
   *P* + *M* − 1 ≤ 16,384 positions because the last prediction is
   never fed back. A host reserving *P* + *M* ≤ 16,384 is conservative.
   Recount the full next turn including stop delimiters. Never silently
   discard the beginning of a prompt.
3. Return only generated IDs and control metadata to the host. Distinguish
   stop IDs 248044 and 248046 from length exhaustion. Define whether
   the final ID is included and verify the corresponding count. Hold
   the bounded result until the final gate check, storage cleanup and
   successful terminal and process status. A top-five diagnostic line
   is provisional. Discard partial answers and refuse tool calls at a
   length cutoff, on disconnect or on parse failure.
4. Decode the generated suffix with special tokens intact. Follow the
   [Loyal parser and template](PUPS-TOKENIZER.md). Convert serialized
   argument JSON into an object for Jinja, preserve numeric types and
   match each tool reply to its call ID. Require a fully validated call
   against the actual schema, host policy and approval before any
   action. For tests, accept only the two exact canned `grep` and
   `read` requests. Render the next turn afresh after the canned reply.

## Shared state and cancellation

Start each generation with fresh mutable state. A worker restart loses
expert residency and prefix history. The host can reconstruct the next
prompt from authorized history. Keep KV, sparse index, recurrent state,
convolutions and Engram token history local to that sequence. A later
warm worker could retain verified immutable expert blocks between
requests. [Snapshot results](PUPS-SNAPSHOT.md) cover a separate lab
path. Any prefix reuse must check identical IDs, executable, model,
adapter, loop schedule, chunk layout and private session scope before
restoring all mutable state. Discard it on cancellation or ambiguity.

The [local gate](../engines/loyal/pups/runtime.h) is authoritative.
It requires a fresh same-boot level-zero lease, a maximum age of five
seconds, two valid sensors below 82 °C, the 80 °C fan target, a clear reset
flag and sufficient memory. The [live reader](PUPS-ADMISSION.md) leaves that
flag at zero. Independent kernel log review is essential. The native CPU budget reserves 3,008 MiB plus
432 MiB of system headroom before allocating 256–4,096 expert slots.
An added worker needs its own measured memory allowance. Do not spend
system headroom on transport or a second sequence.

The proof half-closes the host write side after sending IDs. That EOF
marks the frame boundary and cannot also signal a later cancellation.
A future disconnect handler must propagate host abort or timeout to a
local cancellation flag in addition to independent governor revocation.
Block further batches and publication, drain outstanding work and keep
buffer ownership through final completion. Hard-mounted NFS reads can
outlast cancellation. Treat a closed connection as unknown completion,
quarantine that worker until observed idle and never auto-replay the
request. The existing trial monitors its lease independently and has
no demonstrated remote client cancellation path.

Exercise broken frames, stale identity, crossed replies, truncation,
host abort during prefill and decode, withheld success after a forced
gate trip and a blocked read. Count attempts and actual mock tool
dispatches. Separate these host checks from [PS4 admission](PUPS-ADMISSION.md).
The [attended run card](../qualification/run-cards/original-2013-headless.md)
requires boot and thermal evidence and guarded storage and CPU checks
before expanding scope. Follow the [on-demand procedure](PUPS-ON-DEMAND.md)
through drain and verified ordinary shutdown. Leave routing off until
an independently reviewed end-to-end run passes.
