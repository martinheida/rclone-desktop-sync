# Contributing

Contributions to portability, integration testing, failure classification, safety review, documentation and tests are welcome. A small bugfix or a new compatibility report can be particularly useful.

1. Work with a temporary home and mocked dependencies. Run `bash tests/run.sh` as a non-root user.
2. Write a regression test for behavior changes. For real tests use disposable new trees, verify storage roots and label the backend/rclone/desktop versions.
3. Preserve conservative defaults, access marker, both backup directions and explicit initial baseline. Never introduce automatic resync or automatic force, unsafe repair on unknown errors, or a new path overlap. Changes to file/listing semantics need a migration plan.
4. Distinguish what was tested with mocks from what ran on a real cloud. Update README, architecture, test plan and changelog where appropriate.
5. Be transparent about substantial AI-generated changes. Human review is essential; don't claim authorship or verification you did not perform.
6. Do not submit tokens, credentials, actual inventories, private absolute paths or sensitive logs. Use the issue template for sanitized compatibility information.

By submitting contributions, you intend them to be available under the repository license. Discuss licensing questions with the maintainer before submitting material you are not entitled to share.
