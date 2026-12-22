// SPDX-License-Identifier: GPL-3.0-only
// Each computation sees at most B consecutive positions.
// Earlier residuals can be discarded once all 40 layers have consumed them.
#pragma once
#if (!defined(PUPS_LAYER_LAB) && !defined(PUPS_LAYER_CANDIDATE)) || defined(PUPS_LOOP_PROBE) || \
    defined(PUPS_DSH_LORA) || defined(PUPS_MIXER_PROBE) || defined(PUPS_EFFORT_PROBE) || \
    defined(PUPS_PROFILE_LAB)
#error isolated layer-major prefill probe only
#endif

namespace layer_prefill {
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
static int group_width=1;
static uint64_t allowance() { return (12*group_width+8)*MiB; }

static void finish_group(Model &m,int layer,int end,std::vector<Row> &states,
                         RoutedGroup &group,const std::vector<Mix> &mixers) {
    auto projected=m.experts.run(layer,group.input,group.ids,group.prob,true,
                                 [&] { return std::move(group.shared); });
    size_t cursor=0;
    int start=end-int(mixers.size());
    for (const Mix &mix:mixers) {
        m.pool.gate.check();
        Row &x=states[start++];
        size_t next=cursor+x.size()/4;
        require(next<=projected.size(),"group scatter");
        mix.add(x,{projected.begin()+cursor,projected.begin()+next});
        finite(x);
        cursor=next;
    }
    require(cursor==projected.size(),"incomplete group scatter");
}
#endif
static uint64_t extra(int groups) {
    // Includes even the first chunk, its descriptor and an extra margin.
    return uint64_t(groups)*B*H*sizeof(float)+4*MiB
#ifdef PUPS_SWEEP_LAB
        // At most 512 packet + 192 sorting + 4 token bytes per ID.
        // Leave room for bookkeeping and round up to a whole MiB.
        + ((uint64_t(groups)*B*708+MiB-1)/MiB+1)*MiB
#endif
        ;
}

static Row run(Model &m,const std::vector<int> &ids,int width) {
    Gate &g=m.pool.gate;
    int length=int(ids.size());
    require(!m.position && m.prompt && length>0 && length<=LOYAL_INDEX_CONTEXT &&
            width>0 && width<=LOYAL_INDEX_CONTEXT/B,"layer prefill shape");
    for (int first=0;first<length;first+=width*B) {
        const int stop=std::min(first+width*B,length);
        const int chunks=(stop-first+B-1)/B;
        std::vector<Row> states(chunks);
        for (int j=0;j<chunks;j++) {
            g.budget();
            int pos=first+j*B;
            m.embed({ids.begin()+pos,ids.begin()+std::min(pos+B,stop)},states[j]);
        }
        for (int l=0;l<40;l++) {
            g.budget();
            string p="layers."+std::to_string(l)+".";
#ifdef PUPS_SWEEP_LAB
            Bytes packets;
            if (l==1) packets=m.ple.gather(ids.data()+first,stop-first);
#endif
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
            RoutedGroup group;
            std::vector<Mix> mixes;
            mixes.reserve(group_width);
#endif
            for (int j=0;j<chunks;j++) {
                g.check();
                int pos=first+j*B,n=std::min(B,stop-pos);
                m.position=pos;
                Row &x=states[j];
                if (l==1) {
#ifdef PUPS_SWEEP_LAB
                    const size_t offset=size_t(pos-first)*LOYAL_PACKET_BYTES;
                    require(offset+n*LOYAL_PACKET_BYTES<=packets.size(),"sweep packet range");
                    auto rows=Engram::unpack(packets.data()+offset,n);
#else
                    auto rows=m.ple.fetch({ids.begin()+pos,ids.begin()+pos+n});
#endif
                    g.check();
                    m.ple.add(m.w,x,rows,n);
                }
                auto before=bnr_monotonic_ns();
                Mix a(m.w,p+"attn_hyper_connection.",x.data(),n);
                if (l%4==3) {
                    a.add(x,m.attention[l/4].run(m.w,p+"self_attn.",a.blend,n,pos));
                    m.attention_ns+=bnr_monotonic_ns()-before;
                } else {
                    a.add(x,m.delta[l-l/4].run(m.w,p+"linear_attn.",a.blend,n));
                    m.delta_ns+=bnr_monotonic_ns()-before;
                }
                before=bnr_monotonic_ns();
#if defined(PUPS_GROUP_LAB) || defined(PUPS_GROUP_CANDIDATE)
                mixes.emplace_back(m.w,p+"mlp_hyper_connection.",x.data(),n);
                m.experts.gather=&group;
                m.mlp(p+"mlp.",mixes.back().blend,n,l);
                m.experts.gather=nullptr;
                if (int(mixes.size())==group_width || j+1==chunks) {
                    m.experts.cache.hold_layer=j+1<chunks;
                    finish_group(m,l,j+1,states,group,mixes);
                    mixes.clear();
                    group=RoutedGroup{};
                }
#else
                Mix mix(m.w,p+"mlp_hyper_connection.",x.data(),n);
                m.experts.cache.hold_layer=j+1<chunks;
                mix.add(x,m.mlp(p+"mlp.",mix.blend,n,l));
                finite(x);
#endif
                m.mlp_ns+=bnr_monotonic_ns()-before;
#ifdef PUPS_LAYER_LAB
                if (getenv("PUPS_LAYER_TRIP") && !l && !j) pups_test_hot();
#endif
                g.check();
            }
        }
        m.position=stop;
        g.budget();
        if (stop==length) {
            Row &last=states.back();
            auto before=bnr_monotonic_ns();
            Mix mix(m.w,"hyper_connection_mixer.",last.data()+last.size()-H,1,true);
            Row scores=m.w.project(m.w.tensors.at("head"),mix.blend.data(),D,1);
            finite(scores);
            m.head_ns+=bnr_monotonic_ns()-before;
#ifdef PUPS_RECYCLE_LAB
            require(!first,"recycle requires full-width prefill");
            g.budget();
            m.experts.cache.recycle(states);
#endif
            return scores;
        }
    }
    throw std::runtime_error("missing output");
}
} // namespace layer_prefill
