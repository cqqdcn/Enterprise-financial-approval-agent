from __future__ import annotations

import asyncio
import json
import shutil
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.api.schemas import ApprovalDecision, BadCaseCreate, ExpenseCreateRequest, MockExpenseRequest
from app.core.config import settings
from app.core.security import SecurityContext, get_security_context
from app.db.database import dumps, execute, fetch_all, fetch_one, loads
from app.fixtures.mock_data import MOCK_EXPENSE_CASES
from app.services.invoice import extract_mock, extract_real_invoice
from app.services.tasking import create_task, get_task, list_events, new_id

router = APIRouter(prefix='/api/v1')


def _expense_view(row: dict) -> dict:
    result = dict(row)
    for src, dest, default in [
        ('invoice_json','invoice',{}), ('missing_documents_json','missing_documents',[]),
        ('policy_results_json','policy_results',[]), ('approval_chain_json','approval_chain',[]),
    ]:
        result[dest] = loads(result.pop(src, None), default)
    result['duplicate_risk'] = bool(result.get('duplicate_risk'))
    result['budget_sufficient'] = bool(result.get('budget_sufficient'))
    return result


@router.get('/runtime')
def runtime():
    return {
        'mock_mode': settings.mock_mode,
        'deepseek_model': settings.deepseek_model,
        'deepseek_vision_model': settings.deepseek_vision_model,
        'database': settings.database_path,
    }


@router.get('/mock-cases')
def mock_cases():
    return [
        {'case_key': item['case_key'], 'title': item['title'], 'description': item['description'], 'invoice': item['invoice']}
        for item in MOCK_EXPENSE_CASES
    ]


@router.post('/invoices/extract')
async def invoice_extract(file: UploadFile = File(...), case_key: str | None = None):
    if settings.mock_mode:
        key = case_key or 'hotel_over_limit'
        return {'mode': 'mock', 'invoice': extract_mock(key)}

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or 'invoice.png').suffix or '.png'
    target = upload_dir / f'{uuid4().hex}{suffix}'
    with target.open('wb') as out:
        shutil.copyfileobj(file.file, out)
    return {'mode': 'real', 'invoice': extract_real_invoice(str(target))}


@router.post('/expenses/mock')
def create_mock_expense(req: MockExpenseRequest, ctx: SecurityContext = Depends(get_security_context)):
    item = next((x for x in MOCK_EXPENSE_CASES if x['case_key'] == req.case_key), None)
    if not item:
        raise HTTPException(404, 'mock case not found')
    payload = ExpenseCreateRequest(
        description=item['description'], expense_type=item['expense_type'], city=item['city'],
        cost_center=item['cost_center'], invoice=item['invoice'], required_documents=item['required_documents'],
        provided_documents=item['provided_documents'],
    )
    return _create_expense(payload, ctx)


@router.post('/expenses')
def create_expense(req: ExpenseCreateRequest, ctx: SecurityContext = Depends(get_security_context)):
    return _create_expense(req, ctx)


def _create_expense(req: ExpenseCreateRequest, ctx: SecurityContext):
    expense_id = new_id('exp')
    amount = float(req.invoice.get('amount', 0))
    execute(
        '''INSERT INTO expenses(id,tenant_id,user_id,department_id,department_name,employee_level,expense_type,description,city,cost_center,total_amount,invoice_json,status)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            expense_id, ctx.tenant_id, ctx.user_id, ctx.department_id, ctx.department_name, ctx.employee_level,
            req.expense_type, req.description, req.city, req.cost_center, amount, dumps(req.invoice), 'submitted_for_analysis',
        ),
    )
    task = create_task(expense_id, ctx.tenant_id, ctx.user_id, {
        'required_documents': req.required_documents, 'provided_documents': req.provided_documents
    })
    return {'expense_id': expense_id, **task}


@router.get('/expenses')
def expenses(limit: int = 50):
    return [_expense_view(row) for row in fetch_all('SELECT * FROM expenses ORDER BY created_at DESC LIMIT ?', (min(limit, 200),))]


@router.get('/expenses/{expense_id}')
def expense_detail(expense_id: str):
    row = fetch_one('SELECT * FROM expenses WHERE id=?', (expense_id,))
    if not row:
        raise HTTPException(404, 'expense not found')
    result = _expense_view(row)
    result['approvals'] = fetch_all('SELECT * FROM approval_records WHERE expense_id=? ORDER BY sequence_no', (expense_id,))
    result['audit'] = [
        {**a, 'detail': loads(a.pop('detail_json', '{}'), {})}
        for a in fetch_all('SELECT * FROM audit_logs WHERE expense_id=? ORDER BY id', (expense_id,))
    ]
    return result


@router.get('/tasks/{task_id}')
def task_detail(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(404, 'task not found')
    return task


@router.get('/tasks/{task_id}/events')
async def task_events(task_id: str):
    async def stream():
        last_id = 0
        idle = 0
        while True:
            events = list_events(task_id, last_id)
            if events:
                idle = 0
            for event in events:
                last_id = event['id']
                payload = {'id': event['id'], 'event_type': event['event_type'], 'created_at': event['created_at'], **event['payload']}
                yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
            task = get_task(task_id)
            if task and task['status'] in {'completed', 'failed'} and not events:
                break
            idle += 1
            if idle > 180:
                break
            await asyncio.sleep(0.5)
    return StreamingResponse(stream(), media_type='text/event-stream', headers={'Cache-Control': 'no-cache'})


@router.get('/approvals')
def approvals(status: str | None = None):
    sql = '''SELECT a.*, e.description,e.total_amount,e.expense_type,e.risk_level,e.user_id,e.department_name
             FROM approval_records a JOIN expenses e ON e.id=a.expense_id'''
    params: tuple = ()
    if status:
        sql += ' WHERE a.status=?'
        params = (status,)
    sql += ' ORDER BY a.created_at DESC'
    return fetch_all(sql, params)


@router.post('/approvals/{approval_id}/decision')
def approval_decision(approval_id: str, body: ApprovalDecision):
    if body.status not in {'approved', 'rejected'}:
        raise HTTPException(400, 'status must be approved or rejected')
    approval = fetch_one('SELECT * FROM approval_records WHERE id=?', (approval_id,))
    if not approval:
        raise HTTPException(404, 'approval not found')
    execute(
        'UPDATE approval_records SET status=?,approver_user_id=?,comment=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',
        (body.status, body.approver_user_id, body.comment, approval_id),
    )
    if body.status == 'rejected':
        execute('UPDATE approval_records SET status=? WHERE expense_id=? AND status=? AND id<>?', ('cancelled', approval['expense_id'], 'pending', approval_id))
    # 同一笔费用按顺序审批：只要还有 pending，继续等待；全部完成则把原 Task 重新入队。
    rows = fetch_all('SELECT * FROM approval_records WHERE expense_id=? ORDER BY sequence_no', (approval['expense_id'],))
    rejected = any(r['status'] == 'rejected' for r in rows)
    pending = any(r['status'] == 'pending' for r in rows)
    task = fetch_one('SELECT * FROM tasks WHERE expense_id=? ORDER BY created_at DESC LIMIT 1', (approval['expense_id'],))
    if task and (rejected or not pending):
        execute(
            'UPDATE tasks SET status=?,current_step=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',
            ('resume_pending', 'approval_resume', task['id']),
        )
    return {'approval': fetch_one('SELECT * FROM approval_records WHERE id=?', (approval_id,)), 'all': rows}


@router.get('/policies')
def policies():
    rows = fetch_all('SELECT * FROM policies ORDER BY expense_type,effective_from DESC')
    for row in rows:
        row['metadata'] = loads(row.pop('metadata_json', '{}'), {})
    return rows


@router.get('/budgets')
def budgets():
    rows = fetch_all('SELECT * FROM budgets ORDER BY cost_center')
    for row in rows:
        row['remaining'] = float(row['total_amount']) - float(row['used_amount'])
    return rows


@router.get('/traces')
def traces(limit: int = 100):
    rows = fetch_all('SELECT * FROM trace_steps ORDER BY id DESC LIMIT ?', (min(limit, 500),))
    for row in rows:
        row['input'] = loads(row.pop('input_json', '{}'), {})
        row['output'] = loads(row.pop('output_json', '{}'), {})
    return rows


@router.get('/dashboard')
def dashboard():
    total = fetch_one('SELECT COUNT(*) AS c FROM expenses')['c']
    waiting = fetch_one("SELECT COUNT(*) AS c FROM expenses WHERE status='waiting_approval'")['c']
    submitted = fetch_one("SELECT COUNT(*) AS c FROM expenses WHERE status='submitted'")['c']
    high = fetch_one("SELECT COUNT(*) AS c FROM expenses WHERE risk_level='high'")['c']
    sum_amount = fetch_one('SELECT COALESCE(SUM(total_amount),0) AS v FROM expenses')['v']
    by_type = fetch_all('SELECT expense_type,COUNT(*) AS count,COALESCE(SUM(total_amount),0) AS amount FROM expenses GROUP BY expense_type')
    by_risk = fetch_all('SELECT risk_level,COUNT(*) AS count FROM expenses GROUP BY risk_level')
    return {
        'total_expenses': total, 'waiting_approval': waiting, 'submitted': submitted,
        'high_risk': high, 'total_amount': float(sum_amount or 0), 'by_type': by_type, 'by_risk': by_risk,
    }


@router.get('/evaluation')
def evaluation():
    from app.eval.run_eval import evaluate
    return {'cases': evaluate()}


@router.get('/bad-cases')
def bad_cases():
    rows = fetch_all('SELECT * FROM bad_cases ORDER BY id DESC')
    for row in rows:
        row['expected_result'] = loads(row.pop('expected_result_json', '{}'), {})
        row['fixed'] = bool(row['fixed'])
    return rows


@router.post('/bad-cases')
def create_bad_case(body: BadCaseCreate):
    execute(
        'INSERT INTO bad_cases(trace_id,expense_id,query_text,error_type,root_cause) VALUES(?,?,?,?,?)',
        (body.trace_id, body.expense_id, body.query_text, body.error_type, body.root_cause),
    )
    return {'ok': True}
