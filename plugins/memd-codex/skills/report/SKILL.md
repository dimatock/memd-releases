---
name: report
description: Read-only memd archivarius report for a project directory.
---

# memd Archivarius: report

Take the project folder and note limit from the user request.

Read the [CLI and review MCP rules](../../references/memctl-codex.md).

Read the [Archivarius rules](../../references/archivarius.md) before interpreting arguments or replying, and follow them completely.

1. The first argument is the project folder (default: current working directory). Resolve it and call `memd_review.connection_status` to verify that this session's server, principal, project, scope and readOnly match that folder. If unavailable, report the access limit; use the Codex review procedure without a shell status fallback. The second argument is a positive note limit (default 20). Clarify invalid arguments before auditing.
2. Read and follow the required [evidence rules](../../references/archivarius-evidence.md).
3. This invocation selects **report** mode. Use the Codex plugin review MCP procedure in the Archivarius rules. Its project key and zone come from the connected project's `.memd/config.json`. If the requested folder differs, verify it in its own trusted Codex session. Report missing tools or authorization as access limits.
4. Return a report following the template. Change neither notes, review queues, code, nor settings. Skip unavailable admin checks with an explanation; do not escalate privileges.
