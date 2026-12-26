# Architecture and safety model

## Responsibility boundaries

The shell controller orchestrates rclone, a user-level systemd timer and desktop dialogs. Rclone performs file comparison, transfer, deletion, conflict processing, server-side move decisions and backend authorization. Bash and Python implement coordination, checks, configuration and audit export. There is deliberately no filesystem watcher, cloud credential store, daemon of our own, or web server.

| Component | Purpose |
|---|---|
| `src/cloud-sync.sh` | Dispatch by command name; lock, initialize, sync, classify errors, display approval and export |
| `src/config.py` | Read JSON as data, validate endpoint layout and rclone features, derive profile identifier |
| `systemd/cloud-sync.service` | One-shot ordinary synchronization |
| `systemd/cloud-sync.timer` | First-run scheduling and periodic retries |
| `install.sh` | Install executable and units as desktop user, no automatic activation |
| `tests/` | Mocked regression cases and fresh-installer smoke tests |

## Installed paths

| Path | Meaning |
|---|---|
| `~/.local/lib/rclone-desktop-sync/cloud-sync.sh` | Controller |
| `~/.local/lib/rclone-desktop-sync/config.py` | Configuration helper |
| `~/.local/bin/cloud-*` | Symbolic command links to controller |
| `~/.config/rclone-desktop-sync/config.json` | Your configuration; no secrets |
| `~/.config/systemd/user/cloud-sync.service` | User unit |
| `~/.config/systemd/user/cloud-sync.timer` | User timer |
| `~/.config/rclone/rclone.conf` (typical; check rclone config file) | Actual provider credentials, private |
| `~/.local/state/rclone-desktop-sync/sync.lock` | Shared exclusive lock; never delete while processes may use it |
| `~/.local/state/rclone-desktop-sync/profiles/<profile-id>/` | Per-configuration state |
| `.../bisync/` | Rclone work directory and previous listings |
| `.../last-run.log` | Last real synchronization attempt |
| `.../last-preview.log` | Most recent dry run, overwritten on later preview |
| `.../blocked.log` | Latest recognized mass-deletion block |
| `.../deferred` | A pending user decision (suppresses repeated prompts) |
| `.../error-notified` | Best-effort notification deduplication |
| `.../init-preview-ok`, `init-attempted`, `initialized` | Explicit empty-pair initialization tracking |

The paths are intentionally fixed per home directory rather than following every possible XDG customization. The profile identifier derives from the four normalized/configured path strings, not from account credentials. Logs and exports contain paths and file names: handle them as private data.

## Safety model

1. **Isolation of selected roots.** Never use home/root or overlap the backup roots. Remote paths are checked lexically within the same named remote; the backend may introduce aliases or links that the validator cannot see.
2. **No automatic baseline replacement.** Fresh initialization requires a new pair containing only a zero-byte access-marker file, preview and explicit apply. Failure is sticky. A changed configuration gets a different profile. Existing historical listings are never adopted or repaired automatically. Do not delete initialization state or work directories as a routine repair.
3. **Serial execution.** A process holds the global flock while it performs preflight, actual sync, preview, export and dialog. A timer invocation skips when already locked; manual commands wait. This is a cooperative lock, not a filesystem-wide transaction. Direct rclone commands, other applications, a different installation or another computer do not respect it. Do not use multiple concurrent bisync engines for the same pair.
4. **Ordinary sync.** Rclone compares size and modification time by default in the original setup, with `--check-access --check-filename RCLONE_TEST --max-delete 10`, a profile-specific workdir, and timestamped backup dirs on each side. Other rclone defaults can change with versions. File content changed without size or modtime change may be missed.
5. **Threshold handling.** Only a recognizable mass-deletion message triggers review, excluding observed critical errors, missing prior listings, all-files-changed checks and access-check failures. The English message pattern is version-dependent; unknown errors fail closed (no automatic force). Recognized network failures are logged and retried by the next timer without popups; other failures use best-effort notify-send once per failed phase. A successful real sync clears deferral and notification markers.
6. **Approval.** List both live trees and compute ordered path/size/modtime fingerprints. Execute a dry run with threshold 100; if it fails, do not show approval. The popup shows counts and examples. Yes recomputes fingerprints and only if unchanged runs a new non-dry sync with threshold 100 and the other guards intact. No/timeout/unknown response defers; `cloud-review` reopens a fresh decision. `cloud-force` is an explicit, stronger bypass; `cloud-preview` previews that mode. Never automate the force option.
7. **Export.** Save a header plus full preview log to a new text file outside the local sync root. Resolve destination paths to detect symlinked locations inside the root, never overwrite an existing file, and retain the lock while the save dialog and confirmation are open. Save, Cancel, and timeout do not approve. On I/O failure an incomplete output file may remain. Logs describe planned operations, not a proof of execution or a complete inventory of unchanged files.
8. **Operation overrides.** Refuse a set of known unsafe or ambiguous RCLONE_* operation variables instead of altering their meaning silently. This is not a comprehensive sandbox; account/config environment variables remain available. Arbitrary custom flags, filters, aliases and provider-specific options are outside the tested scope.

## Important limits

- Backups are **counterpart copies** removed/overwritten by rclone. If the user deletes locally, the remote copy can be moved to remote backup. If deleted remotely, the local copy can be moved to local backup. If both copies are removed before sync, this mechanism cannot restore them. It is not a standalone backup system, version-control system, immutable storage or ransomware defense.
- Keep an independent backup, preferably on another medium/account, and test restoration. Backup retention is intentionally manual/unlimited; space exhaustion and provider quotas can break synchronization. A deleted or modified file may be protected only where the backend supports the required operation. Test before relying on recovery.
- Rclone may interpret moves/renames as deletion plus creation. Percentage thresholds count files rather than bytes/business significance. A single important file can be lost well below 10%, and large reorganization can exceed it. The threshold is not an absolute prohibition; the explicit Yes/force modes alter it.
- Metadata fingerprinting is best effort; it is not content hashing and is not atomic. Recursively listing, parsing and sorting both trees can be slow and memory-intensive for very large collections. A file can change after the final check or with unchanged metadata. Do not modify data while reviewing a proposal. A successful dry run is not a guarantee of success or identical results in the subsequent live run.
- A transient disconnect, interrupted run, conflict, token expiry, backend quirks or changed clocks can leave the pair unsynchronized or in need of manual recovery. A critical error never automatically causes resync. Test empty-directory and conflict behavior against your actual rclone version.
- Dialogs depend on Zenity's exit/status behavior, display variables, D-Bus, session and installed version. Timeouts are 120 seconds per question/file chooser. Desktop notifications are best effort, not a reliable monitoring system. Check cloud-status/cloud-log and the journal periodically.
- This is a single configured pair per invocation. The lock/state do not coordinate other hosts, other controllers, or direct rclone invocations. No cross-host distributed lock.
