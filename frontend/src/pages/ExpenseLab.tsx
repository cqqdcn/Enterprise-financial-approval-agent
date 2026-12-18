import { useEffect, useMemo, useState } from 'react'
import { Button, Card, Col, Descriptions, List, Row, Select, Space, Steps, Table, Tag, Typography, message } from 'antd'
import { api, openTaskEvents } from '../api/client'
import { StatusTag } from '../components/StatusTag'
import { useAppStore } from '../store/useAppStore'
import type { Expense, MockCase } from '../types'

export default function ExpenseLab() {
  const [cases, setCases] = useState<MockCase[]>([])
  const [caseKey, setCaseKey] = useState('hotel_over_limit')
  const [expense, setExpense] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const { events, appendEvent, clearEvents, setCurrent } = useAppStore()

  useEffect(() => { api<MockCase[]>('/api/v1/mock-cases').then(setCases) }, [])
  const current = useMemo(()=>cases.find(x=>x.case_key===caseKey),[cases,caseKey])

  async function run() {
    setLoading(true); clearEvents(); setExpense(null)
    try {
      const created = await api<any>('/api/v1/expenses/mock', { method:'POST', body:JSON.stringify({case_key:caseKey}) })
      setCurrent(created.task_id, created.expense_id)
      openTaskEvents(created.task_id, appendEvent, async ()=> {
        setExpense(await api<any>(`/api/v1/expenses/${created.expense_id}`)); setLoading(false)
      })
    } catch (e:any) { message.error(e.message); setLoading(false) }
  }

  const stepItems = events.filter(e=>e.event_type==='node_end').map((e:any)=>({ title:e.node, description:`${e.latency_ms ?? 0}ms`, status:'finish' as const }))
  return <>
    <Typography.Title level={3}>Expense Agent Lab</Typography.Title>
    <Row gutter={16}>
      <Col span={8}><Card title="Mock 场景">
        <Select style={{width:'100%'}} value={caseKey} onChange={setCaseKey} options={cases.map(x=>({label:x.title,value:x.case_key}))} />
        <Typography.Paragraph style={{marginTop:16}}>{current?.description}</Typography.Paragraph>
        <pre style={{background:'#f6f8fa',padding:12,overflow:'auto'}}>{JSON.stringify(current?.invoice,null,2)}</pre>
        <Button type="primary" block loading={loading} onClick={run}>运行财务审批 Agent</Button>
      </Card></Col>
      <Col span={9}><Card title="Agent Workflow">
        {stepItems.length ? <Steps direction="vertical" items={stepItems} /> : <Typography.Text type="secondary">运行后实时显示规则、RAG、预算与风险节点。</Typography.Text>}
      </Card></Col>
      <Col span={7}><Card title="审批结果">
        {expense ? <>
          <Descriptions column={1} size="small">
            <Descriptions.Item label="金额">¥{expense.total_amount}</Descriptions.Item>
            <Descriptions.Item label="风险"><StatusTag value={expense.risk_level}/></Descriptions.Item>
            <Descriptions.Item label="状态"><StatusTag value={expense.status}/></Descriptions.Item>
            <Descriptions.Item label="重复票据">{expense.duplicate_risk ? '是':'否'}</Descriptions.Item>
            <Descriptions.Item label="预算">{expense.budget_sufficient ? '充足':'不足'}</Descriptions.Item>
            <Descriptions.Item label="ERP">{expense.external_finance_id || '-'}</Descriptions.Item>
          </Descriptions>
          <Typography.Title level={5}>审批链</Typography.Title>
          <Space wrap>{expense.approval_chain.map((x:string)=><Tag key={x}>{x}</Tag>)}</Space>
          <Typography.Title level={5}>规则结果</Typography.Title>
          <List size="small" dataSource={expense.policy_results} renderItem={(x:any)=><List.Item><StatusTag value={x.passed?'passed':'over_limit'}/>{x.message}</List.Item>} />
        </> : <Typography.Text type="secondary">等待分析结果</Typography.Text>}
      </Card></Col>
    </Row>
    <Card title="实时事件" style={{marginTop:16}}>
      <Table size="small" rowKey={(r:any)=>`${r.id}-${r.event_type}`} pagination={false} dataSource={events as any[]} columns={[
        {title:'Event',dataIndex:'event_type'}, {title:'Node',dataIndex:'node'}, {title:'Latency',dataIndex:'latency_ms',render:v=>v ? `${v}ms`:'-'},
      ]}/>
    </Card>
  </>
}
