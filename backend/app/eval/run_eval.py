from __future__ import annotations

from app.fixtures.mock_data import MOCK_EXPENSE_CASES
from app.services.rules import build_approval_chain, check_policy, risk_level


def evaluate() -> list[dict]:
    cases = []
    for item in MOCK_EXPENSE_CASES:
        inv = item['invoice']
        policy = check_policy(item['expense_type'], inv['amount'], 'P6', item['city'])
        duplicate = item['case_key'] == 'duplicate_entertainment'
        budget_ok = item['case_key'] != 'training_budget_shortage'
        risk = risk_level(duplicate, budget_ok, policy, inv['amount'])
        chain = build_approval_chain(item['expense_type'], inv['amount'], policy, duplicate, budget_ok)
        expected = {
            'hotel_over_limit': ('medium', ['department_manager','finance_manager']),
            'taxi_low_risk': ('low', []),
            'duplicate_entertainment': ('high', ['finance_reviewer']),
            'training_budget_shortage': ('high', ['department_manager','finance_manager','vp']),
        }[item['case_key']]
        passed = risk == expected[0] and chain == expected[1]
        cases.append({'case': item['case_key'], 'risk': risk, 'approval_chain': chain, 'passed': passed})
    return cases


if __name__ == '__main__':
    rows = evaluate()
    for row in rows:
        print(row)
    passed = sum(1 for row in rows if row['passed'])
    print(f'{passed}/{len(rows)} passed')
    raise SystemExit(0 if passed == len(rows) else 1)
