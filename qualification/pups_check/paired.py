#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
r"""Check a saved paired GPU trial offline. Python 3.10+.

With BONAIRE_LOYAL_PAIR and BUILD_TESTING enabled, generate the ordered
calibration reference once from the corresponding mock test in the build
tree. Use loyal_pair_duo_profile_test for --build checkpoint.

    loyal_tentative_duo_profile_test kernels --trace 171 > tentative.csv
    python3 -IB qualification/pups_check/paired.py TRIAL --trace tentative.csv \
        --build tentative --mode batch --prompt 54 --outputs 8

TRIAL contains status, stdout and stderr. The prompt length selects pinned
coding prefixes or the 164-token review reference in gpu.py. Supply the
native 64-output coding control with --coding64 for outputs 21 through 64.
The control is JSONL, one object per position with positions, top5 and
logits. A single leading metadata object and additional fields are ignored.

Prefix trials save the state before the last prompt token and replay that
token and all feedback. Restore time is reported separately from step time.
Both passes must emit identical ordered top-five IDs and printed logits.

Exit 0 requires all ordered IDs and first-token routes to match. Exit 1
signals a mismatch. Exit 2 rejects malformed or unsupported evidence.
Review score deviations separately. The mock trace pins launch geometry.
Device-dependent packed keys are checked for format and uniqueness, the
cost digest for format only. Device admission and thermal coverage are
outside this review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

if __package__:
    from . import gpu
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gpu

check = gpu.check
require, fields = check.require, check.fields
MIB = 1 << 20
SLOT = 850688
NONE = (1 << 32) - 1
TRACES = {
    'checkpoint': 'ac455513f0e11c05a0c239b6078e2c0fe8ee876c92cb54dcfaec0a74c0691001',
    'tentative': '1b4a320f98588a2a4b4cb8ca8df15612ed47bd7563957e6e14fce5fa74d94ae2',
}
MODES = ('trial', 'batch', 'lookup', 'syntax', 'reject', 'prefix')


def coding_reference(path):
    # Exclude machine-specific timings. Pin all positions, ordered token IDs
    # and printed logits, including the first 20 overlapping native outputs.
    data = check.read(path, 1 << 20)
    lines = data.splitlines()
    require(data.endswith(b'\n') and len(lines) in (64, 65), 'wrong native control length')
    canonical = []
    for index, line in enumerate(lines, start=64-len(lines)):
        require(0 < len(line) <= 8192, 'invalid native control line')
        row = json.loads(line.decode('ascii'), object_pairs_hook=check.unique,
                         parse_constant=check.number, parse_float=check.number)
        require(isinstance(row, dict), 'non-object native control')
        if index < 0:
            require('positions' not in row, 'unexpected extra native prediction')
            continue
        pos, ids, scores = row['positions'], row['top5'], row['logits']
        require(type(pos) is int and pos == 54+index, 'wrong native position')
        validate_top(ids, scores)
        canonical.append((pos, ids, list(map(float, scores))))
    packed = json.dumps(canonical, separators=(',', ':'), allow_nan=False).encode('ascii')
    require(hashlib.sha256(packed).hexdigest() ==
            '2f15f560f885d8d1d71825a7c71cc3b59b284ccd6f06e2689686768722e9fbbb',
            'changed native predictions')
    return [(ids, scores) for _, ids, scores in canonical]


def reference(prompt, outputs, coding64):
    inputs, routes, expected = gpu.reference(prompt)
    if prompt == 54 and outputs > len(expected):
        require(coding64 is not None, 'need --coding64 for extended coding reference')
        extended = coding_reference(coding64)
        require(all(a[0] == b[0] for a, b in zip(extended, expected)), 'native disagreement')
        expected = extended
    else:
        require(coding64 is None, 'unexpected extended coding reference')
    require(len(inputs) == prompt and len(expected) >= outputs, 'missing pinned outputs')
    return inputs, routes, expected[:outputs]


def geometry(trace, build, positions):
    data = check.read(trace, 1 << 20)
    require(hashlib.sha256(data).hexdigest() == TRACES[build], 'wrong --trace 171 geometry')
    for line in data.decode('ascii').splitlines():
        stage, start, kernel, pos, layer, groups = line.split(',')
        if int(start) + (stage != 'scalar') < positions:
            yield stage, dict(kernel=kernel, position=int(pos), layer=int(layer), groups=int(groups))


def page(n):
    return (n + 4095) & ~4095


def budget(positions, build, mode, host):
    multi = positions > 1
    require(type(host) is int and host in ((2048, 2304, 2560) if multi else (0,)), 'host capacity')
    # Scalar GTT + one code page + two rows in INPUT, READ and WORK.
    journal = 2006528 if build == 'tentative' else 0
    branch = mode == 'prefix' or (build == 'checkpoint' and mode in ('lookup', 'syntax', 'reject'))
    reserve = 66580480 if branch else 0
    extra = 4096 + reserve + page(2*26752) - page(26752) + page(2*995888) - page(995888)
    extra += page(2*1242112 + journal) - page(1242112)
    scalar = dict(stage='plan', gpu_slots=1958 if multi else 320, host_slots=host,
                  gtt=3520598016 if multi else 2127167488, vram=896*MIB,
                  host=256*MIB + host*SLOT, dispatch=False)
    add = 8*MIB if multi else 0
    plan = dict(scalar, pair_build=build, mode=mode, gtt=scalar['gtt']+extra, host=scalar['host']+add)
    if multi:
        plan['write_only'] = True
    # The checkpoint BO is allocated after the cache size is chosen.
    # Its reservation still reduces the post-upload capacity.
    return plan, scalar, add + reserve


def setup(rows, positions, build, mode, trace):
    require(len(rows) > 9, 'missing calibration')
    plan, scalar, add = budget(positions, build, mode, rows[0]['host_slots'])
    fields(rows[0], plan)
    cache = rows[6]
    fields(cache, dict(stage='cache', retention=128 if add else 0, quarters=bool(add)),
           'active_host_slots available_bytes')
    require(cache['available_bytes'] >= add and (not add or cache['active_host_slots'] >= 320),
            'insufficient cache')
    probes, summary = rows[7:-2], rows[-2]
    fields(summary, dict(positions=positions, measured_dispatches=len(probes),
                         queue_ns=5000000, paired_projections=71), nested='cost_sha256')
    keys, scalar_probes = set(), []
    sleep_ns = wall_ns = 0
    for row, (stage, shape) in zip(probes, geometry(trace, build, positions), strict=True):
        if 'governor_sleep_ns' in row:
            # Two samples, three pre-submit guards per sample, at most 900
            # completed sleeps per guard. Only requested sleep time is
            # reported separately. Scheduler jitter stays in max_wall_ns.
            slept = row['governor_sleep_ns']
            unit = 100_000_000
            require(check.counter(slept) and unit <= slept <= 6*900*unit and slept % unit == 0,
                    'invalid calibration governor sleep')
            sleep_ns += slept
            row = row.copy()
            del row['governor_sleep_ns']
        fields(row, dict(shape, samples=2), 'max_wall_ns max_gpu_ticks bound_ns', nested='key')
        key = row['key']
        require(re.fullmatch('[a-f0-9]{64}', key) and key not in keys, 'bad or repeated probe key')
        keys.add(key)
        ns, ticks = row['max_wall_ns'], row['max_gpu_ticks']
        require(ns and ticks and row['bound_ns'] == 3*max(ns, 10*ticks) <= 495000000,
                'bad probe bound')
        wall_ns += ns
        if stage == 'scalar':
            scalar_probes.append(row)
    # Reuse scalar capacity, static upload, clock, post-upload allocation,
    # scalar kernel coverage, paired projections and profile digest checks.
    # Only reduce the already validated pair-specific fields and extra bytes.
    adjusted = dict(cache, available_bytes=cache['available_bytes']-add)
    gpu.setup([scalar, *rows[1:6], adjusted, *scalar_probes,
               dict(summary, measured_dispatches=len(scalar_probes)), rows[-1]], positions)
    require(wall_ns + sleep_ns <= rows[-1]['elapsed_ns'] - rows[5]['elapsed_ns'],
            'probe time exceeds calibration interval')
    return sleep_ns


# Independent replay of draft_policy.h on the committed prefix only.
RULES = (
    (1, [248058,198,27,1628]),
    (5, [248058,198,27,1628,86779,29,198,27,15704,57242,2551,29,198]),
    (5, [248058,198,27,1628,35931,9699,29,198,27,15704,28,13927,29]),
    (6, [198,510,15704,29,198,510,1628,29,198,248059]),
    (6, [198,510,15704,29,198,27,15704,28]),
    (2, [198,510,15704,29,198]),
)


def propose(mode, seq, n):
    if mode == 'reject' and len(seq) == n+1:
        return 0
    if mode == 'lookup':
        for length in range(min(8, len(seq)-1), 2, -1):
            for end in range(len(seq)-1, length-1, -1):
                if seq[-length:] == seq[end-length:end]:
                    return NONE if seq[end] in (248044, 248046) else seq[end]
    if mode == 'syntax':
        out = seq[n:]
        start = next((i for i in reversed(range(len(out))) if out[i] in (248058, 248059)), None)
        if start is not None and out[start] == 248058:
            for size in range(min(len(out)-start, 12), 0, -1):
                for anchor, ids in RULES:
                    if anchor <= size < len(ids) and out[-size:] == ids[:size]:
                        return ids[size]
            if len(out)-start >= 2 and out[-1] == 198 and out[-2] != 29:
                return 510
    return NONE


class Policy:
    scalar_ns = scalar_count = pair_ns = offers = emitted = misses = rest = 0

    def observe(self, offered, rows, ns):
        if not offered:
            self.rest = max(0, self.rest-1)
            if self.scalar_count == 8:
                self.scalar_ns //= 2
                self.scalar_count = 4
            self.scalar_ns += ns
            self.scalar_count += 1
            return
        self.offers += 1
        self.emitted += rows
        self.pair_ns += ns
        self.misses = self.misses+1 if rows == 1 else 0
        if self.misses >= 2 or (self.offers >= 3 and self.scalar_count >= 3 and
                                self.pair_ns//self.emitted >= self.scalar_ns//self.scalar_count):
            self.rest = 8
        if self.rest or self.offers >= 8:
            self.pair_ns = self.offers = self.emitted = self.misses = 0


TOTALS = ('expert_bytes', 'page_bytes', 'bank_ns', *gpu.TRAFFIC)
COUNTERS = ('rows', 'evaluated', 'step_ns', 'gpu_ticks', 'submissions', 'hold_ns', *TOTALS)


def counters(row, previous, paired, head, commit):
    visits = row['evaluated']
    ns, ticks, submits = row['step_ns'], row['gpu_ticks'], row['submissions']
    # The checkpoint copier has its own executor. Its time is in step_ns.
    calls = (2548 if head else 2537) if paired else (1345 if head else 1339)
    calls += 1345*(visits == 3) + 61*commit
    require(41*(1+(visits == 3))+commit <= submits <= calls and
            submits <= ticks <= 50000000*submits and 10*ticks <= ns*1.03,
            'impossible EOP accounting')
    change = {k: row[k]-previous.get(k, 0) for k in TOTALS}
    require(ns and row['hold_ns'] <= ns and min(change.values()) >= 0 and
            change['bank_ns'] <= ns, 'invalid wall or cumulative counters')
    ex, pg = change['expert_bytes'], change['page_bytes']
    require(ex % SLOT == pg % 4096 == 0 and pg <= 16*4096*visits and row['gpu_reads'] == 0,
            'invalid bytes or forbidden readback')
    require(change['hits_gpu'] + change['hits_host'] + ex//SLOT == 320*visits and
            change['hits_gpu'] + change['gpu_writes'] == 320*visits, 'invalid expert accounting')
    if not previous:
        require(ex >= 320*SLOT and pg >= 16*4096 and not row['hits_host'], 'bad cold transfers')


def validate_top(ids, values):
    require(isinstance(ids, list) and len(ids) == len(set(ids)) == 5 and
            all(check.counter(i) and i < 248320 for i in ids) and
            isinstance(values, list) and len(values) == 5 and
            all(type(v) in (float, int) and abs(v) <= 3.403e38 for v in values) and
            values == sorted(values, reverse=True), 'bad top five')


def compare(row, ref, pos):
    fields(row, {}, nested='top5 logits')
    ids, values = row['top5'], row['logits']
    validate_top(ids, values)
    want, scores = ref
    by_id = dict(zip(want, scores))
    return dict(position=pos, ids=ids, expected_ids=want, ordered_match=ids == want,
                abs_error=[abs(v-by_id[i]) if i in by_id else None for i, v in zip(ids, values)])


def grouped(rows, inputs, expected, build, mode, before=None):
    n = len(inputs)
    positions = n + len(expected) - 1
    seq = list(inputs)
    predicted = []
    pos = n-1 if before is not None else 0
    offers = accepted = prefix_pairs = 0
    policy = Policy()
    baseline = previous = before or {}
    split = None
    for index, row in enumerate(rows):
        require(pos < positions, 'trailing receipt')
        head, feedback = pos >= n-1, pos >= n
        second = NONE
        # Supported references end well before the sparse crossing at 2050.
        if pos+2 < n:
            second = seq[pos+1]
            prefix_pairs += 1
        elif feedback and pos+1 < positions and not policy.rest:
            second = propose(mode, seq, n)
        paired = second != NONE
        offer = feedback and paired
        fields(row, dict(position=pos, input=seq[pos], second=second, gpu_execution=True,
                         console_qualified=False), ' '.join(COUNTERS), nested='predictions')
        committed = row['rows']
        preds = row['predictions']
        require(committed in (1, 2) and pos+committed <= positions and isinstance(preds, list)
                and len(preds) == (committed if head else 0), 'wrong group size')
        for j, p in enumerate(preds):
            result = compare(p, expected[len(predicted)], pos+j)
            predicted.append(result)
            seq.append(result['ids'][0])
        take = offer and preds[0]['top5'][0] == second
        replay = offer and not take and build == 'checkpoint'
        require(committed == 1+int(take or (paired and not feedback))
                and row['evaluated'] == 1+int(paired)+int(replay), 'invalid acceptance or replay')
        counters(row, previous, paired, head, take and build == 'tentative')
        if feedback:
            offers += offer
            accepted += take
            policy.observe(offer, committed, row['step_ns'])
        elif head:
            split = index+1
        pos += committed
        previous = row
    require(pos == positions and split and len(predicted) == len(expected), 'incomplete output')
    require(mode != 'reject' or (offers == 1 and not accepted), 'forced rejection absent')
    tail = rows[split:]
    elapsed = sum(r['step_ns'] for r in tail)
    return dict(predictions=predicted, output_ids=seq[n:], groups=len(rows),
                prefill_pairs=prefix_pairs, feedback_groups=len(tail),
                feedback_offered=offers, feedback_accepted=accepted, feedback_rejected=offers-accepted,
                feedback_evaluated=sum(r['evaluated'] for r in tail),
                feedback_committed=len(expected)-1,
                max_abs_error=max((v for c in predicted for v in c['abs_error'] if v is not None),
                                  default=None), **{k: previous[k]-baseline.get(k, 0) for k in TOTALS},
                feedback_counters={k: previous[k]-rows[split-1][k] for k in TOTALS},
                prompt_first_ns=sum(r['step_ns'] for r in rows[:split]),
                prompt_hold_ns=sum(r['hold_ns'] for r in rows[:split]),
                feedback_hold_ns=sum(r['hold_ns'] for r in tail),
                gpu_ticks=sum(r['gpu_ticks'] for r in rows),
                submissions=sum(r['submissions'] for r in rows),
                feedback_gpu_ticks=sum(r['gpu_ticks'] for r in tail),
                feedback_submissions=sum(r['submissions'] for r in tail),
                feedback_ns=elapsed, write_only=True,
                feedback_tokens_per_second=(len(expected)-1)*1e9/elapsed if elapsed else None)


def prefix(steps, inputs, expected, build):
    outputs = len(expected)
    require(len(inputs) > 1 and len(steps) > outputs+1, 'incomplete prefix trial')
    cold, marker, replay = steps[:-outputs-1], steps[-outputs-1], steps[-outputs:]
    fields(marker, dict(stage='prefix', committed=len(inputs)-1), 'save_ns restore_ns')
    require(marker['save_ns'] and marker['restore_ns'], 'empty prefix interval')
    answer = grouped(cold, inputs, expected, build, 'prefix')
    warm = grouped(replay, inputs, expected, build, 'prefix', before=cold[-1])
    # Prefix mode always ends with one scalar step per prediction, starting
    # at the last prompt token. Compare scores only for identical ordered IDs.
    pairs = [(a['predictions'][0], b['predictions'][0])
             for a, b in zip(cold[-outputs:], replay, strict=True)]
    same = all(a['top5'] == b['top5'] for a, b in pairs)
    drift = max(abs(x-y) for a, b in pairs for x, y in zip(a['logits'], b['logits'])) if same else None
    answer.update(prefix_committed=marker['committed'], save_ns=marker['save_ns'],
                  restore_ns=marker['restore_ns'], warm=warm, replay_top5_match=same,
                  replay_logits_match=drift == 0, replay_max_abs_error=drift,
                  restore_to_first_ns=marker['restore_ns']+warm['prompt_first_ns'])
    return answer


def review(folder, prompt, outputs, build, mode, trace, coding64=None):
    require((1 <= prompt <= 54 or prompt == 164) and 1 <= outputs <= 64,
            'unsupported trial length')
    positions = prompt+outputs-1
    require(mode in MODES and build in TRACES and (positions == 1) == (mode == 'trial'),
            'wrong mode or build')
    check.status(folder, 'status')
    inputs, routes, expected = reference(prompt, outputs, coding64)
    first = gpu.first_routes(folder/'stderr', routes)
    data = check.read(folder/'stdout', 8 << 20)
    limit = 12553 + 9 + positions + (outputs+1 if mode == 'prefix' else 0)
    require(data.endswith(b'\n') and data.count(b'\n') <= limit, 'bad receipt length')
    rows = []
    for line in data[:-1].split(b'\n'):
        require(0 < len(line) <= 4096, 'bad receipt line')
        row = json.loads(line.decode('ascii'), object_pairs_hook=check.unique,
                         parse_constant=check.number, parse_float=check.number)
        require(isinstance(row, dict), 'non-object record')
        rows.append(row)
    ready = [i for i, r in enumerate(rows) if r.get('stage') == 'ready']
    require(len(ready) == 1, 'missing or repeated ready')
    start = ready[0]+1
    sleep_ns = setup(rows[:start], positions, build, mode, trace)
    steps = rows[start:]
    if positions == 1:
        require(len(steps) == 1 and set(gpu.DETAIL+gpu.PREFETCH+gpu.SERVICE).issubset(steps[0]),
                'missing single-step timing or extra record')
        answer = gpu.predictions(steps, inputs, expected, retention=0, quarters=False, paired=True)
    elif mode == 'prefix':
        answer = prefix(steps, inputs, expected, build)
    else:
        answer = grouped(steps, inputs, expected, build, mode)
    complete = len(answer['predictions']) == outputs
    matched = complete and first['ordered_matches'] == 320 and all(
        r['ordered_match'] for r in answer['predictions'])
    if mode == 'prefix':
        matched = matched and answer['replay_top5_match'] and answer['replay_logits_match']
    return dict(scope='offline GPU receipt only, numerical deviations require review',
                eop_scope='main executor only, prefix save and restore timed separately',
                matched_ids_and_route_sets=matched, all_outputs_compared=complete,
                console_qualified=False, first_routes=first, positions=positions,
                pair_build=build, mode=mode, paired_projections=71,
                quarters=rows[6]['quarters'], retention=rows[6]['retention'],
                active_host_slots=rows[6]['active_host_slots'], upload_ns=rows[5]['elapsed_ns'],
                ready_ns=rows[start-1]['elapsed_ns'], calibration_sleep_ns=sleep_ns,
                measured_dispatches=rows[start-2]['measured_dispatches'], **answer)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--prompt', type=int, required=True)
    parser.add_argument('--outputs', type=int, required=True)
    parser.add_argument('--build', choices=TRACES, required=True)
    parser.add_argument('--mode', choices=MODES, required=True)
    parser.add_argument('--trace', type=Path, required=True, help='mock --trace 171 CSV')
    parser.add_argument('--coding64', type=Path, help='native 64-output coding JSONL')
    args = parser.parse_args()
    try:
        result = review(**vars(args))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError,
            RecursionError, OverflowError) as err:
        print('Paired GPU receipt rejected:', err, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['matched_ids_and_route_sets'] else 1


if __name__ == '__main__':
    sys.exit(main())
