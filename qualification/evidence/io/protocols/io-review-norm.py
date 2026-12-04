#!/usr/bin/env python3
"""Direct prepared F32 norm byte consumption compared with original GGUF."""
import hashlib
import json
from pathlib import Path
import struct

root = Path('/tmp/bonaire-models-dec04')
prepared = Path('/tmp/bonaire-prepared-dec04-v4/ternary-bonsai-2-9b-ptq')
source = Path('/tmp/bonaire-models/Ternary-Bonsai-2-9B-PTQ1_0.gguf')
inventory = json.loads((root/'packages/inventories/bonsai-9b-ptq.json').read_text())
index = json.loads((prepared/'weights.index.json').read_text())
original_record = next(t for t in inventory['tensors'] if t['name'] == 'output_norm.weight')
packed_record = next(t for t in index['tensors'] if t['name'] == 'output_norm.weight')
assert packed_record['codec'] == 'F32' and packed_record['layout'] == 'source-ggml-blocks'
assert packed_record['import_action'] == 'identity' and packed_record['row_permutation'] is None
assert packed_record['dims'] == [4096] and packed_record['bytes'] == 16384
with source.open('rb') as f:
    f.seek(original_record['absolute_offset'])
    original = f.read(original_record['bytes'])
with (prepared/'weights.bin').open('rb') as f:
    f.seek(packed_record['offset'])
    candidate = f.read(packed_record['bytes'])
assert original == candidate and len(candidate) == 16384
values = struct.unpack('<4096f', candidate)
result = {'schema_version': 1, 'status': 'pass', 'location': 'lab-cpu-actual-weights',
          'tensor': 'output_norm.weight', 'dimensions': [4096], 'bytes': len(candidate),
          'float32_bit_mismatches': 0, 'original_and_prepared_sha256': hashlib.sha256(candidate).hexdigest(),
          'values_min': min(values), 'values_max': max(values),
          'prepared_layout': packed_record['layout'], 'row_permutation': None,
          'source': inventory['source'],
          'source_whole_file_hash_not_repeated_in_this_small_check': True,
          'review_protocol_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'contains_gpu_execution': False, 'ps4_qualified': False}
(Path('/tmp/bonaire-io-review-dec04')/'independent-norm.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status':'pass','float32_bit_mismatches':0,'bytes':len(candidate)}))
