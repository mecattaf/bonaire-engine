
/* SPDX-License-Identifier: GPL-3.0-only */
int garlic_instr_clock_event(const char* phase,const uint32_t loops[3],const uint64_t start[3],const uint64_t end[3],const uint64_t wall[3],const uint64_t sa[3],const uint64_t sb[3],unsigned complete,uint64_t tsc_hz) {
    if (complete!=3 || (strcmp(phase,"before") && strcmp(phase,"after"))) return -1;
    double eop_delta=(double)((end[2]-start[2])-(end[0]-start[0]));
    double tick_hz=eop_delta*1e9/(double)(wall[2]-wall[0]);
    double sclk=(double)((sb[2]-sa[2])-(sb[0]-sa[0]))*tick_hz/eop_delta/1e6;
    double chain=(double)(loops[2]-loops[0])*64*4*tick_hz/eop_delta/1e6;
    if (!(eop_delta>0) || !isfinite(tick_hz) || !isfinite(sclk) || !isfinite(chain)) return -1;
    char line[2500];int n=snprintf(line,sizeof(line),"k {\"phase\":\"%s\",\"kernel\":\"clock_chain\",\"bundle_sha256\":\"fcabd3b377c3dcdda3be23233270d5dc0b63cac4267a0181468c971459c877a5\",\"wall_clock\":\"tsc_calibrated_at_startup\",\"tsc_hz\":%llu,\"eop_hz_candidate\":%.9g,\"sclk_counter_mhz_candidate\":%.9g,\"sclk_chain_mhz_candidate\":%.9g,\"calibrated\":false,\"mclk_qualified\":false,\"samples\":[",phase,(unsigned long long)tsc_hz,tick_hz,sclk,chain);
    for(unsigned i=0;i<3;i++) n+=snprintf(line+n,sizeof(line)-(size_t)n,"%s{\"loops\":%u,\"dependent_adds\":%u,\"eop_start\":%llu,\"eop_end\":%llu,\"wall_ns\":%llu,\"s_memtime_start\":%llu,\"s_memtime_end\":%llu}",i?",":"",loops[i],loops[i]*64,(unsigned long long)start[i],(unsigned long long)end[i],(unsigned long long)wall[i],(unsigned long long)sa[i],(unsigned long long)sb[i]);
    if (n<0 || (size_t)n+4>sizeof(line)) return -1;
    strcpy(line+n,"]}\n");return emit(line);
}
