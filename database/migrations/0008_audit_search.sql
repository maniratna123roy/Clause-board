-- Audit trail (append-only) and the case-scoped FTS5 search index.

CREATE TABLE audit_log (
  id           TEXT PRIMARY KEY,
  ts           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  actor_id     TEXT          REFERENCES users(id),
  case_id      TEXT          REFERENCES cases(id),
  action       TEXT NOT NULL,
  object_type  TEXT,
  object_id    TEXT,
  revision_id  TEXT,
  meta_json     TEXT CHECK (meta_json IS NULL OR json_valid(meta_json))
);

CREATE TRIGGER audit_log_no_update BEFORE UPDATE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;

CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;

CREATE INDEX idx_audit_case_ts ON audit_log(case_id, ts);
CREATE INDEX idx_audit_actor_ts ON audit_log(actor_id, ts);
CREATE INDEX idx_audit_action ON audit_log(action);

CREATE VIRTUAL TABLE search_index USING fts5(
  case_id UNINDEXED,
  source_file_id UNINDEXED,
  title,
  body
);
