# Verification strategy

## Automated tests

Run without root access:

```bash
bash tests/run.sh
```

The Python scripts create temporary homes, configurations, mock binaries and profile states. No real cloud, OAuth, systemd user unit or graphical dialog is contacted. They check observable control flow, arguments, state, files, and return codes; they are not rclone backend tests.

| Test group | What is exercised |
|---|---|
| Normal, force, preview | 10% guard, force flag, dry-run, backup/access/workdir arguments |
| Approval lifecycle | No, suppress repeated timer dialog, explicit review, Yes, metadata change abort, initialization prerequisite |
| Transient and critical errors | Offline retry, no automatic critical-error force or resync, notification deduplication |
| Concurrency | Busy timer run skips rather than overlaps |
| Export | Complete preview file, No/Yes separately, canceled save, existing file protection, local-tree and symlink rejection, stale approval after save |
| New pair bootstrap | Preview prerequisite, explicit apply, no repeated initialization, refusal of populated pair |
| Configuration / environment | Incompatible rclone, overlapping roots, wrong backup remote, root and traversal paths, malformed/invalid values, changed profile, operation environment override |
| Review robustness | Failed listing/preview, timeout, unexpected response, missing desktop |
| Installer | Fresh isolated installation with fake dependencies, missing PATH hint, no activation or file operation, collision refusal |

These are grouped scenarios (not a statistically meaningful coverage percentage). The public packaging run completed 28 PASS groups in the isolated suites. Bash syntax checks are included. GitHub Actions uses only standard runner tools and deliberately mocks rclone rather than requiring credentials. The original packaging run preceded GitHub CI. The first Ubuntu CI runs later exposed a name collision with the system utility `cloud-init`. Version 0.1.1 renames the initializer and adds regression tests (including a deliberate preexisting `cloud-init` executable). The corrected CI run must still be confirmed on GitHub.

The packaging execution environment had Debian's rclone v1.60.1-DEV, lacking the required bisync backup flags, so no genuine public-version rclone transfer was attempted there. Real backend and GUI verification remain outstanding.

## Manual integration checklist

Perform on every new Linux desktop/backend with independent backup and **disposable new test trees**. If testing an existing personal setup, do not install this version over it or reuse the same bisync pair. Record your distribution, desktop/session, rclone version, backend, and observed outcomes; anonymize file names and remove all secrets.

- [ ] Install as the desktop user. Confirm PATH works, timer remains disabled, config is valid, remote reachable, no old archive inside sync root.
- [ ] Create only empty RCLONE_TEST on both sides. Dry-run and apply initialization explicitly. Check status and normal no-change run.
- [ ] Create at least 20 test files locally (only in disposable cloud tree). Sync and inspect remote contents. Then upload one new test file online; sync and inspect local.
- [ ] Delete a single local test file; check remote disappears and the remote backup contains its counterpart. Separately delete one remote test file; inspect local backup.
- [ ] Modify a test file locally and check previous remote version is saved. Repeat remotely, checking previous local version. Compare contents, not just filenames.
- [ ] Rename a file and then move a disposable subdirectory. Verify resulting paths and any backup copies; a move can count toward deletion threshold.
- [ ] Delete or move >10% of synchronized test files in one operation (never the access marker). From `systemctl --user start cloud-sync.service` check a graphical prompt. Select **No**. Verify no forced deletion, no new popup on next timer attempt, review remains available.
- [ ] Run `cloud-review` and select **Save change list...**. Choose a new TXT file outside sync tree. Examine all expected changed files in the exported log; verify no action occurred merely by saving and it survives later previews. Cancel the file chooser in another test. Test selecting an existing file and a destination in the sync tree: neither should be overwritten or created there.
- [ ] Select **Yes** on a fresh unchanged preview. Verify actual changes and backup contents. Repeat with a detectable metadata change while dialog is open: approval should be discarded.
- [ ] Test standalone `cloud-preview` then `cloud-force` on a deliberately reviewed mass move/delete. No timer manipulation needed. Inspect results.
- [ ] Switch off network, attempt ordinary sync, reconnect and verify normal sync can resume. Check actual timer retry as well as manual retry. Never blindly resync to recover.
- [ ] Use a disposable pair only to test missing marker: ordinary sync must fail. Restore the exact reserved marker correctly and inspect state before retrying. Do not treat force as a remedy for a missing marker.
- [ ] Enable timer, verify scheduling, log out/reboot and log back into graphical desktop. Confirm successful run and repeat a disposable mass-delete dialog/export. Test sleep/wake.
- [ ] Test simultaneous edits of one test file, same-size same-modtime changes if relevant, empty directory behavior, interruption of a large transfer, backend quota/backup support, OAuth refresh and restoration from independently retained backup. Inspect conflicts; do not assume a winner.

## Recorded original deployment evidence

The original development machine was a ThinkPad running Linux Mint 22.3 with a STRATO HiDrive remote. Tests confirmed both-direction file addition/deletion, both-side counterpart backup, an explicit forced run (nine deleted files moved server-side), manual offline recovery, manual and timer-run sync, systemd-launched graphical dialog, corrected ANSI formatting, and deferral after No. No complete public release acceptance test has been claimed. Reboot, comprehensive overwrite/conflict tests, and an actual successful export in the new dialogue were not explicitly confirmed in the chat. The portable revision needs fresh integration verification.

See the [public packaging verification record](TEST_RESULTS.md) for the actual isolated test output.
