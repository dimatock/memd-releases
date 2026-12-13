# Local progress and recovery

For a pending transition, before the first change or paid check, create or update `.memd/setup-transfer.json` locally with mode `0600`. First exclude it through local git exclude (resolve with `git rev-parse --git-path info/exclude`, including worktrees) and ensure it is untracked. Without git, keep it local. Record:

- Destination identity: token-free URL, project, scope, principal.
- Source paths, SHA-256 content hashes, and shared-source flags.
- Only after approval of specific notes and conflict resolutions, record exact agreed note fields, expected revision (0 for new notes), `pending`/`verified`/`conflict` state, and verified resulting revision.
- Original native-memory setting values and transition/deletion-choice state.
- Mode: `auto` (normal writable setup), explicitly selected `mcp-only`, or `read-only`. Record client, non-secret machine identifier, original extraction status (including unknown), explicit consent decisions, paid check outcome, activation or withdrawal progress and verification outcome. Keep each client's progress separate.

Distinguish absent settings from `true`/`false` so restoration removes newly added fields instead of inventing settings. Save the journal and settings atomically.

This is a setup journal, not a substitute for memd memory. Store neither tokens nor full source contents. If the file is tracked or cannot be written safely as a local file, stop migration. Changes to sources or destination invalidate earlier approval.
