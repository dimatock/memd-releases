# Connect a project to memd

The argument is a project folder; default to the current working directory. Resolve symlinks to an existing absolute path. This setup is prompt-driven: inspect first, show proposed changes, and obtain approval before writing. Everything setup writes is free of secrets: the token is typed once per machine into `memctl login`, in the user's own terminal, and never appears in the chat.

## User-facing language

Use the language explicitly requested by the user. Otherwise, use the language of the current request. For command-only invocations, including commands with only a path, use the language of the most recent earlier user message that establishes one.

Use the selected language for clarifications, progress updates, reports, and final replies. Keep the required output formats and quote tool messages verbatim.

## Contract

Project configuration lives in `.memd/config.json` and may be committed. Example for writable setup with auto extraction:

```json
{
  "version": 1,
  "url": "https://memd.example.com",
  "project": "gitlab.example.com/team/service",
  "scope": "team",
  "personalScope": true,
  "history": true,
  "readOnly": false
}
```

- `url`: server base URL without `/mcp`.
- `project`: stable knowledge identifier, not an access boundary.
- `scope`: project zone and default write destination.
- `personalScope`: whether `user:<principal>` may hold general preferences.
- `history`: whether the project uses `history_*`. Auto extraction requires `history: true` and a token granting `history_recent`.
- `readOnly`: reading only; write scope and default write zone are unnecessary.

The contract excludes principal, token, device label, and local path. Zones determine who may read/write; never infer a zone from the folder name. Every checkout and worktree of the project on a machine shares the contract's server, zone and extraction consent.

## 1. Inspect

- Run `memctl status` in the target folder; it prints no secret. It names the server, the principal, the zones and tools of this machine's token, the project key, whether extraction is on, and what kind of `memory` server Claude Code has for the folder. `no token for <url>` and a folder without a contract are normal starting points. A config `written by memctl before v0.11` stops status before anything else: take Connect step 1 first (`memctl login <url>` with the contract's server, otherwise the one status names), ask the user to paste what it printed (it holds no secret) and act on any line that names this project or its server, then run status again. If `memctl -h` lists no `login`, or status reports the plugin and memctl from different releases, stop with **waiting for compatible memctl** and tell the user how to update the older of the two: memctl with `curl -fsSL https://raw.githubusercontent.com/dimatock/memd-releases/main/install.sh | sh` (`| VERSION=vX.Y.Z sh` for the plugin's release), the plugin with `claude plugin marketplace update memd` and `claude plugin update memd@memd` in Claude Code or `codex plugin marketplace upgrade memd` in Codex, then a restart.
- Read existing `.memd/config.json`, `CLAUDE.md`/`AGENTS.md`, and the project's hook settings. Preserve unrelated rules, servers and hooks. Leave unread, even through a jq/sed/python mask: `~/.config/memd/config.json` and every copy of it (`config.json.*`), `~/.claude.json` and `$CLAUDE_CONFIG_DIR/.claude.json`, `claude mcp get` output and the `headers` of MCP entries; they hold tokens. Read and change Claude Code settings files by key only (`jq '.permissions.deny' <file>` to read, `jq '<expr>' <file> > <file>.tmp && mv <file>.tmp <file>` to write), never open the whole file: its `env` may hold login tokens. This applies to steps 5 and 6 and to the migration procedure.
- Preserve the key in `.memd/config.json` or the configured override in `memctl status` (`project … (configured)`). Compare with project instructions; show conflicts before writing. For a new project without a key, use git origin; clarify forks, mirrors, monorepos, and non-git folders. A legacy `~/…` key remains valid after a move. Never replace it with the new path/origin or automatically migrate notes.
- If access is unspecified, ask who should read/write: only the user, a team, or read-only members. Preserve agreed scopes and `personalScope` in the plan. A personal zone does not replace a shared zone.
- Detect native memory and unfinished migrations. Read the [migration procedure](setup-memory.md): discover sources before planning. Preserve user settings.

## 2. Confirm the plan

Determine the mode before agreeing on the contract. For normal writable setup (`auto`), propose `history: true` and obtain explicit approval for session history access and for extraction: this machine's sessions of the project are sent to the server from the moment of consent. Include the small paid model check in the plan. For explicitly selected MCP-only or read-only setup, `history: false` is valid.

When resuming from `.memd/setup-transfer.json`, use its recorded mode. If it says `mode: auto` and the contract has `history: false` or omits `history`, stop before any paid check or extraction activation and show the required contract change. Preserve `auto` unless the user explicitly chooses another mode.

Choose where the `memory` server entry lives. The default is the user's own entry for this project (local scope): collaborators are not affected. Propose a committed `.mcp.json` only when the user says the repository's whole team uses memd: every collaborator then gets an approval prompt and needs memctl with a token.

One token per server serves the whole machine. Compare what `memctl status` shows with the contract. In a project folder status shows the project's zone as the default. The request for a new token needs the token's own default zone and hidden projects: they show in `MEMD_URL=<server-base-url> memctl status` run in the home directory, with the contract's server as the URL. Compare: the project zone readable and, unless read-only, writable; the personal zone only with `personalScope`; `history_*` when `history` is true. When something is missing, fill out this request for the administrator, naming the token id from status when the machine has one:

```text
Server URL: <server-base-url>
Principal: <principal>
Token: <id of this machine's token to widen | "new, replacing <id>" | "new, for <device>">
Read zones: <for a token to widen, the zones to add; for a new one, every zone it must read>
Write zones: <the same for writing>
Default zone: <for a new one, the present token's default from status>
Hidden projects: <for a new one, the present token's hidden projects from status, or none>
History: <true|false>
```

The administrator widens an existing token with `memctl admin token-zones <id> --add <zones>` (`--add-read` for reading only), or issues one with `memctl admin token-new --principal "<principal>" --label "<device>" --read "<read-zones>" --write "<write-zones>" --default-zone "<zone>" [--deny "<prefixes>"] [--history] --admin=false`. History cannot be added to an existing token: it takes a new one. A new token replaces the machine's token for every project on that server, so its request carries everything status shows now (the zones read and written, the default zone, the hidden projects, history when the present token has it) together with what is added: a list of the additions alone would cut the other projects off. A new secret reaches the user through a secure channel, never the chat. Never run `memctl admin token-new` yourself, even when the user is the administrator: it prints the secret into the session. Give the user the command for a terminal of their own.

Show the draft contract, the `memory` entry and its scope, the instruction block, the hooks of an older setup to remove, and the migration plan for discovered sources. Create files only after approval. On repeated setup, update owned sections in place and preserve the migration journal. The extraction consent is preserved while the mode stays `auto`; an explicit change to MCP-only or read-only withdraws it (Connect, step 2, for both clients), and the plan says so.

## 3. Connect

The invoking skill specifies the client. Steps 1–3 are the same for both. For Codex, read [Codex setup](setup-codex.md) and use that flow instead of steps 4–8.

Never use `set -x`, print a token, read one into a variable or a command, or put one in `.memd/config.json`, `.mcp.json`, `.codex/config.toml`, instructions, or memory. `memctl mcp-headers` prints the token: only the client (Claude Code or Codex) runs it at connection; never run it in this session, not even to test an entry. Do not create/delete test notes.

In this order:

1. **Token.** When status reports `no token for <url>`, `memd is not configured`, or a config `written by memctl before v0.11`, or the administrator issued a new one, ask the user to run `memctl login <url>` in a terminal of their own. On an older config it converts it once and keeps the old file next to it; show the user what it printed. It asks for the token without echo, stores it only after the server accepts it, and makes it the machine's one token for that server, a folder set up earlier with its own included. Until `memctl status` succeeds, stop with **waiting for token**.
2. **Contract.** Write the agreed `.memd/config.json`. In explicitly chosen MCP-only or read-only mode, then run `memctl extract --disable` in the target folder, whatever status shows: consent is kept by project key, and another checkout of the project may still be extracted under it.
3. **Check.** Run `memctl status` in the target folder again. Done when it shows the agreed server and project key, the project zone as the write default (for read-only, the zone only among the readable ones), and every zone and tool the plan needs. Otherwise return to the token request. For read-only, status may add that the token writes: the machine's one token serves its writable projects too, so the server refuses no save from this one. Tell the user that the client's tool settings below are what keeps the project to reading.
4. **Memory server.** Status names each `memory` server Claude Code has for the folder, with its scope: `(local scope)` is the user's own entry, `(.mcp.json)` the repository's. A line that ends in `headers from a helper`, with nothing after it, is the entry this step writes, for this server and this memctl. When the agreed scope has such a line, leave it and go on. Otherwise, from the target folder, register the entry in the agreed scope; the helper prints the headers at each connection, so the entry holds no secret:

   ```sh
   claude mcp add-json memory '{"type":"http","url":"<server-base-url>/mcp","headersHelper":"<memctl> mcp-headers"}' --scope local
   ```

   `<memctl>` is the absolute path from `command -v memctl`: Claude Code may start with a shorter PATH than the terminal. For the agreed shared entry use `--scope project` and the bare name `memctl`: each collaborator's Claude Code must find memctl on its PATH, which a session started outside a terminal may lack. Registering over an existing entry of the same scope fails. When status showed any other entry in the agreed scope (a token in it, a helper for another server, one that is not this memctl's or whose command is missing), show that line, and on the user's confirmation remove the entry first with `claude mcp remove memory --scope local` (`--scope project` for a shared one). An entry in the other scope is not a substitute: with a shared entry agreed, the user's own entry serves nobody else and overrides the shared one for this user, so offer to remove it once the shared one is written. A machine-wide entry with a token in it (`memctl status` run in the home directory names it) is the user's for every folder: offer to replace it the same way with `--scope user` and the helper, and leave it when they decline.
5. **Tool permissions.** Read `permissions.allow`, `permissions.ask` and `permissions.deny` by key in `<project>/.claude/settings.local.json` and `<project>/.claude/settings.json`. On initial and repeated setup, add `"mcp__memory__*"` and `"ToolSearch"` to `permissions.allow` in the local file, without duplicates and preserving other fields. These allow memory server tools and tool discovery without per-call approval; existing ask/deny rules take precedence and must be preserved. For a read-only contract, also add `"mcp__memory__memory_save"` and `"mcp__memory__memory_forget"` to the local `permissions.deny`, without duplicates: these explicit denies override the server-wide allow, so Claude Code offers the session neither write tool. The shared file is the repository's team's to restrict, not setup's. For a writable contract, either write-tool deny found in these files keeps the project from writing. It is what an earlier read-only setup wrote or the user's own restriction: show the entries and remove them only on the user's confirmation, leaving every other rule. Done when both allow entries are present and a read-only contract has both write-tool denies; report any existing ask/deny rules that still restrict the allowed tools.
6. **Hooks.** The plugin carries the hooks. Remove the `memctl hook` commands an older setup wrote into `<project>/.claude/settings.local.json`, preserving every other hook. Offer the same for the user's `settings.json`, showing the entries; it is the user's file and their decision.
7. **Extraction** (auto mode). Run `memctl extract --check`, the small paid call from the plan; on `FAIL` show the user an `extractor` block (`path`, `env_files`, `env_keys`, shaped as in [Codex setup](setup-codex.md), "Extractor authentication") to add to `~/.config/memd/config.json` themselves; never open, edit or print that file. Then run `memctl extract --enable` in the target folder. It refuses a contract without history or a token that cannot write the project zone, and says why. Done when `memctl status` shows `extraction on`.
8. **Native memory.** With no old memory to transfer, switch it off for this project now, as the [migration procedure](setup-memory.md) describes. Otherwise leave it on until the transfer is verified.

## 4. Write project instructions

For Codex, update or create `AGENTS.md`. For Claude Code, update an existing `CLAUDE.md`, otherwise `AGENTS.md`; ask which to create if neither exists. Preserve other sections. Add/update one `## Memory (memd)` section using this template; remove write instructions for read-only:

```markdown
## Memory (memd)

- Project key: `<project>`. Project scope: `<scope>`.
- Use `memory_search`/`memory_list` with this project filter; read full notes with
  `memory_get`. List accepted decisions with `memory_list(project=<project>, type="decision")`.
- Save project facts as `project`, operational knowledge as `reference`, and explicitly
  accepted decisions as `decision`, using the project key and default scope.
- Before replacing an existing note, read it with `memory_get`, merge the current text and
  pass its current `rev` to `memory_save`. Do not create a duplicate after a conflict.
- Never store secret values. Do not move notes between zones. Use `memory_forget` only
  when the user explicitly asks. If MCP is unavailable, report that nothing was saved.
- Check the memd connection with `memctl status`; it prints no secret. Never read or print
  `~/.config/memd/config.json` or its copies, `.claude.json` or MCP `headers`, not even
  masked, and never run `memctl mcp-headers`: they hold tokens.
```

With `personalScope: true`, add:

```markdown
- General user preferences may use `type: user`/`feedback` and scope `user:<principal>`
  only when that personal zone is granted to the current token. Project knowledge stays
  in the project scope.
```

With `personalScope: false`, omit personal-zone writing. For read-only, retain read rules and the write prohibition only. Scheduling and subagent configuration are outside setup scope.

## 5. Verify

Claude Code connects MCP servers when a session starts, so setup takes one new session in the target folder. Ask the user to open it and accept the folder's trust prompt: before that the helper does not run and `memory` connects without a token. There, check that `memory` is connected and run `memory_list` with the project filter, then with `project + type="decision"`. Empty results are valid. For read-only, check that the session is offered neither `memory_save` nor `memory_forget`; for a project made writable again, that it is offered both. A `## memd setup` block at the top of that session names what is still wrong with the entry. An old session from another project is not a substitute.

With old memory to transfer, perform the agreed migration, extraction verification, and switch in that session using the [migration procedure](setup-memory.md); keep native memory active while waiting. After successful transfer, ask whether to delete originals and retain them until answered.

Normal setup does not end at MCP connection. If extraction verification fails, keep native memory and sources and report **transition incomplete**. Never silently fall back to MCP-only mode; the user must choose it explicitly.

Report URL, project key, scope, principal, changed files, and one status: **waiting for compatible memctl**, **waiting for token**, **waiting for new session/verification**, **waiting for migration approval/resume**, or **connected, transition verified**. The last requires an MCP read, migration verification, extraction verification in normal mode, and the project-only switch. Report any pending source-deletion choice separately. For read-only or explicitly selected MCP-only mode, state that new session knowledge is not extracted automatically.
