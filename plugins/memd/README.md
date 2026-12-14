# memd Claude Code and Kimi Code plugin

Project onboarding and shared-memory review for [memd](https://github.com/dimatock/memd-releases), maintained by [dimatock](https://github.com/dimatock).

- `/memd:setup` (Claude Code) or `/skill:memd:setup` (Kimi Code) connects a project: its contract, the `memory` server entry, memory instructions, extraction consent and the transfer of old memory. Run it again to upgrade an older installation or resume after interruption. It writes no credentials anywhere; the machine's token is entered once with `memctl login`.
- Kimi Code 2.10+ installs with `/plugins install https://github.com/dimatock/memd-releases`, then `/plugins reload` or a restart. Its plugin manifest supplies hooks, MCP and skills without manual user configuration.
- The plugin's hooks give each session its memory block and extract sessions where the user agreed to it. They need `memctl` of the same release on the machine.
- `/memd:report` performs a read-only Archivarius review of project memory.
- `/memd:archivarius` runs an isolated review of local projects on one server (default) or a single project or manages an explicitly requested daily schedule.
- `/memd:revise` applies only confirmed Archivarius corrections with revision checks.

The plugin connects to an existing memd instance. It does not include server binaries, tokens or a required set of subagents. Start with setup, open a new project session, and verify memory reads before using review or revision.

The report and revise commands run in the current session; they do not depend on a scheduled runner. For optional unattended reviews, the package includes `archivarius/` and its setup guide, `archivarius/README.md`. Ask the agent to set up a schedule only when you want automatic reviews. Installing the plugin or connecting a project does not enable scheduled tasks, run an audit, or send notifications.
