"""Guard contract tests using a recording bwrap shim, never a live compositor."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / 'tools/runtime-test'


class GuardTests(unittest.TestCase):
    def test_vendored_source_matches_declared_pin(self):
        pin = json.loads((ROOT / 'docs/recovery/runtime-test.json').read_text())
        self.assertEqual(hashlib.sha256(GUARD.read_bytes()).hexdigest(), pin['sha256'])
        self.assertFalse(pin['unsafe_fallback'])

    def test_private_runtime_namespaces_and_socket_environment_are_requested(self):
        with tempfile.TemporaryDirectory(prefix='bonaire-guard-') as td:
            root = Path(td)
            shim = root / 'bwrap'
            captured = root / 'arguments'
            shim.write_text('#!' + shutil.which('sh') + '\nprintf "%s\\0" "$@" > "$BONAIRE_CAPTURE"\n')
            shim.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], BONAIRE_CAPTURE=str(captured))
            subprocess.run(['bash', str(GUARD), '--', 'true'], env=env, check=True)
            args = captured.read_bytes().decode().rstrip('\0').split('\0')
            for flag in ('--unshare-user', '--unshare-pid', '--unshare-ipc', '--die-with-parent'):
                self.assertIn(flag, args)
            self.assertIn(['--tmpfs', '/run/user'], [args[i:i+2] for i in range(len(args)-1)])
            for variable in ('DBUS_SESSION_BUS_ADDRESS', 'WAYLAND_DISPLAY', 'DISPLAY', 'SSH_AUTH_SOCK', 'DOMICILE_SOCK'):
                self.assertIn(['--unsetenv', variable], [args[i:i+2] for i in range(len(args)-1)])
            self.assertEqual(args[-2:], ['--', 'true'])

    def test_invalid_render_path_and_conflicting_gpu_modes_fail_closed(self):
        for args in (['--allow-render', '/tmp/renderD128', '--', 'true'],
                     ['--allow-render', '/dev/dri/renderD128', '--allow-gpu', '/dev/dri/renderD128', '--', 'true']):
            result = subprocess.run(['bash', str(GUARD), *args], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('runtime-test:', result.stderr)

    @unittest.skipUnless(os.environ.get('BONAIRE_GUARD_INTEGRATION') == '1', 'explicit private-namespace integration check')
    def test_actual_private_namespace(self):
        result = subprocess.run(['bash', str(GUARD), '--', 'sh', '-c',
            'test -z "${DBUS_SESSION_BUS_ADDRESS+x}" && test -z "${SSH_AUTH_SOCK+x}" && test "$(stat -c %a "$XDG_RUNTIME_DIR")" = 700'],
            check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
