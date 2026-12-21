// SPDX-License-Identifier: GPL-3.0-only
#pragma once

struct BranchPoint {
    const int pos;
    std::vector<Delta> delta;
    const Conv conv;
    const loyal_history history;
    float tails[10][LOYAL_INDEX_GROUP-1][LOYAL_INDEX_WIDTH];
    size_t bytes=0;
    explicit BranchPoint(Model &m):pos(m.position),conv(m.ple.conv),history(m.ple.history) {
        bytes=sizeof(*this)+conv.history.size()*sizeof(float);
        delta.reserve(m.delta.size());
        for (auto &d:m.delta) {
            m.pool.gate.check();
            delta.push_back(d);
            bytes+=sizeof(Delta)+(d.state.size()+d.conv.history.size())*sizeof(float);
        }
        require(m.attention.size()==10 && bytes<66*MiB,"branch point budget");
        for (size_t j=0;j<m.attention.size();++j) {
            auto &index=m.attention[j].index;
            static_assert(sizeof(tails[j])==sizeof(index.tail));
            require(index.count==uint32_t(pos),"branch prefix count");
            memcpy(tails[j],index.tail,sizeof(index.tail));
        }
    }

    void reset(Model &m) const {
        // Appends never change earlier KV or completed four-token keys.
        // Old suffix entries become unreachable when we rewind both cursors.
        // A partially built group and all recurrent state can be overwritten.
        require(m.position>=pos && m.delta.size()==delta.size(),"branch rewind");
        for (size_t j=0;j<m.attention.size();++j) {
            auto &index=m.attention[j].index;
            require(index.count==uint32_t(m.position),"branch suffix count");
            memcpy(index.tail,tails[j],sizeof(index.tail));
            index.count=pos;
        }
        for (size_t j=0;j<m.delta.size();++j) {
            m.pool.gate.check();
            m.delta[j]=delta[j];
        }
        m.ple.conv=conv;
        m.ple.history=history;
        m.position=pos;
    }
};
