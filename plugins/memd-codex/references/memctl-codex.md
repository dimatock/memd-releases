# Calling memctl from Codex

Read before any memctl CLI call, queue/version operation, or full-conversation verification.

- Read current notes through MCP `memory_search`, `memory_get`, `memory_list`; session digests through `history_search`, `history_session`, `history_recent`. For full-conversation verification, history_session does not replace review show.
- `prepare-chat` is an authorized setup mutation: it verifies the machine login and writes its authorization directly to a private file. Its JSON output contains only connection metadata and paths, never credentials. Use it for Chat setup instead of reading the machine login file or capturing `mcp-headers` output.
- In the Codex plugin's report and revise skills, use the project `memd_review` MCP tools for queue, versions, linked source fragments and date-range evidence searches. The CLI rules below apply to separate CLI tasks and approved mutations. The review MCP has no queue mutation.
- `project … (configured)` in status is the current folder's explicit projects mapping. Use it in MCP filters and compare with project instructions; do not replace legacy `~/…` keys with paths/origins. Resolve conflicting keys with the user first.
- In Codex plugin report/revise, use `memd_review.connection_status` for server version, principal, selected project/scope/readOnly and token permissions. It is read-only and carries no credentials. Missing MCP status is an access limit; do not retry it with shell status. Date-range `review_fragment` searches continue with `next_cursor` and unchanged arguments until `has_more` is false. A final incomplete/truncated result is an evidence gap, not an absence of evidence.
- Status, review queue/show, and versions without restore/purge read data but contact the server. Review show validates the queue before reading a local transcript. MCP readOnlyHint does not apply to shell commands.
- `review find NOTE --scope Z --since YYYY-MM-DD --until YYYY-MM-DD --grep TEXT` searches bounded local tool output from server-authorized sessions in the note's project. Check current note metadata first: an empty/omitted project makes date-range search unsupported. Skip it, use authorized linked `review show` sources and report any remaining evidence gap. Do not substitute the configured folder project/zone or interpret 404 as absent sources or API. Use up to seven UTC days. With `--tool-input`, discover call IDs first and pass `--call-id ID` on the next read. Check the summary for missing transcripts and incomplete scans. Tool input records what was requested, and tool output records the result.
- Start reads in sandbox unless its restriction is already established. After a network denial in the current profile, batch independent reads in one exec_command with one justified escalation, retaining each output/exit code. Keep writes separate. Do not repeat the same known denial for every call.
- Batch/cache only within one working directory: memctl chooses server/token by cwd. Cache keys include cwd, subcommand, and arguments; the same command elsewhere is a distinct read.
- Fetch the queue once per phase and count its returned entries. Fetch version lists once per note/zone and only selected full revisions. Refresh after note/queue/history changes, revision conflicts, or an explicitly requested current check.
- Review done changes the queue; versions restore changes notes, purge irreversibly removes history. Extract, including dry-run, can invoke a model and create locks: it is not an ordinary read. Extract check spends a model call and writes local health state; obtain user consent. Never allow a blanket memctl or memctl versions prefix.

## Switch one session to read-only memory

Run the updated memctl for hooks, extraction and the proxy under the same
OS home. Ask the assistant to enable or disable read-only memory for this
session. The memory block includes the local session ID. Use that exact ID
from the current client, never a guess based on a folder or recent activity.

```sh
memctl session-ro --on "$id"
memctl session-ro --status "$id"
memctl session-ro --off "$id"
```

Inside a Codex shell, omit the ID to use `CODEX_THREAD_ID`. A bare
`memctl session-ro` enables the marker. Check for `session-ro=true` or
`session-ro=false`. Repeating a command is safe. Status reads the local
marker only. Disabling it leaves project and server restrictions in place.

**Turning the mode off can expose earlier turns to extraction.** The next
eligible run can process the entire backlog, including messages sent while
read-only. Keep the marker and start a different session if these turns must
stay out of memd.

The directory `~/.config/memd/session-ro/id-<ID>` survives resume, archiving,
project changes and cache cleanup. Markers are keyed by ID across clients.
Other IDs, including forks, keep their own policy.

### Enforce MCP writes

- **Claude Code and Kimi Code** use the updated memd plugin's `PreToolUse`
  hook for `mcp__memory__*`. Reload the plugin after upgrading.
- **Cursor** needs a `beforeMCPExecution` hook running `memctl hook --client cursor`
  in `~/.cursor/hooks.json`. Use the conversation ID.
- **Codex** supports the proxy and the native hook below.

All four clients need a server called `memory` for the hook to identify
its tools. A client that skips the hook or uses a different tool name
can bypass the check. This policy cannot stop direct API requests, calls
already dispatched or activity under another OS home.

### Codex transport

Use the stdio `memory` server running `memctl mcp-proxy` for thread-aware checks.
Restart an older proxy once after upgrading. The updated proxy checks every
call live. Codex CLI 0.177.4 supplied `params._meta.threadId` and
`params._meta.x-codex-turn-metadata.thread_id` on tools/call in a local
stub test, including resume. The proxy had no CODEX_THREAD_ID. Only the CLI
uses that environment variable. The proxy refuses writes from a recognized
Codex client with missing or conflicting thread IDs. Reads still work.

For native MCP calls, including a direct HTTP server named `memory`, merge
this entry into the existing hooks object in Codex hooks.json and trust it
in Codex. Replace the path with the absolute path to the updated binary.

```json
{
  "PreToolUse": [{
    "matcher": "^mcp__memory__.*$",
    "hooks": [{"type": "command", "command": "/absolute/path/memctl hook", "timeout": 5}]
  }]
}
```

The hook checks the event's session_id and denies non-read memory tools.
An HTTP connection skips the proxy. The hook covers only calls that Codex
actually exposes as PreToolUse events. Use the proxy for nested calls or
clients that omit those events. A marker alone cannot protect direct API
requests, other machines, older binaries or calls already dispatched.
This is a local client policy, not a change to server permissions.

### Extraction

Keep the client’s normal extraction hooks. SessionStart
can still read context and start a sweep for other threads. The marker skips
the entire marked transcript, including earlier unprocessed turns, failed
windows, manual extract (also dry-run) and pending sweeps. The extractor
checks again before context, model and apply requests. No previous notes or
digests are removed. Enable before the first extraction to keep all turns
out of memory.
