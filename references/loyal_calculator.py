"""A single verifiable two-turn calculator experiment. No execution of generated code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

TOK = "acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e"
TEMPLATE = "645a7ac3ff1a4fa088ef2ba66a333b68e102277a6ebdea12b71bba2d090acf90"
STOP = (248044,248046)
SCHEMA = {"type":"function", "function":{"name":"multiply",
          "description":"Return the exact product a times b.",
          "parameters":{"type":"object","properties":{
              "a":{"type":"integer"},"b":{"type":"integer"}}, "required":["a","b"]}}}
CASES = ((10240,850688),(1340,850688),(320,850688),(768,4096))


def pinned(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"asset mismatch for {path.name}")
    return raw.decode()


def parse_call(text):
    pattern = (r"<tool_call>\n<function=multiply>\n"
               r"<parameter=([ab])>\n([1-9][0-9]{0,8})\n</parameter>\n"
               r"<parameter=([ab])>\n([1-9][0-9]{0,8})\n</parameter>\n"
               r"</function>\n</tool_call>")
    match = re.fullmatch(pattern, text.strip())
    if not match or match[1] == match[3]:
        return None
    return {match[1]:int(match[2]), match[3]:int(match[4])}


def run_model(args, ids, seed, *, save=None, restore=None, hashes=False, split=None):
    if args.binary.name != "test-pups" or not 1 <= len(ids) <= 16384-63:
        raise ValueError("isolated lab and bounded input required")
    env = {k:v for k,v in os.environ.items() if not k.startswith("PUPS_")}
    env["PUPS_SLOTS"] = "2701"
    if save is not None and restore is not None:
        raise ValueError("one checkpoint operation per call")
    if split is not None:
        if save is None or not 1<=split<len(ids):
            raise ValueError("invalid prefix creation")
        env.update(PUPS_SAVE=str(save), PUPS_PREFIX=str(split))
    elif save is not None:
        env["PUPS_SAVE_TURN"] = str(save)
    if restore is not None:
        path, receipt = restore
        env.update(PUPS_RESTORE=str(path), PUPS_TRUSTED_DIGEST=receipt["sha256"],
                   PUPS_PREFIX=str(receipt["tokens"]))
    if hashes:
        env["PUPS_SCORES"] = "1"
    if seed is not None:
        env["PUPS_SEED"] = str(seed)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/"input.u32"
        path.write_bytes(struct.pack(f"<{len(ids)}I", *ids))
        fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
        text = subprocess.check_output(
            [args.binary.resolve(), args.source, args.cache, "mock", path, "64"],
            text=True, env=env)
    meta, *rows = map(json.loads, text.splitlines())
    points = [r for r in rows if "top5" in r]
    if seed is None:
        choices = [r["top5"][0] for r in points]
    else:
        choices = [r["sampled_id"] for r in rows if "sampled_id" in r]
    if (meta["scope"] != "Strix lab, synthetic telemetry" or len(choices) != len(points)
            or not 1 <= len(points) <= 64 or points[-1]["positions"] != len(ids)+len(points)-1
            or any(t<0 or t>=248077 for t in choices)):
        raise ValueError("invalid trial output")
    extra = {}
    if hashes:
        fingerprints = [r["scores_sha256"] for r in rows if "scores_sha256" in r]
        if len(fingerprints) != len(points):
            raise ValueError("missing score transcript")
        extra["scores_sha256"] = hashlib.sha256("".join(fingerprints).encode()).hexdigest()
    if save is not None or restore is not None:
        op = "save" if save is not None else "restore"
        [checkpoint] = [r for r in rows if r.get("snapshot") == op]
        saved = split if split is not None else len(ids)+len(points)-1
        if ((save is not None and checkpoint["tokens"] != saved) or
                (restore is not None and (checkpoint["tokens"] != receipt["tokens"] or
                 checkpoint["sha256"] != receipt["sha256"] or checkpoint["expert_bytes_before"]))):
            raise ValueError("bad checkpoint")
        extra["snapshot"] = checkpoint
    return dict(**extra, prompt=len(ids), prompt_sha256=fingerprint, seed=seed, ids=choices,
                completed=choices[-1] in STOP, expert_bytes=points[-1]["expert_bytes_total"],
                engram_bytes=points[-1]["engram_bytes_total"], load_ms=meta["load_ms"],
                prompt_ms=points[0]["step_ms"], decode_ms=round(sum(r["step_ms"] for r in points[1:]),3))


def evaluate(args, runner=run_model, methods=(("direct",None), ("calculator",None), ("calculator",37))):
    from tokenizers import Tokenizer
    from jinja2 import Environment
    tk = Tokenizer.from_str(pinned(args.source/"tokenizer.json",TOK))
    env = Environment()
    env.policies["json.dumps_kwargs"] = {"sort_keys":False,"ensure_ascii":False}
    template = env.from_string(pinned(args.source/"chat_template.jinja",TEMPLATE))

    def predict(messages, seed, tool):
        prompt = template.render(messages=messages, tools=[SCHEMA] if tool else [],
                                 enable_thinking=False, add_generation_prompt=True)
        record = runner(args, tk.encode(prompt,add_special_tokens=False).ids, seed)
        ids = record["ids"]
        record["text"] = tk.decode(ids[:-1] if record["completed"] else ids,
                                   skip_special_tokens=False)
        return record

    for a,b in CASES:
        for mode,seed in methods:
            question = (f"A file contains exactly {a} records of {b} bytes each. "
                        "How many bytes does it contain in total? ")
            if mode != "direct":
                question += "Call multiply once to compute the answer. "
            question += "Give the final answer as digits only."
            messages = [dict(role="user",content=question)]
            first = predict(messages, seed, mode != "direct")
            answer = first
            r = dict(inputs=[a,b], method=mode, seed=seed, first=first, expected=a*b)
            if mode != "direct":
                call = parse_call(first["text"]) if first["completed"] else None
                r["parsed"] = call is not None
                r["arguments_correct"] = call is not None and sorted(call.values()) == sorted((a,b))
                if call:
                    # Only this bounded arithmetic is implemented. No model-selected host action.
                    value = str(call["a"] * call["b"])
                    messages += [
                        dict(role="assistant",content="",tool_calls=[
                            dict(id="c1",type="function",function=dict(name="multiply",arguments=call))]),
                        dict(role="tool",tool_call_id="c1",content=value)]
                    answer = r["second"] = predict(messages,None if seed is None else seed+1,True)
            r["answer_correct"] = answer["completed"] and answer["text"].strip() == str(a*b)
            r["passed"] = r.get("arguments_correct",True) and r["answer_correct"]
            yield r


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","source","cache","out"):
        p.add_argument(key,type=Path)
    opt = p.parse_args()
    with opt.out.open("x") as f:
        print(json.dumps(dict(scope="Strix lab. Synthetic arithmetic. Loyal v2 text-only Jinja compatibility "
                                    "template, no thinking. Each call cold at application level.",
                              binary=hashlib.sha256(opt.binary.read_bytes()).hexdigest(),
                              console_qualified=False)),file=f)
        for row in evaluate(opt):
            print(json.dumps(row), file=f, flush=True)
            print(row["inputs"],row["method"],row["seed"],row["passed"],flush=True)
