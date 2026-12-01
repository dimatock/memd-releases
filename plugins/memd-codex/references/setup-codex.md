# Connect Codex on macOS

Use URL, project key, scope, personalScope, history, and readOnly from the agreed .memd/config.json. The administrator assigns the principal; macOS username does not determine it. Steps 1–3 of Connect in the [setup procedure](setup.md) (token, contract, check) apply as written: the machine's one token for the server, entered with `memctl login`, serves Codex and Claude Code alike. This file replaces the Claude Code steps that follow them.

## Project MCP

Update only memd sections in <project-folder>/.codex/config.toml. Substitute the URL and the absolute path from `command -v memctl`; preserve other MCP servers and more specific tool policies:

```toml
[mcp_servers.memory]
url = "https://memd.example.com/mcp"
http_headers_helper = "'/absolute/path/to/memctl' mcp-headers --server https://memd.example.com"
default_tools_approval_mode = "approve"

[mcp_servers.memory.tools.memory_forget]
approval_mode = "prompt"
```

The helper reads the token from the machine's memctl configuration at connection time and takes the project's zone from the contract of the session's directory, so the file holds no secret and no zone. `--server` names the server this entry points at: a token goes only to the server that issued it. If http_headers_helper is unsupported, request a client update rather than embedding a secret in TOML.

For readOnly, set enabled_tools to permitted read tools from `memctl status` and remove memory_forget settings: this list is what keeps the project to reading, since the machine's one token may write for other projects and the server refuses nothing the token allows. For a writable contract, an enabled_tools list without the write tools keeps the project from writing: show it and widen it only on the user's confirmation. Preserve stricter project restrictions.

After applying the approved memory entry, run `memctl setup-codex-review --dir <absolute-project-folder>`. Include this step on repeated setup, including projects already connected with no migration or extraction work pending. The command uses the existing project contract and installs the `memd_review` stdio server in that project's TOML. It enables `connection_status`, `review_queue`, `review_versions` and `review_fragment` with `default_tools_approval_mode = "writes"`, or preserves a narrower allowlist, disabled tools and stronger approval settings already present. It upgrades the previous complete three-tool default to include `connection_status`; explicitly narrower allowlists remain narrower. The command writes no credentials. It does not need a connection to memd.

If setup reports a different authorization source, show the proposed move to the contract server and the shared machine login. Keep the existing memory entry and pause review setup until the user confirms that move. After confirmation, replace the previous authorization source by key without opening or printing its value, preserve the memory tool policies, and rerun `setup-codex-review`. Both MCP servers then use the machine login for the contract server, even if the shell exports a different memd login.

Project config loads only for trusted folders. Ask the user to accept trust on opening or update only [projects."<actual-absolute-path>"] with trust_level = "trusted" in user ~/.codex/config.toml. Never create global [mcp_servers.memory]. Validate TOML before starting the new session; check its syntax only and never run the helper command: it prints the token.

## An older setup

An earlier version of this procedure kept a token per project in a Keychain entry, read by a shell one-liner in http_headers_helper, and registered the folder with `memctl setup --project`. Replace that helper line with the one above. The memctl configuration such a setup left is converted by one `memctl login <url>` (step 1 of the setup procedure). Name the Keychain entry to the user as no longer read by anything set up here; deleting it is their decision.

## Extractor authentication

In auto mode, check extractor login. Include this small paid hook-condition `codex exec` call in the approved plan:

```sh
memctl extract --check --client codex
```

codex login stores credentials in ~/.codex and needs no extra configuration. Environment-based login may fail the check. Terminal PATH checks cannot detect hook PATH failures; status reports health: missing, fixed by an absolute path. For either issue, propose an extractor block in ~/.config/memd/config.json (key file mode 0600; the user supplies its value):

```json
"extractor": {"codex": {"path": "/opt/homebrew/bin/codex", "env_files": ["~/.config/memd/codex.env"], "env_keys": ["CODEX_API_KEY"]}}
```

See the extraction CLI authentication reference. Never read/print key values. That file also holds tokens: propose the block for the user to add, never open or print the file.

## Extract new sessions

In auto mode, after the login check, run `memctl extract --enable` in the project folder. It refuses a contract without history or a token that cannot write the project zone, and says why. Consent covers sessions started from that moment; an extraction already on keeps its start. Keep native memory active until a real extraction succeeds. Preserve user or unrelated hooks. Check for duplicate commands across hook files.

If project memctl hooks are absent, add only project .codex/hooks.json entries, preserving other events/commands. Replace the placeholder with a stable absolute memctl path, shell-escaped:

```json
{
  "hooks": {
    "SessionStart": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 10}]}],
    "PreCompact": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 5}]}],
    "SessionEnd": [{"hooks": [{"type": "command", "command": "'<absolute-memctl-path>' hook", "timeout": 3}]}]
  }
}
```

The new session must trust project hooks. Verify loading/status; test extraction only on an agreed conversation in this project. Never use a global pending sweep for verification.

Return to shared project-instruction/verification steps, then perform [migration and project memory switch](setup-memory.md). Change features.memories and memories.use_memories/generate_memories only at transition completion in the same project TOML. Preserve user configuration. Old-session tools do not prove new-project connectivity. Empty reads are valid; create/delete no test notes. For unauthorized, run `memctl status` in the project folder: it names a missing or refused token. Bearer tokens need no codex mcp login OAuth flow.

In the new trusted Codex session, verify `memd_review` with `review_queue`. If an existing item has available evidence, read its revisions and request one matching fragment. Use the existing Codex approval settings. Report an intentionally disabled tool or a missing local transcript as such.

Sources: [MCP](https://learn.chatgpt.com/docs/extend/mcp?surface=cli), [project trust](https://learn.chatgpt.com/docs/config-file/config-basic), [hooks](https://learn.chatgpt.com/docs/hooks).
