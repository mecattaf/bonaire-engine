# SPDX-License-Identifier: GPL-3.0-only
"""Extract resolved member calls from one pinned Pups translation unit with Clang."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

REVISION = "85248336684ca28e0c2c5ca3793bfc66df551d67"
SOURCE = "917a245427725946fd2d5fd553840a401221237e9c57576bc0ccb2f6503d0bc6"
LAYOUT = "3a8b28a7921084bb8b88357b3fc269cdb6679042b986747da18795372d1ef6b7"
BASE = "engines/loyal/pups/"
CLASSES = {
    "Model": "trial.cpp", "Weights": "weights.h", "FetchLane": "linux_pool.h",
    **dict.fromkeys(("Conv", "Engram", "Mix", "Delta", "Attention"), "graph.h"),
}
FLAGS = ("-std=c++17 -march=btver2 -mtune=btver2 -mno-avx2 -mno-fma -mno-bmi2 "
         "-fno-strict-aliasing -ffp-contract=off -fno-math-errno "
         "-I. -Icommon -Iengines/loyal -pthread -fsyntax-only "
         "-Xclang -ast-dump=json").split() + [BASE + "trial.cpp"]


def inputs(root):
    paths = [root / BASE / "trial.cpp"]
    for directory in ("common", "engines/loyal", "governor"):
        paths.extend((root / directory).rglob("*.h"))
    if any(p.is_symlink() for p in paths + [root / "layout.inc"]):
        raise ValueError("use a plain source archive")
    data = {str(p.relative_to(root)): p.read_bytes() for p in sorted(paths)}
    lines = "".join(f"{sha256(raw).hexdigest()}  {name}\n" for name, raw in data.items())
    if sha256(lines.encode()).hexdigest() != SOURCE:
        raise ValueError("different source snapshot")
    if sha256((root / "layout.inc").read_bytes()).hexdigest() != LAYOUT:
        raise ValueError("different generated layout")
    return data


def classes(lines):
    """Stream Clang's indented JSON one top-level record at a time."""
    part = None
    found = {}
    for line in lines:
        if line == b'    {\n':
            part = [line]
        elif part is not None:
            if line in (b'    },\n', b'    }\n'):
                node = json.loads(b"".join(part) + b"}")
                name = node.get("name")
                if node["kind"] == "CXXRecordDecl" and node.get("completeDefinition") and name in CLASSES:
                    if name in found:
                        raise ValueError("ambiguous class")
                    found[name] = node
                part = None
            elif line.startswith(b'      "kind":') and b'"CXXRecordDecl"' not in line:
                part = None
            else:
                part.append(line)
    if found.keys() != CLASSES.keys():
        raise ValueError("missing classes or unexpected Clang JSON")
    return found


def anchor(path, raw, loc, name):
    """Cross-check Clang's UTF-8 byte offsets against the pinned source."""
    start = loc["offset"]
    end = start + loc["tokLen"]
    line = raw.count(b"\n", 0, start) + 1
    column = start - raw.rfind(b"\n", 0, start)
    if (start < 0 or end > len(raw) or raw[start:end] != name.encode()
            or loc.get("line", line) != line or loc.get("col") != column
            or Path(loc.get("file", path)) != Path(path)):
        raise ValueError("source anchor mismatch")
    return dict(path=path, line=line, column=column, start=start, end=end,
                text=raw.splitlines()[line - 1].decode().strip())


def calls(node, in_lambda=False):
    """Skip implicit closure classes. Their bodies also appear under LambdaExpr."""
    if node.get("kind") == "CXXRecordDecl":
        return
    children = node.get("inner", [])
    if node.get("kind") == "CXXMemberCallExpr" and children and children[0]["kind"] == "MemberExpr":
        yield children[0], in_lambda
    for child in children:
        yield from calls(child, in_lambda or node.get("kind") == "LambdaExpr")


def extract(records, data):
    definitions = {}
    bodies = {}
    for name, record in records.items():
        path = BASE + CLASSES[name]
        raw = data[path]
        anchor(path, raw, record["loc"], name)
        for decl in record.get("inner", []):
            if decl.get("kind") != "CXXMethodDecl" or decl.get("isImplicit"):
                continue
            for body in decl.get("inner", []):
                if body["kind"] != "CompoundStmt":
                    continue
                method = decl["name"]
                token = anchor(path, raw, decl["loc"], method)
                begin, end = (decl["range"][key] for key in ("begin", "end"))
                definitions[decl["id"]] = dict(**token, symbol=f"{name}::{method}",
                                                signature=decl["type"]["qualType"],
                                                definition_start=begin["offset"],
                                                definition_end=end["offset"] + end["tokLen"])
                bodies[decl["id"]] = body
    edges = []
    for key, body in bodies.items():
        caller = definitions[key]
        path = caller["path"]
        for member, nested in calls(body):
            callee = definitions.get(member.get("referencedMemberDecl"))
            if not callee:
                continue
            if member["name"] != callee["symbol"].split("::")[-1]:
                raise ValueError("wrong target name")
            token = anchor(path, data[path], member["range"]["end"], member["name"])
            if not caller["definition_start"] <= token["start"] < token["end"] <= caller["definition_end"]:
                raise ValueError("call outside enclosing method")
            edges.append(dict(caller=caller, callee=callee, callsite=token, in_lambda=nested))
    if not edges:
        raise ValueError("no resolved calls")
    return sorted(edges, key=lambda e: (e["callsite"]["path"], e["callsite"]["start"]))


def run(root, clang):
    data = inputs(root)
    version = subprocess.check_output([clang, "--version"], text=True).splitlines()
    with subprocess.Popen([clang, *FLAGS], cwd=root, stdout=subprocess.PIPE) as proc:
        records = classes(proc.stdout)
        if proc.wait():
            raise ValueError("failed Clang parse")
    if data != inputs(root):
        raise ValueError("source changed")
    edges = extract(records, data)
    if len(edges) != 50 or len({(e["callsite"]["path"], e["callsite"]["start"]) for e in edges}) != 50:
        raise ValueError("unexpected pinned call set")
    return dict(revision=REVISION, source_sha256=SOURCE, layout_sha256=LAYOUT,
                sha256={p: sha256(data[p]).hexdigest() for p in sorted({BASE + p for p in CLASSES.values()})},
                compiler=version[:2], flags=FLAGS, classes=sorted(CLASSES),
                scope="Selected production C++ methods only. Caller is the lexical enclosing method. "
                      "Byte offsets zero-based with exclusive ends. Lines and columns one-based.",
                console_qualified=False, edges=edges)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--clang", default="clang++")
    args = parser.parse_args()
    result = run(args.root, args.clang)
    with args.out.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
