# SPDX-License-Identifier: GPL-3.0-only
"""In-memory socket-pair proof for a single isolated Pups preview request.

No listener, remote endpoint, credentials, command dispatch or tool execution.
A stream represents one request. The model revision is pinned at both ends.
"""
import json
import re
import socket
import struct
from concurrent.futures import ThreadPoolExecutor

from engines.loyal.plan import CONTEXT, REVISION
from references.loyal_calculator import STOP

REQUEST = struct.Struct('<4s20sII')
RESPONSE = struct.Struct('<4sII')
PIN = bytes.fromhex(REVISION)
VOCAB = 248320
MAX_OUTPUT = 64


def admit(count, limit):
    # The runner can predict from its final input position. Keep one slot
    # more conservative here so the terminal ID fits the host transcript.
    if (type(count) is not int or type(limit) is not int or count < 1 or
            not 1 <= limit <= MAX_OUTPUT or count + limit > CONTEXT):
        raise ValueError('outside admitted preview context')


def packed(ids):
    if not ids or any(type(i) is not int or not 0 <= i < VOCAB for i in ids):
        raise ValueError('token ID')
    return struct.pack(f'<{len(ids)}I', *ids)


def receive(channel, length):
    buf = bytearray()
    while len(buf) < length:
        chunk = channel.recv(length-len(buf))
        if not chunk:
            raise ValueError('incomplete frame')
        buf.extend(chunk)
    return bytes(buf)


def read_ids(channel, count):
    ids = list(struct.unpack(f'<{count}I', receive(channel, count*4)))
    if channel.recv(1) or any(t >= VOCAB for t in ids):
        raise ValueError('trailing data or invalid ID')
    return ids


def request(channel, ids, limit):
    admit(len(ids), limit)
    channel.sendall(REQUEST.pack(b'PUP1', PIN, len(ids), limit) + packed(ids))
    channel.shutdown(socket.SHUT_WR)
    tag, status, size = RESPONSE.unpack(receive(channel, RESPONSE.size))
    if tag != b'END1' or status or not 1 <= size <= limit:
        raise ValueError('trial failed or invalid response length')
    tokens = read_ids(channel, size)
    if tokens[-1] not in STOP or any(i in STOP for i in tokens[:-1]):
        raise ValueError('truncation or premature stop')
    return tokens


def worker(channel, generate):
    with channel:
        tag, revision, count, limit = REQUEST.unpack(receive(channel, REQUEST.size))
        if tag != b'PUP1' or revision != PIN:
            raise ValueError('wrong model')
        admit(count, limit)
        ids = read_ids(channel, count)
        # One fixed local worker is selected before any request. The
        # transport cannot select a binary, path, lease, adapter or flags.
        status, result = generate(ids, limit)
        if type(status) is not int or status != 0:
            channel.sendall(RESPONSE.pack(b'END1', 40 if status == 40 else 1, 0))
            return
        if not 1 <= len(result) <= limit:
            raise ValueError('invalid result length')
        channel.sendall(RESPONSE.pack(b'END1', 0, len(result)) + packed(result))


def exchange(ids, limit, generate):
    admit(len(ids), limit)
    packed(ids)
    with ThreadPoolExecutor(max_workers=1) as pool:
        host, device = socket.socketpair()
        job = pool.submit(worker, device, generate)
        try:
            with host:
                return request(host, ids, limit)
        finally:
            job.result()


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def argument_object(value):
    """Decode a DSH provider call for the Loyal template. Fixture fields only."""
    if type(value) is not str or len(value) > 1024:
        raise ValueError('arguments must be a short JSON string')
    args = json.loads(value, object_pairs_hook=unique)
    if type(args) is not dict or not args or any(type(v) not in (int, str) for v in args.values()):
        raise ValueError('arguments must be a nonempty flat object')
    return args


def parse_read(text):
    """Parse only the canned read operation. This grants no file access."""
    if type(text) is not str or not text.isascii() or len(text) > 512:
        raise ValueError('invalid response')
    match = re.fullmatch(r'<tool_call>\n<function=read>\n(.*)\n</function>\n</tool_call>', text.strip(), re.S)
    if not match:
        raise ValueError('one read call required')
    fields = re.findall(r'<parameter=(file_path|offset|limit)>\n([a-zA-Z0-9_./-]{1,64})\n</parameter>', match[1])
    if '\n'.join(f'<parameter={k}>\n{v}\n</parameter>' for k,v in fields) != match[1]:
        raise ValueError('unexpected parameter text')
    args = unique(fields)
    if set(args) != {'file_path', 'offset', 'limit'}:
        raise ValueError('missing or extra parameters')
    for key in ('offset','limit'):
        if not re.fullmatch('[1-9][0-9]{0,4}', args[key]):
            raise ValueError('expected positive integer')
        args[key] = int(args[key])
    return args
