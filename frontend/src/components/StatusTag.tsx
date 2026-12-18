import { Tag } from 'antd'

export function StatusTag({ value }: { value: string }) {
  const color = value === 'high' || value === 'rejected' || value === 'failed' ? 'red'
    : value === 'medium' || value === 'waiting_approval' ? 'orange'
    : value === 'low' || value === 'submitted' || value === 'approved' || value === 'completed' ? 'green' : 'blue'
  return <Tag color={color}>{value}</Tag>
}
