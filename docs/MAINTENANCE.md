# Maintenance, update, rollback and migration

This first public release provides a **fresh installer**, not an automatic updater or uninstaller. It intentionally refuses existing commands and units, including the original personal implementation. Do not reuse a prior profile's rclone listings silently.

## Examine the current state

```bash
cloud-status
cloud-log
systemctl --user cat cloud-sync.service cloud-sync.timer
journalctl --user -u cloud-sync.service -n 100 --no-pager
```

The controller reports the active profile dir in cloud-status. The rclone listings under that profile's bisync workdir are needed to distinguish file additions/changes/deletions. Retain them. It is not safe to delete/recreate listings or remove initialization sentinels as an automatic repair.

## Review a code update to the public controller

For an **existing public installation only**, first examine changes, run the tests, make an independent backup, stop scheduling, and wait for any active sync, manual command or review dialog to finish:

```bash
cloud-pause
systemctl --user status cloud-sync.service --no-pager
```

Do not kill a transfer simply to apply an update. Check that the existing installation really is under `~/.local/lib/rclone-desktop-sync`, and that its symlinks, JSON config and units match this project. Save a separate copy of the old lib files, JSON config and profile state to a location outside the sync roots **while idle**. When the review confirms that a new script is compatible with the same state and paths, use an exclusive flock on `~/.local/state/rclone-desktop-sync/sync.lock` for the whole replacement of the two code files; keep the old copies if needed for rollback. Wait for any manual commands and do not start others during maintenance. Do not automatically replace user customization. Changed systemd units require `systemctl --user daemon-reload`. Test with a preview and disposable files before restarting scheduling.

A rollback of code does not roll back synchronized data. Restoring old listings after subsequent changes can misinterpret deletions. Inspect the live file sets and independent backups before any recovery.

## Earlier private implementation or a different sync tool

The original project used hardcoded paths, a script at `~/.local/bin/cloud-sync.sh`, units named cloud-sync.service/timer, and rclone's earlier default bisync state. This package is **not** a drop-in update for that setup, even if paths happen to match. A longtime user can keep the earlier working system; uploading this repository does not require installing it. A safe migration needs a separate reviewed process: stop all old scheduling, wait for jobs, preserve both trees, backups, logs, configuration and listings, and plan a new pair or a specialist-reviewed state migration. This public version refuses populated initialization instead of attempting a risky conversion. Never run two bisync controllers against one pair.

## Disable and remove (manual, inspect paths first)

```bash
systemctl --user disable --now cloud-sync.timer
systemctl --user status cloud-sync.service --no-pager
```

Wait until **all** service and manual runs complete. Inspect the paths and links from the public installation. Only then remove the exact controller symlinks and exact two user unit files belonging to this project, and the code directory if desired; reload user systemd. Do not delete the cloud root, backup dirs, rclone config, profile state or exported reports as part of uninstallation. These may contain the only recoverable copy of a file and remain available for investigation. No bulk deletion command is provided.

## Retention and restoring files

This project has no automatic rotation policy. Check local disk space, remote quota, and growth of backup roots. If purging older backup copies, verify independent backups and choose exact paths manually. To restore a file, pause the timer and wait until idle, inspect both current versions plus the dated backup, choose which version to recover and copy it carefully to a new name or reviewed target. Resume with an ordinary preview/sync only after validating the result. If prior state is missing, use the rclone manual and seek advice before any resync.
