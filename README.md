# memd releases

Builds of `memctl` and the memd plugins for Claude Code and Codex, with setup for Cursor. memd is a
shared memory server for coding agents. To use these builds you need a memd
server and a token from its administrator. The server source code is not published.

## memctl

memctl connects the agents on your machine to the memd server. Install it, or
update it later, with:

```sh
curl -fsSL https://raw.githubusercontent.com/dimatock/memd-releases/main/install.sh | sh
```

The script installs the latest release into `~/.local/bin/memctl` and checks
its checksum. `VERSION=vX.Y.Z` picks a release, `BINDIR` another directory:
`curl -fsSL … | VERSION=vX.Y.Z sh`. Builds exist for Linux and macOS, amd64
and arm64, and for Windows, amd64.

On Windows, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/dimatock/memd-releases/main/install.ps1 | iex
```

The script installs `%USERPROFILE%\.local\bin\memctl.exe`, checks its checksum
and adds that folder to the user PATH. `$env:VERSION = 'vX.Y.Z'` picks a
release, `$env:BINDIR` another directory. The Windows build is not code-signed:
SmartScreen or Defender may warn about it, most often when the exe is downloaded
in a browser. Compare it with its `.sha256` from the release before allowing it.

Then log in to your server once per machine. The command asks for the token
without echoing it:

```sh
memctl login https://memd.example.com
```

## Memory reviews (optional)

`memd:report` checks project memory without changing it; `memd:revise` applies confirmed corrections. These commands run in your current agent session. They need no background service or scheduled Archivarius setup.

The plugin packages also contain an optional scheduled runner in `archivarius/`, with its setup guide in `archivarius/README.md`. It can review memory unattended and send a summary when notifications are configured. There is no separate Archivarius download.

Enable it only when you want automatic reviews: ask your agent "Set up nightly memory reviews for this project" and agree on the frequency, client and notifications. Installing the plugin or setting up a project does not enable scheduled audits. Normal memd usage does not require them.

## Claude Code

```sh
claude plugin marketplace add dimatock/memd-releases
claude plugin install memd@memd
```

Restart Claude Code and run `/memd:setup` in a project folder. To update:

```sh
claude plugin marketplace update memd
claude plugin update memd@memd
```

then restart Claude Code. Automatic updates can be turned on in `/plugin`,
Marketplaces, memd.

If you installed the plugin earlier by unpacking `memd-claude-plugin.zip` into
`~/.claude/skills/memd` (or `$CLAUDE_CONFIG_DIR/skills/memd`), remove that
directory: two plugins named memd conflict.

## Kimi Code

Kimi Code 2.10+ on macOS and Linux installs the native plugin directly from this repository. In Kimi, run:

```sh
/plugins install https://github.com/dimatock/memd-releases
```

Run `/plugins reload` or restart Kimi, then open a project and invoke `/skill:memd:setup`. The plugin includes memory context, MCP, extraction hooks and the Archivarius skills. Install the same source again to update it.

When migrating from the manual Kimi setup, remove its memd hook entries from `~/.kimi-code/config.toml` and its `memory` entry from `~/.kimi-code/mcp.json`, preserving unrelated settings.

## Codex

```sh
codex plugin marketplace add dimatock/memd-releases
codex plugin add memd@memd
```

Restart Codex and invoke `$memd:setup` in a project folder; its procedure is
written for Codex on macOS. Codex checks the
marketplace for updates when it starts; `codex plugin marketplace upgrade memd`
does it at once.

If you installed the plugin earlier from `memd-codex-plugin.zip` (marketplace
`memd-local`), it stays enabled beside the new one and duplicates its skills.
Once the new one works, remove it:

```sh
codex plugin remove memd@memd-local
codex plugin marketplace remove memd-local
rm -rf ~/.local/share/memd/memd-codex
```

For ordinary ChatGPT desktop Chat, invoke `$memd:setup-chat` in Codex. It prepares
a private tunnel and autostart using the machine's existing memd login. OpenAI
dashboard actions and write approvals remain subject to the available tools and
your account permissions. Use a matching memctl release with `prepare-chat`.

To let Codex read the revisions of a note without asking each time, install the
`memd-review-versions` wrapper from the release of your memctl and allow it in
`~/.codex/rules/memd-read-only.rules`. It runs only `memctl versions` with a
note name, `--scope` and `--show`, never `--restore` or `--purge`:

```sh
v=$(memctl version | awk 'NR == 1 {print $2}')
cd "$(mktemp -d)"
for f in memd-review-versions memd-review-versions.sha256; do
  curl -fsSLO "https://github.com/dimatock/memd-releases/releases/download/$v/$f"
done
echo "$(cat memd-review-versions.sha256)  memd-review-versions" | shasum -a 256 -c - &&
  install -m 0755 memd-review-versions ~/.local/bin/memd-review-versions
mkdir -p ~/.codex/rules
cat >> ~/.codex/rules/memd-read-only.rules <<'EOF'
prefix_rule(pattern=["memctl", "review", ["queue", "show"]], decision="allow")
prefix_rule(pattern=["memctl", "status"], decision="allow")
prefix_rule(pattern=["memd-review-versions"], decision="allow")
EOF
```

The wrapper needs Bash. Restart Codex to load the rules.

## Cursor

Cursor (the desktop app and the `agent` CLI, on macOS, Linux and Windows) has no
memd plugin. Install memctl and log in as above, then add two user files. Neither
holds a secret.

`~/.cursor/hooks.json` (merge into an existing file):

```json
{
  "version": 1,
  "hooks": {
    "sessionStart":       [{"command": "memctl hook --client cursor", "timeout": 15}],
    "stop":               [{"command": "memctl hook --client cursor", "timeout": 15}],
    "afterAgentResponse": [{"command": "memctl hook --client cursor", "timeout": 15}],
    "preCompact":         [{"command": "memctl hook --client cursor", "timeout": 15}],
    "sessionEnd":         [{"command": "memctl hook --client cursor", "timeout": 15}]
  }
}
```

`~/.cursor/mcp.json`:

```json
{"mcpServers": {"memory": {"type": "stdio", "command": "memctl", "args": ["mcp-proxy"]}}}
```

Quit Cursor completely and start it again. A new chat starts with a block
`# Memory (memd)`, and the `memory` tools work in every chat.

To connect a project, put `.memd/config.json` in its folder. A project set up
with `/memd:setup` in Claude Code or `$memd:setup` in Codex already has one;
otherwise ask your memd administrator for the project key and zone:

```json
{"version": 1, "url": "https://memd.example.com", "project": "<project key>", "scope": "<zone>", "history": true}
```

Sessions are summarized into memory by Cursor's own CLI. Install the `agent` CLI,
run `agent login`, then in the project folder:

```sh
memctl extract --check --client cursor
memctl extract --enable
```

A session is extracted when Cursor compacts it (`/summarize`), otherwise at the
start of a later chat once it has been idle for two hours. `memctl status` in the
project folder shows the project, extraction and the sessions passed over.

What to know:

- Cursor delivers the memory block to the model only in some chats (a Cursor bug).
  The `memory` tools work regardless: ask the agent to search memory.
- A session that touched files of several memd projects nested in the opened
  folder is not extracted; `memctl status` says so.
- The desktop app starts `mcp-proxy` in the home folder, so saves go to your
  default zone unless the agent passes `scope`.

On Windows:

- Hook commands run through PowerShell. If Cursor does not find memctl, give its
  full path with forward slashes in both files:
  `"command": "C:/Users/<you>/.local/bin/memctl.exe hook --client cursor"` and
  `"command": "C:/Users/<you>/.local/bin/memctl.exe"`.
- Save the JSON files as UTF-8. PowerShell's `>` writes UTF-16, which memctl
  does not read.
- Start the `agent` CLI from PowerShell or cmd: under Git Bash Cursor blocks every hook.
- Behind a TLS-inspecting proxy the CLI fails with `self-signed certificate in
  certificate chain`: set `NODE_EXTRA_CA_CERTS` to the proxy's CA file
  (`setx NODE_EXTRA_CA_CERTS C:\path\ca.pem`) and restart Cursor.

## Versions

The plugin and memctl come from one release: update both together. A plugin
and memctl from different releases are reported at session start and by
`memctl status`. Each release on the Releases page also carries the plugin
archives and the memctl builds with their checksums.

## License

See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).
