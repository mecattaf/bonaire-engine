// SPDX-License-Identifier: GPL-3.0-only
// Pinned LoyalAI v2 tokenizer. Offers are guesses only. They are never
// parsed as actions, emitted unverified or allowed to authorize anything.
#pragma once
#include <algorithm>
#include <vector>
namespace propose {
using Ids = std::vector<int>;
inline bool stop(int id) { return id==248044 || id==248046; }
constexpr int limit=8;

// Match only already-emitted IDs. No fields from an expected answer.
// The two opening tag continuations use only the public tool schema.
inline Ids tags(const Ids &out) {
    auto ends=[&](std::initializer_list<int> tail) {
        return tail.size()<=out.size() && std::equal(tail.begin(),tail.end(),out.end()-tail.size());
    };
    if (ends({248058})) return {198,27,1628}; // open function
    if (ends({248058,198,27,1628,86779})) // read, required file_path
        return {29,198,27,15704,57242,2551,29,198};
    if (ends({248058,198,27,1628,35931})) // grep, required pattern
        return {9699,29,198,27,15704,28,13927,29};
    if (ends({198,510,15704,29,198,510})) return {1628,29,198,248059};
    if (ends({198,510,15704,29,198,27})) return {15704,28};
    if (ends({198,510})) return {15704,29,198}; // closing parameter
    // Within a call, propose the closing tag only after an argument
    // line, never right after an opening tag or a closing angle bracket.
    if (out.size()>=2 && out.back()==198 && out[out.size()-2]!=29) {
        for (auto it=out.rbegin();it!=out.rend();++it) {
            if (*it==248059) break;
            if (*it==248058) return {510,15704,29,198};
        }
    }
    return {};
}

// Longest suffix, then most recent occurrence. Candidate bytes come
// from this request alone. No previous job or future result enters here.
inline Ids lookup(const Ids &prompt,const Ids &out) {
    Ids seq=prompt;
    seq.insert(seq.end(),out.begin(),out.end());
    int n=int(seq.size());
    for (int k=std::min(n-1,16);k>=3;--k)
        for (int i=n-1;i>=k;--i) {
            if (seq[i-1]!=seq.back() ||
                !std::equal(seq.end()-k,seq.end(),seq.begin()+i-k)) continue;
            Ids guess;
            for (int t=i;t<std::min(n,i+limit) && !stop(seq[t]);t++) guess.push_back(seq[t]);
            return guess;
        }
    return {};
}

inline Ids offer(int mode,const Ids &prompt,const Ids &out,int available) {
    Ids guess;
    if (mode==1) guess=tags(out);
    if (mode==2) guess=lookup(prompt,out);
    if (mode==3 && out.size()==1) guess={0,1,2,3}; // deliberate negative control
    if (mode==4 && out.size()==1) guess={198,27,0,1}; // reject after a valid prefix
    int keep=std::min(limit,std::max(0,available-1));
    if (int(guess.size())>keep) guess.resize(keep);
    return guess;
}
} // namespace propose
