## 4. Write project instructions

For Codex and Kimi Code, update or create `AGENTS.md`. For Claude Code, update an existing `CLAUDE.md`, otherwise `AGENTS.md`; ask which to create if neither exists. Preserve other sections. Add/update one `## Memory (memd)` section using this template; remove write instructions for read-only:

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
