# SPDX-License-Identifier: GPL-3.0-only
"""Two known Qwen4Exp HC + DeltaNet inputs, shared matrix loads and update."""

from engines.qwen4 import qwen_recurrent as qr

MATRICES = ("hc_attn_down_inject", "hc_attn_up", "attn_qkv_gate", "ssm_beta_alpha", "ssm_out")


def shared_bytes(codec):
    return sum(size for name, _, _, size in qr.layout(codec) if name in MATRICES)


def launch_pair(d, w, codec, x0, x1, state, history, slot, journal=None):
    """Same non-aliased buffer contract as qwen_recurrent.launch_pair."""
    if type(slot) is not int or slot not in range(3) or x0.value == x1.value:
        raise ValueError("bad pair inputs")
    project = {"Q4_K": "qwen4_q4_pair", "Q6_K": "qwen4_q6_pair"}[codec]
    ps = [{k: d.buffer(("qr", i, k), 4 * n) for k, n in qr.PROBES.items()} for i in range(2)]
    p, t = ps

    def mv(symbol, key, src, dest):
        width, rows = qr.LAYOUT[key][0]
        d.launch(symbol, rows, w[key], p[src], t[src], p[dest], t[dest], width)

    for x, row in zip((x0, x1), ps):
        d.launch("qwen4_hc_norm", 4, x, w["hc_attn_norm"], row["norm"])
    mv("qwen4_bf16_pair", "hc_attn_down_inject", "norm", "lo")
    for row in ps:
        d.launch("loyal_hc_silu", 1, row["lo"])
    mv("qwen4_bf16_pair", "hc_attn_up", "lo", "up")
    for row in ps:
        d.launch("loyal_hc_blend", 8, row["norm"], row["up"], row["blend"])
    mv(project, "attn_qkv_gate", "blend", "qkvz")
    mv("qwen4_bf16_pair", "ssm_beta_alpha", "blend", "beta_alpha")
    for i, row in enumerate(ps):
        d.launch(
            "qwen4_prepare",
            64,
            row["qkvz"],
            w["ssm_conv1d"],
            history,
            (slot + i) % 3,
            row["beta_alpha"],
            w["ssm_dt.bias"],
            w["ssm_a"],
            row["params"],
        )
    inputs = (p["qkvz"], p["params"], t["qkvz"], t["params"], state, p["gated"], t["gated"])
    if journal is None:
        d.launch("qwen4_pair", 4096, *inputs)
    else:
        d.launch("qwen4_verify", 4096, *inputs, journal)
    for row in ps:
        d.launch("qwen4_gate", 32, row["gated"], qr._plus(row["qkvz"], 8192), w["ssm_norm"])
    mv("qwen4_q4_pair", "ssm_out", "gated", "out")
    for x, row in zip((x0, x1), ps):
        d.launch("loyal_residual", 32, x, qr._plus(row["lo"], 256), row["out"])
    return p, t
