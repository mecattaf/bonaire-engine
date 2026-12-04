#!/usr/bin/env python3
"""One independent byte-preservation/NFC negative control; CPU only."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tokenizers import Tokenizer

root = Path(__file__).resolve().parent
lab = Path('/tmp/bonaire-tokenizer-dec04')
base_path = lab/'base-assets/Qwen3.5-2B/tokenizer.json'
assets = lab/'actual-assets-v3'
native = lab/'native-fixture'
text = 'e\u0301 é'
raw = base_path.read_bytes()
base = json.loads(raw)
assert base['normalizer'] == {'type':'NFC'}
without_nfc = copy.deepcopy(base)
without_nfc['normalizer'] = None
raw_backend = Tokenizer.from_str(raw.decode())
byte_backend = Tokenizer.from_str(json.dumps(without_nfc,ensure_ascii=False))
raw_ids = raw_backend.encode(text,add_special_tokens=False).ids
byte_ids = byte_backend.encode(text,add_special_tokens=False).ids
assert raw_ids != byte_ids
cases_path = root/'normalization-case.json'
cases_path.write_text(json.dumps({'token_cases':[{'name':'decomposed-accent','text':text,'parse_special':False}],
                                'chat_cases':[],'selected_ids':[]},ensure_ascii=False))
environment = {k:v for k,v in os.environ.items() if not k.startswith('LLAMA_ARG_')
               and k not in ('LD_PRELOAD','LD_AUDIT','HF_TOKEN')}
environment['LD_LIBRARY_PATH'] = '/tmp/bonaire-tokenizer-build-dec04/bin'
output = root/'normalization-native.json'
assert not output.exists()
done = subprocess.run([str(native),str(assets/'tokenizer.gguf'),str(cases_path),
                       str(assets/'chat_template.jinja'),str(output)],env=environment,
                      capture_output=True,timeout=120)
(root/'normalization-native.stderr.log').write_bytes(done.stderr)
assert done.returncode == 0
got = json.loads(output.read_text())
case = got['token_cases'][0]
assert got['vocab_only'] is True and got['context_created'] is False
assert got['cpu_backend_devices'] == ['CPU']
assert case['ids'] == byte_ids and case['ids'] != raw_ids
assert case['decoded_bytes_hex'] == text.encode().hex()
result = {'schema_version':1,'status':'pass','contains_gpu_execution':False,
          'contains_model_execution':False,'console_qualified':False,
          'fixture_utf8_hex':text.encode().hex(),'native_ids':case['ids'],
          'rust_without_nfc_ids':byte_ids,'unmodified_hf_nfc_ids':raw_ids,
          'native_preserves_input_bytes':True,'unmodified_hf_nfc_rejected':True,
          'scope':'One plain-text normalization seam; no special-token or broad encoder qualification',
          'source_hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in (Path(__file__),base_path,native,assets/'tokenizer.gguf',output)}}
(root/'normalization-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'status':'pass','native_ids':case['ids'],'hf_nfc_ids':raw_ids}))
