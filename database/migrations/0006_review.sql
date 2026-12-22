-- Review and merge: reviews, immutable previews, bound approvals, merge records, idempotency.

CREATE TABLE review_requests (
  id                 TEXT PRIMARY KEY,
  case_id            TEXT NOT NULL REFERENCES cases(id),
  document_id        TEXT NOT NULL REFERENCES documents(id),
  source_branch_id   TEXT NOT NULL REFERENCES branches(id),
  target_branch_id   TEXT NOT NULL REFERENCES branches(id),
  state              TEXT NOT NULL DEFAULT 'In Review'
                     CHECK (state IN ('Draft','In Review','Changes Requested','Approved','Merged')),
  requested_by       TEXT REFERENCES users(id),
  due_at             TEXT,
  merged_revision_id TEXT UNIQUE REFERENCES revisions(id),
  created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  updated_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE review_events (
  id         TEXT PRIMARY KEY,
  review_id  TEXT NOT NULL REFERENCES review_requests(id),
  actor_id   TEXT REFERENCES users(id),
  kind       TEXT NOT NULL,
  meta_json  TEXT CHECK (meta_json IS NULL OR json_valid(meta_json)),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE merge_previews (
  id               TEXT PRIMARY KEY,
  review_id        TEXT NOT NULL REFERENCES review_requests(id),
  preview_no       INTEGER NOT NULL,
  base_rev_id      TEXT NOT NULL REFERENCES revisions(id),
  source_rev_id    TEXT NOT NULL REFERENCES revisions(id),
  target_rev_id    TEXT NOT NULL REFERENCES revisions(id),
  result_snapshot  TEXT NOT NULL CHECK (json_valid(result_snapshot)),
  conflicts_json   TEXT NOT NULL CHECK (json_valid(conflicts_json)),
  resolutions_json TEXT CHECK (resolutions_json IS NULL OR json_valid(resolutions_json)),
  result_hash      TEXT NOT NULL,
  status           TEXT NOT NULL DEFAULT 'current' CHECK (status IN ('current','superseded')),
  created_by       TEXT REFERENCES users(id),
  created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE approvals (
  id                TEXT PRIMARY KEY,
  review_id         TEXT NOT NULL REFERENCES review_requests(id),
  preview_id        TEXT NOT NULL REFERENCES merge_previews(id),
  approver_id       TEXT REFERENCES users(id),
  base_rev_id       TEXT NOT NULL,
  source_rev_id     TEXT NOT NULL,
  target_rev_id     TEXT NOT NULL,
  result_hash       TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','superseded','consumed')),
  superseded_reason TEXT,
  created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE merge_records (
  id               TEXT PRIMARY KEY,
  review_id        TEXT NOT NULL UNIQUE REFERENCES review_requests(id),
  revision_id      TEXT NOT NULL REFERENCES revisions(id),
  approval_id      TEXT NOT NULL UNIQUE REFERENCES approvals(id),
  base_rev_id      TEXT NOT NULL,
  source_rev_id    TEXT NOT NULL,
  target_rev_id    TEXT NOT NULL,
  merged_by        TEXT REFERENCES users(id),
  resolutions_json TEXT CHECK (resolutions_json IS NULL OR json_valid(resolutions_json)),
  created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE idempotency_keys (
  key           TEXT NOT NULL,
  user_id       TEXT NOT NULL,
  route         TEXT NOT NULL,
  response_json TEXT NOT NULL CHECK (json_valid(response_json)),
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  PRIMARY KEY (key, user_id, route)
);

CREATE TRIGGER merge_previews_no_update BEFORE UPDATE ON merge_previews
WHEN NEW.id IS NOT OLD.id OR NEW.review_id IS NOT OLD.review_id
  OR NEW.preview_no IS NOT OLD.preview_no OR NEW.base_rev_id IS NOT OLD.base_rev_id
  OR NEW.source_rev_id IS NOT OLD.source_rev_id OR NEW.target_rev_id IS NOT OLD.target_rev_id
  OR NEW.result_snapshot IS NOT OLD.result_snapshot
  OR NEW.conflicts_json IS NOT OLD.conflicts_json
  OR NEW.resolutions_json IS NOT OLD.resolutions_json
  OR NEW.result_hash IS NOT OLD.result_hash
  OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
BEGIN SELECT RAISE(ABORT, 'merge previews are immutable'); END;

CREATE TRIGGER merge_previews_no_delete BEFORE DELETE ON merge_previews
BEGIN SELECT RAISE(ABORT, 'merge previews are immutable'); END;

CREATE INDEX idx_reviews_case ON review_requests(case_id, state);
CREATE INDEX idx_reviews_document ON review_requests(document_id);
CREATE INDEX idx_review_events_review ON review_events(review_id, created_at);
CREATE INDEX idx_previews_review ON merge_previews(review_id, preview_no);
CREATE INDEX idx_approvals_review ON approvals(review_id, status);
