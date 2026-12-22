# Which disk Linux actually saw on the original PS4

**Keep the known boot arguments.** The CUH-1003A already enumerated the 500 GB disk with `libata.force=disable`. No test on this unit establishes that the flag is necessary to boot. Removing it would change a different device path. The observation also means the flag alone does **not** protect the Sony disk from writes.

## Recovered evidence

The [December 4 kernel log and mount observations](../qualification/evidence/2026-12-21/loyal/storage/console-boot.json) capture two paths on this Aeolia console.

| Path | Observed during the same Linux boot |
|---|---|
| PCI `00:14.2`, AHCI, `ata1` | One port. A 1.5 Gbit/s link came up. Linux applied the forced disable quirk to `ata1.00`. |
| PCI `00:14.7`, xHCI, USB `4-1` | The Sony `054c:084e` SuperSpeed USB-SATA bridge appeared separately. Its controller lacked streams for UAS. Linux attached it with `usb-storage`. |
| SCSI host 1 on that bridge | The kernel reported 500,107,862,016 bytes and 15 partition numbers. The disk was called `sda` on this boot. The log reports write protection off. |
| Root filesystem | Linux mounted NFS over gigabit Ethernet. The captured NFSv3 client read and write sizes were both 4,096 bytes. |

The [control receipt](../qualification/evidence/2026-12-04/live-linux-9b/takeover-20261204-linux-vm-selftest/run.json) records the working kernel and command line. The boot used the no-embedded-firmware asset from [feeRnt crashnt-3](https://github.com/feeRnt/ps4-linux-12xx/releases/tag/v6.15.4__crashnt-3), whose running release string was `6.15.4-crashnt-2`. The [live config](../device/ps4-telemetry/live-kernel.config) includes ATA force, AHCI, Aeolia xHCI, SCSI disks, USB storage and UAS. A compiled driver alone cannot establish that the hardware supports it.

At [that tag's exact revision](https://github.com/feeRnt/ps4-linux-12xx/tree/d70956c5002f1872343eaffd3276ba11b0a229cb), the [AHCI device table](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/drivers/ata/ahci.c#L652-L655) assigns Aeolia the 31-bit DMA path. [libata](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/drivers/ata/libata-core.c#L6397) implements the forced disable as an ATA device quirk. The [Aeolia xHCI driver](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/drivers/usb/host/xhci-aeolia.c#L386-L409) is separate. This explains why Linux can see a SATA mechanism behind the USB bridge while disabling the device on `ata1`.

## What we can infer

The bridge ID, size and partition layout strongly identify the internal Orbis drive. [JUPI's hardware record](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/docs/AS-BUILT.md#L54-L66) identifies that same bridge on another early original PS4. Its disk appeared as `sdb`, illustrating why a drive letter is an unsafe identity. The [maintainer's CUH-1004A discussion](https://github.com/feeRnt/ps4-linux-12xx/issues/2#issuecomment-3670366328) makes an optical drive plausible for `ata1`. Its identity on our unit remains unconfirmed. A [Baikal Slim report](https://github.com/meerzulee/linux-psx/issues/5) describes a different southbridge and disk path.

The [CUH-1001A storage benchmark](https://github.com/kamdog6414/jupi/blob/e76750add3f25514e75c0a045f67545fa6af9c35/benchmarks/RESULTS-20261107.md#L130-L141) measured 67.9 MB/s sequential reads on a different console. Its random result was cached. Neither figure predicts the performance of scattered 850,688-byte expert reads here.

## Implication for Pack of Pups

A visible partition table establishes neither safe free space nor a supported Linux model directory. The working NFS boot has no demonstrated Linux filesystem on this drive for the model. Preserve all partitions. No formatting, raw-disk benchmarks, mounting, swap activation, firmware changes or additional boot tests were performed. The [guarded storage comparison](PUPS-STORAGE.md) measured the network baseline only.

## December 22 mounted storage check

On the original console, findmnt on the resolved model files returned the same NFS mount as the root filesystem. The prepared expert bank measured 8,711,045,120 bytes and the Engram file 4,428,660,736 bytes. Linux saw the HGST 500 GB drive via Sony USB bridge 054c:084e with no mounted partition. Linux sysfs reported 976,773,168 sectors. The 15 contiguous partition extents ran from sector 2,048 through 976,773,119 inclusive. The 2,096 sectors outside those extents include disk metadata and cannot contain this model. These observations reveal nothing about free space inside a partition. No disk contents were accessed for the geometry check.

Running independently would require both a local model source and an independent operating environment. An existing Linux-readable volume with verified free space could supply the model, while a network root would still depend on the server. Keep Ethernet connected for this boot.
