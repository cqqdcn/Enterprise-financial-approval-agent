# Enterprise Finance Approval Agent（企业财务审批智能体系统）

一个面向企业报销审核与财务审批场景的全栈 Agent 系统，基于 **FastAPI + Async Task Worker + LangGraph + SQLite + React (Ant Design)** 构建。系统支持票据结构化提取、重复报销检测、制度 RAG 检索、确定性规则校验、部门预算核验、风险分级与动态审批链生成、人工审批恢复（Human-in-the-Loop）以及全链路 Trace 可观测性与 Golden Dataset 自动化评测。

---

## 核心特性

- **双模式运行（Mock / Real DeepSeek）**：默认 `MOCK_MODE=true` 即可完整演示 4 个典型财务场景，无需外部 API Key；切换 `MOCK_MODE=false` 可接入 DeepSeek 文本模型与视觉模型进行真实票据识别和中文审批解释。
- **确定性规则与大模型解耦**：业务规则（住宿标准、交通限额、培训/招待审批阈值、审批链路由与风险定级）由纯 Python 规则引擎确定性执行，LLM 仅负责在结构化结果之上生成可解释摘要，避免幻觉直接影响资金安全。
- **异步任务队列 + SSE 实时推送**：API 服务接收报销单后入队，后台 Worker 抢占并执行 LangGraph 工作流，前端通过 SSE（`EventSource`）实时订阅每个节点的执行状态与耗时。
- **人工审批中断与恢复（Human-in-the-Loop）**：命中超标、预算不足、高额或重复票据风险时自动生成串行审批记录并挂起任务；审批中心批准/拒绝后自动重新入队，由 `resume_after_approval` 完成拒绝收敛或幂等提交 ERP。
- **全链路可观测与评测闭环**：提供节点级 `trace_steps` 耗时记录、`audit_logs` 审计日志、Golden Dataset 评测脚本（`app.eval.run_eval`）与线上 Bad Case 归因面板。

---

## 项目架构

### 1. 总体系统架构

系统采用前后端分离与 **API + Worker 解耦** 架构，API 进程与 Worker 进程通过共享 SQLite（WAL 模式）中的任务表、事件表及业务表协同工作：

```mermaid
flowchart TB
    User["用户 / 审批人浏览器"] -->|"HTTP / SSE"| Web["Frontend Console\nReact 19 + Ant Design 6 + ECharts 6\n(Nginx :3000 / Vite :5173)"]
    Web -->|"/api/v1/* & /health"| API["Backend API Server\nFastAPI (:8000)"]

    API -->|"创建 Expense & Task\n查询状态 / 写入审批决策"| DB[("SQLite (WAL 模式)\nfinance_agent.db")]
    API -->|"轮询 task_events 推送 SSE"| Web

    Worker["Backend Async Worker\npython -m app.worker"] -->|"抢占 pending / resume_pending 任务"| DB
    Worker -->|"执行分析编排"| Graph["LangGraph Workflow\nexpense_graph.py"]

    Graph -->|"规则校验 / 预算核验 / 票据查重"| Services["Domain Services\nrules / budget / invoice"]
    Graph -->|"混合词法+哈希向量检索"| RAG["Policy Retriever\npolicy_retriever.py"]
    Graph -->|"生成审批结论说明"| LLM["DeepSeekClient\nMock / OpenAI SDK"]
    Services & RAG --> DB
    LLM -.->|"MOCK_MODE=false"| DeepSeek["DeepSeek API\n文本 & 视觉模型"]
```

### 2. LangGraph 报销审批工作流与异步恢复

```mermaid
flowchart LR
    Start(["Task 入队\nstatus=pending"]) --> N1["1. missing_documents\n缺失材料检查"]
    N1 --> N2["2. duplicate_check\n发票号/文件哈希查重"]
    N2 --> N3["3. policy_retrieval\n制度 RAG 检索"]
    N3 --> N4["4. policy_check\n确定性规则引擎校验"]
    N4 --> N5["5. budget_check\n部门与成本中心预算核验"]
    N5 --> N6["6. risk_check\n风险定级与审批链路由"]
    N6 --> N7["7. explain\n生成中文审批解释"]

    N7 --> D1{"存在缺失材料?"}
    D1 -->|"是"| EndMissing(["状态: missing_documents\n任务结束"])
    D1 -->|"否"| D2{"存在重复发票风险?"}
    D2 -->|"是"| WaitDup["生成 finance_reviewer 审批\nstatus=waiting_approval"]
    D2 -->|"否"| D3{"需要人工审批链?"}
    D3 -->|"是"| WaitChain["按顺序生成 approval_records\nstatus=waiting_approval"]
    D3 -->|"否 (低风险)"| SubmitERP["幂等写入 finance_submissions\n生成 ERP 凭证号"]

    WaitDup & WaitChain -->|"审批中心全部通过或任一拒绝"| Resume["Task 重新入队\ncurrent_step=approval_resume"]
    Resume -->|"Worker 执行 resume_after_approval"| D4{"存在拒绝记录?"}
    D4 -->|"是"| Rejected(["状态: rejected"])
    D4 -->|"否"| SubmitERP
    SubmitERP --> Done(["状态: submitted\n任务完成"])
```

---

## 技术栈

| 层级 | 技术选型 | 说明 |
| --- | --- | --- |
| **前端控制台** | React 19, TypeScript, Vite 7, Ant Design 6, ECharts 6, Zustand 5, React Router 7 | 7 个业务与可观测页面，支持 SSE 实时流式展示 |
| **API 服务** | Python 3.13, FastAPI, Uvicorn, Pydantic v2 | 提供 RESTful API、Header 租户上下文解析与 SSE 事件流 |
| **异步 Worker & 编排** | LangGraph (`StateGraph`), 自定义后台轮询 Worker | 支持线性分析编排与审批回调后的断点恢复（含无 LangGraph 降级兼容） |
| **数据存储** | SQLite (`PRAGMA journal_mode=WAL`) | 覆盖业务单据、预算、制度、发票、任务队列、Trace、审计与 Bad Case |
| **AI / 检索能力** | DeepSeek (`openai` SDK) + 自研轻量级混合检索 (`policy_retriever.py`) | 词法重合度 (0.6) + SHA256 哈希向量余弦相似度 (0.4) |
| **部署** | Docker, Docker Compose, Nginx | 3 容器编排：`api`、`worker`、`frontend`，共享持久化卷 `finance_data` |

---

## 目录结构

```text
finance-approval-agent-enterprise/
├── .env.example                       # 环境变量模板（Mock开关、DeepSeek配置、SQLite路径等）
├── docker-compose.yml                 # Docker Compose 服务编排（api / worker / frontend）
├── scripts/
│   ├── start-mac.sh                   # macOS / Linux 一键启动并初始化种子数据脚本
│   └── start-windows.ps1              # Windows PowerShell 一键启动并初始化种子数据脚本
├── backend/
│   ├── Dockerfile                     # Python 3.13-slim 后端镜像
│   ├── requirements.txt               # FastAPI / LangGraph / OpenAI / Pydantic 等依赖
│   └── app/
│       ├── main.py                    # FastAPI 入口、CORS 配置、/health 健康检查
│       ├── worker.py                  # 后台任务 Worker 主循环（认领与执行 Task）
│       ├── scripts_seed.py            # 数据库初始化与测试数据填充脚本
│       ├── core/
│       │   ├── config.py              # .env 加载与全局 Settings 配置
│       │   └── security.py            # 基于请求头的租户/员工/职级/部门上下文解析
│       ├── db/
│       │   ├── database.py            # SQLite WAL 连接管理与通用 CRUD 工具
│       │   └── schema.py              # 12 张核心数据表与索引 DDL 定义
│       ├── api/
│       │   ├── schemas.py             # 请求体 Pydantic 模型定义
│       │   └── router.py              # /api/v1/* 业务路由、SSE 事件流、审批与看板接口
│       ├── workflow/
│       │   └── expense_graph.py       # LangGraph 7 节点编排、状态落库、ERP 幂等提交与恢复
│       ├── services/
│       │   ├── rules.py               # 住宿/交通/培训/招待规则引擎、风险定级与审批链生成
│       │   ├── budget.py              # 部门成本中心预算余额检查
│       │   ├── invoice.py             # 发票查重（发票号/文件哈希）与视觉模型/Mock 提取
│       │   └── tasking.py             # 任务创建、原子认领、SSE 事件写入与节点 Trace 埋点
│       ├── rag/
│       │   └── policy_retriever.py    # 财务制度混合检索（词法 + 128维哈希向量余弦相似度）
│       ├── llm/
│       │   └── deepseek.py            # DeepSeek 客户端（含 Mock 模式中文解释生成器）
│       ├── fixtures/
│       │   └── mock_data.py           # 员工、预算、4项财务制度、4类经典 Mock 报销场景
│       └── eval/
│           └── run_eval.py            # Golden Dataset 自动化评测脚本
└── frontend/
    ├── Dockerfile                     # Node 22 构建 + Nginx 静态托管与反向代理
    ├── nginx.conf                     # /api/ 反向代理（关闭缓冲支持 SSE）与 SPA 路由
    ├── package.json                   # 前端依赖与构建脚本
    ├── vite.config.ts                 # 本地开发代理 /api -> http://localhost:8000
    └── src/
        ├── App.tsx                    # 主布局与 7 个功能页面路由导航
        ├── api/client.ts              # Fetch 封装（自动注入模拟身份 Header）与 EventSource
        ├── store/useAppStore.ts       # Zustand 全局任务与实时事件状态
        ├── types/index.ts             # TypeScript 接口类型定义
        ├── components/                # Chart.tsx (ECharts 封装) 与 StatusTag.tsx
        └── pages/
            ├── Dashboard.tsx          # 运行总览（统计指标、费用类型与风险分布图表）
            ├── ExpenseLab.tsx         # Expense Agent 实验室（触发 Mock 场景、实时 Steps 与事件流）
            ├── Approvals.tsx          # 审批中心（人工批准 / 拒绝与恢复驱动）
            ├── Policies.tsx           # 制度与预算中心
            ├── TraceExplorer.tsx      # 节点级 Trace 详情与延迟排查
            ├── Evaluation.tsx         # Golden Dataset 评测结果面板
            └── BadCases.tsx           # 线上 Bad Case 归因管理
```

---

## 核心模块与业务规则说明

### 1. 确定性规则与审批路由 (`backend/app/services/rules.py`)
- **住宿费 (`hotel`)**：按城市等级（北上广深为 `tier1`，其余为 `tier2`）与员工职级（`P5/P6/P7`）核定单晚限额（如一线城市 `P6` 标准为 `600` 元）。超标时标记未通过规则，进入 `department_manager -> finance_manager` 双审批。
- **市内交通 (`transport`)**：单笔 `200` 元以内且未超标、预算充足、无重复风险时，风险等级为 `low`，审批链为空，**自动幂等提交财务系统**。
- **业务招待 (`entertainment`)**：单笔超过 `3000` 元需增加 `finance_manager` 审批；若触发重复发票检测（`invoice_code` 或 `file_hash` 命中已存在发票），直接定为 `high` 风险并转交 `finance_reviewer` 复核。
- **培训费 (`training`)**：单笔 `>= 10000` 元需进入 `department_manager -> finance_manager -> vp` 审批；若部门对应成本中心预算不足，强制标记为 `high` 风险并阻断自动提交。

### 2. 数据模型 (`backend/app/db/schema.py`)
系统基于 SQLite 构建了 12 张表，覆盖业务、异步调度与可观测性：
- **基础主数据**：`employees`（员工信息）、`budgets`（部门成本中心预算）、`policies`（多版本财务制度）、`invoices`（历史发票库，含唯一索引 `idx_invoice_tenant_code`）。
- **审批流转与幂等**：`expenses`（报销主表）、`approval_records`（串行审批节点记录）、`finance_submissions`（基于 `idempotency_key` 唯一约束的 ERP 幂等提交记录）。
- **异步与可观测**：`tasks`（任务队列与断点状态）、`task_events`（SSE 增量事件流）、`trace_steps`（节点输入/输出与 `latency_ms`）、`audit_logs`（规则版本与决策审计）、`bad_cases`（异常案例库）。

### 3. 核心 API 端点 (`backend/app/api/router.py`)
- `GET /health`、`GET /api/v1/runtime`：健康检查与运行模式查询
- `GET /api/v1/mock-cases`、`POST /api/v1/expenses/mock`、`POST /api/v1/expenses`：获取示例场景及创建报销分析任务
- `POST /api/v1/invoices/extract`：发票结构化提取（Mock 或 DeepSeek 视觉模型）
- `GET /api/v1/tasks/{task_id}`、`GET /api/v1/tasks/{task_id}/events`：查询任务详情与 SSE 实时事件流
- `GET /api/v1/approvals`、`POST /api/v1/approvals/{approval_id}/decision`：审批列表查询与审批决策提交（自动触发流程恢复）
- `GET /api/v1/dashboard`、`GET /api/v1/policies`、`GET /api/v1/budgets`、`GET /api/v1/traces`、`GET /api/v1/evaluation`、`GET/POST /api/v1/bad-cases`：看板、制度预算、Trace、评测与 Bad Case 接口

---

## 快速开始

### 方式一：Docker Compose 一键启动（推荐）

系统内置跨平台启动脚本，会自动复制 `.env.example` 为 `.env`、构建并启动 `api`、`worker`、`frontend` 三个容器，并执行种子数据初始化：

- **Windows (PowerShell)**:
  ```powershell
  .\scripts\start-windows.ps1
  ```
- **macOS / Linux**:
  ```bash
  bash scripts/start-mac.sh
  ```

启动完成后访问：
- 前端控制台：<http://localhost:3000>
- 后端 Swagger 文档：<http://localhost:8000/docs>

### 方式二：本地开发环境启动

1. **配置环境变量**：
   ```bash
   cp .env.example .env
   ```
   若需启用真实 DeepSeek 推理与发票视觉识别，请将 `.env` 中的 `MOCK_MODE=false` 并填入 `DEEPSEEK_API_KEY`。

2. **启动后端 API 与 Worker（需分别在两个终端运行）**：
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m app.scripts_seed
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   另一个终端启动 Worker：
   ```bash
   cd backend
   python -m app.worker
   ```

3. **启动前端开发服务器**：
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   访问 <http://localhost:5173>（Vite 已配置 `/api` 与 `/health` 代理至 `http://localhost:8000`）。

---

## 自动化评测与验证

项目内置了面向 4 类基准报销场景（酒店超标、低风险打车、重复招待发票、培训预算不足）的 Golden Dataset 评测脚本：

```bash
cd backend
python -m app.eval.run_eval
```

也可直接在前端控制台的 **Evaluation** 页面实时查看各项用例的风险判定、审批链与通过状态。
