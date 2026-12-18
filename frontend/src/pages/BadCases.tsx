import { useEffect,useState } from 'react'
import { Card, Table, Typography } from 'antd'
import { api } from '../api/client'
export default function BadCases(){const [rows,setRows]=useState<any[]>([]);useEffect(()=>{api<any[]>('/api/v1/bad-cases').then(setRows)},[]);return <><Typography.Title level={3}>Bad Case Center</Typography.Title><Card><Typography.Paragraph type="secondary">线上错误应先通过 trace_id 定位 OCR / RAG / Rule / Budget / Approval / ERP 哪一层失败，再加入 Golden Dataset，而不是直接改 Prompt。</Typography.Paragraph><Table rowKey="id" dataSource={rows} columns={[{title:'Trace',dataIndex:'trace_id'},{title:'Expense',dataIndex:'expense_id'},{title:'类型',dataIndex:'error_type'},{title:'Root Cause',dataIndex:'root_cause'},{title:'Fixed',dataIndex:'fixed',render:v=>v?'Yes':'No'}]}/></Card></>}
