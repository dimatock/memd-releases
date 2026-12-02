# ChatGPT Chat setup on macOS

This procedure connects ordinary desktop Chat to an existing memd server through
OpenAI Secure MCP Tunnel. It is a private connection, not public marketplace
publication. It does not configure project extraction or replace project setup.

## 1. Discover and reuse

Read `memctl status` and `memctl --help`. Use `memctl prepare-chat` when present;
otherwise update memctl through the normal release installer before continuing.
Never inspect the machine login file or run `memctl mcp-headers` in the session.
Confirm which logged-in server the user wants if several are relevant. Chat's
default is the principal's personal zone, not the current directory's project.

Inspect the existing `local.memd-chat-tunnel` LaunchAgent and non-secret
`~/.local/share/memd/chatgpt-tunnel/connection.json`, when present. Read only
metadata, service status and health endpoints. Reuse compatible resources; stop
on conflicting server, principal or tunnel identity rather than overwriting them.

Review current official [tunnel setup](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
and the installed client's `help quickstart`. Use available OpenAI connectors
first and browser tools for unsupported dashboard actions. When UI access is
unavailable, guide the user through the actual displayed form, one screen at a
time. Keep doing independent local preparation while awaiting UI information.

Done: intended server, personal identity, existing resources and remaining manual
steps are known. A plugin named `memd` does not prove a Chat MCP connection exists.

## 2. Prepare credentials and client

Run `memctl prepare-chat --dir ABSOLUTE_STATE_DIR`, adding `--server URL` only
when selecting a specific existing machine login. The command verifies the login,
personal write access and required tools, then writes a private authorization file.
Its JSON output contains only server, principal, default scope and credential path.
Keep its `connection.json` as the connection identity for repeat runs. The command
ignores shell token overrides and the current project's write default.

Download the official `openai/tunnel-client` release for the machine architecture.
Verify its SHA-256 against the official GitHub release asset digest before running
it. Install it inside the stable private state directory, not `/tmp`. Check the
binary's help for the flags used below; static-token discovery requires version
0.0.21 or a compatible later release.

Reuse the intended Platform tunnel or create it in
https://platform.openai.com/settings/organization/tunnels. Associate the intended
Platform organization and ChatGPT workspace. Save the complete tunnel ID in
non-secret local metadata; it is safe to ask the user for this ID.

The runtime key belongs to a principal with Tunnels Read + Use. In
https://platform.openai.com/settings/organization/api-keys, use a separate restricted
key, Tunnels only (Use / All selected in the tested UI), with a user-selected expiry.
Capture it locally using the packaged `scripts/memd-chat-key` through the user's
interactive terminal. Ask for neither its literal value nor a screenshot of it.
On renewal use the helper's explicit `--replace` option and restart the service.
Use file references to the key in commands and configuration.

Done: verified client, tunnel ID, safe connection metadata and private key files
exist. Credential values have never appeared in chat, argv, manifests or logs.

## 3. Start the persistent connection

Construct the client's arguments from the non-secret metadata returned above:

```text
run
--control-plane.tunnel-id TUNNEL_ID
--control-plane.api-key file:OPENAI_KEY_PATH
--mcp.server-url SERVER/mcp
--mcp.oauth-discovery disabled
--mcp.extra-headers Authorization: file:MEMD_AUTHORIZATION_PATH
--mcp.discovery-extra-headers Authorization: file:MEMD_AUTHORIZATION_PATH
--mcp.extra-headers X-Memd-Default-Scope: PERSONAL_SCOPE
--health.listen-addr 127.0.0.1:0
--health.url-file STATE_DIR/health.url
```

Each header value is one argv item; generate a plist with `plistlib` rather than
shell-interpolating values. Create a per-user LaunchAgent named
`local.memd-chat-tunnel` with the stable binary, these arguments, RunAtLoad,
KeepAlive, ThrottleInterval 30 and Umask 077. Keep state/credentials directories
0700 and credential/log/plist files 0600. Validate with `plutil -lint`. Preserve an
existing compatible service and its credentials; apply only necessary changes.
Stop a known foreground client before starting the service; identify its exact
executable and PID from the loopback health port instead of using broad pkill.

Check `launchctl print`, `/readyz` and `/health/control-plane`. Ready alone is not
enough: require a successful poll and no authentication failure. Read the client's
server initialization event for memd identity/version. Keep raw HTTP logging off.
An initial demo stub is optional when isolating a connection problem, not an
obligatory user step. Mac sleep, shutdown, network loss and key expiry stop access.

Done: the persistent runtime is running, ready and polling the intended tunnel.

## 4. Connect and verify Chat

Reuse the matching ChatGPT plugin, or add a custom MCP server with Connection:
Tunnel, the same ID, and No authentication. The client supplies the existing memd
authorization locally; server auth stays enabled. This connection uses one memd
identity for every caller: keep tunnel/plugin access limited to its intended owner.

For a new connection, use the packaged [memd-chat icon](../assets/memd-chat.png)
when the form offers an icon upload. It is a 128 × 128 PNG under the form's 10 KB
limit. Preserve an existing connection's icon unless the user asks to change it.

Refresh tools after changing the upstream. Verify a real memory_search and
memory_get in a new ordinary desktop Chat. Test another new Chat without selecting
the plugin, then explicit saving and saving a useful durable setup fact without
a save command. Confirm the resulting note and revision through memory_get in
the intended personal zone; do not rely solely on the assistant's success text.
Keep useful test notes, avoid duplicates and do not invent facts for a test.

ChatGPT may request write approval or flag note-writing guidance as suspicious.
Explain the observed prompt and its scope. Let the user choose any persistent
permission. Preserve truthful write/destructive annotations and the user's existing
permission settings. A warning is not evidence that an operation was executed.

Done: host calls and saved revisions are confirmed. Report working behavior,
service location, renewal procedure and any remaining client limitation. Do not
claim guaranteed automatic tool selection across every conversation.
