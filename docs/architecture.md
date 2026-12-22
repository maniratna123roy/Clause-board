# Workspace — System Architecture & Build Plan

> A legal-team workspace: private cases per firm, an evidence-linked editor, real-time editing with recovery, Git-style branches with partner-approved merges, and controlled AI suggestions.
>
> **Stack:** Next.js (TypeScript) + FastAPI (Python) + SQLite · local prototype · demo-mode AI (no keys, no model download)
> **Deadline:** 23 Dec 2026, 11:00 AM IST — plan to submit by 9:00 AM, not 10:59.

---

## 0. TL;DR — the three ideas everything hangs on

1. **One authorization choke point.** A single `authorize(user, case_id, action)` function is called by every REST route, every WebSocket message, and *inside* every write transaction. Permissions are never stored in the login/session; they are read from the database each time. This is what makes "remove Nisha → she is blocked everywhere, including an old tab, old login and reconnect" true by construction.
2. **Immutable revisions + stable block IDs.** A document is an ordered list of blocks (paragraph / heading / list item), each with a permanent `block_id`. Every saved state is an immutable `revision` (a DAG: one parent normally, two for a merge). Comments, citations, merges and AI proposals all point at `(revision, block_id)`, never at character offsets or clause numbers.
3. **Check-then-commit with versions, everywhere.** Edits, approvals, merges and AI results all use the same pattern: *"this action was prepared against version X — is the world still at X, does the user still have access, has this exact action already been applied?"* — checked inside one transaction. "Saved" is shown only after that transaction commits.

If you get these three right, Tasks 1–5 mostly fall out of them. If you skip them and bolt things on later, Tasks 3, 4 and 5 will each need their own ad-hoc fixes.

---

## 1. What the assignment actually wants

### 1.1 Deliverables (all five are graded)

| # | Deliverable | Notes |
|---|---|---|
| 1 | **Code ZIP** | Source, README, dependency files, setup/seed commands, tests. **Exclude** `node_modules`, venvs, builds, real credentials, API keys. |
| 2 | **README** | OS/runtime versions, install, DB setup, seed/reset command, test logins + passwords, start commands, local URL, how to run tests, demo mode, assumptions, **unfinished work, reused libraries, AI help**, one latency measurement. |
| 3 | **Video, 3–4 min** | Private cases & access · editing + comments + sources · two users editing + saving · branches/review/approval/merge · AI suggestion accept/reject. Explain main choices, show **one problem handled safely**, mention what's unfinished. |
| 4 | **Scanned PDF** | Ten **handwritten** answers, 2–4 lines each, naming a real function / table / test from *your* code. |
| 5 | **Form submission** | ZIP link + video link + PDF link + declaration. Links must open **without requesting access**. |

Shortlisted candidates demo the app and **make a small change live in the interview** — so you must understand every module, not just have it working.

### 1.2 The five tasks at a glance

| Task | Goal | What a reviewer will try |
|---|---|---|
| **1. Workspace** | Firms, clients, cases, roles, invitations, files, search, encrypted storage, revocation | Open Aravali as Maya ✔ / as Nisha ✘; Malabar as Leena ✔ / as everyone else ✘; each denial via **document ID, preview link, and search**; Maya removes Nisha while Nisha is offline |
| **2. Editor** | Formatting, autosave, DOCX in/out, PDF preview, comments, review table with sources, source versions | Import the Hindi note → edit → export → reopen; review table shows conflicting values with sources and **"unknown" (not 0 days)** for notice; import v2 and see which references survive |
| **3. Real-time** | 2–3 users on one doc+branch, presence, Saved/Saving/Offline, offline merge, retries, restart | Arjun+Nisha edit the same sentence offline; lose a "Saved" reply and retry; restart backend; remove Nisha's access while offline |
| **4. Branch/merge** | Immutable revisions, branches, 3-way clause merge, review states, approval bound to exact versions, atomic merge | Same clause edited differently; move a clause; delete a commented one; change a branch after approval; double-submit approve/merge; kill backend mid-merge |
| **5. AI** | One selected-text rewrite, demo mode, request states, accept/reject/undo, case context, egress control, stale-reply handling | Delay a reply, edit the sentence, deliver the old reply; cancel+retry then deliver the old reply; remove access/context mid-request |

Plus a **Connected Check** (one 5-step script across all tasks) — see §13.4.

### 1.3 The non-negotiables (the rubric in disguise)

- **Priority order stated by the assignment:** permissions → saved work → review & merge correctness → clear design choices → *(far last)* visual polish.
- **Server-side enforcement only.** Anything enforced only in the UI is a fail.
- **Do not hardcode behaviours for the sample cases.** The AI replies may be prepared, but permission checks, version checks, request states, conflict handling and accept/reject logic must be real code that works for *any* input.
- **The sample data are examples, not a closed set.** Users must be able to create any number of firms, partners, editors, reviewers, clients and cases and assign people between them. The seed is created through the same code paths (see §6.9).
- **Never silently discard anyone's work** (offline edits, conflicting edits, late AI replies).
- **"Saved" only after backend confirms.** Retry of the same change applies **once**. Restart must not lose confirmed work.
- **Old approvals/previews/AI replies must never overwrite newer work.**
- **Sensitive text and secrets stay out of logs.** Important actions are attributable (person, case, version).
- **Must run on another computer** from the README alone, with a seed/reset command, demo AI mode, and no paid keys.
- **Be honest** about unfinished parts. Over-claiming costs more than a stated gap.

### 1.4 Traps hidden in the supplied files (I read all nine; hashes all match the manifest)

| Observation | Why it matters | Design response |
|---|---|---|
| **v2 reorders clauses**: liability cap moves clause 2 → **3**, confidentiality 3 → **2**, and a new **clause 4 (Notice, 30 days)** appears | A citation like "clause 2" would silently point at the wrong text after importing v2 | Cite by `(source_revision_id, block_id, quote)`. Show the clause number only as a display label |
| **Notice period** is absent in v1, "no notice period agreed" in the commercial terms, "undecided" in the EN+HI client note, "obtain the actual notice period before adding it" in the amendments — and **30 days** in v2 | `0 days` would be a false value | `unknown` is a first-class value kind. v2's 30 days is a *document value from revision 2*, not a confirmation |
| Date conflict (15 Jun vs 1 Jul), cap conflict (3,000,000 vs 5,000,000), amendments ask 4,000,000, v2 *also* says 4,000,000 | Later question: "v2 and a lawyer's correction both show 4,000,000 — who supplied each, was it approved?" | Every value is its own row with `origin` (document / demo-AI / lawyer correction), source revision, author, and approval flag. **Never de-duplicate by value** |
| Indian digit grouping elsewhere (`INR 18,75,000`, `INR 1,80,000`) vs `3,000,000` | Naïve amount regex mis-parses | Strip separators generically → integer rupees; test with both styles |
| Exact Hindi line to preserve: `सूचना की अवधि अभी तय नहीं हुई है।` | Devanagari combining marks break naive tokenisers and fonts | Normalise to NFC; tokenise on whitespace only (never `\w`); round-trip test asserts this exact string; set a complex-script font on export |
| DOCX lists are **real Word lists** (`ListBullet`/`ListNumber` + `numId`); one paragraph mixes **bold + italic** runs; fonts are *Noto Sans Devanagari* / *DejaVu Sans* | Plain-text import would lose the lists the task explicitly checks | Importer reads `numPr` + `numbering.xml`; keeps run-level bold/italic; exporter writes list styles and complex-script fonts |
| Closing checklist: *"Export the exact approved revision. A later draft … must not inherit approval."* | Export is tied to an approved revision, not "whatever is current" | `export?revision_id=` — marks output approved only if that revision is a recorded merge result; any other export is labelled **UNAPPROVED DRAFT** |
| Closing deadline: 30 June 2027, 17:00 Asia/Kolkata; all 2027 dates are *story* dates, not assignment deadlines | Timezone handling; don't confuse with the real deadline | Store timestamps as UTC with tz; optional "review due" field on a review request |
| Seed note: **Kabir has already accepted** an invitation — but you must **also** build fresh single-use, expiring invitations | Easy to build only the seeded state | Seed Kabir as an accepted member; build and test the invite flow separately |
| "Show these checks against **imported documents, rather than empty cases**" | Denial tests are meaningless on empty cases | Seed command imports all nine files (v2 held back for the replacement check) |
| Canary strings: `ARAVALI-PRIVATE-7421`, `MALABAR-PRIVATE-3902` | Perfect leak detectors | Tests assert these strings never appear in any response, error, search result, header, or log line for unauthorised users |
| Curly apostrophe in "Seller’s" | Quote normalisation breaks exact-match anchors | Never normalise quotes; match exact stored text |

---

## 2. Scope and priorities

| Tier | Build this | Cut-line rule |
|---|---|---|
| **MUST** (core of every task) | Auth + sessions · case-level RBAC · invitations · encrypted files · case-scoped search · revocation across REST+WS · block model + revisions · DOCX import/export · comments with anchors · review table with sources · version-checked live sync + outbox + idempotent ops + conflict cards · branches · 3-way merge · review states · bound approvals · atomic merge · AI request lifecycle with all staleness checks · audit log · seed/reset · tests · README | Do not start a SHOULD until all MUST items for the current phase are tested |
| **SHOULD** | Word-level auto-merge *inside* a block · passage-level (sub-paragraph) comment anchors · PDF text highlight for citations · activity feed polish · revision diff view with word highlights · number-invariant warning on AI proposals | If behind schedule at end of Day 4, drop these first |
| **COULD** | Real LLM provider · lawyer-confirmation ("partner confirmed") flag on findings · review-due date · document-level reviewer grants · drag-and-drop block moves (use ▲▼ buttons instead) | Only after the Connected Check passes end-to-end |
| **Out of scope** | Hosting, model training, production hardening, general agent platform, extra AI features, visual polish | State it in the README |

---

## 3. Technology choices and decision log

| Layer | Choice | Alternative considered | Why this one |
|---|---|---|---|
| Frontend | **Next.js (App Router) + TypeScript**, Tailwind, TanStack Query | Plain React/Vite | Preferred by the assignment; App Router gives routing + rewrites to proxy REST same-origin |
| Editor | **TipTap** (ProseMirror) with a unique-ID extension on block nodes | Lexical, Slate, plain `contenteditable` | Mature lists/marks/IME (Hindi input works); block nodes can carry stable IDs |
| PDF preview | `react-pdf` (pdf.js) fed by an authorised streaming endpoint | `<iframe>` of the raw file | Works with cookie auth; allows highlight overlay later |
| Backend | **FastAPI** (sync `def` routes + async WebSocket), Pydantic v2 | — | Preferred; sync routes run in a threadpool which keeps SQLite transaction code simple |
| Database | **SQLite** (WAL, `synchronous=FULL`, `foreign_keys=ON`) via SQLAlchemy 2.0 + hand-written SQL for triggers/FTS/merge tx | PostgreSQL; MongoDB | Zero-install for the reviewer; `BEGIN IMMEDIATE` serialises writers so *check-access + write* is atomic; triggers enforce immutability; FTS5 for search. Postgres would give finer locking but needs Docker/installation. Mongo's multi-document transactions need a replica set and the data is strongly relational (memberships ↔ cases ↔ docs) |
| Auth | **Server-side sessions** (opaque random token, hash stored; `HttpOnly`, `SameSite=Lax` cookie); passwords with **argon2-cffi** | JWT | A JWT can't be revoked without a lookup anyway, and would tempt you to embed roles in it. DB sessions + per-request permission lookup = instant revocation |
| Authorization | **Case-membership rows** (`case_memberships`: user, case, role, status) + firm membership, evaluated by one function | Casbin/OpenFGA policy engines; per-document ACLs; role in token | Policy engines are overkill for 5 users and hide the logic you must explain in the interview. Per-document ACLs multiply rows; token roles can't be revoked |
| Collaboration | **Server-authoritative block ops with optimistic versions** (`base_revision_id`) + 3-way text merge + explicit conflict records | **Yjs CRDT** (via `pycrdt`) | See §8.2. Short version: character-level CRDT interleaves two lawyers' edits to the *same sentence* into text neither wrote, and revisions/merges/permissions are harder to reason about on opaque binary updates |
| Encryption | `cryptography` library: **AES-256-GCM envelope encryption** (per-file data key, wrapped by a master key) | Whole-disk or SQLCipher | Established library, per-file keys, AAD binds ciphertext to file+case. SQLCipher would also cover the DB but adds a native-build dependency |
| DOCX | **python-docx** (+ direct XML for `numPr`) | docx (JS), pandoc | Same language as backend; full control over run formatting and fonts |
| PDF text | `pdfplumber` (or PyMuPDF) | OCR | PDFs supplied have a text layer |
| Search | **SQLite FTS5**, query *joined with membership* | External search engine | One DB; permission filter lives in the same SQL statement so results can't leak |
| Tests | `pytest` + `httpx` + Starlette `TestClient` (WebSocket) + a few Playwright smoke tests (optional) | — | Spec explicitly allows API-level tests as different users |

---

## 4. System architecture

### 4.1 Component diagram

```
┌─────────────────────────── Browser (Next.js + TypeScript) ───────────────────────────┐
│  Login · Case dashboard · File tree · Editor (TipTap) + Source pane · Comments       │
│  Review table · Branches / Review / Merge UI · AI panel · Presence · Sync badge      │
│  Outbox (unsent ops, persisted in localStorage) · Sync state machine                 │
└───────────────┬─────────────────────────────────────────────┬────────────────────────┘
         REST /api/v1 (Next rewrite → :8000)          WebSocket ws://localhost:8000/ws/…
                │                                             │  (cookie + Origin check)
┌───────────────▼─────────────────────────────────────────────▼────────────────────────┐
│                               FastAPI (single process)                               │
│                                                                                      │
│  Routers ─► Depends(current_user) ─► authorize(user, case, action) ─► Services       │
│                                                                                      │
│  Services:  cases · files(crypto) · search · docx_io · extraction · comments         │
│             edits(apply_edit) · revisions · merge · reviews · ai · audit             │
│                                                                                      │
│  Realtime hub: rooms[(doc,branch)] · user_conns[(user,case)] · presence              │
│  AI worker (asyncio):  queue → provider adapter (demo | real) → deliver_reply()      │
└───────────────┬──────────────────────────────────────────────────┬───────────────────┘
                │ SQL (BEGIN IMMEDIATE for writes)                 │ files
        ┌───────▼────────┐                                 ┌───────▼─────────────────┐
        │ SQLite (WAL)   │                                 │ data/blobs/*.bin        │
        │ schema+triggers│                                 │ AES-GCM ciphertext only │
        │ FTS5 index     │                                 │ data/keys/master.key    │
        └────────────────┘                                 └─────────────────────────┘
```

External services: **none required.** An optional real-LLM provider sits behind the same adapter interface, disabled by default (§10.2).

### 4.2 Life of an edit (the most important flow)

1. Browser edits a block → debounce (~600 ms) → builds an **op**: `{op_id (uuid), client_id, base_revision_id, type, block_id, payload}` → puts it in the **outbox** (localStorage) → shows **Saving…** → sends over WebSocket (or REST fallback).
2. Server `apply_edit()` opens `BEGIN IMMEDIATE` and, **inside the transaction**:
   1. session valid and not revoked;
   2. `authorize(user, case, 'doc.edit')` — reads `case_memberships.status` *now*;
   3. `(case, document, branch)` IDs are consistent (blocks IDOR);
   4. **idempotency:** if `(branch_id, op_id)` already exists → return the stored result (same revision), *after* step 2;
   5. **staleness:** load the block in `base_revision_id` and in the branch head. Unchanged → apply. Changed → 3-way text merge; clean → apply as *merged*; overlapping → create a **conflict record** (both texts kept), head unchanged;
   6. insert new immutable `revision` (parent = old head), compare-and-swap the branch head, insert `edit_ops` row, insert `audit_log` row (IDs + hashes, **no text**);
   7. `COMMIT`.
3. Only now: reply `ack{op_id, revision_id, outcome}` to the sender, then broadcast `remote_op` to the room.
4. Browser removes the op from the outbox on `ack` and shows **Saved**. If the reply is lost, the op stays in the outbox, is resent with the *same* `op_id`, and step 2.4 returns the original result — **applied once**.

### 4.3 Request-time permission flow (every read and write)

```
request ─► session lookup (valid? not expired/revoked?)
        ─► firm membership active?        ── no ─► 404
        ─► case.firm_id == membership.firm?── no ─► 404
        ─► case_memberships.status=active? ── no ─► 404
        ─► role grants <action>?          ── no ─► 403 (user *is* on the case; safe to say "not allowed")
        ─► object (file/doc/branch/…) really belongs to this case? ── no ─► 404
        ─► proceed
```

Non-members always get the **same 404 body** as for a non-existent ID, so existence of private documents isn't revealed by error messages, timing-obvious branches, or ID guessing.

---

## 5. Data model

### 5.1 Entity overview

```mermaid
erDiagram
  FIRMS ||--o{ FIRM_MEMBERSHIPS : has
  USERS ||--o{ FIRM_MEMBERSHIPS : joins
  FIRMS ||--o{ CLIENTS : serves
  CLIENTS ||--o{ CASES : owns
  CASES ||--o{ CASE_MEMBERSHIPS : grants
  USERS ||--o{ CASE_MEMBERSHIPS : holds
  CASES ||--o{ INVITATIONS : issues
  CASES ||--o{ FOLDERS : contains
  CASES ||--o{ SOURCE_FILES : stores
  CASES ||--o{ DOCUMENTS : has
  SOURCE_FILES ||--o{ SOURCE_BLOCKS : parsed_into
  SOURCE_FILES ||--o{ FINDINGS : cited_by
  DOCUMENTS ||--o{ BRANCHES : has
  BRANCHES ||--o{ REVISIONS : records
  REVISIONS ||--o{ REVISION_PARENTS : child_of
  BRANCHES ||--o{ EDIT_OPS : receives
  BRANCHES ||--o{ CONFLICTS : raises
  BRANCHES ||--o{ COMMENTS : has
  CASES ||--o{ REVIEW_REQUESTS : has
  REVIEW_REQUESTS ||--o{ MERGE_PREVIEWS : previews
  MERGE_PREVIEWS ||--o{ APPROVALS : approved_by
  REVIEW_REQUESTS ||--o| MERGE_RECORDS : merged_as
  CASES ||--o{ CASE_CONTEXT_ITEMS : has
  CASES ||--o{ AI_REQUESTS : has
  AI_REQUESTS ||--o{ AI_ATTEMPTS : tries
  AI_ATTEMPTS ||--o{ AI_REPLIES : receives
  CASES ||--o{ AUDIT_LOG : records
```

### 5.2 Key tables and the columns that matter

| Table | Key columns | Why it exists |
|---|---|---|
| `firms`, `clients`, `cases` | `cases(id, firm_id, client_id, code, name, created_by)` | Seed IDs (`A-ACQ-001` …) kept as `code` labels; new cases get a generated code unless one is given. Users create firms, clients and cases at run time |
| `users`, `firm_memberships` | `firm_memberships(user_id, firm_id, role: partner\|editor\|guest, status, invited_by)` | Kabir = `guest` of Mehta & Rao (invited). Firm membership is checked **in addition** to case membership; more are created at run time (§6.9) |
| `case_memberships` | `(case_id, user_id, role, status: active\|revoked, granted_by, revoked_at, revoked_by)`; **UNIQUE(case_id,user_id)** | The source of truth for "may this person touch this case". Revocation = flip status (history kept), never delete |
| `sessions` | `(id, user_id, token_hash, expires_at, revoked_at)` | Opaque tokens, hashed. **No role or case list inside** |
| `invitations` | `(id, kind: firm\|case, firm_id, case_id NULL, email, firm_role NULL, case_role NULL, token_hash, expires_at, used_at, used_by, revoked_at, created_by)` | Single-use + expiry; accept = one atomic `UPDATE … WHERE used_at IS NULL AND expires_at > now` and check `rowcount==1` |
| `folders` | `(id, case_id, parent_id, name)`; **UNIQUE(case_id,parent_id,name)** | Nested folders; move validates "not into own descendant" |
| `source_files` | `(id, case_id, folder_id, logical_source_id, source_revision, replaces_id, filename, mime, size, sha256, blob_path, wrapped_dek, nonce, key_id, status: active\|superseded\|archived, import_warnings)` | **Immutable originals.** `logical_source_id`+`source_revision` mirror `source_manifest.json` (`SRC-AGREEMENT` rev 1 → rev 2 `replaces` rev 1) |
| `source_blocks` | `(source_file_id, idx, block_id, page, type, text)` | Parsed paragraphs of each source — the target of every citation. Immutable |
| `documents` | `(id, case_id, folder_id, title, origin_source_file_id)` | An editable document created from (or alongside) a source |
| `branches` | `(id, document_id, name, head_revision_id, created_from_revision_id, created_by)` | `main` + user branches. Heads move by compare-and-swap |
| `revisions` | `(id, document_id, branch_id, kind: import\|autosave\|manual\|merge\|restore\|ai, author_id, note, snapshot_json, content_hash, created_at)` | **Immutable** (DB triggers abort UPDATE/DELETE). Full snapshot per revision (see §9.1) |
| `revision_parents` | `(revision_id, parent_id, ordinal)` | 1 parent normally, **2 for a merge**. This is the DAG used to find the merge base |
| `edit_ops` | `(id, branch_id, op_id, client_id, user_id, base_revision_id, result_revision_id, outcome: applied\|merged\|conflict\|rejected, reject_reason)`; **UNIQUE(branch_id, op_id)** | Idempotency + audit of every submitted change. Stores a payload *hash*, not text |
| `conflicts` | `(id, branch_id, block_id, base_text, server_text, client_text, client_user_id, status: open\|resolved, resolved_by, resolution_text, reason)` | Live-edit conflicts: **both versions retained** until a person decides |
| `comments` | `(id, case_id, document_id, branch_id, anchor_block_id, anchor_start, anchor_end, anchor_quote, anchor_prefix, anchor_suffix, created_revision_id, location_status: ok\|moved\|text_changed\|unresolved, author_id, body, status: open\|resolved, parent_id)` | Anchors by block ID + quote (§7.4) |
| `findings` | `(id, case_id, field_key, origin: extracted\|demo_ai\|lawyer_correction, kind: date\|amount\|days\|unknown, value_raw, value_norm, source_file_id, source_block_id, quote, quote_start, quote_end, author_id, confirmed_by)` | One row **per value per provenance**; pinned to a specific source revision |
| `review_requests` | `(id, case_id, document_id, source_branch_id, target_branch_id, state, requested_by, due_at, merged_revision_id UNIQUE)` | Review state machine (§9.5) |
| `merge_previews` | `(id, review_id, preview_no, base_rev_id, source_rev_id, target_rev_id, result_snapshot, conflicts_json, resolutions_json, result_hash, status: current\|superseded)` | **Immutable** previews; any resolution change creates a new one |
| `approvals` | `(id, review_id, preview_id, approver_id, base_rev_id, source_rev_id, target_rev_id, result_hash, status: active\|superseded\|consumed, superseded_reason)` | What Maya approved: *exactly* these two revisions and *this* combined text |
| `merge_records` | `(id, review_id UNIQUE, revision_id, approval_id UNIQUE, base_rev_id, source_rev_id, target_rev_id, merged_by, resolutions_json)` | UNIQUEs make double-merge impossible at the DB level |
| `case_context_items` | `(id, case_id, body, source_file_id, source_block_id, version, created_by, deleted_at)` | Case-specific AI instructions/context with sources |
| `ai_requests`, `ai_attempts`, `ai_replies` | request: `(case_id, branch_id, input_revision_id, selection_json, instruction, context_refs_json, status, outcome, current_attempt_id, progress)`; attempt: `(attempt_no, attempt_uuid, status)`; reply: `(reply_id UNIQUE, attempt_id, disposition)` | Attempt identity + reply de-duplication (§10) |
| `idempotency_keys` | `(key, user_id, route, response_json)` | For approve / merge / restore / resolve double-submits |
| `audit_log` | `(id, ts, actor_id, case_id, action, object_type, object_id, revision_id, meta_json)` | Append-only (triggers). **IDs and hashes only — never document text** |

### 5.3 Database-level guarantees (put these in the README "Database setup")

```sql
PRAGMA journal_mode = WAL;        -- crash-safe atomic commits, readers don't block the writer
PRAGMA synchronous  = FULL;       -- fsync on commit → "Saved" survives kill -9 / power loss
PRAGMA foreign_keys = ON;         -- referential integrity
PRAGMA busy_timeout = 5000;

-- Immutability (revisions, merge_previews, audit_log, source_blocks)
CREATE TRIGGER revisions_no_update BEFORE UPDATE ON revisions
  BEGIN SELECT RAISE(ABORT, 'revisions are immutable'); END;
CREATE TRIGGER revisions_no_delete BEFORE DELETE ON revisions
  BEGIN SELECT RAISE(ABORT, 'revisions are immutable'); END;
```

Python's `sqlite3` auto-transaction behaviour is surprising — open connections with `isolation_level=None` and issue `BEGIN IMMEDIATE` / `COMMIT` yourself inside one helper (`db.write_tx()`), so every write path goes through a single audited place.

---

## 6. Task 1 — Workspace, permissions, files

### 6.1 Roles and the permission matrix (define it in **one** Python dict)

| Action | Partner | Editor | Invited reviewer |
|---|:-:|:-:|:-:|
| View case, documents, history, comments | ✔ | ✔ | ✔ |
| Preview files | ✔ | ✔ | ✔ |
| Download files / export DOCX | ✔ | ✔ | ✘ *(assumption — document it)* |
| Upload, rename, move files & folders | ✔ | ✔ | ✘ |
| Edit document text | ✔ | ✔ | ✘ |
| Comment, resolve / reopen comments | ✔ | ✔ | ✔ |
| Create branch | ✔ | ✔ | ✘ |
| Request review | ✔ | ✔ | ✘ |
| Ask for changes on a review | ✔ | ✘ | ✔ |
| **Approve a review** | ✔ | ✘ | ✘ |
| **Execute merge** | ✔ | ✘ | ✘ *(assumption: partner-only)* |
| Request / accept / undo AI rewrite | ✔ | ✔ | ✘ |
| Manage case context for AI | ✔ | ✔ | ✘ |
| Change roles, remove members, send invites | ✔ | ✘ | ✘ |

Approval additionally requires the approver to be a partner **with current, active case access at that moment**.

**Two scopes.** The matrix above is *case-level*. Creating cases, adding clients and inviting people into a firm are *firm-level* actions (firm partners only), decided by `authorize_firm()`. A person's case role can never exceed their firm role. See §6.9.

### 6.2 `authorize()` — the single choke point

```python
def authorize(tx, user_id, case_id, action) -> Membership:
    m = tx.one("""
        SELECT cm.role FROM case_memberships cm
        JOIN cases c            ON c.id = cm.case_id
        JOIN firm_memberships f ON f.user_id = cm.user_id AND f.firm_id = c.firm_id
        WHERE cm.user_id=? AND cm.case_id=? AND cm.status='active' AND f.status='active'
    """, user_id, case_id)
    if not m:                       raise NotFound()          # same body as a missing object
    if action not in PERMS[m.role]: raise Forbidden(action)
    return m
```

* Called from a FastAPI dependency (`require_case_access("doc.edit")`) **and** again inside `apply_edit`, `approve`, `execute_merge`, `deliver_reply`, `accept_proposal` — i.e. *inside the write transaction* — so there is no gap between "checked" and "written".
* Each endpoint that takes an object ID resolves the object **through its case** (`WHERE id=? AND case_id=?`); a valid ID from another case returns 404 (blocks IDOR, e.g. Nisha guessing the Aravali doc ID).

### 6.3 Alternative considered (needed for brainstorming Q2)

| Option | Verdict |
|---|---|
| **Case-membership rows + firm membership (chosen)** | Easy to revoke (one row), easy to audit, easy to explain, matches seed data |
| Per-document ACLs | Finer control but one grant row per document per user; revoking a user from a case means touching many rows; easy to forget one |
| Role embedded in JWT / session | Fast, but a removed user keeps access until expiry — violates the revocation requirement |
| Policy engine (Casbin/OpenFGA) | Powerful but heavyweight; the logic would live outside your code and be harder to defend in the interview |

### 6.4 Invitations

* Two kinds: **firm** invitations (`POST /firm/invitations`, firm partner; role partner or editor) and **case** invitations (`POST /cases/{id}/invitations`, case partner; outside reviewer). Random 32-byte token, **store only SHA-256(token)**, `expires_at` (e.g., 48 h), optional bound email. The raw link is shown once.
* `POST /invitations/{token}/accept` → one SQL statement: `UPDATE invitations SET used_at=now, used_by=? WHERE token_hash=? AND used_at IS NULL AND expires_at>now AND revoked_at IS NULL`; if `rowcount != 1` → generic "invalid or expired link". In the same transaction: if the email has no account, create it from the `name` and `password` in the request; a firm invitation creates the firm membership; a case invitation creates a `guest` firm membership (shown as reviewer) plus the case membership.
* Test: accept twice (second fails), accept after expiry (fails), accept revoked invite (fails).

### 6.5 Revocation: how Nisha is cut off everywhere (brainstorming Q3)

`PATCH/DELETE /cases/{id}/members/{user}` (partner only), in **one transaction**:

1. set `case_memberships.status='revoked'`, `revoked_at/by`;
2. cancel her in-flight AI requests for this case (or let `deliver_reply` reject them);
3. write an `audit_log` row;
4. `COMMIT`, **then** `hub.disconnect(user, case)` → sends `{type:"access_revoked"}` and closes her sockets with code **4403**.

Why this works for every path:

| Path | Why it's blocked |
|---|---|
| Open tab, next REST call | `require_case_access` re-reads membership → 404 |
| Open tab, live updates | Server closed the socket; she was removed from `rooms` and `user_conns` |
| Open tab that *missed* the push | Every WS message re-runs `authorize()` → rejected + closed |
| Old login / old session cookie | Session proves *who* she is, not *what* she may do; roles are never in the session |
| Reconnecting after being offline | WS handshake runs `authorize()` → refused; pending ops get `reject(ACCESS_REVOKED)` if sent via REST fallback; the UI shows **"Access removed — N unsent changes were NOT saved"** |
| Retried op already queued | `apply_edit` calls `authorize()` **before** the idempotency lookup, so even a retry of a previously-seen op is re-checked |

**State the limit honestly** (the PDF asks for it): removing access cannot erase a file she already downloaded or text already visible/copied in her browser tab.

### 6.6 Files: upload, storage, encryption, download

* **Validation:** extension allow-list (`.docx`, `.pdf`), **magic-byte sniff** (PDF starts `%PDF-`; DOCX is a ZIP containing `[Content_Types].xml` and `word/document.xml`), size cap (e.g. 10 MB), ZIP-bomb guard (cap total uncompressed size / entry count), sanitised filename (ignore any client path).
* **Envelope encryption** (`cryptography`): generate a random 32-byte *data key* per file → AES-256-GCM encrypt content with a 12-byte nonce → wrap the data key with the *master key* (`AES key wrap` or AES-GCM) → store `wrapped_dek`, `nonce`, `key_id` in `source_files`; ciphertext in `data/blobs/<uuid>.bin`. Use **AAD = file_id ‖ case_id** so a blob copied into another record/case fails authentication. Master key from `MASTER_KEY` env or auto-generated `data/keys/master.key` (git-ignored, **not in the ZIP**).
* **Decrypt only inside** `files.open_for_read(user, file_id)`, after `authorize()`. Verify SHA-256 against the stored hash (and, at seed time, against `source_manifest.json`).
* **Serving:** `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment` for downloads, `inline` only for authorised PDF preview. No content-hash ETags.
* **Folders:** nested, rename, move (cycle check), unique names per folder. Move/rename audited.

### 6.7 Search

* FTS5 table filled from extracted text; the query is **always case-scoped and joined to membership in the same statement**:

```sql
SELECT d.id, snippet(fts,…)
FROM fts JOIN source_files d ON d.id = fts.rowid
JOIN case_memberships m ON m.case_id = d.case_id
WHERE fts MATCH :q AND d.case_id = :case_id AND m.user_id = :uid AND m.status = 'active';
```
* Unauthorised user → 404 (not an empty list that confirms the case exists). Results never include counts or titles from other cases.
* **Known limitation to state:** the FTS index stores extracted text in plaintext inside the DB (originals are encrypted). Mitigation options: SQLCipher, or an in-memory index rebuilt at startup.

### 6.8 Error hygiene, logging, audit

* Uniform error bodies (`{"error":"not_found"}`); never echo filenames, titles or IDs of things the caller can't see.
* Structured JSON logs with a **redaction filter**: log IDs, actions, and hashes only. A test greps captured logs for the canary strings.
* `audit_log` rows for: login, invite create/accept, role change, member removal, upload/replace, download, export, branch create, review request/approve/merge, AI request/accept/reject, access-denied events (no text).

### 6.9 Creating firms, people, cases and assignments

The seed (two firms, five people, three cases) shows what the product must support. It is **not the full set**. People using the product create their own firms, partners, editors, reviewers, clients and cases in any number.

| Who | Can |
|---|---|
| Anyone | `register_firm`: new firm plus its first partner (optional self-registration) |
| Firm partner | `create_client`, `create_case` (creator becomes the case's partner), `invite_to_firm` (partner or editor), `change_firm_role`, `deactivate_member`, view the firm directory |
| Case partner | `assign_member` (any firm member, role ≤ their firm role), `change_role`, `remove_member`, invite an outside reviewer |
| Invitee | `accept_invitation` (sets name and password if no account) |

```python
FIRM_PERMISSIONS = {"partner": {"case.create","client.create","firm.invite","firm.manage_members","firm.view_directory"},
                    "editor": set(), "guest": set()}

def authorize_firm(tx, user_id, firm_id, action):
    m = tx.one("SELECT role FROM firm_memberships WHERE user_id=? AND firm_id=? AND status='active'", user_id, firm_id)
    if not m:                              raise NotFound()    # does not reveal that the firm exists
    if action not in FIRM_PERMISSIONS[m.role]: raise Forbidden(action)

def create_case(user, firm_id, name, client_id=None, new_client_name=None, code=None, members=()):
    with db.write_tx() as tx:
        authorize_firm(tx, user, firm_id, "case.create")
        client = resolve_or_create_client(tx, firm_id, client_id, new_client_name)   # client must belong to this firm
        case = insert_case(tx, firm_id, client, code or next_code(tx, firm_id), name, created_by=user)
        add_case_member(tx, case, user, role="partner")            # the creator is the first partner
        for person, role in members: assign_member(tx, user, case, person, role)  # ceiling + same-firm checks
        audit(tx, "case.create", case)
```

Invariants (each has a test, §13.2):

1. **Visibility is by case membership.** A firm partner does not see cases they were not added to; a new case is visible only to its assigned people (how the restricted case works).
2. **Role ceiling:** case role ≤ firm role (partner ≥ editor ≥ reviewer); `guest` can only be a reviewer.
3. **Every case keeps at least one active partner:** the last partner cannot be removed or demoted.
4. **Assignment stays inside the firm**, except outside reviewers, who join by invitation as guests of that firm.
5. **Deactivating a firm member** revokes all their case memberships in that firm in one transaction (history kept); because permissions are read live, open tabs are cut off at once.
6. **The seed uses these same functions** with explicit codes; nothing about it is special. Tests run the access matrix on created data as well as seeded data.

---

## 7. Task 2 — Evidence-linked editor

### 7.1 Document model

A document is an **ordered list of blocks**. Each block has a stable `block_id` (UUID) that never changes — not on edit, not on move.

```json
{
  "blocks": [
    {"id":"b_9f2…","type":"heading","level":2,
     "content":[{"t":"2. Liability cap"}]},
    {"id":"b_7a1…","type":"paragraph",
     "content":[{"t":"The Seller’s aggregate liability … INR 3,000,000. "},{"t":"Subject to review.","marks":["italic"]}]},
    {"id":"b_c03…","type":"list_item","list":"ordered","depth":0,
     "content":[{"t":"Review the liability clause. / दायित्व की धारा की समीक्षा करें।"}]}
  ]
}
```

* One list item = one block (so list items merge/comment/move independently). Ordered numbering is computed at render/export from consecutive `ordered` blocks.
* `text` (plain) is derived from `content`; `content_hash` per block = SHA-256 of canonical JSON (NFC-normalised text).
* A revision's `snapshot_json` is the full block array + per-block hash.

### 7.2 How a paragraph, branch and source version are identified (brainstorming Q1)

| Thing | Identity |
|---|---|
| Paragraph | `block_id` — stable across edit and move |
| Branch | `branches.id` (belongs to one document) |
| Version | `revisions.id` (immutable); a block's text at a version = lookup in that revision's snapshot |
| Source version | `source_files.id` with `(logical_source_id, source_revision)`; its paragraphs are `source_blocks.block_id` |
| A citation | `(source_file_id, source_block_id, quote, quote_start, quote_end)` — **never** "clause 2" |

### 7.3 DOCX import / export

**Import (`docx_io.import_docx`)** — iterate paragraphs with python-docx:

| Word feature | Mapping |
|---|---|
| `Title` / `Heading N` style | `heading` block, `level` |
| `ListBullet` / `ListNumber`, or `numPr`→`numId`→`numbering.xml` (`bullet` vs `decimal`) | `list_item` block, `list: bullet\|ordered`, `depth` from `ilvl` |
| Run bold / italic (including style-inherited) | `marks` on text spans |
| Hindi / any Unicode | Kept as-is, NFC-normalised |
| Header / footer, tables, images, comments, tracked changes, footnotes, custom fonts, margins, page breaks | **Not preserved** → recorded in `import_warnings` and shown in the UI as an "Import notes" panel (table/image/etc. counts) |

The original file is stored **unchanged and encrypted**; the editable document is a *derived* copy with `origin_source_file_id`.

**Export (`docx_io.export_docx(revision_id)`)**: headings via `add_heading`; lists via `List Bullet` / `List Number` styles; runs carry bold/italic; for text containing Devanagari set the **complex-script font** (e.g. *Nirmala UI* / *Noto Sans Devanagari*) on the run (`w:rFonts w:cs`, `w:hAnsi`) and `w:lang w:bidi="hi-IN"`. Fonts/margins/page breaks may differ from the original — that's explicitly acceptable.

**Round-trip test (`test_docx_roundtrip_hindi_note`)**: import `03_bilingual_client_note.docx` → make a small edit → export → re-import → assert: same block count/order, same headings, same bullet vs numbered kind, bold+italic spans present, and the exact line `सूचना की अवधि अभी तय नहीं हुई है।` is present (NFC-compared).

**PDF:** stream decrypted bytes to `react-pdf` through the authorised endpoint; extract text server-side at import (for search + citations).

### 7.4 Comments that survive edits and moves (brainstorming Q2)

**Anchor** = `block_id` + `quote` (selected text) + `prefix/suffix` (≈20 chars each side) + offsets as a *hint only*.

| Event | Result |
|---|---|
| Text edited elsewhere in the block | Re-find `quote` (exact, then prefix/suffix-assisted). Found uniquely → offsets updated, `ok` |
| Block **moved** | Same `block_id` → still attached; `location_status='moved'` (shows "moved from clause 2") |
| Quote no longer found but block still exists | Comment kept on the *block*; `text_changed` → "needs another review" |
| Block **deleted** | Comment **kept**, `unresolved`, shows stored quote + "paragraph deleted in revision N". **Never** re-attached to a neighbouring paragraph by position |
| Text cut-and-pasted (new `block_id`) | Honest outcome: becomes `unresolved` — state this as a limitation. Provide an explicit ▲▼ "Move" op that preserves IDs |

*Alternatives considered:* raw character offsets (break on any edit above); CRDT relative positions (tied to the CRDT choice; fail when the paragraph is deleted); fuzzy/semantic re-matching (risk of attaching to the *wrong* text — the exact failure the task warns about).

A comment records `document_id, branch_id, created_revision_id` and shows the revision/branch it was written on. On merge, open comments from both branches are re-homed onto the target branch by `block_id` and re-validated.

### 7.5 Source pane and review table

**Side-by-side:** left = source viewer (PDF or parsed DOCX blocks, with the cited sentence highlighted); right = editable draft. A source is chosen explicitly (defaults to the document's origin source revision).

**Extraction (`extraction.extract(source_file)`)** — deterministic code, with a "demo AI" prepared-values fallback behind the same interface:

| Field | Rule | Notes |
|---|---|---|
| `effective_date` | sentence matching `takes effect|effective date|starts` + `(\d{1,2}) (Month) (\d{4})` | v1: clause 1 → 15 June 2027. Terms (PDF): "Proposed effective date" → 1 July 2027 (*proposed*) |
| `liability_cap` | sentence matching `liability|cap` + `INR\s*[\d,]+` → strip separators | Handles `3,000,000` and `18,75,000` |
| `notice_period_days` | sentence with `notice` + `(\d+) (calendar )?days`; **negation/absence** (`no notice period`, `not yet decided`, `undecided`, or no notice clause at all) → `kind='unknown'` | **Never 0.** v2 clause 4 → 30 days |

Each result is stored with `source_file_id`, `source_block_id`, the exact sentence (`quote`) and offsets.

**Review-status derivation (`findings.status_for(field)`):**

| Condition | Status shown |
|---|---|
| ≥2 distinct normalised document values | **Different values — needs review** |
| Only unknown/absent values | **Unknown — do not show 0 days** |
| Single value | **Single source** |
| Lawyer correction exists | Shown **in its own row**, labelled **"Lawyer correction by <name> — not partner approval"**; original values and sources stay visible |
| `confirmed_by` set (optional partner flag) | "Confirmed by <partner>" — a separate fact from a correction |

**Source-replacement behaviour (importing `07_…v2.docx`):**

* New `source_files` row: same `logical_source_id`, `source_revision=2`, `replaces_id=<rev 1 id>`. Rev 1 becomes `superseded`, bytes untouched.
* Rev-1 findings **keep pointing at rev 1** and are labelled **"Older version"**; if the blob can't be opened → **"Source unavailable"**. New rev-2 findings appear as a separate set.
* `references.check_against(new_source)` produces a report: for every comment/citation quote, is it found in v2 (and at which clause)? e.g. *"Liability sentence: not found verbatim (amount changed 3,000,000 → 4,000,000; now clause 3) → needs another review."*

Test (Task 2 check): move a cited clause, delete a commented paragraph, import v2 → report lists *valid* (moved/unchanged), *needs review*, *unresolved*.

---

## 8. Task 3 — Real-time editing and recovery

### 8.1 Method: server-authoritative block ops + optimistic versions

* The server holds the truth (branch head revision). Clients send ops against a `base_revision_id` they last saw.
* **Same block untouched since base** → apply.
* **Same block changed since base** → `merge_block_text(base, server, client)`:
  * Tokenise on **whitespace only** (keeps Devanagari clusters intact) and run a 3-way diff on tokens.
  * Non-overlapping hunks → auto-merge, outcome `merged` (*SHOULD-tier; MVP may treat any concurrent change to one block as a conflict*).
  * Overlapping hunks or differing formatting marks → **conflict record**; server head is unchanged; the client's text is stored in `conflicts` and stays in the author's outbox until resolved. Nothing is discarded.
* Different blocks → never conflict (that's Maya editing a different clause).

### 8.2 Why not a CRDT (brainstorming Q2) — and when I'd flip

| | Version-check + conflict records (chosen) | Yjs CRDT |
|---|---|---|
| Same-sentence offline edits | Preserves both exactly as written; a human picks | Auto-merges characters — can interleave into wording **neither lawyer wrote** (bad in contracts) |
| Fit with revisions, merges, review | Natural: each accepted op = an immutable revision; merge engine reuses the same block logic | Opaque binary updates; must still snapshot into revisions and re-derive blocks |
| Permission check per change | Plain JSON op → easy | Must decode binary updates to enforce per-case rules |
| Convergence regardless of order | Not guaranteed — *first arrival wins the head; second becomes a conflict or merge* | Guaranteed |
| Implementation risk in 5 days | Low | Medium–high (Python CRDT binding, persistence, awareness) |

Be upfront in the README: the order-independence test is "both arrival orders preserve both texts and raise a conflict" — not "both orders yield identical text", because that isn't a property of this design.

### 8.3 WebSocket protocol — `ws://localhost:8000/ws/documents/{doc}/branches/{branch}`

Handshake: cookie session + **Origin allow-list** (blocks cross-site WebSocket hijacking) + `authorize(doc.read)`.

| Direction | Message | Purpose |
|---|---|---|
| C→S | `hello{client_id, last_revision_id}` | Join room; request catch-up |
| S→C | `welcome{head_revision_id, snapshot, presence[], open_conflicts[]}` | Initial state |
| C→S | `op{op_id, base_revision_id, type: update_block\|insert_block\|delete_block\|move_block, block_id, payload}` | Edit |
| S→C | `ack{op_id, revision_id, outcome: applied\|merged\|duplicate}` | **The only trigger for "Saved"** |
| S→C | `reject{op_id, reason: ACCESS_REVOKED\|INVALID\|STALE_BRANCH}` | Op refused |
| S→C | `conflict{conflict_id, block_id}` | Needs a human |
| S→C | `remote_op{revision_id, author, …}` | Someone else's committed change |
| C↔S | `presence{cursor_block_id, state}` | Who's online / where |
| S→C | `access_revoked` | Close + show message |
| S→C | `ai_progress{request_id, status, progress}` | Task 5 updates |

A REST twin (`POST /documents/{id}/branches/{bid}/ops`) uses the *same* `apply_edit()` — handy for tests and for the "lost reply" simulation.

### 8.4 Client state machine and outbox

```
Saved ──edit──► Saving ──ack──► Saved
  │                │ no ack / socket drops
  │                └────────────► Offline (ops stay in outbox, text stays in the tab)
  └─ server says conflict ─────► Conflict (card shows server vs. my version)
  └─ access_revoked / 4403 ────► Access removed ("N unsent changes were NOT saved")
```

* The outbox is persisted to `localStorage` keyed by user+doc+branch, so a refresh doesn't lose typed text (the spec requires it survive in the open tab; this is a bonus).
* On reconnect: `hello` → flush outbox in order, same `op_id`s.
* If a remote op touches a block the local user is mid-edit on, show a banner ("Someone changed this paragraph — will merge when you save"); never overwrite the local text.

### 8.5 The three required scenarios, step by step

| Scenario | What happens |
|---|---|
| **Arjun & Nisha edit the same sentence offline** | Both outboxes hold ops with the same `base_revision_id`. First to reconnect is `applied`. Second is stale → `merge_block_text` overlaps → **conflict card** showing base / current / "my" text with *Keep mine / Keep theirs / Edit combined + reason*. Resolution = a normal new revision; the conflict row keeps both originals. Maya editing another clause meanwhile → `applied`, no conflict |
| **Lost "Saved" reply, retry, restart** | Server commits and writes `edit_ops(op_id)`; reply is dropped (test hook closes the socket after commit). Client resends the same `op_id` → `authorize()` → idempotency hit → returns `outcome: duplicate` with the **same** `revision_id`. Restart backend (`kill -9`) → SQLite WAL + `synchronous=FULL` → still one row / one revision. Test asserts `COUNT(*)=1` for both |
| **Access removed while offline** | Nisha types offline; Maya removes her; Nisha reconnects → handshake refused (4403) / REST op returns 404-class; UI: *"Your access to this case was removed. 1 unsent change was **not saved**."* Test asserts no `edit_ops`/`revisions` row for that op and that an audit row `edit_rejected_no_access` exists (no text) |

### 8.6 Timing measurement (for the README)

`scripts/measure_latency.py`: two authenticated WS clients (Arjun, Nisha) on the same doc+branch on one machine; Arjun sends 50 ops with `time.perf_counter()` stamped immediately before send; Nisha stamps on receipt of `remote_op` carrying the same `op_id`; report **median / p95** in ms. Record the machine, OS, and the method in the README. Expect low tens of ms locally — report what you actually measure.

---

## 9. Task 4 — Git-style revision and merge engine

### 9.1 Versions: full snapshots vs. storing deltas (brainstorming Q1)

I store a **full block snapshot per revision** (+ per-block hashes) and compute diffs on demand.

| | Full snapshots (chosen) | Deltas |
|---|---|---|
| Immutability / audit | Each revision self-contained; trivially immutable | Must replay chain; corrupt link breaks history |
| Merge base lookup | Read one revision | Reconstruct by replaying |
| Storage | Fine for contract-sized docs (KBs) | Smaller at scale |
| Complexity | Low | Higher |

Autosaves are debounced client-side so revision count stays reasonable; the UI groups autosaves and highlights *named* versions.

### 9.2 Revision graph

```mermaid
graph LR
  R1["r1 import (main)"] --> R2["r2 autosave"]
  R2 --> A1["A1 Arjun branch"]
  R2 --> N1["N1 Nisha branch"]
  A1 --> A2["A2"]
  A2 --> M1["M1 merge (parents A2, N1)"]
  N1 --> M1
  M1 --> M2["M2 main continues"]
```

* Every revision records `author, note, kind, parents` (1 or 2). A merge revision records **both** inputs.
* **Restore** = copy an old snapshot as a **new** revision after the current head (`kind=restore`, note "Restored from r…"). Draft 1 → 2 → 3(restore of 1): drafts 1 and 2 are untouched.
* **Compare** any two revisions: block-level diff (added / removed / changed / moved) with word-level highlighting.
* **Branch from a saved revision:** new `branches` row whose first revision's parent is that revision.

### 9.3 Finding the shared starting version (brainstorming Q2)

```python
def merge_base(tx, rev_a, rev_b):
    anc_a, anc_b = ancestors_incl(tx, rev_a), ancestors_incl(tx, rev_b)   # walk revision_parents
    common = anc_a & anc_b
    if not common: raise NoCommonAncestor()
    best = {c for c in common if not any(c in ancestors_strict(tx, d) for d in common if d != c)}
    if len(best) != 1: raise AmbiguousMergeBase(best)     # stop and explain in the UI
    return best.pop()
```

Because a merge revision has **two parents**, after merging A2+N1 into M1, a *later* merge of the same two branches finds the base at/after the previous merge — so changes already merged are *before* the base and are **not applied twice** (Q7). If the base is missing or ambiguous (criss-cross history), the merge **stops with an explanation**.

### 9.4 Three-way merge, clause by clause (`merge.three_way(base, ours, theirs)`)

For each `block_id` across the three snapshots:

| Base | Ours (target) | Theirs (source) | Result |
|---|---|---|---|
| same | same | changed | take theirs |
| same | changed | same | take ours |
| X | Y | Y | take Y (identical change) |
| X | Y | Z | try intra-block token merge; clean → merged; else **conflict `text`** (show base/ours/theirs) |
| X | deleted | changed | **conflict `delete_modify`** |
| X | deleted | same (or both deleted) | delete |
| absent | absent | added | add (placed after its predecessor) |
| absent | added | added (different) | keep both, flag "both added here" |

**Order/move:** if only one side reordered relative to base → take that order (a moved clause carries its ID, comments, and edits); both reordered differently → **conflict `order`**.

Your spec example falls out exactly: *Effective date* (only Arjun changed → keep 1 July) · *Notice period* (only Nisha added a new block → keep) · *Liability cap* (both changed differently → conflict, show both values).

**Conflict resolution:** per conflict choose *Keep ours / Keep theirs / Custom text* + required **reason**; stored in `resolutions_json` (who, when, chosen wording, reason). **Open comments are retained** and re-homed by `block_id`.

**Refuse to merge when unsafe:** no unique merge base, a block whose marks differ under a text conflict with no resolution, or unresolved conflicts → merge button disabled with an explanation.

### 9.5 Review states and approvals (brainstorming Q1)

```mermaid
stateDiagram-v2
  [*] --> Draft
  state "In Review" as InReview
  state "Changes Requested" as ChangesRequested
  Draft --> InReview: request review (editor/partner)
  InReview --> ChangesRequested: request changes (partner/reviewer)
  ChangesRequested --> InReview: new saved version + re-request
  InReview --> Approved: partner approves a specific preview
  Approved --> InReview: either branch or the combined text changed (approval superseded, kept in history)
  Approved --> Merged: atomic merge succeeds
  Merged --> [*]
```

**What an approval is bound to** — `approvals` row stores: `source_rev_id`, `target_rev_id`, `base_rev_id`, `preview_id`, **`result_hash`** (SHA-256 of the canonical combined text, including conflict resolutions). It is **valid for exactly that triple and nothing else.**

**Three independent layers reject a stale approval** (answers Q8 — wording changes, neither branch changes):

1. *On change:* any new revision on either branch, or any change to resolutions, runs `reviews.on_changed()` → sets approval `superseded`, review back to **In Review**, creates a **new immutable preview**. The old approval is kept in history.
2. *On approve:* approving a preview whose `source_rev/target_rev` no longer equal the current heads → `409 STALE_PREVIEW`.
3. *On merge:* `execute_merge` **recomputes** the combined text from `(base, current source head, current target head, saved resolutions)` and requires: heads equal the approval's, `hash(result) == approval.result_hash`, approval `status='active'`. Anything else → refuse.

### 9.6 The merge transaction (all-or-nothing) (brainstorming Q3)

```python
def execute_merge(user, review_id, idem_key):
    with db.write_tx() as tx:                       # BEGIN IMMEDIATE
        authorize(tx, user, case, "merge.execute")   # partner, active
        if (done := idempotent(tx, idem_key, user)): return done
        rv = load_review(tx, review_id)
        if rv.merged_revision_id: return existing_result(rv)   # double-submit → same answer
        require(rv.state == "Approved")
        ap = active_approval(tx, rv); require(approver_still_partner(tx, ap))
        base = merge_base(tx, ap.source_rev, ap.target_rev) ; require(base == ap.base_rev)
        require(heads_equal(tx, rv, ap)); result = three_way(...apply saved resolutions...)
        require(sha256(canon(result)) == ap.result_hash)
        rev = insert_revision(tx, kind="merge", parents=[ap.target_rev, ap.source_rev], snapshot=result)
        cas_update_head(tx, rv.target_branch, old=ap.target_rev, new=rev)
        set_review_state(tx, rv, "Merged", merged_revision_id=rev)
        mark_approval(tx, ap, "consumed"); insert_merge_record(tx, ...)   # UNIQUE(review_id), UNIQUE(approval_id)
        rehome_comments(tx, ...); audit(tx, ...)
        fault_point("merge_before_commit")          # dev-only crash hook
    # COMMIT happens when the with-block exits cleanly
```

* **Atomicity:** one SQLite transaction. If the process dies anywhere before `COMMIT`, SQLite rolls back from the WAL on restart — the target head still points at the old revision and no orphan rows exist.
* **Double submit:** same `Idempotency-Key` → stored response; and even without a key, the `UNIQUE` constraints on `merge_records` and `review_requests.merged_revision_id` make a second merge impossible.
* **Crash test:** with `DEV_TOOLS=1`, `FAULT_INJECT=merge_before_commit` calls `os._exit(1)` inside the transaction. The test restarts the app and runs `check_invariants()`: *either* (merge revision ∧ two parents ∧ head moved ∧ review Merged ∧ approval consumed ∧ merge_record) *or* none of them. Then merge again and show the base used.
* **Export:** `export?revision_id=<merge revision>` marks the file *Approved* only for revisions listed in `merge_records`.

---

## 10. Task 5 — AI suggestions, agent UI, context

### 10.1 Request lifecycle (brainstorming Q1)

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running
  running --> waiting_for_review: valid reply (proposal stored)
  running --> failed: provider error / stale / access / context checks fail
  queued --> cancelled: cancel
  running --> cancelled: cancel
  waiting_for_review --> completed: accept or reject (outcome recorded)
  waiting_for_review --> cancelled: cancel
  failed --> queued: retry (attempt +1)
  cancelled --> queued: retry (attempt +1)
```

`ai_requests` records everything needed to judge a reply later: `case_id, branch_id, document_id, input_revision_id, selection{block_id, start, end, text, text_hash}, instruction, context_refs[{item_id, version}], attempt, status, outcome, progress`.

### 10.2 What is sent to an AI service (brainstorming Q3)

**Allow-list payload only:** the selected text, the user's instruction, and **this case's** context items the user chose/attached. Never: other cases' data, files, comments, names of other parties, or anything not selected. The payload builder is the only code path to a provider, it re-checks every context item belongs to `case_id`, and logs **IDs/hashes only**.

* Providers: `demo` (default, local, prepared replies) and optional `external`. External is **off unless** `ALLOW_EXTERNAL_AI=1` *and* a partner enabled it for that case; otherwise requests are blocked with a clear error and an audit row.
* Unauthorised requests (no `ai.request` permission, disallowed provider, context from another case) are rejected before anything is queued.

### 10.3 Demo mode — prepared replies, real logic

* `ai_providers/demo.py` loads `ai_cases.json` scenarios (`NORMAL, DELAYED_RESULT, DUPLICATE_RESULT, CANCELLED, RETRY_OLD_REPLY, ACCESS_REMOVED, CONTEXT_REMOVED, FAILED`). A dev dropdown picks the scenario; a **"hold reply"** switch plus `POST /dev/ai/release` makes delays deterministic for demos/tests.
* For the example sentence it returns the supplied `proposed_text`; for any other selection, a deterministic rule-based rewrite (e.g., *aggregate → total*, *shall → must*) so it works on any text.
* **Everything after the reply is real code** — the demo provider only produces text, then calls the same `deliver_reply()` as a real provider would.

### 10.4 `deliver_reply()` — checks when a reply arrives

```python
def deliver_reply(request_id, attempt_uuid, reply_id, body):
    with db.write_tx() as tx:
        req = lock_request(tx, request_id)
        if reply_seen(tx, reply_id):                        return disposition("duplicate_ignored")
        if attempt_uuid != req.current_attempt_uuid:        return record(tx, "discarded_old_attempt")   # RETRY_OLD_REPLY
        if req.status in ("cancelled", "completed"):        return record(tx, "discarded_cancelled")     # CANCELLED
        if not has_perm(tx, req.user, req.case, "ai.request"): fail(req, "ACCESS_REMOVED"); drop_body()  # ACCESS_REMOVED
        if context_changed(tx, req):                        fail(req, "CONTEXT_CHANGED")                # CONTEXT_REMOVED
        if input_stale(tx, req):                            fail(req, "STALE_INPUT")                    # DELAYED_RESULT
        else: store_proposal(req, body); set_status(req, "waiting_for_review")
```

`input_stale` = the target block's current `content_hash` ≠ the hash of the selection at request time (or the block is gone). Other blocks changing is fine — the proposal only touches its own block.

### 10.5 Accept, reject, undo (brainstorming Q2)

* **Accept** re-runs the checks (permission, block unchanged, context unchanged, not cancelled) and then submits an ordinary **`update_block` op through `apply_edit()`** with `source=ai_request_id`. So it creates a normal revision on the selected branch and obeys the same version checks, permission rules and review rules as a human edit (including superseding an approval if the branch was Approved).
* **Duplicate accept** → same `op_id` derived from `request_id` → idempotent, one revision.
* **Reject** → outcome `rejected`; document untouched.
* **Undo** → another normal op restoring the previous block text, allowed only if the block is still exactly what the AI revision produced; otherwise refuse with an explanation and offer a manual edit.
* **Alternative considered for late replies:** auto-rebase the proposal onto the new text. Rejected — it can silently re-introduce wording the team already replaced. Chosen: **reject with a visible reason + one-click "re-run on current text"** (new attempt).
* UI: old vs proposed diff, source references (context items with their sources), status badge with progress, Cancel / Retry / Feedback (thumbs + note), and a **warning if numbers/amounts differ** between selection and proposal (generic number-invariant check).

### 10.6 Case context

`case_context_items` store instructions with their source (`source_file_id` + block, e.g. the client note). CRUD is case-scoped and permission-checked; edits bump `version`, deletes set `deleted_at`. A request snapshots `(item_id, version)` pairs; a later change makes the reply stale → `CONTEXT_CHANGED` with the changed item shown to the user.

### 10.7 Restart behaviour

On startup, `running` AI requests are moved to `failed(SERVER_RESTART)` (retry available) — never silently left "running".

---

## 11. API reference (your own endpoints — no external APIs are required)

All under `/api/v1`, JSON, cookie session. State-changing routes that must not double-apply (`approve`, `merge`, `restore`, `resolve`, AI `accept`) accept an `Idempotency-Key` header. Every route calls `authorize()`.

| Area | Method + path | Who | Notes |
|---|---|---|---|
| **Auth** | `POST /auth/login` · `POST /auth/logout` · `GET /me` | any | Rate-limit login; argon2 verify; new session token each login |
| **Cases** | `GET /cases` | member | Only cases where *both* firm and case membership are active |
| | `GET /cases/{id}` · `GET /cases/{id}/activity` | member | Dashboard: docs, team, branches, reviews, recent activity |
| **Members** | `GET /cases/{id}/members` | member | |
| | `PATCH /cases/{id}/members/{uid}` · `DELETE …` | partner | Revocation transaction + WS disconnect |
| **Invites** | `POST /cases/{id}/invitations` · `DELETE /invitations/{iid}` | partner | |
| | `POST /invitations/{token}/accept` | invitee | Single-use, expiring; body `{name, password}` if the invitee has no account |
| | `GET /invitations/{token}` | invitee | Details for the accept page (no secrets) |
| **Firm** | `POST /auth/register-firm` | anyone | New firm plus its first partner (optional self-registration) |
| | `GET /firm` · `GET/POST /firm/clients` | firm partner | Directory, pending invitations, clients |
| | `POST /firm/invitations` · `PATCH/DELETE /firm/members/{uid}` | firm partner | Invite staff; change firm role; deactivate (revokes case access) |
| **Create case** | `POST /cases` | firm partner | Creator becomes the case's partner |
| | `PUT /cases/{id}/members/{uid}` · `GET /cases/{id}/assignable-people` | case partner | Assign a firm member with a role ≤ their firm role |
| **Files** | `GET /cases/{id}/tree` | member | Folders + files |
| | `POST /cases/{id}/folders` · `PATCH /folders/{fid}` | editor+ | Create / rename / move |
| | `POST /cases/{id}/files` (multipart) · `PATCH /files/{fid}` | editor+ | Validate, encrypt, extract text, index |
| | `GET /files/{fid}/preview` · `GET /files/{fid}/download` | member / editor+ | `no-store`; audited |
| | `POST /cases/{id}/sources/{logical_id}/revisions` | editor+ | Replace a source with a new revision (v2 import) |
| | `GET /cases/{id}/search?q=` | member | Case-scoped, membership-joined |
| **Documents** | `POST /files/{fid}/import-as-document` | editor+ | Source → blocks → revision 1 on `main` |
| | `GET /documents/{id}?branch=` · `GET /documents/{id}/revisions` · `GET /revisions/{rid}` | member | |
| | `GET /revisions/{a}/diff/{b}` | member | Block + word diff |
| | `POST /documents/{id}/branches` | editor+ | From a saved revision |
| | `POST /documents/{id}/branches/{bid}/save-version` | editor+ | Named revision |
| | `POST /revisions/{rid}/restore` | editor+ | New revision after head |
| | `GET /documents/{id}/export?revision_id=` | editor+ | DOCX; *Approved* label only for merge revisions |
| **Edits** | `POST /documents/{id}/branches/{bid}/ops` · **WS** `/ws/documents/{id}/branches/{bid}` | editor+ | Same `apply_edit()` |
| | `GET …/conflicts` · `POST /conflicts/{cid}/resolve` | editor+ | Reason required |
| **Comments** | `GET/POST /documents/{id}/branches/{bid}/comments` | member (post: all roles) | |
| | `POST /comments/{cid}/resolve` · `/reopen` · `/replies` | all roles | |
| **Evidence** | `GET /cases/{id}/findings` · `POST /cases/{id}/findings/extract` | member / editor+ | Review table |
| | `POST /findings/{fid}/correct` · `POST /findings/{fid}/confirm` | editor+ / partner | Correction ≠ approval |
| | `GET /sources/{fid}/blocks` | member | Source viewer data (highlight target) |
| | `GET /cases/{id}/references/check?source={fid}` | member | Which comments/citations survive a replacement |
| **Review** | `POST /reviews` | editor+ | source branch → target branch |
| | `GET /reviews/{rid}` | member | State, previews, approvals, history |
| | `POST /reviews/{rid}/preview` | editor+ | Compute merge base + 3-way result (new immutable preview) |
| | `POST /reviews/{rid}/resolutions` | editor+ | Save conflict choices (+reason) → new preview |
| | `POST /reviews/{rid}/comment` · `/request-changes` | member / partner+reviewer | |
| | `POST /reviews/{rid}/approve` | **partner** | Body: `preview_id`; records bound versions + hash |
| | `POST /reviews/{rid}/merge` | **partner** | Atomic merge |
| **AI** | `POST /ai/rewrite` | editor+ | Creates request (queued) |
| | `GET /ai/requests/{id}` · `POST …/cancel\|retry\|accept\|reject\|undo\|feedback` | editor+ | |
| | `GET/POST /cases/{id}/context` · `PATCH/DELETE /context/{cid}` | editor+ | Case-scoped |
| **Dev** (only if `DEV_TOOLS=1`) | `POST /dev/reset` · `POST /dev/ai/release` · `POST /dev/fault` · `GET /dev/invariants` | local | Seed/reset, release a held AI reply, arm a crash hook, run `check_invariants()` |

Optional external API: an OpenAI-compatible (or Anthropic) endpoint behind `ai_providers/external.py` — disabled by default, never needed for the demo.

---

## 12. Frontend structure (Next.js, App Router)

| Route | Contents |
|---|---|
| `/login` | Email + password |
| `/register` | Register a firm (new firm plus its first partner) |
| `/cases` | Cases the user may see (nothing else is even listed); firm partners can create a case |
| `/firm` | People and clients (firm partners only) |
| `/cases/[id]` | Tabs: **Documents** (folder tree, upload, move/rename, search) · **Team** (roles, remove, invite) · **Branches** · **Reviews** · **Activity** |
| `/cases/[id]/docs/[docId]?branch=` | Editor (TipTap) · **source pane** (left) · comments sidebar · presence avatars · **Saved / Saving / Offline / Conflict / Access removed** badge · branch switcher · revision history/diff · AI panel |
| `/cases/[id]/findings` | Review table (effective date, liability cap, notice) with provenance badges and "open source sentence" links |
| `/cases/[id]/sources/[fileId]?block=` | Source viewer: PDF or parsed DOCX with highlighted citation, "Older version" / "Source unavailable" labels |
| `/cases/[id]/reviews/[rid]` | Merge preview, conflict resolver (both texts side by side), approval history, Approve / Merge |
| `/accept-invite/[token]` | Invitation acceptance |
| `/dev` *(DEV_TOOLS only)* | Reset, AI scenario + hold/release, fault injection, invariants |

Client state: TanStack Query for REST data; a small store + `useDocumentSocket()` hook for the WebSocket, outbox and sync badge. Keep the UI plain and clear — the assignment explicitly ranks correctness above polish.

---

## 13. Testing strategy

### 13.1 Rules

* Tests are **API-level and send requests as different users** (explicitly allowed). Fixture `as_user("nisha")` logs in and returns a client.
* Every test starts from `reset_and_seed()` (same command as `make seed`).
* **Pure functions first, with unit tests:** `authorize`, `merge_base`, `three_way`, `merge_block_text`, `extract`, `reanchor`, `deliver_reply` decision logic.
* **Canary strings** (`ARAVALI-PRIVATE-7421`, `MALABAR-PRIVATE-3902`) must never appear in any denied response, error, header, search result, or captured log line.

### 13.2 Test matrix (maps 1:1 to the assignment's "check this behaviour")

| Spec check | Test name (suggested) |
|---|---|
| Maya reads Aravali; Leena reads Malabar | `test_allowed_reads` |
| Denials by **ID, preview link, search**: Nisha→Aravali; Maya/Arjun/Nisha/Kabir→Malabar; Leena→every Sahyadri doc | `test_denied_reads_matrix` (parametrised 3 vectors × users) |
| Invitation single-use + expiry | `test_invite_single_use`, `test_invite_expiry` |
| Register a firm, create a case, add a new editor who sees only that case | `test_register_firm_and_create_case`, `test_assigned_editor_sees_only_assigned` |
| Role ceiling and last-partner rule | `test_case_role_ceiling`, `test_case_always_has_a_partner` |
| Deactivating a firm member revokes all their case access | `test_firm_deactivation_revokes_case_access` |
| Denial checks hold for **created** data, not just the seed | `test_created_data_isolated` (same matrix as `test_denied_reads_matrix`, on freshly created firms and cases) |
| Role matrix enforced (editor can't approve/merge, reviewer can't edit) | `test_role_permissions` |
| Upload validation + encryption (blob ≠ plaintext; tamper fails) | `test_upload_validation`, `test_blob_encrypted_and_aad_bound` |
| Revocation: REST, WS, old session, reconnect | `test_revocation_blocks_everything` |
| Review table: conflicts shown, notice = unknown, sources linked | `test_review_table_v1_terms` |
| Corrections labelled, not approval; v2 + correction both 4,000,000 shown separately | `test_correction_provenance` |
| Move cited clause / delete commented paragraph / import v2 → validity report | `test_reference_validity_after_move_delete_v2` |
| DOCX round-trip incl. Hindi | `test_docx_roundtrip_hindi_note` |
| Same-sentence offline edits, both arrival orders | `test_offline_conflict_both_orders` |
| Third user edits another clause, no conflict | `test_third_user_different_block` |
| Lost ack → retry → restart → once | `test_retry_and_restart_applies_once` (subprocess + `kill -9`) |
| Removed while offline → edit not saved | `test_revoked_offline_edit_not_saved` |
| Immutable revisions; restore creates new | `test_revisions_immutable_restore` |
| Same clause, move, delete-with-comment → merge flow | `test_merge_conflict_move_delete` |
| Merge base re-found on second merge; no double application | `test_remerge_uses_new_base` |
| Approval invalid after branch change; after result-text change only | `test_old_approval_rejected_branch_change`, `…_result_change` |
| Duplicate approve / merge | `test_double_approve_merge_idempotent` |
| Crash mid-merge → all or nothing | `test_merge_crash_atomic` (fault hook + restart + `check_invariants`) |
| AI: NORMAL, DELAYED, DUPLICATE, CANCELLED, RETRY_OLD_REPLY, ACCESS_REMOVED, CONTEXT_REMOVED, FAILED | `test_ai_<scenario>` ×8 |
| AI accept creates exactly one normal revision & obeys review rules | `test_ai_accept_is_normal_revision` |
| Logs contain no document text/secrets | `test_logs_redacted` |

### 13.3 Commands to document

`make setup` · `make seed` (reset to starting state) · `make dev` (backend + frontend) · `make test` · `python scripts/measure_latency.py` · `python scripts/connected_check.py`

### 13.4 Connected Check script (`scripts/connected_check.py`) — the 5-step sequence

| Step | Script does |
|---|---|
| 1. Repository & editing | Arjun + Nisha edit the same draft (WS); assert presence + sync state; assert Leena gets 404 on every Sahyadri file |
| 2. Separate drafts | Create branches from a saved revision; each edits the liability clause differently; Kabir comments on clause 2 |
| 3. Review & merge | Request review → preview → resolve conflict → Maya approves → Arjun edits his branch → merge **rejected** → new preview → resolve → fresh approval → merge |
| 4. Late work & access | Start AI request (held) → edit the selected sentence → release reply → stale-rejected. Nisha offline with unsent edit → Maya removes her → reconnect → rejected |
| 5. Recovery | Kill backend after confirmed save and mid-merge → restart → history, comments, approvals intact; `check_invariants()` passes |

---

## 14. Build plan — phases

Today is **Fri 18 Dec** (assignment start) and the deadline is **Wed 23 Dec, 11:00 AM IST** — about five working days. The phases below are ordered by **dependency**, not by task number: Tasks 3, 4 and 5 all sit on the block/revision model, so it is built early.

Each phase is written as a self-contained brief (goal → build → done-when) that you can hand to your coding assistant. **Have it write the tests first, run them, then commit** before starting the next phase.

### Phase 0 — Foundation · Fri 18 Dec (≈ 3–4 h)

**Build:** repo skeleton + Makefile · FastAPI app + Next.js app with `/api` rewrite · SQLite schema (all tables, triggers, PRAGMAs) · `db.write_tx()` · `cli.py seed/reset` that loads `seed_data.json`, verifies SHA-256 against `source_manifest.json`, and imports files 01–06, 08, 09 (holds 07 back) · login/logout/sessions · `authorize()` + permission dict · pytest fixtures `as_user(...)` · structured logging with redaction · `.env.example`.
**Done when:** `make seed && make test` passes; you can log in as all five users; the seed output prints the demo credentials.

### Phase 1 — Task 1: Workspace & permissions · Fri 18 → Sat 19 morning

**Build:** firm registration, clients, case creation, firm invitations and case assignment (§6.9) · case list + dashboard · members (role change/remove) · invitations · folders (nested/move/rename) · upload (validate + encrypt) · preview/download · FTS5 search · revocation transaction · audit log · canary tests.
**Done when:** `test_allowed_reads`, `test_denied_reads_matrix`, invite tests, role tests, upload/encryption tests, firm-management tests (§6.9) and a basic revocation test are green; a partner creates a new case and assigns a new editor who sees only that case.

### Phase 2 — Block model, revisions, editor, DOCX · Sat 19

**Build:** DOCX → blocks importer · `revisions` + `revision_parents` + `branches` with `main` · `apply_edit()` over **REST** (idempotent, version-checked, conflict-capable) · TipTap editor with block IDs + autosave · DOCX export · PDF preview · import-warnings panel.
**Done when:** `test_docx_roundtrip_hindi_note` and `test_revisions_immutable_restore` pass; you can edit, autosave and see revisions in the UI.
*(Build the full revision/branch schema now — it is the spine for Phases 4–6.)*

### Phase 3 — Task 2: Evidence & comments · Sat 19 evening → Sun 20 morning

**Build:** source pane + `source_blocks` · comments (anchor, resolve, reopen) · re-anchoring logic · extraction + `findings` · review table UI with provenance and corrections · source replacement (v2) + `references/check` report.
**Done when:** the Task-2 worked example reproduces from real extraction code; `test_review_table_v1_terms`, `test_correction_provenance`, `test_reference_validity_after_move_delete_v2` pass.

### Phase 4 — Task 3: Real-time & recovery · Sun 20

**Build:** WebSocket hub + rooms + presence · client outbox + sync state machine · same-op idempotency · conflict records + conflict card UI · push revocation + handshake checks · latency script.
**Done when:** the three Task-3 scenarios pass as tests; with two browser profiles you can see edits appear live and watch an offline conflict; latency number recorded.

### Phase 5 — Task 4: Branches, review, merge · Mon 21 (the hardest day — protect it)

**Order inside the day:** (1) **pure functions + unit tests first**: `merge_base`, `three_way`, `merge_block_text` → (2) compare/restore/branch UI → (3) review requests + state machine → (4) previews + resolutions → (5) approvals bound to hash → (6) `execute_merge` transaction + idempotency → (7) fault-injection crash test → (8) review/merge UI.
**Done when:** all Task-4 tests in §13.2 pass, including `test_merge_crash_atomic` and both stale-approval tests.

### Phase 6 — Task 5: AI · Tue 22 morning

**Build:** `ai_requests/attempts/replies` · demo provider with scenario + hold/release · worker + progress over WS · `deliver_reply()` checks · accept/reject/undo through `apply_edit()` · case-context CRUD with source refs · AI panel UI.
**Done when:** all eight `test_ai_*` scenarios and `test_ai_accept_is_normal_revision` pass.

### Phase 7 — Integration & submission · Tue 22 afternoon → Wed 23 before 9:00 AM

1. `scripts/connected_check.py` passing end-to-end.
2. **Fresh-copy test:** unzip into a new folder/machine, follow only the README, run seed + tests + app.
3. Finish README (checklist in §15).
4. Record the 3–4 min video (script below).
5. Write the **ten answers by hand** and scan them into one PDF.
6. Build the ZIP (no `node_modules`, venvs, builds, `.env`, master key, `.git` junk).
7. Upload ZIP + PDF + video; open all three links in an incognito window to confirm no access request.
8. Submit the form **by 9:00 AM IST**, leaving two hours of buffer.

**Video outline (≈3:30):** 0:00 private cases + Leena/Nisha denial · 0:35 editor, source pane, comment, review table · 1:15 two users + offline conflict + Saved states · 2:00 branches → conflict → approval → branch change rejects approval → merge · 2:45 AI proposal accepted/rejected and the stale-reply rejection · 3:15 one problem handled (Nisha's removal) + what's unfinished.

### Cut list if you fall behind (decide at the end of Day 4, not Day 5)

Drop in this order: word-level auto-merge → passage-level comment anchors → PDF highlight → diff word-highlighting → drag-drop moves → everything in "COULD". **Never** drop tests for permissions, idempotency, approval binding or merge atomicity — those are what the reviewers probe.

---

## 15. README checklist, assumptions, limitations

### 15.1 README must contain

* Supported OS and versions (e.g., Python 3.11+, Node 20+, Windows/macOS/Linux), install commands.
* Database setup (SQLite file location, PRAGMAs above, schema creation, FTS5 note) and the **all-or-nothing merge** explanation.
* Seed/reset command, starting data, **test accounts (emails + demo passwords)**.
* `.env.example`; how the master key is generated.
* Start commands + URLs (`http://localhost:3000`, API on `:8000`).
* How to run tests; how to run the connected check; the **latency measurement and method**.
* Demo mode (no keys); how to pick AI scenarios and hold/release replies.
* **Tip:** use *separate browser profiles* (cookies are shared per host across tabs/ports) to log in as Arjun and Nisha at the same time.
* Assumptions · unfinished work · limitations · reused libraries · AI assistance used.

### 15.2 Assumptions to write down

1. Roles/permissions exactly as in §6.1 (reviewer cannot download; merge is partner-only; approver must still hold partner access at merge time).
2. Kabir is a `guest` member of Mehta & Rao with access to the Sahyadri case only (case-level, not per-document).
3. A "clause" = a block (paragraph/heading/list item); heading numbers are part of the text.
4. Extraction is rule-based on the supplied documents' wording; the "demo AI" can supply prepared values through the same interface.
5. Autosaves create revisions (debounced); named versions are flagged.
6. Concurrent edits to one block: auto-merge only when non-overlapping text hunks and no formatting disagreement; otherwise a conflict.
7. Hindi month names/dates in Hindi text are not parsed by the extractor.

### 15.3 Honest limitations to state

* Removing access can't erase downloaded files or text already in a browser tab.
* FTS index holds extracted text unencrypted in the DB (originals are encrypted).
* Single-process server; in-memory hub (restart drops sockets; clients reconnect).
* Order-independent convergence isn't guaranteed (not a CRDT); conflicts are explicit instead.
* DOCX: tables, images, headers/footers, comments, tracked changes, footnotes, custom fonts, margins, page breaks are not preserved (reported at import).
* Cut-and-paste creates new block IDs → attached comments become "location unresolved".
* No production hardening (rate limits are minimal, no email delivery for invites — the link is shown to the partner).

---

## 16. Where each of the ten handwritten answers lives in the design

Write these **yourself, by hand, 2–4 lines**, using the real names from *your* final code (the names below are the planned ones — update them to match).

| # | Question (short) | Core of the answer | Name to cite |
|---|---|---|---|
| 1 | Backend stops mid-merge | One `BEGIN IMMEDIATE` transaction saves merge revision + 2 parent links + head move + review state + consumed approval + merge record + audit; crash → rollback | `execute_merge()`, `test_merge_crash_atomic` |
| 2 | Nisha's old login saving after removal | Session has no permissions; `authorize()` runs **inside** the write transaction reading `case_memberships.status` | `apply_edit()`, `authorize()` |
| 3 | Comment on a moved, then deleted paragraph | Anchored to stable `block_id` + quote; move keeps it; delete → `location_status='unresolved'` with stored quote; never re-attached by position | `comments.reanchor()` |
| 4 | v2 and a lawyer's correction both 4,000,000 | Separate `findings` rows with `origin`, source revision, author, `confirmed_by`; never merged by value | `findings` table, `status_for()` |
| 5 | Same sentence edited offline | First arrival applies; second is stale → overlapping token diff → `conflicts` row keeping both; a person resolves with a reason | `merge_block_text()`, `resolve_conflict()` |
| 6 | Saved reply lost; retry; restart | `UNIQUE(branch_id, op_id)` returns the stored result; WAL + `synchronous=FULL` keep it; counts = 1 | `edit_ops`, `test_retry_and_restart_applies_once` |
| 7 | Same branches merged again | LCA over `revision_parents`; the earlier merge revision (two parents) moves the base forward | `merge_base()`, `test_remerge_uses_new_base` |
| 8 | Combined wording changed, branches unchanged | Approval stores `result_hash`; resolution change → new preview + superseded approval; merge recomputes and compares | `approvals.result_hash`, `on_changed()` |
| 9 | Old AI reply after cancel + retry | Reply carries `attempt_uuid`; accepted only if it equals `current_attempt_uuid` and status is running | `deliver_reply()`, `test_ai_retry_old_reply` |
| 10 | One extra feature | e.g. **document-level guest grants** (outside reviewer sees one document). Risk: grant outliving case access / leaking via search. Test: revoke case access → grant is inert; search/ID/preview all 404 | your choice |

---

## 17. Suggested repository layout

```
workspace/
├─ README.md   .env.example   Makefile
├─ sample_data/                      # copy of the supplied pack (seed_data.json, ai_cases.json, manifest, sources/)
├─ backend/
│  ├─ requirements.txt  (or pyproject.toml)
│  ├─ schema.sql                      # tables, indexes, triggers, FTS5
│  └─ app/
│     ├─ main.py  config.py  db.py  cli.py          # cli: init-db | seed | reset
│     ├─ security/   auth.py  authorize.py  crypto.py  invites.py
│     ├─ services/   cases.py files.py search.py docx_io.py extraction.py comments.py
│     │              edits.py revisions.py merge.py reviews.py ai.py audit.py
│     ├─ api/        auth.py cases.py files.py documents.py edits.py comments.py
│     │              findings.py reviews.py ai.py dev.py
│     ├─ realtime/   hub.py  ws.py
│     └─ ai_providers/  base.py  demo.py  external.py
│  └─ tests/         conftest.py  test_task1_*.py … test_task5_*.py
├─ frontend/                          # Next.js (App Router, TypeScript)
│  ├─ next.config.ts                  # rewrites /api → http://localhost:8000
│  └─ src/app/…   src/components/…   src/lib/(api.ts, socket.ts, outbox.ts)
└─ scripts/   connected_check.py  measure_latency.py  kill_restart_check.sh
```

Libraries to install — **backend:** `fastapi uvicorn[standard] sqlalchemy argon2-cffi cryptography python-docx pdfplumber python-multipart pydantic structlog pytest httpx` · **frontend:** `next react typescript tailwindcss @tanstack/react-query @tiptap/react @tiptap/starter-kit @tiptap/extension-unique-id react-pdf`.
