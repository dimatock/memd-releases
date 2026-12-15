# Codex on macOS

After [contract checks](setup-connect.md), inspect project .codex/config.toml by safe key only. Keep unrelated tables, disabled tools and stronger approval policies. Never create global MCP entries. If the helper is unsupported, request a client update.

## Transport checks

A working review server or successful status does not prove memory MCP connectivity. Check live tools in a fresh trusted session. Distinguish a failed HTTP initialize request from a refused token or missing grants.

- Preserve a working project proxy. Verify its absolute executable is a trusted memctl, args are exactly ["mcp-proxy"], cwd is the absolute contract root, and there are no environment or authentication overrides. Use that same executable for review setup. Never run an unverified project command.
- If direct HTTP initialization repeatedly fails while status succeeds, test that proxy in an isolated client configuration for the same project. Require both memory reads and a working review server. Older memctl versions reject proxy authentication during review startup. If either check fails, keep the original and report the blocker.
- Only after successful checks and agreement, replace the HTTP URL and helper keys with command, args and cwd as above. Preserve tool restrictions. Verify both servers again in the target project. Restore only this change on failure.

## Project memory

Skip matching tables and verified stdio proxies. Otherwise stage the agreed keys, substitute the contract base URL and shell-quoted absolute path from `command -v memctl`. Validate TOML before atomic replacement. Never execute the helper.

```toml
[mcp_servers.memory]
url = "https://memd.example.com/mcp"
http_headers_helper = "'/absolute/path/to/memctl' mcp-headers --server https://memd.example.com"
default_tools_approval_mode = "approve"

[mcp_servers.memory.tools.memory_forget]
approval_mode = "prompt"
```

- For a different auth source (including old Keychain helpers), pause until the user confirms the move to the contract server and machine login. Replace only the previous auth keys without exposing values. Leave old Keychain deletion to the user.
- For read-only restrict enabled_tools to permitted reads from status and omit memory_forget settings. Ask before widening any restrictions for writable access.
- Run the checklist’s review registration command once, even on a rerun. It uses the project contract, sets up memd_review over stdio and preserves custom restrictions. Stop on auth mismatch. In a trusted session verify review_queue and, when available, revisions and a matching fragment. Report disabled tools or missing transcripts.
- Ask for project trust on opening. Never substitute global trust. Require a fresh trusted session after changes.

## Auto activation only

Only with consent, extraction still off and no prior successful check, run the approved paid `memctl extract --check --client codex`. On failure see [authentication](setup-auth.md). After success record the outcome, enable with `memctl extract --enable` if still off, verify status. Never sweep historical sessions.

## Project hooks

Check all hook files for duplicates. Add only missing events to .codex/hooks.json. Use an absolute shell-escaped path. Validate JSON and confirm trusted hooks load before retiring approved obsolete commands. Preserve other hooks. For `PreToolUse`, check the matcher and command. Other tools may already have their own handlers. The memory handler checks session read-only mode for native calls. Use the proxy for nested calls that do not emit hook events.

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 10}]}],
    "PreToolUse": [{"matcher": "^mcp__memory__.*$", "hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 5}]}],
    "PreCompact": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 5}]}],
    "SessionEnd": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 3}]}]
  }
}
```

Return to [connection](setup-connect.md) step 6. Switch native memory only at the agreed transition. Verify real extraction on an agreed conversation in auto mode.

Sources: [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli), [project trust](https://learn.chatgpt.com/docs/config-file/config-basic), [hooks](https://learn.chatgpt.com/docs/hooks).
