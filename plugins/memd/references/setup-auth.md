# Extractor authentication

For Claude Code use the same structure with claude, the absolute Claude executable and its approved login environment keys. Only the user edits machine config.

codex login stores credentials in ~/.codex and needs no extra configuration. Environment-based login may fail the check. Terminal PATH checks cannot detect hook PATH failures; status reports health: missing, fixed by an absolute path. For either issue, propose an extractor block in ~/.config/memd/config.json (key file mode 0600; the user supplies its value):

```json
"extractor": {"codex": {"path": "/opt/homebrew/bin/codex", "env_files": ["~/.config/memd/codex.env"], "env_keys": ["CODEX_API_KEY"]}}
```

See the extraction CLI authentication reference. Never read/print key values. That file also holds tokens: propose the block for the user to add, never open or print the file.
