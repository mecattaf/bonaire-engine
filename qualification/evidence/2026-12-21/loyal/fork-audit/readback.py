"""Count logical bytes on saved Pups routes, without loading model weights.

Run from repository root with PYTHONPATH=. and the roles directory. Compares
exclusive two-tier LRU to fixed and age-based placement on the same IDs.
"""
import argparse
from collections import Counter, OrderedDict
import json
from pathlib import Path

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K, capacity


class Cache:
    def __init__(self, gpu, host, per_layer, protect, threshold, age):
        self.gpu, self.host = gpu, host
        self.quota = per_layer
        self.threshold = threshold
        self.uses = Counter()
        self.age = age
        self.step = 0
        self.fixed = gpu - TOP_K
        self.limit = max(0, 3 * (host + self.fixed) // 4 - self.fixed) if protect else 0
        self.device = OrderedDict()
        self.hot = OrderedDict()
        self.cold = OrderedDict()
        self.count = Counter(file=0, uswc_read=0, uswc_write=0, host_hit=0, gpu_hit=0)

    def store(self, key, reuse):
        if len(self.cold) + len(self.hot) == self.host:
            self.cold.popitem(last=False)
        if reuse and self.limit:
            self.hot[key] = None
            if len(self.hot) > self.limit:
                self.cold[self.hot.popitem(last=False)[0]] = None
        else:
            self.cold[key] = None

    def serve(self, keys, counts=None):
        # Warm GPU entries, then host hits, then verified misses. Restore the
        # caller's order. Each prefill layer is reached once on a cold cache.
        self.step += 1
        hit, host, missing = [], [], []
        for k in keys:
            self.uses[k] += 1
            if k in self.device:
                hit.append(k)
                self.device.move_to_end(k)
                self.device[k] = self.step
            elif k in self.hot or k in self.cold:
                host.append(k)
            else:
                missing.append(k)
        self.count.update(gpu_hit=len(hit), host_hit=len(host), file=len(missing),
                          uswc_write=len(host) + len(missing))
        if counts is not None:
            assert not hit and not host
            if self.quota:
                # A whole prompt layer is available. Retain the most popular
                # IDs after dispatch, with ties by increasing physical ID.
                assert len(self.device) + len(keys) <= self.gpu
                keep = set(sorted(keys, key=lambda k: (-counts[k], k))[:self.quota])
        for k in host + missing:
            reused = k in self.cold or k in self.hot
            if reused:
                if k in self.cold:
                    del self.cold[k]
                else:
                    del self.hot[k]
            if not self.quota and not self.threshold:
                if len(self.device) == self.gpu:
                    self.count['uswc_read'] += 1
                    self.store(self.device.popitem(last=False)[0], False)
                self.device[k] = self.step
            elif counts is not None:
                if k in keep:
                    self.device[k] = self.step
                else:
                    self.store(k, counts[k] > 1)
            elif (reused and self.uses[k] >= self.threshold and
                  (len(self.device) < self.fixed or
                   self.age and self.step - next(iter(self.device.values())) >= self.age*LAYERS)):
                if len(self.device) == self.fixed:
                    victim = self.device.popitem(last=False)[0]
                    self.count['uswc_read'] += 1
                    self.uses[victim] = 1
                    self.store(victim, True)
                # New pins use free slots first. An age-based exchange
                # reuses the incoming expert's released host slot.
                self.device[k] = self.step
            else:
                self.store(k, reused)
        if not self.quota and not self.threshold:
            for k in keys:
                self.device.move_to_end(k)
        else:
            assert len(self.device) <= self.fixed
        assert len(self.hot) + len(self.cold) <= self.host
        assert all((k in self.device) + (k in self.hot) + (k in self.cold) == 1 for k in keys)


def rows(routes):
    for layer, ids in enumerate(routes):
        assert len(ids) == len(set(ids)) == TOP_K and all(0 <= i < EXPERTS for i in ids)
        yield [layer * EXPERTS + i for i in ids]
    assert len(routes) == LAYERS


def replay(prompt, decode, gpu, host, quota, protect, threshold=None, age=0):
    cache = Cache(gpu, host, quota, protect, threshold or 0, age)
    layers = [Counter() for _ in range(LAYERS)]
    if threshold is None:
        for token in prompt:
            for counts, keys in zip(layers, rows(token), strict=True):
                counts.update(keys)
        for counts in layers:
            cache.serve(sorted(counts), counts)
    else:
        for token in prompt:
            for keys in rows(token):
                cache.serve(keys)
    initial = cache.count.copy()
    cache.count.clear()
    for token in decode:
        for keys in rows(token):
            cache.serve(keys)
    c = cache.count
    assert c['file'] + c['gpu_hit'] + c['host_hit'] == len(decode) * LAYERS * TOP_K
    assert c['file'] + c['host_hit'] == c['uswc_write']
    return dict(prefill_slots=initial, decode_slots=c)


def study(folder, host):
    def load(name):
        return [json.loads(row) for row in (folder / f'{name}.jsonl').read_text().splitlines()]

    budget = capacity(True)
    gpu = budget['gpu_slots']
    assert host <= budget['exclusive_host_slots']
    # Preserve enough space to stage all 256 possible IDs even at layer 39.
    quota = (gpu - EXPERTS) // (LAYERS - 1)
    assert quota * LAYERS <= gpu - TOP_K
    policies = {'native_lru': (0, False), 'fixed_lru': (quota, False),
                'fixed_protected': (quota, True)}
    policies['stream_lru'] = (0, False, 0)
    for n in (2, 3, 4, 6, 8):
        policies['stream_pin_' + str(n)] = (0, True, n)
    for age in (4, 16, 24, 32, 48, 64):
        policies['stream_age_' + str(age)] = (0, True, 2, age)
    summary = {k: {'prefill': Counter(), 'decode': Counter()} for k in policies}
    roles = {}
    prefix = load('prefix')
    positions = 0
    for name in ('implement', 'review', 'test', 'design'):
        data = json.loads((folder / f'{name}.json').read_text())
        split = len(data['suffix_ids'])
        tail = load(name)
        prompt, decode = prefix + tail[:split], tail[split:]
        assert len(decode) == len(data['generated_ids']) and len(prefix) == len(data['prefix_ids'])
        positions += len(decode)
        roles[name] = {}
        for policy, params in policies.items():
            r = replay(prompt, decode, gpu, host, *params)
            roles[name][policy] = r
            for phase in ('prefill', 'decode'):
                summary[policy][phase].update(r[phase + '_slots'])
    held_out = {}
    for name in ('coding', 'review'):
        prompt = [json.loads(row) for row in (folder.parent / f'{name}.jsonl').read_text().splitlines()]
        held_out[name] = {p: replay(prompt, [], gpu, host, *policies[p])['prefill_slots']
                          for p in ('stream_lru', 'stream_pin_4', 'stream_age_32')}
    return dict(independent_prompts=held_out, slot_bytes=SLOT, gpu_slots=gpu, host_slots=host, quota=quota,
                transient_decode_slots=TOP_K, positions=positions, aggregate_slots=summary,
                roles=roles, scope='Cold independent workers. Logical traffic only.',
                console_qualified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roles', type=Path)
    args = parser.parse_args()
    print(json.dumps({h: study(args.roles, h) for h in (3400, 3625)}, indent=2))
