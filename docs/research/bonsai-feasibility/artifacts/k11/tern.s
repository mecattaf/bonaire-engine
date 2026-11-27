	.amdgcn_target "amdgcn-amd-amdhsa--gfx704"
	.amdhsa_code_object_version 6
	.text
	.protected	ta_mv                   ; -- Begin function ta_mv
	.globl	ta_mv
	.p2align	8
	.type	ta_mv,@function
ta_mv:                                  ; @ta_mv
; %bb.0:
	s_load_dword s33, s[4:5], 0x8
	v_readfirstlane_b32 s7, v0
	v_and_b32_e32 v3, 63, v0
	s_lshr_b32 s28, s7, 6
	v_mov_b32_e32 v5, 0
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s28, s33
	v_lshlrev_b32_e32 v4, 2, v3
	s_cbranch_scc1 .LBB0_3
; %bb.1:
	v_mov_b32_e32 v6, 0x700
	v_mad_u64_u32 v[1:2], s[0:1], s6, v6, 0
	s_load_dwordx4 s[0:3], s[4:5], 0x0
	s_load_dwordx2 s[30:31], s[4:5], 0x4
	s_mov_b32 s29, 0
	v_mul_lo_u32 v5, v2, s33
	s_mov_b32 s27, 0x100f000
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v8, s1
	v_mov_b32_e32 v7, s0
	v_mad_u64_u32 v[1:2], s[0:1], v1, s33, v[7:8]
	s_lshl_b32 s0, s28, 7
	s_mov_b32 s26, s29
	v_add_i32_e32 v2, vcc, v5, v2
	v_add_i32_e32 v1, vcc, v1, v4
	v_mov_b32_e32 v5, 0
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	s_mov_b32 s24, s29
	s_mov_b32 s25, s29
.LBB0_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[11:12], s[8:9], s28, v6, v[1:2]
	s_mov_b32 s1, s29
	s_lshl_b64 s[8:9], s[0:1], 2
	buffer_load_dword v13, v[11:12], s[24:27], 0 addr64
	buffer_load_dword v14, v[11:12], s[24:27], 0 addr64 offset:256
	buffer_load_dword v15, v[11:12], s[24:27], 0 addr64 offset:512
	buffer_load_dword v10, v[11:12], s[24:27], 0 addr64 offset:768
	buffer_load_dword v9, v[11:12], s[24:27], 0 addr64 offset:1024
	buffer_load_dword v8, v[11:12], s[24:27], 0 addr64 offset:1280
	buffer_load_dword v7, v[11:12], s[24:27], 0 addr64 offset:1536
	s_add_u32 s34, s2, s8
	s_addc_u32 s35, s3, s9
	s_load_dwordx16 s[80:95], s[34:35], 0x0
	s_load_dwordx16 s[52:67], s[34:35], 0x10
	s_load_dwordx16 s[36:51], s[34:35], 0x20
	s_load_dwordx16 s[8:23], s[34:35], 0x30
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v12, 0xff00ff, v13
	v_lshrrev_b32_e32 v11, 8, v13
	v_mul_u32_u24_e32 v12, 3, v12
	s_waitcnt vmcnt(3)
	v_lshrrev_b32_e32 v17, 8, v10
	v_and_b32_e32 v10, 0xff00ff, v10
	v_and_b32_e32 v18, 0xff00ff, v11
	v_mul_u32_u24_e32 v11, 3, v10
	v_cvt_f32_ubyte3_e32 v10, v12
	v_mul_u32_u24_e32 v18, 3, v18
	v_cvt_f32_ubyte1_e32 v19, v12
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v10, s82, v10
	v_and_b32_e32 v20, 0xff00ff, v12
	v_cvt_f32_ubyte1_e32 v26, v18
	v_mac_f32_e32 v10, s80, v19
	v_cvt_f32_ubyte3_e32 v27, v18
	v_mul_u32_u24_e32 v20, 3, v20
	v_mac_f32_e32 v10, s81, v26
	v_and_b32_e32 v18, 0xff00ff, v18
	v_cvt_f32_ubyte1_e32 v19, v20
	v_mac_f32_e32 v10, s83, v27
	v_mul_u32_u24_e32 v18, 3, v18
	v_cvt_f32_ubyte3_e32 v34, v20
	v_mac_f32_e32 v10, s52, v19
	v_and_b32_e32 v20, 0xff00ff, v20
	v_cvt_f32_ubyte1_e32 v26, v18
	v_mac_f32_e32 v10, s54, v34
	v_cvt_f32_ubyte3_e32 v39, v18
	v_mul_u32_u24_e32 v20, 3, v20
	v_mac_f32_e32 v10, s53, v26
	v_and_b32_e32 v18, 0xff00ff, v18
	v_cvt_f32_ubyte1_e32 v27, v20
	v_mac_f32_e32 v10, s55, v39
	v_mul_u32_u24_e32 v18, 3, v18
	v_cvt_f32_ubyte3_e32 v44, v20
	v_mac_f32_e32 v10, s36, v27
	v_and_b32_e32 v20, 0xff00ff, v20
	v_cvt_f32_ubyte1_e32 v19, v18
	v_mac_f32_e32 v10, s38, v44
	v_cvt_f32_ubyte3_e32 v49, v18
	v_mul_u32_u24_e32 v20, 3, v20
	v_mac_f32_e32 v10, s37, v19
	v_and_b32_e32 v18, 0xff00ff, v18
	v_cvt_f32_ubyte1_e32 v34, v20
	v_mac_f32_e32 v10, s39, v49
	s_load_dwordx16 s[68:83], s[34:35], 0x40
	v_mul_u32_u24_e32 v18, 3, v18
	v_cvt_f32_ubyte3_e32 v54, v20
	v_mac_f32_e32 v10, s8, v34
	v_and_b32_e32 v20, 0xff00ff, v20
	v_cvt_f32_ubyte1_e32 v26, v18
	v_mac_f32_e32 v10, s10, v54
	v_cvt_f32_ubyte3_e32 v59, v18
	v_mul_u32_u24_e32 v20, 3, v20
	v_mac_f32_e32 v10, s9, v26
	v_and_b32_e32 v18, 0xff00ff, v18
	v_cvt_f32_ubyte1_e32 v27, v20
	v_mac_f32_e32 v10, s11, v59
	v_mul_u32_u24_e32 v18, 3, v18
	v_cvt_f32_ubyte3_e32 v20, v20
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v10, s68, v27
	v_lshrrev_b32_e32 v13, 8, v14
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v49, v18
	v_mac_f32_e32 v10, s70, v20
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v10, s69, v49
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v21, v14
	v_mac_f32_e32 v10, s71, v18
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v22, v14
	v_mac_f32_e32 v10, s84, v21
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v28, v13
	v_mac_f32_e32 v10, s86, v22
	v_cvt_f32_ubyte3_e32 v29, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_mac_f32_e32 v10, s85, v28
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v35, v14
	v_mac_f32_e32 v10, s87, v29
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v36, v14
	v_mac_f32_e32 v10, s56, v35
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v40, v13
	v_mac_f32_e32 v10, s58, v36
	v_cvt_f32_ubyte3_e32 v41, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_mac_f32_e32 v10, s57, v40
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v45, v14
	v_mac_f32_e32 v10, s59, v41
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v46, v14
	v_mac_f32_e32 v10, s40, v45
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v50, v13
	v_mac_f32_e32 v10, s42, v46
	v_cvt_f32_ubyte3_e32 v51, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_mac_f32_e32 v10, s41, v50
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v55, v14
	v_mac_f32_e32 v10, s43, v51
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v56, v14
	v_mac_f32_e32 v10, s12, v55
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v60, v13
	v_mac_f32_e32 v10, s14, v56
	v_cvt_f32_ubyte3_e32 v61, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_mac_f32_e32 v10, s13, v60
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v44, v14
	v_mac_f32_e32 v10, s15, v61
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v10, s72, v44
	v_lshrrev_b32_e32 v16, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v34, v13
	v_mac_f32_e32 v10, s74, v14
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v10, s73, v34
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte1_e32 v23, v15
	v_mac_f32_e32 v10, s75, v13
	v_mul_u32_u24_e32 v16, 3, v16
	v_cvt_f32_ubyte3_e32 v24, v15
	v_mac_f32_e32 v10, s88, v23
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v30, v16
	v_mac_f32_e32 v10, s90, v24
	v_cvt_f32_ubyte3_e32 v31, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s89, v30
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte1_e32 v37, v15
	v_mac_f32_e32 v10, s91, v31
	v_mul_u32_u24_e32 v16, 3, v16
	v_cvt_f32_ubyte3_e32 v38, v15
	v_mac_f32_e32 v10, s60, v37
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v42, v16
	v_mac_f32_e32 v10, s62, v38
	v_cvt_f32_ubyte3_e32 v43, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s61, v42
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte1_e32 v47, v15
	v_mac_f32_e32 v10, s63, v43
	v_mul_u32_u24_e32 v16, 3, v16
	v_cvt_f32_ubyte3_e32 v48, v15
	v_mac_f32_e32 v10, s44, v47
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v52, v16
	v_mac_f32_e32 v10, s46, v48
	v_cvt_f32_ubyte3_e32 v53, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s45, v52
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte1_e32 v57, v15
	v_mac_f32_e32 v10, s47, v53
	v_mul_u32_u24_e32 v16, 3, v16
	v_cvt_f32_ubyte3_e32 v58, v15
	v_mac_f32_e32 v10, s16, v57
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v62, v16
	v_mac_f32_e32 v10, s18, v58
	v_cvt_f32_ubyte3_e32 v39, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s17, v62
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte1_e32 v19, v15
	v_mac_f32_e32 v10, s19, v39
	v_mul_u32_u24_e32 v16, 3, v16
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v10, s76, v19
	v_cvt_f32_ubyte1_e32 v54, v16
	v_mac_f32_e32 v10, s78, v15
	v_and_b32_e32 v17, 0xff00ff, v17
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v10, s77, v54
	v_mul_u32_u24_e32 v12, 3, v17
	v_cvt_f32_ubyte1_e32 v17, v11
	v_mac_f32_e32 v10, s79, v16
	v_cvt_f32_ubyte3_e32 v25, v11
	v_mac_f32_e32 v10, s92, v17
	v_cvt_f32_ubyte1_e32 v32, v12
	v_mac_f32_e32 v10, s94, v25
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte3_e32 v33, v12
	v_mac_f32_e32 v10, s93, v32
	v_mul_u32_u24_e32 v11, 3, v11
	v_mac_f32_e32 v10, s95, v33
	v_and_b32_e32 v12, 0xff00ff, v12
	v_cvt_f32_ubyte1_e32 v13, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_cvt_f32_ubyte3_e32 v14, v11
	v_mac_f32_e32 v10, s64, v13
	v_cvt_f32_ubyte1_e32 v15, v12
	v_mac_f32_e32 v10, s66, v14
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte3_e32 v16, v12
	v_mac_f32_e32 v10, s65, v15
	v_mul_u32_u24_e32 v11, 3, v11
	v_mac_f32_e32 v10, s67, v16
	v_and_b32_e32 v12, 0xff00ff, v12
	v_cvt_f32_ubyte1_e32 v13, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_cvt_f32_ubyte3_e32 v14, v11
	v_mac_f32_e32 v10, s48, v13
	v_cvt_f32_ubyte1_e32 v15, v12
	v_mac_f32_e32 v10, s50, v14
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte3_e32 v16, v12
	v_mac_f32_e32 v10, s49, v15
	v_mul_u32_u24_e32 v11, 3, v11
	v_mac_f32_e32 v10, s51, v16
	v_and_b32_e32 v12, 0xff00ff, v12
	v_cvt_f32_ubyte1_e32 v13, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_cvt_f32_ubyte3_e32 v14, v11
	v_mac_f32_e32 v10, s20, v13
	v_cvt_f32_ubyte1_e32 v15, v12
	v_mac_f32_e32 v10, s22, v14
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte3_e32 v16, v12
	v_mac_f32_e32 v10, s21, v15
	v_mul_u32_u24_e32 v11, 3, v11
	s_load_dwordx16 s[52:67], s[34:35], 0x50
	v_mac_f32_e32 v10, s23, v16
	v_and_b32_e32 v12, 0xff00ff, v12
	v_cvt_f32_ubyte1_e32 v54, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_cvt_f32_ubyte3_e32 v11, v11
	v_mac_f32_e32 v10, s80, v54
	s_waitcnt vmcnt(2)
	v_lshrrev_b32_e32 v13, 8, v9
	v_and_b32_e32 v9, 0xff00ff, v9
	v_cvt_f32_ubyte1_e32 v58, v12
	v_mac_f32_e32 v10, s82, v11
	v_mul_u32_u24_e32 v9, 3, v9
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v10, s81, v58
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v16, 8, v7
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v17, v9
	v_mac_f32_e32 v10, s83, v12
	v_and_b32_e32 v15, 0xff, v7
	v_and_b32_e32 v16, 0xff0000, v16
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v18, v9
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v10, s52, v17
	v_and_b32_e32 v9, 0xff00ff, v9
	v_or_b32_e32 v15, v16, v15
	v_cvt_f32_ubyte1_e32 v16, v13
	v_mac_f32_e32 v10, s54, v18
	v_cvt_f32_ubyte3_e32 v21, v13
	v_mul_u32_u24_e32 v9, 3, v9
	v_mac_f32_e32 v10, s53, v16
	s_load_dwordx16 s[36:51], s[34:35], 0x60
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v24, v9
	v_mac_f32_e32 v10, s55, v21
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v25, v9
	v_mac_f32_e32 v10, s60, v24
	v_and_b32_e32 v9, 0xff00ff, v9
	v_cvt_f32_ubyte1_e32 v30, v13
	v_mac_f32_e32 v10, s62, v25
	v_cvt_f32_ubyte3_e32 v31, v13
	v_mul_u32_u24_e32 v9, 3, v9
	v_mac_f32_e32 v10, s61, v30
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v34, v9
	v_mac_f32_e32 v10, s63, v31
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v35, v9
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v10, s36, v34
	v_and_b32_e32 v9, 0xff00ff, v9
	v_cvt_f32_ubyte1_e32 v40, v13
	v_mac_f32_e32 v10, s38, v35
	v_cvt_f32_ubyte3_e32 v41, v13
	v_mul_u32_u24_e32 v9, 3, v9
	v_mac_f32_e32 v10, s37, v40
	s_load_dwordx16 s[8:23], s[34:35], 0x70
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v44, v9
	v_mac_f32_e32 v10, s39, v41
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v45, v9
	v_mac_f32_e32 v10, s44, v44
	v_and_b32_e32 v9, 0xff00ff, v9
	v_cvt_f32_ubyte1_e32 v50, v13
	v_mac_f32_e32 v10, s46, v45
	v_cvt_f32_ubyte3_e32 v51, v13
	v_mul_u32_u24_e32 v9, 3, v9
	v_mac_f32_e32 v10, s45, v50
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte1_e32 v55, v9
	v_mac_f32_e32 v10, s47, v51
	v_mul_u32_u24_e32 v13, 3, v13
	v_cvt_f32_ubyte3_e32 v9, v9
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v10, s8, v55
	v_lshrrev_b32_e32 v14, 8, v8
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v59, v13
	v_mac_f32_e32 v10, s10, v9
	v_mul_u32_u24_e32 v8, 3, v8
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v10, s9, v59
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v19, v8
	v_mac_f32_e32 v10, s11, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v20, v8
	v_mac_f32_e32 v10, s56, v19
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v22, v14
	v_mac_f32_e32 v10, s58, v20
	v_cvt_f32_ubyte3_e32 v23, v14
	v_mul_u32_u24_e32 v8, 3, v8
	v_mac_f32_e32 v10, s57, v22
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v26, v8
	v_mac_f32_e32 v10, s59, v23
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v27, v8
	v_mac_f32_e32 v10, s64, v26
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v32, v14
	v_mac_f32_e32 v10, s66, v27
	v_cvt_f32_ubyte3_e32 v33, v14
	v_mul_u32_u24_e32 v8, 3, v8
	v_mac_f32_e32 v10, s65, v32
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v36, v8
	v_mac_f32_e32 v10, s67, v33
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v37, v8
	v_mac_f32_e32 v10, s40, v36
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v42, v14
	v_mac_f32_e32 v10, s42, v37
	v_cvt_f32_ubyte3_e32 v43, v14
	v_mul_u32_u24_e32 v8, 3, v8
	v_mac_f32_e32 v10, s41, v42
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v46, v8
	v_mac_f32_e32 v10, s43, v43
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v47, v8
	v_mac_f32_e32 v10, s48, v46
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v52, v14
	v_mac_f32_e32 v10, s50, v47
	v_cvt_f32_ubyte3_e32 v53, v14
	v_mul_u32_u24_e32 v8, 3, v8
	v_mac_f32_e32 v10, s49, v52
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v56, v8
	v_mac_f32_e32 v10, s51, v53
	v_mul_u32_u24_e32 v14, 3, v14
	v_cvt_f32_ubyte3_e32 v8, v8
	v_mac_f32_e32 v10, s12, v56
	v_cvt_f32_ubyte1_e32 v60, v14
	v_mac_f32_e32 v10, s14, v8
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v10, s13, v60
	v_cvt_f32_ubyte1_e32 v28, v15
	v_cvt_f32_ubyte3_e32 v29, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mac_f32_e32 v10, s15, v14
	s_lshl_b64 s[68:69], s[28:29], 2
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s16, v28
	s_add_u32 s34, s30, s68
	v_cvt_f32_ubyte1_e32 v38, v15
	v_cvt_f32_ubyte3_e32 v39, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mac_f32_e32 v10, s17, v29
	s_addc_u32 s35, s31, s69
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s18, v38
	s_load_dword s1, s[34:35], 0x0
	v_cvt_f32_ubyte1_e32 v48, v15
	v_cvt_f32_ubyte3_e32 v49, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mac_f32_e32 v10, s19, v39
	v_lshrrev_b32_e32 v7, 16, v7
	v_mul_u32_u24_e32 v15, 3, v15
	v_mac_f32_e32 v10, s20, v48
	v_cvt_f32_f16_e32 v7, v7
	v_cvt_f32_ubyte1_e32 v57, v15
	v_mac_f32_e32 v10, s21, v49
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v10, s22, v57
	v_mac_f32_e32 v10, s23, v15
	s_add_i32 s28, s28, 4
	s_addk_i32 s0, 0x200
	s_waitcnt lgkmcnt(0)
	v_subrev_f32_e32 v8, s1, v10
	s_cmp_ge_u32 s28, s33
	v_mac_f32_e32 v5, v8, v7
	s_cbranch_scc0 .LBB0_2
.LBB0_3:
	s_load_dwordx2 s[0:1], s[4:5], 0x6
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s7, 64
	ds_write_b32 v0, v5
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB0_5
; %bb.4:
	ds_read2st64_b32 v[0:1], v4 offset1:1
	ds_read2st64_b32 v[4:5], v4 offset0:2 offset1:3
	s_lshl_b32 s2, s6, 6
	v_mov_b32_e32 v7, 0
	v_or_b32_e32 v6, s2, v3
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v0, v1, v0
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v0, v0, v4
	v_add_f32_e32 v2, v0, v5
	v_lshl_b64 v[0:1], v[6:7], 2
	s_mov_b32 s3, 0x100f000
	s_mov_b32 s2, 0
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
.LBB0_5:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ta_mv
		.amdhsa_group_segment_fixed_size 1024
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 36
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
		.amdhsa_next_free_vgpr 63
		.amdhsa_next_free_sgpr 96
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
	.size	ta_mv, .Lfunc_end0-ta_mv
                                        ; -- End function
	.set ta_mv.num_vgpr, 63
	.set ta_mv.num_agpr, 0
	.set ta_mv.numbered_sgpr, 96
	.set ta_mv.private_seg_size, 0
	.set ta_mv.uses_vcc, 1
	.set ta_mv.uses_flat_scratch, 0
	.set ta_mv.has_dyn_sized_stack, 0
	.set ta_mv.has_recursion, 0
	.set ta_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 2280
; TotalNumSgprs: 98
; NumVgprs: 63
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 1024 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 15
; NumSGPRsForWavesPerEU: 98
; NumVGPRsForWavesPerEU: 63
; Occupancy: 4
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ta_mv ; -- Begin function __clang_ocl_kern_imp_ta_mv
	.globl	__clang_ocl_kern_imp_ta_mv
	.p2align	2
	.type	__clang_ocl_kern_imp_ta_mv,@function
__clang_ocl_kern_imp_ta_mv:             ; @__clang_ocl_kern_imp_ta_mv
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v9, 0x3ff, v31
	v_readfirstlane_b32 s13, v9
	s_lshr_b32 s16, s13, 6
	v_and_b32_e32 v11, 63, v9
	v_cmp_lt_u32_e32 vcc, s16, v8
	v_mov_b32_e32 v12, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB1_4
; %bb.1:
	v_mov_b32_e32 v13, 0x700
	v_mad_u64_u32 v[9:10], s[4:5], s12, v13, 0
	s_mov_b32 s17, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v10, v10, v8
	v_mad_u64_u32 v[0:1], s[4:5], v9, v8, v[0:1]
	v_lshlrev_b32_e32 v9, 2, v11
	s_mov_b32 s6, s17
	v_add_i32_e32 v1, vcc, v10, v1
	v_add_i32_e32 v0, vcc, v0, v9
	v_mov_b32_e32 v12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s20, s16, 7
	s_mov_b64 s[18:19], 0
	s_mov_b32 s8, s17
	s_mov_b32 s9, s17
	s_mov_b64 s[10:11], s[6:7]
.LBB1_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[9:10], s[4:5], s16, v13, v[0:1]
	s_mov_b32 s21, s17
	s_lshl_b64 s[4:5], s[20:21], 2
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64
	s_addk_i32 s20, 0x200
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v14, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v14
	v_cvt_f32_ubyte3_e32 v14, v20
	v_mul_f32_e32 v14, v17, v14
	v_cvt_f32_ubyte1_e32 v17, v20
	v_mac_f32_e32 v14, v15, v17
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:64
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:128
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:192
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:256
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:256
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:16
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:80
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:144
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:208
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:272
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:512
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:32
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:96
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:160
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:224
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:288
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:768
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:48
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:112
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:176
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:240
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:304
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:1024
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:320
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:352
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:384
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:416
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:448
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:1280
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:336
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:368
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:400
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:432
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v19, 3, v15
	v_cvt_f32_ubyte1_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v18, v15
	v_and_b32_e32 v15, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:464
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_and_b32_e32 v15, 0xff00ff, v19
	v_mul_u32_u24_e32 v15, 3, v15
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:480
	buffer_load_dword v9, v[9:10], s[8:11], 0 addr64 offset:1536
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v19, 8, v9
	v_and_b32_e32 v10, 0xff, v9
	v_and_b32_e32 v19, 0xff0000, v19
	v_or_b32_e32 v10, v19, v10
	v_mul_u32_u24_e32 v10, 3, v10
	v_cvt_f32_ubyte1_e32 v19, v10
	v_mac_f32_e32 v14, v15, v19
	v_cvt_f32_ubyte3_e32 v15, v10
	v_and_b32_e32 v10, 0xff00ff, v10
	v_mul_u32_u24_e32 v10, 3, v10
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte1_e32 v15, v10
	v_mac_f32_e32 v14, v17, v15
	v_cvt_f32_ubyte3_e32 v15, v10
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:496
	v_and_b32_e32 v10, 0xff00ff, v10
	v_mul_u32_u24_e32 v10, 3, v10
	v_cvt_f32_ubyte1_e32 v19, v10
	s_lshl_b64 s[4:5], s[16:17], 2
	v_lshrrev_b32_e32 v9, 16, v9
	v_cvt_f32_f16_e32 v9, v9
	s_add_i32 s16, s16, 4
	v_cmp_ge_u32_e32 vcc, s16, v8
	s_or_b64 s[18:19], vcc, s[18:19]
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v19
	v_cvt_f32_ubyte3_e32 v15, v10
	v_and_b32_e32 v10, 0xff00ff, v10
	v_mul_u32_u24_e32 v10, 3, v10
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte1_e32 v15, v10
	v_mac_f32_e32 v14, v17, v15
	buffer_load_dword v15, v[4:5], s[4:7], 0 addr64
	v_cvt_f32_ubyte3_e32 v10, v10
	v_mac_f32_e32 v14, v18, v10
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v10, v14, v15
	v_mac_f32_e32 v12, v10, v9
	s_andn2_b64 exec, exec, s[18:19]
	s_cbranch_execnz .LBB1_2
; %bb.3:
	s_or_b64 exec, exec, s[18:19]
.LBB1_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v12
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB1_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_read_b32 v1, v0
	s_lshl_b32 s4, s12, 6
	v_or_b32_e32 v0, s4, v11
	s_mov_b32 s6, 0
	s_mov_b32 s7, 0x100f000
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v2, v1, v1
	v_add_f32_e32 v2, v2, v1
	v_add_f32_e32 v2, v2, v1
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[0:1], v[0:1], 2
	s_mov_b32 s4, s6
	v_add_i32_e32 v0, vcc, v6, v0
	s_mov_b32 s5, s6
	v_addc_u32_e32 v1, vcc, v7, v1, vcc
	buffer_store_dword v2, v[0:1], s[4:7], 0 addr64
.LBB1_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end1:
	.size	__clang_ocl_kern_imp_ta_mv, .Lfunc_end1-__clang_ocl_kern_imp_ta_mv
                                        ; -- End function
	.set __clang_ocl_kern_imp_ta_mv.num_vgpr, 32
	.set __clang_ocl_kern_imp_ta_mv.num_agpr, 0
	.set __clang_ocl_kern_imp_ta_mv.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ta_mv.private_seg_size, 0
	.set __clang_ocl_kern_imp_ta_mv.uses_vcc, 1
	.set __clang_ocl_kern_imp_ta_mv.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ta_mv.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ta_mv.has_recursion, 0
	.set __clang_ocl_kern_imp_ta_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 2648
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	ta2_mv                  ; -- Begin function ta2_mv
	.globl	ta2_mv
	.p2align	8
	.type	ta2_mv,@function
ta2_mv:                                 ; @ta2_mv
; %bb.0:
	s_load_dword s33, s[4:5], 0x8
	v_readfirstlane_b32 s91, v0
	v_and_b32_e32 v3, 63, v0
	s_lshr_b32 s88, s91, 6
	s_mov_b32 s90, s6
	s_mov_b64 s[86:87], s[4:5]
	v_mov_b32_e32 v5, 0
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s88, s33
	v_lshlrev_b32_e32 v4, 2, v3
	s_cbranch_scc1 .LBB2_3
; %bb.1:
	v_mov_b32_e32 v6, 0x700
	v_mad_u64_u32 v[1:2], s[0:1], s90, v6, 0
	s_load_dwordx4 s[0:3], s[86:87], 0x0
	s_load_dwordx2 s[4:5], s[86:87], 0x4
	s_mov_b32 s89, 0
	v_mul_lo_u32 v5, v2, s33
	s_lshl_b32 s84, s88, 7
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v8, s1
	v_mov_b32_e32 v7, s0
	v_mad_u64_u32 v[1:2], s[0:1], v1, s33, v[7:8]
	s_mov_b32 s95, 0x100f000
	s_mov_b32 s94, s89
	v_add_i32_e32 v2, vcc, v5, v2
	v_add_i32_e32 v1, vcc, v1, v4
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	v_mov_b32_e32 v5, 0
	s_mov_b64 vcc, s[4:5]
	s_mov_b32 s92, s89
	s_mov_b32 s93, s89
.LBB2_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[12:13], s[0:1], s88, v6, v[1:2]
	s_mov_b32 s85, s89
	s_lshl_b64 s[0:1], s[84:85], 2
	buffer_load_dword v10, v[12:13], s[92:95], 0 addr64
	buffer_load_dword v14, v[12:13], s[92:95], 0 addr64 offset:256
	buffer_load_dword v15, v[12:13], s[92:95], 0 addr64 offset:512
	buffer_load_dword v11, v[12:13], s[92:95], 0 addr64 offset:768
	buffer_load_dword v9, v[12:13], s[92:95], 0 addr64 offset:1024
	buffer_load_dword v8, v[12:13], s[92:95], 0 addr64 offset:1280
	buffer_load_dword v7, v[12:13], s[92:95], 0 addr64 offset:1536
	s_add_u32 s34, s2, s0
	s_addc_u32 s35, s3, s1
	s_load_dwordx16 s[68:83], s[34:35], 0x0
	s_load_dwordx16 s[52:67], s[34:35], 0x10
	s_load_dwordx16 s[36:51], s[34:35], 0x20
	s_load_dwordx16 s[16:31], s[34:35], 0x30
	s_lshl_b64 s[0:1], s[88:89], 2
	s_add_u32 s0, vcc_lo, s0
	s_addc_u32 s1, vcc_hi, s1
	s_load_dword s0, s[0:1], 0x0
	s_add_i32 s88, s88, 4
	s_addk_i32 s84, 0x200
	s_cmp_ge_u32 s88, s33
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v12, 0xff00ff, v10
	v_lshrrev_b32_e32 v13, 8, v10
	v_mul_u32_u24_e32 v18, 3, v12
	v_and_b32_e32 v13, 0xff00ff, v13
	v_mul_u32_u24_e32 v19, 9, v12
	v_mul_u32_u24_e32 v20, 27, v12
	v_mul_u32_u24_e32 v21, 0x51, v12
	v_mul_u32_u24_e32 v12, 0xf3, v12
	v_cvt_f32_ubyte1_e32 v32, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mul_u32_u24_e32 v31, 3, v13
	v_cvt_f32_ubyte1_e32 v39, v12
	v_cvt_f32_ubyte3_e32 v40, v12
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v12, s70, v18
	v_cvt_f32_ubyte1_e32 v18, v31
	v_mac_f32_e32 v12, s68, v32
	v_cvt_f32_ubyte3_e32 v31, v31
	v_mac_f32_e32 v12, s69, v18
	v_cvt_f32_ubyte1_e32 v34, v19
	v_mac_f32_e32 v12, s71, v31
	v_mul_u32_u24_e32 v33, 9, v13
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v12, s52, v34
	v_cvt_f32_ubyte1_e32 v61, v33
	v_mac_f32_e32 v12, s54, v19
	v_cvt_f32_ubyte3_e32 v33, v33
	v_mac_f32_e32 v12, s53, v61
	v_cvt_f32_ubyte1_e32 v36, v20
	v_mac_f32_e32 v12, s55, v33
	v_mul_u32_u24_e32 v35, 27, v13
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v12, s36, v36
	v_cvt_f32_ubyte1_e32 v62, v35
	v_mac_f32_e32 v12, s38, v20
	v_cvt_f32_ubyte3_e32 v35, v35
	v_mac_f32_e32 v12, s37, v62
	v_cvt_f32_ubyte1_e32 v38, v21
	v_mac_f32_e32 v12, s39, v35
	v_mul_u32_u24_e32 v37, 0x51, v13
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v12, s16, v38
	v_cvt_f32_ubyte1_e32 v32, v37
	v_mac_f32_e32 v12, s18, v21
	v_cvt_f32_ubyte3_e32 v37, v37
	v_mac_f32_e32 v12, s17, v32
	v_mac_f32_e32 v12, s19, v37
	s_load_dwordx16 s[4:19], s[34:35], 0x40
	v_mul_u32_u24_e32 v13, 0xf3, v13
	s_waitcnt vmcnt(5)
	v_and_b32_e32 v16, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v18, v13
	v_lshrrev_b32_e32 v14, 8, v14
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v12, s4, v39
	v_mac_f32_e32 v12, s6, v40
	v_mul_u32_u24_e32 v22, 3, v16
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v12, s5, v18
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte1_e32 v42, v22
	v_mac_f32_e32 v12, s7, v13
	v_mul_u32_u24_e32 v41, 3, v14
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v12, s72, v42
	v_cvt_f32_ubyte1_e32 v31, v41
	v_mac_f32_e32 v12, s74, v22
	v_mul_u32_u24_e32 v23, 9, v16
	v_cvt_f32_ubyte3_e32 v41, v41
	v_mac_f32_e32 v12, s73, v31
	v_cvt_f32_ubyte1_e32 v44, v23
	v_mac_f32_e32 v12, s75, v41
	v_mul_u32_u24_e32 v43, 9, v14
	v_cvt_f32_ubyte3_e32 v23, v23
	v_mac_f32_e32 v12, s56, v44
	v_cvt_f32_ubyte1_e32 v34, v43
	v_mac_f32_e32 v12, s58, v23
	v_mul_u32_u24_e32 v24, 27, v16
	v_cvt_f32_ubyte3_e32 v43, v43
	v_mac_f32_e32 v12, s57, v34
	v_cvt_f32_ubyte1_e32 v46, v24
	v_mac_f32_e32 v12, s59, v43
	v_mul_u32_u24_e32 v45, 27, v14
	v_cvt_f32_ubyte3_e32 v24, v24
	v_mac_f32_e32 v12, s40, v46
	v_cvt_f32_ubyte1_e32 v19, v45
	v_mac_f32_e32 v12, s42, v24
	v_mul_u32_u24_e32 v25, 0x51, v16
	v_cvt_f32_ubyte3_e32 v45, v45
	v_mac_f32_e32 v12, s41, v19
	v_cvt_f32_ubyte1_e32 v48, v25
	v_mac_f32_e32 v12, s43, v45
	v_mul_u32_u24_e32 v47, 0x51, v14
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v12, s20, v48
	v_cvt_f32_ubyte1_e32 v61, v47
	v_mac_f32_e32 v12, s22, v25
	v_mul_u32_u24_e32 v16, 0xf3, v16
	v_cvt_f32_ubyte3_e32 v47, v47
	v_mac_f32_e32 v12, s21, v61
	v_cvt_f32_ubyte1_e32 v49, v16
	v_mac_f32_e32 v12, s23, v47
	v_mul_u32_u24_e32 v14, 0xf3, v14
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v12, s8, v49
	s_waitcnt vmcnt(4)
	v_and_b32_e32 v17, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v33, v14
	v_mac_f32_e32 v12, s10, v16
	v_lshrrev_b32_e32 v15, 8, v15
	v_mul_u32_u24_e32 v26, 3, v17
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v12, s9, v33
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte1_e32 v51, v26
	v_mac_f32_e32 v12, s11, v14
	v_mul_u32_u24_e32 v50, 3, v15
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v12, s76, v51
	v_cvt_f32_ubyte1_e32 v36, v50
	v_mac_f32_e32 v12, s78, v26
	v_mul_u32_u24_e32 v27, 9, v17
	v_cvt_f32_ubyte3_e32 v50, v50
	v_mac_f32_e32 v12, s77, v36
	v_cvt_f32_ubyte1_e32 v53, v27
	v_mac_f32_e32 v12, s79, v50
	v_mul_u32_u24_e32 v52, 9, v15
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v12, s60, v53
	v_cvt_f32_ubyte1_e32 v20, v52
	v_mac_f32_e32 v12, s62, v27
	v_mul_u32_u24_e32 v28, 27, v17
	v_cvt_f32_ubyte3_e32 v52, v52
	v_mac_f32_e32 v12, s61, v20
	v_cvt_f32_ubyte1_e32 v55, v28
	v_mac_f32_e32 v12, s63, v52
	v_mul_u32_u24_e32 v54, 27, v15
	v_cvt_f32_ubyte3_e32 v28, v28
	v_mac_f32_e32 v12, s44, v55
	v_cvt_f32_ubyte1_e32 v62, v54
	v_mac_f32_e32 v12, s46, v28
	v_mul_u32_u24_e32 v29, 0x51, v17
	v_cvt_f32_ubyte3_e32 v54, v54
	v_mac_f32_e32 v12, s45, v62
	v_cvt_f32_ubyte1_e32 v57, v29
	v_mac_f32_e32 v12, s47, v54
	v_mul_u32_u24_e32 v56, 0x51, v15
	v_cvt_f32_ubyte3_e32 v29, v29
	v_mac_f32_e32 v12, s24, v57
	v_cvt_f32_ubyte1_e32 v35, v56
	v_mac_f32_e32 v12, s26, v29
	v_mul_u32_u24_e32 v17, 0xf3, v17
	v_cvt_f32_ubyte3_e32 v56, v56
	v_mac_f32_e32 v12, s25, v35
	v_cvt_f32_ubyte1_e32 v58, v17
	v_mac_f32_e32 v12, s27, v56
	v_mul_u32_u24_e32 v15, 0xf3, v15
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v12, s12, v58
	s_waitcnt vmcnt(3)
	v_and_b32_e32 v10, 0xff00ff, v11
	v_cvt_f32_ubyte1_e32 v38, v15
	v_mac_f32_e32 v12, s14, v17
	v_lshrrev_b32_e32 v11, 8, v11
	v_mul_u32_u24_e32 v30, 3, v10
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v12, s13, v38
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte1_e32 v60, v30
	v_mac_f32_e32 v12, s15, v15
	v_mul_u32_u24_e32 v59, 3, v11
	v_cvt_f32_ubyte3_e32 v30, v30
	v_mac_f32_e32 v12, s80, v60
	v_cvt_f32_ubyte1_e32 v21, v59
	v_mac_f32_e32 v12, s82, v30
	v_cvt_f32_ubyte3_e32 v59, v59
	v_mac_f32_e32 v12, s81, v21
	v_mul_u32_u24_e32 v13, 9, v10
	v_mac_f32_e32 v12, s83, v59
	v_cvt_f32_ubyte1_e32 v15, v13
	v_mul_u32_u24_e32 v14, 9, v11
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v12, s64, v15
	v_cvt_f32_ubyte1_e32 v16, v14
	v_mac_f32_e32 v12, s66, v13
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v12, s65, v16
	v_mul_u32_u24_e32 v13, 27, v10
	v_mac_f32_e32 v12, s67, v14
	v_cvt_f32_ubyte1_e32 v15, v13
	v_mul_u32_u24_e32 v14, 27, v11
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v12, s48, v15
	v_cvt_f32_ubyte1_e32 v16, v14
	v_mac_f32_e32 v12, s50, v13
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v12, s49, v16
	v_mul_u32_u24_e32 v13, 0x51, v10
	v_mac_f32_e32 v12, s51, v14
	v_cvt_f32_ubyte1_e32 v15, v13
	v_mul_u32_u24_e32 v14, 0x51, v11
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v12, s28, v15
	v_cvt_f32_ubyte1_e32 v16, v14
	v_mac_f32_e32 v12, s30, v13
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v12, s29, v16
	v_mul_u32_u24_e32 v10, 0xf3, v10
	s_load_dwordx16 s[52:67], s[34:35], 0x50
	v_mac_f32_e32 v12, s31, v14
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v16, 8, v7
	v_cvt_f32_ubyte1_e32 v25, v10
	v_and_b32_e32 v15, 0xff, v7
	v_and_b32_e32 v16, 0xff0000, v16
	v_mul_u32_u24_e32 v11, 0xf3, v11
	v_cvt_f32_ubyte3_e32 v10, v10
	v_mac_f32_e32 v12, s16, v25
	v_and_b32_e32 v13, 0xff00ff, v9
	v_or_b32_e32 v15, v16, v15
	v_cvt_f32_ubyte1_e32 v16, v11
	v_mac_f32_e32 v12, s18, v10
	v_lshrrev_b32_e32 v9, 8, v9
	v_mul_u32_u24_e32 v17, 3, v13
	v_cvt_f32_ubyte3_e32 v11, v11
	v_mac_f32_e32 v12, s17, v16
	v_and_b32_e32 v9, 0xff00ff, v9
	v_cvt_f32_ubyte1_e32 v27, v17
	v_mac_f32_e32 v12, s19, v11
	v_mul_u32_u24_e32 v26, 3, v9
	v_cvt_f32_ubyte3_e32 v17, v17
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v12, s52, v27
	v_cvt_f32_ubyte1_e32 v44, v26
	v_mac_f32_e32 v12, s54, v17
	v_mul_u32_u24_e32 v18, 9, v13
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v12, s53, v44
	s_load_dwordx16 s[68:83], s[34:35], 0x60
	v_cvt_f32_ubyte1_e32 v29, v18
	v_mac_f32_e32 v12, s55, v26
	v_mul_u32_u24_e32 v28, 9, v9
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v12, s60, v29
	v_cvt_f32_ubyte1_e32 v45, v28
	v_mac_f32_e32 v12, s62, v18
	v_mul_u32_u24_e32 v19, 27, v13
	v_cvt_f32_ubyte3_e32 v28, v28
	v_mac_f32_e32 v12, s61, v45
	v_cvt_f32_ubyte1_e32 v31, v19
	v_mac_f32_e32 v12, s63, v28
	v_mul_u32_u24_e32 v30, 27, v9
	v_cvt_f32_ubyte3_e32 v19, v19
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v12, s68, v31
	v_cvt_f32_ubyte1_e32 v46, v30
	v_mac_f32_e32 v12, s70, v19
	v_mul_u32_u24_e32 v20, 0x51, v13
	v_cvt_f32_ubyte3_e32 v30, v30
	v_mac_f32_e32 v12, s69, v46
	s_load_dwordx16 s[36:51], s[34:35], 0x70
	v_cvt_f32_ubyte1_e32 v33, v20
	v_mac_f32_e32 v12, s71, v30
	v_mul_u32_u24_e32 v32, 0x51, v9
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v12, s76, v33
	v_cvt_f32_ubyte1_e32 v47, v32
	v_mac_f32_e32 v12, s78, v20
	v_mul_u32_u24_e32 v13, 0xf3, v13
	v_cvt_f32_ubyte3_e32 v32, v32
	v_mac_f32_e32 v12, s77, v47
	v_cvt_f32_ubyte1_e32 v34, v13
	v_mac_f32_e32 v12, s79, v32
	v_mul_u32_u24_e32 v9, 0xf3, v9
	v_cvt_f32_ubyte3_e32 v13, v13
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v12, s36, v34
	v_and_b32_e32 v14, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v48, v9
	v_mac_f32_e32 v12, s38, v13
	v_lshrrev_b32_e32 v8, 8, v8
	v_mul_u32_u24_e32 v21, 3, v14
	v_cvt_f32_ubyte3_e32 v9, v9
	v_mac_f32_e32 v12, s37, v48
	v_and_b32_e32 v8, 0xff00ff, v8
	v_cvt_f32_ubyte1_e32 v36, v21
	v_mac_f32_e32 v12, s39, v9
	v_mul_u32_u24_e32 v35, 3, v8
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v12, s56, v36
	v_cvt_f32_ubyte1_e32 v49, v35
	v_mac_f32_e32 v12, s58, v21
	v_mul_u32_u24_e32 v22, 9, v14
	v_cvt_f32_ubyte3_e32 v35, v35
	v_mac_f32_e32 v12, s57, v49
	v_cvt_f32_ubyte1_e32 v38, v22
	v_mac_f32_e32 v12, s59, v35
	v_mul_u32_u24_e32 v37, 9, v8
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v12, s64, v38
	v_cvt_f32_ubyte1_e32 v50, v37
	v_mac_f32_e32 v12, s66, v22
	v_mul_u32_u24_e32 v23, 27, v14
	v_cvt_f32_ubyte3_e32 v37, v37
	v_mac_f32_e32 v12, s65, v50
	v_cvt_f32_ubyte1_e32 v40, v23
	v_mac_f32_e32 v12, s67, v37
	v_mul_u32_u24_e32 v39, 27, v8
	v_cvt_f32_ubyte3_e32 v23, v23
	v_mac_f32_e32 v12, s72, v40
	v_cvt_f32_ubyte1_e32 v51, v39
	v_mac_f32_e32 v12, s74, v23
	v_mul_u32_u24_e32 v24, 0x51, v14
	v_cvt_f32_ubyte3_e32 v39, v39
	v_mac_f32_e32 v12, s73, v51
	v_cvt_f32_ubyte1_e32 v42, v24
	v_mac_f32_e32 v12, s75, v39
	v_mul_u32_u24_e32 v41, 0x51, v8
	v_cvt_f32_ubyte3_e32 v24, v24
	v_mac_f32_e32 v12, s80, v42
	v_cvt_f32_ubyte1_e32 v52, v41
	v_mac_f32_e32 v12, s82, v24
	v_mul_u32_u24_e32 v14, 0xf3, v14
	v_cvt_f32_ubyte3_e32 v41, v41
	v_mac_f32_e32 v12, s81, v52
	v_cvt_f32_ubyte1_e32 v43, v14
	v_mac_f32_e32 v12, s83, v41
	v_mul_u32_u24_e32 v8, 0xf3, v8
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v12, s40, v43
	v_cvt_f32_ubyte1_e32 v53, v8
	v_mac_f32_e32 v12, s42, v14
	v_cvt_f32_ubyte3_e32 v8, v8
	v_mul_u32_u24_e32 v54, 3, v15
	v_mac_f32_e32 v12, s41, v53
	v_cvt_f32_ubyte1_e32 v57, v54
	v_mac_f32_e32 v12, s43, v8
	v_mul_u32_u24_e32 v55, 9, v15
	v_cvt_f32_ubyte3_e32 v54, v54
	v_mac_f32_e32 v12, s44, v57
	v_cvt_f32_ubyte1_e32 v58, v55
	v_mac_f32_e32 v12, s45, v54
	v_mul_u32_u24_e32 v56, 27, v15
	v_cvt_f32_ubyte3_e32 v55, v55
	v_mac_f32_e32 v12, s46, v58
	v_cvt_f32_ubyte1_e32 v59, v56
	v_mac_f32_e32 v12, s47, v55
	v_lshrrev_b32_e32 v7, 16, v7
	v_mul_u32_u24_e32 v15, 0x51, v15
	v_cvt_f32_ubyte3_e32 v56, v56
	v_mac_f32_e32 v12, s48, v59
	v_cvt_f32_f16_e32 v7, v7
	v_cvt_f32_ubyte1_e32 v60, v15
	v_mac_f32_e32 v12, s49, v56
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v12, s50, v60
	v_mac_f32_e32 v12, s51, v15
	v_subrev_f32_e32 v8, s0, v12
	v_mac_f32_e32 v5, v8, v7
	s_cbranch_scc0 .LBB2_2
.LBB2_3:
	s_load_dwordx2 s[0:1], s[86:87], 0x6
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s91, 64
	ds_write_b32 v0, v5
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB2_5
; %bb.4:
	ds_read2st64_b32 v[0:1], v4 offset1:1
	ds_read2st64_b32 v[4:5], v4 offset0:2 offset1:3
	s_lshl_b32 s2, s90, 6
	v_mov_b32_e32 v7, 0
	v_or_b32_e32 v6, s2, v3
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v0, v1, v0
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v0, v0, v4
	v_add_f32_e32 v2, v0, v5
	v_lshl_b64 v[0:1], v[6:7], 2
	s_mov_b32 s3, 0x100f000
	s_mov_b32 s2, 0
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
.LBB2_5:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ta2_mv
		.amdhsa_group_segment_fixed_size 1024
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 36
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
		.amdhsa_next_free_vgpr 63
		.amdhsa_next_free_sgpr 96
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
	.size	ta2_mv, .Lfunc_end2-ta2_mv
                                        ; -- End function
	.set ta2_mv.num_vgpr, 63
	.set ta2_mv.num_agpr, 0
	.set ta2_mv.numbered_sgpr, 96
	.set ta2_mv.private_seg_size, 0
	.set ta2_mv.uses_vcc, 1
	.set ta2_mv.uses_flat_scratch, 0
	.set ta2_mv.has_dyn_sized_stack, 0
	.set ta2_mv.has_recursion, 0
	.set ta2_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 1984
; TotalNumSgprs: 98
; NumVgprs: 63
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 1024 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 15
; NumSGPRsForWavesPerEU: 98
; NumVGPRsForWavesPerEU: 63
; Occupancy: 4
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ta2_mv ; -- Begin function __clang_ocl_kern_imp_ta2_mv
	.globl	__clang_ocl_kern_imp_ta2_mv
	.p2align	2
	.type	__clang_ocl_kern_imp_ta2_mv,@function
__clang_ocl_kern_imp_ta2_mv:            ; @__clang_ocl_kern_imp_ta2_mv
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v9, 0x3ff, v31
	v_readfirstlane_b32 s13, v9
	s_lshr_b32 s16, s13, 6
	v_and_b32_e32 v11, 63, v9
	v_cmp_lt_u32_e32 vcc, s16, v8
	v_mov_b32_e32 v12, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB3_4
; %bb.1:
	v_mov_b32_e32 v13, 0x700
	v_mad_u64_u32 v[9:10], s[4:5], s12, v13, 0
	s_mov_b32 s17, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v10, v10, v8
	v_mad_u64_u32 v[0:1], s[4:5], v9, v8, v[0:1]
	v_lshlrev_b32_e32 v9, 2, v11
	s_mov_b32 s6, s17
	v_add_i32_e32 v1, vcc, v10, v1
	v_add_i32_e32 v0, vcc, v0, v9
	v_mov_b32_e32 v12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s20, s16, 7
	s_mov_b64 s[18:19], 0
	s_mov_b32 s8, s17
	s_mov_b32 s9, s17
	s_mov_b64 s[10:11], s[6:7]
.LBB3_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[9:10], s[4:5], s16, v13, v[0:1]
	s_mov_b32 s21, s17
	s_lshl_b64 s[4:5], s[20:21], 2
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64
	s_addk_i32 s20, 0x200
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v14, 3, v20
	v_cvt_f32_ubyte1_e32 v21, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v14, v17, v14
	v_mac_f32_e32 v14, v15, v21
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:64
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:128
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:192
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:256
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:256
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:16
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v21, 3, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:80
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:144
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:208
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:272
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:512
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:32
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v21, 3, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:96
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:160
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:224
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:288
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:768
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:48
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v21, 3, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:112
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:176
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:240
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:304
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:1024
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:320
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v21, 3, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:352
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:384
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:416
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:448
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	buffer_load_dword v19, v[9:10], s[8:11], 0 addr64 offset:1280
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:336
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_mul_u32_u24_e32 v21, 3, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_lshrrev_b32_e32 v15, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:368
	v_mul_u32_u24_e32 v21, 9, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 9, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:400
	v_mul_u32_u24_e32 v21, 27, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 27, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:432
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v20, 0xf3, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v22
	v_cvt_f32_ubyte3_e32 v15, v21
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0x51, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:464
	v_cvt_f32_ubyte1_e32 v21, v20
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v21
	v_cvt_f32_ubyte3_e32 v15, v20
	v_mac_f32_e32 v14, v17, v15
	v_mul_u32_u24_e32 v15, 0xf3, v19
	v_cvt_f32_ubyte1_e32 v17, v15
	v_mac_f32_e32 v14, v16, v17
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:480
	buffer_load_dword v9, v[9:10], s[8:11], 0 addr64 offset:1536
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v19, 8, v9
	v_and_b32_e32 v10, 0xff, v9
	v_and_b32_e32 v19, 0xff0000, v19
	v_or_b32_e32 v10, v19, v10
	v_mul_u32_u24_e32 v19, 3, v10
	v_cvt_f32_ubyte1_e32 v20, v19
	v_mac_f32_e32 v14, v15, v20
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_mul_u32_u24_e32 v15, 9, v10
	v_cvt_f32_ubyte1_e32 v16, v15
	v_mac_f32_e32 v14, v17, v16
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v14, v18, v15
	buffer_load_dwordx4 v[15:18], v[2:3], s[4:7], 0 addr64 offset:496
	v_mul_u32_u24_e32 v19, 27, v10
	v_cvt_f32_ubyte1_e32 v20, v19
	v_mul_u32_u24_e32 v10, 0x51, v10
	s_lshl_b64 s[4:5], s[16:17], 2
	v_lshrrev_b32_e32 v9, 16, v9
	v_cvt_f32_f16_e32 v9, v9
	s_add_i32 s16, s16, 4
	v_cmp_ge_u32_e32 vcc, s16, v8
	s_or_b64 s[18:19], vcc, s[18:19]
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v14, v15, v20
	v_cvt_f32_ubyte3_e32 v15, v19
	v_mac_f32_e32 v14, v16, v15
	v_cvt_f32_ubyte1_e32 v15, v10
	v_mac_f32_e32 v14, v17, v15
	buffer_load_dword v15, v[4:5], s[4:7], 0 addr64
	v_cvt_f32_ubyte3_e32 v10, v10
	v_mac_f32_e32 v14, v18, v10
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v10, v14, v15
	v_mac_f32_e32 v12, v10, v9
	s_andn2_b64 exec, exec, s[18:19]
	s_cbranch_execnz .LBB3_2
; %bb.3:
	s_or_b64 exec, exec, s[18:19]
.LBB3_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v12
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB3_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_read_b32 v1, v0
	s_lshl_b32 s4, s12, 6
	v_or_b32_e32 v0, s4, v11
	s_mov_b32 s6, 0
	s_mov_b32 s7, 0x100f000
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v2, v1, v1
	v_add_f32_e32 v2, v2, v1
	v_add_f32_e32 v2, v2, v1
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[0:1], v[0:1], 2
	s_mov_b32 s4, s6
	v_add_i32_e32 v0, vcc, v6, v0
	s_mov_b32 s5, s6
	v_addc_u32_e32 v1, vcc, v7, v1, vcc
	buffer_store_dword v2, v[0:1], s[4:7], 0 addr64
.LBB3_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end3:
	.size	__clang_ocl_kern_imp_ta2_mv, .Lfunc_end3-__clang_ocl_kern_imp_ta2_mv
                                        ; -- End function
	.set __clang_ocl_kern_imp_ta2_mv.num_vgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv.num_agpr, 0
	.set __clang_ocl_kern_imp_ta2_mv.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv.private_seg_size, 0
	.set __clang_ocl_kern_imp_ta2_mv.uses_vcc, 1
	.set __clang_ocl_kern_imp_ta2_mv.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ta2_mv.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ta2_mv.has_recursion, 0
	.set __clang_ocl_kern_imp_ta2_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 2344
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	ta2_mv2                 ; -- Begin function ta2_mv2
	.globl	ta2_mv2
	.p2align	8
	.type	ta2_mv2,@function
ta2_mv2:                                ; @ta2_mv2
; %bb.0:
	s_load_dword s0, s[4:5], 0x8
	v_readfirstlane_b32 s2, v0
	v_and_b32_e32 v4, 63, v0
	s_lshr_b32 s33, s2, 6
	v_mov_b32_e32 v7, 0
                                        ; implicit-def: $vgpr22 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s33, s0
	v_lshlrev_b32_e32 v3, 2, v4
	v_mov_b32_e32 v6, 0
	v_writelane_b32 v22, s0, 0
	s_cbranch_scc1 .LBB4_4
; %bb.1:
	v_writelane_b32 v22, s2, 1
	v_mov_b32_e32 v5, 0x700
	v_writelane_b32 v22, s6, 2
	v_mad_u64_u32 v[1:2], s[0:1], s6, v5, 0
	s_load_dwordx4 s[8:11], s[4:5], 0x0
	v_writelane_b32 v22, s4, 3
	s_load_dwordx2 s[0:1], s[4:5], 0x4
	v_writelane_b32 v22, s5, 4
	s_mov_b32 s7, 0x100f000
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[2:3], s[10:11]
	v_mov_b32_e32 v6, s8
	v_writelane_b32 v22, s0, 5
	v_writelane_b32 v22, s1, 6
	v_readlane_b32 s0, v22, 0
	v_mul_lo_u32 v8, v2, s0
	v_writelane_b32 v22, s0, 7
	v_writelane_b32 v22, s1, 8
	v_writelane_b32 v22, s2, 9
	v_mov_b32_e32 v7, s9
	v_writelane_b32 v22, s3, 10
	v_mad_u64_u32 v[1:2], s[0:1], v1, s0, v[6:7]
	s_mov_b32 s9, 0
	s_mov_b32 s8, s9
	v_add_i32_e32 v2, vcc, v8, v2
	s_mov_b32 s6, s9
	s_mov_b64 s[4:5], s[8:9]
	v_add_i32_e32 v1, vcc, v1, v3
	v_writelane_b32 v22, s4, 11
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	s_lshl_b32 s0, s33, 8
	v_writelane_b32 v22, s5, 12
	v_mov_b32_e32 v6, 0
	s_lshl_b32 vcc_lo, s33, 1
	v_writelane_b32 v22, s6, 13
	s_mov_b32 s8, s0
	v_mov_b32_e32 v7, 0
	v_writelane_b32 v22, s7, 14
.LBB4_2:                                ; =>This Inner Loop Header: Depth=1
	v_writelane_b32 v22, s8, 15
	v_mad_u64_u32 v[8:9], s[0:1], s33, v5, v[1:2]
	v_writelane_b32 v22, s9, 16
	v_readlane_b32 s0, v22, 11
	v_readlane_b32 s1, v22, 12
	v_readlane_b32 s2, v22, 13
	v_readlane_b32 s3, v22, 14
	buffer_load_dword v16, v[8:9], s[0:3], 0 addr64
	buffer_load_dword v15, v[8:9], s[0:3], 0 addr64 offset:256
	buffer_load_dword v14, v[8:9], s[0:3], 0 addr64 offset:512
	buffer_load_dword v13, v[8:9], s[0:3], 0 addr64 offset:768
	buffer_load_dword v12, v[8:9], s[0:3], 0 addr64 offset:1024
	buffer_load_dword v11, v[8:9], s[0:3], 0 addr64 offset:1280
	buffer_load_dword v10, v[8:9], s[0:3], 0 addr64 offset:1536
	v_readlane_b32 s4, v22, 7
	v_readlane_b32 s6, v22, 9
	v_readlane_b32 s7, v22, 10
	s_lshl_b64 s[0:1], s[8:9], 2
	s_mov_b64 s[2:3], s[6:7]
	s_add_u32 s34, s2, s0
	v_readlane_b32 s5, v22, 8
	s_addc_u32 s35, s3, s1
	s_load_dwordx16 s[0:15], s[34:35], 0x0
	s_load_dwordx16 s[36:51], s[34:35], 0x10
	s_load_dwordx16 s[16:31], s[34:35], 0x20
	s_load_dwordx16 s[68:83], s[34:35], 0x30
	s_load_dwordx16 s[52:67], s[34:35], 0x80
                                        ; implicit-def: $vgpr21 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[94:95], s[14:15]
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b64 s[90:91], s[10:11]
	v_writelane_b32 v22, s68, 17
	v_writelane_b32 v22, s69, 18
	v_writelane_b32 v22, s70, 19
	v_writelane_b32 v22, s71, 20
	v_writelane_b32 v22, s72, 21
	v_writelane_b32 v22, s73, 22
	v_writelane_b32 v22, s74, 23
	v_writelane_b32 v22, s75, 24
	v_writelane_b32 v22, s76, 25
	v_writelane_b32 v22, s77, 26
	v_writelane_b32 v22, s78, 27
	v_writelane_b32 v22, s79, 28
	v_writelane_b32 v22, s80, 29
	v_writelane_b32 v22, s81, 30
	v_writelane_b32 v22, s82, 31
	v_writelane_b32 v22, s83, 32
	v_writelane_b32 v22, s52, 33
	v_writelane_b32 v22, s53, 34
	v_writelane_b32 v22, s54, 35
	v_writelane_b32 v22, s55, 36
	v_writelane_b32 v22, s56, 37
	v_writelane_b32 v22, s57, 38
	v_writelane_b32 v22, s58, 39
	v_writelane_b32 v22, s59, 40
	v_writelane_b32 v22, s60, 41
	v_writelane_b32 v22, s61, 42
	v_writelane_b32 v22, s62, 43
	v_writelane_b32 v22, s63, 44
	v_writelane_b32 v22, s64, 45
	v_writelane_b32 v22, s65, 46
	v_writelane_b32 v22, s66, 47
	v_writelane_b32 v22, s67, 48
	s_mov_b64 s[88:89], s[8:9]
	s_mov_b64 s[86:87], s[6:7]
	s_mov_b64 s[84:85], s[4:5]
                                        ; implicit-def: $vgpr20 : SGPR spill to VGPR lane
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v17, 0xff00ff, v16
	v_lshrrev_b32_e32 v8, 8, v16
	v_and_b32_e32 v16, 0xff00ff, v8
	v_mul_u32_u24_e32 v8, 3, v17
	v_cvt_f32_ubyte3_e32 v9, v8
	v_cvt_f32_ubyte1_e32 v18, v8
	v_mul_f32_e32 v8, s2, v9
	v_mul_f32_e32 v9, s54, v9
	v_mac_f32_e32 v8, s0, v18
	v_mac_f32_e32 v9, s52, v18
	v_mul_u32_u24_e32 v18, 3, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v9, s53, v19
	v_mac_f32_e32 v9, s55, v18
	s_load_dwordx16 s[52:67], s[34:35], 0x90
	v_mac_f32_e32 v8, s1, v19
	v_mac_f32_e32 v8, s3, v18
	v_mul_u32_u24_e32 v18, 9, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v22, s52, 49
	v_writelane_b32 v22, s53, 50
	v_writelane_b32 v22, s54, 51
	v_writelane_b32 v22, s55, 52
	v_writelane_b32 v22, s56, 53
	v_writelane_b32 v22, s57, 54
	v_writelane_b32 v22, s58, 55
	v_writelane_b32 v22, s59, 56
	v_writelane_b32 v22, s60, 57
	v_writelane_b32 v22, s61, 58
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v8, s36, v19
	v_writelane_b32 v22, s62, 59
	v_mac_f32_e32 v9, s52, v19
	v_mac_f32_e32 v8, s38, v18
	v_writelane_b32 v22, s63, 60
	v_mac_f32_e32 v9, s54, v18
	v_mul_u32_u24_e32 v18, 9, v16
	v_writelane_b32 v22, s64, 61
	v_cvt_f32_ubyte1_e32 v19, v18
	v_writelane_b32 v22, s65, 62
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v9, s53, v19
	v_writelane_b32 v22, s66, 63
	v_writelane_b32 v21, s67, 0
	v_mac_f32_e32 v9, s55, v18
	s_load_dwordx16 s[52:67], s[34:35], 0xa0
	v_mac_f32_e32 v8, s37, v19
	v_mac_f32_e32 v8, s39, v18
	v_mul_u32_u24_e32 v18, 27, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v21, s52, 1
	v_writelane_b32 v21, s53, 2
	v_writelane_b32 v21, s54, 3
	v_writelane_b32 v21, s55, 4
	v_writelane_b32 v21, s56, 5
	v_writelane_b32 v21, s57, 6
	v_writelane_b32 v21, s58, 7
	v_writelane_b32 v21, s59, 8
	v_writelane_b32 v21, s60, 9
	v_writelane_b32 v21, s61, 10
	v_writelane_b32 v21, s62, 11
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v8, s16, v19
	v_writelane_b32 v21, s63, 12
	v_mac_f32_e32 v9, s52, v19
	v_mac_f32_e32 v8, s18, v18
	v_writelane_b32 v21, s64, 13
	v_mac_f32_e32 v9, s54, v18
	v_mul_u32_u24_e32 v18, 27, v16
	v_writelane_b32 v21, s65, 14
	v_cvt_f32_ubyte1_e32 v19, v18
	v_writelane_b32 v21, s66, 15
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v9, s53, v19
	v_writelane_b32 v21, s67, 16
	v_mac_f32_e32 v9, s55, v18
	s_load_dwordx16 s[52:67], s[34:35], 0xb0
	v_mac_f32_e32 v8, s17, v19
	v_mac_f32_e32 v8, s19, v18
	v_mul_u32_u24_e32 v18, 0x51, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v21, s52, 17
	v_writelane_b32 v21, s53, 18
	v_writelane_b32 v21, s54, 19
	v_writelane_b32 v21, s55, 20
	v_writelane_b32 v21, s56, 21
	v_writelane_b32 v21, s57, 22
	v_writelane_b32 v21, s58, 23
	v_writelane_b32 v21, s59, 24
	v_writelane_b32 v21, s60, 25
	v_writelane_b32 v21, s61, 26
	v_writelane_b32 v21, s62, 27
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v8, s68, v19
	v_writelane_b32 v21, s63, 28
	v_mac_f32_e32 v9, s52, v19
	v_mac_f32_e32 v8, s70, v18
	v_writelane_b32 v21, s64, 29
	v_mac_f32_e32 v9, s54, v18
	v_mul_u32_u24_e32 v18, 0x51, v16
	v_writelane_b32 v21, s65, 30
	v_cvt_f32_ubyte1_e32 v19, v18
	v_writelane_b32 v21, s66, 31
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v8, s69, v19
	v_mac_f32_e32 v9, s53, v19
	v_writelane_b32 v21, s67, 32
	v_mac_f32_e32 v8, s71, v18
	v_mac_f32_e32 v9, s55, v18
	s_load_dwordx16 s[52:67], s[34:35], 0x40
	s_load_dwordx16 s[68:83], s[34:35], 0xc0
	v_mul_u32_u24_e32 v17, 0xf3, v17
	v_cvt_f32_ubyte1_e32 v18, v17
	v_writelane_b32 v21, s36, 33
	v_cvt_f32_ubyte3_e32 v17, v17
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v8, s52, v18
	v_mac_f32_e32 v9, s68, v18
	v_mul_u32_u24_e32 v16, 0xf3, v16
	v_writelane_b32 v21, s37, 34
	v_mac_f32_e32 v8, s54, v17
	v_mac_f32_e32 v9, s70, v17
	v_cvt_f32_ubyte1_e32 v17, v16
	v_writelane_b32 v21, s38, 35
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s53, v17
	v_mac_f32_e32 v9, s69, v17
	v_writelane_b32 v21, s39, 36
	v_mac_f32_e32 v8, s55, v16
	v_mac_f32_e32 v9, s71, v16
	s_waitcnt vmcnt(5)
	v_and_b32_e32 v16, 0xff00ff, v15
	v_writelane_b32 v21, s40, 37
	v_mul_u32_u24_e32 v17, 3, v16
	v_readlane_b32 s0, v22, 33
	v_writelane_b32 v21, s41, 38
	v_lshrrev_b32_e32 v15, 8, v15
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s4, v22, 37
	v_writelane_b32 v21, s42, 39
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v8, s84, v18
	v_readlane_b32 s6, v22, 39
	v_mac_f32_e32 v9, s4, v18
	v_writelane_b32 v21, s43, 40
	v_mac_f32_e32 v8, s86, v17
	v_mac_f32_e32 v9, s6, v17
	v_mul_u32_u24_e32 v17, 3, v15
	v_writelane_b32 v21, s44, 41
	v_readlane_b32 s5, v22, 38
	v_cvt_f32_ubyte1_e32 v18, v17
	v_writelane_b32 v21, s45, 42
	v_readlane_b32 s1, v22, 34
	v_readlane_b32 s2, v22, 35
	v_readlane_b32 s3, v22, 36
	v_readlane_b32 s7, v22, 40
	v_readlane_b32 s8, v22, 41
	v_readlane_b32 s9, v22, 42
	v_readlane_b32 s10, v22, 43
	v_readlane_b32 s11, v22, 44
	v_readlane_b32 s12, v22, 45
	v_readlane_b32 s13, v22, 46
	v_readlane_b32 s14, v22, 47
	v_readlane_b32 s15, v22, 48
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v8, s85, v18
	v_mac_f32_e32 v9, s5, v18
	v_writelane_b32 v21, s46, 43
	v_mac_f32_e32 v8, s87, v17
	v_mac_f32_e32 v9, s7, v17
	v_mul_u32_u24_e32 v17, 9, v16
	v_writelane_b32 v21, s47, 44
	v_readlane_b32 s0, v22, 49
	v_cvt_f32_ubyte1_e32 v18, v17
	v_writelane_b32 v21, s48, 45
	v_readlane_b32 s4, v22, 53
	v_cvt_f32_ubyte3_e32 v17, v17
	v_writelane_b32 v21, s49, 46
	v_mac_f32_e32 v8, s40, v18
	v_readlane_b32 s6, v22, 55
	v_mac_f32_e32 v9, s4, v18
	v_writelane_b32 v21, s50, 47
	v_mac_f32_e32 v8, s42, v17
	v_mac_f32_e32 v9, s6, v17
	v_mul_u32_u24_e32 v17, 9, v15
	v_writelane_b32 v21, s51, 48
	v_readlane_b32 s5, v22, 54
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s7, v22, 56
	v_readlane_b32 s8, v22, 57
	v_readlane_b32 s9, v22, 58
	v_readlane_b32 s10, v22, 59
	v_readlane_b32 s11, v22, 60
	v_readlane_b32 s12, v22, 61
	v_readlane_b32 s13, v22, 62
	v_readlane_b32 s14, v22, 63
	v_readlane_b32 s15, v21, 0
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v9, s5, v18
	v_mac_f32_e32 v9, s7, v17
	s_mov_b64 s[4:5], s[20:21]
	v_readlane_b32 s1, v22, 50
	v_readlane_b32 s2, v22, 51
	v_readlane_b32 s3, v22, 52
	s_mov_b64 s[6:7], s[22:23]
	s_mov_b64 s[8:9], s[24:25]
	s_mov_b64 s[10:11], s[26:27]
	s_mov_b64 s[12:13], s[28:29]
	s_mov_b64 s[14:15], s[30:31]
	v_writelane_b32 v21, s0, 49
	v_writelane_b32 v21, s1, 50
	v_writelane_b32 v21, s2, 51
	v_writelane_b32 v21, s3, 52
	v_writelane_b32 v21, s4, 53
	v_writelane_b32 v21, s5, 54
	v_writelane_b32 v21, s6, 55
	v_writelane_b32 v21, s7, 56
	v_writelane_b32 v21, s8, 57
	v_writelane_b32 v21, s9, 58
	v_writelane_b32 v21, s10, 59
	v_writelane_b32 v21, s11, 60
	v_writelane_b32 v21, s12, 61
	v_writelane_b32 v21, s13, 62
	v_writelane_b32 v21, s14, 63
	v_mac_f32_e32 v8, s41, v18
	v_readlane_b32 s16, v21, 1
	v_mac_f32_e32 v8, s43, v17
	v_mul_u32_u24_e32 v17, 27, v16
	v_readlane_b32 s17, v21, 2
	v_readlane_b32 s18, v21, 3
	v_readlane_b32 s19, v21, 4
	v_readlane_b32 s20, v21, 5
	v_readlane_b32 s21, v21, 6
	v_cvt_f32_ubyte1_e32 v18, v17
	v_writelane_b32 v20, s15, 0
	v_readlane_b32 s22, v21, 7
	v_readlane_b32 s23, v21, 8
	v_readlane_b32 s24, v21, 9
	v_readlane_b32 s25, v21, 10
	v_readlane_b32 s26, v21, 11
	v_readlane_b32 s27, v21, 12
	v_readlane_b32 s28, v21, 13
	v_readlane_b32 s29, v21, 14
	v_readlane_b32 s30, v21, 15
	v_readlane_b32 s31, v21, 16
	s_mov_b64 s[8:9], s[20:21]
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v8, s4, v18
	s_mov_b64 s[10:11], s[22:23]
	v_mac_f32_e32 v9, s8, v18
	v_mac_f32_e32 v8, s6, v17
	v_mac_f32_e32 v9, s10, v17
	v_mul_u32_u24_e32 v17, 27, v15
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s36, v22, 17
	s_mov_b64 s[12:13], s[24:25]
	s_mov_b64 s[14:15], s[26:27]
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v8, s5, v18
	v_mac_f32_e32 v9, s9, v18
	v_readlane_b32 s40, v22, 21
	v_readlane_b32 s41, v22, 22
	v_mac_f32_e32 v8, s7, v17
	v_mac_f32_e32 v9, s11, v17
	v_readlane_b32 s42, v22, 23
	v_readlane_b32 s43, v22, 24
	v_readlane_b32 s44, v22, 25
	v_readlane_b32 s45, v22, 26
	v_readlane_b32 s46, v22, 27
	v_readlane_b32 s47, v22, 28
	v_readlane_b32 s48, v22, 29
	v_readlane_b32 s49, v22, 30
	v_readlane_b32 s50, v22, 31
	v_readlane_b32 s51, v22, 32
	s_mov_b64 s[4:5], s[40:41]
	s_mov_b64 s[16:17], s[28:29]
	s_mov_b64 s[18:19], s[30:31]
	s_mov_b64 s[8:9], s[44:45]
	s_mov_b64 s[10:11], s[46:47]
	s_mov_b64 s[12:13], s[48:49]
	s_mov_b64 s[14:15], s[50:51]
	v_mul_u32_u24_e32 v17, 0x51, v16
	v_readlane_b32 s8, v21, 17
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s12, v21, 21
	v_writelane_b32 v20, s52, 1
	v_cvt_f32_ubyte3_e32 v17, v17
	s_mov_b64 s[6:7], s[42:43]
	v_mac_f32_e32 v8, s4, v18
	v_readlane_b32 s14, v21, 23
	v_mac_f32_e32 v9, s12, v18
	v_writelane_b32 v20, s53, 2
	v_mac_f32_e32 v8, s6, v17
	v_mac_f32_e32 v9, s14, v17
	v_mul_u32_u24_e32 v17, 0x51, v15
	v_writelane_b32 v20, s54, 3
	v_readlane_b32 s13, v21, 22
	v_cvt_f32_ubyte1_e32 v18, v17
	v_writelane_b32 v20, s55, 4
	v_readlane_b32 s15, v21, 24
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v8, s5, v18
	v_mac_f32_e32 v9, s13, v18
	v_mul_u32_u24_e32 v16, 0xf3, v16
	v_writelane_b32 v20, s56, 5
	v_mac_f32_e32 v8, s7, v17
	v_mac_f32_e32 v9, s15, v17
	v_cvt_f32_ubyte1_e32 v17, v16
	v_writelane_b32 v20, s57, 6
	v_cvt_f32_ubyte3_e32 v16, v16
	v_writelane_b32 v20, s58, 7
	v_mac_f32_e32 v8, s56, v17
	v_mac_f32_e32 v9, s72, v17
	v_mul_u32_u24_e32 v15, 0xf3, v15
	v_writelane_b32 v20, s59, 8
	v_mac_f32_e32 v8, s58, v16
	v_mac_f32_e32 v9, s74, v16
	v_cvt_f32_ubyte1_e32 v16, v15
	v_writelane_b32 v20, s60, 9
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s57, v16
	v_mac_f32_e32 v9, s73, v16
	v_readlane_b32 s9, v21, 18
	v_readlane_b32 s10, v21, 19
	v_readlane_b32 s11, v21, 20
	v_writelane_b32 v20, s61, 10
	v_mac_f32_e32 v8, s59, v15
	v_mac_f32_e32 v9, s75, v15
	s_waitcnt vmcnt(4)
	v_and_b32_e32 v15, 0xff00ff, v14
	v_writelane_b32 v20, s62, 11
	v_mul_u32_u24_e32 v16, 3, v15
	v_readlane_b32 s0, v22, 33
	s_mov_b64 s[84:85], s[88:89]
	v_writelane_b32 v20, s63, 12
	v_lshrrev_b32_e32 v14, 8, v14
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s8, v22, 41
	s_mov_b64 s[86:87], s[90:91]
	v_writelane_b32 v20, s64, 13
	v_and_b32_e32 v14, 0xff00ff, v14
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s84, v17
	v_readlane_b32 s10, v22, 43
	v_mac_f32_e32 v9, s8, v17
	v_writelane_b32 v20, s65, 14
	v_mac_f32_e32 v8, s86, v16
	v_mac_f32_e32 v9, s10, v16
	v_mul_u32_u24_e32 v16, 3, v14
	v_writelane_b32 v20, s66, 15
	v_readlane_b32 s9, v22, 42
	v_readlane_b32 s14, v22, 47
	v_readlane_b32 s15, v22, 48
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s37, v22, 18
	v_readlane_b32 s38, v22, 19
	v_readlane_b32 s39, v22, 20
	v_writelane_b32 v20, s67, 16
	v_readlane_b32 s1, v22, 34
	v_readlane_b32 s2, v22, 35
	v_readlane_b32 s3, v22, 36
	v_readlane_b32 s4, v22, 37
	v_readlane_b32 s5, v22, 38
	v_readlane_b32 s6, v22, 39
	v_readlane_b32 s7, v22, 40
	v_readlane_b32 s11, v22, 44
	v_readlane_b32 s12, v22, 45
	v_readlane_b32 s13, v22, 46
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s85, v17
	v_mac_f32_e32 v9, s9, v17
	s_mov_b64 s[54:55], s[14:15]
	v_mac_f32_e32 v8, s87, v16
	v_mac_f32_e32 v9, s11, v16
	s_mov_b64 s[52:53], s[12:13]
	v_mul_u32_u24_e32 v16, 9, v15
	v_readlane_b32 s36, v21, 33
	v_readlane_b32 s0, v22, 49
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s44, v21, 41
	v_readlane_b32 s8, v22, 57
	v_cvt_f32_ubyte3_e32 v16, v16
	v_readlane_b32 s46, v21, 43
	v_mac_f32_e32 v8, s44, v17
	v_readlane_b32 s10, v22, 59
	v_mac_f32_e32 v9, s8, v17
	v_readlane_b32 s48, v21, 45
	v_readlane_b32 s49, v21, 46
	v_mac_f32_e32 v8, s46, v16
	v_mac_f32_e32 v9, s10, v16
	v_mul_u32_u24_e32 v16, 9, v14
	v_readlane_b32 s50, v21, 47
	v_readlane_b32 s51, v21, 48
	v_readlane_b32 s9, v22, 58
	v_readlane_b32 s14, v22, 63
	v_readlane_b32 s15, v21, 0
	v_cvt_f32_ubyte1_e32 v17, v16
	s_mov_b64 s[24:25], s[48:49]
	v_readlane_b32 s1, v22, 50
	v_readlane_b32 s2, v22, 51
	v_readlane_b32 s3, v22, 52
	v_readlane_b32 s4, v22, 53
	v_readlane_b32 s5, v22, 54
	v_readlane_b32 s6, v22, 55
	v_readlane_b32 s7, v22, 56
	v_readlane_b32 s11, v22, 60
	v_readlane_b32 s12, v22, 61
	v_readlane_b32 s13, v22, 62
	v_cvt_f32_ubyte3_e32 v16, v16
	s_mov_b64 s[26:27], s[50:51]
	v_mac_f32_e32 v9, s9, v17
	s_mov_b64 s[50:51], s[14:15]
	v_mac_f32_e32 v9, s11, v16
	s_mov_b64 s[48:49], s[12:13]
	v_readlane_b32 s0, v21, 49
	v_readlane_b32 s45, v21, 42
	v_readlane_b32 s14, v21, 63
	v_readlane_b32 s15, v20, 0
	v_readlane_b32 s47, v21, 44
	v_mac_f32_e32 v8, s45, v17
	v_readlane_b32 s1, v21, 50
	v_readlane_b32 s2, v21, 51
	v_readlane_b32 s3, v21, 52
	v_readlane_b32 s4, v21, 53
	v_readlane_b32 s5, v21, 54
	v_readlane_b32 s6, v21, 55
	v_readlane_b32 s7, v21, 56
	v_readlane_b32 s8, v21, 57
	v_readlane_b32 s9, v21, 58
	v_readlane_b32 s10, v21, 59
	v_readlane_b32 s11, v21, 60
	v_readlane_b32 s12, v21, 61
	v_readlane_b32 s13, v21, 62
	s_mov_b64 s[74:75], s[14:15]
	v_mac_f32_e32 v8, s47, v16
	v_mul_u32_u24_e32 v16, 27, v15
	s_mov_b64 s[72:73], s[12:13]
	s_mov_b64 s[70:71], s[10:11]
	s_mov_b64 s[68:69], s[8:9]
	v_readlane_b32 s0, v21, 1
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s8, v21, 9
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s68, v17
	v_readlane_b32 s10, v21, 11
	v_mac_f32_e32 v9, s8, v17
	v_mac_f32_e32 v8, s70, v16
	v_mac_f32_e32 v9, s10, v16
	v_mul_u32_u24_e32 v16, 27, v14
	v_readlane_b32 s9, v21, 10
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s11, v21, 12
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s69, v17
	s_mov_b64 s[56:57], s[72:73]
	v_mac_f32_e32 v9, s9, v17
	v_mac_f32_e32 v8, s71, v16
	s_mov_b64 s[58:59], s[74:75]
	v_mac_f32_e32 v9, s11, v16
	v_mul_u32_u24_e32 v16, 0x51, v15
	v_readlane_b32 s60, v22, 17
	v_readlane_b32 s16, v21, 25
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s68, v22, 25
	v_readlane_b32 s18, v21, 27
	v_cvt_f32_ubyte3_e32 v16, v16
	v_readlane_b32 s70, v22, 27
	v_mac_f32_e32 v8, s68, v17
	v_mac_f32_e32 v9, s16, v17
	v_mac_f32_e32 v8, s70, v16
	v_mac_f32_e32 v9, s18, v16
	v_mul_u32_u24_e32 v16, 0x51, v14
	v_readlane_b32 s69, v22, 26
	v_readlane_b32 s72, v22, 29
	v_readlane_b32 s73, v22, 30
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s61, v22, 18
	v_readlane_b32 s62, v22, 19
	v_readlane_b32 s63, v22, 20
	v_readlane_b32 s64, v22, 21
	v_readlane_b32 s65, v22, 22
	v_readlane_b32 s66, v22, 23
	v_readlane_b32 s67, v22, 24
	v_readlane_b32 s71, v22, 28
	v_readlane_b32 s74, v22, 31
	v_readlane_b32 s75, v22, 32
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v8, s69, v17
	s_mov_b64 s[28:29], s[72:73]
	v_readlane_b32 s17, v21, 26
	v_mac_f32_e32 v8, s71, v16
	s_mov_b64 s[30:31], s[74:75]
	v_readlane_b32 s60, v20, 1
	v_readlane_b32 s19, v21, 28
	v_mac_f32_e32 v9, s17, v17
	v_mul_u32_u24_e32 v15, 0xf3, v15
	v_readlane_b32 s61, v20, 2
	v_readlane_b32 s62, v20, 3
	v_readlane_b32 s63, v20, 4
	v_readlane_b32 s64, v20, 5
	v_readlane_b32 s65, v20, 6
	v_readlane_b32 s66, v20, 7
	v_readlane_b32 s67, v20, 8
	v_readlane_b32 s68, v20, 9
	v_readlane_b32 s69, v20, 10
	v_mac_f32_e32 v9, s19, v16
	v_cvt_f32_ubyte1_e32 v16, v15
	v_readlane_b32 s70, v20, 11
	v_readlane_b32 s71, v20, 12
	v_readlane_b32 s72, v20, 13
	v_readlane_b32 s73, v20, 14
	v_readlane_b32 s74, v20, 15
	v_readlane_b32 s75, v20, 16
	s_mov_b64 s[60:61], s[68:69]
	v_cvt_f32_ubyte3_e32 v15, v15
	s_mov_b64 s[62:63], s[70:71]
	v_mac_f32_e32 v8, s60, v16
	v_mac_f32_e32 v9, s76, v16
	v_mul_u32_u24_e32 v14, 0xf3, v14
	v_mac_f32_e32 v8, s62, v15
	v_mac_f32_e32 v9, s78, v15
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s61, v15
	v_mac_f32_e32 v9, s77, v15
	v_mac_f32_e32 v8, s63, v14
	v_mac_f32_e32 v9, s79, v14
	s_waitcnt vmcnt(3)
	v_and_b32_e32 v14, 0xff00ff, v13
	v_mul_u32_u24_e32 v15, 3, v14
	s_mov_b64 s[88:89], s[92:93]
	v_lshrrev_b32_e32 v13, 8, v13
	v_cvt_f32_ubyte1_e32 v16, v15
	s_mov_b64 s[90:91], s[94:95]
	v_and_b32_e32 v13, 0xff00ff, v13
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s88, v16
	v_mac_f32_e32 v9, s52, v16
	v_mac_f32_e32 v8, s90, v15
	v_mac_f32_e32 v9, s54, v15
	v_mul_u32_u24_e32 v15, 3, v13
	v_cvt_f32_ubyte1_e32 v16, v15
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s89, v16
	v_mac_f32_e32 v9, s53, v16
	v_mac_f32_e32 v8, s91, v15
	v_mac_f32_e32 v9, s55, v15
	v_mul_u32_u24_e32 v15, 9, v14
	v_cvt_f32_ubyte1_e32 v16, v15
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s24, v16
	v_mac_f32_e32 v9, s48, v16
	v_mac_f32_e32 v8, s26, v15
	v_mac_f32_e32 v9, s50, v15
	v_mul_u32_u24_e32 v15, 9, v13
	v_cvt_f32_ubyte1_e32 v16, v15
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s25, v16
	v_mac_f32_e32 v9, s49, v16
	v_mac_f32_e32 v8, s27, v15
	v_mac_f32_e32 v9, s51, v15
	v_mul_u32_u24_e32 v15, 27, v14
	v_readlane_b32 s12, v21, 13
	v_cvt_f32_ubyte1_e32 v16, v15
	v_readlane_b32 s14, v21, 15
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s56, v16
	v_mac_f32_e32 v9, s12, v16
	v_mac_f32_e32 v8, s58, v15
	v_mac_f32_e32 v9, s14, v15
	v_mul_u32_u24_e32 v15, 27, v13
	v_readlane_b32 s13, v21, 14
	v_cvt_f32_ubyte1_e32 v16, v15
	v_readlane_b32 s15, v21, 16
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s57, v16
	v_mac_f32_e32 v9, s13, v16
	v_mac_f32_e32 v8, s59, v15
	v_mac_f32_e32 v9, s15, v15
	v_mul_u32_u24_e32 v15, 0x51, v14
	v_readlane_b32 s20, v21, 29
	v_cvt_f32_ubyte1_e32 v16, v15
	s_mov_b64 s[12:13], s[28:29]
	v_readlane_b32 s22, v21, 31
	v_cvt_f32_ubyte3_e32 v15, v15
	s_mov_b64 s[14:15], s[30:31]
	v_mac_f32_e32 v8, s12, v16
	v_mac_f32_e32 v9, s20, v16
	v_mac_f32_e32 v8, s14, v15
	v_mac_f32_e32 v9, s22, v15
	v_mul_u32_u24_e32 v15, 0x51, v13
	v_readlane_b32 s21, v21, 30
	v_cvt_f32_ubyte1_e32 v16, v15
	v_readlane_b32 s23, v21, 32
	s_mov_b64 s[64:65], s[72:73]
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v8, s13, v16
	v_mac_f32_e32 v9, s21, v16
	v_mul_u32_u24_e32 v14, 0xf3, v14
	s_mov_b64 s[66:67], s[74:75]
	s_mov_b64 s[16:17], s[64:65]
	v_mac_f32_e32 v8, s15, v15
	v_mac_f32_e32 v9, s23, v15
	v_cvt_f32_ubyte1_e32 v15, v14
	s_mov_b64 s[18:19], s[66:67]
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s16, v15
	v_mac_f32_e32 v9, s80, v15
	v_mul_u32_u24_e32 v13, 0xf3, v13
	v_mac_f32_e32 v8, s18, v14
	v_mac_f32_e32 v9, s82, v14
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v9, s81, v14
	v_mac_f32_e32 v9, s83, v13
	s_load_dwordx16 s[80:95], s[34:35], 0x50
	s_load_dwordx16 s[64:79], s[34:35], 0xd0
	v_mac_f32_e32 v8, s17, v14
	v_mac_f32_e32 v8, s19, v13
	s_waitcnt vmcnt(2)
	v_and_b32_e32 v13, 0xff00ff, v12
	v_mul_u32_u24_e32 v14, 3, v13
	v_lshrrev_b32_e32 v12, 8, v12
	v_cvt_f32_ubyte1_e32 v15, v14
	v_and_b32_e32 v12, 0xff00ff, v12
	v_cvt_f32_ubyte3_e32 v14, v14
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v8, s80, v15
	v_mac_f32_e32 v9, s64, v15
	v_mac_f32_e32 v8, s82, v14
	v_mac_f32_e32 v9, s66, v14
	v_mul_u32_u24_e32 v14, 3, v12
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s81, v15
	v_mac_f32_e32 v9, s65, v15
	v_mac_f32_e32 v8, s83, v14
	v_mac_f32_e32 v9, s67, v14
	v_mul_u32_u24_e32 v14, 9, v13
	v_cvt_f32_ubyte1_e32 v15, v14
	v_readlane_b32 s1, v21, 2
	v_readlane_b32 s2, v21, 3
	v_readlane_b32 s3, v21, 4
	v_readlane_b32 s4, v21, 5
	v_readlane_b32 s5, v21, 6
	v_readlane_b32 s6, v21, 7
	v_readlane_b32 s7, v21, 8
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s88, v15
	v_mac_f32_e32 v9, s72, v15
	v_mac_f32_e32 v8, s90, v14
	v_mac_f32_e32 v9, s74, v14
	v_mul_u32_u24_e32 v14, 9, v12
	s_load_dwordx16 s[0:15], s[34:35], 0x60
	s_load_dwordx16 s[16:31], s[34:35], 0xe0
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s89, v15
	v_mac_f32_e32 v9, s73, v15
	v_mac_f32_e32 v8, s91, v14
	v_mac_f32_e32 v9, s75, v14
	v_mul_u32_u24_e32 v14, 27, v13
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v8, s0, v15
	v_mac_f32_e32 v9, s16, v15
	v_mac_f32_e32 v8, s2, v14
	v_mac_f32_e32 v9, s18, v14
	v_mul_u32_u24_e32 v14, 27, v12
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s1, v15
	v_mac_f32_e32 v9, s17, v15
	v_mac_f32_e32 v8, s3, v14
	v_mac_f32_e32 v9, s19, v14
	v_mul_u32_u24_e32 v14, 0x51, v13
	v_readlane_b32 s37, v21, 34
	v_readlane_b32 s38, v21, 35
	v_readlane_b32 s39, v21, 36
	v_readlane_b32 s40, v21, 37
	v_readlane_b32 s41, v21, 38
	v_readlane_b32 s42, v21, 39
	v_readlane_b32 s43, v21, 40
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s8, v15
	v_mac_f32_e32 v9, s24, v15
	s_load_dwordx16 s[36:51], s[34:35], 0x70
	s_load_dwordx16 s[52:67], s[34:35], 0xf0
	v_mac_f32_e32 v8, s10, v14
	v_mac_f32_e32 v9, s26, v14
	v_mul_u32_u24_e32 v14, 0x51, v12
	v_cvt_f32_ubyte1_e32 v15, v14
	v_cvt_f32_ubyte3_e32 v14, v14
	v_mac_f32_e32 v8, s9, v15
	v_mac_f32_e32 v9, s25, v15
	v_mul_u32_u24_e32 v13, 0xf3, v13
	v_mac_f32_e32 v8, s11, v14
	v_mac_f32_e32 v9, s27, v14
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v8, s36, v14
	v_mac_f32_e32 v9, s52, v14
	v_mul_u32_u24_e32 v12, 0xf3, v12
	v_mac_f32_e32 v8, s38, v13
	v_mac_f32_e32 v9, s54, v13
	v_cvt_f32_ubyte1_e32 v13, v12
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v8, s37, v13
	v_mac_f32_e32 v9, s53, v13
	v_mac_f32_e32 v8, s39, v12
	v_mac_f32_e32 v9, s55, v12
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v12, 0xff00ff, v11
	v_mul_u32_u24_e32 v13, 3, v12
	v_lshrrev_b32_e32 v11, 8, v11
	v_cvt_f32_ubyte1_e32 v14, v13
	v_and_b32_e32 v11, 0xff00ff, v11
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s84, v14
	v_mac_f32_e32 v9, s68, v14
	v_mac_f32_e32 v8, s86, v13
	v_mac_f32_e32 v9, s70, v13
	v_mul_u32_u24_e32 v13, 3, v11
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s85, v14
	v_mac_f32_e32 v9, s69, v14
	v_mac_f32_e32 v8, s87, v13
	v_mac_f32_e32 v9, s71, v13
	v_mul_u32_u24_e32 v13, 9, v12
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s92, v14
	v_mac_f32_e32 v9, s76, v14
	v_mac_f32_e32 v8, s94, v13
	v_mac_f32_e32 v9, s78, v13
	v_mul_u32_u24_e32 v13, 9, v11
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s93, v14
	v_mac_f32_e32 v9, s77, v14
	v_mac_f32_e32 v8, s95, v13
	v_mac_f32_e32 v9, s79, v13
	v_mul_u32_u24_e32 v13, 27, v12
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s4, v14
	v_mac_f32_e32 v9, s20, v14
	v_mac_f32_e32 v8, s6, v13
	v_mac_f32_e32 v9, s22, v13
	v_mul_u32_u24_e32 v13, 27, v11
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s5, v14
	v_mac_f32_e32 v9, s21, v14
	v_mac_f32_e32 v8, s7, v13
	v_mac_f32_e32 v9, s23, v13
	v_mul_u32_u24_e32 v13, 0x51, v12
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s12, v14
	v_mac_f32_e32 v9, s28, v14
	v_mac_f32_e32 v8, s14, v13
	v_mac_f32_e32 v9, s30, v13
	v_mul_u32_u24_e32 v13, 0x51, v11
	v_cvt_f32_ubyte1_e32 v14, v13
	v_cvt_f32_ubyte3_e32 v13, v13
	v_mac_f32_e32 v8, s13, v14
	v_mac_f32_e32 v9, s29, v14
	v_mul_u32_u24_e32 v12, 0xf3, v12
	v_mac_f32_e32 v8, s15, v13
	v_mac_f32_e32 v9, s31, v13
	v_cvt_f32_ubyte1_e32 v13, v12
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v8, s40, v13
	v_mac_f32_e32 v9, s56, v13
	v_mul_u32_u24_e32 v11, 0xf3, v11
	v_mac_f32_e32 v8, s42, v12
	v_mac_f32_e32 v9, s58, v12
	v_cvt_f32_ubyte1_e32 v12, v11
	v_cvt_f32_ubyte3_e32 v11, v11
	v_mac_f32_e32 v8, s41, v12
	v_mac_f32_e32 v9, s57, v12
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v12, 8, v10
	v_mac_f32_e32 v8, s43, v11
	v_mac_f32_e32 v9, s59, v11
	v_and_b32_e32 v11, 0xff, v10
	v_and_b32_e32 v12, 0xff0000, v12
	v_or_b32_e32 v11, v12, v11
	v_mul_u32_u24_e32 v12, 3, v11
	v_readlane_b32 s8, v22, 15
	v_cvt_f32_ubyte1_e32 v13, v12
	v_readlane_b32 s9, v22, 16
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v8, s44, v13
	v_mac_f32_e32 v9, s60, v13
	v_mac_f32_e32 v8, s45, v12
	v_mac_f32_e32 v9, s61, v12
	v_mul_u32_u24_e32 v12, 9, v11
	s_mov_b32 vcc_hi, s9
	v_cvt_f32_ubyte1_e32 v13, v12
	s_lshl_b64 s[0:1], vcc, 2
	v_readlane_b32 s2, v22, 5
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v8, s46, v13
	v_mac_f32_e32 v9, s62, v13
	v_readlane_b32 s3, v22, 6
	s_add_u32 s0, s2, s0
	v_mac_f32_e32 v8, s47, v12
	v_mac_f32_e32 v9, s63, v12
	v_mul_u32_u24_e32 v12, 27, v11
	s_addc_u32 s1, s3, s1
	v_cvt_f32_ubyte1_e32 v13, v12
	s_load_dwordx2 s[0:1], s[0:1], 0x0
	v_cvt_f32_ubyte3_e32 v12, v12
	v_mac_f32_e32 v8, s48, v13
	v_mac_f32_e32 v9, s64, v13
	v_mul_u32_u24_e32 v11, 0x51, v11
	v_lshrrev_b32_e32 v10, 16, v10
	v_mac_f32_e32 v8, s49, v12
	v_mac_f32_e32 v9, s65, v12
	v_cvt_f32_ubyte1_e32 v12, v11
	v_cvt_f32_f16_e32 v10, v10
	v_cvt_f32_ubyte3_e32 v11, v11
	v_mac_f32_e32 v8, s50, v12
	v_mac_f32_e32 v8, s51, v11
	v_mac_f32_e32 v9, s66, v12
	v_mac_f32_e32 v9, s67, v11
	s_waitcnt lgkmcnt(0)
	v_subrev_f32_e32 v8, s0, v8
	v_mac_f32_e32 v6, v8, v10
	v_subrev_f32_e32 v8, s1, v9
	s_add_i32 s33, s33, 4
	s_addk_i32 s8, 0x400
	s_add_i32 vcc_lo, vcc_lo, 8
	v_readlane_b32 s0, v22, 0
	v_mac_f32_e32 v7, v8, v10
	s_cmp_ge_u32 s33, s0
	s_cbranch_scc0 .LBB4_2
; %bb.3:
	v_readlane_b32 s4, v22, 3
	v_readlane_b32 s6, v22, 2
	v_readlane_b32 s2, v22, 1
	v_readlane_b32 s5, v22, 4
.LBB4_4:
	s_load_dwordx2 s[0:1], s[4:5], 0x6
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s2, 64
	ds_write2st64_b32 v0, v6, v7 offset1:4
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB4_6
; %bb.5:
	ds_read2st64_b32 v[0:1], v3 offset1:1
	ds_read2st64_b32 v[5:6], v3 offset0:2 offset1:3
	s_lshl_b32 s2, s6, 6
	ds_read2st64_b32 v[7:8], v3 offset0:4 offset1:5
	ds_read2st64_b32 v[9:10], v3 offset0:6 offset1:7
	v_or_b32_e32 v2, s2, v4
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v0, v1, v0
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v0, v0, v5
	v_mov_b32_e32 v3, 0
	v_add_f32_e32 v4, v0, v6
	v_lshl_b64 v[0:1], v[2:3], 2
	s_mov_b32 s2, 0
	s_mov_b32 s3, 0x100f000
	buffer_store_dword v4, v[0:1], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v0, v8, v7
	v_add_i32_e32 v2, vcc, 0x1000, v2
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v4, v0, v9
	v_lshl_b64 v[0:1], v[2:3], 2
	v_add_f32_e32 v2, v4, v10
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
.LBB4_6:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ta2_mv2
		.amdhsa_group_segment_fixed_size 2048
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 36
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
		.amdhsa_next_free_vgpr 23
		.amdhsa_next_free_sgpr 96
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
	.size	ta2_mv2, .Lfunc_end4-ta2_mv2
                                        ; -- End function
	.set ta2_mv2.num_vgpr, 23
	.set ta2_mv2.num_agpr, 0
	.set ta2_mv2.numbered_sgpr, 96
	.set ta2_mv2.private_seg_size, 0
	.set ta2_mv2.uses_vcc, 1
	.set ta2_mv2.uses_flat_scratch, 0
	.set ta2_mv2.has_dyn_sized_stack, 0
	.set ta2_mv2.has_recursion, 0
	.set ta2_mv2.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 4256
; TotalNumSgprs: 98
; NumVgprs: 23
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 2048 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 5
; NumSGPRsForWavesPerEU: 98
; NumVGPRsForWavesPerEU: 23
; Occupancy: 5
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ta2_mv2 ; -- Begin function __clang_ocl_kern_imp_ta2_mv2
	.globl	__clang_ocl_kern_imp_ta2_mv2
	.p2align	2
	.type	__clang_ocl_kern_imp_ta2_mv2,@function
__clang_ocl_kern_imp_ta2_mv2:           ; @__clang_ocl_kern_imp_ta2_mv2
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v9, 0x3ff, v31
	v_readfirstlane_b32 s13, v9
	s_lshr_b32 s22, s13, 6
	v_and_b32_e32 v11, 63, v9
	v_cmp_lt_u32_e32 vcc, s22, v8
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v12, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB5_4
; %bb.1:
	v_mov_b32_e32 v13, 0x700
	v_mad_u64_u32 v[9:10], s[4:5], s12, v13, 0
	s_mov_b32 s21, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v10, v10, v8
	v_mad_u64_u32 v[0:1], s[4:5], v9, v8, v[0:1]
	v_lshlrev_b32_e32 v9, 2, v11
	s_lshl_b32 s4, s22, 8
	v_add_i32_e32 v1, vcc, v10, v1
	v_add_i32_e32 v0, vcc, v0, v9
	s_mov_b32 s6, s21
	s_mov_b32 s20, s21
	v_mov_b32_e32 v12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s18, s22, 1
	s_mov_b64 s[16:17], 0
	s_mov_b64 s[8:9], s[20:21]
	s_mov_b64 s[10:11], s[6:7]
	s_mov_b32 s20, s4
	v_mov_b32_e32 v14, 0
.LBB5_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[9:10], s[4:5], s22, v13, v[0:1]
	s_lshl_b64 s[4:5], s[20:21], 2
	buffer_load_dwordx4 v[16:19], v[2:3], s[4:7], 0 addr64
	buffer_load_dword v15, v[9:10], s[8:11], 0 addr64
	s_mov_b32 s19, s21
	s_add_i32 s22, s22, 4
	s_addk_i32 s20, 0x400
	v_cmp_ge_u32_e32 vcc, s22, v8
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v15
	v_lshrrev_b32_e32 v15, 8, v15
	v_and_b32_e32 v22, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v21
	v_cvt_f32_ubyte1_e32 v23, v15
	v_cvt_f32_ubyte3_e32 v24, v15
	v_mul_u32_u24_e32 v15, 3, v22
	v_cvt_f32_ubyte1_e32 v25, v15
	v_cvt_f32_ubyte3_e32 v26, v15
	v_mul_f32_e32 v15, v18, v24
	v_mac_f32_e32 v15, v16, v23
	v_mac_f32_e32 v15, v17, v25
	v_mac_f32_e32 v15, v19, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:512
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v16, v19, v24
	v_mac_f32_e32 v16, v17, v23
	v_mul_u32_u24_e32 v17, 9, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 9, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:64
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:576
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 27, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 27, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:128
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:640
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0x51, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 0x51, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:192
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:704
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0xf3, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v23, v17
	v_mul_u32_u24_e32 v17, 0xf3, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v22, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:256
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:768
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64 offset:256
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v20, v24
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v22, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v21
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 3, v22
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:16
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:528
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 9, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 9, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:80
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:592
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 27, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 27, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:144
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:656
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0x51, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 0x51, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:208
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:720
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0xf3, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v23, v17
	v_mul_u32_u24_e32 v17, 0xf3, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v22, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:272
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:784
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64 offset:512
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v20, v24
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v22, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v21
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 3, v22
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:32
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:544
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 9, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 9, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:96
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:608
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 27, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 27, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:160
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:672
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0x51, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 0x51, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:224
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:736
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0xf3, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v23, v17
	v_mul_u32_u24_e32 v17, 0xf3, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v22, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:288
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:800
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64 offset:768
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v20, v24
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v22, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v21
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 3, v22
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:48
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:560
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 9, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 9, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:112
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:624
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 27, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 27, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:176
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:688
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0x51, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 0x51, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:240
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:752
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0xf3, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v23, v17
	v_mul_u32_u24_e32 v17, 0xf3, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v22, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:304
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:816
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64 offset:1024
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v20, v24
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v22, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v21
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 3, v22
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:320
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:832
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 9, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 9, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:352
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:864
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 27, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 27, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:384
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:896
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0x51, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	v_mul_u32_u24_e32 v17, 0x51, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v25, v17
	v_cvt_f32_ubyte3_e32 v26, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:416
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v23
	v_mac_f32_e32 v15, v19, v24
	v_mac_f32_e32 v15, v18, v25
	v_mac_f32_e32 v15, v20, v26
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:928
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v23
	v_mac_f32_e32 v16, v19, v24
	v_mul_u32_u24_e32 v17, 0xf3, v21
	v_mac_f32_e32 v16, v18, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v23, v17
	v_mul_u32_u24_e32 v17, 0xf3, v22
	v_mac_f32_e32 v16, v20, v26
	v_cvt_f32_ubyte1_e32 v22, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:448
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:960
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64 offset:1280
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v20, v24
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v26, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v25
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v22, v17
	v_mul_u32_u24_e32 v17, 3, v26
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:336
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v22
	v_mac_f32_e32 v15, v18, v23
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:848
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	v_mac_f32_e32 v16, v19, v22
	v_mul_u32_u24_e32 v17, 9, v25
	v_mac_f32_e32 v16, v18, v23
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v22, v17
	v_mul_u32_u24_e32 v17, 9, v26
	v_mac_f32_e32 v16, v20, v24
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:368
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v22
	v_mac_f32_e32 v15, v18, v23
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:880
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	v_mac_f32_e32 v16, v19, v22
	v_mul_u32_u24_e32 v17, 27, v25
	v_mac_f32_e32 v16, v18, v23
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v22, v17
	v_mul_u32_u24_e32 v17, 27, v26
	v_mac_f32_e32 v16, v20, v24
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:400
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v22
	v_mac_f32_e32 v15, v18, v23
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:912
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	v_mac_f32_e32 v16, v19, v22
	v_mul_u32_u24_e32 v17, 0x51, v25
	v_mac_f32_e32 v16, v18, v23
	v_cvt_f32_ubyte1_e32 v21, v17
	v_cvt_f32_ubyte3_e32 v22, v17
	v_mul_u32_u24_e32 v17, 0x51, v26
	v_mac_f32_e32 v16, v20, v24
	v_cvt_f32_ubyte1_e32 v23, v17
	v_cvt_f32_ubyte3_e32 v24, v17
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:432
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v19, v22
	v_mac_f32_e32 v15, v18, v23
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:944
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	v_mac_f32_e32 v16, v19, v22
	v_mac_f32_e32 v16, v18, v23
	v_mac_f32_e32 v16, v20, v24
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:464
	buffer_load_dword v9, v[9:10], s[8:11], 0 addr64 offset:1536
	v_mul_u32_u24_e32 v10, 0xf3, v25
	v_cvt_f32_ubyte1_e32 v18, v10
	v_cvt_f32_ubyte3_e32 v19, v10
	v_mul_u32_u24_e32 v10, 0xf3, v26
	v_cvt_f32_ubyte1_e32 v20, v10
	v_cvt_f32_ubyte3_e32 v17, v10
	s_waitcnt vmcnt(1)
	v_mac_f32_e32 v15, v21, v18
	v_mac_f32_e32 v15, v23, v19
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v21, 8, v9
	v_mac_f32_e32 v15, v22, v20
	v_and_b32_e32 v10, 0xff, v9
	v_and_b32_e32 v21, 0xff0000, v21
	v_mac_f32_e32 v15, v24, v17
	v_or_b32_e32 v10, v21, v10
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:976
	v_lshrrev_b32_e32 v9, 16, v9
	v_cvt_f32_f16_e32 v9, v9
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v21, v18
	v_mac_f32_e32 v16, v23, v19
	v_mul_u32_u24_e32 v18, 3, v10
	v_mac_f32_e32 v16, v22, v20
	v_mul_u32_u24_e32 v19, 9, v10
	v_mac_f32_e32 v16, v24, v17
	v_cvt_f32_ubyte1_e32 v21, v18
	v_cvt_f32_ubyte3_e32 v22, v18
	v_cvt_f32_ubyte1_e32 v23, v19
	v_cvt_f32_ubyte3_e32 v24, v19
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:480
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v21
	v_mac_f32_e32 v15, v18, v22
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:992
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v21
	v_mac_f32_e32 v16, v18, v22
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v20, v24
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:496
	v_mul_u32_u24_e32 v21, 27, v10
	v_cvt_f32_ubyte1_e32 v22, v21
	v_mul_u32_u24_e32 v10, 0x51, v10
	v_cvt_f32_ubyte3_e32 v21, v21
	v_cvt_f32_ubyte1_e32 v23, v10
	v_cvt_f32_ubyte3_e32 v10, v10
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v15, v17, v22
	v_mac_f32_e32 v15, v18, v21
	v_mac_f32_e32 v15, v19, v23
	v_mac_f32_e32 v15, v20, v10
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:1008
	s_lshl_b64 s[4:5], s[18:19], 2
	s_add_i32 s18, s18, 8
	s_or_b64 s[16:17], vcc, s[16:17]
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v16, v17, v22
	v_mac_f32_e32 v16, v18, v21
	buffer_load_dwordx2 v[17:18], v[4:5], s[4:7], 0 addr64
	v_mac_f32_e32 v16, v19, v23
	v_mac_f32_e32 v16, v20, v10
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v10, v15, v17
	v_sub_f32_e32 v15, v16, v18
	v_mac_f32_e32 v12, v10, v9
	v_mac_f32_e32 v14, v15, v9
	s_andn2_b64 exec, exec, s[16:17]
	s_cbranch_execnz .LBB5_2
; %bb.3:
	s_or_b64 exec, exec, s[16:17]
.LBB5_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v12
	ds_write_b32 v0, v14
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB5_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_lshl_b32 s4, s12, 6
	v_or_b32_e32 v0, s4, v11
	v_mov_b32_e32 v1, 0
	s_trap 2
	ds_read_b32 v4, v0
	v_lshl_b64 v[2:3], v[0:1], 2
	s_mov_b32 s6, 0
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_i32_e32 v0, vcc, 0x1000, v0
	v_lshl_b64 v[0:1], v[0:1], 2
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v5, v4, v4
	v_add_f32_e32 v5, v5, v4
	v_add_i32_e32 v0, vcc, v6, v0
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	v_add_f32_e32 v4, v5, v4
	v_addc_u32_e32 v1, vcc, v7, v1, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	buffer_store_dword v4, v[0:1], s[4:7], 0 addr64
.LBB5_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end5:
	.size	__clang_ocl_kern_imp_ta2_mv2, .Lfunc_end5-__clang_ocl_kern_imp_ta2_mv2
                                        ; -- End function
	.set __clang_ocl_kern_imp_ta2_mv2.num_vgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv2.num_agpr, 0
	.set __clang_ocl_kern_imp_ta2_mv2.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv2.private_seg_size, 0
	.set __clang_ocl_kern_imp_ta2_mv2.uses_vcc, 1
	.set __clang_ocl_kern_imp_ta2_mv2.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ta2_mv2.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ta2_mv2.has_recursion, 0
	.set __clang_ocl_kern_imp_ta2_mv2.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 3308
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	ta2_mv4                 ; -- Begin function ta2_mv4
	.globl	ta2_mv4
	.p2align	8
	.type	ta2_mv4,@function
ta2_mv4:                                ; @ta2_mv4
; %bb.0:
	s_load_dword s0, s[4:5], 0x8
	v_readfirstlane_b32 s2, v0
	v_and_b32_e32 v4, 63, v0
	s_lshr_b32 s33, s2, 6
	v_mov_b32_e32 v7, 0
                                        ; implicit-def: $vgpr29 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s33, s0
	v_lshlrev_b32_e32 v3, 2, v4
	v_mov_b32_e32 v8, 0
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v5, 0
	v_writelane_b32 v29, s0, 0
	s_cbranch_scc1 .LBB6_4
; %bb.1:
	v_writelane_b32 v29, s2, 1
	v_mov_b32_e32 v6, 0x700
	v_writelane_b32 v29, s6, 2
	v_mad_u64_u32 v[1:2], s[0:1], s6, v6, 0
	s_load_dwordx4 s[8:11], s[4:5], 0x0
	v_writelane_b32 v29, s4, 3
	s_load_dwordx2 s[0:1], s[4:5], 0x4
	v_writelane_b32 v29, s5, 4
	s_mov_b32 s89, 0
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[2:3], s[10:11]
	v_mov_b32_e32 v7, s8
	v_writelane_b32 v29, s0, 5
	v_writelane_b32 v29, s1, 6
	v_readlane_b32 s0, v29, 0
	v_mul_lo_u32 v5, v2, s0
	v_writelane_b32 v29, s0, 7
	v_writelane_b32 v29, s1, 8
	v_writelane_b32 v29, s2, 9
	v_mov_b32_e32 v8, s9
	v_writelane_b32 v29, s3, 10
	v_mad_u64_u32 v[1:2], s[0:1], v1, s0, v[7:8]
	s_mov_b32 s88, s89
	s_mov_b32 s7, 0x100f000
	v_add_i32_e32 v2, vcc, v5, v2
	s_mov_b32 s6, s89
	s_mov_b64 s[4:5], s[88:89]
	v_add_i32_e32 v1, vcc, v1, v3
	v_writelane_b32 v29, s4, 11
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	s_lshl_b32 s0, s33, 9
	v_writelane_b32 v29, s5, 12
	v_mov_b32_e32 v5, 0
	s_lshl_b32 vcc_lo, s33, 2
	v_writelane_b32 v29, s6, 13
	s_mov_b32 s88, s0
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v8, 0
	v_mov_b32_e32 v7, 0
	v_writelane_b32 v29, s7, 14
.LBB6_2:                                ; =>This Inner Loop Header: Depth=1
	v_writelane_b32 v29, s88, 15
	v_mad_u64_u32 v[10:11], s[0:1], s33, v6, v[1:2]
	v_writelane_b32 v29, s89, 16
	v_readlane_b32 s0, v29, 11
	v_readlane_b32 s1, v29, 12
	v_readlane_b32 s2, v29, 13
	v_readlane_b32 s3, v29, 14
	buffer_load_dword v12, v[10:11], s[0:3], 0 addr64
	buffer_load_dword v19, v[10:11], s[0:3], 0 addr64 offset:256
	buffer_load_dword v18, v[10:11], s[0:3], 0 addr64 offset:512
	buffer_load_dword v17, v[10:11], s[0:3], 0 addr64 offset:768
	buffer_load_dword v16, v[10:11], s[0:3], 0 addr64 offset:1024
	buffer_load_dword v15, v[10:11], s[0:3], 0 addr64 offset:1280
	buffer_load_dword v10, v[10:11], s[0:3], 0 addr64 offset:1536
	v_readlane_b32 s4, v29, 7
	v_readlane_b32 s6, v29, 9
	v_readlane_b32 s7, v29, 10
	s_lshl_b64 s[0:1], s[88:89], 2
	s_mov_b64 s[2:3], s[6:7]
	s_add_u32 s34, s2, s0
	v_readlane_b32 s5, v29, 8
	s_addc_u32 s35, s3, s1
	s_load_dwordx16 s[68:83], s[34:35], 0x0
	s_load_dwordx16 s[52:67], s[34:35], 0x10
	s_load_dwordx16 s[0:15], s[34:35], 0x20
	s_load_dwordx16 s[36:51], s[34:35], 0x180
                                        ; implicit-def: $vgpr26 : SGPR spill to VGPR lane
	s_load_dwordx16 s[16:31], s[34:35], 0x100
                                        ; implicit-def: $vgpr28 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr27 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr25 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr24 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v29, s0, 17
	v_writelane_b32 v29, s1, 18
	v_writelane_b32 v29, s2, 19
	v_writelane_b32 v29, s3, 20
	v_writelane_b32 v29, s4, 21
	v_writelane_b32 v29, s5, 22
	v_writelane_b32 v29, s6, 23
	v_writelane_b32 v29, s7, 24
	v_writelane_b32 v29, s8, 25
	v_writelane_b32 v29, s9, 26
	v_writelane_b32 v29, s10, 27
	v_writelane_b32 v29, s11, 28
	v_writelane_b32 v29, s12, 29
	v_writelane_b32 v29, s13, 30
	v_writelane_b32 v29, s14, 31
	v_writelane_b32 v29, s15, 32
	s_load_dwordx16 s[0:15], s[34:35], 0x30
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v29, s0, 33
	v_writelane_b32 v29, s1, 34
	v_writelane_b32 v29, s2, 35
	v_writelane_b32 v29, s3, 36
	v_writelane_b32 v29, s4, 37
	v_writelane_b32 v29, s5, 38
	v_writelane_b32 v29, s6, 39
	v_writelane_b32 v29, s7, 40
	v_writelane_b32 v29, s8, 41
	v_writelane_b32 v29, s9, 42
	v_writelane_b32 v29, s10, 43
	v_writelane_b32 v29, s11, 44
	v_writelane_b32 v29, s12, 45
	v_writelane_b32 v29, s13, 46
	v_writelane_b32 v29, s14, 47
	v_writelane_b32 v29, s15, 48
	s_mov_b64 s[4:5], s[72:73]
	s_mov_b64 s[6:7], s[74:75]
	s_mov_b64 s[8:9], s[76:77]
	s_mov_b64 s[10:11], s[78:79]
	s_mov_b64 s[12:13], s[80:81]
	s_mov_b64 s[14:15], s[82:83]
	s_mov_b32 s1, s69
	s_mov_b32 s3, s71
	v_writelane_b32 v29, s36, 49
	v_writelane_b32 v26, s51, 0
	v_writelane_b32 v26, s0, 1
	v_writelane_b32 v26, s1, 2
	v_writelane_b32 v26, s2, 3
	v_writelane_b32 v26, s3, 4
	v_writelane_b32 v26, s4, 5
	v_writelane_b32 v26, s5, 6
	v_writelane_b32 v26, s6, 7
	v_writelane_b32 v26, s7, 8
	v_writelane_b32 v26, s8, 9
	v_writelane_b32 v26, s9, 10
	v_writelane_b32 v26, s10, 11
	v_writelane_b32 v26, s11, 12
	v_writelane_b32 v26, s12, 13
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v20, 0xff00ff, v12
	v_lshrrev_b32_e32 v11, 8, v12
	v_and_b32_e32 v21, 0xff00ff, v11
	v_mul_u32_u24_e32 v11, 3, v20
	v_cvt_f32_ubyte3_e32 v14, v11
	v_cvt_f32_ubyte1_e32 v22, v11
	v_mul_f32_e32 v11, s70, v14
	v_mac_f32_e32 v11, s68, v22
	s_load_dwordx16 s[68:83], s[34:35], 0x80
	v_writelane_b32 v26, s13, 14
	v_writelane_b32 v26, s14, 15
	v_writelane_b32 v26, s15, 16
	v_mul_f32_e32 v13, s18, v14
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v12, s70, v14
	v_mac_f32_e32 v12, s68, v22
	v_writelane_b32 v26, s68, 17
	v_writelane_b32 v26, s69, 18
	v_writelane_b32 v26, s70, 19
	v_writelane_b32 v26, s71, 20
	v_writelane_b32 v26, s72, 21
	v_writelane_b32 v26, s73, 22
	v_writelane_b32 v26, s74, 23
	v_writelane_b32 v26, s75, 24
	v_writelane_b32 v26, s76, 25
	v_mul_f32_e32 v14, s38, v14
	v_writelane_b32 v26, s77, 26
	v_mac_f32_e32 v13, s16, v22
	v_mac_f32_e32 v14, s36, v22
	v_mul_u32_u24_e32 v22, 3, v21
	v_writelane_b32 v26, s78, 27
	v_cvt_f32_ubyte1_e32 v23, v22
	v_writelane_b32 v26, s79, 28
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v11, s1, v23
	v_writelane_b32 v26, s80, 29
	v_mac_f32_e32 v12, s69, v23
	v_mac_f32_e32 v13, s17, v23
	v_mac_f32_e32 v14, s37, v23
	v_mac_f32_e32 v11, s3, v22
	v_writelane_b32 v26, s81, 30
	v_mac_f32_e32 v12, s71, v22
	v_mac_f32_e32 v13, s19, v22
	v_mac_f32_e32 v14, s39, v22
	v_mul_u32_u24_e32 v22, 9, v20
	v_writelane_b32 v26, s82, 31
	v_cvt_f32_ubyte1_e32 v23, v22
	v_writelane_b32 v29, s37, 50
	v_writelane_b32 v26, s83, 32
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v11, s52, v23
	v_writelane_b32 v29, s38, 51
	v_mac_f32_e32 v11, s54, v22
	v_writelane_b32 v26, s52, 33
	v_writelane_b32 v29, s39, 52
	v_writelane_b32 v26, s53, 34
	v_writelane_b32 v29, s40, 53
	v_writelane_b32 v26, s54, 35
	v_writelane_b32 v29, s41, 54
	v_writelane_b32 v26, s55, 36
	v_writelane_b32 v29, s42, 55
	v_writelane_b32 v26, s56, 37
	v_writelane_b32 v29, s43, 56
	v_writelane_b32 v26, s57, 38
	v_writelane_b32 v29, s44, 57
	v_writelane_b32 v26, s58, 39
	v_writelane_b32 v29, s45, 58
	v_writelane_b32 v26, s59, 40
	v_writelane_b32 v29, s46, 59
	v_writelane_b32 v26, s60, 41
	v_writelane_b32 v29, s47, 60
	v_writelane_b32 v26, s61, 42
	v_writelane_b32 v29, s48, 61
	s_mov_b64 s[82:83], s[30:31]
	v_writelane_b32 v26, s62, 43
	v_writelane_b32 v29, s49, 62
	s_mov_b64 s[80:81], s[28:29]
	s_mov_b64 s[78:79], s[26:27]
	s_mov_b64 s[76:77], s[24:25]
	s_mov_b64 s[74:75], s[22:23]
	s_mov_b64 s[72:73], s[20:21]
	v_writelane_b32 v26, s63, 44
	s_load_dwordx16 s[16:31], s[34:35], 0x90
	v_writelane_b32 v29, s50, 63
	v_writelane_b32 v26, s64, 45
	s_load_dwordx16 s[36:51], s[34:35], 0x110
	v_writelane_b32 v26, s65, 46
	v_writelane_b32 v26, s66, 47
	v_writelane_b32 v26, s67, 48
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v26, s16, 49
	v_writelane_b32 v28, s31, 0
	v_writelane_b32 v28, s36, 1
	v_writelane_b32 v28, s37, 2
	v_writelane_b32 v28, s38, 3
	v_writelane_b32 v28, s39, 4
	v_writelane_b32 v28, s40, 5
	v_writelane_b32 v28, s41, 6
	v_writelane_b32 v28, s42, 7
	v_writelane_b32 v28, s43, 8
	v_writelane_b32 v28, s44, 9
	v_writelane_b32 v28, s45, 10
	v_writelane_b32 v28, s46, 11
	v_writelane_b32 v28, s47, 12
	s_load_dwordx16 s[0:15], s[34:35], 0x190
	v_writelane_b32 v26, s17, 50
	v_writelane_b32 v28, s48, 13
	v_writelane_b32 v26, s18, 51
	v_writelane_b32 v28, s49, 14
	v_writelane_b32 v26, s19, 52
	v_writelane_b32 v28, s50, 15
	v_writelane_b32 v26, s20, 53
	v_writelane_b32 v28, s51, 16
	v_writelane_b32 v26, s21, 54
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v28, s0, 17
	v_writelane_b32 v26, s22, 55
	v_writelane_b32 v28, s1, 18
	v_writelane_b32 v26, s23, 56
	v_writelane_b32 v28, s2, 19
	v_writelane_b32 v26, s24, 57
	v_writelane_b32 v28, s3, 20
	v_writelane_b32 v26, s25, 58
	v_mac_f32_e32 v12, s16, v23
	v_mac_f32_e32 v13, s36, v23
	v_writelane_b32 v28, s4, 21
	v_mac_f32_e32 v14, s0, v23
	v_writelane_b32 v26, s26, 59
	v_mac_f32_e32 v12, s18, v22
	v_mac_f32_e32 v13, s38, v22
	v_writelane_b32 v28, s5, 22
	v_mac_f32_e32 v14, s2, v22
	v_mul_u32_u24_e32 v22, 9, v21
	v_writelane_b32 v26, s27, 60
	v_writelane_b32 v28, s6, 23
	v_cvt_f32_ubyte1_e32 v23, v22
	v_writelane_b32 v26, s28, 61
	v_writelane_b32 v28, s7, 24
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v11, s53, v23
	v_mac_f32_e32 v12, s17, v23
	v_mac_f32_e32 v13, s37, v23
	v_mac_f32_e32 v14, s1, v23
	v_writelane_b32 v26, s29, 62
	v_writelane_b32 v28, s8, 25
	v_mac_f32_e32 v11, s55, v22
	v_mac_f32_e32 v12, s19, v22
	v_mac_f32_e32 v13, s39, v22
	v_mac_f32_e32 v14, s3, v22
	v_mul_u32_u24_e32 v22, 27, v20
	v_writelane_b32 v26, s30, 63
	v_writelane_b32 v28, s9, 26
	v_cvt_f32_ubyte1_e32 v23, v22
	v_readlane_b32 s16, v29, 17
	v_writelane_b32 v28, s10, 27
	v_cvt_f32_ubyte3_e32 v22, v22
	v_readlane_b32 s17, v29, 18
	v_readlane_b32 s18, v29, 19
	v_readlane_b32 s19, v29, 20
	v_readlane_b32 s20, v29, 21
	v_readlane_b32 s21, v29, 22
	v_readlane_b32 s22, v29, 23
	v_readlane_b32 s23, v29, 24
	v_readlane_b32 s24, v29, 25
	v_readlane_b32 s25, v29, 26
	v_readlane_b32 s26, v29, 27
	v_readlane_b32 s27, v29, 28
	v_readlane_b32 s28, v29, 29
	v_readlane_b32 s29, v29, 30
	v_readlane_b32 s30, v29, 31
	v_readlane_b32 s31, v29, 32
	v_mac_f32_e32 v11, s16, v23
	v_writelane_b32 v28, s11, 28
	v_mac_f32_e32 v11, s18, v22
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], s[34:35], 0xa0
	v_writelane_b32 v28, s12, 29
	v_writelane_b32 v28, s13, 30
	v_writelane_b32 v28, s14, 31
	v_writelane_b32 v28, s15, 32
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v28, s16, 33
	v_writelane_b32 v28, s17, 34
	v_writelane_b32 v28, s18, 35
	v_writelane_b32 v28, s19, 36
	v_writelane_b32 v28, s20, 37
	v_writelane_b32 v28, s21, 38
	v_writelane_b32 v28, s22, 39
	v_writelane_b32 v28, s23, 40
	v_writelane_b32 v28, s24, 41
	v_writelane_b32 v28, s25, 42
	v_writelane_b32 v28, s26, 43
	v_writelane_b32 v28, s27, 44
	s_load_dwordx16 s[36:51], s[34:35], 0x120
	v_writelane_b32 v28, s28, 45
	s_load_dwordx16 s[0:15], s[34:35], 0x1a0
	v_writelane_b32 v28, s29, 46
	v_writelane_b32 v28, s30, 47
	v_writelane_b32 v28, s31, 48
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v28, s36, 49
	v_writelane_b32 v27, s51, 0
	v_writelane_b32 v27, s0, 1
	v_writelane_b32 v27, s1, 2
	v_writelane_b32 v27, s2, 3
	v_writelane_b32 v27, s3, 4
	v_mac_f32_e32 v12, s16, v23
	v_mac_f32_e32 v13, s36, v23
	v_writelane_b32 v27, s4, 5
	v_mac_f32_e32 v14, s0, v23
	v_mac_f32_e32 v12, s18, v22
	v_mac_f32_e32 v13, s38, v22
	v_writelane_b32 v27, s5, 6
	v_mac_f32_e32 v14, s2, v22
	v_mul_u32_u24_e32 v22, 27, v21
	v_writelane_b32 v27, s6, 7
	v_cvt_f32_ubyte1_e32 v23, v22
	v_writelane_b32 v27, s7, 8
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v11, s53, v23
	v_mac_f32_e32 v12, s17, v23
	v_mac_f32_e32 v13, s37, v23
	v_mac_f32_e32 v14, s1, v23
	v_writelane_b32 v27, s8, 9
	v_mac_f32_e32 v11, s55, v22
	v_mac_f32_e32 v12, s19, v22
	v_mac_f32_e32 v13, s39, v22
	v_mac_f32_e32 v14, s3, v22
	v_mul_u32_u24_e32 v22, 0x51, v20
	v_writelane_b32 v27, s9, 10
	v_cvt_f32_ubyte1_e32 v23, v22
	v_readlane_b32 s16, v29, 33
	v_writelane_b32 v27, s10, 11
	v_cvt_f32_ubyte3_e32 v22, v22
	v_readlane_b32 s17, v29, 34
	v_readlane_b32 s18, v29, 35
	v_readlane_b32 s19, v29, 36
	v_readlane_b32 s20, v29, 37
	v_readlane_b32 s21, v29, 38
	v_readlane_b32 s22, v29, 39
	v_readlane_b32 s23, v29, 40
	v_readlane_b32 s24, v29, 41
	v_readlane_b32 s25, v29, 42
	v_readlane_b32 s26, v29, 43
	v_readlane_b32 s27, v29, 44
	v_readlane_b32 s28, v29, 45
	v_readlane_b32 s29, v29, 46
	v_readlane_b32 s30, v29, 47
	v_readlane_b32 s31, v29, 48
	v_mac_f32_e32 v11, s16, v23
	v_writelane_b32 v27, s11, 12
	v_mac_f32_e32 v11, s18, v22
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], s[34:35], 0xb0
	v_writelane_b32 v27, s12, 13
	v_writelane_b32 v27, s13, 14
	v_writelane_b32 v28, s37, 50
	v_writelane_b32 v27, s14, 15
	v_writelane_b32 v28, s38, 51
	v_writelane_b32 v27, s15, 16
	v_writelane_b32 v28, s39, 52
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v27, s16, 17
	v_writelane_b32 v28, s40, 53
	v_writelane_b32 v27, s17, 18
	v_writelane_b32 v28, s41, 54
	v_writelane_b32 v27, s18, 19
	v_writelane_b32 v28, s42, 55
	v_writelane_b32 v27, s19, 20
	v_writelane_b32 v28, s43, 56
	v_writelane_b32 v27, s20, 21
	v_writelane_b32 v28, s44, 57
	v_writelane_b32 v27, s21, 22
	v_writelane_b32 v28, s45, 58
	v_writelane_b32 v27, s22, 23
	v_writelane_b32 v28, s46, 59
	v_writelane_b32 v27, s23, 24
	v_writelane_b32 v28, s47, 60
	v_writelane_b32 v27, s24, 25
	v_writelane_b32 v28, s48, 61
	v_writelane_b32 v27, s25, 26
	v_writelane_b32 v28, s49, 62
	v_writelane_b32 v27, s26, 27
	v_writelane_b32 v28, s50, 63
	v_writelane_b32 v27, s27, 28
	s_load_dwordx16 s[36:51], s[34:35], 0x130
	v_writelane_b32 v27, s28, 29
	v_writelane_b32 v27, s29, 30
	v_writelane_b32 v27, s30, 31
	v_writelane_b32 v27, s31, 32
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v27, s36, 33
	v_writelane_b32 v27, s37, 34
	v_writelane_b32 v27, s38, 35
	v_writelane_b32 v27, s39, 36
	v_writelane_b32 v27, s40, 37
	v_writelane_b32 v27, s41, 38
	v_writelane_b32 v27, s42, 39
	v_writelane_b32 v27, s43, 40
	v_writelane_b32 v27, s44, 41
	v_writelane_b32 v27, s45, 42
	v_writelane_b32 v27, s46, 43
	v_writelane_b32 v27, s47, 44
	s_load_dwordx16 s[0:15], s[34:35], 0x1b0
	v_writelane_b32 v27, s48, 45
	v_writelane_b32 v27, s49, 46
	v_writelane_b32 v27, s50, 47
	v_writelane_b32 v27, s51, 48
	v_mac_f32_e32 v12, s16, v23
	v_mac_f32_e32 v13, s36, v23
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v27, s0, 49
	v_mac_f32_e32 v14, s0, v23
	v_mac_f32_e32 v12, s18, v22
	v_mac_f32_e32 v13, s38, v22
	v_mac_f32_e32 v14, s2, v22
	v_mul_u32_u24_e32 v22, 0x51, v21
	v_cvt_f32_ubyte1_e32 v23, v22
	v_cvt_f32_ubyte3_e32 v22, v22
	v_mac_f32_e32 v12, s17, v23
	v_mac_f32_e32 v12, s19, v22
	s_load_dwordx16 s[16:31], s[34:35], 0x40
	v_writelane_b32 v25, s15, 0
	v_mac_f32_e32 v13, s37, v23
	v_mac_f32_e32 v13, s39, v22
	s_load_dwordx16 s[36:51], s[34:35], 0xc0
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v25, s16, 1
	v_writelane_b32 v25, s17, 2
	v_writelane_b32 v25, s18, 3
	v_writelane_b32 v25, s19, 4
	v_writelane_b32 v25, s20, 5
	v_writelane_b32 v25, s21, 6
	v_writelane_b32 v25, s22, 7
	v_writelane_b32 v25, s23, 8
	v_writelane_b32 v25, s24, 9
	v_writelane_b32 v25, s25, 10
	v_writelane_b32 v25, s26, 11
	v_writelane_b32 v25, s27, 12
	v_writelane_b32 v25, s28, 13
	v_writelane_b32 v25, s29, 14
	v_writelane_b32 v25, s30, 15
	v_writelane_b32 v25, s31, 16
	v_writelane_b32 v25, s36, 17
	v_writelane_b32 v25, s37, 18
	v_writelane_b32 v25, s38, 19
	v_writelane_b32 v25, s39, 20
	v_writelane_b32 v25, s40, 21
	v_writelane_b32 v25, s41, 22
	v_writelane_b32 v25, s42, 23
	v_writelane_b32 v25, s43, 24
	v_writelane_b32 v25, s44, 25
	v_writelane_b32 v25, s45, 26
	v_writelane_b32 v25, s46, 27
	v_writelane_b32 v25, s47, 28
	v_writelane_b32 v25, s48, 29
	v_writelane_b32 v27, s1, 50
	v_writelane_b32 v25, s49, 30
	v_writelane_b32 v27, s2, 51
	v_mac_f32_e32 v11, s53, v23
	v_writelane_b32 v25, s50, 31
	v_writelane_b32 v27, s3, 52
	v_mac_f32_e32 v11, s55, v22
	v_writelane_b32 v25, s51, 32
	s_load_dwordx16 s[40:55], s[34:35], 0x140
	v_writelane_b32 v27, s4, 53
	v_writelane_b32 v27, s5, 54
	v_writelane_b32 v27, s6, 55
	v_writelane_b32 v27, s7, 56
	v_writelane_b32 v27, s8, 57
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v25, s40, 33
	v_writelane_b32 v27, s9, 58
	v_writelane_b32 v25, s41, 34
	v_writelane_b32 v27, s10, 59
	v_writelane_b32 v25, s42, 35
	v_writelane_b32 v27, s11, 60
	v_writelane_b32 v25, s43, 36
	v_writelane_b32 v27, s12, 61
	v_writelane_b32 v25, s44, 37
	v_writelane_b32 v27, s13, 62
	v_mac_f32_e32 v14, s1, v23
	v_writelane_b32 v25, s45, 38
	v_writelane_b32 v27, s14, 63
	v_mac_f32_e32 v14, s3, v22
	v_writelane_b32 v25, s46, 39
	s_load_dwordx16 s[0:15], s[34:35], 0x1c0
	v_writelane_b32 v25, s47, 40
	v_writelane_b32 v25, s48, 41
	v_mul_u32_u24_e32 v20, 0xf3, v20
	v_writelane_b32 v25, s49, 42
	v_cvt_f32_ubyte1_e32 v22, v20
	v_writelane_b32 v25, s50, 43
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v11, s16, v22
	v_mac_f32_e32 v12, s36, v22
	v_writelane_b32 v25, s51, 44
	v_mac_f32_e32 v13, s40, v22
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v14, s0, v22
	v_mac_f32_e32 v11, s18, v20
	v_mac_f32_e32 v12, s38, v20
	v_writelane_b32 v25, s52, 45
	v_mac_f32_e32 v13, s42, v20
	v_mac_f32_e32 v14, s2, v20
	v_mul_u32_u24_e32 v20, 0xf3, v21
	v_writelane_b32 v25, s53, 46
	v_cvt_f32_ubyte1_e32 v21, v20
	v_writelane_b32 v25, s54, 47
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v12, s37, v21
	v_mac_f32_e32 v13, s41, v21
	v_writelane_b32 v25, s55, 48
	v_mac_f32_e32 v12, s39, v20
	v_mac_f32_e32 v13, s43, v20
	v_readlane_b32 s36, v26, 17
	v_mac_f32_e32 v11, s17, v21
	v_mac_f32_e32 v14, s1, v21
	s_mov_b64 s[94:95], s[14:15]
	v_readlane_b32 s40, v26, 21
	v_readlane_b32 s41, v26, 22
	v_mac_f32_e32 v11, s19, v20
	v_mac_f32_e32 v14, s3, v20
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b64 s[90:91], s[10:11]
	s_mov_b64 s[88:89], s[8:9]
	s_mov_b64 s[86:87], s[6:7]
	s_mov_b64 s[84:85], s[4:5]
	s_waitcnt vmcnt(5)
	v_and_b32_e32 v20, 0xff00ff, v19
	v_readlane_b32 s42, v26, 23
	v_readlane_b32 s43, v26, 24
	v_readlane_b32 s44, v26, 25
	v_readlane_b32 s45, v26, 26
	v_readlane_b32 s46, v26, 27
	v_readlane_b32 s47, v26, 28
	v_readlane_b32 s48, v26, 29
	v_readlane_b32 s49, v26, 30
	v_readlane_b32 s50, v26, 31
	v_readlane_b32 s51, v26, 32
	s_mov_b64 s[4:5], s[40:41]
	v_mul_u32_u24_e32 v21, 3, v20
	s_mov_b64 s[8:9], s[44:45]
	s_mov_b64 s[10:11], s[46:47]
	s_mov_b64 s[12:13], s[48:49]
	s_mov_b64 s[14:15], s[50:51]
	v_cvt_f32_ubyte1_e32 v22, v21
	s_mov_b64 s[8:9], s[72:73]
	v_cvt_f32_ubyte3_e32 v21, v21
	s_mov_b64 s[6:7], s[42:43]
	v_mac_f32_e32 v12, s4, v22
	s_mov_b64 s[10:11], s[74:75]
	s_mov_b64 s[12:13], s[76:77]
	s_mov_b64 s[14:15], s[78:79]
	s_mov_b64 s[16:17], s[80:81]
	s_mov_b64 s[18:19], s[82:83]
	v_mac_f32_e32 v12, s6, v21
	v_writelane_b32 v25, s4, 49
	v_writelane_b32 v25, s5, 50
	v_writelane_b32 v25, s6, 51
	v_writelane_b32 v25, s7, 52
	v_writelane_b32 v25, s8, 53
	v_writelane_b32 v25, s9, 54
	v_writelane_b32 v25, s10, 55
	v_writelane_b32 v25, s11, 56
	v_writelane_b32 v25, s12, 57
	v_writelane_b32 v25, s13, 58
	v_writelane_b32 v25, s14, 59
	v_writelane_b32 v25, s15, 60
	v_writelane_b32 v25, s16, 61
	v_writelane_b32 v25, s17, 62
	v_readlane_b32 s52, v26, 1
	v_writelane_b32 v25, s18, 63
	v_writelane_b32 v24, s19, 0
	v_readlane_b32 s12, v29, 49
	v_readlane_b32 s53, v26, 2
	v_readlane_b32 s54, v26, 3
	v_readlane_b32 s55, v26, 4
	v_readlane_b32 s56, v26, 5
	v_readlane_b32 s57, v26, 6
	v_readlane_b32 s58, v26, 7
	v_readlane_b32 s59, v26, 8
	v_readlane_b32 s60, v26, 9
	v_readlane_b32 s61, v26, 10
	v_readlane_b32 s62, v26, 11
	v_readlane_b32 s63, v26, 12
	v_readlane_b32 s13, v29, 50
	v_readlane_b32 s14, v29, 51
	v_readlane_b32 s15, v29, 52
	v_readlane_b32 s16, v29, 53
	v_readlane_b32 s17, v29, 54
	v_readlane_b32 s18, v29, 55
	v_readlane_b32 s19, v29, 56
	v_readlane_b32 s20, v29, 57
	v_readlane_b32 s21, v29, 58
	v_readlane_b32 s22, v29, 59
	v_readlane_b32 s23, v29, 60
	v_lshrrev_b32_e32 v19, 8, v19
	v_readlane_b32 s64, v26, 13
	v_readlane_b32 s65, v26, 14
	v_readlane_b32 s66, v26, 15
	v_readlane_b32 s67, v26, 16
	s_mov_b64 s[52:53], s[56:57]
	v_readlane_b32 s24, v29, 61
	v_readlane_b32 s25, v29, 62
	v_readlane_b32 s26, v29, 63
	v_readlane_b32 s27, v26, 0
	s_mov_b64 s[12:13], s[16:17]
	v_and_b32_e32 v19, 0xff00ff, v19
	s_mov_b64 s[54:55], s[58:59]
	v_mac_f32_e32 v11, s52, v22
	v_mac_f32_e32 v13, s8, v22
	s_mov_b64 s[14:15], s[18:19]
	v_mac_f32_e32 v14, s12, v22
	v_readlane_b32 s68, v26, 33
	v_mac_f32_e32 v11, s54, v21
	v_readlane_b32 s37, v26, 18
	v_readlane_b32 s38, v26, 19
	v_readlane_b32 s39, v26, 20
	v_mac_f32_e32 v13, s10, v21
	s_mov_b64 s[16:17], s[20:21]
	s_mov_b64 s[18:19], s[22:23]
	s_mov_b64 s[20:21], s[24:25]
	s_mov_b64 s[22:23], s[26:27]
	v_mac_f32_e32 v14, s14, v21
	v_mul_u32_u24_e32 v21, 3, v19
	v_readlane_b32 s72, v26, 37
	v_readlane_b32 s73, v26, 38
	s_mov_b64 s[56:57], s[60:61]
	s_mov_b64 s[58:59], s[62:63]
	s_mov_b64 s[60:61], s[64:65]
	s_mov_b64 s[62:63], s[66:67]
	v_cvt_f32_ubyte1_e32 v22, v21
	v_readlane_b32 s69, v26, 34
	v_readlane_b32 s70, v26, 35
	v_readlane_b32 s71, v26, 36
	v_readlane_b32 s74, v26, 39
	v_readlane_b32 s75, v26, 40
	v_readlane_b32 s76, v26, 41
	v_readlane_b32 s77, v26, 42
	v_readlane_b32 s78, v26, 43
	v_readlane_b32 s79, v26, 44
	v_readlane_b32 s80, v26, 45
	v_readlane_b32 s81, v26, 46
	v_readlane_b32 s82, v26, 47
	v_readlane_b32 s83, v26, 48
	s_mov_b64 s[16:17], s[72:73]
	v_readlane_b32 s36, v26, 49
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v11, s53, v22
	v_mac_f32_e32 v12, s5, v22
	v_mac_f32_e32 v13, s9, v22
	v_mac_f32_e32 v14, s13, v22
	s_mov_b64 s[20:21], s[76:77]
	s_mov_b64 s[22:23], s[78:79]
	s_mov_b64 s[24:25], s[80:81]
	s_mov_b64 s[26:27], s[82:83]
	v_readlane_b32 s40, v26, 53
	v_readlane_b32 s41, v26, 54
	v_readlane_b32 s56, v28, 1
	v_mac_f32_e32 v11, s55, v21
	v_mac_f32_e32 v12, s7, v21
	v_mac_f32_e32 v13, s11, v21
	v_mac_f32_e32 v14, s15, v21
	v_mul_u32_u24_e32 v21, 9, v20
	v_readlane_b32 s42, v26, 55
	v_readlane_b32 s43, v26, 56
	v_readlane_b32 s44, v26, 57
	v_readlane_b32 s45, v26, 58
	v_readlane_b32 s46, v26, 59
	v_readlane_b32 s47, v26, 60
	v_readlane_b32 s48, v26, 61
	v_readlane_b32 s49, v26, 62
	v_readlane_b32 s50, v26, 63
	v_readlane_b32 s51, v28, 0
	s_mov_b64 s[20:21], s[40:41]
	v_readlane_b32 s60, v28, 5
	v_readlane_b32 s61, v28, 6
	v_readlane_b32 s0, v28, 17
	v_cvt_f32_ubyte1_e32 v22, v21
	s_mov_b64 s[22:23], s[42:43]
	s_mov_b64 s[24:25], s[44:45]
	s_mov_b64 s[26:27], s[46:47]
	s_mov_b64 s[28:29], s[48:49]
	s_mov_b64 s[30:31], s[50:51]
	v_readlane_b32 s62, v28, 7
	v_readlane_b32 s63, v28, 8
	v_readlane_b32 s64, v28, 9
	v_readlane_b32 s65, v28, 10
	v_readlane_b32 s66, v28, 11
	v_readlane_b32 s67, v28, 12
	v_readlane_b32 s68, v28, 13
	v_readlane_b32 s69, v28, 14
	v_readlane_b32 s70, v28, 15
	v_readlane_b32 s71, v28, 16
	s_mov_b64 s[40:41], s[60:61]
	v_readlane_b32 s4, v28, 21
	v_cvt_f32_ubyte3_e32 v21, v21
	s_mov_b64 s[18:19], s[74:75]
	v_mac_f32_e32 v11, s16, v22
	v_mac_f32_e32 v12, s20, v22
	s_mov_b64 s[42:43], s[62:63]
	v_mac_f32_e32 v13, s40, v22
	v_readlane_b32 s6, v28, 23
	v_mac_f32_e32 v14, s4, v22
	v_mac_f32_e32 v11, s18, v21
	v_mac_f32_e32 v12, s22, v21
	v_mac_f32_e32 v13, s42, v21
	v_mac_f32_e32 v14, s6, v21
	v_mul_u32_u24_e32 v21, 9, v19
	s_mov_b64 s[44:45], s[64:65]
	s_mov_b64 s[46:47], s[66:67]
	s_mov_b64 s[48:49], s[68:69]
	s_mov_b64 s[50:51], s[70:71]
	v_cvt_f32_ubyte1_e32 v22, v21
	v_readlane_b32 s68, v29, 17
	v_readlane_b32 s57, v28, 2
	v_readlane_b32 s58, v28, 3
	v_readlane_b32 s59, v28, 4
	v_readlane_b32 s5, v28, 22
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v11, s17, v22
	v_mac_f32_e32 v12, s21, v22
	v_readlane_b32 s69, v29, 18
	v_readlane_b32 s70, v29, 19
	v_readlane_b32 s71, v29, 20
	v_readlane_b32 s72, v29, 21
	v_readlane_b32 s73, v29, 22
	v_readlane_b32 s37, v26, 50
	v_readlane_b32 s38, v26, 51
	v_readlane_b32 s39, v26, 52
	v_readlane_b32 s1, v28, 18
	v_readlane_b32 s2, v28, 19
	v_readlane_b32 s3, v28, 20
	v_readlane_b32 s7, v28, 24
	v_readlane_b32 s8, v28, 25
	v_readlane_b32 s9, v28, 26
	v_readlane_b32 s10, v28, 27
	v_readlane_b32 s11, v28, 28
	v_readlane_b32 s12, v28, 29
	v_readlane_b32 s13, v28, 30
	v_readlane_b32 s14, v28, 31
	v_readlane_b32 s15, v28, 32
	v_mac_f32_e32 v11, s19, v21
	v_mac_f32_e32 v12, s23, v21
	v_mac_f32_e32 v13, s41, v22
	v_mac_f32_e32 v14, s5, v22
	v_readlane_b32 s74, v29, 23
	v_readlane_b32 s75, v29, 24
	v_readlane_b32 s76, v29, 25
	v_readlane_b32 s77, v29, 26
	v_readlane_b32 s78, v29, 27
	v_readlane_b32 s79, v29, 28
	v_readlane_b32 s80, v29, 29
	v_readlane_b32 s81, v29, 30
	v_readlane_b32 s82, v29, 31
	v_readlane_b32 s83, v29, 32
	s_mov_b64 s[16:17], s[72:73]
	v_readlane_b32 s56, v28, 49
	v_mac_f32_e32 v13, s43, v21
	v_mac_f32_e32 v14, s7, v21
	v_mul_u32_u24_e32 v21, 27, v20
	s_mov_b64 s[20:21], s[76:77]
	s_mov_b64 s[22:23], s[78:79]
	s_mov_b64 s[24:25], s[80:81]
	s_mov_b64 s[26:27], s[82:83]
	v_readlane_b32 s36, v28, 33
	v_readlane_b32 s60, v28, 53
	v_readlane_b32 s61, v28, 54
	v_readlane_b32 s0, v27, 1
	v_cvt_f32_ubyte1_e32 v22, v21
	v_readlane_b32 s40, v28, 37
	v_readlane_b32 s62, v28, 55
	v_readlane_b32 s63, v28, 56
	v_readlane_b32 s64, v28, 57
	v_readlane_b32 s65, v28, 58
	v_readlane_b32 s66, v28, 59
	v_readlane_b32 s67, v28, 60
	v_readlane_b32 s68, v28, 61
	v_readlane_b32 s69, v28, 62
	v_readlane_b32 s70, v28, 63
	v_readlane_b32 s71, v27, 0
	s_mov_b64 s[20:21], s[60:61]
	v_readlane_b32 s4, v27, 5
	v_cvt_f32_ubyte3_e32 v21, v21
	s_mov_b64 s[18:19], s[74:75]
	v_mac_f32_e32 v11, s16, v22
	v_readlane_b32 s42, v28, 39
	v_mac_f32_e32 v12, s40, v22
	s_mov_b64 s[22:23], s[62:63]
	v_mac_f32_e32 v13, s20, v22
	v_readlane_b32 s6, v27, 7
	v_mac_f32_e32 v14, s4, v22
	v_mac_f32_e32 v11, s18, v21
	v_mac_f32_e32 v12, s42, v21
	v_mac_f32_e32 v13, s22, v21
	v_mac_f32_e32 v14, s6, v21
	v_mul_u32_u24_e32 v21, 27, v19
	v_readlane_b32 s5, v27, 6
	v_cvt_f32_ubyte1_e32 v22, v21
	s_mov_b64 s[24:25], s[64:65]
	s_mov_b64 s[26:27], s[66:67]
	s_mov_b64 s[28:29], s[68:69]
	s_mov_b64 s[30:31], s[70:71]
	v_readlane_b32 s1, v27, 2
	v_readlane_b32 s2, v27, 3
	v_readlane_b32 s3, v27, 4
	v_readlane_b32 s7, v27, 8
	v_readlane_b32 s8, v27, 9
	v_readlane_b32 s9, v27, 10
	v_readlane_b32 s10, v27, 11
	v_readlane_b32 s11, v27, 12
	v_readlane_b32 s12, v27, 13
	v_readlane_b32 s13, v27, 14
	v_readlane_b32 s14, v27, 15
	v_readlane_b32 s15, v27, 16
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v11, s17, v22
	v_mac_f32_e32 v13, s21, v22
	v_mac_f32_e32 v14, s5, v22
	v_mac_f32_e32 v11, s19, v21
	v_mac_f32_e32 v13, s23, v21
	v_mac_f32_e32 v14, s7, v21
	v_readlane_b32 s0, v27, 17
	v_readlane_b32 s16, v27, 33
	v_readlane_b32 s41, v28, 38
	v_readlane_b32 s50, v28, 47
	v_readlane_b32 s51, v28, 48
	v_readlane_b32 s57, v28, 50
	v_readlane_b32 s58, v28, 51
	v_readlane_b32 s59, v28, 52
	v_readlane_b32 s8, v27, 25
	v_readlane_b32 s9, v27, 26
	v_readlane_b32 s10, v27, 27
	v_readlane_b32 s11, v27, 28
	v_readlane_b32 s12, v27, 29
	v_readlane_b32 s13, v27, 30
	v_readlane_b32 s14, v27, 31
	v_readlane_b32 s15, v27, 32
	v_readlane_b32 s17, v27, 34
	v_readlane_b32 s18, v27, 35
	v_readlane_b32 s19, v27, 36
	v_readlane_b32 s20, v27, 37
	v_readlane_b32 s21, v27, 38
	v_readlane_b32 s37, v28, 34
	v_readlane_b32 s38, v28, 35
	v_readlane_b32 s39, v28, 36
	v_readlane_b32 s43, v28, 40
	v_readlane_b32 s44, v28, 41
	v_readlane_b32 s45, v28, 42
	v_readlane_b32 s46, v28, 43
	v_readlane_b32 s47, v28, 44
	v_readlane_b32 s48, v28, 45
	v_readlane_b32 s49, v28, 46
	v_mac_f32_e32 v12, s41, v22
	s_mov_b64 s[82:83], s[50:51]
	v_readlane_b32 s22, v27, 39
	v_readlane_b32 s23, v27, 40
	v_readlane_b32 s24, v27, 41
	v_readlane_b32 s25, v27, 42
	v_readlane_b32 s26, v27, 43
	v_readlane_b32 s27, v27, 44
	v_readlane_b32 s28, v27, 45
	v_readlane_b32 s29, v27, 46
	v_readlane_b32 s30, v27, 47
	v_readlane_b32 s31, v27, 48
	s_mov_b64 s[8:9], s[20:21]
	v_readlane_b32 s52, v27, 49
	v_mac_f32_e32 v12, s43, v21
	s_mov_b64 s[80:81], s[48:49]
	s_mov_b64 s[78:79], s[46:47]
	s_mov_b64 s[76:77], s[44:45]
	v_mul_u32_u24_e32 v21, 0x51, v20
	v_readlane_b32 s36, v29, 33
	s_mov_b64 s[12:13], s[24:25]
	s_mov_b64 s[14:15], s[26:27]
	s_mov_b64 s[16:17], s[28:29]
	s_mov_b64 s[18:19], s[30:31]
	v_readlane_b32 s56, v27, 53
	v_readlane_b32 s57, v27, 54
	v_cvt_f32_ubyte1_e32 v22, v21
	v_readlane_b32 s40, v29, 37
	v_readlane_b32 s4, v27, 21
	s_mov_b64 s[10:11], s[22:23]
	v_readlane_b32 s58, v27, 55
	v_readlane_b32 s59, v27, 56
	v_readlane_b32 s60, v27, 57
	v_readlane_b32 s61, v27, 58
	v_readlane_b32 s62, v27, 59
	v_readlane_b32 s63, v27, 60
	v_readlane_b32 s64, v27, 61
	v_readlane_b32 s65, v27, 62
	v_readlane_b32 s66, v27, 63
	v_readlane_b32 s67, v25, 0
	s_mov_b64 s[12:13], s[56:57]
	v_cvt_f32_ubyte3_e32 v21, v21
	v_readlane_b32 s42, v29, 39
	v_mac_f32_e32 v11, s40, v22
	v_readlane_b32 s6, v27, 23
	v_mac_f32_e32 v12, s4, v22
	v_mac_f32_e32 v13, s8, v22
	s_mov_b64 s[14:15], s[58:59]
	v_mac_f32_e32 v14, s12, v22
	v_mac_f32_e32 v11, s42, v21
	v_mac_f32_e32 v12, s6, v21
	v_mac_f32_e32 v13, s10, v21
	v_mac_f32_e32 v14, s14, v21
	v_mul_u32_u24_e32 v21, 0x51, v19
	v_readlane_b32 s41, v29, 38
	v_readlane_b32 s5, v27, 22
	v_cvt_f32_ubyte1_e32 v22, v21
	v_readlane_b32 s37, v29, 34
	v_readlane_b32 s38, v29, 35
	v_readlane_b32 s39, v29, 36
	v_readlane_b32 s43, v29, 40
	v_readlane_b32 s44, v29, 41
	v_readlane_b32 s45, v29, 42
	v_readlane_b32 s46, v29, 43
	v_readlane_b32 s47, v29, 44
	v_readlane_b32 s48, v29, 45
	v_readlane_b32 s49, v29, 46
	v_readlane_b32 s50, v29, 47
	v_readlane_b32 s51, v29, 48
	v_readlane_b32 s1, v27, 18
	v_readlane_b32 s2, v27, 19
	v_readlane_b32 s3, v27, 20
	v_readlane_b32 s7, v27, 24
	s_mov_b64 s[16:17], s[60:61]
	s_mov_b64 s[18:19], s[62:63]
	s_mov_b64 s[20:21], s[64:65]
	s_mov_b64 s[22:23], s[66:67]
	v_cvt_f32_ubyte3_e32 v21, v21
	v_mac_f32_e32 v11, s41, v22
	v_mac_f32_e32 v12, s5, v22
	v_mac_f32_e32 v13, s9, v22
	v_mac_f32_e32 v14, s13, v22
	v_mac_f32_e32 v11, s43, v21
	v_mac_f32_e32 v12, s7, v21
	v_mac_f32_e32 v13, s11, v21
	v_mac_f32_e32 v14, s15, v21
	v_readlane_b32 s16, v25, 1
	v_readlane_b32 s0, v25, 17
	v_readlane_b32 s36, v25, 33
	v_mul_u32_u24_e32 v20, 0xf3, v20
	v_readlane_b32 s17, v25, 2
	v_readlane_b32 s18, v25, 3
	v_readlane_b32 s19, v25, 4
	v_readlane_b32 s8, v25, 25
	v_readlane_b32 s9, v25, 26
	v_readlane_b32 s10, v25, 27
	v_readlane_b32 s11, v25, 28
	v_readlane_b32 s12, v25, 29
	v_readlane_b32 s13, v25, 30
	v_readlane_b32 s14, v25, 31
	v_readlane_b32 s15, v25, 32
	v_readlane_b32 s40, v25, 37
	v_readlane_b32 s41, v25, 38
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s20, v25, 5
	v_readlane_b32 s4, v25, 21
	v_readlane_b32 s42, v25, 39
	v_readlane_b32 s43, v25, 40
	v_readlane_b32 s44, v25, 41
	v_readlane_b32 s45, v25, 42
	v_readlane_b32 s46, v25, 43
	v_readlane_b32 s47, v25, 44
	v_readlane_b32 s48, v25, 45
	v_readlane_b32 s49, v25, 46
	v_readlane_b32 s50, v25, 47
	v_readlane_b32 s51, v25, 48
	s_mov_b64 s[8:9], s[40:41]
	v_readlane_b32 s53, v27, 50
	v_readlane_b32 s54, v27, 51
	v_readlane_b32 s55, v27, 52
	v_cvt_f32_ubyte3_e32 v20, v20
	v_readlane_b32 s22, v25, 7
	v_mac_f32_e32 v11, s20, v21
	v_readlane_b32 s6, v25, 23
	v_mac_f32_e32 v12, s4, v21
	s_mov_b64 s[10:11], s[42:43]
	v_mac_f32_e32 v13, s8, v21
	v_mac_f32_e32 v14, s84, v21
	v_mul_u32_u24_e32 v19, 0xf3, v19
	v_readlane_b32 s21, v25, 6
	v_mac_f32_e32 v11, s22, v20
	v_readlane_b32 s5, v25, 22
	v_mac_f32_e32 v12, s6, v20
	s_mov_b64 s[12:13], s[44:45]
	s_mov_b64 s[14:15], s[46:47]
	s_mov_b64 s[16:17], s[48:49]
	s_mov_b64 s[18:19], s[50:51]
	v_mac_f32_e32 v13, s10, v20
	v_mac_f32_e32 v14, s86, v20
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s44, v26, 17
	v_readlane_b32 s23, v25, 8
	v_readlane_b32 s7, v25, 24
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s21, v20
	v_mac_f32_e32 v12, s5, v20
	v_mac_f32_e32 v13, s9, v20
	v_mac_f32_e32 v14, s85, v20
	v_readlane_b32 s56, v26, 29
	v_readlane_b32 s57, v26, 30
	v_readlane_b32 s58, v26, 31
	v_readlane_b32 s59, v26, 32
	v_readlane_b32 s24, v25, 9
	v_readlane_b32 s25, v25, 10
	v_readlane_b32 s1, v25, 18
	v_readlane_b32 s2, v25, 19
	v_readlane_b32 s3, v25, 20
	v_readlane_b32 s37, v25, 34
	v_readlane_b32 s38, v25, 35
	v_readlane_b32 s39, v25, 36
	v_mac_f32_e32 v11, s23, v19
	v_mac_f32_e32 v12, s7, v19
	v_mac_f32_e32 v13, s11, v19
	v_mac_f32_e32 v14, s87, v19
	s_waitcnt vmcnt(4)
	v_and_b32_e32 v19, 0xff00ff, v18
	v_readlane_b32 s45, v26, 18
	v_readlane_b32 s46, v26, 19
	v_readlane_b32 s47, v26, 20
	v_readlane_b32 s48, v26, 21
	v_readlane_b32 s49, v26, 22
	v_readlane_b32 s50, v26, 23
	v_readlane_b32 s51, v26, 24
	v_readlane_b32 s56, v29, 49
	v_readlane_b32 s26, v25, 11
	v_readlane_b32 s27, v25, 12
	v_readlane_b32 s28, v25, 13
	v_readlane_b32 s29, v25, 14
	v_readlane_b32 s30, v25, 15
	v_readlane_b32 s31, v25, 16
	s_mov_b64 s[16:17], s[24:25]
	v_mul_u32_u24_e32 v20, 3, v19
	v_readlane_b32 s0, v26, 1
	v_readlane_b32 s36, v25, 49
	v_readlane_b32 s64, v29, 57
	v_readlane_b32 s65, v29, 58
	s_mov_b64 s[18:19], s[26:27]
	s_mov_b64 s[20:21], s[28:29]
	s_mov_b64 s[22:23], s[30:31]
	v_lshrrev_b32_e32 v18, 8, v18
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s8, v26, 9
	v_readlane_b32 s52, v26, 25
	v_readlane_b32 s44, v25, 57
	v_readlane_b32 s66, v29, 59
	v_readlane_b32 s67, v29, 60
	v_readlane_b32 s68, v29, 61
	v_readlane_b32 s69, v29, 62
	v_readlane_b32 s70, v29, 63
	v_readlane_b32 s71, v26, 0
	s_mov_b64 s[24:25], s[64:65]
	v_and_b32_e32 v18, 0xff00ff, v18
	v_cvt_f32_ubyte3_e32 v20, v20
	v_readlane_b32 s10, v26, 11
	v_mac_f32_e32 v11, s8, v21
	v_readlane_b32 s54, v26, 27
	v_mac_f32_e32 v12, s52, v21
	v_readlane_b32 s46, v25, 59
	v_mac_f32_e32 v13, s44, v21
	s_mov_b64 s[26:27], s[66:67]
	v_mac_f32_e32 v14, s24, v21
	v_mac_f32_e32 v11, s10, v20
	v_mac_f32_e32 v12, s54, v20
	v_mac_f32_e32 v13, s46, v20
	v_mac_f32_e32 v14, s26, v20
	v_mul_u32_u24_e32 v20, 3, v18
	v_readlane_b32 s45, v25, 58
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s37, v25, 50
	v_readlane_b32 s38, v25, 51
	v_readlane_b32 s39, v25, 52
	v_readlane_b32 s40, v25, 53
	v_readlane_b32 s41, v25, 54
	v_readlane_b32 s42, v25, 55
	v_readlane_b32 s43, v25, 56
	v_readlane_b32 s47, v25, 60
	v_readlane_b32 s48, v25, 61
	v_readlane_b32 s49, v25, 62
	v_readlane_b32 s50, v25, 63
	v_readlane_b32 s51, v24, 0
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v13, s45, v21
	v_mac_f32_e32 v13, s47, v20
	v_readlane_b32 s36, v26, 33
	v_readlane_b32 s53, v26, 26
	s_mov_b64 s[28:29], s[68:69]
	s_mov_b64 s[30:31], s[70:71]
	v_mac_f32_e32 v14, s25, v21
	v_readlane_b32 s44, v26, 41
	v_readlane_b32 s45, v26, 42
	v_readlane_b32 s55, v26, 28
	v_readlane_b32 s57, v29, 50
	v_readlane_b32 s58, v29, 51
	v_readlane_b32 s59, v29, 52
	v_mac_f32_e32 v12, s53, v21
	v_mac_f32_e32 v14, s27, v20
	v_readlane_b32 s46, v26, 43
	v_readlane_b32 s47, v26, 44
	v_readlane_b32 s48, v26, 45
	v_readlane_b32 s49, v26, 46
	v_readlane_b32 s50, v26, 47
	v_readlane_b32 s51, v26, 48
	s_mov_b64 s[24:25], s[44:45]
	v_mac_f32_e32 v12, s55, v20
	s_mov_b64 s[26:27], s[46:47]
	s_mov_b64 s[28:29], s[48:49]
	s_mov_b64 s[30:31], s[50:51]
	v_readlane_b32 s44, v26, 49
	v_readlane_b32 s9, v26, 10
	v_readlane_b32 s60, v29, 53
	v_readlane_b32 s61, v29, 54
	v_readlane_b32 s62, v29, 55
	v_readlane_b32 s63, v29, 56
	v_readlane_b32 s56, v26, 61
	v_readlane_b32 s57, v26, 62
	v_readlane_b32 s58, v26, 63
	v_readlane_b32 s59, v28, 0
	v_readlane_b32 s11, v26, 12
	v_mac_f32_e32 v11, s9, v21
	v_readlane_b32 s37, v26, 34
	v_readlane_b32 s38, v26, 35
	v_readlane_b32 s39, v26, 36
	v_readlane_b32 s40, v26, 37
	v_readlane_b32 s41, v26, 38
	v_readlane_b32 s42, v26, 39
	v_readlane_b32 s43, v26, 40
	v_readlane_b32 s45, v26, 50
	v_readlane_b32 s46, v26, 51
	v_readlane_b32 s47, v26, 52
	v_readlane_b32 s48, v26, 53
	v_readlane_b32 s49, v26, 54
	v_readlane_b32 s50, v26, 55
	v_readlane_b32 s51, v26, 56
	v_readlane_b32 s56, v28, 17
	v_mac_f32_e32 v11, s11, v20
	v_mul_u32_u24_e32 v20, 9, v19
	v_readlane_b32 s36, v28, 1
	v_readlane_b32 s57, v28, 18
	v_readlane_b32 s58, v28, 19
	v_readlane_b32 s59, v28, 20
	v_readlane_b32 s60, v28, 21
	v_readlane_b32 s61, v28, 22
	v_readlane_b32 s62, v28, 23
	v_readlane_b32 s63, v28, 24
	v_readlane_b32 s64, v28, 25
	v_readlane_b32 s65, v28, 26
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s52, v26, 57
	v_readlane_b32 s44, v28, 9
	v_readlane_b32 s66, v28, 27
	v_readlane_b32 s67, v28, 28
	v_readlane_b32 s68, v28, 29
	v_readlane_b32 s69, v28, 30
	v_readlane_b32 s70, v28, 31
	v_readlane_b32 s71, v28, 32
	s_mov_b64 s[56:57], s[64:65]
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v11, s24, v21
	v_readlane_b32 s54, v26, 59
	v_mac_f32_e32 v12, s52, v21
	v_readlane_b32 s46, v28, 11
	v_mac_f32_e32 v13, s44, v21
	s_mov_b64 s[58:59], s[66:67]
	v_mac_f32_e32 v14, s56, v21
	v_mac_f32_e32 v11, s26, v20
	v_mac_f32_e32 v12, s54, v20
	v_mac_f32_e32 v13, s46, v20
	v_mac_f32_e32 v14, s58, v20
	v_mul_u32_u24_e32 v20, 9, v18
	v_readlane_b32 s45, v28, 10
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s37, v28, 2
	v_readlane_b32 s38, v28, 3
	v_readlane_b32 s39, v28, 4
	v_readlane_b32 s40, v28, 5
	v_readlane_b32 s41, v28, 6
	v_readlane_b32 s42, v28, 7
	v_readlane_b32 s43, v28, 8
	v_readlane_b32 s47, v28, 12
	v_readlane_b32 s48, v28, 13
	v_readlane_b32 s49, v28, 14
	v_readlane_b32 s50, v28, 15
	v_readlane_b32 s51, v28, 16
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v13, s45, v21
	v_mac_f32_e32 v13, s47, v20
	v_readlane_b32 s36, v29, 17
	v_readlane_b32 s53, v26, 58
	s_mov_b64 s[60:61], s[68:69]
	s_mov_b64 s[62:63], s[70:71]
	v_mac_f32_e32 v11, s25, v21
	v_readlane_b32 s44, v29, 25
	v_readlane_b32 s45, v29, 26
	v_readlane_b32 s55, v26, 60
	v_mac_f32_e32 v11, s27, v20
	v_mac_f32_e32 v12, s53, v21
	v_mac_f32_e32 v14, s57, v21
	v_readlane_b32 s37, v29, 18
	v_readlane_b32 s38, v29, 19
	v_readlane_b32 s39, v29, 20
	v_readlane_b32 s40, v29, 21
	v_readlane_b32 s41, v29, 22
	v_readlane_b32 s42, v29, 23
	v_readlane_b32 s43, v29, 24
	v_readlane_b32 s46, v29, 27
	v_readlane_b32 s47, v29, 28
	v_readlane_b32 s48, v29, 29
	v_readlane_b32 s49, v29, 30
	v_readlane_b32 s50, v29, 31
	v_readlane_b32 s51, v29, 32
	s_mov_b64 s[24:25], s[44:45]
	v_readlane_b32 s60, v27, 1
	v_mac_f32_e32 v12, s55, v20
	v_mac_f32_e32 v14, s59, v20
	v_mul_u32_u24_e32 v20, 27, v19
	s_mov_b64 s[26:27], s[46:47]
	s_mov_b64 s[28:29], s[48:49]
	s_mov_b64 s[30:31], s[50:51]
	v_readlane_b32 s36, v28, 49
	v_readlane_b32 s61, v27, 2
	v_readlane_b32 s62, v27, 3
	v_readlane_b32 s63, v27, 4
	v_readlane_b32 s64, v27, 5
	v_readlane_b32 s65, v27, 6
	v_readlane_b32 s66, v27, 7
	v_readlane_b32 s67, v27, 8
	v_readlane_b32 s68, v27, 9
	v_readlane_b32 s69, v27, 10
	v_cvt_f32_ubyte1_e32 v21, v20
	s_mov_b64 s[52:53], s[76:77]
	v_readlane_b32 s44, v28, 57
	v_readlane_b32 s70, v27, 11
	v_readlane_b32 s71, v27, 12
	v_readlane_b32 s72, v27, 13
	v_readlane_b32 s73, v27, 14
	v_readlane_b32 s74, v27, 15
	v_readlane_b32 s75, v27, 16
	s_mov_b64 s[60:61], s[68:69]
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v11, s24, v21
	s_mov_b64 s[54:55], s[78:79]
	v_mac_f32_e32 v12, s52, v21
	v_readlane_b32 s46, v28, 59
	v_mac_f32_e32 v13, s44, v21
	s_mov_b64 s[62:63], s[70:71]
	v_mac_f32_e32 v14, s60, v21
	v_mac_f32_e32 v11, s26, v20
	v_mac_f32_e32 v12, s54, v20
	v_mac_f32_e32 v13, s46, v20
	v_mac_f32_e32 v14, s62, v20
	v_mul_u32_u24_e32 v20, 27, v18
	v_readlane_b32 s45, v28, 58
	v_readlane_b32 s50, v28, 63
	v_readlane_b32 s51, v27, 0
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s37, v28, 50
	v_readlane_b32 s38, v28, 51
	v_readlane_b32 s39, v28, 52
	v_readlane_b32 s40, v28, 53
	v_readlane_b32 s41, v28, 54
	v_readlane_b32 s42, v28, 55
	v_readlane_b32 s43, v28, 56
	v_readlane_b32 s47, v28, 60
	v_readlane_b32 s48, v28, 61
	v_readlane_b32 s49, v28, 62
	s_mov_b64 s[64:65], s[72:73]
	s_mov_b64 s[66:67], s[74:75]
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v13, s45, v21
	s_mov_b64 s[74:75], s[50:51]
	v_mac_f32_e32 v13, s47, v20
	s_mov_b64 s[72:73], s[48:49]
	v_readlane_b32 s36, v29, 33
	v_mac_f32_e32 v11, s25, v21
	s_mov_b64 s[70:71], s[30:31]
	v_readlane_b32 s44, v29, 41
	v_readlane_b32 s45, v29, 42
	v_mac_f32_e32 v11, s27, v20
	s_mov_b64 s[68:69], s[28:29]
	v_readlane_b32 s37, v29, 34
	v_readlane_b32 s38, v29, 35
	v_readlane_b32 s39, v29, 36
	v_readlane_b32 s40, v29, 37
	v_readlane_b32 s41, v29, 38
	v_readlane_b32 s42, v29, 39
	v_readlane_b32 s43, v29, 40
	v_readlane_b32 s46, v29, 43
	v_readlane_b32 s47, v29, 44
	v_readlane_b32 s48, v29, 45
	v_readlane_b32 s49, v29, 46
	v_readlane_b32 s50, v29, 47
	v_readlane_b32 s51, v29, 48
	s_mov_b64 s[24:25], s[44:45]
	s_mov_b64 s[26:27], s[46:47]
	s_mov_b64 s[28:29], s[48:49]
	s_mov_b64 s[30:31], s[50:51]
	v_readlane_b32 s36, v27, 17
	s_mov_b64 s[58:59], s[82:83]
	v_readlane_b32 s50, v27, 31
	v_readlane_b32 s51, v27, 32
	s_mov_b64 s[56:57], s[80:81]
	v_mac_f32_e32 v12, s53, v21
	s_mov_b64 s[86:87], s[58:59]
	v_mac_f32_e32 v14, s61, v21
	v_readlane_b32 s37, v27, 18
	v_readlane_b32 s38, v27, 19
	v_readlane_b32 s39, v27, 20
	v_readlane_b32 s40, v27, 21
	v_readlane_b32 s41, v27, 22
	v_readlane_b32 s42, v27, 23
	v_readlane_b32 s43, v27, 24
	v_readlane_b32 s44, v27, 25
	v_readlane_b32 s45, v27, 26
	v_readlane_b32 s46, v27, 27
	v_readlane_b32 s47, v27, 28
	v_readlane_b32 s48, v27, 29
	v_readlane_b32 s49, v27, 30
	s_mov_b64 s[82:83], s[50:51]
	v_mac_f32_e32 v12, s55, v20
	s_mov_b64 s[84:85], s[56:57]
	v_mac_f32_e32 v14, s63, v20
	v_mul_u32_u24_e32 v20, 0x51, v19
	s_mov_b64 s[80:81], s[48:49]
	s_mov_b64 s[78:79], s[46:47]
	s_mov_b64 s[76:77], s[44:45]
	v_readlane_b32 s52, v27, 33
	v_readlane_b32 s36, v27, 49
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s60, v27, 41
	v_readlane_b32 s44, v27, 57
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v11, s24, v21
	v_mac_f32_e32 v12, s76, v21
	v_readlane_b32 s62, v27, 43
	v_mac_f32_e32 v13, s60, v21
	v_readlane_b32 s46, v27, 59
	v_mac_f32_e32 v14, s44, v21
	v_mac_f32_e32 v11, s26, v20
	v_mac_f32_e32 v12, s78, v20
	v_mac_f32_e32 v13, s62, v20
	v_mac_f32_e32 v14, s46, v20
	v_mul_u32_u24_e32 v20, 0x51, v18
	v_cvt_f32_ubyte1_e32 v21, v20
	v_readlane_b32 s61, v27, 42
	v_readlane_b32 s64, v27, 45
	v_readlane_b32 s65, v27, 46
	v_cvt_f32_ubyte3_e32 v20, v20
	v_mac_f32_e32 v11, s25, v21
	v_readlane_b32 s53, v27, 34
	v_readlane_b32 s54, v27, 35
	v_readlane_b32 s55, v27, 36
	v_readlane_b32 s56, v27, 37
	v_readlane_b32 s57, v27, 38
	v_readlane_b32 s58, v27, 39
	v_readlane_b32 s59, v27, 40
	v_readlane_b32 s63, v27, 44
	v_readlane_b32 s66, v27, 47
	v_readlane_b32 s67, v27, 48
	v_readlane_b32 s45, v27, 58
	v_readlane_b32 s48, v27, 61
	v_readlane_b32 s49, v27, 62
	v_mac_f32_e32 v11, s27, v20
	v_mac_f32_e32 v13, s61, v21
	s_mov_b64 s[24:25], s[64:65]
	v_readlane_b32 s37, v27, 50
	v_readlane_b32 s38, v27, 51
	v_readlane_b32 s39, v27, 52
	v_readlane_b32 s40, v27, 53
	v_readlane_b32 s41, v27, 54
	v_readlane_b32 s42, v27, 55
	v_readlane_b32 s43, v27, 56
	v_readlane_b32 s47, v27, 60
	v_readlane_b32 s50, v27, 63
	v_readlane_b32 s51, v25, 0
	v_mac_f32_e32 v13, s63, v20
	s_mov_b64 s[26:27], s[66:67]
	v_mac_f32_e32 v14, s45, v21
	s_mov_b64 s[28:29], s[48:49]
	v_readlane_b32 s52, v25, 33
	v_mac_f32_e32 v12, s77, v21
	v_mac_f32_e32 v14, s47, v20
	s_mov_b64 s[30:31], s[50:51]
	v_mul_u32_u24_e32 v19, 0xf3, v19
	v_readlane_b32 s36, v25, 17
	v_readlane_b32 s56, v25, 37
	v_readlane_b32 s57, v25, 38
	v_readlane_b32 s58, v25, 39
	v_readlane_b32 s59, v25, 40
	v_readlane_b32 s60, v25, 41
	v_readlane_b32 s61, v25, 42
	v_readlane_b32 s62, v25, 43
	v_readlane_b32 s63, v25, 44
	v_mac_f32_e32 v12, s79, v20
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s44, v25, 25
	v_readlane_b32 s64, v25, 45
	v_readlane_b32 s65, v25, 46
	v_readlane_b32 s66, v25, 47
	v_readlane_b32 s67, v25, 48
	s_mov_b64 s[56:57], s[60:61]
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s16, v20
	v_readlane_b32 s46, v25, 27
	v_mac_f32_e32 v12, s44, v20
	s_mov_b64 s[58:59], s[62:63]
	v_mac_f32_e32 v13, s56, v20
	v_mac_f32_e32 v14, s88, v20
	v_mul_u32_u24_e32 v18, 0xf3, v18
	v_mac_f32_e32 v11, s18, v19
	v_mac_f32_e32 v12, s46, v19
	s_mov_b64 s[60:61], s[64:65]
	s_mov_b64 s[62:63], s[66:67]
	v_mac_f32_e32 v13, s58, v19
	v_mac_f32_e32 v14, s90, v19
	v_cvt_f32_ubyte1_e32 v19, v18
	v_readlane_b32 s53, v25, 34
	v_readlane_b32 s54, v25, 35
	v_readlane_b32 s55, v25, 36
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v13, s57, v19
	s_mov_b64 s[78:79], s[62:63]
	v_readlane_b32 s48, v25, 29
	v_readlane_b32 s49, v25, 30
	v_mac_f32_e32 v11, s17, v19
	v_mac_f32_e32 v13, s59, v18
	s_mov_b64 s[76:77], s[60:61]
	v_readlane_b32 s52, v26, 17
	v_readlane_b32 s45, v25, 26
	v_readlane_b32 s50, v25, 31
	v_readlane_b32 s51, v25, 32
	v_mac_f32_e32 v11, s19, v18
	s_mov_b64 s[16:17], s[48:49]
	v_readlane_b32 s53, v26, 18
	v_readlane_b32 s54, v26, 19
	v_readlane_b32 s55, v26, 20
	v_readlane_b32 s56, v26, 21
	v_readlane_b32 s57, v26, 22
	v_readlane_b32 s58, v26, 23
	v_readlane_b32 s59, v26, 24
	v_readlane_b32 s60, v26, 25
	v_readlane_b32 s61, v26, 26
	v_readlane_b32 s62, v26, 27
	v_readlane_b32 s63, v26, 28
	v_readlane_b32 s47, v25, 28
	v_mac_f32_e32 v12, s45, v19
	s_mov_b64 s[18:19], s[50:51]
	v_mac_f32_e32 v14, s89, v19
	v_readlane_b32 s48, v25, 49
	v_mac_f32_e32 v12, s47, v18
	v_mac_f32_e32 v14, s91, v18
	s_waitcnt vmcnt(3)
	v_and_b32_e32 v18, 0xff00ff, v17
	v_readlane_b32 s49, v25, 50
	v_readlane_b32 s50, v25, 51
	v_readlane_b32 s51, v25, 52
	v_readlane_b32 s52, v25, 53
	v_readlane_b32 s53, v25, 54
	v_readlane_b32 s54, v25, 55
	v_readlane_b32 s55, v25, 56
	v_readlane_b32 s56, v25, 57
	v_readlane_b32 s57, v25, 58
	v_readlane_b32 s58, v25, 59
	v_readlane_b32 s59, v25, 60
	v_mul_u32_u24_e32 v19, 3, v18
	v_readlane_b32 s44, v29, 49
	v_readlane_b32 s12, v26, 13
	v_lshrrev_b32_e32 v17, 8, v17
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s64, v26, 29
	v_readlane_b32 s60, v25, 61
	v_readlane_b32 s56, v29, 61
	v_readlane_b32 s14, v26, 15
	v_and_b32_e32 v17, 0xff00ff, v17
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s12, v20
	v_readlane_b32 s66, v26, 31
	v_mac_f32_e32 v12, s64, v20
	v_readlane_b32 s62, v25, 63
	v_mac_f32_e32 v13, s60, v20
	v_readlane_b32 s58, v29, 63
	v_mac_f32_e32 v14, s56, v20
	v_mac_f32_e32 v11, s14, v19
	v_mac_f32_e32 v12, s66, v19
	v_mac_f32_e32 v13, s62, v19
	v_mac_f32_e32 v14, s58, v19
	v_mul_u32_u24_e32 v19, 3, v17
	v_readlane_b32 s13, v26, 14
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s1, v26, 2
	v_readlane_b32 s2, v26, 3
	v_readlane_b32 s3, v26, 4
	v_readlane_b32 s4, v26, 5
	v_readlane_b32 s5, v26, 6
	v_readlane_b32 s6, v26, 7
	v_readlane_b32 s7, v26, 8
	v_readlane_b32 s15, v26, 16
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s13, v20
	v_readlane_b32 s65, v26, 30
	v_mac_f32_e32 v11, s15, v19
	v_readlane_b32 s0, v26, 33
	v_readlane_b32 s67, v26, 32
	v_mac_f32_e32 v12, s65, v20
	v_readlane_b32 s14, v26, 47
	v_readlane_b32 s15, v26, 48
	v_mac_f32_e32 v12, s67, v19
	v_readlane_b32 s1, v26, 34
	v_readlane_b32 s2, v26, 35
	v_readlane_b32 s3, v26, 36
	v_readlane_b32 s4, v26, 37
	v_readlane_b32 s5, v26, 38
	v_readlane_b32 s6, v26, 39
	v_readlane_b32 s7, v26, 40
	v_readlane_b32 s8, v26, 41
	v_readlane_b32 s9, v26, 42
	v_readlane_b32 s10, v26, 43
	v_readlane_b32 s11, v26, 44
	v_readlane_b32 s12, v26, 45
	v_readlane_b32 s13, v26, 46
	s_mov_b64 s[66:67], s[14:15]
	v_readlane_b32 s61, v25, 62
	s_mov_b64 s[64:65], s[12:13]
	v_readlane_b32 s0, v26, 49
	v_readlane_b32 s63, v24, 0
	v_mac_f32_e32 v13, s61, v20
	v_readlane_b32 s14, v26, 63
	v_readlane_b32 s15, v28, 0
	v_mac_f32_e32 v13, s63, v19
	v_readlane_b32 s1, v26, 50
	v_readlane_b32 s2, v26, 51
	v_readlane_b32 s3, v26, 52
	v_readlane_b32 s4, v26, 53
	v_readlane_b32 s5, v26, 54
	v_readlane_b32 s6, v26, 55
	v_readlane_b32 s7, v26, 56
	v_readlane_b32 s8, v26, 57
	v_readlane_b32 s9, v26, 58
	v_readlane_b32 s10, v26, 59
	v_readlane_b32 s11, v26, 60
	v_readlane_b32 s12, v26, 61
	v_readlane_b32 s13, v26, 62
	s_mov_b64 s[62:63], s[14:15]
	v_readlane_b32 s57, v29, 62
	s_mov_b64 s[60:61], s[12:13]
	v_readlane_b32 s0, v28, 1
	v_readlane_b32 s59, v26, 0
	v_mac_f32_e32 v14, s57, v20
	v_readlane_b32 s14, v28, 15
	v_readlane_b32 s15, v28, 16
	v_mac_f32_e32 v14, s59, v19
	v_readlane_b32 s1, v28, 2
	v_readlane_b32 s2, v28, 3
	v_readlane_b32 s3, v28, 4
	v_readlane_b32 s4, v28, 5
	v_readlane_b32 s5, v28, 6
	v_readlane_b32 s6, v28, 7
	v_readlane_b32 s7, v28, 8
	v_readlane_b32 s8, v28, 9
	v_readlane_b32 s9, v28, 10
	v_readlane_b32 s10, v28, 11
	v_readlane_b32 s11, v28, 12
	v_readlane_b32 s12, v28, 13
	v_readlane_b32 s13, v28, 14
	s_mov_b64 s[58:59], s[14:15]
	v_mul_u32_u24_e32 v19, 9, v18
	s_mov_b64 s[56:57], s[12:13]
	v_readlane_b32 s0, v28, 17
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s12, v28, 29
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s64, v20
	v_mac_f32_e32 v12, s60, v20
	v_mac_f32_e32 v13, s56, v20
	v_readlane_b32 s14, v28, 31
	v_mac_f32_e32 v14, s12, v20
	v_mac_f32_e32 v11, s66, v19
	v_mac_f32_e32 v12, s62, v19
	v_mac_f32_e32 v13, s58, v19
	v_mac_f32_e32 v14, s14, v19
	v_mul_u32_u24_e32 v19, 9, v17
	v_readlane_b32 s13, v28, 30
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s1, v28, 18
	v_readlane_b32 s2, v28, 19
	v_readlane_b32 s3, v28, 20
	v_readlane_b32 s4, v28, 21
	v_readlane_b32 s5, v28, 22
	v_readlane_b32 s6, v28, 23
	v_readlane_b32 s7, v28, 24
	v_readlane_b32 s8, v28, 25
	v_readlane_b32 s9, v28, 26
	v_readlane_b32 s10, v28, 27
	v_readlane_b32 s11, v28, 28
	v_readlane_b32 s15, v28, 32
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s65, v20
	v_mac_f32_e32 v12, s61, v20
	v_mac_f32_e32 v13, s57, v20
	v_mac_f32_e32 v14, s13, v20
	v_mac_f32_e32 v11, s67, v19
	v_mac_f32_e32 v12, s63, v19
	v_mac_f32_e32 v13, s59, v19
	v_mac_f32_e32 v14, s15, v19
	v_mul_u32_u24_e32 v19, 27, v18
	v_readlane_b32 s0, v27, 1
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s12, v27, 13
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s68, v20
	v_mac_f32_e32 v12, s84, v20
	v_mac_f32_e32 v13, s72, v20
	v_readlane_b32 s14, v27, 15
	v_mac_f32_e32 v14, s12, v20
	v_mac_f32_e32 v11, s70, v19
	v_mac_f32_e32 v12, s86, v19
	v_mac_f32_e32 v13, s74, v19
	v_mac_f32_e32 v14, s14, v19
	v_mul_u32_u24_e32 v19, 27, v17
	v_readlane_b32 s13, v27, 14
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s1, v27, 2
	v_readlane_b32 s2, v27, 3
	v_readlane_b32 s3, v27, 4
	v_readlane_b32 s4, v27, 5
	v_readlane_b32 s5, v27, 6
	v_readlane_b32 s6, v27, 7
	v_readlane_b32 s7, v27, 8
	v_readlane_b32 s8, v27, 9
	v_readlane_b32 s9, v27, 10
	v_readlane_b32 s10, v27, 11
	v_readlane_b32 s11, v27, 12
	v_readlane_b32 s15, v27, 16
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s69, v20
	v_mac_f32_e32 v12, s85, v20
	v_mac_f32_e32 v13, s73, v20
	v_mac_f32_e32 v14, s13, v20
	v_mac_f32_e32 v11, s71, v19
	v_mac_f32_e32 v12, s87, v19
	v_mac_f32_e32 v13, s75, v19
	v_mac_f32_e32 v14, s15, v19
	v_mul_u32_u24_e32 v19, 0x51, v18
	v_readlane_b32 s0, v29, 33
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s12, v29, 45
	v_cvt_f32_ubyte3_e32 v19, v19
	v_readlane_b32 s14, v29, 47
	v_mac_f32_e32 v11, s12, v20
	v_mac_f32_e32 v12, s80, v20
	v_mac_f32_e32 v13, s24, v20
	v_mac_f32_e32 v14, s28, v20
	v_mac_f32_e32 v11, s14, v19
	v_mac_f32_e32 v12, s82, v19
	v_mac_f32_e32 v13, s26, v19
	v_mac_f32_e32 v14, s30, v19
	v_mul_u32_u24_e32 v19, 0x51, v17
	v_readlane_b32 s13, v29, 46
	v_cvt_f32_ubyte1_e32 v20, v19
	v_readlane_b32 s15, v29, 48
	v_cvt_f32_ubyte3_e32 v19, v19
	v_mac_f32_e32 v11, s13, v20
	v_mac_f32_e32 v11, s15, v19
	v_mac_f32_e32 v12, s81, v20
	v_mac_f32_e32 v13, s25, v20
	v_mac_f32_e32 v14, s29, v20
	v_mul_u32_u24_e32 v18, 0xf3, v18
	s_mov_b64 s[12:13], s[16:17]
	v_mac_f32_e32 v12, s83, v19
	v_mac_f32_e32 v13, s27, v19
	v_mac_f32_e32 v14, s31, v19
	v_cvt_f32_ubyte1_e32 v19, v18
	s_mov_b64 s[14:15], s[18:19]
	s_mov_b64 s[16:17], s[76:77]
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v11, s20, v19
	v_mac_f32_e32 v12, s12, v19
	s_mov_b64 s[18:19], s[78:79]
	v_mac_f32_e32 v13, s16, v19
	v_mac_f32_e32 v14, s92, v19
	v_mul_u32_u24_e32 v17, 0xf3, v17
	v_mac_f32_e32 v11, s22, v18
	v_mac_f32_e32 v12, s14, v18
	v_mac_f32_e32 v13, s18, v18
	v_mac_f32_e32 v14, s94, v18
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s1, v29, 34
	v_readlane_b32 s2, v29, 35
	v_readlane_b32 s3, v29, 36
	v_readlane_b32 s4, v29, 37
	v_readlane_b32 s5, v29, 38
	v_readlane_b32 s6, v29, 39
	v_readlane_b32 s7, v29, 40
	v_readlane_b32 s8, v29, 41
	v_readlane_b32 s9, v29, 42
	v_readlane_b32 s10, v29, 43
	v_readlane_b32 s11, v29, 44
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s21, v18
	v_mac_f32_e32 v12, s13, v18
	v_mac_f32_e32 v13, s17, v18
	v_mac_f32_e32 v14, s93, v18
	v_mac_f32_e32 v11, s23, v17
	v_mac_f32_e32 v12, s15, v17
	v_mac_f32_e32 v13, s19, v17
	v_mac_f32_e32 v14, s95, v17
	s_load_dwordx16 s[80:95], s[34:35], 0x50
	s_load_dwordx16 s[16:31], s[34:35], 0xd0
	s_load_dwordx16 s[64:79], s[34:35], 0x150
	s_load_dwordx16 s[0:15], s[34:35], 0x1d0
	s_waitcnt vmcnt(2)
	v_and_b32_e32 v17, 0xff00ff, v16
	v_mul_u32_u24_e32 v18, 3, v17
	v_lshrrev_b32_e32 v16, 8, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_and_b32_e32 v16, 0xff00ff, v16
	v_cvt_f32_ubyte3_e32 v18, v18
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v11, s80, v19
	v_mac_f32_e32 v12, s16, v19
	v_mac_f32_e32 v13, s64, v19
	v_mac_f32_e32 v14, s0, v19
	v_mac_f32_e32 v11, s82, v18
	v_mac_f32_e32 v12, s18, v18
	v_mac_f32_e32 v13, s66, v18
	v_mac_f32_e32 v14, s2, v18
	v_mul_u32_u24_e32 v18, 3, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v11, s81, v19
	v_mac_f32_e32 v12, s17, v19
	v_mac_f32_e32 v13, s65, v19
	v_mac_f32_e32 v14, s1, v19
	v_mac_f32_e32 v11, s83, v18
	v_mac_f32_e32 v12, s19, v18
	v_mac_f32_e32 v13, s67, v18
	v_mac_f32_e32 v14, s3, v18
	v_mul_u32_u24_e32 v18, 9, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v11, s88, v19
	v_mac_f32_e32 v12, s24, v19
	v_mac_f32_e32 v13, s72, v19
	v_mac_f32_e32 v14, s8, v19
	v_mac_f32_e32 v11, s90, v18
	v_mac_f32_e32 v12, s26, v18
	v_mac_f32_e32 v13, s74, v18
	v_mac_f32_e32 v14, s10, v18
	v_mul_u32_u24_e32 v18, 9, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v12, s25, v19
	v_mac_f32_e32 v12, s27, v18
	v_writelane_b32 v26, s16, 17
	v_mac_f32_e32 v11, s89, v19
	v_readlane_b32 s88, v29, 15
	v_writelane_b32 v26, s17, 18
	v_mac_f32_e32 v14, s9, v19
	v_readlane_b32 s45, v29, 50
	v_readlane_b32 s46, v29, 51
	v_readlane_b32 s47, v29, 52
	v_readlane_b32 s48, v29, 53
	v_readlane_b32 s49, v29, 54
	v_readlane_b32 s50, v29, 55
	v_readlane_b32 s51, v29, 56
	v_readlane_b32 s52, v29, 57
	v_readlane_b32 s53, v29, 58
	v_readlane_b32 s54, v29, 59
	v_readlane_b32 s55, v29, 60
	v_readlane_b32 s89, v29, 16
	v_writelane_b32 v26, s18, 19
	v_mac_f32_e32 v14, s11, v18
	v_writelane_b32 v29, s0, 49
	v_writelane_b32 v26, s19, 20
	v_writelane_b32 v29, s1, 50
	v_writelane_b32 v26, s20, 21
	v_writelane_b32 v29, s2, 51
	v_writelane_b32 v26, s21, 22
	v_writelane_b32 v29, s3, 52
	v_writelane_b32 v26, s22, 23
	v_writelane_b32 v29, s4, 53
	v_writelane_b32 v26, s23, 24
	v_writelane_b32 v29, s5, 54
	v_writelane_b32 v26, s24, 25
	v_writelane_b32 v29, s6, 55
	v_writelane_b32 v26, s25, 26
	v_writelane_b32 v29, s7, 56
	v_writelane_b32 v26, s26, 27
	v_writelane_b32 v29, s8, 57
	v_writelane_b32 v26, s27, 28
	v_writelane_b32 v29, s9, 58
	v_writelane_b32 v26, s28, 29
	v_writelane_b32 v29, s10, 59
	v_writelane_b32 v26, s29, 30
	v_writelane_b32 v29, s11, 60
	v_writelane_b32 v26, s30, 31
	v_writelane_b32 v29, s12, 61
	v_readlane_b32 s37, v25, 18
	v_readlane_b32 s38, v25, 19
	v_readlane_b32 s39, v25, 20
	v_readlane_b32 s40, v25, 21
	v_readlane_b32 s41, v25, 22
	v_readlane_b32 s42, v25, 23
	v_readlane_b32 s43, v25, 24
	v_writelane_b32 v26, s31, 32
	v_writelane_b32 v29, s13, 62
	v_writelane_b32 v29, s14, 63
	v_writelane_b32 v26, s15, 0
	s_load_dwordx16 s[16:31], s[34:35], 0x60
	s_load_dwordx16 s[0:15], s[34:35], 0xe0
	s_load_dwordx16 s[36:51], s[34:35], 0x160
	s_load_dwordx16 s[52:67], s[34:35], 0x1e0
	v_mac_f32_e32 v13, s73, v19
	v_mac_f32_e32 v11, s91, v18
	v_mac_f32_e32 v13, s75, v18
	v_mul_u32_u24_e32 v18, 27, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v11, s16, v19
	v_mac_f32_e32 v12, s0, v19
	v_mac_f32_e32 v13, s36, v19
	v_mac_f32_e32 v14, s52, v19
	v_mac_f32_e32 v11, s18, v18
	v_mac_f32_e32 v12, s2, v18
	v_mac_f32_e32 v13, s38, v18
	v_mac_f32_e32 v14, s54, v18
	v_mul_u32_u24_e32 v18, 27, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v11, s17, v19
	v_mac_f32_e32 v12, s1, v19
	v_mac_f32_e32 v13, s37, v19
	v_mac_f32_e32 v14, s53, v19
	v_mac_f32_e32 v11, s19, v18
	v_mac_f32_e32 v12, s3, v18
	v_mac_f32_e32 v13, s39, v18
	v_mac_f32_e32 v14, s55, v18
	v_mul_u32_u24_e32 v18, 0x51, v17
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v11, s24, v19
	v_mac_f32_e32 v12, s8, v19
	v_mac_f32_e32 v13, s44, v19
	v_mac_f32_e32 v14, s60, v19
	v_mac_f32_e32 v11, s26, v18
	v_mac_f32_e32 v12, s10, v18
	v_mac_f32_e32 v13, s46, v18
	v_mac_f32_e32 v14, s62, v18
	v_mul_u32_u24_e32 v18, 0x51, v16
	v_cvt_f32_ubyte1_e32 v19, v18
	v_cvt_f32_ubyte3_e32 v18, v18
	v_mac_f32_e32 v13, s45, v19
	v_mac_f32_e32 v13, s47, v18
	v_writelane_b32 v26, s36, 49
	v_writelane_b32 v26, s37, 50
	v_writelane_b32 v26, s38, 51
	v_writelane_b32 v26, s39, 52
	v_writelane_b32 v26, s40, 53
	v_writelane_b32 v26, s41, 54
	v_writelane_b32 v26, s42, 55
	v_writelane_b32 v26, s43, 56
	v_writelane_b32 v26, s44, 57
	v_writelane_b32 v26, s45, 58
	v_writelane_b32 v26, s46, 59
	v_writelane_b32 v26, s47, 60
	v_writelane_b32 v26, s48, 61
	v_mac_f32_e32 v11, s25, v19
	v_writelane_b32 v26, s49, 62
	v_mac_f32_e32 v11, s27, v18
	v_writelane_b32 v28, s16, 1
	v_writelane_b32 v26, s50, 63
	v_mac_f32_e32 v14, s61, v19
	v_writelane_b32 v28, s17, 2
	v_mac_f32_e32 v14, s63, v18
	v_writelane_b32 v26, s52, 33
	v_writelane_b32 v28, s18, 3
	v_writelane_b32 v26, s53, 34
	v_writelane_b32 v28, s19, 4
	v_writelane_b32 v26, s54, 35
	v_writelane_b32 v28, s20, 5
	v_writelane_b32 v26, s55, 36
	v_writelane_b32 v28, s21, 6
	v_writelane_b32 v26, s56, 37
	v_writelane_b32 v28, s22, 7
	v_writelane_b32 v26, s57, 38
	v_writelane_b32 v28, s23, 8
	v_writelane_b32 v26, s58, 39
	v_writelane_b32 v28, s24, 9
	v_writelane_b32 v26, s59, 40
	v_writelane_b32 v28, s25, 10
	v_writelane_b32 v26, s60, 41
	v_writelane_b32 v28, s26, 11
	v_writelane_b32 v26, s61, 42
	v_writelane_b32 v28, s27, 12
	v_writelane_b32 v26, s62, 43
	v_writelane_b32 v28, s28, 13
	v_writelane_b32 v26, s63, 44
	v_writelane_b32 v28, s29, 14
	v_writelane_b32 v26, s64, 45
	v_writelane_b32 v28, s30, 15
	v_mac_f32_e32 v12, s9, v19
	s_mov_b64 s[74:75], s[6:7]
	s_mov_b64 s[82:83], s[14:15]
	v_writelane_b32 v26, s65, 46
	v_writelane_b32 v28, s31, 16
	v_mac_f32_e32 v12, s11, v18
	s_mov_b64 s[72:73], s[4:5]
	s_mov_b64 s[80:81], s[12:13]
	v_writelane_b32 v26, s66, 47
	s_load_dwordx16 s[0:15], s[34:35], 0xf0
	v_writelane_b32 v28, s51, 0
	v_writelane_b32 v26, s67, 48
	s_load_dwordx16 s[52:67], s[34:35], 0x70
	s_load_dwordx16 s[36:51], s[34:35], 0x1f0
	v_mul_u32_u24_e32 v17, 0xf3, v17
	v_cvt_f32_ubyte1_e32 v18, v17
	v_cvt_f32_ubyte3_e32 v17, v17
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v12, s0, v18
	v_writelane_b32 v29, s52, 33
	v_mac_f32_e32 v12, s2, v17
	v_mac_f32_e32 v14, s36, v18
	v_writelane_b32 v27, s0, 1
	v_writelane_b32 v29, s53, 34
	v_mac_f32_e32 v14, s38, v17
	v_writelane_b32 v27, s1, 2
	v_writelane_b32 v28, s36, 17
	v_writelane_b32 v29, s54, 35
	v_writelane_b32 v27, s2, 3
	v_writelane_b32 v28, s37, 18
	v_writelane_b32 v29, s55, 36
	v_writelane_b32 v27, s3, 4
	v_writelane_b32 v28, s38, 19
	v_writelane_b32 v29, s56, 37
	v_writelane_b32 v27, s4, 5
	v_writelane_b32 v28, s39, 20
	v_writelane_b32 v29, s57, 38
	v_writelane_b32 v27, s5, 6
	v_writelane_b32 v28, s40, 21
	v_writelane_b32 v29, s58, 39
	v_writelane_b32 v27, s6, 7
	v_writelane_b32 v28, s41, 22
	v_writelane_b32 v29, s59, 40
	s_load_dwordx16 s[16:31], s[34:35], 0x170
	v_writelane_b32 v27, s7, 8
	v_writelane_b32 v28, s42, 23
	v_writelane_b32 v29, s60, 41
	v_writelane_b32 v27, s8, 9
	v_writelane_b32 v28, s43, 24
	v_writelane_b32 v29, s61, 42
	v_writelane_b32 v27, s9, 10
	v_writelane_b32 v28, s44, 25
	v_writelane_b32 v29, s62, 43
	v_writelane_b32 v27, s10, 11
	v_writelane_b32 v28, s45, 26
	v_writelane_b32 v29, s63, 44
	v_writelane_b32 v27, s11, 12
	v_writelane_b32 v28, s46, 27
	v_writelane_b32 v29, s64, 45
	v_mac_f32_e32 v11, s52, v18
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v13, s16, v18
	v_mul_u32_u24_e32 v16, 0xf3, v16
	v_writelane_b32 v27, s12, 13
	v_writelane_b32 v28, s47, 28
	v_writelane_b32 v29, s65, 46
	v_mac_f32_e32 v11, s54, v17
	v_mac_f32_e32 v13, s18, v17
	v_cvt_f32_ubyte1_e32 v17, v16
	v_writelane_b32 v27, s13, 14
	v_writelane_b32 v28, s48, 29
	v_writelane_b32 v29, s66, 47
	v_cvt_f32_ubyte3_e32 v16, v16
	v_writelane_b32 v27, s14, 15
	v_mac_f32_e32 v12, s1, v17
	v_writelane_b32 v28, s49, 30
	v_writelane_b32 v29, s67, 48
	v_mac_f32_e32 v11, s53, v17
	v_writelane_b32 v27, s15, 16
	v_mac_f32_e32 v12, s3, v16
	v_mac_f32_e32 v13, s17, v17
	v_writelane_b32 v28, s50, 31
	v_mac_f32_e32 v14, s37, v17
	v_readlane_b32 s0, v26, 17
	v_mac_f32_e32 v11, s55, v16
	v_mac_f32_e32 v13, s19, v16
	v_writelane_b32 v28, s51, 32
	v_mac_f32_e32 v14, s39, v16
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v16, 0xff00ff, v15
	v_readlane_b32 s6, v26, 23
	v_readlane_b32 s7, v26, 24
	v_readlane_b32 s8, v26, 25
	v_readlane_b32 s9, v26, 26
	v_readlane_b32 s10, v26, 27
	v_readlane_b32 s11, v26, 28
	v_readlane_b32 s36, v29, 49
	v_mul_u32_u24_e32 v17, 3, v16
	v_readlane_b32 s4, v26, 21
	v_readlane_b32 s5, v26, 22
	s_mov_b64 s[10:11], s[6:7]
	v_readlane_b32 s40, v29, 53
	v_readlane_b32 s41, v29, 54
	v_lshrrev_b32_e32 v15, 8, v15
	v_cvt_f32_ubyte1_e32 v18, v17
	s_mov_b64 s[8:9], s[4:5]
	v_readlane_b32 s42, v29, 55
	v_readlane_b32 s43, v29, 56
	s_mov_b64 s[4:5], s[40:41]
	v_and_b32_e32 v15, 0xff00ff, v15
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s84, v18
	v_mac_f32_e32 v12, s8, v18
	v_mac_f32_e32 v13, s68, v18
	s_mov_b64 s[6:7], s[42:43]
	v_mac_f32_e32 v14, s4, v18
	v_mac_f32_e32 v11, s86, v17
	v_mac_f32_e32 v12, s10, v17
	v_mac_f32_e32 v13, s70, v17
	v_mac_f32_e32 v14, s6, v17
	v_mul_u32_u24_e32 v17, 3, v15
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s14, v26, 31
	v_readlane_b32 s15, v26, 32
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s85, v18
	v_mac_f32_e32 v12, s9, v18
	v_mac_f32_e32 v13, s69, v18
	v_mac_f32_e32 v14, s5, v18
	v_readlane_b32 s12, v26, 29
	v_readlane_b32 s13, v26, 30
	s_mov_b64 s[18:19], s[14:15]
	v_readlane_b32 s48, v29, 61
	v_readlane_b32 s49, v29, 62
	v_mac_f32_e32 v11, s87, v17
	v_mac_f32_e32 v12, s11, v17
	v_mac_f32_e32 v13, s71, v17
	v_mac_f32_e32 v14, s7, v17
	v_mul_u32_u24_e32 v17, 9, v16
	s_mov_b64 s[16:17], s[12:13]
	v_readlane_b32 s50, v29, 63
	v_readlane_b32 s51, v26, 0
	s_mov_b64 s[12:13], s[48:49]
	v_cvt_f32_ubyte1_e32 v18, v17
	s_mov_b64 s[14:15], s[50:51]
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s92, v18
	v_mac_f32_e32 v12, s16, v18
	v_mac_f32_e32 v13, s76, v18
	v_mac_f32_e32 v14, s12, v18
	v_mac_f32_e32 v11, s94, v17
	v_mac_f32_e32 v12, s18, v17
	v_mac_f32_e32 v13, s78, v17
	v_mac_f32_e32 v14, s14, v17
	v_mul_u32_u24_e32 v17, 9, v15
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s1, v26, 18
	v_readlane_b32 s2, v26, 19
	v_readlane_b32 s3, v26, 20
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v14, s13, v18
	v_mac_f32_e32 v14, s15, v17
	v_readlane_b32 s0, v28, 1
	s_mov_b64 s[62:63], s[30:31]
	v_readlane_b32 s6, v28, 7
	v_readlane_b32 s7, v28, 8
	v_readlane_b32 s14, v28, 15
	v_readlane_b32 s15, v28, 16
	s_mov_b64 s[60:61], s[28:29]
	s_mov_b64 s[58:59], s[26:27]
	s_mov_b64 s[56:57], s[24:25]
	s_mov_b64 s[54:55], s[22:23]
	s_mov_b64 s[52:53], s[20:21]
	v_readlane_b32 s1, v28, 2
	v_readlane_b32 s2, v28, 3
	v_readlane_b32 s3, v28, 4
	v_readlane_b32 s4, v28, 5
	v_readlane_b32 s5, v28, 6
	v_readlane_b32 s8, v28, 9
	v_readlane_b32 s9, v28, 10
	v_readlane_b32 s10, v28, 11
	v_readlane_b32 s11, v28, 12
	v_readlane_b32 s12, v28, 13
	v_readlane_b32 s13, v28, 14
	s_mov_b64 s[22:23], s[6:7]
	s_mov_b64 s[30:31], s[14:15]
	s_mov_b64 s[20:21], s[4:5]
	s_mov_b64 s[28:29], s[12:13]
	v_readlane_b32 s0, v26, 49
	v_mac_f32_e32 v12, s17, v18
	v_readlane_b32 s6, v26, 55
	v_readlane_b32 s7, v26, 56
	v_readlane_b32 s14, v26, 63
	v_readlane_b32 s15, v28, 0
	v_mac_f32_e32 v11, s93, v18
	v_mac_f32_e32 v12, s19, v17
	v_mac_f32_e32 v13, s77, v18
	v_readlane_b32 s1, v26, 50
	v_readlane_b32 s2, v26, 51
	v_readlane_b32 s3, v26, 52
	v_readlane_b32 s4, v26, 53
	v_readlane_b32 s5, v26, 54
	v_readlane_b32 s8, v26, 57
	v_readlane_b32 s9, v26, 58
	v_readlane_b32 s10, v26, 59
	v_readlane_b32 s11, v26, 60
	v_readlane_b32 s12, v26, 61
	v_readlane_b32 s13, v26, 62
	s_mov_b64 s[18:19], s[6:7]
	s_mov_b64 s[26:27], s[14:15]
	v_mac_f32_e32 v11, s95, v17
	v_mac_f32_e32 v13, s79, v17
	v_mul_u32_u24_e32 v17, 27, v16
	s_mov_b64 s[16:17], s[4:5]
	s_mov_b64 s[24:25], s[12:13]
	v_readlane_b32 s0, v26, 33
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s4, v26, 37
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s20, v18
	v_mac_f32_e32 v12, s72, v18
	v_mac_f32_e32 v13, s16, v18
	v_readlane_b32 s6, v26, 39
	v_mac_f32_e32 v14, s4, v18
	v_mac_f32_e32 v11, s22, v17
	v_mac_f32_e32 v12, s74, v17
	v_mac_f32_e32 v13, s18, v17
	v_mac_f32_e32 v14, s6, v17
	v_mul_u32_u24_e32 v17, 27, v15
	v_readlane_b32 s5, v26, 38
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s7, v26, 40
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s21, v18
	v_mac_f32_e32 v12, s73, v18
	v_mac_f32_e32 v13, s17, v18
	v_mac_f32_e32 v14, s5, v18
	v_mac_f32_e32 v11, s23, v17
	v_mac_f32_e32 v12, s75, v17
	v_mac_f32_e32 v13, s19, v17
	v_mac_f32_e32 v14, s7, v17
	v_mul_u32_u24_e32 v17, 0x51, v16
	v_readlane_b32 s12, v26, 45
	s_mov_b64 s[20:21], s[28:29]
	s_mov_b64 s[16:17], s[24:25]
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s14, v26, 47
	s_mov_b64 s[22:23], s[30:31]
	s_mov_b64 s[18:19], s[26:27]
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s20, v18
	v_mac_f32_e32 v12, s80, v18
	v_mac_f32_e32 v13, s16, v18
	v_mac_f32_e32 v14, s12, v18
	v_mac_f32_e32 v11, s22, v17
	v_mac_f32_e32 v12, s82, v17
	v_mac_f32_e32 v13, s18, v17
	v_mac_f32_e32 v14, s14, v17
	v_mul_u32_u24_e32 v17, 0x51, v15
	v_readlane_b32 s13, v26, 46
	v_cvt_f32_ubyte1_e32 v18, v17
	v_readlane_b32 s37, v29, 50
	v_readlane_b32 s38, v29, 51
	v_readlane_b32 s39, v29, 52
	v_readlane_b32 s44, v29, 57
	v_readlane_b32 s45, v29, 58
	v_readlane_b32 s46, v29, 59
	v_readlane_b32 s47, v29, 60
	v_readlane_b32 s8, v26, 41
	v_readlane_b32 s9, v26, 42
	v_readlane_b32 s10, v26, 43
	v_readlane_b32 s11, v26, 44
	v_readlane_b32 s15, v26, 48
	v_cvt_f32_ubyte3_e32 v17, v17
	v_mac_f32_e32 v11, s21, v18
	v_mac_f32_e32 v13, s17, v18
	v_mac_f32_e32 v14, s13, v18
	v_readlane_b32 s64, v28, 17
	v_mac_f32_e32 v11, s23, v17
	v_mac_f32_e32 v12, s81, v18
	v_mac_f32_e32 v13, s19, v17
	v_mac_f32_e32 v14, s15, v17
	v_mul_u32_u24_e32 v16, 0xf3, v16
	v_readlane_b32 s8, v29, 33
	v_readlane_b32 s36, v27, 1
	v_readlane_b32 s65, v28, 18
	v_readlane_b32 s66, v28, 19
	v_readlane_b32 s67, v28, 20
	v_readlane_b32 s68, v28, 21
	v_readlane_b32 s69, v28, 22
	v_readlane_b32 s70, v28, 23
	v_readlane_b32 s71, v28, 24
	v_readlane_b32 s72, v28, 25
	v_readlane_b32 s73, v28, 26
	v_readlane_b32 s74, v28, 27
	v_readlane_b32 s75, v28, 28
	v_mac_f32_e32 v12, s83, v17
	v_cvt_f32_ubyte1_e32 v17, v16
	v_readlane_b32 s12, v29, 37
	v_readlane_b32 s40, v27, 5
	v_readlane_b32 s76, v28, 29
	v_readlane_b32 s77, v28, 30
	v_readlane_b32 s78, v28, 31
	v_readlane_b32 s79, v28, 32
	s_mov_b64 s[64:65], s[68:69]
	v_cvt_f32_ubyte3_e32 v16, v16
	v_readlane_b32 s14, v29, 39
	v_mac_f32_e32 v11, s12, v17
	v_readlane_b32 s42, v27, 7
	v_mac_f32_e32 v12, s40, v17
	v_mac_f32_e32 v13, s52, v17
	s_mov_b64 s[66:67], s[70:71]
	v_mac_f32_e32 v14, s64, v17
	v_mul_u32_u24_e32 v15, 0xf3, v15
	v_readlane_b32 s13, v29, 38
	v_mac_f32_e32 v11, s14, v16
	v_readlane_b32 s41, v27, 6
	v_mac_f32_e32 v12, s42, v16
	v_mac_f32_e32 v13, s54, v16
	v_mac_f32_e32 v14, s66, v16
	v_cvt_f32_ubyte1_e32 v16, v15
	v_readlane_b32 s15, v29, 40
	v_readlane_b32 s16, v29, 41
	v_readlane_b32 s17, v29, 42
	v_readlane_b32 s18, v29, 43
	v_readlane_b32 s19, v29, 44
	v_readlane_b32 s43, v27, 8
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v11, s13, v16
	v_mac_f32_e32 v12, s41, v16
	v_mac_f32_e32 v13, s53, v16
	v_mac_f32_e32 v14, s65, v16
	s_waitcnt vmcnt(0)
	v_lshlrev_b32_e32 v16, 8, v10
	v_readlane_b32 s20, v29, 45
	v_readlane_b32 s21, v29, 46
	v_readlane_b32 s22, v29, 47
	v_readlane_b32 s23, v29, 48
	v_readlane_b32 s44, v27, 9
	v_readlane_b32 s45, v27, 10
	v_mac_f32_e32 v11, s15, v15
	s_mov_b64 s[12:13], s[16:17]
	v_mac_f32_e32 v12, s43, v15
	v_mac_f32_e32 v13, s55, v15
	v_mac_f32_e32 v14, s67, v15
	v_and_b32_e32 v15, 0xff, v10
	v_and_b32_e32 v16, 0xff0000, v16
	v_readlane_b32 s46, v27, 11
	v_readlane_b32 s47, v27, 12
	v_readlane_b32 s48, v27, 13
	v_readlane_b32 s49, v27, 14
	v_readlane_b32 s50, v27, 15
	v_readlane_b32 s51, v27, 16
	s_mov_b64 s[14:15], s[18:19]
	s_mov_b64 s[16:17], s[20:21]
	s_mov_b64 s[18:19], s[22:23]
	s_mov_b64 s[20:21], s[44:45]
	v_or_b32_e32 v15, v16, v15
	s_mov_b64 s[68:69], s[72:73]
	s_mov_b64 s[22:23], s[46:47]
	s_mov_b64 s[24:25], s[48:49]
	s_mov_b64 s[26:27], s[50:51]
	s_mov_b64 s[44:45], s[56:57]
	v_mul_u32_u24_e32 v16, 3, v15
	s_mov_b64 s[70:71], s[74:75]
	s_mov_b64 s[72:73], s[76:77]
	s_mov_b64 s[74:75], s[78:79]
	s_mov_b64 s[46:47], s[58:59]
	s_mov_b64 s[48:49], s[60:61]
	s_mov_b64 s[50:51], s[62:63]
	s_mov_b64 s[52:53], s[68:69]
	v_cvt_f32_ubyte1_e32 v17, v16
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v11, s12, v17
	v_mac_f32_e32 v12, s20, v17
	v_mac_f32_e32 v13, s44, v17
	v_mac_f32_e32 v14, s52, v17
	v_readlane_b32 s1, v26, 34
	v_readlane_b32 s2, v26, 35
	v_readlane_b32 s3, v26, 36
	v_mac_f32_e32 v11, s13, v16
	v_mac_f32_e32 v12, s21, v16
	v_mac_f32_e32 v13, s45, v16
	v_mac_f32_e32 v14, s53, v16
	v_mul_u32_u24_e32 v16, 9, v15
	s_mov_b32 vcc_hi, s89
	s_mov_b64 s[54:55], s[70:71]
	v_cvt_f32_ubyte1_e32 v17, v16
	s_lshl_b64 s[0:1], vcc, 2
	v_readlane_b32 s2, v29, 5
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v11, s14, v17
	v_mac_f32_e32 v12, s22, v17
	v_mac_f32_e32 v13, s46, v17
	v_mac_f32_e32 v14, s54, v17
	v_readlane_b32 s3, v29, 6
	s_add_u32 s0, s2, s0
	v_mac_f32_e32 v11, s15, v16
	v_mac_f32_e32 v12, s23, v16
	v_mac_f32_e32 v13, s47, v16
	v_mac_f32_e32 v14, s55, v16
	v_mul_u32_u24_e32 v16, 27, v15
	s_addc_u32 s1, s3, s1
	s_mov_b64 s[56:57], s[72:73]
	v_cvt_f32_ubyte1_e32 v17, v16
	s_load_dwordx4 s[0:3], s[0:1], 0x0
	v_cvt_f32_ubyte3_e32 v16, v16
	v_mac_f32_e32 v11, s16, v17
	v_mac_f32_e32 v12, s24, v17
	v_mac_f32_e32 v13, s48, v17
	v_mac_f32_e32 v14, s56, v17
	v_mul_u32_u24_e32 v15, 0x51, v15
	v_lshrrev_b32_e32 v10, 16, v10
	v_mac_f32_e32 v11, s17, v16
	v_mac_f32_e32 v12, s25, v16
	v_mac_f32_e32 v13, s49, v16
	v_mac_f32_e32 v14, s57, v16
	v_cvt_f32_ubyte1_e32 v16, v15
	v_cvt_f32_f16_e32 v10, v10
	v_cvt_f32_ubyte3_e32 v15, v15
	v_mac_f32_e32 v11, s18, v16
	v_mac_f32_e32 v11, s19, v15
	v_mac_f32_e32 v12, s26, v16
	s_mov_b64 s[58:59], s[74:75]
	v_mac_f32_e32 v12, s27, v15
	v_mac_f32_e32 v13, s50, v16
	s_waitcnt lgkmcnt(0)
	v_subrev_f32_e32 v11, s0, v11
	v_mac_f32_e32 v13, s51, v15
	v_mac_f32_e32 v14, s58, v16
	v_mac_f32_e32 v5, v11, v10
	v_subrev_f32_e32 v11, s1, v12
	v_mac_f32_e32 v14, s59, v15
	v_mac_f32_e32 v9, v11, v10
	v_subrev_f32_e32 v11, s2, v13
	v_mac_f32_e32 v8, v11, v10
	v_subrev_f32_e32 v11, s3, v14
	s_add_i32 s33, s33, 4
	s_addk_i32 s88, 0x800
	s_add_i32 vcc_lo, vcc_lo, 16
	v_readlane_b32 s0, v29, 0
	v_mac_f32_e32 v7, v11, v10
	s_cmp_ge_u32 s33, s0
	v_readlane_b32 s9, v29, 34
	v_readlane_b32 s10, v29, 35
	v_readlane_b32 s11, v29, 36
	v_readlane_b32 s37, v27, 2
	v_readlane_b32 s38, v27, 3
	v_readlane_b32 s39, v27, 4
	s_cbranch_scc0 .LBB6_2
; %bb.3:
	v_readlane_b32 s4, v29, 3
	v_readlane_b32 s6, v29, 2
	v_readlane_b32 s2, v29, 1
	v_readlane_b32 s5, v29, 4
.LBB6_4:
	s_load_dwordx2 s[0:1], s[4:5], 0x6
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s2, 64
	ds_write2st64_b32 v0, v5, v9 offset1:4
	ds_write2st64_b32 v0, v8, v7 offset0:8 offset1:12
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB6_6
; %bb.5:
	ds_read2st64_b32 v[1:2], v3 offset1:1
	ds_read2st64_b32 v[5:6], v3 offset0:2 offset1:3
	s_lshl_b32 s2, s6, 6
	ds_read2st64_b32 v[7:8], v3 offset0:4 offset1:5
	ds_read2st64_b32 v[9:10], v3 offset0:6 offset1:7
	v_or_b32_e32 v4, s2, v4
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v1, v2, v1
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v1, v1, v5
	v_mov_b32_e32 v5, 0
	v_add_f32_e32 v6, v1, v6
	v_lshl_b64 v[1:2], v[4:5], 2
	s_mov_b32 s2, 0
	s_mov_b32 s3, 0x100f000
	buffer_store_dword v6, v[1:2], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v1, v8, v7
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v1, v1, v9
	s_movk_i32 s4, 0x1000
	v_add_f32_e32 v10, v1, v10
	v_add_i32_e32 v1, vcc, s4, v4
	v_mov_b32_e32 v2, v5
	v_lshl_b64 v[1:2], v[1:2], 2
	ds_read2st64_b32 v[6:7], v3 offset0:8 offset1:9
	ds_read2st64_b32 v[8:9], v3 offset0:10 offset1:11
	buffer_store_dword v10, v[1:2], s[0:3], 0 addr64
	ds_read2st64_b32 v[1:2], v3 offset0:12 offset1:13
	ds_read_b32 v3, v3 offset:3584
	v_or_b32_e32 v0, 0xf00, v0
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v6, v7, v6
	s_movk_i32 s4, 0x2000
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v1, v2, v1
	ds_read_b32 v2, v0
	v_add_f32_e32 v8, v6, v8
	v_add_i32_e32 v6, vcc, s4, v4
	v_mov_b32_e32 v7, v5
	v_add_i32_e32 v4, vcc, 0x3000, v4
	v_lshl_b64 v[6:7], v[6:7], 2
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v3, v1, v3
	v_lshl_b64 v[0:1], v[4:5], 2
	v_add_f32_e32 v8, v8, v9
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v2, v3, v2
	buffer_store_dword v8, v[6:7], s[0:3], 0 addr64
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
.LBB6_6:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ta2_mv4
		.amdhsa_group_segment_fixed_size 4096
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 36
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
		.amdhsa_next_free_vgpr 30
		.amdhsa_next_free_sgpr 96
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
.Lfunc_end6:
	.size	ta2_mv4, .Lfunc_end6-ta2_mv4
                                        ; -- End function
	.set ta2_mv4.num_vgpr, 30
	.set ta2_mv4.num_agpr, 0
	.set ta2_mv4.numbered_sgpr, 96
	.set ta2_mv4.private_seg_size, 0
	.set ta2_mv4.uses_vcc, 1
	.set ta2_mv4.uses_flat_scratch, 0
	.set ta2_mv4.has_dyn_sized_stack, 0
	.set ta2_mv4.has_recursion, 0
	.set ta2_mv4.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 10196
; TotalNumSgprs: 98
; NumVgprs: 30
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 4096 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 7
; NumSGPRsForWavesPerEU: 98
; NumVGPRsForWavesPerEU: 30
; Occupancy: 5
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ta2_mv4 ; -- Begin function __clang_ocl_kern_imp_ta2_mv4
	.globl	__clang_ocl_kern_imp_ta2_mv4
	.p2align	2
	.type	__clang_ocl_kern_imp_ta2_mv4,@function
__clang_ocl_kern_imp_ta2_mv4:           ; @__clang_ocl_kern_imp_ta2_mv4
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v9, 0x3ff, v31
	v_readfirstlane_b32 s13, v9
	s_lshr_b32 s22, s13, 6
	v_and_b32_e32 v11, 63, v9
	v_cmp_lt_u32_e32 vcc, s22, v8
	v_mov_b32_e32 v13, 0
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v15, 0
	v_mov_b32_e32 v12, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB7_4
; %bb.1:
	v_mov_b32_e32 v16, 0x700
	v_mad_u64_u32 v[9:10], s[4:5], s12, v16, 0
	s_mov_b32 s21, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v10, v10, v8
	v_mad_u64_u32 v[0:1], s[4:5], v9, v8, v[0:1]
	v_lshlrev_b32_e32 v9, 2, v11
	s_lshl_b32 s4, s22, 9
	v_add_i32_e32 v1, vcc, v10, v1
	v_add_i32_e32 v0, vcc, v0, v9
	s_mov_b32 s6, s21
	s_mov_b32 s20, s21
	v_mov_b32_e32 v12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s18, s22, 2
	s_mov_b64 s[16:17], 0
	s_mov_b64 s[8:9], s[20:21]
	s_mov_b64 s[10:11], s[6:7]
	s_mov_b32 s20, s4
	v_mov_b32_e32 v15, 0
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v13, 0
.LBB7_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[9:10], s[4:5], s22, v16, v[0:1]
	s_lshl_b64 s[4:5], s[20:21], 2
	buffer_load_dwordx4 v[18:21], v[2:3], s[4:7], 0 addr64
	buffer_load_dword v17, v[9:10], s[8:11], 0 addr64
	s_mov_b32 s19, s21
	s_add_i32 s22, s22, 4
	s_addk_i32 s20, 0x800
	v_cmp_ge_u32_e32 vcc, s22, v8
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v17
	v_lshrrev_b32_e32 v17, 8, v17
	v_and_b32_e32 v26, 0xff00ff, v17
	v_mul_u32_u24_e32 v17, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v17
	v_cvt_f32_ubyte3_e32 v28, v17
	v_mul_u32_u24_e32 v17, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v17
	v_cvt_f32_ubyte3_e32 v30, v17
	v_mul_f32_e32 v17, v20, v28
	v_mac_f32_e32 v17, v18, v27
	v_mac_f32_e32 v17, v19, v29
	v_mac_f32_e32 v17, v21, v30
	buffer_load_dwordx4 v[19:22], v[2:3], s[4:7], 0 addr64 offset:512
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v18, v21, v28
	v_mac_f32_e32 v18, v19, v27
	v_mac_f32_e32 v18, v20, v29
	v_mac_f32_e32 v18, v22, v30
	buffer_load_dwordx4 v[20:23], v[2:3], s[4:7], 0 addr64 offset:1024
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v19, v22, v28
	v_mac_f32_e32 v19, v20, v27
	v_mac_f32_e32 v19, v21, v29
	v_mac_f32_e32 v19, v23, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1536
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v20, v23, v28
	v_mac_f32_e32 v20, v21, v27
	v_mul_u32_u24_e32 v21, 9, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 9, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:64
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:576
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1088
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1600
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 27, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 27, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:128
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:640
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1152
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1664
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0x51, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 0x51, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:192
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:704
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1216
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1728
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0xf3, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v27, v21
	v_mul_u32_u24_e32 v21, 0xf3, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v26, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:256
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v22, v26
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:768
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v22, v26
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1280
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v22, v26
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1792
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	buffer_load_dword v21, v[9:10], s[8:11], 0 addr64 offset:256
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v22, v26
	v_mac_f32_e32 v20, v24, v28
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v26, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:16
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:528
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1040
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1552
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 9, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 9, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:80
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:592
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1104
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1616
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 27, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 27, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:144
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:656
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1168
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1680
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0x51, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 0x51, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:208
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:720
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1232
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1744
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0xf3, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v27, v21
	v_mul_u32_u24_e32 v21, 0xf3, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v26, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:272
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v22, v26
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:784
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v22, v26
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1296
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v22, v26
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1808
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	buffer_load_dword v21, v[9:10], s[8:11], 0 addr64 offset:512
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v22, v26
	v_mac_f32_e32 v20, v24, v28
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v26, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:32
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:544
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1056
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1568
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 9, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 9, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:96
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:608
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1120
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1632
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 27, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 27, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:160
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:672
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1184
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1696
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0x51, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 0x51, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:224
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:736
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1248
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1760
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0xf3, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v27, v21
	v_mul_u32_u24_e32 v21, 0xf3, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v26, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:288
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v22, v26
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:800
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v22, v26
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1312
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v22, v26
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1824
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	buffer_load_dword v21, v[9:10], s[8:11], 0 addr64 offset:768
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v22, v26
	v_mac_f32_e32 v20, v24, v28
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v26, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:48
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:560
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1072
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1584
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 9, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 9, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:112
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:624
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1136
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1648
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 27, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 27, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:176
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:688
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1200
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1712
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0x51, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 0x51, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:240
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:752
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1264
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1776
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0xf3, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v27, v21
	v_mul_u32_u24_e32 v21, 0xf3, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v26, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:304
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v22, v26
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:816
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v22, v26
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1328
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v22, v26
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1840
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	buffer_load_dword v21, v[9:10], s[8:11], 0 addr64 offset:1024
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v22, v26
	v_mac_f32_e32 v20, v24, v28
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v25, 0xff00ff, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v26, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:320
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:832
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1344
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1856
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 9, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 9, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:352
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:864
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1376
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1888
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 27, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 27, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:384
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:896
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1408
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1920
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0x51, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	v_mul_u32_u24_e32 v21, 0x51, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v29, v21
	v_cvt_f32_ubyte3_e32 v30, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:416
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v27
	v_mac_f32_e32 v17, v23, v28
	v_mac_f32_e32 v17, v22, v29
	v_mac_f32_e32 v17, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:928
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v27
	v_mac_f32_e32 v18, v23, v28
	v_mac_f32_e32 v18, v22, v29
	v_mac_f32_e32 v18, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1440
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v27
	v_mac_f32_e32 v19, v23, v28
	v_mac_f32_e32 v19, v22, v29
	v_mac_f32_e32 v19, v24, v30
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1952
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v27
	v_mac_f32_e32 v20, v23, v28
	v_mul_u32_u24_e32 v21, 0xf3, v25
	v_mac_f32_e32 v20, v22, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v27, v21
	v_mul_u32_u24_e32 v21, 0xf3, v26
	v_mac_f32_e32 v20, v24, v30
	v_cvt_f32_ubyte1_e32 v26, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:448
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v22, v26
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:960
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v22, v26
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1472
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v22, v26
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1984
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	buffer_load_dword v21, v[9:10], s[8:11], 0 addr64 offset:1280
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v22, v26
	v_mac_f32_e32 v20, v24, v28
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v29, 0xff00ff, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v30, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v29
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v26, v21
	v_mul_u32_u24_e32 v21, 3, v30
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:336
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v26
	v_mac_f32_e32 v17, v22, v27
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:848
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v26
	v_mac_f32_e32 v18, v22, v27
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1360
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v26
	v_mac_f32_e32 v19, v22, v27
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1872
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	v_mac_f32_e32 v20, v23, v26
	v_mul_u32_u24_e32 v21, 9, v29
	v_mac_f32_e32 v20, v22, v27
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v26, v21
	v_mul_u32_u24_e32 v21, 9, v30
	v_mac_f32_e32 v20, v24, v28
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:368
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v26
	v_mac_f32_e32 v17, v22, v27
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:880
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v26
	v_mac_f32_e32 v18, v22, v27
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1392
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v26
	v_mac_f32_e32 v19, v22, v27
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1904
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	v_mac_f32_e32 v20, v23, v26
	v_mul_u32_u24_e32 v21, 27, v29
	v_mac_f32_e32 v20, v22, v27
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v26, v21
	v_mul_u32_u24_e32 v21, 27, v30
	v_mac_f32_e32 v20, v24, v28
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:400
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v26
	v_mac_f32_e32 v17, v22, v27
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:912
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v26
	v_mac_f32_e32 v18, v22, v27
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1424
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v26
	v_mac_f32_e32 v19, v22, v27
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1936
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	v_mac_f32_e32 v20, v23, v26
	v_mul_u32_u24_e32 v21, 0x51, v29
	v_mac_f32_e32 v20, v22, v27
	v_cvt_f32_ubyte1_e32 v25, v21
	v_cvt_f32_ubyte3_e32 v26, v21
	v_mul_u32_u24_e32 v21, 0x51, v30
	v_mac_f32_e32 v20, v24, v28
	v_cvt_f32_ubyte1_e32 v27, v21
	v_cvt_f32_ubyte3_e32 v28, v21
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:432
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v25
	v_mac_f32_e32 v17, v23, v26
	v_mac_f32_e32 v17, v22, v27
	v_mac_f32_e32 v17, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:944
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v25
	v_mac_f32_e32 v18, v23, v26
	v_mac_f32_e32 v18, v22, v27
	v_mac_f32_e32 v18, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1456
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v25
	v_mac_f32_e32 v19, v23, v26
	v_mac_f32_e32 v19, v22, v27
	v_mac_f32_e32 v19, v24, v28
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1968
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v25
	v_mac_f32_e32 v20, v23, v26
	v_mac_f32_e32 v20, v22, v27
	v_mac_f32_e32 v20, v24, v28
	buffer_load_dwordx4 v[24:27], v[2:3], s[4:7], 0 addr64 offset:464
	buffer_load_dword v9, v[9:10], s[8:11], 0 addr64 offset:1536
	v_mul_u32_u24_e32 v10, 0xf3, v29
	v_cvt_f32_ubyte1_e32 v23, v10
	v_cvt_f32_ubyte3_e32 v21, v10
	v_mul_u32_u24_e32 v10, 0xf3, v30
	v_cvt_f32_ubyte1_e32 v22, v10
	v_cvt_f32_ubyte3_e32 v10, v10
	s_waitcnt vmcnt(1)
	v_mac_f32_e32 v17, v24, v23
	v_mac_f32_e32 v17, v26, v21
	v_mac_f32_e32 v17, v25, v22
	v_mac_f32_e32 v17, v27, v10
	buffer_load_dwordx4 v[24:27], v[2:3], s[4:7], 0 addr64 offset:976
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v24, v23
	v_mac_f32_e32 v18, v26, v21
	v_mac_f32_e32 v18, v25, v22
	v_mac_f32_e32 v18, v27, v10
	buffer_load_dwordx4 v[24:27], v[2:3], s[4:7], 0 addr64 offset:1488
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v24, v23
	v_mac_f32_e32 v19, v26, v21
	v_mac_f32_e32 v19, v25, v22
	v_lshlrev_b32_e32 v25, 8, v9
	v_and_b32_e32 v24, 0xff, v9
	v_and_b32_e32 v25, 0xff0000, v25
	v_mac_f32_e32 v19, v27, v10
	v_or_b32_e32 v28, v25, v24
	buffer_load_dwordx4 v[24:27], v[2:3], s[4:7], 0 addr64 offset:2000
	v_lshrrev_b32_e32 v9, 16, v9
	v_cvt_f32_f16_e32 v9, v9
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v24, v23
	v_mac_f32_e32 v20, v26, v21
	v_mul_u32_u24_e32 v21, 3, v28
	v_mac_f32_e32 v20, v25, v22
	v_mul_u32_u24_e32 v22, 9, v28
	v_mac_f32_e32 v20, v27, v10
	v_cvt_f32_ubyte1_e32 v10, v21
	v_cvt_f32_ubyte3_e32 v25, v21
	v_cvt_f32_ubyte1_e32 v26, v22
	v_cvt_f32_ubyte3_e32 v27, v22
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:480
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v10
	v_mac_f32_e32 v17, v22, v25
	v_mac_f32_e32 v17, v23, v26
	v_mac_f32_e32 v17, v24, v27
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:992
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v10
	v_mac_f32_e32 v18, v22, v25
	v_mac_f32_e32 v18, v23, v26
	v_mac_f32_e32 v18, v24, v27
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1504
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v10
	v_mac_f32_e32 v19, v22, v25
	v_mac_f32_e32 v19, v23, v26
	v_mac_f32_e32 v19, v24, v27
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:2016
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v10
	v_mac_f32_e32 v20, v22, v25
	v_mac_f32_e32 v20, v23, v26
	v_mac_f32_e32 v20, v24, v27
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:496
	v_mul_u32_u24_e32 v10, 27, v28
	v_cvt_f32_ubyte1_e32 v26, v10
	v_mul_u32_u24_e32 v25, 0x51, v28
	v_cvt_f32_ubyte3_e32 v10, v10
	v_cvt_f32_ubyte1_e32 v27, v25
	v_cvt_f32_ubyte3_e32 v25, v25
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v17, v21, v26
	v_mac_f32_e32 v17, v22, v10
	v_mac_f32_e32 v17, v23, v27
	v_mac_f32_e32 v17, v24, v25
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1008
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v18, v21, v26
	v_mac_f32_e32 v18, v22, v10
	v_mac_f32_e32 v18, v23, v27
	v_mac_f32_e32 v18, v24, v25
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1520
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v21, v26
	v_mac_f32_e32 v19, v22, v10
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v19, v24, v25
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:2032
	s_lshl_b64 s[4:5], s[18:19], 2
	s_add_i32 s18, s18, 16
	s_or_b64 s[16:17], vcc, s[16:17]
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v20, v21, v26
	v_mac_f32_e32 v20, v22, v10
	v_mac_f32_e32 v20, v23, v27
	v_mac_f32_e32 v20, v24, v25
	buffer_load_dwordx4 v[21:24], v[4:5], s[4:7], 0 addr64
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v10, v17, v21
	v_sub_f32_e32 v17, v18, v22
	v_sub_f32_e32 v18, v19, v23
	v_sub_f32_e32 v19, v20, v24
	v_mac_f32_e32 v12, v10, v9
	v_mac_f32_e32 v15, v17, v9
	v_mac_f32_e32 v14, v18, v9
	v_mac_f32_e32 v13, v19, v9
	s_andn2_b64 exec, exec, s[16:17]
	s_cbranch_execnz .LBB7_2
; %bb.3:
	s_or_b64 exec, exec, s[16:17]
.LBB7_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v12
	ds_write_b32 v0, v15
	ds_write_b32 v0, v14
	ds_write_b32 v0, v13
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB7_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_lshl_b32 s4, s12, 6
	v_or_b32_e32 v0, s4, v11
	s_trap 2
	ds_read_b32 v4, v0
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[2:3], v[0:1], 2
	s_mov_b32 s6, 0
	v_add_i32_e32 v2, vcc, v6, v2
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v5, v4, v4
	v_add_f32_e32 v5, v5, v4
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_f32_e32 v4, v5, v4
	s_movk_i32 s8, 0x1000
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_movk_i32 s8, 0x2000
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_i32_e32 v0, vcc, 0x3000, v0
	v_lshl_b64 v[0:1], v[0:1], 2
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v0, vcc, v6, v0
	v_addc_u32_e32 v1, vcc, v7, v1, vcc
	buffer_store_dword v4, v[0:1], s[4:7], 0 addr64
.LBB7_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end7:
	.size	__clang_ocl_kern_imp_ta2_mv4, .Lfunc_end7-__clang_ocl_kern_imp_ta2_mv4
                                        ; -- End function
	.set __clang_ocl_kern_imp_ta2_mv4.num_vgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv4.num_agpr, 0
	.set __clang_ocl_kern_imp_ta2_mv4.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv4.private_seg_size, 0
	.set __clang_ocl_kern_imp_ta2_mv4.uses_vcc, 1
	.set __clang_ocl_kern_imp_ta2_mv4.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ta2_mv4.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ta2_mv4.has_recursion, 0
	.set __clang_ocl_kern_imp_ta2_mv4.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 5216
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	ta2_mv8                 ; -- Begin function ta2_mv8
	.globl	ta2_mv8
	.p2align	8
	.type	ta2_mv8,@function
ta2_mv8:                                ; @ta2_mv8
; %bb.0:
	s_mov_b64 s[98:99], s[2:3]
	s_mov_b64 s[96:97], s[0:1]
	s_load_dword s0, s[4:5], 0x8
	s_add_u32 s96, s96, s7
	v_readfirstlane_b32 s2, v0
	s_addc_u32 s97, s97, 0
	v_and_b32_e32 v4, 63, v0
	s_lshr_b32 s33, s2, 6
	v_mov_b32_e32 v7, 0
                                        ; implicit-def: $vgpr41 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s33, s0
	v_lshlrev_b32_e32 v3, 2, v4
	v_mov_b32_e32 v8, 0
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v10, 0
	v_mov_b32_e32 v11, 0
	v_mov_b32_e32 v12, 0
	v_mov_b32_e32 v13, 0
	v_mov_b32_e32 v5, 0
	v_writelane_b32 v41, s0, 0
	s_cbranch_scc1 .LBB8_4
; %bb.1:
	v_writelane_b32 v41, s2, 1
	v_mov_b32_e32 v6, 0x700
	v_writelane_b32 v41, s6, 2
	v_mad_u64_u32 v[1:2], s[0:1], s6, v6, 0
	s_load_dwordx4 s[0:3], s[4:5], 0x0
	v_writelane_b32 v41, s4, 3
	v_writelane_b32 v41, s5, 4
	s_load_dwordx2 s[4:5], s[4:5], 0x4
	s_mov_b32 s9, 0
	s_mov_b32 s8, s9
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s6, s9
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v41, s4, 5
	v_writelane_b32 v41, s5, 6
	v_readlane_b32 s4, v41, 0
	v_writelane_b32 v41, s0, 7
	v_writelane_b32 v41, s1, 8
	v_mov_b32_e32 v8, s1
	v_writelane_b32 v41, s2, 9
	v_mov_b32_e32 v7, s0
	v_mul_lo_u32 v5, v2, s4
	v_writelane_b32 v41, s3, 10
	v_mad_u64_u32 v[1:2], s[0:1], v1, s4, v[7:8]
	s_mov_b64 s[4:5], s[8:9]
	v_writelane_b32 v41, s4, 11
	v_add_i32_e32 v2, vcc, v5, v2
	v_add_i32_e32 v1, vcc, v1, v3
	s_lshl_b32 s0, s33, 10
	v_writelane_b32 v41, s5, 12
	v_mov_b32_e32 v5, 0
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	s_lshl_b32 s34, s33, 3
	v_writelane_b32 v41, s6, 13
	s_mov_b32 s8, s0
	v_mov_b32_e32 v13, 0
	v_mov_b32_e32 v12, 0
	v_mov_b32_e32 v11, 0
	v_mov_b32_e32 v10, 0
	v_mov_b32_e32 v9, 0
	v_mov_b32_e32 v8, 0
	v_mov_b32_e32 v7, 0
	v_writelane_b32 v41, s7, 14
.LBB8_2:                                ; =>This Inner Loop Header: Depth=1
	v_writelane_b32 v41, s8, 15
	v_mad_u64_u32 v[14:15], s[0:1], s33, v6, v[1:2]
	v_writelane_b32 v41, s9, 16
	v_readlane_b32 s0, v41, 11
	v_readlane_b32 s1, v41, 12
	v_readlane_b32 s2, v41, 13
	v_readlane_b32 s3, v41, 14
	buffer_load_dword v16, v[14:15], s[0:3], 0 addr64
	buffer_load_dword v27, v[14:15], s[0:3], 0 addr64 offset:256
	buffer_load_dword v26, v[14:15], s[0:3], 0 addr64 offset:512
	buffer_load_dword v25, v[14:15], s[0:3], 0 addr64 offset:768
	buffer_load_dword v24, v[14:15], s[0:3], 0 addr64 offset:1024
	buffer_load_dword v23, v[14:15], s[0:3], 0 addr64 offset:1280
	buffer_load_dword v14, v[14:15], s[0:3], 0 addr64 offset:1536
	v_readlane_b32 s4, v41, 7
	v_readlane_b32 s6, v41, 9
	v_readlane_b32 s7, v41, 10
	s_lshl_b64 s[0:1], s[8:9], 2
	s_mov_b64 s[2:3], s[6:7]
	s_add_u32 vcc_lo, s2, s0
	v_readlane_b32 s5, v41, 8
	s_addc_u32 vcc_hi, s3, s1
	s_load_dwordx16 s[0:15], vcc, 0x0
	s_load_dwordx16 s[16:31], vcc, 0x10
                                        ; implicit-def: $vgpr38 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v41, s16, 17
	v_writelane_b32 v41, s17, 18
	v_writelane_b32 v41, s18, 19
	v_writelane_b32 v41, s19, 20
	v_writelane_b32 v41, s20, 21
	v_writelane_b32 v41, s21, 22
	v_writelane_b32 v41, s22, 23
	v_writelane_b32 v41, s23, 24
	v_writelane_b32 v41, s24, 25
	v_writelane_b32 v41, s25, 26
	v_writelane_b32 v41, s26, 27
	v_writelane_b32 v41, s27, 28
	v_writelane_b32 v41, s28, 29
	v_writelane_b32 v41, s29, 30
	v_writelane_b32 v41, s30, 31
	v_writelane_b32 v41, s31, 32
	s_load_dwordx16 s[16:31], vcc, 0x20
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v41, s16, 33
	v_writelane_b32 v41, s17, 34
	v_writelane_b32 v41, s18, 35
	v_writelane_b32 v41, s19, 36
	v_writelane_b32 v41, s20, 37
	v_writelane_b32 v41, s21, 38
	v_writelane_b32 v41, s22, 39
	v_writelane_b32 v41, s23, 40
	v_writelane_b32 v41, s24, 41
	v_writelane_b32 v41, s25, 42
	v_writelane_b32 v41, s26, 43
	v_writelane_b32 v41, s27, 44
	v_writelane_b32 v41, s28, 45
	v_writelane_b32 v41, s29, 46
	v_writelane_b32 v41, s30, 47
	v_writelane_b32 v41, s31, 48
	s_load_dwordx16 s[16:31], vcc, 0x30
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v41, s16, 49
	v_writelane_b32 v41, s17, 50
	v_writelane_b32 v41, s18, 51
	v_writelane_b32 v41, s19, 52
	v_writelane_b32 v41, s20, 53
	v_writelane_b32 v41, s21, 54
	v_writelane_b32 v41, s22, 55
	v_writelane_b32 v41, s23, 56
	v_writelane_b32 v41, s24, 57
	v_writelane_b32 v41, s25, 58
	v_writelane_b32 v41, s26, 59
	v_writelane_b32 v41, s27, 60
	v_writelane_b32 v41, s28, 61
	v_writelane_b32 v41, s29, 62
	v_writelane_b32 v41, s30, 63
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v29, 0xff00ff, v16
	v_lshrrev_b32_e32 v15, 8, v16
	v_and_b32_e32 v28, 0xff00ff, v15
	v_mul_u32_u24_e32 v15, 3, v29
	v_cvt_f32_ubyte1_e32 v30, v15
	v_cvt_f32_ubyte3_e32 v22, v15
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v41, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_writelane_b32 v38, s31, 0
	s_load_dwordx16 s[16:31], vcc, 0x80
	v_mul_f32_e32 v15, s2, v22
                                        ; implicit-def: $vgpr40 : SGPR spill to VGPR lane
	v_mac_f32_e32 v15, s0, v30
                                        ; implicit-def: $vgpr37 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr32 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr36 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr35 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr33 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr34 : SGPR spill to VGPR lane
                                        ; implicit-def: $vgpr39 : SGPR spill to VGPR lane
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v16, s18, v22
	s_mov_b64 s[50:51], s[30:31]
	v_mac_f32_e32 v16, s16, v30
	s_mov_b64 s[48:49], s[28:29]
	s_mov_b64 s[46:47], s[26:27]
	s_mov_b64 s[44:45], s[24:25]
	s_mov_b64 s[42:43], s[22:23]
	s_mov_b64 s[40:41], s[20:21]
	s_mov_b32 s37, s17
	s_mov_b32 s39, s19
	s_load_dwordx16 s[16:31], vcc, 0x100
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v17, s18, v22
	s_mov_b64 s[66:67], s[30:31]
	v_mac_f32_e32 v17, s16, v30
	s_mov_b64 s[64:65], s[28:29]
	s_mov_b64 s[62:63], s[26:27]
	s_mov_b64 s[60:61], s[24:25]
	s_mov_b64 s[58:59], s[22:23]
	s_mov_b64 s[56:57], s[20:21]
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], vcc, 0x180
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v18, s18, v22
	s_mov_b64 s[82:83], s[30:31]
	v_mac_f32_e32 v18, s16, v30
	s_mov_b64 s[80:81], s[28:29]
	s_mov_b64 s[78:79], s[26:27]
	s_mov_b64 s[76:77], s[24:25]
	s_mov_b64 s[74:75], s[22:23]
	s_mov_b64 s[72:73], s[20:21]
	s_mov_b32 s69, s17
	s_mov_b32 s71, s19
	s_load_dwordx16 s[16:31], vcc, 0x200
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v19, s18, v22
	v_mac_f32_e32 v19, s16, v30
	v_writelane_b32 v38, s16, 1
	v_writelane_b32 v38, s17, 2
	v_writelane_b32 v38, s18, 3
	v_writelane_b32 v38, s19, 4
	v_writelane_b32 v38, s20, 5
	v_writelane_b32 v38, s21, 6
	v_writelane_b32 v38, s22, 7
	v_writelane_b32 v38, s23, 8
	v_writelane_b32 v38, s24, 9
	v_writelane_b32 v38, s25, 10
	v_writelane_b32 v38, s26, 11
	v_writelane_b32 v38, s27, 12
	v_writelane_b32 v38, s28, 13
	v_writelane_b32 v38, s29, 14
	v_writelane_b32 v38, s30, 15
	v_writelane_b32 v38, s31, 16
	s_load_dwordx16 s[16:31], vcc, 0x280
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v20, s18, v22
	v_mac_f32_e32 v20, s16, v30
	v_writelane_b32 v38, s16, 17
	v_writelane_b32 v38, s17, 18
	v_writelane_b32 v38, s18, 19
	v_writelane_b32 v38, s19, 20
	v_writelane_b32 v38, s20, 21
	v_writelane_b32 v38, s21, 22
	v_writelane_b32 v38, s22, 23
	v_writelane_b32 v38, s23, 24
	v_writelane_b32 v38, s24, 25
	v_writelane_b32 v38, s25, 26
	v_writelane_b32 v38, s26, 27
	v_writelane_b32 v38, s27, 28
	v_writelane_b32 v38, s28, 29
	v_writelane_b32 v38, s29, 30
	v_writelane_b32 v38, s30, 31
	v_writelane_b32 v38, s31, 32
	s_load_dwordx16 s[16:31], vcc, 0x300
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v21, s18, v22
	v_mac_f32_e32 v21, s16, v30
	v_writelane_b32 v38, s16, 33
	v_writelane_b32 v38, s17, 34
	v_writelane_b32 v38, s18, 35
	v_writelane_b32 v38, s19, 36
	v_writelane_b32 v38, s20, 37
	v_writelane_b32 v38, s21, 38
	v_writelane_b32 v38, s22, 39
	v_writelane_b32 v38, s23, 40
	v_writelane_b32 v38, s24, 41
	v_writelane_b32 v38, s25, 42
	v_writelane_b32 v38, s26, 43
	v_writelane_b32 v38, s27, 44
	v_writelane_b32 v38, s28, 45
	v_writelane_b32 v38, s29, 46
	v_writelane_b32 v38, s30, 47
	v_writelane_b32 v38, s31, 48
	v_writelane_b32 v38, s0, 49
	v_writelane_b32 v40, s15, 0
	v_writelane_b32 v40, s36, 1
	v_writelane_b32 v40, s37, 2
	v_writelane_b32 v40, s38, 3
	v_writelane_b32 v40, s39, 4
	v_writelane_b32 v40, s40, 5
	v_writelane_b32 v40, s41, 6
	v_writelane_b32 v40, s42, 7
	v_writelane_b32 v40, s43, 8
	v_writelane_b32 v40, s44, 9
	v_writelane_b32 v40, s45, 10
	v_writelane_b32 v40, s46, 11
	v_writelane_b32 v40, s47, 12
	v_writelane_b32 v40, s48, 13
	v_writelane_b32 v40, s49, 14
	v_writelane_b32 v40, s50, 15
	v_writelane_b32 v40, s51, 16
	v_writelane_b32 v40, s52, 17
	v_writelane_b32 v40, s53, 18
	v_writelane_b32 v40, s54, 19
	v_writelane_b32 v40, s55, 20
	v_writelane_b32 v40, s56, 21
	v_writelane_b32 v40, s57, 22
	v_writelane_b32 v40, s58, 23
	v_writelane_b32 v40, s59, 24
	v_writelane_b32 v40, s60, 25
	v_writelane_b32 v40, s61, 26
	v_writelane_b32 v40, s62, 27
	v_writelane_b32 v40, s63, 28
	v_writelane_b32 v40, s64, 29
	v_writelane_b32 v40, s65, 30
	v_writelane_b32 v40, s66, 31
	v_writelane_b32 v40, s67, 32
	v_writelane_b32 v40, s68, 33
	v_writelane_b32 v40, s69, 34
	v_writelane_b32 v40, s70, 35
	v_writelane_b32 v40, s71, 36
	v_writelane_b32 v40, s72, 37
	v_writelane_b32 v40, s73, 38
	v_writelane_b32 v40, s74, 39
	v_writelane_b32 v40, s75, 40
	v_writelane_b32 v40, s76, 41
	v_writelane_b32 v40, s77, 42
	s_load_dwordx16 s[16:31], vcc, 0x380
	v_writelane_b32 v38, s1, 50
	v_writelane_b32 v40, s78, 43
	v_writelane_b32 v38, s2, 51
	v_writelane_b32 v40, s79, 44
	v_writelane_b32 v38, s3, 52
	v_writelane_b32 v40, s80, 45
	v_writelane_b32 v38, s4, 53
	v_writelane_b32 v40, s81, 46
	v_writelane_b32 v38, s5, 54
	v_writelane_b32 v40, s82, 47
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v22, s18, v22
	v_writelane_b32 v38, s6, 55
	v_writelane_b32 v40, s83, 48
	v_mac_f32_e32 v22, s16, v30
	v_writelane_b32 v38, s7, 56
	v_writelane_b32 v40, s16, 49
	v_writelane_b32 v38, s8, 57
	v_writelane_b32 v40, s17, 50
	v_writelane_b32 v38, s9, 58
	v_writelane_b32 v40, s18, 51
	v_writelane_b32 v38, s10, 59
	v_writelane_b32 v40, s19, 52
	v_writelane_b32 v38, s11, 60
	v_writelane_b32 v40, s20, 53
	v_mul_u32_u24_e32 v30, 3, v28
	v_writelane_b32 v38, s12, 61
	v_writelane_b32 v40, s21, 54
	v_cvt_f32_ubyte1_e32 v31, v30
	v_writelane_b32 v38, s13, 62
	v_writelane_b32 v40, s22, 55
	v_cvt_f32_ubyte3_e32 v30, v30
	v_writelane_b32 v38, s14, 63
	v_mac_f32_e32 v15, s1, v31
	v_writelane_b32 v40, s23, 56
	v_mac_f32_e32 v15, s3, v30
	v_readlane_b32 s0, v38, 1
	v_writelane_b32 v40, s24, 57
	v_readlane_b32 s1, v38, 2
	v_writelane_b32 v40, s25, 58
	v_readlane_b32 s2, v38, 3
	v_readlane_b32 s3, v38, 4
	v_readlane_b32 s4, v38, 5
	v_readlane_b32 s5, v38, 6
	v_readlane_b32 s6, v38, 7
	v_readlane_b32 s7, v38, 8
	v_readlane_b32 s8, v38, 9
	v_readlane_b32 s9, v38, 10
	v_readlane_b32 s10, v38, 11
	v_readlane_b32 s11, v38, 12
	v_readlane_b32 s12, v38, 13
	v_readlane_b32 s13, v38, 14
	v_readlane_b32 s14, v38, 15
	v_readlane_b32 s15, v38, 16
	v_mac_f32_e32 v19, s1, v31
	v_writelane_b32 v40, s26, 59
	v_mac_f32_e32 v19, s3, v30
	v_readlane_b32 s0, v38, 17
	v_writelane_b32 v40, s27, 60
	v_readlane_b32 s1, v38, 18
	v_writelane_b32 v40, s28, 61
	v_readlane_b32 s2, v38, 19
	v_readlane_b32 s3, v38, 20
	v_readlane_b32 s4, v38, 21
	v_readlane_b32 s5, v38, 22
	v_readlane_b32 s6, v38, 23
	v_readlane_b32 s7, v38, 24
	v_readlane_b32 s8, v38, 25
	v_readlane_b32 s9, v38, 26
	v_readlane_b32 s10, v38, 27
	v_readlane_b32 s11, v38, 28
	v_readlane_b32 s12, v38, 29
	v_readlane_b32 s13, v38, 30
	v_readlane_b32 s14, v38, 31
	v_readlane_b32 s15, v38, 32
	v_mac_f32_e32 v20, s1, v31
	v_writelane_b32 v40, s29, 62
	v_mac_f32_e32 v22, s17, v31
	v_mac_f32_e32 v20, s3, v30
	v_readlane_b32 s0, v38, 33
	v_writelane_b32 v40, s30, 63
	v_writelane_b32 v37, s31, 0
	v_mac_f32_e32 v22, s19, v30
	s_load_dwordx16 s[16:31], vcc, 0x90
	v_readlane_b32 s1, v38, 34
	v_mac_f32_e32 v16, s37, v31
	v_mac_f32_e32 v17, s53, v31
	v_mac_f32_e32 v18, s69, v31
	v_readlane_b32 s3, v38, 36
	v_mac_f32_e32 v21, s1, v31
	v_mac_f32_e32 v16, s39, v30
	v_mac_f32_e32 v17, s55, v30
	v_mac_f32_e32 v18, s71, v30
	v_mac_f32_e32 v21, s3, v30
	v_mul_u32_u24_e32 v30, 9, v29
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_readlane_b32 s12, v38, 45
	v_readlane_b32 s13, v38, 46
	v_readlane_b32 s14, v38, 47
	v_readlane_b32 s15, v38, 48
	v_cvt_f32_ubyte1_e32 v31, v30
	v_cvt_f32_ubyte3_e32 v30, v30
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s16, v31
	s_mov_b64 s[4:5], s[20:21]
	v_mac_f32_e32 v16, s18, v30
	s_mov_b64 s[6:7], s[22:23]
	s_mov_b64 s[8:9], s[24:25]
	s_mov_b64 s[10:11], s[26:27]
	s_mov_b64 s[12:13], s[28:29]
	s_mov_b64 s[14:15], s[30:31]
	s_mov_b32 s1, s17
	s_mov_b32 s3, s19
	s_load_dwordx16 s[16:31], vcc, 0x110
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s68, v41, 17
	v_readlane_b32 s70, v41, 19
	v_mac_f32_e32 v15, s68, v31
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s16, v31
	s_mov_b64 s[50:51], s[30:31]
	v_mac_f32_e32 v17, s18, v30
	s_mov_b64 s[48:49], s[28:29]
	s_mov_b64 s[46:47], s[26:27]
	s_mov_b64 s[44:45], s[24:25]
	s_mov_b64 s[42:43], s[22:23]
	s_mov_b64 s[40:41], s[20:21]
	s_mov_b32 s37, s17
	s_mov_b32 s39, s19
	s_load_dwordx16 s[16:31], vcc, 0x190
	v_mac_f32_e32 v15, s70, v30
	v_readlane_b32 s69, v41, 18
	v_readlane_b32 s71, v41, 20
	v_readlane_b32 s72, v41, 21
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s16, v31
	s_mov_b64 s[66:67], s[30:31]
	v_mac_f32_e32 v18, s18, v30
	s_mov_b64 s[64:65], s[28:29]
	s_mov_b64 s[62:63], s[26:27]
	s_mov_b64 s[60:61], s[24:25]
	s_mov_b64 s[58:59], s[22:23]
	s_mov_b64 s[56:57], s[20:21]
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], vcc, 0x210
	v_readlane_b32 s73, v41, 22
	v_readlane_b32 s74, v41, 23
	v_readlane_b32 s75, v41, 24
	v_readlane_b32 s76, v41, 25
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s16, v31
	v_mac_f32_e32 v19, s18, v30
	v_writelane_b32 v37, s16, 1
	v_writelane_b32 v37, s17, 2
	v_writelane_b32 v37, s18, 3
	v_writelane_b32 v37, s19, 4
	v_writelane_b32 v37, s20, 5
	v_writelane_b32 v37, s21, 6
	v_writelane_b32 v37, s22, 7
	v_writelane_b32 v37, s23, 8
	v_writelane_b32 v37, s24, 9
	v_writelane_b32 v37, s25, 10
	v_writelane_b32 v37, s26, 11
	v_writelane_b32 v37, s27, 12
	v_writelane_b32 v37, s28, 13
	v_writelane_b32 v37, s29, 14
	v_writelane_b32 v37, s30, 15
	v_writelane_b32 v37, s31, 16
	s_load_dwordx16 s[16:31], vcc, 0x290
	v_readlane_b32 s77, v41, 26
	v_readlane_b32 s78, v41, 27
	v_readlane_b32 s79, v41, 28
	v_readlane_b32 s80, v41, 29
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v20, s16, v31
	v_mac_f32_e32 v20, s18, v30
	v_writelane_b32 v37, s16, 17
	v_writelane_b32 v37, s17, 18
	v_writelane_b32 v37, s18, 19
	v_writelane_b32 v37, s19, 20
	v_writelane_b32 v37, s20, 21
	v_writelane_b32 v37, s21, 22
	v_writelane_b32 v37, s22, 23
	v_writelane_b32 v37, s23, 24
	v_writelane_b32 v37, s24, 25
	v_writelane_b32 v37, s25, 26
	v_writelane_b32 v37, s26, 27
	v_writelane_b32 v37, s27, 28
	v_writelane_b32 v37, s28, 29
	v_writelane_b32 v37, s29, 30
	v_writelane_b32 v37, s30, 31
	v_writelane_b32 v37, s31, 32
	s_load_dwordx16 s[16:31], vcc, 0x310
	v_readlane_b32 s81, v41, 30
	v_readlane_b32 s82, v41, 31
	v_readlane_b32 s83, v41, 32
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v21, s16, v31
	v_mac_f32_e32 v21, s18, v30
	v_writelane_b32 v37, s16, 33
	v_writelane_b32 v37, s17, 34
	v_writelane_b32 v37, s18, 35
	v_writelane_b32 v37, s19, 36
	v_writelane_b32 v37, s20, 37
	v_writelane_b32 v37, s21, 38
	v_writelane_b32 v37, s22, 39
	v_writelane_b32 v37, s23, 40
	v_writelane_b32 v37, s24, 41
	v_writelane_b32 v37, s25, 42
	v_writelane_b32 v37, s26, 43
	v_writelane_b32 v37, s27, 44
	v_writelane_b32 v37, s28, 45
	v_writelane_b32 v37, s29, 46
	v_writelane_b32 v37, s30, 47
	v_writelane_b32 v37, s31, 48
	v_writelane_b32 v37, s0, 49
	v_writelane_b32 v32, s15, 0
	v_writelane_b32 v32, s36, 1
	v_writelane_b32 v32, s37, 2
	v_writelane_b32 v32, s38, 3
	v_writelane_b32 v32, s39, 4
	v_writelane_b32 v32, s40, 5
	v_writelane_b32 v32, s41, 6
	v_writelane_b32 v32, s42, 7
	v_writelane_b32 v32, s43, 8
	v_writelane_b32 v32, s44, 9
	v_writelane_b32 v32, s45, 10
	v_writelane_b32 v32, s46, 11
	v_writelane_b32 v32, s47, 12
	v_writelane_b32 v32, s48, 13
	v_writelane_b32 v32, s49, 14
	v_writelane_b32 v32, s50, 15
	v_writelane_b32 v32, s51, 16
	v_writelane_b32 v32, s52, 17
	v_writelane_b32 v32, s53, 18
	v_writelane_b32 v32, s54, 19
	v_writelane_b32 v32, s55, 20
	v_writelane_b32 v32, s56, 21
	v_writelane_b32 v32, s57, 22
	v_writelane_b32 v32, s58, 23
	v_writelane_b32 v32, s59, 24
	v_writelane_b32 v32, s60, 25
	v_writelane_b32 v32, s61, 26
	s_load_dwordx16 s[16:31], vcc, 0x390
	v_writelane_b32 v32, s62, 27
	v_writelane_b32 v37, s1, 50
	v_writelane_b32 v32, s63, 28
	v_writelane_b32 v37, s2, 51
	v_writelane_b32 v32, s64, 29
	v_writelane_b32 v37, s3, 52
	v_writelane_b32 v32, s65, 30
	v_writelane_b32 v37, s4, 53
	v_writelane_b32 v32, s66, 31
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v31
	v_writelane_b32 v37, s5, 54
	v_writelane_b32 v32, s67, 32
	v_mac_f32_e32 v22, s18, v30
	v_writelane_b32 v37, s6, 55
	v_writelane_b32 v32, s16, 33
	v_writelane_b32 v37, s7, 56
	v_writelane_b32 v32, s17, 34
	v_writelane_b32 v37, s8, 57
	v_writelane_b32 v32, s18, 35
	v_writelane_b32 v37, s9, 58
	v_writelane_b32 v32, s19, 36
	v_writelane_b32 v37, s10, 59
	v_writelane_b32 v32, s20, 37
	v_writelane_b32 v37, s11, 60
	v_writelane_b32 v32, s21, 38
	v_mul_u32_u24_e32 v30, 9, v28
	v_writelane_b32 v37, s12, 61
	v_writelane_b32 v32, s22, 39
	v_cvt_f32_ubyte1_e32 v31, v30
	v_writelane_b32 v37, s13, 62
	v_writelane_b32 v32, s23, 40
	v_cvt_f32_ubyte3_e32 v30, v30
	v_writelane_b32 v37, s14, 63
	v_mac_f32_e32 v16, s1, v31
	v_writelane_b32 v32, s24, 41
	v_mac_f32_e32 v16, s3, v30
	v_readlane_b32 s0, v37, 1
	v_writelane_b32 v32, s25, 42
	v_readlane_b32 s1, v37, 2
	v_writelane_b32 v32, s26, 43
	v_readlane_b32 s2, v37, 3
	v_readlane_b32 s3, v37, 4
	v_readlane_b32 s4, v37, 5
	v_readlane_b32 s5, v37, 6
	v_readlane_b32 s6, v37, 7
	v_readlane_b32 s7, v37, 8
	v_readlane_b32 s8, v37, 9
	v_readlane_b32 s9, v37, 10
	v_readlane_b32 s10, v37, 11
	v_readlane_b32 s11, v37, 12
	v_readlane_b32 s12, v37, 13
	v_readlane_b32 s13, v37, 14
	v_readlane_b32 s14, v37, 15
	v_readlane_b32 s15, v37, 16
	v_mac_f32_e32 v19, s1, v31
	v_writelane_b32 v32, s27, 44
	v_mac_f32_e32 v19, s3, v30
	v_readlane_b32 s0, v37, 17
	v_writelane_b32 v32, s28, 45
	v_readlane_b32 s1, v37, 18
	v_writelane_b32 v32, s29, 46
	v_readlane_b32 s2, v37, 19
	v_readlane_b32 s3, v37, 20
	v_readlane_b32 s4, v37, 21
	v_readlane_b32 s5, v37, 22
	v_readlane_b32 s6, v37, 23
	v_readlane_b32 s7, v37, 24
	v_readlane_b32 s8, v37, 25
	v_readlane_b32 s9, v37, 26
	v_readlane_b32 s10, v37, 27
	v_readlane_b32 s11, v37, 28
	v_readlane_b32 s12, v37, 29
	v_readlane_b32 s13, v37, 30
	v_readlane_b32 s14, v37, 31
	v_readlane_b32 s15, v37, 32
	v_mac_f32_e32 v20, s1, v31
	v_writelane_b32 v32, s30, 47
	v_mac_f32_e32 v22, s17, v31
	v_mac_f32_e32 v20, s3, v30
	v_readlane_b32 s0, v37, 33
	v_writelane_b32 v32, s31, 48
	v_mac_f32_e32 v22, s19, v30
	s_load_dwordx16 s[16:31], vcc, 0xa0
	v_readlane_b32 s1, v37, 34
	v_mac_f32_e32 v15, s69, v31
	v_mac_f32_e32 v17, s37, v31
	v_mac_f32_e32 v18, s53, v31
	v_readlane_b32 s3, v37, 36
	v_mac_f32_e32 v21, s1, v31
	v_mac_f32_e32 v15, s71, v30
	v_mac_f32_e32 v17, s39, v30
	v_mac_f32_e32 v18, s55, v30
	v_mac_f32_e32 v21, s3, v30
	v_mul_u32_u24_e32 v30, 27, v29
	v_readlane_b32 s4, v37, 37
	v_readlane_b32 s5, v37, 38
	v_readlane_b32 s6, v37, 39
	v_readlane_b32 s7, v37, 40
	v_readlane_b32 s8, v37, 41
	v_readlane_b32 s9, v37, 42
	v_readlane_b32 s10, v37, 43
	v_readlane_b32 s11, v37, 44
	v_readlane_b32 s12, v37, 45
	v_readlane_b32 s13, v37, 46
	v_readlane_b32 s14, v37, 47
	v_readlane_b32 s15, v37, 48
	v_cvt_f32_ubyte1_e32 v31, v30
	v_cvt_f32_ubyte3_e32 v30, v30
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s16, v31
	s_mov_b64 s[4:5], s[20:21]
	v_mac_f32_e32 v16, s18, v30
	s_mov_b64 s[6:7], s[22:23]
	s_mov_b64 s[8:9], s[24:25]
	s_mov_b64 s[10:11], s[26:27]
	s_mov_b64 s[12:13], s[28:29]
	s_mov_b64 s[14:15], s[30:31]
	s_mov_b32 s1, s17
	s_mov_b32 s3, s19
	s_load_dwordx16 s[16:31], vcc, 0x120
	v_readlane_b32 s2, v37, 35
	v_readlane_b32 s36, v41, 33
	v_readlane_b32 s38, v41, 35
	v_mac_f32_e32 v15, s36, v31
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s16, v31
	s_mov_b64 s[66:67], s[30:31]
	v_mac_f32_e32 v17, s18, v30
	s_mov_b64 s[64:65], s[28:29]
	s_mov_b64 s[62:63], s[26:27]
	s_mov_b64 s[60:61], s[24:25]
	s_mov_b64 s[58:59], s[22:23]
	s_mov_b64 s[56:57], s[20:21]
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], vcc, 0x1a0
	v_mac_f32_e32 v15, s38, v30
	v_readlane_b32 s37, v41, 34
	v_readlane_b32 s39, v41, 36
	v_readlane_b32 s40, v41, 37
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s16, v31
	s_mov_b64 s[82:83], s[30:31]
	v_mac_f32_e32 v18, s18, v30
	s_mov_b64 s[80:81], s[28:29]
	s_mov_b64 s[78:79], s[26:27]
	s_mov_b64 s[76:77], s[24:25]
	s_mov_b64 s[74:75], s[22:23]
	s_mov_b64 s[72:73], s[20:21]
	s_mov_b32 s69, s17
	s_mov_b32 s71, s19
	s_load_dwordx16 s[16:31], vcc, 0x220
	v_readlane_b32 s41, v41, 38
	v_readlane_b32 s42, v41, 39
	v_readlane_b32 s43, v41, 40
	v_readlane_b32 s44, v41, 41
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s16, v31
	v_mac_f32_e32 v19, s18, v30
	v_writelane_b32 v32, s16, 49
	v_writelane_b32 v32, s17, 50
	v_writelane_b32 v32, s18, 51
	v_writelane_b32 v32, s19, 52
	v_writelane_b32 v32, s20, 53
	v_writelane_b32 v32, s21, 54
	v_writelane_b32 v32, s22, 55
	v_writelane_b32 v32, s23, 56
	v_writelane_b32 v32, s24, 57
	v_writelane_b32 v32, s25, 58
	v_writelane_b32 v32, s26, 59
	v_writelane_b32 v32, s27, 60
	v_writelane_b32 v32, s28, 61
	v_writelane_b32 v32, s29, 62
	v_writelane_b32 v32, s30, 63
	v_writelane_b32 v36, s31, 0
	s_load_dwordx16 s[16:31], vcc, 0x2a0
	v_readlane_b32 s45, v41, 42
	v_readlane_b32 s46, v41, 43
	v_readlane_b32 s47, v41, 44
	v_readlane_b32 s48, v41, 45
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v20, s16, v31
	v_mac_f32_e32 v20, s18, v30
	v_writelane_b32 v36, s16, 1
	v_writelane_b32 v36, s17, 2
	v_writelane_b32 v36, s18, 3
	v_writelane_b32 v36, s19, 4
	v_writelane_b32 v36, s20, 5
	v_writelane_b32 v36, s21, 6
	v_writelane_b32 v36, s22, 7
	v_writelane_b32 v36, s23, 8
	v_writelane_b32 v36, s24, 9
	v_writelane_b32 v36, s25, 10
	v_writelane_b32 v36, s26, 11
	v_writelane_b32 v36, s27, 12
	v_writelane_b32 v36, s28, 13
	v_writelane_b32 v36, s29, 14
	v_writelane_b32 v36, s30, 15
	v_writelane_b32 v36, s31, 16
	s_load_dwordx16 s[16:31], vcc, 0x320
	v_readlane_b32 s49, v41, 46
	v_readlane_b32 s50, v41, 47
	v_readlane_b32 s51, v41, 48
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v21, s16, v31
	v_mac_f32_e32 v21, s18, v30
	v_writelane_b32 v36, s16, 17
	v_writelane_b32 v36, s17, 18
	v_writelane_b32 v36, s18, 19
	v_writelane_b32 v36, s19, 20
	v_writelane_b32 v36, s20, 21
	v_writelane_b32 v36, s21, 22
	v_writelane_b32 v36, s22, 23
	v_writelane_b32 v36, s23, 24
	v_writelane_b32 v36, s24, 25
	v_writelane_b32 v36, s25, 26
	v_writelane_b32 v36, s26, 27
	v_writelane_b32 v36, s27, 28
	v_writelane_b32 v36, s28, 29
	v_writelane_b32 v36, s29, 30
	v_writelane_b32 v36, s30, 31
	v_writelane_b32 v36, s31, 32
	v_writelane_b32 v36, s0, 33
	v_writelane_b32 v36, s1, 34
	v_writelane_b32 v36, s2, 35
	v_writelane_b32 v36, s3, 36
	v_writelane_b32 v36, s4, 37
	v_writelane_b32 v36, s5, 38
	v_writelane_b32 v36, s6, 39
	v_writelane_b32 v36, s7, 40
	v_writelane_b32 v36, s8, 41
	v_writelane_b32 v36, s9, 42
	v_writelane_b32 v36, s10, 43
	v_writelane_b32 v36, s11, 44
	v_writelane_b32 v36, s12, 45
	v_writelane_b32 v36, s13, 46
	v_writelane_b32 v36, s14, 47
	v_writelane_b32 v36, s15, 48
	v_writelane_b32 v36, s52, 49
	v_writelane_b32 v35, s67, 0
	v_writelane_b32 v35, s68, 1
	v_writelane_b32 v35, s69, 2
	v_writelane_b32 v35, s70, 3
	v_writelane_b32 v35, s71, 4
	v_writelane_b32 v35, s72, 5
	v_writelane_b32 v35, s73, 6
	v_writelane_b32 v35, s74, 7
	v_writelane_b32 v35, s75, 8
	v_writelane_b32 v35, s76, 9
	v_writelane_b32 v35, s77, 10
	s_load_dwordx16 s[16:31], vcc, 0x3a0
	v_writelane_b32 v35, s78, 11
	v_writelane_b32 v35, s79, 12
	v_writelane_b32 v35, s80, 13
	v_writelane_b32 v36, s53, 50
	v_writelane_b32 v35, s81, 14
	v_writelane_b32 v36, s54, 51
	v_writelane_b32 v35, s82, 15
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v31
	v_writelane_b32 v36, s55, 52
	v_writelane_b32 v35, s83, 16
	v_mac_f32_e32 v22, s18, v30
	v_writelane_b32 v36, s56, 53
	v_writelane_b32 v35, s16, 17
	v_writelane_b32 v36, s57, 54
	v_writelane_b32 v35, s17, 18
	v_writelane_b32 v36, s58, 55
	v_writelane_b32 v35, s18, 19
	v_writelane_b32 v36, s59, 56
	v_writelane_b32 v35, s19, 20
	v_writelane_b32 v36, s60, 57
	v_writelane_b32 v35, s20, 21
	v_writelane_b32 v36, s61, 58
	v_writelane_b32 v35, s21, 22
	v_mul_u32_u24_e32 v30, 27, v28
	v_writelane_b32 v36, s62, 59
	v_writelane_b32 v35, s22, 23
	v_cvt_f32_ubyte1_e32 v31, v30
	v_writelane_b32 v36, s63, 60
	v_writelane_b32 v35, s23, 24
	v_cvt_f32_ubyte3_e32 v30, v30
	v_mac_f32_e32 v16, s1, v31
	v_writelane_b32 v36, s64, 61
	v_writelane_b32 v35, s24, 25
	v_mac_f32_e32 v16, s3, v30
	v_writelane_b32 v36, s65, 62
	v_readlane_b32 s0, v32, 49
	v_writelane_b32 v35, s25, 26
	v_writelane_b32 v36, s66, 63
	v_readlane_b32 s1, v32, 50
	v_writelane_b32 v35, s26, 27
	v_readlane_b32 s2, v32, 51
	v_readlane_b32 s3, v32, 52
	v_readlane_b32 s4, v32, 53
	v_readlane_b32 s5, v32, 54
	v_readlane_b32 s6, v32, 55
	v_readlane_b32 s7, v32, 56
	v_readlane_b32 s8, v32, 57
	v_readlane_b32 s9, v32, 58
	v_readlane_b32 s10, v32, 59
	v_readlane_b32 s11, v32, 60
	v_readlane_b32 s12, v32, 61
	v_readlane_b32 s13, v32, 62
	v_readlane_b32 s14, v32, 63
	v_readlane_b32 s15, v36, 0
	v_mac_f32_e32 v19, s1, v31
	v_writelane_b32 v35, s27, 28
	v_mac_f32_e32 v19, s3, v30
	v_readlane_b32 s0, v36, 1
	v_writelane_b32 v35, s28, 29
	v_readlane_b32 s1, v36, 2
	v_writelane_b32 v35, s29, 30
	v_readlane_b32 s2, v36, 3
	v_readlane_b32 s3, v36, 4
	v_readlane_b32 s4, v36, 5
	v_readlane_b32 s5, v36, 6
	v_readlane_b32 s6, v36, 7
	v_readlane_b32 s7, v36, 8
	v_readlane_b32 s8, v36, 9
	v_readlane_b32 s9, v36, 10
	v_readlane_b32 s10, v36, 11
	v_readlane_b32 s11, v36, 12
	v_readlane_b32 s12, v36, 13
	v_readlane_b32 s13, v36, 14
	v_readlane_b32 s14, v36, 15
	v_readlane_b32 s15, v36, 16
	v_mac_f32_e32 v20, s1, v31
	v_writelane_b32 v35, s30, 31
	v_mac_f32_e32 v22, s17, v31
	v_mac_f32_e32 v20, s3, v30
	v_readlane_b32 s0, v36, 17
	v_writelane_b32 v35, s31, 32
	v_mac_f32_e32 v22, s19, v30
	s_load_dwordx16 s[16:31], vcc, 0xb0
	v_readlane_b32 s1, v36, 18
	v_mac_f32_e32 v15, s37, v31
	v_mac_f32_e32 v17, s53, v31
	v_mac_f32_e32 v18, s69, v31
	v_readlane_b32 s3, v36, 20
	v_mac_f32_e32 v21, s1, v31
	v_mac_f32_e32 v15, s39, v30
	v_mac_f32_e32 v17, s55, v30
	v_mac_f32_e32 v18, s71, v30
	v_mac_f32_e32 v21, s3, v30
	v_mul_u32_u24_e32 v30, 0x51, v29
	v_cvt_f32_ubyte1_e32 v31, v30
	v_cvt_f32_ubyte3_e32 v30, v30
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s16, v31
	v_mac_f32_e32 v16, s18, v30
	v_writelane_b32 v35, s16, 33
	v_writelane_b32 v35, s17, 34
	v_writelane_b32 v35, s18, 35
	v_writelane_b32 v35, s19, 36
	v_writelane_b32 v35, s20, 37
	v_writelane_b32 v35, s21, 38
	v_writelane_b32 v35, s22, 39
	v_writelane_b32 v35, s23, 40
	v_writelane_b32 v35, s24, 41
	v_writelane_b32 v35, s25, 42
	v_writelane_b32 v35, s26, 43
	v_writelane_b32 v35, s27, 44
	v_writelane_b32 v35, s28, 45
	v_writelane_b32 v35, s29, 46
	v_writelane_b32 v35, s30, 47
	v_writelane_b32 v35, s31, 48
	s_load_dwordx16 s[16:31], vcc, 0x130
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s6, v36, 23
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s16, v31
	v_mac_f32_e32 v17, s18, v30
	v_writelane_b32 v35, s16, 49
	v_writelane_b32 v35, s17, 50
	v_writelane_b32 v35, s18, 51
	v_writelane_b32 v35, s19, 52
	v_writelane_b32 v35, s20, 53
	v_writelane_b32 v35, s21, 54
	v_writelane_b32 v35, s22, 55
	v_writelane_b32 v35, s23, 56
	v_writelane_b32 v35, s24, 57
	v_writelane_b32 v35, s25, 58
	v_writelane_b32 v35, s26, 59
	v_writelane_b32 v35, s27, 60
	v_writelane_b32 v35, s28, 61
	v_writelane_b32 v35, s29, 62
	v_writelane_b32 v35, s30, 63
	v_writelane_b32 v33, s31, 0
	s_load_dwordx16 s[16:31], vcc, 0x1b0
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s16, v31
	s_mov_b64 s[66:67], s[30:31]
	v_mac_f32_e32 v18, s18, v30
	s_mov_b64 s[64:65], s[28:29]
	s_mov_b64 s[62:63], s[26:27]
	s_mov_b64 s[60:61], s[24:25]
	s_mov_b64 s[58:59], s[22:23]
	s_mov_b64 s[56:57], s[20:21]
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], vcc, 0x230
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s16, v31
	s_mov_b64 s[82:83], s[30:31]
	v_mac_f32_e32 v19, s18, v30
	s_mov_b64 s[80:81], s[28:29]
	s_mov_b64 s[78:79], s[26:27]
	s_mov_b64 s[76:77], s[24:25]
	s_mov_b64 s[74:75], s[22:23]
	s_mov_b64 s[72:73], s[20:21]
	s_mov_b32 s69, s17
	s_mov_b32 s71, s19
	s_load_dwordx16 s[16:31], vcc, 0x2b0
	v_readlane_b32 s15, v36, 32
	v_readlane_b32 s0, v41, 49
	v_readlane_b32 s2, v41, 51
	v_mac_f32_e32 v15, s0, v31
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v20, s16, v31
	v_mac_f32_e32 v20, s18, v30
	v_writelane_b32 v33, s16, 1
	v_writelane_b32 v33, s17, 2
	v_writelane_b32 v33, s18, 3
	v_writelane_b32 v33, s19, 4
	v_writelane_b32 v33, s20, 5
	v_writelane_b32 v33, s21, 6
	v_writelane_b32 v33, s22, 7
	v_writelane_b32 v33, s23, 8
	v_writelane_b32 v33, s24, 9
	v_writelane_b32 v33, s25, 10
	v_writelane_b32 v33, s26, 11
	v_writelane_b32 v33, s27, 12
	v_writelane_b32 v33, s28, 13
	v_writelane_b32 v33, s29, 14
	v_writelane_b32 v33, s30, 15
	v_writelane_b32 v33, s31, 16
	s_load_dwordx16 s[16:31], vcc, 0x330
	v_mac_f32_e32 v15, s2, v30
	v_readlane_b32 s1, v41, 50
	v_readlane_b32 s3, v41, 52
	v_readlane_b32 s4, v41, 53
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v21, s16, v31
	v_mac_f32_e32 v21, s18, v30
	v_writelane_b32 v33, s16, 17
	v_writelane_b32 v33, s17, 18
	v_writelane_b32 v33, s18, 19
	v_writelane_b32 v33, s19, 20
	v_writelane_b32 v33, s20, 21
	v_writelane_b32 v33, s21, 22
	v_writelane_b32 v33, s22, 23
	v_writelane_b32 v33, s23, 24
	v_writelane_b32 v33, s24, 25
	v_writelane_b32 v33, s25, 26
	v_writelane_b32 v33, s26, 27
	v_writelane_b32 v33, s27, 28
	v_writelane_b32 v33, s28, 29
	v_writelane_b32 v33, s29, 30
	v_writelane_b32 v33, s30, 31
	v_writelane_b32 v33, s31, 32
	s_load_dwordx16 s[16:31], vcc, 0x3b0
	v_readlane_b32 s5, v41, 54
	v_readlane_b32 s6, v41, 55
	v_readlane_b32 s7, v41, 56
	v_readlane_b32 s8, v41, 57
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v31
	v_mac_f32_e32 v22, s18, v30
	v_mul_u32_u24_e32 v30, 0x51, v28
	v_readlane_b32 s9, v41, 58
	v_readlane_b32 s10, v41, 59
	v_readlane_b32 s11, v41, 60
	v_readlane_b32 s12, v41, 61
	v_readlane_b32 s13, v41, 62
	v_readlane_b32 s14, v41, 63
	v_readlane_b32 s15, v38, 0
	v_cvt_f32_ubyte1_e32 v31, v30
	s_mov_b32 s39, s3
	v_mac_f32_e32 v15, s1, v31
	v_readlane_b32 s0, v35, 33
	v_readlane_b32 s1, v35, 34
	v_cvt_f32_ubyte3_e32 v30, v30
	v_readlane_b32 s2, v35, 35
	v_readlane_b32 s3, v35, 36
	v_readlane_b32 s4, v35, 37
	v_readlane_b32 s5, v35, 38
	v_readlane_b32 s6, v35, 39
	v_readlane_b32 s7, v35, 40
	v_readlane_b32 s8, v35, 41
	v_readlane_b32 s9, v35, 42
	v_readlane_b32 s10, v35, 43
	v_readlane_b32 s11, v35, 44
	v_readlane_b32 s12, v35, 45
	v_readlane_b32 s13, v35, 46
	v_readlane_b32 s14, v35, 47
	v_readlane_b32 s15, v35, 48
	v_mac_f32_e32 v16, s1, v31
	v_mac_f32_e32 v16, s3, v30
	v_readlane_b32 s0, v35, 49
	v_readlane_b32 s15, v33, 0
	v_writelane_b32 v33, s52, 33
	v_writelane_b32 v33, s53, 34
	v_writelane_b32 v33, s54, 35
	v_writelane_b32 v33, s55, 36
	v_writelane_b32 v33, s56, 37
	v_writelane_b32 v33, s57, 38
	v_writelane_b32 v33, s58, 39
	v_writelane_b32 v33, s59, 40
	v_writelane_b32 v33, s60, 41
	v_writelane_b32 v33, s61, 42
	v_writelane_b32 v33, s62, 43
	v_writelane_b32 v33, s63, 44
	v_writelane_b32 v33, s64, 45
	v_writelane_b32 v33, s65, 46
	v_writelane_b32 v33, s66, 47
	v_writelane_b32 v33, s67, 48
	v_writelane_b32 v33, s68, 49
	v_writelane_b32 v33, s69, 50
	v_writelane_b32 v33, s70, 51
	v_writelane_b32 v33, s71, 52
	v_writelane_b32 v33, s72, 53
	v_writelane_b32 v33, s73, 54
	v_writelane_b32 v33, s74, 55
	v_writelane_b32 v33, s75, 56
	v_writelane_b32 v33, s76, 57
	v_writelane_b32 v33, s77, 58
	v_writelane_b32 v33, s78, 59
	v_writelane_b32 v33, s79, 60
	v_writelane_b32 v33, s80, 61
	v_writelane_b32 v33, s81, 62
	v_readlane_b32 s1, v35, 50
	v_readlane_b32 s2, v35, 51
	v_readlane_b32 s3, v35, 52
	v_readlane_b32 s4, v35, 53
	v_readlane_b32 s5, v35, 54
	v_readlane_b32 s6, v35, 55
	v_readlane_b32 s7, v35, 56
	v_readlane_b32 s8, v35, 57
	v_readlane_b32 s9, v35, 58
	v_readlane_b32 s10, v35, 59
	v_readlane_b32 s11, v35, 60
	v_readlane_b32 s12, v35, 61
	v_readlane_b32 s13, v35, 62
	v_readlane_b32 s14, v35, 63
	v_writelane_b32 v33, s82, 63
	v_mac_f32_e32 v15, s39, v30
	s_mov_b32 s37, s1
	s_mov_b32 s39, s3
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_mac_f32_e32 v20, s1, v31
	v_mac_f32_e32 v20, s3, v30
	v_readlane_b32 s0, v33, 17
	v_readlane_b32 s1, v33, 18
	v_readlane_b32 s2, v33, 19
	v_readlane_b32 s3, v33, 20
	v_readlane_b32 s4, v33, 21
	v_readlane_b32 s5, v33, 22
	v_readlane_b32 s6, v33, 23
	v_readlane_b32 s7, v33, 24
	v_readlane_b32 s8, v33, 25
	v_readlane_b32 s9, v33, 26
	v_readlane_b32 s10, v33, 27
	v_readlane_b32 s11, v33, 28
	v_readlane_b32 s12, v33, 29
	v_readlane_b32 s13, v33, 30
	v_readlane_b32 s14, v33, 31
	v_readlane_b32 s15, v33, 32
	v_mac_f32_e32 v21, s1, v31
	v_mac_f32_e32 v21, s3, v30
	s_load_dwordx16 s[0:15], vcc, 0x40
	v_writelane_b32 v34, s83, 0
	v_writelane_b32 v34, s16, 1
	v_mac_f32_e32 v17, s37, v31
	v_mac_f32_e32 v18, s53, v31
	v_mac_f32_e32 v19, s69, v31
	v_writelane_b32 v34, s17, 2
	v_mac_f32_e32 v22, s17, v31
	v_mul_u32_u24_e32 v29, 0xf3, v29
	v_mac_f32_e32 v17, s39, v30
	v_mac_f32_e32 v18, s55, v30
	v_mac_f32_e32 v19, s71, v30
	v_writelane_b32 v34, s18, 3
	v_mac_f32_e32 v22, s19, v30
	v_cvt_f32_ubyte1_e32 v30, v29
	v_writelane_b32 v34, s19, 4
	v_cvt_f32_ubyte3_e32 v29, v29
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v15, s0, v30
	s_mov_b64 s[50:51], s[14:15]
	v_writelane_b32 v34, s20, 5
	v_mac_f32_e32 v15, s2, v29
	s_mov_b64 s[48:49], s[12:13]
	s_mov_b64 s[46:47], s[10:11]
	s_mov_b64 s[44:45], s[8:9]
	s_mov_b64 s[42:43], s[6:7]
	s_mov_b64 s[40:41], s[4:5]
	s_mov_b32 s37, s1
	s_mov_b32 s39, s3
	s_load_dwordx16 s[0:15], vcc, 0xc0
	v_writelane_b32 v34, s21, 6
	v_writelane_b32 v34, s22, 7
	v_writelane_b32 v34, s23, 8
	v_writelane_b32 v34, s24, 9
	v_writelane_b32 v34, s25, 10
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s0, v30
	s_mov_b64 s[82:83], s[14:15]
	v_writelane_b32 v34, s26, 11
	v_mac_f32_e32 v16, s2, v29
	s_mov_b64 s[80:81], s[12:13]
	s_mov_b64 s[78:79], s[10:11]
	s_mov_b64 s[76:77], s[8:9]
	s_mov_b64 s[74:75], s[6:7]
	s_mov_b64 s[72:73], s[4:5]
	s_mov_b32 s69, s1
	s_mov_b32 s71, s3
	s_load_dwordx16 s[0:15], vcc, 0x140
	v_writelane_b32 v34, s27, 12
	v_writelane_b32 v34, s28, 13
	v_writelane_b32 v34, s29, 14
	v_writelane_b32 v34, s30, 15
	v_writelane_b32 v34, s31, 16
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s0, v30
	v_mac_f32_e32 v17, s2, v29
	v_writelane_b32 v34, s0, 17
	v_writelane_b32 v34, s1, 18
	v_writelane_b32 v34, s2, 19
	v_writelane_b32 v34, s3, 20
	v_writelane_b32 v34, s4, 21
	v_writelane_b32 v34, s5, 22
	v_writelane_b32 v34, s6, 23
	v_writelane_b32 v34, s7, 24
	v_writelane_b32 v34, s8, 25
	v_writelane_b32 v34, s9, 26
	v_writelane_b32 v34, s10, 27
	v_writelane_b32 v34, s11, 28
	v_writelane_b32 v34, s12, 29
	v_writelane_b32 v34, s13, 30
	v_writelane_b32 v34, s14, 31
	v_writelane_b32 v34, s15, 32
	s_load_dwordx16 s[0:15], vcc, 0x1c0
                                        ; implicit-def: $vgpr41 : SGPR spill to VGPR lane
	v_mul_u32_u24_e32 v28, 0xf3, v28
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s0, v30
	s_mov_b64 s[66:67], s[14:15]
	v_mac_f32_e32 v18, s2, v29
	s_mov_b64 s[64:65], s[12:13]
	s_mov_b64 s[62:63], s[10:11]
	s_mov_b64 s[60:61], s[8:9]
	s_mov_b64 s[58:59], s[6:7]
	s_mov_b64 s[56:57], s[4:5]
	s_mov_b32 s53, s1
	s_mov_b32 s55, s3
	s_load_dwordx16 s[0:15], vcc, 0x240
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s0, v30
	s_mov_b64 s[30:31], s[14:15]
	v_mac_f32_e32 v19, s2, v29
	s_mov_b64 s[28:29], s[12:13]
	s_mov_b64 s[26:27], s[10:11]
	s_mov_b64 s[24:25], s[8:9]
	s_mov_b64 s[22:23], s[6:7]
	s_mov_b64 s[20:21], s[4:5]
	s_mov_b32 s17, s1
	s_mov_b32 s19, s3
	s_load_dwordx16 s[0:15], vcc, 0x2c0
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v20, s0, v30
	v_mac_f32_e32 v20, s2, v29
	v_writelane_b32 v34, s0, 33
	v_writelane_b32 v34, s1, 34
	v_writelane_b32 v34, s2, 35
	v_writelane_b32 v34, s3, 36
	v_writelane_b32 v34, s4, 37
	v_writelane_b32 v34, s5, 38
	v_writelane_b32 v34, s6, 39
	v_writelane_b32 v34, s7, 40
	v_writelane_b32 v34, s8, 41
	v_writelane_b32 v34, s9, 42
	v_writelane_b32 v34, s10, 43
	v_writelane_b32 v34, s11, 44
	v_writelane_b32 v34, s12, 45
	v_writelane_b32 v34, s13, 46
	v_writelane_b32 v34, s14, 47
	v_writelane_b32 v34, s15, 48
	s_load_dwordx16 s[0:15], vcc, 0x340
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v21, s0, v30
	v_mac_f32_e32 v21, s2, v29
	v_writelane_b32 v34, s0, 49
	v_writelane_b32 v34, s1, 50
	v_writelane_b32 v34, s2, 51
	v_writelane_b32 v34, s3, 52
	v_writelane_b32 v34, s4, 53
	v_writelane_b32 v34, s5, 54
	v_writelane_b32 v34, s6, 55
	v_writelane_b32 v34, s7, 56
	v_writelane_b32 v34, s8, 57
	v_writelane_b32 v34, s9, 58
	v_writelane_b32 v34, s10, 59
	v_writelane_b32 v34, s11, 60
	v_writelane_b32 v34, s12, 61
	v_writelane_b32 v34, s13, 62
	v_writelane_b32 v34, s14, 63
	v_writelane_b32 v41, s15, 0
	s_load_dwordx16 s[0:15], vcc, 0x3c0
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s0, v30
	v_mac_f32_e32 v22, s2, v29
	v_writelane_b32 v41, s0, 1
	v_writelane_b32 v41, s1, 2
	v_writelane_b32 v41, s2, 3
	v_writelane_b32 v41, s3, 4
	v_writelane_b32 v41, s4, 5
	v_writelane_b32 v41, s5, 6
	v_writelane_b32 v41, s6, 7
	v_writelane_b32 v41, s7, 8
	v_writelane_b32 v41, s8, 9
	v_writelane_b32 v41, s9, 10
	v_writelane_b32 v41, s10, 11
	v_writelane_b32 v41, s11, 12
	v_writelane_b32 v41, s12, 13
	v_writelane_b32 v41, s13, 14
	v_writelane_b32 v41, s14, 15
	v_writelane_b32 v41, s15, 16
	v_writelane_b32 v41, s36, 17
	v_writelane_b32 v41, s37, 18
	v_writelane_b32 v41, s38, 19
	v_writelane_b32 v41, s39, 20
	v_writelane_b32 v41, s40, 21
	v_writelane_b32 v41, s41, 22
	v_writelane_b32 v41, s42, 23
	v_writelane_b32 v41, s43, 24
	v_writelane_b32 v41, s44, 25
	v_writelane_b32 v41, s45, 26
	v_writelane_b32 v41, s46, 27
	v_writelane_b32 v41, s47, 28
	v_writelane_b32 v41, s48, 29
	v_writelane_b32 v41, s49, 30
	v_writelane_b32 v41, s50, 31
	v_writelane_b32 v41, s51, 32
	v_writelane_b32 v41, s68, 33
	v_writelane_b32 v41, s69, 34
	v_writelane_b32 v41, s70, 35
	v_writelane_b32 v41, s71, 36
	v_writelane_b32 v41, s72, 37
	v_writelane_b32 v41, s73, 38
	v_writelane_b32 v41, s74, 39
	v_writelane_b32 v41, s75, 40
	v_writelane_b32 v41, s76, 41
	v_writelane_b32 v41, s77, 42
	v_writelane_b32 v41, s78, 43
	v_writelane_b32 v41, s79, 44
	v_writelane_b32 v41, s80, 45
	v_writelane_b32 v41, s81, 46
	v_writelane_b32 v41, s82, 47
	v_writelane_b32 v41, s83, 48
	v_writelane_b32 v41, s52, 49
	v_writelane_b32 v39, s67, 0
	v_writelane_b32 v39, s16, 1
	v_writelane_b32 v39, s17, 2
	v_writelane_b32 v41, s53, 50
	v_writelane_b32 v39, s18, 3
	v_writelane_b32 v41, s54, 51
	v_writelane_b32 v39, s19, 4
	v_writelane_b32 v41, s55, 52
	v_writelane_b32 v39, s20, 5
	v_writelane_b32 v41, s56, 53
	v_writelane_b32 v39, s21, 6
	v_writelane_b32 v41, s57, 54
	v_writelane_b32 v39, s22, 7
	v_writelane_b32 v41, s58, 55
	v_writelane_b32 v39, s23, 8
	v_writelane_b32 v41, s59, 56
	v_writelane_b32 v39, s24, 9
	v_writelane_b32 v41, s60, 57
	v_writelane_b32 v39, s25, 10
	v_writelane_b32 v41, s61, 58
	v_writelane_b32 v39, s26, 11
	v_writelane_b32 v41, s62, 59
	v_writelane_b32 v39, s27, 12
	v_readlane_b32 s0, v34, 17
	v_writelane_b32 v41, s63, 60
	v_writelane_b32 v39, s28, 13
	v_cvt_f32_ubyte1_e32 v29, v28
	v_readlane_b32 s1, v34, 18
	v_writelane_b32 v41, s64, 61
	v_writelane_b32 v39, s29, 14
	v_cvt_f32_ubyte3_e32 v28, v28
	v_mac_f32_e32 v15, s37, v29
	v_mac_f32_e32 v16, s69, v29
	v_readlane_b32 s3, v34, 20
	v_readlane_b32 s8, v34, 25
	v_readlane_b32 s9, v34, 26
	v_mac_f32_e32 v17, s1, v29
	v_writelane_b32 v41, s65, 62
	v_mac_f32_e32 v18, s53, v29
	v_writelane_b32 v39, s30, 15
	v_mac_f32_e32 v15, s39, v28
	v_mac_f32_e32 v16, s71, v28
	v_readlane_b32 s2, v34, 19
	v_readlane_b32 s4, v34, 21
	v_readlane_b32 s5, v34, 22
	v_readlane_b32 s6, v34, 23
	v_readlane_b32 s7, v34, 24
	v_readlane_b32 s10, v34, 27
	v_readlane_b32 s11, v34, 28
	v_readlane_b32 s12, v34, 29
	v_readlane_b32 s13, v34, 30
	v_readlane_b32 s14, v34, 31
	v_readlane_b32 s15, v34, 32
	v_mac_f32_e32 v17, s3, v28
	v_writelane_b32 v41, s66, 63
	v_mac_f32_e32 v18, s55, v28
	v_writelane_b32 v39, s31, 16
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v39, off, s[96:99], 0 offset:8 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v20, s1, v29
	v_mac_f32_e32 v20, s3, v28
	v_readlane_b32 s0, v34, 49
	v_readlane_b32 s1, v34, 50
	v_readlane_b32 s2, v34, 51
	v_readlane_b32 s3, v34, 52
	v_readlane_b32 s4, v34, 53
	v_readlane_b32 s5, v34, 54
	v_readlane_b32 s6, v34, 55
	v_readlane_b32 s7, v34, 56
	v_readlane_b32 s8, v34, 57
	v_readlane_b32 s9, v34, 58
	v_readlane_b32 s10, v34, 59
	v_readlane_b32 s11, v34, 60
	v_readlane_b32 s12, v34, 61
	v_readlane_b32 s13, v34, 62
	v_readlane_b32 s14, v34, 63
	v_readlane_b32 s15, v41, 0
	v_mac_f32_e32 v21, s1, v29
	v_mac_f32_e32 v21, s3, v28
	v_readlane_b32 s0, v41, 1
	v_readlane_b32 s1, v41, 2
	v_mac_f32_e32 v19, s17, v29
	v_readlane_b32 s3, v41, 4
	v_mac_f32_e32 v22, s1, v29
	v_mac_f32_e32 v19, s19, v28
	v_readlane_b32 s2, v41, 3
	v_readlane_b32 s4, v41, 5
	v_readlane_b32 s5, v41, 6
	v_readlane_b32 s6, v41, 7
	v_readlane_b32 s7, v41, 8
	v_readlane_b32 s8, v41, 9
	v_readlane_b32 s9, v41, 10
	v_readlane_b32 s10, v41, 11
	v_readlane_b32 s11, v41, 12
	v_readlane_b32 s12, v41, 13
	v_readlane_b32 s13, v41, 14
	v_readlane_b32 s14, v41, 15
	v_readlane_b32 s15, v41, 16
	v_mac_f32_e32 v22, s3, v28
	s_waitcnt vmcnt(7)
	v_and_b32_e32 v28, 0xff00ff, v27
	v_mul_u32_u24_e32 v29, 3, v28
	v_readlane_b32 s0, v38, 49
	v_cvt_f32_ubyte1_e32 v30, v29
	v_readlane_b32 s4, v38, 53
	v_cvt_f32_ubyte3_e32 v29, v29
	v_readlane_b32 s1, v38, 50
	v_readlane_b32 s2, v38, 51
	v_readlane_b32 s3, v38, 52
	v_readlane_b32 s5, v38, 54
	v_readlane_b32 s6, v38, 55
	v_readlane_b32 s7, v38, 56
	v_readlane_b32 s8, v38, 57
	v_readlane_b32 s9, v38, 58
	v_readlane_b32 s10, v38, 59
	v_readlane_b32 s11, v38, 60
	v_readlane_b32 s12, v38, 61
	v_readlane_b32 s13, v38, 62
	v_readlane_b32 s14, v38, 63
	v_readlane_b32 s15, v40, 0
	v_mac_f32_e32 v15, s4, v30
	v_mac_f32_e32 v15, s6, v29
	s_mov_b32 s21, s5
	s_mov_b32 s23, s7
	v_readlane_b32 s0, v40, 17
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	v_mac_f32_e32 v17, s4, v30
	v_mac_f32_e32 v17, s6, v29
	v_readlane_b32 s0, v40, 33
	v_readlane_b32 s4, v40, 37
	v_readlane_b32 s1, v40, 34
	v_readlane_b32 s2, v40, 35
	v_readlane_b32 s3, v40, 36
	v_readlane_b32 s5, v40, 38
	v_readlane_b32 s6, v40, 39
	v_readlane_b32 s7, v40, 40
	v_readlane_b32 s8, v40, 41
	v_readlane_b32 s9, v40, 42
	v_readlane_b32 s10, v40, 43
	v_readlane_b32 s11, v40, 44
	v_readlane_b32 s12, v40, 45
	v_readlane_b32 s13, v40, 46
	v_readlane_b32 s14, v40, 47
	v_readlane_b32 s15, v40, 48
	v_mac_f32_e32 v18, s4, v30
	v_mac_f32_e32 v18, s6, v29
	s_mov_b32 s69, s5
	s_mov_b32 s71, s7
	v_readlane_b32 s0, v38, 1
	v_readlane_b32 s4, v38, 5
	v_readlane_b32 s1, v38, 2
	v_readlane_b32 s2, v38, 3
	v_readlane_b32 s3, v38, 4
	v_readlane_b32 s5, v38, 6
	v_readlane_b32 s6, v38, 7
	v_readlane_b32 s7, v38, 8
	v_readlane_b32 s8, v38, 9
	v_readlane_b32 s9, v38, 10
	v_readlane_b32 s10, v38, 11
	v_readlane_b32 s11, v38, 12
	v_readlane_b32 s12, v38, 13
	v_readlane_b32 s13, v38, 14
	v_readlane_b32 s14, v38, 15
	v_readlane_b32 s15, v38, 16
	v_mac_f32_e32 v19, s4, v30
	v_mac_f32_e32 v19, s6, v29
	s_mov_b32 s81, s5
	s_mov_b32 s83, s7
	v_readlane_b32 s0, v38, 17
	v_readlane_b32 s4, v38, 21
	v_readlane_b32 s1, v38, 18
	v_readlane_b32 s2, v38, 19
	v_readlane_b32 s3, v38, 20
	v_readlane_b32 s5, v38, 22
	v_readlane_b32 s6, v38, 23
	v_readlane_b32 s7, v38, 24
	v_readlane_b32 s8, v38, 25
	v_readlane_b32 s9, v38, 26
	v_readlane_b32 s10, v38, 27
	v_readlane_b32 s11, v38, 28
	v_readlane_b32 s12, v38, 29
	v_readlane_b32 s13, v38, 30
	v_readlane_b32 s14, v38, 31
	v_readlane_b32 s15, v38, 32
	v_mac_f32_e32 v20, s4, v30
	v_mac_f32_e32 v20, s6, v29
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v38, 33
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s1, v38, 34
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s3, v38, 36
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_readlane_b32 s12, v38, 45
	v_readlane_b32 s13, v38, 46
	v_readlane_b32 s14, v38, 47
	v_readlane_b32 s15, v38, 48
	v_mac_f32_e32 v21, s4, v30
	v_readlane_b32 s52, v40, 1
	v_mac_f32_e32 v21, s6, v29
	v_readlane_b32 s0, v40, 49
	v_lshrrev_b32_e32 v27, 8, v27
	v_readlane_b32 s56, v40, 5
	v_readlane_b32 s4, v40, 53
	v_and_b32_e32 v27, 0xff00ff, v27
	v_readlane_b32 s58, v40, 7
	v_mac_f32_e32 v16, s56, v30
	v_readlane_b32 s6, v40, 55
	v_mac_f32_e32 v22, s4, v30
	v_mac_f32_e32 v16, s58, v29
	v_readlane_b32 s5, v40, 54
	v_mac_f32_e32 v22, s6, v29
	v_mul_u32_u24_e32 v29, 3, v27
	v_readlane_b32 s7, v40, 56
	v_cvt_f32_ubyte1_e32 v30, v29
	s_mov_b32 s5, s21
	v_readlane_b32 s1, v40, 50
	v_readlane_b32 s2, v40, 51
	v_readlane_b32 s3, v40, 52
	v_readlane_b32 s8, v40, 57
	v_readlane_b32 s9, v40, 58
	v_readlane_b32 s10, v40, 59
	v_readlane_b32 s11, v40, 60
	v_readlane_b32 s12, v40, 61
	v_readlane_b32 s13, v40, 62
	v_readlane_b32 s14, v40, 63
	v_readlane_b32 s15, v37, 0
	v_cvt_f32_ubyte3_e32 v29, v29
	s_mov_b32 s7, s23
	v_mac_f32_e32 v15, s5, v30
	v_mac_f32_e32 v15, s7, v29
	v_readlane_b32 s0, v40, 17
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	s_mov_b32 s17, s5
	s_mov_b32 s19, s7
	v_readlane_b32 s0, v38, 33
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s1, v38, 34
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s3, v38, 36
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_readlane_b32 s12, v38, 45
	v_readlane_b32 s13, v38, 46
	v_readlane_b32 s14, v38, 47
	v_readlane_b32 s15, v38, 48
	v_mac_f32_e32 v21, s5, v30
	v_mac_f32_e32 v21, s7, v29
	v_readlane_b32 s0, v40, 49
	v_readlane_b32 s57, v40, 6
	v_readlane_b32 s5, v40, 54
	v_readlane_b32 s59, v40, 8
	v_mac_f32_e32 v16, s57, v30
	v_mac_f32_e32 v17, s17, v30
	v_mac_f32_e32 v18, s69, v30
	v_mac_f32_e32 v19, s81, v30
	v_mac_f32_e32 v20, s41, v30
	v_readlane_b32 s7, v40, 56
	v_mac_f32_e32 v22, s5, v30
	v_mac_f32_e32 v16, s59, v29
	v_mac_f32_e32 v17, s19, v29
	v_mac_f32_e32 v18, s71, v29
	v_mac_f32_e32 v19, s83, v29
	v_mac_f32_e32 v20, s43, v29
	v_readlane_b32 s8, v40, 57
	v_readlane_b32 s9, v40, 58
	v_mac_f32_e32 v22, s7, v29
	v_mul_u32_u24_e32 v29, 9, v28
	v_readlane_b32 s53, v40, 2
	v_readlane_b32 s54, v40, 3
	v_readlane_b32 s55, v40, 4
	v_readlane_b32 s60, v40, 9
	v_readlane_b32 s61, v40, 10
	v_readlane_b32 s62, v40, 11
	v_readlane_b32 s63, v40, 12
	v_readlane_b32 s64, v40, 13
	v_readlane_b32 s65, v40, 14
	v_readlane_b32 s66, v40, 15
	v_readlane_b32 s67, v40, 16
	v_readlane_b32 s1, v40, 50
	v_readlane_b32 s2, v40, 51
	v_readlane_b32 s3, v40, 52
	v_readlane_b32 s4, v40, 53
	v_readlane_b32 s6, v40, 55
	v_readlane_b32 s10, v40, 59
	v_readlane_b32 s11, v40, 60
	v_readlane_b32 s12, v40, 61
	v_readlane_b32 s13, v40, 62
	v_readlane_b32 s14, v40, 63
	v_readlane_b32 s15, v37, 0
	v_cvt_f32_ubyte1_e32 v30, v29
	v_cvt_f32_ubyte3_e32 v29, v29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v39, 17
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v39, 18
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v39, 19
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v39, 20
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v39, 21
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v39, 22
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v39, 23
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v39, 24
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v39, 25
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v39, 26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v39, 27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v39, 28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v39, 29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v39, 30
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v39, 31
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v39, 32
	v_mac_f32_e32 v15, s4, v30
	v_mac_f32_e32 v15, s6, v29
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v37, 49
	v_readlane_b32 s4, v37, 53
	v_readlane_b32 s1, v37, 50
	v_readlane_b32 s2, v37, 51
	v_readlane_b32 s3, v37, 52
	v_readlane_b32 s5, v37, 54
	v_readlane_b32 s6, v37, 55
	v_readlane_b32 s7, v37, 56
	v_readlane_b32 s8, v37, 57
	v_readlane_b32 s9, v37, 58
	v_readlane_b32 s10, v37, 59
	v_readlane_b32 s11, v37, 60
	v_readlane_b32 s12, v37, 61
	v_readlane_b32 s13, v37, 62
	v_readlane_b32 s14, v37, 63
	v_readlane_b32 s15, v32, 0
	v_mac_f32_e32 v16, s4, v30
	v_mac_f32_e32 v16, s6, v29
	s_mov_b32 s17, s5
	s_mov_b32 s19, s7
	v_readlane_b32 s0, v32, 1
	v_readlane_b32 s4, v32, 5
	v_readlane_b32 s1, v32, 2
	v_readlane_b32 s2, v32, 3
	v_readlane_b32 s3, v32, 4
	v_readlane_b32 s5, v32, 6
	v_readlane_b32 s6, v32, 7
	v_readlane_b32 s7, v32, 8
	v_readlane_b32 s8, v32, 9
	v_readlane_b32 s9, v32, 10
	v_readlane_b32 s10, v32, 11
	v_readlane_b32 s11, v32, 12
	v_readlane_b32 s12, v32, 13
	v_readlane_b32 s13, v32, 14
	v_readlane_b32 s14, v32, 15
	v_readlane_b32 s15, v32, 16
	v_mac_f32_e32 v17, s4, v30
	v_mac_f32_e32 v17, s6, v29
	v_readlane_b32 s0, v32, 17
	v_readlane_b32 s4, v32, 21
	v_readlane_b32 s1, v32, 18
	v_readlane_b32 s2, v32, 19
	v_readlane_b32 s3, v32, 20
	v_readlane_b32 s5, v32, 22
	v_readlane_b32 s6, v32, 23
	v_readlane_b32 s7, v32, 24
	v_readlane_b32 s8, v32, 25
	v_readlane_b32 s9, v32, 26
	v_readlane_b32 s10, v32, 27
	v_readlane_b32 s11, v32, 28
	v_readlane_b32 s12, v32, 29
	v_readlane_b32 s13, v32, 30
	v_readlane_b32 s14, v32, 31
	v_readlane_b32 s15, v32, 32
	v_mac_f32_e32 v18, s4, v30
	v_mac_f32_e32 v18, s6, v29
	s_mov_b32 s53, s5
	s_mov_b32 s55, s7
	v_readlane_b32 s0, v37, 1
	v_readlane_b32 s4, v37, 5
	v_readlane_b32 s1, v37, 2
	v_readlane_b32 s2, v37, 3
	v_readlane_b32 s3, v37, 4
	v_readlane_b32 s5, v37, 6
	v_readlane_b32 s6, v37, 7
	v_readlane_b32 s7, v37, 8
	v_readlane_b32 s8, v37, 9
	v_readlane_b32 s9, v37, 10
	v_readlane_b32 s10, v37, 11
	v_readlane_b32 s11, v37, 12
	v_readlane_b32 s12, v37, 13
	v_readlane_b32 s13, v37, 14
	v_readlane_b32 s14, v37, 15
	v_readlane_b32 s15, v37, 16
	v_mac_f32_e32 v19, s4, v30
	v_mac_f32_e32 v19, s6, v29
	s_mov_b32 s65, s5
	s_mov_b32 s67, s7
	v_readlane_b32 s0, v37, 17
	v_readlane_b32 s4, v37, 21
	v_readlane_b32 s1, v37, 18
	v_readlane_b32 s2, v37, 19
	v_readlane_b32 s3, v37, 20
	v_readlane_b32 s5, v37, 22
	v_readlane_b32 s6, v37, 23
	v_readlane_b32 s7, v37, 24
	v_readlane_b32 s8, v37, 25
	v_readlane_b32 s9, v37, 26
	v_readlane_b32 s10, v37, 27
	v_readlane_b32 s11, v37, 28
	v_readlane_b32 s12, v37, 29
	v_readlane_b32 s13, v37, 30
	v_readlane_b32 s14, v37, 31
	v_readlane_b32 s15, v37, 32
	v_mac_f32_e32 v20, s4, v30
	v_mac_f32_e32 v20, s6, v29
	s_mov_b32 s77, s5
	s_mov_b32 s79, s7
	v_readlane_b32 s0, v37, 33
	v_readlane_b32 s4, v37, 37
	v_readlane_b32 s1, v37, 34
	v_readlane_b32 s2, v37, 35
	v_readlane_b32 s3, v37, 36
	v_readlane_b32 s5, v37, 38
	v_readlane_b32 s6, v37, 39
	v_readlane_b32 s7, v37, 40
	v_readlane_b32 s8, v37, 41
	v_readlane_b32 s9, v37, 42
	v_readlane_b32 s10, v37, 43
	v_readlane_b32 s11, v37, 44
	v_readlane_b32 s12, v37, 45
	v_readlane_b32 s13, v37, 46
	v_readlane_b32 s14, v37, 47
	v_readlane_b32 s15, v37, 48
	v_mac_f32_e32 v21, s4, v30
	v_mac_f32_e32 v21, s6, v29
	v_readlane_b32 s0, v32, 33
	v_readlane_b32 s4, v32, 37
	v_readlane_b32 s6, v32, 39
	v_mac_f32_e32 v22, s4, v30
	v_readlane_b32 s5, v32, 38
	v_mac_f32_e32 v22, s6, v29
	v_mul_u32_u24_e32 v29, 9, v27
	v_readlane_b32 s7, v32, 40
	v_cvt_f32_ubyte1_e32 v30, v29
	s_mov_b32 s5, s41
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s3, v32, 36
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s9, v32, 42
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s12, v32, 45
	v_readlane_b32 s13, v32, 46
	v_readlane_b32 s14, v32, 47
	v_readlane_b32 s15, v32, 48
	v_cvt_f32_ubyte3_e32 v29, v29
	s_mov_b32 s7, s43
	v_mac_f32_e32 v15, s5, v30
	v_mac_f32_e32 v15, s7, v29
	v_readlane_b32 s0, v32, 1
	v_readlane_b32 s1, v32, 2
	v_readlane_b32 s2, v32, 3
	v_readlane_b32 s3, v32, 4
	v_readlane_b32 s4, v32, 5
	v_readlane_b32 s5, v32, 6
	v_readlane_b32 s6, v32, 7
	v_readlane_b32 s7, v32, 8
	v_readlane_b32 s8, v32, 9
	v_readlane_b32 s9, v32, 10
	v_readlane_b32 s10, v32, 11
	v_readlane_b32 s11, v32, 12
	v_readlane_b32 s12, v32, 13
	v_readlane_b32 s13, v32, 14
	v_readlane_b32 s14, v32, 15
	v_readlane_b32 s15, v32, 16
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v37, 33
	v_readlane_b32 s5, v37, 38
	v_readlane_b32 s1, v37, 34
	v_readlane_b32 s2, v37, 35
	v_readlane_b32 s3, v37, 36
	v_readlane_b32 s4, v37, 37
	v_readlane_b32 s6, v37, 39
	v_readlane_b32 s7, v37, 40
	v_readlane_b32 s8, v37, 41
	v_readlane_b32 s9, v37, 42
	v_readlane_b32 s10, v37, 43
	v_readlane_b32 s11, v37, 44
	v_readlane_b32 s12, v37, 45
	v_readlane_b32 s13, v37, 46
	v_readlane_b32 s14, v37, 47
	v_readlane_b32 s15, v37, 48
	v_mac_f32_e32 v21, s5, v30
	v_mac_f32_e32 v21, s7, v29
	v_readlane_b32 s0, v32, 33
	v_readlane_b32 s5, v32, 38
	v_mac_f32_e32 v16, s17, v30
	v_mac_f32_e32 v17, s41, v30
	v_mac_f32_e32 v18, s53, v30
	v_mac_f32_e32 v19, s65, v30
	v_mac_f32_e32 v20, s77, v30
	v_readlane_b32 s7, v32, 40
	v_mac_f32_e32 v22, s5, v30
	v_mac_f32_e32 v16, s19, v29
	v_mac_f32_e32 v17, s43, v29
	v_mac_f32_e32 v18, s55, v29
	v_mac_f32_e32 v19, s67, v29
	v_mac_f32_e32 v20, s79, v29
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s9, v32, 42
	v_mac_f32_e32 v22, s7, v29
	v_mul_u32_u24_e32 v29, 27, v28
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s3, v32, 36
	v_readlane_b32 s4, v32, 37
	v_readlane_b32 s6, v32, 39
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s12, v32, 45
	v_readlane_b32 s13, v32, 46
	v_readlane_b32 s14, v32, 47
	v_readlane_b32 s15, v32, 48
	v_cvt_f32_ubyte1_e32 v30, v29
	v_cvt_f32_ubyte3_e32 v29, v29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v39, 33
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v39, 34
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v39, 35
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v39, 36
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v39, 37
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v39, 38
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v39, 39
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v39, 40
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v39, 41
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v39, 42
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v39, 43
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v39, 44
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v39, 45
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v39, 46
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v39, 47
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v39, 48
	v_mac_f32_e32 v15, s4, v30
	v_mac_f32_e32 v15, s6, v29
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v36, 33
	v_readlane_b32 s4, v36, 37
	v_readlane_b32 s1, v36, 34
	v_readlane_b32 s2, v36, 35
	v_readlane_b32 s3, v36, 36
	v_readlane_b32 s5, v36, 38
	v_readlane_b32 s6, v36, 39
	v_readlane_b32 s7, v36, 40
	v_readlane_b32 s8, v36, 41
	v_readlane_b32 s9, v36, 42
	v_readlane_b32 s10, v36, 43
	v_readlane_b32 s11, v36, 44
	v_readlane_b32 s12, v36, 45
	v_readlane_b32 s13, v36, 46
	v_readlane_b32 s14, v36, 47
	v_readlane_b32 s15, v36, 48
	v_mac_f32_e32 v16, s4, v30
	v_mac_f32_e32 v16, s6, v29
	s_mov_b32 s17, s5
	s_mov_b32 s19, s7
	v_readlane_b32 s0, v36, 49
	v_readlane_b32 s4, v36, 53
	v_readlane_b32 s1, v36, 50
	v_readlane_b32 s2, v36, 51
	v_readlane_b32 s3, v36, 52
	v_readlane_b32 s5, v36, 54
	v_readlane_b32 s6, v36, 55
	v_readlane_b32 s7, v36, 56
	v_readlane_b32 s8, v36, 57
	v_readlane_b32 s9, v36, 58
	v_readlane_b32 s10, v36, 59
	v_readlane_b32 s11, v36, 60
	v_readlane_b32 s12, v36, 61
	v_readlane_b32 s13, v36, 62
	v_readlane_b32 s14, v36, 63
	v_readlane_b32 s15, v35, 0
	v_mac_f32_e32 v17, s4, v30
	v_mac_f32_e32 v17, s6, v29
	v_readlane_b32 s0, v35, 1
	v_readlane_b32 s4, v35, 5
	v_readlane_b32 s1, v35, 2
	v_readlane_b32 s2, v35, 3
	v_readlane_b32 s3, v35, 4
	v_readlane_b32 s5, v35, 6
	v_readlane_b32 s6, v35, 7
	v_readlane_b32 s7, v35, 8
	v_readlane_b32 s8, v35, 9
	v_readlane_b32 s9, v35, 10
	v_readlane_b32 s10, v35, 11
	v_readlane_b32 s11, v35, 12
	v_readlane_b32 s12, v35, 13
	v_readlane_b32 s13, v35, 14
	v_readlane_b32 s14, v35, 15
	v_readlane_b32 s15, v35, 16
	v_mac_f32_e32 v18, s4, v30
	v_mac_f32_e32 v18, s6, v29
	s_mov_b32 s53, s5
	s_mov_b32 s55, s7
	v_readlane_b32 s0, v32, 49
	v_readlane_b32 s4, v32, 53
	v_readlane_b32 s1, v32, 50
	v_readlane_b32 s2, v32, 51
	v_readlane_b32 s3, v32, 52
	v_readlane_b32 s5, v32, 54
	v_readlane_b32 s6, v32, 55
	v_readlane_b32 s7, v32, 56
	v_readlane_b32 s8, v32, 57
	v_readlane_b32 s9, v32, 58
	v_readlane_b32 s10, v32, 59
	v_readlane_b32 s11, v32, 60
	v_readlane_b32 s12, v32, 61
	v_readlane_b32 s13, v32, 62
	v_readlane_b32 s14, v32, 63
	v_readlane_b32 s15, v36, 0
	v_mac_f32_e32 v19, s4, v30
	v_mac_f32_e32 v19, s6, v29
	s_mov_b32 s65, s5
	s_mov_b32 s67, s7
	v_readlane_b32 s0, v36, 1
	v_readlane_b32 s4, v36, 5
	v_readlane_b32 s1, v36, 2
	v_readlane_b32 s2, v36, 3
	v_readlane_b32 s3, v36, 4
	v_readlane_b32 s5, v36, 6
	v_readlane_b32 s6, v36, 7
	v_readlane_b32 s7, v36, 8
	v_readlane_b32 s8, v36, 9
	v_readlane_b32 s9, v36, 10
	v_readlane_b32 s10, v36, 11
	v_readlane_b32 s11, v36, 12
	v_readlane_b32 s12, v36, 13
	v_readlane_b32 s13, v36, 14
	v_readlane_b32 s14, v36, 15
	v_readlane_b32 s15, v36, 16
	v_mac_f32_e32 v20, s4, v30
	v_mac_f32_e32 v20, s6, v29
	s_mov_b32 s77, s5
	s_mov_b32 s79, s7
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	v_mac_f32_e32 v21, s4, v30
	v_mac_f32_e32 v21, s6, v29
	v_readlane_b32 s0, v35, 17
	v_readlane_b32 s4, v35, 21
	v_readlane_b32 s6, v35, 23
	v_mac_f32_e32 v22, s4, v30
	v_readlane_b32 s5, v35, 22
	v_mac_f32_e32 v22, s6, v29
	v_mul_u32_u24_e32 v29, 27, v27
	v_readlane_b32 s7, v35, 24
	v_cvt_f32_ubyte1_e32 v30, v29
	s_mov_b32 s5, s41
	v_readlane_b32 s1, v35, 18
	v_readlane_b32 s2, v35, 19
	v_readlane_b32 s3, v35, 20
	v_readlane_b32 s8, v35, 25
	v_readlane_b32 s9, v35, 26
	v_readlane_b32 s10, v35, 27
	v_readlane_b32 s11, v35, 28
	v_readlane_b32 s12, v35, 29
	v_readlane_b32 s13, v35, 30
	v_readlane_b32 s14, v35, 31
	v_readlane_b32 s15, v35, 32
	v_cvt_f32_ubyte3_e32 v29, v29
	s_mov_b32 s7, s43
	v_mac_f32_e32 v15, s5, v30
	v_mac_f32_e32 v15, s7, v29
	v_readlane_b32 s0, v36, 49
	v_readlane_b32 s1, v36, 50
	v_readlane_b32 s2, v36, 51
	v_readlane_b32 s3, v36, 52
	v_readlane_b32 s4, v36, 53
	v_readlane_b32 s5, v36, 54
	v_readlane_b32 s6, v36, 55
	v_readlane_b32 s7, v36, 56
	v_readlane_b32 s8, v36, 57
	v_readlane_b32 s9, v36, 58
	v_readlane_b32 s10, v36, 59
	v_readlane_b32 s11, v36, 60
	v_readlane_b32 s12, v36, 61
	v_readlane_b32 s13, v36, 62
	v_readlane_b32 s14, v36, 63
	v_readlane_b32 s15, v35, 0
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	v_mac_f32_e32 v21, s5, v30
	v_mac_f32_e32 v21, s7, v29
	v_readlane_b32 s0, v35, 17
	v_readlane_b32 s5, v35, 22
	v_mac_f32_e32 v16, s17, v30
	v_mac_f32_e32 v17, s41, v30
	v_mac_f32_e32 v18, s53, v30
	v_mac_f32_e32 v19, s65, v30
	v_mac_f32_e32 v20, s77, v30
	v_readlane_b32 s7, v35, 24
	v_mac_f32_e32 v22, s5, v30
	v_mac_f32_e32 v16, s19, v29
	v_mac_f32_e32 v17, s43, v29
	v_mac_f32_e32 v18, s55, v29
	v_mac_f32_e32 v19, s67, v29
	v_mac_f32_e32 v20, s79, v29
	v_readlane_b32 s8, v35, 25
	v_readlane_b32 s9, v35, 26
	v_mac_f32_e32 v22, s7, v29
	v_mul_u32_u24_e32 v29, 0x51, v28
	v_readlane_b32 s1, v35, 18
	v_readlane_b32 s2, v35, 19
	v_readlane_b32 s3, v35, 20
	v_readlane_b32 s4, v35, 21
	v_readlane_b32 s6, v35, 23
	v_readlane_b32 s10, v35, 27
	v_readlane_b32 s11, v35, 28
	v_readlane_b32 s12, v35, 29
	v_readlane_b32 s13, v35, 30
	v_readlane_b32 s14, v35, 31
	v_readlane_b32 s15, v35, 32
	v_cvt_f32_ubyte1_e32 v30, v29
	v_cvt_f32_ubyte3_e32 v29, v29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v39, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v39, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v39, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v39, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v39, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v39, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v39, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v39, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v39, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v39, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v39, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v39, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v39, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v39, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v39, 63
	v_readlane_b32 s15, v38, 0
	v_mac_f32_e32 v15, s4, v30
	v_mac_f32_e32 v15, s6, v29
	s_mov_b32 s41, s5
	s_mov_b32 s43, s7
	v_readlane_b32 s0, v35, 33
	v_readlane_b32 s4, v35, 37
	v_readlane_b32 s1, v35, 34
	v_readlane_b32 s2, v35, 35
	v_readlane_b32 s3, v35, 36
	v_readlane_b32 s5, v35, 38
	v_readlane_b32 s6, v35, 39
	v_readlane_b32 s7, v35, 40
	v_readlane_b32 s8, v35, 41
	v_readlane_b32 s9, v35, 42
	v_readlane_b32 s10, v35, 43
	v_readlane_b32 s11, v35, 44
	v_readlane_b32 s12, v35, 45
	v_readlane_b32 s13, v35, 46
	v_readlane_b32 s14, v35, 47
	v_readlane_b32 s15, v35, 48
	v_mac_f32_e32 v16, s4, v30
	v_mac_f32_e32 v16, s6, v29
	v_readlane_b32 s0, v35, 49
	v_readlane_b32 s4, v35, 53
	v_readlane_b32 s1, v35, 50
	v_readlane_b32 s2, v35, 51
	v_readlane_b32 s3, v35, 52
	v_readlane_b32 s5, v35, 54
	v_readlane_b32 s6, v35, 55
	v_readlane_b32 s7, v35, 56
	v_readlane_b32 s8, v35, 57
	v_readlane_b32 s9, v35, 58
	v_readlane_b32 s10, v35, 59
	v_readlane_b32 s11, v35, 60
	v_readlane_b32 s12, v35, 61
	v_readlane_b32 s13, v35, 62
	v_readlane_b32 s14, v35, 63
	v_readlane_b32 s15, v33, 0
	v_mac_f32_e32 v17, s4, v30
	v_mac_f32_e32 v17, s6, v29
	s_mov_b32 s57, s5
	s_mov_b32 s59, s7
	v_readlane_b32 s0, v33, 33
	v_readlane_b32 s4, v33, 37
	v_readlane_b32 s1, v33, 34
	v_readlane_b32 s2, v33, 35
	v_readlane_b32 s3, v33, 36
	v_readlane_b32 s5, v33, 38
	v_readlane_b32 s6, v33, 39
	v_readlane_b32 s7, v33, 40
	v_readlane_b32 s8, v33, 41
	v_readlane_b32 s9, v33, 42
	v_readlane_b32 s10, v33, 43
	v_readlane_b32 s11, v33, 44
	v_readlane_b32 s12, v33, 45
	v_readlane_b32 s13, v33, 46
	v_readlane_b32 s14, v33, 47
	v_readlane_b32 s15, v33, 48
	v_mac_f32_e32 v18, s4, v30
	v_mac_f32_e32 v18, s6, v29
	v_readlane_b32 s0, v33, 49
	v_readlane_b32 s4, v33, 53
	v_readlane_b32 s1, v33, 50
	v_readlane_b32 s2, v33, 51
	v_readlane_b32 s3, v33, 52
	v_readlane_b32 s5, v33, 54
	v_readlane_b32 s6, v33, 55
	v_readlane_b32 s7, v33, 56
	v_readlane_b32 s8, v33, 57
	v_readlane_b32 s9, v33, 58
	v_readlane_b32 s10, v33, 59
	v_readlane_b32 s11, v33, 60
	v_readlane_b32 s12, v33, 61
	v_readlane_b32 s13, v33, 62
	v_readlane_b32 s14, v33, 63
	v_readlane_b32 s15, v34, 0
	v_mac_f32_e32 v19, s4, v30
	v_mac_f32_e32 v19, s6, v29
	s_mov_b32 s73, s5
	s_mov_b32 s75, s7
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_mac_f32_e32 v20, s4, v30
	v_mac_f32_e32 v20, s6, v29
	v_readlane_b32 s0, v33, 17
	v_readlane_b32 s4, v33, 21
	v_readlane_b32 s1, v33, 18
	v_readlane_b32 s2, v33, 19
	v_readlane_b32 s3, v33, 20
	v_readlane_b32 s5, v33, 22
	v_readlane_b32 s6, v33, 23
	v_readlane_b32 s7, v33, 24
	v_readlane_b32 s8, v33, 25
	v_readlane_b32 s9, v33, 26
	v_readlane_b32 s10, v33, 27
	v_readlane_b32 s11, v33, 28
	v_readlane_b32 s12, v33, 29
	v_readlane_b32 s13, v33, 30
	v_readlane_b32 s14, v33, 31
	v_readlane_b32 s15, v33, 32
	v_mac_f32_e32 v21, s4, v30
	v_mac_f32_e32 v21, s6, v29
	s_mov_b32 s85, s5
	s_mov_b32 s87, s7
	v_readlane_b32 s0, v34, 1
	v_readlane_b32 s4, v34, 5
	v_readlane_b32 s6, v34, 7
	v_mac_f32_e32 v22, s4, v30
	v_mac_f32_e32 v22, s6, v29
	v_mul_u32_u24_e32 v29, 0x51, v27
	v_cvt_f32_ubyte1_e32 v30, v29
	s_mov_b32 s21, s41
	v_cvt_f32_ubyte3_e32 v29, v29
	v_mac_f32_e32 v15, s21, v30
	s_mov_b32 s19, s43
	v_mac_f32_e32 v15, s19, v29
	v_readlane_b32 s16, v35, 33
	v_readlane_b32 s17, v35, 34
	v_readlane_b32 s19, v35, 36
	v_readlane_b32 s20, v35, 37
	v_readlane_b32 s21, v35, 38
	v_readlane_b32 s22, v35, 39
	v_readlane_b32 s23, v35, 40
	v_readlane_b32 s24, v35, 41
	v_readlane_b32 s25, v35, 42
	v_readlane_b32 s26, v35, 43
	v_readlane_b32 s27, v35, 44
	v_readlane_b32 s28, v35, 45
	v_readlane_b32 s29, v35, 46
	v_readlane_b32 s30, v35, 47
	v_readlane_b32 s31, v35, 48
	s_mov_b32 s17, s21
	s_mov_b32 s19, s23
	s_mov_b64 s[20:21], s[24:25]
	v_readlane_b32 s18, v35, 35
	s_mov_b64 s[22:23], s[26:27]
	s_mov_b64 s[24:25], s[28:29]
	s_mov_b64 s[26:27], s[30:31]
	v_mac_f32_e32 v16, s17, v30
	v_mac_f32_e32 v16, s19, v29
	v_readlane_b32 s16, v33, 33
	v_readlane_b32 s17, v33, 34
	v_readlane_b32 s19, v33, 36
	v_readlane_b32 s20, v33, 37
	v_readlane_b32 s21, v33, 38
	v_readlane_b32 s22, v33, 39
	v_readlane_b32 s23, v33, 40
	v_readlane_b32 s24, v33, 41
	v_readlane_b32 s25, v33, 42
	v_readlane_b32 s26, v33, 43
	v_readlane_b32 s27, v33, 44
	v_readlane_b32 s28, v33, 45
	v_readlane_b32 s29, v33, 46
	v_readlane_b32 s30, v33, 47
	v_readlane_b32 s31, v33, 48
	s_mov_b32 s17, s21
	s_mov_b32 s19, s23
	s_mov_b64 s[20:21], s[24:25]
	v_readlane_b32 s18, v33, 35
	s_mov_b64 s[22:23], s[26:27]
	s_mov_b64 s[24:25], s[28:29]
	s_mov_b64 s[26:27], s[30:31]
	v_mac_f32_e32 v18, s17, v30
	v_mac_f32_e32 v18, s19, v29
	v_readlane_b32 s16, v33, 1
	v_readlane_b32 s17, v33, 2
	v_readlane_b32 s21, v33, 6
	v_readlane_b32 s5, v34, 6
	v_readlane_b32 s19, v33, 4
	v_readlane_b32 s20, v33, 5
	v_readlane_b32 s22, v33, 7
	v_readlane_b32 s23, v33, 8
	v_readlane_b32 s24, v33, 9
	v_readlane_b32 s25, v33, 10
	v_readlane_b32 s26, v33, 11
	v_readlane_b32 s27, v33, 12
	s_mov_b32 s17, s21
	v_readlane_b32 s7, v34, 8
	v_readlane_b32 s8, v34, 9
	v_readlane_b32 s9, v34, 10
	v_mac_f32_e32 v17, s57, v30
	v_mac_f32_e32 v19, s73, v30
	v_readlane_b32 s28, v33, 13
	v_readlane_b32 s29, v33, 14
	v_readlane_b32 s30, v33, 15
	v_readlane_b32 s31, v33, 16
	s_mov_b32 s19, s23
	s_mov_b64 s[20:21], s[24:25]
	v_mac_f32_e32 v20, s17, v30
	v_mac_f32_e32 v21, s85, v30
	v_mac_f32_e32 v22, s5, v30
	v_mul_u32_u24_e32 v28, 0xf3, v28
	v_readlane_b32 s1, v34, 2
	v_readlane_b32 s2, v34, 3
	v_readlane_b32 s3, v34, 4
	v_readlane_b32 s10, v34, 11
	v_readlane_b32 s11, v34, 12
	v_readlane_b32 s12, v34, 13
	v_readlane_b32 s13, v34, 14
	v_readlane_b32 s14, v34, 15
	v_readlane_b32 s15, v34, 16
	v_mac_f32_e32 v17, s59, v29
	v_mac_f32_e32 v19, s75, v29
	v_readlane_b32 s18, v33, 3
	s_mov_b64 s[22:23], s[26:27]
	s_mov_b64 s[24:25], s[28:29]
	s_mov_b64 s[26:27], s[30:31]
	v_mac_f32_e32 v20, s19, v29
	v_mac_f32_e32 v21, s87, v29
	v_mac_f32_e32 v22, s7, v29
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v39, v41
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s16, v39, 17
	v_readlane_b32 s20, v39, 21
	v_readlane_b32 s22, v39, 23
	v_mac_f32_e32 v15, s20, v29
	v_readlane_b32 s40, v39, 33
	v_readlane_b32 s17, v39, 18
	v_readlane_b32 s18, v39, 19
	v_readlane_b32 s19, v39, 20
	v_readlane_b32 s21, v39, 22
	v_readlane_b32 s23, v39, 24
	v_readlane_b32 s24, v39, 25
	v_readlane_b32 s25, v39, 26
	v_readlane_b32 s26, v39, 27
	v_readlane_b32 s27, v39, 28
	v_readlane_b32 s28, v39, 29
	v_readlane_b32 s29, v39, 30
	v_readlane_b32 s30, v39, 31
	v_readlane_b32 s31, v39, 32
	v_mac_f32_e32 v15, s22, v28
	v_readlane_b32 s41, v39, 34
	v_readlane_b32 s42, v39, 35
	v_readlane_b32 s43, v39, 36
	v_readlane_b32 s44, v39, 37
	v_readlane_b32 s45, v39, 38
	v_readlane_b32 s46, v39, 39
	v_readlane_b32 s47, v39, 40
	v_readlane_b32 s48, v39, 41
	v_readlane_b32 s49, v39, 42
	v_readlane_b32 s50, v39, 43
	v_readlane_b32 s51, v39, 44
	v_readlane_b32 s52, v39, 45
	v_readlane_b32 s53, v39, 46
	v_readlane_b32 s54, v39, 47
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v34, 17
	v_readlane_b32 s4, v34, 21
	v_readlane_b32 s1, v34, 18
	v_readlane_b32 s2, v34, 19
	v_readlane_b32 s3, v34, 20
	v_readlane_b32 s5, v34, 22
	v_readlane_b32 s6, v34, 23
	v_readlane_b32 s7, v34, 24
	v_readlane_b32 s8, v34, 25
	v_readlane_b32 s9, v34, 26
	v_readlane_b32 s10, v34, 27
	v_readlane_b32 s11, v34, 28
	v_readlane_b32 s12, v34, 29
	v_readlane_b32 s13, v34, 30
	v_readlane_b32 s14, v34, 31
	v_readlane_b32 s15, v34, 32
	v_mac_f32_e32 v17, s4, v29
	v_readlane_b32 s55, v39, 48
	v_mac_f32_e32 v17, s6, v28
	v_readlane_b32 s0, v39, 49
	v_mac_f32_e32 v16, s44, v29
	s_mov_b64 s[86:87], s[54:55]
	v_readlane_b32 s8, v39, 57
	v_readlane_b32 s9, v39, 58
	v_mac_f32_e32 v16, s46, v28
	s_mov_b64 s[84:85], s[52:53]
	s_mov_b64 s[82:83], s[50:51]
	s_mov_b64 s[80:81], s[48:49]
	s_mov_b32 s77, s45
	s_mov_b32 s79, s47
	v_readlane_b32 s1, v39, 50
	v_readlane_b32 s2, v39, 51
	v_readlane_b32 s3, v39, 52
	v_readlane_b32 s4, v39, 53
	v_readlane_b32 s5, v39, 54
	v_readlane_b32 s6, v39, 55
	v_readlane_b32 s7, v39, 56
	v_readlane_b32 s10, v39, 59
	v_readlane_b32 s11, v39, 60
	v_readlane_b32 s12, v39, 61
	v_readlane_b32 s13, v39, 62
	v_readlane_b32 s14, v39, 63
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 offset:8 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v18, s4, v29
	s_waitcnt vmcnt(0)
	v_readlane_b32 s56, v41, 1
	v_readlane_b32 s15, v41, 0
	v_mac_f32_e32 v18, s6, v28
	v_readlane_b32 s57, v41, 2
	v_readlane_b32 s58, v41, 3
	v_readlane_b32 s59, v41, 4
	v_readlane_b32 s60, v41, 5
	v_readlane_b32 s61, v41, 6
	v_readlane_b32 s62, v41, 7
	v_readlane_b32 s63, v41, 8
	v_readlane_b32 s64, v41, 9
	v_readlane_b32 s65, v41, 10
	v_readlane_b32 s66, v41, 11
	v_readlane_b32 s67, v41, 12
	v_readlane_b32 s68, v41, 13
	v_readlane_b32 s69, v41, 14
	v_readlane_b32 s70, v41, 15
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s71, v41, 16
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s16, v34, 49
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s17, v34, 50
	v_readlane_b32 s18, v34, 51
	v_readlane_b32 s19, v34, 52
	v_readlane_b32 s20, v34, 53
	v_readlane_b32 s21, v34, 54
	v_readlane_b32 s22, v34, 55
	v_readlane_b32 s23, v34, 56
	v_readlane_b32 s24, v34, 57
	v_readlane_b32 s25, v34, 58
	v_readlane_b32 s26, v34, 59
	v_readlane_b32 s27, v34, 60
	v_readlane_b32 s36, v39, 1
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v20, s4, v29
	v_readlane_b32 s28, v34, 61
	v_readlane_b32 s29, v34, 62
	v_readlane_b32 s30, v34, 63
	v_readlane_b32 s31, v39, 0
	s_mov_b64 s[16:17], s[20:21]
	v_readlane_b32 s40, v39, 5
	v_mac_f32_e32 v19, s60, v29
	v_mac_f32_e32 v20, s6, v28
	s_mov_b64 s[18:19], s[22:23]
	v_mac_f32_e32 v21, s16, v29
	v_readlane_b32 s42, v39, 7
	v_mac_f32_e32 v22, s40, v29
	v_mul_u32_u24_e32 v27, 0xf3, v27
	v_readlane_b32 s0, v39, 17
	v_mac_f32_e32 v19, s62, v28
	v_mac_f32_e32 v21, s18, v28
	v_mac_f32_e32 v22, s42, v28
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s5, v39, 22
	v_cvt_f32_ubyte3_e32 v27, v27
	v_readlane_b32 s1, v39, 18
	v_readlane_b32 s2, v39, 19
	v_readlane_b32 s3, v39, 20
	v_readlane_b32 s4, v39, 21
	v_readlane_b32 s6, v39, 23
	v_readlane_b32 s7, v39, 24
	v_readlane_b32 s8, v39, 25
	v_readlane_b32 s9, v39, 26
	v_readlane_b32 s10, v39, 27
	v_readlane_b32 s11, v39, 28
	v_readlane_b32 s12, v39, 29
	v_readlane_b32 s13, v39, 30
	v_readlane_b32 s14, v39, 31
	v_readlane_b32 s15, v39, 32
	v_mac_f32_e32 v15, s5, v28
	v_mac_f32_e32 v15, s7, v27
	v_readlane_b32 s0, v34, 17
	v_readlane_b32 s5, v34, 22
	v_readlane_b32 s1, v34, 18
	v_readlane_b32 s2, v34, 19
	v_readlane_b32 s3, v34, 20
	v_readlane_b32 s4, v34, 21
	v_readlane_b32 s6, v34, 23
	v_readlane_b32 s7, v34, 24
	v_readlane_b32 s8, v34, 25
	v_readlane_b32 s9, v34, 26
	v_readlane_b32 s10, v34, 27
	v_readlane_b32 s11, v34, 28
	v_readlane_b32 s12, v34, 29
	v_readlane_b32 s13, v34, 30
	v_readlane_b32 s14, v34, 31
	v_readlane_b32 s15, v34, 32
	v_mac_f32_e32 v17, s5, v28
	v_mac_f32_e32 v17, s7, v27
	v_readlane_b32 s0, v39, 49
	v_readlane_b32 s5, v39, 54
	v_readlane_b32 s1, v39, 50
	v_readlane_b32 s2, v39, 51
	v_readlane_b32 s3, v39, 52
	v_readlane_b32 s4, v39, 53
	v_readlane_b32 s6, v39, 55
	v_readlane_b32 s7, v39, 56
	v_readlane_b32 s8, v39, 57
	v_readlane_b32 s9, v39, 58
	v_readlane_b32 s10, v39, 59
	v_readlane_b32 s11, v39, 60
	v_readlane_b32 s12, v39, 61
	v_readlane_b32 s13, v39, 62
	v_readlane_b32 s14, v39, 63
	v_readlane_b32 s15, v41, 0
	v_mac_f32_e32 v18, s5, v28
	v_mac_f32_e32 v18, s7, v27
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s41, v39, 6
	v_readlane_b32 s7, v34, 40
	v_mac_f32_e32 v20, s5, v28
	s_mov_b32 s5, s17
	v_readlane_b32 s43, v39, 8
	v_mac_f32_e32 v20, s7, v27
	s_mov_b32 s7, s19
	v_mac_f32_e32 v21, s5, v28
	s_mov_b32 s5, s41
	v_mac_f32_e32 v16, s77, v28
	v_mac_f32_e32 v19, s61, v28
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v21, s7, v27
	s_mov_b32 s7, s43
	v_mac_f32_e32 v22, s5, v28
	v_mac_f32_e32 v16, s79, v27
	v_mac_f32_e32 v19, s63, v27
	v_mac_f32_e32 v22, s7, v27
	v_and_b32_e32 v27, 0xff00ff, v26
	v_readlane_b32 s0, v38, 49
	s_mov_b64 s[94:95], s[86:87]
	v_lshrrev_b32_e32 v26, 8, v26
	v_mul_u32_u24_e32 v28, 3, v27
	v_readlane_b32 s8, v38, 57
	v_readlane_b32 s9, v38, 58
	s_mov_b64 s[20:21], s[24:25]
	s_mov_b64 s[22:23], s[26:27]
	s_mov_b64 s[24:25], s[28:29]
	s_mov_b64 s[26:27], s[30:31]
	v_readlane_b32 s37, v39, 2
	v_readlane_b32 s38, v39, 3
	v_readlane_b32 s39, v39, 4
	v_readlane_b32 s44, v39, 9
	v_readlane_b32 s45, v39, 10
	v_readlane_b32 s46, v39, 11
	v_readlane_b32 s47, v39, 12
	v_readlane_b32 s48, v39, 13
	v_readlane_b32 s49, v39, 14
	v_readlane_b32 s50, v39, 15
	v_readlane_b32 s51, v39, 16
	s_mov_b64 s[92:93], s[84:85]
	s_mov_b64 s[90:91], s[82:83]
	s_mov_b64 s[88:89], s[80:81]
	v_and_b32_e32 v26, 0xff00ff, v26
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	v_readlane_b32 s1, v38, 50
	v_readlane_b32 s2, v38, 51
	v_readlane_b32 s3, v38, 52
	v_readlane_b32 s4, v38, 53
	v_readlane_b32 s5, v38, 54
	v_readlane_b32 s6, v38, 55
	v_readlane_b32 s7, v38, 56
	v_readlane_b32 s10, v38, 59
	v_readlane_b32 s11, v38, 60
	v_readlane_b32 s12, v38, 61
	v_readlane_b32 s13, v38, 62
	v_readlane_b32 s14, v38, 63
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s15, v40, 0
	v_mac_f32_e32 v15, s8, v29
	v_mac_f32_e32 v15, s10, v28
	s_mov_b32 s17, s9
	s_mov_b32 s19, s11
	v_readlane_b32 s0, v40, 1
	v_readlane_b32 s8, v40, 9
	v_readlane_b32 s1, v40, 2
	v_readlane_b32 s2, v40, 3
	v_readlane_b32 s3, v40, 4
	v_readlane_b32 s4, v40, 5
	v_readlane_b32 s5, v40, 6
	v_readlane_b32 s6, v40, 7
	v_readlane_b32 s7, v40, 8
	v_readlane_b32 s9, v40, 10
	v_readlane_b32 s10, v40, 11
	v_readlane_b32 s11, v40, 12
	v_readlane_b32 s12, v40, 13
	v_readlane_b32 s13, v40, 14
	v_readlane_b32 s14, v40, 15
	v_readlane_b32 s15, v40, 16
	v_mac_f32_e32 v16, s8, v29
	v_mac_f32_e32 v16, s10, v28
	s_mov_b32 s25, s9
	s_mov_b32 s27, s11
	v_readlane_b32 s0, v40, 17
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	v_mac_f32_e32 v17, s8, v29
	v_mac_f32_e32 v17, s10, v28
	s_mov_b32 s45, s9
	s_mov_b32 s47, s11
	v_readlane_b32 s0, v40, 33
	v_readlane_b32 s8, v40, 41
	v_readlane_b32 s9, v40, 42
	v_readlane_b32 s1, v40, 34
	v_readlane_b32 s2, v40, 35
	v_readlane_b32 s3, v40, 36
	v_readlane_b32 s4, v40, 37
	v_readlane_b32 s5, v40, 38
	v_readlane_b32 s6, v40, 39
	v_readlane_b32 s7, v40, 40
	v_readlane_b32 s10, v40, 43
	v_readlane_b32 s11, v40, 44
	v_readlane_b32 s12, v40, 45
	v_readlane_b32 s13, v40, 46
	v_readlane_b32 s14, v40, 47
	v_readlane_b32 s15, v40, 48
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v18, s8, v29
	v_mac_f32_e32 v18, s10, v28
	s_mov_b32 s53, s9
	s_mov_b32 s55, s11
	v_readlane_b32 s0, v38, 1
	v_readlane_b32 s8, v38, 9
	v_readlane_b32 s1, v38, 2
	v_readlane_b32 s2, v38, 3
	v_readlane_b32 s3, v38, 4
	v_readlane_b32 s4, v38, 5
	v_readlane_b32 s5, v38, 6
	v_readlane_b32 s6, v38, 7
	v_readlane_b32 s7, v38, 8
	v_readlane_b32 s9, v38, 10
	v_readlane_b32 s10, v38, 11
	v_readlane_b32 s11, v38, 12
	v_readlane_b32 s12, v38, 13
	v_readlane_b32 s13, v38, 14
	v_readlane_b32 s14, v38, 15
	v_readlane_b32 s15, v38, 16
	v_mac_f32_e32 v19, s8, v29
	v_mac_f32_e32 v19, s10, v28
	s_mov_b32 s73, s9
	s_mov_b32 s75, s11
	v_readlane_b32 s0, v38, 17
	v_readlane_b32 s8, v38, 25
	v_readlane_b32 s1, v38, 18
	v_readlane_b32 s2, v38, 19
	v_readlane_b32 s3, v38, 20
	v_readlane_b32 s4, v38, 21
	v_readlane_b32 s5, v38, 22
	v_readlane_b32 s6, v38, 23
	v_readlane_b32 s7, v38, 24
	v_readlane_b32 s9, v38, 26
	v_readlane_b32 s10, v38, 27
	v_readlane_b32 s11, v38, 28
	v_readlane_b32 s12, v38, 29
	v_readlane_b32 s13, v38, 30
	v_readlane_b32 s14, v38, 31
	v_readlane_b32 s15, v38, 32
	v_mac_f32_e32 v20, s8, v29
	v_mac_f32_e32 v20, s10, v28
	s_mov_b32 s81, s9
	s_mov_b32 s83, s11
	v_readlane_b32 s0, v38, 33
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_mac_f32_e32 v21, s8, v29
	v_readlane_b32 s1, v38, 34
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s3, v38, 36
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s12, v38, 45
	v_readlane_b32 s13, v38, 46
	v_readlane_b32 s14, v38, 47
	v_readlane_b32 s15, v38, 48
	v_mac_f32_e32 v21, s10, v28
	s_mov_b32 s61, s9
	s_mov_b32 s63, s11
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v40, 49
	v_readlane_b32 s8, v40, 57
	v_readlane_b32 s9, v40, 58
	v_readlane_b32 s1, v40, 50
	v_readlane_b32 s2, v40, 51
	v_readlane_b32 s3, v40, 52
	v_readlane_b32 s4, v40, 53
	v_readlane_b32 s5, v40, 54
	v_readlane_b32 s6, v40, 55
	v_readlane_b32 s7, v40, 56
	v_readlane_b32 s10, v40, 59
	v_readlane_b32 s11, v40, 60
	v_readlane_b32 s12, v40, 61
	v_readlane_b32 s13, v40, 62
	v_readlane_b32 s14, v40, 63
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v22, s8, v29
	v_mac_f32_e32 v22, s10, v28
	v_mul_u32_u24_e32 v28, 3, v26
	v_cvt_f32_ubyte1_e32 v29, v28
	s_mov_b32 s9, s61
	v_cvt_f32_ubyte3_e32 v28, v28
	v_mac_f32_e32 v15, s17, v29
	v_mac_f32_e32 v16, s25, v29
	v_mac_f32_e32 v17, s45, v29
	v_mac_f32_e32 v18, s53, v29
	v_mac_f32_e32 v19, s73, v29
	v_mac_f32_e32 v20, s81, v29
	s_mov_b32 s11, s63
	v_mac_f32_e32 v21, s9, v29
	v_readlane_b32 s15, v37, 0
	v_mac_f32_e32 v15, s19, v28
	v_mac_f32_e32 v16, s27, v28
	v_mac_f32_e32 v17, s47, v28
	v_mac_f32_e32 v18, s55, v28
	v_mac_f32_e32 v19, s75, v28
	v_mac_f32_e32 v20, s83, v28
	v_mac_f32_e32 v21, s11, v28
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v40, off, s[96:99], 0 offset:4 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v40, 49
	v_readlane_b32 s9, v40, 58
	v_readlane_b32 s11, v40, 60
	v_mac_f32_e32 v22, s9, v29
	v_readlane_b32 s8, v40, 57
	v_mac_f32_e32 v22, s11, v28
	v_mul_u32_u24_e32 v28, 9, v27
	v_readlane_b32 s1, v40, 50
	v_readlane_b32 s2, v40, 51
	v_readlane_b32 s3, v40, 52
	v_readlane_b32 s4, v40, 53
	v_readlane_b32 s5, v40, 54
	v_readlane_b32 s6, v40, 55
	v_readlane_b32 s7, v40, 56
	v_readlane_b32 s10, v40, 59
	v_readlane_b32 s12, v40, 61
	v_readlane_b32 s13, v40, 62
	v_readlane_b32 s14, v40, 63
	v_readlane_b32 s15, v37, 0
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s16, v41, 17
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s17, v41, 18
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s18, v41, 19
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s19, v41, 20
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s20, v41, 21
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s21, v41, 22
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s22, v41, 23
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s23, v41, 24
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s24, v41, 25
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s25, v41, 26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s26, v41, 27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s27, v41, 28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s28, v41, 29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s29, v41, 30
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s30, v41, 31
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v37, 49
	v_mac_f32_e32 v15, s24, v29
	v_readlane_b32 s8, v37, 57
	v_readlane_b32 s9, v37, 58
	s_waitcnt vmcnt(0)
	v_readlane_b32 s31, v41, 32
	v_mac_f32_e32 v15, s26, v28
	v_readlane_b32 s1, v37, 50
	v_readlane_b32 s2, v37, 51
	v_readlane_b32 s3, v37, 52
	v_readlane_b32 s4, v37, 53
	v_readlane_b32 s5, v37, 54
	v_readlane_b32 s6, v37, 55
	v_readlane_b32 s7, v37, 56
	v_readlane_b32 s10, v37, 59
	v_readlane_b32 s11, v37, 60
	v_readlane_b32 s12, v37, 61
	v_readlane_b32 s13, v37, 62
	v_readlane_b32 s14, v37, 63
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v40, v32
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s15, v40, 0
	v_mac_f32_e32 v16, s8, v29
	v_mac_f32_e32 v16, s10, v28
	s_mov_b32 s17, s9
	s_mov_b32 s19, s11
	v_readlane_b32 s0, v40, 1
	v_readlane_b32 s8, v40, 9
	v_readlane_b32 s1, v40, 2
	v_readlane_b32 s2, v40, 3
	v_readlane_b32 s3, v40, 4
	v_readlane_b32 s4, v40, 5
	v_readlane_b32 s5, v40, 6
	v_readlane_b32 s6, v40, 7
	v_readlane_b32 s7, v40, 8
	v_readlane_b32 s9, v40, 10
	v_readlane_b32 s10, v40, 11
	v_readlane_b32 s11, v40, 12
	v_readlane_b32 s12, v40, 13
	v_readlane_b32 s13, v40, 14
	v_readlane_b32 s14, v40, 15
	v_readlane_b32 s15, v40, 16
	v_mac_f32_e32 v17, s8, v29
	v_mac_f32_e32 v17, s10, v28
	s_mov_b32 s45, s9
	s_mov_b32 s47, s11
	v_readlane_b32 s0, v40, 17
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v18, s8, v29
	v_mac_f32_e32 v18, s10, v28
	s_mov_b32 s53, s9
	s_mov_b32 s55, s11
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v37, 1
	v_readlane_b32 s8, v37, 9
	v_readlane_b32 s1, v37, 2
	v_readlane_b32 s2, v37, 3
	v_readlane_b32 s3, v37, 4
	v_readlane_b32 s4, v37, 5
	v_readlane_b32 s5, v37, 6
	v_readlane_b32 s6, v37, 7
	v_readlane_b32 s7, v37, 8
	v_readlane_b32 s9, v37, 10
	v_readlane_b32 s10, v37, 11
	v_readlane_b32 s11, v37, 12
	v_readlane_b32 s12, v37, 13
	v_readlane_b32 s13, v37, 14
	v_readlane_b32 s14, v37, 15
	v_readlane_b32 s15, v37, 16
	v_mac_f32_e32 v19, s8, v29
	v_mac_f32_e32 v19, s10, v28
	s_mov_b32 s73, s9
	s_mov_b32 s75, s11
	v_readlane_b32 s0, v37, 17
	v_readlane_b32 s8, v37, 25
	v_readlane_b32 s1, v37, 18
	v_readlane_b32 s2, v37, 19
	v_readlane_b32 s3, v37, 20
	v_readlane_b32 s4, v37, 21
	v_readlane_b32 s5, v37, 22
	v_readlane_b32 s6, v37, 23
	v_readlane_b32 s7, v37, 24
	v_readlane_b32 s9, v37, 26
	v_readlane_b32 s10, v37, 27
	v_readlane_b32 s11, v37, 28
	v_readlane_b32 s12, v37, 29
	v_readlane_b32 s13, v37, 30
	v_readlane_b32 s14, v37, 31
	v_readlane_b32 s15, v37, 32
	v_mac_f32_e32 v20, s8, v29
	v_mac_f32_e32 v20, s10, v28
	s_mov_b32 s81, s9
	s_mov_b32 s83, s11
	v_readlane_b32 s0, v37, 33
	v_readlane_b32 s8, v37, 41
	v_readlane_b32 s9, v37, 42
	v_readlane_b32 s1, v37, 34
	v_readlane_b32 s2, v37, 35
	v_readlane_b32 s3, v37, 36
	v_readlane_b32 s4, v37, 37
	v_readlane_b32 s5, v37, 38
	v_readlane_b32 s6, v37, 39
	v_readlane_b32 s7, v37, 40
	v_readlane_b32 s10, v37, 43
	v_readlane_b32 s11, v37, 44
	v_readlane_b32 s12, v37, 45
	v_readlane_b32 s13, v37, 46
	v_readlane_b32 s14, v37, 47
	v_readlane_b32 s15, v37, 48
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v32, v37
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v21, s8, v29
	v_mac_f32_e32 v21, s10, v28
	s_mov_b32 s61, s9
	s_mov_b32 s63, s11
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v40, 33
	v_readlane_b32 s8, v40, 41
	v_readlane_b32 s9, v40, 42
	v_readlane_b32 s1, v40, 34
	v_readlane_b32 s2, v40, 35
	v_readlane_b32 s3, v40, 36
	v_readlane_b32 s4, v40, 37
	v_readlane_b32 s5, v40, 38
	v_readlane_b32 s6, v40, 39
	v_readlane_b32 s7, v40, 40
	v_readlane_b32 s10, v40, 43
	v_readlane_b32 s11, v40, 44
	v_readlane_b32 s12, v40, 45
	v_readlane_b32 s13, v40, 46
	v_readlane_b32 s14, v40, 47
	v_readlane_b32 s15, v40, 48
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v22, s8, v29
	v_mac_f32_e32 v22, s10, v28
	v_mul_u32_u24_e32 v28, 9, v26
	v_cvt_f32_ubyte1_e32 v29, v28
	s_mov_b32 s9, s61
	v_cvt_f32_ubyte3_e32 v28, v28
	s_mov_b32 s11, s63
	v_mac_f32_e32 v21, s9, v29
	v_mac_f32_e32 v21, s11, v28
	v_readlane_b32 s0, v40, 33
	v_readlane_b32 s9, v40, 42
	v_mac_f32_e32 v15, s25, v29
	v_mac_f32_e32 v16, s17, v29
	v_mac_f32_e32 v17, s45, v29
	v_mac_f32_e32 v18, s53, v29
	v_mac_f32_e32 v19, s73, v29
	v_mac_f32_e32 v20, s81, v29
	v_readlane_b32 s11, v40, 44
	v_mac_f32_e32 v22, s9, v29
	v_mac_f32_e32 v15, s27, v28
	v_mac_f32_e32 v16, s19, v28
	v_mac_f32_e32 v17, s47, v28
	v_mac_f32_e32 v18, s55, v28
	v_mac_f32_e32 v19, s75, v28
	v_mac_f32_e32 v20, s83, v28
	v_readlane_b32 s8, v40, 41
	v_mac_f32_e32 v22, s11, v28
	v_mul_u32_u24_e32 v28, 27, v27
	v_readlane_b32 s1, v40, 34
	v_readlane_b32 s2, v40, 35
	v_readlane_b32 s3, v40, 36
	v_readlane_b32 s4, v40, 37
	v_readlane_b32 s5, v40, 38
	v_readlane_b32 s6, v40, 39
	v_readlane_b32 s7, v40, 40
	v_readlane_b32 s10, v40, 43
	v_readlane_b32 s12, v40, 45
	v_readlane_b32 s13, v40, 46
	v_readlane_b32 s14, v40, 47
	v_readlane_b32 s15, v40, 48
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v41, 33
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v41, 34
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v41, 35
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v41, 36
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v41, 37
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v41, 38
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v41, 39
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v41, 40
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v41, 41
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v41, 42
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v41, 43
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v41, 44
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s16, v41, 45
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s17, v41, 46
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s18, v41, 47
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s36, v36, 33
	v_readlane_b32 s44, v36, 41
	v_readlane_b32 s45, v36, 42
	s_waitcnt vmcnt(0)
	v_readlane_b32 s19, v41, 48
	v_readlane_b32 s46, v36, 43
	v_readlane_b32 s47, v36, 44
	v_readlane_b32 s48, v36, 45
	v_readlane_b32 s49, v36, 46
	v_readlane_b32 s50, v36, 47
	v_readlane_b32 s51, v36, 48
	s_mov_b64 s[20:21], s[44:45]
	v_mac_f32_e32 v15, s12, v29
	s_mov_b64 s[66:67], s[18:19]
	s_mov_b64 s[22:23], s[46:47]
	v_mac_f32_e32 v16, s20, v29
	v_readlane_b32 s72, v36, 49
	v_mac_f32_e32 v15, s14, v28
	s_mov_b64 s[64:65], s[16:17]
	s_mov_b32 s61, s13
	s_mov_b32 s63, s15
	v_readlane_b32 s37, v36, 34
	v_readlane_b32 s38, v36, 35
	v_readlane_b32 s39, v36, 36
	v_readlane_b32 s40, v36, 37
	v_readlane_b32 s41, v36, 38
	v_readlane_b32 s42, v36, 39
	v_readlane_b32 s43, v36, 40
	s_mov_b64 s[24:25], s[48:49]
	s_mov_b64 s[26:27], s[50:51]
	v_mac_f32_e32 v16, s22, v28
	v_readlane_b32 s73, v36, 50
	v_readlane_b32 s74, v36, 51
	v_readlane_b32 s75, v36, 52
	v_readlane_b32 s76, v36, 53
	v_readlane_b32 s77, v36, 54
	v_readlane_b32 s78, v36, 55
	v_readlane_b32 s79, v36, 56
	v_readlane_b32 s80, v36, 57
	v_readlane_b32 s81, v36, 58
	v_readlane_b32 s82, v36, 59
	v_readlane_b32 s83, v36, 60
	v_readlane_b32 s84, v36, 61
	v_readlane_b32 s85, v36, 62
	v_readlane_b32 s86, v36, 63
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s87, v35, 0
	s_mov_b64 s[20:21], s[80:81]
	s_mov_b64 s[22:23], s[82:83]
	s_mov_b64 s[24:25], s[84:85]
	s_mov_b64 s[26:27], s[86:87]
	v_mac_f32_e32 v17, s20, v29
	v_readlane_b32 s72, v35, 1
	v_mac_f32_e32 v17, s22, v28
	s_mov_b32 s53, s21
	s_mov_b32 s55, s23
	v_readlane_b32 s73, v35, 2
	v_readlane_b32 s74, v35, 3
	v_readlane_b32 s75, v35, 4
	v_readlane_b32 s76, v35, 5
	v_readlane_b32 s77, v35, 6
	v_readlane_b32 s78, v35, 7
	v_readlane_b32 s79, v35, 8
	v_readlane_b32 s80, v35, 9
	v_readlane_b32 s81, v35, 10
	v_readlane_b32 s82, v35, 11
	v_readlane_b32 s83, v35, 12
	v_readlane_b32 s84, v35, 13
	v_readlane_b32 s85, v35, 14
	v_readlane_b32 s86, v35, 15
	v_readlane_b32 s87, v35, 16
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v37, v35
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[20:21], s[80:81]
	s_mov_b64 s[22:23], s[82:83]
	v_mac_f32_e32 v18, s20, v29
	s_mov_b64 s[24:25], s[84:85]
	s_mov_b64 s[26:27], s[86:87]
	v_mac_f32_e32 v18, s22, v28
	s_mov_b32 s73, s21
	s_mov_b32 s75, s23
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v40, off, s[96:99], 0 offset:16 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s12, v40, 49
	v_readlane_b32 s20, v40, 57
	v_readlane_b32 s13, v40, 50
	v_readlane_b32 s14, v40, 51
	v_readlane_b32 s15, v40, 52
	v_readlane_b32 s16, v40, 53
	v_readlane_b32 s17, v40, 54
	v_readlane_b32 s18, v40, 55
	v_readlane_b32 s19, v40, 56
	v_readlane_b32 s21, v40, 58
	v_readlane_b32 s22, v40, 59
	v_readlane_b32 s23, v40, 60
	v_readlane_b32 s24, v40, 61
	v_readlane_b32 s25, v40, 62
	v_readlane_b32 s26, v40, 63
	v_readlane_b32 s27, v36, 0
	v_mac_f32_e32 v19, s20, v29
	v_mac_f32_e32 v19, s22, v28
	s_mov_b32 s81, s21
	s_mov_b32 s83, s23
	v_readlane_b32 s12, v36, 1
	v_readlane_b32 s20, v36, 9
	v_readlane_b32 s13, v36, 2
	v_readlane_b32 s14, v36, 3
	v_readlane_b32 s15, v36, 4
	v_readlane_b32 s16, v36, 5
	v_readlane_b32 s17, v36, 6
	v_readlane_b32 s18, v36, 7
	v_readlane_b32 s19, v36, 8
	v_readlane_b32 s21, v36, 10
	v_readlane_b32 s22, v36, 11
	v_readlane_b32 s23, v36, 12
	v_readlane_b32 s24, v36, 13
	v_readlane_b32 s25, v36, 14
	v_readlane_b32 s26, v36, 15
	v_readlane_b32 s27, v36, 16
	v_mac_f32_e32 v20, s20, v29
	v_mac_f32_e32 v20, s22, v28
	v_readlane_b32 s12, v36, 17
	v_readlane_b32 s20, v36, 25
	v_readlane_b32 s13, v36, 18
	v_readlane_b32 s14, v36, 19
	v_readlane_b32 s15, v36, 20
	v_readlane_b32 s16, v36, 21
	v_readlane_b32 s17, v36, 22
	v_readlane_b32 s18, v36, 23
	v_readlane_b32 s19, v36, 24
	v_readlane_b32 s21, v36, 26
	v_readlane_b32 s22, v36, 27
	v_readlane_b32 s23, v36, 28
	v_readlane_b32 s24, v36, 29
	v_readlane_b32 s25, v36, 30
	v_readlane_b32 s26, v36, 31
	v_readlane_b32 s27, v36, 32
	v_mac_f32_e32 v21, s20, v29
	v_mac_f32_e32 v21, s22, v28
	v_readlane_b32 s12, v37, 17
	v_readlane_b32 s20, v37, 25
	v_readlane_b32 s22, v37, 27
	v_mac_f32_e32 v22, s20, v29
	v_readlane_b32 s13, v37, 18
	v_mac_f32_e32 v22, s22, v28
	v_mul_u32_u24_e32 v28, 27, v26
	v_readlane_b32 s15, v37, 20
	v_cvt_f32_ubyte1_e32 v29, v28
	s_mov_b32 s13, s61
	v_readlane_b32 s14, v37, 19
	v_cvt_f32_ubyte3_e32 v28, v28
	s_mov_b32 s15, s63
	v_mac_f32_e32 v15, s13, v29
	v_mac_f32_e32 v15, s15, v28
	v_readlane_b32 s0, v36, 1
	v_readlane_b32 s9, v36, 10
	v_readlane_b32 s1, v36, 2
	v_readlane_b32 s2, v36, 3
	v_readlane_b32 s3, v36, 4
	v_readlane_b32 s4, v36, 5
	v_readlane_b32 s5, v36, 6
	v_readlane_b32 s6, v36, 7
	v_readlane_b32 s7, v36, 8
	v_readlane_b32 s8, v36, 9
	v_readlane_b32 s10, v36, 11
	v_readlane_b32 s11, v36, 12
	v_readlane_b32 s12, v36, 13
	v_readlane_b32 s13, v36, 14
	v_readlane_b32 s14, v36, 15
	v_readlane_b32 s15, v36, 16
	v_mac_f32_e32 v20, s9, v29
	v_mac_f32_e32 v20, s11, v28
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s21, v37, 26
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s16, v37, 21
	v_readlane_b32 s17, v37, 22
	v_readlane_b32 s18, v37, 23
	v_readlane_b32 s19, v37, 24
	v_readlane_b32 s23, v37, 28
	v_mac_f32_e32 v16, s45, v29
	v_mac_f32_e32 v17, s53, v29
	v_mac_f32_e32 v18, s73, v29
	v_mac_f32_e32 v19, s81, v29
	v_readlane_b32 s11, v36, 28
	v_mac_f32_e32 v21, s9, v29
	v_mac_f32_e32 v22, s21, v29
	s_mov_b64 s[16:17], s[64:65]
	v_mac_f32_e32 v16, s47, v28
	v_mac_f32_e32 v17, s55, v28
	v_mac_f32_e32 v18, s75, v28
	v_mac_f32_e32 v19, s83, v28
	v_readlane_b32 s8, v36, 25
	v_mac_f32_e32 v21, s11, v28
	v_mac_f32_e32 v22, s23, v28
	v_mul_u32_u24_e32 v28, 0x51, v27
	v_readlane_b32 s24, v37, 29
	v_readlane_b32 s25, v37, 30
	v_readlane_b32 s26, v37, 31
	v_readlane_b32 s27, v37, 32
	s_mov_b64 s[18:19], s[66:67]
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v41, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v41, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v41, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v41, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v41, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v41, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v41, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v41, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v41, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v41, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v41, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v41, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v41, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v41, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v41, 63
	v_readlane_b32 s15, v38, 0
	v_mac_f32_e32 v15, s8, v29
	v_mac_f32_e32 v15, s10, v28
	v_readlane_b32 s64, v37, 33
	v_readlane_b32 s0, v37, 49
	v_readlane_b32 s68, v37, 37
	v_readlane_b32 s69, v37, 38
	v_readlane_b32 s70, v37, 39
	v_readlane_b32 s71, v37, 40
	v_readlane_b32 s8, v37, 57
	v_readlane_b32 s14, v37, 63
	v_readlane_b32 s15, v33, 0
	v_readlane_b32 s65, v37, 34
	v_readlane_b32 s67, v37, 36
	v_readlane_b32 s1, v37, 50
	v_readlane_b32 s2, v37, 51
	v_readlane_b32 s3, v37, 52
	v_readlane_b32 s4, v37, 53
	v_readlane_b32 s5, v37, 54
	v_readlane_b32 s6, v37, 55
	v_readlane_b32 s7, v37, 56
	v_readlane_b32 s9, v37, 58
	v_readlane_b32 s10, v37, 59
	v_readlane_b32 s11, v37, 60
	v_readlane_b32 s12, v37, 61
	v_readlane_b32 s13, v37, 62
	v_mac_f32_e32 v17, s8, v29
	s_mov_b64 s[70:71], s[14:15]
	v_mac_f32_e32 v17, s10, v28
	s_mov_b64 s[68:69], s[12:13]
	s_mov_b32 s65, s9
	s_mov_b32 s67, s11
	v_readlane_b32 s0, v33, 33
	v_readlane_b32 s14, v33, 47
	v_readlane_b32 s15, v33, 48
	v_readlane_b32 s1, v33, 34
	v_readlane_b32 s2, v33, 35
	v_readlane_b32 s3, v33, 36
	v_readlane_b32 s4, v33, 37
	v_readlane_b32 s5, v33, 38
	v_readlane_b32 s6, v33, 39
	v_readlane_b32 s7, v33, 40
	v_readlane_b32 s8, v33, 41
	v_readlane_b32 s9, v33, 42
	v_readlane_b32 s10, v33, 43
	v_readlane_b32 s11, v33, 44
	v_readlane_b32 s12, v33, 45
	v_readlane_b32 s13, v33, 46
	s_mov_b64 s[86:87], s[14:15]
	s_mov_b64 s[84:85], s[12:13]
	s_mov_b64 s[82:83], s[10:11]
	s_mov_b64 s[80:81], s[8:9]
	v_readlane_b32 s0, v33, 49
	v_readlane_b32 s8, v33, 57
	v_readlane_b32 s1, v33, 50
	v_readlane_b32 s2, v33, 51
	v_readlane_b32 s3, v33, 52
	v_readlane_b32 s4, v33, 53
	v_readlane_b32 s5, v33, 54
	v_readlane_b32 s6, v33, 55
	v_readlane_b32 s7, v33, 56
	v_readlane_b32 s9, v33, 58
	v_readlane_b32 s10, v33, 59
	v_readlane_b32 s11, v33, 60
	v_readlane_b32 s12, v33, 61
	v_readlane_b32 s13, v33, 62
	v_readlane_b32 s14, v33, 63
	v_readlane_b32 s15, v34, 0
	v_mac_f32_e32 v19, s8, v29
	v_mac_f32_e32 v19, s10, v28
	s_mov_b32 s21, s9
	s_mov_b32 s23, s11
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_mac_f32_e32 v20, s8, v29
	v_mac_f32_e32 v20, s10, v28
	s_mov_b32 s57, s9
	s_mov_b32 s59, s11
	v_readlane_b32 s0, v33, 17
	v_readlane_b32 s8, v33, 25
	v_readlane_b32 s1, v33, 18
	v_readlane_b32 s2, v33, 19
	v_readlane_b32 s3, v33, 20
	v_readlane_b32 s4, v33, 21
	v_readlane_b32 s5, v33, 22
	v_readlane_b32 s6, v33, 23
	v_readlane_b32 s7, v33, 24
	v_readlane_b32 s9, v33, 26
	v_readlane_b32 s10, v33, 27
	v_readlane_b32 s11, v33, 28
	v_readlane_b32 s12, v33, 29
	v_readlane_b32 s13, v33, 30
	v_readlane_b32 s14, v33, 31
	v_readlane_b32 s15, v33, 32
	v_mac_f32_e32 v21, s8, v29
	v_mac_f32_e32 v21, s10, v28
	s_mov_b32 s45, s9
	s_mov_b32 s47, s11
	v_readlane_b32 s0, v34, 1
	v_readlane_b32 s72, v37, 41
	v_readlane_b32 s8, v34, 9
	v_readlane_b32 s74, v37, 43
	v_mac_f32_e32 v16, s72, v29
	v_mac_f32_e32 v18, s80, v29
	v_readlane_b32 s10, v34, 11
	v_mac_f32_e32 v22, s8, v29
	v_mac_f32_e32 v16, s74, v28
	v_mac_f32_e32 v18, s82, v28
	v_readlane_b32 s9, v34, 10
	v_mac_f32_e32 v22, s10, v28
	v_mul_u32_u24_e32 v28, 0x51, v26
	v_readlane_b32 s66, v37, 35
	v_readlane_b32 s73, v37, 42
	v_readlane_b32 s75, v37, 44
	v_readlane_b32 s76, v37, 45
	v_readlane_b32 s77, v37, 46
	v_readlane_b32 s78, v37, 47
	v_readlane_b32 s79, v37, 48
	v_readlane_b32 s1, v34, 2
	v_readlane_b32 s2, v34, 3
	v_readlane_b32 s3, v34, 4
	v_readlane_b32 s4, v34, 5
	v_readlane_b32 s5, v34, 6
	v_readlane_b32 s6, v34, 7
	v_readlane_b32 s7, v34, 8
	v_readlane_b32 s11, v34, 12
	v_readlane_b32 s12, v34, 13
	v_readlane_b32 s13, v34, 14
	v_readlane_b32 s14, v34, 15
	v_readlane_b32 s15, v34, 16
	v_cvt_f32_ubyte1_e32 v29, v28
	v_cvt_f32_ubyte3_e32 v28, v28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v41, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v41, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v41, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v41, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v41, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v41, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v41, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v41, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v41, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v41, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v41, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v41, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v41, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v41, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v15, s9, v29
	s_mov_b32 s9, s73
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v41, 63
	v_readlane_b32 s15, v38, 0
	v_mac_f32_e32 v15, s11, v28
	s_mov_b32 s11, s75
	v_mac_f32_e32 v16, s9, v29
	v_mac_f32_e32 v16, s11, v28
	v_readlane_b32 s0, v34, 1
	v_readlane_b32 s9, v34, 10
	s_mov_b32 s73, s65
	v_readlane_b32 s1, v34, 2
	v_readlane_b32 s2, v34, 3
	v_readlane_b32 s3, v34, 4
	v_readlane_b32 s4, v34, 5
	v_readlane_b32 s5, v34, 6
	v_readlane_b32 s6, v34, 7
	v_readlane_b32 s7, v34, 8
	v_readlane_b32 s8, v34, 9
	v_readlane_b32 s10, v34, 11
	v_readlane_b32 s11, v34, 12
	v_readlane_b32 s12, v34, 13
	v_readlane_b32 s13, v34, 14
	v_readlane_b32 s14, v34, 15
	v_readlane_b32 s15, v34, 16
	v_mac_f32_e32 v22, s9, v29
	s_mov_b32 s75, s67
	v_mac_f32_e32 v17, s73, v29
	v_mac_f32_e32 v18, s81, v29
	v_mac_f32_e32 v19, s21, v29
	v_mac_f32_e32 v20, s57, v29
	v_mac_f32_e32 v21, s45, v29
	v_mac_f32_e32 v22, s11, v28
	v_mul_u32_u24_e32 v27, 0xf3, v27
	v_readlane_b32 s0, v39, 17
	v_mac_f32_e32 v17, s75, v28
	v_mac_f32_e32 v18, s83, v28
	v_mac_f32_e32 v19, s23, v28
	v_mac_f32_e32 v20, s59, v28
	v_mac_f32_e32 v21, s47, v28
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s8, v39, 25
	v_cvt_f32_ubyte3_e32 v27, v27
	v_readlane_b32 s9, v39, 26
	v_readlane_b32 s10, v39, 27
	v_readlane_b32 s11, v39, 28
	v_readlane_b32 s12, v39, 29
	v_readlane_b32 s13, v39, 30
	v_readlane_b32 s14, v39, 31
	v_readlane_b32 s15, v39, 32
	v_mac_f32_e32 v15, s8, v28
	v_mac_f32_e32 v15, s10, v27
	s_mov_b32 s25, s9
	s_mov_b32 s27, s11
	s_mov_b64 s[8:9], s[88:89]
	v_readlane_b32 s1, v39, 18
	v_readlane_b32 s2, v39, 19
	v_readlane_b32 s3, v39, 20
	v_readlane_b32 s4, v39, 21
	v_readlane_b32 s5, v39, 22
	v_readlane_b32 s6, v39, 23
	v_readlane_b32 s7, v39, 24
	s_mov_b64 s[10:11], s[90:91]
	s_mov_b64 s[12:13], s[92:93]
	s_mov_b64 s[14:15], s[94:95]
	v_mac_f32_e32 v16, s8, v28
	v_mac_f32_e32 v16, s10, v27
	v_readlane_b32 s0, v34, 17
	s_mov_b64 s[52:53], s[76:77]
	v_readlane_b32 s8, v34, 25
	s_mov_b64 s[54:55], s[78:79]
	s_mov_b64 s[78:79], s[70:71]
	v_readlane_b32 s9, v34, 26
	v_readlane_b32 s10, v34, 27
	v_readlane_b32 s11, v34, 28
	v_mac_f32_e32 v17, s8, v28
	v_readlane_b32 s36, v39, 49
	s_mov_b64 s[76:77], s[68:69]
	v_readlane_b32 s1, v34, 18
	v_readlane_b32 s2, v34, 19
	v_readlane_b32 s3, v34, 20
	v_readlane_b32 s4, v34, 21
	v_readlane_b32 s5, v34, 22
	v_readlane_b32 s6, v34, 23
	v_readlane_b32 s7, v34, 24
	v_readlane_b32 s12, v34, 29
	v_readlane_b32 s13, v34, 30
	v_readlane_b32 s14, v34, 31
	v_readlane_b32 s15, v34, 32
	v_mac_f32_e32 v17, s10, v27
	s_mov_b32 s85, s9
	s_mov_b32 s87, s11
	v_readlane_b32 s37, v39, 50
	v_readlane_b32 s38, v39, 51
	v_readlane_b32 s39, v39, 52
	v_readlane_b32 s40, v39, 53
	v_readlane_b32 s41, v39, 54
	v_readlane_b32 s42, v39, 55
	v_readlane_b32 s43, v39, 56
	v_readlane_b32 s44, v39, 57
	v_readlane_b32 s45, v39, 58
	v_readlane_b32 s46, v39, 59
	v_readlane_b32 s47, v39, 60
	v_readlane_b32 s48, v39, 61
	v_readlane_b32 s49, v39, 62
	v_readlane_b32 s50, v39, 63
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 offset:8 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v18, s44, v28
	s_waitcnt vmcnt(0)
	v_readlane_b32 s56, v41, 1
	v_readlane_b32 s51, v41, 0
	v_mac_f32_e32 v18, s46, v27
	v_readlane_b32 s57, v41, 2
	v_readlane_b32 s58, v41, 3
	v_readlane_b32 s59, v41, 4
	v_readlane_b32 s60, v41, 5
	v_readlane_b32 s61, v41, 6
	v_readlane_b32 s62, v41, 7
	v_readlane_b32 s63, v41, 8
	v_readlane_b32 s64, v41, 9
	v_readlane_b32 s65, v41, 10
	v_readlane_b32 s66, v41, 11
	v_readlane_b32 s67, v41, 12
	v_readlane_b32 s68, v41, 13
	v_readlane_b32 s69, v41, 14
	v_readlane_b32 s70, v41, 15
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v20, s8, v28
	v_mac_f32_e32 v19, s64, v28
	v_mac_f32_e32 v20, s10, v27
	v_readlane_b32 s0, v34, 49
	v_readlane_b32 s71, v41, 16
	v_mac_f32_e32 v19, s66, v27
	s_mov_b32 s61, s65
	s_mov_b32 s63, s67
	s_mov_b64 s[64:65], s[68:69]
	v_readlane_b32 s8, v34, 57
	v_readlane_b32 s9, v34, 58
	s_mov_b64 s[66:67], s[70:71]
	v_readlane_b32 s1, v34, 50
	v_readlane_b32 s2, v34, 51
	v_readlane_b32 s3, v34, 52
	v_readlane_b32 s4, v34, 53
	v_readlane_b32 s5, v34, 54
	v_readlane_b32 s6, v34, 55
	v_readlane_b32 s7, v34, 56
	v_readlane_b32 s10, v34, 59
	v_readlane_b32 s11, v34, 60
	v_readlane_b32 s12, v34, 61
	v_readlane_b32 s13, v34, 62
	v_readlane_b32 s14, v34, 63
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s15, v39, 0
	v_mac_f32_e32 v21, s8, v28
	v_mac_f32_e32 v21, s10, v27
	v_readlane_b32 s0, v39, 1
	v_readlane_b32 s14, v39, 15
	v_readlane_b32 s15, v39, 16
	v_readlane_b32 s8, v39, 9
	v_readlane_b32 s9, v39, 10
	v_readlane_b32 s10, v39, 11
	v_readlane_b32 s11, v39, 12
	v_readlane_b32 s12, v39, 13
	v_readlane_b32 s13, v39, 14
	s_mov_b64 s[74:75], s[14:15]
	s_mov_b64 s[68:69], s[8:9]
	v_readlane_b32 s1, v39, 2
	v_readlane_b32 s2, v39, 3
	v_readlane_b32 s3, v39, 4
	v_readlane_b32 s4, v39, 5
	v_readlane_b32 s5, v39, 6
	v_readlane_b32 s6, v39, 7
	v_readlane_b32 s7, v39, 8
	s_mov_b64 s[70:71], s[10:11]
	v_mac_f32_e32 v22, s68, v28
	v_mul_u32_u24_e32 v26, 0xf3, v26
	s_mov_b64 s[72:73], s[12:13]
	v_mac_f32_e32 v22, s70, v27
	v_cvt_f32_ubyte1_e32 v27, v26
	v_readlane_b32 s0, v39, 33
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v15, s25, v27
	v_readlane_b32 s8, v39, 41
	v_readlane_b32 s9, v39, 42
	v_mac_f32_e32 v15, s27, v26
	v_readlane_b32 s1, v39, 34
	v_readlane_b32 s2, v39, 35
	v_readlane_b32 s3, v39, 36
	v_readlane_b32 s4, v39, 37
	v_readlane_b32 s5, v39, 38
	v_readlane_b32 s6, v39, 39
	v_readlane_b32 s7, v39, 40
	v_readlane_b32 s10, v39, 43
	v_readlane_b32 s11, v39, 44
	v_readlane_b32 s12, v39, 45
	v_readlane_b32 s13, v39, 46
	v_readlane_b32 s14, v39, 47
	v_readlane_b32 s15, v39, 48
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v39, off, s[96:99], 0 offset:12 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v16, s9, v27
	v_mac_f32_e32 v16, s11, v26
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v20, s9, v27
	v_mac_f32_e32 v20, s11, v26
	v_readlane_b32 s0, v34, 49
	v_readlane_b32 s9, v34, 58
	v_mac_f32_e32 v19, s61, v27
	v_readlane_b32 s11, v34, 60
	v_readlane_b32 s14, v34, 63
	v_readlane_b32 s15, v39, 0
	s_mov_b32 s57, s9
	v_mac_f32_e32 v17, s85, v27
	v_mac_f32_e32 v18, s45, v27
	v_mac_f32_e32 v19, s63, v26
	v_readlane_b32 s1, v34, 50
	v_readlane_b32 s2, v34, 51
	v_readlane_b32 s3, v34, 52
	v_readlane_b32 s4, v34, 53
	v_readlane_b32 s5, v34, 54
	v_readlane_b32 s6, v34, 55
	v_readlane_b32 s7, v34, 56
	v_readlane_b32 s8, v34, 57
	v_readlane_b32 s10, v34, 59
	v_readlane_b32 s12, v34, 61
	v_readlane_b32 s13, v34, 62
	s_mov_b64 s[62:63], s[14:15]
	s_mov_b32 s59, s11
	v_mac_f32_e32 v21, s57, v27
	v_mac_f32_e32 v22, s69, v27
	v_mac_f32_e32 v17, s87, v26
	v_mac_f32_e32 v18, s47, v26
	s_mov_b64 s[60:61], s[12:13]
	v_mac_f32_e32 v21, s59, v26
	v_mac_f32_e32 v22, s71, v26
	v_and_b32_e32 v26, 0xff00ff, v25
	v_readlane_b32 s0, v38, 49
	s_mov_b64 s[86:87], s[50:51]
	s_mov_b64 s[90:91], s[66:67]
	v_lshrrev_b32_e32 v25, 8, v25
	v_mul_u32_u24_e32 v27, 3, v26
	v_readlane_b32 s8, v38, 57
	v_readlane_b32 s9, v38, 58
	s_mov_b64 s[84:85], s[48:49]
	s_mov_b64 s[88:89], s[64:65]
	v_and_b32_e32 v25, 0xff00ff, v25
	v_cvt_f32_ubyte1_e32 v28, v27
	v_cvt_f32_ubyte3_e32 v27, v27
	v_readlane_b32 s1, v38, 50
	v_readlane_b32 s2, v38, 51
	v_readlane_b32 s3, v38, 52
	v_readlane_b32 s4, v38, 53
	v_readlane_b32 s5, v38, 54
	v_readlane_b32 s6, v38, 55
	v_readlane_b32 s7, v38, 56
	v_readlane_b32 s10, v38, 59
	v_readlane_b32 s11, v38, 60
	v_readlane_b32 s12, v38, 61
	v_readlane_b32 s13, v38, 62
	v_readlane_b32 s14, v38, 63
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 offset:4 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v40, 0
	s_mov_b64 s[82:83], s[14:15]
	s_mov_b64 s[80:81], s[12:13]
	v_readlane_b32 s0, v40, 1
	v_readlane_b32 s14, v40, 15
	v_readlane_b32 s15, v40, 16
	v_readlane_b32 s1, v40, 2
	v_readlane_b32 s2, v40, 3
	v_readlane_b32 s3, v40, 4
	v_readlane_b32 s4, v40, 5
	v_readlane_b32 s5, v40, 6
	v_readlane_b32 s6, v40, 7
	v_readlane_b32 s7, v40, 8
	v_readlane_b32 s8, v40, 9
	v_readlane_b32 s9, v40, 10
	v_readlane_b32 s10, v40, 11
	v_readlane_b32 s11, v40, 12
	v_readlane_b32 s12, v40, 13
	v_readlane_b32 s13, v40, 14
	s_mov_b64 s[70:71], s[14:15]
	s_mov_b64 s[68:69], s[12:13]
	v_readlane_b32 s0, v40, 17
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	s_mov_b64 s[66:67], s[14:15]
	s_mov_b64 s[64:65], s[12:13]
	v_readlane_b32 s0, v40, 33
	v_mac_f32_e32 v15, s80, v28
	v_mac_f32_e32 v16, s68, v28
	v_mac_f32_e32 v17, s64, v28
	v_readlane_b32 s8, v40, 41
	v_readlane_b32 s9, v40, 42
	v_mac_f32_e32 v15, s82, v27
	v_mac_f32_e32 v16, s70, v27
	v_mac_f32_e32 v17, s66, v27
	v_readlane_b32 s1, v40, 34
	v_readlane_b32 s2, v40, 35
	v_readlane_b32 s3, v40, 36
	v_readlane_b32 s4, v40, 37
	v_readlane_b32 s5, v40, 38
	v_readlane_b32 s6, v40, 39
	v_readlane_b32 s7, v40, 40
	v_readlane_b32 s10, v40, 43
	v_readlane_b32 s11, v40, 44
	v_readlane_b32 s12, v40, 45
	v_readlane_b32 s13, v40, 46
	v_readlane_b32 s14, v40, 47
	v_readlane_b32 s15, v40, 48
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[58:59], s[14:15]
	s_mov_b64 s[56:57], s[12:13]
	v_mac_f32_e32 v18, s56, v28
	v_mac_f32_e32 v18, s58, v27
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v38, 17
	v_readlane_b32 s14, v38, 31
	v_readlane_b32 s15, v38, 32
	v_readlane_b32 s36, v38, 1
	v_readlane_b32 s1, v38, 18
	v_readlane_b32 s2, v38, 19
	v_readlane_b32 s3, v38, 20
	v_readlane_b32 s4, v38, 21
	v_readlane_b32 s5, v38, 22
	v_readlane_b32 s6, v38, 23
	v_readlane_b32 s7, v38, 24
	v_readlane_b32 s8, v38, 25
	v_readlane_b32 s9, v38, 26
	v_readlane_b32 s10, v38, 27
	v_readlane_b32 s11, v38, 28
	v_readlane_b32 s12, v38, 29
	v_readlane_b32 s13, v38, 30
	s_mov_b64 s[26:27], s[14:15]
	v_readlane_b32 s48, v38, 13
	s_mov_b64 s[24:25], s[12:13]
	v_readlane_b32 s0, v38, 33
	v_readlane_b32 s50, v38, 15
	v_mac_f32_e32 v19, s48, v28
	v_mac_f32_e32 v20, s24, v28
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_readlane_b32 s37, v38, 2
	v_readlane_b32 s38, v38, 3
	v_readlane_b32 s39, v38, 4
	v_readlane_b32 s40, v38, 5
	v_readlane_b32 s41, v38, 6
	v_readlane_b32 s42, v38, 7
	v_readlane_b32 s43, v38, 8
	v_readlane_b32 s44, v38, 9
	v_readlane_b32 s45, v38, 10
	v_readlane_b32 s46, v38, 11
	v_readlane_b32 s47, v38, 12
	v_readlane_b32 s49, v38, 14
	v_readlane_b32 s51, v38, 16
	v_mac_f32_e32 v19, s50, v27
	v_mac_f32_e32 v20, s26, v27
	v_readlane_b32 s1, v38, 34
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s3, v38, 36
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_readlane_b32 s12, v38, 45
	v_readlane_b32 s13, v38, 46
	v_readlane_b32 s14, v38, 47
	v_readlane_b32 s15, v38, 48
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v35, v38
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[22:23], s[14:15]
	s_mov_b64 s[20:21], s[12:13]
	v_mac_f32_e32 v21, s20, v28
	v_mac_f32_e32 v21, s22, v27
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v40, 49
	v_readlane_b32 s12, v40, 61
	v_readlane_b32 s14, v40, 63
	v_mac_f32_e32 v22, s12, v28
	v_mac_f32_e32 v22, s14, v27
	v_mul_u32_u24_e32 v27, 3, v25
	v_readlane_b32 s13, v40, 62
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s15, v32, 0
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v15, s81, v28
	v_mac_f32_e32 v16, s69, v28
	v_mac_f32_e32 v17, s65, v28
	v_mac_f32_e32 v18, s57, v28
	v_mac_f32_e32 v19, s49, v28
	v_mac_f32_e32 v20, s25, v28
	v_mac_f32_e32 v21, s21, v28
	v_mac_f32_e32 v22, s13, v28
	v_readlane_b32 s8, v40, 57
	v_readlane_b32 s9, v40, 58
	v_mac_f32_e32 v15, s83, v27
	v_mac_f32_e32 v16, s71, v27
	v_mac_f32_e32 v17, s67, v27
	v_mac_f32_e32 v18, s59, v27
	v_mac_f32_e32 v19, s51, v27
	v_mac_f32_e32 v20, s27, v27
	v_mac_f32_e32 v21, s23, v27
	v_mac_f32_e32 v22, s15, v27
	v_mul_u32_u24_e32 v27, 9, v26
	v_readlane_b32 s1, v40, 50
	v_readlane_b32 s2, v40, 51
	v_readlane_b32 s3, v40, 52
	v_readlane_b32 s4, v40, 53
	v_readlane_b32 s5, v40, 54
	v_readlane_b32 s6, v40, 55
	v_readlane_b32 s7, v40, 56
	v_readlane_b32 s10, v40, 59
	v_readlane_b32 s11, v40, 60
	v_cvt_f32_ubyte1_e32 v28, v27
	v_cvt_f32_ubyte3_e32 v27, v27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v41, 17
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v41, 18
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v41, 19
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v41, 20
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v41, 21
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v41, 22
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v41, 23
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v41, 24
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v41, 25
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v41, 26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v41, 27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v41, 28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v41, 29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v41, 30
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v41, 31
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v41, 32
	s_mov_b64 s[22:23], s[14:15]
	s_mov_b64 s[20:21], s[12:13]
	v_readlane_b32 s0, v32, 49
	v_mac_f32_e32 v15, s20, v28
	v_readlane_b32 s8, v32, 57
	v_readlane_b32 s9, v32, 58
	v_mac_f32_e32 v15, s22, v27
	v_readlane_b32 s1, v32, 50
	v_readlane_b32 s2, v32, 51
	v_readlane_b32 s3, v32, 52
	v_readlane_b32 s4, v32, 53
	v_readlane_b32 s5, v32, 54
	v_readlane_b32 s6, v32, 55
	v_readlane_b32 s7, v32, 56
	v_readlane_b32 s10, v32, 59
	v_readlane_b32 s11, v32, 60
	v_readlane_b32 s12, v32, 61
	v_readlane_b32 s13, v32, 62
	v_readlane_b32 s14, v32, 63
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v38, off, s[96:99], 0 offset:16 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v38, 0
	s_mov_b64 s[82:83], s[14:15]
	s_mov_b64 s[80:81], s[12:13]
	v_readlane_b32 s0, v38, 1
	v_readlane_b32 s14, v38, 15
	v_readlane_b32 s15, v38, 16
	v_readlane_b32 s1, v38, 2
	v_readlane_b32 s2, v38, 3
	v_readlane_b32 s3, v38, 4
	v_readlane_b32 s4, v38, 5
	v_readlane_b32 s5, v38, 6
	v_readlane_b32 s6, v38, 7
	v_readlane_b32 s7, v38, 8
	v_readlane_b32 s8, v38, 9
	v_readlane_b32 s9, v38, 10
	v_readlane_b32 s10, v38, 11
	v_readlane_b32 s11, v38, 12
	v_readlane_b32 s12, v38, 13
	v_readlane_b32 s13, v38, 14
	s_mov_b64 s[70:71], s[14:15]
	s_mov_b64 s[68:69], s[12:13]
	v_readlane_b32 s0, v38, 17
	v_mac_f32_e32 v16, s80, v28
	v_mac_f32_e32 v17, s68, v28
	v_readlane_b32 s8, v38, 25
	v_readlane_b32 s9, v38, 26
	v_mac_f32_e32 v16, s82, v27
	v_mac_f32_e32 v17, s70, v27
	v_readlane_b32 s1, v38, 18
	v_readlane_b32 s2, v38, 19
	v_readlane_b32 s3, v38, 20
	v_readlane_b32 s4, v38, 21
	v_readlane_b32 s5, v38, 22
	v_readlane_b32 s6, v38, 23
	v_readlane_b32 s7, v38, 24
	v_readlane_b32 s10, v38, 27
	v_readlane_b32 s11, v38, 28
	v_readlane_b32 s12, v38, 29
	v_readlane_b32 s13, v38, 30
	v_readlane_b32 s14, v38, 31
	v_readlane_b32 s15, v38, 32
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[58:59], s[14:15]
	s_mov_b64 s[56:57], s[12:13]
	v_readlane_b32 s0, v32, 17
	v_readlane_b32 s14, v32, 31
	v_readlane_b32 s15, v32, 32
	v_readlane_b32 s1, v32, 18
	v_readlane_b32 s2, v32, 19
	v_readlane_b32 s3, v32, 20
	v_readlane_b32 s4, v32, 21
	v_readlane_b32 s5, v32, 22
	v_readlane_b32 s6, v32, 23
	v_readlane_b32 s7, v32, 24
	v_readlane_b32 s8, v32, 25
	v_readlane_b32 s9, v32, 26
	v_readlane_b32 s10, v32, 27
	v_readlane_b32 s11, v32, 28
	v_readlane_b32 s12, v32, 29
	v_readlane_b32 s13, v32, 30
	s_mov_b64 s[30:31], s[14:15]
	s_mov_b64 s[28:29], s[12:13]
	v_readlane_b32 s0, v32, 33
	v_readlane_b32 s14, v32, 47
	v_readlane_b32 s15, v32, 48
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s3, v32, 36
	v_readlane_b32 s4, v32, 37
	v_readlane_b32 s5, v32, 38
	v_readlane_b32 s6, v32, 39
	v_readlane_b32 s7, v32, 40
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s9, v32, 42
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s12, v32, 45
	v_readlane_b32 s13, v32, 46
	s_mov_b64 s[26:27], s[14:15]
	v_readlane_b32 s36, v32, 1
	s_mov_b64 s[24:25], s[12:13]
	v_readlane_b32 s0, v38, 33
	v_readlane_b32 s48, v32, 13
	v_readlane_b32 s12, v38, 45
	v_mac_f32_e32 v18, s56, v28
	v_readlane_b32 s50, v32, 15
	v_mac_f32_e32 v19, s48, v28
	v_mac_f32_e32 v20, s28, v28
	v_mac_f32_e32 v21, s24, v28
	v_readlane_b32 s14, v38, 47
	v_mac_f32_e32 v22, s12, v28
	v_mac_f32_e32 v18, s58, v27
	v_mac_f32_e32 v19, s50, v27
	v_mac_f32_e32 v20, s30, v27
	v_mac_f32_e32 v21, s26, v27
	v_mac_f32_e32 v22, s14, v27
	v_mul_u32_u24_e32 v27, 9, v25
	v_readlane_b32 s13, v38, 46
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s15, v38, 48
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v22, s13, v28
	v_mac_f32_e32 v15, s21, v28
	v_mac_f32_e32 v20, s29, v28
	v_mac_f32_e32 v21, s25, v28
	v_mac_f32_e32 v22, s15, v27
	s_mov_b64 s[12:13], s[16:17]
	v_readlane_b32 s49, v32, 14
	v_mac_f32_e32 v15, s23, v27
	v_mac_f32_e32 v20, s31, v27
	v_mac_f32_e32 v21, s27, v27
	s_mov_b64 s[14:15], s[18:19]
	v_readlane_b32 s16, v36, 33
	v_readlane_b32 s51, v32, 16
	v_mac_f32_e32 v16, s81, v28
	v_mac_f32_e32 v17, s69, v28
	v_mac_f32_e32 v18, s57, v28
	v_mac_f32_e32 v19, s49, v28
	v_readlane_b32 s30, v36, 47
	v_readlane_b32 s31, v36, 48
	v_mac_f32_e32 v16, s83, v27
	v_mac_f32_e32 v17, s71, v27
	v_mac_f32_e32 v18, s59, v27
	v_mac_f32_e32 v19, s51, v27
	v_mul_u32_u24_e32 v27, 27, v26
	v_readlane_b32 s28, v36, 45
	v_readlane_b32 s29, v36, 46
	s_mov_b64 s[70:71], s[30:31]
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s17, v36, 34
	v_readlane_b32 s18, v36, 35
	v_readlane_b32 s19, v36, 36
	v_readlane_b32 s20, v36, 37
	v_readlane_b32 s21, v36, 38
	v_readlane_b32 s22, v36, 39
	v_readlane_b32 s23, v36, 40
	v_readlane_b32 s24, v36, 41
	v_readlane_b32 s25, v36, 42
	v_readlane_b32 s26, v36, 43
	v_readlane_b32 s27, v36, 44
	s_mov_b64 s[68:69], s[28:29]
	v_readlane_b32 s8, v38, 41
	v_readlane_b32 s9, v38, 42
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v15, s12, v28
	v_mac_f32_e32 v16, s68, v28
	v_readlane_b32 s16, v36, 49
	v_readlane_b32 s37, v32, 2
	v_readlane_b32 s38, v32, 3
	v_readlane_b32 s39, v32, 4
	v_readlane_b32 s40, v32, 5
	v_readlane_b32 s41, v32, 6
	v_readlane_b32 s42, v32, 7
	v_readlane_b32 s43, v32, 8
	v_readlane_b32 s44, v32, 9
	v_readlane_b32 s45, v32, 10
	v_readlane_b32 s46, v32, 11
	v_readlane_b32 s47, v32, 12
	v_readlane_b32 s1, v38, 34
	v_readlane_b32 s2, v38, 35
	v_readlane_b32 s3, v38, 36
	v_readlane_b32 s4, v38, 37
	v_readlane_b32 s5, v38, 38
	v_readlane_b32 s6, v38, 39
	v_readlane_b32 s7, v38, 40
	v_readlane_b32 s10, v38, 43
	v_readlane_b32 s11, v38, 44
	v_mac_f32_e32 v15, s14, v27
	s_mov_b32 s65, s13
	s_mov_b32 s67, s15
	v_mac_f32_e32 v16, s70, v27
	v_readlane_b32 s17, v36, 50
	v_readlane_b32 s18, v36, 51
	v_readlane_b32 s19, v36, 52
	v_readlane_b32 s20, v36, 53
	v_readlane_b32 s21, v36, 54
	v_readlane_b32 s22, v36, 55
	v_readlane_b32 s23, v36, 56
	v_readlane_b32 s24, v36, 57
	v_readlane_b32 s25, v36, 58
	v_readlane_b32 s26, v36, 59
	v_readlane_b32 s27, v36, 60
	v_readlane_b32 s28, v36, 61
	v_readlane_b32 s29, v36, 62
	v_readlane_b32 s30, v36, 63
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v39, v37
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s31, v39, 0
	s_mov_b64 s[58:59], s[30:31]
	s_mov_b64 s[56:57], s[28:29]
	v_mac_f32_e32 v17, s56, v28
	v_readlane_b32 s36, v39, 1
	v_mac_f32_e32 v17, s58, v27
	v_readlane_b32 s37, v39, 2
	v_readlane_b32 s38, v39, 3
	v_readlane_b32 s39, v39, 4
	v_readlane_b32 s40, v39, 5
	v_readlane_b32 s41, v39, 6
	v_readlane_b32 s42, v39, 7
	v_readlane_b32 s43, v39, 8
	v_readlane_b32 s44, v39, 9
	v_readlane_b32 s45, v39, 10
	v_readlane_b32 s46, v39, 11
	v_readlane_b32 s47, v39, 12
	v_readlane_b32 s48, v39, 13
	v_readlane_b32 s49, v39, 14
	v_readlane_b32 s50, v39, 15
	v_readlane_b32 s51, v39, 16
	s_or_saveexec_b64 s[100:101], -1
	v_mov_b32_e32 v41, v39
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s16, v38, 49
	v_readlane_b32 s17, v38, 50
	v_readlane_b32 s18, v38, 51
	v_readlane_b32 s19, v38, 52
	v_readlane_b32 s20, v38, 53
	v_readlane_b32 s21, v38, 54
	v_readlane_b32 s22, v38, 55
	v_readlane_b32 s23, v38, 56
	v_readlane_b32 s24, v38, 57
	v_readlane_b32 s25, v38, 58
	v_readlane_b32 s26, v38, 59
	v_readlane_b32 s27, v38, 60
	v_readlane_b32 s12, v36, 1
	v_readlane_b32 s13, v36, 2
	v_readlane_b32 s14, v36, 3
	v_readlane_b32 s15, v36, 4
	v_readlane_b32 s16, v36, 5
	v_readlane_b32 s17, v36, 6
	v_readlane_b32 s18, v36, 7
	v_readlane_b32 s19, v36, 8
	v_readlane_b32 s20, v36, 9
	v_readlane_b32 s21, v36, 10
	v_readlane_b32 s22, v36, 11
	v_readlane_b32 s23, v36, 12
	v_readlane_b32 s8, v36, 17
	v_readlane_b32 s9, v36, 18
	v_readlane_b32 s10, v36, 19
	v_readlane_b32 s11, v36, 20
	v_readlane_b32 s12, v36, 21
	v_readlane_b32 s13, v36, 22
	v_readlane_b32 s14, v36, 23
	v_readlane_b32 s15, v36, 24
	v_readlane_b32 s16, v36, 25
	v_readlane_b32 s17, v36, 26
	v_readlane_b32 s18, v36, 27
	v_readlane_b32 s19, v36, 28
	v_readlane_b32 s4, v41, 17
	v_readlane_b32 s28, v38, 61
	v_readlane_b32 s24, v36, 13
	v_readlane_b32 s20, v36, 29
	v_readlane_b32 s16, v41, 29
	v_mac_f32_e32 v18, s48, v28
	v_readlane_b32 s30, v38, 63
	v_mac_f32_e32 v19, s28, v28
	v_readlane_b32 s26, v36, 15
	v_mac_f32_e32 v20, s24, v28
	v_readlane_b32 s22, v36, 31
	v_mac_f32_e32 v21, s20, v28
	v_readlane_b32 s18, v41, 31
	v_mac_f32_e32 v22, s16, v28
	v_mac_f32_e32 v18, s50, v27
	v_mac_f32_e32 v19, s30, v27
	v_mac_f32_e32 v20, s26, v27
	v_mac_f32_e32 v21, s22, v27
	v_mac_f32_e32 v22, s18, v27
	v_mul_u32_u24_e32 v27, 27, v25
	v_readlane_b32 s29, v38, 62
	v_readlane_b32 s25, v36, 14
	v_readlane_b32 s21, v36, 30
	v_readlane_b32 s17, v41, 30
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s31, v36, 0
	v_readlane_b32 s27, v36, 16
	v_readlane_b32 s23, v36, 32
	v_readlane_b32 s19, v41, 32
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v15, s65, v28
	v_mac_f32_e32 v16, s69, v28
	v_mac_f32_e32 v17, s57, v28
	v_mac_f32_e32 v18, s49, v28
	v_mac_f32_e32 v19, s29, v28
	v_mac_f32_e32 v20, s25, v28
	v_mac_f32_e32 v21, s21, v28
	v_mac_f32_e32 v22, s17, v28
	v_readlane_b32 s8, v41, 21
	v_readlane_b32 s9, v41, 22
	v_mac_f32_e32 v15, s67, v27
	v_mac_f32_e32 v16, s71, v27
	v_mac_f32_e32 v17, s59, v27
	v_mac_f32_e32 v18, s51, v27
	v_mac_f32_e32 v19, s31, v27
	v_mac_f32_e32 v20, s27, v27
	v_mac_f32_e32 v21, s23, v27
	v_mac_f32_e32 v22, s19, v27
	v_mul_u32_u24_e32 v27, 0x51, v26
	v_readlane_b32 s5, v41, 18
	v_readlane_b32 s6, v41, 19
	v_readlane_b32 s7, v41, 20
	v_readlane_b32 s10, v41, 23
	v_readlane_b32 s11, v41, 24
	v_readlane_b32 s12, v41, 25
	v_readlane_b32 s13, v41, 26
	v_readlane_b32 s14, v41, 27
	v_readlane_b32 s15, v41, 28
	v_cvt_f32_ubyte1_e32 v28, v27
	v_cvt_f32_ubyte3_e32 v27, v27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v40, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v40, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v40, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v40, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v40, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v40, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v40, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v40, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v40, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v40, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v40, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v40, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v40, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v40, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s16, v33, 33
	s_mov_b64 s[58:59], s[54:55]
	v_readlane_b32 s30, v33, 47
	v_readlane_b32 s31, v33, 48
	s_mov_b64 s[56:57], s[52:53]
	v_readlane_b32 s17, v33, 34
	v_readlane_b32 s18, v33, 35
	v_readlane_b32 s19, v33, 36
	v_readlane_b32 s20, v33, 37
	v_readlane_b32 s21, v33, 38
	v_readlane_b32 s22, v33, 39
	v_readlane_b32 s23, v33, 40
	v_readlane_b32 s24, v33, 41
	v_readlane_b32 s25, v33, 42
	v_readlane_b32 s26, v33, 43
	v_readlane_b32 s27, v33, 44
	v_readlane_b32 s28, v33, 45
	v_readlane_b32 s29, v33, 46
	s_mov_b64 s[54:55], s[30:31]
	s_mov_b64 s[52:53], s[28:29]
	v_readlane_b32 s16, v33, 49
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v40, 63
	v_readlane_b32 s15, v35, 0
	v_mac_f32_e32 v15, s12, v28
	v_readlane_b32 s17, v33, 50
	v_readlane_b32 s18, v33, 51
	v_readlane_b32 s19, v33, 52
	v_readlane_b32 s20, v33, 53
	v_readlane_b32 s21, v33, 54
	v_readlane_b32 s22, v33, 55
	v_readlane_b32 s23, v33, 56
	v_readlane_b32 s24, v33, 57
	v_readlane_b32 s25, v33, 58
	v_readlane_b32 s26, v33, 59
	v_readlane_b32 s27, v33, 60
	v_mac_f32_e32 v15, s14, v27
	s_mov_b32 s65, s13
	s_mov_b32 s67, s15
	v_readlane_b32 s12, v33, 1
	v_readlane_b32 s13, v33, 2
	v_readlane_b32 s14, v33, 3
	v_readlane_b32 s15, v33, 4
	v_readlane_b32 s16, v33, 5
	v_readlane_b32 s17, v33, 6
	v_readlane_b32 s18, v33, 7
	v_readlane_b32 s19, v33, 8
	v_readlane_b32 s20, v33, 9
	v_readlane_b32 s21, v33, 10
	v_readlane_b32 s22, v33, 11
	v_readlane_b32 s23, v33, 12
	v_readlane_b32 s8, v33, 17
	v_readlane_b32 s9, v33, 18
	v_readlane_b32 s10, v33, 19
	v_readlane_b32 s11, v33, 20
	v_readlane_b32 s12, v33, 21
	v_readlane_b32 s13, v33, 22
	v_readlane_b32 s14, v33, 23
	v_readlane_b32 s15, v33, 24
	v_readlane_b32 s16, v33, 25
	v_readlane_b32 s17, v33, 26
	v_readlane_b32 s18, v33, 27
	v_readlane_b32 s19, v33, 28
	v_readlane_b32 s4, v34, 1
	s_mov_b64 s[48:49], s[76:77]
	v_readlane_b32 s28, v33, 61
	v_readlane_b32 s24, v33, 13
	v_readlane_b32 s20, v33, 29
	v_readlane_b32 s16, v34, 13
	v_mac_f32_e32 v16, s56, v28
	s_mov_b64 s[50:51], s[78:79]
	v_mac_f32_e32 v17, s48, v28
	v_mac_f32_e32 v18, s52, v28
	v_readlane_b32 s30, v33, 63
	v_mac_f32_e32 v19, s28, v28
	v_readlane_b32 s26, v33, 15
	v_mac_f32_e32 v20, s24, v28
	v_readlane_b32 s22, v33, 31
	v_mac_f32_e32 v21, s20, v28
	v_readlane_b32 s18, v34, 15
	v_mac_f32_e32 v22, s16, v28
	v_mac_f32_e32 v16, s58, v27
	v_mac_f32_e32 v17, s50, v27
	v_mac_f32_e32 v18, s54, v27
	v_mac_f32_e32 v19, s30, v27
	v_mac_f32_e32 v20, s26, v27
	v_mac_f32_e32 v21, s22, v27
	v_mac_f32_e32 v22, s18, v27
	v_mul_u32_u24_e32 v27, 0x51, v25
	v_readlane_b32 s29, v33, 62
	v_readlane_b32 s25, v33, 14
	v_readlane_b32 s21, v33, 30
	v_readlane_b32 s17, v34, 14
	v_cvt_f32_ubyte1_e32 v28, v27
	v_readlane_b32 s31, v34, 0
	v_readlane_b32 s27, v33, 16
	v_readlane_b32 s23, v33, 32
	v_readlane_b32 s8, v34, 5
	v_readlane_b32 s9, v34, 6
	v_readlane_b32 s19, v34, 16
	v_cvt_f32_ubyte3_e32 v27, v27
	v_mac_f32_e32 v15, s65, v28
	v_mac_f32_e32 v16, s57, v28
	v_mac_f32_e32 v17, s49, v28
	v_mac_f32_e32 v18, s53, v28
	v_mac_f32_e32 v19, s29, v28
	v_mac_f32_e32 v20, s25, v28
	v_mac_f32_e32 v21, s21, v28
	v_mac_f32_e32 v22, s17, v28
	v_mul_u32_u24_e32 v26, 0xf3, v26
	v_readlane_b32 s5, v34, 2
	v_readlane_b32 s6, v34, 3
	v_readlane_b32 s7, v34, 4
	v_readlane_b32 s10, v34, 7
	v_readlane_b32 s11, v34, 8
	v_readlane_b32 s12, v34, 9
	v_readlane_b32 s13, v34, 10
	v_readlane_b32 s14, v34, 11
	v_readlane_b32 s15, v34, 12
	v_mac_f32_e32 v15, s67, v27
	v_mac_f32_e32 v16, s59, v27
	v_mac_f32_e32 v17, s51, v27
	v_mac_f32_e32 v18, s55, v27
	v_mac_f32_e32 v19, s31, v27
	v_mac_f32_e32 v20, s27, v27
	v_mac_f32_e32 v21, s23, v27
	v_mac_f32_e32 v22, s19, v27
	v_cvt_f32_ubyte1_e32 v27, v26
	v_cvt_f32_ubyte3_e32 v26, v26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 offset:12 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s44, v40, 17
	v_readlane_b32 s45, v40, 18
	v_readlane_b32 s46, v40, 19
	v_readlane_b32 s47, v40, 20
	v_readlane_b32 s48, v40, 21
	v_readlane_b32 s49, v40, 22
	v_readlane_b32 s50, v40, 23
	v_readlane_b32 s51, v40, 24
	v_readlane_b32 s52, v40, 25
	v_readlane_b32 s53, v40, 26
	v_readlane_b32 s54, v40, 27
	v_readlane_b32 s55, v40, 28
	v_readlane_b32 s56, v40, 29
	v_readlane_b32 s58, v40, 31
	v_mac_f32_e32 v15, s56, v27
	v_readlane_b32 s40, v40, 33
	v_readlane_b32 s57, v40, 30
	v_readlane_b32 s59, v40, 32
	v_mac_f32_e32 v15, s58, v26
	v_readlane_b32 s41, v40, 34
	v_readlane_b32 s42, v40, 35
	v_readlane_b32 s43, v40, 36
	v_readlane_b32 s44, v40, 37
	v_readlane_b32 s45, v40, 38
	v_readlane_b32 s46, v40, 39
	v_readlane_b32 s47, v40, 40
	v_readlane_b32 s48, v40, 41
	v_readlane_b32 s49, v40, 42
	v_readlane_b32 s50, v40, 43
	v_readlane_b32 s51, v40, 44
	v_readlane_b32 s52, v40, 45
	v_readlane_b32 s53, v40, 46
	v_readlane_b32 s54, v40, 47
	v_readlane_b32 s55, v40, 48
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s36, v34, 17
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s48, v34, 29
	s_mov_b64 s[28:29], s[84:85]
	s_mov_b64 s[24:25], s[88:89]
	v_readlane_b32 s12, v34, 45
	s_mov_b64 s[16:17], s[60:61]
	s_mov_b64 s[20:21], s[72:73]
	v_mac_f32_e32 v16, s52, v27
	v_readlane_b32 s50, v34, 31
	v_mac_f32_e32 v17, s48, v27
	s_mov_b64 s[30:31], s[86:87]
	v_mac_f32_e32 v18, s28, v27
	s_mov_b64 s[26:27], s[90:91]
	v_mac_f32_e32 v19, s24, v27
	v_readlane_b32 s14, v34, 47
	v_mac_f32_e32 v20, s12, v27
	s_mov_b64 s[18:19], s[62:63]
	v_mac_f32_e32 v21, s16, v27
	s_mov_b64 s[22:23], s[74:75]
	v_mac_f32_e32 v22, s20, v27
	v_mul_u32_u24_e32 v25, 0xf3, v25
	v_mac_f32_e32 v16, s54, v26
	v_mac_f32_e32 v17, s50, v26
	v_mac_f32_e32 v18, s30, v26
	v_mac_f32_e32 v19, s26, v26
	v_readlane_b32 s13, v34, 46
	v_mac_f32_e32 v20, s14, v26
	v_mac_f32_e32 v21, s18, v26
	v_mac_f32_e32 v22, s22, v26
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s15, v34, 48
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v20, s13, v26
	v_readlane_b32 s49, v34, 30
	v_mac_f32_e32 v20, s15, v25
	s_load_dwordx16 s[0:15], vcc, 0x50
	v_readlane_b32 s51, v34, 32
	v_mac_f32_e32 v15, s57, v26
	v_mac_f32_e32 v16, s53, v26
	v_mac_f32_e32 v17, s49, v26
	v_mac_f32_e32 v18, s29, v26
	v_mac_f32_e32 v19, s25, v26
	v_mac_f32_e32 v21, s17, v26
	v_mac_f32_e32 v22, s21, v26
	v_mac_f32_e32 v15, s59, v25
	v_mac_f32_e32 v16, s55, v25
	v_mac_f32_e32 v17, s51, v25
	v_mac_f32_e32 v18, s31, v25
	v_mac_f32_e32 v19, s27, v25
	v_mac_f32_e32 v21, s19, v25
	v_mac_f32_e32 v22, s23, v25
	v_and_b32_e32 v25, 0xff00ff, v24
	v_mul_u32_u24_e32 v26, 3, v25
	v_cvt_f32_ubyte1_e32 v27, v26
	v_cvt_f32_ubyte3_e32 v26, v26
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v15, s0, v27
	v_mac_f32_e32 v15, s2, v26
	v_writelane_b32 v33, s0, 33
	v_writelane_b32 v33, s1, 34
	v_writelane_b32 v33, s2, 35
	v_writelane_b32 v33, s3, 36
	v_writelane_b32 v33, s4, 37
	v_writelane_b32 v33, s5, 38
	v_writelane_b32 v33, s6, 39
	v_writelane_b32 v33, s7, 40
	v_writelane_b32 v33, s8, 41
	v_writelane_b32 v33, s9, 42
	v_writelane_b32 v33, s10, 43
	s_load_dwordx16 s[16:31], vcc, 0xd0
	v_writelane_b32 v33, s11, 44
	v_writelane_b32 v33, s12, 45
	v_writelane_b32 v33, s13, 46
	v_writelane_b32 v33, s14, 47
	v_writelane_b32 v33, s15, 48
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s16, v27
	s_mov_b64 s[4:5], s[20:21]
	v_mac_f32_e32 v16, s18, v26
	s_mov_b64 s[6:7], s[22:23]
	s_mov_b64 s[8:9], s[24:25]
	s_mov_b64 s[10:11], s[26:27]
	s_mov_b64 s[12:13], s[28:29]
	s_mov_b64 s[14:15], s[30:31]
	s_mov_b32 s1, s17
	s_mov_b32 s3, s19
	s_load_dwordx16 s[16:31], vcc, 0x150
	v_readlane_b32 s37, v34, 18
	v_readlane_b32 s38, v34, 19
	v_readlane_b32 s39, v34, 20
	v_readlane_b32 s40, v34, 21
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s16, v27
	s_mov_b64 s[82:83], s[30:31]
	v_mac_f32_e32 v17, s18, v26
	s_mov_b64 s[80:81], s[28:29]
	s_mov_b64 s[78:79], s[26:27]
	s_mov_b64 s[76:77], s[24:25]
	s_mov_b64 s[74:75], s[22:23]
	s_mov_b64 s[72:73], s[20:21]
	s_mov_b32 s69, s17
	s_mov_b32 s71, s19
	s_load_dwordx16 s[16:31], vcc, 0x1d0
	v_readlane_b32 s41, v34, 22
	v_readlane_b32 s42, v34, 23
	v_readlane_b32 s43, v34, 24
	v_readlane_b32 s44, v34, 25
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s16, v27
	v_mac_f32_e32 v18, s18, v26
	v_writelane_b32 v33, s16, 17
	v_writelane_b32 v33, s17, 18
	v_writelane_b32 v33, s18, 19
	v_writelane_b32 v33, s19, 20
	v_writelane_b32 v33, s20, 21
	v_writelane_b32 v33, s21, 22
	v_writelane_b32 v33, s22, 23
	v_writelane_b32 v33, s23, 24
	v_writelane_b32 v33, s24, 25
	v_writelane_b32 v33, s25, 26
	v_writelane_b32 v33, s26, 27
	v_writelane_b32 v33, s27, 28
	v_writelane_b32 v33, s28, 29
	v_writelane_b32 v33, s29, 30
	v_writelane_b32 v33, s30, 31
	v_writelane_b32 v33, s31, 32
	s_load_dwordx16 s[16:31], vcc, 0x250
	v_readlane_b32 s45, v34, 26
	v_readlane_b32 s46, v34, 27
	v_readlane_b32 s47, v34, 28
	s_load_dwordx16 s[36:51], vcc, 0x350
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s16, v27
	s_mov_b64 s[66:67], s[30:31]
	v_mac_f32_e32 v19, s18, v26
	s_mov_b64 s[64:65], s[28:29]
	s_mov_b64 s[62:63], s[26:27]
	s_mov_b64 s[60:61], s[24:25]
	s_mov_b64 s[58:59], s[22:23]
	s_mov_b64 s[56:57], s[20:21]
	s_mov_b32 s53, s17
	s_mov_b32 s55, s19
	s_load_dwordx16 s[16:31], vcc, 0x2d0
	v_writelane_b32 v34, s36, 33
	v_writelane_b32 v34, s37, 34
	v_writelane_b32 v34, s38, 35
	v_writelane_b32 v34, s39, 36
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v20, s16, v27
	v_mac_f32_e32 v20, s18, v26
	v_writelane_b32 v36, s16, 1
	v_writelane_b32 v36, s17, 2
	v_writelane_b32 v36, s18, 3
	v_writelane_b32 v36, s19, 4
	v_writelane_b32 v36, s20, 5
	v_writelane_b32 v36, s21, 6
	v_writelane_b32 v36, s22, 7
	v_writelane_b32 v36, s23, 8
	v_writelane_b32 v36, s24, 9
	v_writelane_b32 v36, s25, 10
	v_writelane_b32 v36, s26, 11
	v_writelane_b32 v36, s27, 12
	v_writelane_b32 v36, s28, 13
	v_writelane_b32 v34, s40, 37
	v_writelane_b32 v36, s29, 14
	v_writelane_b32 v34, s41, 38
	v_writelane_b32 v36, s30, 15
	v_writelane_b32 v34, s42, 39
	v_writelane_b32 v36, s31, 16
	v_writelane_b32 v34, s43, 40
	s_load_dwordx16 s[16:31], vcc, 0x3d0
	v_writelane_b32 v34, s44, 41
	v_writelane_b32 v34, s45, 42
	v_writelane_b32 v34, s46, 43
	v_writelane_b32 v34, s47, 44
	v_writelane_b32 v34, s48, 45
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v27
	v_writelane_b32 v34, s49, 46
	v_mac_f32_e32 v22, s18, v26
	v_writelane_b32 v32, s16, 33
	v_writelane_b32 v34, s50, 47
	v_writelane_b32 v32, s17, 34
	v_writelane_b32 v34, s51, 48
	v_writelane_b32 v32, s18, 35
	v_readlane_b32 s36, v34, 33
	v_writelane_b32 v32, s19, 36
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s38, v34, 35
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	v_writelane_b32 v32, s20, 37
	v_lshrrev_b32_e32 v24, 8, v24
	v_mac_f32_e32 v21, s36, v27
	v_readlane_b32 s36, v34, 33
	v_writelane_b32 v32, s21, 38
	v_and_b32_e32 v24, 0xff00ff, v24
	v_readlane_b32 s38, v34, 35
	v_writelane_b32 v32, s22, 39
	v_mac_f32_e32 v21, s38, v26
	v_writelane_b32 v32, s23, 40
	v_mul_u32_u24_e32 v26, 3, v24
	v_writelane_b32 v32, s24, 41
	v_cvt_f32_ubyte1_e32 v27, v26
	v_writelane_b32 v32, s25, 42
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v16, s1, v27
	s_mov_b64 s[94:95], s[14:15]
	v_writelane_b32 v32, s26, 43
	v_mac_f32_e32 v16, s3, v26
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b64 s[90:91], s[10:11]
	s_mov_b64 s[88:89], s[8:9]
	s_mov_b64 s[86:87], s[6:7]
	s_mov_b64 s[84:85], s[4:5]
	v_readlane_b32 s0, v33, 17
	v_writelane_b32 v32, s27, 44
	v_readlane_b32 s1, v33, 18
	v_writelane_b32 v32, s28, 45
	v_readlane_b32 s2, v33, 19
	v_readlane_b32 s3, v33, 20
	v_readlane_b32 s4, v33, 21
	v_readlane_b32 s5, v33, 22
	v_readlane_b32 s6, v33, 23
	v_readlane_b32 s7, v33, 24
	v_readlane_b32 s8, v33, 25
	v_readlane_b32 s9, v33, 26
	v_readlane_b32 s10, v33, 27
	v_readlane_b32 s11, v33, 28
	v_readlane_b32 s12, v33, 29
	v_readlane_b32 s13, v33, 30
	v_readlane_b32 s14, v33, 31
	v_readlane_b32 s15, v33, 32
	v_mac_f32_e32 v18, s1, v27
	v_writelane_b32 v32, s29, 46
	v_mac_f32_e32 v18, s3, v26
	v_readlane_b32 s0, v36, 1
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	v_writelane_b32 v32, s30, 47
	v_readlane_b32 s1, v36, 2
	v_writelane_b32 v32, s31, 48
	v_readlane_b32 s2, v36, 3
	v_readlane_b32 s3, v36, 4
	v_readlane_b32 s4, v36, 5
	v_readlane_b32 s5, v36, 6
	v_readlane_b32 s6, v36, 7
	v_readlane_b32 s7, v36, 8
	v_readlane_b32 s8, v36, 9
	v_readlane_b32 s9, v36, 10
	v_readlane_b32 s10, v36, 11
	v_readlane_b32 s11, v36, 12
	v_readlane_b32 s12, v36, 13
	v_readlane_b32 s13, v36, 14
	v_readlane_b32 s14, v36, 15
	v_readlane_b32 s15, v36, 16
	v_mac_f32_e32 v20, s1, v27
	v_readlane_b32 s36, v34, 33
	v_readlane_b32 s16, v33, 33
	v_mac_f32_e32 v20, s3, v26
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s38, v34, 35
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	v_readlane_b32 s0, v32, 33
	v_readlane_b32 s17, v33, 34
	v_mac_f32_e32 v21, s37, v27
	v_readlane_b32 s36, v34, 33
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s19, v33, 36
	v_mac_f32_e32 v15, s17, v27
	v_mac_f32_e32 v17, s69, v27
	v_mac_f32_e32 v19, s53, v27
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s38, v34, 35
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	v_readlane_b32 s3, v32, 36
	v_mac_f32_e32 v22, s1, v27
	v_mac_f32_e32 v15, s19, v26
	v_mac_f32_e32 v17, s71, v26
	v_mac_f32_e32 v19, s55, v26
	v_mac_f32_e32 v21, s39, v26
	v_mac_f32_e32 v22, s3, v26
	v_mul_u32_u24_e32 v26, 9, v25
	v_readlane_b32 s36, v36, 1
	v_cvt_f32_ubyte1_e32 v27, v26
	v_readlane_b32 s44, v36, 9
	v_cvt_f32_ubyte3_e32 v26, v26
	v_readlane_b32 s37, v36, 2
	v_readlane_b32 s38, v36, 3
	v_readlane_b32 s39, v36, 4
	v_readlane_b32 s40, v36, 5
	v_readlane_b32 s41, v36, 6
	v_readlane_b32 s42, v36, 7
	v_readlane_b32 s43, v36, 8
	v_readlane_b32 s45, v36, 10
	v_readlane_b32 s46, v36, 11
	v_readlane_b32 s47, v36, 12
	v_readlane_b32 s48, v36, 13
	v_readlane_b32 s49, v36, 14
	v_readlane_b32 s50, v36, 15
	v_readlane_b32 s51, v36, 16
	v_mac_f32_e32 v20, s44, v27
	v_mac_f32_e32 v20, s46, v26
	v_readlane_b32 s36, v34, 33
	v_readlane_b32 s20, v33, 37
	v_readlane_b32 s21, v33, 38
	v_readlane_b32 s22, v33, 39
	v_readlane_b32 s23, v33, 40
	v_readlane_b32 s24, v33, 41
	v_readlane_b32 s25, v33, 42
	v_readlane_b32 s26, v33, 43
	v_readlane_b32 s27, v33, 44
	v_readlane_b32 s28, v33, 45
	v_readlane_b32 s29, v33, 46
	v_readlane_b32 s30, v33, 47
	v_readlane_b32 s31, v33, 48
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s38, v34, 35
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	s_mov_b64 s[68:69], s[72:73]
	s_mov_b64 s[20:21], s[56:57]
	v_mac_f32_e32 v21, s44, v27
	v_readlane_b32 s36, v34, 33
	s_mov_b64 s[70:71], s[74:75]
	s_mov_b64 s[72:73], s[76:77]
	s_mov_b64 s[74:75], s[78:79]
	s_mov_b64 s[76:77], s[80:81]
	s_mov_b64 s[78:79], s[82:83]
	s_mov_b64 s[22:23], s[58:59]
	s_mov_b64 s[24:25], s[60:61]
	s_mov_b64 s[26:27], s[62:63]
	s_mov_b64 s[28:29], s[64:65]
	s_mov_b64 s[30:31], s[66:67]
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s4, v32, 37
	v_readlane_b32 s5, v32, 38
	v_readlane_b32 s6, v32, 39
	v_readlane_b32 s7, v32, 40
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s9, v32, 42
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s12, v32, 45
	v_readlane_b32 s13, v32, 46
	v_readlane_b32 s14, v32, 47
	v_readlane_b32 s15, v32, 48
	s_mov_b64 s[56:57], s[68:69]
	v_readlane_b32 s37, v34, 34
	v_readlane_b32 s38, v34, 35
	v_readlane_b32 s39, v34, 36
	v_readlane_b32 s40, v34, 37
	v_readlane_b32 s41, v34, 38
	v_readlane_b32 s42, v34, 39
	v_readlane_b32 s43, v34, 40
	v_readlane_b32 s44, v34, 41
	v_readlane_b32 s45, v34, 42
	v_readlane_b32 s46, v34, 43
	v_readlane_b32 s47, v34, 44
	v_readlane_b32 s48, v34, 45
	v_readlane_b32 s49, v34, 46
	v_readlane_b32 s50, v34, 47
	v_readlane_b32 s51, v34, 48
	v_readlane_b32 s0, v33, 33
	s_mov_b64 s[58:59], s[70:71]
	s_mov_b64 s[60:61], s[72:73]
	s_mov_b64 s[62:63], s[74:75]
	s_mov_b64 s[64:65], s[76:77]
	s_mov_b64 s[66:67], s[78:79]
	v_readlane_b32 s68, v33, 17
	v_mac_f32_e32 v21, s46, v26
	v_readlane_b32 s36, v32, 33
	v_readlane_b32 s8, v33, 41
	v_readlane_b32 s76, v33, 25
	v_readlane_b32 s44, v32, 41
	v_readlane_b32 s10, v33, 43
	v_mac_f32_e32 v15, s8, v27
	v_mac_f32_e32 v16, s88, v27
	v_mac_f32_e32 v17, s60, v27
	v_readlane_b32 s78, v33, 27
	v_mac_f32_e32 v18, s76, v27
	v_mac_f32_e32 v19, s24, v27
	v_readlane_b32 s46, v32, 43
	v_mac_f32_e32 v22, s44, v27
	v_mac_f32_e32 v15, s10, v26
	v_mac_f32_e32 v16, s90, v26
	v_mac_f32_e32 v17, s62, v26
	v_mac_f32_e32 v18, s78, v26
	v_mac_f32_e32 v19, s26, v26
	v_readlane_b32 s45, v32, 42
	v_mac_f32_e32 v22, s46, v26
	v_mul_u32_u24_e32 v26, 9, v24
	v_readlane_b32 s9, v33, 42
	v_readlane_b32 s40, v32, 37
	v_readlane_b32 s41, v32, 38
	v_readlane_b32 s42, v32, 39
	v_readlane_b32 s43, v32, 40
	v_readlane_b32 s47, v32, 44
	v_readlane_b32 s48, v32, 45
	v_readlane_b32 s49, v32, 46
	v_readlane_b32 s50, v32, 47
	v_readlane_b32 s51, v32, 48
	v_cvt_f32_ubyte1_e32 v27, v26
	s_mov_b32 s45, s89
	v_readlane_b32 s11, v33, 44
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v15, s9, v27
	s_mov_b64 s[40:41], s[84:85]
	s_mov_b64 s[48:49], s[92:93]
	s_mov_b32 s47, s91
	v_mac_f32_e32 v16, s45, v27
	v_readlane_b32 s18, v33, 35
	v_readlane_b32 s1, v33, 34
	v_readlane_b32 s2, v33, 35
	v_readlane_b32 s3, v33, 36
	v_readlane_b32 s4, v33, 37
	v_readlane_b32 s5, v33, 38
	v_readlane_b32 s6, v33, 39
	v_readlane_b32 s7, v33, 40
	v_readlane_b32 s12, v33, 45
	v_readlane_b32 s13, v33, 46
	v_readlane_b32 s14, v33, 47
	v_readlane_b32 s15, v33, 48
	v_readlane_b32 s69, v33, 18
	v_readlane_b32 s70, v33, 19
	v_readlane_b32 s71, v33, 20
	v_readlane_b32 s72, v33, 21
	v_readlane_b32 s73, v33, 22
	v_readlane_b32 s74, v33, 23
	v_readlane_b32 s75, v33, 24
	v_readlane_b32 s77, v33, 26
	v_readlane_b32 s79, v33, 28
	v_readlane_b32 s80, v33, 29
	v_readlane_b32 s81, v33, 30
	v_readlane_b32 s82, v33, 31
	v_readlane_b32 s83, v33, 32
	v_readlane_b32 s37, v32, 34
	v_readlane_b32 s38, v32, 35
	v_readlane_b32 s39, v32, 36
	v_mac_f32_e32 v15, s11, v26
	s_mov_b64 s[42:43], s[86:87]
	s_mov_b64 s[50:51], s[94:95]
	v_mac_f32_e32 v16, s47, v26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v39, off, s[96:99], 0 offset:4 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v39, s36, 17
	v_writelane_b32 v39, s37, 18
	v_writelane_b32 v39, s38, 19
	v_writelane_b32 v39, s39, 20
	v_writelane_b32 v39, s40, 21
	v_writelane_b32 v39, s41, 22
	v_writelane_b32 v39, s42, 23
	v_writelane_b32 v39, s43, 24
	v_writelane_b32 v39, s44, 25
	v_writelane_b32 v39, s45, 26
	v_writelane_b32 v39, s46, 27
	v_writelane_b32 v39, s47, 28
	v_writelane_b32 v39, s48, 29
	v_writelane_b32 v39, s49, 30
	v_writelane_b32 v39, s50, 31
	v_writelane_b32 v39, s51, 32
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v17, s61, v27
	v_mac_f32_e32 v17, s63, v26
	v_writelane_b32 v35, s52, 1
	v_writelane_b32 v35, s53, 2
	v_writelane_b32 v35, s54, 3
	v_writelane_b32 v35, s55, 4
	v_writelane_b32 v35, s56, 5
	v_writelane_b32 v35, s57, 6
	v_writelane_b32 v35, s58, 7
	v_writelane_b32 v35, s59, 8
	v_writelane_b32 v35, s60, 9
	v_writelane_b32 v35, s61, 10
	v_writelane_b32 v35, s62, 11
	v_writelane_b32 v35, s63, 12
	v_writelane_b32 v35, s64, 13
	v_writelane_b32 v35, s65, 14
	v_writelane_b32 v35, s66, 15
	s_mov_b64 s[4:5], s[20:21]
	s_mov_b64 s[12:13], s[28:29]
	s_mov_b32 s9, s25
	v_writelane_b32 v35, s67, 16
	s_mov_b64 s[6:7], s[22:23]
	s_mov_b64 s[14:15], s[30:31]
	s_mov_b32 s11, s27
	v_mac_f32_e32 v19, s9, v27
	v_mac_f32_e32 v19, s11, v26
	v_writelane_b32 v35, s0, 17
	v_writelane_b32 v35, s1, 18
	v_writelane_b32 v35, s2, 19
	v_writelane_b32 v35, s3, 20
	v_writelane_b32 v35, s4, 21
	v_writelane_b32 v35, s5, 22
	v_writelane_b32 v35, s6, 23
	v_writelane_b32 v35, s7, 24
	v_writelane_b32 v35, s8, 25
	v_writelane_b32 v35, s9, 26
	v_writelane_b32 v35, s10, 27
	v_writelane_b32 v35, s11, 28
	v_writelane_b32 v35, s12, 29
	v_writelane_b32 v35, s13, 30
	v_writelane_b32 v35, s14, 31
	v_readlane_b32 s16, v36, 1
	v_writelane_b32 v35, s15, 32
	v_readlane_b32 s25, v36, 10
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s27, v36, 12
	v_mac_f32_e32 v20, s25, v27
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	v_mac_f32_e32 v20, s27, v26
	s_mov_b32 s25, s9
	s_mov_b32 s27, s11
	v_readlane_b32 s0, v32, 33
	v_readlane_b32 s9, v32, 42
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s3, v32, 36
	v_readlane_b32 s4, v32, 37
	v_readlane_b32 s5, v32, 38
	v_readlane_b32 s6, v32, 39
	v_readlane_b32 s7, v32, 40
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s12, v32, 45
	v_readlane_b32 s13, v32, 46
	v_readlane_b32 s14, v32, 47
	v_readlane_b32 s15, v32, 48
	v_mac_f32_e32 v22, s9, v27
	v_mac_f32_e32 v22, s11, v26
	s_load_dwordx16 s[0:15], vcc, 0x60
	v_mac_f32_e32 v18, s77, v27
	v_mac_f32_e32 v21, s25, v27
	v_mac_f32_e32 v18, s79, v26
	v_mac_f32_e32 v21, s27, v26
	v_mul_u32_u24_e32 v26, 27, v25
	v_cvt_f32_ubyte1_e32 v27, v26
	v_cvt_f32_ubyte3_e32 v26, v26
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v15, s0, v27
	v_mac_f32_e32 v15, s2, v26
	v_writelane_b32 v40, s0, 17
	v_writelane_b32 v40, s1, 18
	v_writelane_b32 v40, s2, 19
	v_writelane_b32 v40, s3, 20
	v_writelane_b32 v40, s4, 21
	v_writelane_b32 v40, s5, 22
	v_writelane_b32 v40, s6, 23
	v_writelane_b32 v40, s7, 24
	v_writelane_b32 v40, s8, 25
	v_writelane_b32 v40, s9, 26
	v_writelane_b32 v40, s10, 27
	v_writelane_b32 v40, s11, 28
	v_writelane_b32 v40, s12, 29
	v_writelane_b32 v40, s13, 30
	v_writelane_b32 v40, s14, 31
	v_writelane_b32 v40, s15, 32
	s_load_dwordx16 s[0:15], vcc, 0xe0
	v_readlane_b32 s17, v36, 2
	v_readlane_b32 s18, v36, 3
	v_readlane_b32 s19, v36, 4
	v_readlane_b32 s20, v36, 5
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s0, v27
	s_mov_b64 s[50:51], s[14:15]
	v_mac_f32_e32 v16, s2, v26
	s_mov_b64 s[48:49], s[12:13]
	s_mov_b64 s[46:47], s[10:11]
	s_mov_b64 s[44:45], s[8:9]
	s_mov_b64 s[42:43], s[6:7]
	s_mov_b64 s[40:41], s[4:5]
	s_mov_b32 s37, s1
	s_mov_b32 s39, s3
	s_load_dwordx16 s[0:15], vcc, 0x160
	v_readlane_b32 s21, v36, 6
	v_readlane_b32 s22, v36, 7
	v_readlane_b32 s23, v36, 8
	v_readlane_b32 s24, v36, 9
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v17, s0, v27
	s_mov_b64 s[66:67], s[14:15]
	v_mac_f32_e32 v17, s2, v26
	s_mov_b64 s[64:65], s[12:13]
	s_mov_b64 s[62:63], s[10:11]
	s_mov_b64 s[60:61], s[8:9]
	s_mov_b64 s[58:59], s[6:7]
	s_mov_b64 s[56:57], s[4:5]
	s_mov_b32 s53, s1
	s_mov_b32 s55, s3
	s_load_dwordx16 s[0:15], vcc, 0x1e0
	v_readlane_b32 s26, v36, 11
	v_readlane_b32 s28, v36, 13
	v_readlane_b32 s29, v36, 14
	v_readlane_b32 s30, v36, 15
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v18, s0, v27
	s_mov_b64 s[82:83], s[14:15]
	v_mac_f32_e32 v18, s2, v26
	s_mov_b64 s[80:81], s[12:13]
	s_mov_b64 s[78:79], s[10:11]
	s_mov_b64 s[76:77], s[8:9]
	s_mov_b64 s[74:75], s[6:7]
	s_mov_b64 s[72:73], s[4:5]
	s_mov_b32 s69, s1
	s_mov_b32 s71, s3
	s_load_dwordx16 s[0:15], vcc, 0x260
	v_readlane_b32 s31, v36, 16
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v19, s0, v27
	v_mac_f32_e32 v19, s2, v26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s0, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s1, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s2, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s3, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s4, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s5, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s6, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s7, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s8, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s9, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s10, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s11, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s12, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s13, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s14, 63
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_load_dwordx16 s[16:31], vcc, 0x360
	v_writelane_b32 v35, s15, 0
	s_load_dwordx16 s[0:15], vcc, 0x2e0
	s_waitcnt lgkmcnt(0)
	v_writelane_b32 v36, s16, 17
	v_writelane_b32 v36, s17, 18
	v_writelane_b32 v36, s18, 19
	v_writelane_b32 v36, s19, 20
	v_writelane_b32 v36, s20, 21
	v_writelane_b32 v36, s21, 22
	v_writelane_b32 v36, s22, 23
	v_writelane_b32 v36, s23, 24
	v_writelane_b32 v36, s24, 25
	v_writelane_b32 v36, s25, 26
	v_writelane_b32 v36, s26, 27
	v_writelane_b32 v36, s27, 28
	v_writelane_b32 v36, s28, 29
	v_writelane_b32 v36, s29, 30
	v_writelane_b32 v36, s30, 31
	v_writelane_b32 v36, s31, 32
	v_readlane_b32 s16, v36, 17
	v_readlane_b32 s17, v36, 18
	v_readlane_b32 s18, v36, 19
	v_readlane_b32 s19, v36, 20
	v_readlane_b32 s20, v36, 21
	v_readlane_b32 s21, v36, 22
	v_readlane_b32 s22, v36, 23
	v_readlane_b32 s23, v36, 24
	v_readlane_b32 s24, v36, 25
	v_readlane_b32 s25, v36, 26
	v_readlane_b32 s26, v36, 27
	v_readlane_b32 s27, v36, 28
	v_readlane_b32 s28, v36, 29
	v_readlane_b32 s29, v36, 30
	v_readlane_b32 s30, v36, 31
	v_readlane_b32 s31, v36, 32
	v_mac_f32_e32 v21, s16, v27
	v_readlane_b32 s16, v36, 17
	v_readlane_b32 s17, v36, 18
	v_readlane_b32 s18, v36, 19
	v_readlane_b32 s19, v36, 20
	v_readlane_b32 s20, v36, 21
	v_readlane_b32 s21, v36, 22
	v_readlane_b32 s22, v36, 23
	v_readlane_b32 s23, v36, 24
	v_readlane_b32 s24, v36, 25
	v_readlane_b32 s25, v36, 26
	v_readlane_b32 s26, v36, 27
	v_readlane_b32 s27, v36, 28
	v_readlane_b32 s28, v36, 29
	v_readlane_b32 s29, v36, 30
	v_readlane_b32 s30, v36, 31
	v_readlane_b32 s31, v36, 32
	v_mac_f32_e32 v21, s18, v26
	s_load_dwordx16 s[16:31], vcc, 0x3e0
	v_mac_f32_e32 v20, s0, v27
	v_mac_f32_e32 v20, s2, v26
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v27
	v_mac_f32_e32 v22, s18, v26
	v_writelane_b32 v33, s16, 1
	v_writelane_b32 v33, s17, 2
	v_writelane_b32 v33, s18, 3
	v_writelane_b32 v33, s19, 4
	v_writelane_b32 v33, s20, 5
	v_writelane_b32 v33, s21, 6
	v_writelane_b32 v33, s22, 7
	v_writelane_b32 v33, s23, 8
	v_writelane_b32 v33, s24, 9
	v_writelane_b32 v33, s25, 10
	v_writelane_b32 v33, s26, 11
	v_writelane_b32 v33, s27, 12
	v_writelane_b32 v33, s28, 13
	v_writelane_b32 v33, s29, 14
	v_writelane_b32 v33, s30, 15
	v_writelane_b32 v33, s31, 16
	v_mul_u32_u24_e32 v26, 27, v24
	v_readlane_b32 s16, v40, 17
	v_cvt_f32_ubyte1_e32 v27, v26
	v_readlane_b32 s17, v40, 18
	v_cvt_f32_ubyte3_e32 v26, v26
	v_readlane_b32 s19, v40, 20
	v_mac_f32_e32 v15, s17, v27
	v_mac_f32_e32 v16, s37, v27
	v_mac_f32_e32 v17, s53, v27
	v_mac_f32_e32 v18, s69, v27
	v_readlane_b32 s18, v40, 19
	v_readlane_b32 s20, v40, 21
	v_readlane_b32 s21, v40, 22
	v_readlane_b32 s22, v40, 23
	v_readlane_b32 s23, v40, 24
	v_readlane_b32 s24, v40, 25
	v_readlane_b32 s25, v40, 26
	v_readlane_b32 s26, v40, 27
	v_readlane_b32 s27, v40, 28
	v_readlane_b32 s28, v40, 29
	v_readlane_b32 s29, v40, 30
	v_readlane_b32 s30, v40, 31
	v_readlane_b32 s31, v40, 32
	v_mac_f32_e32 v15, s19, v26
	v_mac_f32_e32 v16, s39, v26
	v_mac_f32_e32 v17, s55, v26
	v_mac_f32_e32 v18, s71, v26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s16, v37, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s17, v37, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s18, v37, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s19, v37, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s20, v37, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s21, v37, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s22, v37, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s23, v37, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s24, v37, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s25, v37, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s26, v37, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s27, v37, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s28, v37, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s29, v37, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v20, s1, v27
	s_mov_b64 s[94:95], s[14:15]
	v_mac_f32_e32 v20, s3, v26
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b64 s[90:91], s[10:11]
	s_mov_b64 s[88:89], s[8:9]
	s_mov_b64 s[86:87], s[6:7]
	s_mov_b64 s[84:85], s[4:5]
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	v_mac_f32_e32 v21, s1, v27
	v_mac_f32_e32 v21, s3, v26
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s1, v33, 2
	v_mac_f32_e32 v19, s17, v27
	v_readlane_b32 s3, v33, 4
	v_mac_f32_e32 v22, s1, v27
	v_mac_f32_e32 v19, s19, v26
	v_mac_f32_e32 v22, s3, v26
	v_mul_u32_u24_e32 v26, 0x51, v25
	v_cvt_f32_ubyte1_e32 v27, v26
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v17, s60, v27
	v_mac_f32_e32 v17, s62, v26
	v_writelane_b32 v38, s52, 49
	v_writelane_b32 v38, s53, 50
	v_writelane_b32 v38, s54, 51
	v_writelane_b32 v38, s55, 52
	v_writelane_b32 v38, s56, 53
	v_writelane_b32 v38, s57, 54
	v_writelane_b32 v38, s58, 55
	v_writelane_b32 v38, s59, 56
	v_writelane_b32 v38, s60, 57
	v_writelane_b32 v38, s61, 58
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_writelane_b32 v38, s62, 59
	v_readlane_b32 s0, v40, 17
	v_writelane_b32 v38, s63, 60
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s8, v40, 25
	v_writelane_b32 v38, s64, 61
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_mac_f32_e32 v15, s8, v27
	s_mov_b64 s[22:23], s[6:7]
	v_mac_f32_e32 v16, s44, v27
	v_writelane_b32 v38, s65, 62
	v_mac_f32_e32 v18, s76, v27
	s_waitcnt vmcnt(0)
	v_readlane_b32 s30, v37, 63
	v_readlane_b32 s31, v35, 0
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	v_mac_f32_e32 v15, s10, v26
	s_mov_b64 s[20:21], s[4:5]
	s_mov_b32 s25, s9
	s_mov_b32 s27, s11
	v_mac_f32_e32 v16, s46, v26
	v_writelane_b32 v38, s66, 63
	v_writelane_b32 v36, s67, 0
	v_mac_f32_e32 v18, s78, v26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v37, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v37, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v37, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v37, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v37, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v37, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v37, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v37, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v37, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v37, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v37, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v37, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v37, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v37, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v37, 63
	v_readlane_b32 s15, v35, 0
	v_mac_f32_e32 v19, s8, v27
	v_mac_f32_e32 v19, s10, v26
	s_mov_b64 s[4:5], s[84:85]
	s_mov_b64 s[6:7], s[86:87]
	s_mov_b64 s[8:9], s[88:89]
	s_mov_b64 s[14:15], s[94:95]
	s_mov_b64 s[10:11], s[90:91]
	s_mov_b64 s[12:13], s[92:93]
	v_mac_f32_e32 v20, s8, v27
	s_mov_b64 s[54:55], s[6:7]
	s_mov_b64 s[62:63], s[14:15]
	v_mac_f32_e32 v20, s10, v26
	s_mov_b64 s[52:53], s[4:5]
	s_mov_b64 s[60:61], s[12:13]
	s_mov_b32 s57, s9
	s_mov_b32 s59, s11
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s5, v36, 22
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	v_mac_f32_e32 v21, s8, v27
	v_mac_f32_e32 v21, s10, v26
	s_mov_b32 s89, s9
	s_mov_b32 s91, s11
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s10, v33, 11
	v_mac_f32_e32 v22, s8, v27
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_mac_f32_e32 v22, s10, v26
	v_mul_u32_u24_e32 v26, 0x51, v24
	v_readlane_b32 s11, v33, 12
	v_cvt_f32_ubyte1_e32 v27, v26
	s_mov_b64 s[4:5], s[40:41]
	s_mov_b64 s[12:13], s[48:49]
	s_mov_b32 s9, s45
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_cvt_f32_ubyte3_e32 v26, v26
	s_mov_b64 s[6:7], s[42:43]
	s_mov_b64 s[14:15], s[50:51]
	s_mov_b32 s11, s47
	v_mac_f32_e32 v16, s9, v27
	v_mac_f32_e32 v16, s11, v26
	v_writelane_b32 v32, s0, 17
	v_writelane_b32 v32, s1, 18
	v_writelane_b32 v32, s2, 19
	v_writelane_b32 v32, s3, 20
	v_writelane_b32 v32, s4, 21
	v_writelane_b32 v32, s5, 22
	v_writelane_b32 v32, s6, 23
	v_writelane_b32 v32, s7, 24
	v_writelane_b32 v32, s8, 25
	v_writelane_b32 v32, s9, 26
	v_writelane_b32 v32, s10, 27
	v_writelane_b32 v32, s11, 28
	v_writelane_b32 v32, s12, 29
	v_writelane_b32 v32, s13, 30
	v_writelane_b32 v32, s14, 31
	v_writelane_b32 v32, s15, 32
	v_readlane_b32 s0, v38, 49
	v_mac_f32_e32 v18, s77, v27
	v_readlane_b32 s1, v38, 50
	v_readlane_b32 s2, v38, 51
	v_readlane_b32 s3, v38, 52
	v_readlane_b32 s4, v38, 53
	v_readlane_b32 s5, v38, 54
	v_readlane_b32 s6, v38, 55
	v_readlane_b32 s7, v38, 56
	v_readlane_b32 s8, v38, 57
	v_readlane_b32 s9, v38, 58
	v_readlane_b32 s10, v38, 59
	v_readlane_b32 s11, v38, 60
	v_readlane_b32 s12, v38, 61
	v_readlane_b32 s13, v38, 62
	v_readlane_b32 s14, v38, 63
	v_mac_f32_e32 v18, s79, v26
	v_writelane_b32 v38, s68, 1
	v_writelane_b32 v38, s69, 2
	v_writelane_b32 v38, s70, 3
	v_writelane_b32 v38, s71, 4
	v_writelane_b32 v38, s72, 5
	v_writelane_b32 v38, s73, 6
	v_writelane_b32 v38, s74, 7
	v_writelane_b32 v38, s75, 8
	v_writelane_b32 v38, s76, 9
	v_writelane_b32 v38, s77, 10
	v_writelane_b32 v38, s78, 11
	v_writelane_b32 v38, s79, 12
	v_writelane_b32 v38, s80, 13
	v_writelane_b32 v38, s81, 14
	v_mac_f32_e32 v15, s25, v27
	v_mac_f32_e32 v17, s9, v27
	v_writelane_b32 v38, s82, 15
	v_mac_f32_e32 v15, s27, v26
	v_readlane_b32 s15, v36, 0
	v_mac_f32_e32 v17, s11, v26
	v_writelane_b32 v38, s83, 16
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s36, v37, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s37, v37, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s38, v37, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s39, v37, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s40, v37, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s41, v37, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s42, v37, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s43, v37, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s44, v37, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s45, v37, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s46, v37, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s47, v37, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s48, v37, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s49, v37, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[16:17], s[52:53]
	s_mov_b64 s[24:25], s[60:61]
	s_mov_b32 s21, s57
	s_mov_b64 s[18:19], s[54:55]
	s_mov_b64 s[26:27], s[62:63]
	s_mov_b32 s23, s59
	v_mac_f32_e32 v20, s21, v27
	v_mac_f32_e32 v20, s23, v26
	v_writelane_b32 v32, s12, 1
	v_writelane_b32 v32, s13, 2
	v_writelane_b32 v32, s14, 3
	v_writelane_b32 v32, s15, 4
	v_writelane_b32 v32, s16, 5
	v_writelane_b32 v32, s17, 6
	v_writelane_b32 v32, s18, 7
	v_writelane_b32 v32, s19, 8
	v_writelane_b32 v32, s20, 9
	v_writelane_b32 v32, s21, 10
	v_writelane_b32 v32, s22, 11
	v_writelane_b32 v32, s23, 12
	v_writelane_b32 v32, s24, 13
	v_writelane_b32 v32, s25, 14
	s_mov_b32 s9, s89
	v_writelane_b32 v32, s26, 15
	s_mov_b32 s11, s91
	v_mac_f32_e32 v21, s9, v27
	v_writelane_b32 v32, s27, 16
	v_mac_f32_e32 v21, s11, v26
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_readlane_b32 s4, v33, 5
	v_readlane_b32 s5, v33, 6
	v_readlane_b32 s6, v33, 7
	v_readlane_b32 s7, v33, 8
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s12, v33, 13
	v_readlane_b32 s13, v33, 14
	v_readlane_b32 s14, v33, 15
	v_readlane_b32 s15, v33, 16
	v_mac_f32_e32 v22, s9, v27
	v_mac_f32_e32 v22, s11, v26
	s_load_dwordx16 s[0:15], vcc, 0x70
	v_mac_f32_e32 v19, s45, v27
	v_mul_u32_u24_e32 v25, 0xf3, v25
	s_waitcnt vmcnt(0)
	v_readlane_b32 s50, v37, 63
	v_readlane_b32 s51, v35, 0
	v_mac_f32_e32 v19, s47, v26
	v_cvt_f32_ubyte1_e32 v26, v25
	v_cvt_f32_ubyte3_e32 v25, v25
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v15, s0, v26
	s_mov_b64 s[50:51], s[14:15]
	v_mac_f32_e32 v15, s2, v25
	s_mov_b64 s[48:49], s[12:13]
	s_mov_b64 s[46:47], s[10:11]
	s_mov_b64 s[44:45], s[8:9]
	s_mov_b64 s[42:43], s[6:7]
	s_mov_b64 s[40:41], s[4:5]
	s_mov_b32 s37, s1
	s_mov_b32 s39, s3
	s_load_dwordx16 s[0:15], vcc, 0xf0
	s_load_dwordx16 s[16:31], vcc, 0x2f0
	s_load_dwordx16 s[52:67], vcc, 0x1f0
	s_load_dwordx16 s[68:83], vcc, 0x270
	v_mul_u32_u24_e32 v24, 0xf3, v24
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v16, s0, v26
	v_mac_f32_e32 v16, s2, v25
	v_writelane_b32 v34, s0, 17
	v_writelane_b32 v34, s1, 18
	v_writelane_b32 v34, s2, 19
	v_writelane_b32 v34, s3, 20
	v_writelane_b32 v34, s4, 21
	v_writelane_b32 v34, s5, 22
	v_writelane_b32 v34, s6, 23
	v_writelane_b32 v34, s7, 24
	v_writelane_b32 v34, s8, 25
	v_writelane_b32 v34, s9, 26
	v_writelane_b32 v34, s10, 27
	v_writelane_b32 v34, s11, 28
	v_writelane_b32 v34, s12, 29
	v_writelane_b32 v34, s13, 30
	v_writelane_b32 v34, s14, 31
	v_writelane_b32 v34, s15, 32
	v_writelane_b32 v34, s16, 1
	v_writelane_b32 v34, s17, 2
	v_writelane_b32 v34, s18, 3
	v_writelane_b32 v34, s19, 4
	v_writelane_b32 v34, s20, 5
	v_writelane_b32 v34, s21, 6
	v_writelane_b32 v34, s22, 7
	v_writelane_b32 v34, s23, 8
	v_writelane_b32 v34, s24, 9
	v_writelane_b32 v34, s25, 10
	v_writelane_b32 v34, s26, 11
	v_writelane_b32 v34, s27, 12
	v_writelane_b32 v34, s28, 13
	v_writelane_b32 v34, s29, 14
	v_writelane_b32 v34, s30, 15
	v_writelane_b32 v34, s31, 16
	v_readlane_b32 s16, v34, 1
	v_readlane_b32 s17, v34, 2
	v_readlane_b32 s18, v34, 3
	v_readlane_b32 s19, v34, 4
	v_readlane_b32 s20, v34, 5
	v_readlane_b32 s21, v34, 6
	v_readlane_b32 s22, v34, 7
	v_readlane_b32 s23, v34, 8
	v_readlane_b32 s24, v34, 9
	v_readlane_b32 s25, v34, 10
	v_readlane_b32 s26, v34, 11
	v_readlane_b32 s27, v34, 12
	v_readlane_b32 s28, v34, 13
	v_readlane_b32 s29, v34, 14
	v_readlane_b32 s30, v34, 15
	v_readlane_b32 s31, v34, 16
	v_mac_f32_e32 v20, s16, v26
	v_readlane_b32 s16, v34, 1
	v_readlane_b32 s17, v34, 2
	v_readlane_b32 s18, v34, 3
	v_readlane_b32 s19, v34, 4
	v_readlane_b32 s20, v34, 5
	v_readlane_b32 s21, v34, 6
	v_readlane_b32 s22, v34, 7
	v_readlane_b32 s23, v34, 8
	v_readlane_b32 s24, v34, 9
	v_readlane_b32 s25, v34, 10
	v_readlane_b32 s26, v34, 11
	v_readlane_b32 s27, v34, 12
	v_readlane_b32 s28, v34, 13
	v_readlane_b32 s29, v34, 14
	v_readlane_b32 s30, v34, 15
	v_readlane_b32 s31, v34, 16
	v_mac_f32_e32 v20, s18, v25
	s_load_dwordx16 s[16:31], vcc, 0x370
	s_load_dwordx16 s[0:15], vcc, 0x170
	v_mac_f32_e32 v18, s52, v26
	v_mac_f32_e32 v19, s68, v26
	v_mac_f32_e32 v18, s54, v25
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v21, s16, v26
	v_mac_f32_e32 v21, s18, v25
	v_writelane_b32 v35, s16, 33
	v_writelane_b32 v35, s17, 34
	v_writelane_b32 v35, s18, 35
	v_writelane_b32 v35, s19, 36
	v_writelane_b32 v35, s20, 37
	v_writelane_b32 v35, s21, 38
	v_writelane_b32 v35, s22, 39
	v_writelane_b32 v35, s23, 40
	v_writelane_b32 v35, s24, 41
	v_writelane_b32 v35, s25, 42
	v_writelane_b32 v35, s26, 43
	v_writelane_b32 v35, s27, 44
	v_writelane_b32 v35, s28, 45
	v_writelane_b32 v35, s29, 46
	v_writelane_b32 v35, s30, 47
	v_writelane_b32 v35, s31, 48
	s_load_dwordx16 s[16:31], vcc, 0x3f0
	v_mac_f32_e32 v17, s0, v26
	v_mac_f32_e32 v17, s2, v25
	v_writelane_b32 v38, s0, 33
	v_writelane_b32 v38, s1, 34
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v22, s16, v26
	v_mac_f32_e32 v22, s18, v25
	v_writelane_b32 v36, s16, 49
	v_writelane_b32 v36, s17, 50
	v_writelane_b32 v36, s18, 51
	v_writelane_b32 v36, s19, 52
	v_writelane_b32 v36, s20, 53
	v_writelane_b32 v38, s2, 35
	v_writelane_b32 v36, s21, 54
	v_writelane_b32 v38, s3, 36
	v_writelane_b32 v36, s22, 55
	v_writelane_b32 v38, s4, 37
	v_writelane_b32 v36, s23, 56
	v_writelane_b32 v38, s5, 38
	v_writelane_b32 v36, s24, 57
	v_writelane_b32 v38, s6, 39
	v_writelane_b32 v36, s25, 58
	v_writelane_b32 v38, s7, 40
	v_writelane_b32 v36, s26, 59
	v_writelane_b32 v38, s8, 41
	v_writelane_b32 v36, s27, 60
	v_writelane_b32 v38, s9, 42
	v_writelane_b32 v36, s28, 61
	v_writelane_b32 v38, s10, 43
	v_writelane_b32 v36, s29, 62
	v_writelane_b32 v38, s11, 44
	v_writelane_b32 v36, s30, 63
	v_writelane_b32 v41, s31, 0
	s_mov_b64 s[20:21], s[40:41]
	v_writelane_b32 v38, s12, 45
	s_mov_b64 s[22:23], s[42:43]
	s_mov_b64 s[24:25], s[44:45]
	s_mov_b64 s[26:27], s[46:47]
	s_mov_b64 s[28:29], s[48:49]
	s_mov_b64 s[30:31], s[50:51]
	s_mov_b32 s17, s37
	s_mov_b32 s19, s39
	v_writelane_b32 v38, s13, 46
	v_mac_f32_e32 v19, s70, v25
	v_cvt_f32_ubyte1_e32 v25, v24
	v_writelane_b32 v39, s16, 49
	v_writelane_b32 v38, s14, 47
	v_cvt_f32_ubyte3_e32 v24, v24
	v_writelane_b32 v39, s17, 50
	v_writelane_b32 v38, s15, 48
	v_mac_f32_e32 v17, s1, v25
	s_mov_b64 s[4:5], s[56:57]
	v_writelane_b32 v39, s18, 51
	v_mac_f32_e32 v17, s3, v24
	s_mov_b64 s[6:7], s[58:59]
	s_mov_b64 s[8:9], s[60:61]
	s_mov_b64 s[10:11], s[62:63]
	s_mov_b64 s[12:13], s[64:65]
	s_mov_b64 s[14:15], s[66:67]
	s_mov_b32 s1, s53
	s_mov_b32 s3, s55
	v_writelane_b32 v39, s19, 52
	v_writelane_b32 v41, s0, 17
	v_writelane_b32 v39, s20, 53
	v_writelane_b32 v41, s1, 18
	v_writelane_b32 v39, s21, 54
	v_writelane_b32 v41, s2, 19
	v_writelane_b32 v39, s22, 55
	v_writelane_b32 v41, s3, 20
	v_writelane_b32 v39, s23, 56
	v_writelane_b32 v41, s4, 21
	v_writelane_b32 v39, s24, 57
	v_writelane_b32 v41, s5, 22
	v_writelane_b32 v39, s25, 58
	v_writelane_b32 v41, s6, 23
	v_writelane_b32 v39, s26, 59
	v_writelane_b32 v41, s7, 24
	v_writelane_b32 v39, s27, 60
	v_writelane_b32 v41, s8, 25
	v_writelane_b32 v39, s28, 61
	v_writelane_b32 v41, s9, 26
	v_writelane_b32 v39, s29, 62
	v_mac_f32_e32 v15, s17, v25
	v_writelane_b32 v41, s10, 27
	v_writelane_b32 v39, s30, 63
	v_writelane_b32 v32, s31, 0
	v_mac_f32_e32 v15, s19, v24
	v_readlane_b32 s16, v34, 17
	v_writelane_b32 v41, s11, 28
	v_readlane_b32 s17, v34, 18
	v_writelane_b32 v41, s12, 29
	v_readlane_b32 s19, v34, 20
	s_mov_b32 s37, s17
	v_writelane_b32 v41, s13, 30
	s_mov_b32 s39, s19
	v_mac_f32_e32 v16, s37, v25
	v_writelane_b32 v41, s14, 31
	v_mac_f32_e32 v18, s1, v25
	s_mov_b64 s[56:57], s[72:73]
	v_readlane_b32 s18, v34, 19
	v_readlane_b32 s20, v34, 21
	v_readlane_b32 s21, v34, 22
	v_readlane_b32 s22, v34, 23
	v_readlane_b32 s23, v34, 24
	v_readlane_b32 s24, v34, 25
	v_readlane_b32 s25, v34, 26
	v_readlane_b32 s26, v34, 27
	v_readlane_b32 s27, v34, 28
	v_readlane_b32 s28, v34, 29
	v_readlane_b32 s29, v34, 30
	v_readlane_b32 s30, v34, 31
	v_readlane_b32 s31, v34, 32
	v_mac_f32_e32 v16, s39, v24
	v_writelane_b32 v41, s15, 32
	v_mac_f32_e32 v18, s3, v24
	s_mov_b64 s[58:59], s[74:75]
	s_mov_b64 s[60:61], s[76:77]
	s_mov_b64 s[62:63], s[78:79]
	s_mov_b64 s[64:65], s[80:81]
	s_mov_b64 s[66:67], s[82:83]
	s_mov_b32 s53, s69
	s_mov_b32 s55, s71
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s52, 17
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s53, 18
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s54, 19
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s55, 20
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s56, 21
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s57, 22
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s58, 23
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s59, 24
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s60, 25
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s61, 26
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s62, 27
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s63, 28
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s64, 29
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s65, 30
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s66, 31
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v37, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_writelane_b32 v37, s67, 32
	s_or_saveexec_b64 s[100:101], -1
	buffer_store_dword v37, off, s[96:99], 0 ; 4-byte Folded Spill
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v34, 1
	v_mac_f32_e32 v19, s53, v25
	v_readlane_b32 s14, v34, 15
	v_readlane_b32 s15, v34, 16
	v_mac_f32_e32 v19, s55, v24
	v_readlane_b32 s1, v34, 2
	v_readlane_b32 s2, v34, 3
	v_readlane_b32 s3, v34, 4
	v_readlane_b32 s4, v34, 5
	v_readlane_b32 s5, v34, 6
	v_readlane_b32 s6, v34, 7
	v_readlane_b32 s7, v34, 8
	v_readlane_b32 s8, v34, 9
	v_readlane_b32 s9, v34, 10
	v_readlane_b32 s10, v34, 11
	v_readlane_b32 s11, v34, 12
	v_readlane_b32 s12, v34, 13
	v_readlane_b32 s13, v34, 14
	s_mov_b64 s[62:63], s[14:15]
	s_mov_b32 s69, s1
	s_mov_b32 s71, s3
	s_mov_b64 s[60:61], s[12:13]
	s_mov_b64 s[58:59], s[10:11]
	s_mov_b64 s[56:57], s[8:9]
	s_mov_b64 s[54:55], s[6:7]
	s_mov_b64 s[52:53], s[4:5]
	v_readlane_b32 s0, v35, 33
	v_readlane_b32 s1, v35, 34
	v_readlane_b32 s2, v35, 35
	v_readlane_b32 s3, v35, 36
	v_readlane_b32 s4, v35, 37
	v_readlane_b32 s5, v35, 38
	v_readlane_b32 s6, v35, 39
	v_readlane_b32 s7, v35, 40
	v_readlane_b32 s8, v35, 41
	v_readlane_b32 s9, v35, 42
	v_readlane_b32 s10, v35, 43
	v_readlane_b32 s11, v35, 44
	v_readlane_b32 s12, v35, 45
	v_readlane_b32 s13, v35, 46
	v_readlane_b32 s14, v35, 47
	v_readlane_b32 s15, v35, 48
	v_mac_f32_e32 v21, s1, v25
	v_mac_f32_e32 v21, s3, v24
	v_readlane_b32 s0, v36, 49
	v_readlane_b32 s1, v36, 50
	v_mac_f32_e32 v20, s69, v25
	v_readlane_b32 s3, v36, 52
	v_mac_f32_e32 v22, s1, v25
	v_mac_f32_e32 v20, s71, v24
	v_readlane_b32 s2, v36, 51
	v_readlane_b32 s4, v36, 53
	v_readlane_b32 s5, v36, 54
	v_readlane_b32 s6, v36, 55
	v_readlane_b32 s7, v36, 56
	v_readlane_b32 s8, v36, 57
	v_readlane_b32 s9, v36, 58
	v_readlane_b32 s10, v36, 59
	v_readlane_b32 s11, v36, 60
	v_readlane_b32 s12, v36, 61
	v_readlane_b32 s13, v36, 62
	v_readlane_b32 s14, v36, 63
	v_readlane_b32 s15, v41, 0
	v_mac_f32_e32 v22, s3, v24
	v_and_b32_e32 v24, 0xff00ff, v23
	v_mul_u32_u24_e32 v25, 3, v24
	v_readlane_b32 s0, v33, 33
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s4, v33, 37
	v_readlane_b32 s14, v33, 47
	v_readlane_b32 s15, v33, 48
	v_cvt_f32_ubyte3_e32 v25, v25
	v_readlane_b32 s1, v33, 34
	v_readlane_b32 s2, v33, 35
	v_readlane_b32 s3, v33, 36
	v_readlane_b32 s5, v33, 38
	v_readlane_b32 s6, v33, 39
	v_readlane_b32 s7, v33, 40
	v_readlane_b32 s8, v33, 41
	v_readlane_b32 s9, v33, 42
	v_readlane_b32 s10, v33, 43
	v_readlane_b32 s11, v33, 44
	v_readlane_b32 s12, v33, 45
	v_readlane_b32 s13, v33, 46
	v_mac_f32_e32 v15, s4, v26
	s_mov_b64 s[94:95], s[14:15]
	v_mac_f32_e32 v15, s6, v25
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b32 s85, s5
	s_mov_b32 s87, s7
	v_readlane_b32 s0, v39, 17
	v_readlane_b32 s6, v39, 23
	v_readlane_b32 s7, v39, 24
	v_readlane_b32 s14, v39, 31
	v_readlane_b32 s15, v39, 32
	v_readlane_b32 s1, v39, 18
	v_readlane_b32 s2, v39, 19
	v_readlane_b32 s3, v39, 20
	v_readlane_b32 s4, v39, 21
	v_readlane_b32 s5, v39, 22
	v_readlane_b32 s8, v39, 25
	v_readlane_b32 s9, v39, 26
	v_readlane_b32 s10, v39, 27
	v_readlane_b32 s11, v39, 28
	v_readlane_b32 s12, v39, 29
	v_readlane_b32 s13, v39, 30
	s_mov_b64 s[82:83], s[6:7]
	s_mov_b64 s[90:91], s[14:15]
	s_mov_b64 s[80:81], s[4:5]
	s_mov_b64 s[88:89], s[12:13]
	v_readlane_b32 s0, v35, 1
	v_readlane_b32 s6, v35, 7
	v_readlane_b32 s7, v35, 8
	v_readlane_b32 s14, v35, 15
	v_readlane_b32 s15, v35, 16
	v_readlane_b32 s1, v35, 2
	v_readlane_b32 s2, v35, 3
	v_readlane_b32 s3, v35, 4
	v_readlane_b32 s4, v35, 5
	v_readlane_b32 s5, v35, 6
	v_readlane_b32 s8, v35, 9
	v_readlane_b32 s9, v35, 10
	v_readlane_b32 s10, v35, 11
	v_readlane_b32 s11, v35, 12
	v_readlane_b32 s12, v35, 13
	v_readlane_b32 s13, v35, 14
	s_mov_b64 s[70:71], s[6:7]
	s_mov_b64 s[78:79], s[14:15]
	s_mov_b64 s[68:69], s[4:5]
	s_mov_b64 s[76:77], s[12:13]
	v_readlane_b32 s0, v33, 17
	v_readlane_b32 s6, v33, 23
	v_readlane_b32 s7, v33, 24
	v_readlane_b32 s14, v33, 31
	v_readlane_b32 s15, v33, 32
	v_readlane_b32 s1, v33, 18
	v_readlane_b32 s2, v33, 19
	v_readlane_b32 s3, v33, 20
	v_readlane_b32 s4, v33, 21
	v_readlane_b32 s5, v33, 22
	v_readlane_b32 s8, v33, 25
	v_readlane_b32 s9, v33, 26
	v_readlane_b32 s10, v33, 27
	v_readlane_b32 s11, v33, 28
	v_readlane_b32 s12, v33, 29
	v_readlane_b32 s13, v33, 30
	s_mov_b64 s[66:67], s[6:7]
	s_mov_b64 s[74:75], s[14:15]
	s_mov_b64 s[64:65], s[4:5]
	s_mov_b64 s[72:73], s[12:13]
	v_readlane_b32 s0, v35, 17
	v_readlane_b32 s6, v35, 23
	v_readlane_b32 s7, v35, 24
	v_readlane_b32 s14, v35, 31
	v_readlane_b32 s15, v35, 32
	v_readlane_b32 s1, v35, 18
	v_readlane_b32 s2, v35, 19
	v_readlane_b32 s3, v35, 20
	v_readlane_b32 s4, v35, 21
	v_readlane_b32 s5, v35, 22
	v_readlane_b32 s8, v35, 25
	v_readlane_b32 s9, v35, 26
	v_readlane_b32 s10, v35, 27
	v_readlane_b32 s11, v35, 28
	v_readlane_b32 s12, v35, 29
	v_readlane_b32 s13, v35, 30
	s_mov_b64 s[42:43], s[6:7]
	s_mov_b64 s[50:51], s[14:15]
	s_mov_b64 s[40:41], s[4:5]
	s_mov_b64 s[48:49], s[12:13]
	v_readlane_b32 s0, v34, 33
	v_readlane_b32 s6, v34, 39
	v_readlane_b32 s7, v34, 40
	v_readlane_b32 s8, v34, 41
	v_readlane_b32 s9, v34, 42
	v_readlane_b32 s10, v34, 43
	v_readlane_b32 s11, v34, 44
	v_readlane_b32 s16, v36, 1
	v_readlane_b32 s4, v34, 37
	v_readlane_b32 s5, v34, 38
	s_mov_b64 s[10:11], s[6:7]
	v_readlane_b32 s24, v36, 9
	v_readlane_b32 s25, v36, 10
	v_readlane_b32 s26, v36, 11
	v_readlane_b32 s27, v36, 12
	v_readlane_b32 s14, v34, 47
	v_readlane_b32 s15, v34, 48
	s_mov_b64 s[8:9], s[4:5]
	v_readlane_b32 s17, v36, 2
	v_readlane_b32 s19, v36, 4
	v_readlane_b32 s1, v34, 34
	v_readlane_b32 s2, v34, 35
	v_readlane_b32 s3, v34, 36
	v_readlane_b32 s12, v34, 45
	v_readlane_b32 s13, v34, 46
	v_mac_f32_e32 v21, s8, v26
	s_mov_b64 s[26:27], s[14:15]
	v_mac_f32_e32 v21, s10, v25
	s_mov_b64 s[24:25], s[12:13]
	s_mov_b32 s17, s9
	s_mov_b32 s19, s11
	v_readlane_b32 s0, v32, 33
	v_lshrrev_b32_e32 v23, 8, v23
	v_readlane_b32 s20, v36, 5
	v_readlane_b32 s4, v32, 37
	v_and_b32_e32 v23, 0xff00ff, v23
	v_mac_f32_e32 v16, s80, v26
	v_mac_f32_e32 v17, s68, v26
	v_mac_f32_e32 v18, s64, v26
	v_mac_f32_e32 v19, s40, v26
	v_readlane_b32 s22, v36, 7
	v_mac_f32_e32 v20, s20, v26
	v_readlane_b32 s6, v32, 39
	v_mac_f32_e32 v22, s4, v26
	v_mac_f32_e32 v16, s82, v25
	v_mac_f32_e32 v17, s70, v25
	v_mac_f32_e32 v18, s66, v25
	v_mac_f32_e32 v19, s42, v25
	v_mac_f32_e32 v20, s22, v25
	v_mac_f32_e32 v22, s6, v25
	v_mul_u32_u24_e32 v25, 3, v23
	v_readlane_b32 s21, v36, 6
	v_readlane_b32 s5, v32, 38
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s23, v36, 8
	v_readlane_b32 s7, v32, 40
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v15, s85, v26
	v_mac_f32_e32 v16, s81, v26
	v_mac_f32_e32 v17, s69, v26
	v_mac_f32_e32 v18, s65, v26
	v_mac_f32_e32 v19, s41, v26
	v_mac_f32_e32 v20, s21, v26
	v_mac_f32_e32 v21, s17, v26
	v_mac_f32_e32 v22, s5, v26
	v_mac_f32_e32 v15, s87, v25
	v_mac_f32_e32 v16, s83, v25
	v_mac_f32_e32 v17, s71, v25
	v_mac_f32_e32 v18, s67, v25
	v_mac_f32_e32 v19, s43, v25
	v_mac_f32_e32 v20, s23, v25
	v_mac_f32_e32 v21, s19, v25
	v_mac_f32_e32 v22, s7, v25
	v_mul_u32_u24_e32 v25, 9, v24
	v_readlane_b32 s28, v36, 13
	v_readlane_b32 s12, v32, 45
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s30, v36, 15
	v_readlane_b32 s14, v32, 47
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v15, s92, v26
	v_mac_f32_e32 v16, s88, v26
	v_mac_f32_e32 v17, s76, v26
	v_mac_f32_e32 v18, s72, v26
	v_mac_f32_e32 v19, s48, v26
	v_mac_f32_e32 v20, s28, v26
	v_mac_f32_e32 v21, s24, v26
	v_mac_f32_e32 v22, s12, v26
	v_mul_u32_u24_e32 v26, 9, v23
	v_readlane_b32 s13, v32, 46
	v_mac_f32_e32 v15, s94, v25
	v_mac_f32_e32 v16, s90, v25
	v_mac_f32_e32 v17, s78, v25
	v_mac_f32_e32 v18, s74, v25
	v_mac_f32_e32 v19, s50, v25
	v_mac_f32_e32 v20, s30, v25
	v_mac_f32_e32 v21, s26, v25
	v_mac_f32_e32 v22, s14, v25
	v_cvt_f32_ubyte1_e32 v25, v26
	v_readlane_b32 s29, v36, 14
	v_readlane_b32 s1, v32, 34
	v_readlane_b32 s2, v32, 35
	v_readlane_b32 s3, v32, 36
	v_readlane_b32 s8, v32, 41
	v_readlane_b32 s9, v32, 42
	v_readlane_b32 s10, v32, 43
	v_readlane_b32 s11, v32, 44
	v_readlane_b32 s15, v32, 48
	v_cvt_f32_ubyte3_e32 v26, v26
	v_mac_f32_e32 v22, s13, v25
	v_readlane_b32 s31, v36, 16
	v_mac_f32_e32 v15, s93, v25
	v_mac_f32_e32 v16, s89, v25
	v_mac_f32_e32 v17, s77, v25
	v_mac_f32_e32 v18, s73, v25
	v_mac_f32_e32 v19, s49, v25
	v_mac_f32_e32 v20, s29, v25
	v_mac_f32_e32 v21, s25, v25
	v_mac_f32_e32 v22, s15, v26
	v_mul_u32_u24_e32 v25, 27, v24
	v_readlane_b32 s0, v40, 17
	v_mac_f32_e32 v15, s95, v26
	v_mac_f32_e32 v16, s91, v26
	v_mac_f32_e32 v17, s79, v26
	v_mac_f32_e32 v18, s75, v26
	v_mac_f32_e32 v19, s51, v26
	v_mac_f32_e32 v20, s31, v26
	v_mac_f32_e32 v21, s27, v26
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s4, v40, 21
	v_readlane_b32 s14, v40, 31
	v_readlane_b32 s15, v40, 32
	v_cvt_f32_ubyte3_e32 v25, v25
	v_readlane_b32 s1, v40, 18
	v_readlane_b32 s2, v40, 19
	v_readlane_b32 s3, v40, 20
	v_readlane_b32 s5, v40, 22
	v_readlane_b32 s6, v40, 23
	v_readlane_b32 s7, v40, 24
	v_readlane_b32 s8, v40, 25
	v_readlane_b32 s9, v40, 26
	v_readlane_b32 s10, v40, 27
	v_readlane_b32 s11, v40, 28
	v_readlane_b32 s12, v40, 29
	v_readlane_b32 s13, v40, 30
	v_mac_f32_e32 v15, s4, v26
	s_mov_b64 s[94:95], s[14:15]
	v_mac_f32_e32 v15, s6, v25
	s_mov_b64 s[92:93], s[12:13]
	s_mov_b32 s85, s5
	s_mov_b32 s87, s7
	v_readlane_b32 s0, v32, 17
	v_readlane_b32 s6, v32, 23
	v_readlane_b32 s7, v32, 24
	v_readlane_b32 s14, v32, 31
	v_readlane_b32 s15, v32, 32
	v_readlane_b32 s1, v32, 18
	v_readlane_b32 s2, v32, 19
	v_readlane_b32 s3, v32, 20
	v_readlane_b32 s4, v32, 21
	v_readlane_b32 s5, v32, 22
	v_readlane_b32 s8, v32, 25
	v_readlane_b32 s9, v32, 26
	v_readlane_b32 s10, v32, 27
	v_readlane_b32 s11, v32, 28
	v_readlane_b32 s12, v32, 29
	v_readlane_b32 s13, v32, 30
	s_mov_b64 s[82:83], s[6:7]
	s_mov_b64 s[90:91], s[14:15]
	s_mov_b64 s[80:81], s[4:5]
	s_mov_b64 s[88:89], s[12:13]
	v_readlane_b32 s0, v38, 49
	v_readlane_b32 s6, v38, 55
	v_readlane_b32 s7, v38, 56
	v_readlane_b32 s14, v38, 63
	v_readlane_b32 s15, v36, 0
	v_readlane_b32 s1, v38, 50
	v_readlane_b32 s2, v38, 51
	v_readlane_b32 s3, v38, 52
	v_readlane_b32 s4, v38, 53
	v_readlane_b32 s5, v38, 54
	v_readlane_b32 s8, v38, 57
	v_readlane_b32 s9, v38, 58
	v_readlane_b32 s10, v38, 59
	v_readlane_b32 s11, v38, 60
	v_readlane_b32 s12, v38, 61
	v_readlane_b32 s13, v38, 62
	s_mov_b64 s[70:71], s[6:7]
	s_mov_b64 s[78:79], s[14:15]
	s_mov_b64 s[68:69], s[4:5]
	s_mov_b64 s[76:77], s[12:13]
	v_readlane_b32 s0, v38, 1
	v_readlane_b32 s6, v38, 7
	v_readlane_b32 s7, v38, 8
	v_readlane_b32 s4, v38, 5
	v_readlane_b32 s5, v38, 6
	s_mov_b64 s[66:67], s[6:7]
	v_readlane_b32 s14, v38, 15
	v_readlane_b32 s15, v38, 16
	s_mov_b64 s[64:65], s[4:5]
	v_mac_f32_e32 v16, s80, v26
	v_mac_f32_e32 v17, s68, v26
	v_readlane_b32 s8, v38, 9
	v_readlane_b32 s9, v38, 10
	v_readlane_b32 s12, v38, 13
	v_readlane_b32 s13, v38, 14
	s_mov_b64 s[74:75], s[14:15]
	v_mac_f32_e32 v18, s64, v26
	v_readlane_b32 s18, v36, 3
	v_mac_f32_e32 v16, s82, v25
	v_mac_f32_e32 v17, s70, v25
	v_readlane_b32 s1, v38, 2
	v_readlane_b32 s2, v38, 3
	v_readlane_b32 s3, v38, 4
	v_readlane_b32 s10, v38, 11
	v_readlane_b32 s11, v38, 12
	s_mov_b64 s[72:73], s[12:13]
	v_mac_f32_e32 v18, s66, v25
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s36, v40, 49
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s37, v40, 50
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s38, v40, 51
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s39, v40, 52
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s40, v40, 53
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s41, v40, 54
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s42, v40, 55
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s43, v40, 56
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s44, v40, 57
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s45, v40, 58
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s46, v40, 59
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s47, v40, 60
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s48, v40, 61
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s49, v40, 62
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v36, 17
	v_readlane_b32 s6, v36, 23
	v_readlane_b32 s7, v36, 24
	v_readlane_b32 s8, v36, 25
	v_readlane_b32 s9, v36, 26
	v_readlane_b32 s10, v36, 27
	v_readlane_b32 s11, v36, 28
	v_readlane_b32 s16, v32, 1
	v_readlane_b32 s4, v36, 21
	v_readlane_b32 s5, v36, 22
	s_mov_b64 s[10:11], s[6:7]
	v_readlane_b32 s24, v32, 9
	v_readlane_b32 s25, v32, 10
	v_readlane_b32 s26, v32, 11
	v_readlane_b32 s27, v32, 12
	v_readlane_b32 s14, v36, 31
	v_readlane_b32 s15, v36, 32
	s_mov_b64 s[8:9], s[4:5]
	v_readlane_b32 s17, v32, 2
	v_readlane_b32 s19, v32, 4
	v_readlane_b32 s1, v36, 18
	v_readlane_b32 s2, v36, 19
	v_readlane_b32 s3, v36, 20
	v_readlane_b32 s12, v36, 29
	v_readlane_b32 s13, v36, 30
	v_mac_f32_e32 v21, s8, v26
	s_mov_b64 s[26:27], s[14:15]
	v_mac_f32_e32 v21, s10, v25
	s_mov_b64 s[24:25], s[12:13]
	s_mov_b32 s17, s9
	s_mov_b32 s19, s11
	v_readlane_b32 s0, v33, 1
	v_readlane_b32 s20, v32, 5
	v_readlane_b32 s4, v33, 5
	v_mac_f32_e32 v19, s40, v26
	v_readlane_b32 s22, v32, 7
	v_mac_f32_e32 v20, s20, v26
	v_readlane_b32 s6, v33, 7
	v_mac_f32_e32 v22, s4, v26
	v_mac_f32_e32 v19, s42, v25
	v_mac_f32_e32 v20, s22, v25
	v_mac_f32_e32 v22, s6, v25
	v_mul_u32_u24_e32 v25, 27, v23
	v_readlane_b32 s21, v32, 6
	v_readlane_b32 s5, v33, 6
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s23, v32, 8
	v_readlane_b32 s7, v33, 8
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v15, s85, v26
	v_mac_f32_e32 v16, s81, v26
	v_mac_f32_e32 v17, s69, v26
	v_mac_f32_e32 v18, s65, v26
	v_mac_f32_e32 v19, s41, v26
	v_mac_f32_e32 v20, s21, v26
	v_mac_f32_e32 v21, s17, v26
	v_mac_f32_e32 v22, s5, v26
	v_mac_f32_e32 v15, s87, v25
	v_mac_f32_e32 v16, s83, v25
	v_mac_f32_e32 v17, s71, v25
	v_mac_f32_e32 v18, s67, v25
	v_mac_f32_e32 v19, s43, v25
	v_mac_f32_e32 v20, s23, v25
	v_mac_f32_e32 v21, s19, v25
	v_mac_f32_e32 v22, s7, v25
	v_mul_u32_u24_e32 v25, 0x51, v24
	v_readlane_b32 s28, v32, 13
	v_readlane_b32 s12, v33, 13
	v_cvt_f32_ubyte1_e32 v26, v25
	s_waitcnt vmcnt(0)
	v_readlane_b32 s50, v40, 63
	v_readlane_b32 s30, v32, 15
	v_readlane_b32 s14, v33, 15
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v15, s92, v26
	v_mac_f32_e32 v16, s88, v26
	v_mac_f32_e32 v17, s76, v26
	v_mac_f32_e32 v18, s72, v26
	v_mac_f32_e32 v19, s48, v26
	v_mac_f32_e32 v20, s28, v26
	v_mac_f32_e32 v21, s24, v26
	v_mac_f32_e32 v22, s12, v26
	v_mac_f32_e32 v15, s94, v25
	v_mac_f32_e32 v16, s90, v25
	v_mac_f32_e32 v17, s78, v25
	v_mac_f32_e32 v18, s74, v25
	v_mac_f32_e32 v19, s50, v25
	v_mac_f32_e32 v20, s30, v25
	v_mac_f32_e32 v21, s26, v25
	v_mac_f32_e32 v22, s14, v25
	v_mul_u32_u24_e32 v25, 0x51, v23
	v_readlane_b32 s13, v33, 14
	v_cvt_f32_ubyte1_e32 v26, v25
	v_readlane_b32 s29, v32, 14
	v_readlane_b32 s1, v33, 2
	v_readlane_b32 s2, v33, 3
	v_readlane_b32 s3, v33, 4
	v_readlane_b32 s8, v33, 9
	v_readlane_b32 s9, v33, 10
	v_readlane_b32 s10, v33, 11
	v_readlane_b32 s11, v33, 12
	v_readlane_b32 s15, v33, 16
	v_cvt_f32_ubyte3_e32 v25, v25
	v_mac_f32_e32 v22, s13, v26
	v_readlane_b32 s51, v35, 0
	v_readlane_b32 s31, v32, 16
	v_mac_f32_e32 v15, s93, v26
	v_mac_f32_e32 v16, s89, v26
	v_mac_f32_e32 v17, s77, v26
	v_mac_f32_e32 v18, s73, v26
	v_mac_f32_e32 v19, s49, v26
	v_mac_f32_e32 v20, s29, v26
	v_mac_f32_e32 v21, s25, v26
	v_mac_f32_e32 v22, s15, v25
	v_mul_u32_u24_e32 v24, 0xf3, v24
	v_readlane_b32 s0, v39, 49
	v_mac_f32_e32 v15, s95, v25
	v_mac_f32_e32 v16, s91, v25
	v_mac_f32_e32 v17, s79, v25
	v_mac_f32_e32 v18, s75, v25
	v_mac_f32_e32 v19, s51, v25
	v_mac_f32_e32 v20, s31, v25
	v_mac_f32_e32 v21, s27, v25
	v_cvt_f32_ubyte1_e32 v25, v24
	v_readlane_b32 s4, v39, 53
	v_cvt_f32_ubyte3_e32 v24, v24
	v_readlane_b32 s1, v39, 50
	v_readlane_b32 s2, v39, 51
	v_readlane_b32 s3, v39, 52
	v_readlane_b32 s5, v39, 54
	v_readlane_b32 s6, v39, 55
	v_readlane_b32 s7, v39, 56
	v_readlane_b32 s8, v39, 57
	v_readlane_b32 s9, v39, 58
	v_readlane_b32 s10, v39, 59
	v_readlane_b32 s11, v39, 60
	v_readlane_b32 s12, v39, 61
	v_readlane_b32 s13, v39, 62
	v_readlane_b32 s14, v39, 63
	v_readlane_b32 s15, v32, 0
	v_mac_f32_e32 v15, s4, v25
	v_mac_f32_e32 v15, s6, v24
	v_readlane_b32 s0, v34, 17
	v_readlane_b32 s72, v38, 33
	v_readlane_b32 s4, v34, 21
	v_readlane_b32 s76, v38, 37
	v_readlane_b32 s6, v34, 23
	v_readlane_b32 s8, v34, 25
	v_readlane_b32 s9, v34, 26
	v_mac_f32_e32 v16, s4, v25
	v_readlane_b32 s78, v38, 39
	v_mac_f32_e32 v17, s76, v25
	v_readlane_b32 s18, v32, 3
	v_readlane_b32 s1, v34, 18
	v_readlane_b32 s2, v34, 19
	v_readlane_b32 s3, v34, 20
	v_readlane_b32 s5, v34, 22
	v_readlane_b32 s7, v34, 24
	v_readlane_b32 s10, v34, 27
	v_readlane_b32 s11, v34, 28
	v_readlane_b32 s12, v34, 29
	v_readlane_b32 s13, v34, 30
	v_readlane_b32 s14, v34, 31
	v_readlane_b32 s15, v34, 32
	v_mac_f32_e32 v16, s6, v24
	v_readlane_b32 s73, v38, 34
	v_readlane_b32 s74, v38, 35
	v_readlane_b32 s75, v38, 36
	v_readlane_b32 s77, v38, 38
	v_readlane_b32 s79, v38, 40
	v_readlane_b32 s80, v38, 41
	v_readlane_b32 s81, v38, 42
	v_readlane_b32 s82, v38, 43
	v_readlane_b32 s83, v38, 44
	v_readlane_b32 s84, v38, 45
	v_readlane_b32 s85, v38, 46
	v_readlane_b32 s86, v38, 47
	v_readlane_b32 s87, v38, 48
	v_mac_f32_e32 v17, s78, v24
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s0, v41, 17
	v_readlane_b32 s8, v41, 25
	v_readlane_b32 s9, v41, 26
	v_readlane_b32 s1, v41, 18
	v_readlane_b32 s2, v41, 19
	v_readlane_b32 s3, v41, 20
	v_readlane_b32 s4, v41, 21
	v_readlane_b32 s5, v41, 22
	v_readlane_b32 s6, v41, 23
	v_readlane_b32 s7, v41, 24
	v_readlane_b32 s10, v41, 27
	v_readlane_b32 s11, v41, 28
	v_readlane_b32 s12, v41, 29
	v_readlane_b32 s13, v41, 30
	v_readlane_b32 s14, v41, 31
	s_or_saveexec_b64 s[100:101], -1
	s_mov_b64 exec, s[100:101]
	v_readlane_b32 s15, v41, 32
	s_mov_b64 s[74:75], s[14:15]
	s_mov_b64 s[64:65], s[4:5]
	s_mov_b64 s[72:73], s[12:13]
	s_mov_b64 s[70:71], s[10:11]
	s_mov_b64 s[68:69], s[8:9]
	s_mov_b64 s[66:67], s[6:7]
	v_mac_f32_e32 v18, s64, v25
	s_mov_b64 s[94:95], s[74:75]
	v_mac_f32_e32 v18, s66, v24
	s_mov_b64 s[92:93], s[72:73]
	s_mov_b64 s[90:91], s[70:71]
	s_mov_b64 s[88:89], s[68:69]
	s_mov_b32 s85, s65
	s_mov_b32 s87, s67
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v40, 17
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s1, v40, 18
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s2, v40, 19
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s3, v40, 20
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s4, v40, 21
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s5, v40, 22
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s6, v40, 23
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s7, v40, 24
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s8, v40, 25
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s9, v40, 26
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s10, v40, 27
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s11, v40, 28
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s12, v40, 29
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s13, v40, 30
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_waitcnt vmcnt(0)
	v_readlane_b32 s14, v40, 31
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v40, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	s_mov_b64 s[16:17], s[52:53]
	v_readlane_b32 s36, v35, 33
	s_waitcnt vmcnt(0)
	v_readlane_b32 s15, v40, 32
	s_mov_b64 s[24:25], s[60:61]
	s_mov_b64 s[26:27], s[62:63]
	v_readlane_b32 s40, v35, 37
	v_readlane_b32 s48, v35, 45
	v_readlane_b32 s49, v35, 46
	v_readlane_b32 s50, v35, 47
	v_readlane_b32 s51, v35, 48
	v_mac_f32_e32 v19, s4, v25
	s_mov_b64 s[78:79], s[14:15]
	s_mov_b64 s[18:19], s[54:55]
	s_mov_b64 s[20:21], s[56:57]
	s_mov_b64 s[22:23], s[58:59]
	v_mac_f32_e32 v20, s16, v25
	s_mov_b64 s[30:31], s[26:27]
	v_readlane_b32 s41, v35, 38
	v_readlane_b32 s42, v35, 39
	v_readlane_b32 s43, v35, 40
	v_mac_f32_e32 v21, s40, v25
	v_readlane_b32 s48, v36, 49
	v_mac_f32_e32 v19, s6, v24
	s_mov_b64 s[76:77], s[12:13]
	s_mov_b64 s[74:75], s[10:11]
	s_mov_b64 s[72:73], s[8:9]
	s_mov_b32 s69, s5
	s_mov_b32 s71, s7
	v_mac_f32_e32 v20, s18, v24
	s_mov_b64 s[28:29], s[24:25]
	s_mov_b64 s[26:27], s[22:23]
	s_mov_b64 s[24:25], s[20:21]
	s_mov_b32 s21, s17
	s_mov_b32 s23, s19
	v_readlane_b32 s37, v35, 34
	v_readlane_b32 s38, v35, 35
	v_readlane_b32 s39, v35, 36
	v_readlane_b32 s44, v35, 41
	v_readlane_b32 s45, v35, 42
	v_readlane_b32 s46, v35, 43
	v_readlane_b32 s47, v35, 44
	v_mac_f32_e32 v21, s42, v24
	s_mov_b32 s5, s41
	s_mov_b32 s7, s43
	v_readlane_b32 s49, v36, 50
	v_readlane_b32 s50, v36, 51
	v_readlane_b32 s51, v36, 52
	v_readlane_b32 s52, v36, 53
	v_readlane_b32 s53, v36, 54
	v_readlane_b32 s54, v36, 55
	v_readlane_b32 s55, v36, 56
	v_readlane_b32 s56, v36, 57
	v_readlane_b32 s57, v36, 58
	v_readlane_b32 s58, v36, 59
	v_readlane_b32 s59, v36, 60
	v_readlane_b32 s60, v36, 61
	v_readlane_b32 s61, v36, 62
	v_readlane_b32 s62, v36, 63
	v_readlane_b32 s63, v41, 0
	s_or_saveexec_b64 s[100:101], -1
	buffer_load_dword v41, off, s[96:99], 0 ; 4-byte Folded Reload
	s_mov_b64 exec, s[100:101]
	v_mac_f32_e32 v22, s52, v25
	v_mul_u32_u24_e32 v23, 0xf3, v23
	v_readlane_b32 s36, v39, 49
	v_mac_f32_e32 v22, s54, v24
	v_cvt_f32_ubyte1_e32 v24, v23
	v_readlane_b32 s41, v39, 54
	v_cvt_f32_ubyte3_e32 v23, v23
	v_readlane_b32 s37, v39, 50
	v_readlane_b32 s38, v39, 51
	v_readlane_b32 s39, v39, 52
	v_readlane_b32 s40, v39, 53
	v_readlane_b32 s42, v39, 55
	v_readlane_b32 s43, v39, 56
	v_readlane_b32 s44, v39, 57
	v_readlane_b32 s45, v39, 58
	v_readlane_b32 s46, v39, 59
	v_readlane_b32 s47, v39, 60
	v_readlane_b32 s48, v39, 61
	v_readlane_b32 s49, v39, 62
	v_readlane_b32 s50, v39, 63
	v_readlane_b32 s51, v32, 0
	v_mac_f32_e32 v15, s41, v24
	v_mac_f32_e32 v15, s43, v23
	v_readlane_b32 s36, v34, 17
	v_readlane_b32 s41, v34, 22
	v_readlane_b32 s37, v34, 18
	v_readlane_b32 s38, v34, 19
	v_readlane_b32 s39, v34, 20
	v_readlane_b32 s40, v34, 21
	v_readlane_b32 s42, v34, 23
	v_readlane_b32 s43, v34, 24
	v_readlane_b32 s44, v34, 25
	v_readlane_b32 s45, v34, 26
	v_readlane_b32 s46, v34, 27
	v_readlane_b32 s47, v34, 28
	v_readlane_b32 s48, v34, 29
	v_readlane_b32 s49, v34, 30
	v_readlane_b32 s50, v34, 31
	v_readlane_b32 s51, v34, 32
	v_mac_f32_e32 v16, s41, v24
	v_mac_f32_e32 v16, s43, v23
	v_readlane_b32 s36, v38, 33
	v_readlane_b32 s44, v38, 41
	v_readlane_b32 s45, v38, 42
	v_readlane_b32 s46, v38, 43
	v_readlane_b32 s47, v38, 44
	v_readlane_b32 s48, v38, 45
	v_readlane_b32 s49, v38, 46
	v_readlane_b32 s50, v38, 47
	v_readlane_b32 s51, v38, 48
	v_readlane_b32 s41, v38, 38
	v_mac_f32_e32 v18, s85, v24
	s_mov_b64 s[44:45], s[72:73]
	v_readlane_b32 s43, v38, 40
	v_mac_f32_e32 v17, s41, v24
	v_mac_f32_e32 v18, s87, v23
	v_mac_f32_e32 v19, s69, v24
	s_mov_b64 s[46:47], s[74:75]
	s_mov_b64 s[48:49], s[76:77]
	s_mov_b64 s[50:51], s[78:79]
	v_mac_f32_e32 v20, s21, v24
	v_mac_f32_e32 v21, s5, v24
	v_mac_f32_e32 v22, s53, v24
	v_lshlrev_b32_e32 v24, 8, v14
	v_readlane_b32 s72, v34, 17
	v_mac_f32_e32 v17, s43, v23
	v_mac_f32_e32 v19, s71, v23
	v_mac_f32_e32 v20, s23, v23
	v_mac_f32_e32 v21, s7, v23
	v_mac_f32_e32 v22, s55, v23
	v_and_b32_e32 v23, 0xff, v14
	v_and_b32_e32 v24, 0xff0000, v24
	v_readlane_b32 s73, v34, 18
	v_readlane_b32 s74, v34, 19
	v_readlane_b32 s75, v34, 20
	v_readlane_b32 s76, v34, 21
	v_readlane_b32 s77, v34, 22
	v_readlane_b32 s78, v34, 23
	v_readlane_b32 s79, v34, 24
	v_or_b32_e32 v23, v24, v23
	v_readlane_b32 s64, v38, 33
	v_mul_u32_u24_e32 v24, 3, v23
	v_readlane_b32 s65, v38, 34
	v_readlane_b32 s66, v38, 35
	v_readlane_b32 s67, v38, 36
	v_readlane_b32 s68, v38, 37
	v_readlane_b32 s69, v38, 38
	v_readlane_b32 s70, v38, 39
	v_readlane_b32 s71, v38, 40
	v_readlane_b32 s72, v38, 41
	v_readlane_b32 s73, v38, 42
	v_cvt_f32_ubyte1_e32 v25, v24
	v_readlane_b32 s80, v34, 25
	v_readlane_b32 s84, v34, 29
	v_readlane_b32 s85, v34, 30
	v_readlane_b32 s74, v38, 43
	v_readlane_b32 s75, v38, 44
	v_readlane_b32 s76, v38, 45
	v_readlane_b32 s77, v38, 46
	v_readlane_b32 s78, v38, 47
	v_readlane_b32 s79, v38, 48
	s_mov_b64 s[64:65], s[72:73]
	v_cvt_f32_ubyte3_e32 v24, v24
	v_readlane_b32 s81, v34, 26
	v_readlane_b32 s82, v34, 27
	v_readlane_b32 s83, v34, 28
	v_readlane_b32 s86, v34, 31
	v_readlane_b32 s87, v34, 32
	v_mac_f32_e32 v16, s80, v25
	s_mov_b64 s[20:21], s[84:85]
	s_mov_b64 s[66:67], s[74:75]
	s_mov_b64 s[68:69], s[76:77]
	s_mov_b64 s[70:71], s[78:79]
	s_mov_b64 s[72:73], s[88:89]
	v_readlane_b32 s0, v39, 49
	v_mac_f32_e32 v16, s81, v24
	s_mov_b64 s[22:23], s[86:87]
	s_mov_b64 s[18:19], s[82:83]
	s_mov_b64 s[74:75], s[90:91]
	s_mov_b64 s[76:77], s[92:93]
	s_mov_b64 s[78:79], s[94:95]
	v_readlane_b32 s80, v35, 33
	v_readlane_b32 s8, v39, 57
	v_readlane_b32 s88, v35, 41
	v_readlane_b32 s9, v39, 58
	v_mac_f32_e32 v15, s8, v25
	v_mac_f32_e32 v17, s64, v25
	v_mac_f32_e32 v18, s72, v25
	v_mac_f32_e32 v19, s44, v25
	v_mac_f32_e32 v20, s24, v25
	v_readlane_b32 s89, v35, 42
	v_mac_f32_e32 v21, s88, v25
	v_mac_f32_e32 v22, s56, v25
	v_mac_f32_e32 v15, s9, v24
	v_mac_f32_e32 v17, s65, v24
	v_mac_f32_e32 v18, s73, v24
	v_mac_f32_e32 v19, s45, v24
	v_mac_f32_e32 v20, s25, v24
	v_mac_f32_e32 v21, s89, v24
	v_mac_f32_e32 v22, s57, v24
	v_mul_u32_u24_e32 v24, 9, v23
	v_readlane_b32 s1, v39, 50
	v_readlane_b32 s10, v39, 59
	v_readlane_b32 s90, v35, 43
	v_cvt_f32_ubyte1_e32 v25, v24
	v_readlane_b32 s11, v39, 60
	v_readlane_b32 s91, v35, 44
	v_cvt_f32_ubyte3_e32 v24, v24
	v_mac_f32_e32 v15, s10, v25
	v_mac_f32_e32 v16, s18, v25
	v_mac_f32_e32 v17, s66, v25
	v_mac_f32_e32 v18, s74, v25
	v_mac_f32_e32 v19, s46, v25
	v_mac_f32_e32 v20, s26, v25
	v_mac_f32_e32 v21, s90, v25
	v_mac_f32_e32 v22, s58, v25
	s_waitcnt vmcnt(0)
	v_readlane_b32 s0, v41, 15
	v_mac_f32_e32 v15, s11, v24
	v_mac_f32_e32 v16, s19, v24
	v_mac_f32_e32 v17, s67, v24
	v_mac_f32_e32 v18, s75, v24
	v_mac_f32_e32 v19, s47, v24
	v_mac_f32_e32 v20, s27, v24
	v_mac_f32_e32 v21, s91, v24
	v_mac_f32_e32 v22, s59, v24
	v_mul_u32_u24_e32 v24, 27, v23
	v_readlane_b32 s1, v41, 16
	v_readlane_b32 s2, v39, 51
	v_readlane_b32 s3, v39, 52
	v_readlane_b32 s12, v39, 61
	v_readlane_b32 s92, v35, 45
	v_cvt_f32_ubyte1_e32 v25, v24
	s_mov_b32 s35, s1
	v_readlane_b32 s13, v39, 62
	v_readlane_b32 s93, v35, 46
	v_cvt_f32_ubyte3_e32 v24, v24
	v_mac_f32_e32 v15, s12, v25
	v_mac_f32_e32 v16, s20, v25
	v_mac_f32_e32 v17, s68, v25
	v_mac_f32_e32 v18, s76, v25
	v_mac_f32_e32 v19, s48, v25
	v_mac_f32_e32 v20, s28, v25
	v_mac_f32_e32 v21, s92, v25
	v_mac_f32_e32 v22, s60, v25
	v_mul_u32_u24_e32 v23, 0x51, v23
	s_lshl_b64 s[0:1], s[34:35], 2
	v_readlane_b32 s2, v41, 5
	v_readlane_b32 s14, v39, 63
	v_mac_f32_e32 v15, s13, v24
	v_mac_f32_e32 v16, s21, v24
	v_mac_f32_e32 v17, s69, v24
	v_mac_f32_e32 v18, s77, v24
	v_mac_f32_e32 v19, s49, v24
	v_mac_f32_e32 v20, s29, v24
	v_mac_f32_e32 v21, s93, v24
	v_mac_f32_e32 v22, s61, v24
	v_cvt_f32_ubyte1_e32 v24, v23
	v_readlane_b32 s3, v41, 6
	s_add_u32 s0, s2, s0
	v_readlane_b32 s15, v32, 0
	v_cvt_f32_ubyte3_e32 v23, v23
	v_mac_f32_e32 v15, s14, v24
	s_addc_u32 s1, s3, s1
	v_mac_f32_e32 v15, s15, v23
	s_load_dwordx8 s[8:15], s[0:1], 0x0
	v_lshrrev_b32_e32 v14, 16, v14
	v_cvt_f32_f16_e32 v14, v14
	v_mac_f32_e32 v16, s22, v24
	v_mac_f32_e32 v16, s23, v23
	v_mac_f32_e32 v17, s70, v24
	s_waitcnt lgkmcnt(0)
	v_subrev_f32_e32 v15, s8, v15
	v_mac_f32_e32 v17, s71, v23
	v_mac_f32_e32 v18, s78, v24
	v_mac_f32_e32 v5, v15, v14
	v_subrev_f32_e32 v15, s9, v16
	v_mac_f32_e32 v18, s79, v23
	v_mac_f32_e32 v19, s50, v24
	v_mac_f32_e32 v13, v15, v14
	v_subrev_f32_e32 v15, s10, v17
	v_readlane_b32 s94, v35, 47
	v_mac_f32_e32 v19, s51, v23
	v_mac_f32_e32 v20, s30, v24
	v_mac_f32_e32 v12, v15, v14
	v_subrev_f32_e32 v15, s11, v18
	v_readlane_b32 s95, v35, 48
	v_mac_f32_e32 v20, s31, v23
	v_mac_f32_e32 v21, s94, v24
	v_mac_f32_e32 v11, v15, v14
	v_subrev_f32_e32 v15, s12, v19
	v_mac_f32_e32 v21, s95, v23
	v_mac_f32_e32 v22, s62, v24
	v_mac_f32_e32 v10, v15, v14
	v_subrev_f32_e32 v15, s13, v20
	v_mac_f32_e32 v22, s63, v23
	v_readlane_b32 s8, v41, 15
	v_mac_f32_e32 v9, v15, v14
	v_subrev_f32_e32 v15, s14, v21
	v_mac_f32_e32 v8, v15, v14
	v_subrev_f32_e32 v15, s15, v22
	s_add_i32 s33, s33, 4
	s_addk_i32 s8, 0x1000
	s_add_i32 s34, s34, 32
	v_readlane_b32 s0, v41, 0
	v_readlane_b32 s9, v41, 16
	v_mac_f32_e32 v7, v15, v14
	s_cmp_ge_u32 s33, s0
	v_readlane_b32 s37, v38, 34
	v_readlane_b32 s38, v38, 35
	v_readlane_b32 s39, v38, 36
	v_readlane_b32 s40, v38, 37
	v_readlane_b32 s42, v38, 39
	v_readlane_b32 s4, v39, 53
	v_readlane_b32 s5, v39, 54
	v_readlane_b32 s6, v39, 55
	v_readlane_b32 s7, v39, 56
	v_readlane_b32 s81, v35, 34
	v_readlane_b32 s82, v35, 35
	v_readlane_b32 s83, v35, 36
	v_readlane_b32 s84, v35, 37
	v_readlane_b32 s85, v35, 38
	v_readlane_b32 s86, v35, 39
	v_readlane_b32 s87, v35, 40
	s_cbranch_scc0 .LBB8_2
; %bb.3:
	v_readlane_b32 s4, v41, 3
	v_readlane_b32 s2, v41, 1
	v_readlane_b32 s5, v41, 4
	v_readlane_b32 s6, v41, 2
.LBB8_4:
	s_load_dwordx2 s[0:1], s[4:5], 0x6
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s2, 64
	ds_write2st64_b32 v0, v5, v13 offset1:4
	ds_write2st64_b32 v0, v12, v11 offset0:8 offset1:12
	ds_write2st64_b32 v0, v10, v9 offset0:16 offset1:20
	ds_write2st64_b32 v0, v8, v7 offset0:24 offset1:28
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB8_6
; %bb.5:
	ds_read2st64_b32 v[1:2], v3 offset1:1
	ds_read2st64_b32 v[5:6], v3 offset0:2 offset1:3
	s_lshl_b32 s2, s6, 6
	ds_read2st64_b32 v[7:8], v3 offset0:4 offset1:5
	ds_read2st64_b32 v[9:10], v3 offset0:6 offset1:7
	v_or_b32_e32 v4, s2, v4
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v1, v2, v1
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v1, v1, v5
	v_mov_b32_e32 v5, 0
	v_add_f32_e32 v6, v1, v6
	v_lshl_b64 v[1:2], v[4:5], 2
	s_mov_b32 s2, 0
	s_mov_b32 s3, 0x100f000
	buffer_store_dword v6, v[1:2], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v1, v8, v7
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v1, v1, v9
	s_movk_i32 s4, 0x1000
	v_add_f32_e32 v10, v1, v10
	v_add_i32_e32 v1, vcc, s4, v4
	v_mov_b32_e32 v2, v5
	v_lshl_b64 v[1:2], v[1:2], 2
	ds_read2st64_b32 v[6:7], v3 offset0:8 offset1:9
	ds_read2st64_b32 v[8:9], v3 offset0:10 offset1:11
	buffer_store_dword v10, v[1:2], s[0:3], 0 addr64
	ds_read2st64_b32 v[1:2], v3 offset0:12 offset1:13
	ds_read2st64_b32 v[10:11], v3 offset0:17 offset1:18
	ds_read2st64_b32 v[12:13], v3 offset0:14 offset1:16
	s_waitcnt lgkmcnt(4)
	v_add_f32_e32 v6, v7, v6
	s_movk_i32 s4, 0x2000
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v8, v6, v8
	v_add_i32_e32 v6, vcc, s4, v4
	v_mov_b32_e32 v7, v5
	v_lshl_b64 v[6:7], v[6:7], 2
	v_add_f32_e32 v8, v8, v9
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v1, v2, v1
	buffer_store_dword v8, v[6:7], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v6, v1, v12
	v_or_b32_e32 v1, 0xf00, v0
	ds_read_b32 v7, v1
	s_movk_i32 s4, 0x3000
	v_or_b32_e32 v0, 0x1f00, v0
	v_mov_b32_e32 v2, v5
	ds_read_b32 v14, v0
	v_add_i32_e32 v1, vcc, s4, v4
	v_lshl_b64 v[1:2], v[1:2], 2
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v0, v6, v7
	buffer_store_dword v0, v[1:2], s[0:3], 0 addr64
	v_add_f32_e32 v0, v10, v13
	v_add_f32_e32 v2, v0, v11
	ds_read2st64_b32 v[0:1], v3 offset0:19 offset1:20
	s_movk_i32 s4, 0x4000
	v_add_i32_e32 v6, vcc, s4, v4
	v_mov_b32_e32 v7, v5
	ds_read2st64_b32 v[8:9], v3 offset0:21 offset1:22
	ds_read2st64_b32 v[10:11], v3 offset0:23 offset1:24
	ds_read2st64_b32 v[12:13], v3 offset0:25 offset1:26
	v_lshl_b64 v[6:7], v[6:7], 2
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v0, v2, v0
	buffer_store_dword v0, v[6:7], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v0, v8, v1
	s_movk_i32 s4, 0x5000
	v_add_f32_e32 v2, v0, v9
	v_add_i32_e32 v0, vcc, s4, v4
	v_mov_b32_e32 v1, v5
	v_lshl_b64 v[0:1], v[0:1], 2
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v2, v2, v10
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v0, v12, v11
	v_add_f32_e32 v8, v0, v13
	ds_read2st64_b32 v[0:1], v3 offset0:27 offset1:28
	ds_read2st64_b32 v[6:7], v3 offset0:29 offset1:30
	s_movk_i32 s4, 0x6000
	v_add_i32_e32 v2, vcc, s4, v4
	v_mov_b32_e32 v3, v5
	v_lshl_b64 v[2:3], v[2:3], 2
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v0, v8, v0
	buffer_store_dword v0, v[2:3], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v0, v6, v1
	v_add_i32_e32 v4, vcc, 0x7000, v4
	v_add_f32_e32 v2, v0, v7
	v_lshl_b64 v[0:1], v[4:5], 2
	v_add_f32_e32 v2, v2, v14
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
.LBB8_6:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ta2_mv8
		.amdhsa_group_segment_fixed_size 8192
		.amdhsa_private_segment_fixed_size 24
		.amdhsa_kernarg_size 36
		.amdhsa_user_sgpr_count 6
		.amdhsa_user_sgpr_private_segment_buffer 1
		.amdhsa_user_sgpr_dispatch_ptr 0
		.amdhsa_user_sgpr_queue_ptr 0
		.amdhsa_user_sgpr_kernarg_segment_ptr 1
		.amdhsa_user_sgpr_dispatch_id 0
		.amdhsa_user_sgpr_flat_scratch_init 0
		.amdhsa_user_sgpr_private_segment_size 0
		.amdhsa_uses_dynamic_stack 0
		.amdhsa_system_sgpr_private_segment_wavefront_offset 1
		.amdhsa_system_sgpr_workgroup_id_x 1
		.amdhsa_system_sgpr_workgroup_id_y 0
		.amdhsa_system_sgpr_workgroup_id_z 0
		.amdhsa_system_sgpr_workgroup_info 0
		.amdhsa_system_vgpr_workitem_id 0
		.amdhsa_next_free_vgpr 42
		.amdhsa_next_free_sgpr 102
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
.Lfunc_end8:
	.size	ta2_mv8, .Lfunc_end8-ta2_mv8
                                        ; -- End function
	.set ta2_mv8.num_vgpr, 42
	.set ta2_mv8.num_agpr, 0
	.set ta2_mv8.numbered_sgpr, 102
	.set ta2_mv8.private_seg_size, 24
	.set ta2_mv8.uses_vcc, 1
	.set ta2_mv8.uses_flat_scratch, 0
	.set ta2_mv8.has_dyn_sized_stack, 0
	.set ta2_mv8.has_recursion, 0
	.set ta2_mv8.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 33748
; TotalNumSgprs: 104
; NumVgprs: 42
; ScratchSize: 24
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 8192 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 10
; NumSGPRsForWavesPerEU: 104
; NumVGPRsForWavesPerEU: 42
; Occupancy: 5
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 1
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ta2_mv8 ; -- Begin function __clang_ocl_kern_imp_ta2_mv8
	.globl	__clang_ocl_kern_imp_ta2_mv8
	.p2align	2
	.type	__clang_ocl_kern_imp_ta2_mv8,@function
__clang_ocl_kern_imp_ta2_mv8:           ; @__clang_ocl_kern_imp_ta2_mv8
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v9, 0x3ff, v31
	v_readfirstlane_b32 s13, v9
	s_lshr_b32 s22, s13, 6
	v_and_b32_e32 v11, 63, v9
	v_cmp_lt_u32_e32 vcc, s22, v8
	v_mov_b32_e32 v13, 0
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v15, 0
	v_mov_b32_e32 v16, 0
	v_mov_b32_e32 v17, 0
	v_mov_b32_e32 v18, 0
	v_mov_b32_e32 v19, 0
	v_mov_b32_e32 v12, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB9_4
; %bb.1:
	v_mov_b32_e32 v20, 0x700
	v_mad_u64_u32 v[9:10], s[4:5], s12, v20, 0
	s_mov_b32 s21, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v10, v10, v8
	v_mad_u64_u32 v[0:1], s[4:5], v9, v8, v[0:1]
	v_lshlrev_b32_e32 v9, 2, v11
	s_lshl_b32 s4, s22, 10
	v_add_i32_e32 v1, vcc, v10, v1
	v_add_i32_e32 v0, vcc, v0, v9
	s_mov_b32 s6, s21
	s_mov_b32 s20, s21
	v_mov_b32_e32 v12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s18, s22, 3
	s_mov_b64 s[16:17], 0
	s_mov_b64 s[8:9], s[20:21]
	s_mov_b64 s[10:11], s[6:7]
	s_mov_b32 s20, s4
	v_mov_b32_e32 v19, 0
	v_mov_b32_e32 v18, 0
	v_mov_b32_e32 v17, 0
	v_mov_b32_e32 v16, 0
	v_mov_b32_e32 v15, 0
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v13, 0
.LBB9_2:                                ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[9:10], s[4:5], s22, v20, v[0:1]
	s_lshl_b64 s[4:5], s[20:21], 2
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64
	buffer_load_dword v25, v[9:10], s[8:11], 0 addr64
	s_mov_b32 s19, s21
	s_add_i32 s22, s22, 4
	s_addk_i32 s20, 0x1000
	v_cmp_ge_u32_e32 vcc, s22, v8
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2048
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v33, 0xff00ff, v25
	v_lshrrev_b32_e32 v25, 8, v25
	v_and_b32_e32 v34, 0xff00ff, v25
	v_mul_u32_u24_e32 v25, 3, v33
	v_cvt_f32_ubyte1_e32 v35, v25
	v_cvt_f32_ubyte3_e32 v36, v25
	v_mul_u32_u24_e32 v25, 3, v34
	v_cvt_f32_ubyte1_e32 v37, v25
	v_cvt_f32_ubyte3_e32 v38, v25
	v_mul_f32_e32 v25, v23, v36
	v_mac_f32_e32 v25, v21, v35
	v_mac_f32_e32 v25, v22, v37
	v_mac_f32_e32 v25, v24, v38
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:512
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v26, v23, v36
	v_mac_f32_e32 v26, v21, v35
	v_mac_f32_e32 v26, v22, v37
	v_mac_f32_e32 v26, v24, v38
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1024
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v27, v23, v36
	v_mac_f32_e32 v27, v21, v35
	v_mac_f32_e32 v27, v22, v37
	v_mac_f32_e32 v27, v24, v38
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:1536
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v28, v23, v36
	v_mac_f32_e32 v28, v21, v35
	v_mul_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2560
	v_mac_f32_e32 v28, v22, v37
	v_mac_f32_e32 v28, v24, v38
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3072
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3584
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v24, v31, v36
	v_mac_f32_e32 v24, v29, v35
	v_mul_u32_u24_e32 v29, 9, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 9, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:64
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:576
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1088
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1600
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2112
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2624
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3136
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3648
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 27, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 27, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:128
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:640
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1152
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1664
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2176
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2688
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3200
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3712
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0x51, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 0x51, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:192
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:704
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1216
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1728
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2240
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2752
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3264
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3776
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0xf3, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v35, v29
	v_mul_u32_u24_e32 v29, 0xf3, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v34, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:256
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:768
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1280
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1792
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2304
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2816
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3328
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3840
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	buffer_load_dword v29, v[9:10], s[8:11], 0 addr64 offset:256
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v32, v36
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:16
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v30, 0xff00ff, v29
	v_lshrrev_b32_e32 v29, 8, v29
	v_mul_u32_u24_e32 v32, 3, v30
	v_and_b32_e32 v29, 0xff00ff, v29
	v_cvt_f32_ubyte1_e32 v31, v32
	v_cvt_f32_ubyte3_e32 v32, v32
	v_mul_u32_u24_e32 v34, 3, v29
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v35, v31
	v_cvt_f32_ubyte1_e32 v33, v34
	v_mac_f32_e32 v25, v37, v32
	v_cvt_f32_ubyte3_e32 v34, v34
	v_mac_f32_e32 v25, v36, v33
	v_mac_f32_e32 v25, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:528
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v35, v31
	v_mac_f32_e32 v26, v37, v32
	v_mac_f32_e32 v26, v36, v33
	v_mac_f32_e32 v26, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:1040
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v35, v31
	v_mac_f32_e32 v27, v37, v32
	v_mac_f32_e32 v27, v36, v33
	v_mac_f32_e32 v27, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:1552
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v35, v31
	v_mac_f32_e32 v28, v37, v32
	v_mac_f32_e32 v28, v36, v33
	v_mac_f32_e32 v28, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:2064
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v35, v31
	v_mac_f32_e32 v21, v37, v32
	v_mac_f32_e32 v21, v36, v33
	v_mac_f32_e32 v21, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:2576
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v35, v31
	v_mac_f32_e32 v22, v37, v32
	v_mac_f32_e32 v22, v36, v33
	v_mac_f32_e32 v22, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:3088
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v35, v31
	v_mac_f32_e32 v23, v37, v32
	v_mac_f32_e32 v23, v36, v33
	v_mac_f32_e32 v23, v38, v34
	buffer_load_dwordx4 v[35:38], v[2:3], s[4:7], 0 addr64 offset:3600
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v35, v31
	v_mac_f32_e32 v24, v37, v32
	v_mul_u32_u24_e32 v31, 9, v30
	v_mac_f32_e32 v24, v36, v33
	v_cvt_f32_ubyte1_e32 v35, v31
	v_cvt_f32_ubyte3_e32 v36, v31
	v_mul_u32_u24_e32 v31, 9, v29
	v_mac_f32_e32 v24, v38, v34
	v_cvt_f32_ubyte1_e32 v37, v31
	v_cvt_f32_ubyte3_e32 v38, v31
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:80
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v33, v36
	v_mac_f32_e32 v25, v32, v37
	v_mac_f32_e32 v25, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:592
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v33, v36
	v_mac_f32_e32 v26, v32, v37
	v_mac_f32_e32 v26, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1104
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v33, v36
	v_mac_f32_e32 v27, v32, v37
	v_mac_f32_e32 v27, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1616
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v33, v36
	v_mac_f32_e32 v28, v32, v37
	v_mac_f32_e32 v28, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2128
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v33, v36
	v_mac_f32_e32 v21, v32, v37
	v_mac_f32_e32 v21, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2640
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v33, v36
	v_mac_f32_e32 v22, v32, v37
	v_mac_f32_e32 v22, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3152
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v33, v36
	v_mac_f32_e32 v23, v32, v37
	v_mac_f32_e32 v23, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3664
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v33, v36
	v_mul_u32_u24_e32 v31, 27, v30
	v_mac_f32_e32 v24, v32, v37
	v_cvt_f32_ubyte1_e32 v35, v31
	v_cvt_f32_ubyte3_e32 v36, v31
	v_mul_u32_u24_e32 v31, 27, v29
	v_mac_f32_e32 v24, v34, v38
	v_cvt_f32_ubyte1_e32 v37, v31
	v_cvt_f32_ubyte3_e32 v38, v31
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:144
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v33, v36
	v_mac_f32_e32 v25, v32, v37
	v_mac_f32_e32 v25, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:656
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v33, v36
	v_mac_f32_e32 v26, v32, v37
	v_mac_f32_e32 v26, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1168
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v33, v36
	v_mac_f32_e32 v27, v32, v37
	v_mac_f32_e32 v27, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1680
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v33, v36
	v_mac_f32_e32 v28, v32, v37
	v_mac_f32_e32 v28, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2192
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v33, v36
	v_mac_f32_e32 v21, v32, v37
	v_mac_f32_e32 v21, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2704
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v33, v36
	v_mac_f32_e32 v22, v32, v37
	v_mac_f32_e32 v22, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3216
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v33, v36
	v_mac_f32_e32 v23, v32, v37
	v_mac_f32_e32 v23, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3728
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v33, v36
	v_mul_u32_u24_e32 v31, 0x51, v30
	v_mac_f32_e32 v24, v32, v37
	v_cvt_f32_ubyte1_e32 v35, v31
	v_cvt_f32_ubyte3_e32 v36, v31
	v_mul_u32_u24_e32 v31, 0x51, v29
	v_mac_f32_e32 v24, v34, v38
	v_cvt_f32_ubyte1_e32 v37, v31
	v_cvt_f32_ubyte3_e32 v38, v31
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:208
	v_mul_u32_u24_e32 v30, 0xf3, v30
	v_mul_u32_u24_e32 v29, 0xf3, v29
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v33, v36
	v_mac_f32_e32 v25, v32, v37
	v_mac_f32_e32 v25, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:720
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v33, v36
	v_mac_f32_e32 v26, v32, v37
	v_mac_f32_e32 v26, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1232
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v33, v36
	v_mac_f32_e32 v27, v32, v37
	v_mac_f32_e32 v27, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:1744
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v33, v36
	v_mac_f32_e32 v28, v32, v37
	v_mac_f32_e32 v28, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2256
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v33, v36
	v_mac_f32_e32 v21, v32, v37
	v_mac_f32_e32 v21, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:2768
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v33, v36
	v_mac_f32_e32 v22, v32, v37
	v_mac_f32_e32 v22, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3280
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v33, v36
	v_mac_f32_e32 v23, v32, v37
	v_mac_f32_e32 v23, v34, v38
	buffer_load_dwordx4 v[31:34], v[2:3], s[4:7], 0 addr64 offset:3792
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v33, v36
	v_mac_f32_e32 v24, v32, v37
	v_mac_f32_e32 v24, v34, v38
	v_cvt_f32_ubyte1_e32 v33, v30
	v_cvt_f32_ubyte3_e32 v34, v30
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:272
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v34
	v_mac_f32_e32 v25, v30, v35
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:784
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v34
	v_mac_f32_e32 v26, v30, v35
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1296
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v34
	v_mac_f32_e32 v27, v30, v35
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1808
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v34
	v_mac_f32_e32 v28, v30, v35
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2320
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v34
	v_mac_f32_e32 v21, v30, v35
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2832
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v34
	v_mac_f32_e32 v22, v30, v35
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3344
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v34
	v_mac_f32_e32 v23, v30, v35
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3856
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	buffer_load_dword v29, v[9:10], s[8:11], 0 addr64 offset:512
	v_mac_f32_e32 v24, v31, v34
	v_mac_f32_e32 v24, v30, v35
	v_mac_f32_e32 v24, v32, v36
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v33, 0xff00ff, v29
	v_lshrrev_b32_e32 v29, 8, v29
	v_and_b32_e32 v34, 0xff00ff, v29
	v_mul_u32_u24_e32 v29, 3, v33
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 3, v34
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:32
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:544
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1056
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1568
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2080
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2592
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3104
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3616
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 9, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 9, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:96
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:608
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1120
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1632
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2144
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2656
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3168
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3680
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 27, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 27, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:160
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:672
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1184
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1696
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2208
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2720
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3232
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3744
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0x51, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 0x51, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:224
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:736
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1248
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1760
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2272
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2784
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3296
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3808
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0xf3, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v35, v29
	v_mul_u32_u24_e32 v29, 0xf3, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v34, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:288
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:800
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1312
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1824
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2336
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2848
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3360
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3872
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	buffer_load_dword v29, v[9:10], s[8:11], 0 addr64 offset:768
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v32, v36
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v33, 0xff00ff, v29
	v_lshrrev_b32_e32 v29, 8, v29
	v_and_b32_e32 v34, 0xff00ff, v29
	v_mul_u32_u24_e32 v29, 3, v33
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 3, v34
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:48
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:560
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1072
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1584
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2096
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2608
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3120
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3632
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 9, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 9, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:112
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:624
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1136
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1648
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2160
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2672
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3184
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3696
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 27, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 27, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:176
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:688
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1200
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1712
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2224
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2736
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3248
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3760
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0x51, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 0x51, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:240
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:752
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1264
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1776
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2288
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2800
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3312
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3824
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0xf3, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v35, v29
	v_mul_u32_u24_e32 v29, 0xf3, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v34, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:304
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:816
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1328
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1840
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2352
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2864
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3376
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3888
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	buffer_load_dword v29, v[9:10], s[8:11], 0 addr64 offset:1024
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v32, v36
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v33, 0xff00ff, v29
	v_lshrrev_b32_e32 v29, 8, v29
	v_and_b32_e32 v34, 0xff00ff, v29
	v_mul_u32_u24_e32 v29, 3, v33
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 3, v34
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:320
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:832
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1344
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1856
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2368
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2880
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3392
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3904
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 9, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 9, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:352
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:864
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1376
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1888
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2400
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2912
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3424
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3936
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 27, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 27, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:384
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:896
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1408
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1920
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2432
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2944
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3456
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3968
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0x51, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 0x51, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:416
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:928
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1440
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1952
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2464
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2976
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3488
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4000
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0xf3, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v35, v29
	v_mul_u32_u24_e32 v29, 0xf3, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v34, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:448
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:960
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1472
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1984
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2496
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3008
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3520
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4032
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	buffer_load_dword v29, v[9:10], s[8:11], 0 addr64 offset:1280
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v32, v36
	buffer_load_dword v9, v[9:10], s[8:11], 0 addr64 offset:1536
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v33, 0xff00ff, v29
	v_lshrrev_b32_e32 v29, 8, v29
	v_and_b32_e32 v34, 0xff00ff, v29
	v_mul_u32_u24_e32 v29, 3, v33
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 3, v34
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:336
	s_waitcnt vmcnt(1)
	v_lshlrev_b32_e32 v10, 8, v9
	v_and_b32_e32 v10, 0xff0000, v10
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:848
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1360
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1872
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2384
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2896
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3408
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3920
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 9, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 9, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:368
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:880
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1392
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1904
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2416
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2928
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3440
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3952
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 27, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 27, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:400
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:912
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1424
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1936
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2448
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2960
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3472
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3984
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0x51, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v35, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	v_mul_u32_u24_e32 v29, 0x51, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v37, v29
	v_cvt_f32_ubyte3_e32 v38, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:432
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v35
	v_mac_f32_e32 v25, v31, v36
	v_mac_f32_e32 v25, v30, v37
	v_mac_f32_e32 v25, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:944
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v35
	v_mac_f32_e32 v26, v31, v36
	v_mac_f32_e32 v26, v30, v37
	v_mac_f32_e32 v26, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1456
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v35
	v_mac_f32_e32 v27, v31, v36
	v_mac_f32_e32 v27, v30, v37
	v_mac_f32_e32 v27, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1968
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v35
	v_mac_f32_e32 v28, v31, v36
	v_mac_f32_e32 v28, v30, v37
	v_mac_f32_e32 v28, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2480
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v35
	v_mac_f32_e32 v21, v31, v36
	v_mac_f32_e32 v21, v30, v37
	v_mac_f32_e32 v21, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2992
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v35
	v_mac_f32_e32 v22, v31, v36
	v_mac_f32_e32 v22, v30, v37
	v_mac_f32_e32 v22, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3504
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v35
	v_mac_f32_e32 v23, v31, v36
	v_mac_f32_e32 v23, v30, v37
	v_mac_f32_e32 v23, v32, v38
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4016
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v35
	v_mac_f32_e32 v24, v31, v36
	v_mul_u32_u24_e32 v29, 0xf3, v33
	v_mac_f32_e32 v24, v30, v37
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v35, v29
	v_mul_u32_u24_e32 v29, 0xf3, v34
	v_mac_f32_e32 v24, v32, v38
	v_cvt_f32_ubyte1_e32 v34, v29
	v_cvt_f32_ubyte3_e32 v36, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:464
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:976
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1488
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2000
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2512
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3024
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3536
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4048
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	v_and_b32_e32 v29, 0xff, v9
	v_mac_f32_e32 v24, v31, v35
	v_or_b32_e32 v10, v10, v29
	v_mac_f32_e32 v24, v30, v34
	v_mul_u32_u24_e32 v29, 3, v10
	v_mul_u32_u24_e32 v30, 9, v10
	v_mac_f32_e32 v24, v32, v36
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v34, v29
	v_cvt_f32_ubyte1_e32 v35, v30
	v_cvt_f32_ubyte3_e32 v36, v30
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:480
	v_lshrrev_b32_e32 v9, 16, v9
	v_cvt_f32_f16_e32 v9, v9
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:992
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1504
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2016
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2528
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3040
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3552
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v32, v36
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4064
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v31, v35
	v_mul_u32_u24_e32 v29, 27, v10
	v_mac_f32_e32 v24, v32, v36
	v_cvt_f32_ubyte1_e32 v33, v29
	v_cvt_f32_ubyte3_e32 v34, v29
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:496
	v_mul_u32_u24_e32 v10, 0x51, v10
	v_cvt_f32_ubyte1_e32 v35, v10
	v_cvt_f32_ubyte3_e32 v10, v10
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v25, v29, v33
	v_mac_f32_e32 v25, v30, v34
	v_mac_f32_e32 v25, v31, v35
	v_mac_f32_e32 v25, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1008
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v26, v29, v33
	v_mac_f32_e32 v26, v30, v34
	v_mac_f32_e32 v26, v31, v35
	v_mac_f32_e32 v26, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:1520
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v27, v29, v33
	v_mac_f32_e32 v27, v30, v34
	v_mac_f32_e32 v27, v31, v35
	v_mac_f32_e32 v27, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2032
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v29, v33
	v_mac_f32_e32 v28, v30, v34
	v_mac_f32_e32 v28, v31, v35
	v_mac_f32_e32 v28, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:2544
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v21, v29, v33
	v_mac_f32_e32 v21, v30, v34
	v_mac_f32_e32 v21, v31, v35
	v_mac_f32_e32 v21, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3056
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v22, v29, v33
	v_mac_f32_e32 v22, v30, v34
	v_mac_f32_e32 v22, v31, v35
	v_mac_f32_e32 v22, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:3568
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v29, v33
	v_mac_f32_e32 v23, v30, v34
	v_mac_f32_e32 v23, v31, v35
	v_mac_f32_e32 v23, v32, v10
	buffer_load_dwordx4 v[29:32], v[2:3], s[4:7], 0 addr64 offset:4080
	s_lshl_b64 s[4:5], s[18:19], 2
	s_add_i32 s18, s18, 32
	s_or_b64 s[16:17], vcc, s[16:17]
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v24, v29, v33
	v_mac_f32_e32 v24, v30, v34
	v_mac_f32_e32 v24, v31, v35
	v_mac_f32_e32 v24, v32, v10
	buffer_load_dwordx4 v[29:32], v[4:5], s[4:7], 0 addr64
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v10, v25, v29
	v_sub_f32_e32 v29, v26, v30
	v_sub_f32_e32 v30, v27, v31
	v_sub_f32_e32 v31, v28, v32
	buffer_load_dwordx4 v[25:28], v[4:5], s[4:7], 0 addr64 offset:16
	v_mac_f32_e32 v12, v10, v9
	v_mac_f32_e32 v19, v29, v9
	v_mac_f32_e32 v18, v30, v9
	v_mac_f32_e32 v17, v31, v9
	s_waitcnt vmcnt(0)
	v_sub_f32_e32 v21, v21, v25
	v_sub_f32_e32 v22, v22, v26
	v_sub_f32_e32 v23, v23, v27
	v_sub_f32_e32 v24, v24, v28
	v_mac_f32_e32 v16, v21, v9
	v_mac_f32_e32 v15, v22, v9
	v_mac_f32_e32 v14, v23, v9
	v_mac_f32_e32 v13, v24, v9
	s_andn2_b64 exec, exec, s[16:17]
	s_cbranch_execnz .LBB9_2
; %bb.3:
	s_or_b64 exec, exec, s[16:17]
.LBB9_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v12
	ds_write_b32 v0, v19
	ds_write_b32 v0, v18
	ds_write_b32 v0, v17
	ds_write_b32 v0, v16
	ds_write_b32 v0, v15
	ds_write_b32 v0, v14
	ds_write_b32 v0, v13
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB9_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_lshl_b32 s4, s12, 6
	v_or_b32_e32 v0, s4, v11
	s_trap 2
	ds_read_b32 v4, v0
	ds_read_b32 v5, v0
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[2:3], v[0:1], 2
	s_mov_b32 s6, 0
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v8, v4, v4
	v_add_i32_e32 v2, vcc, v6, v2
	v_add_f32_e32 v8, v8, v4
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_f32_e32 v4, v8, v4
	s_movk_i32 s8, 0x1000
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_movk_i32 s8, 0x2000
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_movk_i32 s8, 0x3000
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_movk_i32 s8, 0x4000
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v4, v5, v5
	v_add_i32_e32 v2, vcc, v6, v2
	v_add_f32_e32 v4, v4, v5
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_f32_e32 v4, v4, v5
	s_movk_i32 s8, 0x5000
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	s_movk_i32 s8, 0x6000
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v2, vcc, s8, v0
	v_mov_b32_e32 v3, v1
	v_lshl_b64 v[2:3], v[2:3], 2
	v_add_i32_e32 v2, vcc, v6, v2
	v_addc_u32_e32 v3, vcc, v7, v3, vcc
	v_add_i32_e32 v0, vcc, 0x7000, v0
	v_lshl_b64 v[0:1], v[0:1], 2
	buffer_store_dword v4, v[2:3], s[4:7], 0 addr64
	v_add_i32_e32 v0, vcc, v6, v0
	v_addc_u32_e32 v1, vcc, v7, v1, vcc
	buffer_store_dword v4, v[0:1], s[4:7], 0 addr64
.LBB9_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end9:
	.size	__clang_ocl_kern_imp_ta2_mv8, .Lfunc_end9-__clang_ocl_kern_imp_ta2_mv8
                                        ; -- End function
	.set __clang_ocl_kern_imp_ta2_mv8.num_vgpr, 39
	.set __clang_ocl_kern_imp_ta2_mv8.num_agpr, 0
	.set __clang_ocl_kern_imp_ta2_mv8.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ta2_mv8.private_seg_size, 0
	.set __clang_ocl_kern_imp_ta2_mv8.uses_vcc, 1
	.set __clang_ocl_kern_imp_ta2_mv8.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ta2_mv8.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ta2_mv8.has_recursion, 0
	.set __clang_ocl_kern_imp_ta2_mv8.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 9076
; TotalNumSgprs: 34
; NumVgprs: 39
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	tb_mv                   ; -- Begin function tb_mv
	.globl	tb_mv
	.p2align	8
	.type	tb_mv,@function
tb_mv:                                  ; @tb_mv
; %bb.0:
	s_load_dwordx2 s[0:1], s[4:5], 0x2
	s_load_dwordx2 s[2:3], s[4:5], 0x8
	s_mov_b32 s26, 0
	s_lshl_b32 s8, s6, 7
	s_mov_b32 s9, s26
	s_lshl_b64 s[8:9], s[8:9], 2
	s_waitcnt lgkmcnt(0)
	s_add_u32 s0, s0, s8
	s_addc_u32 s1, s1, s9
	v_mul_u32_u24_e32 v1, 3, v0
	s_load_dwordx16 s[68:83], s[0:1], 0x0
	v_cvt_f32_ubyte1_e32 v2, v1
	v_and_b32_e32 v1, 0xff, v1
	v_mul_u32_u24_e32 v1, 3, v1
	v_cvt_f32_ubyte1_e32 v3, v1
	v_and_b32_e32 v1, 0xff, v1
	s_load_dwordx16 s[52:67], s[0:1], 0x10
	s_load_dwordx16 s[36:51], s[0:1], 0x20
	s_load_dwordx16 s[8:23], s[0:1], 0x30
	v_mul_u32_u24_e32 v1, 3, v1
	v_cvt_f32_ubyte1_e32 v4, v1
	v_and_b32_e32 v1, 0xff, v1
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v6, s68, v2
	v_mul_f32_e32 v7, s69, v2
	v_mul_f32_e32 v8, s70, v2
	v_mul_f32_e32 v9, s71, v2
	v_mul_f32_e32 v10, s72, v2
	v_mul_f32_e32 v11, s73, v2
	v_mul_f32_e32 v12, s74, v2
	v_mul_f32_e32 v13, s75, v2
	v_mul_f32_e32 v14, s76, v2
	v_mul_f32_e32 v15, s77, v2
	v_mul_f32_e32 v16, s78, v2
	v_mul_f32_e32 v17, s79, v2
	v_mul_f32_e32 v18, s80, v2
	v_mul_f32_e32 v19, s81, v2
	v_mul_f32_e32 v20, s82, v2
	v_mul_f32_e32 v21, s83, v2
	s_load_dwordx16 s[68:83], s[0:1], 0x40
	v_mul_u32_u24_e32 v1, 3, v1
	v_mac_f32_e32 v6, s52, v3
	v_mac_f32_e32 v7, s53, v3
	v_mac_f32_e32 v8, s54, v3
	v_mac_f32_e32 v9, s55, v3
	v_mac_f32_e32 v10, s56, v3
	v_mac_f32_e32 v11, s57, v3
	v_mac_f32_e32 v12, s58, v3
	v_mac_f32_e32 v13, s59, v3
	v_mac_f32_e32 v14, s60, v3
	v_mac_f32_e32 v15, s61, v3
	v_mac_f32_e32 v16, s62, v3
	v_mac_f32_e32 v17, s63, v3
	v_mac_f32_e32 v18, s64, v3
	v_mac_f32_e32 v19, s65, v3
	v_mac_f32_e32 v20, s66, v3
	v_mac_f32_e32 v21, s67, v3
	s_load_dwordx16 s[52:67], s[0:1], 0x50
	v_cvt_f32_ubyte1_e32 v5, v1
	v_and_b32_e32 v1, 0xff, v1
	v_mul_u32_u24_e32 v1, 3, v1
	v_mac_f32_e32 v6, s36, v4
	v_mac_f32_e32 v7, s37, v4
	v_mac_f32_e32 v8, s38, v4
	v_mac_f32_e32 v9, s39, v4
	v_mac_f32_e32 v10, s40, v4
	v_mac_f32_e32 v11, s41, v4
	v_mac_f32_e32 v12, s42, v4
	v_mac_f32_e32 v13, s43, v4
	v_mac_f32_e32 v14, s44, v4
	v_mac_f32_e32 v15, s45, v4
	v_mac_f32_e32 v16, s46, v4
	v_mac_f32_e32 v17, s47, v4
	v_mac_f32_e32 v18, s48, v4
	v_mac_f32_e32 v19, s49, v4
	v_mac_f32_e32 v20, s50, v4
	v_mac_f32_e32 v21, s51, v4
	s_load_dwordx16 s[36:51], s[0:1], 0x60
	v_cvt_f32_ubyte1_e32 v1, v1
	v_mac_f32_e32 v6, s8, v5
	v_mac_f32_e32 v7, s9, v5
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v6, s68, v1
	v_lshlrev_b32_e32 v22, 2, v0
	v_mac_f32_e32 v7, s69, v1
	s_mov_b32 m0, -1
	v_mac_f32_e32 v8, s10, v5
	v_mac_f32_e32 v9, s11, v5
	v_mac_f32_e32 v10, s12, v5
	v_mac_f32_e32 v11, s13, v5
	v_mac_f32_e32 v12, s14, v5
	v_mac_f32_e32 v13, s15, v5
	v_mac_f32_e32 v14, s16, v5
	v_mac_f32_e32 v15, s17, v5
	v_mac_f32_e32 v16, s18, v5
	v_mac_f32_e32 v17, s19, v5
	v_mac_f32_e32 v18, s20, v5
	v_mac_f32_e32 v19, s21, v5
	v_mac_f32_e32 v20, s22, v5
	v_mac_f32_e32 v21, s23, v5
	s_load_dwordx16 s[8:23], s[0:1], 0x70
	ds_write2st64_b32 v22, v6, v7 offset1:4
	v_mul_f32_e32 v6, s52, v2
	v_mul_f32_e32 v7, s53, v2
	v_mac_f32_e32 v6, s60, v3
	v_mac_f32_e32 v7, s61, v3
	v_mac_f32_e32 v6, s36, v4
	v_mac_f32_e32 v7, s37, v4
	v_mac_f32_e32 v6, s44, v5
	v_mac_f32_e32 v7, s45, v5
	s_waitcnt lgkmcnt(0)
	v_mac_f32_e32 v6, s8, v1
	v_mac_f32_e32 v7, s9, v1
	ds_write2st64_b32 v22, v6, v7 offset0:64 offset1:68
	v_mul_f32_e32 v6, s54, v2
	v_mul_f32_e32 v7, s55, v2
	v_mac_f32_e32 v6, s62, v3
	v_mac_f32_e32 v7, s63, v3
	v_mac_f32_e32 v6, s38, v4
	v_mac_f32_e32 v7, s39, v4
	v_mac_f32_e32 v6, s46, v5
	v_mac_f32_e32 v7, s47, v5
	v_mac_f32_e32 v6, s10, v1
	v_mac_f32_e32 v7, s11, v1
	ds_write2st64_b32 v22, v6, v7 offset0:72 offset1:76
	v_mul_f32_e32 v6, s56, v2
	v_mul_f32_e32 v7, s57, v2
	v_mac_f32_e32 v6, s64, v3
	v_mac_f32_e32 v7, s65, v3
	v_mac_f32_e32 v6, s40, v4
	v_mac_f32_e32 v7, s41, v4
	v_mac_f32_e32 v6, s48, v5
	v_mac_f32_e32 v7, s49, v5
	v_mac_f32_e32 v6, s12, v1
	v_mac_f32_e32 v7, s13, v1
	ds_write2st64_b32 v22, v6, v7 offset0:80 offset1:84
	v_mul_f32_e32 v6, s58, v2
	v_mul_f32_e32 v7, s59, v2
	v_mac_f32_e32 v6, s66, v3
	v_mac_f32_e32 v7, s67, v3
	v_mac_f32_e32 v6, s42, v4
	v_mac_f32_e32 v7, s43, v4
	v_mac_f32_e32 v6, s50, v5
	v_mac_f32_e32 v7, s51, v5
	v_mac_f32_e32 v8, s70, v1
	v_mac_f32_e32 v9, s71, v1
	v_mac_f32_e32 v10, s72, v1
	v_mac_f32_e32 v11, s73, v1
	v_mac_f32_e32 v12, s74, v1
	v_mac_f32_e32 v13, s75, v1
	v_mac_f32_e32 v14, s76, v1
	v_mac_f32_e32 v15, s77, v1
	v_mac_f32_e32 v16, s78, v1
	v_mac_f32_e32 v17, s79, v1
	v_mac_f32_e32 v18, s80, v1
	v_mac_f32_e32 v19, s81, v1
	v_mac_f32_e32 v20, s82, v1
	v_mac_f32_e32 v21, s83, v1
	v_mac_f32_e32 v6, s14, v1
	v_mac_f32_e32 v7, s15, v1
	v_mul_f32_e32 v1, s16, v2
	v_mul_f32_e32 v2, s17, v2
	ds_write2st64_b32 v22, v6, v7 offset0:88 offset1:92
	v_mac_f32_e32 v1, s18, v3
	v_mac_f32_e32 v2, s19, v3
	v_lshrrev_b32_e32 v6, 6, v0
	v_mac_f32_e32 v1, s20, v4
	v_mac_f32_e32 v2, s21, v4
	v_cmp_le_u32_e32 vcc, s3, v6
	v_mac_f32_e32 v1, s22, v5
	v_mac_f32_e32 v2, s23, v5
	s_and_b64 s[0:1], vcc, exec
	ds_write2st64_b32 v22, v8, v9 offset0:8 offset1:12
	ds_write2st64_b32 v22, v10, v11 offset0:16 offset1:20
	ds_write2st64_b32 v22, v12, v13 offset0:24 offset1:28
	ds_write2st64_b32 v22, v14, v15 offset0:32 offset1:36
	ds_write2st64_b32 v22, v16, v17 offset0:40 offset1:44
	ds_write2st64_b32 v22, v18, v19 offset0:48 offset1:52
	ds_write2st64_b32 v22, v20, v21 offset0:56 offset1:60
	ds_write2st64_b32 v22, v1, v2 offset0:96 offset1:100
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc1 .LBB10_3
; %bb.1:
	s_load_dwordx4 s[8:11], s[4:5], 0x4
	s_load_dwordx2 s[0:1], s[4:5], 0x0
	s_mov_b32 s7, s26
	s_lshl_b64 s[4:5], s[6:7], 2
	v_and_b32_e32 v0, 63, v0
	s_waitcnt lgkmcnt(0)
	s_add_u32 s4, s8, s4
	s_addc_u32 s5, s9, s5
	v_lshlrev_b32_e32 v4, 2, v0
	s_load_dword s8, s[4:5], 0x0
	v_mov_b32_e32 v1, s1
	v_add_i32_e32 v0, vcc, s0, v4
	v_mov_b32_e32 v2, s6
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	v_mad_u64_u32 v[2:3], s[0:1], s3, v2, 0
	v_mov_b32_e32 v5, s11
	v_add_i32_e32 v7, vcc, s10, v4
	v_addc_u32_e32 v8, vcc, 0, v5, vcc
	v_mov_b32_e32 v4, s6
	s_mov_b32 s27, 0x100f000
	v_mov_b32_e32 v5, s7
	s_movk_i32 s9, 0x700
	s_mov_b32 s6, s26
	s_mov_b32 s7, s27
	s_mov_b32 s4, s26
	s_mov_b32 s5, s26
	s_mov_b64 s[24:25], 0
.LBB10_2:                               ; =>This Inner Loop Header: Depth=1
	v_add_i32_e32 v11, vcc, v2, v6
	v_mad_u64_u32 v[9:10], s[0:1], v6, s2, v[4:5]
	v_addc_u32_e32 v12, vcc, 0, v3, vcc
	v_lshl_b64 v[11:12], v[11:12], 8
	v_mul_lo_u32 v13, v10, s9
	v_add_i32_e64 v11, s[0:1], v11, v7
	v_addc_u32_e64 v12, s[0:1], v12, v8, s[0:1]
	v_mad_u64_u32 v[9:10], s[0:1], v9, s9, v[0:1]
	v_add_i32_e32 v6, vcc, 4, v6
	v_add_i32_e64 v10, s[0:1], v13, v10
	buffer_load_dword v13, v[9:10], s[4:7], 0 addr64
	buffer_load_dword v14, v[9:10], s[4:7], 0 addr64 offset:256
	buffer_load_dword v15, v[9:10], s[4:7], 0 addr64 offset:512
	buffer_load_dword v16, v[9:10], s[4:7], 0 addr64 offset:768
	buffer_load_dword v17, v[9:10], s[4:7], 0 addr64 offset:1024
	buffer_load_dword v18, v[9:10], s[4:7], 0 addr64 offset:1280
	buffer_load_dword v9, v[9:10], s[4:7], 0 addr64 offset:1536
	v_cmp_gt_u32_e32 vcc, s3, v6
	s_and_b64 vcc, exec, vcc
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v10, 0xff, v13
	v_lshrrev_b32_e32 v19, 6, v13
	v_lshrrev_b32_e32 v20, 14, v13
	v_lshrrev_b32_e32 v13, 22, v13
	s_waitcnt vmcnt(5)
	v_and_b32_e32 v21, 0xff, v14
	v_lshrrev_b32_e32 v22, 6, v14
	v_lshrrev_b32_e32 v23, 14, v14
	v_lshrrev_b32_e32 v14, 22, v14
	s_waitcnt vmcnt(4)
	v_and_b32_e32 v24, 0xff, v15
	v_lshrrev_b32_e32 v25, 6, v15
	v_lshrrev_b32_e32 v26, 14, v15
	v_lshrrev_b32_e32 v15, 22, v15
	s_waitcnt vmcnt(3)
	v_and_b32_e32 v27, 0xff, v16
	v_lshrrev_b32_e32 v28, 6, v16
	v_lshrrev_b32_e32 v29, 14, v16
	v_lshrrev_b32_e32 v16, 22, v16
	s_waitcnt vmcnt(2)
	v_and_b32_e32 v30, 0xff, v17
	v_lshrrev_b32_e32 v31, 6, v17
	v_lshrrev_b32_e32 v32, 14, v17
	v_lshrrev_b32_e32 v17, 22, v17
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v33, 0xff, v18
	v_lshrrev_b32_e32 v34, 6, v18
	v_lshrrev_b32_e32 v35, 14, v18
	v_lshrrev_b32_e32 v18, 22, v18
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v36, 0xff, v9
	v_lshrrev_b32_e32 v37, 6, v9
	v_lshlrev_b32_e32 v10, 2, v10
	v_and_b32_e32 v19, 0x3fc, v19
	v_and_b32_e32 v20, 0x3fc, v20
	v_and_b32_e32 v13, 0x3fc, v13
	v_lshlrev_b32_e32 v21, 2, v21
	v_and_b32_e32 v22, 0x3fc, v22
	v_and_b32_e32 v23, 0x3fc, v23
	v_and_b32_e32 v14, 0x3fc, v14
	v_lshlrev_b32_e32 v24, 2, v24
	v_and_b32_e32 v25, 0x3fc, v25
	v_and_b32_e32 v26, 0x3fc, v26
	v_and_b32_e32 v15, 0x3fc, v15
	v_lshlrev_b32_e32 v27, 2, v27
	v_and_b32_e32 v28, 0x3fc, v28
	v_and_b32_e32 v29, 0x3fc, v29
	v_and_b32_e32 v16, 0x3fc, v16
	v_lshlrev_b32_e32 v30, 2, v30
	v_and_b32_e32 v31, 0x3fc, v31
	v_and_b32_e32 v32, 0x3fc, v32
	v_and_b32_e32 v17, 0x3fc, v17
	v_lshlrev_b32_e32 v33, 2, v33
	v_and_b32_e32 v34, 0x3fc, v34
	v_and_b32_e32 v35, 0x3fc, v35
	v_and_b32_e32 v18, 0x3fc, v18
	v_lshlrev_b32_e32 v36, 2, v36
	v_and_b32_e32 v37, 0x3fc, v37
	ds_read_b32 v10, v10
	ds_read_b32 v19, v19 offset:1024
	ds_read_b32 v20, v20 offset:2048
	ds_read_b32 v13, v13 offset:3072
	ds_read_b32 v21, v21 offset:4096
	ds_read_b32 v22, v22 offset:5120
	ds_read_b32 v23, v23 offset:6144
	ds_read_b32 v14, v14 offset:7168
	ds_read_b32 v24, v24 offset:8192
	ds_read_b32 v25, v25 offset:9216
	ds_read_b32 v26, v26 offset:10240
	ds_read_b32 v15, v15 offset:11264
	ds_read_b32 v27, v27 offset:12288
	ds_read_b32 v28, v28 offset:13312
	ds_read_b32 v29, v29 offset:14336
	ds_read_b32 v16, v16 offset:15360
	ds_read_b32 v30, v30 offset:16384
	ds_read_b32 v31, v31 offset:17408
	ds_read_b32 v32, v32 offset:18432
	ds_read_b32 v17, v17 offset:19456
	ds_read_b32 v33, v33 offset:20480
	ds_read_b32 v34, v34 offset:21504
	ds_read_b32 v35, v35 offset:22528
	ds_read_b32 v18, v18 offset:23552
	ds_read_b32 v36, v36 offset:24576
	ds_read_b32 v37, v37 offset:25600
	s_waitcnt lgkmcnt(0)
	v_subrev_f32_e32 v10, s8, v10
	v_add_f32_e32 v10, v10, v19
	v_add_f32_e32 v10, v10, v20
	v_add_f32_e32 v10, v10, v13
	v_add_f32_e32 v10, v10, v21
	v_add_f32_e32 v10, v10, v22
	v_add_f32_e32 v10, v10, v23
	v_add_f32_e32 v10, v10, v14
	v_add_f32_e32 v10, v10, v24
	v_add_f32_e32 v10, v10, v25
	v_add_f32_e32 v10, v10, v26
	v_add_f32_e32 v10, v10, v15
	v_add_f32_e32 v10, v10, v27
	v_add_f32_e32 v10, v10, v28
	v_add_f32_e32 v10, v10, v29
	v_add_f32_e32 v10, v10, v16
	v_add_f32_e32 v10, v10, v30
	v_add_f32_e32 v10, v10, v31
	v_add_f32_e32 v10, v10, v32
	v_add_f32_e32 v10, v10, v17
	v_add_f32_e32 v10, v10, v33
	v_lshrrev_b32_e32 v9, 16, v9
	v_add_f32_e32 v10, v10, v34
	v_cvt_f32_f16_e32 v9, v9
	v_add_f32_e32 v10, v10, v35
	v_add_f32_e32 v10, v10, v18
	v_add_f32_e32 v10, v10, v36
	v_add_f32_e32 v10, v10, v37
	v_mul_f32_e32 v9, v10, v9
	buffer_store_dword v9, v[11:12], s[24:27], 0 addr64
	s_mov_b64 vcc, vcc
	s_cbranch_vccnz .LBB10_2
.LBB10_3:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel tb_mv
		.amdhsa_group_segment_fixed_size 26624
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 40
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
		.amdhsa_next_free_vgpr 85
		.amdhsa_next_free_sgpr 102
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
.Lfunc_end10:
	.size	tb_mv, .Lfunc_end10-tb_mv
                                        ; -- End function
	.set tb_mv.num_vgpr, 38
	.set tb_mv.num_agpr, 0
	.set tb_mv.numbered_sgpr, 84
	.set tb_mv.private_seg_size, 0
	.set tb_mv.uses_vcc, 1
	.set tb_mv.uses_flat_scratch, 0
	.set tb_mv.has_dyn_sized_stack, 0
	.set tb_mv.has_recursion, 0
	.set tb_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 1736
; TotalNumSgprs: 86
; NumVgprs: 38
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 26624 bytes/workgroup (compile time only)
; SGPRBlocks: 12
; VGPRBlocks: 21
; NumSGPRsForWavesPerEU: 104
; NumVGPRsForWavesPerEU: 85
; Occupancy: 2
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_tb_mv ; -- Begin function __clang_ocl_kern_imp_tb_mv
	.globl	__clang_ocl_kern_imp_tb_mv
	.p2align	2
	.type	__clang_ocl_kern_imp_tb_mv,@function
__clang_ocl_kern_imp_tb_mv:             ; @__clang_ocl_kern_imp_tb_mv
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	s_mov_b32 s6, 0
	s_lshl_b32 s4, s12, 7
	s_mov_b32 s5, s6
	s_mov_b32 s7, 0x100f000
	s_lshl_b64 s[4:5], s[4:5], 2
	buffer_load_dwordx4 v[12:15], v[2:3], s[4:7], 0 addr64
	buffer_load_dwordx4 v[17:20], v[2:3], s[4:7], 0 addr64 offset:64
	buffer_load_dwordx4 v[21:24], v[2:3], s[4:7], 0 addr64 offset:16
	buffer_load_dwordx4 v[25:28], v[2:3], s[4:7], 0 addr64 offset:80
	v_and_b32_e32 v10, 0x3ff, v31
	v_mul_u32_u24_e32 v16, 3, v10
	v_cvt_f32_ubyte1_e32 v11, v16
	v_and_b32_e32 v16, 0xff, v16
	v_mul_u32_u24_e32 v29, 3, v16
	v_cvt_f32_ubyte1_e32 v16, v29
	s_mov_b64 s[8:9], 0xc8
	s_load_dwordx2 s[8:9], s[8:9], 0x0
	s_mov_b32 m0, -1
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[8:9]
	s_waitcnt vmcnt(3)
	v_mul_f32_e32 v14, v14, v11
	v_mul_f32_e32 v15, v15, v11
	s_waitcnt vmcnt(2)
	v_mac_f32_e32 v14, v19, v16
	v_mac_f32_e32 v15, v20, v16
	s_waitcnt vmcnt(1)
	v_mul_f32_e32 v19, v21, v11
	v_mul_f32_e32 v20, v22, v11
	v_mul_f32_e32 v21, v23, v11
	v_mul_f32_e32 v22, v24, v11
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v25, v16
	v_mac_f32_e32 v20, v26, v16
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:128
	v_mul_f32_e32 v12, v12, v11
	v_mul_f32_e32 v13, v13, v11
	v_mac_f32_e32 v12, v17, v16
	v_and_b32_e32 v17, 0xff, v29
	v_mac_f32_e32 v13, v18, v16
	v_mul_u32_u24_e32 v18, 3, v17
	v_cvt_f32_ubyte1_e32 v17, v18
	v_mac_f32_e32 v21, v27, v16
	v_mac_f32_e32 v22, v28, v16
	v_and_b32_e32 v18, 0xff, v18
	v_mul_u32_u24_e32 v27, 3, v18
	v_cvt_f32_ubyte1_e32 v18, v27
	v_and_b32_e32 v27, 0xff, v27
	v_mul_u32_u24_e32 v27, 3, v27
	v_cvt_f32_ubyte1_e32 v27, v27
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v12, v23, v17
	v_mac_f32_e32 v13, v24, v17
	v_mac_f32_e32 v14, v25, v17
	v_mac_f32_e32 v15, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:144
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v23, v17
	v_mac_f32_e32 v20, v24, v17
	v_mac_f32_e32 v21, v25, v17
	v_mac_f32_e32 v22, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:192
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v12, v23, v18
	v_mac_f32_e32 v13, v24, v18
	v_mac_f32_e32 v14, v25, v18
	v_mac_f32_e32 v15, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:208
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v23, v18
	v_mac_f32_e32 v20, v24, v18
	v_mac_f32_e32 v21, v25, v18
	v_mac_f32_e32 v22, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:256
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v12, v23, v27
	v_mac_f32_e32 v13, v24, v27
	v_mac_f32_e32 v14, v25, v27
	v_mac_f32_e32 v15, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:272
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v19, v23, v27
	v_mac_f32_e32 v20, v24, v27
	v_mac_f32_e32 v21, v25, v27
	v_mac_f32_e32 v22, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:32
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v28, v23, v11
	v_mul_f32_e32 v29, v24, v11
	v_mul_f32_e32 v30, v25, v11
	v_mul_f32_e32 v31, v26, v11
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:96
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v23, v16
	v_mac_f32_e32 v29, v24, v16
	v_mac_f32_e32 v30, v25, v16
	v_mac_f32_e32 v31, v26, v16
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:160
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v23, v17
	v_mac_f32_e32 v29, v24, v17
	v_mac_f32_e32 v30, v25, v17
	v_mac_f32_e32 v31, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:224
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v23, v18
	v_mac_f32_e32 v29, v24, v18
	v_mac_f32_e32 v30, v25, v18
	v_mac_f32_e32 v31, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:288
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v28, v23, v27
	v_mac_f32_e32 v29, v24, v27
	v_mac_f32_e32 v30, v25, v27
	v_mac_f32_e32 v31, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:48
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v32, v23, v11
	v_mul_f32_e32 v33, v24, v11
	v_mul_f32_e32 v34, v25, v11
	v_mul_f32_e32 v35, v26, v11
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:112
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v32, v23, v16
	v_mac_f32_e32 v33, v24, v16
	v_mac_f32_e32 v34, v25, v16
	v_mac_f32_e32 v35, v26, v16
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:176
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v32, v23, v17
	v_mac_f32_e32 v33, v24, v17
	v_mac_f32_e32 v34, v25, v17
	v_mac_f32_e32 v35, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:240
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v32, v23, v18
	v_mac_f32_e32 v33, v24, v18
	v_mac_f32_e32 v34, v25, v18
	v_mac_f32_e32 v35, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:304
	s_trap 2
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v32, v23, v27
	v_mac_f32_e32 v33, v24, v27
	v_mac_f32_e32 v34, v25, v27
	v_mac_f32_e32 v35, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:320
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v36, v23, v11
	v_mul_f32_e32 v37, v24, v11
	v_mul_f32_e32 v38, v25, v11
	v_mul_f32_e32 v39, v26, v11
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:352
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v36, v23, v16
	v_mac_f32_e32 v37, v24, v16
	v_mac_f32_e32 v38, v25, v16
	v_mac_f32_e32 v39, v26, v16
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:384
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v36, v23, v17
	v_mac_f32_e32 v37, v24, v17
	v_mac_f32_e32 v38, v25, v17
	v_mac_f32_e32 v39, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:416
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v36, v23, v18
	v_mac_f32_e32 v37, v24, v18
	v_mac_f32_e32 v38, v25, v18
	v_mac_f32_e32 v39, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:448
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v36, v23, v27
	v_mac_f32_e32 v37, v24, v27
	v_mac_f32_e32 v38, v25, v27
	v_mac_f32_e32 v39, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:336
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v48, v23, v11
	v_mul_f32_e32 v49, v24, v11
	v_mul_f32_e32 v50, v25, v11
	v_mul_f32_e32 v51, v26, v11
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:368
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v48, v23, v16
	v_mac_f32_e32 v49, v24, v16
	v_mac_f32_e32 v50, v25, v16
	v_mac_f32_e32 v51, v26, v16
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:400
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v48, v23, v17
	v_mac_f32_e32 v49, v24, v17
	v_mac_f32_e32 v50, v25, v17
	v_mac_f32_e32 v51, v26, v17
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:432
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v48, v23, v18
	v_mac_f32_e32 v49, v24, v18
	v_mac_f32_e32 v50, v25, v18
	v_mac_f32_e32 v51, v26, v18
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:464
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v48, v23, v27
	v_mac_f32_e32 v49, v24, v27
	v_mac_f32_e32 v50, v25, v27
	v_mac_f32_e32 v51, v26, v27
	buffer_load_dwordx4 v[23:26], v[2:3], s[4:7], 0 addr64 offset:480
	ds_write_b32 v0, v12
	ds_write_b32 v0, v13
	ds_write_b32 v0, v14
	ds_write_b32 v0, v15
	ds_write_b32 v0, v19
	ds_write_b32 v0, v20
	ds_write_b32 v0, v21
	ds_write_b32 v0, v22
	ds_write_b32 v0, v28
	ds_write_b32 v0, v29
	ds_write_b32 v0, v30
	ds_write_b32 v0, v31
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v23, v23, v11
	v_mul_f32_e32 v24, v24, v11
	buffer_load_dwordx4 v[11:14], v[2:3], s[4:7], 0 addr64 offset:496
	v_mac_f32_e32 v23, v25, v16
	v_mac_f32_e32 v24, v26, v16
	ds_write_b32 v0, v32
	ds_write_b32 v0, v33
	ds_write_b32 v0, v34
	ds_write_b32 v0, v35
	ds_write_b32 v0, v36
	ds_write_b32 v0, v37
	ds_write_b32 v0, v38
	ds_write_b32 v0, v39
	ds_write_b32 v0, v48
	ds_write_b32 v0, v49
	ds_write_b32 v0, v50
	ds_write_b32 v0, v51
	s_waitcnt vmcnt(0)
	v_mac_f32_e32 v23, v11, v17
	v_mac_f32_e32 v24, v12, v17
	v_lshrrev_b32_e32 v11, 6, v10
	v_mac_f32_e32 v23, v13, v18
	v_mac_f32_e32 v24, v14, v18
	v_cmp_lt_u32_e32 vcc, v11, v9
	ds_write_b32 v0, v23
	ds_write_b32 v0, v24
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_and_saveexec_b64 s[10:11], vcc
	s_cbranch_execz .LBB11_3
; %bb.1:
	s_mov_b32 s13, s6
	s_lshl_b64 s[4:5], s[12:13], 2
	buffer_load_dword v4, v[4:5], s[4:7], 0 addr64
	v_and_b32_e32 v2, 63, v10
	v_lshlrev_b32_e32 v5, 2, v2
	v_add_i32_e32 v0, vcc, v0, v5
	v_mad_u64_u32 v[2:3], s[4:5], v9, s12, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	v_add_i32_e32 v5, vcc, v6, v5
	v_addc_u32_e32 v6, vcc, 0, v7, vcc
	s_mov_b64 s[14:15], 0
	s_movk_i32 s16, 0x700
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
.LBB11_2:                               ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[12:13], s[18:19], v11, v8, s[12:13]
	s_mov_b64 s[0:1], s[8:9]
	v_mul_lo_u32 v7, v13, s16
	v_mad_u64_u32 v[12:13], s[18:19], v12, s16, v[0:1]
	v_add_i32_e32 v13, vcc, v7, v13
	buffer_load_dword v7, v[12:13], s[4:7], 0 addr64 offset:1536
	s_trap 2
	ds_read_b32 v10, v0
	v_add_i32_e32 v12, vcc, v2, v11
	v_addc_u32_e32 v13, vcc, 0, v3, vcc
	s_waitcnt vmcnt(1) lgkmcnt(0)
	v_sub_f32_e32 v14, v10, v4
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_f32_e32 v14, v14, v10
	v_add_i32_e32 v11, vcc, 4, v11
	v_lshl_b64 v[12:13], v[12:13], 8
	v_add_f32_e32 v14, v14, v10
	v_cmp_ge_u32_e32 vcc, v11, v9
	v_add_f32_e32 v14, v14, v10
	s_or_b64 s[14:15], vcc, s[14:15]
	v_add_i32_e32 v12, vcc, v5, v12
	v_add_f32_e32 v10, v14, v10
	v_addc_u32_e32 v13, vcc, v6, v13, vcc
	s_waitcnt vmcnt(0)
	v_lshrrev_b32_e32 v7, 16, v7
	v_cvt_f32_f16_e32 v7, v7
	v_mul_f32_e32 v7, v10, v7
	buffer_store_dword v7, v[12:13], s[4:7], 0 addr64
	s_andn2_b64 exec, exec, s[14:15]
	s_cbranch_execnz .LBB11_2
.LBB11_3:
	s_or_b64 exec, exec, s[10:11]
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end11:
	.size	__clang_ocl_kern_imp_tb_mv, .Lfunc_end11-__clang_ocl_kern_imp_tb_mv
                                        ; -- End function
	.set __clang_ocl_kern_imp_tb_mv.num_vgpr, 52
	.set __clang_ocl_kern_imp_tb_mv.num_agpr, 0
	.set __clang_ocl_kern_imp_tb_mv.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_tb_mv.private_seg_size, 0
	.set __clang_ocl_kern_imp_tb_mv.uses_vcc, 1
	.set __clang_ocl_kern_imp_tb_mv.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_tb_mv.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_tb_mv.has_recursion, 0
	.set __clang_ocl_kern_imp_tb_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 1568
; TotalNumSgprs: 34
; NumVgprs: 52
; ScratchSize: 0
; MemoryBound: 0
	.text
	.protected	ts_mv                   ; -- Begin function ts_mv
	.globl	ts_mv
	.p2align	8
	.type	ts_mv,@function
ts_mv:                                  ; @ts_mv
; %bb.0:
	s_load_dword s33, s[4:5], 0xa
	v_readfirstlane_b32 s7, v0
	v_and_b32_e32 v5, 63, v0
	s_lshr_b32 s34, s7, 6
	v_mov_b32_e32 v7, 0
	s_waitcnt lgkmcnt(0)
	s_cmp_ge_u32 s34, s33
	v_lshlrev_b32_e32 v6, 2, v5
	v_mov_b32_e32 v9, 0
	s_cbranch_scc1 .LBB12_3
; %bb.1:
	s_load_dwordx8 s[8:15], s[4:5], 0x0
	v_mov_b32_e32 v8, 0xe00
	v_mad_u64_u32 v[1:2], s[0:1], s6, v8, 0
	s_mov_b32 s35, 0
	v_mov_b32_e32 v7, 0
	v_mul_lo_u32 v4, v2, s33
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v2, s8
	v_mov_b32_e32 v3, s9
	v_mad_u64_u32 v[1:2], s[0:1], v1, s33, v[2:3]
	s_lshl_b32 s8, s34, 7
	s_mov_b32 s3, 0x100f000
	v_add_i32_e32 v2, vcc, v4, v2
	v_add_i32_e32 v1, vcc, v1, v6
	v_addc_u32_e32 v2, vcc, 0, v2, vcc
	s_mov_b32 s2, s35
	s_mov_b32 s0, s35
	s_mov_b32 s1, s35
	v_mov_b32_e32 v9, 0
.LBB12_2:                               ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[3:4], s[16:17], s34, v8, v[1:2]
	s_mov_b32 s9, s35
	s_lshl_b64 s[16:17], s[8:9], 2
	buffer_load_dword v11, v[3:4], s[0:3], 0 addr64
	buffer_load_dword v12, v[3:4], s[0:3], 0 addr64 offset:256
	buffer_load_dword v13, v[3:4], s[0:3], 0 addr64 offset:512
	buffer_load_dword v14, v[3:4], s[0:3], 0 addr64 offset:768
	s_add_u32 s64, s10, s16
	s_addc_u32 s65, s11, s17
	s_load_dwordx8 s[24:31], s[64:65], 0x0
	s_load_dwordx8 s[48:55], s[64:65], 0x10
	s_load_dwordx8 s[16:23], s[64:65], 0x20
	s_load_dwordx8 s[40:47], s[64:65], 0x30
	buffer_load_dword v15, v[3:4], s[0:3], 0 addr64 offset:1024
	buffer_load_dword v16, v[3:4], s[0:3], 0 addr64 offset:1280
	buffer_load_dword v17, v[3:4], s[0:3], 0 addr64 offset:1536
	buffer_load_dword v18, v[3:4], s[0:3], 0 addr64 offset:1792
	s_lshl_b64 s[66:67], s[34:35], 2
	s_add_u32 s36, s12, s66
	s_addc_u32 s37, s13, s67
	s_load_dword s9, s[36:37], 0x0
	s_load_dwordx8 s[56:63], s[64:65], 0x40
	s_waitcnt lgkmcnt(0)
	v_mov_b32_e32 v10, s9
	s_waitcnt vmcnt(7)
	v_and_b32_e32 v19, 0xff00ff, v11
	s_waitcnt vmcnt(6)
	v_and_b32_e32 v20, 0xff00ff, v12
	v_lshrrev_b32_e32 v11, 8, v11
	v_lshrrev_b32_e32 v12, 8, v12
	v_mul_u32_u24_e32 v19, 3, v19
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v12, 0xff00ff, v12
	v_lshrrev_b32_e32 v23, 8, v19
	v_mul_u32_u24_e32 v11, 3, v11
	v_and_b32_e32 v19, 0xff00ff, v19
	v_mul_u32_u24_e32 v12, 3, v12
	v_and_b32_e32 v23, 0x30003, v23
	v_lshrrev_b32_e32 v27, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_mul_u32_u24_e32 v19, 3, v19
	v_and_b32_e32 v28, 0xff00ff, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s24, v10
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v27
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v27, 3, v28
	v_lshrrev_b32_e32 v28, 8, v19
	v_and_b32_e32 v19, 0xff00ff, v19
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s25, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v23, 8, v11
	v_and_b32_e32 v28, 0x30003, v28
	v_mul_u32_u24_e32 v19, 3, v19
	v_and_b32_e32 v11, 0xff00ff, v11
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s48, v10
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	v_and_b32_e32 v28, 0xff00ff, v19
	v_mul_u32_u24_e32 v11, 3, v11
	v_lshrrev_b32_e32 v19, 8, v19
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s49, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v23, 3, v28
	v_and_b32_e32 v19, 0x30003, v19
	v_lshrrev_b32_e32 v28, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s16, v10
	;;#ASMEND
	v_and_b32_e32 v19, 0x30003, v28
	v_lshrrev_b32_e32 v28, 8, v23
	v_mul_u32_u24_e32 v11, 3, v11
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s17, v10
	;;#ASMEND
	v_and_b32_e32 v28, 0x30003, v28
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s40, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v28, 8, v11
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v28, 0x30003, v28
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s41, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v23, 8, v23
	v_mul_u32_u24_e32 v11, 3, v11
	s_waitcnt vmcnt(5)
	v_and_b32_e32 v21, 0xff00ff, v13
	v_lshrrev_b32_e32 v13, 8, v13
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0x30003, v23
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s56, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v11, 8, v11
	s_waitcnt vmcnt(4)
	v_lshrrev_b32_e32 v22, 8, v14
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v13, 0xff00ff, v13
	v_and_b32_e32 v24, 0xff00ff, v20
	v_lshrrev_b32_e32 v20, 8, v20
	v_and_b32_e32 v11, 0x30003, v11
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s57, v10
	;;#ASMEND
	v_and_b32_e32 v14, 0xff00ff, v14
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v25, 0xff00ff, v21
	v_mul_u32_u24_e32 v13, 3, v13
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v20, 0x30003, v20
	v_lshrrev_b32_e32 v12, 8, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v20, s26, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v14, 3, v14
	v_mul_u32_u24_e32 v22, 3, v22
	v_mul_u32_u24_e32 v25, 3, v25
	v_and_b32_e32 v29, 0xff00ff, v13
	v_and_b32_e32 v31, 0xff00ff, v24
	v_and_b32_e32 v12, 0x30003, v12
	v_lshrrev_b32_e32 v24, 8, v24
	;;#ASMSTART
	v_mad_i32_i24 v10, v12, s27, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v14
	v_lshrrev_b32_e32 v30, 8, v22
	v_and_b32_e32 v32, 0xff00ff, v25
	v_mul_u32_u24_e32 v29, 3, v29
	v_and_b32_e32 v33, 0xff00ff, v27
	v_mul_u32_u24_e32 v31, 3, v31
	v_and_b32_e32 v24, 0x30003, v24
	v_lshrrev_b32_e32 v27, 8, v27
	;;#ASMSTART
	v_mad_i32_i24 v10, v24, s50, v10
	;;#ASMEND
	v_and_b32_e32 v34, 0xff00ff, v29
	v_mul_u32_u24_e32 v32, 3, v32
	v_mul_u32_u24_e32 v33, 3, v33
	v_and_b32_e32 v35, 0xff00ff, v31
	v_and_b32_e32 v23, 0x30003, v26
	v_and_b32_e32 v26, 0x30003, v30
	v_and_b32_e32 v27, 0x30003, v27
	v_lshrrev_b32_e32 v30, 8, v31
	;;#ASMSTART
	v_mad_i32_i24 v10, v27, s51, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v34, 3, v34
	v_and_b32_e32 v36, 0xff00ff, v32
	v_mul_u32_u24_e32 v35, 3, v35
	v_and_b32_e32 v37, 0xff00ff, v33
	v_lshrrev_b32_e32 v31, 8, v32
	v_lshrrev_b32_e32 v32, 8, v33
	v_and_b32_e32 v30, 0x30003, v30
	;;#ASMSTART
	v_mad_i32_i24 v10, v30, s18, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v36, 3, v36
	v_and_b32_e32 v38, 0xff00ff, v34
	v_mul_u32_u24_e32 v37, 3, v37
	v_lshrrev_b32_e32 v19, 8, v35
	v_lshrrev_b32_e32 v33, 8, v34
	v_and_b32_e32 v32, 0x30003, v32
	v_and_b32_e32 v34, 0xff00ff, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v32, s19, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v28, 8, v36
	v_lshrrev_b32_e32 v39, 8, v37
	v_mul_u32_u24_e32 v38, 3, v38
	v_and_b32_e32 v35, 0xff00ff, v36
	v_and_b32_e32 v19, 0x30003, v19
	v_and_b32_e32 v36, 0xff00ff, v37
	v_mul_u32_u24_e32 v34, 3, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s42, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v40, 8, v38
	v_and_b32_e32 v37, 0xff00ff, v38
	v_and_b32_e32 v38, 0x30003, v39
	v_mul_u32_u24_e32 v36, 3, v36
	v_lshrrev_b32_e32 v34, 8, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v38, s43, v10
	;;#ASMEND
	v_and_b32_e32 v34, 0x30003, v34
	v_lshrrev_b32_e32 v36, 8, v36
	;;#ASMSTART
	v_mad_i32_i24 v10, v34, s58, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v36, 0x30003, v36
	;;#ASMSTART
	v_mad_i32_i24 v10, v36, s59, v10
	;;#ASMEND
	v_and_b32_e32 v21, 0x30003, v21
	v_lshrrev_b32_e32 v13, 8, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v21, s28, v10
	;;#ASMEND
	v_and_b32_e32 v13, 0x30003, v13
	v_lshrrev_b32_e32 v25, 8, v25
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s29, v10
	;;#ASMEND
	v_and_b32_e32 v25, 0x30003, v25
	v_lshrrev_b32_e32 v29, 8, v29
	;;#ASMSTART
	v_mad_i32_i24 v10, v25, s52, v10
	;;#ASMEND
	v_and_b32_e32 v29, 0x30003, v29
	;;#ASMSTART
	v_mad_i32_i24 v10, v29, s53, v10
	;;#ASMEND
	v_and_b32_e32 v31, 0x30003, v31
	;;#ASMSTART
	v_mad_i32_i24 v10, v31, s20, v10
	;;#ASMEND
	v_and_b32_e32 v33, 0x30003, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v33, s21, v10
	;;#ASMEND
	v_and_b32_e32 v28, 0x30003, v28
	v_mul_u32_u24_e32 v35, 3, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s44, v10
	;;#ASMEND
	v_and_b32_e32 v39, 0x30003, v40
	v_mul_u32_u24_e32 v37, 3, v37
	v_lshrrev_b32_e32 v35, 8, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v39, s45, v10
	;;#ASMEND
	v_and_b32_e32 v35, 0x30003, v35
	v_lshrrev_b32_e32 v37, 8, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v35, s60, v10
	;;#ASMEND
	v_and_b32_e32 v37, 0x30003, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v37, s61, v10
	;;#ASMEND
	v_and_b32_e32 v11, 0xff00ff, v14
	v_and_b32_e32 v12, 0xff00ff, v22
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s30, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v12, 3, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v26, s31, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v13, 8, v11
	v_lshrrev_b32_e32 v14, 8, v12
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v13, 0x30003, v13
	v_and_b32_e32 v14, 0x30003, v14
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s54, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v12, 3, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v14, s55, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v13, 8, v11
	v_lshrrev_b32_e32 v14, 8, v12
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v13, 0x30003, v13
	v_and_b32_e32 v14, 0x30003, v14
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s22, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v12, 3, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v14, s23, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v13, 8, v11
	v_lshrrev_b32_e32 v14, 8, v12
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v13, 0x30003, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s46, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_and_b32_e32 v14, 0x30003, v14
	;;#ASMSTART
	v_mad_i32_i24 v10, v14, s47, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v11, 8, v11
	v_lshrrev_b32_e32 v12, 8, v12
	v_and_b32_e32 v11, 0x30003, v11
	v_and_b32_e32 v12, 0x30003, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s62, v10
	;;#ASMEND
	;;#ASMSTART
	v_mad_i32_i24 v10, v12, s63, v10
	;;#ASMEND
	s_waitcnt vmcnt(3)
	v_lshrrev_b32_e32 v11, 8, v15
	v_and_b32_e32 v12, 0xff00ff, v15
	v_and_b32_e32 v11, 0xff00ff, v11
	v_mul_u32_u24_e32 v12, 3, v12
	v_mul_u32_u24_e32 v11, 3, v11
	v_lshrrev_b32_e32 v19, 8, v12
	v_and_b32_e32 v12, 0xff00ff, v12
	s_load_dwordx8 s[52:59], s[64:65], 0x8
	v_lshrrev_b32_e32 v23, 8, v11
	v_and_b32_e32 v19, 0x30003, v19
	v_mul_u32_u24_e32 v12, 3, v12
	v_and_b32_e32 v11, 0xff00ff, v11
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s52, v10
	;;#ASMEND
	v_and_b32_e32 v27, 0xff00ff, v12
	v_and_b32_e32 v23, 0x30003, v23
	v_mul_u32_u24_e32 v11, 3, v11
	v_lshrrev_b32_e32 v12, 8, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s53, v10
	;;#ASMEND
	s_load_dwordx8 s[36:43], s[64:65], 0x18
	v_mul_u32_u24_e32 v27, 3, v27
	v_and_b32_e32 v30, 0xff00ff, v11
	v_and_b32_e32 v12, 0x30003, v12
	v_lshrrev_b32_e32 v11, 8, v11
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v12, s36, v10
	;;#ASMEND
	v_and_b32_e32 v33, 0xff00ff, v27
	v_and_b32_e32 v11, 0x30003, v11
	v_mul_u32_u24_e32 v30, 3, v30
	v_lshrrev_b32_e32 v27, 8, v27
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s37, v10
	;;#ASMEND
	s_load_dwordx8 s[16:23], s[64:65], 0x28
	v_and_b32_e32 v27, 0x30003, v27
	v_and_b32_e32 v36, 0xff00ff, v30
	v_mul_u32_u24_e32 v33, 3, v33
	v_lshrrev_b32_e32 v30, 8, v30
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v27, s16, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v36, 3, v36
	v_and_b32_e32 v30, 0x30003, v30
	v_lshrrev_b32_e32 v19, 8, v33
	v_and_b32_e32 v33, 0xff00ff, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v30, s17, v10
	;;#ASMEND
	s_load_dwordx8 s[24:31], s[64:65], 0x38
	v_and_b32_e32 v19, 0x30003, v19
	v_lshrrev_b32_e32 v11, 8, v36
	v_and_b32_e32 v36, 0xff00ff, v36
	v_mul_u32_u24_e32 v33, 3, v33
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s24, v10
	;;#ASMEND
	s_waitcnt vmcnt(2)
	v_lshrrev_b32_e32 v13, 8, v16
	v_and_b32_e32 v14, 0xff00ff, v16
	v_and_b32_e32 v11, 0x30003, v11
	v_mul_u32_u24_e32 v36, 3, v36
	v_lshrrev_b32_e32 v33, 8, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s25, v10
	;;#ASMEND
	v_and_b32_e32 v13, 0xff00ff, v13
	v_mul_u32_u24_e32 v14, 3, v14
	v_and_b32_e32 v33, 0x30003, v33
	v_lshrrev_b32_e32 v36, 8, v36
	s_load_dwordx8 s[44:51], s[64:65], 0x48
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v33, s44, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v13, 3, v13
	v_and_b32_e32 v20, 0xff00ff, v14
	v_lshrrev_b32_e32 v14, 8, v14
	v_and_b32_e32 v36, 0x30003, v36
	;;#ASMSTART
	v_mad_i32_i24 v10, v36, s45, v10
	;;#ASMEND
	v_and_b32_e32 v24, 0xff00ff, v13
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v14, 0x30003, v14
	v_lshrrev_b32_e32 v13, 8, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v14, s54, v10
	;;#ASMEND
	v_and_b32_e32 v28, 0xff00ff, v20
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v13, 0x30003, v13
	v_lshrrev_b32_e32 v20, 8, v20
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s55, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v28, 3, v28
	v_and_b32_e32 v31, 0xff00ff, v24
	v_and_b32_e32 v20, 0x30003, v20
	v_lshrrev_b32_e32 v24, 8, v24
	;;#ASMSTART
	v_mad_i32_i24 v10, v20, s38, v10
	;;#ASMEND
	v_and_b32_e32 v34, 0xff00ff, v28
	v_mul_u32_u24_e32 v31, 3, v31
	v_and_b32_e32 v24, 0x30003, v24
	v_lshrrev_b32_e32 v28, 8, v28
	;;#ASMSTART
	v_mad_i32_i24 v10, v24, s39, v10
	;;#ASMEND
	v_and_b32_e32 v37, 0xff00ff, v31
	v_mul_u32_u24_e32 v34, 3, v34
	v_and_b32_e32 v28, 0x30003, v28
	v_lshrrev_b32_e32 v31, 8, v31
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s18, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v37, 3, v37
	v_and_b32_e32 v31, 0x30003, v31
	v_lshrrev_b32_e32 v23, 8, v34
	v_and_b32_e32 v34, 0xff00ff, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v31, s19, v10
	;;#ASMEND
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v16, 0xff00ff, v17
	v_and_b32_e32 v23, 0x30003, v23
	v_lshrrev_b32_e32 v27, 8, v37
	v_and_b32_e32 v37, 0xff00ff, v37
	v_mul_u32_u24_e32 v34, 3, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s26, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v15, 8, v17
	v_mul_u32_u24_e32 v16, 3, v16
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v37, 3, v37
	v_lshrrev_b32_e32 v34, 8, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v27, s27, v10
	;;#ASMEND
	v_and_b32_e32 v15, 0xff00ff, v15
	v_and_b32_e32 v21, 0xff00ff, v16
	v_and_b32_e32 v34, 0x30003, v34
	v_lshrrev_b32_e32 v37, 8, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v34, s46, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v15, 3, v15
	v_lshrrev_b32_e32 v16, 8, v16
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v37, 0x30003, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v37, s47, v10
	;;#ASMEND
	v_and_b32_e32 v25, 0xff00ff, v15
	v_and_b32_e32 v16, 0x30003, v16
	v_lshrrev_b32_e32 v15, 8, v15
	v_and_b32_e32 v29, 0xff00ff, v21
	;;#ASMSTART
	v_mad_i32_i24 v10, v16, s56, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v25, 3, v25
	v_and_b32_e32 v15, 0x30003, v15
	v_lshrrev_b32_e32 v21, 8, v21
	v_mul_u32_u24_e32 v29, 3, v29
	;;#ASMSTART
	v_mad_i32_i24 v10, v15, s57, v10
	;;#ASMEND
	v_and_b32_e32 v32, 0xff00ff, v25
	v_and_b32_e32 v21, 0x30003, v21
	v_lshrrev_b32_e32 v25, 8, v25
	v_and_b32_e32 v35, 0xff00ff, v29
	;;#ASMSTART
	v_mad_i32_i24 v10, v21, s40, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v32, 3, v32
	v_and_b32_e32 v25, 0x30003, v25
	v_lshrrev_b32_e32 v29, 8, v29
	v_mul_u32_u24_e32 v35, 3, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v25, s41, v10
	;;#ASMEND
	v_and_b32_e32 v29, 0x30003, v29
	v_and_b32_e32 v38, 0xff00ff, v32
	v_lshrrev_b32_e32 v32, 8, v32
	v_lshrrev_b32_e32 v12, 8, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v29, s20, v10
	;;#ASMEND
	v_and_b32_e32 v32, 0x30003, v32
	v_and_b32_e32 v12, 0x30003, v12
	;;#ASMSTART
	v_mad_i32_i24 v10, v32, s21, v10
	;;#ASMEND
	;;#ASMSTART
	v_mad_i32_i24 v10, v12, s28, v10
	;;#ASMEND
	buffer_load_dword v11, v[3:4], s[0:3], 0 addr64 offset:2048
	buffer_load_dword v12, v[3:4], s[0:3], 0 addr64 offset:2304
	buffer_load_dword v13, v[3:4], s[0:3], 0 addr64 offset:2560
	buffer_load_dword v14, v[3:4], s[0:3], 0 addr64 offset:2816
	v_mul_u32_u24_e32 v38, 3, v38
	v_and_b32_e32 v35, 0xff00ff, v35
	v_lshrrev_b32_e32 v30, 8, v38
	v_and_b32_e32 v38, 0xff00ff, v38
	v_mul_u32_u24_e32 v35, 3, v35
	s_waitcnt vmcnt(4)
	v_lshrrev_b32_e32 v17, 8, v18
	v_and_b32_e32 v18, 0xff00ff, v18
	v_and_b32_e32 v30, 0x30003, v30
	v_mul_u32_u24_e32 v38, 3, v38
	v_lshrrev_b32_e32 v35, 8, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v30, s29, v10
	;;#ASMEND
	v_and_b32_e32 v17, 0xff00ff, v17
	v_mul_u32_u24_e32 v18, 3, v18
	v_and_b32_e32 v35, 0x30003, v35
	v_lshrrev_b32_e32 v38, 8, v38
	;;#ASMSTART
	v_mad_i32_i24 v10, v35, s48, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v17, 3, v17
	v_lshrrev_b32_e32 v22, 8, v18
	v_and_b32_e32 v38, 0x30003, v38
	;;#ASMSTART
	v_mad_i32_i24 v10, v38, s49, v10
	;;#ASMEND
	v_and_b32_e32 v15, 0xff00ff, v18
	v_lshrrev_b32_e32 v26, 8, v17
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v10, v22, s58, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0xff00ff, v17
	v_mul_u32_u24_e32 v15, 3, v15
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v10, v26, s59, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v16, 3, v16
	v_lshrrev_b32_e32 v17, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_and_b32_e32 v17, 0x30003, v17
	v_lshrrev_b32_e32 v18, 8, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v17, s42, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0xff00ff, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_and_b32_e32 v18, 0x30003, v18
	;;#ASMSTART
	v_mad_i32_i24 v10, v18, s43, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v16, 3, v16
	v_lshrrev_b32_e32 v17, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_and_b32_e32 v17, 0x30003, v17
	v_lshrrev_b32_e32 v18, 8, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v17, s22, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0xff00ff, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_and_b32_e32 v18, 0x30003, v18
	;;#ASMSTART
	v_mad_i32_i24 v10, v18, s23, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v16, 3, v16
	v_lshrrev_b32_e32 v17, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_and_b32_e32 v17, 0x30003, v17
	v_lshrrev_b32_e32 v18, 8, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v17, s30, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0xff00ff, v16
	v_mul_u32_u24_e32 v15, 3, v15
	v_and_b32_e32 v18, 0x30003, v18
	;;#ASMSTART
	v_mad_i32_i24 v10, v18, s31, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v16, 3, v16
	v_lshrrev_b32_e32 v15, 8, v15
	v_and_b32_e32 v15, 0x30003, v15
	v_lshrrev_b32_e32 v16, 8, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v15, s50, v10
	;;#ASMEND
	s_load_dwordx8 s[36:43], s[64:65], 0x50
	s_load_dwordx8 s[16:23], s[64:65], 0x58
	s_load_dwordx8 s[24:31], s[64:65], 0x60
	v_and_b32_e32 v16, 0x30003, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v16, s51, v10
	;;#ASMEND
	s_load_dwordx8 s[44:51], s[64:65], 0x68
	buffer_load_dword v15, v[3:4], s[0:3], 0 addr64 offset:3072
	buffer_load_dword v3, v[3:4], s[0:3], 0 addr64 offset:3328
	s_load_dwordx8 s[52:59], s[64:65], 0x70
	s_waitcnt vmcnt(5)
	v_lshrrev_b32_e32 v4, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_and_b32_e32 v4, 0xff00ff, v4
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v4, 3, v4
	v_lshrrev_b32_e32 v19, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_lshrrev_b32_e32 v23, 8, v4
	v_and_b32_e32 v19, 0x30003, v19
	v_mul_u32_u24_e32 v11, 3, v11
	v_and_b32_e32 v4, 0xff00ff, v4
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s36, v10
	;;#ASMEND
	v_and_b32_e32 v27, 0xff00ff, v11
	v_and_b32_e32 v23, 0x30003, v23
	v_mul_u32_u24_e32 v4, 3, v4
	v_lshrrev_b32_e32 v11, 8, v11
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s37, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v27, 3, v27
	v_and_b32_e32 v30, 0xff00ff, v4
	v_and_b32_e32 v11, 0x30003, v11
	v_lshrrev_b32_e32 v4, 8, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s16, v10
	;;#ASMEND
	v_and_b32_e32 v33, 0xff00ff, v27
	v_and_b32_e32 v4, 0x30003, v4
	v_mul_u32_u24_e32 v30, 3, v30
	v_lshrrev_b32_e32 v27, 8, v27
	;;#ASMSTART
	v_mad_i32_i24 v10, v4, s17, v10
	;;#ASMEND
	v_and_b32_e32 v27, 0x30003, v27
	v_and_b32_e32 v36, 0xff00ff, v30
	v_mul_u32_u24_e32 v33, 3, v33
	v_lshrrev_b32_e32 v30, 8, v30
	;;#ASMSTART
	v_mad_i32_i24 v10, v27, s24, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v36, 3, v36
	v_and_b32_e32 v30, 0x30003, v30
	v_lshrrev_b32_e32 v19, 8, v33
	v_and_b32_e32 v33, 0xff00ff, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v30, s25, v10
	;;#ASMEND
	v_and_b32_e32 v19, 0x30003, v19
	v_lshrrev_b32_e32 v4, 8, v36
	v_and_b32_e32 v36, 0xff00ff, v36
	v_mul_u32_u24_e32 v33, 3, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s44, v10
	;;#ASMEND
	s_waitcnt vmcnt(4)
	v_lshrrev_b32_e32 v16, 8, v12
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v4, 0x30003, v4
	v_mul_u32_u24_e32 v36, 3, v36
	v_lshrrev_b32_e32 v33, 8, v33
	;;#ASMSTART
	v_mad_i32_i24 v10, v4, s45, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0xff00ff, v16
	v_mul_u32_u24_e32 v12, 3, v12
	v_and_b32_e32 v33, 0x30003, v33
	v_lshrrev_b32_e32 v36, 8, v36
	;;#ASMSTART
	v_mad_i32_i24 v10, v33, s52, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v16, 3, v16
	v_and_b32_e32 v20, 0xff00ff, v12
	v_lshrrev_b32_e32 v12, 8, v12
	v_and_b32_e32 v36, 0x30003, v36
	;;#ASMSTART
	v_mad_i32_i24 v10, v36, s53, v10
	;;#ASMEND
	v_and_b32_e32 v24, 0xff00ff, v16
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v12, 0x30003, v12
	v_lshrrev_b32_e32 v16, 8, v16
	;;#ASMSTART
	v_mad_i32_i24 v10, v12, s38, v10
	;;#ASMEND
	v_and_b32_e32 v28, 0xff00ff, v20
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v16, 0x30003, v16
	v_lshrrev_b32_e32 v20, 8, v20
	;;#ASMSTART
	v_mad_i32_i24 v10, v16, s39, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v28, 3, v28
	v_and_b32_e32 v31, 0xff00ff, v24
	v_and_b32_e32 v20, 0x30003, v20
	v_lshrrev_b32_e32 v24, 8, v24
	;;#ASMSTART
	v_mad_i32_i24 v10, v20, s18, v10
	;;#ASMEND
	v_and_b32_e32 v34, 0xff00ff, v28
	v_mul_u32_u24_e32 v31, 3, v31
	v_and_b32_e32 v24, 0x30003, v24
	v_lshrrev_b32_e32 v28, 8, v28
	;;#ASMSTART
	v_mad_i32_i24 v10, v24, s19, v10
	;;#ASMEND
	v_and_b32_e32 v37, 0xff00ff, v31
	v_mul_u32_u24_e32 v34, 3, v34
	v_and_b32_e32 v28, 0x30003, v28
	v_lshrrev_b32_e32 v31, 8, v31
	;;#ASMSTART
	v_mad_i32_i24 v10, v28, s26, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v37, 3, v37
	v_and_b32_e32 v31, 0x30003, v31
	v_lshrrev_b32_e32 v23, 8, v34
	v_and_b32_e32 v34, 0xff00ff, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v31, s27, v10
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	v_lshrrev_b32_e32 v27, 8, v37
	v_and_b32_e32 v37, 0xff00ff, v37
	v_mul_u32_u24_e32 v34, 3, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s46, v10
	;;#ASMEND
	s_waitcnt vmcnt(3)
	v_lshrrev_b32_e32 v17, 8, v13
	v_and_b32_e32 v13, 0xff00ff, v13
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v37, 3, v37
	v_lshrrev_b32_e32 v34, 8, v34
	;;#ASMSTART
	v_mad_i32_i24 v10, v27, s47, v10
	;;#ASMEND
	v_and_b32_e32 v17, 0xff00ff, v17
	v_mul_u32_u24_e32 v13, 3, v13
	v_and_b32_e32 v34, 0x30003, v34
	v_lshrrev_b32_e32 v37, 8, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v34, s54, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v17, 3, v17
	v_and_b32_e32 v21, 0xff00ff, v13
	v_lshrrev_b32_e32 v13, 8, v13
	v_and_b32_e32 v37, 0x30003, v37
	;;#ASMSTART
	v_mad_i32_i24 v10, v37, s55, v10
	;;#ASMEND
	v_and_b32_e32 v25, 0xff00ff, v17
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v13, 0x30003, v13
	v_lshrrev_b32_e32 v17, 8, v17
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s40, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v25, 3, v25
	v_and_b32_e32 v29, 0xff00ff, v21
	v_and_b32_e32 v17, 0x30003, v17
	v_lshrrev_b32_e32 v21, 8, v21
	;;#ASMSTART
	v_mad_i32_i24 v10, v17, s41, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v29, 3, v29
	v_and_b32_e32 v32, 0xff00ff, v25
	v_and_b32_e32 v21, 0x30003, v21
	v_lshrrev_b32_e32 v25, 8, v25
	;;#ASMSTART
	v_mad_i32_i24 v10, v21, s20, v10
	;;#ASMEND
	v_and_b32_e32 v35, 0xff00ff, v29
	v_mul_u32_u24_e32 v32, 3, v32
	v_and_b32_e32 v25, 0x30003, v25
	v_lshrrev_b32_e32 v29, 8, v29
	;;#ASMSTART
	v_mad_i32_i24 v10, v25, s21, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v35, 3, v35
	v_and_b32_e32 v29, 0x30003, v29
	v_and_b32_e32 v38, 0xff00ff, v32
	v_lshrrev_b32_e32 v32, 8, v32
	;;#ASMSTART
	v_mad_i32_i24 v10, v29, s28, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v38, 3, v38
	v_and_b32_e32 v32, 0x30003, v32
	v_lshrrev_b32_e32 v11, 8, v35
	v_and_b32_e32 v35, 0xff00ff, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v32, s29, v10
	;;#ASMEND
	v_and_b32_e32 v11, 0x30003, v11
	v_lshrrev_b32_e32 v30, 8, v38
	v_and_b32_e32 v38, 0xff00ff, v38
	v_mul_u32_u24_e32 v35, 3, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s48, v10
	;;#ASMEND
	s_waitcnt vmcnt(2)
	v_lshrrev_b32_e32 v18, 8, v14
	v_and_b32_e32 v14, 0xff00ff, v14
	v_and_b32_e32 v30, 0x30003, v30
	v_mul_u32_u24_e32 v38, 3, v38
	v_lshrrev_b32_e32 v35, 8, v35
	;;#ASMSTART
	v_mad_i32_i24 v10, v30, s49, v10
	;;#ASMEND
	v_and_b32_e32 v18, 0xff00ff, v18
	v_mul_u32_u24_e32 v14, 3, v14
	v_and_b32_e32 v35, 0x30003, v35
	v_lshrrev_b32_e32 v38, 8, v38
	;;#ASMSTART
	v_mad_i32_i24 v10, v35, s56, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v18, 3, v18
	v_lshrrev_b32_e32 v22, 8, v14
	v_and_b32_e32 v38, 0x30003, v38
	;;#ASMSTART
	v_mad_i32_i24 v10, v38, s57, v10
	;;#ASMEND
	v_and_b32_e32 v13, 0xff00ff, v14
	v_lshrrev_b32_e32 v26, 8, v18
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v10, v22, s42, v10
	;;#ASMEND
	s_waitcnt vmcnt(1)
	v_lshrrev_b32_e32 v4, 8, v15
	v_and_b32_e32 v11, 0xff00ff, v15
	v_and_b32_e32 v15, 0xff00ff, v18
	v_mul_u32_u24_e32 v13, 3, v13
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v10, v26, s43, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v15, 3, v15
	v_lshrrev_b32_e32 v17, 8, v13
	v_and_b32_e32 v13, 0xff00ff, v13
	v_and_b32_e32 v17, 0x30003, v17
	v_lshrrev_b32_e32 v19, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v13, 3, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v17, s22, v10
	;;#ASMEND
	v_and_b32_e32 v19, 0x30003, v19
	v_mul_u32_u24_e32 v15, 3, v15
	v_lshrrev_b32_e32 v21, 8, v13
	v_and_b32_e32 v13, 0xff00ff, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v19, s23, v10
	;;#ASMEND
	v_and_b32_e32 v21, 0x30003, v21
	v_lshrrev_b32_e32 v23, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v13, 3, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v21, s30, v10
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	v_mul_u32_u24_e32 v15, 3, v15
	v_lshrrev_b32_e32 v25, 8, v13
	v_and_b32_e32 v13, 0xff00ff, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v23, s31, v10
	;;#ASMEND
	v_and_b32_e32 v25, 0x30003, v25
	v_lshrrev_b32_e32 v26, 8, v15
	v_and_b32_e32 v15, 0xff00ff, v15
	v_mul_u32_u24_e32 v13, 3, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v25, s50, v10
	;;#ASMEND
	v_and_b32_e32 v4, 0xff00ff, v4
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v15, 3, v15
	v_lshrrev_b32_e32 v13, 8, v13
	;;#ASMSTART
	v_mad_i32_i24 v10, v26, s51, v10
	;;#ASMEND
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v4, 3, v4
	v_and_b32_e32 v13, 0x30003, v13
	v_lshrrev_b32_e32 v15, 8, v15
	;;#ASMSTART
	v_mad_i32_i24 v10, v13, s58, v10
	;;#ASMEND
	v_lshrrev_b32_e32 v14, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_lshrrev_b32_e32 v16, 8, v4
	v_and_b32_e32 v4, 0xff00ff, v4
	v_and_b32_e32 v15, 0x30003, v15
	;;#ASMSTART
	v_mad_i32_i24 v10, v15, s59, v10
	;;#ASMEND
	s_load_dwordx8 s[36:43], s[64:65], 0x78
	v_and_b32_e32 v14, 0x30003, v14
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v4, 3, v4
	s_waitcnt lgkmcnt(0)
	;;#ASMSTART
	v_mad_i32_i24 v10, v14, s36, v10
	;;#ASMEND
	v_and_b32_e32 v16, 0x30003, v16
	v_lshrrev_b32_e32 v18, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_lshrrev_b32_e32 v20, 8, v4
	v_and_b32_e32 v4, 0xff00ff, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v16, s37, v10
	;;#ASMEND
	v_and_b32_e32 v18, 0x30003, v18
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v4, 3, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v18, s38, v10
	;;#ASMEND
	v_and_b32_e32 v20, 0x30003, v20
	v_lshrrev_b32_e32 v22, 8, v11
	v_and_b32_e32 v11, 0xff00ff, v11
	v_lshrrev_b32_e32 v24, 8, v4
	v_and_b32_e32 v4, 0xff00ff, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v20, s39, v10
	;;#ASMEND
	v_and_b32_e32 v22, 0x30003, v22
	v_mul_u32_u24_e32 v11, 3, v11
	v_mul_u32_u24_e32 v4, 3, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v22, s40, v10
	;;#ASMEND
	s_add_u32 s16, s14, s66
	v_and_b32_e32 v24, 0x30003, v24
	v_lshrrev_b32_e32 v11, 8, v11
	v_lshrrev_b32_e32 v4, 8, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v24, s41, v10
	;;#ASMEND
	s_addc_u32 s17, s15, s67
	v_and_b32_e32 v11, 0x30003, v11
	v_and_b32_e32 v4, 0x30003, v4
	;;#ASMSTART
	v_mad_i32_i24 v10, v11, s42, v10
	;;#ASMEND
	s_load_dword s9, s[16:17], 0x0
	;;#ASMSTART
	v_mad_i32_i24 v10, v4, s43, v10
	;;#ASMEND
	v_bfe_i32 v4, v10, 0, 16
	v_cvt_f32_i32_e32 v11, v4
	v_sub_i32_e32 v4, vcc, v10, v4
	s_waitcnt vmcnt(0)
	v_lshrrev_b32_e32 v12, 16, v3
	v_cvt_f32_f16_e32 v3, v3
	v_cvt_f32_i32_e32 v4, v4
	v_cvt_f32_f16_e32 v10, v12
	s_waitcnt lgkmcnt(0)
	v_mul_f32_e32 v11, s9, v11
	s_add_i32 s34, s34, 4
	s_addk_i32 s8, 0x200
	v_mac_f32_e32 v7, v11, v3
	v_mul_f32_e32 v3, s9, v4
	s_cmp_ge_u32 s34, s33
	v_mac_f32_e32 v9, v3, v10
	s_cbranch_scc0 .LBB12_2
.LBB12_3:
	s_load_dwordx2 s[0:1], s[4:5], 0x8
	v_lshlrev_b32_e32 v0, 2, v0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s7, 64
	ds_write2st64_b32 v0, v7, v9 offset1:4
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB12_5
; %bb.4:
	ds_read2st64_b32 v[0:1], v6 offset1:1
	ds_read2st64_b32 v[2:3], v6 offset0:2 offset1:3
	s_lshl_b32 s2, s6, 7
	ds_read2st64_b32 v[7:8], v6 offset0:4 offset1:5
	ds_read2st64_b32 v[9:10], v6 offset0:6 offset1:7
	s_mov_b32 s3, 0x100f000
	s_waitcnt lgkmcnt(3)
	v_add_f32_e32 v0, v1, v0
	s_waitcnt lgkmcnt(2)
	v_add_f32_e32 v0, v0, v2
	v_add_f32_e32 v2, v0, v3
	v_or_b32_e32 v0, s2, v5
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[0:1], v[0:1], 2
	s_mov_b32 s2, 0
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64
	s_waitcnt lgkmcnt(1)
	v_add_f32_e32 v2, v8, v7
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v2, v2, v9
	v_add_f32_e32 v2, v2, v10
	v_mul_f32_e32 v2, 0x37800000, v2
	buffer_store_dword v2, v[0:1], s[0:3], 0 addr64 offset:256
.LBB12_5:
	s_endpgm
	.section	.rodata,"a",@progbits
	.p2align	6, 0x0
	.amdhsa_kernel ts_mv
		.amdhsa_group_segment_fixed_size 2048
		.amdhsa_private_segment_fixed_size 0
		.amdhsa_kernarg_size 44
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
		.amdhsa_next_free_vgpr 41
		.amdhsa_next_free_sgpr 68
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
.Lfunc_end12:
	.size	ts_mv, .Lfunc_end12-ts_mv
                                        ; -- End function
	.set ts_mv.num_vgpr, 41
	.set ts_mv.num_agpr, 0
	.set ts_mv.numbered_sgpr, 68
	.set ts_mv.private_seg_size, 0
	.set ts_mv.uses_vcc, 1
	.set ts_mv.uses_flat_scratch, 0
	.set ts_mv.has_dyn_sized_stack, 0
	.set ts_mv.has_recursion, 0
	.set ts_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Kernel info:
; codeLenInByte = 4840
; TotalNumSgprs: 70
; NumVgprs: 41
; ScratchSize: 0
; MemoryBound: 0
; FloatMode: 192
; IeeeMode: 1
; LDSByteSize: 2048 bytes/workgroup (compile time only)
; SGPRBlocks: 8
; VGPRBlocks: 10
; NumSGPRsForWavesPerEU: 70
; NumVGPRsForWavesPerEU: 41
; Occupancy: 5
; WaveLimiterHint : 1
; COMPUTE_PGM_RSRC2:SCRATCH_EN: 0
; COMPUTE_PGM_RSRC2:USER_SGPR: 6
; COMPUTE_PGM_RSRC2:TRAP_HANDLER: 0
; COMPUTE_PGM_RSRC2:TGID_X_EN: 1
; COMPUTE_PGM_RSRC2:TGID_Y_EN: 0
; COMPUTE_PGM_RSRC2:TGID_Z_EN: 0
; COMPUTE_PGM_RSRC2:TIDIG_COMP_CNT: 0
	.text
	.protected	__clang_ocl_kern_imp_ts_mv ; -- Begin function __clang_ocl_kern_imp_ts_mv
	.globl	__clang_ocl_kern_imp_ts_mv
	.p2align	2
	.type	__clang_ocl_kern_imp_ts_mv,@function
__clang_ocl_kern_imp_ts_mv:             ; @__clang_ocl_kern_imp_ts_mv
; %bb.0:
	s_waitcnt vmcnt(0) expcnt(0) lgkmcnt(0)
	v_and_b32_e32 v11, 0x3ff, v31
	v_readfirstlane_b32 s13, v11
	s_lshr_b32 s20, s13, 6
	v_and_b32_e32 v13, 63, v11
	v_cmp_lt_u32_e32 vcc, s20, v10
	v_mov_b32_e32 v14, 0
	v_mov_b32_e32 v16, 0
	s_and_saveexec_b64 s[14:15], vcc
	s_cbranch_execz .LBB13_4
; %bb.1:
	v_mov_b32_e32 v15, 0xe00
	v_mad_u64_u32 v[11:12], s[4:5], s12, v15, 0
	s_mov_b32 s21, 0
	s_mov_b32 s7, 0x100f000
	v_mul_lo_u32 v12, v12, v10
	v_mad_u64_u32 v[0:1], s[4:5], v11, v10, v[0:1]
	v_lshlrev_b32_e32 v11, 2, v13
	s_mov_b32 s6, s21
	v_add_i32_e32 v1, vcc, v12, v1
	v_add_i32_e32 v0, vcc, v0, v11
	v_mov_b32_e32 v14, 0
	v_addc_u32_e32 v1, vcc, 0, v1, vcc
	s_lshl_b32 s24, s20, 7
	s_mov_b64 s[22:23], 0
	s_mov_b32 s8, s21
	s_mov_b32 s9, s21
	s_mov_b64 s[10:11], s[6:7]
	v_mov_b32_e32 v16, 0
.LBB13_2:                               ; =>This Inner Loop Header: Depth=1
	v_mad_u64_u32 v[11:12], s[4:5], s20, v15, v[0:1]
	s_mov_b32 s25, s21
	s_lshl_b64 s[16:17], s[20:21], 2
	s_mov_b64 s[18:19], s[6:7]
	s_lshl_b64 s[4:5], s[24:25], 2
	buffer_load_dword v17, v[4:5], s[16:19], 0 addr64
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:4
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:64
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:68
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:128
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:132
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:192
	buffer_load_dword v25, v[11:12], s[8:11], 0 addr64
	s_add_i32 s20, s20, 4
	s_addk_i32 s24, 0x200
	v_cmp_ge_u32_e32 vcc, s20, v10
	s_or_b64 s[22:23], vcc, s[22:23]
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v26, 0xff00ff, v25
	v_mul_u32_u24_e32 v26, 3, v26
	v_lshrrev_b32_e32 v25, 8, v25
	v_lshrrev_b32_e32 v27, 8, v26
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v25, 3, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v25
	v_and_b32_e32 v26, 0xff00ff, v26
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v26, 3, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v26
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v25, 3, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v25
	v_and_b32_e32 v26, 0xff00ff, v26
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v26, 3, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v26
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v25, 3, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v25
	v_and_b32_e32 v26, 0xff00ff, v26
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v26, 3, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v26
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v26, 0xff00ff, v26
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v25, 3, v25
	v_mul_u32_u24_e32 v26, 3, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v25
	v_lshrrev_b32_e32 v26, 8, v26
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:196
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:256
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:8
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:12
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:260
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:72
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:76
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_and_b32_e32 v26, 0x30003, v26
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:136
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:140
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v19, v17
	;;#ASMEND
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:200
	buffer_load_dword v26, v[11:12], s[8:11], 0 addr64 offset:256
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v25, 8, v25
	v_and_b32_e32 v25, 0x30003, v25
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v22, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v22, 0xff00ff, v26
	v_mul_u32_u24_e32 v22, 3, v22
	v_lshrrev_b32_e32 v25, 8, v22
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v26
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v26, 8, v25
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v22, 3, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v25, 3, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v25
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v22, 3, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v25, 3, v25
	v_and_b32_e32 v22, 0xff00ff, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v25
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v22
	v_and_b32_e32 v25, 0xff00ff, v25
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v25, 3, v25
	v_mul_u32_u24_e32 v22, 3, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v25
	v_lshrrev_b32_e32 v22, 8, v22
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:204
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:264
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:16
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:20
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:268
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:80
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:84
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v20, v17
	;;#ASMEND
	v_and_b32_e32 v22, 0x30003, v22
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:144
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:148
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v21, v17
	;;#ASMEND
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:208
	buffer_load_dword v22, v[11:12], s[8:11], 0 addr64 offset:512
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v25, 8, v25
	v_and_b32_e32 v25, 0x30003, v25
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v18, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v18, 0xff00ff, v22
	v_mul_u32_u24_e32 v18, 3, v18
	v_lshrrev_b32_e32 v22, 8, v22
	v_lshrrev_b32_e32 v25, 8, v18
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v22, 3, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v22
	v_and_b32_e32 v18, 0xff00ff, v18
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v18, 3, v18
	v_and_b32_e32 v22, 0xff00ff, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v18
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_and_b32_e32 v18, 0xff00ff, v18
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v18, 3, v18
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v18
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v18, 0xff00ff, v18
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_mul_u32_u24_e32 v18, 3, v18
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v18
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v18, 0xff00ff, v18
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v22, 3, v22
	v_mul_u32_u24_e32 v18, 3, v18
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v22
	v_lshrrev_b32_e32 v18, 8, v18
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:212
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:272
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:24
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:28
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:276
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:88
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:92
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v23, v17
	;;#ASMEND
	v_and_b32_e32 v18, 0x30003, v18
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:152
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:156
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v18, v24, v17
	;;#ASMEND
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:216
	buffer_load_dword v24, v[11:12], s[8:11], 0 addr64 offset:768
	v_and_b32_e32 v22, 0xff00ff, v22
	v_mul_u32_u24_e32 v22, 3, v22
	v_lshrrev_b32_e32 v22, 8, v22
	v_and_b32_e32 v22, 0x30003, v22
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v20, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v20, 0xff00ff, v24
	v_lshrrev_b32_e32 v24, 8, v24
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v24, 0xff00ff, v24
	v_lshrrev_b32_e32 v22, 8, v20
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v25, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v24
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v24, 0xff00ff, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v20
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v24
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v20, 0xff00ff, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v24
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v20
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v24, 3, v24
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v24
	v_lshrrev_b32_e32 v20, 8, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:220
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:280
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:32
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:36
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:284
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:96
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:100
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v22, v17
	;;#ASMEND
	v_and_b32_e32 v20, 0x30003, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:160
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:164
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v19, v17
	;;#ASMEND
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:224
	buffer_load_dword v20, v[11:12], s[8:11], 0 addr64 offset:1024
	v_and_b32_e32 v24, 0xff00ff, v24
	v_mul_u32_u24_e32 v24, 3, v24
	v_lshrrev_b32_e32 v24, 8, v24
	v_and_b32_e32 v24, 0x30003, v24
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v23, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v23, 0xff00ff, v20
	v_lshrrev_b32_e32 v20, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_lshrrev_b32_e32 v24, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v24, 0x30003, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v25, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v20, 3, v20
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v20
	v_lshrrev_b32_e32 v23, 8, v23
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:228
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:288
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:40
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:44
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:292
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:104
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:108
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v24, v17
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:168
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:172
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v21, v17
	;;#ASMEND
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:232
	buffer_load_dword v23, v[11:12], s[8:11], 0 addr64 offset:1280
	v_and_b32_e32 v20, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v20
	v_lshrrev_b32_e32 v20, 8, v20
	v_and_b32_e32 v20, 0x30003, v20
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v22, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v20, 0xff00ff, v23
	v_lshrrev_b32_e32 v23, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_lshrrev_b32_e32 v22, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v25, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v23, 3, v23
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v23
	v_lshrrev_b32_e32 v20, 8, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:236
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:296
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:48
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:52
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:300
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:112
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:116
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v22, v17
	;;#ASMEND
	v_and_b32_e32 v20, 0x30003, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:176
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:180
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v18, v17
	;;#ASMEND
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:240
	buffer_load_dword v20, v[11:12], s[8:11], 0 addr64 offset:1536
	v_and_b32_e32 v23, 0xff00ff, v23
	v_mul_u32_u24_e32 v23, 3, v23
	v_lshrrev_b32_e32 v23, 8, v23
	v_and_b32_e32 v23, 0x30003, v23
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v24, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v23, 0xff00ff, v20
	v_lshrrev_b32_e32 v20, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_lshrrev_b32_e32 v24, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v24, 0x30003, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v25, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v20, 3, v20
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v20
	v_lshrrev_b32_e32 v23, 8, v23
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:244
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:304
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:56
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:60
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:308
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:120
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:124
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v24, v17
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:184
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:188
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v19, v17
	;;#ASMEND
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:248
	buffer_load_dword v23, v[11:12], s[8:11], 0 addr64 offset:1792
	v_and_b32_e32 v20, 0xff00ff, v20
	v_mul_u32_u24_e32 v20, 3, v20
	v_lshrrev_b32_e32 v20, 8, v20
	v_and_b32_e32 v20, 0x30003, v20
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v22, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v20, 0xff00ff, v23
	v_lshrrev_b32_e32 v23, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_lshrrev_b32_e32 v22, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v25, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v20
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_mul_u32_u24_e32 v20, 3, v20
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v20
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v20, 0xff00ff, v20
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v23, 3, v23
	v_mul_u32_u24_e32 v20, 3, v20
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v23
	v_lshrrev_b32_e32 v20, 8, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:252
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:312
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:316
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:320
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:324
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:352
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:356
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v22, v17
	;;#ASMEND
	v_and_b32_e32 v20, 0x30003, v20
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:384
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:388
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v21, v17
	;;#ASMEND
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:416
	buffer_load_dword v21, v[11:12], s[8:11], 0 addr64 offset:2048
	v_and_b32_e32 v23, 0xff00ff, v23
	v_mul_u32_u24_e32 v23, 3, v23
	v_lshrrev_b32_e32 v23, 8, v23
	v_and_b32_e32 v23, 0x30003, v23
	s_waitcnt vmcnt(8)
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v25, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v23, 0xff00ff, v21
	v_mul_u32_u24_e32 v23, 3, v23
	v_lshrrev_b32_e32 v21, 8, v21
	v_lshrrev_b32_e32 v25, 8, v23
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v21, 3, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v21
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v21, 0xff00ff, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v24, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v23
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v21
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v23
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v23, 0xff00ff, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v21
	v_mul_u32_u24_e32 v23, 3, v23
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v23
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v23, 0xff00ff, v23
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v21, 3, v21
	v_mul_u32_u24_e32 v23, 3, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v21
	v_lshrrev_b32_e32 v23, 8, v23
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:420
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:448
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:452
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:328
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:332
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:360
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:364
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_and_b32_e32 v23, 0x30003, v23
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:392
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:396
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v24, v17
	;;#ASMEND
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:424
	buffer_load_dword v24, v[11:12], s[8:11], 0 addr64 offset:2304
	v_and_b32_e32 v21, 0xff00ff, v21
	v_mul_u32_u24_e32 v21, 3, v21
	v_lshrrev_b32_e32 v21, 8, v21
	v_and_b32_e32 v21, 0x30003, v21
	s_waitcnt vmcnt(8)
	;;#ASMSTART
	v_mad_i32_i24 v17, v21, v25, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v21, 0xff00ff, v24
	v_mul_u32_u24_e32 v21, 3, v21
	v_lshrrev_b32_e32 v24, 8, v24
	v_lshrrev_b32_e32 v25, 8, v21
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v24, 3, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v24
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v24, 0xff00ff, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v21
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v24
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v21, 3, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v21
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v21, 0xff00ff, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v24
	v_mul_u32_u24_e32 v21, 3, v21
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v21
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v21, 0xff00ff, v21
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v24, 3, v24
	v_mul_u32_u24_e32 v21, 3, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v24
	v_lshrrev_b32_e32 v21, 8, v21
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:428
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:456
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:460
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:336
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:340
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:368
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:372
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v19, v17
	;;#ASMEND
	v_and_b32_e32 v21, 0x30003, v21
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:400
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:404
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v21, v22, v17
	;;#ASMEND
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:432
	buffer_load_dword v22, v[11:12], s[8:11], 0 addr64 offset:2560
	v_and_b32_e32 v24, 0xff00ff, v24
	v_mul_u32_u24_e32 v24, 3, v24
	v_lshrrev_b32_e32 v24, 8, v24
	v_and_b32_e32 v24, 0x30003, v24
	s_waitcnt vmcnt(8)
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v25, v17
	;;#ASMEND
	s_waitcnt vmcnt(0)
	v_and_b32_e32 v24, 0xff00ff, v22
	v_mul_u32_u24_e32 v24, 3, v24
	v_lshrrev_b32_e32 v22, 8, v22
	v_lshrrev_b32_e32 v25, 8, v24
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v22, 3, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v20, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v22
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v25, 0x30003, v25
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v22, 0xff00ff, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v18, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v25, 8, v24
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v26, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v24, 3, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v24
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v26, 0x30003, v26
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v24, 0xff00ff, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v19, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v26, 8, v22
	v_mul_u32_u24_e32 v24, 3, v24
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v27, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v24
	v_and_b32_e32 v22, 0xff00ff, v22
	v_and_b32_e32 v24, 0xff00ff, v24
	v_and_b32_e32 v27, 0x30003, v27
	v_mul_u32_u24_e32 v22, 3, v22
	v_mul_u32_u24_e32 v24, 3, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v27, 8, v22
	v_lshrrev_b32_e32 v24, 8, v24
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:436
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:464
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:468
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:344
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:348
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:376
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:380
	v_and_b32_e32 v27, 0x30003, v27
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v20, v17
	;;#ASMEND
	v_and_b32_e32 v24, 0x30003, v24
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:408
	buffer_load_dword v27, v[2:3], s[4:7], 0 addr64 offset:412
	s_waitcnt vmcnt(7)
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v18, v17
	;;#ASMEND
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:440
	buffer_load_dword v24, v[11:12], s[8:11], 0 addr64 offset:2816
	v_and_b32_e32 v22, 0xff00ff, v22
	v_mul_u32_u24_e32 v22, 3, v22
	v_lshrrev_b32_e32 v22, 8, v22
	v_and_b32_e32 v22, 0x30003, v22
	s_waitcnt vmcnt(8)
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v25, v17
	;;#ASMEND
	buffer_load_dword v28, v[2:3], s[4:7], 0 addr64 offset:480
	s_waitcnt vmcnt(1)
	v_and_b32_e32 v22, 0xff00ff, v24
	v_mul_u32_u24_e32 v22, 3, v22
	v_lshrrev_b32_e32 v25, 8, v22
	v_and_b32_e32 v25, 0x30003, v25
	;;#ASMSTART
	v_mad_i32_i24 v17, v25, v23, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v23, 8, v24
	v_and_b32_e32 v23, 0xff00ff, v23
	v_mul_u32_u24_e32 v23, 3, v23
	v_lshrrev_b32_e32 v24, 8, v23
	v_and_b32_e32 v24, 0x30003, v24
	;;#ASMSTART
	v_mad_i32_i24 v17, v24, v19, v17
	;;#ASMEND
	v_and_b32_e32 v19, 0xff00ff, v22
	v_mul_u32_u24_e32 v19, 3, v19
	v_lshrrev_b32_e32 v22, 8, v19
	v_and_b32_e32 v22, 0x30003, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v26, v17
	;;#ASMEND
	v_and_b32_e32 v22, 0xff00ff, v23
	v_mul_u32_u24_e32 v22, 3, v22
	v_and_b32_e32 v19, 0xff00ff, v19
	v_lshrrev_b32_e32 v23, 8, v22
	v_mul_u32_u24_e32 v19, 3, v19
	v_and_b32_e32 v23, 0x30003, v23
	;;#ASMSTART
	v_mad_i32_i24 v17, v23, v21, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v21, 8, v19
	v_and_b32_e32 v21, 0x30003, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v21, v20, v17
	;;#ASMEND
	v_and_b32_e32 v20, 0xff00ff, v22
	v_mul_u32_u24_e32 v20, 3, v20
	v_lshrrev_b32_e32 v21, 8, v20
	v_and_b32_e32 v19, 0xff00ff, v19
	v_and_b32_e32 v21, 0x30003, v21
	;;#ASMSTART
	v_mad_i32_i24 v17, v21, v27, v17
	;;#ASMEND
	v_mul_u32_u24_e32 v27, 3, v19
	v_lshrrev_b32_e32 v19, 8, v27
	v_and_b32_e32 v19, 0x30003, v19
	;;#ASMSTART
	v_mad_i32_i24 v17, v19, v18, v17
	;;#ASMEND
	v_and_b32_e32 v18, 0xff00ff, v20
	v_and_b32_e32 v20, 0xff00ff, v27
	v_mul_u32_u24_e32 v29, 3, v18
	v_mul_u32_u24_e32 v20, 3, v20
	v_lshrrev_b32_e32 v18, 8, v29
	v_lshrrev_b32_e32 v20, 8, v20
	buffer_load_dword v25, v[2:3], s[4:7], 0 addr64 offset:444
	buffer_load_dword v24, v[2:3], s[4:7], 0 addr64 offset:472
	buffer_load_dword v26, v[2:3], s[4:7], 0 addr64 offset:476
	buffer_load_dword v23, v[2:3], s[4:7], 0 addr64 offset:484
	buffer_load_dword v22, v[2:3], s[4:7], 0 addr64 offset:488
	buffer_load_dword v21, v[2:3], s[4:7], 0 addr64 offset:492
	v_and_b32_e32 v18, 0x30003, v18
	s_waitcnt vmcnt(5)
	;;#ASMSTART
	v_mad_i32_i24 v17, v18, v25, v17
	;;#ASMEND
	v_and_b32_e32 v20, 0x30003, v20
	buffer_load_dword v18, v[2:3], s[4:7], 0 addr64 offset:496
	buffer_load_dword v19, v[2:3], s[4:7], 0 addr64 offset:500
	s_waitcnt vmcnt(6)
	;;#ASMSTART
	v_mad_i32_i24 v17, v20, v24, v17
	;;#ASMEND
	buffer_load_dword v20, v[2:3], s[4:7], 0 addr64 offset:504
	buffer_load_dword v25, v[11:12], s[8:11], 0 addr64 offset:3072
	buffer_load_dword v24, v[11:12], s[8:11], 0 addr64 offset:3328
	buffer_load_dword v11, v[2:3], s[4:7], 0 addr64 offset:508
	v_and_b32_e32 v12, 0xff00ff, v29
	v_mul_u32_u24_e32 v12, 3, v12
	v_lshrrev_b32_e32 v12, 8, v12
	v_and_b32_e32 v12, 0x30003, v12
	s_waitcnt vmcnt(9)
	;;#ASMSTART
	v_mad_i32_i24 v17, v12, v26, v17
	;;#ASMEND
	s_waitcnt vmcnt(2)
	v_and_b32_e32 v12, 0xff00ff, v25
	v_mul_u32_u24_e32 v12, 3, v12
	v_lshrrev_b32_e32 v26, 8, v12
	v_and_b32_e32 v26, 0x30003, v26
	;;#ASMSTART
	v_mad_i32_i24 v17, v26, v28, v17
	;;#ASMEND
	buffer_load_dword v26, v[6:7], s[16:19], 0 addr64
	v_lshrrev_b32_e32 v25, 8, v25
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v27, 8, v25
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v27, 0x30003, v27
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v12, 3, v12
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v23, v17
	;;#ASMEND
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v27, 8, v12
	v_and_b32_e32 v12, 0xff00ff, v12
	v_and_b32_e32 v27, 0x30003, v27
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v22, v17
	;;#ASMEND
	v_lshrrev_b32_e32 v22, 8, v25
	v_and_b32_e32 v25, 0xff00ff, v25
	v_mul_u32_u24_e32 v12, 3, v12
	v_and_b32_e32 v22, 0x30003, v22
	v_mul_u32_u24_e32 v25, 3, v25
	v_lshrrev_b32_e32 v27, 8, v12
	v_and_b32_e32 v12, 0xff00ff, v12
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v21, v17
	;;#ASMEND
	v_and_b32_e32 v27, 0x30003, v27
	v_lshrrev_b32_e32 v21, 8, v25
	v_and_b32_e32 v22, 0xff00ff, v25
	v_mul_u32_u24_e32 v12, 3, v12
	;;#ASMSTART
	v_mad_i32_i24 v17, v27, v18, v17
	;;#ASMEND
	v_and_b32_e32 v21, 0x30003, v21
	v_mul_u32_u24_e32 v22, 3, v22
	v_lshrrev_b32_e32 v12, 8, v12
	;;#ASMSTART
	v_mad_i32_i24 v17, v21, v19, v17
	;;#ASMEND
	v_and_b32_e32 v12, 0x30003, v12
	v_lshrrev_b32_e32 v22, 8, v22
	;;#ASMSTART
	v_mad_i32_i24 v17, v12, v20, v17
	;;#ASMEND
	v_and_b32_e32 v22, 0x30003, v22
	s_waitcnt vmcnt(1)
	;;#ASMSTART
	v_mad_i32_i24 v17, v22, v11, v17
	;;#ASMEND
	v_bfe_i32 v11, v17, 0, 16
	v_cvt_f32_i32_e32 v12, v11
	v_sub_i32_e32 v11, vcc, v17, v11
	v_lshrrev_b32_e32 v23, 16, v24
	v_cvt_f32_i32_e32 v11, v11
	v_cvt_f32_f16_e32 v24, v24
	v_cvt_f32_f16_e32 v17, v23
	s_waitcnt vmcnt(0)
	v_mul_f32_e32 v12, v26, v12
	v_mul_f32_e32 v11, v26, v11
	v_mac_f32_e32 v14, v12, v24
	v_mac_f32_e32 v16, v11, v17
	s_andn2_b64 exec, exec, s[22:23]
	s_cbranch_execnz .LBB13_2
; %bb.3:
	s_or_b64 exec, exec, s[22:23]
.LBB13_4:
	s_or_b64 exec, exec, s[14:15]
	s_mov_b64 s[4:5], 0xc8
	s_load_dwordx2 s[4:5], s[4:5], 0x0
	s_mov_b32 m0, -1
	s_cmp_lt_u32 s13, 64
	s_waitcnt lgkmcnt(0)
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_write_b32 v0, v14
	ds_write_b32 v0, v16
	s_waitcnt lgkmcnt(0)
	s_barrier
	s_cbranch_scc0 .LBB13_6
; %bb.5:
	s_mov_b64 s[0:1], s[4:5]
	s_trap 2
	ds_read_b32 v2, v0
	s_lshl_b32 s4, s12, 7
	v_or_b32_e32 v0, s4, v13
	v_mov_b32_e32 v1, 0
	v_lshl_b64 v[0:1], v[0:1], 2
	s_waitcnt lgkmcnt(0)
	v_add_f32_e32 v3, v2, v2
	s_mov_b32 s6, 0
	v_add_i32_e32 v0, vcc, v8, v0
	v_add_f32_e32 v3, v3, v2
	s_mov_b32 s7, 0x100f000
	s_mov_b32 s4, s6
	s_mov_b32 s5, s6
	v_addc_u32_e32 v1, vcc, v9, v1, vcc
	v_add_f32_e32 v2, v3, v2
	buffer_store_dword v2, v[0:1], s[4:7], 0 addr64
	v_mul_f32_e32 v2, 0x37800000, v2
	buffer_store_dword v2, v[0:1], s[4:7], 0 addr64 offset:256
.LBB13_6:
	s_waitcnt vmcnt(0)
	s_setpc_b64 s[30:31]
.Lfunc_end13:
	.size	__clang_ocl_kern_imp_ts_mv, .Lfunc_end13-__clang_ocl_kern_imp_ts_mv
                                        ; -- End function
	.set __clang_ocl_kern_imp_ts_mv.num_vgpr, 32
	.set __clang_ocl_kern_imp_ts_mv.num_agpr, 0
	.set __clang_ocl_kern_imp_ts_mv.numbered_sgpr, 32
	.set __clang_ocl_kern_imp_ts_mv.private_seg_size, 0
	.set __clang_ocl_kern_imp_ts_mv.uses_vcc, 1
	.set __clang_ocl_kern_imp_ts_mv.uses_flat_scratch, 0
	.set __clang_ocl_kern_imp_ts_mv.has_dyn_sized_stack, 0
	.set __clang_ocl_kern_imp_ts_mv.has_recursion, 0
	.set __clang_ocl_kern_imp_ts_mv.has_indirect_call, 0
	.section	.AMDGPU.csdata,"",@progbits
; Function info:
; codeLenInByte = 5916
; TotalNumSgprs: 34
; NumVgprs: 32
; ScratchSize: 0
; MemoryBound: 0
	.section	.AMDGPU.gpr_maximums,"",@progbits
	.set amdgpu.max_num_vgpr, 52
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
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 1024
    .kernarg_segment_align: 8
    .kernarg_segment_size: 36
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ta_mv
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     98
    .sgpr_spill_count: 0
    .symbol:         ta_mv.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     63
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 1024
    .kernarg_segment_align: 8
    .kernarg_segment_size: 36
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ta2_mv
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     98
    .sgpr_spill_count: 0
    .symbol:         ta2_mv.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     63
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 2048
    .kernarg_segment_align: 8
    .kernarg_segment_size: 36
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ta2_mv2
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     98
    .sgpr_spill_count: 145
    .symbol:         ta2_mv2.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     23
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 4096
    .kernarg_segment_align: 8
    .kernarg_segment_size: 36
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ta2_mv4
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     98
    .sgpr_spill_count: 449
    .symbol:         ta2_mv4.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     30
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 8192
    .kernarg_segment_align: 8
    .kernarg_segment_size: 36
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ta2_mv8
    .private_segment_fixed_size: 24
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     104
    .sgpr_spill_count: 1041
    .symbol:         ta2_mv8.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     42
    .vgpr_spill_count: 36
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         32
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
      - .offset:         36
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 26624
    .kernarg_segment_align: 8
    .kernarg_segment_size: 40
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           tb_mv
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     86
    .sgpr_spill_count: 0
    .symbol:         tb_mv.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     38
    .vgpr_spill_count: 0
    .wavefront_size: 64
  - .args:
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         0
        .size:           8
        .type_name:      'uint*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         8
        .size:           8
        .type_name:      'int*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         16
        .size:           8
        .type_name:      'int*'
        .value_kind:     global_buffer
      - .actual_access:  read_only
        .address_space:  global
        .is_const:       true
        .is_restrict:    true
        .offset:         24
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .actual_access:  write_only
        .address_space:  global
        .is_restrict:    true
        .offset:         32
        .size:           8
        .type_name:      'float*'
        .value_kind:     global_buffer
      - .offset:         40
        .size:           4
        .type_name:      uint
        .value_kind:     by_value
    .group_segment_fixed_size: 2048
    .kernarg_segment_align: 8
    .kernarg_segment_size: 44
    .language:       OpenCL C
    .language_version:
      - 1
      - 2
    .max_flat_workgroup_size: 256
    .name:           ts_mv
    .private_segment_fixed_size: 0
    .reqd_workgroup_size:
      - 256
      - 1
      - 1
    .sgpr_count:     70
    .sgpr_spill_count: 0
    .symbol:         ts_mv.kd
    .uniform_work_group_size: 1
    .uses_dynamic_stack: false
    .vgpr_count:     41
    .vgpr_spill_count: 0
    .wavefront_size: 64
amdhsa.target:   amdgcn-amd-amdhsa--gfx704
amdhsa.version:
  - 1
  - 2
...

	.end_amdgpu_metadata
