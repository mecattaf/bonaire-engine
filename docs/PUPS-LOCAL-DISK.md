# Can the original 500 GB drive hold a Linux model cache?

**Yes in principle. Keep the next CUH-1003A run on the NAS.** Another
early Aeolia PS4 has hosted a Linux filesystem image on its factory-size
drive. On our unit we have **zero verified bytes available to Linux for a
persistent local cache**. The amount of free space in Sony's filesystem
remains unknown. Neither conclusion requires buying storage.

## Four numbers that answer different questions

| Quantity | Evidence | What it allows |
|---|---|---|
| Physical capacity | [December 4 boot](../qualification/evidence/2026-12-21/loyal/storage/console-boot.json) saw 500,107,862,016 bytes, about 465.76 GiB. | Identify the installed drive alongside the bridge and partition map. |
| Free space reported by Orbis | Unknown. During attended stock operation the operator can observe [Settings → Storage](https://manuals.playstation.net/document/en/ps4/settings/storage.html) without deleting anything. | Budget for Sony-managed content only. |
| Space on a Linux filesystem local to the console | No such model destination appears in the evidence. The root is NFS. | A free-space reading on the current root describes the NAS. RAM-backed files use memory needed by inference. |
| Model files to place locally | The 15 files staged on the NAS total 16,081,142,345 bytes, about 14.98 GiB. | Logical data size for one complete copy. Filesystem overhead, reserved space and a replacement copy would be extra. |

The [two storage paths](PUPS-SATA.md) matter. Linux enumerated the Sony
USB-SATA bridge despite the AHCI disable flag. The disk reported write
protection off. Missing numbers in the 15-entry partition list do not
establish unallocated space. The [feeRnt initramfs documentation](https://github.com/feeRnt/ps4-linux-initramfs/blob/04d91daa22a40e34463cf7c46711353190d26f62/README.rst#L174-L188)
assigns all 15 to the original OS and describes the filesystem-image
approach. A USB transport label alone cannot distinguish this internal
drive from removable media.

## The relevant precedent and the risk

[JUPI's Aeolia system](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/docs/AS-BUILT.md#L12-L30)
ran Linux in a 355 GiB ext4 image on the internal Sony UFS2 filesystem.
Its [hardware record](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/docs/AS-BUILT.md#L54-L78)
shows the matching bridge, a different kernel revision and distinct
free-space reports inside and outside the image. Never add those figures.
A sparse image can consume additional outer space as files are written.
JUPI's setup used a writable outer filesystem. Its capacity and recovery
history do not transfer to this machine.

Our [live kernel configuration](../device/ps4-telemetry/live-kernel.config#L4532-L4545)
enables UFS writes. The [matching kernel source](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/ufs/Kconfig#L32-L38)
explicitly calls this support experimental and dangerous. Even creating
an ordinary image file changes Sony-managed storage. A read-only model
reader cannot undo that installation risk. Sony describes [supported
storage management](https://www.playstation.com/en-us/support/hardware/ps4-manage-storage-space/)
and a [backup and restore procedure](https://www.playstation.com/en-ie/support/hardware/ps4-back-up-and-restore-with-external-storage/)
that erases console data on restore. Those documents provide no guarantee
for a Linux image or its recovery.

A second possible route, persistent NFS caching, has its own constraint.
This kernel disables [CONFIG_NFS_FSCACHE](../device/ps4-telemetry/live-kernel.config#L4544).
The [kernel's NFS configuration](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/Kconfig#L172-L179)
distinguishes local disk caching from ordinary buffered reads. A mount
option alone cannot supply either this missing feature or a safe local
filesystem. The current in-memory caches remain usable during one boot.

## A file-level experiment if a safe directory becomes available

Keep the existing Linux network root, NAS originals and recovery path.
First establish an independently qualified local Linux directory and
permission to populate it. Verify its actual backing storage, available
space to the writer, allocation on any enclosing filesystem, recovery
plan and absence of competing writers. An NFS path, tmpfs, symlink
or empty directory below an unmounted path cannot establish this.
If these checks fail, keep local capacity out of the model budget.

The following sizes come from summing regular-file lengths in each
directory of the December 21 staged v2 trial. They include the matching
indices and receipts. They exclude trial binaries, prompts and logs.

| Directory | Files | Bytes | First question |
|---|---:|---:|---|
| `pages` | 3 | 4,463,260,282 | How does the same Engram page trace behave locally? |
| `bank` | 6 | 8,711,388,840 | How does the same routed expert trace behave locally? |
| `emb` | 4 | 1,040,958,207 | Can the verified input records and output head be read locally? |
| `source` | 2 | 1,865,535,016 | Can the shared and small tensors stay on the NAS? |

1. The [storage trial](../engines/loyal/storage/trial.c#L113-L160)
   accepts one directory at a time. Compare identical traces with the
   [network baseline](PUPS-STORAGE.md), changing only the data source.
   Keep the required NFS profile for the network leg. A local leg would
   need independent filesystem identity evidence. Omitting NFS monitoring
   alone proves no locality.
2. The [model entry point](../engines/loyal/pups/trial.cpp#L26-L29) and
   [tensor loader](../engines/loyal/pups/weights.h#L98-L103) already
   separate `source` from the directory containing `bank`, `pages` and
   `emb`. That second directory totals 14,215,607,329 bytes. This permits
   a future split by file location without modifying any weights.
3. Before reading a staged copy, verify its complete manifest against
   the trusted NAS copy. Preserve the same thermal and lease admission,
   trace IDs, read mode and numerical checks. Separate first and repeated
   reads, record elapsed times, faults and bytes transferred, and compare
   complete cold cycles including any staging work. A cache miss or
   mismatch must never silently change the model or the measured path.

This was a review of archived records, source and NAS file metadata only.
No console contact, internal disk access, mount, partition change, boot
change or cache installation occurred. JUPI (MIT) and feeRnt's initramfs
documentation (Simplified BSD scripts, mixed bundled licenses) are
references only. No donor code was imported.
