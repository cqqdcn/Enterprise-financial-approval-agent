from __future__ import annotations

import json
from pathlib import Path

from app.core.config import settings
from app.db import init_schema
from app.db.database import connection
from app.fixtures.mock_data import MOCK_BUDGETS, MOCK_EMPLOYEES, MOCK_INVOICES, MOCK_POLICIES


def seed() -> None:
    init_schema()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    with connection() as conn:
        # 先删子表，再删 expenses，避免外键约束失败。
        conn.execute('DELETE FROM approval_records')
        conn.execute('DELETE FROM finance_submissions')
        conn.execute('DELETE FROM task_events')
        conn.execute('DELETE FROM trace_steps')
        conn.execute('DELETE FROM audit_logs')
        conn.execute('DELETE FROM bad_cases')
        conn.execute('DELETE FROM tasks')
        conn.execute('DELETE FROM expenses')
        conn.execute('DELETE FROM invoices')
        conn.execute('DELETE FROM budgets')
        conn.execute('DELETE FROM policies')
        conn.execute('DELETE FROM employees')

        for item in MOCK_EMPLOYEES:
            conn.execute(
                'INSERT INTO employees(user_id,tenant_id,name,employee_level,department_id,department_name) VALUES(?,?,?,?,?,?)',
                (item['user_id'], item['tenant_id'], item['name'], item['employee_level'], item['department_id'], item['department_name']),
            )
        for item in MOCK_BUDGETS:
            conn.execute(
                'INSERT INTO budgets(tenant_id,department_id,cost_center,total_amount,used_amount) VALUES(?,?,?,?,?)',
                (item['tenant_id'], item['department_id'], item['cost_center'], item['total_amount'], item['used_amount']),
            )
        for item in MOCK_POLICIES:
            conn.execute(
                'INSERT INTO policies(tenant_id,policy_key,title,category,expense_type,version,effective_from,status,content,metadata_json) VALUES(?,?,?,?,?,?,?,?,?,?)',
                ('tenant-demo', item['policy_key'], item['title'], item['category'], item['expense_type'], item['version'], item['effective_from'], item['status'], item['content'], json.dumps(item['metadata'], ensure_ascii=False)),
            )

        # 预置一张已经报销过的招待发票，用于重复报销检测。
        dup = MOCK_INVOICES['duplicate_entertainment']
        conn.execute(
            'INSERT INTO invoices(tenant_id,invoice_code,invoice_type,seller_name,buyer_name,amount,tax_amount,invoice_date,city,file_hash,source_file,created_by) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
            ('tenant-demo', dup['invoice_code'], dup['invoice_type'], dup['seller_name'], dup['buyer_name'], dup['amount'], dup['tax_amount'], dup['invoice_date'], dup['city'], dup['file_hash'], dup['source_file'], 'u1001'),
        )

    print(f'Seed complete: {settings.database_path}')


if __name__ == '__main__':
    seed()
