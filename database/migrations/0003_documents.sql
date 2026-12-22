-- Documents: editable documents, branches, immutable revisions, revision parents.

CREATE TABLE documents (
  id                    TEXT PRIMARY KEY,
  case_id               TEXT NOT NULL REFERENCES cases(id),
  folder_id             TEXT          REFERENCES folders(id),
  title                 TEXT NOT NULL,
  origin_source_file_id TEXT          REFERENCES source_files(id),
  created_by            TEXT          REFERENCES users(id),
  created_at            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE branches (
  id                        TEXT PRIMARY KEY,
  document_id               TEXT NOT NULL REFERENCES documents(id),
  name                      TEXT NOT NULL,
  head_revision_id          TEXT,
  created_from_revision_id  TEXT,
  created_by                TEXT REFERENCES users(id),
  created_at                TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (document_id, name)
);

CREATE TABLE revisions (
  id            TEXT PRIMARY KEY,
  document_id   TEXT NOT NULL REFERENCES documents(id),
  branch_id     TEXT NOT NULL REFERENCES branches(id),
  kind          TEXT NOT NULL CHECK (kind IN ('import','autosave','manual','merge','restore','ai')),
  author_id     TEXT REFERENCES users(id),
  note          TEXT,
  snapshot_json TEXT NOT NULL CHECK (json_valid(snapshot_json)),
  content_hash  TEXT NOT NULL,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE revision_parents (
  revision_id TEXT NOT NULL REFERENCES revisions(id),
  parent_id   TEXT NOT NULL REFERENCES revisions(id),
  ordinal     INTEGER NOT NULL CHECK (ordinal IN (0, 1)),
  PRIMARY KEY (revision_id, parent_id)
);

CREATE TRIGGER revisions_no_update BEFORE UPDATE ON revisions
BEGIN SELECT RAISE(ABORT, 'revisions are immutable'); END;

CREATE TRIGGER revisions_no_delete BEFORE DELETE ON revisions
BEGIN SELECT RAISE(ABORT, 'revisions are immutable'); END;

CREATE TRIGGER revision_parents_no_update BEFORE UPDATE ON revision_parents
BEGIN SELECT RAISE(ABORT, 'revision parents are immutable'); END;

CREATE TRIGGER revision_parents_no_delete BEFORE DELETE ON revision_parents
BEGIN SELECT RAISE(ABORT, 'revision parents are immutable'); END;

CREATE INDEX idx_documents_case ON documents(case_id);
CREATE INDEX idx_documents_folder ON documents(folder_id);
CREATE INDEX idx_branches_document ON branches(document_id);
CREATE INDEX idx_revisions_branch_created ON revisions(branch_id, created_at);
CREATE INDEX idx_revisions_document ON revisions(document_id);
CREATE INDEX idx_revision_parents_parent ON revision_parents(parent_id);
