# A careful way to use an AI assistant for installation

The original project was developed collaboratively with ChatGPT, and adapting it to another Linux machine is a reasonable use of the same approach. Each distribution/package version, desktop session and remote backend is different. You can also perform this work yourself without AI. An assistant should propose changes and explain them, not be trusted to silently operate on your files.

**Before asking for help:** make an independent backup and choose disposable empty test directories. Share non-secret information: distribution, desktop/session type, rclone version, shell type, whether systemd user services are available, and a sanitized list of installation errors. Do not share usernames unnecessarily, access/refresh tokens, passwords, cloud configuration files, authentication links, file inventories containing personal data, unfiltered environment output or real cloud secrets. Sanitize all logs.

Suggested prompt:

> I want to adapt rclone-desktop-sync to my own Linux desktop. Read README.md, docs/INSTALLATION.md, docs/ARCHITECTURE.md, docs/TROUBLESHOOTING.md and docs/TEST_PLAN.md. First check what Linux distribution, shell, rclone version, graphical session and systemd user manager I have. Show the commands you propose and explain why. Use a new disposable local/remote pair, keep my existing cloud archive untouched, and verify that backups are in independent locations. Do not ask for or display credentials/tokens. Do not execute transfers, deletes, resync, force mode, destructive cleanup, changes to existing configs or timer activation without my explicit review and approval. Do not remove any safety flags to make an old rclone version work. Check PATH and graphical-session integration. If changes are necessary, modify tests and documentation too. Separate simulated test evidence from real integration results.

## Review checklist for AI-generated modifications

- Do they preserve the exact intended paths and never use the home/cloud root by accident?
- Does the first-run action require explicit dry-run and apply on a new empty pair? Does recovery still avoid automatic resync?
- Are backup flags and the marker/access check preserved? Are backups on both sides outside synchronization?
- Does only an explicit Yes or command invoke a live forced run? Can saving/logging/canceling ever permit it?
- Are dangerous defaults, concurrent processes, stale previews and GUI failures handled conservatively?
- Did the assistant run isolated tests without using actual credentials, and clearly describe what it has not verified?
- Have you repeated relevant tests on disposable data yourself?

An assistant's suggestions are not an operational guarantee. You are responsible for reviewing commands before executing them.
