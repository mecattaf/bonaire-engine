#!/usr/bin/env python3
"""Validate the shared, crash-first diagnostic/benchmark result record.

Unknown observations are JSON null. Missing identity never becomes a passed
console gate. Local addresses, serials and MACs belong to operator receipts.
"""
import argparse
import json
from pathlib import Path
import re
import sys

UNIT_FIELDS = ("hostname", "cuh_model", "southbridge", "firmware", "active_cu_number",
               "boot_config", "cmdline", "kernel_release")
ARTIFACT_FIELDS = ("engine_commit", "runtime_sha256", "kernels_sha256", "text_sha256",
                   "model_package_hashes", "prompt_sha256")
SETTING_FIELDS = ("kv_codec", "context_cap", "mtp", "tokens_per_submission", "temperature", "seed")
EXIT_CODES = (0, 10, 20, 30, 40)

class ResultError(ValueError): pass

def validate_run(record):
    if not isinstance(record, dict) or record.get("schema_version") != 1:
        raise ResultError("expected results schema version 1")
    for name, fields in (("unit", UNIT_FIELDS), ("artifacts", ARTIFACT_FIELDS), ("settings", SETTING_FIELDS)):
        obj = record.get(name)
        if not isinstance(obj, dict): raise ResultError("missing object: " + name)
        missing = [field for field in fields if field not in obj]
        if missing: raise ResultError(name + " missing: " + ", ".join(missing))
    if record.get("platform") not in ("linux", "orbis", "mock"):
        raise ResultError("invalid platform")
    if not isinstance(record.get("probe", record.get("stage")), str):
        raise ResultError("probe or stage name required")
    if record.get("exit_code") not in (*EXIT_CODES, None): raise ResultError("invalid exit code")
    if not isinstance(record.get("gate_verdict"), str): raise ResultError("gate verdict required")
    if record["unit"]["boot_config"] not in ("V", "G", "orbis", None): raise ResultError("invalid boot config")
    for key, value in record["artifacts"].items():
        if key.endswith("sha256") and value is not None and not re.fullmatch(r"[0-9a-f]{64}", str(value)):
            raise ResultError("invalid sha256: " + key)
    commit = record["artifacts"]["engine_commit"]
    if commit is not None and not re.fullmatch(r"[0-9a-f]{40}", str(commit)):
        raise ResultError("engine commit must be full SHA or null")
    dry = record.get("dry_run", False) or record.get("provenance") == "mock"
    if dry and (record.get("passed_gate", False) or record["gate_verdict"] not in ("dry_run", "incomplete", "infrastructure-error")):
        raise ResultError("mock/dry-run result cannot pass a gate")
    if record.get("passed_gate", False):
        if record["exit_code"] != 0 or record.get("provenance") != "console":
            raise ResultError("passed console gate requires exit 0 and console provenance")
        if any(not isinstance(record["unit"][key],str) or not record["unit"][key].strip()
               for key in UNIT_FIELDS if key != "active_cu_number"):
            raise ResultError("passed console gate requires complete unit identity")
        cu = record["unit"]["active_cu_number"]
        if type(cu) is not int or cu <= 0:
            raise ResultError("passed console gate requires a positive active CU count")
    # Recursively reject private hardware/network identity keys.
    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key.lower() in ("serial", "serial_number", "mac", "mac_address", "ip", "ip_address"):
                    raise ResultError("private identity field: " + key)
                walk(child)
        elif isinstance(value, list):
            for child in value: walk(child)
    walk(record)
    return record

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_json", type=Path)
    args = p.parse_args()
    try:
        validate_run(json.loads(args.run_json.read_text()))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr); return 20
    print("valid results schema 1")
    return 0

if __name__ == "__main__": raise SystemExit(main())
