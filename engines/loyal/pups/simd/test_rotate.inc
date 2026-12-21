// SPDX-License-Identifier: GPL-3.0-only
#include "rotate.h"

static void original_rotate(float *x, int width,const float *signs) {
    for (int s=1;s<512;s*=2) {
        for (int i=0;i<width;i+=2*s) {
            for (int j=i;j<i+s;++j) {
                float a=x[j], b=x[j+s];
                x[j]=a+b; x[j+s]=a-b;
            }
        }
    }
    for (int j=0;j<width;++j) x[j]*=signs[j]*(1/std::sqrt(512.f));
}

static void test_rotate(int width,const float *signs,int trials) {
    constexpr int n=256;
    Row src(n*width+1),ref,test;
    for (auto &x:src) x=(int(random_u32()%1048576)-524288)/524288.f;
    for (int i=0;i<width;i++) src[1+i]=i%2?-0.f:0.f;
    std::vector<double> old,now;
    for (int i=0;i<=trials;i++) {
        for (int j=0;j<2;j++) {
            bool candidate=(i+j)%2;
            auto &dst=candidate?test:ref;
            dst=src;
            auto elapsed=micros([&]{
                for (int t=0;t<n;t++) {
                    if (candidate) pups_simd::rotate(dst.data()+1+t*width,width,signs);
                    else original_rotate(dst.data()+1+t*width,width,signs);
                }
            });
            if (i) (candidate?now:old).push_back(elapsed/n);
        }
        check(!memcmp(ref.data(),test.data(),ref.size()*4),"Hadamard mismatch");
    }
    if (trials) printf("{\"real\":true,\"op\":\"H512\",\"width\":%d,\"samples\":%d,"
                        "\"trials\":%d,\"exact_outputs\":%d,\"baseline_us\":%.4f,"
                        "\"simd_us\":%.4f,\"ratio\":%.3f}\n",
                        width,n,trials,width*n,median(old),median(now),median(old)/median(now));
}

static void rotations(const std::string &bank) {
    for (int width:{512,2048}) {
        if (bank.empty()) {
            Row signs(width);
            for (auto &s:signs) s=random_u32()%2?1.f:-1.f;
            test_rotate(width,signs.data(),0);
            continue;
        }
        auto bytes=read_verified(bank+"/signs-"+std::to_string(width)+".f32",width*4,
            width==512 ? "da1e1126b36ce3d9b5cace27bf0e2e229cc2b2636020d848fb7176f75988a0ca" :
                         "654accd4e5a95f8fedbf82e1acad39645d867e2ffdbbeb492ad79bd12d4ebc0d");
        test_rotate(width,(const float *)bytes.data(),15);
    }
}
