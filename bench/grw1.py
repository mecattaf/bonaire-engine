#!/usr/bin/env python3
"""Garlic GRW1, fork 0dbdb78, with the explicit BGI1 instrumentation extension.

This client performs no discovery and never contacts a console unless invoked
with its URL. BGI1 is negotiated by its versioned header and capability event;
an uninstrumented server cannot accidentally qualify a benchmark.
"""
from __future__ import annotations
import dataclasses
import hashlib
import http.client
import json
import math
import struct
import urllib.parse

HEADER = struct.Struct("<4sIIfIII")
EXT = struct.Struct("<4sIII")
NO_CACHE, MTP_OFF, MTP_ON, NO_STOPS = 1, 2, 4, 8
DIGESTS, FULL_ROWS, PROFILE, CLOCKS, INSTRUMENTED = 16, 32, 64, 128, 0x80000000
KNOWN_FLAGS = 255 | INSTRUMENTED
MAX_PROMPT, MAX_STOPS, MAX_POSITIONS = 65536, 64, 64

class ProtocolError(ValueError):
    pass

class Unsupported(ProtocolError):
    pass

class GovernorStopped(ProtocolError):
    pass

@dataclasses.dataclass(frozen=True)
class Request:
    tokens: tuple[int, ...]
    max_new: int = 128
    temperature: float = 0.0
    seed: int = 1
    stops: tuple[int, ...] = ()
    flags: int = NO_CACHE
    max_seq: int = 0
    run_key: int = 0
    positions: tuple[int, ...] = ()

    def encode(self) -> bytes:
        def u32(v):
            return isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 0xffffffff
        if not 0 < len(self.tokens) <= MAX_PROMPT or len(self.stops) > MAX_STOPS:
            raise ProtocolError("invalid prompt/stop count")
        if not all(u32(v) for v in (*self.tokens, *self.stops, self.seed, self.flags, self.run_key)):
            raise ProtocolError("token, seed, flag and run key fields must be uint32")
        if not isinstance(self.max_new, int) or not 1 <= self.max_new <= MAX_PROMPT:
            raise ProtocolError("max_new must be in 1..65536")
        if not math.isfinite(self.temperature) or self.temperature < 0:
            raise ProtocolError("temperature must be finite and nonnegative")
        if self.flags & ~KNOWN_FLAGS or self.flags & MTP_OFF and self.flags & MTP_ON:
            raise ProtocolError("unknown or contradictory flags")
        if self.flags & ~NO_CACHE and not self.flags & INSTRUMENTED:
            raise ProtocolError("instrumentation flags require BGI1")
        extension = b""
        if self.flags & INSTRUMENTED:
            if not 1 <= self.max_seq <= 24576 or len(self.tokens) + self.max_new + 2 > self.max_seq:
                raise ProtocolError("prompt + generation + two guard tokens must fit max_seq")
            if len(self.positions) > MAX_POSITIONS or len(set(self.positions)) != len(self.positions):
                raise ProtocolError("capture positions must be unique, at most 64")
            if not all(u32(v) and len(self.tokens) - 1 <= v < len(self.tokens) + self.max_new - 1 for v in self.positions):
                raise ProtocolError("capture position outside request")
            extension = EXT.pack(b"BGI1", self.max_seq, self.run_key, len(self.positions))
            extension += struct.pack("<%dI" % len(self.positions), *self.positions)
        elif self.max_seq or self.run_key or self.positions:
            raise ProtocolError("extended fields require BGI1")
        return (HEADER.pack(b"GRW1", len(self.tokens), self.max_new, self.temperature,
                            self.seed, len(self.stops), self.flags) + extension +
                struct.pack("<%dI" % (len(self.stops) + len(self.tokens)), *self.stops, *self.tokens))

def decode_request(body: bytes) -> Request:
    if len(body) < HEADER.size:
        raise ProtocolError("truncated GRW1 header")
    magic, n, max_new, temp, seed, ns, flags = HEADER.unpack_from(body)
    if magic != b"GRW1":
        raise ProtocolError("wrong GRW1 magic")
    at, max_seq, run_key, positions = HEADER.size, 0, 0, ()
    if flags & INSTRUMENTED:
        if len(body) < at + EXT.size:
            raise ProtocolError("truncated BGI1 header")
        emagic, max_seq, run_key, np = EXT.unpack_from(body, at)
        at += EXT.size
        if emagic != b"BGI1" or np > MAX_POSITIONS or len(body) < at + np * 4:
            raise ProtocolError("invalid BGI1 header")
        positions = struct.unpack_from("<%dI" % np, body, at)
        at += np * 4
    if n > MAX_PROMPT or ns > MAX_STOPS or len(body) != at + 4 * (n + ns):
        raise ProtocolError("invalid GRW1 body length")
    stops = struct.unpack_from("<%dI" % ns, body, at)
    tokens = struct.unpack_from("<%dI" % n, body, at + ns * 4)
    req = Request(tokens, max_new, temp, seed, stops, flags, max_seq, run_key, positions)
    req.encode()  # one validation contract for both directions
    return req

@dataclasses.dataclass
class Response:
    tokens: list[int] = dataclasses.field(default_factory=list)
    reused: int | None = None
    prompt: int | None = None
    read: int | None = None
    prefill_seconds: float | None = None
    decode_seconds: float | None = None
    produced: int | None = None
    finish: str | None = None
    metadata: dict | None = None
    digests: list[dict] = dataclasses.field(default_factory=list)
    dispatches: list[dict] = dataclasses.field(default_factory=list)
    dispatch_count: int = 0
    dispatch_sink: object = dataclasses.field(default=None, repr=False, compare=False)
    clock_probes: list[dict] = dataclasses.field(default_factory=list)
    metrics: dict = dataclasses.field(default_factory=dict)

    def ingest(self, line: bytes) -> None:
        if len(line) > 262144 or not line.endswith(b"\n"):
            raise ProtocolError("oversized or unterminated event")
        try:
            text = line.decode("utf-8").rstrip("\r\n")
            kind, _, payload = text.partition(" ")
            words = payload.split()
            if self.finish is not None:
                raise ProtocolError("event after terminal event")
            if kind == "e":
                if payload.startswith("unsupported"):
                    raise Unsupported(payload)
                if payload.startswith("governor "):
                    raise GovernorStopped(payload)
                raise ProtocolError("server error: " + payload)
            if kind == "c":
                if self.prompt is not None or len(words) != 2:
                    raise ProtocolError("duplicate/malformed cache event")
                self.reused, self.prompt = map(int, words)
                if not 0 <= self.reused < self.prompt <= MAX_PROMPT:
                    raise ProtocolError("invalid cache counts")
            elif kind == "p":
                if self.prompt is None or self.read is not None or len(words) != 2:
                    raise ProtocolError("misordered/duplicate prefill event")
                self.read, self.prefill_seconds = int(words[0]), float(words[1])
                if self.read != self.prompt - self.reused or not math.isfinite(self.prefill_seconds) or self.prefill_seconds < 0:
                    raise ProtocolError("invalid prefill counts/time")
            elif kind == "t":
                if self.read is None or not words:
                    raise ProtocolError("token event before prefill or empty token event")
                ids = [int(t) for t in words]
                if any(t < 0 or t > 0xffffffff for t in ids):
                    raise ProtocolError("invalid token ID")
                self.tokens.extend(ids)
                if len(self.tokens) > MAX_PROMPT + 1:
                    raise ProtocolError("too many generated tokens")
            elif kind == "d":
                if self.read is None or len(words) != 3 or words[0] not in ("length", "stop", "cancel"):
                    raise ProtocolError("malformed terminal event")
                self.finish, self.produced, self.decode_seconds = words[0], int(words[1]), float(words[2])
                # Donor sends a stop token without including it in `produced`.
                expected = len(self.tokens) - (self.finish == "stop")
                if self.produced != expected or not math.isfinite(self.decode_seconds) or self.decode_seconds < 0:
                    raise ProtocolError("invalid terminal counts/time")
            elif kind in ("i", "l", "x", "k", "m"):
                obj = json.loads(payload, parse_constant=lambda value: (_ for _ in ()).throw(ProtocolError("non-finite JSON")))
                if not isinstance(obj, dict):
                    raise ProtocolError("instrumentation event must be an object")
                if kind == "i":
                    if self.metadata is not None:
                        raise ProtocolError("duplicate identity event")
                    self.metadata = obj
                elif kind == "l":
                    self.digests.append(obj)
                elif kind == "k":
                    if obj.get("phase") not in ("before", "after") or obj.get("phase") in [p["phase"] for p in self.clock_probes]:
                        raise ProtocolError("invalid or duplicate clock probe phase")
                    if obj.get("kernel") != "clock_chain" or obj.get("bundle_sha256") != "fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5":
                        raise ProtocolError("clock probe does not use the pinned diagnostic kernel")
                    if obj.get("calibrated") is not False or obj.get("mclk_qualified") is not False:
                        raise ProtocolError("clock candidate cannot claim console qualification")
                    if obj.get("wall_clock") != "tsc_calibrated_at_startup" or type(obj.get("tsc_hz")) is not int or obj["tsc_hz"] <= 0:
                        raise ProtocolError("clock probe requires calibrated startup TSC identity")
                    for key in ("eop_hz_candidate", "sclk_counter_mhz_candidate", "sclk_chain_mhz_candidate"):
                        if type(obj.get(key)) not in (int,float) or not math.isfinite(obj[key]) or obj[key] <= 0:
                            raise ProtocolError("invalid clock frequency candidate")
                    samples=obj.get("samples")
                    if not isinstance(samples,list) or len(samples)!=3:
                        raise ProtocolError("clock probe requires three raw samples")
                    for sample,loops in zip(samples,(32768,65536,131072)):
                        if not isinstance(sample,dict) or sample.get("loops")!=loops or sample.get("dependent_adds")!=loops*64:
                            raise ProtocolError("clock probe work differs from pinned loop envelope")
                        for key in ("eop_start","eop_end","wall_ns","s_memtime_start","s_memtime_end"):
                            if type(sample.get(key)) is not int or not 0 <= sample[key] < 2**64:
                                raise ProtocolError("invalid raw clock probe counter")
                        if not sample["wall_ns"] or sample["eop_end"]<=sample["eop_start"] or sample["s_memtime_end"]<=sample["s_memtime_start"]:
                            raise ProtocolError("nonpositive clock probe delta")
                    first,last=samples[0],samples[2]
                    eop_delta=(last["eop_end"]-last["eop_start"])-(first["eop_end"]-first["eop_start"])
                    mem_delta=(last["s_memtime_end"]-last["s_memtime_start"])-(first["s_memtime_end"]-first["s_memtime_start"])
                    wall_delta=last["wall_ns"]-first["wall_ns"]
                    if min(eop_delta,mem_delta,wall_delta)<=0 or samples[0]["wall_ns"]>250000000:
                        raise ProtocolError("clock probe slope/envelope invalid")
                    hz=eop_delta*1e9/wall_delta
                    candidates=(hz,mem_delta*hz/eop_delta/1e6,(131072-32768)*64*4*hz/eop_delta/1e6)
                    for key,value in zip(("eop_hz_candidate","sclk_counter_mhz_candidate","sclk_chain_mhz_candidate"),candidates):
                        if not math.isclose(obj[key],value,rel_tol=1e-7):
                            raise ProtocolError("clock frequency candidate differs from raw counters")
                    self.clock_probes.append(obj)
                elif kind == "x":
                    required = ("kernel", "layer", "position", "position_count", "phase", "submission", "dispatch", "groups", "local", "start_ticks", "end_ticks", "tick_hz", "calibrated")
                    if any(key not in obj for key in required):
                        raise ProtocolError("incomplete dispatch profile record")
                    if not isinstance(obj["kernel"], str) or not obj["kernel"] or not all(c.isascii() and (c.isalnum() or c == "_") for c in obj["kernel"]):
                        raise ProtocolError("invalid profile kernel name")
                    if type(obj["layer"]) is not int or not -1 <= obj["layer"] < 128:
                        raise ProtocolError("invalid profile layer")
                    for key in ("position", "position_count", "submission", "dispatch", "start_ticks", "end_ticks", "tick_hz"):
                        if type(obj[key]) is not int or not 0 <= obj[key] < 2**64:
                            raise ProtocolError("invalid profile counter: " + key)
                    if not obj["submission"] or not obj["tick_hz"] or obj["end_ticks"] < obj["start_ticks"] or not (obj["start_ticks"] or obj["end_ticks"]):
                        raise ProtocolError("invalid profile timestamp/submission")
                    if obj["dispatch"] != self.dispatch_count:
                        raise ProtocolError("missing or duplicate profile ordinal")
                    if not isinstance(obj["phase"], str) or not obj["phase"] or type(obj["calibrated"]) is not bool:
                        raise ProtocolError("invalid profile phase/calibration")
                    for key in ("groups", "local"):
                        if not isinstance(obj[key], list) or len(obj[key]) != 3 or any(type(v) is not int or not 0 < v <= 0xffffffff for v in obj[key]):
                            raise ProtocolError("invalid profile dimensions")
                    if self.dispatch_sink is None:
                        self.dispatches.append(obj)
                    else:
                        self.dispatch_sink(obj)
                    self.dispatch_count += 1
                else:
                    self.metrics.update(obj)
            else:
                raise ProtocolError("unknown event: " + kind)
        except (UnicodeError, ValueError, OverflowError, TypeError) as exc:
            if isinstance(exc, ProtocolError):
                raise
            raise ProtocolError("malformed event") from exc

    def validate(self, request: Request) -> None:
        if self.finish is None:
            raise ProtocolError("reply ended before terminal event")
        if self.prompt != len(request.tokens) or self.produced > request.max_new:
            raise ProtocolError("reply/request counts differ")
        if request.flags & NO_STOPS and (self.finish != "length" or self.produced != request.max_new):
            raise ProtocolError("fixed-token timing case ended early")
        if request.flags & NO_CACHE and self.reused:
            raise ProtocolError("server reused a disabled cache")
        if request.flags & INSTRUMENTED:
            if not self.metadata or self.metadata.get("protocol") != "BGI1":
                raise Unsupported("server did not acknowledge BGI1")
            if self.metadata.get("max_seq") != request.max_seq:
                raise ProtocolError("server KV layout cap differs")
            for bit, capability in ((MTP_OFF, "mtp_off"), (MTP_ON, "mtp_on"), (NO_STOPS, "no_stops"),
                                    (DIGESTS, "digests"), (FULL_ROWS, "full_rows"), (PROFILE, "profile"), (CLOCKS, "clocks")):
                if request.flags & bit and capability not in self.metadata.get("capabilities", []):
                    raise Unsupported("server did not acknowledge " + capability)
        if request.flags & DIGESTS:
            expected = set(range(len(request.tokens) - 1, len(request.tokens) + self.produced - 1))
            seen = set()
            for row in self.digests:
                position = row.get("position")
                digest = row.get("sha256", "")
                top = row.get("top64")
                if not isinstance(position, int) or position in seen or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                    raise ProtocolError("invalid or duplicate logit digest")
                if not isinstance(top, list) or len(top) != 64:
                    raise ProtocolError("missing top64")
                if any(not isinstance(x, list) or len(x) != 2 or not isinstance(x[0], int) or not isinstance(x[1], (float, int)) or not math.isfinite(x[1]) for x in top):
                    raise ProtocolError("invalid top64 values")
                seen.add(position)
            if seen != expected:
                raise ProtocolError("logit digest coverage differs from emitted tokens")
            if request.flags & FULL_ROWS:
                by_position = {row["position"]: row for row in self.digests}
                for position in request.positions:
                    expected_path = "/data/garlic_instr/%08x/logits.%d.f32" % (request.run_key, position)
                    if by_position.get(position, {}).get("dump_file") != expected_path:
                        raise ProtocolError("missing or wrong full-row dump receipt")
        if request.flags & PROFILE and not self.dispatch_count:
            raise ProtocolError("profile requested but no dispatch records returned")
        if not request.flags & PROFILE and self.dispatch_count:
            raise ProtocolError("unsolicited dispatch profile")
        if request.flags & CLOCKS:
            if [p["phase"] for p in self.clock_probes] != ["before","after"]:
                raise ProtocolError("clock request requires before/after probe records")
        elif self.clock_probes:
            raise ProtocolError("unsolicited clock probes")

def exchange(url: str, request: Request, timeout: float = 120, bearer: str | None = None, *, dispatch_sink=None) -> Response:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ProtocolError("URL must be explicit http(s), without credentials")
    if parsed.query or parsed.fragment:
        raise ProtocolError("endpoint URL cannot contain query/fragment")
    cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = cls(parsed.hostname, parsed.port, timeout=timeout)
    headers = {"Content-Type": "application/octet-stream"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    try:
        conn.request("POST", parsed.path or "/v1/raw", request.encode(), headers)
        stream = conn.getresponse()
        if stream.status != 200:
            raise ProtocolError("HTTP status %d" % stream.status)
        response = Response(dispatch_sink=dispatch_sink)
        while True:
            line = stream.readline(262145)
            if not line:
                break
            response.ingest(line)
        response.validate(request)
        return response
    finally:
        conn.close()

def prompt_hash(tokens: tuple[int, ...] | list[int]) -> str:
    return hashlib.sha256(struct.pack("<%dI" % len(tokens), *tokens)).hexdigest()
