---
name: archivarius
description: Run an isolated memd audit or schedule, inspect or disable daily server or project audits.
disable-model-invocation: true
argument-hint: "[run|schedule|status|disable] [--scope server|project] [options]"
---

# Autonomous Archivarius

Follow the [shared procedure](../../archivarius/README.md) under "Autonomous project commands". Resolve the [launcher](../../archivarius/archivarius_schedule.py) from this installed plugin. Use the same isolated runner for a single audit and a scheduled one. Never run a second audit in this chat.

An explicit invocation without a subcommand means one run. Default to server scope for personal audits, including newly connected projects under the discovery root. For a single project or work use --scope project. Use the same scope for schedule, status and disable. Use report for a requested read-only audit. Apply only primary-source-proven corrections at current revisions. Leave disputed claims pending. No deletion, moves between zones, or external messages without explicit authorization. Never enable a schedule implicitly.

For existing deployments follow "Isolated deployment profiles". Preserve profile homes, limits, trusted certificate settings and authorized Recall intervals. Validate each profile with run --validate-config before migration. Never combine Recall with report. Scheduled audits wait for one another across profiles.

Use the user's language. Return the scope, actual result, limits, outstanding findings and report location when available. Busy, failed and unavailable are not successful audits.
