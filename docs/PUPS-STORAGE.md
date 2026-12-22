# Pack of Pups storage on the original PS4

**Test the negotiated NFS read size before considering a kernel rebuild.** The [December 4 CUH-1003A boot](../qualification/evidence/2026-12-21/loyal/storage/console-boot.json) had gigabit Ethernet and an NFSv3 root with `rsize=4096`. A single aligned expert spans 208 or 209 such reads. The same bytes fit into one 1 MiB request. The [live kernel](../device/ps4-telemetry/live-kernel.config#L4537-L4545) has NFSv3, TCP, [advice calls and no io_uring](../device/ps4-telemetry/live-kernel.config#L262-L264). The existing machine can test the first two options below using NAS storage. No console, boot settings, mounts, exports or disks were changed for this study.

## Three storage paths

| Path | Trade-off | Required evidence |
|---|---|---|
| Existing NFS root | Lowest setup cost where a verified model directory already exists inside the PS4 root. Model traffic competes with the writable root. | Capture `nfs-root`, including actual read size, before proposing changes. |
| Separate read-only model filesystem | Preferred candidate on the existing NAS NVMe. Preserves root boot arguments and isolates model counters. Needs a separately authorized export and client mount. | Capture `nfs-model` and verify the server export independently. |
| Change only `rsize` in a future NFS root boot | Avoids an extra mount but affects the whole root and requires another boot. Keep known write size and a rollback boot option. | Recheck `nfs-root` after a separately authorized boot. |

The opt-in NAS definition in `hosts/nas/ps4-netroot.nix` exports the CUH-1003A root with `fsid=74` and permits the console's Linux address to reach TCP ports 2049 and 20048. Its default is disabled. A directory readable by Strix under `/mnt/nas/models` does not establish access for the PS4. A symlink across those trees cannot grant access. The [Sony system drive](PUPS-SATA.md) is outside the experiment.

For a separate export, prefer a dedicated filesystem outside the writable root, containing only immutable, verified model files, a distinct stable filesystem ID, server `ro,sync,root_squash` and read permissions for the intended identity. Restrict it to the authorized Linux client. Keep `fsid=74` and the existing root definition unchanged. Avoid an alias to the same exported tree. See [exports(5) on subdirectory exports and filesystem IDs](https://man7.org/linux/man-pages/man5/exports.5.html).

For a future client trial the intended options include `ro,noatime,vers=3,proto=tcp,mountproto=tcp,port=2049,mountport=20048,nolock,hard,rsize=1048576` and normal shared caching. [nfs(5)](https://man7.org/linux/man-pages/man5/nfs.5.html) documents the 1 MiB Linux ceiling, negotiation, first-mount cache semantics and the consistency risk of `nosharecache`. It also explains that `noatime` has no NFS performance effect. The model profile checks it for consistency with the planned VFS options. A server `async` export changes write guarantees. Read concurrency here comes from bounded client reads.

### Exact kernel behavior

* The [pinned NFS root defaults](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/nfsroot.c#L90-L98) set both sizes to 4,096. [Root option handling](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/nfsroot.c#L192-L255) and [the parser](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/fs_context.c#L727-L731) support an explicit override. [Changing read size by remount](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c#L1012-L1034) is rejected.
* The client [compares server, filesystem ID and options](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c#L1250-L1266), including [read size](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c#L1147-L1167). [Shared caching can clear SB_RDONLY](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c#L1320-L1331). A read-only VFS mount may therefore report a writable superblock. The server-side export policy must be checked separately.
* [The direct read path](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/direct.c#L333-L363) still divides work by the negotiated size. [O_DIRECT on NFS](https://man7.org/linux/man-pages/man2/open.2.html) can bypass client page caching while the server continues to cache. Server storage and client hardware support remain to be tested.

## What Strix measured

The [44 ordered lab passes](../qualification/evidence/2026-12-21/loyal/storage/bench.jsonl) checked 45,794 records covering 24,652,387,840 logical bytes against authenticated SHA-256 tables. Linux 7.4.0-rc6 on Strix used the existing NFSv4.2 soft mount with 1 MiB reads to the NAS model share on HDD. The lab executable used synthetic telemetry, GCC 16.2 targeting Jaguar, and liburing 2.14. One pass per configuration, sequential roles, no page cache eviction. Hardware, networking, protocol and cache capacity all differ from the console.

Each [workload](../qualification/evidence/2026-12-21/loyal/storage/workload.json) uses the last 48 actual generated positions of a [role](PUPS-REPLICAS.md). Simulated LRU misses follow one layer-batched prefill and assume an optimistic 5,583 independent cache slots. Each batch stays within the actual layer. Engram uses exact lexical IDs with at most 16 pages per position. The raw page workload bypasses the [optional row cache](PUPS-DONORS-IO.md). There is no model computation in the timed region.

For the implementation role, routing required 1,340 misses across 765 layer batches. Of these batches, 451 had only one miss. Logical expert bytes totaled 1,139,921,920. Direct reads submitted 1,145,053,184 bytes. [Ideal read chunk counts](../qualification/evidence/2026-12-21/loyal/storage/donor-study.json) are 279,554 at 4 KiB, 18,254 at 64 KiB, and 1,340 at 1 MiB. This is a count of request-sized spans. Time cannot be scaled by that ratio. Even the logical expert bytes alone take at least **9.12 seconds** on a gigabit link, before protocol cost, compute or contention.

| Implementation, depth 4 | Fetch ms | Verify and copy ms | Elapsed ms | p95 position ms | Mount READ ops |
|---|---:|---:|---:|---:|---:|
| Experts, POSIX direct | 4,408 | 2,226 | 6,637 | 275.18 | 1,340 |
| Experts, io_uring direct | 4,775 | 2,358 | 7,139 | 286.57 | 1,340 |
| Experts, POSIX random, first buffered | 4,713 | 2,263 | 6,981 | 292.58 | 1,340 |
| Experts, POSIX random, repeat | 83 | 1,852 | 1,936 | 74.85 | 0 |
| Engram, POSIX direct | 66.41 | 5.32 | 71.80 | 1.62 | 768 |
| Engram, io_uring direct | 65.43 | 5.23 | 70.87 | 1.62 | 768 |

The first direct expert fetch at depth 1 took 26.05 seconds and the next at depth 2 took 8.89. Server warming can explain part of that gap. Even direct reads leave this confounder. The client-cached repeat transferred no expert data over NFS. Its verification cost remained substantial. These results justify testing POSIX at depths 1, 2 and 4 first. They give no evidence that enabling io_uring alone merits a different PS4 kernel.

## Code and safety boundaries

[storage.c](../engines/loyal/storage/storage.c) owns one read handle per caller. Up to eight distinct IDs enter each call. The owner processes groups of one, two or four with the [existing readers](../engines/loyal/readers.c). Buffered reads use ordinary `pread` or `POSIX_FADV_RANDOM`. Direct mode rounds both ends outward to 4 KiB, checks reported alignment when available, verifies the original bytes and copies only the payload. Unknown alignment is reported as zero. A rejected or short read fails the batch. The optional liburing build checks queue initialization and READ opcode support, matches completion index and length, and refuses unavailable backends. The static candidate includes POSIX and [Linux native AIO](PUPS-AIO.md). Use native AIO only with direct reads. The model defaults remain unchanged.

Every expert uses the original pinned slot table. Each Engram page is verified against a [34,598,912-byte side table](../qualification/evidence/2026-12-21/loyal/storage/page-table.json) whose full SHA-256 is compiled into the reader. Include this memory, the 327,680-byte slot table, the optional 296,960-byte row cache, caller output and worker scratch in real allocations. Four direct expert workers use at most 3,424,256 bytes of read scratch. A failed transfer or verification poisons the handle. Always discard failed output.

[The trial](../engines/loyal/storage/trial.c) is for one separately authorized attended pass. It requires the existing fresh same-boot level-zero lease, zero gap, prefill allowance of at least eight, valid temperatures strictly between 0 and 82 °C, fan target 80 °C and 2 GiB available initially. It checks between batches at roughly 100 ms intervals and requires at least 432 MiB thereafter. A hard-mounted NFS read can block past this interval. The guard cannot interrupt a kernel wait. Exit 40 ends the trial. No retries, lease creation, clock changes or fan changes are performed.

**Review kernel faults independently.** The guard rejects a set `gpu_reset` flag. The [live telemetry reader](../governor/governor.c#L156-L227) initializes it to false and has no reset detector. Preserve and monitor the identified boot's kernel log before, during and after each pass. Stop on any new amdgpu timeout or reset, I/O fault, OOM, loss of management or missing log coverage. Maintain the [physical fan, thermal and shutdown checks](PUPS-ADMISSION.md). Plan [observer timing and receipt coverage](../qualification/pups_check/README.md#verify-the-recorded-time-window) before starting. Neither a successful exit nor sampled NFS counters can exclude an incident between samples.

```text
loyal-storage-trial DIRECTORY bank|pages TRACE EXISTING_LEASE posix normal|random|direct 1|2|4 nfs-root|nfs-model
loyal-storage-trial DIRECTORY bank|pages TRACE EXISTING_LEASE aio|aio-overlap direct 1|2|4 nfs-root|nfs-model
```

Supply the matching bank or page directory and corresponding ID-only trace. Check the returned trace digest against the receipt. The final profile is optional for non-NFS lab checks. For an NFS comparison always supply it. [The sampler](../engines/loyal/storage/nfs.c) binds the open file's mount ID to `mountinfo` and `mountstats`, checks NFSv3 hard TCP and matches negotiated sizes. `nfs-root` requires the actual root mount. `nfs-model` requires a distinct mount ID, device and source on the same literal host, read-only VFS, `noatime` and exactly 1 MiB. Missing, inconsistent or reset counters fail with exit 9. These client checks cannot establish the NAS export's actual filesystem ID or immutability.

Use the returned mount-wide READ count, READ reply bytes and server read payload delta to detect cache hits and amplification. Other clients on this same mount can affect these counters. The C sampler brackets replay after opening the digest tables. The Strix lab's Python sampler instead brackets the whole process, including table loading. Compare first and repeat passes separately. Preserve the same trace, order and queue depth across mount profiles. Stop if the governor refuses admission. A new measurement still needs the operator and a verified deployment.

## Reproduce on compute

Use the [verified donor and bank](LOYAL.md) and [Engram layout](PUPS-REPLICAS.md). The following commands run inside an isolated Strix runtime with a private output directory. `pages` preparation creates the table once, refusing an existing file. Reuse an already prepared directory without repeating it.

```sh
s=engines/loyal/storage
roles=qualification/evidence/2026-12-21/loyal/roles
python3 -m engines.loyal.storage.pages "$PAGES"
python3 -m engines.loyal.storage.workload "$DONOR" "$roles" "$OUT/traces" > "$OUT/workload.json"
python3 -m engines.loyal.storage.donors "$roles" > "$OUT/donor-study.json"
python3 -m unittest discover -s tests -p test_loyal_storage.py
cmake -S . -B "$OUT/build" -DCMAKE_BUILD_TYPE=Release -DBONAIRE_LOYAL_URING=ON
cmake --build "$OUT/build" --target loyal-storage-trial loyal_storage_test loyal_nfs_test loyal_records_test loyal_aio_test
ctest --test-dir "$OUT/build" -R 'loyal_storage|loyal_nfs|loyal_records|loyal_aio' --output-on-failure
"$OUT/build/engines/loyal/storage/loyal_storage_test" "$BANK" "$PAGES" posix
"$OUT/build/engines/loyal/storage/loyal_storage_test" "$BANK" "$PAGES" uring
"$OUT/build/engines/loyal/storage/loyal_storage_test" "$BANK" "$PAGES" aio
"$OUT/build/engines/loyal/storage/loyal_storage_test" "$BANK" "$PAGES" aio-overlap
src=$PWD
mkdir "$OUT/static"
(cd "$OUT/static" && CC="$MUSL_CC" OBJDUMP=objdump bash "$src/$s/build.sh")
```

Repeat CMake with `BONAIRE_LOYAL_URING=OFF` for the default configuration, omitting the uring data test. The [static audit](../qualification/evidence/2026-12-21/loyal/storage/storage-audit.json) and [refusal tests](../qualification/evidence/2026-12-21/loyal/storage/checks.json) cover the candidate. A restricted QEMU user-mode run exercised lease refusal and the synthetic packet and NFS tests. AddressSanitizer and UndefinedBehaviorSanitizer passed the POSIX, native AIO and io_uring data tests on Strix.

Only the isolated lab uses a synthetic governor. Keep its temporary executable on Strix. `NAS_DATA` must name the prepared model directory containing `bank` and `pages` on the existing Strix NFS mount. The matrix reads roughly 25 GB of logical data. Coordinate that load with other jobs.

```sh
cc -std=c11 -O3 -march=btver2 -I. -Icommon -Igovernor -Iengines/loyal \
  -DLOYAL_HAVE_LIBURING=1 common/hash.c governor/governor.c \
  engines/loyal/{bank,readers}.c "$s/"{storage,nfs,trial}.c engines/loyal/jaguar/test_inputs.c \
  -Wl,--wrap=bnr_lease_read,--wrap=bnr_telemetry_read -pthread -lm \
  $(pkg-config --cflags --libs liburing) -o "$OUT/test-lab"
python3 "$s/lab_check.py" "$OUT/static/loyal-storage-trial" "$OUT/test-lab" "$BANK" "$PAGES" "$OUT/traces"
python3 "$s/bench.py" "$OUT/test-lab" "$OUT/traces" "$NAS_DATA" "$OUT/workload.json" /mnt/nas > "$OUT/bench.jsonl"
```
