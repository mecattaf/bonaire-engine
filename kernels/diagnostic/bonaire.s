	.amdgcn_target "amdgcn-amd-amdhsa--gfx704"
	.amdhsa_code_object_version 6
	.text
	.protected	xor_u32                 ; -- Begin function xor_u32
	.globl	xor_u32
	.p2align	8
	.type	xor_u32,@function
xor_u32:                                ; @xor_u32
; %bb.0:
	s_load_dwordx2 s[0:1], s[4:5], 0x2
	s_lshl_b32 s2, s6, 8
	v_or_b32_e32 v0, s2, v0
	s_waitcnt lgkmcnt(0)
	v_cmp_gt_u32_e32 vcc, s0, v0
	s_and_saveexec_b64 s[2:3], vcc
	s_cbranch_execz .LBB0_2
; %bb.1:
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[1:2], v[0:1], 2
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s6, 0
	s_waitcnt lgkmcnt(0)
	buffer_load_dword v3, v[1:2], s[4:7], 0 addr64
	s_mov_b32 s0, 0x9e3779b9
	v_mul_lo_u32 v0, v0, s0
	v_add_i32_e32 v0, vcc, s1, v0
	s_waitcnt vmcnt(0)
	v_xor_b32_e32 v0, v3, v0
	buffer_store_dword v0, v[1:2], s[4:7], 0 addr64
.LBB0_2:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel xor_u32
		.amdhsa_group_segment_fixed_size 0
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 16
		.amdhsa_user_sgpr_count 6
		.amdhsa_user_sgpr_private_segment_buffer 1
		.amdhsa_user_sgpr_dispatch_ptr 0
		.amdhsa_user_sgpr_queue_ptr 0
		.amdhsa_user_sgpr_kernarg_segment_ptr 1
		.amdhsa_user_sgpr_dispatch_id 0
		.amdhsa_user_sgpr_flat_scratch_init 0
		.amdhsa_user_sgpr_private_segment_size 0
		.amdhsa_uses_dynamic_stack 0
		.amdhsa_system_sgpr_private_segment_wavefront_offset 0
		.amdhsa_system_sgpr_workgroup_id_x 1
		.amdhsa_system_sgpr_workgroup_id_y 0
		.amdhsa_system_sgpr_workgroup_id_z 0
		.amdhsa_system_sgpr_workgroup_info 0
		.amdhsa_system_vgpr_workitem_id 0
		.amdhsa_next_free_vgpr 4
		.amdhsa_next_free_sgpr 8
		.amdhsa_reserve_vcc 1
		.amdhsa_reserve_flat_scratch 0
		.amdhsa_float_round_mode_32 0
		.amdhsa_float_round_mode_16_64 0
		.amdhsa_float_denorm_mode_32 0
		.amdhsa_float_denorm_mode_16_64 3
		.amdhsa_dx10_clamp 1
		.amdhsa_ieee_mode 1
		.amdhsa_exception_fp_ieee_invalid_op 0
		.amdhsa_exception_fp_denorm_src 0
		.amdhsa_exception_fp_ieee_div_zero 0
		.amdhsa_exception_fp_ieee_overflow 0
		.amdhsa_exception_fp_ieee_underflow 0
		.amdhsa_exception_fp_ieee_inexact 0
		.amdhsa_exception_int_div_zero 0
	.end_amdhsa_kernel
	.text
.Lfunc_end0:
	.size	xor_u32, .Lfunc_end0-xor_u32
                                        ; -- End function
	.set xor_u32.num_vgpr, 4
	.set xor_u32.num_agpr, 0
	.set xor_u32.numbered_sgpr, 8
	.set xor_u32.private_seg_size, 0
	.set xor_u32.uses_vcc, 1
	.set xor_u32.uses_flat_scratch, 0
	.set xor_u32.has_dyn_sized_stack, 0
	.set xor_u32.has_recursion, 0
	.set xor_u32.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 108
; TotalNumSgprs: 10
; NumVgprs: 4
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 0 bytes/workgroup (compile time only)
; SGPRBlocks: 1
; VGPRBlocks: 0
; NumSGPRsForWavesPerEU: 10
; NumVGPRsForWavesPerEU: 4
; Occupancy: 10
; WaveLimiterHint : 0
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_xor_u32 ; -- Begin function __clang_ocl_kern_imp_xor_u32
	.globl	__clang_ocl_kern_imp_xor_u32
	.p2align	2
	.type	__clang_ocl_kern_imp_xor_u32,@function
__clang_ocl_kern_imp_xor_u32:           ; @__clang_ocl_kern_imp_xor_u32
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	s_lshl_b32 s4, s12, 8
	v_and_b32_e32 v4, 0x3ff, v31
	v_or_b32_e32 v4, s4, v4
	v_cmp_lt_u32_e32 vcc, v4, v2
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB1_2
; %bb.1:
	v_mov_b32_e32 v5, 0
	v_lshl_b64 v[5:6], v[4:5], 2
	s_mov_b32 s10, 0
	v_add_i32_e32 v0, vcc, v0, v5
	s_mov_b32 s11, 0x100f000
	s_mov_b32 s8, s10
	s_mov_b32 s9, s10
	v_addc_u32_e32 v1, vcc, v1, v6, vcc
	buffer_load_dword v2, v[0:1], s[8:11], 0 addr64
	s_mov_b32 s6, 0x9e3779b9
	v_mul_lo_u32 v4, v4, s6
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt vmcnt(0)
	v_xor_b32_e32 v2, v2, v3
	buffer_store_dword v2, v[0:1], s[8:11], 0 addr64
.LBB1_2:
	s_or_b64 exec, exec, s[4:5]
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end1:
	.size	__clang_ocl_kern_imp_xor_u32, .Lfunc_end1-__clang_ocl_kern_imp_xor_u32
                                        ; -- End function
	.set __clang_ocl_kern_imp_xor_u32.num_vgpr, 32
	.set __clang_ocl_kern_imp_xor_u32.num_agpr, 0
	.set __clang_ocl_kern_imp_xor_u32.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_xor_u32.private_seg_size, 0
	.set __clang_ocl_kern_imp_xor_u32.uses_vcc, 1
	.set __clang_ocl_kern_imp_xor_u32.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_xor_u32.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_xor_u32.has_recursion, 0
	.set __clang_ocl_kern_imp_xor_u32.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 128
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	checksum_u32            ; -- Begin function checksum_u32
	.globl	checksum_u32
	.p2align	8
	.type	checksum_u32,@function
checksum_u32:                           ; @checksum_u32
; %bb.0:
	s_load_dword s7, s[4:5], 0x4
	s_load_dwordx4 s[0:3], s[4:5], 0x0
	s_lshl_b32 s4, s6, 8
	v_or_b32_e32 v1, s4, v0
	v_mov_b32_e32 v3, 0
	s_waitcnt lgkmcnt(0)
	v_cmp_gt_u32_e32 vcc, s7, v1
	v_mov_b32_e32 v4, 0
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB2_4
; %bb.1:
	s_mov_b32 s8, 0x7a143595
	v_mul_lo_u32 v3, v0, s8
	s_mul_i32 s8, s6, 0xebca6b00
	v_mov_b32_e32 v2, 0
	s_mov_b64 s[12:13], 0
	v_sub_i32_e32 v5, vcc, s8, v3
	s_mov_b32 s11, 0x100f000
	s_mov_b32 s10, 0
	s_mov_b64 s[8:9], s[0:1]
	s_mov_b32 s0, 0x7feb352d
	s_mov_b32 s1, 0x846ca68b
	v_mov_b32_e32 v3, 0
	v_mov_b32_e32 v4, 0
.LBB2_2:                                ; =>This Inner Loop Header: Depth=1
	v_lshl_b64 v[6:7], v[1:2], 2
	buffer_load_dword v6, v[6:7], s[8:11], 0 addr64
	v_sub_i32_e32 v7, vcc, 0, v1
	v_add_i32_e32 v1, vcc, 0x4000, v1
	v_cmp_le_u32_e32 vcc, s7, v1
	s_or_b64 s[12:13], vcc, s[12:13]
	s_waitcnt vmcnt(0)
	v_xor_b32_e32 v6, v6, v5
	v_lshrrev_b32_e32 v8, 16, v6
	v_xor_b32_e32 v6, v8, v6
	v_mul_lo_u32 v6, v6, s0
	v_add_i32_e32 v5, vcc, 0xf29ac000, v5
	v_lshrrev_b32_e32 v8, 15, v6
	v_xor_b32_e32 v6, v8, v6
	v_mul_lo_u32 v6, v6, s1
	v_lshrrev_b32_e32 v8, 16, v6
	v_xor_b32_e32 v6, v8, v6
	v_add_i32_e32 v3, vcc, v6, v3
	v_alignbit_b32 v6, v6, v6, v7
	v_xor_b32_e32 v4, v6, v4
	s_andn2_b64 exec, exec, s[12:13]
	s_cbranch_execnz .LBB2_2
; %bb.3:
	s_or_b64 exec, exec, s[12:13]
.LBB2_4:
	s_or_b64 exec, exec, s[4:5]
	v_lshlrev_b32_e32 v2, 2, v0
	s_movk_i32 s0, 0x80
	v_or_b32_e32 v1, 0x400, v2
	s_mov_b32 m0, -1
	v_cmp_gt_u32_e32 vcc, s0, v0
	ds_write2st64_b32 v2, v3, v4 offset1:4
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_6
; %bb.5:
	ds_read2st64_b32 v[3:4], v2 offset1:2
	ds_read2st64_b32 v[5:6], v1 offset1:2
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_6:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 64, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_8
; %bb.7:
	ds_read2st64_b32 v[3:4], v2 offset1:1
	ds_read2st64_b32 v[5:6], v1 offset1:1
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_8:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 32, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_10
; %bb.9:
	ds_read2_b32 v[3:4], v2 offset1:32
	ds_read2_b32 v[5:6], v1 offset1:32
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_10:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 16, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_12
; %bb.11:
	ds_read2_b32 v[3:4], v2 offset1:16
	ds_read2_b32 v[5:6], v1 offset1:16
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_12:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 8, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_14
; %bb.13:
	ds_read2_b32 v[3:4], v2 offset1:8
	ds_read2_b32 v[5:6], v1 offset1:8
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_14:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 4, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_16
; %bb.15:
	ds_read2_b32 v[3:4], v2 offset1:4
	ds_read2_b32 v[5:6], v1 offset1:4
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_16:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_gt_u32_e32 vcc, 2, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_18
; %bb.17:
	ds_read2_b32 v[3:4], v2 offset1:2
	ds_read2_b32 v[5:6], v1 offset1:2
	s_waitcnt lgkmcnt(1)
	v_add_i32_e32 v3, vcc, v3, v4
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v4, v5, v6
	ds_write_b32 v2, v3
	ds_write_b32 v1, v4
.LBB2_18:
	s_or_b64 exec, exec, s[0:1]
	v_cmp_eq_u32_e32 vcc, 0, v0
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB2_20
; %bb.19:
	v_add_i32_e64 v0, s[0:1], 4, 0
	ds_read2st64_b32 v[3:4], v0 offset1:4
	ds_read_b32 v0, v2
	ds_read_b32 v5, v1
	s_waitcnt lgkmcnt(1)
	v_add_i32_e64 v0, s[0:1], v0, v3
	ds_write_b32 v2, v0
	s_waitcnt lgkmcnt(1)
	v_xor_b32_e32 v0, v5, v4
	ds_write_b32 v1, v0
.LBB2_20:
	s_or_b64 exec, exec, s[4:5]
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[0:1], vcc
	s_cbranch_execz .LBB2_22
; %bb.21:
	v_mov_b32_e32 v0, 0
	ds_read2st64_b32 v[0:1], v0 offset1:4
	s_lshl_b32 s0, s6, 1
	s_mov_b32 s1, 0
	s_mov_b32 s6, s1
	s_lshl_b64 s[0:1], s[0:1], 2
	v_mov_b32_e32 v3, s1
	s_mov_b32 s7, 0x100f000
	s_mov_b64 s[4:5], s[2:3]
	v_mov_b32_e32 v2, s0
	s_waitcnt lgkmcnt(0)
	buffer_store_dwordx2 v[0:1], v[2:3], s[4:7], 0 addr64
.LBB2_22:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel checksum_u32
		.amdhsa_group_segment_fixed_size 2048
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 20
		.amdhsa_user_sgpr_count 6
		.amdhsa_user_sgpr_private_segment_buffer 1
		.amdhsa_user_sgpr_dispatch_ptr 0
		.amdhsa_user_sgpr_queue_ptr 0
		.amdhsa_user_sgpr_kernarg_segment_ptr 1
		.amdhsa_user_sgpr_dispatch_id 0
		.amdhsa_user_sgpr_flat_scratch_init 0
		.amdhsa_user_sgpr_private_segment_size 0
		.amdhsa_uses_dynamic_stack 0
		.amdhsa_system_sgpr_private_segment_wavefront_offset 0
		.amdhsa_system_sgpr_workgroup_id_x 1
		.amdhsa_system_sgpr_workgroup_id_y 0
		.amdhsa_system_sgpr_workgroup_id_z 0
		.amdhsa_system_sgpr_workgroup_info 0
		.amdhsa_system_vgpr_workitem_id 0
		.amdhsa_next_free_vgpr 9
		.amdhsa_next_free_sgpr 14
		.amdhsa_reserve_vcc 1
		.amdhsa_reserve_flat_scratch 0
		.amdhsa_float_round_mode_32 0
		.amdhsa_float_round_mode_16_64 0
		.amdhsa_float_denorm_mode_32 0
		.amdhsa_float_denorm_mode_16_64 3
		.amdhsa_dx10_clamp 1
		.amdhsa_ieee_mode 1
		.amdhsa_exception_fp_ieee_invalid_op 0
		.amdhsa_exception_fp_denorm_src 0
		.amdhsa_exception_fp_ieee_div_zero 0
		.amdhsa_exception_fp_ieee_overflow 0
		.amdhsa_exception_fp_ieee_underflow 0
		.amdhsa_exception_fp_ieee_inexact 0
		.amdhsa_exception_int_div_zero 0
	.end_amdhsa_kernel
	.text
.Lfunc_end2:
	.size	checksum_u32, .Lfunc_end2-checksum_u32
                                        ; -- End function
	.set checksum_u32.num_vgpr, 9
	.set checksum_u32.num_agpr, 0
	.set checksum_u32.numbered_sgpr, 14
	.set checksum_u32.private_seg_size, 0
	.set checksum_u32.uses_vcc, 1
	.set checksum_u32.uses_flat_scratch, 0
	.set checksum_u32.has_dyn_sized_stack, 0
	.set checksum_u32.has_recursion, 0
	.set checksum_u32.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 944
; TotalNumSgprs: 16
; NumVgprs: 9
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 2048 bytes/workgroup (compile time only)
; SGPRBlocks: 1
; VGPRBlocks: 2
; NumSGPRsForWavesPerEU: 16
; NumVGPRsForWavesPerEU: 9
; Occupancy: 10
; WaveLimiterHint : 0
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_checksum_u32 ; -- Begin function __clang_ocl_kern_imp_checksum_u32
	.globl	__clang_ocl_kern_imp_checksum_u32
	.p2align	2
	.type	__clang_ocl_kern_imp_checksum_u32,@function
__clang_ocl_kern_imp_checksum_u32:      ; @__clang_ocl_kern_imp_checksum_u32
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	s_lshl_b32 s4, s12, 8
	v_and_b32_e32 v7, 0x3ff, v31
	v_or_b32_e32 v5, s4, v7
	v_cmp_lt_u32_e32 vcc, v5, v4
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v8, 0
	s_and_saveexec_b64 s[8:9], vcc
	s_cbranch_execz .LBB3_4
; %bb.1:
	s_mov_b32 s4, 0x7a143595
	v_mul_lo_u32 v8, v7, s4
	s_mul_i32 s4, s12, 0xebca6b00
	s_mov_b32 s6, 0
	v_mov_b32_e32 v6, 0
	v_sub_i32_e32 v10, vcc, s4, v8
	s_mov_b64 s[10:11], 0
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	s_mov_b32 s13, 0x7feb352d
	s_mov_b32 s14, 0x846ca68b
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v8, 0
.LBB3_2:                                ; =>This Inner Loop Header: Depth=1
	v_lshl_b64 v[11:12], v[5:6], 2
	v_add_i32_e32 v11, vcc, v0, v11
	v_addc_u32_e32 v12, vcc, v1, v12, vcc
	buffer_load_dword v11, v[11:12], s[4:7], 0 addr64
	v_sub_i32_e32 v12, vcc, 0, v5
	v_add_i32_e32 v5, vcc, 0x4000, v5
	v_cmp_ge_u32_e32 vcc, v5, v4
	s_or_b64 s[10:11], vcc, s[10:11]
	s_waitcnt vmcnt(0)
	v_xor_b32_e32 v11, v11, v10
	v_lshrrev_b32_e32 v13, 16, v11
	v_xor_b32_e32 v11, v13, v11
	v_mul_lo_u32 v11, v11, s13
	v_add_i32_e32 v10, vcc, 0xf29ac000, v10
	v_lshrrev_b32_e32 v13, 15, v11
	v_xor_b32_e32 v11, v13, v11
	v_mul_lo_u32 v11, v11, s14
	v_lshrrev_b32_e32 v13, 16, v11
	v_xor_b32_e32 v11, v13, v11
	v_add_i32_e32 v9, vcc, v11, v9
	v_alignbit_b32 v11, v11, v11, v12
	v_xor_b32_e32 v8, v11, v8
	s_andn2_b64 exec, exec, s[10:11]
	s_cbranch_execnz .LBB3_2
; %bb.3:
	s_or_b64 exec, exec, s[10:11]
.LBB3_4:
	s_or_b64 exec, exec, s[8:9]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[0:1], s[4:5], 0x0
	s_movk_i32 s4, 0x80
	s_mov_b32 m0, -1
	v_cmp_gt_u32_e32 vcc, s4, v7
	ds_write_b32 v0, v9
	s_waitcnt lgkmcnt(0)
	s_trap 2
	ds_write_b32 v0, v8
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_6
; %bb.5:
	ds_read2st64_b32 v[0:1], v0 offset1:2
	s_waitcnt lgkmcnt(0)
	ds_read2st64_b32 v[4:5], v0 offset1:2
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_6:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 64, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_8
; %bb.7:
	ds_read2st64_b32 v[0:1], v0 offset1:1
	s_waitcnt lgkmcnt(0)
	ds_read2st64_b32 v[4:5], v0 offset1:1
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_8:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 32, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_10
; %bb.9:
	ds_read2_b32 v[0:1], v0 offset1:32
	s_waitcnt lgkmcnt(0)
	ds_read2_b32 v[4:5], v0 offset1:32
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_10:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 16, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_12
; %bb.11:
	ds_read2_b32 v[0:1], v0 offset1:16
	s_waitcnt lgkmcnt(0)
	ds_read2_b32 v[4:5], v0 offset1:16
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_12:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 8, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_14
; %bb.13:
	ds_read2_b32 v[0:1], v0 offset1:8
	s_waitcnt lgkmcnt(0)
	ds_read2_b32 v[4:5], v0 offset1:8
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_14:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 4, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_16
; %bb.15:
	ds_read2_b32 v[0:1], v0 offset1:4
	s_waitcnt lgkmcnt(0)
	ds_read2_b32 v[4:5], v0 offset1:4
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_16:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_gt_u32_e32 vcc, 2, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_18
; %bb.17:
	ds_read2_b32 v[0:1], v0 offset1:2
	s_waitcnt lgkmcnt(0)
	ds_read2_b32 v[4:5], v0 offset1:2
	v_add_i32_e32 v0, vcc, v0, v1
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v1, v4, v5
	ds_write_b32 v0, v0
	ds_write_b32 v0, v1
.LBB3_18:
	s_or_b64 exec, exec, s[4:5]
	v_cmp_eq_u32_e32 vcc, 0, v7
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[6:7], vcc
	s_cbranch_execz .LBB3_20
; %bb.19:
	ds_read_b32 v0, v0
	s_mov_b64 s[8:9], 0xc8
	s_load_dwordx2 s[0:1], s[8:9], 0x0
	s_waitcnt lgkmcnt(0)
	ds_read_b32 v1, v0
	s_waitcnt lgkmcnt(0)
	v_add_i32_e64 v0, s[4:5], v0, v1
	ds_write_b32 v0, v0
	s_trap 2
	ds_read_b32 v0, v0
	s_waitcnt lgkmcnt(0)
	v_xor_b32_e32 v0, v0, v1
	ds_write_b32 v0, v0
.LBB3_20:
	s_or_b64 exec, exec, s[6:7]
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB3_22
; %bb.21:
	s_mov_b64 s[8:9], 0xc8
	s_load_dwordx2 s[0:1], s[8:9], 0x0
	s_waitcnt lgkmcnt(0)
	s_trap 2
	ds_read_b32 v0, v0
	s_lshl_b32 s6, s12, 1
	s_mov_b32 s7, 0
	s_mov_b32 s11, 0x100f000
	s_mov_b32 s10, s7
	s_lshl_b64 s[8:9], s[6:7], 2
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v1, v0
	buffer_store_dwordx2 v[0:1], v[2:3], s[8:11], 0 addr64
.LBB3_22:
	s_or_b64 exec, exec, s[4:5]
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end3:
	.size	__clang_ocl_kern_imp_checksum_u32, .Lfunc_end3-__clang_ocl_kern_imp_checksum_u32
                                        ; -- End function
	.set __clang_ocl_kern_imp_checksum_u32.num_vgpr, 32
	.set __clang_ocl_kern_imp_checksum_u32.num_agpr, 0
	.set __clang_ocl_kern_imp_checksum_u32.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_checksum_u32.private_seg_size, 0
	.set __clang_ocl_kern_imp_checksum_u32.uses_vcc, 1
	.set __clang_ocl_kern_imp_checksum_u32.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_checksum_u32.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_checksum_u32.has_recursion, 0
	.set __clang_ocl_kern_imp_checksum_u32.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 1000
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	clock_chain             ; -- Begin function clock_chain
	.globl	clock_chain
	.p2align	8
	.type	clock_chain,@function
clock_chain:                            ; @clock_chain
; %bb.0:
	s_load_dword s2, s[4:5], 0x2
	s_memtime s[0:1]
	v_mov_b32_e32 v1, 0
	s_waitcnt lgkmcnt(0)
	s_cmp_eq_u32 s2, 0
	s_cbranch_scc1 .LBB4_2
.LBB4_1:                                ; =>This Inner Loop Header: Depth=1
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	s_add_i32 s2, s2, -1
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	s_cmp_lg_u32 s2, 0
	;;#ASMSTART
	v_add_f32 v1, v1, 1.0
	;;#ASMEND
	s_cbranch_scc1 .LBB4_1
.LBB4_2:
	;;#ASMSTART
	;;#ASMEND
	s_memtime s[2:3]
	v_cmp_eq_u32_e32 vcc, 0, v0
	s_and_saveexec_b64 s[6:7], vcc
	s_cbranch_execz .LBB4_4
; %bb.3:
	v_trunc_f32_e32 v0, v1
	v_mul_f32_e32 v1, 0x2f800000, v0
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	v_floor_f32_e32 v1, v1
	s_mov_b32 s8, 0xcf800000
	v_fma_f32 v0, v1, s8, v0
	v_cvt_u32_f32_e32 v5, v1
	v_cvt_u32_f32_e32 v4, v0
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s6, -1
	v_mov_b32_e32 v0, s0
	v_mov_b32_e32 v1, s1
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v2, s2
	v_mov_b32_e32 v3, s3
	buffer_store_dwordx4 v[0:3], off, s[4:7], 0
	buffer_store_dwordx2 v[4:5], off, s[4:7], 0 offset:16
.LBB4_4:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel clock_chain
		.amdhsa_group_segment_fixed_size 0
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 12
		.amdhsa_user_sgpr_count 6
		.amdhsa_user_sgpr_private_segment_buffer 1
		.amdhsa_user_sgpr_dispatch_ptr 0
		.amdhsa_user_sgpr_queue_ptr 0
		.amdhsa_user_sgpr_kernarg_segment_ptr 1
		.amdhsa_user_sgpr_dispatch_id 0
		.amdhsa_user_sgpr_flat_scratch_init 0
		.amdhsa_user_sgpr_private_segment_size 0
		.amdhsa_uses_dynamic_stack 0
		.amdhsa_system_sgpr_private_segment_wavefront_offset 0
		.amdhsa_system_sgpr_workgroup_id_x 1
		.amdhsa_system_sgpr_workgroup_id_y 0
		.amdhsa_system_sgpr_workgroup_id_z 0
		.amdhsa_system_sgpr_workgroup_info 0
		.amdhsa_system_vgpr_workitem_id 0
		.amdhsa_next_free_vgpr 6
		.amdhsa_next_free_sgpr 9
		.amdhsa_reserve_vcc 1
		.amdhsa_reserve_flat_scratch 0
		.amdhsa_float_round_mode_32 0
		.amdhsa_float_round_mode_16_64 0
		.amdhsa_float_denorm_mode_32 0
		.amdhsa_float_denorm_mode_16_64 3
		.amdhsa_dx10_clamp 1
		.amdhsa_ieee_mode 1
		.amdhsa_exception_fp_ieee_invalid_op 0
		.amdhsa_exception_fp_denorm_src 0
		.amdhsa_exception_fp_ieee_div_zero 0
		.amdhsa_exception_fp_ieee_overflow 0
		.amdhsa_exception_fp_ieee_underflow 0
		.amdhsa_exception_fp_ieee_inexact 0
		.amdhsa_exception_int_div_zero 0
	.end_amdhsa_kernel
	.text
.Lfunc_end4:
	.size	clock_chain, .Lfunc_end4-clock_chain
                                        ; -- End function
	.set clock_chain.num_vgpr, 6
	.set clock_chain.num_agpr, 0
	.set clock_chain.numbered_sgpr, 9
	.set clock_chain.private_seg_size, 0
	.set clock_chain.uses_vcc, 1
	.set clock_chain.uses_flat_scratch, 0
	.set clock_chain.has_dyn_sized_stack, 0
	.set clock_chain.has_recursion, 0
	.set clock_chain.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 660
; TotalNumSgprs: 11
; NumVgprs: 6
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 0 bytes/workgroup (compile time only)
; SGPRBlocks: 1
; VGPRBlocks: 1
; NumSGPRsForWavesPerEU: 11
; NumVGPRsForWavesPerEU: 6
; Occupancy: 10
; WaveLimiterHint : 0
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_clock_chain ; -- Begin function __clang_ocl_kern_imp_clock_chain
	.globl	__clang_ocl_kern_imp_clock_chain
	.p2align	2
	.type	__clang_ocl_kern_imp_clock_chain,@function
__clang_ocl_kern_imp_clock_chain:       ; @__clang_ocl_kern_imp_clock_chain
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	s_memtime s[8:9]
	v_cmp_ne_u32_e32 vcc, 0, v2
	v_mov_b32_e32 v3, 0
	s_and_saveexec_b64 s[4:5], vcc
	s_cbranch_execz .LBB5_4
; %bb.1:
	v_mov_b32_e32 v3, 0
	s_mov_b64 s[6:7], 0
.LBB5_2:                                ; =>This Inner Loop Header: Depth=1
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	v_add_i32_e32 v2, vcc, -1, v2
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	v_cmp_eq_u32_e32 vcc, 0, v2
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	s_or_b64 s[6:7], vcc, s[6:7]
	;;#ASMSTART
	v_add_f32 v3, v3, 1.0
	;;#ASMEND
	s_andn2_b64 exec, exec, s[6:7]
	s_cbranch_execnz .LBB5_2
; %bb.3:
	s_or_b64 exec, exec, s[6:7]
.LBB5_4:
	s_or_b64 exec, exec, s[4:5]
	;;#ASMSTART
	;;#ASMEND
	s_memtime s[12:13]
	v_and_b32_e32 v2, 0x3ff, v31
	s_mov_b32 s6, 0
	v_cmp_eq_u32_e32 vcc, 0, v2
	s_and_saveexec_b64 s[10:11], vcc
	s_cbranch_execz .LBB5_6
; %bb.5:
	v_trunc_f32_e32 v2, v3
	v_mul_f32_e32 v3, 0x2f800000, v2
	v_floor_f32_e32 v3, v3
	s_mov_b32 s14, 0xcf800000
	v_fma_f32 v2, v3, s14, v2
	v_cvt_u32_f32_e32 v7, v3
	v_cvt_u32_f32_e32 v6, v2
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v2, s8
	v_mov_b32_e32 v3, s9
	v_mov_b32_e32 v4, s12
	v_mov_b32_e32 v5, s13
	buffer_store_dwordx4 v[2:5], v[0:1], s[4:7], 0 addr64
	buffer_store_dwordx2 v[6:7], v[0:1], s[4:7], 0 addr64 offset:16
.LBB5_6:
	s_or_b64 exec, exec, s[10:11]
	s_waitcnt vmcnt(0) lgkmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end5:
	.size	__clang_ocl_kern_imp_clock_chain, .Lfunc_end5-__clang_ocl_kern_imp_clock_chain
                                        ; -- End function
	.set __clang_ocl_kern_imp_clock_chain.num_vgpr, 32
	.set __clang_ocl_kern_imp_clock_chain.num_agpr, 0
	.set __clang_ocl_kern_imp_clock_chain.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_clock_chain.private_seg_size, 0
	.set __clang_ocl_kern_imp_clock_chain.uses_vcc, 1
	.set __clang_ocl_kern_imp_clock_chain.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_clock_chain.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_clock_chain.has_recursion, 0
	.set __clang_ocl_kern_imp_clock_chain.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 704
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.section	.AMDGPU.gpr_maximums,"",@progbits
	.set amdgpu.max_num_vgpr, 32
	.set amdgpu.max_num_agpr, 0
	.set amdgpu.max_num_sgpr, 32
	.section	.AMDGPU.csdata,"",@progbits
	.ident	"clang version 21.1.8"
	.section	".note.GNU-stack","",@progbits
	.addrsig
	.amdgpu_metadata
---
amdhsa.kernels:
  - .args:
      - .address_space:  global
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .offset:         8
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
      - .offset:         12
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 0
    .kernarg_segment_align: 8
    .kernarg_segment_size: 16
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           xor_u32
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     10
    .sgpr_spill_count: 0
    .symbol:         xor_u32.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     4
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .address_space:  global
        .is_const:       true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .address_space:  global
        .offset:         8
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .offset:         16
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 2048
    .kernarg_segment_align: 8
    .kernarg_segment_size: 20
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           checksum_u32
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     16
    .sgpr_spill_count: 0
    .symbol:         checksum_u32.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     9
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .address_space:  global
        .offset:         0
        .size:           8
        .type_name:      'ulong*'
        .value_kind:     global_buffer
      - .offset:         8
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 0
    .kernarg_segment_align: 8
    .kernarg_segment_size: 12
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 64
    .name:           clock_chain
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 64
      - 1
      - 1
    .sgpr_count:     11
    .sgpr_spill_count: 0
    .symbol:         clock_chain.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     6
    .vgpr_spill_count: 0
    .wavefront_size: 64
amdhsa.target:   amdgcn-amd-amdhsa--gfx704
amdhsa.version:
  - 1
  - 2
...

	.end_amdgpu_metadata
