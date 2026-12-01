---
name: revise
description: Apply confirmed memd archivarius fixes in an explicitly selected project.
---

# memd Archivarius: revise

Take the project folder and note limit from the user request.

Read the [CLI and review MCP rules](../../references/memctl-codex.md).

Read the [Archivarius rules](../../references/archivarius.md) before interpreting arguments or replying, and follow them completely.

1. The first argument is the project folder (default: current working directory). Resolve it and call `memd_review.connection_status` to verify that this session's server, principal, project, scope and readOnly match that folder. If unavailable, report the access limit; use the Codex review procedure without a shell status fallback. The second argument is a positive note limit (default 20). Clarify invalid arguments before auditing.
2. Read and follow the required [evidence rules](../../references/archivarius-evidence.md).
3. Explicit invocation of $memd:revise authorizes **apply** mode within the selected boundaries. Use the Codex plugin review MCP procedure in the Archivarius rules for verification. The project key and zone come from the connected project's `.memd/config.json`. Resolve any mismatch before writing.
4. Correct only primary-source-verified notes with current revisions. Obtain separate user permission for `memctl review done`, naming the notes, zone and verified revisions. This invocation does not authorize deletion, zone moves, version rollback/purge, token administration, or extraction. Report unavailable admin checks without escalating their privileges.
5. Return a report with examined, corrected, and marked counts, remaining questions, and verification limits.
