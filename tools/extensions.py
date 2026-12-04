#!/usr/bin/env python3
"""Check declarative Bonaire model extensions without executing their code.

check/index/show validate local metadata and hash-bound evidence only. They do
not download weights, compile providers, open a GPU, or establish inference
readiness. Version 1 intentionally has no runnable extension state.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*\Z")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
REVISION = re.compile(r"[0-9a-f]{40}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
HANDLE = re.compile(r"@[A-Za-z0-9][A-Za-z0-9-]{0,38}\Z")
TARGET = {"os": "linux", "arch": "x86_64", "device": "ps4-original-2013",
          "gpu": "liverpool", "isa": "gfx704", "package_contract": 1}
FIELDS = {"format", "name", "version", "description", "maintainers", "target",
          "source", "licenses", "source_weights", "recipe", "prepared_receipt"}
WEIGHT_FIELDS = {"repo", "revision", "file", "published_sha256", "published_file_bytes"}
PAYLOADS = {"weights.bin", "weights.index.json", "source.header.bin", "source.padding.bin"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shape(value, fields, label):
    require(isinstance(value, dict) and set(value) == fields,
            f"{label}: fields must be {sorted(fields)}")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def secure_url(value):
    require(isinstance(value, str), "source URL must be a string")
    parsed = urlsplit(value)
    require(parsed.scheme == "https" and parsed.hostname and not parsed.username
            and not parsed.password and not parsed.query and not parsed.fragment
            and not any(c.isspace() for c in value),
            "source URL must be HTTPS without credentials, query or fragment")


def safe_path(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative,
            "reference path must be relative POSIX text")
    parts = Path(relative).parts
    require(not Path(relative).is_absolute() and ".." not in parts,
            "reference path must stay below its root")
    current = root.resolve()
    for part in parts:
        current = current / part
        require(not current.is_symlink(), "reference path may not contain a symlink")
    require(current.resolve().is_relative_to(root.resolve()), "reference path escapes root")
    return current


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def object_without_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def load(path):
    require(path.stat().st_size <= 16 << 20, "metadata file exceeds 16 MiB")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_without_duplicates)


def referenced(root, reference):
    shape(reference, {"path", "sha256"}, "reference")
    require(isinstance(reference["sha256"], str) and SHA.fullmatch(reference["sha256"]),
            "reference sha256 must have 64 lowercase hex characters")
    path = safe_path(root, reference["path"])
    require(path.is_file() and sha256_file(path) == reference["sha256"],
            f"reference hash differs: {reference['path']}")
    return load(path)


def weights(value):
    shape(value, WEIGHT_FIELDS, "source_weights")
    require(isinstance(value["repo"], str)
            and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value["repo"]),
            "source_weights.repo must name owner/repository")
    require(isinstance(value["revision"], str) and REVISION.fullmatch(value["revision"]),
            "source_weights.revision must be an exact 40-hex commit")
    require(isinstance(value["published_sha256"], str) and SHA.fullmatch(value["published_sha256"]),
            "source_weights.published_sha256 must have 64 lowercase hex characters")
    require(type(value["published_file_bytes"]) is int and value["published_file_bytes"] > 0,
            "source_weights.published_file_bytes must be positive")
    require(isinstance(value["file"], str) and value["file"]
            and not Path(value["file"]).is_absolute() and ".." not in Path(value["file"]).parts
            and "\\" not in value["file"], "source_weights.file must be a relative POSIX path")


def prepared(root, entry):
    reference = entry["prepared_receipt"]
    if reference is None:
        return "research"
    receipt = referenced(root, reference)
    require(isinstance(receipt, dict), "prepared receipt must be an object")
    require(receipt.get("format") == "BONAIRE-PREPARED-WEIGHTS-RECEIPT-1",
            "prepared evidence needs a versioned prepared-weights receipt")
    receipt_source = receipt.get("source")
    require(isinstance(receipt.get("package"), str) and NAME.fullmatch(receipt["package"])
            and isinstance(receipt_source, dict)
            and {key: receipt_source.get(key) for key in WEIGHT_FIELDS} == entry["source_weights"],
            "prepared receipt package/source differs from extension")
    require(receipt.get("state") == "prepared" and receipt.get("contains_weights") is True
            and receipt.get("inference_supported") is False,
            "prepared receipt must explicitly deny inference support")
    require(isinstance(receipt.get("manifest_sha256"), str)
            and SHA.fullmatch(receipt["manifest_sha256"]), "prepared manifest hash missing")
    reconstruction = receipt.get("source_reconstruction", {})
    source = entry["source_weights"]
    require(isinstance(reconstruction, dict) and reconstruction.get("byte_exact") is True
            and reconstruction.get("sha256") == source["published_sha256"]
            and reconstruction.get("bytes") == source["published_file_bytes"],
            "prepared receipt does not reconstruct the exact pinned source")
    payloads = receipt.get("files", {})
    require(isinstance(payloads, dict) and PAYLOADS <= set(payloads),
            "prepared receipt omits a required payload identity")
    for name, record in payloads.items():
        safe_path(Path("/unused"), name)
        require(isinstance(record, dict) and type(record.get("bytes")) is int
                and record["bytes"] >= 0 and isinstance(record.get("sha256"), str)
                and SHA.fullmatch(record["sha256"]), f"invalid prepared payload identity: {name}")
    require(payloads["weights.bin"]["bytes"] > 0 and payloads["weights.index.json"]["bytes"] > 0,
            "prepared weights/index must be nonempty")
    return "prepared"


def validate(root, path):
    entry = load(path)
    shape(entry, FIELDS, "extension")
    require(entry["format"] == "BONAIRE-EXTENSION-1", "unknown extension format")
    require(isinstance(entry["name"], str) and NAME.fullmatch(entry["name"]), "invalid extension name")
    require(path.name == entry["name"] + ".json", "extension filename must match its name")
    require(isinstance(entry["version"], str) and VERSION.fullmatch(entry["version"]), "invalid extension version")
    require(nonempty(entry["description"]), "extension description is required")
    require(isinstance(entry["maintainers"], list) and entry["maintainers"]
            and all(isinstance(m, str) and HANDLE.fullmatch(m) for m in entry["maintainers"])
            and len(set(entry["maintainers"])) == len(entry["maintainers"]), "maintainers must be distinct handles")
    require(entry["target"] == TARGET
            and all(type(entry["target"][key]) is type(value) for key, value in TARGET.items()),
            "only the original 2013 PS4 Liverpool static package contract is supported")
    shape(entry["source"], {"repository", "revision", "tree_digest"}, "source")
    secure_url(entry["source"]["repository"])
    require(isinstance(entry["source"]["revision"], str) and REVISION.fullmatch(entry["source"]["revision"]),
            "source.revision must pin an exact 40-hex commit")
    require(isinstance(entry["source"]["tree_digest"], str)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", entry["source"]["tree_digest"]), "source tree digest missing")
    shape(entry["licenses"], {"source", "weights"}, "licenses")
    for label, record in entry["licenses"].items():
        shape(record, {"spdx", "url"}, "license " + label)
        require(nonempty(record["spdx"]) and record["spdx"] != "NOASSERTION", "license provenance is required")
        secure_url(record["url"])
    weights(entry["source_weights"])
    if entry["recipe"] is not None:
        recipe = referenced(root, entry["recipe"])
        require(recipe.get("package") == entry["name"], "recipe belongs to another package")
    state = prepared(root, entry)
    # No manifest field, receipt status, or user-supplied label can turn v1
    # into a runnable package. Existing B1/B2/B4 and A1-A5 guards stay in charge.
    return {**entry, "state": state, "inference_supported": False,
            "console_qualified": False, "source_digest_verified": False}


def tree_digest(root):
    """Gufo-compatible path/NUL/content digest of a clean regular-file tree.

    Bonaire additionally refuses symlinks, preventing a digest operation from
    following a link outside the reviewed tree. No Git hooks or build code run.
    """
    root = root.resolve()
    files = []
    for directory, subdirectories, names in os.walk(root, followlinks=False):
        subdirectories[:] = [d for d in subdirectories if not (Path(directory) == root and d == ".git")]
        for name in subdirectories + names:
            require(not (Path(directory) / name).is_symlink(), "source tree contains a symlink")
        for name in names:
            path = Path(directory) / name
            require(path.is_file(), "source tree contains a non-regular file")
            files.append(path.relative_to(root))
    require(files, "source tree has no regular files")
    digest = hashlib.sha256()
    for relative in sorted(files, key=lambda p: p.parts):
        digest.update(relative.as_posix().encode() + b"\0")
        with (root / relative).open("rb") as source:
            while chunk := source.read(1 << 20):
                digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def catalog(root):
    rows = [validate(root, path) for path in sorted((root / "extensions/entries").glob("*.json"))]
    require(len({row["name"] for row in rows}) == len(rows), "extension names must be unique")
    return {"format": "BONAIRE-EXTENSION-CATALOG-1", "extensions": rows}


def render(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("index")
    show = sub.add_parser("show"); show.add_argument("name")
    digest = sub.add_parser("digest"); digest.add_argument("directory", type=Path)
    verify = sub.add_parser("verify-source"); verify.add_argument("name"); verify.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "digest":
            print(tree_digest(args.directory)); return 0
        result = catalog(args.root)
        if args.command in ("show", "verify-source"):
            rows = [row for row in result["extensions"] if row["name"] == args.name]
            require(len(rows) == 1, "extension not found")
            row = rows[0]
            if args.command == "verify-source":
                require(tree_digest(args.directory) == row["source"]["tree_digest"], "source tree digest differs")
                row["source_digest_verified"] = True
            print(render(row), end=""); return 0
        index = args.root / "extensions/index.json"
        if args.command == "index":
            index.write_text(render(result), encoding="utf-8"); return 0
        require(index.is_file() and index.read_text(encoding="utf-8") == render(result),
                "extensions/index.json is stale: run tools/extensions.py index")
        print(f"Validated {len(result['extensions'])} extension metadata entries; no source or hardware execution")
        return 0
    except (ValueError, OSError, TypeError, KeyError) as error:
        print(f"extensions: {error}", file=sys.stderr); return 1


if __name__ == "__main__":
    raise SystemExit(main())
