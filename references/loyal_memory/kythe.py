"""Read native Kythe JSON entries offline and bind anchors to exact source bytes."""
import argparse
from base64 import b64decode
from bisect import bisect_right
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from typing import NamedTuple


class VName(NamedTuple):
    corpus: str
    root: str = ""
    path: str = ""
    language: str = ""
    signature: str = ""


EDGE = "/kythe/edge/"
DEFS = {EDGE+x for x in ("defines", "defines/binding", "defines/implicit")}
CALLS = {EDGE+x for x in ("ref/call", "ref/call/direct", "ref/call/implicit")}
PARENT = EDGE+"childof"
KIND, TEXT, START, END = ("/kythe/"+k for k in ("node/kind", "text", "loc/start", "loc/end"))
FORMAT = "kythe-local-v1"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate JSON key")
    return result


def vname(d):
    check(isinstance(d, dict) and d.keys() <= set(VName._fields)
          and all(isinstance(s, str) and "\0" not in s for s in d.values()), "invalid VName")
    return VName(**{"corpus": "", **d})


def read_entries(data):
    facts = {}
    links = set()
    parents = defaultdict(set)
    for line in data.splitlines():
        e = json.loads(line, object_pairs_hook=unique)
        check(isinstance(e, dict) and "source" in e and "fact_name" in e and
              e.keys() <= {"source", "target", "edge_kind", "fact_name", "fact_value"},
              "expect one Kythe Entry per line")
        source = vname(e["source"])
        name = e["fact_name"]
        edge = e.get("edge_kind", "")
        value = e.get("fact_value", "")
        check(all(isinstance(x, str) for x in (name, edge, value)), "invalid Entry")
        if edge:
            check(name == "/" and not value and "target" in e, "malformed edge")
            target = vname(e["target"])
            if edge in DEFS or edge in CALLS:
                links.add((source, edge, target))
            elif edge == PARENT:
                parents[source].add(target)
        else:
            check(name.startswith("/kythe/") and "target" not in e, "malformed fact")
            if name in (TEXT, KIND, START, END):
                raw = b64decode(value, validate=True)
                check(facts.setdefault((source, name), raw) == raw, "conflicting fact")
    return facts, links, parents


def file_info(source, root, facts):
    path = Path(source.path)
    check(path.parts and not path.is_absolute() and ".." not in path.parts
          and path.as_posix() == source.path and "\\" not in source.path,
          "expected canonical project-relative file")
    file = VName(source.corpus, source.root, source.path)
    check(facts.get((file, KIND)) == b"file" and (file, TEXT) in facts, "missing file text")
    buf = facts[file, TEXT]
    buf.decode("utf-8", errors="strict")
    local = root/path
    check(local.resolve() == local and local.is_file(), "missing or linked source file")
    with local.open("rb") as f:
        check(f.read(len(buf)+1) == buf, "indexed source has changed")
    return buf, [0]+[m.end() for m in re.finditer(b"\n", buf)]


def span(source, facts, buf, lines):
    check(facts.get((source, KIND)) == b"anchor", "missing anchor kind")
    start, end = (facts.get((source, k), b"") for k in (START, END))
    check(start.isdigit() and end.isdigit(), "missing or malformed offsets")
    a, b = int(start), int(end)
    check(0 <= a <= b <= len(buf) and all(i == len(buf) or buf[i] & 192 != 128 for i in (a, b)),
          "invalid UTF-8 byte range")
    line = bisect_right(lines, a)
    return dict(path=source.path, start=a, end=b, line=line, column=a-lines[line-1]+1)


def read_graph(entries: Path, *, revision: str, corpus: str, sha256: str, root: Path):
    """Revision is a caller-supplied source pin. Check stream and source bytes separately."""
    check(re.fullmatch("[0-9a-f]{40}", revision) and corpus, "missing revision or corpus")
    with entries.open("rb") as f:
        data = f.read((64 << 20)+1)
    check(len(data) <= 64 << 20 and hashlib.sha256(data).hexdigest() == sha256,
          "entry stream too large or digest mismatch")
    facts, links, parents = read_entries(data)
    check(links, "no definition or call edges")
    files, definitions, calls = {}, [], []
    root = root.resolve(strict=True)
    for source, edge, target in sorted(links):
        check(source.corpus == corpus and not source.root, "unexpected anchor corpus or root")
        if source.path not in files:
            files[source.path] = file_info(source, root, facts)
        item = dict(site=span(source, facts, *files[source.path]), source=source._asdict(),
                    edge=edge, target=target._asdict())
        if edge in DEFS:
            definitions.append(item)
        else:
            # File containment and childof/context alone do not identify callers.
            item["callers"] = [p._asdict() for p in sorted(parents[source])
                               if p.signature and facts.get((p, KIND)) not in (b"file", b"anchor")]
            calls.append(item)
    return dict(format=FORMAT, revision=revision, corpus=corpus, entries_sha256=sha256,
                sha256={k: hashlib.sha256(v[0]).hexdigest() for k, v in files.items()},
                definitions=definitions, calls=calls)


def stable_id(revision, card):
    raw = json.dumps([FORMAT, revision, card], sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def cards(graph):
    """Join only unambiguous semantic targets. Report unresolved totals separately."""
    bindings = defaultdict(set)
    full = defaultdict(set)
    for d in graph["definitions"]:
        if d["edge"] == EDGE+"defines/binding":
            dest = bindings
        elif d["edge"] == EDGE+"defines":
            dest = full
        else:
            continue
        dest[vname(d["target"])].add(tuple(sorted(d["site"].items())))

    def definition(target):
        key = vname(target)
        choices = bindings[key] or full[key]
        if len(choices) != 1 or len(full[key]) > 1:
            return None
        site = dict(next(iter(choices)))
        if site["start"] == site["end"]:
            return None
        info = dict(site, symbol=key.signature, signature=key.signature, vname=target)
        if full[key]:
            body = dict(next(iter(full[key])))
            # An arrow function's binding can precede the entire expression.
            # Its exact VName, not lexical containment, supplies the join.
            if body["path"] != site["path"] or body["start"] == body["end"]:
                return None
            info.update(definition_start=body["start"], definition_end=body["end"])
        return info

    edges = []
    for c in graph["calls"]:
        if len(c["callers"]) != 1:
            continue
        caller = definition(c["callers"][0])
        callee = definition(c["target"])
        if caller and callee:
            card = dict(caller=caller, callee=callee, callsite=c["site"],
                        anchor=c["source"], edge=c["edge"])
            card["id"] = stable_id(graph["revision"], card)
            edges.append(card)
    edges.sort(key=lambda c: (c["callsite"]["path"], c["callsite"]["start"], c["id"]))
    return {k: v for k, v in graph.items() if k not in ("definitions", "calls")} | dict(
        scope="Static local joins from Kythe entries. UTF-8 bytes, exclusive end, one-based line and byte column.",
        console_qualified=False, definitions=len(graph["definitions"]), calls=len(graph["calls"]),
        joined=len(edges), edges=edges)


def compact(card):
    """One line for the Kythe or Clang source cards. Use the record for identity."""
    def describe(node):
        label = f"{node['path']}:{node['line']} {node['symbol']}"
        if node.get("signature") and node["symbol"] != node["signature"]:
            label += " " + node["signature"]
        return label
    site = card["callsite"]
    return (f"{describe(card['caller'])} -> {describe(card['callee'])} "
            f"@ {site['path']}:{site['line']}:{site['column']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("entries", type=Path)
    for key in ("revision", "corpus", "sha256", "root", "out"):
        p.add_argument("--"+key, required=True, type=Path if key in ("root", "out") else str)
    p.add_argument("--cards", action="store_true")
    args = vars(p.parse_args())
    out, join = args.pop("out"), args.pop("cards")
    graph = read_graph(**args)
    result = cards(graph) if join else graph
    with out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
