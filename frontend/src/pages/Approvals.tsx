import { useEffect, useState } from 'react'
import { Button, Card, Space, Table, Typography, message } from 'antd'
import { api } from '../api/client'
import { StatusTag } from '../components/StatusTag'
import type { Approval } from '../types'

export default function Approvals() {
  const [rows,setRows]=useState<Approval[]>([])
  const load=()=>api<Approval[]>('/api/v1/approvals').then(setRows)
  useEffect(()=>{void load()},[])
  async function decide(id:string,status:string){
    await api(`/api/v1/approvals/${id}/decision`,{method:'POST',body:JSON.stringify({status,comment:'控制台审批'})})
    message.success(status==='approved'?'已批准':'已拒绝'); setTimeout(()=>void load(),500)
  }
  return <><Typography.Title level={3}>Approval Center</Typography.Title><Card>
    <Table rowKey="id" dataSource={rows} columns={[
      {title:'报销说明',dataIndex:'description'}, {title:'金额',dataIndex:'total_amount',render:v=>`¥${v}`},
      {title:'风险',dataIndex:'risk_level',render:v=><StatusTag value={v}/>}, {title:'审批角色',dataIndex:'approver_role'},
      {title:'状态',dataIndex:'status',render:v=><StatusTag value={v}/>},
      {title:'操作',render:(_,r)=><Space><Button size="small" type="primary" disabled={r.status!=='pending'} onClick={()=>decide(r.id,'approved')}>批准</Button><Button size="small" danger disabled={r.status!=='pending'} onClick={()=>decide(r.id,'rejected')}>拒绝</Button></Space>},
    ]}/>
  </Card></>
}
