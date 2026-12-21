"""Answer exact, versioned static call queries without a model."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

from references.loyal_memory import clang_edges, kythe, prepare


def identity(node):
    if "vname" in node:
        return kythe.vname(node["vname"])
    return tuple(node[k] for k in ("path", "start", "end", "symbol", "signature"))


def position(site):
    return site["path"], site["line"], site["column"]


def verified(path, digest, revision, root, entries=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("card digest mismatch")
    saved = json.loads(raw, object_pairs_hook=kythe.unique)
    if not re.fullmatch("[0-9a-f]{40}", revision) or revision != saved["revision"]:
        raise ValueError("revision mismatch")
    if saved.get("format") == kythe.FORMAT:
        if entries is None:
            raise ValueError("Kythe requires the complete pinned stream")
        graph = kythe.read_graph(entries, revision=revision, corpus=saved["corpus"],
                                 sha256=saved["entries_sha256"], root=root)
        actual = kythe.cards(graph)
        known = {c["id"]: c for c in actual["edges"]}
        if (any(actual[k] != saved[k] for k in ("sha256", "calls", "definitions", "joined")) or
                any(known.get(c["id"]) != c for c in saved["edges"])):
            raise ValueError("receipt disagrees with indexed source")
        return saved, actual, graph["calls"]
    if entries is not None or not saved.get("compiler") or "format" in saved:
        raise ValueError("unknown card format")
    if (revision != clang_edges.REVISION or saved["source_sha256"] != clang_edges.SOURCE or
            saved["layout_sha256"] != clang_edges.LAYOUT or saved["flags"] != clang_edges.FLAGS):
        raise ValueError("wrong Clang configuration")
    sources = clang_edges.inputs(root)
    if any(name not in sources or sha256(sources[name]).hexdigest() != expected
           for name, expected in saved["sha256"].items()):
        raise ValueError("unverified source file")
    for edge in saved["edges"]:
        if any(edge[k]["path"] not in saved["sha256"] for k in ("caller", "callee", "callsite")):
            raise ValueError("unverified edge")
    return saved, saved, None


class Index:
    """All endpoints are local to the supplied index. Raw calls guard against lost ambiguity."""
    def __init__(self, cards, raw=None):
        self.by_site = defaultdict(list)
        self.by_caller = defaultdict(list)
        self.by_location = defaultdict(set)
        self.origins = defaultdict(set)
        self.raw = defaultdict(list) if raw is not None else None
        for path in cards["sha256"]:
            self.origins[Path(path).name].add(path)
        for c in cards["edges"]:
            self.by_site[position(c["callsite"])].append(c)
            self.by_caller[identity(c["caller"])].append(c)
            for d in (c["caller"], c["callee"]):
                self.by_location[Path(d["path"]).name, d["line"]].add(identity(d))
        if raw is not None:
            for c in raw:
                self.raw[position(c["site"])].append(c)

    def lookup(self, pos, end=None):
        # A dropped external call can wrap a resolvable local call at the same byte.
        if self.raw is not None:
            found = [c for c in self.raw.get(pos, ()) if end is None or c["site"]["end"] == end]
            if len(found) != 1:
                return ("ambiguous" if found else "absent"), None
        local = [c for c in self.by_site.get(pos, ()) if end is None or c["callsite"]["end"] == end]
        if len(local) > 1:
            return "ambiguous", None
        if not local:
            return ("unresolved" if self.raw is not None else "absent"), None
        return "resolved", local[0]

    def targets(self, edge, hops):
        first = identity(edge["callee"])
        if hops == 1:
            return {first}
        if hops == 2:
            return {identity(c["callee"]) for c in self.by_caller.get(first, ())}
        raise ValueError("only one or two static hops supported")

    def impact(self, question, ends=None):
        # Parse only the experiment's fixed grammar. Neither answer labels nor
        # producer-selected rows enter the traversal.
        match = re.fullmatch(
            r"Which call in ([\w.]+), (\d+):(\d+) or (\d+):(\d+), reaches the changed declaration "
            r"([\w.]+):(\d+) in exactly ([12]) hops?\? Reply with the line number only\.", question)
        if not match:
            raise ValueError("unknown question")
        file, a, b, c, d, changed, line, hops = match.groups()
        locations = self.by_location.get((changed, int(line)), set())
        if not locations:
            return "absent_target"
        if len(locations) != 1 or len(self.origins[file]) != 1 or a == c:
            return "ambiguous_location"
        path, = self.origins[file]
        reaches = []
        for ln, col in ((a, b), (c, d)):
            pos = path, int(ln), int(col)
            status, site = self.lookup(pos, (ends or {}).get(pos))
            if status != "resolved":
                return status
            targets = self.targets(site, int(hops))
            if not targets:
                return "missing_continuation"
            if targets & locations:
                reaches.append(ln)
        return reaches[0] if len(reaches) == 1 else ("both_reach" if reaches else "neither_reaches")


def score(index, tasks, ends=None):
    rows = []
    for task in tasks:
        answer = index.impact(task["question"], ends)
        rows.append(dict(question=task["question"], result=answer, expected=task["expected"]))
    return dict(correct=sum(r["result"] == r["expected"] for r in rows),
                abstained=sum(not r["result"].isdigit() for r in rows), results=rows)


def coverage(data, index):
    count = Counter((c["callsite"]["path"], c["callsite"]["line"]) for c in data["edges"])
    hops = Counter(len(index.targets(c, 2)) for c in data["edges"])
    return dict(sites=len(data["edges"]), lines_with_multiple_sites=sum(n > 1 for n in count.values()),
                distinct_two_hop_target_counts=dict(sorted(hops.items())))


def filtering(raw, full, selected):
    # Compare complete target VNames, including dependencies missing from the
    # local declaration inventory. No shortest path or arbitrary tie-break.
    outgoing = defaultdict(set)
    positions = defaultdict(list)
    for c in raw:
        for caller in c["callers"]:
            outgoing[kythe.vname(caller)].add(kythe.vname(c["target"]))
        positions[position(c["site"])].append(c)
    index, subset = Index(full), Index(selected)
    hidden, changed, lost = [], 0, 0
    missing = set()
    for edge in full["edges"]:
        site = edge["callsite"]
        candidates = positions[position(site)]
        same = [c for c in candidates if c["site"]["end"] == site["end"]]
        if len(same) != 1 or same[0]["target"] != edge["callee"]["vname"]:
            raise ValueError("precision loss at a full source span")
        if len(candidates) > 1:
            hidden.append(dict(site=site, alternatives=[
                dict(end=c["site"]["end"], target=c["target"]) for c in candidates]))
        initial = outgoing[identity(edge["callee"])]
        remaining = index.targets(edge, 2)
        if not remaining <= initial:
            raise ValueError("invented path")
        changed += remaining != initial
        lost += bool(initial) and not remaining
        missing.update(initial - remaining)
    reduced = []
    for c in selected["edges"]:
        dropped = index.targets(c, 2) - subset.targets(c, 2)
        if dropped:
            reduced.append(dict(site=c["callsite"], lost=[t._asdict() for t in sorted(dropped)]))
    return dict(raw_calls=len(raw), raw_start_positions=len(positions),
                raw_ambiguous_starts=sum(len(v) != 1 for v in positions.values()),
                direct_target_names_raw=len({kythe.vname(c["target"]) for c in raw}),
                direct_target_names_retained=len({identity(c["callee"]) for c in full["edges"]}),
                retained_calls=len(full["edges"]), changed_direct_targets_at_exact_span=0,
                hidden_ambiguity=hidden, two_hop_sets_reduced_on_retained_sites=changed,
                two_hop_sets_emptied_on_retained_sites=lost,
                distinct_two_hop_target_names_removed=len(missing),
                two_hop_loss_from_further_selection=reduced)


def audit(engine, root, entries, clang_root):
    folder = engine/"qualification/evidence/2026-12-21/loyal"
    result = dict(scope="Static local targets in two pinned indexes. No runtime or model calls.",
                  console_qualified=False)
    for name, digest in (("kythe", "3fb1907326c7e22e21e3def5bd4756c92a1ec051a8d27347772ab05da2ed3dd1"),
                         ("clang", "09eb095b0bc7660db9955675262c1d64ee10a46e06d95bf88a2abab8222bbb2e")):
        ts = name == "kythe"
        saved, data, raw = verified(folder/name/"cards.json", digest, prepare.REVISIONS[name],
                                    root if ts else clang_root, entries if ts else None)
        tasks = list(prepare.packets(saved, name))
        index, checked = Index(data), Index(data, raw)
        row = dict(revision=data["revision"], cards_sha256=digest, coverage=coverage(data, index),
                   local=score(index, tasks))
        if ts:
            row.update(selected=score(Index(saved), tasks), selected_coverage=coverage(saved, Index(saved)),
                       guarded=score(checked, tasks), filtering=filtering(raw, data, saved),
                       entries_sha256=data["entries_sha256"])
            path = "kythe/typescript/indexer.ts"
            row["confirmed_end"] = score(checked, tasks, {(path, 710, 35): 27109})
            probes = [
                ("710:35 or 712:33", "utf8.ts:32", "2 hops"),
                ("505:9 or 687:12", "utf8.ts:32", "1 hop"),
                ("505:9 or 687:12", "utf8.ts:120000", "1 hop"),
            ]
            row["negative_controls"] = []
            for pair, target, hops in probes:
                question = (f"Which call in indexer.ts, {pair}, reaches the changed declaration "
                            f"{target} in exactly {hops}? Reply with the line number only.")
                row["negative_controls"].append(dict(question=question, local=index.impact(question)))
            cases = []
            for line, col, end in ((710, 35, None), (710, 35, 27109), (710, 35, 27120),
                                   (710, 35, 27121), (2746, 7, None)):
                status, c = checked.lookup((path, line, col), end)
                cases.append(dict(line=line, column=col, end=end, status=status,
                                  card_id=c["id"] if c else None))
            row["controls"] = cases
        result[name] = row
    return result


def lookup(args):
    _, data, raw = verified(args.cards, args.sha256, args.revision, args.root, args.entries)
    status, c = Index(data, raw).lookup((args.path, args.line, args.column), args.end)
    response = dict(status=status, revision=args.revision, cards_sha256=args.sha256,
                    scope="Static local declaration in the pinned Kythe stream" if raw is not None
                    else "Static declaration in the selected Clang methods only")
    if c:
        response["card"] = c
    print(json.dumps(response, indent=2))
    return 0 if c else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    q = sub.add_parser("lookup")
    for key in ("cards", "root", "entries"):
        q.add_argument("--"+key, type=Path, required=key!="entries")
    for key in ("revision", "sha256", "path"):
        q.add_argument("--"+key, required=True)
    for key in ("line", "column", "end"):
        q.add_argument("--"+key, type=int, required=key!="end")
    a = sub.add_parser("audit")
    a.add_argument("--clang-root", type=Path, required=True)
    for key in ("engine", "root", "entries", "out"):
        a.add_argument("--"+key, type=Path, required=True)
    opt = p.parse_args()
    try:
        if opt.action == "lookup":
            raise SystemExit(lookup(opt))
        report = audit(opt.engine, opt.root, opt.entries, opt.clang_root)
        with opt.out.open("x") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.error(str(exc))
