# SPDX-License-Identifier: GPL-3.0-only
"""Review a saved pups-gpu trial against pinned coding or review inputs, offline.

Example: python3 -IB gpu.py /path/to/one --prompt 1 --outputs 1
Pass the expected prefix length and output count independently of the trial.
Write-only plans are checked automatically. Use --write128 to require one.
The review checks receipts, not live device admission, identity or thermal coverage.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import check
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check

require = check.require
fields = check.fields
MIB = 1 << 20
PINS = {
    'review.json': 'ed661a5889f91d5738490f23818c912078364b95741533d6e19ab38d059f2b47',
    'review.jsonl': 'a0b98638a0e29bdc5740fd5a92b1beb58477b2e9543cfb3bcc22a5ec6dd0203c',
    'forward/review.jsonl': '488dce8136e5928470e2efb065d99780c015b27ae76bceb5f9993010b92410ca',
    'review-reference.json': 'cc614519d23e2e900e061f60edf49e48385172a00be7ce7f2d5e93fbe2f22833',
    'coding.json': '6c569861b4cd12213ef9fff360efad5073481d20f63dcef44824e17e027bcd52',
    'coding.jsonl': '42c836f2863e176516f76e9aecf94d9884afc49afebe1e394129202b7d52328a',
    'forward/coding.jsonl': '5a29f7dee833a535fd8d7e310f1c48fa0134f53ccd83862bda4ddf7ea731b136',
    'native/final-local.jsonl': 'ade0321b1b9582a19e8429b50a7802517eb615b5d4c279e97cfff36a58ae1228',
}


def reference(prompt):
    def pinned(name):
        base = (check.BASE / 'evidence/2026-12-22/loyal' if name == 'review-reference.json'
                else check.NATIVE.parent)
        data = check.read(base / name, 1256574 if name == 'forward/review.jsonl' else 1 << 20)
        require(hashlib.sha256(data).hexdigest() == PINS[name], 'changed reference ' + name)
        return data

    task = 'review' if prompt == 164 else 'coding'
    tokens = json.loads(pinned(task + '.json'))[:prompt]
    routes = json.loads(pinned(task + '.jsonl').splitlines()[0])
    first = json.loads(pinned('forward/' + task + '.jsonl').splitlines()[prompt-1])['loyal']
    expected = [(first['ids'], first['logits'])]
    if prompt == 54:
        # Continuation references only apply to the complete coding prompt.
        for line in pinned('native/final-local.jsonl').splitlines()[2:]:
            row = json.loads(line)
            require(row['positions'] == 54 + len(expected), 'reference positions')
            expected.append((row['top5'], row['logits']))
    if prompt == 164:
        predictions = json.loads(pinned('review-reference.json'))['predictions']
        require(len(predictions) == 8 and predictions[0]['top5'] == first['ids'],
                'review reference disagreement')
        for row in predictions[1:]:
            require(row['positions'] == 164 + len(expected), 'review reference positions')
            expected.append((row['top5'], row['logits']))
    return tokens, routes, expected


def first_routes(path, expected):
    routes, notices = [], 0
    for line in check.read(path).decode('ascii').splitlines():
        if re.fullmatch(r'/nix/store/[a-z0-9_-]+(?:\.[a-z0-9-]+)*/share/libdrm/amdgpu\.ids: '
                        r'No such file or directory', line):
            notices += 1
            continue
        require(re.fullmatch(r'route [0-9]+(?: [0-9]+){8}', line), 'unexpected GPU stderr')
        layer, *ids = map(int, line.split()[1:])
        require(layer == len(routes) and len(set(ids)) == 8 and max(ids) < 256,
                'invalid or unordered routing receipt')
        routes.append(ids)
    require(len(routes) == len(expected) == 40, 'missing or excess routes')
    return dict(set_changes=[i for i, (a, b) in enumerate(zip(routes, expected)) if set(a) != set(b)],
                order_changes=[i for i, (a, b) in enumerate(zip(routes, expected)) if a != b],
                ordered_matches=sum(x == y for a, b in zip(routes, expected) for x, y in zip(a, b)),
                libdrm_name_warnings=notices)


def clock(row):
    fields(row, dict(stage='clock', samples_completed=4, status=0, eop_100mhz_calibrated=True),
           nested='samples interval_hz')
    samples, hz = row['samples'], row['interval_hz']
    require(isinstance(samples, list) and len(samples) == 4 and
            isinstance(hz, list) and len(hz) == 3, 'clock sample count')
    for s in samples:
        fields(s, {}, 'eop_ticks monotonic_ns')
        require(min(s.values()) > 0, 'missing timestamp')
    for a, b, frequency in zip(samples, samples[1:], hz):
        ticks = b['eop_ticks'] - a['eop_ticks']
        ns = b['monotonic_ns'] - a['monotonic_ns']
        require(ns > 0 and ticks > 0 and type(frequency) in (int, float)
                and 97e6 <= frequency <= 103e6 and abs(ticks * 1e9 / ns - frequency) < 1e-5,
                'inconsistent EOP calibration')


def setup(rows, positions):
    require(len(rows) > 8, 'incomplete GPU receipt')
    slots = rows[0].get('gpu_slots')
    require(type(slots) is int and slots in ((320,) if positions == 1 else (1536, 1958)),
            'unexpected GPU pool')
    timed = 'retention' in rows[6]
    host = rows[0].get('host_slots')
    require(type(host) is int, 'host slots must be integral')
    require(host == 0 if positions == 1 else
            (host == 2048 or (timed and slots == 1958 and host in (2304, 2560))),
            'invalid host budget')
    gtt = {320: 2127167488, 1536: 3161604096, 1958: 3520598016}[slots]
    # write128 reserves eight extra staging slots and their metadata. The
    # reservation affects both the original ledger and the post-upload pool.
    write_only = 'write_only' in rows[0]
    extra = 8*MIB if write_only else 0
    plan = dict(stage='plan', gpu_slots=slots, host_slots=host, gtt=gtt, vram=896*MIB,
                host=256*MIB + extra + host*850688, dispatch=False)
    if write_only:
        require(slots == 1958 and rows[6].get('retention') == 128, 'invalid write128 policy')
        plan['write_only'] = True
    fields(rows[0], plan)
    clock(rows[1])
    for name, row in zip(('gtt', 'vram'), rows[2:4]):
        fields(row, dict(stage=name, target_bytes=256*MIB, allocated_bytes=256*MIB,
                         checked_bos=1, total_bos=1, os_reserve_bytes=400*MIB,
                         context_budget_bytes=32*MIB, checksum_algorithm='mix-sum32-xor32-v1',
                         background_load_qualified=False, ttm_swapout_observation=None, status=0),
               'minimum_mem_available_bytes max_ns')
        require(0 < row['max_ns'] < 160000000 and row['minimum_mem_available_bytes'] >= 128*MIB,
                'invalid ' + name + ' calibration')
    fields(rows[4], dict(stage='upload'))
    fields(rows[5], dict(stage='uploaded', verified_pieces=11, verified_bytes=2382045184), 'elapsed_ns')
    fields(rows[-1], dict(stage='ready'), 'elapsed_ns')
    require(0 < rows[5]['elapsed_ns'] < rows[-1]['elapsed_ns'], 'invalid setup interval')
    if rows[6].get('stage') == 'cache' or positions > 1:
        cache = rows[6]
        fixed = dict(stage='cache')
        if 'quarters' in cache:
            require(timed and type(cache['quarters']) is bool and
                    (not cache['quarters'] or positions > 1), 'invalid quarter mode')
            fixed['quarters'] = cache['quarters']
        fields(cache, fixed, 'active_host_slots available_bytes' +
               (' retention' if timed else ''))
        if timed:
            require(cache['retention'] in ((64, 96, 128) if cache['active_host_slots'] >= 320 else (0,)),
                    'invalid expert policy')
        room = (cache['available_bytes'] - (432 + 256 + 8)*MIB - extra) // 850688
        require(cache['active_host_slots'] == min(room, host), 'incorrect post-upload pool')
        probes = rows[7:-2]
    else:
        probes = rows[6:-2]
    sleep_ns = profile(probes, rows[-2], positions)
    if sleep_ns:
        elapsed = rows[-1]['elapsed_ns'] - rows[5]['elapsed_ns']
        require(sleep_ns + sum(p['max_wall_ns'] for p in probes) <= elapsed,
                'probe time exceeds calibration interval')
    return sleep_ns


def probes(pos, paired=False):
    # Unique packed launches. Position-independent kernels share a measurement.
    names = Counter({('prepare_qkv', 18): 10, ('index_score', 16*(pos+1)): 10,
                     ('attn_part', 16*(pos//64+1)): 10, ('attn_merge', 16): 1,
                     ('conv', 32): 30*(pos < 3) + (pos < 9)})
    if pos == 0:
        names.update({('u8_mv', 256): 81, ('u8_mv', 512): 100, ('u8_mv', 640): 10,
                      ('u8_mv', 2048): 81, ('u8_mv', 4096): 30, ('u8_mv', 8192): 122,
                      ('u8_mv', 248320): 1, ('bf16_mv', 4): 80, ('bf16_mv', 32): 60,
                      ('bf16_mv', 256): 40, ('bf16_mv', 1): 40, ('hc_norm', 4): 84,
                      ('delta_params', 32): 30, ('delta_step', 4096): 30, ('delta_out', 32): 30})
        names.update([('embed', 2), ('hc_silu', 1), ('hc_blend', 8), ('residual', 32),
                      ('mlp_add', 8), ('gate_up', 8192), ('down', 16384), ('fwht', 4),
                      ('silu_fwht', 8), ('mix', 8), ('shared_mul', 2), ('router', 1),
                      ('ple_row', 16), ('ple_gate', 4), ('ple_add', 32)])
        if paired:
            # One kernel writes both halves. PLE takes one key and one value,
            # shared gate/up replace 80 of the 100 width-2048, 512-row calls.
            names['u8_mv', 512] -= 80
            names['u8_mv', 1024] = 40
            names['u8_mv', 8192] -= 1
            names['u8_mv', 2048] -= 1
            names['u8_mv', 10240] = 1
            del names['bf16_mv', 32]
            names['bf16_mv', 64] = 30
    return +names


def profile(rows, summary, positions):
    fixed = dict(positions=positions, measured_dispatches=len(rows), queue_ns=5000000)
    paired = 'paired_projections' in summary
    if paired:
        fixed['paired_projections'] = 71
    fields(summary, fixed, nested='cost_sha256')
    pairs = Counter()
    require(re.fullmatch('[a-f0-9]{64}', summary['cost_sha256']), 'bad profile digest')
    seen = set()
    counts = [Counter() for _ in range(positions)]
    sleep_ns = 0
    for row in rows:
        counters = 'position groups max_wall_ns max_gpu_ticks bound_ns'
        if 'governor_sleep_ns' in row:
            counters += ' governor_sleep_ns'
        fields(row, dict(samples=2), counters, nested='layer kernel key')
        if 'governor_sleep_ns' in row:
            # Two samples, three pre-submit guards per sample, at most
            # 900 complete 100 ms sleeps in each. The recorded wall time
            # already excludes just the requested duration of these sleeps.
            slept = row['governor_sleep_ns']
            unit = 100_000_000
            require(unit <= slept <= 6*900*unit and slept % unit == 0,
                    'invalid calibration governor sleep')
            sleep_ns += slept
        key = row['key']
        require(re.fullmatch('[a-f0-9]{64}', key) and key not in seen, 'invalid or repeated key')
        seen.add(key)
        pos, layer = row['position'], row['layer']
        require(pos < positions and type(layer) is int and -1 <= layer <= 40 and
                0 < row['groups'] <= 248320 and row['kernel'].startswith('loyal_'),
                'bad probe geometry')
        kind = (row['kernel'][6:], row['groups'])
        counts[pos][kind] += 1
        if paired and kind in (('u8_mv', 1024), ('u8_mv', 10240), ('bf16_mv', 64)):
            pairs[kind, layer] += 1
        ns, ticks = row['max_wall_ns'], row['max_gpu_ticks']
        require(ns and ticks and row['bound_ns'] == 3 * max(ns, 10 * ticks) <= 495000000,
                'bad probe bound')
    for pos, counts_at_pos in enumerate(counts):
        require(counts_at_pos == probes(pos, paired), 'missing or unexpected kernels at ' + str(pos))
    if paired:
        wanted = Counter((('u8_mv', 1024), layer) for layer in range(40))
        wanted.update((('bf16_mv', 64), layer) for layer in range(40) if layer % 4 != 3)
        wanted[('u8_mv', 10240), 1] = 1
        require(pairs == wanted, 'incorrect paired projection layers')
    return sleep_ns


SERVICE = ('bank_batches', 'singles', 'doubles', 'quarter_jobs',
           'read_worker_ns', 'verify_worker_ns', 'memo_hits')
PHASES = ('plan_ns', 'input_ns', 'route_ns', 'finish_ns', 'sample_ns')
DETAIL = (*PHASES, 'lease_ns', 'lease_reads')
PREFETCH = ('prefetch_ns', 'prefetch_wait_ns')
TRAFFIC = ('hits_gpu', 'hits_host', 'gpu_reads', 'gpu_writes')


def measurements(row):
    names = []
    if any(key in row for key in TRAFFIC):
        names.extend(TRAFFIC)
    if 'bank_ns' in row:
        names.append('bank_ns')
    return names


def predictions(rows, inputs, expected, before=None, retention=None, quarters=None, paired=False):
    # Storage and transfer counters live for the entire session. EOP readings,
    # wall time and submission counts are per position, including on replay.
    baseline = before or {}
    expert = baseline.get('expert_bytes', 0)
    pages = baseline.get('page_bytes', 0)
    extra = measurements(rows[0] if before is None else before)
    if quarters is not None:
        extra.extend(SERVICE)
    previous = baseline
    eop = 'gpu_ticks' in rows[0] or len(rows) > 1 or before is not None
    counters = ['expert_bytes', 'page_bytes', 'step_ns', *extra]
    timing = {}
    if retention is not None:
        counters.append('hold_ns')
        require(('hits_gpu' in extra) == bool(retention) and 'bank_ns' in extra,
                'missing or unexpected transfer counters')
    if eop:
        counters.extend(('gpu_ticks', 'submissions'))
    schema = rows[0] if before is None else before
    detail = 'plan_ns' in schema
    if detail:
        require(eop and quarters is not None, 'incomplete phase timing')
        counters.extend(DETAIL)
    prefetch = any(k in schema for k in PREFETCH)
    if prefetch:
        require(detail, 'prefetch requires owner timing')
        counters.extend(PREFETCH)
    comparisons = []
    next_id = None
    for pos, row in enumerate(rows):
        token = inputs[pos] if pos < len(inputs) else next_id
        head = pos >= len(inputs)-1
        calls = (1416 if head else 1410) - (71 if paired else 0)
        fields(row, dict(position=pos, input=token, gpu_execution=True, console_qualified=False),
               ' '.join(counters),
               nested='top5 logits' if head else '')
        if retention is not None:
            require(row['hold_ns'] <= row['step_ns'], 'impossible governor wait')
        if eop:
            require(41 <= row['submissions'] <= calls and
                    row['submissions'] <= row['gpu_ticks'] <= 50000000*row['submissions'] and
                    row['gpu_ticks']*10 <= row['step_ns']*1.03, 'impossible EOP accounting')
        ex, pg = row['expert_bytes'], row['page_bytes']
        require(row['step_ns'] and 0 <= ex-expert <= 320*850688 and ex % 850688 == 0
                and 0 <= pg-pages <= 16*4096 and pg % 4096 == 0, 'invalid step counters')
        require(before is not None or pos or (ex == 320*850688 and pg == 16*4096),
                'incorrect cold reads')
        delta = {key: row[key]-previous.get(key, 0) for key in extra}
        require(all(count >= 0 for count in delta.values()), 'regressing lifetime counter')
        if 'hits_gpu' in delta:
            require(delta['hits_gpu'] + delta['hits_host'] + (ex-expert)//850688 == 320
                    and delta['gpu_writes'] + delta['hits_gpu'] == 320
                    and delta['gpu_reads'] <= delta['hits_host'], 'invalid expert transfers')
        if 'bank_ns' in delta:
            require(delta['bank_ns'] <= row['step_ns'], 'invalid bank time')
        if detail:
            require(sum(row[k] for k in PHASES) <= row['step_ns']
                    and row['route_ns'] >= delta['bank_ns']
                    and row['lease_reads'] >= 2*row['submissions']
                    and 0 < row['lease_ns'] <= row['step_ns']
                    and bool(row['sample_ns']) == head, 'impossible phase timing')
        if prefetch:
            # Service can start during the preceding prompt step. Only
            # the wait in host_begin is contained in this step's input.
            require(row['prefetch_wait_ns'] <= row['input_ns'], 'impossible prefetch wait')
        if quarters is not None:
            one, two = delta['singles'], delta['doubles']
            rest = delta['bank_batches'] - one - two
            slots = (ex-expert)//850688 - one - 2*two
            require(0 <= rest and 3*rest <= slots <= 4*rest and
                    delta['bank_batches'] <= 80 and
                    delta['quarter_jobs'] == (4*(one + 2*two) if quarters else 0),
                    'invalid reader work')
            require(delta['read_worker_ns'] + delta['verify_worker_ns'] <= 4*delta['bank_ns']
                    and delta['memo_hits'] <= 2*calls,
                    'impossible worker time or dispatch hits')
        previous = row
        expert, pages = ex, pg
        if not head:
            continue
        ids, scores = row['top5'], row['logits']
        require(isinstance(ids, list) and len(ids) == len(set(ids)) == 5
                and all(check.counter(i) and i < 248320 for i in ids)
                and isinstance(scores, list) and len(scores) == 5
                and all(type(v) in (float, int) and abs(v) <= 3.403e38 for v in scores)
                and scores == sorted(scores, reverse=True), 'bad top five')
        next_id = ids[0]
        if len(comparisons) < len(expected):
            ref_ids, ref_scores = expected[len(comparisons)]
            # Never compare scores belonging to different token IDs.
            by_id = dict(zip(ref_ids, ref_scores))
            deviations = [abs(v-by_id[i]) if i in by_id else None for i, v in zip(ids, scores)]
            comparisons.append(dict(position=pos, ids=ids, expected_ids=ref_ids,
                                    ordered_match=ids == ref_ids, abs_error=deviations))
    feedback = rows[len(inputs):]
    elapsed = sum(row['step_ns'] for row in feedback)
    if retention is not None:
        timing = dict(prompt_hold_ns=sum(r['hold_ns'] for r in rows[:len(inputs)]),
                      feedback_hold_ns=sum(r['hold_ns'] for r in feedback))
    if detail:
        timing['feedback_phases'] = {k: sum(r[k] for r in feedback) for k in DETAIL}
    if prefetch:
        timing['prompt_prefetch'] = {k: sum(r[k] for r in rows[:len(inputs)]) for k in PREFETCH}
        timing['feedback_prefetch'] = {k: sum(r[k] for r in feedback) for k in PREFETCH}
    totals = {key: rows[-1][key]-baseline.get(key, 0) for key in ('expert_bytes', 'page_bytes', *extra)}
    tail = {key: rows[-1][key]-rows[len(inputs)-1][key] for key in totals}
    return dict(predictions=comparisons, output_ids=[r['top5'][0] for r in rows[len(inputs)-1:]],
                max_abs_error=max((v for c in comparisons for v in c['abs_error'] if v is not None),
                                  default=None), **totals, **timing, feedback_counters=tail,
                prompt_first_ns=sum(r['step_ns'] for r in rows[:len(inputs)]),
                gpu_ticks=sum(r['gpu_ticks'] for r in rows) if eop else None,
                submissions=sum(r['submissions'] for r in rows) if eop else None,
                feedback_gpu_ticks=sum(r['gpu_ticks'] for r in feedback) if eop else None,
                feedback_ns=elapsed, feedback_tokens_per_second=len(feedback)*1e9/elapsed if elapsed else None)


def review(folder, prompt, outputs, repeat=False, *, write128=False):
    require((1 <= prompt <= 54 or prompt == 164) and 1 <= outputs <= 64, 'unsupported prompt or output size')
    check.status(folder, 'status')
    inputs, routes, expected = reference(prompt)
    first = first_routes(folder/'stderr', routes)
    positions = prompt + outputs - 1
    data = check.read(folder/'stdout', 8 << 20)
    require(data.endswith(b'\n') and data.count(b'\n') <= 10000, 'bad GPU receipt length')
    rows = []
    for line in data[:-1].split(b'\n'):
        require(0 < len(line) <= 4096, 'bad GPU stdout line')
        row = json.loads(line.decode('ascii'), object_pairs_hook=check.unique,
                         parse_constant=check.number, parse_float=check.number)
        require(isinstance(row, dict), 'non-object GPU record')
        rows.append(row)
    ready = [i for i, row in enumerate(rows) if row.get('stage') == 'ready']
    require(len(ready) == 1, 'missing or repeated ready')
    start = ready[0]+1
    sleep_ns = setup(rows[:start], positions)
    write_only = 'write_only' in rows[0]
    require(not write128 or write_only, 'missing write128 policy')
    cold = rows[start:start+positions]
    require(len(cold) == positions, 'incomplete first sequence')
    retention = rows[6].get('retention')
    quarters = rows[6].get('quarters')
    paired = 'paired_projections' in rows[start-2]
    answer = predictions(cold, inputs, expected, retention=retention, quarters=quarters, paired=paired)
    if sleep_ns:
        answer['calibration_sleep_ns'] = sleep_ns
    if write_only:
        # predictions() enforces monotonic lifetime transfer counters.
        require(answer['gpu_reads'] == 0, 'write128 cold readback')
        answer['write_only'] = True
    if paired:
        answer.update(paired_projections=71)
    if quarters is not None:
        answer.update(quarters=quarters)
    if retention is not None:
        answer.update(retention=retention, active_host_slots=rows[6]['active_host_slots'])
    replay = rows[start+positions:]
    require(replay or not repeat, 'missing warm replay')
    complete = len(answer['predictions']) == outputs
    matched = complete and not first['set_changes'] and all(
        r['ordered_match'] for r in answer['predictions'])
    if replay:
        require(len(replay) == positions+1, 'wrong warm sequence length')
        fields(replay[0], dict(stage='warm'), 'reset_ns')
        require(replay[0]['reset_ns'] > 0, 'invalid reset duration')
        warm = predictions(replay[1:], inputs, expected, cold[-1], retention, quarters, paired)
        if write_only:
            require(warm['gpu_reads'] == 0, 'write128 warm readback')
        pairs = list(zip(cold[len(inputs)-1:], replay[len(inputs):]))
        same = all(a['top5'] == b['top5'] for a, b in pairs)
        matched = matched and same
        drift = max(abs(x-y) for a, b in pairs for x, y in zip(a['logits'], b['logits'])) if same else None
        answer.update(warm=warm, reset_ns=replay[0]['reset_ns'],
                      replay_top5_match=same, replay_max_abs_error=drift)
    return dict(scope='offline GPU receipt only, numerical deviations require review',
                matched_ids_and_route_sets=matched, all_outputs_compared=complete,
                console_qualified=False, first_routes=first, positions=positions,
                upload_ns=rows[5]['elapsed_ns'], ready_ns=rows[start-1]['elapsed_ns'],
                measured_dispatches=rows[start-2]['measured_dispatches'], **answer)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--prompt', type=int, required=True, help='coding prefix length in tokens')
    parser.add_argument('--outputs', type=int, required=True)
    parser.add_argument('--repeat', action='store_true', help='require warm replay in the same trial')
    parser.add_argument('--write128', action='store_true', help='require the write-only cache policy')
    opt = parser.parse_args()
    try:
        result = review(opt.folder, opt.prompt, opt.outputs, opt.repeat, write128=opt.write128)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as err:
        print('GPU receipt rejected:', err, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['matched_ids_and_route_sets'] else 1


if __name__ == '__main__':
    sys.exit(main())
