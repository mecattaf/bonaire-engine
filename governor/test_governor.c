/* SPDX-License-Identifier: GPL-3.0-only */
#define _POSIX_C_SOURCE 200809L
#include "governor.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define CHECK(c)                                                                                   \
    do {                                                                                           \
        if (!(c)) {                                                                                \
            fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #c);                                \
            return 1;                                                                              \
        }                                                                                          \
    } while (0)
int main(void) {
    bnr_governor g;
    bnr_governor_init(&g, 75);
    bnr_telemetry t = {.now = 1, .ps4_c = 65, .k10_c = 67, .ps4_valid = true, .k10_valid = true,
                       .fan_setpoint_c = 75, .fan_setpoint_valid = true};
    CHECK(bnr_governor_step(&g, &t).level == 0);
    t.now = 2;
    t.k10_c = 72;
    CHECK(bnr_governor_step(&g, &t).level == 0);
    t.now = 62;
    CHECK(bnr_governor_step(&g, &t).level == 1);
    t.now = 63;
    t.ps4_c = 77;
    CHECK(bnr_governor_step(&g, &t).level == 1);
    t.now = 123;
    CHECK(bnr_governor_step(&g, &t).level == 2);
    t.now = 124;
    t.ps4_c = 80;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    t.now = 125;
    t.ps4_c = 68;
    t.k10_c = 68;
    CHECK(bnr_governor_step(&g, &t).level == 3);
    t.now = 126;
    t.ps4_c = 66;
    t.k10_c = 66;
    CHECK(bnr_governor_step(&g, &t).level == 0);
    t.now = 127;
    t.k10_valid = false;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    t.now = 157;
    CHECK(bnr_governor_step(&g, &t).level == 3);
    t.now = 158;
    t.k10_valid = true;
    t.k10_c = NAN;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    t.now = 159;
    t.k10_c = 66;
    CHECK(bnr_governor_step(&g, &t).level == 0);
    t.now = 160;
    t.gpu_reset = true;
    CHECK(bnr_governor_step(&g, &t).level == 3);
    t.now = 161;
    t.gpu_reset = false;
    CHECK(bnr_governor_step(&g, &t).level == 3);
    t.now = 150;
    CHECK(bnr_governor_step(&g, &t).level == 4);
    bnr_governor_init(&g, 75);
    t.now = 170;
    t.fan_setpoint_valid = false;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed && g.level == 4);
    t.now = 171;
    t.fan_setpoint_valid = true;
    CHECK(bnr_governor_step(&g, &t).level == 4);
    bnr_governor_init(&g, 75);
    t.fan_setpoint_c = 80;
    CHECK(bnr_governor_step(&g, &t).level == 4);
    bnr_governor_init(&g, 75);
    t.fan_setpoint_c = NAN;
    CHECK(bnr_governor_step(&g, &t).level == 4);
    bnr_governor_init(&g, 75);
    t.fan_setpoint_c = 75;
    CHECK(bnr_governor_step(&g, &t).level == 0);
    bnr_governor_init(&g, 75);
    g.ps4_offset_c = NAN;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    g.k10_offset_c = NAN;
    t.now += 1;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    bnr_governor_init(&g, 75);
    g.k10_offset_c = INFINITY;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    bnr_governor_init(&g, 75);
    g.ps4_offset_c = 100;
    CHECK(!bnr_governor_step(&g, &t).submissions_allowed);
    bnr_lease l = {
        .boot_id = "1234-abcd", .monotonic_ns = 100, .level = 0, .prefill_chunk_limit = 64};
    CHECK(bnr_lease_validate(&l, "1234-abcd", 110, 20) == 0);
    CHECK(bnr_lease_validate(&l, "1234-abcd", 99, 20) == 40);
    CHECK(bnr_lease_validate(&l, "1234-abcd", 121, 20) == 40);
    CHECK(bnr_lease_validate(&l, "ffff", 110, 20) == 40);
    l.level = 3;
    CHECK(bnr_lease_validate(&l, "1234-abcd", 110, 20) == 40);
    l.level = 0;
    char dir[] = "/tmp/bnr-governor-test-XXXXXX", file[256], link[256];
    CHECK(mkdtemp(dir));
    snprintf(file, sizeof(file), "%s/lease", dir);
    snprintf(link, sizeof(link), "%s/link", dir);
    CHECK(!bnr_lease_write(file, &l));
    bnr_lease read;
    CHECK(!bnr_lease_read(file, &read));
    CHECK(!strcmp(read.boot_id, l.boot_id) && read.monotonic_ns == 100);
    CHECK(!symlink(file, link));
    CHECK(bnr_lease_read(link, &read) == -1);
    FILE *f = fopen(file, "w");
    CHECK(f);
    fputs("BNRLEASE1 1234-abcd 100 0 64 0 garbage\n", f);
    fclose(f);
    CHECK(bnr_lease_read(file, &read) == -1);
    CHECK(!unlink(link));
    CHECK(!unlink(file));
    CHECK(!rmdir(dir));
    puts("governor policy, hysteresis, missing sensors, reset latch and boot-bound lease pass");
    return 0;
}
