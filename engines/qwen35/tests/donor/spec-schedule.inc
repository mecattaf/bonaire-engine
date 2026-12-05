/* SPDX-License-Identifier: GPL-3.0-only
 * Unchanged named scheduling functions from Garlic fork 0dbdb782c57c2e686d8e2320cbd1dc78231a48ee.
 * Recording-only oracle. No loader, device submit, Orbis API or allocation.
 */
#define SPEC_KMAX 3
#define SPEC_ROWS PF_ROWS            // rows of the MTP buffers (a prompt batch)
#define ST_STOP 0
#define ST_K 1
#define ST_D 2
#define ST_J 8
#define ST_NEXT 9
#define ST_COMMIT 10
#define ST_REJ 11
#define ST_STOPROWS 12
#define MT_PRE_E 0
#define MT_PRE_H 1
#define MT_FC 2
#define MT_ATTN_NORM 3
#define MT_MLP_NORM 4
#define MT_Q_NORM 5
#define MT_K_NORM 6
#define MT_QKV 7
#define MT_O 8
#define MT_GU 9
#define MT_DOWN 10
#define MT_NORM 11
#define MT_N 12

typedef struct {
    int idx_ok, ready, on;       // mtp.idx read; weights in memory; the conversation's pairs are all in its cache
    int drafted;                  // st holds a draft for the token main.c holds (engine_spec_step can verify it)
    char path[129];
    uint64_t wsize, tsize;        // tensors, draft table (nd rows of q4row) in the weights file
    uint32_t nd;                  // draft rows: the first nd rows of lm_head (the most frequent tokens)
    Tensor t[MT_N];
    uint64_t base, size;          // the lent memory (T3's weights)
    uint64_t model, table, kc, vc, tq_split;
    uint64_t E, Hc, X, x, xn, O, att, Q, L, raw, xs, st;
    const GpuKernel *k_emb, *k_draft, *k_accept, *k_convv, *k_commit, *k_deltav, *k_copyg, *k_rmsg;
    float theta;
    int kmax;
    int trace;                    // (unused)
    // The head's own index of conversation position p is p - pbase: after voice mode it starts again from where the
    // conversation is (pbase), seeing only what comes after. RoPE attention depends only on the distance between
    // positions, so for the head this is the same as a conversation that began there.
    uint32_t pbase;
    uint32_t stop_rows[4];
    // statistics since the last spec_stats_reset
    uint64_t cycles, proposed, kept, tokens;
    double gpu_v, gpu_d, wall;
} Spec;

static Spec g_spec;

static uint64_t SW(Engine* e, int k) { (void)e; return g_spec.model + g_spec.t[k].off; }


static void mtp_rows(Engine* e, uint64_t E, uint64_t Hs, uint32_t c, uint32_t i0, uint64_t gate) {
    Spec* s = &g_spec;
    uint32_t H = e->hidden, nq = e->n_heads * e->head_dim, ld = s->t[MT_QKV].rows, G = e->n_heads + 2 * e->n_kv;
    double sc = 1.0 / sqrt((double)e->head_dim);
    // X = [rmsnorm_e(E) | rmsnorm_h(Hs)], then x = fc X
    dispatch(e, s->k_rmsg, args(e, "pppufuup", E, SW(e, MT_PRE_E), s->X, H, (double)e->eps, H, 2 * H, gate), c, 256);
    dispatch(e, s->k_rmsg, args(e, "pppufuup", Hs, SW(e, MT_PRE_H), s->X + H * 4, H, (double)e->eps, H, 2 * H, gate),
             c, 256);
    Tensor* t = s->t;
#define HEAD_MM(k, Xa, Ya, n, acc)                                                                               \
    do {                                                                                                         \
        const Tensor* tt = &t[k];                                                                                \
        uint64_t w_ = SW(e, k);                                                                                  \
        uint32_t nb_ = tt->cols / 32;                                                                            \
        dispatch(e, e->k_qx8, args(e, "ppppup", (Xa), e->x8, e->dx8, e->init8, (n) * nb_, gate),                \
                 ((n) * nb_ + 255) / 256, 256);                                                                  \
        for (uint32_t t0_ = 0; t0_ < (n); t0_ += 4) {                                                            \
            uint32_t c_ = (n) - t0_ < 4 ? (n) - t0_ : 4;                                                         \
            swar_chunk(e, tt, w_, swar_variant(e, tt, c_), c_, t0_, (Ya), (acc), gate);                          \
        }                                                                                                        \
    } while (0)
    HEAD_MM(MT_FC, s->X, s->x, c, 0);
    dispatch(e, s->k_rmsg, args(e, "pppufuup", s->x, SW(e, MT_ATTN_NORM), s->xn, H, (double)e->eps, H, H, gate), c, 256);
    HEAD_MM(MT_QKV, s->xn, e->pf_a, c, 0);
    for (uint32_t r = 0; r < c; r++) {
        uint64_t q = e->pf_a + (uint64_t)r * ld * 4;
        dispatch(e, e->k_qk_tq,
                 args(e, "pppppppuuufp", q, SW(e, MT_Q_NORM), SW(e, MT_K_NORM), e->rope, s->kc, s->vc, e->tq_tab, i0 + r,
                      e->n_heads, e->n_kv, (double)e->eps, s->tq_split),
                 G, 64);
    }
    for (uint32_t r = 0; r < c; r++) {
        uint64_t q = e->pf_a + (uint64_t)r * ld * 4, out = s->att + (uint64_t)r * nq * 4;
        uint32_t pos = i0 + r, blocks = pos / ATT_BLOCK + 1;
        dispatch(e, e->k_attn_tq,
                 args(e, "pppppuuufp", q, s->kc, s->vc, e->attn_part, e->tq_tab, pos, e->n_heads, e->n_kv, sc, s->tq_split),
                 blocks * e->n_kv, 256);
        dispatch(e, e->k_comb_tq, args(e, "pppuu", e->attn_part, out, e->tq_tab, e->n_heads, blocks), e->n_heads, 256);
    }
    uint64_t gatep = e->pf_a + (uint64_t)(e->n_heads + 2 * e->n_kv) * e->head_dim * 4;
    dispatch(e, e->k_sigr, args(e, "ppuuu", s->att, gatep, nq, ld, c), (c * nq + 255) / 256, 256);
    HEAD_MM(MT_O, s->att, s->x, c, 1);
    dispatch(e, s->k_rmsg, args(e, "pppufuup", s->x, SW(e, MT_MLP_NORM), s->xn, H, (double)e->eps, H, H, gate), c, 256);
    HEAD_MM(MT_GU, s->xn, e->pf_a, c, 0);
    dispatch(e, e->k_silur, args(e, "ppuu", e->pf_a, e->pf_h, e->inter, c), (c * e->inter + 255) / 256, 256);
    HEAD_MM(MT_DOWN, e->pf_h, s->x, c, 1);
    dispatch(e, s->k_rmsg, args(e, "pppufuup", s->x, SW(e, MT_NORM), s->O, H, (double)e->eps, H, H, gate), c, 256);
#undef HEAD_MM
}

static void draft_logits(Engine* e, uint64_t orow, uint32_t k, float inv_temp, uint32_t seed, double min_gap) {
    Spec* s = &g_spec;
    Tensor t = e->t[e->head_idx];
    t.rows = s->nd;
    uint64_t w = W(e, e->head_idx), q = s->Q + (uint64_t)k * s->nd * 4;
    uint32_t nb = t.cols / 32;
    dispatch(e, e->k_qx8, args(e, "ppppup", orow, e->x8, e->dx8, e->init8, nb, s->st), (nb + 255) / 256, 256);
    swar_chunk(e, &t, w, swar_variant(e, &t, 1), 1, 0, q, 0, s->st);
    dispatch(e, s->k_draft, args(e, "pufuuffp", q, s->nd, (double)inv_temp, seed, k, min_gap, (double)s->theta, s->st),
             1, 256);
}

static void draft_chain(Engine* e, uint32_t last, uint32_t i_last, float inv_temp, uint32_t seed, double min_gap,
                        int kmax) {
    Spec* s = &g_spec;
    uint64_t H = e->hidden;
    uint64_t orow = s->O + (uint64_t)last * H * 4;
    draft_logits(e, orow, 0, inv_temp, seed, min_gap);
    for (int k = 1; k < kmax; k++) {
        // the next pair: (output of the previous step, the token it proposed), at the next index; rows 0 of E / Hc+1
        dispatch(e, s->k_emb, args(e, "ppuupup", s->table, s->st, (uint32_t)(ST_D + k - 1), 0u, s->E, (uint32_t)H, s->st),
                 1, 256);
        dispatch(e, s->k_copyg, args(e, "ppup", orow, s->Hc + H * 4, (uint32_t)H, s->st), (uint32_t)(H / 256), 256);
        mtp_rows(e, s->E, s->Hc + H * 4, 1, i_last + k, s->st);
        orow = s->O;
        draft_logits(e, orow, (uint32_t)k, inv_temp, seed, min_gap);
    }
}

static void spec_prefill(Engine* e, uint64_t stage, uint32_t n, uint32_t pos0) {
    Spec* s = &g_spec;
    uint64_t H = e->hidden;
    s->drafted = 0;
    dispatch(e, e->k_rmsr, args(e, "pppuf", e->pf_x, W(e, 1), s->Hc + H * 4, (uint32_t)H, (double)e->eps), n, 256);
    if (pos0 < s->pbase) {   // (cannot happen: the conversation went back before the head started following it)
        s->on = 0;
        return;
    }
    pos0 -= s->pbase;   // (the head's index)
    uint32_t first = pos0 == 0 ? 1 : 0, c = n - first;
    if (c) {
        dispatch(e, e->k_copy, args(e, "ppu", stage + first * H * 4, s->E, (uint32_t)(c * H)), (uint32_t)(c * H / 256), 256);
        mtp_rows(e, s->E, s->Hc + first * H * 4, c, pos0 - 1 + first, 0);
    }
    dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)n * H * 4, s->Hc, (uint32_t)H), (uint32_t)(H / 256), 256);
}

static volatile uint32_t* ST(void) { return (volatile uint32_t*)(uintptr_t)g_spec.st; }

static int spec_draft(Engine* e, const uint32_t* rows, uint32_t c, uint32_t i0, int stage_last, float inv_temp,
                      uint32_t seed, int kmax) {
    Spec* s = &g_spec;
    uint64_t H = e->hidden;
    double min_gap = inv_temp > 0.0f ? 2.9957 / inv_temp : 0.0;
    volatile uint32_t* st = ST();
    st[ST_STOP] = 0, st[ST_K] = 0;
    __asm__ volatile("sfence" ::: "memory");
    begin(e);
    for (uint32_t r = 0; r < c; r++) {
        if (r == c - 1 && stage_last)
            dispatch(e, e->k_copy, args(e, "ppu", e->staging, s->E + (uint64_t)r * H * 4, (uint32_t)H), (uint32_t)(H / 256),
                     256);
        else
            dispatch(e, s->k_emb, args(e, "ppuupup", s->table, s->st, 0xFFFFu, rows[r], s->E + (uint64_t)r * H * 4,
                                       (uint32_t)H, (uint64_t)0), 1, 256);
    }
    mtp_rows(e, s->E, s->Hc, c, i0, 0);
    // the carry for a prompt that follows: h of the last pair
    dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)(c - 1) * H * 4, s->Hc, (uint32_t)H), (uint32_t)(H / 256),
             256);
    if (kmax > 0) {
        // (draft_chain uses Hc row 1 for the chained h: the carry in row 0 stays)
        draft_chain(e, c - 1, i0 + c - 1, inv_temp, seed, min_gap, kmax);
    } else {
        st[ST_STOP] = 1;
    }
    if (submit(e)) return -1;
    s->gpu_d += e->last_gpu_seconds;
    s->drafted = 1;
    return 0;
}

static int spec_verify(Engine* e, uint32_t tok, uint32_t pos, uint32_t K, float inv_temp, uint32_t seed) {
    Spec* s = &g_spec;
    uint32_t H = e->hidden, n = K + 1;
    uint64_t rowb = (uint64_t)H * 4;
    volatile uint32_t* st = ST();
    st[ST_K] = K;
    __asm__ volatile("sfence" ::: "memory");
    int32_t r0 = engine_row_of_fast(e, tok);
    int staged = r0 < 0 || (uint32_t)r0 >= s->nd;
    if (staged && fetch_row(e, tok, (float*)(uintptr_t)e->staging)) return -1;
    __asm__ volatile("sfence" ::: "memory");
    begin(e);
    if (staged)
        dispatch(e, e->k_copy, args(e, "ppu", e->staging, e->pf_x, H), H / 256, 256);
    else
        dispatch(e, s->k_emb, args(e, "ppuupup", s->table, s->st, 0xFFFFu, (uint32_t)r0, e->pf_x, H, (uint64_t)0), 1, 256);
    for (uint32_t i = 0; i < K; i++)
        dispatch(e, s->k_emb, args(e, "ppuupup", s->table, s->st, (uint32_t)(ST_D + i), 0u, e->pf_x + (i + 1) * rowb, H,
                                   (uint64_t)0), 1, 256);
    uint32_t li = 0;
    for (uint32_t i = 0; i < e->n_layers; i++) {
        uint32_t b = e->layer_base[i];
        int full = e->full_mask >> i & 1;
        uint32_t mlp = b + (full ? 6 : 8);
        uint64_t kc = e->kc[i], vc = e->vc[i];
        dispatch(e, e->k_rmsr, args(e, "pppuf", e->pf_x, W(e, b), e->pf_xn, H, (double)e->eps), n, 256);
        if (!full) {
            uint32_t ld = e->t[b + 2].rows;
            uint64_t raw = s->raw + (uint64_t)li * (SPEC_KMAX + 1) * e->conv_n * 4;
            uint64_t xs = s->xs + (uint64_t)li * (SPEC_KMAX + 1) * ld * 4;
            mmr(e, b + 2, e->pf_xn, e->pf_a, n, 0);
            dispatch(e, s->k_convv, args(e, "pppuuup", e->pf_a, W(e, b + 3), kc, (uint32_t)e->conv_n, ld, n, raw),
                     (uint32_t)(e->conv_n + 255) / 256, 256);
            dispatch(e, e->k_copy, args(e, "ppu", e->pf_a, xs, n * ld), (n * ld + 255) / 256, 256);
            dispatch(e, s->k_deltav,
                     args(e, "ppppppuufuupu", e->pf_a, W(e, b + 4), W(e, b + 5), vc, W(e, b + 6), e->pf_h, e->n_kh,
                          e->n_vh, (double)e->eps, ld, n, (uint64_t)0, 0u),
                     e->n_vh, 256);
            mmr(e, b + 7, e->pf_h, e->pf_x, n, 1);
            li++;
        } else {
            uint32_t ld = e->t[b + 4].rows, nq = e->n_heads * e->head_dim, G = e->n_heads + 2 * e->n_kv;
            double sc = 1.0 / sqrt((double)e->head_dim);
            mmr(e, b + 4, e->pf_xn, e->pf_a, n, 0);
            for (uint32_t r = 0; r < n; r++)
                dispatch(e, e->k_qk_tq,
                         args(e, "pppppppuuufp", e->pf_a + (uint64_t)r * ld * 4, W(e, b + 2), W(e, b + 3), e->rope, kc, vc,
                              e->tq_tab, pos + r, e->n_heads, e->n_kv, (double)e->eps, e->tq_split),
                         G, 64);
            for (uint32_t r = 0; r < n; r++) {
                uint64_t q = e->pf_a + (uint64_t)r * ld * 4, out = e->pf_h + (uint64_t)r * nq * 4;
                uint32_t p = pos + r, blocks = p / ATT_BLOCK + 1;
                dispatch(e, e->k_attn_tq,
                         args(e, "pppppuuufp", q, kc, vc, e->attn_part, e->tq_tab, p, e->n_heads, e->n_kv, sc, e->tq_split),
                         blocks * e->n_kv, 256);
                dispatch(e, e->k_comb_tq, args(e, "pppuu", e->attn_part, out, e->tq_tab, e->n_heads, blocks), e->n_heads,
                         256);
            }
            uint64_t gate = e->pf_a + (uint64_t)(e->n_heads + 2 * e->n_kv) * e->head_dim * 4;
            dispatch(e, e->k_sigr, args(e, "ppuuu", e->pf_h, gate, nq, ld, n), (n * nq + 255) / 256, 256);
            mmr(e, b + 5, e->pf_h, e->pf_x, n, 1);
        }
        dispatch(e, e->k_rmsr, args(e, "pppuf", e->pf_x, W(e, b + 1), e->pf_xn, H, (double)e->eps), n, 256);
        mmr(e, mlp, e->pf_xn, e->pf_a, n, 0);
        dispatch(e, e->k_silur, args(e, "ppuu", e->pf_a, e->pf_h, e->inter, n), (n * e->inter + 255) / 256, 256);
        mmr(e, mlp + 1, e->pf_h, e->pf_x, n, 1);
    }
    // final norm of every row (the head's h), logits of every row, acceptance
    dispatch(e, e->k_rmsr, args(e, "pppuf", e->pf_x, W(e, 1), s->Hc + rowb, H, (double)e->eps), n, 256);
    uint32_t npad = e->t[e->head_idx].rows;
    swar_mm(e, e->head_idx, s->Hc + rowb, s->L, n, 0, 0);
    double min_gap = inv_temp > 0.0f ? 2.9957 / inv_temp : 0.0;
    dispatch(e, s->k_accept,
             args(e, "puupuufufp", s->L, npad, e->vocab, s->Q, s->nd, s->nd, (double)inv_temp, seed, min_gap, s->st), 1,
             256);
    // commit: each DeltaNet state moved forward by the tokens kept
    li = 0;
    for (uint32_t i = 0; i < e->n_layers; i++) {
        if (e->full_mask >> i & 1) continue;
        uint32_t b = e->layer_base[i], ld = e->t[b + 2].rows;
        uint64_t raw = s->raw + (uint64_t)li * (SPEC_KMAX + 1) * e->conv_n * 4;
        uint64_t xs = s->xs + (uint64_t)li * (SPEC_KMAX + 1) * ld * 4;
        uint64_t cnt = s->st + ST_COMMIT * 4;
        dispatch(e, s->k_commit, args(e, "ppup", e->kc[i], raw, (uint32_t)e->conv_n, cnt), (uint32_t)(e->conv_n + 255) / 256,
                 256);
        dispatch(e, s->k_deltav,
                 args(e, "ppppppuufuupu", xs, W(e, b + 4), W(e, b + 5), e->vc[i], W(e, b + 6), (uint64_t)0, e->n_kh, e->n_vh,
                      (double)e->eps, ld, n, cnt, 1u),
                 e->n_vh, 256);
        li++;
    }
    if (submit(e)) return -1;
    s->gpu_v += e->last_gpu_seconds;
    return 0;
}

int engine_spec_step(Engine* e, uint32_t tok, int pos, float temperature, uint32_t seed, int max_new, uint32_t* out,
                     int* n_out, uint32_t* next) {
    Spec* s = &g_spec;
    float inv_temp = temperature > 0.0f ? 1.0f / temperature : 0.0f;
    double t0 = (double)sceKernelReadTsc() / e->tsc_freq;
    *n_out = 0;
    if (pos + 1 > (int)e->ctx_limit) {
        fail(e, "context full (%d tokens)", pos + 1);
        return -1;
    }
    uint32_t H = e->hidden;
    if ((uint32_t)pos <= s->pbase) {   // (nothing of the conversation in the head yet: one token the usual way)
        *n_out = 0;
        return engine_run(e, &tok, 1, pos, temperature, seed, next);
    }
    uint32_t hp = (uint32_t)pos - s->pbase;   // the head's index of pos
    if (!s->drafted) {   // the pair (carry, tok) first: the head and a draft
        int32_t r = engine_row_of_fast(e, tok);
        int stage_last = r < 0 || (uint32_t)r >= s->nd;
        if (stage_last && fetch_row(e, tok, (float*)(uintptr_t)e->staging)) return -1;
        uint32_t rr = (uint32_t)(r < 0 ? 0 : r);
        if (spec_draft(e, &rr, 1, hp - 1, stage_last, inv_temp, seed * 2654435761u + 17, s->kmax)) return -1;
    }
    volatile uint32_t* st = ST();
    uint32_t K = st[ST_STOP] && st[ST_K] == 0 ? 0 : st[ST_K];
    int room = (int)e->ctx_limit - pos - 1;
    if ((int)K > room) K = room < 0 ? 0 : (uint32_t)room;
    if ((int)K > max_new - 1) K = max_new > 1 ? (uint32_t)(max_new - 1) : 0;
    uint32_t d[SPEC_KMAX];
    for (uint32_t i = 0; i < K; i++) d[i] = st[ST_D + i];
    if (spec_verify(e, tok, (uint32_t)pos, K, inv_temp, seed)) return -1;
    uint32_t j = st[ST_J], nx = st[ST_NEXT];
    if (j > K || nx >= e->vocab) {
        fail(e, "spec: acceptance gave j %u next %u", j, nx);
        return -1;
    }
    for (uint32_t i = 0; i < j; i++) out[i] = engine_token_of(e, d[i]);
    *n_out = (int)j;
    *next = engine_token_of(e, nx);
    e->last_row = nx;
    s->cycles++, s->proposed += K, s->kept += j, s->tokens += j + 1;
    // the head over the new pairs (h_pos+r, x_pos+r+1), r = 0..j (the last with the token just drawn), and a draft
    int stop = 0;
    for (int i = 0; i < 4; i++) stop |= s->stop_rows[i] == nx;
    if (stop) {
        // (the turn or the reasoning ends: no draft. The head still gets the pairs of the drafts kept, (h_pos+r,
        // d_r+1) at index pos + r, so that its cache has no hole there; the carry is h at pos + j, for what comes next)
        begin(e);
        for (uint32_t r = 0; r < j; r++)
            dispatch(e, s->k_emb, args(e, "ppuupup", s->table, s->st, 0xFFFFu, d[r], s->E + (uint64_t)r * H * 4, H,
                                       (uint64_t)0), 1, 256);
        if (j) mtp_rows(e, s->E, s->Hc + (uint64_t)H * 4, j, hp, 0);
        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)(j + 1) * H * 4, s->Hc, H), H / 256, 256);
        if (submit(e)) return -1;
        s->drafted = 0;
    } else {
        uint32_t rows[SPEC_KMAX + 1];
        for (uint32_t i = 0; i < j; i++) rows[i] = d[i];
        rows[j] = nx;
        int stage_last = nx >= s->nd;
        if (stage_last && fetch_row(e, *next, (float*)(uintptr_t)e->staging)) return -1;
        // Hc rows 1..j+1 are the h's of positions pos..pos+j: shift them to rows 0..j for spec_draft
        begin(e);
        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)H * 4, s->X, (j + 1) * H), (j + 1) * H / 256, 256);
        dispatch(e, e->k_copy, args(e, "ppu", s->X, s->Hc, (j + 1) * H), (j + 1) * H / 256, 256);
        if (submit(e)) return -1;
        if (spec_draft(e, rows, j + 1, hp, stage_last, inv_temp, seed * 2654435761u + 17, s->kmax)) return -1;
    }
    s->wall += (double)sceKernelReadTsc() / e->tsc_freq - t0;
    e->last_gpu_seconds = 0;
    return 0;
}
