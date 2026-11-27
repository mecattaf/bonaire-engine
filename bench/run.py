#!/usr/bin/env python3
"""Run one fixed-token GRW1 parity/timing case and preserve crash identity first."""
from __future__ import annotations
import argparse
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import struct
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.results import validate_run
from bench.grw1 import (Request, exchange, prompt_hash, ProtocolError, Unsupported, GovernorStopped,
                        NO_CACHE, MTP_OFF, MTP_ON, NO_STOPS, DIGESTS, FULL_ROWS, PROFILE, CLOCKS, INSTRUMENTED)

EXIT_PASS, EXIT_FAIL, EXIT_INFRA, EXIT_UNSUPPORTED, EXIT_GOVERNOR = 0, 10, 20, 30, 40

def write_json(path: Path, value: object) -> None:
    raw = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())

def replace_json(path: Path, value: object) -> None:
    temporary = path.with_suffix(".pending")
    write_json(temporary, value)
    temporary.replace(path)

def load_prompt(path: Path) -> tuple[int, ...]:
    raw = path.read_bytes()
    if not raw or len(raw) % 4:
        raise ProtocolError("prompt must be nonempty little-endian uint32 data")
    return struct.unpack("<%dI" % (len(raw) // 4), raw)

def validate_identity(value: dict) -> None:
    if not isinstance(value, dict):
        raise ProtocolError("identity must be an object")
    for name in ("unit", "artifacts"):
        if not isinstance(value.get(name), dict):
            raise ProtocolError("identity missing " + name)
    for name in ("hostname", "cuh_model", "southbridge", "firmware", "active_cu_number", "boot_config", "cmdline", "kernel_release"):
        if name not in value["unit"]:
            raise ProtocolError("unit identity missing " + name)
        item = value["unit"][name]
        if name == "active_cu_number":
            if type(item) is not int or not 1 <= item <= 128:
                raise ProtocolError("invalid active CU identity")
        elif not isinstance(item, str) or not item.strip() or item.lower() in ("unknown", "unavailable", "operator-required"):
            raise ProtocolError("incomplete unit identity: " + name)
    if value["unit"]["boot_config"] not in ("V", "G", "orbis"):
        raise ProtocolError("unknown boot configuration")
    for name in ("engine_commit", "runtime_sha256", "kernels_sha256", "text_sha256", "model_idx_sha256", "weights_sha256"):
        if name not in value["artifacts"]:
            raise ProtocolError("artifact identity missing " + name)
        pattern = r"[0-9a-f]{40}" if name == "engine_commit" else r"[0-9a-f]{64}"
        if not isinstance(value["artifacts"][name], str) or not re.fullmatch(pattern, value["artifacts"][name]):
            raise ProtocolError("invalid artifact identity " + name)

def parity(tokens: list[int], reference: tuple[int, ...]) -> dict:
    same = sum(a == b for a, b in zip(tokens, reference))
    first = next((i for i, (a, b) in enumerate(zip(tokens, reference)) if a != b), None)
    if first is None and len(tokens) != len(reference):
        first = min(len(tokens), len(reference))
    return {"first_divergence": first, "token_agreement": same / max(len(tokens), len(reference), 1),
            "generated": len(tokens), "reference": len(reference),
            "max_abs_diff": None, "kl": None, "logit_comparison": "not supplied"}

def run(args) -> int:
    identity = json.loads(args.identity.read_text())
    validate_identity(identity)
    if args.mtp:
        for key in ("mtp_weights_sha256", "mtp_idx_sha256"):
            digest = identity["artifacts"].get(key)
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ProtocolError("MTP identity missing or invalid: " + key)
    tokens = load_prompt(args.prompt)
    flags = INSTRUMENTED | NO_CACHE | NO_STOPS | (MTP_ON if args.mtp else MTP_OFF)
    if args.mode == "parity": flags |= DIGESTS
    if args.mode == "profile": flags |= PROFILE
    if args.full_position: flags |= FULL_ROWS
    if args.clocks: flags |= CLOCKS
    request = Request(tokens, args.max_new, 0.0, args.seed, (), flags, args.max_seq, args.run_key,
                      tuple(args.full_position))
    request.encode()
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "parity").mkdir()
    record = {
        "schema_version": 1, "platform": args.platform, "stage": "STAGE-0",
        "unit": identity["unit"], "artifacts": dict(identity["artifacts"], prompt_sha256=prompt_hash(tokens),
                          model_package_hashes=identity["artifacts"].get("model_package_hashes", {})),
        "settings": {"kv_codec": None, "expected_kv_codec": getattr(args,"kv_codec","tq4"), "context_cap": args.max_seq, "mtp": args.mtp,
                     "tokens_per_submission": None, "expected_tokens_per_submission": args.tokens_per_submission, "temperature": 0.0,
                     "seed": args.seed, "stop_tokens": False, "mode": args.mode},
        "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "exit_code": None, "gate_verdict": "incomplete", "provenance": "console", "passed_gate": False,
    }
    validate_run(record)
    write_json(args.out / "run.json", record)
    code = EXIT_INFRA
    dispatch_stream = None
    dispatch_writer = None
    try:
        if args.mode == "profile":
            import csv
            dispatch_stream = (args.out / ("dispatch.%s.csv" % args.case)).open("x", newline="")
            dispatch_writer = csv.DictWriter(dispatch_stream, ["kernel", "layer", "position", "position_count", "phase", "submission", "dispatch", "groups", "local", "start_ticks", "end_ticks", "tick_hz", "calibrated"], extrasaction="ignore")
            dispatch_writer.writeheader()
        start = time.monotonic()
        response = exchange(args.url, request, args.timeout, os.environ.get("BONAIRE_BEARER"),
                            dispatch_sink=dispatch_writer.writerow if dispatch_writer else None)
        elapsed = time.monotonic() - start
        peer = (response.metadata or {}).get("artifacts", {})
        for key in ("kernels_sha256", "model_idx_sha256", "weights_sha256"):
            if peer.get(key) != identity["artifacts"][key]:
                raise ProtocolError("endpoint artifact hash differs: " + key)
        if args.mtp:
            for key in ("mtp_weights_sha256", "mtp_idx_sha256"):
                if peer.get(key) != identity["artifacts"][key]:
                    raise ProtocolError("endpoint MTP artifact differs: " + key)
        observed_kv = (response.metadata or {}).get("kv_codec")
        if observed_kv is None:
            raise Unsupported("endpoint does not report its loaded KV codec")
        if observed_kv != getattr(args,"kv_codec","tq4"):
            raise ProtocolError("endpoint loaded KV codec differs from expected setting")
        record["settings"]["kv_codec"] = observed_kv
        input_fixtures = (response.metadata or {}).get("input_fixtures")
        if not isinstance(input_fixtures, dict):
            raise Unsupported("endpoint does not report exact input fixtures")
        for kind in ("rope", "tuning"):
            fixture = input_fixtures.get(kind)
            if not isinstance(fixture, dict):
                raise Unsupported("endpoint missing exact " + kind + " fixture")
            digest = fixture.get("sha256")
            if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
                raise ProtocolError("invalid exact input fixture SHA: " + kind)
            if not isinstance(fixture.get("file"),str) or not fixture["file"] or type(fixture.get("bytes")) is not int or fixture["bytes"] <= 0:
                raise ProtocolError("invalid exact input fixture receipt: " + kind)
            expected = identity["artifacts"].get(kind + "_sha256")
            if expected is not None and expected != digest:
                raise ProtocolError("exact input fixture differs from expected: " + kind)
            record["artifacts"][kind + "_sha256"] = digest
        rope = input_fixtures["rope"]
        if rope.get("positions") != args.max_seq or type(rope.get("dimensions")) is not int or rope["dimensions"] <= 0 or rope["bytes"] != args.max_seq * rope["dimensions"] * 4:
            raise ProtocolError("RoPE fixture shape does not match actual context layout")
        observed_cap = (response.metadata or {}).get("tokens_per_submission")
        if observed_cap is not None and (type(observed_cap) is not int or observed_cap <= 0):
            raise ProtocolError("invalid endpoint submission cap")
        if args.tokens_per_submission is not None:
            if observed_cap is None:
                raise Unsupported("endpoint does not report its actual submission cap")
            if observed_cap != args.tokens_per_submission:
                raise ProtocolError("endpoint submission cap differs from expected setting")
        record["settings"]["tokens_per_submission"] = observed_cap
        (args.out / "parity" / ("tokens.%s.u32" % args.case)).write_bytes(struct.pack("<%dI" % len(response.tokens), *response.tokens))
        with (args.out / "parity" / ("digests.%s.jsonl" % args.case)).open("x") as stream:
            for row in response.digests:
                stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
        if response.dispatches:
            if dispatch_writer is None:
                raise ProtocolError("unexpected dispatch records outside profile mode")
            dispatch_writer.writerows(response.dispatches)
        m = response.metrics
        case = {"prompt_id": args.case, "context_class": args.context_class,
                "prompt_tokens": len(tokens), "generated_tokens": response.produced,
                "prefill_tok_s": response.read / response.prefill_seconds if response.prefill_seconds and args.mode != "profile" else None,
                "decode_tok_s": response.produced / response.decode_seconds if response.decode_seconds and args.mode != "profile" else None,
                "prefill_seconds": response.prefill_seconds, "decode_seconds": response.decode_seconds,
                "wall_seconds": elapsed, "gpu_busy_seconds": m.get("gpu_busy_seconds") if args.mode != "profile" else None,
                "profile_only": args.mode == "profile", "tokens_per_submission": observed_cap,
                "mtp": m.get("mtp"), "peak_memory": m.get("peak_memory"),
                "sclk_before_mhz": m.get("sclk_before_mhz"), "sclk_after_mhz": m.get("sclk_after_mhz"),
                "clock_probes": response.clock_probes,
                "dispatch_records": response.dispatch_count,
                "mode": args.mode, "endpoint_identity": response.metadata,
                "unavailable": [key for key in ("gpu_busy_seconds", "mtp", "peak_memory", "sclk_before_mhz", "sclk_after_mhz") if m.get(key) is None] + (["tokens_per_submission"] if observed_cap is None else [])}
        with (args.out / "bench.jsonl").open("x") as stream:
            stream.write(json.dumps(case, sort_keys=True, allow_nan=False) + "\n")
        code = EXIT_PASS
        record["gate_verdict"] = "measurement-recorded"
        if args.reference:
            result = parity(response.tokens, load_prompt(args.reference))
            write_json(args.out / "parity" / "parity.json", result)
            code = EXIT_PASS if result["first_divergence"] is None else EXIT_FAIL
            record["gate_verdict"] = "token-identity-pass" if code == EXIT_PASS else "token-identity-fail"
        if args.mode == "parity" and not args.reference:
            record["gate_verdict"] = "golden-trace-recorded"
    except GovernorStopped as exc:
        code, record["gate_verdict"] = EXIT_GOVERNOR, "governor-stop"
        record["error"] = str(exc)
    except Unsupported as exc:
        code, record["gate_verdict"] = EXIT_UNSUPPORTED, "unsupported"
        record["error"] = str(exc)
    except (ProtocolError, OSError, ValueError, http.client.HTTPException) as exc:
        code, record["gate_verdict"] = EXIT_INFRA, "infrastructure-error"
        record["error"] = str(exc)
    finally:
        if dispatch_stream is not None:
            try:
                dispatch_stream.flush()
                os.fsync(dispatch_stream.fileno())
                dispatch_stream.close()
            except OSError as exc:
                code, record["gate_verdict"] = EXIT_INFRA, "infrastructure-error"
                record["error"] = "cannot persist dispatch profile: " + str(exc)
        record["exit_code"] = code
        validate_run(record)
        replace_json(args.out / "run.json", record)
    return code

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", required=True)
    p.add_argument("--identity", type=Path, required=True)
    p.add_argument("--prompt", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--platform", choices=("orbis", "linux"), required=True)
    p.add_argument("--case", default="short")
    p.add_argument("--context-class", choices=("short", "4k", "16k"), default="short")
    p.add_argument("--mode", choices=("parity", "timing", "profile"), default="parity")
    p.add_argument("--mtp", action="store_true")
    p.add_argument("--max-new", type=int, default=128)
    p.add_argument("--max-seq", type=int, default=8192)
    p.add_argument("--kv-codec", choices=("tq4","k-f16_v-i8","f16"), default="tq4")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--run-key", type=lambda s: int(s, 0), default=1)
    p.add_argument("--tokens-per-submission", type=int, choices=range(1, 129), default=None)
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--clocks", action="store_true")
    p.add_argument("--full-position", action="append", type=int, default=[])
    p.add_argument("--reference", type=Path)
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.case):
        p.error("case must be a simple filename component")
    try:
        return run(args)
    except (ProtocolError, OSError, ValueError, http.client.HTTPException) as exc:
        print(str(exc), file=sys.stderr)
        return EXIT_INFRA

if __name__ == "__main__":
    raise SystemExit(main())
