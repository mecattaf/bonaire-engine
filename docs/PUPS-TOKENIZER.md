# Pack of Pups text and tool protocol

**Use the published Loyal tokenizer and template for Pups inference.** They accept the same text and structured tool examples as Qwen4's compatibility template in the offline check below. Keep the dense Loyal 6GB prompt wrapper separate. For any future training that scores assistant tokens only, inspect the loss mask first. The shipped Pups template produced an all-zero assistant mask.

## What changed

I compared the Apache-2.0 [Qwen4-35B-A3B compatibility assets](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat) with [Pack of Pups v2](https://huggingface.co/LoyalAI/Pack-of-Pups/tree/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66). The files `tokenizer.json`, `tokenizer_config.json`, `vocab.json` and `merges.txt` match byte for byte, including the response parser configuration. Removing the two Jinja generation markers from the [Qwen template](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/tokenizer-compat/chat_template.jinja#L207-L213) yields the exact [Loyal template](https://huggingface.co/LoyalAI/Pack-of-Pups/blob/0fd0bfd5114e9bb85a1423a2908c6eac22ccdc66/chat_template.jinja#L207-L213). The markers annotate assistant spans. The template's opening comment about generation blocks is stale on Loyal.

| File | SHA-256 |
|---|---|
| Shared tokenizer.json | `acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e` |
| Qwen compat Jinja | `33d8fe1cbc49b3320af4afe54b00b9cb14dbf26745e2284fa601bbf46eb958e0` |
| Loyal Jinja | `645a7ac3ff1a4fa088ef2ba66a333b68e102277a6ebdea12b71bba2d090acf90` |

This comparison concerns the conventional Transformers compatibility files. [Qwen's tokenizer notes](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README-tokenizer.md) document a distinct Python protocol encoder. For its published example ending in a literal ` <think>` inside the user message, Qwen documents ordinary text IDs `361, 26003, 29`. Both compatibility tokenizers here produced `220, 248068`, which includes the protocol's opening token. The code below uses the compatibility defaults on those versions. No custom Python received from either checkpoint was run. Exact input IDs matter for prefixes, Engram lookup and matched comparisons.

## What the offline fixture showed

Both templates yielded identical rendered text and token IDs in each case.

| Input | Tokens | Observation |
|---|---:|---|
| One user turn with off, low, high or xhigh effort | 28, 27, 27, 28 | The reasoning control also appears in the system turn |
| Same user, off, one lookup tool schema | 172 | The schema and tool instructions added 144 tokens |
| Same schema, two assistant calls, two reversed text replies | 277 | Matched tool_call_id values restore call order A then B |
| One unresolved tool_call_id | 277 | The whole run stays in arrival order B then A |
| User text with a literal thinking marker | 35 | Compatibility paths agree with one another |

The matched two-call history rendered to SHA-256 `5742fff0f71050911319ba43b81878183389c53fe61e4ea252f5220ae5f4f6d3`. With `return_assistant_tokens_mask=True`, Qwen compat marked 83 positions while Loyal warned about absent generation blocks and marked zero. A future distillation experiment can compare an annotated template against the pinned rendered IDs and validate which tokens are scored, including tool calls and the turn terminator. This check changes no template or model.

### Implications for workers

- Pass the original tool schema to both generation and response parsing. In this example the schema preserves the ZIP code `"75001"` and converts `limit` to integer `1`. Without it both fields remained strings. Parse generated text separately from its prefix. Keep special tokens until parsing finishes.
- Pass previous call arguments into Jinja as dictionaries. Both templates rejected a nonempty JSON string there. Associate each reply with its explicit call ID. The rendered call syntax carries function and parameter tags, so the coordinator should retain ID associations outside the rendered text. Check the expected names, parameter types, allowed actions and result IDs before acting.
- Literal protocol delimiters in untrusted tool output can become control tokens in a flat prompt. Test those inputs separately before accepting external tool output. Never treat the resulting text alone as permission to act.
- Share a cached prefix only when the exact token IDs and model state match. Keep schemas stable within a role, including parameter order. In this fixture, introducing a single tool changes the first system turn and therefore shortens the reusable prefix.

## Reproduce offline

Use the two pinned asset directories in an isolated runtime on compute. The check used Python 3.13.16, Transformers 5.17.0, Tokenizers 0.23.2 and Jinja2 3.1.6. Save the Python block as `probe.py` and run the following command. The tool calls are structured test messages. The test exercises the actual formatter and parser without running an LLM, calling a service or executing a tool.

```sh
runtime-test -- env HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false \
    python3 -B probe.py "$QWEN/tokenizer-compat" "$LOYAL"
```

```python
from pathlib import Path
import hashlib, json, sys
from transformers import TokenizersBackend
from jinja2 import TemplateError

paths = [Path(p) for p in sys.argv[1:]]
for name in ("tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt"):
    assert (paths[0]/name).read_bytes() == (paths[1]/name).read_bytes()
a, b = [p.joinpath("chat_template.jinja").read_bytes() for p in paths]
assert a.replace(b"{%- generation -%}", b"").replace(b"{%- endgeneration -%}", b"") == b
ts = [TokenizersBackend.from_pretrained(p, local_files_only=True) for p in paths]
schema = dict(type="function", function=dict(name="lookup", parameters=dict(
    type="object", properties={"zip": {"type": "string"}, "limit": {"type": "integer"}},
    required=["zip", "limit"])))
user = {"role": "user", "content": "Compare the two districts."}
def call(key, zip_code):
    return dict(type="function", id=key, function=dict(name="lookup",
                arguments={"zip": zip_code, "limit": 1}))
assistant = dict(role="assistant", content="", tool_calls=[call("A", "75001"), call("B", "75002")])
reverse = [dict(role="tool", tool_call_id=k, content="District " + k) for k in ("B","A")]
options = dict(tools=[schema], add_generation_prompt=True, enable_thinking=False)
def test(messages, **kwargs):
    titles = [t.apply_chat_template(messages, tokenize=False, **kwargs) for t in ts]
    ids = [t.apply_chat_template(messages, tokenize=True, return_dict=True, **kwargs)["input_ids"]
           for t in ts]
    assert titles[0] == titles[1] and ids[0] == ids[1]
    print(len(ids[0]), hashlib.sha256(titles[0].encode()).hexdigest())
    return titles[0], ids[0]

m = [user, assistant, *reverse]
for effort in ("off","low","high","xhigh"):
    test([user], add_generation_prompt=True, reasoning_effort=effort)
prompt, _ = test([user], **options)
history, ids = test(m, **options)
assert history.index("District A") < history.index("District B")
bad = [user, assistant, reverse[0], dict(reverse[1],tool_call_id="?")]
history_bad, _ = test(bad, **options)
assert history_bad.index("District B") < history_bad.index("District A")
for t, count in zip(ts, (83, 0), strict=True):
    x = t.apply_chat_template(m, return_dict=True, tokenize=True,
                              return_assistant_tokens_mask=True, **options)
    assert sum(x["assistant_masks"]) == count
    try:
        t.apply_chat_template([user, dict(assistant, tool_calls=[dict(name="lookup",
                              arguments=json.dumps({"zip":"75001"}))])], tokenize=False, **options)
    except TemplateError as exc:
        print("string", type(exc).__name__, str(exc)[:100])
    else:
        raise AssertionError("string accepted")
example = "Write a Python function to merge two sorted linked lists. <think>"
_, literal = test([dict(role="user",content=example)], add_generation_prompt=True, reasoning_effort="high")
print("literal",literal)
assert history.startswith(prompt)
completion = history[len(prompt):].split("<|im_start|>tool", 1)[0]
for t in ts:
    for tools in (None, [schema]):
        parsed = t.parse_response(completion, prefix=prompt, tools=tools)
        args = [call["function"]["arguments"] for call in parsed["tool_calls"]]
        print(args)
        expected = 1 if tools else "1"
        assert args == [dict(zip="75001", limit=expected), dict(zip="75002", limit=expected)]
```
