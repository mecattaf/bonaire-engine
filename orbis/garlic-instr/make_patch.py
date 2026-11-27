#!/usr/bin/env python3
"""Regenerate the reviewable patch against the exact Garlic Server donor."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from engines.qwen35.tests.extract_donor import function

PIN = "0dbdb782c57c2e686d8e2320cbd1dc78231a48ee"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    root = a.donor.resolve()
    if subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != PIN:
        p.error("wrong donor revision")
    if subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True):
        p.error("patch generation requires a clean disposable donor checkout")
    def edit(name, replacements):
        path = root / name
        raw = path.read_bytes()
        crlf = raw.count(b"\r\n") > raw.count(b"\n") // 2
        s = raw.decode().replace("\r\n", "\n")
        for old, new in replacements:
            if s.count(old) != 1:
                raise RuntimeError("expected one source anchor in " + name + ": " + repr(old[:100]))
            s = s.replace(old, new, 1)
        path.write_bytes(s.replace("\n", "\r\n").encode() if crlf else s.encode())
    def edit_function(name, symbol, replacements):
        path=root/name
        raw=path.read_bytes(); crlf=raw.count(b"\r\n")>raw.count(b"\n")//2
        text=raw.decode().replace("\r\n","\n")
        original=function(text,symbol); changed=original
        for old,new in replacements:
            if changed.count(old)!=1:raise RuntimeError("ambiguous function anchor: "+symbol+" "+repr(old[:80]))
            changed=changed.replace(old,new,1)
        text=text.replace(original,changed,1)
        path.write_bytes(text.replace("\n","\r\n").encode() if crlf else text.encode())
    edit("chat/api.c", [
        ('#include "api.h"', '#include "api.h"\n#include "garlic_instr.h"'),
        ('''    if (req->body_len < 28 || memcmp(req->body, "GRW1", 4)) return 0;
    uint32_t h[6];
    memcpy(h, req->body + 4, sizeof(h));
    uint64_t need = 28 + 4ull * h[4] + 4ull * h[0];
    return h[0] > 0 && h[0] <= 65536 && h[4] <= 64 && need == req->body_len;''',
         '''    GarlicInstrRequest r;
    return garlic_instr_parse(req->body, req->body_len, &r);''')])
    edit("chat/engine.h", [
        ('int spec_kmax(int k);', 'int spec_kmax(int k);\nint spec_instr_ready(void);\nint spec_instr_metrics(void);')])
    edit("chat/engine.c", [
        ('#include "engine.h"', '#include "engine.h"\n#include "garlic_instr.h"'),
        ('    if (e->tq && e->tq16) e->max_seq = 2 * 8192;',
         '''    if (e->tq && e->tq16) e->max_seq = 2 * 8192;
    e->max_seq = garlic_instr_max_seq(e->max_seq);
    if (!e->max_seq) { fail(e, "invalid instrumentation max_seq override"); return -1; }'''),
        ('    sceKernelDebugOutText(0, "[ps4ai] model loaded\\n");',
         '''    sceKernelDebugOutText(0, "[ps4ai] model loaded\\n");
    {
        char pin_path[256];
        asset_path(pin_path, sizeof(pin_path), dir, "kernels.bin"); garlic_instr_file("kernels.bin", pin_path);
        asset_path(pin_path, sizeof(pin_path), dir, "model.idx"); garlic_instr_file("model.idx", pin_path);
        asset_path(pin_path, sizeof(pin_path), dir, "mtp.idx"); garlic_instr_file("mtp.idx", pin_path);
        garlic_instr_file("weights", e->weights_path);
    }'''),
        ('    e->last_gpu_seconds = (double)(e->stamps[1] - e->stamps[0]) / 100.0e6;   // GPU timestamps tick at 100 MHz',
         '''    e->last_gpu_seconds = (double)(e->stamps[1] - e->stamps[0]) / 100.0e6;   // GPU timestamps tick at 100 MHz
    garlic_instr_gpu(e->last_gpu_seconds);'''),
        ('''        *next = engine_token_of(e, e->last_row);
        return 0;
    }
    for (int i0 = 0; i0 < n; i0 += STEPS_PER_SUBMIT)''',
         '''        *next = engine_token_of(e, e->last_row);
        if (garlic_instr_row((uint32_t)(pos0+n-1), (const float*)(uintptr_t)e->logits, e->vocab, e->ids)) {
            fail(e, "instrumentation logit capture failed"); return -1;
        }
        return 0;
    }
    for (int i0 = 0; i0 < n; i0 += STEPS_PER_SUBMIT)'''),
        ('''    *next = engine_token_of(e, e->last_row);
    return 0;
}

// For each matrix shape''',
         '''    *next = engine_token_of(e, e->last_row);
    if (garlic_instr_row((uint32_t)(pos0+n-1), (const float*)(uintptr_t)e->logits, e->vocab, e->ids)) {
        fail(e, "instrumentation logit capture failed"); return -1;
    }
    return 0;
}

// For each matrix shape''')])
    edit("chat/engine_spec.inc", [
        ('    s->base = base, s->size = size;', '    garlic_instr_file("mtp_weights", s->path);\n    s->base = base, s->size = size;'),
        ('int spec_active(const Engine* e) { (void)e; return g_spec.ready && g_spec.on && g_spec.kmax > 0; }',
         '''int spec_active(const Engine* e) { (void)e; return g_spec.ready && g_spec.on && g_spec.kmax > 0; }
int spec_instr_ready(void) { return g_spec.ready; }
int spec_instr_metrics(void) { return garlic_instr_metrics(g_spec.cycles,g_spec.proposed,g_spec.kept); }'''),
        ('''    for (uint32_t i = 0; i < j; i++) out[i] = engine_token_of(e, d[i]);''',
         '''    for (uint32_t r = 0; r <= j; r++) {
        uint32_t stride = e->t[e->head_idx].rows;
        if (garlic_instr_row((uint32_t)pos+r, (const float*)(uintptr_t)(s->L+(uint64_t)r*stride*4), e->vocab, e->ids)) {
            fail(e, "instrumentation MTP logit capture failed"); return -1;
        }
    }
    for (uint32_t i = 0; i < j; i++) out[i] = engine_token_of(e, d[i]);''')])
    edit("chat/main.c", [
        ('#include "engine.h"', '#include "engine.h"\n#include "garlic_instr.h"'),
        ('    int r = sceKernelGetSystemSwVersion(&v);',
         '    int r = sceKernelGetSystemSwVersion(&v);\n    garlic_instr_firmware((uint32_t)v.Version, r == 0);')])
    edit("chat/api_run.inc", [
        ('''    const uint8_t* b = (const uint8_t*)job->body;
    uint32_t h[6];
    memcpy(h, b + 4, sizeof(h));
    int n = (int)h[0], max_new = (int)h[1], n_stop = (int)h[4], no_cache = h[5] & 1;
    float temperature;
    memcpy(&temperature, &h[2], 4);
    uint32_t rseed = h[3];
    uint32_t stops[64];
    memcpy(stops, b + 28, 4ull * n_stop);
    const uint32_t* toks = (const uint32_t*)(b + 28 + 4 * n_stop);   // (body is malloc'd: aligned)''',
         '''    GarlicInstrRequest ir;
    if (!garlic_instr_parse(job->body, job->body_len, &ir)) return;
    int n=(int)ir.n, max_new=(int)ir.max_new, n_stop=(int)ir.n_stop, no_cache=ir.flags & GI_NO_CACHE;
    float temperature=ir.temperature;
    uint32_t rseed=ir.seed, stops[64];
    for (int i=0;i<n_stop;i++) stops[i]=garlic_instr_u32(ir.stops+4*i);
    const uint32_t* toks=(const uint32_t*)ir.tokens;'''),
        ('    // how much of the prompt the engine has read already',
         '''    if (eng.maple && (ir.flags & GI_EXT)) { raw_line(fd,"e unsupported BGI1 is Qwen control only\\n"); return; }
#ifdef GARLIC_SPEC
    if (garlic_instr_begin(&ir,fd,eng.max_seq,spec_instr_ready())) return;
    int instr_old_k=spec_kmax(-1);
    if (ir.flags & GI_MTP_OFF) spec_kmax(0);
    if (ir.flags & GI_MTP_ON) spec_kmax(instr_old_k>0 ? instr_old_k : eng.neo ? 3 : 2);
    if (ir.flags & GI_EXT) spec_stats_reset();
#else
    if (garlic_instr_begin(&ir,fd,eng.max_seq,0)) return;
#endif
    if (ir.flags & (GI_MTP_OFF|GI_MTP_ON)) raw_invalidate();
    // how much of the prompt the engine has read already'''),
        ('''        raw_invalidate();
        api_chat_end();
        return;
    }
    pos = n;''',
         '''        raw_invalidate();
        api_chat_end();
#ifdef GARLIC_SPEC
        spec_kmax(instr_old_k);
#endif
        garlic_instr_end();
        return;
    }
    pos = n;'''),
        ('        if (is_stop) {   // (the stop token is sent, not read: the next prompt may go on with it)',
         '        if (!(ir.flags & GI_NO_STOPS) && is_stop) {   // instrumentation may suppress all stop tokens'),
        ('''    if (error) {
        snprintf(line, sizeof(line), "e %s\\n", eng.error);
        raw_invalidate();
    } else {''',
         '''#ifdef GARLIC_SPEC
    if (ir.flags & GI_EXT) spec_instr_metrics();
    spec_kmax(instr_old_k);
#else
    if (ir.flags & GI_EXT) garlic_instr_metrics(0,0,0);
#endif
    garlic_instr_end();
    if (error) {
        snprintf(line, sizeof(line), "e %s\\n", eng.error);
        raw_invalidate();
    } else {''')])
    # Profile-only extension. No profile memory allocation, EOP packet or altered
    # dispatch byte is emitted when GI_PROFILE is clear.
    edit("chat/engine.h",[
        ('    uint64_t mem_size, next;', '    uint64_t mem_size, next;\n    uint64_t instr_profile_top, instr_profile_va;\n    int instr_profile_pending;'),
        ('int spec_instr_metrics(void);', 'int spec_instr_metrics(void);\nint engine_instr_profile_idle(const Engine* e);\nvolatile uint64_t* engine_instr_profile_open(Engine* e);\nvoid engine_instr_profile_close(Engine* e);')])
    edit_function("chat/engine.c","engine_init",[
        ('    e->pf_rows = e->neo ? 64 : PF_ROWS;', '    e->pf_rows = e->neo ? 64 : PF_ROWS;\n    garlic_instr_submission_cap(e->pf_rows > STEPS_PER_SUBMIT ? e->pf_rows : STEPS_PER_SUBMIT);'),
        ('    engine_reset(e);', '    garlic_instr_kv(e->tq,e->tq16,e->tq_split!=0,e->qwen35);\n    engine_reset(e);')])
    edit_function("chat/engine.c","dispatch",[
        ('    uint32_t pgm[2] =', '''    uint64_t profile_stamp=garlic_instr_profile_dispatch(k->name,groups,threads);
    if ((garlic_instr_flags() & GI_PROFILE) && !profile_stamp) return;
    if (profile_stamp) eop(e,EV_BOTTOM_OF_PIPE_TS,profile_stamp,3,0);
    uint32_t pgm[2] ='''),
        ('    acquire(e, COHER_TCL1_KCACHE);   // ...and drop stale L1 / scalar cache lines before the next one',
         '    acquire(e, COHER_TCL1_KCACHE);   // ...and drop stale L1 / scalar cache lines before the next one\n    if (profile_stamp) eop(e,EV_BOTTOM_OF_PIPE_TS,profile_stamp+8,3,0);')])
    edit_function("chat/engine.c","begin",[
        ('    e->ndw = 0;', '    garlic_instr_profile_submission();\n    e->ndw = 0;')])
    edit_function("chat/engine.c","submit_go",[
        ('    eop(e, EV_CACHE_FLUSH_AND_INV_TS,', '''    if (garlic_instr_profile_error()) { fail(e,"instrumentation profile capacity or state error"); return -1; }
    eop(e, EV_CACHE_FLUSH_AND_INV_TS,'''),
        ('    sceGnmSubmitDone();', '    sceGnmSubmitDone();\n    if (garlic_instr_flags() & GI_PROFILE) e->instr_profile_pending=1;')])
    edit_function("chat/engine.c","submit_wait",[
        ('    e->last_gpu_seconds =', '    e->instr_profile_pending=0;\n    if (garlic_instr_profile_flush()) { fail(e,"instrumentation profile capture failed"); return -1; }\n    e->last_gpu_seconds =')])
    edit_function("chat/engine.c","swar_chunk",[
        ('    uint32_t nb =', '''    GarlicInstrContext profile_saved=garlic_instr_context_get();
    garlic_instr_context(profile_saved.layer,profile_saved.position+t0,c,profile_saved.phase);
    uint32_t nb ='''),
        ('(c * t->rows + 255) / 256, 256);', '(c * t->rows + 255) / 256, 256);\n    garlic_instr_context_restore(profile_saved);')])
    edit_function("chat/engine.c","step",[
        ('    if (e->cpu_embed) {', '    garlic_instr_context(-1,pos,1,"decode");\n    if (e->cpu_embed) {'),
        ('    for (uint32_t i = 0; i < e->n_layers; i++) {', '    for (uint32_t i = 0; i < e->n_layers; i++) {\n        garlic_instr_context((int32_t)i,pos,1,"decode");'),
        ('    if (sample) {', '    if (sample) {\n        garlic_instr_context(-1,pos,1,"decode");')])
    edit_function("chat/engine.c","prefill",[
        ('    uint32_t H =', '    garlic_instr_context(-1,pos0,n,"prefill");\n    uint32_t H ='),
        ('        for (uint32_t r = 0; r < n; r++)\n            dispatch(e, e->k_embed,', '        for (uint32_t r = 0; r < n; r++) {\n            garlic_instr_context(-1,pos0+r,1,"prefill");\n            dispatch(e, e->k_embed,'),
        ('e->pf_x + (uint64_t)r * H * 4, H), 1, 256);', 'e->pf_x + (uint64_t)r * H * 4, H), 1, 256);\n        }'),
        ('    for (uint32_t i = 0; i < e->n_layers; i++) {', '    for (uint32_t i = 0; i < e->n_layers; i++) {\n        garlic_instr_context((int32_t)i,pos0,n,"prefill");'),
        ('                uint64_t q = e->pf_a + (uint64_t)r * ld * 4;', '                garlic_instr_context((int32_t)i,pos0+r,1,"prefill");\n                uint64_t q = e->pf_a + (uint64_t)r * ld * 4;'),
        ('                uint32_t pos = pos0 + r, blocks = pos / ATT_BLOCK + 1;', '                uint32_t pos = pos0 + r, blocks = pos / ATT_BLOCK + 1;\n                garlic_instr_context((int32_t)i,pos,1,"prefill");'),
        ('            uint64_t gate =', '            garlic_instr_context((int32_t)i,pos0,n,"prefill");\n            uint64_t gate ='),
        ('    if (sample) {', '    if (sample) {\n        garlic_instr_context(-1,pos0+n-1,1,"prefill");')])
    edit_function("chat/engine.c","engine_state_copy",[
        ('    begin(e);', '    if (e->instr_profile_pending) { fail(e,"pending profile submission"); return -1; }\n    garlic_instr_context(-1,0,0,"state-copy");\n    begin(e);'),
        ('        const uint64_t part[2][2]', '        garlic_instr_context((int32_t)i,0,0,"state-copy");\n        const uint64_t part[2][2]'),
        ('#ifdef GARLIC_SPEC\n    if (spec_carry())', '    garlic_instr_context(-1,0,0,"state-copy");\n#ifdef GARLIC_SPEC\n    if (spec_carry())')])
    edit_function("chat/engine.c","engine_run",[
        ('    if (e->maple)', '    if (e->instr_profile_pending) { fail(e,"pending profile submission"); return -1; }\n    if (e->maple)')])
    edit_function("chat/engine.c","engine_reset",[
        ('    if (e->maple)', '    if (e->instr_profile_pending) return;\n    if (e->maple)')])
    edit_function("chat/engine_spec.inc","spec_prefill",[
        ('    Spec* s =', '    garlic_instr_context(-1,pos0,n,"mtp-prefill");\n    Spec* s =')])
    edit_function("chat/engine_spec.inc","mtp_rows",[
        ('    Spec* s = &g_spec;', '''    Spec* s = &g_spec;
    GarlicInstrContext profile_saved=garlic_instr_context_get();
    uint32_t profile_position=i0+s->pbase;
    garlic_instr_context((int32_t)e->n_layers,profile_position,c,profile_saved.phase);'''),
        ('        uint64_t q = e->pf_a + (uint64_t)r * ld * 4;', '        garlic_instr_context((int32_t)e->n_layers,profile_position+r,1,profile_saved.phase);\n        uint64_t q = e->pf_a + (uint64_t)r * ld * 4;'),
        ('        uint32_t pos = i0 + r, blocks = pos / ATT_BLOCK + 1;', '        uint32_t pos = i0 + r, blocks = pos / ATT_BLOCK + 1;\n        garlic_instr_context((int32_t)e->n_layers,profile_position+r,1,profile_saved.phase);'),
        ('    uint64_t gatep =', '    garlic_instr_context((int32_t)e->n_layers,profile_position,c,profile_saved.phase);\n    uint64_t gatep ='),
        ('#undef HEAD_MM', '#undef HEAD_MM\n    garlic_instr_context_restore(profile_saved);')])
    edit_function("chat/engine_spec.inc","spec_verify",[
        ('    begin(e);', '    garlic_instr_context(-1,pos,1,"mtp-verify");\n    begin(e);'),
        ('    for (uint32_t i = 0; i < K; i++)\n        dispatch(e, s->k_emb,', '    for (uint32_t i = 0; i < K; i++) {\n        garlic_instr_context(-1,pos+1+i,1,"mtp-verify");\n        dispatch(e, s->k_emb,'),
        ('(uint64_t)0), 1, 256);\n    uint32_t li = 0;', '(uint64_t)0), 1, 256);\n    }\n    uint32_t li = 0;'),
        ('    for (uint32_t i = 0; i < e->n_layers; i++) {\n        uint32_t b =', '    for (uint32_t i = 0; i < e->n_layers; i++) {\n        garlic_instr_context((int32_t)i,pos,n,"mtp-verify");\n        uint32_t b ='),
        ('            for (uint32_t r = 0; r < n; r++)\n                dispatch(e, e->k_qk_tq,', '            for (uint32_t r = 0; r < n; r++) {\n                garlic_instr_context((int32_t)i,pos+r,1,"mtp-verify");\n                dispatch(e, e->k_qk_tq,'),
        ('                         G, 64);', '                         G, 64);\n            }'),
        ('                uint32_t p = pos + r, blocks = p / ATT_BLOCK + 1;', '                uint32_t p = pos + r, blocks = p / ATT_BLOCK + 1;\n                garlic_instr_context((int32_t)i,p,1,"mtp-verify");'),
        ('            uint64_t gate =', '            garlic_instr_context((int32_t)i,pos,n,"mtp-verify");\n            uint64_t gate ='),
        ('    // final norm of every row', '    garlic_instr_context(-1,pos,n,"mtp-verify");\n    // final norm of every row'),
        ('        if (e->full_mask >> i & 1) continue;', '        if (e->full_mask >> i & 1) continue;\n        garlic_instr_context((int32_t)i,pos,n,"mtp-commit");')])
    edit_function("chat/engine_spec.inc","spec_draft",[
        ('    begin(e);', '    garlic_instr_context(-1,i0+s->pbase+1,c,"mtp-draft");\n    begin(e);'),
        ('    for (uint32_t r = 0; r < c; r++) {', '    for (uint32_t r = 0; r < c; r++) {\n        garlic_instr_context(-1,i0+s->pbase+1+r,1,"mtp-draft");'),
        ('    mtp_rows(e, s->E, s->Hc, c, i0, 0);', '    garlic_instr_context(-1,i0+s->pbase,c,"mtp-draft");\n    mtp_rows(e, s->E, s->Hc, c, i0, 0);'),
        ('    // the carry for a prompt that follows: h of the last pair', '    garlic_instr_context(-1,i0+s->pbase+c-1,1,"mtp-carry");\n    // the carry for a prompt that follows: h of the last pair')])
    edit_function("chat/engine_spec.inc","engine_spec_step",[
        ('    Spec* s =', '    if (e->instr_profile_pending) { fail(e,"pending profile submission"); return -1; }\n    Spec* s ='),
        ('        begin(e);\n        for (uint32_t r = 0; r < j; r++)\n            dispatch(e, s->k_emb,', '        garlic_instr_context(-1,(uint32_t)pos+1,j,"mtp-carry");\n        begin(e);\n        for (uint32_t r = 0; r < j; r++) {\n            garlic_instr_context(-1,(uint32_t)pos+1+r,1,"mtp-carry");\n            dispatch(e, s->k_emb,'),
        ('(uint64_t)0), 1, 256);\n        if (j) mtp_rows', '(uint64_t)0), 1, 256);\n        }\n        garlic_instr_context(-1,(uint32_t)pos,j,"mtp-carry");\n        if (j) mtp_rows'),
        ('        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)(j + 1)', '        garlic_instr_context(-1,(uint32_t)pos+j,1,"mtp-carry");\n        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)(j + 1)'),
        ('        begin(e);\n        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)H', '        garlic_instr_context(-1,(uint32_t)pos,j+1,"mtp-carry");\n        begin(e);\n        dispatch(e, e->k_copy, args(e, "ppu", s->Hc + (uint64_t)H')])
    edit_function("chat/engine_spec.inc","draft_chain",[
        ('    draft_logits(e, orow, 0,', '    garlic_instr_context(-1,i_last+s->pbase,1,"mtp-draft");\n    draft_logits(e, orow, 0,'),
        ('        dispatch(e, s->k_emb,', '        garlic_instr_context(-1,i_last+(uint32_t)k+s->pbase+1,1,"mtp-draft");\n        dispatch(e, s->k_emb,'),
        ('        draft_logits(e, orow, (uint32_t)k,', '        garlic_instr_context(-1,i_last+(uint32_t)k+s->pbase,1,"mtp-draft");\n        draft_logits(e, orow, (uint32_t)k,')])
    edit("chat/api_run.inc",[
        ('    if (eng.maple &&', '    if (!engine_instr_profile_idle(&eng)) { raw_line(fd,"e pending profile submission; operator must stop\\n"); return; }\n    if (eng.maple &&'),
        ('#ifdef GARLIC_SPEC\n    if (garlic_instr_begin(&ir,fd,eng.max_seq,spec_instr_ready())) return;', '''    volatile uint64_t* profile_words=(ir.flags & GI_PROFILE) ? engine_instr_profile_open(&eng) : NULL;
#ifdef GARLIC_SPEC
    if (garlic_instr_begin(&ir,fd,eng.max_seq,spec_instr_ready(),profile_words)) { engine_instr_profile_close(&eng); return; }'''),
        ('    if (garlic_instr_begin(&ir,fd,eng.max_seq,0)) return;', '    if (garlic_instr_begin(&ir,fd,eng.max_seq,0,profile_words)) { engine_instr_profile_close(&eng); return; }'),
        ('        garlic_instr_end();\n        return;', '        garlic_instr_end();\n        engine_instr_profile_close(&eng);\n        return;'),
        ('    garlic_instr_end();\n    if (error)', '    garlic_instr_end();\n    engine_instr_profile_close(&eng);\n    if (error)')])
    with (root/"chat/engine.c").open("a",newline="") as output:
        output.write('''
/* Profile timestamp storage is borrowed only after prior fences completed.
 * A timed-out submission keeps its GPU storage reserved; later raw jobs refuse
 * entry until the operator has stopped and recovered the app. */
int engine_instr_profile_idle(const Engine* e) { return !e->instr_profile_pending; }
volatile uint64_t* engine_instr_profile_open(Engine* e) {
    if (e->instr_profile_pending || e->instr_profile_va) return NULL;
    e->instr_profile_top=e->next;
    e->instr_profile_va=gpu_alloc(e,GI_PROFILE_BYTES);
    if (!e->instr_profile_va) { e->next=e->instr_profile_top; return NULL; }
    return (volatile uint64_t*)(uintptr_t)e->instr_profile_va;
}
void engine_instr_profile_close(Engine* e) {
    if (e->instr_profile_va && !e->instr_profile_pending) {
        e->next=e->instr_profile_top; e->instr_profile_va=0;
    }
}
''')
    for source in (Path(__file__).parent / "overlay").glob("*.[ch]"):
        shutil.copy2(source, root / "chat" / source.name)
    subprocess.run(["git", "-C", str(root), "add", "-N", "chat"], check=True)
    diff = subprocess.check_output(["git", "-C", str(root), "diff", "--binary", "HEAD", "--", "chat"])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(diff)
    print(a.out)

if __name__ == "__main__": main()
