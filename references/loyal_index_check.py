"""Compare the C and NumPy selectors with pinned Qwen4 PyTorch definitions.

Run on the compute host. Exercises all ten actual indexer weight sets
against seeded FP32 hidden states. No transformer stack or generation.
"""
import __future__
import argparse
import ast
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import numpy as np
from safetensors import safe_open
import torch

from engines.loyal.plan import CONTEXT, REVISION
from engines.loyal.prepare import verify
from references.loyal_index import _prepare, append_keys, select_ids
from references.loyal_index_native import HEADER, State, append, build, select
from references.loyal_trace import BASE, Dense

TRANSFORMERS = '0012fdd57534259b2415c32ae0b7430bdf6bc4ea'
MODEL_HASH = '9ff17dd92320b081b148e2352faa71d75ced1ae7f091bd5929bbba84869bc947'
UNPACK_HASH = '8564f9b29fb43fe1af8b5312b9f56a060c55246cbaa29b05319fdaf3ffb4fe50'
COUNTS = [1, 3, 4, 5, *range(2047, 2057), 2063, 3071, 4095, 4096, 4097,
          8191, 8192, 8193, 12287, 12288, *range(16379, 16385)]


def definitions(path, sha, names):
    # Load only the named definitions from the two reviewed sources. Neither
    # script is imported from a model path. Ignore the old argument alias.
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != sha:
        raise ValueError(f'wrong donor revision for {path.name}')
    tree = ast.parse(source)
    tree.body = [node for node in tree.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                 and node.name in names]
    if len(tree.body) != len(names):
        raise ValueError('incomplete donor definitions')
    env = dict(torch=torch, nn=torch.nn, F=torch.nn.functional, np=np, math=math, json=json,
               safe_open=safe_open, deprecate_kwarg=lambda *a, **kw: lambda func: func)
    exec(compile(tree, str(path), 'exec', flags=__future__.annotations.compiler_flag), env)
    return env


def compare_layer(lib, indexer, dense, pack, layer, hidden, rope, mask, topk):
    prefix = BASE + f'layers.{layer}.self_attn.indexer.'
    weights = {}
    for name in ('index_qk_proj.weight', 'q_layernorm.weight', 'k_layernorm.weight'):
        t = pack.tensor(prefix + name).float()
        np.testing.assert_array_equal(t.numpy(), dense.get(prefix + name))
        weights[name] = t
    indexer.load_state_dict(weights)
    capture = {}

    def save_raw(module, args, output):
        capture['raw'] = output[0].numpy()

    def save_prepared(module, args):
        # Limit only the queried rows. Scoring every query against all
        # 4096 keys at once would materialize a quadratic score tensor.
        q, k, counts = args
        capture['q'], capture['k'] = q, k
        return q[:, -1:], k, counts

    indexer.index_qk_proj.register_forward_hook(save_raw)
    hook = indexer.selector.register_forward_pre_hook(save_prepared)
    indexer(hidden, rope, mask)
    hook.remove()
    raw, q, k = capture['raw'], capture['q'], capture['k']
    qn, kn = (weights[name + '_layernorm.weight'].numpy() for name in ('q', 'k'))
    state = State()
    chosen = append(lib, state, raw, qn, kn, set(COUNTS))
    pooled = np.ctypeslib.as_array(state.keys).reshape(-1, 128)
    keys = append_keys(raw[:, 512:], kn, {}, 0)
    pos = np.asarray(COUNTS)-1
    queries = _prepare(raw[pos, :512].reshape(-1, 4, 128), qn, pos)
    row = dict(layer=layer, native_positions=state.count,
               max_abs_native_key=float(abs(pooled - k[0].numpy()).max()),
               max_abs_numpy_key=float(abs(keys - k[0].numpy()).max()),
               max_abs_score=0., native_vs_stable=[], numpy_vs_stable=[], direct_vs_stable=[],
               unstable_topk=[], fp16_vs_stable=[])
    for i, count in enumerate(COUNTS):
        query, visible = q[:, count-1:count], count//4
        projected = k[:, :visible]
        indices = indexer.selector(query, projected, mask[:, :count+1]).numpy().ravel()
        default = np.sort(indices[indices >= 0])

        def stable(table):
            # Same scoring as the selector above, calling the pinned donor
            # top-k helper with its deterministic option explicitly enabled.
            dots = torch.einsum('bqhd,bkd->bqhk', query, table.float())
            score = dots.relu().sum(dim=-2).flatten() / math.sqrt(128)
            groups = topk(score, 512, deterministic=True).numpy()
            whole = (np.sort(groups)[:, None] * 4 + np.arange(4)).ravel()
            ids = np.concatenate((whole, np.arange(visible * 4, count)))
            return ids, score.numpy()

        ref, expected = stable(projected)
        rounded, _ = stable(projected.half())
        direct, scores = select(lib, count, query[0, 0].numpy(), k[0].numpy())
        if visible:
            row['max_abs_score'] = max(row['max_abs_score'], float(abs(expected-scores).max()))
        for name, result in [('native_vs_stable', chosen[count]),
                             ('numpy_vs_stable', select_ids(queries[i], keys, count)),
                             ('direct_vs_stable', direct), ('unstable_topk', default),
                             ('fp16_vs_stable', rounded)]:
            if (len(result) != len(ref) or np.any(result >= count)
                    or np.any(result[1:] <= result[:-1])):
                raise ValueError('invalid visible KV positions')
            if not np.array_equal(ref, result):
                dropped = np.setdiff1d(ref, result)
                if name == 'unstable_topk':
                    changed = np.setxor1d(ref, result)
                    if np.any(expected[changed // 4] != 0):
                        raise ValueError('nonzero-score disagreement with donor topk')
                row[name].append([count, int(dropped.size)])
    return row


@torch.inference_mode()
def run(source, donor):
    files = verify(source)
    model = definitions(donor, MODEL_HASH, {
        'Qwen4MoeTextRMSNorm', 'select_topk_indices', 'select_compression_indices',
        'Qwen4MoeTextIndexerSelector', 'prepare_compression_groups', 'rotate_half',
        'apply_rotary_pos_emb', 'Qwen4MoeTextQSAIndexer'})
    pack = definitions(source / 'unpack.py', UNPACK_HASH, {'Pack'})['Pack'](source)
    dense = Dense(source)
    config = SimpleNamespace(**json.loads((source / 'config.json').read_bytes())['text_config'])
    lib = build()
    torch.set_num_threads(2)
    torch.manual_seed(751)
    hidden = torch.randn(1, CONTEXT, config.hidden_size)
    dim = int(config.head_dim * config.rope_parameters['partial_rotary_factor'])
    inv = 1. / (config.rope_parameters['rope_theta'] ** (torch.arange(0, dim, 2).float()/dim))
    angles = torch.arange(CONTEXT)[None, :, None].float() * inv
    rope = tuple(v.repeat(1, 1, 2) for v in (angles.cos(), angles.sin()))
    mask = torch.arange(CONTEXT+1)[None]
    layers = []
    for layer, kind in enumerate(config.layer_types):
        if kind == 'full_attention':
            indexer = model['Qwen4MoeTextQSAIndexer'](config, layer)
            layers.append(compare_layer(lib, indexer, dense, pack, layer, hidden, rope, mask,
                                        model['select_topk_indices']))
    compiler = os.environ.get('BONAIRE_LOYAL_CLANG', 'clang')
    return dict(model_revision=REVISION, files_verified=files, transformers_revision=TRANSFORMERS,
                transformers_sha256=MODEL_HASH, unpack_sha256=UNPACK_HASH,
                selector_sha256=hashlib.sha256(HEADER.with_suffix('.c').read_bytes()).hexdigest(),
                header_sha256=hashlib.sha256(HEADER.read_bytes()).hexdigest(),
                reference_sha256=hashlib.sha256(Path(__file__).with_name('loyal_index.py').read_bytes()).hexdigest(),
                weights_checked=len(layers)*3,
                torch=torch.__version__, numpy=np.__version__, arch='btver2',
                compiler=subprocess.check_output([compiler, '--version'], text=True).splitlines()[0],
                shared_seed=751, counts=COUNTS, checked_queries=len(layers)*len(COUNTS),
                layer_state_bytes=ctypes.sizeof(State), layers=layers,
                scope=('Strix CPU, seeded FP32 hidden states and actual unpacked indexer weights. '
                       'Differences list [visible tokens, substituted IDs] relative to stable '
                       'FP32 donor selection. Direct uses prepared donor inputs. Unstable topk '
                       'differences are zero-score ties. FP16 simulates rounding auxiliary keys. '
                       'Main attention and token generation excluded.'),
                console_qualified=False, inference_supported=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('qwen4_modeling_py', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.qwen4_modeling_py), indent=2))
