const headers = {
  'Content-Type': 'application/json',
  'x-user-id': 'u1001',
  'x-tenant-id': 'tenant-demo',
  'x-user-role': 'employee',
  'x-employee-level': 'P6',
  'x-department-id': 'dept-sales',
  'x-department-name': '销售部',
}

export async function api<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, { ...init, headers: { ...headers, ...(init?.headers || {}) } })
  if (!response.ok) throw new Error(await response.text())
  return response.json()
}

export function openTaskEvents(taskId: string, onEvent: (data: any) => void, onDone?: () => void) {
  const source = new EventSource(`/api/v1/tasks/${taskId}/events`)
  source.onmessage = (event) => {
    const data = JSON.parse(event.data)
    onEvent(data)
    if (data.event_type === 'task_completed' || data.event_type === 'task_failed') {
      source.close(); onDone?.()
    }
  }
  source.onerror = () => source.close()
  return source
}
