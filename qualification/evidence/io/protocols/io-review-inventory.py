#!/usr/bin/env python3
"""Actual archived-header wrong-basis refusal; CPU only."""
import copy
import hashlib
import json
from pathlib import Path
import sys

root = Path('/tmp/bonaire-models-dec04')
sys.path.insert(0, str(root))
from references.verify_io_paths import bind_inventory

inventory_path = root/'packages/inventories/bonsai-9b-ptq.json'
header_path = Path('/tmp/bonaire-prepared-dec04-v4/ternary-bonsai-2-9b-ptq/source.header.bin')
inv = json.loads(inventory_path.read_text())
header = header_path.read_bytes()
bind_inventory(inv, header)
wrong = copy.deepcopy(inv)
wrong['metadata']['prism.hadamard.sign_values'][0] *= -1
try:
    bind_inventory(wrong, header)
except ValueError as exc:
    assert 'verified archived source header' in str(exc)
else:
    raise AssertionError('mutated actual 9B basis inventory was accepted')
result = {'schema_version': 1, 'status': 'pass', 'location': 'lab-cpu-actual-header',
          'actual_inventory_accepted': True, 'mutated_one_sign_rejected': True,
          'source_model_identity_unchanged': True,
          'contains_gpu_execution': False, 'ps4_qualified': False,
          'source_hashes': {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in [inventory_path, header_path,
                                      root/'references/verify_io_paths.py', Path(__file__)]}}
output = Path('/tmp/bonaire-io-review-dec04/independent-inventory.json')
output.write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status': 'pass', 'mutated_one_sign_rejected': True}))
