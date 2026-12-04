import base64,pathlib,shutil,textwrap
root=pathlib.Path('/tmp/bonaire-h2-fixture-proof-dec04')
archive=pathlib.Path('/tmp/bonaire-console-a3a4b3b25dec.tar.zst')
source=pathlib.Path('/tmp/ps4-arrival-build-dec04/tests/ps4-boot')
shutil.copyfile(source/'run.py',root/'run.py')
proof=(source/'proof.sh').read_text()
needle="printf 'PS4_VM_RELEASE=%s\\n'"
assert proof.count(needle)==1
setup='''phase=install-verified-c7-drop
base64 --decode > /tmp/bonaire-console-a3a4b3b25dec.tar.zst <<'C7_ARCHIVE_BASE64'
'''+textwrap.fill(base64.b64encode(archive.read_bytes()).decode(),76)+'''
C7_ARCHIVE_BASE64
printf '%s  %s\\n' bb48c9d06c8df34201070c908f32c06e6ac8ad0eccae13b6844a31a547a1c786 /tmp/bonaire-console-a3a4b3b25dec.tar.zst | sha256sum --check --strict
install -d -m 0755 /var/lib/bonaire-versions
mkdir -m 0755 /var/lib/bonaire-versions/a3a4b3b25dec
tar --zstd --extract --file /tmp/bonaire-console-a3a4b3b25dec.tar.zst --directory /var/lib/bonaire-versions/a3a4b3b25dec --no-same-owner --no-same-permissions
(cd /var/lib/bonaire-versions/a3a4b3b25dec/bonaire; test "$(wc -l < SHA256SUMS)" -eq 107; sha256sum --check --strict SHA256SUMS)
cat > /tmp/h2-fixtures.sh <<'H2_EXACT_COMMANDS'
'''+(root/'h2-fixtures.sh').read_text()+'''H2_EXACT_COMMANDS
chmod 0755 /tmp/h2-fixtures.sh
phase=unprivileged-h2-governor-fixtures
runuser -u tom -- env PATH=/etc/profiles/per-user/tom/bin:/run/current-system/sw/bin /run/current-system/sw/bin/bash /tmp/h2-fixtures.sh
phase=post-fixture-failed-unit-check
systemctl --failed --no-pager --plain
test "$(systemctl --failed --no-legend --plain | wc -l)" -eq 0
'''
(root/'proof.sh').write_text(proof.replace(needle,setup+needle))
