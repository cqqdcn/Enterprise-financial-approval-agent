import { useEffect,useState } from 'react'
import { Card, Table, Tag, Typography } from 'antd'
import { api } from '../api/client'
export default function Evaluation(){const [rows,setRows]=useState<any[]>([]);useEffect(()=>{api<any>('/api/v1/evaluation').then(x=>setRows(x.cases))},[]);return <><Typography.Title level={3}>Golden Dataset Evaluation</Typography.Title><Card><Table rowKey="case" pagination={false} dataSource={rows} columns={[{title:'Case',dataIndex:'case'},{title:'Risk',dataIndex:'risk'},{title:'Approval Chain',dataIndex:'approval_chain',render:(v:string[])=>v.join(' → ')||'Auto Submit'},{title:'Result',dataIndex:'passed',render:v=><Tag color={v?'green':'red'}>{v?'PASS':'FAIL'}</Tag>}]}/></Card></>}
