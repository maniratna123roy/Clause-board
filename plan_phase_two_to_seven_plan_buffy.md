# Clauseboard — Phase 2 to Phase 7 build plan (Buffy)

Companion to `plan.md`. Phase 0 and Phase 1 are complete: 41 backend tests pass,
seed imports the 8 source files (07 held back), auth, cases, firm, access, files,
search, dashboards and the case UI work. This file is the working plan for the
remaining phases. Read with `docs/BUILD_GUIDE.md` §12 and `docs/architecture.md`.

Rules that still apply to every phase:

- Server-side rules only, decided by `authorize()` / `authorize_firm()`.
- Every write goes through `db.write_tx()` (BEGIN IMMEDIATE).
- Tests first for pure logic (`text_merge`, `merge_base`, extraction, `deliver_reply`
  decision, comment re-anchor). Never edit a test to pass.
- Only manifest files; new files get a line in `plan.md` "Manifest changes".
- Gates at the end of each phase: `ruff check .`, `pytest -q`, `tsc --noEmit`,
  `npm run lint`, `npm run build`, `npx knip`.

## Delivery order and time boxes

| Phase | Scope | Tier | Status |
|---|---|---|---|
| 2 | Documents, revisions, editor, DOCX import/export | 1 | Done |
| 3 | Comments, evidence extraction, findings, source replacement references | 1–2 | Done |
| 4 | WebSocket real-time, outbox, conflicts, recovery | 2 | Done |
| 5 | Branches, review state machine, bound approval, atomic merge | 2 | Done |
| 6 | AI suggestions, demo provider, case context | 3 | Done |
| 7 | Full landing page, connected check, polish, README, package | 1 (reserved) | Done |

If time runs short: keep permissions, idempotency, approval binding and merge
atomicity tests. Cut landing extras and cosmetic polish first.

---

## Phase 2 — Documents, revisions, editor, Word files (Task 2a)

**Database**
- `0003_documents.sql`: `documents`, `branches`, `revisions`, `revision_parents`;
  immutable triggers on `revisions` and `revision_parents`; indexes.
- `0004_collaboration.sql`: `edit_ops` (UNIQUE `(branch_id, op_id)`), `conflicts`,
  `comments` (stored now, used in Phase 3).

**Backend**
- `services/docx_io.py`: `import_docx` (headings, real lists, run bold/italic,
  NFC Hindi, import warnings), `export_docx` (styles, marks, complex-script font,
  "Approved" / "UNAPPROVED DRAFT" only in the header).
- `services/text_merge.py`: `merge_block_text` (whitespace tokens only, 3-way,
  overlapping hunks → not clean). Unit tests first.
- `services/revisions.py`: `create_revision`, `restore_revision`, `diff_revisions`,
  `merge_base`, `content_hash`, immutable snapshots, CAS branch head.
- `services/documents.py`: `import_as_document`, `list_documents`, `get_document`,
  `create_branch`, `list_revisions`, `save_version`, `export_document`.
- `services/edits.py`: `apply_edit` (authorize inside tx → idempotency → staleness →
  3-way merge or conflict row → revision + CAS head + edit_ops + audit), `resolve_conflict`.
- `api/routers/documents.py` + `api/schemas/documents.py`.
- Seed: create documents from `01_acquisition_agreement_v1.docx` and
  `03_bilingual_client_note.docx` on `main`, revision 1 kind `import`.
- Errors: add `Conflict` (409).

**Frontend**
- Editor route `/cases/[caseId]/docs/[docId]`: sheet (serif, block list with stable
  ids), source pane, save version, export menu, history drawer, REST sync status.
- Documents page: "Import as document" action and link to editor.
- Branches tab: list of branches and revisions.

**Tests (`test_documents.py`)**
- `test_docx_roundtrip_hindi_note` — exact Hindi line survives import → edit →
  export → re-import; lists and bold/italic survive.
- `test_revisions_immutable_restore` — DB trigger blocks UPDATE/DELETE; restore
  creates a new revision, history stays.
- `test_apply_edit_idempotent` — same `op_id` twice → one revision.
- `test_apply_edit_permission_inside_tx` — reviewer refused (403).
- `test_stale_op_creates_conflict` — both texts kept.

**Exit:** edit, save, see history, compare, restore, export, reopen; Hindi survives.

---

## Phase 3 — Evidence and comments (Task 2b)

**Database**
- `0005_evidence.sql`: `findings` (one row per value per provenance; `unknown` is a
  value kind; never 0 days), indexes.

**Backend**
- `services/comments.py`: anchor by block id + quote + prefix/suffix; `reanchor_comments`
  (ok / moved / text_changed / unresolved; never re-attach by position); resolve/reopen.
- `services/extraction.py`: rule-based effective date, liability cap (generic
  separator strip → integer rupees), notice period (`unknown` when absent/negated).
- `services/findings.py`: `status_for_field`, `add_correction`, `confirm_finding`,
  list grouped by field with provenance and source revision labels.
- `services/references.py`: `check_references_against` — still valid / needs another
  look / location unresolved after v2 replacement.
- `files.replace_source` extracts the new revision; old rows keep pointing at rev 1
  and show "Older version".
- Routers: `comments.py`, `findings.py`; source blocks include `block_id`.

**Frontend**
- Editor margin notes + comment composer; source pane highlight (`?cite=`).
- Findings page with `findings-table`, `correction-dialog`, `reference-report`.
- Source viewer `/cases/[caseId]/sources/[fileId]?block=`.

**Tests (`test_evidence.py`)**
- `test_review_table_v1_terms` — date conflict and cap conflict shown; notice
  `unknown`, never 0.
- `test_correction_provenance` — v2 and a lawyer correction both 4,000,000 stay
  separate rows; correction is labelled "not partner approval".
- `test_reference_validity_after_move_delete_v2` — move, delete, v2 replacement.

**Exit:** the worked example reproduces from real extraction code; v2 import labels
old findings and produces the reference report.

---

## Phase 4 — Real-time editing and recovery (Task 3)

**Backend**
- `realtime/hub.py`: rooms, presence, per-user registry, `join`, `leave`,
  `broadcast`, `disconnect_user`; loop-safe publish for sync services.
- `realtime/ws.py`: `/ws/documents/{doc}/branches/{branch}` with cookie + Origin +
  `authorize(doc.read)`; messages `hello`, `welcome`, `op`, `ack`, `reject`,
  `conflict`, `remote_op`, `presence`, `access_revoked`.
- REST op twin uses the same `apply_edit`; conflict resolve broadcast.
- Revocation: after commit, `hub.disconnect_user` closes sockets with 4403.
- Dev routes: `simulate-conflict`, `fault`; `scripts/measure_latency.py`.

**Frontend**
- `lib/realtime/socket.ts`, `outbox.ts` (localStorage, same `op_id` on retry),
  `use-document-socket.ts`.
- `sync-status` (Saved / Saving / Offline / Needs your decision / Access removed),
  `presence-stack`, `conflict-card` (inline, both versions kept, reason required),
  `access-removed-banner`.

**Tests (`test_realtime.py`)**
- `test_offline_conflict_both_orders`, `test_third_user_different_block`,
  `test_retry_and_restart_applies_once`, `test_revoked_offline_edit_not_saved`,
  WS handshake/Origin/access checks.

**Exit:** two browser profiles edit live; offline same-sentence edit shows the
conflict card; retry applies once; restart keeps confirmed work; latency recorded.

---

## Phase 5 — Branches, review and merge (Task 4)

**Database**
- `0006_review.sql`: `review_requests`, `review_events`, `merge_previews` (immutable),
  `approvals`, `merge_records` (UNIQUE review/approval), `idempotency_keys`.

**Backend, in order**
1. `text_merge.merge_blocks_three_way` (pure, unit tests first).
2. `revisions.merge_base` (LCA over `revision_parents`; ambiguous stops).
3. `services/reviews.py`: state machine, immutable previews, resolutions,
   approvals bound to `(base, source, target, result_hash)`, `on_branch_changed`.
4. `services/merge.py`: `execute_merge` single transaction, recompute + compare hash,
   consume approval, merge record, rehome comments, fault hook; `check_invariants`.
5. Routers `reviews.py`; `POST /dev/fault`, `GET /dev/invariants`.

**Frontend**
- Branches tab (`branch-table`, `revision-graph`), Reviews list and detail
  (`review-header`, `three-way-table`, `conflict-resolver`, `merge-preview`,
  `approval-card` with Stamp, `approval-history`), dashboard queues.

**Tests (`test_review_merge.py`)**
- `test_merge_conflict_move_delete`, `test_remerge_uses_new_base`,
  `test_old_approval_rejected_branch_change`, `test_old_approval_rejected_result_change`,
  `test_double_approve_merge_idempotent`, `test_merge_crash_atomic`.

**Exit:** every Task 4 check passes; killing the backend mid-merge leaves either
everything or nothing.

---

## Phase 6 — AI suggestions (Task 5)

**Database**
- `0007_ai.sql`: `case_context_items`, `ai_requests`, `ai_attempts`, `ai_replies`
  (UNIQUE `reply_id`), `ai_feedback`.
- Synthesised `database/seed/sample_data/ai_cases.json` (eight scenarios + example
  proposal), matching the documented demo pack.

**Backend**
- `ai_providers/base.py`, `demo.py` (prepared scenarios, generic rule-based rewrite,
  hold/release), `external.py` (disabled unless explicitly allowed).
- `services/ai.py`: request lifecycle, attempt identity, allow-list payload,
  `deliver_reply` checks (duplicate, old attempt, cancelled, access, context, stale
  input), accept through `apply_edit` with deterministic `op_id`, reject, undo,
  cancel, retry, case context CRUD, startup recovery.
- Routers `ai.py`, `POST /dev/ai/release`, `ai_progress` over WS.

**Frontend**
- `ai-panel`, `ai-request-card`, `proposal-diff` (number warning), `context-manager`,
  `ai-requests-list`, context page `/cases/[caseId]/context`.

**Tests (`test_ai.py`)**
- Eight scenarios from `ai_cases.json` + `test_ai_accept_is_normal_revision`.

**Exit:** delayed reply after an edit is rejected visibly; old attempt after
cancel+retry is discarded; accepting twice yields one revision.

---

## Phase 7 — Landing page, polish, submission

- Full landing page per BUILD_GUIDE §11.1 (all copy/exhibits), separate layout.
- `scripts/connected_check.py` (five-step check, architecture §13.4) passes.
- Frontend quality gate §11.10, tells audit §9.3, remove one decoration per page.
- README per architecture §15 + BUILD_GUIDE appendix D; unfinished list copied.
- Fresh-copy test from README only; all gates clean; `make package` excludes
  `node_modules`, `.venv`, `.next`, `database/data`, `.env`, keys, `.git`.
- Manual-only items: video, ten handwritten answers, link access check, submit form.

---

## Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Time is very short (deadline 23 Dec 2026, 11:00 IST) | Backend correctness first, tests for security/idempotency/merge; frontend pages keep to manifest components. |
| Shared test database mutates across test files | New tests create isolated firms/cases/documents where they mutate state; seeded checks stay read-only where possible. |
| Approval drift | Approval stores `result_hash`; merge recomputes and compares inside one transaction. |
| Conflict data loss | Both texts are always stored in `conflicts` and returned to the client; head stays unchanged. |
| Offline work lost on access removal | Outbox stays in localStorage until `ack`; 4403 shows "not saved" count. |
