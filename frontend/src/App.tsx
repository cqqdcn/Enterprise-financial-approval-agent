import { useState } from 'react'
import { BankOutlined, DashboardOutlined, ExperimentOutlined, FileSearchOutlined, SafetyCertificateOutlined, SettingOutlined, WarningOutlined } from '@ant-design/icons'
import { Layout, Menu, Typography } from 'antd'
import { Link, Route, Routes, useLocation } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import ExpenseLab from './pages/ExpenseLab'
import Approvals from './pages/Approvals'
import Policies from './pages/Policies'
import TraceExplorer from './pages/TraceExplorer'
import Evaluation from './pages/Evaluation'
import BadCases from './pages/BadCases'

const { Sider, Header, Content } = Layout
const menus = [
  ['/', <DashboardOutlined/>, '运行总览'], ['/lab', <BankOutlined/>, 'Expense Agent'], ['/approvals', <SafetyCertificateOutlined/>, '审批中心'],
  ['/policies', <SettingOutlined/>, '制度与预算'], ['/traces', <FileSearchOutlined/>, 'Trace Explorer'], ['/evaluation', <ExperimentOutlined/>, 'Evaluation'], ['/bad-cases', <WarningOutlined/>, 'Bad Case'],
]
export default function App(){
 const [collapsed,setCollapsed]=useState(false); const location=useLocation()
 return <Layout style={{minHeight:'100vh'}}>
  <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed}><div style={{height:64,display:'grid',placeItems:'center',color:'white',fontWeight:700}}>FIN AGENT</div><Menu theme="dark" selectedKeys={[location.pathname]} items={menus.map(([path,icon,label])=>({key:path as string,icon,label:<Link to={path as string}>{label}</Link>}))}/></Sider>
  <Layout><Header style={{background:'#fff',padding:'0 24px',borderBottom:'1px solid #eee'}}><Typography.Title level={4} style={{margin:0,lineHeight:'64px'}}>企业财务审批 Agent Console</Typography.Title></Header>
   <Content style={{padding:24,background:'#f5f7fa'}}><Routes><Route path="/" element={<Dashboard/>}/><Route path="/lab" element={<ExpenseLab/>}/><Route path="/approvals" element={<Approvals/>}/><Route path="/policies" element={<Policies/>}/><Route path="/traces" element={<TraceExplorer/>}/><Route path="/evaluation" element={<Evaluation/>}/><Route path="/bad-cases" element={<BadCases/>}/></Routes></Content>
  </Layout>
 </Layout>
}
