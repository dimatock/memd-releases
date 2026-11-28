# Evidence verification and issue tracking

Assign a stable short claim_id slug to each material claim. Distinguish confirmed, disproved, historical report, and unknown. Pending kinds are needs_evidence (missing source) or needs_decision (owner choice/permission). Missing evidence alone is not an owner decision. Report needs_evidence under “Evidence needed” and needs_decision under “Owner decisions”. Never ask the owner to confirm a number instead of obtaining evidence.

## Verification order

1. Read the note, revision, and relevant history. Establish the claim's subject/date.
2. Check its primary conversation with standard review show. Respect ownership refusals. Check independent evidence even without a conversation UUID. The capture skill is optional. Inspect explicitly referenced artifacts within authorized locations. For automatic archive discovery, read the `directory` field in the checkout’s `.evidence.json`. Resolve a relative directory against the checkout. Skip discovery when the setting is absent or the archive is outside the allowed checkout. For evidence manifests with schema 1 or 2, use each attachment's `file` path. Read `.txt` and `.txt.gz` through `archivarius.local_files` and compare its SHA-256 of the text bytes with the manifest's `sha256`. Reread the manifest once if an attachment path disappears during migration. Inspect the primary attachments. If there is no archive, continue with the transcript, code, or other authorized sources.
3. Inspect code at the note's SHA/branch/MR through git log/show or read-only GitLab. Then check current master paths/numbers relevant to future action. Missing code on another working branch does not disprove a historical commit.
4. Use explicitly allowed read-only GitLab/Confluence/Jira for the specific external fact. A page version confirms the document; a posted comment confirms its content, not execution of the import it describes. Use jira_comment_visibility separately because ordinary MCP comment models may drop that field. Inspect Telegram through integration_status without raw client configuration.
5. Open `needs_evidence` only when a specific unsupported claim affects a concrete decision. Name that decision, the sources checked, and the missing detail. A correctly attributed historical report with no current consequence needs no source request.

## Closure and correction

Correct proven errors within write permissions while retaining adjacent unknowns. Reconsider access limits when new artifacts, permissions, or revisions appear. Administratively close historical attribution issues when the note already names author/date/uncertainty and that uncertainty supports no current action/calculation. This does not verify the event or authorize review done. Keep neighboring unresolved claims pending under their own IDs.

New pending/resolved/reopened records contain scope, name, claim_id, kind, reason, and evidence (links/paths/IDs with verified versions). Records without claim_id are legacy. When splitting legacy records, explicitly close them as transferred to listed claim IDs, preserving material questions. Rewording a reason never changes claim_id. Both phases use the same IDs; common-phase closure synchronizes into personal tracking. Partial closure never closes other claims.

## Access

Archivarius uses local materials and explicitly allowed read connectors only. Production/staging access is forbidden, including SSH, containers, SQL, business-service HTTP, and application scripts. One-off main-session authorization does not transfer to Archivarius. When a decision depends on missing production results, the user/main session may separately obtain and save primary evidence locally. Tokens remain in trusted adapters. Source ownership, write boundaries, and history-deletion prohibitions remain intact. Assistant reports, successful configuration reads, and identical code SHAs do not prove execution, message delivery, or passing tests.
