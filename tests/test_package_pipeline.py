import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from packages.build_package import plan,ledger,tensor_action,export_tensor,within,assemble,MIB
from references.ptq_codec import unpack_numpy


class PackagePipelineTests(unittest.TestCase):
    def test_real_recipes_are_blocked_and_ledgers_explicit(self):
        for package,kv,state in [('ternary-bonsai-2-9b',512*MIB,int(50.25*MIB)),
                                 ('bonsai-2.5-27b',1024*MIB,int(149.625*MIB)),
                                 ('ornith-1.5-9b',512*MIB,int(50.25*MIB))]:
            p=plan(ROOT,f'packages/recipes/{package}.json',int(7789.2*MIB),400*MIB,1900544)
            self.assertEqual(p['status'],'blocked')
            self.assertIn('B1-R4: proof missing',p['blockers'])
            self.assertIn('convention import receipt missing',p['blockers'])
            self.assertEqual(p['ledger']['kv_bytes'],kv)
            self.assertEqual(p['ledger']['deltanet_state_bytes']+p['ledger']['conv_state_bytes'],state)
            self.assertTrue(p['ledger']['provisional'])
            self.assertTrue(p['ledger']['fits'])

    def test_capacity_failure_and_context_ceiling(self):
        r=json.loads((ROOT/'packages/recipes/bonsai-2.5-27b.json').read_text())
        d=json.loads((ROOT/r['descriptor']).read_text());i=json.loads((ROOT/r['inventory']).read_text())
        self.assertFalse(ledger(i,d,r,1024*MIB,400*MIB,1900544)['fits'])
        r['context_cap']=32768
        with self.assertRaises(ValueError):ledger(i,d,r,int(7789.2*MIB),400*MIB,1900544)

    def test_folded_output_not_permuted_twice(self):
        d=json.loads((ROOT/'engines/qwen35/descriptors/ternary-bonsai-2-9b.json').read_text())
        t={'name':'blk.0.ssm_out.weight','dims':[4096,4096]}
        self.assertEqual(tensor_action(t,d),dict(kind='already_grouped_folded_columns',permutation=None))
        d['conventions']['hadamard_gdn_v_grouped_metadata']=False
        with self.assertRaises(ValueError):tensor_action(t,d)

    def test_exact_ptq_export_with_independent_head_mapping(self):
        import numpy as np
        raw=np.arange(64*28,dtype=np.uint16).astype(np.uint8).reshape(64,28)
        source=io.BytesIO(bytes(17)+raw.tobytes());output=io.BytesIO()
        d={'linear_key_heads':16,'linear_value_heads':32,'linear_key_dim':2,
           'linear_value_dim':2,'hadamard_block':128,'conventions':{'hadamard_gdn_v_grouped_metadata':True}}
        t={'name':'blk.0.attn_gate.weight','dims':[128,64],'codec':'PTQ1_0','bytes':len(raw.tobytes()),'absolute_offset':17}
        record=export_tensor(source,t,d,output)
        # Pinned MLX runtime vperm expression, independent of package helper.
        expected=raw.reshape(2,16,2,28).transpose(1,0,2,3).reshape(64,28)
        restored=unpack_numpy(output.getvalue(),64,128)
        self.assertEqual(restored,expected.tobytes())
        self.assertEqual(record['bytes'],64*28)
        self.assertNotEqual(record['source_sha256'],record['imported_sha256'])
        inverse=np.argsort(np.arange(64).reshape(2,16,2).transpose(1,0,2).reshape(-1))
        self.assertEqual(np.frombuffer(restored,dtype=np.uint8).reshape(64,28)[inverse].tobytes(),raw.tobytes())

    def test_exact_f32_gate_row_import(self):
        import numpy as np
        a=np.arange(32*128,dtype=np.float32).reshape(32,128)
        d={'linear_key_heads':16,'linear_value_heads':32,'linear_key_dim':128,
           'linear_value_dim':128,'hadamard_block':4096,'conventions':{'hadamard_gdn_v_grouped_metadata':True}}
        t={'name':'blk.0.ssm_alpha.weight','dims':[128,32],'codec':'F32','bytes':a.nbytes,'absolute_offset':0}
        out=io.BytesIO();export_tensor(io.BytesIO(a.tobytes()),t,d,out)
        expected=a.reshape(2,16,128).transpose(1,0,2).reshape(32,128)
        self.assertEqual(out.getvalue(),expected.tobytes())

    def test_exact_interface_mismatch_is_rejected(self):
        from packages import build_package as bp
        original=bp.read_json
        def tampered(root,path):
            result=original(root,path)
            if path=='packages/recipes/ternary-bonsai-2-9b.json':
                result['operations']['linear']['interface']='linear.decode/ptq1_0/i8.garlic'
            return result
        with mock.patch.object(bp,'read_json',side_effect=tampered):
            with self.assertRaises(ValueError):plan(ROOT,'packages/recipes/ternary-bonsai-2-9b.json',int(7789.2*MIB),400*MIB,1900544)

    def test_paths_and_blocked_assembly_do_not_create_outputs(self):
        with self.assertRaises(ValueError):within(ROOT,'../outside')
        with tempfile.TemporaryDirectory(prefix='bonaire-package-') as td:
            td=Path(td);p=td/'plan.json';p.write_text(json.dumps({'status':'blocked'}))
            out=td/'package'
            with mock.patch('socket.gethostname',return_value='strix-coordinator'):
                with self.assertRaises(ValueError):assemble(ROOT,p,td/'missing',td/'missing',out)
            self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
