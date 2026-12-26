#!/usr/bin/env python3
"""Fresh installation smoke test with isolated HOME and mocked dependencies."""
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

def stub(folder, name, content):
    path = folder / name
    path.write_text("#!/bin/bash\nset -eu\n" + content)
    path.chmod(0o700)

if os.geteuid() == 0:
    raise SystemExit("Run installer tests as non-root, like a desktop installation.")

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    home = root/"home"
    bin_dir = root/"bin"
    home.mkdir()
    bin_dir.mkdir()
    system_calls = root/"systemctl.log"
    rclone_calls = root/"rclone.log"
    stub(bin_dir, "systemctl", """echo "$*" >> "$SYSTEM_CALLS"
if [[ "$1 $2" == "--user cat" ]]; then exit 1; fi
exit 0
""")
    stub(bin_dir, "rclone", """echo "$*" >> "$RCLONE_CALLS"
if [[ "$1 $2" == "bisync --help" ]]; then
    echo "--backup-dir1 --backup-dir2 --workdir --check-access --resync --force"
    exit 0
fi
echo "Unexpected rclone call" >&2
exit 1
""")
    for name in ("zenity", "notify-send", "xdg-open"):
        stub(bin_dir, name, 'exit 1\n')
    env = dict({k:v for k,v in os.environ.items() if not k.startswith("RCLONE_")}, HOME=str(home), PATH=f"{bin_dir}:{pathlib.Path(sys.executable).parent}:/usr/bin:/bin",
               SYSTEM_CALLS=str(system_calls), RCLONE_CALLS=str(rclone_calls), DISPLAY=":mock")
    res = subprocess.run(["bash", str(ROOT/"install.sh")], env=env, text=True, capture_output=True)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "NOT enabled" in res.stdout
    assert "PATH" in res.stdout
    assert rclone_calls.read_text().splitlines() == ["bisync --help"]
    commands = system_calls.read_text().splitlines()
    assert "--user daemon-reload" in commands
    assert not any(" enable " in c or " start " in c for c in commands)
    config = home/".config/rclone-desktop-sync/config.json"
    assert config.exists() and config.stat().st_mode & 0o077 == 0
    assert (home/".config/systemd/user/cloud-sync.timer").exists()
    assert (home/".local/bin/cloud-init").resolve() == home/".local/lib/rclone-desktop-sync/cloud-sync.sh"
    assert (home/".local/bin/cloud-review").resolve() == home/".local/lib/rclone-desktop-sync/cloud-sync.sh"
    assert not (home/"cloud").exists()
    print("PASS installer writes config, commands and units, not data or activation; reports missing PATH")

    prior = config.read_bytes()
    res = subprocess.run(["bash", str(ROOT/"install.sh")], env=env, text=True, capture_output=True)
    assert res.returncode != 0 and config.read_bytes() == prior
    assert "Existing" in res.stderr
    print("PASS reinstall refuses collision and preserves configuration")
