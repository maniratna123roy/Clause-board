-- AI: case context items, requests, attempt identity, de-duplicated replies, feedback.

CREATE TABLE case_context_items (
  id              TEXT PRIMARY KEY,
  case_id         TEXT NOT NULL REFERENCES cases(id),
  body            TEXT NOT NULL,
  source_file_id  TEXT REFERENCES source_files(id),
  source_block_id TEXT,
  version         INTEGER NOT NULL DEFAULT 1,
  created_by      TEXT REFERENCES users(id),
  created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  deleted_at      TEXT
);

CREATE TABLE ai_requests (
  id                  TEXT PRIMARY KEY,
  case_id             TEXT NOT NULL REFERENCES cases(id),
  document_id         TEXT NOT NULL REFERENCES documents(id),
  branch_id           TEXT NOT NULL REFERENCES branches(id),
  user_id             TEXT REFERENCES users(id),
  input_revision_id   TEXT NOT NULL REFERENCES revisions(id),
  selection_json      TEXT NOT NULL CHECK (json_valid(selection_json)),
  instruction         TEXT NOT NULL,
  context_refs_json   TEXT NOT NULL CHECK (json_valid(context_refs_json)),
  status              TEXT NOT NULL DEFAULT 'queued'
                      CHECK (status IN ('queued','running','waiting_for_review','completed','failed','cancelled')),
  outcome             TEXT,
  current_attempt_id  TEXT,
  scenario            TEXT,
  error_code          TEXT,
  progress            TEXT,
  result_revision_id  TEXT REFERENCES revisions(id),
  created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE ai_attempts (
  id           TEXT PRIMARY KEY,
  request_id   TEXT NOT NULL REFERENCES ai_requests(id),
  attempt_no   INTEGER NOT NULL,
  attempt_uuid TEXT NOT NULL UNIQUE,
  status       TEXT NOT NULL DEFAULT 'running',
  created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (request_id, attempt_no)
);

CREATE TABLE ai_replies (
  id          TEXT PRIMARY KEY,
  reply_id    TEXT NOT NULL UNIQUE,
  request_id  TEXT NOT NULL REFERENCES ai_requests(id),
  attempt_id  TEXT,
  attempt_uuid TEXT,
  body        TEXT,
  disposition TEXT NOT NULL,
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE ai_feedback (
  id         TEXT PRIMARY KEY,
  request_id TEXT NOT NULL REFERENCES ai_requests(id),
  user_id    TEXT REFERENCES users(id),
  rating     TEXT NOT NULL,
  note       TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_context_case ON case_context_items(case_id);
CREATE INDEX idx_ai_requests_case ON ai_requests(case_id, status);
CREATE INDEX idx_ai_requests_branch ON ai_requests(branch_id);
CREATE INDEX idx_ai_attempts_request ON ai_attempts(request_id);
CREATE INDEX idx_ai_replies_request ON ai_replies(request_id);
