# Verified C7 H2 fixture recipe

Run [`h2-fixtures.sh`](h2-fixtures.sh) as the console's unprivileged `tom` user after the guide's
full C7 archive/107-entry manifest verification and versioned installation.
The script is the complete, tested command sequence, not a fragment to source.
Its prefix is `/var/lib/bonaire-versions/a3a4b3b25dec/bonaire`; if the operator
has retained another verified prefix, substitute that exact prefix consistently.
The expected binary/source hashes still must match C7.

Python is not assumed to be on PATH. The pinned image references
`/nix/store/i68ffirkbqx6jni45barn0sfs4zlqyvg-ps4-host-check`; its installed
wrapper explicitly prepends the Python runtimeInput
`/nix/store/rgnappqqc5vbq60gza5fflyk84sylwl6-python3-3.14.6/bin` and the package's
native Nix references confirm that dependency. The recipe checks that the
currently selected host-check resolves to that exact package, then uses its
absolute `python3`. The real guest reports Python 3.14.6.

The fixture step extracts exactly two hash-checked files from verified embedded
C7 `source.tar` into a fresh user-owned `/tmp` directory. Only these stdlib
unittest methods run, through the on-target runtime-test wrapper:

- `test_governor_fake_sysfs_and_explicit_revocation`
- `test_only_one_governor_can_issue_a_lease`
- `test_failed_start_revokes_a_predecessor_lease`

They passed 3/3 in 0.087 seconds against the exact C7 governor binary inside a
fresh VM boot of the actual pinned Nix USB image. The full VM root/fleet proof
passed in 19.83 seconds; zero failed units remained afterward. VM has no NIC,
DRM device, PS4 GPU or physical PS4 firmware. Its synthetic helper exists only
in a temporary test initramfs and private qcow2 overlay; image and host binaries
were not modified. No Nix build or physical-console operation occurred.

These three tests cover fake sensor/fan-target handling, normal revocation,
exclusive producer ownership and revocation when startup fails. They do not
replace the compiled governor policy suite. Stale/future/foreign-boot lease,
NaN and other unit policy results remain a prerequisite from the exact-drop
host evidence in `releases/lab-preview-original-2013-2026-12-04.json`.
Do not run the whole test module or any other diagnostic method on the console
as a shortcut. Keep synthetic results distinct from real fan/thermal evidence.

## Source-reviewed H1 trace command

After identifying plausible sensors, observing airflow and recording the
actual setpoint, the existing native option can bound the initial idle trace:

```sh
/home/tom/.local/bin/runtime-test -- \
  /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/bin/bonaire-governor \
  --lease /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/qualification/H1-UTC.lease \
  --telemetry /var/lib/bonaire-versions/a3a4b3b25dec/bonaire/qualification/H1-UTC.telemetry.csv \
  --setpoint OBSERVED_SETPOINT_C --samples 301
```

Replace UTC and setpoint, preserve prior paths and inspect exit status/raw CSV.
Require 301 successful samples and a recorded first-to-last monotonic span of
at least 300 seconds, alongside the existing physical and thermal criteria.
The first sample is immediate; 300 samples would give only 299 nominal gaps.
The bounded process revokes its lease at exit, so H2 must start a fresh continuous
governor with a new telemetry file and its intended absolute submission lease.
This H1 snippet was source-reviewed only; no timed real-sensor trace was run.

## Evidence and reproduction

`receipt.json` binds the exact C7 archive/source, selected methods, interpreter,
standalone recipe and raw VM evidence. `vm-receipt.json` is the unchanged
existing runner's result; `serial.log` retains its actual output, including
all 107 archive-manifest checks, the three method names, their pass result
and the final zero-failed-unit check. All files are bound by `SHA256SUMS`.

`ps4-host-check-wrapper.txt` and `host-check-references.txt` preserve the native
installed-wrapper and Nix-reference evidence used to identify Python. The
source package is [the pinned dotfiles host checker](https://github.com/mecattaf/dotfiles/blob/326941685e1fb58938da82341ca357afdb8fc2a7/pkgs/ps4-host-check/default.nix).

`prepare_vm.py` is the exact lane-local generator used for this experiment.
It copies the unchanged inspected dotfiles VM runner, inserts the full fixture
recipe before its final success markers, and carries the verified public C7
archive inside the temporary synthetic proof payload. It relies on the paths
recorded in the script and raw receipt; those are experiment paths, not new
production dependencies. Reproduce with the pinned dotfiles source/image and
public [C7 drop](https://github.com/mecattaf/bonaire-engine/releases/tag/lab-preview-original-2013-2026-12-04),
using fresh private lane/output paths. The original source runner and base
proof hashes are recorded in `receipt.json`. No synthetic helper is deployed
to a console or retained in either production image.
