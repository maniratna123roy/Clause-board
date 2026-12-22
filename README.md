# Clauseboard

A local prototype of a legal-team document workspace. Law firms keep private cases,
draft and edit agreements together, link comments and review-table values to their source
sentences, compare branches, approve exact versions, merge in one transaction, and ask
for AI suggestions that do nothing until a person accepts them.

Three folders: `frontend/` (Next.js 15, React 19, Tailwind v4), `backend/` (Python 3.11,
FastAPI, SQLAlchemy Core), `database/` (SQL migrations and seed data only). Data is a
single local SQLite file (WAL, `synchronous=FULL`, foreign keys on).

## Requirements and setup

- Python 3.11+ and Node 20+ (tested on Windows 10/11, Python 3.11.9, Node 20).
- Everything runs locally. No paid keys or cloud services are needed.
- There is no separate database server. The database is a single local SQLite file
  (`database/data/workspace.db`). The `reset` command below creates it, applies all
  migrations and seeds the demo data.

### Quick start (Windows PowerShell) - copy and paste, one block at a time

Prerequisite check (run once):

```powershell
python --version        # must be 3.11.x
node --version          # must be v20.x or newer
npm --version
```

Step 1 - install backend dependencies (from the repository root):

```powershell
cd "C:\path\to\clauseboard"
python -m pip install -e backend
```

(Optional, recommended) use a virtual environment instead of the global Python:

```powershell
cd "C:\path\to\clauseboard"
python -m venv backend\.venv
backend\.venv\Scripts\pip install -e backend
```

Step 2 - install frontend dependencies:

```powershell
cd "C:\path\to\clauseboard\frontend"
npm install
cd ..
```

Step 3 - create the environment files (copy the template once):

```powershell
cd "C:\path\to\clauseboard"
copy .env.example backend\.env
copy .env.example frontend\.env.local
```

Step 4 - create and seed the database (this is the "database server" setup; SQLite is
file-based, no daemon to start):

```powershell
cd "C:\path\to\clauseboard\backend"
python -m app.cli reset
```

This prints the demo account emails and passwords. Re-run it any time to wipe and
re-seed the data. To keep extra demo branches, use `python -m app.cli reset --with-demo-work`.

Step 5 - start the backend server (Terminal 1, leave it running):

```powershell
cd "C:\path\to\clauseboard\backend"
python -m uvicorn app.main:app --port 8000
```

If you used the virtual environment, replace `python -m uvicorn` with
`..\backend\.venv\Scripts\uvicorn` (or run from inside `backend/` with
`..\.venv\Scripts\python -m uvicorn app.main:app --port 8000`).

Step 6 - start the frontend server (Terminal 2, leave it running):

```powershell
cd "C:\path\to\clauseboard\frontend"
npm run dev
```

Step 7 - open the app:

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs

### If port 8000 is already in use

Pick another port and point the frontend at it:

```powershell
# Terminal 1 (backend)
cd "C:\path\to\clauseboard\backend"
python -m uvicorn app.main:app --port 8001

# Terminal 2 (frontend)
cd "C:\path\to\clauseboard\frontend"
$env:BACKEND_URL = "http://localhost:8001"
$env:NEXT_PUBLIC_WS_URL = "ws://localhost:8001"
npm run dev
```

`BACKEND_URL` sets the proxy target in `frontend/next.config.ts` (default
`http://localhost:8000`). `NEXT_PUBLIC_WS_URL` sets the WebSocket URL.

### Optional: separate commands reference

- Database only (create tables, no seed): `cd backend; python -m app.cli init-db`
- Seed only (assumes empty DB): `cd backend; python -m app.cli seed`
- Reset + demo branches: `cd backend; python -m app.cli reset --with-demo-work`
- Backend tests: `cd backend; python -m pytest -q`
- Backend lint: `cd backend; python -m ruff check .`
- Frontend typecheck: `cd frontend; npx tsc --noEmit`
- Frontend lint: `cd frontend; npm run lint`
- Frontend build: `cd frontend; npm run build`
- Frontend knip: `cd frontend; npx knip`

`make setup` / `make reset` / `make check` work if you have `make` installed (Git
Bash, MSYS2 or WSL); on a stock Windows PowerShell they are not available, so use
the commands above.

## Demo accounts

`python -m app.cli reset` prints these; while `DEV_TOOLS=1` the login page lists them.

| Name | Role | Firm | Email | Password |
|---|---|---|---|---|
| Maya Sen | Partner | Mehta & Rao Legal | maya@mehtarao.example | demo-maya-2481 |
| Arjun Rao | Editor | Mehta & Rao Legal | arjun@mehtarao.example | demo-arjun-3760 |
| Nisha Verma | Editor | Mehta & Rao Legal | nisha@mehtarao.example | demo-nisha-9415 |
| Kabir Shah | Invited reviewer (guest) | Mehta & Rao Legal | kabir@outside.example | demo-kabir-5572 |
| Leena Iyer | Partner | Iyer & Menon Associates | leena@iyermenon.example | demo-leena-6630 |

Seeded cases: Sahyadri acquisition (Mehta & Rao; Maya, Arjun, Nisha, Kabir; two draft
documents), Aravali Pharma licence (Mehta & Rao; Maya, Nisha only), Malabar Foods
distribution (Iyer & Menon; Leena only). Anyone can register a new firm, add clients,
people and cases, and assign members inside that firm.

## Run the tests and checks

```powershell
cd backend
python -m ruff check .
python -m pytest -q            # 76 tests, isolated temporary database per session
```

```powershell
cd frontend
npx tsc --noEmit
npm run lint
npm run build
npx knip
```

All gates pass. Tests use their own temporary database and never touch runtime data.
`make check` runs all frontend and backend gates in one command. `make connected-check`
runs the five-step check; `make measure-latency` runs the latency script against a
running backend on port 8000.

## Connected Check and latency

```powershell
cd backend
python scripts/connected_check.py   # starts a temporary backend on port 8765, temp DB
```

It runs the five-step sequence: (1) two live WebSocket editors, presence and case
isolation; (2) two branches, different edits and a reviewer comment; (3) review, preview,
resolve, approve, late edit makes the approval stale, merge rejected, new approval merges
with two parents; (4) a held AI reply becomes stale after an edit and is discarded visibly,
and a removed user's offline edit is rejected and audited; (5) a crash injected just
before a merge commit leaves nothing, then a clean merge succeeds and invariants hold.

Latency measurement (backend must be running on port 8000, after `reset`):

```powershell
cd backend
python scripts/measure_latency.py
```

Measured on this machine (Zebronics laptop, Windows 10.0.26300, Python 3.11.9):
two authenticated WebSocket clients on the same document branch, one machine; Arjun
sends 50 edits and timestamps with `time.perf_counter()` just before send; Nisha stamps
on receipt of the matching `remote_op`. Result: **median 6.7 ms, p95 11.0 ms**.
`BASE_URL` / `WS_URL` environment variables can point the script at another local port.

## What is implemented

- **Access and cases:** firm registration, invitations, clients, cases, role ceiling,
  last-partner rule, live membership checks through one server-side `authorize()` /
  `authorize_firm()`, identical `404` for missing and forbidden objects, revocation
  applied on the next request and to open WebSockets (close code 4403), canary strings
  never appear in denied responses, encrypted source files at rest (AES-GCM envelope,
  AAD-bound), case-scoped FTS5 search, audit log (append-only).
- **Documents and evidence:** DOCX import/export (headings, lists, bold/italic, Hindi
  text in NFC, import warnings, `Approved` / `UNAPPROVED DRAFT` only in the exported
  header), immutable block snapshots with stable block ids, idempotent version-checked
  edits through WebSocket or REST, comments anchored by block id + quote (anchored /
  moved / text changed / unresolved), rule-based extraction with `unknown` never shown
  as zero, provenance rows, lawyer corrections (labelled not partner approval), partner
  confirmation, source replacement with a reference report.
- **Real-time:** rooms, presence, localStorage outbox keyed by user/document/branch with
  the same `op_id` on retry, retry applies once, conflicts keep base/server/client text in
  both arrival orders, inline conflict card with required reason, access-removed banner
  with count of unsent changes, dev route to simulate a conflict.
- **Review and merge:** three-way clause merge, conflict types text / delete-modify /
  order, move and delete handled, immutable previews, required resolution reason,
  approval bound to base/source/target revisions and combined text hash, stale approval
  superseded on branch change or result change, partner-only approve/merge, single
  transaction merge with two-parent merge revision, merge record, comment rehoming,
  idempotent approve/merge, fault-injection crash test and invariant checker.
- **AI:** demo provider with the eight scenarios (normal, delayed, duplicate, cancelled,
  retry old reply, failed provider, context changed, access removed), attempt identity,
  replies that arrive after text/context/permission changes are stored but discarded and
  shown visibly, accept goes through ordinary `apply_edit`, reject, undo, cancel, retry,
  feedback, case context CRUD with versions, startup recovery for interrupted requests.
- **Frontend:** full landing page (`/`), the three role dashboards (first-cut
  versions), cases, team, documents, block editor with source pane, history/diff/restore,
  export, comments, conflict card, sync status, presence, AI panel, branches with
  revision graph, reviews list/detail with three-way table, conflict resolver, merge
  preview, approval stamp, findings table with corrections and reference report, source
  viewer, case context, dev tools page (`/dev`), and the single not-found screen.

## Honest limits and unfinished work

- The organisation's README and the original sample data pack were not supplied. The
  seed pack under `database/seed/sample_data/` is synthesised to the specification in
  `docs/architecture.md`, including the Hindi line and the eight AI scenarios.
- The editor edits each block as a plain serif textarea. Bold/italic marks survive
  import and export, but there is no rich-text formatting toolbar and no TipTap
  dependency; pasting creates plain text in the current block rather than new blocks.
- Diff views highlight whole changed blocks with word-level redline segments from the
  server; there is no free-form inline redline editing.
- Dashboards remain concise first-cut summaries (sentences, counts, alerts, activity).
  The full widget set described in BUILD_GUIDE §11.4 (approval queue tables, team panel
  with the consequence dialog, review board, reading desk detail) is not all built.
- Frontend types are a hand-written typed client in `src/lib/api/client.ts`; the
  generated `schema.d.ts` from `npm run gen:api` is not checked in.
- No automated frontend browser tests; the quality gate was typecheck, lint, build and
  knip. Some responsive/interaction details were not visually reviewed.
- `merge_previews` are immutable except for the `status` column, which moves from
  `current` to `superseded` when a newer preview is created. All content columns are
  protected by the trigger.
- Source file formats supported are `.docx` (parsed to blocks) and `.pdf` (preview and
  text where extractable). PDF sentence highlighting is not implemented.
- This is a local prototype. It is not hardened for production. Removing access cannot
  erase a file already downloaded or text already on someone's screen.

## Reused libraries and AI help

Backend: FastAPI, uvicorn, SQLAlchemy Core, Pydantic v2, pydantic-settings, argon2-cffi,
cryptography, python-docx, pdfplumber, python-multipart, structlog, httpx, pytest, ruff.
Frontend: Next.js, React, TanStack Query, Radix Dialog, lucide-react, clsx,
tailwind-merge, Tailwind CSS v4, @fontsource fonts, openapi-typescript (dev), knip (dev).
AI coding assistance was used to write code, tests and this README; the requirement
trace, decisions and manifest changes are tracked in `plan.md` and
`plan_phase_two_to_seven_plan_buffy.md`.

## Package

`make package` builds `clauseboard.zip` without `node_modules`, `.next`, `.venv`,
`database/data`, `.env`, keys, caches, `tmp` or `.git`.
