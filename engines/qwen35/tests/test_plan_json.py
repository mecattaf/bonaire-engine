#!/usr/bin/env python3
"""Parse the actual C formatter for both scalar and MTP 16K plans, without DRM."""
import json
import subprocess
import sys


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate plan field: {key}")
        result[key] = value
    return result


raw = subprocess.check_output([sys.argv[1], "--emit-plans"], text=True)
plans = [json.loads(line, object_pairs_hook=unique) for line in raw.splitlines()]
assert len(plans) == 2
for i, plan in enumerate(plans):
    assert plan["context_cap"] == 16384
    assert plan["provisional"] is True
    assert plan["mtp_enabled"] is bool(i)
    assert plan["resident_weights_bytes"] == 4068630528
    assert plan["whole_model_on_one_console"] is True
    assert plan["cpu_gpu_addresses_separate"] is True
    assert plan["weight_vram_prefix_bytes"] == 896 * 1024 * 1024
    assert plan["mtp_weight_bytes"] == (212420608 if i else 0)
    assert plan["mtp_cache_bytes"] == (17301504 if i else 0)
    assert plan["mtp_index_sha256"] == ("b1cba005b3ddb585c4044efdc11a2614010407bd9f59c67814db5562e6ae5e44" if i else "")
    assert plan["gtt_package_bytes"] == (3598483456 if i else 3352264704)
print("Actual C scalar/MTP plan JSON parses; hashes, 64-bit counts, booleans and 16K policy match.")
