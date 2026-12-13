## Source discovery for new projects or possible changes

For Claude, locate the selected project's actual auto-memory directory. Account for `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_PROJECT_DIR_NAME`, `autoMemoryDirectory`, and the shared git root of worktrees. Start with target-project settings and metadata; do not scan every project's memory. Read `MEMORY.md` and related topic files: the index may contain independent knowledge.

For Codex, check both `$CODEX_HOME/memories/` and `memories_v2/` (default root: `~/.codex`). These are machine-wide stores. Select records using project pointers, cwd, or metadata; presence in a shared directory does not establish project ownership. If project records cannot be isolated, ask the user to select them. Never upload the entire shared store to memd.

Open [migration](setup-memory.md) only for project sources or unresolved transfers. Skip previously verified, retained originals with unchanged hashes.
