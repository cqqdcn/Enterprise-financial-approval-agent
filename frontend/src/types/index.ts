export type Runtime = { mock_mode: boolean; deepseek_model: string; deepseek_vision_model: string; database: string }
export type MockCase = { case_key: string; title: string; description: string; invoice: Record<string, unknown> }
export type Expense = {
  id: string; description: string; expense_type: string; total_amount: number; status: string;
  risk_level: string; duplicate_risk: boolean; budget_sufficient: boolean; department_name: string;
  approval_chain: string[]; policy_results: Array<Record<string, unknown>>; invoice: Record<string, unknown>;
  external_finance_id?: string | null; created_at: string;
}
export type Approval = {
  id: string; expense_id: string; approver_role: string; sequence_no: number; status: string;
  description: string; total_amount: number; expense_type: string; risk_level: string; department_name: string;
}
export type EventItem = { id?: number; event_type: string; node?: string; latency_ms?: number; created_at?: string; [key: string]: unknown }
export type TraceStep = { id: number; trace_id: string; task_id: string; node: string; status: string; latency_ms: number; input: unknown; output: unknown; created_at: string }
