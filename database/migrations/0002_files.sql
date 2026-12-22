-- Files: folders, immutable source files, parsed source blocks.

CREATE TABLE folders (
  id         TEXT PRIMARY KEY,
  case_id    TEXT NOT NULL REFERENCES cases(id),
  parent_id  TEXT          REFERENCES folders(id),
  name       TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (case_id, parent_id, name)
);

CREATE TABLE source_files (
  id                TEXT PRIMARY KEY,
  case_id           TEXT NOT NULL REFERENCES cases(id),
  folder_id         TEXT          REFERENCES folders(id),
  logical_source_id TEXT NOT NULL,
  source_revision   INTEGER NOT NULL CHECK (source_revision > 0),
  replaces_id       TEXT          REFERENCES source_files(id),
  filename          TEXT NOT NULL,
  mime              TEXT NOT NULL CHECK (mime IN (
                    'application/pdf',
                    'application/vnd.openxmlformats-officedocument.wordprocessingml.document')),
  size              INTEGER NOT NULL CHECK (size > 0),
  sha256            TEXT NOT NULL,
  blob_path         TEXT NOT NULL,
  wrapped_dek       TEXT NOT NULL,
  nonce             TEXT NOT NULL,
  key_id            TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','superseded','archived')),
  import_warnings   TEXT,
  created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE source_blocks (
  id              TEXT PRIMARY KEY,
  source_file_id  TEXT NOT NULL REFERENCES source_files(id),
  idx             INTEGER NOT NULL,
  block_id        TEXT NOT NULL,
  page            INTEGER NOT NULL DEFAULT 1,
  type            TEXT NOT NULL CHECK (type IN ('heading','paragraph','list_item')),
  text            TEXT NOT NULL,
  created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (source_file_id, block_id)
);

CREATE TRIGGER source_files_content_immutable BEFORE UPDATE ON source_files
WHEN OLD.sha256 IS NOT NEW.sha256 OR OLD.blob_path IS NOT NEW.blob_path
  OR OLD.wrapped_dek IS NOT NEW.wrapped_dek OR OLD.nonce IS NOT NEW.nonce
  OR OLD.size IS NOT NEW.size
BEGIN SELECT RAISE(ABORT, 'source file content is immutable'); END;

CREATE TRIGGER source_files_no_delete BEFORE DELETE ON source_files
BEGIN SELECT RAISE(ABORT, 'source files are never deleted'); END;

CREATE TRIGGER source_blocks_immutable BEFORE UPDATE ON source_blocks
BEGIN SELECT RAISE(ABORT, 'source blocks are immutable'); END;

CREATE TRIGGER source_blocks_no_delete BEFORE DELETE ON source_blocks
BEGIN SELECT RAISE(ABORT, 'source blocks are immutable'); END;

CREATE INDEX idx_folders_case_parent ON folders(case_id, parent_id);
CREATE INDEX idx_source_files_case ON source_files(case_id);
CREATE INDEX idx_source_files_logical ON source_files(logical_source_id, source_revision);
CREATE INDEX idx_source_files_folder ON source_files(folder_id);
CREATE INDEX idx_source_blocks_file_idx ON source_blocks(source_file_id, idx);
