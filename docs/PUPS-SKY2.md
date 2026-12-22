# Aeolia Ethernet and Pups worker placement

**An idle interrupt storm still blocks compute at [H0](../qualification/run-cards/original-2013-headless.md#h0-management-and-identity).** A healthy network can also concentrate work on one CPU while reading experts from the NAS. Only this second case warrants testing worker placement.

## Evidence for separating the two

The original CUH-1003A ran Linux 6.15.4-crashnt-2 with NFS root. Archived console observations on December 4, 2026 show 12,091 eth0 interrupts over a nominal three seconds and a 97.5% CPU reading for ksoftirqd/1 at 20:54 UTC. A separate three-second sample at 20:56 showed CPU1 processed 972 packets with zero drops and 1,550 receive budget or time limit events. [The later control trial](../qualification/evidence/2026-12-04/live-linux-9b/summary.json) recorded CPU2 affected. These samples lack synchronized wire traffic and PHY evidence. Neither CPU number is a placement rule.

[JUPI's measurements](https://github.com/kamdog6414/jupi/blob/20a5b195d3637a07fe2fa272d9c46178c8bb4010/benchmarks/2026-11-24-freed-core/RESULTS.md) on another original console show why barriers matter. With the affected CPU among four workers, SGEMM rose from 1.87 to 26.63 GFLOP/s after PHY polling. Four unaffected cores stayed near 26 GFLOP/s. Idle IRQs fell from about 3,590/s to 14/s. During real transfers even the repaired system reached 4,900–7,400 IRQs/s. These figures cannot predict Pups throughput.

## Read-only comparison

1. At idle, pair monotonic snapshots of interface RX/TX packets and bytes, its IRQ line, per-CPU NET_RX counts and [softirq time](https://docs.kernel.org/filesystems/proc.html). In [softnet_stat](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/net/core/net-procfs.c#L140-L153), hexadecimal fields 13 and 3 give CPU ID and time_squeeze. [Budget exhaustion](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/net/core/dev.c#L7509-L7520) alone cannot identify a PHY fault.
2. After admission, compare identical prompts, cache state and I/O paths with default placement and [avoid-softirq](../engines/loyal/pups/linux_cpu.h). The opt-in trial samples total softirq share during model load. At 20% or more it can exclude the busiest eligible CPU from six compute lanes if six remain available. Record softirq_cpu, softirq_pct, excluded, output agreement, prefill and decode latency. The threshold is experimental. Warm loads may give too little evidence. Keep IRQ and NIC settings unchanged.

## Review a saved H0 idle window

Use the private [H0 observer capture](PUPS-PROBE.md#attended-capture) with only `boot_id` (the same boot's lowercase UUID followed by LF), `observer.jsonl`, `observer.status`, `observer.stderr` and `observer.sha256`. The [offline checker](../qualification/pups_check/irq.py) rejects trial stamps `begin.jsonl` and `end.jsonl`. From the checkout, pass the folder and the original interval count, excluding the baseline.

```sh
python3 -B qualification/pups_check/irq.py "${RESULT:?}" --intervals "${INTERVALS:?}"
```

Find the row in `pairs` whose `seq` equals `peak_irq_seq`. Compare IRQs with eth0 traffic, root NFS reads and per-CPU deltas in that same interval. `peak_seq` gives the first maximum rate for each counter using actual elapsed time. Softnet counters span interfaces. A CPU's `softirq_pct` covers all softirqs and stays null if any interval lacks a usable share.

**No admission is granted.** The checker cannot establish idleness or diagnose a PHY fault. Preserve incomplete evidence. An unexplained idle storm still blocks compute.

## Kernel finding

The [recorded driver](https://github.com/feeRnt/ps4-linux-12xx/blob/d70956c5002f1872343eaffd3276ba11b0a229cb/drivers/net/ethernet/marvell/sky2.c#L3030-L3088) is byte-identical to [9ab8e63](https://github.com/feeRnt/ps4-linux-12xx/blob/9ab8e63923aa2899f323ba99bb61b5c33898d9bc/drivers/net/ethernet/marvell/sky2.c). Neither contains PHY polling. The optional GPL-2.0-only [7.2.11 port](https://github.com/mecattaf/dotfiles/blob/9676b73a6030fdb54f0e715fb26930a2a6643e3f/pkgs/ps4-platform/patches/0001-sky2-aeolia-poll-phy.patch) matches [JUPI 0001](https://github.com/kamdog6414/jupi/blob/20a5b195d3637a07fe2fa272d9c46178c8bb4010/releases/jupi-1.0-20261124/kernel/patches/0001-sky2-aeolia-poll-phy.patch) apart from the header and timer API context. It defaults off and requires single-port Sony Aeolia with Aeolia MSI. [JUPI’s separate 0003 active-mode diagnostic](https://github.com/kamdog6414/jupi/blob/20a5b195d3637a07fe2fa272d9c46178c8bb4010/releases/jupi-1.0-20261124/kernel/patches/0003-sky2-jupi-report-aeolia-phy-mode.patch) would help distinguish a requested option from a matched device. [Prior build and VM checks](operations/original-2013-aeolia-phy-candidate.json) did not exercise the NIC.

**Review rearming before hardware use.** The GPL-2.0-only [psX 0045](https://github.com/meerzulee/linux-psx/blob/886e35141787c26c2eb5df0558109d3ac35d38ad/platforms/ps4/patches/7.2-ps4/0045-net-sky2-fix-interrupt-storm-on-PS4-Aeolia-CXD90025G.patch#L25-L46) adds an unconditional rearm after ignoring the result of napi_complete_done. [Linux 7.2.11](https://github.com/gregkh/linux/blob/a2de78ee6ed8bf8cd99d177c74865a6e8c3cb6ea/net/core/dev.c#L6910-L6926) can reschedule a missed poll and return false. [NAPI requires successful completion before unmasking](https://docs.kernel.org/networking/napi.html#scheduling-and-irq-masking). Review that branch alongside the [unpaired spurious interrupt mask](../device/ps4-kernel/README.md) and zero-budget netpoll. PHY polling leaves both IRQ paths intact. This is a source-level defect candidate. No console access, boot, kernel build or driver change occurred in this review.
