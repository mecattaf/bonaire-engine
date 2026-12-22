# Verify the identity of a separate NFSv3 model mount

**Optional offline-tested preflight for a future, independently reviewed comparison.**
The existing [first attended session](PUPS-ADMISSION.md) still uses the original
root and the original checker. The [new script](../qualification/pups_probe/nfs.py)
requires two already mounted filesystems. It never mounts, exports, remounts or
changes settings. It cannot authorize a workload.

## Why add a check?

[The existing storage sampler](../engines/loyal/storage/nfs.c) binds an open
file to its mount and verifies its negotiated read size. It also checks that
the model mount differs from the root by mount ID, local device number
and source. A second mount of the **same server filesystem** can still get
a different local device. In the PS4 kernel source, superblock sharing
compares [address, FSID and mount options](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c)
including rsize. A different rsize can prevent sharing even with identical
FSID. Source strings alone cannot establish the transport peer either.

The new preflight checks the client's view of both numeric export IDs and
the connected peer. Use independent expected values approved on the NAS.
Also verify the distinct underlying volumes, export permissions and the
absence of writable aliases on the server. Two different numeric IDs on
aliases of one tree could pass a client identity check. The
[exports manual](https://man7.org/linux/man-pages/man5/exports.5.html)
describes the hazards of nested and subdirectory exports.

## Exact scope and provenance

The [earlier boot](../qualification/evidence/2026-12-21/loyal/storage/console-boot.json)
reported 6.15.4-crashnt-2. Its [captured configuration](../device/ps4-telemetry/live-kernel.config)
includes PROC_FS, ROOT_NFS and NFS_V3, without NFS_V4 or NFS_FSCACHE.
The source references below use the feeRnt PS4 Linux tree at
`d70956c5002f1872343eaffd3276ba11b0a229cb` for the expected Linux ABI.
This is source evidence. Confirm the installed kernel and its actual proc
files separately. No fresh PS4 reading was obtained.

* [nfs_volume_list_show and proc registration](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/client.c)
  expose `/proc/self/net/nfsfs/volumes` in the process's network namespace.
  The expected header is `NV SERVER PORT DEV FSID FSC`. DEV uses decimal
  major and minor numbers. [RPC formatting](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/net/sunrpc/xprtsock.c)
  prints IPv4 as eight hexadecimal digits in host order and the port as
  space-padded hexadecimal. TCP port 2049 appears as `801`.
* The [NFSv3 decoder](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/nfs3xdr.c) places the 64-bit wire
  identifier in FSID major and clears minor. A synthetic explicit export
  ID 47 therefore appears as `2f:0` when the server uses its numeric ID.
  [Upstream Linux nfsd](https://github.com/torvalds/linux/blob/v6.15/fs/nfsd/nfs3xdr.c)
  also supports UUID and device-derived IDs. The probe expects the numeric
  ID profile. The server reference is illustrative, without a claim about
  the installed server kernel.
* The same [client superblock code](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/fs/nfs/super.c) associates
  `server->s_dev` with the local device, prints `addr=` from the RPC peer
  and can clear `SB_RDONLY` during sharing. The model **VFS mount** must
  be read-only even when the superblock reports writable.
* The [mount table](https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html)
  names both the device and mount ID. [fdinfo](https://man7.org/linux/man-pages/man5/proc_pid_fdinfo.5.html)
  identifies the specific mount used by each open descriptor. Mount IDs
  should only be compared within this observation.

## Conditions and use

This comparison keeps the historical 4 KiB writable root and expects an
independent model filesystem mounted directly at the directory containing
`bank` and `pages`. It requires an IPv4 literal, disjoint absolute export
paths, positive distinct decimal FSIDs below 2³¹ and normal shared caching.
Both mounts must report NFSv3, hard TCP, port 2049 and nolock. If present,
mountd settings must agree with the peer, TCP and port 20048. The model
mount must report `ro,noatime` and negotiated rsize 1,048,576. The
[storage study](PUPS-STORAGE.md) explains the selected profile.
The script deliberately rejects other kernel layouts, including IPv6,
NFSv4 or active FS-Cache rows, ambiguous volumes and unsupported paths.

After separate authorization and verification of the signed sources and
existing mounts, use the approved interpreter and runtime isolation.
Supply the private values from the operator record. The example only
checks metadata. It grants no permission to set up a mount.

```sh
/home/tom/.local/bin/runtime-test -- "${PYTHON:?}" -I -B -S \
  qualification/pups_probe/nfs.py --server "${NAS_IPV4:?}" \
  --root-export "${ROOT_EXPORT:?}" --root-fsid "${ROOT_FSID:?}" \
  --model-export "${MODEL_EXPORT:?}" --model-fsid "${MODEL_FSID:?}" \
  --model "${MODEL_MOUNT:?}"
```

The check reads the volume and mount tables before looking up model paths.
It opens components with [O_PATH and O_NOFOLLOW](https://man7.org/linux/man-pages/man2/open.2.html)
and requires regular files of the expected sizes for the expert and Engram
payloads and their two digest tables. It checks each descriptor's device
and mount ID, then repeats the table checks while those descriptors remain
open. No payload data is read. Metadata lookups can still generate NFS
traffic, affect caches or block on a hard mount. Use a separate window
from the timed measurement and keep the network and NAS up.

A successful command emits one private JSON record with both mount and
volume identities and four checked files. It does not authenticate
contents, certify server permissions or bind later opens to the same
objects. Keep the independent model manifest check. If procfs is missing,
hidden, malformed or inconsistent, the script returns nonzero without a
success record. Stop the optional comparison and preserve diagnostics.
Do not infer the ID from the mount name or bypass the check.

**Remaining gap.** The current [observer](PUPS-PROBE.md) records root
traffic only. The original [receipt checker](../qualification/pups_check/README.md)
accepts the root storage profile only. The optional model profile in the
storage binary can collect aggregate READ deltas on that file's mount.
A future comparison still needs an independently reviewed, mount-specific
traffic record and matching receipt checks. Leave the first-session
procedure unchanged.

Seven [synthetic tests](../tests/test_loyal_nfs_check.py) passed under
runtime isolation on Strix. They use mocked descriptors, proc data and
file metadata only. Reproduce in the isolated compute checkout.

```sh
python3 -B -m unittest discover -s tests -p test_loyal_nfs_check.py -v
```
