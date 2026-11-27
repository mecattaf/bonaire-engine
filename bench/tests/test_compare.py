import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from bench.compare import compare,ComparisonError
from bench.results import UNIT_FIELDS,ARTIFACT_FIELDS,SETTING_FIELDS

class ComparisonTests(unittest.TestCase):
    def fixture(self,path,shift=0):
        path.mkdir();(path/"parity").mkdir()
        record={"schema_version":1,"platform":"mock","stage":"STAGE-0","exit_code":0,"gate_verdict":"dry_run",
                "provenance":"mock","passed_gate":False,"unit":dict.fromkeys(UNIT_FIELDS),
                "artifacts":dict.fromkeys(ARTIFACT_FIELDS),"settings":dict.fromkeys(SETTING_FIELDS)}
        record["artifacts"].update({key:"a"*64 for key in ("kernels_sha256","text_sha256","model_idx_sha256","weights_sha256","prompt_sha256")})
        (path/"run.json").write_text(json.dumps(record))
        (path/"parity/tokens.short.u32").write_bytes(struct.pack("<2I",17,23))
        lines=[]
        for pos in (1,2):
            raw=struct.pack("<64f",*(i+shift for i in range(64)))
            lines.append({"position":pos,"sha256":hashlib.sha256(raw).hexdigest(),"top64":[[i,i+shift] for i in range(63,-1,-1)]})
            (path/"parity"/("logits.short.%d.f32"%pos)).write_bytes(raw)
        (path/"parity/digests.short.jsonl").write_text("\n".join(json.dumps(row) for row in lines)+"\n")
    def test_exact_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b")
            result,code=compare(root/"a",root/"b","short")
            self.assertEqual(code,0);self.assertEqual(result["max_abs_diff"],0);self.assertFalse(result["passed_gate"])
    def test_constant_shift_has_zero_kl_but_fails_bit_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b",1)
            result,code=compare(root/"a",root/"b","short")
            self.assertEqual(code,10);self.assertEqual(result["first_logit_divergence_position"],1)
            self.assertEqual(result["token_agreement"],1);self.assertEqual(result["top1_agreement"],1)
            self.assertEqual(result["max_abs_diff"],1);self.assertAlmostEqual(result["kl"],0)
    def test_missing_full_rows_remain_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b",1)
            (root/"b/parity/logits.short.1.f32").unlink()
            result,code=compare(root/"a",root/"b","short")
            self.assertEqual(code,10);self.assertIsNone(result["kl"]);self.assertEqual(result["needs_full_rows"],[1])
    def test_unmatched_identity_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b")
            record=json.loads((root/"b/run.json").read_text());record["artifacts"]["weights_sha256"]="b"*64
            (root/"b/run.json").write_text(json.dumps(record))
            with self.assertRaises(ComparisonError):compare(root/"a",root/"b","short")
    def test_nonmock_cannot_match_missing_unit_facts(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b")
            for path in (root/"a/run.json",root/"b/run.json"):
                record=json.loads(path.read_text());record["provenance"]="console";path.write_text(json.dumps(record))
            with self.assertRaises(ComparisonError):compare(root/"a",root/"b","short")
    def test_stop_policy_and_mtp_identity_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b")
            path=root/"a/run.json";record=json.loads(path.read_text());record["settings"]["stop_tokens"]=False;path.write_text(json.dumps(record))
            with self.assertRaises(ComparisonError):compare(root/"a",root/"b","short")
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);self.fixture(root/"a");self.fixture(root/"b")
            for path in (root/"a/run.json",root/"b/run.json"):
                record=json.loads(path.read_text());record["settings"]["mtp"]=True;path.write_text(json.dumps(record))
            with self.assertRaises(ComparisonError):compare(root/"a",root/"b","short")

if __name__=="__main__":unittest.main()
