# Configure or repair a project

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

## Resolve the plan

For new installations or changed sources, run [discovery](setup-discovery.md) before planning.

- Prior project settings, registrations or a journal mean upgrade even without a contract. A machine login alone does not. Preserve the configured key including legacy `~/…` keys. For a new key use git origin. Clarify moves, forks, mirrors, monorepos and non-git directories. Never move notes automatically.
- Compare status, project instructions, registrations and matching journal. Preserve the effective server, scope, personal preferences, history, access and prior registration scope. Never pick by file age or grants alone. Use a documented project default only when it demonstrably applies. Omitted optional v1 flags mean false.
- For a new writable project propose auto. Get explicit permission for history, sending sessions from consent onward and the small paid check. MCP-only and read-only allow history off. Preserve pending auto if history is missing and resolve the required change before proceeding. A recorded mode cannot overrule later revocation.
- For Claude default to user-local registration. Commit a shared .mcp.json only on explicit team request.
- Show the proposed contract, MCP changes, instructions, hook cleanup and transfer. Apply the [checklist](setup.md) approval rules. Before pending changes record client, agreed destination, original settings, mode, consent and progress using the local [journal](setup-journal.md). Recheck before retrying. Bind successful paid checks to unchanged client and setup. Investigate uncertain results before requesting a retry.

## Apply in order

1. If memctl lacks login or differs from the plugin release, stop for compatible versions. If status reports a pre-v0.11 config, resolve the server before user login, review only relevant conversion messages and rerun status. For missing credentials, conversion or insufficient grants see [token procedure](setup-token.md). Confirm principal, read access, write access unless read-only, personal scope if selected and history tools when needed.
2. Send the complete agreed JSON including all booleans via stdin to `python3 -I <helper> contract <client>`. Review the changed field names. On an unexpected difference stop. Recheck originals, retain the previous safe contract for rollback and repeat with `--apply <preview>` only for agreed changes. Copy the preview ID from the previous result. If no changes are listed, skip apply. On a stale preview inspect again. This creates .memd if missing. Never overwrite invalid, ambiguous or newer formats. Resolve with the user first.
3. Repeat inspect and status in the target. Require the exact server, configured key, project write default (readable scope for read-only) and agreed permissions. On failure restore only this attempt's unchanged replacement and keep existing registrations. For read-only explain that the machine token may write elsewhere and the client must hide write tools.
4. Only for explicit withdrawal, including an approved pending one, run `memctl extract --disable` after verification. Explain the effect on all checkouts on this machine. Check status and record completion.
5. Apply only the invoking client's [Claude Code](setup-claude.md), [Codex](setup-codex.md) or [Kimi Code](setup-kimi.md) steps. For auto with extraction already on, keep its start. Skip check and enable. With consent and a successful paid check resume at enable. Record outcomes before continuing.
6. If missing or stale, update [project instructions](setup-instructions.md). Preserve unrelated rules. With sources, follow [migration](setup-memory.md). With no sources on first setup record an empty list and, for Claude Code or Codex, switch native memory off before the new session. For an approved switch preview `python3 -I <helper> native-off <client>`, recheck originals and repeat with `--apply <preview>`. Never switch globally. Kimi has no native-memory switch. Return to the [checklist](setup.md) for live checks. For pending transitions see [verification](setup-verify.md).
