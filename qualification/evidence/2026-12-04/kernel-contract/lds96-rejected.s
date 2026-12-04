	.amdgcn_target "amdgcn-amd-amdhsa--gfx704"
	.amdhsa_code_object_version 6
	.text
	.protected	lds96                   ; -- Begin function lds96
	.globl	lds96
	.p2align	8
	.type	lds96,@function
lds96:                                  ; @lds96
; %bb.0:
	s_load_dwordx4 s[0:3], s[4:5], 0x0
	v_mul_u32_u24_e32 v1, 3, v0
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s6, 0
	v_lshlrev_b32_e32 v4, 2, v1
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[4:5], s[0:1]
	v_mov_b32_e32 v5, 0
	buffer_load_dwordx3 v[1:3], v[4:5], s[4:7], 0 addr64
	v_lshlrev_b32_e32 v6, 4, v0
	v_add_i32_e32 v0, vcc, 1, v0
	v_and_b32_e32 v0, 63, v0
	v_lshlrev_b32_e32 v0, 4, v0
	s_mov_b32 m0, -1
	s_mov_b64 s[4:5], s[2:3]
	s_waitcnt vmcnt(0)
	ds_write_b96 v6, v[1:3]
	; wave barrier
	ds_read_b96 v[0:2], v0
	s_waitcnt lgkmcnt(0)
	buffer_store_dwordx3 v[0:2], v[4:5], s[4:7], 0 addr64
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel lds96
		.amdhsa_group_segment_fixed_size 1024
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
		.amdhsa_next_free_vgpr 7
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
	.size	lds96, .Lfunc_end0-lds96
                                        ; -- End function
	.set lds96.num_vgpr, 7
	.set lds96.num_agpr, 0
	.set lds96.numbered_sgpr, 8
	.set lds96.private_seg_size, 0
	.set lds96.uses_vcc, 1
	.set lds96.uses_flat_scratch, 0
	.set lds96.has_dyn_sized_stack, 0
	.set lds96.has_recursion, 0
	.set lds96.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 104
; TotalNumSgprs: 10
; NumVgprs: 7
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 1024 bytes/workgroup (compile time only)
; SGPRBlocks: 1
; VGPRBlocks: 1
; NumSGPRsForWavesPerEU: 10
; NumVGPRsForWavesPerEU: 7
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
	.protected	__clang_ocl_kern_imp_lds96 ; -- Begin function __clang_ocl_kern_imp_lds96
	.globl	__clang_ocl_kern_imp_lds96
	.p2align	2
	.type	__clang_ocl_kern_imp_lds96,@function
__clang_ocl_kern_imp_lds96:             ; @__clang_ocl_kern_imp_lds96
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v4, 0x3ff, v31
	v_mul_u32_u24_e32 v4, 3, v4
	v_lshlrev_b32_e32 v7, 2, v4
	v_add_i32_e32 v0, vcc, v0, v7
	s_mov_b32 s6, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	buffer_load_dwordx3 v[4:6], v[0:1], s[4:7], 0 addr64
	s_mov_b64 s[8:9], 0xc8
	s_mov_b32 m0, -1
	s_load_dwordx2 s[0:1], s[8:9], 0x0
	s_waitcnt lgkmcnt(0)
	s_trap 2
	s_waitcnt vmcnt(0)
	ds_write_b96 v0, v[4:6]
	; wave barrier
	ds_read_b96 v[4:6], v0
	v_add_i32_e32 v0, vcc, v2, v7
	v_addc_u32_e32 v1, vcc, 0, v3, vcc
	s_waitcnt lgkmcnt(0)
	buffer_store_dwordx3 v[4:6], v[0:1], s[4:7], 0 addr64
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end1:
	.size	__clang_ocl_kern_imp_lds96, .Lfunc_end1-__clang_ocl_kern_imp_lds96
                                        ; -- End function
	.set __clang_ocl_kern_imp_lds96.num_vgpr, 32
	.set __clang_ocl_kern_imp_lds96.num_agpr, 0
	.set __clang_ocl_kern_imp_lds96.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_lds96.private_seg_size, 0
	.set __clang_ocl_kern_imp_lds96.uses_vcc, 1
	.set __clang_ocl_kern_imp_lds96.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_lds96.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_lds96.has_recursion, 0
	.set __clang_ocl_kern_imp_lds96.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 128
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
	.addrsig_sym lds96.tile
	.amdgpu_metadata
---
amdhsa.kernels:
  - .args:
      - .address_space:  global
        .is_const:       true
        .offset:         0
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .address_space:  global
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
    .group_segment_fixed_size: 1024
    .kernarg_segment_align: 8
    .kernarg_segment_size: 16
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 64
    .name:           lds96
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 64
      - 1
      - 1
    .sgpr_count:     10
    .sgpr_spill_count: 0
    .symbol:         lds96.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     7
    .vgpr_spill_count: 0
    .wavefront_size: 64
amdhsa.target:   amdgcn-amd-amdhsa--gfx704
amdhsa.version:
  - 1
  - 2
...

	.end_amdgpu_metadata
