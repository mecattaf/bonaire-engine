/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "probes.h"
#include "bonaire_mock.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define MIB UINT64_C(1048576)
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #x); exit(1); } } while (0)
static int lease(void *unused) { (void)unused; return 0; }
static void contents(const char *path, const char *text) {
    FILE *f=fopen(path,"w"); CHECK(f);
    CHECK(fputs(text,f)>=0); CHECK(!fclose(f));
}
static void available(const char *path, uint64_t bytes) {
    FILE *f=fopen(path,"w"); CHECK(f);
    CHECK(fprintf(f,"MemTotal: 10485760 kB\nMemAvailable: %" PRIu64 " kB\n",bytes/1024)>0);
    CHECK(!fclose(f));
}
int main(void) {
    char directory[]="/tmp/bnr-capacity-budget-XXXXXX", path[256];
    CHECK(mkdtemp(directory));
    CHECK(snprintf(path,sizeof(path),"%s/meminfo",directory)>0);
    uint64_t value=0; bnr_error e={0};
    const uint64_t reserve=BNR_DIAG_OS_RESERVE_BYTES+BNR_DIAG_CONTEXT_BUDGET_BYTES;
    available(path,reserve+64*MIB);
    CHECK(!bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,64*MIB,&value,&e));
    CHECK(value==reserve+64*MIB);
    available(path,reserve+64*MIB-1024);
    CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,64*MIB,&value,&e)==10);
    /* A large VRAM target is governed by its device ledger, not charged to RAM. */
    available(path,reserve);
    CHECK(!bnr_probe_capacity_headroom(directory,BNR_VRAM,256*MIB,&value,&e));
    CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_CACHED,256*MIB,&value,&e)==10);
    CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,UINT64_MAX,&value,&e)==20);
    /* Every boundary must re-read availability; a successful earlier snapshot
     * cannot authorize the next 256-MiB backing increment after competing use. */
    available(path,1024*MIB);
    CHECK(!bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,512*MIB,&value,&e));
    available(path,600*MIB);
    CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,256*MIB,&value,&e)==10);
    const char *invalid[]={"MemFree: 9999999 kB\n","MemAvailable: -1 kB\n",
        "MemAvailable: 18446744073709551615 kB\n","MemAvailable: 9999999 MB\n",
        "MemAvailable: 9999999 kB extra\n",
        "MemAvailable: 9999999 kB\nMemAvailable: 9999999 kB\n"};
    for (size_t i=0;i<sizeof(invalid)/sizeof(invalid[0]);i++) {
        contents(path,invalid[i]);
        CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,4096,&value,&e)==20);
    }
    CHECK(!unlink(path));
    CHECK(bnr_probe_capacity_headroom(directory,BNR_GTT_USWC,4096,&value,&e)==20);
    bnr_gate gate={.expected_gtt_bytes=UINT64_C(1900544)*4096,
        .memtotal_bytes=UINT64_C(7789)*MIB,.os_reserve_bytes=BNR_DIAG_OS_RESERVE_BYTES,
        .package_bytes=128*MIB,.lease_check=lease};
    bnr_device *device=NULL; CHECK(!bnr_mock_open(NULL,&gate,&device,&e));
    bnr_probe_options options={.bundle_path="/missing-diagnostic-bundle-must-not-be-opened",
        .proc_root=directory,.sys_root=directory,.target_bytes=64*MIB,.domain=BNR_GTT_USWC};
    FILE *output=tmpfile(); CHECK(output);
    available(path,100*MIB);
    CHECK(bnr_probe_capacity(device,&options,output,&e)==10);
    CHECK(strstr(e.message,"MemAvailable"));
    bnr_mock_stats stats={0}; CHECK(!bnr_mock_get_stats(device,&stats));
    CHECK(!stats.operations && !stats.live_bos && !stats.submissions);
    /* Invalid target and missing telemetry also fail before any backend BO. */
    options.target_bytes=UINT64_MAX;
    CHECK(bnr_probe_capacity(device,&options,output,&e)==20);
    options.target_bytes=64*MIB;
    CHECK(!unlink(path));
    CHECK(bnr_probe_capacity(device,&options,output,&e)==20);
    CHECK(!bnr_mock_get_stats(device,&stats));
    CHECK(!stats.operations && !stats.live_bos && !stats.submissions);
    CHECK(!fclose(output)); CHECK(!bnr_device_close(device,&e)); CHECK(!rmdir(directory));
    puts("capacity budget: strict live snapshots, reserve/overflow/VRAM semantics, rejection before BOs (CPU mock only)");
    return 0;
}
