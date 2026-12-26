# AI-assisted software engineering: from a household requirement to a reusable Linux tool

## Scope and authorship

This is a qualitative, retrospective case study, not a reconstruction of a git commit history or a claim that AI autonomously delivered a finished product. It is based on the actual interactive development exchange in December 2026, with personal identifiers, credentials and raw private logs omitted.

**The maintainer** identified the problem, set the practical constraints, decided which features were needed and exercised the evolving software on a real laptop and cloud account. The maintainer pointed out failures, confusing interaction design and usability gaps. **ChatGPT** proposed architecture and commands, generated most of the Bash/Python implementation, installer, test doubles and documentation, interpreted logs and proposed corrections. The public refactoring and CI setup are AI-assisted too.

The engineering value here is not a claim of hand-written code. It is the iterative conversion of user requirements into behavior, safety mechanisms, acceptance criteria, traceable tests and more portable software.

## Initial problem

The maintainer's digital files had become disorganized after migrating to Linux. An old HiDrive archive and local files had diverged. The main concern was not simply "how to upload files"; it was how to establish ongoing synchronization **without promoting stale online data to master, deleting valuable local files, or reintroducing previously deleted files**.

The key requirements emerged from the discussion:

- Keep the historical online archive outside the new active synchronization pair.
- Use a single local working directory and a corresponding cloud directory.
- Synchronize changes in both directions, including deliberate deletion.
- Preserve the remaining counterpart when a deletion/overwrite is propagated.
- Avoid uncontrolled mass deletions, but allow deliberate restructuring.
- Run automatically in the desktop session with simple manual commands.
- Show a useful decision and retain a reproducible preview when anything looks suspicious.
- Keep a technical reference so a future human or different AI can understand the setup.

No graphical client or new cloud protocol was required. Reusing the existing rclone backend made the problem mostly one of orchestration and usability.

## Development chronology

| Stage | Human requirement or observed result | AI-assisted engineering response |
|---|---|---|
| 1 — Scope and authentication | Existing archive must remain untouched. Login with customer number, email and other credentials failed. | Separately identify the account management and HiDrive file-user login; guide password reset and OAuth authorization. Select a dedicated new cloud directory and local working root. |
| 2 — Tool version | Distribution installed rclone v1.60.1-DEV. The user later showed v1.76.1 following an upgrade. | Prefer compatible modern bisync instead of relying on the old distro version; verify remote connectivity with read-only directory listing. |
| 3 — Initial baseline | User created a new pair and an access marker. First regular bisync failed with missing previous listings after only a dry run. | Explain the distinction between preview and actual baseline. Perform a deliberate initial resync on the test-only pair. Avoid automatically resyncing after future errors. |
| 4 — Bidirectional tests | Twenty disposable files were created; uploads, downloads and deletion on both ends were exercised. | Verify that the normal bisync algorithm observes earlier listings rather than treating one side as a fixed master. Keep the RCLONE_TEST access marker. |
| 5 — Recoverability and automation | User wanted background sync and to know exactly where deleted files go. At first remote backup appeared absent; later user confirmed it worked. | Add timestamped per-side backup roots, a Bash wrapper and systemd user service/timer. Document paths and recovery commands. Distinguish the deleted original from the remaining counterpart. |
| 6 — Offline operation | Without WLAN, a manual service start failed; after reconnection a second start succeeded. | Treat a transient failure as retryable in ordinary operation. Do not equate any error with a request for resync. Full automatic retry across reboot remained to be verified. |
| 7 — Restructuring | Moving too many files into a subdirectory triggered the 10% deletion guard. User needed to intentionally override it. | Expose a force/dry-run mode while keeping backup/access checks. The user provided a successful forced run log: nine deleted test files were moved server-side into backup. The log showed this was not necessarily another download/upload operation. |
| 8 — Reduce operational friction | User objected to manually pausing, forcing and resuming the timer. Proposed a graphical Yes/No question for unusual deletions. | Introduce a common flock lock, independent CLI commands, error classification and Zenity prompt after a successful dry run. Normal timer skips a busy lock; manual operations wait. Do not offer force for arbitrary errors. |
| 9 — Integration friction | Installer succeeded but the command was initially not found. The user then confirmed normal manual and timed execution. | Diagnose missing ~/.local/bin in PATH and document a persistent shell fix. Preserve systemd unit names separately from terminal command names. |
| 10 — Dialog correctness | Real systemd-generated popup showed six deleted files, but ANSI codes such as [0m appeared; wording "test run" was unclear. | Disable rclone color output and explain that the preview is a real production safety step, not a special mode limited to test files. The user confirmed the improved display. |
| 11 — Deferral semantics | After clicking No, a subsequent normal run was immediately blocked without another question. User wondered whether force was required and tried a nonexistent cloud-force.service. | Explain deliberate suppression to avoid five-minute popup spam; add/document an explicit cloud-review option. Clarify that cloud-force and cloud-review are shell commands, not systemd units. |
| 12 — Reviewability | User asked to preserve the entire affected-file list for manual review. | Add a third Save change list action, defaulting to Downloads, export the complete uncolored dry-run log without approval, return to Yes/No, protect existing files, reject a destination inside the sync tree. Implement six focused mock export regressions. Real export on the original laptop was not explicitly confirmed in the exchange. |
| 13 — Public packaging | User considered publishing the result as an honest software engineering project rather than representing AI-generated code as personally hand-written. | Refactor personal paths into JSON, remove private identifiers, add collision-safe fresh installation, restrictive new-pair bootstrap, explicit profile state, conservative configuration checks, public English documentation, licensing, issue template and GitHub CI. This represents a new public preview, not a tested release of the original personal setup. |

After publication, the first two GitHub Actions jobs exposed another real portability issue: a standard Ubuntu system command, `cloud-init`, already existed on PATH. Our installer correctly prevented a collision. The maintainer shared both failed runs; the AI-assisted correction renamed the project's initializer to `cloud-sync-init` and added tests for preserving the existing utility and rejecting a genuine collision with the new name. This is a useful additional example of continuous integration finding an assumption that local mocks missed. The corrected suite passed locally; another GitHub run must confirm the fix.

## Selected requirements and acceptance criteria

| ID | Requirement | Acceptance evidence / test |
|---|---|---|
| R1 | Old online data not part of active sync | Dedicated pair in design and original installation; public configuration rejects overlapping backup paths, not all backend aliases. |
| R2 | Deletions synchronize both ways with recovery | Original manual test confirmation and force log; public mock tests check backup options and realistic control flow, not actual backend retention. Repeat integration checks on each new setup. |
| R3 | Massenlöschschutz remains enabled during ordinary sync | Normal sync always submits threshold 10; original guard blocked a large restructure; mock suite checks normal threshold. |
| R4 | Deliberate override without timer manipulation | One lock around execution and review; manual force/preview/review commands, mocked concurrent timer skip. |
| R5 | No/timeout cannot authorize forced deletion | Simulated No, repeated timer, explicit Review and Yes; timeout/unrecognized reply tests. User observed No suppressing later dialogs. |
| R6 | A stale proposal must not be approved blindly | Best-effort metadata comparison before live run; mock changed-listing test. Not an atomic snapshot. |
| R7 | Preserve full proposal for future inspection | Export copies entire preview log, existing destinations never overwritten, save/cancel itself never permits live sync; mock tests pass. Actual desktop file selector still needs integration test. |
| R8 | Installation should not silently activate or change data | Fresh installer checks old versions, collisions and environment; installer isolated tests show no data operation or timer activation. |
| R9 | Protect existing state | New profile and baseline checks, initialization only on marker-only pair, fail on attempted/repeated initialization, reject unsafe paths. Recovery is deliberately manual. |
| R10 | Honest, maintainable artifact | Public docs, test suite, CI workflow, limitations and transparent authorship. The GitHub workflow is provided but has not yet been executed on GitHub at packaging time. |

## What worked, what did not, and lessons

The strongest practical findings came from **running the generated code on the actual desktop**. Authentication, package versions, missing previous listings, PATH and UI color handling were not solved by an abstract plan alone. The real user noticed the failure modes and gave concrete output. This provided meaningful feedback that a simulated suite could not supply.

The AI sometimes initially made assumptions (e.g. installation PATH, whether Rclone's color output would render correctly in Zenity, how clearly "test run" explained the actual operation). The user supplied corrections. The software changed from a single command line into a controller with state, locking, fail-closed decisions, explicit modes and documentation. No claim is made that every line is correct because it was AI-generated or because mocks pass.

There was also a privacy lesson: authorization output can contain reusable access/refresh tokens. The interaction explicitly recognized this and recommended revoking the old authorization, not merely reconnecting. Such logs and personal account data are **not included** in the repository. Never use public issues or AI prompts as a credential vault.

## Verification levels and future work

- **Original live evidence:** HiDrive connection, normal transfers/deletions and backups in both directions, explicit force of nine files, one manual offline/reconnect cycle, installed timer and a real mass-deletion popup, improved text display, and suppression after No. No exhaustive integration record exists.
- **Original simulated regression:** 15 controller cases through the preview-export feature.
- **Public preview:** the original tests were adapted to the public configuration. Additional isolated cases cover initial baseline, unsafe paths, configuration changes, incompatible rclone, environment overrides, preview/listing failures, timeout, missing GUI and installer collisions/activation. Run the exact suite in this repository. Do not conflate these with real cloud compatibility.
- **Still open:** original restart/GUI behavior; public installation and full end-to-end testing against modern rclone and real backends; real Zenity export acceptance and Yes after export; automatic reconnect across sleep/reboot; overwrite backups; conflict semantics; large transfers/interruption; backup quota and retention; OAuth refresh; additional distributions and translations.

A future release should extend integration evidence and public portability. Contributions and corrective code review are welcome.

## What this project demonstrates professionally

Requirements engineering, decomposition of a practical system integration problem, trade-offs in data safety versus usability, use of trusted external tools, iterative testing, debugging from real logs, traceable acceptance criteria, software packaging, explicit handling of failure and portability, and transparent use of AI. It is not evidence that the maintainer hand-engineered every implementation detail or a substitute for rigorous code ownership.
