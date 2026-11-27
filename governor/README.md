# Governor and lease

The governor reads ps4_fan and k10temp through hwmon names, records memory and GPU-memory counters, and issues an atomic lease tied to the boot ID and monotonic clock. The runtime must validate a fresh lease before every submission. Level 3 and level 4 refuse GPU work. Missing sensor readings refuse work immediately and latch the pause after the sensor-loss threshold. A reported GPU reset latches a pause until an operator starts a new governor after investigating the reset.

The provisional thresholds come from capacity report 10 section 10. Level 1 caps prefill chunks; level 2 requests short idle gaps between submissions. Clients must consume these action fields. A lease alone does not implement scheduling or observe GPU errors: callers must feed runtime reset reports into the policy and abort a qualification run on any unexpected reset.

The governor never changes fan controls, boot arguments, services or clocks. Sensor offsets default to zero until the unit is calibrated. A unit with missing sensors cannot qualify unattended operation.

## Unknowns and proposed defaults

Console thresholds, sensor offsets and fan authority await per-unit thermal qualification. Tests exercise synthetic policy inputs and fake sysfs; they do not qualify PS4 thermal behavior.
