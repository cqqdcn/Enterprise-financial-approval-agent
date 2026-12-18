from __future__ import annotations

from app.db.database import fetch_one


def check_budget(tenant_id: str, department_id: str, cost_center: str, amount: float) -> dict:
    row = fetch_one(
        'SELECT * FROM budgets WHERE tenant_id=? AND department_id=? AND cost_center=?',
        (tenant_id, department_id, cost_center),
    )
    if not row:
        return {'found': False, 'remaining': 0.0, 'requested': amount, 'sufficient': False}
    remaining = float(row['total_amount']) - float(row['used_amount'])
    return {
        'found': True, 'total': float(row['total_amount']), 'used': float(row['used_amount']),
        'remaining': remaining, 'requested': amount, 'sufficient': remaining >= amount,
    }
