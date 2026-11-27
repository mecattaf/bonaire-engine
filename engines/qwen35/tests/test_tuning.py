import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("bq_tuning", ROOT / "engines/qwen35/tuning.py")
tuning = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tuning)
MANIFEST = json.loads((ROOT / "kernels/garlic-control/manifest.json").read_text())

class TuningTests(unittest.TestCase):
    def source(self):
        return {"schema_version":1,"swar_fixed":-1,"pf_rows":32,"yp_rows":12416,
                "swar":[{"rows":12416,"cols":4096,"fmt":6,"variants":[0,1,2,4]},
                        {"rows":24576,"cols":4096,"fmt":8,"variants":[0,1,3,4]}],"mm":[]}
    def convert(self,obj):
        raw=json.dumps(obj,separators=(",",":")).encode()
        return tuning.convert(raw,hashlib.sha256(raw).hexdigest(),MANIFEST)
    def test_roundtrip_fields_and_source_identity(self):
        obj=self.source();binary,receipt=self.convert(obj)
        magic,version,size,source,fixed,pf,partial,ns,nm=tuning.HEADER.unpack_from(binary)
        self.assertEqual((magic,version,size,fixed,pf,partial,ns,nm),(b"BTUN",1,len(binary),-1,32,12416,2,0))
        self.assertEqual(source.hex(),receipt["source_json_sha256"])
        self.assertEqual(tuning.SWAR.unpack_from(binary,tuning.HEADER.size),(12416,4096,6,0,1,2,4))
    def test_hash_mismatch_and_duplicate_keys(self):
        raw=b'{"schema_version":1,"schema_version":1}'
        with self.assertRaises(tuning.TuningError):tuning.convert(raw,hashlib.sha256(raw).hexdigest(),MANIFEST)
        raw=json.dumps(self.source()).encode()
        with self.assertRaises(tuning.TuningError):tuning.convert(raw,"0"*64,MANIFEST)
    def test_missing_provider_is_unsupported(self):
        obj=self.source();obj["swar"][1]["variants"][0]=2
        with self.assertRaises(tuning.UnsupportedTuning):self.convert(obj)
        obj=self.source();obj["swar_fixed"]=2
        with self.assertRaises(tuning.UnsupportedTuning):self.convert(obj)
    def test_duplicate_shape_and_boolean_rejected(self):
        obj=self.source();obj["swar"].append(obj["swar"][0].copy())
        with self.assertRaises(tuning.TuningError):self.convert(obj)
        obj=self.source();obj["pf_rows"]=True
        with self.assertRaises(tuning.TuningError):self.convert(obj)
    def test_mm_choices_preserved_with_geometry_validation(self):
        obj=self.source();obj["mm"]=[{"rows":4096,"cols":4096,"fmt":3,"rows_per_group":[16,8],"kernels":["mm_q4i_rows","mm_q4i_r8"]}]
        binary,receipt=self.convert(obj)
        values=tuning.MM.unpack_from(binary,tuning.HEADER.size+2*tuning.SWAR.size)
        self.assertEqual(values[:5],(4096,4096,3,16,8));self.assertEqual(receipt["mm_entries"],1)
        obj["mm"][0]["rows_per_group"][1]=16
        with self.assertRaises(tuning.TuningError):self.convert(obj)

if __name__=="__main__":unittest.main()
