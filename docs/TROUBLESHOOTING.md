# Troubleshooting

## "cloud-status: command not found"

This happened on the original Mint notebook after the installer succeeded: `~/.local/bin` was not in the current shell's PATH.

```bash
ls -l ~/.local/bin/cloud-*
export PATH="$HOME/.local/bin:$PATH"
cloud-status
```

If needed, add the following line once in the appropriate startup file for your shell (e.g. `~/.bashrc` for interactive Bash):

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Do not blindly append duplicate definitions. New login shells can also read a distribution-specific profile. Alternatively use `~/.local/bin/cloud-status` directly. If commands are missing from disk, inspect installer output and collision checks.

## Installer: "Command already in PATH: cloud-init"

The 0.1.0 public preview used an unfortunate command name: Ubuntu and many cloud images already include the unrelated system provisioning utility `cloud-init`. The installer correctly refused to shadow it. Use 0.1.1 or later, where the controller's initialization command is `cloud-sync-init`. Do **not** remove, disable, or modify the operating-system utility. Real conflicts with the new project command names still stop installation.

## Login fails / no remote

Check `rclone listremotes` and `rclone lsd myremote:`. STRATO customer-account credentials and HiDrive file-user credentials may differ. Use official provider password recovery if necessary. With desktop OAuth, browser authorization generally uses the auto-configuration flow. Do not paste rclone.conf, tokens, browser authentication URLs, or secret environment values into an issue/AI chat. If exposed, revoke with the provider; a new token does not necessarily invalidate an old refresh token.

## Missing modern backup options

Check `rclone version` and `rclone bisync --help`. The original distro package was too old. The fresh installer intentionally refuses an incompatible interface. Upgrade using the official instructions at https://rclone.org/install/ after reviewing the commands. Do not just remove backup flags to make the installation succeed.

## "Missing prior Path1 or Path2 listings" / critical error

A dry run does not initialize a normal baseline. For a **new marker-only pair**, follow `cloud-sync-init --dry-run` and `cloud-sync-init --apply`; do not use initialization for existing/populated data. If an initialized pair has missing/corrupt listings, pause, let any active job finish, preserve logs and the profile work directory and take independent snapshots/backups of **both** trees. Consult rclone bisync's official recovery documentation. Do not set automatic `--resync` or remove state markers to bypass an error; resync may resurrect deletions or resolve conflicts differently. The public initializer deliberately blocks repeated or incomplete applies.

## Moves blocked, or clicking No blocks further runs

Rclone can interpret a move as a delete plus new file. Ordinary threshold is 10%. After No, deferred state suppresses repeated prompts while the normal timer continues to try. Run `cloud-review` for a new preview and decision. Run `cloud-preview` then `cloud-force` **only** after manually checking the expected effects. Force bypasses additional rclone safeguards, including all-files-changed, so use it sparingly. Never use it to bypass missing access marker or unverified state.

## "Unit cloud-force.service not found"

Only `cloud-sync.service` and `cloud-sync.timer` are systemd units. The force/review/status commands are directly executed in the terminal:

```bash
cloud-force
cloud-review
cloud-status
```

The same lock coordinates normal and manual runs. No extra pause/resume required.

## No dialogue or notification from the background service

Try `cloud-review` from the graphical terminal. If a normal sync succeeds, no dialog is expected. If a mass-deletion review is already deferred, an ordinary timer run will not reopen it. Unknown or critical errors deliberately do not offer force.

Check the graphical-session prerequisites; systemd user environment must have appropriate display, authorization and D-Bus connection. From a working desktop terminal, import **only variables actually present**:

```bash
for var in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS; do
    if [[ -n "${!var:-}" ]]; then systemctl --user import-environment "$var"; fi
done
```

Check whether user systemd knows DISPLAY or WAYLAND_DISPLAY without dumping the full environment:

```bash
systemctl --user show-environment | grep -E '^(DISPLAY|WAYLAND_DISPLAY)='
```

Do not share even environment output indiscriminately. Cinnamon/Mint, GNOME, KDE, X11, Wayland and headless sessions can differ. The timer may run even when a graphical prompt cannot be shown; lack of display never constitutes approval.

## Strange [0m / [33m codes in a popup

Those were ANSI terminal color sequences. The public script passes `--color NEVER` to rclone. If they recur, inspect your actual rclone version and additional wrappers, rather than editing safety checks.

## I clicked Save change list but it did not appear

The saved report must be a **new** file outside the local sync root. The full log remains available at the path reported in the dialog and via `cloud-log` (which tails the last 100 lines; open the file for all lines). The file chooser may time out after two minutes, or your Zenity version may differ. The next popup reports save success or failure. A save is never approval. If an incomplete export exists after an I/O failure, discard it manually after inspection and export to a new filename.

## Offline / sleeping notebook / timer seems stopped

```bash
cloud-status
cloud-log
journalctl --user -u cloud-sync.service -n 100 --no-pager
```

The first attempt may fail without network. The timer is expected to retry; known network failure patterns avoid repeatedly notifying. A provider/network error may be classified differently, and rclone may fail critically after an interrupted transfer. If reconnected, run an ordinary `cloud-sync` and inspect logs before escalating. Do not assume offline tolerance is fully verified.

One-shot service `inactive (dead)` means it is not running now, not necessarily that it malfunctioned. Check last exit and next timer. `cloud-pause` temporarily stops scheduling; `cloud-resume` restarts it. `systemctl --user enable --now cloud-sync.timer` enables and starts it only once you are ready for automatic operation. Recheck after login/restart.

## Where did my backup go?

When deletion is synced from Path1 (local) to Path2 (remote), the remaining remote counterpart belongs in the remote backup root; in the opposite direction it belongs in the local backup root. Use `cloud-backup` and a read-only listing of the configured remote backup root. If both copies were already deleted, sync cannot save a remaining counterpart. Depending on the backend, backup files can be moved server-side without reupload. Never assume a backup exists without verification. Restore a copy by deliberate, reviewed operations after pausing and waiting for active syncs, not by resyncing indiscriminately.
