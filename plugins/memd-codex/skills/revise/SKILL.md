---
name: revise
description: Apply confirmed memd archivarius fixes in an explicitly selected project.
---

# memd Archivarius: revise

Take the project folder and note limit from the user request.

Before memctl calls, read the [CLI rules](../../references/memctl-codex.md).

Read the [Archivarius rules](../../references/archivarius.md) before interpreting arguments or replying, and follow them completely.

1. The first argument is the project folder (default: current working directory). Resolve an existing absolute path; run all memctl calls from it. The second argument is a positive note limit (default 20). Clarify invalid arguments before auditing.
2. Read and follow the required [evidence rules](../../references/archivarius-evidence.md).
3. Explicit invocation of $memd:revise authorizes **apply** mode within the selected boundaries. Default scope is the current project and only the default write zone reported by memctl status. Add other zones/project keys only on explicit user request. If boundaries are unclear, ask a specific question before proceeding with any write.
4. Correct only primary-source-verified notes with current revisions; mark fully verified notes with review done. This invocation does not authorize deletion, zone moves, version rollback/purge, token administration, or extraction. Skip unavailable admin checks with an explanation; do not escalate privileges.
5. Return a report with examined, corrected, and marked counts, remaining questions, and verification limits.
