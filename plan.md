# Clauseboard — development plan and progress tracker

Single source of truth for build progress. Read alongside `docs/BUILD_GUIDE.md` and
`docs/architecture.md` (copies of the two supplied documents, kept under their canonical
names). Precedence applied: user's build instructions > organisation README (absent,
see D1) > BUILD_GUIDE > architecture.md.

Product: a local, multi-user legal workspace. Next.js frontend, FastAPI backend,
SQLite database, three top-level folders (`frontend/`, `backend/`, `database/`).
Roles: Partner (registers the firm, highest access), Editor (invited by the partner),
Invited Reviewer (read/comment only). Case-level isolation is enforced server-side in
one `authorize()` choke point; the UI only reflects what the server already allows.

## Decisions

| # | Conflict or gap | Resolution |
|---|---|---|
| D1 | `docs/ORG_README.md` and the seed pack (`database/seed/sample_data/` with nine source files) referenced by both documents are **not present** in the workspace | Requirements are taken from BUILD_GUIDE + architecture.md (they embed the org README's rules). The sample pack is synthesised to the documents' specification (names, emails, cases, canaries `ARAVALI-PRIVATE-7421` / `MALABAR-PRIVATE-3902`, the exact Hindi line, clause numbering) and committed under `database/seed/sample_data/`; hashes in `source_manifest.json` are computed from the synthesised files. Recorded honestly in the README. |
| D2 | BUILD_GUIDE mandates IBM Plex families; the user's instructions mandate **Instrument Serif (italic)** as hero font and **Google Sans** as secondary | User instruction wins. Hero/display: Instrument Serif (italic). UI/body: font stack `"Google Sans", "Instrument Sans", system-ui` — Google Sans is proprietary and not redistributable, so Instrument Sans is self-hosted via `@fontsource` as the offline-safe fallback and the stack prefers Google Sans where installed. Devanagari serif (Noto Serif Devanagari) still backs Hindi document text. |
| D3 | BUILD_GUIDE specifies 4 px control radius; user's instructions mandate **pill-shaped / rounded buttons** | User instruction wins: primary and secondary buttons are pill-shaped (`999px`); chips keep a small radius; dialogs/drawers 12 px. Radius hierarchy is still tokenised in `globals.css`. |
| D4 | User's instructions require a subtle grid-like background texture | Implemented as a faint hairline grid on the `paper` background (CSS gradients, no images), consistent with the "no blobs/gradients washes" rule (it is a pattern, not a colour gradient). |
| D5 | BUILD_GUIDE asks for `docs/PROGRESS.md`; the user's instructions ask for `plan.md` | This file is both: requirement trace, decisions, manifest changes, phase log and unfinished list live here. |
| D6 | Supplied documents sit at the repo root as `BUILD_GUIDE.md` and `architecture (1).md` | Copied verbatim into `docs/BUILD_GUIDE.md` and `docs/architecture.md`; the root copies stay untouched. |
| D7 | Frontend types must come from the generated OpenAPI schema, but Phase 0 needs a working login before a running backend can be scraped | Phase 0 ships a thin typed client in `lib/api/client.ts` with locally declared auth/me shapes only; `npm run gen:api` replaces the general shapes from Phase 1 onward. Tracked as pending debt under Phase 1. |
| D8 | Tests named in the architecture test matrix arrive with their phases | Only the Phase 0 subset exists today; the matrix below is the checklist for later phases. |

## Tech stack

- **Frontend:** Next.js (App Router, TypeScript), Tailwind CSS v4 (CSS-first tokens),
  TanStack Query, Radix primitives (added as needed), self-hosted fonts. UI talks to the
  backend only over HTTP/WebSocket through `/api` rewrites.
- **Backend:** Python 3.11, FastAPI (sync routes), Pydantic v2 + pydantic-settings,
  SQLAlchemy 2 Core only (no ORM models), argon2-cffi, cryptography, python-docx,
  pdfplumber, structlog, pytest/httpx, ruff.
- **Database:** SQLite (WAL, `synchronous=FULL`, `foreign_keys=ON`, `busy_timeout=5000`),
  schema only in `database/migrations/*.sql`, applied by `backend/app/db/migrate.py`.
  One shared local instance for all simultaneous browser sessions (multi-user sync).

## Phases (BUILD_GUIDE §12)

- [x] **Phase 0 — Foundation and design system.** Identity schema, sessions, `authorize()`
      matrix, login/logout/me + register-firm, CLI seed/reset, pytest fixtures, design
      tokens and UI primitives, login (role selector), register page, app shell,
      role dashboards (first cut), middleware, not-found.
- [x] **Phase 1 — Workspace and access (Task 1).** Files schema + audit/search, crypto,
      firm/case/access/files/search/audit/dashboard services and routers, synthesized
      source pack import (01–06, 08, 09; 07 held back), folders/upload/preview/download,
      FTS5 search, revocation, invitations, dashboards, case area UI, People page.
      Completed: seed imports 8 source files (encrypted, parsed, indexed); all case/firm
      endpoints; preview drawer (PDF iframe + DOCX block render); dashboards wired to
      `GET /dashboard`; 41 backend tests green.
- [x] **Phase 2 — Documents, revisions, editor, Word files (Task 2a).** DOCX import/export,
      immutable revisions, REST/WS edits, block editor, source pane, history/diff/restore,
      export, branches tab. Tests: `test_documents.py`.
- [x] **Phase 3 — Evidence and comments (Task 2b).** Anchored comments with re-anchoring,
      extraction, findings table, corrections, confirm, source replacement + references,
      source viewer. Tests: `test_evidence.py`.
- [x] **Phase 4 — Real-time editing and recovery (Task 3).** Hub + WS endpoint, outbox,
      sync status, presence, conflict card, revocation, dev simulate-conflict, latency
      script (median 6.7 ms, p95 11.0 ms). Tests: `test_realtime.py`.
- [x] **Phase 5 — Branches, review, merge (Task 4).** Three-way merge, previews, bound
      approvals, stale supersede, transactional merge, invariants, review UI, stamp.
      Tests: `test_review_merge.py`.
- [x] **Phase 6 — AI suggestions (Task 5).** Demo provider, eight scenarios, attempt
      identity, stale/context/access checks, accept/reject/undo/cancel/retry, context CRUD,
      AI panel, context page. Tests: `test_ai.py`.
- [x] **Phase 7 — Landing page, polish, connected check, packaging.** Full landing page,
      `/dev`, connected check (5 steps pass), README, tidy pass, all gates clean.
      Remaining honest gaps are listed under Unfinished / known limits.

## Component checklist

**Database migrations:** 0001_identity ✔ (firms, clients, cases, users, firm_memberships,
case_memberships, invitations, sessions) · 0002_files · 0003_documents ·
0004_collaboration · 0005_evidence · 0006_review · 0007_ai · 0008_audit_search ·
0009_invitation_tokens.

**Backend modules (manifest §4.2):** core/config|logging|errors ✔ · db/connection|migrate ✔ ·
security/passwords|sessions|permissions|authorize ✔ · api/deps ✔ · routers/auth ✔ ·
routers/dev (demo-accounts subset) ✔ · schemas/common|auth ✔ · services/firm|cases|access|audit ✔ (Phase 0 subset) ·
remaining services, routers, realtime, ai_providers pending with their phases.

**Frontend:** tokens + fonts ✔ · ui primitives (Phase 0 subset: button, input, field, chip,
banner, avatar, toaster, skeleton, empty-state, table, tabs, dialog) ✔ · brand/logo ✔ ·
shell (app-shell, side-nav, top-bar, user-menu) ✔ · auth (login with role selector,
register firm) ✔ · middleware, session-provider, use-can ✔ · dashboard role redirect +
three role dashboards (first cut) ✔ · remaining components/pages pending with phases.

## Requirement trace (live subset; full matrix grows per phase)

| Requirement | Phase | Status |
|---|---|---|
| Partner registers a firm and automatically becomes Partner | 0 | Done (API + `/register`) |
| Login / Register Your Firm are the two auth entry points | 0 | Done |
| Editors and reviewers cannot self-register; only partner-controlled invitations | 1 | Done |
| Roles partner/editor/invited reviewer with the §6.1 matrix | 0 | Done (matrix + unit tests) |
| Permission decisions in one server-side `authorize()` reading live memberships | 0 | Done |
| Non-members get 404 identical to a missing object; members without an action get 403 | 0 | Done (service layer + tests) |
| Case isolation by membership, never by firm breadth | 1 | API surface pending |
| Revocation applies to open tabs, old sessions, reconnects | 1/4 | Done |
| Files encrypted at rest (AES-GCM envelope, AAD-bound) | 1 | Done |
| Case-scoped search joined to membership in one statement | 1 | Done |
| Multiple simultaneous browser sessions share one backend + database | 0 | Done (single SQLite instance, cookie sessions) |
| Immutable revisions, block ids, version-checked edits | 2 | Done |
| "Saved" only after backend commit; retries apply once | 2/4 | Done |
| Branches, bound approvals, atomic merge | 5 | Done |
| AI lifecycle with staleness checks, demo provider | 6 | Done |
| Logs and errors never carry document text or secrets | 0 | Done (redaction filter + uniform errors) |

## Test matrix (names per architecture §13.2; status)

All green: 76 tests pass. Coverage includes login/logout, register-firm, permission
matrix, allowed reads, denied reads by ID/preview/search with canaries, invitations
(single use, expiry), role ceiling, last-partner rule, deactivation/revocation, fresh-team
parity, upload/encryption/AAD, PDF/DOCX parsing, DOCX Hindi round-trip, immutable
revisions + restore, idempotent edits, stale op conflict, comments/re-anchoring,
extraction unknown-not-zero, correction provenance, v2 reference report, live WS
handshake/presence/edit, offline conflict both orders, third user different block,
retry/restart applies once, revoked offline edit not saved, review/merge suite
(conflict + move/delete, remerge base, stale approval both causes, double approve/merge,
crash atomic), all eight AI scenarios + accept is normal revision, log redaction.
Frontend gates: `tsc --noEmit`, `eslint`, `next build`, `knip` clean. Connected Check
script passes all five steps.

## Manifest changes

- Root `plan.md` (D5) and `docs/` copies of the supplied documents (D6).
- `backend/app/api/routers/dev.py` pulled forward from Phase 1: the login screen's demo
  accounts list is served by `GET /dev/demo-accounts` and the page is part of Phase 0.
- `backend/app/api/routers/cases.py` + `schemas/cases.py` pulled forward from Phase 1:
  the three dashboards and the Cases page need `GET /cases` today; writes arrive later.
- Frontend `register` page and `(app)/cases` page pulled forward from Phase 1: the user's
  instructions require "Register Your Firm" as a primary auth entry point now, and the
  shell's Cases link must resolve to a real membership-scoped list.
- `frontend/src/app/providers.tsx` hosts the QueryClient + SessionProvider composition
  (root layout stays a server component); it is the app-level provider file.
- Frontend `eslint.config.mjs`, `postcss.config.mjs`, `tsconfig.json`, `next.config.ts`
  and `public/icon.svg` are the manifest's config/static files. Dev-local `backend/.env`
  and `frontend/.env.local` are gitignored copies of `.env.example` (DEV_TOOLS=1 locally).
- UI primitives not yet needed by a shipped screen are deferred to the phase that first
  uses them, to honour the anti-sprawl gate.
- `frontend/src/components/editor/document-sheet.tsx` split from `document-editor.tsx`
  to keep both React components under the 200-line limit.
- Removed the unused `frontend/src/components/ui/dropdown-menu.tsx` and its
  dependencies (`@radix-ui/react-dropdown-menu`, `openapi-fetch`); added `postcss` as a
  dev dependency (listed by `postcss.config.mjs`); fixed `eslint.config.mjs` global
  ignores so `.next/**` is skipped; removed the unused `knip` ignore block.
- `frontend/src/components/cases/review-list.tsx` is in the manifest; used by Reviews.
- `backend/scripts/connected_check.py` and `backend/scripts/measure_latency.py` are the
  manifest scripts. `database/seed/sample_data/ai_cases.json` is the synthesised demo
  scenario pack (recorded under D1).
- `plan_phase_two_to_seven_plan_buffy.md` is the separate Phase 2–7 plan the user asked
  for; it lives at the repository root beside `plan.md`.
- `frontend/src/components/cases/invite-reviewer-dialog.tsx` already existed from
  Phase 1; it is used by the Team page.
- Extra backend files beyond the manifest tree are only `__init__.py` package markers under
  new packages (`realtime/`, `ai_providers/`).
- `database/migrations/0009_invitation_tokens.sql` adds `invitations.token_enc` so a
  pending invitation link can be shown again (encrypted with the master key).
- `frontend/src/components/editor/notes-panel.tsx` splits the margin notes panel out
  of `document-editor.tsx`; `editor-aside.tsx` hosts the notes and AI column so the
  editor stays under the file-size limit.
- `frontend/src/components/auth/auth-visual.tsx` is the shared colored panel for the
  login and register pages.
- `frontend/src/components/dashboard/dashboard-hero.tsx` holds the shared dashboard
  tones, hero and stat card; `dashboard-ui.tsx` holds the case card, quick link and
  info card.
- `frontend/src/components/marketing/feature-grid.tsx`, `cta-band.tsx` and
  `section-intro.tsx` are the new landing-page building blocks.

## Phase log

- **Phase 0 (done):** identity schema + sessions + permission matrix + authorize choke
  point; login/logout/me/register-firm plus case list/detail reads gated by live
  membership checks; CLI `init-db|seed|reset` seeding the synthesized identity pack
  through the same service functions the API uses; pytest fixtures (`as_user`) and the
  Phase 0 tests (18 passing; `ruff check` clean); frontend skeleton with the D2/D3/D4
  design system, login with role selector and demo accounts, register-firm page, app
  shell with side nav/top bar/user menu, role redirect plus three role dashboards, a
  Cases page, middleware redirects and the uniform not-found screen. Gates: `tsc`,
  `eslint`, `next build`, `knip` all clean after wiring `useCan` into the Cases page.
  Live smoke test against uvicorn: partner/editor logins return the right firm role and
  case ids; a foreign case read returns the uniform not-found body. Deliberately left
  for later phases: everything listed as pending above, plus the synthesized source-file
  pack (nine files incl. the Hindi note and the held-back v2) that Phase 1 imports.

## Unfinished / known limits

- Organisation README and original sample pack absent (D1); pack synthesized.
- Frontend uses the hand-written typed client; generated `schema.d.ts` is not checked in
  (D7 remained).
- Editor uses per-block serif textareas, not TipTap; no rich-text formatting toolbar.
- Dashboards are first-cut summaries, not the full §11.4 widget set.
- `merge_previews.status` is the only mutable column (content columns stay protected).
- PDF highlighting and full visual/responsive browser review were not done.
- No automated frontend browser tests.
- Full README details, measured latency and connected check are in `README.md`.
