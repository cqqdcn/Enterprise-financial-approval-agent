import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic, Table, Tag, Typography } from 'antd'
import { api } from '../api/client'
import { Chart } from '../components/Chart'
import type { Expense, Runtime } from '../types'

export default function Dashboard() {
  const [data, setData] = useState<any>({ by_type: [], by_risk: [] })
  const [runtime, setRuntime] = useState<Runtime | null>(null)
  const [expenses, setExpenses] = useState<Expense[]>([])
  const load = () => Promise.all([
    api<any>('/api/v1/dashboard').then(setData),
    api<Runtime>('/api/v1/runtime').then(setRuntime),
    api<Expense[]>('/api/v1/expenses?limit=8').then(setExpenses),
  ])
  useEffect(() => { void load() }, [])

  const typeOption = {
    tooltip: {}, xAxis: { type: 'category', data: data.by_type.map((x:any)=>x.expense_type) }, yAxis: { type: 'value' },
    series: [{ type: 'bar', data: data.by_type.map((x:any)=>x.amount) }],
  }
  const riskOption = {
    tooltip: { trigger: 'item' }, series: [{ type: 'pie', radius: ['45%','70%'], data: data.by_risk.map((x:any)=>({ name:x.risk_level,value:x.count })) }],
  }
  return <>
    <Typography.Title level={3}>财务审批 Agent · 运行总览</Typography.Title>
    <Row gutter={16}>
      <Col span={5}><Card><Statistic title="报销单" value={data.total_expenses || 0} /></Card></Col>
      <Col span={5}><Card><Statistic title="待审批" value={data.waiting_approval || 0} /></Card></Col>
      <Col span={5}><Card><Statistic title="已提交 ERP" value={data.submitted || 0} /></Card></Col>
      <Col span={5}><Card><Statistic title="高风险" value={data.high_risk || 0} /></Card></Col>
      <Col span={4}><Card><Statistic title="累计金额" prefix="¥" value={data.total_amount || 0} precision={0} /></Card></Col>
    </Row>
    <Row gutter={16} style={{ marginTop:16 }}>
      <Col span={14}><Card title="费用类型金额"><Chart option={typeOption} /></Card></Col>
      <Col span={10}><Card title="风险分布"><Chart option={riskOption} /></Card></Col>
    </Row>
    <Card title="Runtime" style={{ marginTop:16 }}>
      <Tag color={runtime?.mock_mode ? 'blue' : 'green'}>{runtime?.mock_mode ? 'MOCK MODE' : 'REAL DEEPSEEK'}</Tag>
      <span>{runtime?.deepseek_model}</span>
    </Card>
    <Card title="最近报销" style={{ marginTop:16 }}>
      <Table rowKey="id" pagination={false} dataSource={expenses} columns={[
        {title:'说明',dataIndex:'description'}, {title:'类型',dataIndex:'expense_type'}, {title:'金额',dataIndex:'total_amount',render:(v)=>`¥${v}`},
        {title:'风险',dataIndex:'risk_level'}, {title:'状态',dataIndex:'status'},
      ]} />
    </Card>
  </>
}
