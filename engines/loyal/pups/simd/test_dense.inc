// SPDX-License-Identifier: GPL-3.0-only
#include "dense.h"

static __m128 original_four(__m128i q,__m128 d) {
    __m128 x=_mm_mul_ps(_mm_cvtepi32_ps(_mm_sub_epi32(_mm_cvtepu8_epi32(q),_mm_set1_epi32(127))),d);
    __m128i b=_mm_castps_si128(x);
    __m128i odd=_mm_and_si128(_mm_srli_epi32(b,16),_mm_set1_epi32(1));
    return _mm_castsi128_ps(_mm_and_si128(_mm_add_epi32(b,_mm_add_epi32(odd,_mm_set1_epi32(32767))),
                                           _mm_set1_epi32(-65536)));
}
static void original_unpack(const uint8_t *q,const uint16_t *s,float *out,int width) {
    for (int j=0;j<width;j+=128) {
        __m128 d=_mm_set1_ps(std::max(_cvtsh_ss(s[j/128]),1e-8f));
        for (int k=j;k<j+128;k+=16) {
            auto a=_mm_loadu_si128((const __m128i *)(q+k));
            _mm_storeu_ps(out+k,   original_four(a,d));
            _mm_storeu_ps(out+k+4, original_four(_mm_srli_si128(a,4),d));
            _mm_storeu_ps(out+k+8, original_four(_mm_srli_si128(a,8),d));
            _mm_storeu_ps(out+k+12,original_four(_mm_srli_si128(a,12),d));
        }
    }
}

static void check_round() {
    check(_MM_GET_ROUNDING_MODE()==_MM_ROUND_NEAREST,"non-nearest rounding");
    uint8_t q[256];
    for (int i=0;i<256;i++) q[i]=i;
    alignas(64) float a[256],b[256];
    for (int bits=0;bits<65536;bits++) {
        if ((bits&0x7c00)==0x7c00) continue;
        uint16_t s[2]={(uint16_t)bits,(uint16_t)bits};
        original_unpack(q,s,a,256);
        pups_simd::u8<false>(q,s,nullptr,b,256);
        check(!memcmp(a,b,sizeof(a)),"exhaustive BF16 rounding");
    }
}
static void original_dense(const uint8_t *q,const uint16_t *s,const float *x,float *out,
                           int rows,int width,int first,int end,int n,float *row) {
    for (int r=first;r<end;r++) {
        int start=r*width;
        if (q) original_unpack(q+start,s+start/128,row,width);
        else for (int j=0;j<width;j++) {
            uint32_t bits=uint32_t(s[start+j])<<16;
            memcpy(row+j,&bits,sizeof(float));
        }
        for (int i=0;i<n;i++) out[i*rows+r]=dot(row,x+i*width,width);
    }
}
static void dense_matrix(const uint8_t *q,const uint16_t *s,int width,int rows,int n,int trials) {
    Row input(width*n),ref(rows*n),test(rows*n);
    for (float &f:input) f=(int(random_u32()%1048576)-524288)/524288.f;
    alignas(64) float row[8192];
    auto run=[&](bool candidate) {
        int tile=n>8?8:32;
        for (int r=0;r<rows;r+=tile) {
            int end=std::min(rows,r+tile);
            if (candidate) pups_simd::dense(q,s,input.data(),test.data(),rows,width,r,end,n,row);
            else original_dense(q,s,input.data(),ref.data(),rows,width,r,end,n,row);
        }
    };
    run(false);
    run(true);
    check(!memcmp(ref.data(),test.data(),ref.size()*4),"dense output mismatch");
    std::vector<double> old,now;
    for (int i=0;i<trials;i++) {
        for (int j=0;j<2;j++) {
            bool candidate=(i+j)%2;
            auto elapsed=micros([&]{run(candidate);});
            (candidate?now:old).push_back(elapsed);
        }
        check(!memcmp(ref.data(),test.data(),ref.size()*4),"timed dense mismatch");
    }
    if (trials) printf("{\"real\":true,\"op\":\"%s\",\"width\":%d,\"rows\":%d,\"batch\":%d,"
                       "\"trials\":%d,\"exact_outputs\":%zu,"
                       "\"baseline_us\":%.3f,\"simd_us\":%.3f,\"ratio\":%.3f}\n",
                       q?"U8":"BF16",width,rows,n,trials,ref.size(),median(old),median(now),median(old)/median(now));
}

static Bytes read_verified(const std::string &name,size_t want,const char *digest) {
    Bytes buf(want);
    auto *f=fopen(name.c_str(),"rb");
    check(f && fread(buf.data(),1,want,f)==want && fgetc(f)==EOF && !fclose(f),"read dense");
    bnr_sha256 h;
    uint8_t sum[32];
    char sha[65];
    bnr_sha256_init(&h);
    bnr_sha256_update(&h,buf.data(),buf.size());
    bnr_sha256_final(&h,sum);
    bnr_sha256_hex(sum,sha);
    check(!strcmp(sha,digest),"dense digest");
    return buf;
}

static void dense_bank(const std::string &root) {
    auto small=read_verified(root+"/source/small.safetensors",58710536,
              "32a811fded0e6cd4a4cd35b77e38e6804b5ba7acce40f4f1f039e4331a2aa98f");
    auto shared=read_verified(root+"/source/shared.safetensors",1806824480,
              "69d4546ba406286dbcca258f68e636bf66c9f2c49dcf92916546cf36e50eb2b1");
    for (int n:{1,2,3,4,8,16,64}) {
        int trials=n==3?0:7;
        auto u8=[&](int off,int scales,int width,int rows) {
            dense_matrix(shared.data()+off,(uint16_t*)(shared.data()+scales),width,rows,n,trials);
        };
        // Layer 0 exact donor matrix offsets from generate_layout.py.
        dense_matrix(nullptr,(uint16_t*)(small.data()+488072),2048,256,n,trials);
        u8(32109600,185376,8192,256);
        u8(34206752,218144,256,8192);
        u8(61469728,644128,4096,2048);
        u8(69858336,775200,512,2048);
        u8(70906912,791584,2048,512);
    }
}
