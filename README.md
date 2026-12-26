# rclone-desktop-sync

**A safety-oriented desktop controller for bidirectional rclone synchronization on Linux — and an AI-assisted software engineering case study.**

Synchronize a deliberately chosen local directory with a directory on a named rclone remote. Keep recoverable counterpart copies when files are removed by synchronization, handle large reorganizations interactively, and run in the background without a proprietary desktop client.

**Status: experimental public preview (0.1.1).** The original private implementation was used successfully on Linux Mint 22.3 with STRATO HiDrive and rclone 1.76.1. The portable public variant has passed isolated controller and installer tests, but has **not yet been verified end to end on that notebook or across Linux distributions and cloud providers**. Treat this as a small engineering project, not a production-ready backup product.

> [!WARNING]
> Bidirectional synchronization can propagate deletions, overwrites and conflicts. The deletion guard, access marker and backup directories reduce certain risks but do not guarantee against data loss. Make an independent backup and start with **new, empty test directories**, never a valuable existing tree. Do not use this with an existing bisync pair without a reviewed migration plan. Read the [safety model](docs/ARCHITECTURE.md#safety-model) and [rclone bisync manual](https://rclone.org/bisync/).

## What it does

- A five-minute systemd user timer, plus convenient terminal commands.
- A shared process lock around runs, previews and approval dialogs.
- Rclone's access check and 10% deletion guard during normal operation.
- Timestamped backup directories on **each** side, outside the synchronized trees.
- A graphical Yes / No / Save change list decision for recognized mass-deletion aborts.
- A persistent deferral after No: the timer keeps attempting normal runs, but does not keep reopening the same type of prompt.
- A plain-text export of the complete change preview, not just the first ten examples shown in the popup.
- A metadata recheck after approval to reject a preview that has become detectably stale.
- Basic error classification, bounded dialogs, desktop notifications and local logs.
- A separate, non-executable JSON configuration and a conservative empty-pair initialization procedure.

This is a wrapper around rclone, not a replacement for its synchronization engine. It does not implement cloud protocols, encryption, or backup retention itself.

## Quick reference

| Command | Purpose |
|---|---|
| `cloud-status` | Service/timer status, paths, profile state and pending decision |
| `cloud-sync` | Run an ordinary sync now (10% guard remains enabled) |
| `cloud-review` | Reopen a deferred mass-deletion decision after recomputing the preview |
| `cloud-preview` | Dry run of a manually forced sync; inspect it first |
| `cloud-force` | Explicitly bypass rclone's mass-deletion and all-files-changed guards for this run |
| `cloud-log` | Show recent actual-run, blocked-run and preview logs |
| `cloud-backup` | Open the local backup directory |
| `cloud-pause` | Stop timer scheduling; does not kill a running job |
| `cloud-resume` | Start timer scheduling again; does not enable autostart |
| `cloud-sync-init --dry-run` | Preview creation of a baseline for a new, empty pair |
| `cloud-sync-init --apply` | Explicitly create that baseline after the successful preview |

These are shell commands, **not** systemd services. The initializer is named `cloud-sync-init` (not `cloud-init`, which is an unrelated operating-system provisioning tool). Manual sync/preview/force commands coordinate with the background job through the same lock. You need not pause the timer for them. If in doubt, use `cloud-review` or `cloud-preview` rather than forcing changes.

## Install from source

See [Installation](docs/INSTALLATION.md) for all steps. The commands below assume a graphical Linux desktop with a systemd user manager, Bash, Python 3.10+, GNU core utilities, util-linux (`flock`), rclone with modern bisync backup support, Zenity, notify-send and xdg-open. Check the dependencies on your specific distribution; the original setup used Linux Mint's Ubuntu base.

1. Extract/clone the repository.
2. Install dependencies through your distribution or the official rclone installation method. The rclone package shipped by some distributions is too old for `--backup-dir1` and `--backup-dir2`. The installer rejects such versions instead of silently disabling backups.
3. In a normal **desktop-user** terminal:

   ```bash
   bash install.sh
   export PATH="$HOME/.local/bin:$PATH"
   ```

   The installer does **not** enable the timer, initialize bisync, access a cloud account or change data. It installs commands and user units, creates an example configuration if absent, and refuses preexisting installation collisions.

4. Configure your own rclone remote (`rclone config`) and edit:

   ```bash
   nano ~/.config/rclone-desktop-sync/config.json
   ```

   Example (replace the remote name and paths):

   ```json
   {
     "local": "~/cloud",
     "remote": "myremote:Cloud",
     "local_backup": "~/.local/share/cloud-backup",
     "remote_backup": "myremote:Cloud-Backup"
   }
   ```

   Never store credentials or tokens here. Rclone manages authentication separately.

5. With a **new empty local directory and new empty remote directory**, prepare matching empty `RCLONE_TEST` files on both sides, as explained in [Initialization](docs/INSTALLATION.md#4-initialize-a-new-empty-pair). Then:

   ```bash
   cloud-sync-init --dry-run
   cloud-log
   # Only if the preview is appropriate and both directories are still empty
   # except for the marker:
   cloud-sync-init --apply
   cloud-sync
   ```

6. Test with disposable files in both directions, including deletion and backup behavior. Only after completing the [manual test plan](docs/TEST_PLAN.md) enable scheduling:

   ```bash
   systemctl --user enable --now cloud-sync.timer
   cloud-status
   ```

If `cloud-sync` is not found, verify that `~/.local/bin` is in PATH. See [Troubleshooting](docs/TROUBLESHOOTING.md), including graphical-session problems and recovery after an offline failure.

## Approval workflow

```mermaid
flowchart TD
    A["Timer or normal CLI run"] --> B["Lock + guarded bisync"]
    B --> C{"Result"}
    C -->|Success| D["Clear deferred state"]
    C -->|Recognized mass-deletion abort| E["Dry run + metadata fingerprint"]
    C -->|Other error| F["Log; notify where possible"]
    E --> G{"User decision"}
    G -->|Save change list| H["Export TXT outside sync tree"]
    H --> G
    G -->|No or timeout| I["Defer; normal retries only"]
    G -->|Yes| J{"File metadata still matches?"}
    J -->|No| I
    J -->|Yes| K["One-time sync with 100% threshold; backups retained"]
    K -->|Success| D
    K -->|Failure| F
```

The Yes button raises the percentage limit to 100 for one run while retaining the separate rclone all-files-changed check. Manual `cloud-force` is stronger: it passes rclone's `--force`. Saving a proposed change list is never approval. The export can be inspected later, but it does not freeze the live filesystem or prove that operations were performed. See [architecture and limitations](docs/ARCHITECTURE.md).

## Portability and AI-assisted setup

This was built for one real desktop environment. Linux distributions differ in package versions, PATH, systemd and graphical session integration, backend capabilities and file semantics. A small amount of local engineering may be necessary. Feel free to adapt the code yourself or ask an AI assistant to help **inspect your environment, review the instructions and propose changes**. Do not authorize an assistant to run destructive commands or give it access tokens. Follow the [safe AI setup guide and prompt](docs/AI_SETUP.md).

## Software engineering case study

Development was driven by the maintainer's practical requirements, design decisions, integration tests and feedback. ChatGPT generated the bulk of the shell implementation, test doubles, installer and documentation. The project is deliberately transparent about this division of labor; it illustrates requirements engineering, iterative validation and AI-assisted development rather than claiming that the maintainer wrote every line.

[Read the development case study](docs/DEVELOPMENT_CASE_STUDY.md), including the missing PATH entry, initial rclone version, bisync initialization error, mass-deletion false alarm during moves, coordination with the timer, ANSI escape codes in Zenity and the final change-list export.

## Development and tests

```bash
bash tests/run.sh
```

Tests use temporary home directories and simulated rclone, Zenity, notifications and systemd. They do not authenticate or modify actual cloud data. The [GitHub Actions workflow](.github/workflows/ci.yml) runs syntax checks and the isolated suites on pushes, pull requests and manual dispatch, on Ubuntu 22.04 and 24.04. A passing run demonstrates the tested controller logic only, not real provider or desktop compatibility.

### Repository layout

```text
src/                  Controller and JSON configuration validator
systemd/              User service and timer
tests/                Isolated controller and installer tests
docs/                 Setup, architecture, development case study and testing
.github/workflows/    GitHub Actions CI
install.sh            Fresh-install script (disabled by default)
config.example.json   Example paths, no credentials
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [CHANGELOG.md](CHANGELOG.md). Licensed under the [MIT License](LICENSE).

Maintainers: see [Publishing to GitHub](docs/PUBLISHING.md) for repository metadata and upload steps.
