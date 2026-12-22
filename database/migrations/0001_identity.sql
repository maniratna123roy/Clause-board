-- Identity: firms, clients, cases, users, memberships, invitations, sessions.

CREATE TABLE firms (
  id          TEXT PRIMARY KEY,
  name        TEXT NOT NULL,
  code_prefix TEXT NOT NULL DEFAULT 'CB',
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE users (
  id            TEXT PRIMARY KEY,
  email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
  name          TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE firm_memberships (
  id         TEXT PRIMARY KEY,
  user_id    TEXT NOT NULL REFERENCES users(id),
  firm_id    TEXT NOT NULL REFERENCES firms(id),
  role       TEXT NOT NULL CHECK (role IN ('partner','editor','guest')),
  status     TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','deactivated')),
  invited_by TEXT          REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (user_id, firm_id)
);

CREATE TABLE clients (
  id         TEXT PRIMARY KEY,
  firm_id    TEXT NOT NULL REFERENCES firms(id),
  name       TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (firm_id, name)
);

CREATE TABLE cases (
  id         TEXT PRIMARY KEY,
  firm_id    TEXT NOT NULL REFERENCES firms(id),
  client_id  TEXT NOT NULL REFERENCES clients(id),
  code       TEXT NOT NULL,
  name       TEXT NOT NULL,
  created_by TEXT NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (firm_id, code)
);

CREATE TABLE case_memberships (
  id          TEXT PRIMARY KEY,
  case_id     TEXT NOT NULL REFERENCES cases(id),
  user_id     TEXT NOT NULL REFERENCES users(id),
  role        TEXT NOT NULL CHECK (role IN ('partner','editor','reviewer')),
  status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','revoked')),
  granted_by  TEXT          REFERENCES users(id),
  revoked_at  TEXT,
  revoked_by  TEXT          REFERENCES users(id),
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  UNIQUE (case_id, user_id)
);

CREATE TABLE invitations (
  id          TEXT PRIMARY KEY,
  kind        TEXT NOT NULL CHECK (kind IN ('firm','case')),
  firm_id     TEXT          REFERENCES firms(id),
  case_id     TEXT          REFERENCES cases(id),
  email       TEXT NOT NULL,
  firm_role   TEXT CHECK (firm_role IN ('partner','editor','guest')),
  case_role   TEXT CHECK (case_role IN ('partner','editor','reviewer')),
  token_hash  TEXT NOT NULL UNIQUE,
  expires_at  TEXT NOT NULL,
  used_at     TEXT,
  used_by     TEXT          REFERENCES users(id),
  revoked_at  TEXT,
  created_by  TEXT          REFERENCES users(id),
  created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK ((kind = 'firm' AND case_id IS NULL AND firm_role IS NOT NULL)
      OR (kind = 'case' AND case_id IS NOT NULL AND case_role IS NOT NULL))
);

CREATE TABLE sessions (
  id         TEXT PRIMARY KEY,
  user_id    TEXT NOT NULL REFERENCES users(id),
  token_hash TEXT NOT NULL UNIQUE,
  expires_at TEXT NOT NULL,
  revoked_at TEXT,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX idx_firm_memberships_firm ON firm_memberships(firm_id);
CREATE INDEX idx_firm_memberships_user_status ON firm_memberships(user_id, status);
CREATE INDEX idx_clients_firm ON clients(firm_id);
CREATE INDEX idx_cases_firm ON cases(firm_id);
CREATE INDEX idx_cases_client ON cases(client_id);
CREATE INDEX idx_case_memberships_case ON case_memberships(case_id);
CREATE INDEX idx_case_memberships_user_status ON case_memberships(user_id, status);
CREATE INDEX idx_invitations_firm ON invitations(firm_id);
CREATE INDEX idx_invitations_case ON invitations(case_id);
CREATE INDEX idx_sessions_user ON sessions(user_id);
