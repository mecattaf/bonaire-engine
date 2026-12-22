/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef BONAIRE_MOCK_H
#define BONAIRE_MOCK_H
#include "bonaire_device.h"
typedef struct bnr_mock_stats {
    unsigned live_bos,live_cpu_maps,live_vas,live_gpu_maps,submissions;
    unsigned operations;
    unsigned list_creates, list_destroys;
} bnr_mock_stats;
int bnr_mock_open(const bnr_caps *caps,const bnr_gate *gate,bnr_device **out,bnr_error *error);
/* Fail exactly the Nth subsequent backend operation (zero disables). */
int bnr_mock_fail_after(bnr_device *device,unsigned operation,int system_errno);
int bnr_mock_get_stats(const bnr_device *device,bnr_mock_stats *stats);
int bnr_mock_set_completion(bnr_device *device,bool complete,uint32_t reset_state,uint32_t reset_hangs);
/* Last accepted, padded IB copy; borrowed until next submit or device close. */
int bnr_mock_last_ib(const bnr_device *device,const uint32_t **words,size_t *dwords);
#endif
