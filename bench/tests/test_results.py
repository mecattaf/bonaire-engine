import argparse
import http.client
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from bench import run, results, grw1

def identity():
    return {"unit": {"hostname":"ps4-dummy", "cuh_model":"CUH-2016A", "southbridge":"Belize",
                     "firmware":"11.00", "active_cu_number":16, "boot_config":"G", "cmdline":"fixture", "kernel_release":"fixture"},
            "artifacts": {"engine_commit":"1"*40, "runtime_sha256":"2"*64, "kernels_sha256":"3"*64,
                          "text_sha256":"4"*64, "model_idx_sha256":"5"*64, "weights_sha256":"6"*64}}

class ResultTests(unittest.TestCase):
    def test_incomplete_and_untyped_identity_rejected(self):
        for bad in (None, 17, [], "not-a-hash"):
            value=identity();value["artifacts"]["runtime_sha256"]=bad
            with self.assertRaises(grw1.ProtocolError):run.validate_identity(value)
        for key in identity()["unit"]:
            value=identity();value["unit"][key]=None
            with self.assertRaises(grw1.ProtocolError):run.validate_identity(value)
        with self.assertRaises(grw1.ProtocolError):run.validate_identity(None)
    def setup_case(self, root):
        ipath=root/"identity.json"; ipath.write_text(json.dumps(identity()))
        prompt=root/"prompt.u32"; prompt.write_bytes(struct.pack("<2I",1,2))
        return argparse.Namespace(identity=ipath,prompt=prompt,out=root/"out",mtp=False,mode="timing",full_position=[],
                                  clocks=False,max_new=2,seed=17,max_seq=8192,run_key=1,platform="linux",tokens_per_submission=None,
                                  url="http://example.invalid/v1/raw",timeout=1,case="short",context_class="short",reference=None)
    def response(self):
        r=grw1.Response()
        for line in (b"c 0 2\n",b"p 2 1.000\n",b"t 17 23\n",b"d length 2 0.100\n"): r.ingest(line)
        r.metadata={"artifacts":identity()["artifacts"],"kv_codec":"tq4", "input_fixtures":{
            "rope":{"sha256":"7"*64,"file":"fixture/rope.f32","bytes":8192*64*4,"positions":8192,"dimensions":64},
            "tuning":{"sha256":"8"*64,"file":"fixture/tuning.json","bytes":512}}}
        return r
    def test_infrastructure_error_preserves_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp))
            def fail(*a,**kw):
                self.assertIsNone(json.loads((args.out/"run.json").read_text())["exit_code"])
                raise http.client.RemoteDisconnected("fixture disconnect")
            with patch.object(run,"exchange",side_effect=fail): self.assertEqual(run.run(args),20)
            record=json.loads((args.out/"run.json").read_text()); results.validate_run(record)
            self.assertEqual(record["exit_code"],20); self.assertFalse(record["passed_gate"])
    def test_unsupported_record(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp))
            with patch.object(run,"exchange",side_effect=grw1.Unsupported("fixture")): self.assertEqual(run.run(args),30)
            self.assertEqual(json.loads((args.out/"run.json").read_text())["gate_verdict"],"unsupported")
    def test_profile_disconnect_keeps_partial_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));args.mode="profile"
            row={"kernel":"copy_f32","layer":-1,"position":0,"position_count":0,"phase":"state-copy",
                 "submission":1,"dispatch":0,"groups":[1,1,1],"local":[256,1,1],
                 "start_ticks":100,"end_ticks":120,"tick_hz":100000000,"calibrated":False}
            def fail(*a,**kw):
                response=grw1.Response(dispatch_sink=kw["dispatch_sink"])
                response.ingest(("x "+json.dumps(row)+"\n").encode())
                raise http.client.RemoteDisconnected("fixture after first dispatch")
            with patch.object(run,"exchange",side_effect=fail):self.assertEqual(run.run(args),20)
            import csv
            with (args.out/"dispatch.short.csv").open() as f:records=list(csv.DictReader(f))
            self.assertEqual(len(records),1);self.assertEqual(records[0]["kernel"],"copy_f32")
            self.assertEqual(json.loads((args.out/"run.json").read_text())["exit_code"],20)
    def test_governor_exit_code(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp))
            with patch.object(run,"exchange",side_effect=grw1.GovernorStopped("governor lease expired")): self.assertEqual(run.run(args),40)
            self.assertEqual(json.loads((args.out/"run.json").read_text())["gate_verdict"],"governor-stop")
    def test_measurement_records_missing_telemetry(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp))
            with patch.object(run,"exchange",return_value=self.response()): self.assertEqual(run.run(args),0)
            record=json.loads((args.out/"run.json").read_text()); results.validate_run(record)
            self.assertFalse(record["passed_gate"])
            self.assertEqual((args.out/"parity/tokens.short.u32").read_bytes(),struct.pack("<2I",17,23))
            bench=json.loads((args.out/"bench.jsonl").read_text()); self.assertIn("sclk_before_mhz",bench["unavailable"])
            self.assertIsNone(record["settings"]["tokens_per_submission"])
    def test_submission_cap_is_observed_not_relabelled(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));response=self.response();response.metadata["tokens_per_submission"]=40
            with patch.object(run,"exchange",return_value=response):self.assertEqual(run.run(args),0)
            self.assertEqual(json.loads((args.out/"run.json").read_text())["settings"]["tokens_per_submission"],40)
        for observed,expected_code in ((None,30),(40,20),(3,0)):
            with tempfile.TemporaryDirectory() as temp:
                args=self.setup_case(Path(temp));args.tokens_per_submission=3;response=self.response()
                if observed is not None:response.metadata["tokens_per_submission"]=observed
                with patch.object(run,"exchange",return_value=response):self.assertEqual(run.run(args),expected_code)
    def test_mtp_requires_weights_and_index_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));args.mtp=True
            with self.assertRaises(grw1.ProtocolError):run.run(args)
    def test_loaded_kv_codec_is_observed_and_checked(self):
        for observed,expected_code in ((None,30),("k-f16_v-i8",20),("tq4",0)):
            with tempfile.TemporaryDirectory() as temp:
                args=self.setup_case(Path(temp));response=self.response();response.metadata["kv_codec"]=observed
                with patch.object(run,"exchange",return_value=response):self.assertEqual(run.run(args),expected_code)
                record=json.loads((args.out/"run.json").read_text())
                self.assertEqual(record["settings"]["kv_codec"],"tq4" if expected_code==0 else None)
    def test_exact_input_fixture_receipts_are_required(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));response=self.response();response.metadata.pop("input_fixtures")
            with patch.object(run,"exchange",return_value=response):self.assertEqual(run.run(args),30)
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));response=self.response();response.metadata["input_fixtures"]["rope"]["positions"]=16384
            with patch.object(run,"exchange",return_value=response):self.assertEqual(run.run(args),20)
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp));value=identity();value["artifacts"]["tuning_sha256"]="9"*64;args.identity.write_text(json.dumps(value))
            with patch.object(run,"exchange",return_value=self.response()):self.assertEqual(run.run(args),20)
    def test_mismatched_peer_hash_is_infrastructure_error(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp)); response=self.response(); response.metadata["artifacts"]["weights_sha256"]="f"*64
            with patch.object(run,"exchange",return_value=response): self.assertEqual(run.run(args),20)
    def test_divergence_is_valid_measurement(self):
        with tempfile.TemporaryDirectory() as temp:
            args=self.setup_case(Path(temp)); args.reference=Path(temp)/"ref.u32"; args.reference.write_bytes(struct.pack("<2I",17,24))
            with patch.object(run,"exchange",return_value=self.response()): self.assertEqual(run.run(args),10)
            self.assertEqual(json.loads((args.out/"parity/parity.json").read_text())["first_divergence"],1)
    def test_mock_cannot_pass_console_gate(self):
        record={"schema_version":1,"platform":"mock","probe":"identity","exit_code":0,"gate_verdict":"dry_run",
                "provenance":"mock","passed_gate":False,"dry_run":True,
                "unit":dict.fromkeys(results.UNIT_FIELDS),"artifacts":dict.fromkeys(results.ARTIFACT_FIELDS),
                "settings":dict.fromkeys(results.SETTING_FIELDS)}
        results.validate_run(record)
        record["passed_gate"]=True
        with self.assertRaises(results.ResultError): results.validate_run(record)
    def test_private_identifiers_rejected(self):
        record={"schema_version":1,"platform":"linux","probe":"identity","exit_code":30,"gate_verdict":"unsupported",
                "unit":dict.fromkeys(results.UNIT_FIELDS),"artifacts":dict.fromkeys(results.ARTIFACT_FIELDS),
                "settings":dict.fromkeys(results.SETTING_FIELDS),"serial_number":"fixture"}
        with self.assertRaises(results.ResultError): results.validate_run(record)
    def test_passed_gate_requires_nonblank_strings_and_positive_cu(self):
        record={"schema_version":1,"platform":"linux","probe":"selftest","exit_code":0,
                "gate_verdict":"probe_pass","provenance":"console","passed_gate":True,
                "unit":{key:"observed" for key in results.UNIT_FIELDS},
                "artifacts":dict.fromkeys(results.ARTIFACT_FIELDS),"settings":dict.fromkeys(results.SETTING_FIELDS)}
        record["unit"].update(boot_config="V",active_cu_number=18)
        results.validate_run(record)
        for key in results.UNIT_FIELDS:
            original=record["unit"][key]
            for value in ((0,-1,True,"18",None) if key=="active_cu_number" else (""," \t",None,17)):
                record["unit"][key]=value
                with self.subTest(key=key,value=value),self.assertRaises(results.ResultError):results.validate_run(record)
            record["unit"][key]=original

if __name__=="__main__": unittest.main()
