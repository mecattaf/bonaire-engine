import dataclasses
import http.server
import json
import struct
import threading
import unittest

from bench import grw1

class WireTests(unittest.TestCase):
    def test_original_wire_exact(self):
        req = grw1.Request((17, 23), 3, 0.0, 7, (101,), 1)
        raw = bytes.fromhex("47525731020000000300000000000000070000000100000001000000650000001100000017000000")
        self.assertEqual(req.encode(), raw)
        self.assertEqual(grw1.decode_request(raw), req)

    def test_extension_roundtrip_and_truncation(self):
        req = grw1.Request((1, 2, 3), 5, flags=grw1.INSTRUMENTED | grw1.MTP_OFF | grw1.DIGESTS,
                           max_seq=8192, run_key=17, positions=(2, 4))
        raw = req.encode()
        self.assertEqual(grw1.decode_request(raw), req)
        for cut in range(len(raw)):
            with self.assertRaises(grw1.ProtocolError): grw1.decode_request(raw[:cut])
        with self.assertRaises(grw1.ProtocolError): grw1.decode_request(raw + b"x")

    def test_reject_unknown_and_ignored_flags(self):
        for flags in (2, 256, grw1.INSTRUMENTED | grw1.MTP_OFF | grw1.MTP_ON):
            with self.assertRaises(grw1.ProtocolError):
                grw1.Request((1,), 1, flags=flags, max_seq=8192).encode()

    def test_stop_token_not_in_count(self):
        response = grw1.Response()
        for line in (b"c 0 2\n", b"p 2 1.000\n", b"t 17 101\n", b"d stop 1 0.100\n"):
            response.ingest(line)
        response.validate(grw1.Request((1, 2), 5))
        with self.assertRaises(grw1.ProtocolError): response.ingest(b"t 1\n")

    def test_bad_reply(self):
        for lines in ((b"c 0 2\n", b"p 2 nan\n"), (b"t 1\n",),
                      (b"c 0 2\n", b"p 1 1.0\n"), (b"e failure\n",), (b"x []\n",)):
            response = grw1.Response()
            with self.assertRaises(grw1.ProtocolError):
                for line in lines: response.ingest(line)

    def test_committed_mtp_digest_coverage_and_duplicate_rejection(self):
        request=grw1.Request((1,2),3,flags=grw1.INSTRUMENTED|grw1.MTP_ON|grw1.NO_STOPS|grw1.DIGESTS,max_seq=8192)
        def response(extra=None):
            result=grw1.Response()
            result.ingest(b'i {"protocol":"BGI1","max_seq":8192,"capabilities":["mtp_on","no_stops","digests"]}\n')
            for line in (b"c 0 2\n",b"p 2 1.000\n",b"t 17 23 29\n"):result.ingest(line)
            for pos in [1,2,3]+([] if extra is None else [extra]):
                row={"position":pos,"sha256":"0"*64,"top64":[[i,64.0-i] for i in range(64)]}
                result.ingest(("l "+json.dumps(row)+"\n").encode())
            result.ingest(b"d length 3 1.000\n")
            return result
        response().validate(request)
        for extra in (2,4):
            with self.assertRaises(grw1.ProtocolError):response(extra).validate(request)

    def test_profile_records_require_span_ids_and_exact_tick_fields(self):
        row={"kernel":"copy_f32","layer":-1,"position":0,"position_count":0,"phase":"state-copy",
             "submission":1,"dispatch":0,"groups":[1,1,1],"local":[256,1,1],
             "start_ticks":100,"end_ticks":120,"tick_hz":100000000,"calibrated":False}
        response=grw1.Response();response.ingest(("x "+json.dumps(row)+"\n").encode())
        self.assertEqual(response.dispatches[0]["position_count"],0)
        with self.assertRaises(grw1.ProtocolError):response.ingest(("x "+json.dumps(row)+"\n").encode())
        for key,value in (("start_ticks",121),("end_ticks",None),("submission",0),("calibrated",None)):
            bad=dict(row);bad[key]=value
            with self.assertRaises(grw1.ProtocolError):grw1.Response().ingest(("x "+json.dumps(bad)+"\n").encode())

    def test_full_rows_require_exact_dump_receipts(self):
        request=grw1.Request((1,2),2,flags=grw1.INSTRUMENTED|grw1.MTP_OFF|grw1.NO_STOPS|grw1.DIGESTS|grw1.FULL_ROWS,
                             max_seq=8192,run_key=17,positions=(1,))
        response=grw1.Response()
        response.ingest(b'i {"protocol":"BGI1","max_seq":8192,"capabilities":["mtp_off","no_stops","digests","full_rows"]}\n')
        for line in (b"c 0 2\n",b"p 2 1.000\n",b"t 17 23\n"):response.ingest(line)
        for pos in (1,2):
            response.ingest(("l "+json.dumps({"position":pos,"sha256":"0"*64,"top64":[[i,float(64-i)] for i in range(64)]})+"\n").encode())
        response.ingest(b"d length 2 1.000\n")
        with self.assertRaises(grw1.ProtocolError):response.validate(request)
        response.digests[0]["dump_file"]="/data/garlic_instr/00000011/logits.1.f32"
        response.validate(request)

    def test_profile_stream_does_not_retain_dispatch_dictionaries(self):
        row={"kernel":"copy_f32","layer":-1,"position":0,"position_count":0,"phase":"state-copy",
             "submission":1,"dispatch":0,"groups":[1,1,1],"local":[256,1,1],
             "start_ticks":100,"end_ticks":120,"tick_hz":100000000,"calibrated":False}
        seen=0
        def consume(record):
            nonlocal seen
            self.assertEqual(record["dispatch"],seen);seen+=1
        response=grw1.Response(dispatch_sink=consume)
        for ordinal in range(10000):
            row["dispatch"]=ordinal
            response.ingest(("x "+json.dumps(row)+"\n").encode())
        self.assertEqual(response.dispatch_count,10000)
        self.assertEqual(seen,10000)
        self.assertEqual(response.dispatches,[])
        with self.assertRaises(grw1.ProtocolError):response.ingest(("x "+json.dumps(row)+"\n").encode())

    def test_http_mock_and_unsupported_negotiation(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                req = grw1.decode_request(self.rfile.read(int(self.headers["Content-Length"])))
                self.send_response(200); self.end_headers()
                body = b"c 0 2\np 2 1.000\nt 17 23\nd length 2 0.100\n"
                if req.flags & grw1.INSTRUMENTED:
                    body = (b'i {"protocol":"BGI1","max_seq":8192,"capabilities":["mtp_off","no_stops"]}\n' + body)
                self.wfile.write(body)
            def log_message(self, *args): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            url = "http://127.0.0.1:%d/v1/raw" % server.server_port
            req = grw1.Request((1, 2), 2, flags=grw1.INSTRUMENTED | grw1.MTP_OFF | grw1.NO_STOPS, max_seq=8192)
            self.assertEqual(grw1.exchange(url, req).tokens, [17, 23])
            with self.assertRaises(grw1.Unsupported):
                grw1.exchange(url, dataclasses.replace(req, flags=req.flags | grw1.CLOCKS))
        finally:
            server.shutdown(); server.server_close(); thread.join()

    def test_clock_candidates_require_raw_pinned_before_and_after(self):
        import copy
        samples=[]
        for i,loops in enumerate((32768,65536,131072)):
            ticks=loops*32
            samples.append(dict(loops=loops,dependent_adds=loops*64,eop_start=1000,eop_end=1000+ticks,
                                wall_ns=ticks*10,s_memtime_start=2000,s_memtime_end=2000+ticks*8))
        event=dict(phase="before",kernel="clock_chain",bundle_sha256="fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5",
                   wall_clock="tsc_calibrated_at_startup",tsc_hz=1600000000,eop_hz_candidate=1e8,
                   sclk_counter_mhz_candidate=800,sclk_chain_mhz_candidate=800,calibrated=False,mclk_qualified=False,samples=samples)
        response=grw1.Response();response.ingest(("k "+json.dumps(event)+"\n").encode())
        with self.assertRaises(grw1.ProtocolError):response.ingest(("k "+json.dumps(event)+"\n").encode())
        for key,value in (("calibrated",True),("bundle_sha256","0"*64),("sclk_counter_mhz_candidate",799)):
            bad=copy.deepcopy(event);bad[key]=value
            with self.subTest(key=key),self.assertRaises(grw1.ProtocolError):grw1.Response().ingest(("k "+json.dumps(bad)+"\n").encode())
        req=grw1.Request((1,2),2,flags=grw1.INSTRUMENTED|grw1.CLOCKS,max_seq=8192)
        response.ingest(b'i {"protocol":"BGI1","max_seq":8192,"capabilities":["clocks"]}\n')
        for line in (b"c 0 2\n",b"p 2 1.000\n",b"t 17 23\n"):response.ingest(line)
        after=dict(event,phase="after");response.ingest(("k "+json.dumps(after)+"\n").encode())
        response.ingest(b"d length 2 1.000\n");response.validate(req)
        response.clock_probes.pop()
        with self.assertRaises(grw1.ProtocolError):response.validate(req)

if __name__ == "__main__": unittest.main()
