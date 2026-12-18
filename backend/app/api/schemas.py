from __future__ import annotations

from pydantic import BaseModel, Field


class MockExpenseRequest(BaseModel):
    case_key: str


class ExpenseCreateRequest(BaseModel):
    description: str
    expense_type: str
    city: str | None = None
    cost_center: str
    invoice: dict
    required_documents: list[str] = Field(default_factory=list)
    provided_documents: list[str] = Field(default_factory=list)


class ApprovalDecision(BaseModel):
    status: str
    comment: str = ''
    approver_user_id: str = 'manager-demo'


class BadCaseCreate(BaseModel):
    trace_id: str | None = None
    expense_id: str | None = None
    query_text: str
    error_type: str
    root_cause: str = ''
