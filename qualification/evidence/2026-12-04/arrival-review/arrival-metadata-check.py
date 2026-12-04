#!/usr/bin/env python3
"""Read-only prepared boot-set record verification on Strix."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest_path = root/'original-2013-prepared-image.json'
receipt = json.loads(manifest_path.read_text())
unit = json.loads((root/'original-2013-unit.json').read_text())
assert receipt['target'] == 'original-2013-ps4-aeolia'
assert receipt['physical_usb_written'] is False
assert receipt['physical_ps4_booted'] is False
assert receipt['kernel_hardware_qualified'] is False
assert unit['network_private']['saved_wifi_offline_inventory_path_verified'] is False
boot = receipt['boot_set']
directory = Path(boot['path'])
results = []
for name, record in boot['files'].items():
    raw = (directory/name).read_bytes()
    assert len(raw) == record['bytes'], name
    assert hashlib.sha256(raw).hexdigest() == record['sha256'], name
    results.append({'file': name, 'bytes': len(raw), 'sha256_matches': True})
assert (directory/'bootargs.txt').read_text().splitlines() == [boot['bootargs_first_line']]
assert (directory/'vram.txt').read_text().strip() == str(boot['vram_txt_mib'])
assert (Path(boot['matching_kernel_and_modules'])/'kernel-release').read_text().strip() == boot['kernel_release']
result = {'schema_version': 1, 'status': 'pass', 'scope': 'read-only-prepared-boot-metadata',
          'physical_usb_written': False, 'ps4_hardware_qualified': False,
          'metadata_sha256': hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
          'protocol_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'checked_files': results, 'first_line_and_vram_match': True,
          'module_release_matches': True}
(root/'arrival-metadata-check.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status': 'pass', 'files': len(results), 'ps4_hardware_qualified': False}))
