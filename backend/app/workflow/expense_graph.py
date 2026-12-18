from __future__ import annotations

from typing import TypedDict

try:
    from langgraph.graph import END, StateGraph
except ImportError:
    END = '__END__'
    class _FallbackCompiled:
        def __init__(self, order, nodes): self.order, self.nodes = order, nodes
        def invoke(self, state):
            result = dict(state)
            for name in self.order:
                result.update(self.nodes[name](result) or {})
            return result
    class StateGraph:
        def __init__(self, _state_type): self.nodes, self.order = {}, []
        def add_node(self, name, fn): self.nodes[name] = fn
        def set_entry_point(self, name): self.order = [name]
        def add_edge(self, src, dst):
            if dst == END: return
            if not self.order: self.order = [src]
            if dst not in self.order: self.order.append(dst)
        def compile(self): return _FallbackCompiled(self.order, self.nodes)

from app.db.database import dumps, execute, fetch_one, loads
from app.llm.deepseek import llm
from app.rag.policy_retriever import search_policy
from app.services.budget import check_budget
from app.services.invoice import duplicate_check
from app.services.rules import build_approval_chain, check_policy, risk_level
from app.services.tasking import emit_event, new_id, traced, update_task


class ExpenseState(TypedDict, total=False):
    task_id: str
    trace_id: str
    expense_id: str
    tenant_id: str
    user_id: str
    employee_level: str
    department_id: str
    expense_type: str
    description: str
    city: str | None
    cost_center: str
    invoice: dict
    total_amount: float
    required_documents: list[str]
    provided_documents: list[str]
    missing_documents: list[str]
    duplicate_result: dict
    policies: list[dict]
    policy_results: list[dict]
    budget_result: dict
    duplicate_risk: bool
    budget_sufficient: bool
    risk_level: str
    approval_chain: list[str]
    explanation: str
    final_status: str


def build_graph():
    graph = StateGraph(ExpenseState)

    def missing_documents_node(state: ExpenseState):
        required = state.get('required_documents', [])
        provided = set(state.get('provided_documents', []))
        return {'missing_documents': [item for item in required if item not in provided]}

    def duplicate_node(state: ExpenseState):
        result = duplicate_check(state['tenant_id'], state['invoice'])
        return {'duplicate_result': result, 'duplicate_risk': result['duplicate']}

    def policy_retrieval_node(state: ExpenseState):
        query = f"{state['description']} {state['expense_type']} {state.get('city') or ''} {state['total_amount']}元 报销制度"
        docs = search_policy(query, state['tenant_id'], state['expense_type'])
        return {'policies': docs}

    def policy_rule_node(state: ExpenseState):
        results = check_policy(
            state['expense_type'], state['total_amount'], state['employee_level'], state.get('city')
        )
        return {'policy_results': results}

    def budget_node(state: ExpenseState):
        result = check_budget(
            state['tenant_id'], state['department_id'], state['cost_center'], state['total_amount']
        )
        return {'budget_result': result, 'budget_sufficient': result['sufficient']}

    def risk_node(state: ExpenseState):
        risk = risk_level(
            state.get('duplicate_risk', False), state.get('budget_sufficient', True),
            state.get('policy_results', []), state['total_amount']
        )
        chain = build_approval_chain(
            state['expense_type'], state['total_amount'], state.get('policy_results', []),
            state.get('duplicate_risk', False), state.get('budget_sufficient', True)
        )
        return {'risk_level': risk, 'approval_chain': chain}

    def explain_node(state: ExpenseState):
        payload = dict(state)
        return {'explanation': llm.expense_explanation(payload)}

    graph.add_node('missing_documents', missing_documents_node)
    graph.add_node('duplicate_check', duplicate_node)
    graph.add_node('policy_retrieval', policy_retrieval_node)
    graph.add_node('policy_check', policy_rule_node)
    graph.add_node('budget_check', budget_node)
    graph.add_node('risk_check', risk_node)
    graph.add_node('explain', explain_node)

    graph.set_entry_point('missing_documents')
    graph.add_edge('missing_documents', 'duplicate_check')
    graph.add_edge('duplicate_check', 'policy_retrieval')
    graph.add_edge('policy_retrieval', 'policy_check')
    graph.add_edge('policy_check', 'budget_check')
    graph.add_edge('budget_check', 'risk_check')
    graph.add_edge('risk_check', 'explain')
    graph.add_edge('explain', END)
    return graph.compile()


COMPILED_GRAPH = build_graph()


def _make_initial_state(task: dict) -> ExpenseState:
    expense = fetch_one('SELECT * FROM expenses WHERE id=?', (task['expense_id'],))
    if not expense:
        raise RuntimeError('expense not found')
    invoice = loads(expense['invoice_json'], {})
    payload = task.get('payload', {})
    return {
        'task_id': task['id'], 'trace_id': task['trace_id'], 'expense_id': expense['id'],
        'tenant_id': expense['tenant_id'], 'user_id': expense['user_id'],
        'employee_level': expense['employee_level'], 'department_id': expense['department_id'],
        'expense_type': expense['expense_type'], 'description': expense['description'],
        'city': expense['city'], 'cost_center': expense['cost_center'], 'invoice': invoice,
        'total_amount': float(expense['total_amount']),
        'required_documents': payload.get('required_documents', []),
        'provided_documents': payload.get('provided_documents', []),
    }


def _persist_analysis(state: ExpenseState) -> None:
    execute(
        '''UPDATE expenses SET missing_documents_json=?, policy_results_json=?, duplicate_risk=?, budget_sufficient=?,
           risk_level=?, approval_chain_json=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?''',
        (
            dumps(state.get('missing_documents', [])), dumps(state.get('policy_results', [])),
            int(state.get('duplicate_risk', False)), int(state.get('budget_sufficient', True)),
            state.get('risk_level', 'unknown'), dumps(state.get('approval_chain', [])),
            'waiting_approval' if state.get('approval_chain') else 'ready_to_submit', state['expense_id'],
        ),
    )


def _ensure_approvals(expense_id: str, chain: list[str]) -> None:
    existing = fetch_one('SELECT COUNT(*) AS c FROM approval_records WHERE expense_id=?', (expense_id,))
    if existing and existing['c']:
        return
    for idx, role in enumerate(chain, start=1):
        execute(
            'INSERT INTO approval_records(id,expense_id,approver_role,sequence_no,status) VALUES(?,?,?,?,?)',
            (new_id('approval'), expense_id, role, idx, 'pending'),
        )


def _submit_finance(state: ExpenseState) -> dict:
    expense_id = state['expense_id']
    key = f"expense:{state['tenant_id']}:{expense_id}"
    existing = fetch_one('SELECT * FROM finance_submissions WHERE idempotency_key=?', (key,))
    if existing:
        external_id = existing['external_id']
    else:
        submission_id = new_id('fin')
        external_id = f"ERP-{expense_id[-8:].upper()}"
        execute(
            'INSERT INTO finance_submissions(id,expense_id,idempotency_key,external_id,status,response_json) VALUES(?,?,?,?,?,?)',
            (submission_id, expense_id, key, external_id, 'success', dumps({'mock': True, 'external_id': external_id})),
        )
    execute('UPDATE expenses SET status=?, external_finance_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?', ('submitted', external_id, expense_id))
    return {'external_finance_id': external_id, 'status': 'submitted'}


def process_task(task: dict) -> dict:
    state = _make_initial_state(task)
    update_task(task['id'], current_step='analysis')
    emit_event(task['id'], 'analysis_start', {'expense_id': state['expense_id']})

    # LangGraph负责分析编排；Trace按节点的业务结果单独记录到数据库。
    result = COMPILED_GRAPH.invoke(state)
    for node, keys in [
        ('missing_documents', ['missing_documents']),
        ('duplicate_check', ['duplicate_result','duplicate_risk']),
        ('policy_retrieval', ['policies']),
        ('policy_check', ['policy_results']),
        ('budget_check', ['budget_result','budget_sufficient']),
        ('risk_check', ['risk_level','approval_chain']),
        ('explain', ['explanation']),
    ]:
        output = {key: result.get(key) for key in keys}
        traced(task, node, lambda output=output: output)

    _persist_analysis(result)
    execute(
        'INSERT INTO audit_logs(trace_id,expense_id,user_id,action,rule_version,detail_json) VALUES(?,?,?,?,?,?)',
        (task['trace_id'], state['expense_id'], state['user_id'], 'expense_analyzed', 'finance-policy-2026-09', dumps({
            'risk_level': result.get('risk_level'), 'policy_results': result.get('policy_results'),
            'budget_result': result.get('budget_result'), 'duplicate_result': result.get('duplicate_result'),
        })),
    )

    if result.get('missing_documents'):
        execute('UPDATE expenses SET status=? WHERE id=?', ('missing_documents', state['expense_id']))
        payload = {'status': 'missing_documents', 'missing_documents': result['missing_documents'], 'explanation': result['explanation']}
        update_task(task['id'], status='completed', current_step='missing_documents', result=payload)
        emit_event(task['id'], 'task_completed', payload)
        return payload

    if result.get('duplicate_risk'):
        chain = ['finance_reviewer']
        _ensure_approvals(state['expense_id'], chain)
        payload = {'status': 'waiting_approval', 'risk_level': 'high', 'approval_chain': chain, 'explanation': result['explanation']}
        update_task(task['id'], status='waiting_approval', current_step='finance_review', result=payload)
        emit_event(task['id'], 'approval_required', payload)
        return payload

    chain = result.get('approval_chain', [])
    if chain:
        _ensure_approvals(state['expense_id'], chain)
        payload = {
            'status': 'waiting_approval', 'risk_level': result['risk_level'], 'approval_chain': chain,
            'explanation': result['explanation'], 'policy_results': result.get('policy_results', []),
            'budget_result': result.get('budget_result', {}),
        }
        update_task(task['id'], status='waiting_approval', current_step='approval', result=payload)
        emit_event(task['id'], 'approval_required', payload)
        return payload

    submission = _submit_finance(result)
    payload = {**submission, 'risk_level': result['risk_level'], 'explanation': result['explanation']}
    update_task(task['id'], status='completed', current_step='submitted', result=payload)
    emit_event(task['id'], 'task_completed', payload)
    return payload


def resume_after_approval(task: dict) -> dict:
    expense_id = task['expense_id']
    from app.db.database import fetch_all
    approval_rows = fetch_all('SELECT * FROM approval_records WHERE expense_id=? ORDER BY sequence_no', (expense_id,))
    rejected = [a for a in approval_rows if a['status'] == 'rejected']
    pending = [a for a in approval_rows if a['status'] == 'pending']
    if rejected:
        execute('UPDATE expenses SET status=? WHERE id=?', ('rejected', expense_id))
        payload = {'status': 'rejected', 'reason': 'approval_rejected'}
        update_task(task['id'], status='completed', current_step='rejected', result=payload)
        emit_event(task['id'], 'task_completed', payload)
        return payload
    if pending:
        payload = {'status': 'waiting_approval', 'pending_approvals': pending}
        update_task(task['id'], status='waiting_approval', current_step='approval', result=payload)
        return payload

    expense = fetch_one('SELECT * FROM expenses WHERE id=?', (expense_id,))
    state: ExpenseState = {
        'expense_id': expense_id, 'tenant_id': expense['tenant_id'], 'user_id': expense['user_id'],
        'total_amount': float(expense['total_amount']), 'risk_level': expense['risk_level'],
    }
    submission = _submit_finance(state)
    update_task(task['id'], status='completed', current_step='submitted', result=submission)
    emit_event(task['id'], 'task_completed', submission)
    return submission
