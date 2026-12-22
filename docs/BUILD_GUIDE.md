# Clauseboard — AI IDE Build Guide

> The single instruction file for the AI IDE that builds this product: **frontend, backend and database**, in three separate folders, with a premium frontend and a codebase that stays small and organised.
> "Clauseboard" is a placeholder product name. Rename it in one place (`frontend/src/components/brand/logo.tsx` and the README) if you want.

---

## 1. Purpose and how to use this file

You are building the **Workspace Developer Assignment** described by the organisation's README: a local, working prototype of a legal-team document workspace (private cases, editor with evidence links, real-time editing, branch/review/merge, AI suggestions).

Three documents govern the work. **Read all three completely before writing any code:**

| Order | File | What it is | Authority |
|---|---|---|---|
| 1 | `docs/ORG_README.md` (and `database/seed/sample_data/` + the assignment PDF if present) | The organisation's own instructions and sample data | **Highest.** If anything below contradicts it, the organisation wins |
| 2 | `docs/BUILD_GUIDE.md` (this file) | How to organise the repo, how to build and style each layer, the build order | Wins over `architecture.md` for repo structure, frontend, and process |
| 3 | `docs/architecture.md` | System design: data model, permissions, merge/AI algorithms, test matrix | Wins for backend logic and database design |

**Precedence rule:** organisation README > this guide > `architecture.md`. When two documents disagree, follow the higher one and write the disagreement in `docs/PROGRESS.md` under "Decisions".

If `frontend/` already contains work (for example a UI generated elsewhere), **audit it first**: keep what already meets §9 and §10, restyle or rewrite what does not, and never keep two versions of the same screen.

---

## 2. Read-first protocol (do this before any code)

1. Read `docs/ORG_README.md` top to bottom. List every sentence containing *must*, *should*, *never*, *do not*, a number, a deadline, or a file name.
2. Read `docs/architecture.md` in full: §1.4 (traps in the supplied files), §5 (data model), §6–§10 (the five tasks), §13 (test matrix), §16 (the ten questions).
3. Read this file in full.
4. Open and read every file in `database/seed/sample_data/`: `seed_data.json`, `ai_cases.json`, `source_manifest.json`, and all nine files under `sources/`. The traps in `architecture.md` §1.4 come from these files.
5. Create `docs/PROGRESS.md` (the template is in §4.6) and fill the **Requirement trace**: one row per must/should sentence from step 1, with the planned phase. Fill **Decisions** with every conflict you found between the three documents.
6. Report a ten-line summary of what you understood, then start Phase 0. Ask the person a question only if a conflict cannot be settled by the precedence rule.

---

## 3. Ground rules (apply to every line of code)

These come from the assignment; `architecture.md` §1.3 has the long version.

1. **Server-side enforcement only.** The UI may hide a button; the backend is what actually refuses. One function, `authorize()`, makes every permission decision.
2. **The sample data are examples, not a closed set.** Names, emails and IDs from the seed appear only in `database/seed/`. Logic must work for any user, case and text. The sample firms, partners, editors, reviewers and cases must exist after `reset`, **and** the product must let people create more of each: any number of firms, partners, editors, reviewers, clients and cases, with any assignment between them (§5.4). The seed creates its data through the same service functions the UI uses, with no special code path.
3. **Never silently discard anyone's work.** Offline edits, conflicting edits and late AI replies are stored and shown, never dropped.
4. **"Saved" appears only after the backend has committed.** Resending the same change applies it once.
5. **Old approvals, merge previews and AI replies never overwrite newer work.**
6. **Document text and secrets never appear in logs.** Log IDs and hashes.
7. **It must run on another computer from the README alone**, with a seed/reset command, demo-mode AI, and no paid keys.
8. **Be honest.** Anything unfinished or limited goes in the README, not hidden.
9. **Tests come first** for security-critical and pure-logic code (§13). Do not edit a test to make it pass; fix the code.

---

## 4. Repository structure and the anti-sprawl policy

### 4.1 The three product folders

```text
clauseboard/
├─ frontend/    Next.js app. UI only. Talks to the backend over HTTP and WebSocket. Never imports backend code.
├─ backend/     FastAPI app. All business logic and security. Never imports frontend code.
└─ database/    SQL and data only: schema migrations, seed data, and (gitignored) runtime data.
```

Hard separations:

* `database/` contains **no application code**. Schema and seed *files* live there; the Python that applies and loads them lives in `backend/app/db/` and `backend/app/cli.py`.
* The backend is the only process that opens the SQLite file. The frontend never touches the database.
* The frontend's types come from the backend's OpenAPI schema (generated, §10.1). Do not hand-write a second copy of any API shape.
* Permissions are defined **once**, in `backend/app/security/permissions.py`. The API returns `allowed_actions` to the UI, and the UI reads that list. Do not copy the permission matrix into the frontend.

### 4.2 Approved file manifest

**These are the only files you may create.** The tree is deliberately complete. If something is not listed, you do not need it.

```text
clauseboard/
├─ README.md                        Submission README (the assignment deliverable). Not the organisation's README.
├─ Makefile                         setup, seed, reset, dev, test, lint, gen-api, package
├─ .gitignore
├─ .env.example                     Every environment variable for backend and frontend, commented
├─ docs/
│  ├─ ORG_README.md                 Organisation's README. Read-only. Never edit.
│  ├─ architecture.md               System design. Read-only unless asked.
│  ├─ BUILD_GUIDE.md                This file. Read-only.
│  └─ PROGRESS.md                   The only AI-maintained document (§4.6)
│
├─ database/
│  ├─ migrations/
│  │  ├─ 0001_identity.sql          firms, clients, cases, users, firm_memberships, case_memberships, invitations (firm and case), sessions
│  │  ├─ 0002_files.sql             folders, source_files, source_blocks
│  │  ├─ 0003_documents.sql         documents, branches, revisions, revision_parents (+ immutability triggers)
│  │  ├─ 0004_collaboration.sql     edit_ops, conflicts, comments
│  │  ├─ 0005_evidence.sql          findings (+ source references)
│  │  ├─ 0006_review.sql            review_requests, review_events, merge_previews, approvals, merge_records, idempotency_keys
│  │  ├─ 0007_ai.sql                case_context_items, ai_requests, ai_attempts, ai_replies, ai_feedback
│  │  └─ 0008_audit_search.sql      audit_log (+ append-only triggers), FTS5 search index
│  ├─ seed/
│  │  ├─ sample_data/               Verbatim copy of the supplied pack (json files + sources/). Never modified.
│  │  └─ demo_accounts.json         Demo emails and fake local passwords, nothing else
│  └─ data/                         Runtime only, gitignored: workspace.db, blobs/, keys/
│
├─ backend/
│  ├─ pyproject.toml                Dependencies + ruff + pytest configuration (one file)
│  ├─ app/
│  │  ├─ main.py                    App factory, routers, Origin checks, lifespan
│  │  ├─ cli.py                     init-db | seed | reset
│  │  ├─ core/
│  │  │  ├─ config.py               Settings from environment
│  │  │  ├─ logging.py              JSON logging + redaction filter
│  │  │  └─ errors.py               Domain exceptions → uniform HTTP errors
│  │  ├─ db/
│  │  │  ├─ connection.py           Engine, PRAGMAs, write_tx() (the only way to write)
│  │  │  └─ migrate.py              Applies database/migrations in order
│  │  ├─ security/
│  │  │  ├─ passwords.py            argon2 hashing
│  │  │  ├─ sessions.py             Opaque session tokens (hashed), cookie handling
│  │  │  ├─ permissions.py          THE permission matrix (single source of truth)
│  │  │  ├─ authorize.py            authorize() choke point
│  │  │  └─ crypto.py               AES-GCM envelope encryption
│  │  ├─ api/
│  │  │  ├─ deps.py                 current_user, require_case_access
│  │  │  ├─ routers/                auth.py, dashboard.py, firm.py, cases.py, access.py, files.py, documents.py,
│  │  │  │                          comments.py, findings.py, reviews.py, ai.py, dev.py
│  │  │  └─ schemas/                common.py, auth.py, firm.py, cases.py, files.py, documents.py, evidence.py, reviews.py, ai.py
│  │  ├─ services/                  firm.py, cases.py, access.py, files.py, search.py, docx_io.py, pdf_text.py, extraction.py,
│  │  │                             documents.py, revisions.py, edits.py, text_merge.py, comments.py, findings.py,
│  │  │                             references.py, merge.py, reviews.py, ai.py, audit.py, dashboard.py
│  │  ├─ realtime/
│  │  │  ├─ hub.py                  Rooms, presence, per-user connection registry
│  │  │  └─ ws.py                   WebSocket endpoint and message handling
│  │  └─ ai_providers/              base.py, demo.py, external.py
│  ├─ scripts/
│  │  ├─ connected_check.py         The five-step Connected Check
│  │  └─ measure_latency.py         The README latency measurement
│  └─ tests/                        conftest.py, test_access.py, test_firm_management.py, test_files.py, test_documents.py,
│                                   test_evidence.py, test_realtime.py, test_review_merge.py, test_ai.py, test_logging.py
│
└─ frontend/
   ├─ package.json                  Dependencies, scripts, knip config (one file)
   ├─ next.config.ts                /api rewrite to the backend
   ├─ tsconfig.json
   ├─ postcss.config.mjs
   ├─ eslint.config.mjs
   ├─ public/
   │  └─ icon.svg                   Favicon. No other static images anywhere.
   └─ src/
      ├─ middleware.ts              Signed-out redirect only (presence of session cookie)
      ├─ app/
      │  ├─ layout.tsx              Root: fonts, providers
      │  ├─ globals.css             Design tokens + base styles (the one CSS file)
      │  ├─ not-found.tsx           The single generic "Not found" screen
      │  ├─ (marketing)/            layout.tsx, page.tsx                           ← public landing page, own layout
      │  ├─ (auth)/                 layout.tsx, login/page.tsx, register/page.tsx, accept-invite/[token]/page.tsx
      │  └─ (app)/                  layout.tsx
      │     ├─ dashboard/           page.tsx (redirect by role), partner/page.tsx, editor/page.tsx, reviewer/page.tsx
      │     ├─ firm/                page.tsx (people and clients; firm partners only)
      │     ├─ cases/               page.tsx
      │     │  └─ [caseId]/         layout.tsx, page.tsx (documents), team/page.tsx, branches/page.tsx,
      │     │                       reviews/page.tsx, reviews/[reviewId]/page.tsx, activity/page.tsx,
      │     │                       docs/[docId]/page.tsx, findings/page.tsx, sources/[fileId]/page.tsx, context/page.tsx
      │     └─ dev/                 page.tsx
      ├─ components/
      │  ├─ ui/                     button, input, textarea, select, checkbox, switch, field, dialog, drawer, tabs,
      │  │                          tooltip, popover, dropdown-menu, toaster, table, chip, avatar, skeleton,
      │  │                          banner, empty-state                          (one file each, .tsx)
      │  ├─ brand/                  logo.tsx, stamp.tsx, illustrations.tsx
      │  ├─ marketing/              site-nav, site-footer, hero, hero-redline, merge-exhibit, access-exhibit,
      │  │                          evidence-exhibit, approval-sequence, editing-exhibit, ai-exhibit,
      │  │                          security-notes, roles-table, demo-accounts, faq
      │  ├─ shell/                  app-shell, side-nav, top-bar, user-menu, access-removed-banner
      │  ├─ dashboard/              docket-summary, approval-queue, merge-ready-list, team-access-panel, findings-watch,
      │  │                          activity-feed, worklist, branch-list, conflict-list, ai-requests-list,
      │  │                          review-board, reading-list, comment-inbox, evidence-snapshot
      │  ├─ cases/                  file-browser, upload-dialog, move-dialog, search-box, team-table, invite-dialog,
      │  │                          create-case-dialog, assign-member-dialog,
      │  │                          branch-table, revision-graph, review-list, activity-list
      │  ├─ firm/                   people-table, invite-staff-dialog
      │  ├─ editor/                 document-editor, editor-toolbar, margin-notes, comment-composer, source-pane,
      │  │                          sync-status, presence-stack, history-drawer, diff-view, conflict-card, export-menu
      │  ├─ ai/                     ai-panel, ai-request-card, proposal-diff, context-manager
      │  ├─ evidence/               findings-table, correction-dialog, reference-report, source-viewer
      │  └─ review/                 review-header, three-way-table, conflict-resolver, merge-preview,
      │                             approval-card, approval-history
      └─ lib/
         ├─ api/                    client.ts, schema.d.ts (GENERATED), hooks/ (auth, cases, files, documents, evidence, reviews, ai .ts)
         ├─ realtime/               socket.ts, outbox.ts, use-document-socket.ts
         ├─ auth/                   session-provider.tsx, use-can.ts
         └─ utils/                  cn.ts, format.ts
```

File names above are final. Each marketing or dashboard component is one file with the name shown plus `.tsx`.

### 4.3 The anti-sprawl rules

1. **File-creation gate.** Before creating any file, answer all five questions in your head: (a) is it in the manifest? (b) is there an existing file with this responsibility? (c) will it be imported by something that already exists? (d) is it under the size limit once written? (e) does it belong in this folder? If (a) is "no", add it to the manifest in `docs/PROGRESS.md` under "Manifest changes" with a one-line reason, **before** creating it.
2. **One home per concern.** Schema: `database/migrations/` only. Permission matrix: `permissions.py` only. Design tokens: `globals.css` only. API types: `schema.d.ts` (generated) only. Seed content: `database/seed/` only.
3. **Size limits.** Source files ≤ 300 lines (tests ≤ 400). Functions ≤ 50 lines. React components ≤ 200 lines. When a file grows past the limit, split it **by responsibility** and update the manifest. Never split by arbitrary line count.
4. **Banned files and names.** No `utils.ts`/`helpers.py`/`common.ts` catch-all files (the only allowed util files are `cn.ts` and `format.ts`). No `*_new`, `*_old`, `*_v2`, `*_copy`, `*_final`, `*_backup`, `temp`, `test2`, `scratch`. No per-folder READMEs, CHANGELOG, TODO or notes files. No screenshots, images, mock JSON or fixtures committed outside `database/seed/` and `backend/tests/conftest.py`.
5. **No dead code.** No commented-out code. No unused exports, imports, dependencies or CSS. No `console.log` or `print` debugging. No TODO comments (put open items in `docs/PROGRESS.md`).
6. **No duplication.** If two modules need the same logic, one imports the other, or the logic moves to a single shared module that is already in the manifest. Do not copy-paste.
7. **Layering is enforced.** Backend: routers call services, services call `db`; routers contain no SQL and no business rules; services never import from `api/`. Frontend: pages compose components; components call hooks; hooks call `lib/api/client.ts`; nothing else calls `fetch`.
8. **Naming.** Backend: `snake_case` modules named for the domain noun. Frontend: `kebab-case` files, one exported component per file, hooks named `use-*.ts`. Absolute imports only (`@/…` in the frontend, `app.…` in the backend).
9. **Scratch work** happens in a `tmp/` folder at the repo root (gitignored) or outside the repo, and is deleted before the commit.
10. **IDE config folders** (`.kiro/`, `.cursor/`, `.vscode/`) are allowed for tooling but are never part of the ZIP deliverable.

### 4.4 Tidy pass (end of every phase)

1. List every file added this phase; compare with §4.2. Delete or justify every extra.
2. Run the unused-code checks: `ruff check` (backend) and `npx knip` (frontend). Fix every finding.
3. Search for `print(`, `console.log`, `TODO`, `FIXME`, commented-out blocks. Remove them.
4. Confirm no file exceeds the size limits.
5. Commit with a message of the form `feat(backend): …`, `feat(frontend): …`, `feat(database): …`, or `chore: tidy phase N`.

### 4.5 `.gitignore` must include

```text
node_modules/  .next/  .venv/  __pycache__/  .pytest_cache/  .ruff_cache/
database/data/  tmp/  .env  .env.local  *.log  .DS_Store
```

### 4.6 `docs/PROGRESS.md` template

```markdown
# Progress

## Requirement trace
| # | Requirement (quoted from the organisation README) | Phase | Implemented in | Test | Status |

## Decisions
(Conflicts between documents and how they were settled; assumptions that go into the README.)

## Manifest changes
(Any file added beyond the manifest, with a one-line reason.)

## Phase log
(One short entry per finished phase: what works, what is deliberately left, test counts.)

## Unfinished / known limits
(Copied into the README at the end.)
```

Keep entries short. This file is a working checklist, not documentation to admire.

---

## 5. Database (`database/`)

`docs/architecture.md` §5 holds the table-by-table design. This section says how to *organise* it.

### 5.1 Engine and conventions

* **SQLite** with `PRAGMA journal_mode=WAL; synchronous=FULL; foreign_keys=ON; busy_timeout=5000`. The backend sets these on every connection (`backend/app/db/connection.py`); they are also documented in the README.
* **The SQL files are the only schema definition.** The backend uses SQLAlchemy **Core** (connections, transactions, `text()` SQL), not ORM models. This avoids a second copy of the schema in Python.
* **Ids:** `TEXT` primary keys holding a UUID4 hex string. **Timestamps:** `TEXT` in ISO‑8601 UTC (`strftime('%Y-%m-%dT%H:%M:%fZ','now')` as default). **Booleans:** `INTEGER CHECK (x IN (0,1))`. **Enums:** `TEXT` with a `CHECK (x IN (...))`. **JSON:** `TEXT` with `CHECK (json_valid(x))`. Table names plural `snake_case`; column names `snake_case`.
* **Foreign keys:** `ON DELETE RESTRICT` everywhere. History is never cascaded away. Revocation flips a `status`, it does not delete.
* **Immutability by trigger:** `revisions`, `revision_parents`, `merge_previews`, `source_blocks`, `audit_log` reject `UPDATE` and `DELETE`. `source_files` rejects changes to content columns (`sha256`, `blob_path`, `wrapped_dek`, `nonce`, `size`); only `status`, `folder_id` and `filename` may change.
* **Uniqueness that encodes rules:** `UNIQUE(case_id, user_id)` on memberships; `UNIQUE(branch_id, op_id)` on `edit_ops`; `UNIQUE(review_id)` and `UNIQUE(approval_id)` on `merge_records`; `UNIQUE(reply_id)` on `ai_replies`; `UNIQUE(case_id, parent_id, name)` on folders.
* **Indexes:** every foreign key; `(case_id, …)` on anything listed by case; `(branch_id, created_at)` on revisions; `(user_id, status)` on memberships.

### 5.2 Migration files

One file per domain (the table list is in §4.2). Rules:

1. Plain SQL, numbered, applied in order by `backend/app/db/migrate.py`, which records each file in a `schema_migrations(version, applied_at)` table.
2. **No `ALTER` migrations.** `make reset` rebuilds the database from scratch, so during the build you edit the original file. (This is a prototype rule, not a production practice. Say so in the README.)
3. Each file starts with a one-line comment naming the domain and ends with its triggers and indexes. Triggers live next to the table they protect.
4. `0008_audit_search.sql` creates the FTS5 table `search_index(case_id UNINDEXED, source_file_id UNINDEXED, title, body)`.

### 5.3 Seed (`database/seed/`)

* `sample_data/` is a **verbatim copy** of the supplied pack. Never edit it.
* `demo_accounts.json` holds, for each seed user, `email` and a fake local `password`. Nothing else: names, firms and roles come from `seed_data.json`.
* The seeding code is `backend/app/cli.py`. `python -m app.cli reset` must, in order:
  1. delete `database/data/*` and create `blobs/` and `keys/`;
  2. generate the master key if missing;
  3. apply migrations;
  4. create firms, clients, cases, users (argon2-hash the demo passwords), firm and case memberships and folders from `seed_data.json` **by calling the same service functions the UI uses** (`register_firm`, `create_case`, `assign_member`, …) with the seed's explicit codes. The seed has no raw-SQL shortcuts and no special cases;
  5. verify each source file's SHA‑256 against `source_manifest.json`, then **encrypt, store, parse and index** files 01–06, 08 and 09. File 07 (the later agreement) is **held back**;
  6. create documents from `01_acquisition_agreement_v1.docx` and `03_bilingual_client_note.docx` (branch `main`, revision 1 of kind `import`);
  7. run extraction so the review table already has values;
  8. print the demo accounts.
* `--with-demo-work` additionally creates branches `arjun-liability` and `nisha-liability` from the same saved revision (different liability edits, plus one new notice clause on Nisha's) and one reviewer comment on clause 2, so a merge demo needs no manual setup. It is the only flag.
* The later agreement is imported through the real "replace source" endpoint (and `POST /dev/import-replacement`, which reads file 07 from the seed folder), never inserted directly.

### 5.4 Creating firms, people, cases and assignments (the seed is only an example)

The seed (Mehta & Rao Legal, Iyer & Menon Associates, Maya, Arjun, Nisha, Kabir, Leena and the three cases) shows what the product must support. It is **not the full set**: people using the product create their own firms, partners, editors, reviewers, clients and cases, in any number, and assign them however they like.

| Who | Can |
|---|---|
| Anyone | Register a new firm. This creates the firm and its first partner (SHOULD; the one feature that may be cut first) |
| Firm partner | Add a client. Create a case (they automatically become its first partner). Invite a colleague to the firm as partner or editor. Change a firm member's role. Deactivate a firm member. See the firm directory |
| Case partner | Add any firm member to **that** case with a role, change a role, remove someone, invite an outside reviewer to that case |
| Invitee | Accept a firm or case invitation (sets name and password if no account exists) |

Invariants, all enforced on the server and covered by tests:

1. **Visibility is by case membership.** Being a partner in a firm does not reveal its other cases. A new case is visible only to the people assigned to it. This is exactly how the restricted case in the seed works.
2. **Role ceiling.** A case role cannot exceed the person's firm role (partner ≥ editor ≥ reviewer). A firm editor cannot be a case partner; an outside reviewer (firm role `guest`) can only be a reviewer.
3. **A case always keeps at least one active partner.** Removing or demoting the last one is refused.
4. **Assignment stays inside the firm.** Outside reviewers join through an invitation and become guests of that firm.
5. **Deactivating a firm member** revokes all their case memberships in that firm in one transaction and keeps history. Permissions are read live, so it applies to open tabs at once.
6. **Firm-level decisions use `authorize_firm()`; case-level decisions use `authorize()`.** Both read the database live.
7. **The seed has no special status.** It is created through the same service functions, and the access tests run against freshly created firms, users and cases as well as the seeded ones.

Data: `invitations` carries `kind` (`firm` or `case`), `firm_id`, `case_id` (null for firm invitations), `firm_role` and `case_role`. `cases` records `created_by`. New cases get a generated code (firm prefix plus a running number) unless one is supplied.

---

## 6. Backend (`backend/`)

### 6.1 Stack

Python 3.11+, FastAPI, Pydantic v2 + `pydantic-settings`, SQLAlchemy 2 (Core only), `argon2-cffi`, `cryptography`, `python-docx`, `pdfplumber`, `python-multipart`, `structlog`, `pytest`, `httpx`, `ruff`. Dependencies live in `pyproject.toml` only; pin minor versions.

### 6.2 Layering (enforced)

```text
router (api/routers)      parse + validate input, call ONE service function, shape the response. No SQL, no rules.
   │
service (services/)       business rules, SQL, transactions. Calls authorize() inside write transactions.
   │
db (db/connection.py)     engine + write_tx(). Nothing else opens a connection or issues BEGIN/COMMIT.
```

* `schemas/` hold Pydantic request/response models, grouped by domain. Every response model is explicit (no returning raw rows), so the OpenAPI schema is accurate.
* `security/` has no knowledge of HTTP; `api/deps.py` adapts it to FastAPI dependencies.
* Services return plain dataclasses or dicts; routers convert them to schemas.

### 6.3 Configuration (`core/config.py`)

Settings come from environment variables, validated at startup, with safe local defaults: `DATABASE_PATH`, `BLOB_DIR`, `KEY_DIR`, `MASTER_KEY` (optional), `SESSION_TTL_HOURS`, `ALLOWED_ORIGINS` (default `http://localhost:3000`), `DEV_TOOLS` (default `0`), `AI_PROVIDER` (`demo`), `ALLOW_EXTERNAL_AI` (`0`), `MAX_UPLOAD_MB` (`10`). `.env.example` lists them all.

### 6.4 Security implementation notes (see `architecture.md` §6)

* **Sessions:** opaque 32-byte random token; only its SHA‑256 is stored; cookie `cw_session` is `HttpOnly`, `SameSite=Lax`, `Path=/`. The session carries identity, never roles or case lists.
* **authorize(tx, user_id, case_id, action):** one SQL read joining firm membership, case membership and case, then a lookup in `permissions.py`. Non-members raise `NotFound` (same body as a missing object); members lacking the action raise `Forbidden`. Called by the dependency **and** again inside `apply_edit`, `approve`, `execute_merge`, `deliver_reply`, `accept_proposal`, inside the write transaction.
* **authorize_firm(tx, user_id, firm_id, action):** the firm-level twin (`case.create`, `client.create`, `firm.invite`, `firm.manage_members`, `firm.view_directory`), reading the firm membership live. Non-members get `NotFound`; members lacking the action get `Forbidden`.
* **Every object route resolves through its case** (`WHERE id=? AND case_id=?`).
* **CSRF/CSWSH:** state-changing requests require an allowed `Origin`; the WebSocket handshake checks `Origin` against `ALLOWED_ORIGINS`.
* **Files:** validate type by magic bytes, cap size and ZIP expansion, sanitise names, envelope-encrypt with AAD = `file_id ‖ case_id`, decrypt only inside `files.open_for_read()` after `authorize()`. Responses use `Cache-Control: private, no-store`.
* **Errors:** uniform JSON `{"error": {"code": "...", "message": "..."}}`. Never include names, titles or ids of things the caller cannot see.
* **Logging:** JSON via `structlog`; a redaction filter drops any field named `text`, `body`, `content`, `password`, `token`, `key`; tests grep captured logs for the canary strings.

### 6.5 Transactions

`db.write_tx()` is the single way to write: it opens `BEGIN IMMEDIATE`, yields a connection, commits on clean exit, rolls back on exception. Connections use `isolation_level=None` so Python never starts hidden transactions. A dev-only `fault_point(name)` hook (active only when `DEV_TOOLS=1` and armed through `POST /dev/fault`) can `os._exit(1)` inside a transaction for the crash tests.

---

## 7. API and real-time contract

### 7.1 Conventions

* Base path `/api/v1`, JSON only, cookie session. Interactive docs stay enabled (`/docs`) and OpenAPI at `/openapi.json`.
* **`operation_id` is set explicitly** on every route (for example `list_cases`, `apply_edit`, `approve_review`) so the generated TypeScript client has readable names. Use a custom `generate_unique_id_function` that returns the function name.
* Endpoint list: `architecture.md` §11. Additions required by this guide:
  * `GET /me` returns `{id, name, email, firm_name, role, case_ids}` where `role` is the person's **firm** role: `partner | editor | reviewer` (a firm membership of `guest` is shown as `reviewer`); case-specific roles come from `GET /cases`.
  * `GET /cases` and `GET /cases/{id}` include `my_role` and **`allowed_actions: string[]`**, computed from `permissions.py`. The frontend's `useCan()` reads this list.
  * `GET /dashboard` returns the **role-specific** aggregates for the signed-in user (partner: approval queue, ready-to-merge, stale approvals, pending invitations, findings to confirm, access alerts; editor: my branches, my review requests grouped by state, open conflicts, running AI requests, comments on my branches; reviewer: documents to review, my comments with location status, reviews awaiting feedback, evidence snapshot). Computed from memberships only, never from client input.
  * **Creation and assignment (any number of firms, people and cases):** `POST /auth/register-firm`; `GET /firm`, `POST /firm/invitations`, `PATCH|DELETE /firm/members/{user_id}`, `GET|POST /firm/clients`; `POST /cases`; `PUT /cases/{id}/members/{user_id}` (assign a firm member with a role) and `GET /cases/{id}/assignable-people`; `GET /invitations/{token}` and `POST /invitations/{token}/accept` (body `{name, password}` when the invitee has no account). Rules in §5.4.
* Lists return `{items: [...], next_cursor}` where they can grow (activity, revisions, comments); small fixed lists return arrays.
* `Idempotency-Key` header is accepted on `approve`, `merge`, `restore`, conflict `resolve` and AI `accept`.
* Status codes: `401` signed out, `404` not a member **or** does not exist, `403` member but not allowed, `409` stale version/preview/approval, `422` validation.
* Dev routes (`/dev/*`) exist only when `DEV_TOOLS=1` and return `404` otherwise: `reset`, `demo-accounts` (emails and fake passwords for the login screen), `import-replacement` (v2), `ai/release`, `fault`, `invariants`, and `simulate-conflict` (submits a stale op as a named user so the conflict card can be demonstrated with one click).

### 7.2 WebSocket

`ws://localhost:8000/ws/documents/{doc_id}/branches/{branch_id}` — protocol exactly as `architecture.md` §8.3. Handshake: cookie session + `Origin` allow-list + `authorize(doc.read)`. Close code `4403` means access removed. The REST twin `POST /documents/{id}/branches/{bid}/ops` calls the same `apply_edit()`.

Browser cookies are shared across ports of the same host, so the cookie set by the proxied REST login is also sent to the WebSocket on `:8000`.

---

## 8. Backend module map (functions that must exist)

Use these exact names so the ten handwritten answers and the interview can cite them. Details are in `architecture.md` §6–§10.

| Module | Required functions | Notes |
|---|---|---|
| `security/authorize.py` | `authorize(tx, user_id, case_id, action)`, `authorize_firm(tx, user_id, firm_id, action)` | Case-level and firm-level choke points |
| `security/permissions.py` | `PERMISSIONS`, `FIRM_PERMISSIONS`, `allowed_actions(role)` | One matrix for case actions, one for firm actions |
| `security/crypto.py` | `encrypt_file`, `decrypt_file` | Envelope, AAD-bound |
| `services/firm.py` | `register_firm`, `invite_to_firm`, `change_firm_role`, `deactivate_member`, `create_client` | Firm-level rules (§5.4) |
| `services/cases.py` | `create_case`, `list_cases`, `get_case` | The creator becomes the case's partner |
| `services/access.py` | `assign_member`, `remove_member`, `change_role`, `create_invitation`, `accept_invitation` | Role ceiling and last-partner rule; removal commits, then disconnects sockets |
| `services/files.py` | `store_upload`, `open_for_read`, `replace_source`, `move_item` | Validation + encryption |
| `services/search.py` | `search_case` | Membership-joined SQL |
| `services/docx_io.py` | `import_docx`, `export_docx` | Lists, marks, Hindi, import warnings |
| `services/extraction.py` | `extract_findings` | Rule-based; `unknown` is a value kind |
| `services/edits.py` | `apply_edit` | The transaction in `architecture.md` §4.2 |
| `services/text_merge.py` | `merge_block_text`, `merge_blocks_three_way` | Pure functions; whitespace tokens |
| `services/revisions.py` | `create_revision`, `restore_revision`, `diff_revisions`, `merge_base` | Snapshots, DAG |
| `services/comments.py` | `create_comment`, `reanchor_comments`, `resolve_comment`, `reopen_comment` | Anchor by block id + quote |
| `services/findings.py` | `status_for_field`, `add_correction`, `confirm_finding` | Provenance rows |
| `services/references.py` | `check_references_against` | Report after source replacement |
| `services/reviews.py` | `request_review`, `build_preview`, `save_resolutions`, `approve_review`, `on_branch_changed` | State machine |
| `services/merge.py` | `execute_merge`, `check_invariants` | All-or-nothing transaction |
| `services/ai.py` | `create_request`, `deliver_reply`, `accept_proposal`, `undo_proposal`, `cancel_request`, `retry_request` | Attempt identity, staleness |
| `realtime/hub.py` | `join`, `leave`, `broadcast`, `disconnect_user` | In-memory rooms |
| `services/audit.py` | `record` | IDs and hashes only |

Pure-logic modules (`text_merge`, `merge_base`, `extraction`, `reanchor_comments`, the decision part of `deliver_reply`) get **unit tests before implementation**.

---

## 9. Frontend design direction (premium, not generated-looking)

This section is binding. A page that follows the structure but ignores the direction here is not finished.

### 9.1 Subject, audience, job

* **Subject:** a workspace where lawyers draft, review and approve agreements together.
* **Audience:** partners, associates and outside reviewers. They read for hours, distrust anything flashy, and care about exact wording, who changed it, and whether it is approved.
* **Job of the interface:** let someone see **what changed, who changed it, where it came from, and what is approved** without hunting.
* **Vocabulary the design borrows from (use it, don't parody it):** redlines (tracked changes), clause numbering, margin notes, bundle indexes, exhibits, rubber stamps and seals, law-report bindings, green baize, letterhead restraint.

### 9.2 Design plan

**Color (named, final):**

| Name | Hex | Role |
|---|---|---|
| `paper` | `#F4F6F8` | App background (cool, not cream) |
| `sheet` | `#FFFFFF` | The document sheet and panels |
| `graphite` | `#1F2A37` | Text, primary buttons |
| `slate` | `#5A6675` | Secondary text |
| `rule` / `rule-strong` | `#D8DEE6` / `#B9C2CE` | Hairlines and stronger dividers |
| `baize` | `#1F4D3F` | Brand, links, focus, approval |
| `baize-wash` | `#E6EFEA` | Selected rows, approved backgrounds |
| `oxblood` / wash | `#8F2D2D` / `#F6E7E5` | Conflict, destructive, deletions |
| `ochre` / wash | `#94610A` / `#F7EEDB` | Needs review |
| `harbour` / wash | `#2D5E8E` / `#E4EDF6` | AI and informational |
| `author-1…5` | `#B0562B` `#2F7F9E` `#6B7A2A` `#8A4F7D` `#A07A12` | One colour per collaborator (cursors, redlines, avatars) |

Colour means state. It is never decoration. Every state also carries a **shape or text cue** (glyph in the chip, label), so colour is never the only signal.

**Type:**

| Role | Family | Use |
|---|---|---|
| UI and body | **IBM Plex Sans** (+ IBM Plex Sans Devanagari) | All interface text; tabular figures for money, dates and counts |
| Document and display | **IBM Plex Serif** (+ Noto Serif Devanagari for Hindi inside documents) | Document sheet, landing headlines |
| Data | **IBM Plex Mono** | Only result hashes and block ids in the debug view |

Self-host through `@fontsource` packages (offline-safe on another computer). Scale in px: 12, 13, 14, 16, 18, 22, 28, 36, 48, 64. Sans line-height 1.45; serif line-height 1.6; line length under 72 characters (documents ≤ 66). Headlines are sentence case, weight 500–600, letter-spacing −0.01em, `text-wrap: balance`. Body uses `text-wrap: pretty`. Use proper typographic quotes and apostrophes (’ “ ”), real minus and en dashes in ranges, and `font-variant-numeric: tabular-nums` on figures.

**Layout concept:** the document is the hero. Everything that *talks about* the document (comments, sources, approvals, AI notes) lives in a **ruled margin** beside it, like a bound bundle. Separation uses hairlines, not boxes.

```text
Landing hero                                   Editor
┌───────────────────────────────────────┐      ┌──────────┬────────────────────┬──────────┐
│ logo   links...            Sign in  [Open the demo]  │ source   │   the sheet        │ margin   │
├───────────────────────────────────────┤      │ pane     │   (serif, 720px)   │ notes    │
│ Headline, left-aligned,    │  the sheet   │      │ (cites   │   2. Liability cap │ comment  │
│ two lines                  │  with redlines│     │  highlight│  ...redlines...   │ citation │
│ one sentence               │  + margin    │      │  )       │                    │ AI note  │
│ [Open the demo] [How approval works]│ notes│      └──────────┴────────────────────┴──────────┘
└───────────────────────────────────────┘
```

All text left-aligned. Centre alignment only for the login card and empty states.

**Principles:**
1. **The document is the hero.** Real text on a real sheet, not screenshots of UI.
2. **Margins carry meaning.** Comments, citations, approvals and AI notes sit in the margin aligned to their paragraph.
3. **Hairlines over cards.** Structure comes from rules and whitespace. Avoid boxing every group of content.
4. **Colour is state.** Authors have colours; statuses have colours; nothing else does.
5. **Sentences over tiles.** A dashboard opens with a written summary ("Three reviews are waiting for your approval"), not a row of big-number tiles.
6. **Spend boldness in one place per screen.** Landing: the redline hero. Review page: the approval stamp. Editor: the conflict card. Everything else stays quiet.

**Plan review (what was rejected and why):** the first instinct for a legal product is a warm cream page, a high-contrast serif and a brass or terracotta accent. That combination is the most common generated look, so it was dropped for a cool paper, graphite ink and a baize green taken from law-report bindings and court baize. A navy-and-gold "law firm" palette was also rejected as cliché. If you review your own work and it drifts back toward any of these defaults, change it.

### 9.3 Tells to avoid (these make a page look generated)

Do not use any of the following:

* Cream background with a serif display and a terracotta, clay or brass accent. Near-black background with one bright accent colour.
* Gradient washes, gradient text, glow, blobs, glassmorphism, aurora backgrounds.
* Identical rounded cards in a 3-up or 6-up grid; one border-radius on everything; the same soft grey shadow under every element; hover-lift on every card.
* Tracked-out ALL-CAPS eyebrow labels above headings; numbered markers (01/02/03) on content that is not a real sequence; meta strings joined by middle dots; labels in the form `WORD — fragment`; small monospace data labels; a `→` appended to buttons and links.
* Accenting a single word of a headline in colour, italic, bold or underline.
* Emoji, sparkle icons, an icon in front of every label, stock or AI-style illustrations.
* Fade-and-slide-up entrances on every section; looping decorative animation.
* Fake logo strips, testimonials, star ratings, "trusted by" claims, placeholder names (Acme, John Doe), lorem ipsum.
* Marketing filler: *revolutionize, seamless, unlock, empower, supercharge, elevate, effortless, next-generation, all-in-one*. Exclamation marks. Title Case On Buttons.
* Centre-aligned everything.

Allowed motion: things that answer a person's action (dialog opens, toast arrives, row expands, stamp presses on approval, sync status changes), plus **one** hero sequence on the landing page that plays once and has a "Replay" button. Everything respects `prefers-reduced-motion` (show the final state, no animation).

### 9.4 Design tokens (`src/app/globals.css`)

Tailwind CSS v4 (CSS-first; no `tailwind.config` file). Tokens are defined once here.

```css
@import "tailwindcss";

:root {
  --paper:#F4F6F8; --sheet:#FFFFFF; --graphite:#1F2A37; --slate:#5A6675;
  --rule:#D8DEE6; --rule-strong:#B9C2CE;
  --baize:#1F4D3F; --baize-wash:#E6EFEA;
  --oxblood:#8F2D2D; --oxblood-wash:#F6E7E5;
  --ochre:#94610A;   --ochre-wash:#F7EEDB;
  --harbour:#2D5E8E; --harbour-wash:#E4EDF6;
  --author-1:#B0562B; --author-2:#2F7F9E; --author-3:#6B7A2A; --author-4:#8A4F7D; --author-5:#A07A12;

  /* radius by hierarchy (never one radius for everything) */
  --r-mark:2px;      /* chips, inline marks, redline spans */
  --r-control:4px;   /* buttons, inputs */
  --r-surface:8px;   /* dialogs, popovers, drawers */

  /* elevation: three levels only */
  --lift:0 0 0 1px var(--rule), 0 8px 24px rgba(31,42,55,.12);      /* popovers, dialogs */
  --sheet-shadow:0 1px 2px rgba(31,42,55,.06), 0 12px 32px -12px rgba(31,42,55,.18); /* the document sheet only */

  /* motion */
  --ease:cubic-bezier(.2,0,0,1); --t-fast:120ms; --t-base:200ms; --t-slow:320ms;
}

@theme inline {
  --color-paper:var(--paper); --color-sheet:var(--sheet); --color-graphite:var(--graphite);
  --color-slate:var(--slate); --color-rule:var(--rule); --color-baize:var(--baize);
  /* …map the remaining tokens the same way… */
  --font-sans:"IBM Plex Sans","IBM Plex Sans Devanagari",system-ui,sans-serif;
  --font-serif:"IBM Plex Serif","Noto Serif Devanagari",Georgia,serif;
  --font-mono:"IBM Plex Mono",ui-monospace,monospace;
}
```

Spacing is a 4 px base (4, 8, 12, 16, 24, 32, 48, 72, 112). Landing sections are separated by 112 px (72 px on mobile); app panels by 24 px. App content max-width 1280 px; landing text measure ≤ 66 characters. Body background `paper`; the only elevated surface in the app is the document sheet. Focus ring: 2 px `baize` with 2 px offset on every interactive element. Text selection uses `baize-wash`.

### 9.5 Component specifications (`components/ui`, `components/brand`)

| Component | Spec |
|---|---|
| **Button** | Primary: graphite fill, white text. Secondary: hairline outline. Ghost: text only. Danger: oxblood outline, oxblood text. Heights 32 / 36 px, radius 4 px, no gradients, no shadows. Loading replaces the label with its progressive verb ("Saving…") without changing width. Disabled buttons that a role cannot use are **hidden** when the action does not apply to that role at all, and **disabled with a tooltip** when the person might expect it ("Reviewers can't download files"). |
| **Input / Textarea / Select** | 36 px, hairline border, radius 4 px, label above (never placeholder-as-label), help text below, errors in oxblood with `role="alert"` |
| **Chip** | 2 px radius, 12 px text, 1 px border in the state colour, wash background, plus a small glyph unique to the state (check, clock, triangle, dash, lock). The full status vocabulary is in §9.7 |
| **Table** | 40 px rows, sticky header, hairline row dividers, no zebra, numbers right-aligned with tabular figures, row hover `baize-wash` at 40 % |
| **Tabs** | Route-based, underline style, active underline 2 px `baize` |
| **Dialog / Drawer** | Radius 8 px, `--lift`, focus trap, Esc to close, title in serif 22 px, one primary action |
| **Toaster** | Small, bottom-left, sentence-case, `aria-live="polite"`, "Undo" when the action can be undone |
| **Avatar** | 28 px rounded-square (4 px) in the person's author colour with initials; never circular photos |
| **Banner** | Full-width, 3 px left rule in state colour, wash background, one sentence, one action |
| **Skeleton** | Shape-accurate (lines match the real text widths); static tint, no shimmer under reduced motion |
| **EmptyState** | Small illustration + one sentence + one action |
| **Stamp** (`brand/stamp.tsx`) | SVG circular seal, baize, 2 concentric hairline rings, curved text "Approved for these versions", the approver's name and date in the centre, short result hash below. Pressed animation 180 ms (scale 1.06 → 1, slight rotate settle) **only when an approval is created**. Superseded variant: grey, diagonal strike, caption "Superseded: branch changed" |
| **RedlineText** | Renders `ins`/`del` spans: insertions underlined in the author's colour, deletions struck through in `oxblood`; author name in `title`/tooltip |
| **MarginNote** | A note in the right gutter aligned to the top of its paragraph; shows author, time, quote, status; collapses into a drawer below 1100 px |
| **Citation** | Small inline superscript pin that opens the source at the cited sentence |
| **RevisionGraph** | SVG lanes per branch, circular nodes, a merge node with two incoming edges, labels as plain text; used in Branches, Review and the landing page |
| **SyncStatus** | Plain-language text with a state glyph (see §9.7). `aria-live="polite"` |

### 9.6 Graphics

* Everything is **inline SVG** or CSS. No raster images, no external images, no icon fonts. The only static file is `public/icon.svg`.
* One visual language: **1.25 px graphite strokes with rounded caps, flat fills taken from the wash colours, no gradients, no shadows, no blobs.** Icons are `lucide-react` at 16/20 px with `strokeWidth` 1.5; use an icon only when it adds meaning, never in front of every label.
* **Illustrations (only these four, all in `brand/illustrations.tsx`):** `SealedBinder` (generic "Not found": a closed matter folder with a strap and seal), `EmptyTray` ("No documents yet"), `NoMatch` ("Nothing found": a page with a lens), and the login panel line-art (a binder spine with tabs, drawn in white strokes on baize).
* **Landing "exhibits" are not illustrations.** They are built from the real components (`Chip`, `Table`, `RevisionGraph`, `Stamp`, `RedlineText`, `SyncStatus`, `MarginNote`) fed with the sample data, so the marketing page and the app share one visual language and nothing is a fake mock-up.

### 9.7 Copy and vocabulary

Rules: sentence case everywhere; plain verbs; active voice; one name per action across the whole flow (the button "Approve these versions" produces the toast "Approved these versions"); errors say what happened and how to fix it and never apologise; empty states invite an action; no exclamation marks.

**Status vocabulary (use these exact words):**

| Area | Statuses |
|---|---|
| Sync | All changes saved at 12:04 · Saving… · Offline, 2 changes waiting · Needs your decision · Access removed |
| Review | Draft · In review · Changes requested · Approved · Merged · Superseded |
| Source | Current · Older version · Source unavailable |
| Values | Single source · Different values · Unknown |
| Comment location | Anchored · Moved · Text changed, needs another look · Location unresolved |
| AI | Queued · Running · Ready to review · Failed · Cancelled · Applied · Rejected |

**Buttons:** Sign in · Open the demo · Upload files · New folder · Invite reviewer · Remove from case · Save version · Restore as new version · Create branch · Request review · Request changes · Approve these versions · Merge approved versions · Keep my version · Keep their version · Edit combined text · Rewrite selection · Accept suggestion · Reject suggestion · Undo suggestion · Run again on current text · Export Word file · New case · Add person · Invite to firm · Add to case · Register a firm.

**Messages:**

* Removed while typing: "Your access to this case was removed. 2 unsent changes were not saved."
* Stale approval: "This approval no longer applies because Arjun's branch changed. Create a new preview and approve it again."
* Stale AI reply: "The text changed after you asked, so nothing was applied. Run it again on the current text."
* Notice period: "Notice period: unknown. No document states one."
* Upload: "Only .docx and .pdf files up to 10 MB can be uploaded."
* Sign-in: "Email or password is incorrect." / "This account isn't registered as a partner. Choose the sign-in type that matches your role."
* Invitation: "This link is invalid or has expired."
* Not found (identical for missing and forbidden): "This page doesn't exist, or you don't have access to it."
* Empty documents: "No documents yet. Upload an agreement or create a folder to begin."
* Remove member dialog: "Nisha Verma will lose access to Sahyadri acquisition immediately. Changes she has not sent will not be saved."
* Last partner: "Every case needs at least one partner. Add another partner before removing this one."
* Role ceiling: "Editors can't be partners on a case. Change their firm role first."
* New case: "Only the people you add can see this case."
* Invitation created: "Invitation link created. It works once and expires in 48 hours."

---

## 10. Frontend architecture (`frontend/`)

### 10.1 Types from the backend

`npm run gen:api` runs `openapi-typescript http://localhost:8000/openapi.json -o src/lib/api/schema.d.ts`. That generated file is the **only** description of API shapes. `lib/api/client.ts` wraps `openapi-fetch` (credentials included, error mapping below). Re-run it after every backend change that touches a schema.

### 10.2 Data fetching

* TanStack Query. Hooks live in `lib/api/hooks/<domain>.ts`; **nothing else calls `fetch`.** Components never import from `client.ts` directly.
* Query keys: `['cases']`, `['case', id]`, `['document', docId, branchId]`, `['revisions', docId, branchId]`, `['findings', caseId]`, `['review', id]`, etc. Mutations invalidate the narrowest keys that changed.
* Error mapping in `client.ts`: `401` → redirect to `/login?next=…`; `404` → trigger Next's `notFound()` (the single generic screen); `403` → toast "You don't have permission to do that."; `409` → inline message with a refresh action; network failure → banner.
* Every list and page has explicit loading (skeleton), empty and error states.

### 10.3 Session, roles and guards

* `session-provider.tsx` loads `GET /me`. `middleware.ts` only checks that the session cookie exists (it cannot see the role); it redirects signed-out visitors to `/login` and signed-in visitors away from `/login`.
* `/dashboard/page.tsx` redirects to `/dashboard/{role}` using `me.role`. Each role dashboard verifies `me.role` and otherwise redirects to the person's own dashboard with the toast "That area isn't available for your role."
* **Login role selector:** the person chooses "Partner", "Editor" or "Invited reviewer". After a successful `POST /auth/login`, compare `me.role` with the selected one; on mismatch call `POST /auth/logout` and show the mismatch message. The role always comes from the account, never from the selection.
* `useCan(action)` reads `allowed_actions` from the loaded case. The UI hides or disables controls with it; the server is still the authority, and every `404`/`403` is handled.
* A person's dashboard follows their **firm** role; inside a case, controls follow their **case** role (a firm partner who is only a reviewer on one case sees reviewer controls there).

### 10.4 Real-time (`lib/realtime/`)

* `use-document-socket.ts` owns the WebSocket: connect, `hello`, apply `welcome`/`remote_op`, presence, reconnect with exponential backoff plus jitter. It exposes `syncState: 'saved' | 'saving' | 'offline' | 'conflict' | 'access-removed'`.
* `outbox.ts` persists pending ops in `localStorage` keyed by user, document and branch. Each op has a `crypto.randomUUID()` `op_id` and the `base_revision_id` it was made against. An op leaves the outbox **only on `ack`**. On reconnect the outbox is flushed in order with the same `op_id`s.
* "Saved" is shown only after `ack`. Close code `4403` or an `access_revoked` message sets `access-removed` and shows how many changes were not saved.
* If a remote change touches the block the person is currently editing, show a note in the margin ("Priya changed this paragraph. Your change will be merged when it saves") and never overwrite the local text.
* A dev toggle simulates offline by pausing the socket, not by faking state.

### 10.5 Editor

* TipTap with `StarterKit` and a unique-id extension on block nodes (attribute `blockId`). New blocks get a client-generated id, validated by the server.
* On each change, diff the document by `blockId` against the last confirmed state and emit one op per changed block (`update_block`, `insert_block`, `delete_block`, `move_block`). Blocks can be moved with ▲▼ buttons that keep the id. Pasting creates new ids (documented limitation).
* Comments, citations and AI markers are **decorations** from server-provided anchors, not stored in the document content. `margin-notes.tsx` measures each block's top offset to align notes in the gutter.
* Hindi must render with the Devanagari serif inside the sheet and be editable with IME input.

### 10.6 Other rules

* Marketing pages are server components; client components only where interaction needs them. No animation library, no UI kit beyond Radix primitives (restyled to §9). If shadcn/ui is used, every component is restyled to these tokens; the default grey/zinc look must not survive.
* Forms are native controlled inputs with server validation plus minimal client checks (required, file type, size). No form library.
* Accessibility: semantic landmarks, one `h1` per page, visible focus, keyboard-operable everything, `aria-live` on sync status and toasts, AA contrast, 32 px minimum targets.
* Environment: `NEXT_PUBLIC_WS_URL=ws://localhost:8000`; `next.config.ts` rewrites `/api/:path*` to `http://localhost:8000/api/v1/:path*`.

---

## 11. Pages

Every page has loading, empty and error states and uses only the components in the manifest.

### 11.1 Landing page `/` (public, own layout, no app shell)

**Rule:** it is a separate area. It never renders the sidebar, top bar or any dashboard UI. If a session exists, the nav button reads "Go to my dashboard".

**Structure and copy** (use this copy; do not invent filler):

1. **Nav:** logo, text links (Access, Evidence, Merging, Approval, FAQ), "Sign in" (text), "Open the demo" (filled). Hairline appears under it after scrolling.
2. **Hero:** H1 "See what changed, who changed it, and what's approved." Sub: "Clauseboard is a private workspace where law firms draft, review and merge agreements. Every comment points to its source, and nothing is merged until a partner approves the exact versions." Buttons: "Open the demo", "How approval works". Right (7/12): **`hero-redline`**, a document sheet with clause "2. Liability cap" in serif, two authors' redlines (Arjun in `author-1` changes INR 3,000,000 to INR 4,000,000; Nisha in `author-2` changes it to INR 5,000,000), a reviewer's margin note, a citation pin to "Commercial terms, page 1", and `SyncStatus`. It plays once on load: Arjun's redline, Nisha's redline, "Needs your decision", then the **Stamp** presses. A "Replay" text button restarts it; reduced motion shows the final state.
3. **Private by case** (`access-exhibit`): "Each case is separate. Firms never see each other's work, and inside a firm only people added to a case can open it." Exhibit: two bound sections (Mehta & Rao Legal; Iyer & Menon Associates) listing their cases and which people can open each, with a hard vertical wall between firms and a caption "Anyone else gets the same 'not found' as a document that doesn't exist." Plain facts below: roles are partner, editor and invited reviewer; removing someone applies at once, including open tabs.
4. **Every value has a source** (`evidence-exhibit`): "The review table lists each date, amount and term with the sentence it came from and the version of the file." Exhibit: the real findings table (Effective date: 15 June 2027 and 1 July 2027, Different values; Notice period: Unknown) beside a source excerpt with the cited sentence highlighted, and a Hindi line in the sheet typography.
5. **One clause, three drafts** (`merge-exhibit`, full width): "Compare two drafts against their shared starting copy. Changes in different clauses combine automatically; when both people changed the same clause, both versions stay on screen until someone decides." Exhibit: three-way table (Starting copy, Arjun, Nisha) with the Liability cap row marked "Needs your decision", plus `RevisionGraph` with the two-parent merge node.
6. **Approval covers exact versions** (`approval-sequence`; a real sequence, so numbered): 1 Request review · 2 Resolve differences · 3 Partner approves two specific versions · 4 Merge. Beside it, the Stamp, and a second faded Stamp "Superseded: branch changed", with one sentence: "If either draft changes after approval, the approval stops applying."
7. **Editing together without losing work** (`editing-exhibit`): "Everyone sees changes as they're confirmed. Work typed while offline waits in the browser and is sent when the connection returns." Exhibit: a row of the five real `SyncStatus` states and an outbox list of two waiting changes.
8. **Suggestions you decide on** (`ai-exhibit`): "AI suggestions are proposals. Nothing changes until a person accepts, and an answer that arrives after the text changed is discarded." Exhibit: `proposal-diff` plus the status sequence Queued, Running, Ready to review, Applied.
9. **What we protect, and what we can't** (`security-notes`): two columns of plain prose, no icon cards. Protect: permission checks on the server every time; files encrypted at rest; actions recorded with person, case and version; document text kept out of logs. Can't: removing access cannot erase a file someone already downloaded or text already on their screen; this prototype runs locally and is not hardened for production.
10. **Who can do what** (`roles-table`): the real permission table for Partner, Editor and Invited reviewer, with "Approve" and "Merge" rows emphasised.
11. **Demo accounts** (`demo-accounts`): a ruled table (name, role, firm, cases they can open) with a "Sign in as Maya" text button per row. Caption: "Local demo accounts with fictional data."
12. **FAQ:** native `details/summary`, five questions: Can anyone see another client's case? What happens if access is removed while someone is typing? Does an old approval still count after the draft changes? Can the AI change an agreement by itself? Which Word formatting is kept?
13. **Footer:** logo, links, and "Sample cases are fictional. Sample agreements are examples, not legal templates."

Vary the rhythm: sections 3 and 4 are two-column (text left, exhibit right); 5 is full-width; 6 puts the exhibit left; 7 and 8 are two-column again; 9 to 12 are single-column prose or tables. Do not use the same card or grid twice in a row.

### 11.2 Auth `/login`, `/accept-invite/[token]`

* **Login:** two panels. Left (5/12): solid `baize`, the binder line-art in white strokes, one statement in serif: "Every change is attributed. Every approval names its versions." Right: `paper`, form card (this screen may centre its card). A three-option segmented control ("Partner", "Editor", "Invited reviewer") with a one-line description of the selected role, then email and password, "Sign in". Below, "Demo accounts" for the selected role as plain text buttons that fill the form (served by `GET /dev/demo-accounts`, available only when dev tools are on). Mismatch and invalid messages from §9.7. After success go to `/dashboard`.
* **Accept invite:** firm or case name, role, expiry; name and password fields if the email has no account yet; one "Accept invitation" button; a reused or expired token shows "This link is invalid or has expired."
* **Register a firm `/register`:** firm name, your name, email, password, "Register a firm". It creates the firm and its first partner and signs the person in. Reached by a quiet text link under the login form ("New firm? Register a firm"). The demo accounts on the login screen are examples only; anyone registered here signs in the same way.

### 11.3 App shell (`(app)/layout.tsx`)

Top bar 48 px: small logo, breadcrumb (Case / area), `SyncStatus` slot, user menu (name, role, firm, switch demo user in dev, sign out). Left nav 224 px on `paper` with a hairline: Dashboard; the user's **permitted** cases only; and inside a case its sections. Active item: 2 px `baize` left rule and `baize-wash`. Collapses to an icon rail below 1024 px and a bottom sheet below 640 px. The full-width **access-removed banner** appears when the backend says access was removed.

### 11.4 Dashboards (three genuinely different layouts)

All data comes from `GET /dashboard` and covers only the person's own cases. Leena never sees Mehta & Rao data; Nisha and Kabir never see Aravali.

**Partner: "Docket" (table-first, two columns 8/4).** Opens with `docket-summary`, one written sentence in serif, for example "Three reviews are waiting for your approval. One earlier approval is out of date because a branch changed." with inline links. A case filter (text tabs) and a quiet action row (New case, Add person, Invite reviewer) sit under it. Main column: `approval-queue` (table: review, document, branches, requested by, age, state; row actions Open and Approve; superseded approvals flagged), then `merge-ready-list` (rows showing the exact bound revisions and a short hash, with Merge), then `findings-watch` (fields with different values or a correction awaiting confirmation). Right column: `team-access-panel` (members of the person's cases, role select, Remove with the consequence dialog, Invite reviewer with the one-time link dialog and a list of invitations Pending / Used / Expired) and `activity-feed` with an access-alerts line. No tiles.

**Editor: "Worklist" (one chronological list plus a side rail).** Top: action row (Upload files, Create branch, Request review, Rewrite selection) shown only if allowed. Main: `worklist` grouped under three plain headings: "Needs you" (conflicts to resolve, changes requested, AI suggestions ready), "In progress" (my branches, unsent changes), "Waiting on others" (reviews in review). Side rail: `branch-list` with a small `RevisionGraph`, `conflict-list`, `ai-requests-list`, `comment-inbox`, and `review-board` as a five-column ruled board where each review is a single text row. There is no approve or merge control anywhere.

**Reviewer: "Reading desk" (single column, 860 px, margin-note styling).** Opens with one calm sentence: "You're an invited reviewer on Sahyadri acquisition. You can read and comment, and ask for changes. You can't edit, download or approve." Then `reading-list` (documents with Preview only), `comment-inbox` (open and resolved, each with its location status and Resolve / Reopen), reviews awaiting feedback (Comment, Request changes), and `evidence-snapshot` (a compact findings table linking to source sentences). Editing, upload, branching, AI, approval and merge controls are absent.

### 11.5 Case area

* **`/cases`:** a ruled list (not cards): case name, client, firm, my role, document count, open reviews, last activity. Firm partners also see "New case", which opens `create-case-dialog` (name, client chosen or typed, optional code, optional people to add with roles). The creator becomes the case's partner and the case is visible only to the people added.
* **Case layout:** header with case code, name and client; route tabs Documents, Team, Branches, Reviews, Findings, Context, Activity.
* **Documents:** folder tree (left, collapsible) and file table; breadcrumb; case-scoped search with snippets; upload dialog (drop zone, only .docx/.pdf, 10 MB, validation messages); row menu: Preview, Download (disabled for reviewers with a tooltip), Rename, Move (cannot move a folder into its own descendant), Replace source. Preview drawer: PDF via `react-pdf`, DOCX as parsed blocks. Source revision and "Older version" shown per file.
* **Team:** member table with role and status; case-partner-only role change and remove; "Add to case" (`assign-member-dialog`: pick from the firm's people who are not yet on the case and choose a role within their ceiling); "Invite reviewer" for outside people (one-time link); invitations table with Pending / Used / Expired. Removing the last partner shows the rule message.
* **Branches:** per-document table plus `RevisionGraph`; "Create branch" from a chosen saved revision.
* **Reviews:** list with state chips and filters.
* **Activity:** a ledger table (time, person, action, object, revision). Never shows document text.
* **Context:** list of AI instructions with their source (file and paragraph), version, edit and delete; case-scoped.
* **People `/firm` (firm partners only; the nav link is hidden for everyone else):** `people-table` of firm members (name, firm role, number of cases, status) with change role and deactivate (consequence dialog: "Their access to every case in this firm ends immediately."), "Invite to firm" (`invite-staff-dialog`: email, partner or editor, one-time link), pending invitations, and the firm's clients with "Add client".

### 11.6 Editor `/cases/[caseId]/docs/[docId]?branch=`

Three zones: collapsible **source pane** (left, 320 px: source selector, parsed source text, the cited sentence highlighted when arriving with `?cite=`), the **sheet** (centre, 720 px, serif 17/1.65, clause headings semi-bold with hanging numerals, `--sheet-shadow`, the only elevated surface in the app) and the **margin** (right, 280 px, `margin-notes`). Editor top bar: title, branch switcher, `SyncStatus`, `PresenceStack`, Save version, History, Export Word file (menu containing the "What is and isn't kept" popover). Selecting text shows a small floating toolbar with Comment and Rewrite selection. Read-only state for reviewers keeps the same sheet with the line "You can read and comment. Editing is off for your role."

`history-drawer` lists revisions (author, note, kind, parents), opens `diff-view` (block diff with word-level highlights using `RedlineText`), and offers "Restore as new version" (appends a revision; never edits history). `conflict-card` appears **inline at the affected paragraph**: three columns (Starting text, Current, Their version), actions Keep my version / Keep their version / Edit combined text, a required reason, and both versions stay visible until resolved. This is the editor's one bold moment.

### 11.7 Findings and sources

* **Findings** `/findings`: a ledger table grouped by field (Effective date, Liability cap, Notice period). Each **value is its own row**: value, supplied by (Document / Lawyer correction / Demo suggestion), source name and version, quoted sentence (expandable), approval (Not approved / Confirmed by partner), "Open source". The field header row carries its status chip. After the later agreement is imported, older rows read "Older version" (still opening revision 1) and new rows appear; a correction and the new agreement that both say INR 4,000,000 stay as two rows. A `reference-report` lists each comment and citation as Still valid (now clause N) / Needs another look / Location unresolved. `correction-dialog` captures value and reason, labelled "Lawyer correction by <name>. Not partner approval."
* **Source viewer** `/sources/[fileId]?block=`: parsed text or PDF with the cited sentence highlighted; banner for "Older version" or "Source unavailable".

### 11.8 Review `/cases/[caseId]/reviews/[reviewId]`

Header: branches, requester, state chip, and "Shared starting version: r2" (if there is no unique starting version, a blocking explanation and no Merge button). A horizontal state timeline (a true sequence). `three-way-table` (Starting copy, Target, Source, Decision) with rows auto-resolved or marked "Needs your decision"; also rows for a moved clause and a deleted clause with an open comment. `conflict-resolver` (Keep ours / Keep theirs / Custom text, required reason, lists the comments that will be kept). Every change to a resolution creates a **new preview** and marks the earlier approval Superseded. `merge-preview` shows the combined text as redlines against the target, the preview number, the two exact revisions covered and the result hash in mono. `approval-card` is the page's one bold moment: when an approval is active it shows the **Stamp** and the sentence "Approved by Maya Sen for Arjun's branch r4 and Nisha's branch r3, combined text 9f3c…"; when a branch changes it shows the faded stamp and the stale-approval message. Approve and Merge appear only for partners; Merge is enabled only when the approval is active and is safe to click twice. `approval-history` is a ledger. Request changes and a comment thread sit in the margin. Export labels the exact approved merge revision "Approved" and anything else "Unapproved draft".

### 11.9 Dev tools and not-found

* **`/dev`** and a small "Dev tools" tab appear **only** when the backend reports dev tools on. Actions: reset to seed data; remove Nisha from the Sahyadri case (calls the real member-removal endpoint); import the replacement agreement; simulate offline (pauses the socket); simulate a conflicting edit; make Arjun save a new version on his branch; arm a crash during merge; release a held AI reply; deliver the same AI reply twice; remove a context item; run invariants.
* **Not found:** `SealedBinder` illustration and the one sentence from §9.7. Used for every missing **or** forbidden case, file, document, branch and review.

### 11.10 Frontend quality gate (run at the end of every frontend phase)

1. Check at widths 375, 768, 1280 and 1536 px. Nothing overflows; tables scroll inside their own container.
2. Check with 0, 1 and many items, very long names, and Hindi text.
3. Complete the main task of the page using only the keyboard.
4. Turn on reduced motion: the landing hero shows its final state, nothing loops.
5. Check contrast of every text/background pair against AA.
6. **Tell audit:** walk through §9.3 line by line. Fix anything that matches.
7. Confirm only manifest components and tokens are used; no hard-coded colours, no ad-hoc radii or shadows.
8. If the IDE can render the page, take screenshots at 1280 px and critique them as a design lead would: remove one decorative element per page.

---

## 12. Build phases (full-stack vertical slices)

Each phase builds the **database, backend and frontend together** for one slice, so every phase ends with something you can click. Do not start a phase until the previous one passes its exit criteria. The design of each slice is in `architecture.md` (sections cited); the structure and styling rules are in this guide.

### Phase 0 — Foundation and design system

* **Database:** `0001_identity.sql`.
* **Backend:** `pyproject.toml`, `core/*`, `db/*`, `security/passwords|sessions|permissions|authorize`, `main.py`, `api/deps.py`, `routers/auth.py` (`login`, `logout`, `me`), `cli.py` (`init-db`, `seed`, `reset` for identity data), `tests/conftest.py`.
* **Frontend:** `package.json`, configs, `globals.css` tokens and fonts, all `components/ui/*` primitives, `brand/logo.tsx` and `brand/illustrations.tsx`, `middleware.ts`, `session-provider.tsx`, `use-can.ts`, the login page with the role selector, the app shell (`app-shell`, `side-nav`, `top-bar`, `user-menu`), `not-found.tsx`, and `dashboard/page.tsx` (role redirect) with placeholder role pages.
* **Tests:** login/logout, `authorize` matrix unit tests, 404 for non-members versus 403 for members lacking an action.
* **Exit:** `make setup && make reset && make dev` runs on a clean checkout; every demo account signs in; the wrong role tab is refused; signed-out visitors are redirected; login and shell pass the §11.10 gate; `pytest` is green. Commit, tidy pass.

### Phase 1 — Workspace and access (Task 1)

* **Database:** `0002_files.sql`, `0008_audit_search.sql`.
* **Backend:** `crypto`, `services/firm|cases|access|files|search|audit|dashboard` (firm registration, clients, case creation, assignment, firm invitations; §5.4), text extraction in `docx_io`/`pdf_text`, routers `firm`, `cases`, `access`, `files`, `dashboard`; seed imports files 01–06, 08, 09 (07 held back). See `architecture.md` §6.
* **Frontend:** the three role dashboards (first versions), `cases` page, case layout and tabs, Documents (`file-browser`, `upload-dialog`, `move-dialog`, `search-box`, preview drawer), Team (`team-table`, `invite-dialog`, `assign-member-dialog`), `create-case-dialog`, the People page (`people-table`, `invite-staff-dialog`), Activity, `accept-invite` and `register` pages.
* **Tests:** `test_access.py` (allowed reads; denied reads for Nisha→Aravali, everyone→Malabar, Leena→Sahyadri by **ID, preview link and search**; canary strings; invitation single-use and expiry; role permissions; REST revocation), `test_files.py` (validation, encryption, AAD tamper), `test_firm_management.py` (register a firm, create cases and people, role ceiling, a case always has a partner, firm deactivation revokes case access, and the same denial checks against freshly created firms, users and cases).
* **Exit:** every Task 1 check in `architecture.md` §13.2 passes; in the browser Nisha gets the same not-found for Aravali as for a random id; Leena sees only Malabar; removing a member takes effect on the next request; a partner creates a new case, adds a new editor, and that editor sees only that case.

### Phase 2 — Documents, revisions, editor, Word files (Task 2, part 1)

* **Database:** `0003_documents.sql`, `0004_collaboration.sql` (contains `edit_ops`, `conflicts` and `comments`; comments are used in Phase 3).
* **Backend:** `docx_io.import_docx/export_docx`, `documents`, `revisions`, `edits.apply_edit` (**REST first**; idempotent, version-checked, permission check inside the transaction), `routers/documents`; seed creates the two documents. See §7 and §4.2 of `architecture.md`.
* **Frontend:** the editor page: `document-editor`, `editor-toolbar`, `sync-status` (REST version), `export-menu`, `history-drawer`, `diff-view`, a basic `source-pane`; the Branches tab list.
* **Tests:** `test_documents.py`: `test_docx_roundtrip_hindi_note` (exact line `सूचना की अवधि अभी तय नहीं हुई है।`), `test_revisions_immutable_restore`, idempotent `apply_edit`, permission checked inside the transaction, a stale op produces a conflict record.
* **Exit:** edit, autosave, see history, compare, restore, export, reopen the exported file; lists, bold, italic and Hindi survive.

### Phase 3 — Evidence and comments (Task 2, part 2)

* **Database:** `0005_evidence.sql`.
* **Backend:** `comments`, `extraction`, `findings`, `references`, source replacement in `files`, `routers/comments` and `routers/findings`. See §7.4 and §7.5 of `architecture.md`.
* **Frontend:** `margin-notes`, `comment-composer`, full `source-pane` with highlight, the Findings page with `findings-table`, `correction-dialog`, `reference-report`, the source viewer page, the comment and findings widgets on the dashboards.
* **Tests:** `test_evidence.py`: `test_review_table_v1_terms` (notice is **unknown**, never 0), `test_correction_provenance` (correction and the later agreement both 4,000,000 shown separately), `test_reference_validity_after_move_delete_v2`.
* **Exit:** the worked example reproduces from real extraction code; importing the later agreement labels old findings "Older version" and produces the reference report.

### Phase 4 — Real-time editing and recovery (Task 3)

* **Backend:** `realtime/hub.py`, `realtime/ws.py`, conflict resolve endpoint, revocation push (`hub.disconnect_user` after commit), `POST /dev/simulate-conflict`, a test hook that drops the ack after commit, `scripts/measure_latency.py`. See §8 of `architecture.md`.
* **Frontend:** `socket.ts`, `outbox.ts`, `use-document-socket.ts`, `presence-stack`, `conflict-card`, `access-removed-banner`, full `sync-status`.
* **Tests:** `test_realtime.py`: `test_offline_conflict_both_orders`, `test_third_user_different_block`, `test_retry_and_restart_applies_once` (real `kill -9` of a subprocess), `test_revoked_offline_edit_not_saved`.
* **Exit:** two browser profiles edit live; an offline same-sentence edit produces the conflict card; a lost ack is retried once; restart keeps confirmed work; the latency number is measured and noted for the README.

### Phase 5 — Branches, review and merge (Task 4) — protect time for this one

* **Database:** `0006_review.sql`.
* **Backend, in this order:** `text_merge` (pure, unit tests first) → `revisions.merge_base` → `merge_blocks_three_way` → `reviews` (state machine, previews, resolutions, approvals, `on_branch_changed`) → `merge.execute_merge` (single `BEGIN IMMEDIATE`, idempotent) → fault hook and `check_invariants` → routers. See §9 of `architecture.md`.
* **Frontend:** Branches tab with `branch-table` and `revision-graph`, Reviews list and detail (`review-header`, `three-way-table`, `conflict-resolver`, `merge-preview`, `approval-card` with the Stamp, `approval-history`), the partner and editor dashboard queues.
* **Tests:** `test_review_merge.py`: `test_merge_conflict_move_delete`, `test_remerge_uses_new_base`, `test_old_approval_rejected_branch_change`, `test_old_approval_rejected_result_change`, `test_double_approve_merge_idempotent`, `test_merge_crash_atomic`.
* **Exit:** every Task 4 check in `architecture.md` §13.2; merging, then killing the backend mid-merge, leaves either everything or nothing.

### Phase 6 — AI suggestions (Task 5)

* **Database:** `0007_ai.sql`.
* **Backend:** `ai_providers/base|demo|external`, `services/ai` (request lifecycle, attempt identity, `deliver_reply` checks, accept/undo through `apply_edit`), case context CRUD, `routers/ai`, `ai_progress` over WebSocket, restart recovery, `POST /dev/ai/release`. See §10 of `architecture.md`.
* **Frontend:** `ai-panel`, `ai-request-card`, `proposal-diff`, `context-manager`, `ai-requests-list`.
* **Tests:** `test_ai.py`: the eight scenarios from `ai_cases.json` plus `test_ai_accept_is_normal_revision`.
* **Exit:** a delayed reply after an edit is rejected visibly; an old attempt's reply after cancel and retry is discarded; accepting twice yields one revision.

### Phase 7 — Landing page, polish, integration, submission

* **Frontend:** the full landing page per §11.1; run the §11.10 gate on **every** page; replace any remaining placeholder.
* **Backend:** `scripts/connected_check.py` (the five-step check in `architecture.md` §13.4) passes end to end.
* **Repo:** fresh-clone test (new folder, README only: setup, reset, tests, run); `ruff check`, `npx knip`, `tsc --noEmit`, `npm run build` all clean; final tidy pass; `docs/PROGRESS.md` unfinished list copied into the README; `make package` builds the ZIP without `node_modules`, `.venv`, `.next`, `database/data`, `.env`, keys or `.git`.
* **Manual (cannot be automated):** record the 3–4 minute video; write the ten answers by hand and scan them; upload ZIP, video and PDF; open each link in a private window to confirm no access request; submit.

---

## 13. Testing and quality gates

### 13.1 Rules

* Tests live in `backend/tests/` only. API-level tests as different users are allowed and preferred; the fixture `as_user("nisha")` signs in and returns a client. Every test starts from a fresh `reset`.
* **Write tests first** for `authorize`, `text_merge`, `merge_base`, extraction, comment re-anchoring and the decision logic of `deliver_reply`.
* **Canary check:** `ARAVALI-PRIVATE-7421` and `MALABAR-PRIVATE-3902` must never appear in any denied response, header, error, search result or captured log line.
* Test names follow `architecture.md` §13.2. Never edit a test to make it pass.
* **Parity rule:** the access and denial tests run against the seeded cases **and** against firms, users and cases created through the API inside the test, to prove nothing depends on the seed.
* No frontend test framework is added unless every backend test already passes and time remains.

### 13.2 Gates before every commit

```text
backend:   ruff check .   &&   pytest -q
frontend:  npx tsc --noEmit   &&   npm run lint   &&   npm run build   &&   npx knip
repo:      tidy pass (§4.4) — files vs manifest, size limits, no debug output, no commented-out code
```

### 13.3 Phase report (what to say when a phase ends)

1. What works now, in one paragraph a non-engineer could follow.
2. Test counts and gate results.
3. Files added, compared with the manifest, and any "Manifest changes" entries.
4. What was deliberately left and why.
5. The next phase.

---

## 14. Time-boxed delivery tiers

**Check the clock first.** The deadline is **23 Dec 2026, 11:00 AM IST**. Estimates below assume an AI IDE does most of the typing and you review the security-critical code. If less than about 24 hours remain, **do not attempt everything**: ship Tier 1 and part of Tier 2 well rather than five half-working tasks, and say so honestly in the README.

| Tier | Contains | Rough effort |
|---|---|---|
| **1: credible core** | Phases 0, 1, 2 and the comments + review table half of 3; a **reduced** landing page (nav, hero redline, demo accounts, footer) | 10–12 h |
| **2: collaboration and merge** | Phase 4 (live editing, conflicts, recovery) and Phase 5 (branch, review, bound approval, atomic merge) | 8–10 h |
| **3: AI and finish** | Phase 6, the full landing page, full polish pass | 4–6 h |
| **Reserved, never cut** | README, video, handwritten answers, ZIP, link check, submit. Plan **at least 3 hours** plus a 90-minute buffer | 3–4.5 h |

Firm, case and people creation is part of Phase 1, so it sits in Tier 1. Only the optional firm self-registration page may be cut first.

Rules when time is short:

1. **Never cut** the tests for permissions, idempotency, approval binding and merge atomicity. The reviewers probe exactly these.
2. Cut in this order: landing page extras, word-level auto-merge inside a block, passage-level comment anchors, PDF highlighting, diff word highlighting, drag-and-drop, everything optional.
3. A feature that is partly built goes into the README's unfinished list with one honest sentence. Do not leave a button on screen that does nothing.

---

## 15. Prompts for the AI IDE

### 15.1 Master prompt (paste once, at the start)

```text
You are building the Workspace Developer Assignment product: a Next.js frontend, a FastAPI backend and a SQLite database, in three separate top-level folders: frontend/, backend/, database/.

BEFORE WRITING ANY CODE
1. Read completely, in this order: docs/ORG_README.md (the organisation's instructions); every file in database/seed/sample_data/ (and the assignment PDF if it is in docs/ or sample_data/); docs/BUILD_GUIDE.md; docs/architecture.md.
2. Create docs/PROGRESS.md from the template in BUILD_GUIDE section 4.6. Fill "Requirement trace" with every must / should / never / number / deadline sentence from the organisation README, and "Decisions" with every conflict between the documents. Precedence: organisation README, then BUILD_GUIDE, then architecture.md.
3. Reply with a ten-line summary of what you will build and anything you could not resolve. Then start Phase 0. Do not wait for approval unless something blocks you.

HOW TO WORK
- Follow BUILD_GUIDE section 12 one phase at a time. Do not start a phase until the previous one meets its exit criteria.
- Repository rules (BUILD_GUIDE section 4) are strict: only the folders frontend/, backend/, database/ and docs/; create only files listed in the approved manifest; any other file needs an entry under "Manifest changes" first; no dead code, no duplicate logic, no scratch files, no catch-all utils, respect the size limits.
- Write tests first for security-critical and pure-logic code (section 13). Never change a test to make it pass.
- Backend: permission decisions only in authorize(); every write through db.write_tx(); schema only in database/migrations; log ids and hashes, never document text; never hardcode seed names or ids in logic. The sample firms, people and cases are examples only: build full creation and assignment of firms, partners, editors, reviewers, clients and cases (BUILD_GUIDE section 5.4) and make the seed use those same service functions.
- Frontend: follow BUILD_GUIDE sections 9 to 11 exactly: the palette, type, layout, copy and component specs. It must look designed, not generated. Run the tells audit (9.3) and the quality gate (11.10) before finishing any frontend phase. The landing page is a separate area with its own layout.
- If frontend/ already contains code, audit it first and keep only what meets the guide; never keep two versions of a screen.

END OF EVERY PHASE
Run the tidy pass (4.4) and all gates (13.2), commit, update PROGRESS.md, and report in the format of section 13.3. Then stop and wait for "next phase".

Ask me a question only if you are blocked and the precedence rule cannot settle it.
```

### 15.2 Phase prompt (paste at the start of each phase)

```text
Start Phase <N> from BUILD_GUIDE section 12. Re-read that phase and the architecture.md sections it cites. Write the tests listed for the phase first and show them failing. Implement the database, backend and frontend parts in that order, run the gates (13.2), do the tidy pass (4.4), commit, update docs/PROGRESS.md, and give the phase report (13.3). Create only manifest files.
```

### 15.3 Tidy prompt (use whenever the repo feels messy)

```text
Audit the repository against BUILD_GUIDE section 4. List: files that are not in the approved manifest; unused files, exports, dependencies and CSS; duplicated logic; files over the size limits; debug output, TODOs and commented-out code; anything placed in the wrong top-level folder. Fix each item (delete, merge or move), re-run ruff, tsc, eslint, knip and pytest, and report what changed. Do not add new files.
```

### 15.4 Design review prompt (after each frontend phase)

```text
Review the pages built in this phase against BUILD_GUIDE sections 9 and 11. Go through section 9.3 line by line and list every "tell" you find (default palette, identical card grids, eyebrow labels, arrows on buttons, gradient or glow, single-word accents, filler copy, uniform radius or shadow, decorative motion). Check copy against 9.7, tokens against 9.4 and components against 9.5. Fix every finding, then run the quality gate in 11.10 at 375, 768, 1280 and 1536 px and report what you changed. Remove one decorative element per page.
```

---

## 16. Appendices

### A. Makefile targets

| Target | Does |
|---|---|
| `make setup` | Create `backend/.venv`, install backend with dev extras, `npm install` in `frontend/`, copy `.env.example` into `backend/.env` and `frontend/.env.local` if missing |
| `make reset` | Delete runtime data, apply migrations, seed (the same command the README documents) |
| `make reset-demo` | `reset` plus `--with-demo-work` |
| `make backend` / `make frontend` | Run each dev server (`uvicorn` on :8000, `next dev` on :3000) |
| `make dev` | Run both (document the two-terminal alternative for Windows) |
| `make test` | `pytest -q` |
| `make lint` | `ruff check`, `tsc --noEmit`, `eslint`, `knip` |
| `make gen-api` | Regenerate `frontend/src/lib/api/schema.d.ts` from the running backend |
| `make package` | Build the submission ZIP excluding everything listed in §12 Phase 7 |

### B. Environment variables (`.env.example`)

| Variable | Default | Used by |
|---|---|---|
| `DATABASE_PATH` | `database/data/workspace.db` | backend |
| `BLOB_DIR` / `KEY_DIR` | `database/data/blobs` / `database/data/keys` | backend |
| `MASTER_KEY` | *(generated into `KEY_DIR` if empty)* | backend |
| `SESSION_TTL_HOURS` | `12` | backend |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | backend |
| `MAX_UPLOAD_MB` | `10` | backend |
| `DEV_TOOLS` | `0` (`1` for local demos and tests) | backend |
| `AI_PROVIDER` / `ALLOW_EXTERNAL_AI` | `demo` / `0` | backend |
| `NEXT_PUBLIC_WS_URL` | `ws://localhost:8000` | frontend |

### C. Dependencies

**Backend (`pyproject.toml`):** `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `pydantic`, `pydantic-settings`, `argon2-cffi`, `cryptography`, `python-docx`, `pdfplumber`, `python-multipart`, `structlog`. Dev: `pytest`, `httpx`, `ruff`.

**Frontend (`package.json`):** `next`, `react`, `react-dom`, `typescript`, `tailwindcss`, `@tailwindcss/postcss`, `@tanstack/react-query`, `openapi-fetch`, `@radix-ui/react-dialog|dropdown-menu|popover|tabs|tooltip|select|checkbox|switch`, `sonner`, `@tiptap/react`, `@tiptap/pm`, `@tiptap/starter-kit`, `@tiptap/extension-unique-id`, `react-pdf`, `lucide-react`, `clsx`, `tailwind-merge`, and the fonts `@fontsource/ibm-plex-sans`, `ibm-plex-serif`, `ibm-plex-mono`, `ibm-plex-sans-devanagari`, `noto-serif-devanagari`. Dev: `openapi-typescript`, `eslint`, `eslint-config-next`, `knip`.

If a package name is unavailable, choose the closest equivalent and note it in `docs/PROGRESS.md`. Do not add any dependency that is not listed without a "Decisions" entry.

### D. README checklist

The submission `README.md` follows `architecture.md` §15.1 (runtime versions, install, database setup, seed/reset, demo accounts, start commands, tests, latency number, demo AI mode, assumptions, unfinished work, reused libraries, AI assistance used) and adds:

* the three-folder structure and what each folder owns;
* the two-terminal start instructions for Windows;
* a note that migrations are rebuilt by `reset` (prototype rule);
* separate browser profiles are needed to sign in as two people at once.

Keep it factual and short. Unfinished work and limits are stated plainly.
