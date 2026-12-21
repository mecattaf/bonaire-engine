/* Qwen4 text sparse attention for Loyal Pack of Pups v2.
 * Selector equations from HF Transformers 0012fdd5, Apache-2.0.
 * Scores stay FP32. Compile without fast-math or FP contraction. */
#include "index.h"

#include <math.h>
#include <string.h>

#if defined(__AVX__)
#include <immintrin.h>
#endif

enum {
    D = LOYAL_INDEX_WIDTH,
    H = LOYAL_INDEX_HEADS,
    G = LOYAL_INDEX_GROUP,
    N = LOYAL_INDEX_BUDGET / G
};

/* FP32(1 / FP32(1e7 ** (i/32))) as in the Qwen4 text RoPE donor.
 * The main head has width 256. Its first 64 rotary channels are shared
 * by the indexer, despite the latter's narrower 128-channel heads. */
static const float inv_freq[32] = {
    1.f, .60429638624f, .36517414451f, .22067339718f,
    .13335214555f, .080584213138f, .048696752638f, .029427273199f,
    .017782794312f, .010746078566f, .006493816618f, .0039241896011f,
    .0023713738192f, .0014330126578f, .00086596433539f, .00052329909522f,
    .00031622778624f, .00019109529967f, .00011547819304f, 6.9783054641e-5f,
    4.216965317e-5f, 2.5482966521e-5f, 1.5399264157e-5f, 9.3057205959e-6f,
    5.6234134718e-6f, 3.3982082641e-6f, 2.053524895e-6f, 1.2409377632e-6f,
    7.4989424093e-7f, 4.5315837838e-7f, 2.7384197665e-7f, 1.6548170834e-7f
};

static float sum8(const float *a) {
    return ((a[0]+a[1])+(a[2]+a[3])) + ((a[4]+a[5])+(a[6]+a[7]));
}

static int finite_row(const float *x, int n) {
    for (int i = 0; i < n; ++i) {
        if (!isfinite(x[i])) return 0;
    }
    return 1;
}

static int prepare(float *out, const float *in, const float *weight, int heads, size_t pos) {
    float c[32], s[32];
    for (int i = 0; i < 32; ++i) {
        const float angle = (float)pos * inv_freq[i];
        c[i] = cosf(angle);
        s[i] = sinf(angle);
    }
    for (int h = 0; h < heads; ++h, in += D, out += D) {
        float lanes[8] = {0};
        for (int i = 0; i < D; ++i) lanes[i % 8] += in[i] * in[i];
        const float var = sum8(lanes) / D;
        if (!isfinite(var)) return -1;
        const float inv = 1.f / sqrtf(var + 1e-6f);
        for (int i = 0; i < D; ++i) out[i] = in[i] * inv * (1.f + weight[i]);
        for (int i = 0; i < 32; ++i) {
            const float a = out[i], b = out[i+32];
            out[i] = a*c[i] - b*s[i];
            out[i+32] = a*s[i] + b*c[i];
        }
        if (!finite_row(out, D)) return -1;
    }
    return 0;
}

static int pool_key(const struct loyal_index *state, const float *last,
                    const float *norm, float *pooled) {
    float mean[D];
    for (int i = 0; i < D; ++i) {
        mean[i] = (state->tail[0][i] + state->tail[1][i] + state->tail[2][i] + last[i]) / G;
    }
    return prepare(pooled, mean, norm, 1, state->count - (G-1));
}

/* Reuse each eight-element key segment across the four query heads.
 * The scalar fallback preserves lane sums and horizontal reduction order. */
static float score_key(const float *q, const float *k) {
    float lane[H][8] = {{0}};
#if defined(__AVX__)
    __m256 sum[H];
    for (int h = 0; h < H; ++h) sum[h] = _mm256_setzero_ps();
    for (int i = 0; i < D; i += 8) {
        const __m256 key = _mm256_loadu_ps(k+i);
        for (int h = 0; h < H; ++h) {
            const __m256 query = _mm256_loadu_ps(q+h*D+i);
            sum[h] = _mm256_add_ps(sum[h], _mm256_mul_ps(query, key));
        }
    }
    for (int h = 0; h < H; ++h) _mm256_storeu_ps(lane[h], sum[h]);
#else
    for (int i = 0; i < D; ++i) {
        for (int h = 0; h < H; ++h) lane[h][i % 8] += q[h*D+i] * k[i];
    }
#endif
    float score = 0;
    for (int h = 0; h < H; ++h) {
        const float dot = sum8(lane[h]);
        if (!isfinite(dot)) return NAN;
        if (dot > 0) score += dot;
    }
    return score / sqrtf(D);
}

struct rank { float score; uint16_t group; };

static int worse(struct rank a, struct rank b) {
    return a.score < b.score || (a.score == b.score && a.group > b.group);
}

/* The root is the worst of the retained groups. Earlier IDs win ties. */
static void sift(struct rank *heap, int at, struct rank node) {
    while (2*at+1 < N) {
        int child = 2*at+1;
        if (child+1 < N && worse(heap[child+1], heap[child])) ++child;
        if (!worse(heap[child], node)) break;
        heap[at] = heap[child];
        at = child;
    }
    heap[at] = node;
}

static int select_groups(size_t count, const float *query, const float (*keys)[D],
                         const float *pending, uint16_t *ids, float *scores) {
    const int groups = (int)(count / G);
    struct rank heap[N];
    for (int g = 0; g < groups; ++g) {
        const float *row = pending && g+1 == groups ? pending : keys[g];
        struct rank r = {score_key(query, row), (uint16_t)g};
        if (!isfinite(r.score)) return -1;
        if (scores) scores[g] = r.score;
        if (groups <= N) continue;
        if (g < N) {
            heap[g] = r;
            if (g+1 == N) {
                for (int i = N/2; i-- > 0;) sift(heap, i, heap[i]);
            }
        } else if (worse(heap[0], r)) {
            sift(heap, 0, r);
        }
    }
    /* Restore causal order without sorting the scores. The incomplete
     * group contributes up to three more tokens outside the budget. */
    unsigned char keep[LOYAL_INDEX_CONTEXT/G] = {0};
    if (groups > N) {
        for (int i = 0; i < N; ++i) keep[heap[i].group] = 1;
    }
    int n = 0;
    for (int g = 0; g < groups; ++g) {
        if (groups > N && !keep[g]) continue;
        for (int j = 0; j < G; ++j) ids[n++] = (uint16_t)(g*G+j);
    }
    for (size_t t = groups*G; t < count; ++t) ids[n++] = (uint16_t)t;
    return n;
}

int loyal_index_select(size_t count, const float *query, const float *keys,
                       uint16_t *ids, float *scores) {
    if (!count || count > LOYAL_INDEX_CONTEXT || !query || (count >= G && !keys) ||
        !ids || !finite_row(query, H*D)) return -1;
    return select_groups(count, query, (const float (*)[D])keys, NULL, ids, scores);
}

int loyal_index_append(struct loyal_index *state, size_t position,
                       const float *qk, const float *q_norm,
                       const float *k_norm, uint16_t *ids) {
    if (!state || position != state->count || position >= LOYAL_INDEX_CONTEXT ||
        !qk || !q_norm || !k_norm || !ids || !finite_row(qk, (H+1)*D) ||
        !finite_row(q_norm, D) || !finite_row(k_norm, D)) return -1;
    const size_t tail = position % G;
    const int complete = tail == G-1;
    const float *key = qk + H*D;
    float pending[D];
    if (complete && pool_key(state, key, k_norm, pending)) return -1;
    int n;
    if (position < LOYAL_INDEX_MAX_IDS) {
        /* All complete groups and the entire tail are still visible. */
        n = (int)position+1;
        for (int i = 0; i < n; ++i) ids[i] = (uint16_t)i;
    } else {
        float query[H*D];
        if (prepare(query, qk, q_norm, H, position)) return -1;
        const struct loyal_index *view = state;
        n = select_groups(position+1, query, view->keys, complete ? pending : NULL, ids, NULL);
        if (n < 0) return -1;
    }
    if (complete) {
        memcpy(state->keys[position/G], pending, sizeof(pending));
        memset(state->tail, 0, sizeof(state->tail));
    } else {
        memcpy(state->tail[tail], key, D*sizeof(float));
    }
    ++state->count;
    return n;
}
