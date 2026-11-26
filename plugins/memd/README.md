# memd Claude Code plugin

Project onboarding and shared-memory review for [memd](https://github.com/dimatock/memd-releases), maintained by [dimatock](https://github.com/dimatock).

- `/memd:setup` connects a project: its contract, the `memory` server entry, memory instructions, extraction consent and the transfer of old memory. It writes no credentials anywhere; the machine's token is entered once with `memctl login`.
- The plugin's hooks give each session its memory block and extract sessions where the user agreed to it. They need `memctl` of the same release on the machine.
- `/memd:report` performs a read-only Archivarius review of project memory.
- `/memd:revise` applies only confirmed Archivarius corrections with revision checks.

The plugin connects to an existing memd instance. It does not include server binaries, tokens or a required set of subagents. Start with setup, open a new project session, and verify memory reads before using review or revision.
