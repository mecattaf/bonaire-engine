"""Replay independent Pups replicas. No predictions or changes to the router."""
import argparse
from collections import Counter, OrderedDict
import json
from pathlib import Path

from engines.loyal.plan import EXPERTS, LAYERS, SLOT, TOP_K, capacity, report


def stream(token):
    return [layer * EXPERTS + e for layer, ids in enumerate(token) for e in ids]


def replay(prompt, decode, slots, protect=False):
    """Cold layer-batched prefill, then sequential token-by-token expert access.

    Hold the most recently read slots or use prompt frequency for initial
    admission. In the latter case promote a repeated request into a protected
    LRU segment (up to 3/4 of capacity). The rest are probationary.
    """
    if slots < EXPERTS or not prompt or not decode:
        raise ValueError('need a whole layer of slots, a prompt and a continuation')
    counts = Counter(k for token in prompt for k in stream(token))
    # One physical-order sweep per layer as in loyal_cache_prefill. Admission
    # by count is simulated after routing the prompt, with no decode lookahead.
    recent = OrderedDict.fromkeys(sorted(counts)[-slots:])
    hot = OrderedDict()
    limit = 3 * slots // 4
    if protect:
        # Repeated prompt uses are known when a layer is batched. Retain the
        # most frequent across layers (ties by physical order), and fill spare
        # space in physical order with other IDs. This is a policy simulation.
        popular = [k for k in sorted(counts, key=lambda k: (-counts[k], k))
                   if counts[k] > 1][:limit]
        hot = OrderedDict.fromkeys(reversed(popular))
        recent = OrderedDict.fromkeys([k for k in sorted(counts) if k not in hot][len(hot)-slots:])
    seen = set(counts)
    misses, first, affected = [], 0, []
    for token in decode:
        m = 0
        layers = set()
        for key in stream(token):
            if key in hot:
                hot.move_to_end(key)
            elif key in recent:
                if protect:
                    del recent[key]
                    hot[key] = None
                    if len(hot) > limit:
                        recent[hot.popitem(last=False)[0]] = None
                else:
                    recent.move_to_end(key)
            else:
                first += key not in seen
                seen.add(key)
                if len(recent) + len(hot) == slots:
                    recent.popitem(last=False)
                recent[key] = None
                m += 1
                layers.add(key // EXPERTS)
        misses.append(m)
        affected.append(len(layers))
    return dict(prompt_slots=len(counts), prompt_bytes=SLOT * len(counts),
                decoded_positions=len(decode), first_touches=first,
                file_misses=sum(misses), misses_per_step=misses,
                hit_fraction=1-sum(misses)/(len(decode)*LAYERS*TOP_K),
                mean_layers_with_misses=sum(affected)/len(decode),
                mean_bytes_per_step=SLOT * sum(misses)/len(decode))


def study(folder):
    def load(name):
        return [json.loads(row) for row in (folder / (name + '.jsonl')).read_text().splitlines()]
    prefix = load('prefix')
    budget = capacity(True)
    slots = budget['gpu_slots'] + budget['exclusive_host_slots']
    roles = {}
    common_ids = None
    for name in ('implement', 'review', 'test', 'design'):
        data = json.loads((folder / (name + '.json')).read_text())
        if common_ids is None:
            common_ids = data['prefix_ids']
        suffix = load(name)
        n = len(data['suffix_ids'])
        prompt, decode = prefix + suffix[:n], suffix[n:]
        if (len(prefix) != len(common_ids) or common_ids != data['prefix_ids']
                or len(suffix) < n or len(decode) != len(data['generated_ids'])):
            raise ValueError('mismatched token IDs and routes')
        report(prompt + decode)  # validate all routes
        roles[name] = dict(prompt_positions=len(prompt),
                           lru=replay(prompt, decode, slots),
                           protected=replay(prompt, decode, slots, True),
                           fewer_slots_lru=replay(prompt, decode, slots-512))
    return dict(shared_prefix_positions=len(prefix), slots=slots, roles=roles,
                console_qualified=False,
                scope='Independent cold caches, one batched prompt per worker. '
                      'File misses exclude Engram, embeddings, shared weights, '
                      'readahead, OS cache and compute. No network or device measurement.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    print(json.dumps(study(parser.parse_args().folder), indent=2))
