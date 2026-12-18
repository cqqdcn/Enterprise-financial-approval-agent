from __future__ import annotations

from app.db.database import connection


SCHEMA = r'''
CREATE TABLE IF NOT EXISTS employees (
  user_id TEXT PRIMARY KEY,
  tenant_id TEXT NOT NULL,
  name TEXT NOT NULL,
  employee_level TEXT NOT NULL,
  department_id TEXT NOT NULL,
  department_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS budgets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL,
  department_id TEXT NOT NULL,
  cost_center TEXT NOT NULL,
  total_amount REAL NOT NULL,
  used_amount REAL NOT NULL DEFAULT 0,
  UNIQUE(tenant_id, department_id, cost_center)
);

CREATE TABLE IF NOT EXISTS policies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL,
  policy_key TEXT NOT NULL,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  expense_type TEXT NOT NULL,
  version TEXT NOT NULL,
  effective_from TEXT NOT NULL,
  status TEXT NOT NULL,
  content TEXT NOT NULL,
  metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL,
  invoice_code TEXT NOT NULL,
  invoice_type TEXT NOT NULL,
  seller_name TEXT NOT NULL,
  buyer_name TEXT NOT NULL,
  amount REAL NOT NULL,
  tax_amount REAL,
  invoice_date TEXT NOT NULL,
  city TEXT,
  file_hash TEXT,
  source_file TEXT,
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_invoice_tenant_code
ON invoices(tenant_id, invoice_code);
CREATE INDEX IF NOT EXISTS idx_invoice_hash
ON invoices(tenant_id, file_hash);

CREATE TABLE IF NOT EXISTS expenses (
  id TEXT PRIMARY KEY,
  tenant_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  department_id TEXT NOT NULL,
  department_name TEXT NOT NULL,
  employee_level TEXT NOT NULL,
  expense_type TEXT NOT NULL,
  description TEXT NOT NULL,
  city TEXT,
  cost_center TEXT NOT NULL,
  total_amount REAL NOT NULL,
  invoice_json TEXT NOT NULL,
  missing_documents_json TEXT NOT NULL DEFAULT '[]',
  policy_results_json TEXT NOT NULL DEFAULT '[]',
  duplicate_risk INTEGER NOT NULL DEFAULT 0,
  budget_sufficient INTEGER NOT NULL DEFAULT 1,
  risk_level TEXT NOT NULL DEFAULT 'unknown',
  approval_chain_json TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL,
  external_finance_id TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS approval_records (
  id TEXT PRIMARY KEY,
  expense_id TEXT NOT NULL,
  approver_role TEXT NOT NULL,
  sequence_no INTEGER NOT NULL,
  status TEXT NOT NULL,
  approver_user_id TEXT,
  comment TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(expense_id) REFERENCES expenses(id)
);

CREATE TABLE IF NOT EXISTS finance_submissions (
  id TEXT PRIMARY KEY,
  expense_id TEXT NOT NULL,
  idempotency_key TEXT NOT NULL UNIQUE,
  external_id TEXT,
  status TEXT NOT NULL,
  response_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  trace_id TEXT NOT NULL,
  expense_id TEXT NOT NULL,
  tenant_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  status TEXT NOT NULL,
  current_step TEXT,
  payload_json TEXT NOT NULL DEFAULT '{}',
  result_json TEXT NOT NULL DEFAULT '{}',
  error TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS task_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS trace_steps (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  trace_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  node TEXT NOT NULL,
  status TEXT NOT NULL,
  latency_ms INTEGER NOT NULL,
  input_json TEXT NOT NULL DEFAULT '{}',
  output_json TEXT NOT NULL DEFAULT '{}',
  error TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  trace_id TEXT NOT NULL,
  expense_id TEXT,
  user_id TEXT NOT NULL,
  action TEXT NOT NULL,
  rule_version TEXT,
  detail_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bad_cases (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  trace_id TEXT,
  expense_id TEXT,
  query_text TEXT NOT NULL,
  error_type TEXT NOT NULL,
  root_cause TEXT,
  expected_result_json TEXT NOT NULL DEFAULT '{}',
  fixed INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
'''


def init_schema() -> None:
    with connection() as conn:
        conn.executescript(SCHEMA)
