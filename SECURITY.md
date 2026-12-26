# Security and data safety

Experimental software, distributed as-is. The MIT license and successful mocked tests are **not a data-loss guarantee**. Rclone bisync can perform destructive operations, including when a proposal is intentionally approved. Use an independent backup and verify a disposable pair first.

Never post a private rclone configuration, passwords, OAuth access or refresh tokens, authorization URLs, full environment dumps or private file listings. Use placeholder remote names and synthetic files in public reports. Revoke exposed provider credentials/tokens through the provider rather than assuming reconnecting revokes the old one.

If you discover a possible data-loss or authorization bug, stop scheduling, wait for ongoing jobs to finish as safely as possible, preserve state/logs and independent data copies, and contact the repository maintainer through a non-public channel or GitHub private vulnerability reporting if enabled. Do not force or resync a valuable tree to reproduce the bug. If using a public issue, provide only a sanitized minimal description reproducible with disposable data.

Unsupported configurations, old rclone versions, untested backends, other controllers, and race conditions are known limits. See the architecture and manual test plan. Desktop notification is best effort; absence of a popup is not evidence that sync succeeded.
