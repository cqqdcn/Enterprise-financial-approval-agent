from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from app.db.database import dumps, execute, execute_insert, fetch_all, fetch_one, loads


def new_id(prefix: str) -> str:
    return f'{prefix}_{uuid.uuid4().hex[:12]}'


def create_task(expense_id: str, tenant_id: str, user_id: str, payload: dict[str, Any]) -> dict:
    task_id = new_id('task')
    trace_id = new_id('trace')
    execute(
        'INSERT INTO tasks(id,trace_id,expense_id,tenant_id,user_id,status,current_step,payload_json) VALUES(?,?,?,?,?,?,?,?)',
        (task_id, trace_id, expense_id, tenant_id, user_id, 'pending', 'queued', dumps(payload)),
    )
    emit_event(task_id, 'task_created', {'task_id': task_id, 'trace_id': trace_id, 'expense_id': expense_id})
    return {'task_id': task_id, 'trace_id': trace_id}


def emit_event(task_id: str, event_type: str, payload: dict[str, Any]) -> None:
    execute(
        'INSERT INTO task_events(task_id,event_type,payload_json) VALUES(?,?,?)',
        (task_id, event_type, dumps(payload)),
    )


def claim_next_task() -> dict[str, Any] | None:
    row = fetch_one("SELECT * FROM tasks WHERE status IN ('pending','resume_pending') ORDER BY created_at LIMIT 1")
    if not row:
        return None
    updated = execute(
        "UPDATE tasks SET status='running', updated_at=CURRENT_TIMESTAMP WHERE id=? AND status IN ('pending','resume_pending')",
        (row['id'],),
    )
    if updated != 1:
        return None
    row['payload'] = loads(row.pop('payload_json'), {})
    row['result'] = loads(row.pop('result_json'), {})
    return row


def update_task(task_id: str, *, status: str | None = None, current_step: str | None = None, result: dict | None = None, error: str | None = None) -> None:
    current = fetch_one('SELECT * FROM tasks WHERE id=?', (task_id,))
    if not current:
        return
    execute(
        'UPDATE tasks SET status=?, current_step=?, result_json=?, error=?, updated_at=CURRENT_TIMESTAMP WHERE id=?',
        (
            status or current['status'],
            current_step or current['current_step'],
            dumps(result) if result is not None else current['result_json'],
            error,
            task_id,
        ),
    )


def get_task(task_id: str) -> dict[str, Any] | None:
    row = fetch_one('SELECT * FROM tasks WHERE id=?', (task_id,))
    if row:
        row['payload'] = loads(row.pop('payload_json'), {})
        row['result'] = loads(row.pop('result_json'), {})
    return row


def list_events(task_id: str, after_id: int = 0) -> list[dict[str, Any]]:
    rows = fetch_all('SELECT * FROM task_events WHERE task_id=? AND id>? ORDER BY id', (task_id, after_id))
    for row in rows:
        row['payload'] = loads(row.pop('payload_json'), {})
    return rows


def traced(task: dict[str, Any], node: str, fn: Callable[[], Any], input_payload: dict[str, Any] | None = None) -> Any:
    start = time.perf_counter()
    emit_event(task['id'], 'node_start', {'node': node})
    try:
        output = fn()
        latency = int((time.perf_counter() - start) * 1000)
        execute(
            'INSERT INTO trace_steps(trace_id,task_id,node,status,latency_ms,input_json,output_json) VALUES(?,?,?,?,?,?,?)',
            (task['trace_id'], task['id'], node, 'success', latency, dumps(input_payload or {}), dumps(output)),
        )
        emit_event(task['id'], 'node_end', {'node': node, 'latency_ms': latency, 'output': output})
        return output
    except Exception as exc:
        latency = int((time.perf_counter() - start) * 1000)
        execute(
            'INSERT INTO trace_steps(trace_id,task_id,node,status,latency_ms,input_json,error) VALUES(?,?,?,?,?,?,?)',
            (task['trace_id'], task['id'], node, 'failed', latency, dumps(input_payload or {}), str(exc)),
        )
        emit_event(task['id'], 'node_error', {'node': node, 'latency_ms': latency, 'error': str(exc)})
        raise
