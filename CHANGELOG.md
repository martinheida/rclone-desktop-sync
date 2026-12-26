# Changelog

## 0.1.1 — initializer command namespace fix

- Renamed the application's initializer from `cloud-init` to `cloud-sync-init`. The former name collides with the existing operating-system provisioning tool on Ubuntu, as discovered by the first GitHub Actions runs. The installer deliberately refused to shadow it.
- Updated help messages, documentation and tests. Added regression checks for a preexisting system `cloud-init` and an actual collision with the new command name. The existing collision protection remains enabled.
- Existing private installations are unchanged; no sync state or data migration is part of this fix. The corrected GitHub workflow run still needs confirmation.

## 0.1.0 — initial public preview

- Extracted a portable public project from the iterative private v2.2 prototype.
- English CLI and desktop prompts; retained normal/force/preview/review modes, per-side backups, shared flock, deferred confirmation, metadata recheck, and plain-text change-list export.
- Added non-executable JSON configuration, path-layout validation, version/feature checks and separate per-configuration bisync state.
- Added explicit preview/apply initialization restricted to a new marker-only pair; normal runs refuse an uninitialized profile.
- Added a fresh non-root installer with collision checks, no automatic activation and PATH guidance.
- Adapted the original 15 mocked test groups and added further controller/installer scenarios (28 passing grouped checks at packaging).
- Added GitHub Actions CI, English setup and troubleshooting guides, a safe AI-assistance prompt, a retrospective engineering narrative and a manual integration test plan.
- Still experimental: the public refactor has not undergone end-to-end testing against a modern real rclone backend and desktop, and the GitHub workflow has not yet run on GitHub.

See [development history](docs/DEVELOPMENT_CASE_STUDY.md) for private prototype milestones. They are retrospective descriptions, not invented release tags or commits.
