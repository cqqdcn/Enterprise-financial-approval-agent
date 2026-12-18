from __future__ import annotations

import time

from app.db import init_schema
from app.services.tasking import claim_next_task, update_task, emit_event
from app.workflow.expense_graph import process_task, resume_after_approval


def run_once() -> bool:
    task = claim_next_task()
    if not task:
        return False
    try:
        if task.get('current_step') == 'approval_resume':
            resume_after_approval(task)
        else:
            process_task(task)
    except Exception as exc:
        update_task(task['id'], status='failed', current_step='failed', error=str(exc))
        emit_event(task['id'], 'task_failed', {'error': str(exc)})
    return True


def main() -> None:
    init_schema()
    print('Finance Agent worker started')
    while True:
        if not run_once():
            time.sleep(0.6)


if __name__ == '__main__':
    main()
