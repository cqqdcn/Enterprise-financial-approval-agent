from __future__ import annotations

import json
from typing import Any

from app.core.config import settings


class DeepSeekClient:
    def __init__(self) -> None:
        self.client = None

    def expense_explanation(self, payload: dict[str, Any]) -> str:
        if settings.mock_mode:
            return self._mock_explanation(payload)
        if not settings.deepseek_api_key:
            raise RuntimeError('DEEPSEEK_API_KEY is required when MOCK_MODE=false')
        if self.client is None:
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url)
        response = self.client.chat.completions.create(
            model=settings.deepseek_model,
            messages=[
                {'role': 'system', 'content': '你是企业财务审批助手。只能依据给定数据解释，不得虚构制度或审批结果。'},
                {'role': 'user', 'content': '请用简洁中文总结这笔报销的规则命中、风险、审批路径和下一步。\n' + json.dumps(payload, ensure_ascii=False)},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ''

    @staticmethod
    def _mock_explanation(payload: dict[str, Any]) -> str:
        risk = payload.get('risk_level', 'unknown')
        amount = payload.get('total_amount', 0)
        chain = payload.get('approval_chain', [])
        if payload.get('duplicate_risk'):
            return f'该报销金额{amount:.0f}元，检测到重复发票风险，已阻止自动提交并转财务人工复核。'
        if not payload.get('budget_sufficient', True):
            return f'该报销金额{amount:.0f}元，当前预算不足，风险等级为{risk}，需要完成{">".join(chain)}审批且补足预算后才能提交。'
        failed = [r for r in payload.get('policy_results', []) if not r.get('passed', True)]
        if failed:
            return f'该报销金额{amount:.0f}元，命中超标规则：{failed[0].get("message")}。已进入{">".join(chain)}审批。'
        if chain:
            return f'该报销金额{amount:.0f}元，规则和预算校验通过，按流程进入{">".join(chain)}审批。'
        return f'该报销金额{amount:.0f}元，规则、预算和重复检查均通过，属于低风险，可自动提交财务系统。'


llm = DeepSeekClient()
