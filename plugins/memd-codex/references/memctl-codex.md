# Calling memctl from Codex

Read before any memctl CLI call, queue/version operation, or full-conversation verification.

- Read current notes through MCP `memory_search`, `memory_get`, `memory_list`; session digests through `history_search`, `history_session`, `history_recent`. For full-conversation verification, history_session does not replace review show.
- `project … (configured)` in status is the current folder's explicit projects mapping. Use it in MCP filters and compare with project instructions; do not replace legacy `~/…` keys with paths/origins. Resolve conflicting keys with the user first.
- Status, review queue/show, and versions without restore/purge read data but contact the server. Review show validates the queue before reading a local transcript. MCP readOnlyHint does not apply to shell commands.
- Start reads in sandbox unless its restriction is already established. After a network denial in the current profile, batch independent reads in one exec_command with one justified escalation, retaining each output/exit code. Keep writes separate. Do not repeat the same known denial for every call.
- Batch/cache only within one working directory: memctl chooses server/token by cwd. Cache keys include cwd, subcommand, and arguments; the same command elsewhere is a distinct read.
- Fetch the queue once per phase and count its returned entries. Fetch version lists once per note/zone and only selected full revisions. Refresh after note/queue/history changes, revision conflicts, or an explicitly requested current check.
- Review done changes the queue; versions restore changes notes, purge irreversibly removes history. Extract, including dry-run, can invoke a model and create locks: it is not an ordinary read. Extract check spends a model call and writes local health state; obtain user consent. Never allow a blanket memctl or memctl versions prefix.
