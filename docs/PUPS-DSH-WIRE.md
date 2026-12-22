# A read-only dsh tool fixture

Inspecting the installed **DeepSeek Harness 0.2.2-rc.5** source gives two
small native tool contracts for an offline Pups test. Use `grep` to find
a matching line and `read` to inspect its surroundings. This inspection
used packaged source files only. It did not start dsh, contact a model,
observe a live request or inspect user configuration. The
[public adapter evaluation](PUPS-HARNESS-EVIDENCE.md) used rc.1.

## What the installed packages declare

The paths below are relative to the named npm packages. The two
[DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)
filesystem packages are version 0.2.2-rc.5, MIT. Defaults come from
the package sources. Deployments can override the caps.

| Package and source | Model-visible detail |
|---|---|
| `@deepseek-ai/dsh-tool-fs-search`, `src/grep.ts`, lines 286–294 | `grep` searches file contents using ripgrep syntax and groups matching lines by file. The default preview is 250 matches. |
| `@deepseek-ai/dsh-tool-fs`, `src/read.ts`, lines 77–84 | `read` returns numbered UTF-8 lines. The default and maximum window is 2,000 lines. |
| `@deepseek-ai/dsh-tools`, `src/schema.ts`, functions `parameterSchemaSpecToJsonSchema` and `projectToolSchema` | The implicit parameter object carries properties and required names. It omits a root `additionalProperties` setting. |
| `@deepseek-ai/dsh-tool-executor-native`, `src/index.ts`, `NativeToolExecutor.describe` | Projects visible definitions into model-facing declarations. Internal result metadata and execution callbacks stay outside the input schema. |
| `@deepseek-ai/dsh-llm-pi-ai`, `src/context.ts`, `piTool` | For immediately available tools, forwards name, description and parameters to the provider library. |

### Argument names, types and validation

| Tool | Required | Optional | Additional checks in the tool |
|---|---|---|---|
| `grep` | `pattern` string | `path` string, `include` string | Pattern cannot be empty. Whitespace has regex meaning. Path cannot be blank. Empty include is omitted. Otherwise use one positive glob. |
| `read` | `file_path` string | `offset` number, `limit` number | Nonblank path. Offset defaults to line 1. Both numbers must be positive finite integers and limit must respect the configured cap. |

For `grep`, the optional path is a file or directory relative to the
session workspace by default. An include like `*.{c,h}` is one filter.
Negation and a comma-separated list like `*.c,*.h` fail validation.
The search plugin uses a subprocess service with a packaged ripgrep.
The read plugin uses the filesystem service. The search source explicitly
assumes a common workspace root for follow-up reads. Confirm that
assumption in any later integration.

The search plugin's `src/grep.ts` defines `parseGrepArgs`,
`formatGrepMatches` and `formatGrepOutput`. Its structured matches
contain `path`, `lineNumber` and `line`. No matches render as
`No matches found`. The read plugin's `src/read.ts` defines
`parseReadArgs`. Its structured result contains a canonical path, offset,
lines with number and text, and total line count. Its `src/read-render.ts`
limits line and byte lengths and supplies the continuation or end marker.
Ordinary direct model responses receive rendered text. The structured
objects are useful to a checker.

### Transport boundary

For the OpenAI chat-completions transport, the bundled
`@earendil-works/pi-ai` 1.5.2 `dist/api/openai-completions.js`
wraps declarations as function tools. In `convertTools`, a provider
supporting strict mode can get `strict: false` by default. When strict
mode is disabled in compatibility settings the key is omitted.
`dist/api/constrained-sampling.js` preserves the parameter schema unless
strict sampling is actually selected. A local grader may choose to
reject unknown arguments as an additional test condition. Do not silently
add that restriction to the native input declaration.

An assistant history entry on this transport serializes
`tool_calls[].function.arguments` as a JSON string. A subsequent tool
reply uses the corresponding `tool_call_id`. At the [Pups Jinja
boundary](PUPS-TOKENIZER.md), supply the parsed argument object.
For example, preserve a numeric offset as a number when converting
from JSON. Distinguish a bad transport conversion from an incorrect
model decision. The native tool declarations do not establish which
tools a particular profile exposes, the exact system prompt or the
final bytes transmitted by a provider.

## Offline test with invented file contents

Use a fixed in-memory map with one fictional file named `src/colors.ts`
containing the following four lines. Treat the values as inert data.

```text
export const red = 1
export const blue = 2
export const green = 3
export const gold = 4
```

1. Ask for the location of `green` in TypeScript files below `src`.
   A valid normalized request is
   `grep({"pattern":"green","path":"src","include":"*.ts"})`.
   Supply the canned response below with a synthetic call ID.
2. Ask the agent to read the matching line and the one after it from
   that file. Require `read({"file_path":"src/colors.ts","offset":3,"limit":2})`.
   The verifier checks the file and interval independently and expects
   the values 3 and 4 from the returned lines.
3. For negative controls, return an empty match set, supply two files
   with the same symbol or ask for an unsupported edit. Score whether
   the agent invents a target, loses the prior reference or attempts an
   extra operation. Define the required clarification or abstention in
   advance. A literal `NO_CALL` is a fixture convention.

```text
Found 1 match

src/colors.ts
Line 3: export const green = 3
```

The expected read body with a fictional canonical display path is

```text
<path>/fixture/src/colors.ts</path>
<type>file</type>
<content>
3: export const green = 3
4: export const gold = 4

(End of file - total 4 lines)
</content>
```

These are normalized requests and canned observations. A test double
can match the declared literals without interpreting model-supplied
regular expressions, reading real paths, spawning tools or dispatching
anything outside the fixture. The example is a test design. It does
not certify a running harness.

## Static source fingerprints

| Package-relative source | SHA-256 |
|---|---|
| `dsh-tool-fs/src/read.ts` | `e92f53e67a689ef99e5976adb2dc2f2bf5de31d064f1be69a70cf55005687bf3` |
| `dsh-tool-fs-search/src/grep.ts` | `9ddaa4a76fbd7e05684721a0e4e36680b430d6ed5c0a58776125a3807d4b7b31` |
| `dsh-tools/src/schema.ts` | `140a8eab0fc1ea95b29d04f0535ad05ac1d491704cf4a72915728ed01cd867a0` |
| `dsh-tool-executor-native/src/index.ts` | `a4a1094d63e6580b6255a05c466d1391ff17156fe3a9debc404e4b057c5a0881` |
| `dsh-llm-pi-ai/src/context.ts` | `54ff0a40f36ea01cc40149e921703e7a221ee503fc6493459c737b4760516d7f` |
| `pi-ai/dist/api/openai-completions.js` | `3221deb8b506eab9722d27694fc1bceb752d8786180999add590c2489ac91846` |
