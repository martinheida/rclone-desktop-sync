# Installation and lifecycle

Start with a **disposable new pair**. Never select an existing cloud archive, home directory, another application's live folder or a valuable project directory for the first run. Verify independent backups before eventual productive use.

## 1. Prerequisites

- Graphical Linux desktop, Bash and a running systemd **user** manager.
- Python >= 3.10, GNU core utilities (including readlink, date, install), util-linux flock, Zenity (question, extra button and save dialog), notify-send, xdg-open. xdg-user-dir is optional (used for a default export location).
- An rclone release that provides modern bisync with `--backup-dir1`, `--backup-dir2`, `--workdir`, `--check-access`, `--resync` and `--force`. The installer performs a capability check. The original notebook reported v1.76.1. An old distro package, such as the originally encountered v1.60.1, may not support required options. Verify using `rclone version` and `rclone bisync --help` and use the [official instructions](https://rclone.org/install/) for a compatible version. Inspect installation procedures before granting root privileges.
- A backend that supports rclone bisync and backup operations, sufficient storage space and reliable access. General support is not guaranteed. Read [limitations](https://rclone.org/bisync/#limitations).
- Live graphical session for interactive approvals. A headless host can use explicit CLI commands with care, but the desktop approval workflow is not a headless client.

For Mint/Ubuntu/Debian, package names are typically `rclone`, `util-linux`, `zenity`, `libnotify-bin`, `xdg-utils`, `python3` and optionally `xdg-user-dirs`. Install missing distribution packages with the appropriate package manager. Check rclone version after installation; the controller rejects missing backup flags. Other distributions need equivalent packages.

## 2. Install without activating

From repository root, as the normal desktop user:

```bash
bash install.sh
export PATH="$HOME/.local/bin:$PATH"
```

The installer checks dependencies, a compatible rclone interface, the user systemd instance and collisions. It copies the controller and configuration helper into `~/.local/lib/rclone-desktop-sync/`, creates command symlinks in `~/.local/bin/`, copies example JSON to `~/.config/rclone-desktop-sync/config.json` only if absent, and installs the two units. It reloads systemd and imports available graphical session variables. It **does not start or enable the timer, run a sync, open OAuth or create actual cloud directories**.

If you have the earlier personal script or another tool using `cloud-*` commands or the same unit names, this installer deliberately stops. It is not an in-place migration of that setup. See [Maintenance and migration](MAINTENANCE.md) rather than removing old files blindly.

## 3. Configure the remote and storage pair

Use rclone's own configuration tooling:

```bash
rclone config
rclone listremotes
```

For HiDrive, select the native HiDrive storage type, not an arbitrary other backend. On a desktop you can use browser-based OAuth if applicable. STRATO customer-account credentials can be different from the HiDrive file-user credentials; recover/reset the latter through the service if necessary. Do not upload the rclone configuration file, passwords, OAuth tokens or terminal output containing them. A renewed authorization does not necessarily revoke an earlier token; use the provider's actual revocation mechanism if secrets were exposed.

Edit the configuration with the endpoint names chosen above:

```bash
nano ~/.config/rclone-desktop-sync/config.json
```

```json
{
  "local": "~/cloud",
  "remote": "myremote:Cloud",
  "local_backup": "~/.local/share/cloud-backup",
  "remote_backup": "myremote:Cloud-Backup"
}
```

Replace `myremote` with an **already configured named remote**, including the exact provider-specific path prefix if necessary. For HiDrive that is often a user-specific directory beneath `users/`. The remote path must be a nonempty relative directory on that named remote; inline backends, root paths and dot segments are rejected. The remote backup path must use the same named remote and must not overlap the sync path. Local paths are absolute or home-relative and resolved through symlinks; local source and backup must not overlap, and protected application paths are rejected. Path validation cannot prove that a remote alias or server-side link is physically disjoint. Verify the true storage layout yourself. Do not redirect an existing named remote to another account/storage without a reviewed migration.

Check names using read-only commands:

```bash
rclone lsd myremote:
cloud-status
```

Adapt all example commands to your actual paths. The original unrelated online archive must remain outside the selected `Cloud` directory. Only those two sync roots are synchronized. The backup roots must remain independent.

### State identity

All four configured paths identify a profile. Moving either endpoint or either backup root switches to a different profile and requires a deliberate setup/recovery procedure; it must never be treated as an implicit resync. Keep the same rclone config, login environment and remote definition for terminal/systemd use. The project does not support arbitrary operation-altering Rclone environment overrides or filter changes.

## 4. Initialize a new empty pair

Choose brand-new test directories. Before adding the marker, inspect both sides and make sure no files are present. Do **not** reuse folders with an existing sync or backup. The following example matches the JSON above:

```bash
mkdir -p "$HOME/cloud"
rclone mkdir myremote:Cloud
ls -la "$HOME/cloud"
rclone lsf myremote:Cloud -R
```

If either shows existing files, stop and choose another pair. Only if both are empty, create the reserved **empty** marker on both sides. No existing marker should be overwritten:

```bash
( set -o noclobber; : > "$HOME/cloud/RCLONE_TEST" )
rclone copyto --ignore-existing "$HOME/cloud/RCLONE_TEST" myremote:Cloud/RCLONE_TEST
ls -la "$HOME/cloud"
rclone lsf myremote:Cloud -R
```

The controller checks recursively via `rclone lsjson` that both file listings consist of exactly one zero-byte file named `RCLONE_TEST`. It intentionally refuses populated pairs; the check ignores empty directories and relies on what the backend reports. It is not an atomic snapshot. Do not edit either directory while initializing.

```bash
cloud-sync-init --dry-run
cloud-log
```

If the preview is successful and every intended endpoint is correct:

```bash
cloud-sync-init --apply
cloud-sync
```

The preview uses rclone's explicit `--resync --dry-run`. Apply requires a successful preview, rechecks both trees and uses `--resync` once, only for this initial empty baseline. The controller records initialization and refuses repeated attempts, including an unsuccessful apply (inspect the logs/state instead). Never use resync as the default response to a sync failure. The controller uses its own profile work directory and never adopts an older bisync cache.

Do not remove the marker after initialization. The ordinary access check uses it on both sides; a missing marker must be treated as a reason to investigate, not to force.

## 5. Exercise the test pair

Follow the [manual verification checklist](TEST_PLAN.md#manual-integration-checklist). In particular test new files, deletion/backup both ways, modification/backup both ways, mass-deletion No, explicit Review and Yes, export preservation, offline reconnect and manual force. Use enough disposable files for the 10% guard to make sense.

Only once you have reviewed the outcomes should you enable the timer:

```bash
systemctl --user enable --now cloud-sync.timer
cloud-status
```

One-shot service status `inactive (dead)` between completed runs is normal. After graphical login, the timer schedules the first run after user-manager startup and thereafter five minutes after the service becomes inactive. It may retry sooner after an already elapsed startup deadline. Scheduling is not real-time. Pause with `cloud-pause`, resume with `cloud-resume`, or permanently disable via `systemctl --user disable --now cloud-sync.timer`. Timer stop alone does not interrupt a running service or direct terminal command.

## 6. Reboot verification

After logging back into the graphical desktop:

```bash
cloud-status
systemctl --user is-enabled cloud-sync.timer
systemctl --user list-timers cloud-sync.timer
journalctl --user -b -u cloud-sync.service --no-pager
```

Verify the timer waits and a successful run occurs. Then repeat a disposable mass-deletion prompt from the systemd service. This test remains open for the original setup, and needs to be performed on the public variant. Importing desktop variables once during installation is not proof they are available after every login. See [Troubleshooting](TROUBLESHOOTING.md).
