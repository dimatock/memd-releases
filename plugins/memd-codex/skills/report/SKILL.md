---
name: report
description: Read-only memd archivarius report for a project directory.
---

# memd Archivarius: report

Take the project folder and note limit from the user request.

Before memctl calls, read the [CLI rules](../../references/memctl-codex.md).

Read the [Archivarius rules](../../references/archivarius.md) before interpreting arguments or replying, and follow them completely.

1. The first argument is the project folder (default: current working directory). Resolve an existing absolute path; run all memctl calls from it. The second argument is a positive note limit (default 20). Clarify invalid arguments before auditing.
2. Read and follow the required [evidence rules](../../references/archivarius-evidence.md).
3. This invocation selects **report** mode. Default scope is the current project and only the default write zone reported by memctl status. Add other zones/project keys only on explicit user request. If boundaries are unclear, ask a specific question before proceeding.
4. Return a report following the template. Change neither notes, review queues, code, nor settings. Skip unavailable admin checks with an explanation; do not escalate privileges.
