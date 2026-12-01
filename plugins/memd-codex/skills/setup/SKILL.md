---
name: setup
description: Configure memd for one local Codex project on macOS, including a reviewed transfer of existing memory when present.
---

# Connect a project to memd

Never read, print or filter `~/.config/memd/config.json`, its copies (`config.json.*`), `.claude.json`, `claude mcp get` output or the `headers` of MCP entries, not even through a jq/sed mask, and never run `memctl mcp-headers` or `memctl admin token-new`: they print tokens, and a mask keyed on one name misses others. `memctl status` shows everything setup needs about the token and the `memory` entry, and prints no secret. Read and change Claude Code settings files by key only (`jq '.permissions.deny' <file>` to read, `jq '<expr>' <file> > <file>.tmp && mv <file>.tmp <file>` to write), never open the whole file: its `env` may hold login tokens.

Client: Codex on macOS. Before memctl calls, read the [CLI rules](../../references/memctl-codex.md). Read the [setup procedure](../../references/setup.md) and follow it for the requested folder, defaulting to the current directory. Use the Codex branch and setup-codex.md reference; write project instructions in AGENTS.md.

Run the Codex review MCP setup step even if the project already uses memd. Verify it from a new trusted session.
