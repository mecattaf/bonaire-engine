/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef BONAIRE_QWEN35_PACKAGE_H
#define BONAIRE_QWEN35_PACKAGE_H
#include "control.h"
#include "load.h"
#include "prompt.h"
#include "spec.h"
#include "stream.h"
#include "tuning.h"
#define BQ_MTP_INDEX_SHA256 "b1cba005b3ddb585c4044efdc11a2614010407bd9f59c67814db5562e6ae5e44"
#define BQ_MTP_WEIGHTS_SHA256 "881482286945e0b3252a5dda58f4e7a2f22f41b1733b2aff0bdb408a8c2987fc"
typedef struct {
    uint32_t context_cap, prefill_rows;
    enum bnr_domain weight_domain, working_domain;
    /* Page-aligned VRAM prefix in an otherwise GTT weight span. */
    uint64_t weight_vram_bytes;
    bool linux_vm;
    /* Non-NULL explicitly enables the exact pinned Garlic MTP head. */
    const char *mtp_index_path;
} bq_package_options;
typedef struct {
    bq_package_options options;
    uint64_t resident_weights, file_weights, tq_low_plane, tq_high_plane;
    uint64_t omitted_unused_orbis_reservation;
    uint64_t workspace_bytes[BQ_WORKSPACE_COUNT];
    uint64_t recurrent_conv_bytes, recurrent_delta_bytes, kernel_code_bytes, kernarg_bytes,
        readback_bytes;
    uint64_t runtime_aux_gtt_bytes, gtt_bytes, vram_bytes, host_bytes, total_bytes;
    bq_spec_descriptor mtp_descriptor;
    uint64_t mtp_weight_bytes, mtp_cache_bytes, mtp_workspace_bytes[BQS_WORKSPACE_COUNT],
        mtp_total_bytes;
    uint32_t staging_rows;
    bool provisional;
} bq_package_plan;
typedef struct bq_package bq_package;
int bq_read_mtp_index(const char *path, bq_spec_descriptor *descriptor, bnr_error *error);
int bq_plan_control(const bq_descriptor *descriptor, const bq_package_options *options,
                    bq_package_plan *plan, bnr_error *error);
int bq_plan_gate(const bq_package_plan *plan, const bnr_caps *caps, uint64_t expected_gtt,
                 uint64_t memtotal, uint64_t os_reserve, uint64_t vram_reserve,
                 bnr_lease_check lease, void *lease_userdata, bnr_gate *gate, bnr_error *error);
int bq_plan_json(FILE *file, const bq_package_plan *plan, bnr_error *error);
/* Allocates every model destination before opening/reading the weights file.
 * Only the exact control index, canonical bundle and matching build-time
 * sidecar manifest are accepted. No compiler or weight conversion runs here. */
int bq_package_allocate(bnr_device *device, const char *index_path, const char *bundle_path,
                        const char *kernel_manifest_path, const bq_package_options *options,
                        bne_policy_fn policy, void *policy_userdata, bq_package **package,
                        bnr_error *error);
int bq_package_load(bq_package *package, const char *weights_path, const char *expected_sha256,
                    bne_verify_loaded_fn verify, void *verify_userdata, bnr_error *error);
int bq_package_load_mtp(bq_package *package, const char *weights_path, bne_verify_loaded_fn verify,
                        void *verify_userdata, bnr_error *error);
const bne_load_receipt *bq_package_mtp_load_receipt(const bq_package *package);
typedef struct {
    uint32_t proposed, accepted, committed, next_token;
    uint32_t accepted_tokens[BQ_SPEC_KMAX];
    uint64_t gpu_ticks, cycles;
} bq_mtp_step_receipt;
/* Exact V acceptance + recurrent commit, then D/carry. Explicit Linux trial.
 * max_new includes accepted drafts and next token; no token is counted before
 * successful retirement of all required submissions. */
/* Validates a retired GPU acceptance before advancing persistent state.
 * Invalid/missing receipt words poison the session without advancing it. */
/* A failed D/V/carry stage poisons the package even if the main frontier is
 * quiescent. Unsent host work is discarded; accepted live fences stay owned. */
int bq_mtp_fail_stage(bne_session *session, bne_executor *executor, int status, bnr_error *error);
int bq_mtp_commit_acceptance(bne_session *session, uint32_t proposed, uint32_t vocab,
                             const uint32_t *state, uint32_t *accepted, uint32_t *next_row,
                             bnr_error *error);
int bq_package_mtp_step_linux_trial(bq_package *package, uint32_t token, uint32_t position,
                                    float inverse_temperature, uint32_t seed, uint32_t max_new,
                                    uint64_t estimated_gpu_ns, bq_mtp_step_receipt *receipt,
                                    bnr_error *error);
int bq_package_ready(const bq_package *package, bnr_error *error);
/* Explicit engineering path using the source formula for Linux RoPE and
 * donor-default SWAR choices. Does not establish Orbis input identity or make
 * bq_package_ready succeed. All weight/device/visibility/lease guards remain. */
int bq_package_linux_trial_inputs(bq_package *package, bnr_error *error);
/* Set a manual recording/lab table; this does not establish Orbis tuning
 * identity or readiness. Empty explicitly selects donor defaults. */
int bq_package_set_tuning(bq_package *package, const bq_swar_tuning *tuning, size_t count,
                          bnr_error *error);
/* Verify/import exact Orbis CPU-generated input; libm is not assumed identical. */
int bq_package_accept_rope_hash(bq_package *package, const char *orbis_sha256, bnr_error *error);
int bq_package_import_rope(bq_package *package, const char *fixture_path, const char *orbis_sha256,
                           bnr_error *error);
const char *bq_package_rope_sha256(const bq_package *package);
int bq_package_import_tuning(bq_package *package, const char *fixture_path,
                             const char *binary_sha256, const char *orbis_source_sha256,
                             bnr_error *error);
const char *bq_package_tuning_sha256(const bq_package *package);
int bq_package_decode(bq_package *package, uint32_t token, uint32_t position,
                      float inverse_temperature, uint32_t seed, uint64_t estimated_gpu_ns,
                      uint32_t *next_token, bnr_error *error);
int bq_package_decode_linux_trial(bq_package *package, uint32_t token, uint32_t position,
                                  float inverse_temperature, uint32_t seed,
                                  uint64_t estimated_gpu_ns, uint32_t *next_token,
                                  bnr_error *error);
/* One native prefill batch, subject to the live governor chunk cap. */
int bq_package_prefill_linux_trial(bq_package *package, const uint32_t *tokens, uint32_t count,
                                   uint32_t first_position, float inverse_temperature,
                                   uint32_t seed, uint64_t estimated_gpu_ns, uint32_t *next_token,
                                   bnr_error *error);
typedef struct {
    char cost_profile_sha256[65];
    uint32_t original_batches, committed_input_tokens;
    bne_stream_stats stream;
} bq_run_receipt;
/* Raw token IDs only. Preserves native batching/kernel choices, with calibrated
 * drains between dispatches. No MTP, tokenizer, prompt cache or server wrapper.
 * A failure after any dispatch of an unfinished batch poisons model state. */
int bq_package_run(bq_package *package, const uint32_t *tokens, uint32_t count,
                   uint32_t first_position, float inverse_temperature, uint32_t seed,
                   const bne_cost_profile *profile, uint32_t *next_token, bq_run_receipt *receipt,
                   bnr_error *error);
int bq_package_free(bq_package *package, bnr_error *error);
const bq_package_plan *bq_package_memory_plan(const bq_package *package);
const bne_load_receipt *bq_package_load_receipt(const bq_package *package);
/* Raw EOP ticks from the last completed submission. Zero while uncommitted,
 * GPU-owned, poisoned, or destroyed. Conversion requires device calibration. */
uint64_t bq_package_last_gpu_ticks(const bq_package *package);
/* Direct control row mapping is never inherited by published full-head models. */
uint32_t bq_package_token_of_row(const bq_package *package, uint32_t row);
int32_t bq_package_row_of_token(const bq_package *package, uint32_t token);
#endif
