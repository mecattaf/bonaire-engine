# What 82 °C meant on the original PS4

**The recorded governor level would have limited today’s trials first.** In [the December 4 log](../qualification/evidence/2026-12-04/live-linux-9b/governor-complete.csv), the governor switched to level 1 at 79.5 °C, **52.15 seconds before the first reading at or above 82 °C**. Every subsequent climb through 82 began at level 1. The [Pups CPU](../engines/loyal/pups/runtime.h) and [storage](../engines/loyal/storage/trial.c) trials both require level zero and both raw readings strictly below 82. Changing only that temperature test would have given no extra operating time on this trace.

82 °C is a conservative engineering choice. The [general governor](../governor/governor.c) with the observed 80 °C fan target has a different purpose. A continuous minute at or above 77 °C can trigger level 1. After ten minutes of observation, a rise exceeding 1 °C/min can also trigger it. A continuous minute at or above 82 can trigger level 2. At 85 it immediately latches level 3. No level 2 appeared here. These values establish no Sony silicon limit.

![Recorded PS4 and K10 temperatures with the three observed VRAM windows and detail around the final 85 degree sample](../qualification/evidence/2026-12-21/loyal/thermal/trace.svg)

## What the recording supports

The [one physical session](../qualification/evidence/2026-12-04/live-linux-9b/README.md) ran Qwen3.5 9B on the GPU. Its 1,514 samples cover 1,574.98 seconds. Intervals ranged from 1.032 to 1.063 seconds. The calculations use each monotonic timestamp and the hotter raw reading. The sensors differed by up to 1.25 °C. Their readings cannot establish fan speed, the temperature of other components or two independent measurements of the same heat source.

| Receipt and CSV lines | Load / prefill / decode in seconds | First / peak °C | Net rise over first minute, °C/min | Fastest rise over two intervals, °C/s |
|---|---:|---:|---:|---:|
| [8 outputs](../qualification/evidence/2026-12-04/live-linux-9b/takeover-20261204-qwen9b-first/run.json), 157–392 | 241.90 / 2.42 / 0.28 | 72.75 / 83.00 | 1.99 | 1.555 |
| [256 outputs](../qualification/evidence/2026-12-04/live-linux-9b/takeover-20261204-qwen9b-generation/run.json), 474–715 | 239.36 / 2.37 / 10.29 | 80.25 / 84.50 | 0.25 | 1.446 |
| [3,900 requested prompt positions](../qualification/evidence/2026-12-04/live-linux-9b/takeover-20261204-qwen9b-4k/run.json), 784–1031 | 239.27 / 18.26 / 0 | 78.625 / 85.00 | 1.37 | 1.259 |

The [9B plan](operations/live-linux-9b.md) placed 896 MiB of weights in VRAM. Three contiguous intervals with VRAM use at least that large match the run order. Each interval's sampled span agrees with the corresponding receipt's total within two sample intervals. The shades are approximate residency windows, including loading and verification. The per-step logs lack absolute timestamps. They cannot assign a particular sample to a specific token or separate the thermal contributions of loading, GPU work, baseline activity and the unresolved interrupt issue.

The three sampled spans at or above 82 were **1.04, 12.49 and 18.70 seconds**, from first to last qualifying observation. On the final climb, the clock ran **16.62 seconds** from the first observed crossing to 85. The process stopped after 458 committed prompt positions, with zero output and status 40. The hotter reading first fell below 82, 80 and 78 after 3.11, 17.69 and 52.04 seconds respectively. **It never fell below 72 in the remaining 503.70 seconds.** Its minimum was 77.25. Level 3 remained in effect through the last sample. The governor revoked the lease when its process exited. These observations cover powered-on recovery. They give no estimate of cooling time with the console off.

## Two offline warnings worth comparing

1. **Time spent warm.** While still at level zero, mark the first sample after 45 continuous observed seconds at or above 77. This reserves the last quarter of the governor's minute for reviewing whether to start another unit of work. Lines 266 and 273 began short warm spells that ended without an alert. The spell beginning at line 283 produced a single warning at line 327, **14.59 seconds before level 1**. A future paired trial could compare finishing the current bounded unit and deferring the next one against the existing baseline. No performance or thermal benefit was measured by replay.
2. **Fast rise.** For a reading from 80 up to but excluding 82, flag a rise of at least one degree since the preceding sample if repeating that rise once would reach 82. One degree matches the coarse PS4 sensor's displayed step. The forecast uses the hotter raw value at each sample. All four alerts occurred at level 1, when the current Pups trials would already refuse work.

| One-sample forecast evaluated on the old trace | Correct alerts | False alerts | Missed crossings |
|---|---:|---:|---:|
| Reading at least 81, still below 82 | 3 | 35 | 0 |
| Fast rise | 3 | 1 | 0 |
| Require two consecutive fast-rise alerts | 0 | 0 | 3 |

The [replay results](../qualification/evidence/2026-12-21/loyal/thermal/summary.json) count alerts per eligible sample, including repeated alerts during a plateau. The next sample must reach 82 for a hit. Lines 390, 704 and 1014 preceded crossings by just 1.038–1.043 seconds. Line 510 was a false alert. These are exploratory rules chosen after inspecting one series, with no independent validation. Sensor refresh, sampling delay and blocked NFS reads could consume that short lead. Neither rule issues or alters a lease, stops a process or modifies a fan, clock or temperature threshold.

## How to measure useful work per cold cycle

* Start with [attended admission](PUPS-ADMISSION.md), unchanged settings, recorded placement and inlet temperature. Record the power transition, fresh boot ID, both initial temperatures, idle slope, first level change and idle IRQ evidence. Include failed starts and rejected jobs.
* With clocks aligned to that boot, log model open, load complete, prompt, each prediction, verified job completion, first warning, first disqualifying sample, drain and physical power-off. Record cache state, [actual traffic](PUPS-PROBE.md), input identity, output correctness and partial work separately. A short successful prediction establishes only that probe.
* Report accepted jobs per confirmed off-to-off cycle, accepted jobs per total elapsed hour including boot and shutdown, and useful output tokens per admitted compute second. Compare repeated matched jobs at equal prompt, correctness and output budgets. Preserve failures and unfinished cycles separately. Neither fewer warnings nor a longer run alone demonstrates more useful work.

For a new offline CSV, run `python3 references/loyal_thermal.py governor.csv` in the isolated compute checkout. The parser expects the original columns and an 80 °C target. Gaps outside 0.5–1.5 seconds break continuity. The forecast scores only observations below 82 with two prior intervals and one following interval in that cadence band. With no filename the script reproduces the pinned archive summary. `--svg` emits the plot. [Eight tests](../tests/test_loyal_thermal.py) cover replay, adverse input, gaps and plot reproduction. No inference readiness or console result follows from these checks.
