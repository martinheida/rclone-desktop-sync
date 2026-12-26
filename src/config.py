#!/usr/bin/env python3
"""Read trusted local data (not executable shell code) and validate path layout."""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

KEYS = ("local", "remote", "local_backup", "remote_backup")
HOME = pathlib.Path.home().resolve()
CONFIG = HOME / ".config/rclone-desktop-sync/config.json"
STATE = HOME / ".local/state/rclone-desktop-sync"

def overlaps(left, right):
    return left == right or left in right.parents or right in left.parents

def local_path(value):
    p = pathlib.Path(value).expanduser()
    if not p.is_absolute():
        raise ValueError("Local paths must be absolute or start with ~/")
    p = p.resolve()
    if p == HOME or p in HOME.parents or p == pathlib.Path("/"):
        raise ValueError("Do not synchronize or use the home directory or its ancestors as a backup root.")
    protected = [STATE, CONFIG.parent, HOME / ".config/rclone",
                 HOME / ".local/lib/rclone-desktop-sync", HOME / ".config/systemd/user",
                 HOME / ".local/bin"]
    if any(overlaps(p, q.resolve()) for q in protected):
        raise ValueError("Local paths must not overlap application or rclone configuration/state.")
    return p

def remote_path(value):
    match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9_. -]*):([^:]+)", value)
    if not match:
        raise ValueError("Use a named rclone remote and nonempty subdirectory (not an inline backend).")
    name, path = match.groups()
    if any(part in ("", ".", "..") for part in path.split("/")) or "\\" in path:
        raise ValueError("Use nonempty, relative, slash-separated remote paths without dot segments.")
    return name, pathlib.PurePosixPath(path.casefold())

def read_config():
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != set(KEYS):
        raise ValueError("Configuration must contain exactly: " + ", ".join(KEYS))
    for value in data.values():
        if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ValueError("Each configuration value must be a nonempty string without control characters.")
    local = local_path(data["local"])
    local_backup = local_path(data["local_backup"])
    if overlaps(local, local_backup):
        raise ValueError("Local source and backup directories must not overlap.")
    remote_name, remote = remote_path(data["remote"])
    backup_name, remote_backup = remote_path(data["remote_backup"])
    if remote_name != backup_name:
        raise ValueError("Remote backup must use the same named rclone remote.")
    if overlaps(remote, remote_backup):
        raise ValueError("Remote source and backup directories must not overlap.")
    values = (str(local), data["remote"], str(local_backup), data["remote_backup"])
    # All four paths identify this profile. Changing a backup path also requires
    # a deliberate new configuration/recovery decision, not an implicit resync.
    profile = hashlib.sha256(json.dumps(values, ensure_ascii=True).encode()).hexdigest()[:32]
    return values, profile

def check_rclone():
    help_text = subprocess.check_output(["rclone", "bisync", "--help"], text=True, stderr=subprocess.STDOUT)
    needed = ["--backup-dir1", "--backup-dir2", "--workdir", "--check-access", "--resync", "--force"]
    missing = [flag for flag in needed if flag not in help_text]
    if missing:
        raise ValueError("Your rclone bisync is too old or incompatible. Missing: " + ", ".join(missing)
                         + ". Use a current official rclone release; see the installation guide.")

if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--check-rclone"]:
            check_rclone()
        elif not sys.argv[1:]:
            values, profile = read_config()
            print(*values, profile, sep="\n")
        else:
            raise ValueError("Unknown configuration-helper option")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as err:
        print(f"Configuration/preflight error: {err}", file=sys.stderr)
        sys.exit(2)
