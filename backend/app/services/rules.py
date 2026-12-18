from __future__ import annotations

from dataclasses import dataclass


TIER1_CITIES = {'上海', '北京', '深圳', '广州'}

HOTEL_LIMITS = {
    ('tier1', 'P5'): 500.0,
    ('tier1', 'P6'): 600.0,
    ('tier1', 'P7'): 800.0,
    ('tier2', 'P5'): 400.0,
    ('tier2', 'P6'): 500.0,
    ('tier2', 'P7'): 700.0,
}


def city_level(city: str | None) -> str:
    return 'tier1' if city in TIER1_CITIES else 'tier2'


def check_policy(expense_type: str, amount: float, employee_level: str, city: str | None) -> list[dict]:
    results: list[dict] = []
    if expense_type == 'hotel':
        level = city_level(city)
        limit = HOTEL_LIMITS.get((level, employee_level), 500.0)
        results.append({
            'rule': 'hotel_limit', 'passed': amount <= limit, 'limit': limit, 'actual': amount,
            'message': f'{city or "当前城市"}{employee_level}住宿标准{limit:.0f}元，实际{amount:.0f}元',
            'version': 'travel-v3',
        })
    elif expense_type == 'transport':
        limit = 200.0
        results.append({
            'rule': 'transport_single_limit', 'passed': amount <= limit, 'limit': limit, 'actual': amount,
            'message': f'市内交通简化审批单笔标准{limit:.0f}元，实际{amount:.0f}元',
            'version': 'travel-v2',
        })
    elif expense_type == 'training':
        results.append({
            'rule': 'training_vp_threshold', 'passed': True, 'limit': 10000.0, 'actual': amount,
            'message': '培训费10000元及以上进入VP审批，不代表费用本身不允许报销',
            'version': 'training-v4',
        })
    elif expense_type == 'entertainment':
        results.append({
            'rule': 'entertainment_finance_threshold', 'passed': True, 'limit': 3000.0, 'actual': amount,
            'message': '招待费超过3000元需要财务负责人审批',
            'version': 'entertainment-v5',
        })
    return results


def build_approval_chain(expense_type: str, amount: float, policy_results: list[dict], duplicate_risk: bool, budget_sufficient: bool) -> list[str]:
    over_policy = any(not item.get('passed', True) for item in policy_results)
    if duplicate_risk:
        return ['finance_reviewer']
    if not budget_sufficient:
        return ['department_manager', 'finance_manager', 'vp']
    if expense_type == 'transport' and amount <= 200 and not over_policy:
        return []

    chain = ['department_manager']
    if over_policy or expense_type == 'entertainment' and amount > 3000:
        chain.append('finance_manager')
    if amount >= 10000:
        if 'finance_manager' not in chain:
            chain.append('finance_manager')
        chain.append('vp')
    return chain


def risk_level(duplicate_risk: bool, budget_sufficient: bool, policy_results: list[dict], amount: float) -> str:
    if duplicate_risk or not budget_sufficient:
        return 'high'
    if any(not item.get('passed', True) for item in policy_results) or amount >= 10000:
        return 'medium'
    return 'low'
