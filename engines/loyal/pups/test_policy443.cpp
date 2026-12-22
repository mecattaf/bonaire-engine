// SPDX-License-Identifier: GPL-3.0-only
// Compile on compute against the archived ordinary ExpertCache definition.
// Exercise only the policy metadata on a checked rank trace. Never link to an
// inference binary. No slot data, model or device is read by this executable.
#include "engines/loyal/pups/experts.h"

namespace {
uint8_t placeholder[LOYAL_SLOT_BYTES];
size_t skipped=0;
}

extern "C" void *__real_memcpy(void *,const void *,size_t);
extern "C" void *__wrap_memcpy(void *dst,const void *src,size_t bytes) {
    if (src==placeholder && bytes==sizeof(placeholder)) {
        ++skipped;
        return dst;
    }
    return __real_memcpy(dst,src,bytes);
}

int main() {
    try {
        constexpr int length=443;
        std::vector<std::vector<int>> batch;
        for (int first=0;first<length;first+=64) {
            for (int layer=0;layer<40;layer++) {
                std::vector<int> ids;
                for (int t=first;t<std::min(length,first+64);t++) {
                    uint8_t order[256];
                    require(fread(order,1,sizeof order,stdin)==sizeof order,"short fixture");
                    bool seen[256]={};
                    for (auto k:order) {
                        require(!seen[k],"bad permutation");
                        seen[k]=true;
                    }
                    ids.insert(ids.end(),order,order+8);
                }
                batch.emplace_back(std::move(ids));
            }
        }
        require(getchar()==EOF && !ferror(stdin),"trailing ranks");
        for (int slots=256;slots<=4096;slots++) {
            ExpertCache cache(slots,2);
            skipped=0;
            int queries=0,hits=0;
            for (size_t j=0;j<batch.size();j++) {
                int layer=int(j%40);
                const auto &ids=batch[j];
                cache.prepare(layer,ids,true);
                int uses[256]={};
                for (int id:ids) ++uses[id];
                std::vector<int> missing;
                for (int k=0;k<256;k++) if (uses[k]) {
                    ++queries;
                    if (cache.find(256*layer+k)) ++hits;
                    else missing.push_back(k);
                }
                cache.retire(layer);
                for (int k:missing) cache.put(256*layer+k,uses[k],placeholder);
            }
            require(skipped>=size_t(slots) && queries==25913,"unexpected cache geometry");
            printf("%d %d\n",slots,hits);
        }
    } catch (const std::exception &e) {
        fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}
