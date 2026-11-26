# memd releases

Builds of `memctl` and the memd plugins for Claude Code and Codex. memd is a
shared memory server for coding agents. To use these builds you need a memd
server and a token from its administrator. The source code is not published.

## memctl

memctl connects the agents on your machine to the memd server. Install it, or
update it later, with:

```sh
curl -fsSL https://raw.githubusercontent.com/dimatock/memd-releases/main/install.sh | sh
```

The script installs the latest release into `~/.local/bin/memctl` and checks
its checksum. `VERSION=vX.Y.Z` picks a release, `BINDIR` another directory:
`curl -fsSL … | VERSION=vX.Y.Z sh`. Builds exist for Linux and macOS, amd64
and arm64.

Then log in to your server once per machine. The command asks for the token
without echoing it:

```sh
memctl login https://memd.example.com
```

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

## Codex

```sh
codex plugin marketplace add dimatock/memd-releases
codex plugin add memd@memd
```

Restart Codex and invoke `$memd:setup` in a project folder. Codex checks the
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

## Versions

The plugin and memctl come from one release: update both together. A plugin
and memctl from different releases are reported at session start and by
`memctl status`. Each release on the Releases page also carries the plugin
archives and the memctl builds with their checksums.

## License

See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES).
