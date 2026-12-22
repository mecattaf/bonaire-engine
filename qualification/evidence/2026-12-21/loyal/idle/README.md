# Bounded C7 rehearsal on Strix

**Simulated.** The pinned governor read regular fixture files in an isolated runtime on strix-coordinator. Nobody contacted a console, altered firmware, changed a fan setting or wrote a live lease. The three diagnostics passed, including explicit final revocation, conflict with an existing governor and failed-start revocation. A separate bounded run produced this [synthetic CSV](telemetry.csv) and [offline summary](idle.json). The governor returned zero with empty stderr. Its final fixture lease was level four. No lease is distributed.

The 301 samples spanned 301.269 seconds. The longest interval was 1.255 seconds. Both fixture channels are constant by construction. In a real recording, investigate sensor behavior and interruptions independently. Nothing here evaluates cooling or authorizes H2.

## Reproduction on compute

Use the [C7 drop](../../../../../releases/lab-preview-original-2013-2026-12-04.json) and a fresh private scratch tree with the checkout in `src` and the two verified C7 binaries in the adjacent `pups/c7` directory. The command below ran from `src` under the private runtime wrapper. All writes below are confined to the new fixture directory. The numeric temperatures in the fixture are arbitrary test inputs. See [the checker](../../../../pups_check/README.md#bounded-idle-record).

```sh
set -eu
umask 077
export BONAIRE_DIAG="$PWD/../pups/c7/bonaire-diag" BONAIRE_GOVERNOR="$PWD/../pups/c7/bonaire-governor" BONAIRE_EMULATOR=
sha256sum --strict -c <<'END'
614ff349491180fabd126a190fb01ab7ac022997b4a9295b9d06a706e6aa7c3d  ../pups/c7/bonaire-diag
44c7544c07c8893b77683ce24d935ef845c652d06d26043f4236c51309af6d82  ../pups/c7/bonaire-governor
8bfc43e7f692513f15a6958121340ed2ad5f92dc3a1de4e7efbbd88e56237069  tests/test_diag.py
ce47a7b408128588f445bffd90d685dd46f05323a6b285824ff42c942a06ec92  bench/results.py
END
cd tests
python3 -B -m unittest -v test_diag.DiagnosticIntegration.test_governor_fake_sysfs_and_explicit_revocation test_diag.DiagnosticIntegration.test_only_one_governor_can_issue_a_lease test_diag.DiagnosticIntegration.test_failed_start_revokes_a_predecessor_lease
python3 -B - <<'PY'
from test_diag import governor_fixture,governor_command
from pathlib import Path
import subprocess
root=Path('../../pups/c7/simulation').resolve()
root.mkdir(mode=0o700)
governor_fixture(root)
(root/'sys/class/hwmon/hwmon0/temp1_crit').write_text('80000\n')
(root/'proc/meminfo').write_text('MemAvailable: 5767168 kB\n')
(root/'proc/sys/kernel/random/boot_id').write_text('eeeeeeee-ffff-0000-1111-222222222222\n')
run=subprocess.run(governor_command(root,root/'telemetry.csv','--setpoint','80','--samples','301'),capture_output=True)
(root/'status').write_text(f'{run.returncode}\n')
(root/'stderr').write_bytes(run.stderr)
(root/'boot_id').write_bytes((root/'proc/sys/kernel/random/boot_id').read_bytes())
print(run.returncode,run.stderr,(root/'lease').read_text())
run.check_returncode()
PY
cd ..
python3 -B qualification/pups_check/idle.py ../pups/c7/simulation
```
