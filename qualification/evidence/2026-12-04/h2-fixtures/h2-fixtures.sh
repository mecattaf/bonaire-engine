#!/bin/sh
# Only these three stdlib governor-fixture methods are selected. No DRM test.
set -eu
H2_PREFIX=/var/lib/bonaire-versions/a3a4b3b25dec/bonaire
H2_HOST_CHECK=/nix/store/i68ffirkbqx6jni45barn0sfs4zlqyvg-ps4-host-check/bin/ps4-host-check
H2_PYTHON=/nix/store/rgnappqqc5vbq60gza5fflyk84sylwl6-python3-3.14.6/bin/python3
# This interpreter is the exact runtimeInputs Python of the pinned host checker.
test "$(readlink -f "$(command -v ps4-host-check)")" = "$H2_HOST_CHECK"
test -x "$H2_PYTHON"
"$H2_PYTHON" --version
printf '%s  %s\n' \
  '614ff349491180fabd126a190fb01ab7ac022997b4a9295b9d06a706e6aa7c3d' "$H2_PREFIX/bin/bonaire-diag" \
  '44c7544c07c8893b77683ce24d935ef845c652d06d26043f4236c51309af6d82' "$H2_PREFIX/bin/bonaire-governor" \
  'a0cdadf41dec08b708a7643eeaabba75fa37cc5a5930669d787a60a20403f8da' "$H2_PREFIX/source.tar" \
  | sha256sum --check --strict
H2_FIXTURE_DIR=$(mktemp -d /tmp/bonaire-h2-fixtures.XXXXXX)
printf 'H2_FIXTURE_DIR=%s\n' "$H2_FIXTURE_DIR"
tar --extract --file "$H2_PREFIX/source.tar" --directory "$H2_FIXTURE_DIR" \
  --no-same-owner --no-same-permissions tests/test_diag.py bench/results.py
printf '%s  %s\n' \
  '8bfc43e7f692513f15a6958121340ed2ad5f92dc3a1de4e7efbbd88e56237069' "$H2_FIXTURE_DIR/tests/test_diag.py" \
  'ce47a7b408128588f445bffd90d685dd46f05323a6b285824ff42c942a06ec92' "$H2_FIXTURE_DIR/bench/results.py" \
  | sha256sum --check --strict
cd "$H2_FIXTURE_DIR/tests"
/home/tom/.local/bin/runtime-test -- env \
  PYTHONDONTWRITEBYTECODE=1 \
  BONAIRE_DIAG="$H2_PREFIX/bin/bonaire-diag" \
  BONAIRE_GOVERNOR="$H2_PREFIX/bin/bonaire-governor" \
  BONAIRE_EMULATOR= \
  "$H2_PYTHON" -m unittest -v \
  test_diag.DiagnosticIntegration.test_governor_fake_sysfs_and_explicit_revocation \
  test_diag.DiagnosticIntegration.test_only_one_governor_can_issue_a_lease \
  test_diag.DiagnosticIntegration.test_failed_start_revokes_a_predecessor_lease
printf 'H2_GOVERNOR_FIXTURES_PASS=3\n'
