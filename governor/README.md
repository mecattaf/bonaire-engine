# Governor and lease

The governor reads ps4_fan and k10temp through hwmon names, records memory and GPU-memory counters, and issues an atomic lease tied to the boot ID and monotonic clock. The runtime must validate a fresh lease before every submission. Level 3 and level 4 refuse GPU work. Missing sensor readings refuse work immediately and latch the pause after the sensor-loss threshold. A reported GPU reset latches a pause until an operator starts a new governor after investigating the reset.

One governor owns a lease path at a time through the native `flock` lock on
`<lease>.lock`. A second process exits before opening its telemetry output
or changing the first lease. The stable empty lock file is retained; the OS
releases ownership when the producer exits. Do not remove the lock file while
a governor may be running. This is an ownership lock, not a process registry.

The provisional thresholds come from capacity report 10 section 10. Level 1 caps prefill chunks; level 2 requests short idle gaps between submissions. Clients must consume these action fields. A lease alone does not implement scheduling or observe GPU errors: callers must feed runtime reset reports into the policy and abort a qualification run on any unexpected reset.

The governor never changes fan controls, boot arguments, services or clocks.
It also reads `ps4_fan/temp1_crit`: on this driver that field is the firmware's
fan target, **not a shutdown limit**. The observed target must match the
operator's recorded `--setpoint` (40–85 C); a missing, invalid or changed
target latches level 4 and exits with submissions revoked. Investigate the
change before starting another governor. There is no fan-RPM input, so valid
temperature readings and a target do not prove that the fan rotates or that
air can leave an enclosure. Those checks belong to attended qualification.

Each telemetry row records the observed fan target and is flushed to disk
before the corresponding lease is renewed. Sensor offsets default to zero
until the unit is calibrated. A unit with missing sensors cannot qualify
unattended operation. The existing relative temperature thresholds remain
provisional per-unit operating policy, not manufacturer silicon limits.

## Unknowns and proposed defaults

Console thresholds, sensor offsets and fan authority await per-unit thermal qualification. Tests exercise synthetic policy inputs and fake sysfs; they do not qualify PS4 thermal behavior.
