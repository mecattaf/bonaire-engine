# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import json
import os
import socket
import unittest

from references.loyal_memory import split_host as host, window, effort


class SplitHostTests(unittest.TestCase):
    def test_limit_includes_reserved_output(self):
        for count, limit in ((16320, 64), (16383, 1)):
            host.admit(count, limit)
        for count, limit in ((16321, 64), (16384, 1), (10, 65), (0, 1), (-1, 1),
                             (10, 0), (False, 1), (10, 1.0)):
            with self.assertRaises(ValueError):
                host.admit(count, limit)
        self.assertEqual((host.REQUEST.size, host.RESPONSE.size), (32, 12))

    def test_complete_frame_required(self):
        self.assertEqual(host.exchange([0, 248319], 2, lambda x, n: (0,[x[0],248046])), [0,248046])
        for status, ids in ((40,[1,248046]), (1,[248046]), (0,[]), (0,[1,2]), (0,[248044,248046]),
                            (0,[248320,248046]), (0,[False,248046]), (0,[1,2,248046])):
            with self.assertRaises(ValueError):
                host.exchange([23], 2, lambda x,n: (status, ids))
        for bad in ([248320], [-1], [True], []):
            with self.assertRaises(ValueError):
                host.exchange(bad, 2, lambda x,n: self.fail('unexpected invocation'))

    def test_malformed_requests_are_inert(self):
        header = host.REQUEST.pack(b'PUP1', host.PIN, 2, 1)
        for frame in (header[:4], header, header+b'\0'*9,
                      host.REQUEST.pack(b'PUP1', bytes(20), 1, 1),
                      host.REQUEST.pack(b'PUP1', host.PIN, 2**32-1, 1),
                      host.REQUEST.pack(b'PUP2', host.PIN, 1, 1)):
            a, b = socket.socketpair()
            with a, b, self.assertRaises(ValueError):
                a.sendall(frame)
                a.shutdown(socket.SHUT_WR)
                host.worker(b, lambda x,n: self.fail('unexpected invocation'))

    def test_one_inert_read(self):
        fields = '\n'.join(f'<parameter={k}>\n{v}\n</parameter>' for k,v in window.TARGET.items())
        text = f'<tool_call>\n<function=read>\n{fields}\n</function>\n</tool_call>'
        self.assertEqual(host.parse_read(text), window.TARGET)
        for reply in (text+text, text+' more', text.replace('offset','limit'),
                      text.replace('3','0'), text.replace('2','02'), text.replace('2','２')):
            with self.assertRaises(ValueError):
                host.parse_read(reply)
        self.assertEqual(host.argument_object(json.dumps(window.TARGET)), window.TARGET)
        for arg in ('{}', '{"v":1,"v":2}', '{"x":true}', '{"x":[1]}', '[]', '{} extra'):
            with self.assertRaises(ValueError):
                host.argument_object(arg)

    @unittest.skipUnless(os.getenv('PUPS_IMPACT_SOURCE'), 'needs v2 assets')
    def test_context_after_render(self):
        encode, _ = window.renderer(Path(os.environ['PUPS_IMPACT_SOURCE']))
        for target in (0, 2048, 4096, 16320, 16321):
            ids = window.fixture(encode, target)
            self.assertEqual(len(ids), target or 443)
            if target == 16321:
                with self.assertRaises(ValueError):
                    host.admit(len(ids), 64)
            else:
                host.admit(len(ids), 64)


class EffortTests(unittest.TestCase):
    def test_cap_and_stop(self):
        class Tokenizer:
            def decode(self, ids, skip_special_tokens):
                return 'NO_CALL' if ids == [8725,14503] else ''
        def check(ids):
            return effort.split(ids, 'low', 248069, Tokenizer(), effort.CASES[1])
        self.assertEqual(check([1,2]), ('capped_thinking',2,0))
        self.assertEqual(check([1,248046]), ('missing_end',1,0))
        self.assertEqual(check([1,248069,8725]), ('capped_answer',2,1))
        self.assertEqual(check([1,248069,8725,14503,248046]), ('pass',2,2))

    def test_cases(self):
        for c in effort.CASES:
            if not c.tool:
                self.assertEqual(effort.score(c, 'NO_CALL'), 'pass')
                continue
            fields = '\n'.join(f'<parameter={k}>\n{v}\n</parameter>' for k,v in reversed(c.args))
            reply = f'<tool_call>\n<function={c.tool}>\n{fields}\n</function>\n</tool_call>'
            self.assertEqual(effort.score(c, reply), 'pass')
            self.assertEqual(effort.score(c, 'NO_CALL'), 'missed')
            self.assertEqual(effort.score(c, reply+reply), 'multiple')
            self.assertEqual(effort.score(effort.CASES[1], reply), 'unwanted')
