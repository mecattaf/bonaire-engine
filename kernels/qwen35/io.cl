/* SPDX-License-Identifier: GPL-3.0-or-later
 * Published PTQ1_0 embedding gather from Bonaire t1p tile64 storage.
 * Codec semantics: Prism 43f31f4 (MIT semantic donor), 128 weights/28 bytes.
 * The existing ifwht_4096 kernel applies D(Hx) after this exact row decode.
 * One group per supplied token, output one complete F32 embedding row.
 */
typedef unsigned int uint;
typedef unsigned long ulong;
typedef _Float16 half2v __attribute__((ext_vector_type(2)));
#define LID __builtin_amdgcn_workitem_id_x()
#define GID __builtin_amdgcn_workgroup_id_x()

kernel __attribute__((reqd_work_group_size(256,1,1)))
void ptq_embedding(global const uint *packed,global const uint *tokens,
                   global float *output,global uint *status,uint rows,uint columns) {
    uint tid=LID;
    if(!rows || (rows&63u) || !columns || (columns&127u)) {
        if(!tid)status[GID]=1;
        return;
    }
    uint token=tokens[GID];
    if(token>=rows) {
        if(!tid)status[GID]=1;
        return;
    }
    if(!tid)status[GID]=0;
    uint lane=token&63u,nb=columns>>7;
    global const uint *tile=packed+(ulong)(token>>6)*nb*448+lane;
    for(uint col=tid;col<columns;col+=256) {
        uint block=col>>7,i=col&127u,byte,level;
        if(i<80) { byte=i&15u;level=i>>4; }
        else if(i<120) { byte=16+((i-80)&7u);level=(i-80)>>3; }
        else { byte=24+((i-120)&1u);level=(i-120)>>1; }
        global const uint *q=tile+(ulong)block*448;
        uint encoded=(q[(byte>>2)*64]>>((byte&3u)*8))&255u;
        uint power=1;
        for(uint n=0;n<level;++n)power*=3u;
        uint trit=((((encoded*power)&255u)*3u)>>8);
        half2v scale=__builtin_astype(q[384],half2v);
        output[(ulong)GID*columns+col]=((float)trit-1.0f)*(float)scale.y;
    }
}
