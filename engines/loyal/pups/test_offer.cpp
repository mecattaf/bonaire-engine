// SPDX-License-Identifier: GPL-3.0-only
// Compile with any C++17 compiler. No model or console dependencies.
#include "propose.h"
#include <cstdio>
#include <cstdlib>

static void check(bool valid) {
    if (!valid) std::exit(1);
}

int main() {
    using namespace propose;
    Ids prompt={1,2,3,4,5,6,7,8,9,10,11,12,13,14};
    check(lookup(prompt,{2,3,4})==Ids({5,6,7,8,9,10,11,12}));
    check(lookup({1,2,3,4,7,2,3,4,8},{1,2,3,4})==Ids({7,2,3,4,8,1,2,3}));
    check(lookup({1,2,3,4,7,2,3,4,8,248046},{2,3,4})==Ids({8}));
    check(lookup({1,2,3,248044},{1,2,3}).empty());
    check(lookup(prompt,{13,14}).empty());
    check(tags({248058})==Ids({198,27,1628}));
    check(tags({248058,198,27,1628,86779}).size()==8);
    check(tags({248058,198,27,1628,35931}).size()==8);
    check(tags({248058,29,198}).empty());
    check(tags({248058,29,198,313,198})==Ids({510,15704,29,198}));
    check(tags({248058,248059,313,198}).empty());
    check(tags({198,510,15704,29,198,510})==Ids({1628,29,198,248059}));
    check(tags({198,510,15704,29,198,27})==Ids({15704,28}));
    for (int cap=0;cap<=64;cap++) {
        for (int mode=0;mode<=4;mode++) {
            auto result=offer(mode,prompt,{248058},cap);
            check(result.size()<=8 && int(result.size())<=std::max(0,cap-1));
            for (int id:result) check(!stop(id));
        }
    }
    puts("PASS greedy offer limits, tags, boundaries, longest suffix and recency");
}
