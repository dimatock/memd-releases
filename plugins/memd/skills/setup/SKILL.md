---
name: setup
description: Configure memd for one Claude Code project, review and transfer existing memory, and verify the project switch. Run before shared project memory or when changing its access model.
disable-model-invocation: true
argument-hint: "[project-directory]"
---

# Connect a project to memd

Never read, print or filter `~/.config/memd/config.json`, its copies (`config.json.*`), `.claude.json`, `claude mcp get` output or the `headers` of MCP entries, not even through a jq/sed mask, and never run `memctl mcp-headers` or `memctl admin token-new`: they print tokens, and a mask keyed on one name misses others. `memctl status` shows everything setup needs about the token and the `memory` entry, and prints no secret. Read and change Claude Code settings files by key only (`jq '.permissions.deny' <file>` to read, `jq '<expr>' <file> > <file>.tmp && mv <file>.tmp <file>` to write), never open the whole file: its `env` may hold login tokens.

Client: Claude Code. Read the [setup procedure](../../references/setup.md) and follow it for the argument folder, defaulting to the current directory.
