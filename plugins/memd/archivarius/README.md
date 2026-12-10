# Local Archivarius configuration

## Manual reviews and optional scheduled audits

`memd:report` reviews project memory in the current agent session without changing it. `memd:revise` applies confirmed corrections in that session. Both use the plugin's review instructions and connected MCP tools; neither needs the scheduled runner, a background service, or a scheduler.

The scheduled Archivarius runs memory reviews unattended, for example once a night, and can send a summary when notifications are configured. Its files are included for convenience; ordinary memd usage and manual reviews do not require enabling it.

Enable scheduled audits only on explicit user request, such as "Set up nightly memory reviews for this project". Agree on the project, frequency, client and notification destination before configuring a scheduler. Plugin installation or routine project setup must not create scheduled tasks, run an audit or send a notification. The selected agent client's usage is charged normally when a scheduled audit runs.

## Runner configuration

The scheduled runner is included in both the Claude Code and Codex plugin packages, in their `archivarius/` directory. No separate Archivarius download, memd checkout or Go toolchain is required. Install Python 3.11+, memctl, and the selected agent client separately.

1. Install the memd plugin and locate its installed directory. Set `PLUGIN_DIR` to that directory, which contains `.claude-plugin/plugin.json` or `.codex-plugin/plugin.json`:

   ```sh
   PLUGIN_DIR="/path/to/installed/memd-plugin"
   ```

2. For the default project audit, use the project's `.memd/config.json` and existing memctl login. No `archivarius.local.toml` is required:

   ```sh
   python3 "$PLUGIN_DIR/archivarius/memd-archivarius-codex" --project /path/to/project --validate-config
   ```

   Without `--project`, run from a memd-connected project directory. Keep the runner's helper modules and both Markdown instruction files together in the plugin's `archivarius/` directory. These files are installed runtime resources.

3. For work/admin deployments, notifications, or custom paths, create an optional owner-only configuration:

   ```sh
   mkdir -p "$HOME/.config/memd"
   install -m 600 "$PLUGIN_DIR/archivarius/archivarius.example.toml" "$HOME/.config/memd/archivarius.local.toml"
   ```

   Edit an existing file instead: `install` replaces it. Remove or fill in the fictional paths and addresses before use. `paths.bin_dir` is optional: when omitted, scripts and templates are found beside the runner and memctl is resolved from PATH. There is no source-repository setting. Override the configuration path with `MEMD_ARCHIVARIUS_CONFIG` or `--config /path/to/site.toml`.

Installing the plugin supplies the files. Configure a scheduled task separately when a nightly audit is needed; plugin installation does not start an audit or send notifications.

`--validate-config` performs no network, model, notification, or memory operations. `--check` launches the selected client and checks connections; it is unnecessary for validating configuration migration.

`personal.url` selects the personal server: the personal projects audited are the folders under the personal root (three levels deep) whose `.memd/config.json` names it. The work server always comes from the `.memd/config.json` of `work.project`; it must differ from the personal server and lie outside the personal root. Select work with `--contour work`. `state_dir`/`report_dir` hold progress/reports; preserve their old locations when moving.

`work.git_roots` is the complete allowlist of Git clones; neighboring directories remain inaccessible. `extra_roots` adds sources for the common phase; `evidence_roots` allows primary-evidence archives. `agent_files` are checked in order; `common_agent_file` provides common-phase instructions. `check_prompt` and `additional_instructions` hold local verification IDs and owner-selected rules.

Admin/Git commands run through trusted local adapters configured in `paths.personal_admin`, `paths.work_admin`, and `paths.git_reader`. Read connectors use Python `paths.services_reader` with `atlassian` or `gitlab`. The owner installs these adapters separately; they are not distributed publicly. Git adapters must constrain repositories/arguments; admin adapters must constrain operations. Private sources may live in ignored `local/archivarius/`. `paths.private_roots` adds closed directories to file restrictions; admin-adapter paths are also closed.

`services.endpoints` allows only HTTPS Jira, Confluence, and GitLab URLs without userinfo, queries, or fragments. Separate `services.credentials_file` holds JSON such as `{"jira":{"url":"https://jira.example.invalid","token":"<read-only-token>"}}`; its URL must exactly match the independent allowlist. Read-only connector versions/toolsets are pinned in code; model-supplied arbitrary endpoints are rejected. Visibility checks forbid redirects. Config/credential files must be user-owned, mode 600, and not symlinks.

Missing configuration grants no default Git/service/admin access: only the current principal's project audit is available. Missing notifications disables sending. For optional Telegram diagnostics, set `paths.telegram_status_reader` to an owner-installed, trusted Python file outside the audited checkout. Its `telegram_status()` function reads local metadata and returns a JSON-serializable dictionary with a boolean `available` and safe status fields. Keep hook paths, commands, credentials and raw configuration out of the result. The adapter must never run hooks or send messages. Sites migrating an existing `telegram_integration` configuration must install a reader to continue these diagnostics.

Scheduled reports and Telegram summaries use Russian. A new report ends with an `ИТОГ:` line. Previously saved reports ending in `SUMMARY:` remain readable.

The initial memd health check retries for up to 120 seconds, with increasing pauses capped at 30 seconds and a request timeout capped at 10 seconds or the remaining deadline. Retries appear in the launch log. If startup still fails, the runner exits with status 1 and attempts the configured Telegram notification, just as for audit failures. `--check` and `--no-notify` suppress notifications even on failure. Notification delivery still requires a working Telegram connection.

Pass `--recall-interval-days 7` to a scheduled Codex or Claude Code sweep to enable Recall@3 at a weekly interval in the zones it can read. Use `--recall-interval-days 1` for daily checks. The option accepts positive integers in calendar days. Use `--force-recall` with a regular sweep to run every configured zone immediately. Add `--recall-only` to skip the project audit when retrying a measurement.

The personal sweep checks for an early run when new note names reach 20% of the zone's last successful inventory. A successful run starts a new interval for that zone. A first personal run adds questions for all notes without a question in the existing set. Use `personal.recall_extra_scopes` for readable personal zones that have no project contract of their own.

For work scopes, the first sweep inventories note names and measures the existing sets. Subsequent sweeps append questions for new notes, using the existing `evals/<zone>.tsv` files beside the contour's state directory, and import expanded sets before measuring. A work scope without questions starts measuring after its first new note. Transient failures are retried on the next sweep.

The runner inventories each zone once and sends only new, uncovered note names and descriptions to the question generator, in batches of at most 40. The generator has no memory or shell tools. It retries missing or invalid questions at most four times per batch and uses the selected Codex or Claude client. No generation call is needed when there are no new questions.

Recall status polling retries transient GET failures for the same run for up to eight minutes; it never repeats the POST that starts a measurement. If the result remains uncertain, the runner stops measurements for the remaining zones in that sweep and preserves their previous successful state. Retry diagnostics remain in the launch stderr log, including when a later poll succeeds. Question-generator event/stderr files are kept in the report directory with owner-only permissions, and failures include their paths.

The agent cannot read its configuration. Changes to configuration, wrappers, or allowlists change the source fingerprint and invalidate unchanged-queue conclusions. Tests use temporary files, fictional addresses, and local repositories; production connections are unnecessary.


Pending claims track explicit source checks: observed linked-note reads and their revisions, named attachments and bounded discovery. Cache validation reads only the tracked notes' version metadata and allowed in-checkout files, with a 64-note/20-second metadata budget per snapshot and a 4-MiB file limit. Unobservable or oversized dependencies prevent reuse rather than implying absence. A daily UTC discovery checkpoint refreshes claims that might gain new unlinked material. Credentials and private roots remain excluded. Old records without checks are revisited; completed source checks with observable dependencies establish the new cache.

The scheduled runner takes its instructions from `phase_instructions`: the selected packaged/custom stage instructions plus the packaged `archivarius-evidence.md`. Its client configuration disables multi-agent roles. A separately installed `~/.codex/agents/archivarius.toml` is not loaded by this scheduled path; updating that role is a separate local configuration operation, not a side effect of packaging or an audit.
