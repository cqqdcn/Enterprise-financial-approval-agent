import { useEffect, useState } from 'react'
import { Card, Table, Typography } from 'antd'
import { api } from '../api/client'
import type { TraceStep } from '../types'
export default function TraceExplorer(){const [rows,setRows]=useState<TraceStep[]>([]);useEffect(()=>{api<TraceStep[]>('/api/v1/traces').then(setRows)},[]);return <><Typography.Title level={3}>Trace Explorer</Typography.Title><Card><Table rowKey="id" dataSource={rows} expandable={{expandedRowRender:(r)=><pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(r.output,null,2)}</pre>}} columns={[{title:'Trace',dataIndex:'trace_id'},{title:'Node',dataIndex:'node'},{title:'Status',dataIndex:'status'},{title:'Latency',dataIndex:'latency_ms',render:v=>`${v}ms`},{title:'时间',dataIndex:'created_at'}]}/></Card></>}
