-- Evidence: findings with provenance. One row per value per provenance; never de-duplicated.

CREATE TABLE findings (
  id              TEXT PRIMARY KEY,
  case_id         TEXT NOT NULL REFERENCES cases(id),
  field_key       TEXT NOT NULL,
  origin          TEXT NOT NULL CHECK (origin IN ('extracted','demo_ai','lawyer_correction')),
  kind            TEXT NOT NULL CHECK (kind IN ('date','amount','days','unknown')),
  value_raw       TEXT NOT NULL,
  value_norm      TEXT NOT NULL,
  source_file_id  TEXT REFERENCES source_files(id),
  source_block_id TEXT,
  quote           TEXT,
  quote_start     INTEGER,
  quote_end       INTEGER,
  author_id       TEXT REFERENCES users(id),
  reason          TEXT,
  confirmed_by    TEXT REFERENCES users(id),
  created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_findings_case_field ON findings(case_id, field_key);
CREATE INDEX idx_findings_source_file ON findings(source_file_id);
