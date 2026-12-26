# Public packaging verification

Date: 26 December 2026. This is a local verification record, not a GitHub CI badge or provider certification.

- Bash syntax checks completed.
- The complete isolated controller and installer suites produced 28 passing groups.
- The suite also passed with the source controller's execute bit removed (useful when files are uploaded through a web interface).
- All relative Markdown file links resolved.
- Known private username/account/path/token examples were absent in a repository search.
- The actual installed rclone in the packaging environment is v1.60.1-DEV and the real capability check refused it because it lacks --backup-dir1 / --backup-dir2. No live synchronization with that version was attempted.
- Real installation, modern rclone backend behavior, systemd graphical integration, file export and reboot have **not** been verified for the public refactor. The GitHub workflow is included but has not run on GitHub.

Isolated test output:

```text
PASS normal
PASS force without dialog
PASS preview
PASS No, suppression, review and Yes
PASS changed fingerprint cancels approval
PASS offline and retry
PASS critical error never auto-forced; notice deduplicated
PASS busy automatic run skips
PASS normal success clears deferral
PASS export complete preview, then No, no sync
PASS export, then explicit Yes
PASS cancel save, return to dialog, no sync
PASS existing file never overwritten
PASS refuses export into sync tree
PASS changes during export invalidate later approval
PASS normal and force require deliberate initialization
PASS empty-pair preview and explicit initialization; no reinitialization
PASS initialization rejects populated pair
PASS incompatible rclone refuses all synchronization
PASS unsafe config layouts rejected before rclone
PASS configuration change cannot reuse initialized profile
PASS operation-altering environment rejected
PASS listing or preview failure cannot open approval
PASS timeout or unrecognized response cannot approve
PASS missing desktop cannot approve
PASS export rejects symlinked destination inside sync tree
PASS installer writes config, commands and units, not data or activation; reports missing PATH
PASS reinstall refuses collision and preserves configuration
```

## 0.1.1 — first CI feedback and local regression verification

The first two GitHub Actions runner logs showed the controller cases passing but the installer correctly refusing to shadow an existing `cloud-init` on PATH. This was an application-command naming defect, not a synchronization failure. Both local regression tests now deliberately reproduce the relevant namespace conditions: the existing operating-system utility must remain untouched, and a real collision with `cloud-sync-init` must still fail closed.

The full local suite passed **30 grouped checks** (the original 28 plus these two regression checks):

```text
PASS preexisting system cloud-init remains untouched
PASS genuine cloud-sync-init collision still blocks fresh installation
```

No real synchronization occurred. The corrected GitHub-hosted CI run has not yet been observed.
