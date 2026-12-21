"""Unpadded Pups decode on Strix. One unpadded sequence per graph."""
import numpy as np

from engines.loyal.engram import read_rows
from references.loyal_trace import BASE, ngram_ids
from references.loyal_gpu.device import digest
from references.loyal_gpu.index import Index, tiled, MAX_IDS, CONTEXT
from references.loyal_gpu.experts import Experts

ENGRAM = '26536e3cbf20a709597c901d88dfd09eda4fa84524706e6523269c459b874388'
MODULES = {'loyal-graph': 'projection.cl', 'loyal-graph-state': 'state.cl',
           'loyal-router': 'router.cl', 'loyal': 'pups.cl',
           'loyal-fused': 'fused.cl', 'loyal-activation': 'activation.cl'}


def records(dense, fd, history):
    stem = BASE + 'layers.1.ple.ple_embedding.'
    ids = ngram_ids(history, *(dense.get(stem + k) for k in
                    ('layer_multipliers', 'ngram_heads_vocab_sizes', 'ngram_heads_offsets')))[-1]
    packet = bytearray(16 * 32)
    for i, (trits, phase, scale) in enumerate(read_rows(fd, ids.tolist())):
        at = i * 32
        packet[at:at+len(trits)] = trits
        packet[at+27] = phase
        packet[at+28:at+30] = scale
    return np.frombuffer(packet, dtype='u1')


class Graph:
    def __init__(self, device, bank, pages, capacity, host=0, readers=4, *, indexed=False):
        self.dev = device
        self.pos = 0
        self.history = []
        if digest(pages / 'engram.bin') != ENGRAM:
            raise ValueError('wrong Engram cache')
        for module, source in MODULES.items():
            device.load(module, source)
        self.limit = CONTEXT if indexed else 2048
        self.index = None
        if indexed:
            device.load('loyal-graph-index', 'index.cl')
            self.index = Index(device)
        self.experts = Experts(device, bank, capacity, host, readers)
        self.pages = (pages / 'engram.bin').open('rb')
        self.x = device.buffer('x', 8192 * 4)
        self.h = device.buffer('blend', 2048 * 4)

    def close(self):
        self.experts.close()
        self.pages.close()

    def block(self, prefix, final=False):
        d = self.dev
        h = d.buffer('norm', 8192 * 4)
        d.launch('loyal_hc_norm', 4, self.x, d.weight(prefix + 'hc_norm.weight'), h)
        down = d.mv(prefix + 'input_mix_weight_down.weight', 'norm', 'mix down')
        d.launch('loyal_hc_silu', 1, down)
        up = d.mv(prefix + 'input_mix_weight_up.weight', 'mix down', 'mix up')
        d.launch('loyal_hc_blend', 8, h, up, self.h)
        if not final:
            return d.mv(prefix + 'block_inject_weight.weight', 'norm', 'inject')

    def conv(self, prefix, data, dilation):
        d = self.dev
        ring = d.buffer(prefix + 'history', dilation * 3 * 8192 * 4)
        slot = (self.pos % dilation) * 3 + (self.pos // dilation) % 3
        d.launch('loyal_conv', 32, data, d.weight(prefix + 'conv1d.weight'), ring, slot)

    def ple(self, prefix, packet):
        d = self.dev
        d.launch('loyal_ple_row', 16, packet, d.buffer('engram', 2048 * 4))
        key = d.mv(prefix + 'key_proj.weight', 'engram', 'ple key')
        value = d.mv(prefix + 'value_proj.weight', 'engram', 'ple value')
        k = d.buffer('ple k', 8192 * 4)
        q = d.buffer('ple q', 8192 * 4)
        v = d.buffer('ple v', 8192 * 4)
        z = d.buffer('ple z', 8192 * 4)
        d.launch('loyal_hc_norm', 4, key, d.weight(prefix + 'norm_key.weight'), k)
        d.launch('loyal_hc_norm', 4, self.x, d.weight(prefix + 'norm_query.weight'), q)
        d.launch('loyal_ple_gate', 4, k, q, value, v)
        d.launch('loyal_hc_norm', 4, v, d.weight(prefix + 'norm_conv.weight'), z)
        self.conv(prefix, z, 3)
        d.launch('loyal_ple_add', 32, self.x, v, z)

    def delta(self, prefix):
        d = self.dev
        qkv = d.mv(prefix + 'in_proj_qkv.weight', 'blend', 'qkv')
        self.conv(prefix, qkv, 1)
        a = d.mv(prefix + 'in_proj_a.weight', 'blend', 'delta a')
        b = d.mv(prefix + 'in_proj_b.weight', 'blend', 'delta b')
        z = d.mv(prefix + 'in_proj_z.weight', 'blend', 'delta z')
        params = d.buffer('delta params', 32 * 2 * 4)
        state = d.buffer(prefix + 'state', 32 * 128 * 128 * 4)
        y = d.buffer('delta y', 4096 * 4)
        d.launch('loyal_delta_params', 32, qkv, a, b, d.weight(prefix + 'dt_bias'),
                 d.weight(prefix + 'A_log'), params)
        d.launch('loyal_delta_step', 4096, qkv, params, state, y)
        d.launch('loyal_delta_out', 32, y, z, d.weight(prefix + 'norm.weight'))
        return d.mv(prefix + 'out_proj.weight', 'delta y', 'attention')

    def attention(self, prefix, cs):
        d = self.dev
        length = self.pos + 1
        qg = d.mv(prefix + 'q_proj.weight', 'blend', 'qgate')
        k = d.mv(prefix + 'k_proj.weight', 'blend', 'k')
        v = d.mv(prefix + 'v_proj.weight', 'blend', 'v')
        query = d.buffer('query', 4096 * 4)
        keys = d.buffer(prefix + 'keys', self.limit * 512 * 2)
        values = d.buffer(prefix + 'values', self.limit * 512 * 2)
        scores = d.buffer('scores', 16 * MAX_IDS * 4)
        y = d.buffer('attention y', 4096 * 4)
        d.launch('loyal_prepare_qkv', 18, qg, k, v, d.weight(prefix + 'q_norm.weight'),
                 d.weight(prefix + 'k_norm.weight'), cs, query, keys, values, self.pos)
        if self.index:
            ids = self.index.append(prefix + 'indexer.', self.pos)
            tiled(d, query, keys, values, qg, y, ids, length)
        else:
            d.launch('loyal_attention_score', 16 * length, query, keys, scores, length)
            d.launch('loyal_attention_mix', 16, scores, values, qg, y, length)
        return d.mv(prefix + 'o_proj.weight', 'attention y', 'attention')

    def mlp(self, layer, prefix, inject):
        d = self.dev
        logits = d.mv(prefix + 'gate.weight', 'blend', 'router')
        weights = d.buffer('weights', 8 * 4)
        d.launch('loyal_router', 1, logits, d.buffer('ids', 8 * 4), weights, d.buffer('valid', 4))
        if d.read('valid', '<u4')[0] != 1:
            raise ValueError('nonfinite route')
        ids = d.read('ids', '<u4').tolist()
        # Launch the independent shared branch before staging this layer's misses.
        gate = d.mv(prefix + 'shared_expert.gate_proj.weight', 'blend', 'shared gate')
        up = d.mv(prefix + 'shared_expert.up_proj.weight', 'blend', 'shared up')
        d.launch('loyal_shared_mul', 2, gate, up, d.buffer('shared hidden', 512 * 4))
        shared = d.mv(prefix + 'shared_expert.down_proj.weight', 'shared hidden', 'shared down')
        scale = d.mv(prefix + 'shared_expert_gate.weight', 'blend', 'shared scale')
        routed = self.experts.evaluate(layer, ids, self.h, weights)
        d.launch('loyal_mlp_add', 8, self.x, inject, shared, scale, routed)
        return ids

    def append(self, token, *, capture=False, head=True):
        if type(token) is not int or not 0 <= token < 248320 or self.pos >= self.limit:
            raise ValueError('requires an unpadded vocabulary ID within the admitted context')
        d = self.dev
        d.embed(token)
        self.history = self.history[-2:] + [token]
        packet = d.write('records', records(d.dense, self.pages.fileno(), self.history))
        angles = np.float32(self.pos) * 1e7 ** (-np.arange(32, dtype=np.float32) / 32)
        cs = d.write('rope', np.concatenate([np.cos(angles), np.sin(angles)]))
        route, hidden, router = [], [], []
        for layer in range(40):
            prefix = BASE + f'layers.{layer}.'
            if layer == 1:
                self.ple(prefix + 'ple.', packet)
            inject = self.block(prefix + 'attn_hyper_connection.')
            if layer % 4 == 3:
                y = self.attention(prefix + 'self_attn.', cs)
            else:
                y = self.delta(prefix + 'linear_attn.')
            d.launch('loyal_residual', 32, self.x, inject, y)
            inject = self.block(prefix + 'mlp_hyper_connection.')
            route.append(self.mlp(layer, prefix + 'mlp.', inject))
            if capture:
                hidden.append(d.read('x'))
                router.append(d.read('router'))
        scores = None
        if head:
            self.block(BASE + 'hyper_connection_mixer.', final=True)
            d.mv('lm_head.weight', 'blend', 'head')
            scores = d.read('head')
            if not np.isfinite(scores).all():
                raise ValueError('nonfinite logits')
        else:
            d.sync()
        self.pos += 1
        return np.asarray(route), scores, hidden, router
