-- Collaboration: idempotent edit ops, live-edit conflicts, anchored comments.

CREATE TABLE edit_ops (
  id                 TEXT PRIMARY KEY,
  branch_id          TEXT NOT NULL REFERENCES branches(id),
  op_id              TEXT NOT NULL,
  client_id          TEXT,
  user_id            TEXT REFERENCES users(id),
  base_revision_id   TEXT,
  result_revision_id TEXT,
  outcome            TEXT NOT NULL CHECK (outcome IN ('applied','merged','conflict','rejected')),
  reject_reason      TEXT,
  payload_hash       TEXT NOT NULL,
  created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (branch_id, op_id)
);

CREATE TABLE conflicts (
  id                   TEXT PRIMARY KEY,
  branch_id            TEXT NOT NULL REFERENCES branches(id),
  block_id             TEXT NOT NULL,
  base_text            TEXT,
  server_text          TEXT,
  client_text          TEXT,
  client_user_id       TEXT REFERENCES users(id),
  status               TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
  resolved_by          TEXT REFERENCES users(id),
  resolution_text      TEXT,
  reason               TEXT,
  resolved_revision_id TEXT REFERENCES revisions(id),
  created_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  resolved_at          TEXT
);

CREATE TABLE comments (
  id                   TEXT PRIMARY KEY,
  case_id              TEXT NOT NULL REFERENCES cases(id),
  document_id          TEXT NOT NULL REFERENCES documents(id),
  branch_id            TEXT NOT NULL REFERENCES branches(id),
  anchor_block_id      TEXT NOT NULL,
  anchor_start         INTEGER,
  anchor_end           INTEGER,
  anchor_quote         TEXT NOT NULL,
  anchor_prefix        TEXT,
  anchor_suffix        TEXT,
  created_revision_id  TEXT REFERENCES revisions(id),
  location_status      TEXT NOT NULL DEFAULT 'ok'
                       CHECK (location_status IN ('ok','moved','text_changed','unresolved')),
  author_id            TEXT REFERENCES users(id),
  body                 TEXT NOT NULL,
  status               TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved')),
  parent_id            TEXT REFERENCES comments(id),
  created_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_edit_ops_branch ON edit_ops(branch_id, created_at);
CREATE INDEX idx_conflicts_branch ON conflicts(branch_id, status);
CREATE INDEX idx_comments_document_branch ON comments(document_id, branch_id);
CREATE INDEX idx_comments_case ON comments(case_id);
CREATE INDEX idx_comments_anchor ON comments(anchor_block_id);
