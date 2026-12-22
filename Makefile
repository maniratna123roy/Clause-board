.PHONY: setup reset reset-demo backend frontend dev test lint check connected-check measure-latency gen-api package

setup:
	python -m venv backend/.venv
	backend/.venv/Scripts/pip install -e backend[dev] || backend/.venv/bin/pip install -e backend[dev]
	cd frontend && npm install
	cp -n .env.example backend/.env || true
	cp -n .env.example frontend/.env.local || true

reset:
	cd backend && python -m app.cli reset

reset-demo:
	cd backend && python -m app.cli reset --with-demo-work

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev:
	cd backend && python -m app.cli reset

test:
	cd backend && python -m pytest -q

lint:
	cd backend && python -m ruff check .
	cd frontend && npx tsc --noEmit && npm run lint

check: lint test
	cd frontend && npm run build && npx knip

connected-check:
	cd backend && python scripts/connected_check.py

measure-latency:
	cd backend && python scripts/measure_latency.py

gen-api:
	cd frontend && npm run gen:api

package:
	python - <<'PY'
import shutil, zipfile, os
skip = {"node_modules", ".next", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "data", "tmp", ".git", ".clauseboard-local"}
with zipfile.ZipFile("clauseboard.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            if f.endswith((".env", ".env.local", ".zip")) or f == "master.key":
                continue
            z.write(os.path.join(root, f), os.path.relpath(os.path.join(root, f), "."))
PY
