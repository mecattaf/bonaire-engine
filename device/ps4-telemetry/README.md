# Live-kernel fan telemetry backport

The supervised original CUH-1003A runs Linux `6.15.4-crashnt-2`. Its existing
kernel exports the ICC API but did not ship a fan hwmon driver. These inputs
build the initial native `ps4-fan` driver as a module for that running kernel.
They do not change the boot image or install a background fan controller.

`kernel.nix` pins nixpkgs and the feeRnt kernel source. `live-kernel.config`
was extracted from the running kernel; module versioning and signatures are
disabled in that kernel. The source-only backport retains the two new files
from rmux patch cffa82383c66063cfdfeed63e368004da2e92d3c; see `NOTICE` for
the source repository, revision and license. Its original Makefile hunk is
replaced by the explicit `obj-m` addition in the derivation. Probe only
registers hwmon: it does not write the fan threshold or PID configuration.

Build on compute, checking `/nix` has at least 25 GB free first:

```sh
nix build --impure --file device/ps4-telemetry/kernel.nix modules --out-link /tmp/ps4-fan-kernel
```

The `modules` output contains
`lib/modules/6.15.4-crashnt-2/kernel/drivers/ps4/ps4-fan.ko`.
For the recorded live load, vermagic exactly matched
`6.15.4-crashnt-2 SMP preempt mod_unload`; all 13 imports were checked against
the running kernel's exports. Normal `insmod` succeeded, without force or
reboot. The build used pinned Nix GCC 15; the running kernel identifies GCC
11.4. No compiler equivalence or suitability for another kernel is assumed.

The observed hwmon device was `ps4_fan`; its actual `temp1_crit` was 80000.
No thermal target, PWM or factory PID setting was changed. Bonaire's existing
governor reads that native hwmon device and k10temp and continues to reject
missing/mismatched telemetry. Do not copy this module to a different kernel.
