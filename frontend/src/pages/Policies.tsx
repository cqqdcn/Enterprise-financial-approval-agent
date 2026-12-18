import { useEffect, useState } from 'react'
import { Card, Col, Row, Table, Typography } from 'antd'
import { api } from '../api/client'

export default function Policies(){
 const [policies,setPolicies]=useState<any[]>([]); const [budgets,setBudgets]=useState<any[]>([])
 useEffect(()=>{api<any[]>('/api/v1/policies').then(setPolicies);api<any[]>('/api/v1/budgets').then(setBudgets)},[])
 return <><Typography.Title level={3}>Policy & Budget Center</Typography.Title><Row gutter={16}>
  <Col span={15}><Card title="当前生效财务制度"><Table rowKey="id" dataSource={policies} columns={[
   {title:'标题',dataIndex:'title'},{title:'费用类型',dataIndex:'expense_type'},{title:'版本',dataIndex:'version'},{title:'生效日',dataIndex:'effective_from'},{title:'内容',dataIndex:'content'}]}/></Card></Col>
  <Col span={9}><Card title="部门预算"><Table rowKey="id" pagination={false} dataSource={budgets} columns={[
   {title:'成本中心',dataIndex:'cost_center'},{title:'总预算',dataIndex:'total_amount'},{title:'已用',dataIndex:'used_amount'},{title:'剩余',dataIndex:'remaining'}]}/></Card></Col>
 </Row></>
}
