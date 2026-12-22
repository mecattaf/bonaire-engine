/* SPDX-License-Identifier: GPL-3.0-only */
static int prediction(const struct loyal_output *out, uint32_t best[5], bnr_error *e) {
    return top_five(out->logits, VOCAB, best) ? fail(e,10,"nonfinite pair scores") : 0;
}
static void print_prediction(const struct loyal_output *out, const uint32_t best[5]) {
    fputs("{\"top5\":[", stdout);
    for (unsigned j=0;j<5;j++) printf("%s%u",j?",":"",best[j]);
    fputs("],\"logits\":[", stdout);
    for (unsigned j=0;j<5;j++) printf("%s%.8g",j?",":"",out->logits[best[j]]);
    fputs("]}", stdout);
}

/* One head call per committed prediction. Greedy only, no action execution.
 * All scores are checked before any part of the group is published. */
static int generate_duo(struct owner *o,struct loyal_execution *run,
                        const uint32_t *tokens,unsigned n,bnr_error *e) {
    uint32_t seq[LOYAL_INDEX_CONTEXT+1];
    if (!n || n>o->positions || o->positions>LOYAL_INDEX_CONTEXT || !o->write_only)
        return fail(e,10,"invalid paired input");
    memcpy(seq,tokens,n*sizeof(*seq));
    struct draft_policy d={0};
    bne_executor *x=&o->arena.executor;
    const struct loyal_output *out=o->arena.buffers[LG_READ-1].bo->cpu;
    /* One immutable prompt and model per invocation. Take the snapshot
     * BEFORE the last known ID so the replay recomputes its scores. Save
     * and restore are measured separately from the grouped step timings. */
    const bool prefix=o->mode==PREFIX_REPLAY;
    if (prefix && (n<2 || !o->branch || !o->replay || o->positions-n>=MAX_OUTPUT))
        return fail(e,10,"invalid prefix transaction");
    bool replay=false;
    uint64_t save_ns=0;
    uint32_t first_ids[MAX_OUTPUT][5];
    float first_scores[MAX_OUTPUT][5];
    for (unsigned pos=0;pos<o->positions;) {
        if (prefix && pos==n-1 && !replay) {
            uint64_t before=bnr_monotonic_ns();
            int rc=loyal_branch_save(o->branch,e);
            if (rc) return rc;
            uint64_t after=bnr_monotonic_ns();
            if (!before || after<=before) return fail(e,20,"invalid save clock");
            save_ns=after-before;
        }
        uint64_t held,total;
        uint64_t start=timed_boundary(o,&held);
        if (!start) return fail(e,20,"invalid group clock");
        if (stop(o)) return fail(e,40,"governor stopped before group");
        uint64_t ticks=x->eop_ticks,submits=x->eop_count;
        bool head=pos+1>=n;
        bool feedback=pos>=n;
        bool room=pos+1<o->positions && loyal_duo_fits(pos);
        bool paired=room && pos+2<n;
        uint32_t ids[2]={seq[pos],paired?seq[pos+1]:UINT32_MAX};
        if (feedback && room && !d.rest) {
            if (o->mode==LOOKUP) ids[1]=lookup_next(seq,pos+1);
            if (o->mode==SYNTAX) ids[1]=syntax_next(seq+n,pos+1-n);
            if (o->mode==CHALLENGE && pos==n) ids[1]=0;
            paired=ids[1]!=UINT32_MAX;
        }
        bool offer=feedback && paired;
        uint32_t best[2][5]={{0}};
        unsigned rows=paired?2:1, evaluated=rows;
        int rc=0;
#ifndef LOYAL_TENTATIVE
        if (offer) rc=loyal_branch_save(o->branch,e);
#endif
        if (rc) return rc;
        /* Never queue across a mark or speculate on a third input. */
        const unsigned end=prefix ? n-1 : n;
        if (paired && !feedback)
            rc=loyal_host_group_prefetch(o->host,pos,ids,pos+2<end ? seq+pos+2 : NULL);
        else
            rc=loyal_host_prefetch(o->host,pos,ids[0],
                                   paired ? ids+1 : pos+1<end ? seq+pos+1 : NULL);
        if (rc) return fail(e,stop(o)?40:10,"group prefetch rejected");
#ifdef LOYAL_TENTATIVE
        if (offer)
            rc=loyal_verify_duo(run,pos,ids,&rows,e);
        else
#endif
        if (paired)
            rc=loyal_execute_duo(run,pos,ids,head,e);
        else
            rc=loyal_execute_one(run,pos,ids[0],head,e);
        if (rc) return rc;
        if (head && (rc=prediction(out,best[0],e))) return rc;
        if (offer) {
#ifndef LOYAL_TENTATIVE
            if (best[0][0]==ids[1]) {
                rc=loyal_branch_accept(o->branch,e);
            } else {
                /* Roll back before the input and replay only that input.
                 * Require full score parity on the corrected first row. */
                memcpy(o->replay,out[0].logits,sizeof(out[0].logits));
                rc=loyal_branch_restore(o->branch,e);
                if (!rc) rc=loyal_execute_one(run,pos,ids[0],true,e);
                if (!rc && memcmp(o->replay,out[0].logits,sizeof(out[0].logits)))
                    return fail(e,10,"paired first row drift on replay");
                rows=1;
                evaluated=3;
            }
            if (rc) return rc;
#endif
            if (rows!=(best[0][0]==ids[1]?2u:1u))
                return fail(e,10,"unverified draft length");
            if (rows==2 && (rc=prediction(out+1,best[1],e))) return rc;
        }
        if (o->session.committed!=pos+rows || o->session.in_flight || o->session.poisoned)
            return fail(e,10,"group retirement mismatch");
        if (stop(o)) return fail(e,40,"governor stopped during group");
        if (head)
            for (unsigned j=0;j<rows;j++) seq[pos+j+1]=best[j][0];
        if (prefix && head) {
            unsigned k=pos+1-n;
            if (rows!=1 || k>=MAX_OUTPUT) return fail(e,10,"prefix row accounting");
            if (!k) {
                if (replay && memcmp(o->replay,out->logits,sizeof(out->logits)))
                    return fail(e,10,"prefix frontier logits changed");
                if (!replay) memcpy(o->replay,out->logits,sizeof(out->logits));
            }
            for (unsigned j=0;j<5;j++) {
                float value=out->logits[best[0][j]];
                if (replay && (first_ids[k][j]!=best[0][j] ||
                               memcmp(&first_scores[k][j],&value,sizeof(value))))
                    return fail(e,10,"prefix continuation drift");
                first_ids[k][j]=best[0][j];
                first_scores[k][j]=value;
            }
        }
        uint64_t end_ns=timed_boundary(o,&total);
        if (end_ns<=start || total<held || total-held>end_ns-start)
            return fail(e,20,"inconsistent group clocks");
        uint64_t ns=end_ns-start;
        if (feedback) draft_observe(&d,offer,rows,ns);
        const struct loyal_io_stats *st=loyal_host_bank_stats(o->host);
        const struct loyal_transfers *tr=loyal_host_transfers(o->host);
        if (!tr || tr->gpu_reads) return fail(e,10,"write-only policy lost");
        printf("{\"position\":%u,\"rows\":%u,\"evaluated\":%u,\"input\":%u,\"second\":%u,"
               "\"step_ns\":%" PRIu64 ",\"expert_bytes\":%" PRIu64 ",\"page_bytes\":%" PRIu64
               ",\"gpu_execution\":true,\"console_qualified\":false,\"gpu_ticks\":%" PRIu64
               ",\"submissions\":%" PRIu64 ",\"hold_ns\":%" PRIu64 ",\"bank_ns\":%" PRIu64
               ",\"hits_gpu\":%" PRIu64 ",\"hits_host\":%" PRIu64 ",\"gpu_reads\":%" PRIu64
               ",\"gpu_writes\":%" PRIu64 ",\"predictions\":[",pos,rows,evaluated,ids[0],ids[1],
               ns,loyal_host_expert_bytes(o->host),loyal_host_page_bytes(o->host),
               x->eop_ticks-ticks,x->eop_count-submits,total-held,
               st->fetch_ns+st->verify_copy_ns+st->fused_ns,
               tr->gpu_hit,tr->host_hit,tr->gpu_reads,tr->gpu_writes);
        if (head) {
            print_prediction(out,best[0]);
            if (rows==2) { putchar(','); print_prediction(out+1,best[1]); }
        }
        puts("]}");
        if (fflush(stdout) || ferror(stdout)) return fail(e,20,"group output error");
        pos+=rows;
        if (prefix && !replay && pos==o->positions) {
            uint64_t before=bnr_monotonic_ns();
            rc=loyal_branch_restore(o->branch,e);
            if (rc) return rc;
            uint64_t after=bnr_monotonic_ns();
            if (!before || after<=before || o->session.committed!=n-1 ||
                o->session.poisoned || o->session.pending || o->session.in_flight ||
                memcmp(seq,tokens,n*sizeof(*seq)))
                return fail(e,10,"prefix restoration mismatch");
            pos=n-1;
            replay=true;
            memset(seq+n,0,(o->positions+1-n)*sizeof(*seq));
            printf("{\"stage\":\"prefix\",\"committed\":%u,\"save_ns\":%" PRIu64
                   ",\"restore_ns\":%" PRIu64 "}\n",pos,save_ns,after-before);
            if (fflush(stdout) || ferror(stdout)) return fail(e,20,"prefix output error");
        }
    }
    return 0;
}
