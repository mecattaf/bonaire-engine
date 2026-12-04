.text
.globl forbidden_fixture
.type forbidden_fixture,@function
forbidden_fixture:
ds_read_b96 v[0:2], v3
ds_write_b96 v3, v[0:2]
ds_read_b128 v[0:3], v4
ds_write_b128 v4, v[0:3]
flat_load_dword v0, v[2:3]
flat_store_dword v[2:3], v0
s_endpgm
.size forbidden_fixture, .-forbidden_fixture
