/* SPDX-License-Identifier: GPL-3.0-only
 * Used only while the same two-position session transition is in flight.
 * Resolve row 1 before returning to the owner. Never expose a mutable
 * journal or an intermediate frontier to a caller. */
static int journal_walk(struct pass *p, bne_stream_stats *stats, bnr_error *e) {
    const struct loyal_execution *r = p->run;
    bne_stream stream;
    bne_stream_options options = {r->max_submission_ns, r->wait_timeout_ns, 0, 0};
    int rc = bne_stream_init(&stream, &r->arena->executor, r->cost, &options, p->plan, e);
    if (rc) return rc;
    struct loyal_graph graph = {r->bindings, {bne_stream_emit, &stream}, NULL, NULL};
    rc = loyal_tentative_commit(&graph, p->position, e);
    if (!rc) rc = bne_stream_finish(&stream, e);
    if (rc) return rc;
    if (!stream.finished || stream.stats.calls != 61 || !stream.stats.submissions ||
        !idle(&r->arena->executor))
        return reject(e, BNR_GATE_FAILED, "Pups journal failed to retire");
    if (p->plan)
        *stats = stream.stats;
    else if (!matches(stats, &stream.stats))
        return reject(e, BNR_GATE_FAILED, "Pups journal changed after preflight");
    return 0;
}

static int resolve_journal(struct pass *p, uint32_t draft, unsigned *accepted_rows,
                           bne_stream_stats *stats, bnr_error *e) {
    const struct loyal_execution *r = p->run;
    bne_session *s = r->session;
    if (!ready(r) || !s->in_flight || s->pending != 2 || s->committed != p->position)
        return reject(e, BNR_GATE_FAILED, "Pups journal is not owned");
    const struct loyal_output *out = r->arena->buffers[LG_READ - 1].bo->cpu;
    /* Same finite-only, first-max tie rule as the scalar diagnostic. */
    unsigned best = 0;
    for (unsigned j = 0; j < 248320; j++) {
        if (!isfinite(out[0].logits[j]) || !isfinite(out[1].logits[j]))
            return reject(e, BNR_GATE_FAILED, "invalid tentative logits");
        if (out[0].logits[j] > out[0].logits[best]) best = j;
    }
    bool take = best == draft;
    int rc = r->qualify(r->ctx, r, p->position + 1, true, e);
    if (!rc && take) rc = journal_walk(p, stats, e);
    if (rc) return rc;
    if (!ready(r) || loyal_host_tentative_resolve(r->host, p->position, take))
        return reject(e, BNR_GATE_FAILED, "Pups journal host resolution failed");
    /* This is the only truncation. No row-1 recurrent writes occurred in
     * the rejected path and the index/history already point past row 0. */
    *accepted_rows = take ? 2 : 1;
    s->pending = *accepted_rows;
    return 0;
}
