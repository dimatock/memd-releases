# ChatGPT Chat setup on macOS

This procedure connects ordinary desktop Chat to an existing memd server through
OpenAI Secure MCP Tunnel. It is a private connection, not public marketplace
publication. It does not configure project extraction or replace project setup.

## User experience

Run setup as one resumable operation. Tell the user the current stage and the
next required action; keep terminal commands, paths and diagnostics in tool calls
unless the user must execute them. Recheck saved resources on every invocation.
Continue completed local steps automatically instead of asking for approval again.

Use available browser tools to inspect and fill non-secret OpenAI forms. When a
sign-in, secret display or confirmation needs the user, use the browser's supported
handoff and resume after they return control. With no browser access, disclose one
form at a time using the field guides below. Never request screenshots containing
revealed keys. Complete independent local preparation while awaiting user input.

The normal personal flow needs only a runtime key. Create the tunnel through the
dashboard; do not make a new user create an additional admin key just to automate
that form. If the user already has an authorized administrative setup and requests
API provisioning, inspect the installed client's `admin tunnels` help and reuse it.
Keep admin credentials out of the runtime and apply the same secret-input rules.

Report these stages in the user's language: prerequisites, local preparation,
OpenAI connection, Chat verification. Show only remaining user actions. Creating
the tunnel/key and adding the Chat plugin are separate forms, not three completed
connections. No OAuth server is required for this setup.

## 1. Discover and reuse

### Permissions checkpoint

Inspect the session's execution environment, sandbox and approval capabilities.
Setup needs network access to the selected memd server and OpenAI/GitHub, plus
writes to the user's private state directory and `~/Library/LaunchAgents`.
Being in desktop Work alone does not grant those capabilities.

Before installation or credential preparation, run the packaged
[preflight helper](../scripts/memd-chat-preflight) in the current session:

```text
python3 ABSOLUTE_PLUGIN_DIR/scripts/memd-chat-preflight --server MEMD_BASE_URL
```

Use the non-secret server URL from existing instructions or `memctl status`
(which prints it even when its network check fails). The helper makes an
unauthenticated health request and temporary write probes for state and
LaunchAgents. It removes its probe files and newly created empty directories;
it never reads credentials or installs a service. Exit 0 means these probes
passed; exit 2 means prerequisites are missing. It cannot determine the host's
approval policy or whether GitHub/OpenAI access will be allowed later.

Combine its JSON with the authoritative session/tool context, and show a small
table: local macOS, memd network, state write, LaunchAgent write, and ability to
request approval. If any probe fails and approval is forbidden/unavailable,
report **Blocked before installation**, name the denied capabilities, and give
the continuation brief for an authorized local session. Do not request keys or
create setup resources first. If approval capability is unknown, establish it
through the host's supported mechanism; do not assume desktop Work permits it.

Start ordinary checks in the sandbox. If a necessary command returns
`operation not permitted`, `Operation not permitted` or an equivalent sandbox
denial, preserve that result and request narrowly scoped elevated execution
through the host's approval mechanism when available. With `exec_command`, use
`sandbox_permissions: "require_escalated"` and explain the required network or
file access. Batch independent reads with the same permissions; keep setup
mutations separate. Proceed after approval and verify the actual command result.

Check whether escalation was offered, denied or unavailable before reporting
that the session cannot continue. A denied or prohibited request is a real
boundary: do not retry through another tool, change global permissions or perform
the operation in a terminal app to evade it. Explain the exact missing capability.
If the user can choose an approval mode, direct them to the session's permissions
control (or `/permissions` in Codex CLI) and a mode that permits approval requests.
Full access is not a prerequisite. For a managed restriction, use the authorized
administrator route or a separately authorized local Codex session.

When blocked in desktop Work, include concrete next steps in the final answer;
"use an authorized local session" alone is insufficient. For a personal computer
where local Codex CLI use is permitted, show this localized instruction:

1. Open Terminal or iTerm on your computer.
2. Run:

   ```bash
   codex --sandbox workspace-write --ask-for-approval on-request '$memd:setup-chat'
   ```

3. Review and approve the requested network and service-directory access.

Explain that the command starts a separate local setup session with approval
requests enabled; it does not change the current Work session's policy. Keep the
single quotes around the skill name so the shell does not expand `$memd`.
If `codex` is not found, guide installation of Codex CLI before retrying. If a
managed policy prohibits local setup or still denies approval, stop and refer to
the administrator rather than suggesting a sandbox bypass.

When a different session is required, provide a continuation brief containing
only non-secret server/resource identifiers, completed steps and remaining steps.
Recheck existing resources there; do not make the user repeat completed setup.
An unsuccessful sandbox connection does not establish that memd is offline.

### Existing connection

Read `memctl status` and `memctl --help`. Use `memctl prepare-chat` when present;
otherwise update memctl through the normal release installer before continuing.
Never inspect the machine login file or run `memctl mcp-headers` in the session.
Confirm which logged-in server the user wants if several are relevant. Chat's
default is the principal's personal zone, not the current directory's project.

Inspect the existing `local.memd-chat-tunnel` LaunchAgent and non-secret
`~/.local/share/memd/chatgpt-tunnel/connection.json`, when present. Read only
metadata, service status and health endpoints. Reuse compatible resources; stop
on conflicting server, principal or tunnel identity rather than overwriting them.
Use the packaged [service helper](../scripts/memd-chat-service) for a bounded
non-secret status report:

```text
python3 ABSOLUTE_PLUGIN_DIR/scripts/memd-chat-service status --state-dir ABSOLUTE_STATE_DIR
```

An exit 2 with `next_action: install` is expected before first installation. If
the service is healthy, reuse it and continue at Chat verification. Do not request
a new runtime key or recreate a tunnel just because setup was invoked again.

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

Before asking the user to create a tunnel, show the URL, the **Create tunnel**
button and this field-by-field guide in the user's language. Give copyable values;
do not merely say "create a tunnel" or wait for the user to ask about each field.

| Field | What to enter or select |
| --- | --- |
| **Name** | `memd-chat` (or a distinct name if that name already exists). |
| **Description** | `Private connection between ChatGPT and my memd memory server` |
| **Organizations** | The Platform organization owning this connection. For personal setup, select your own **Personal** organization; keep it if already selected and correct. |
| **ChatGPT workspaces** | The workspace where you will use memd in ChatGPT. Select the matching workspace from the list; a Platform organization alone is insufficient. |
| **Restrict client network access** | For personal setup without a required network allowlist, leave unchecked. For a managed workspace, preserve the organization's policy and use its approved ingress networks; do not guess network values. |

If the workspace is displayed only as an ID, explain that the ID identifies the
workspace, not the tunnel or an API key. Confirm it belongs to the intended
ChatGPT workspace; a single available option is not proof of the correct mapping.
If the intended workspace is absent or cannot be identified, stop this step and
help resolve its association instead of selecting an arbitrary workspace.

After the fields are filled, ask the user to click **Create** and copy the full
`tunnel_...` ID from the resulting tunnel details. State explicitly that this ID
can be sent in chat, whereas the OpenAI secret key must stay in local hidden input.
If a suitable tunnel already exists, verify its associations and reuse its ID;
do not make the user create another one. Describe this form as tunnel creation,
separate from API-key creation and the later ChatGPT plugin form.

The runtime key belongs to a principal with Tunnels Read + Use. In
https://platform.openai.com/settings/organization/api-keys, use a separate restricted
key, Tunnels only (Use / All selected in the tested UI), with a user-selected expiry.
Before opening **Create new secret key**, show the API-keys URL and this guide in
the user's language. Match current labels to the form; do not assume that choosing
**Restricted** alone grants the required permissions.

| Field | What to enter or select |
| --- | --- |
| **Owned by** | For personal setup, **You**. Use **Service account** only for an explicitly intended managed service identity with the required organization tunnel role. |
| **Name** | `memd-chat-tunnel` (or a distinct name identifying this connection). |
| **Project** | A project in the Platform organization associated with the tunnel. For a personal setup, **Default project** is suitable if that is the intended project. This is an OpenAI project, not a memd memory zone or ChatGPT workspace. |
| **Expiry / Срок действия** | Suggest **30 days** for the test and let the user choose. Explain that expiry stops the connection until the key is renewed; record the actual expiry if shown. Do not silently choose **Never**. |
| **Permissions** | **Restricted**, then find **Tunnels**. Leave unrelated categories at **None**. |
| **Tunnels** | Enable **Read** and **Use**. In the tested UI, selecting **Use** displays **All selected** for this category; confirm both Read and Use are included. This does not mean choosing global **Permissions → All**. Runtime does not require **Manage**. |

If the form shows only **Read** and **Use** for Tunnels, explain those two choices
directly. If the labels differ or a required permission is absent, inspect the
current form/help before proceeding. A project-key permission selection does not
replace the principal's organization-level tunnel role; resolve missing role
access through the organization owner rather than enabling all API permissions.

After the fields are filled, ask the user to click **Create secret key**. Before
they do so, explain where the key will go: copy it from the one-time display into
the packaged helper's hidden local terminal prompt. Never ask them to paste it
into this chat or send a screenshot of the revealed key. Prepare that local input
step before asking them to close the one-time key display. Ask only for a
non-secret completion such as "key saved" and verify the helper's result.

Capture it locally using the packaged `scripts/memd-chat-key` through the user's
interactive terminal. Ask for neither its literal value nor a screenshot of it.
On renewal use the helper's explicit `--replace` option and restart the service.
Use file references to the key in commands and configuration.

Done: verified client, tunnel ID, safe connection metadata and private key files
exist. Credential values have never appeared in chat, argv, manifests or logs.

## 3. Start the persistent connection

Stop a known foreground client before starting the service; identify its exact
executable and PID from the loopback health port instead of using broad pkill.

Install and start the service with the packaged helper, using the verified client
already installed inside the state directory and the complete tunnel ID:

```text
python3 ABSOLUTE_PLUGIN_DIR/scripts/memd-chat-service install --state-dir ABSOLUTE_STATE_DIR --client ABSOLUTE_CLIENT_PATH --tunnel-id TUNNEL_ID --wait 45
```

Store the runtime key at `STATE_DIR/credentials/openai-runtime.key` with the key
helper. `connection.json` and the memd authorization file come from `prepare-chat`.
The service helper reads metadata and file permissions, never credential values.
It generates argv with file references, private logs and a private LaunchAgent
with RunAtLoad/KeepAlive, preserving an identical existing plist. A different
configuration or unsafe credential permissions stops installation without
overwriting the existing connection. Inspect the conflict before choosing a repair;
do not remove the service or credentials automatically to force setup through.

The helper returns JSON and exits 0 only for a running LaunchAgent, `/readyz` 200,
and a successful poll within 90 seconds with no consecutive failures. It waits at
most the requested interval (plus bounded local requests); exit 2 means unfinished,
not an instruction to reinstall. Unknown health schemas remain unverified. It
never marks Chat verified merely because transport works.

| `next_action` | Agent action |
| --- | --- |
| `install` | Finish missing prerequisites and run installation; preserve existing resources. |
| `inspect_service` | Inspect bounded launchctl state and private logs for a stopped or restarting process. |
| `inspect_health` | Read bounded MCP/control-plane health. For observed 401/403, verify runtime-key expiry and Tunnels Read + Use; renew only when needed. For network failures, check reachability. Preserve resources during transient failures. |
| `check_local_files_and_permissions` | Resolve the reported missing file, permission or identity conflict before retrying. |
| `verify_chat` | Continue with the real Chat calls below. |

Read the client's
server initialization event for memd identity/version. Keep raw HTTP logging off.
An initial demo stub is optional when isolating a connection problem, not an
obligatory user step. Mac sleep, shutdown, network loss and key expiry stop access.

Done: the persistent runtime is running, ready and polling the intended tunnel.

### Renew an expired runtime key

Keep the tunnel, memd login and Chat plugin. Open the runtime-key form above and
capture the replacement with `memd-chat-key --file ABSOLUTE_STATE_DIR/credentials/openai-runtime.key --replace`
in the user's interactive terminal. Then run:

```text
python3 ABSOLUTE_PLUGIN_DIR/scripts/memd-chat-service restart --state-dir ABSOLUTE_STATE_DIR --wait 45
```

The explicit restart reloads the file-backed key. Check the returned status and
make a real Chat call before reporting renewal complete.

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
