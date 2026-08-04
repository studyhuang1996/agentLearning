# Stage 2：FastAPI 后端开发

> **目标**：能用 FastAPI 搭建 RESTful API 服务，并实现 SSE 流式推送
>
> **预计时间**：1-2 周

---

## 📖 知识点地图

```
FastAPI 后端
├── 2.1 FastAPI 基础
│   ├── 路由定义 (@app.get / @app.post)
│   ├── Pydantic 请求/响应模型
│   ├── 依赖注入 (Depends)
│   └── 异步处理 (async/await)
│
├── 2.2 数据库集成
│   ├── SQLAlchemy 2.0 ORM
│   ├── 模型定义 (Column, relationship)
│   ├── Session 管理 (get_db 依赖注入)
│   └── Alembic 数据库迁移
│
├── 2.3 分层架构
│   ├── API 层（接收请求，返回响应）
│   ├── Service 层（业务逻辑）
│   └── Repository 层（数据库 CRUD）
│
└── 2.4 SSE 流式推送 ⭐
    ├── StreamingResponse 的使用
    ├── async generator 生成器
    ├── SSE 数据格式（data: ...\n\n）
    └── 前端 EventSource API 接收
```

---

## 🔬 核心概念详解

### 概念一：分层架构（API → Service → Repository）

这是 bi-buddy 项目最重要的设计规范！

```
HTTP 请求
    ↓
API 层 (api/)          ← 只负责: 接收参数、调用 Service、返回响应
    ↓                    禁止写业务逻辑！
Service 层 (services/) ← 只负责: 业务逻辑、数据处理、调用 Repository
    ↓                    禁止直接操作数据库！
Repository 层 (repositories/) ← 只负责: 数据库 CRUD 操作
    ↓
数据库 (MySQL/PostgreSQL)
```

**为什么要分层？**
- 每层只负责一件事（单一职责原则）
- 方便单元测试（可以 mock Repository 测试 Service）
- 代码复用（同一 Repository 可被多个 Service 调用）

---

### 概念二：Pydantic 数据验证

Pydantic 是 FastAPI 的核心组件，负责请求/响应数据的验证和序列化：

```python
class ChatRequest(BaseModel):
    message: str          # 必填，字符串
    expert_id: int        # 必填，整数
    session_id: str | None = None  # 可选，默认 None
```

请求进来时，FastAPI 自动用 Pydantic 验证数据类型，如果不匹配就返回 422 错误。

---

### 概念三：SSE（Server-Sent Events）流式推送

这是 BI Buddy 流式聊天的底层技术！

```
后端 FastAPI                    前端 React
│                               │
│ ← HTTP GET /chat/stream ────  │ (建立 SSE 连接)
│                               │
│ data: {"type":"text","content":"正在"}\n\n ──→ │
│ data: {"type":"text","content":"查询"}\n\n ──→ │
│ data: {"type":"tool","name":"query_database"}\n\n ──→ │
│ data: {"type":"chart","option":{...}}\n\n ──→ │
│ data: [DONE]\n\n ──────────────────────────→ │ (结束)
```

SSE 的特点：
- 单向推送（服务器 → 客户端）
- 基于普通 HTTP，不需要 WebSocket
- 天然支持断线重连
- 每条消息格式：`data: 内容\n\n`

---

## ⚠️ 常见踩坑记录

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | Session 不关闭 | 数据库连接池耗尽，服务崩溃 | 用 `try/finally` 或依赖注入自动关闭 |
| 2 | N+1 查询问题 | 查询专家列表时每个专家再查一次配置 | 用 SQLAlchemy 的 `joinedload` 预加载 |
| 3 | SSE 被 Nginx 缓冲 | 流式数据不实时，卡顿或一次性全部出来 | Nginx 配置 `proxy_buffering off` |
| 4 | 跨域 CORS 错误 | 前端请求被浏览器拦截 | FastAPI 加 `CORSMiddleware` 允许前端域名 |
| 5 | 异步混用同步函数 | `await` 调用了同步函数导致阻塞 | 数据库操作用 `run_in_executor` 或用 asyncpg |

---

## 🛠️ 实战练习

1. **[01_fastapi_hello.py](./01_fastapi_hello.py)** — 第一个 FastAPI 应用
2. **[02_pydantic_models.py](./02_pydantic_models.py)** — Pydantic 数据模型
3. **[03_sqlalchemy_crud.py](./03_sqlalchemy_crud.py)** — SQLAlchemy ORM 基础 CRUD
4. **[04_layered_architecture/](./04_layered_architecture/)** — 完整三层架构示例
5. **[05_sse_streaming.py](./05_sse_streaming.py)** — SSE 流式推送实现

---

## ✅ 本阶段完成标准

- [ ] 能写一个有增删改查接口的 FastAPI 应用
- [ ] 理解三层架构的分工，知道什么代码放哪里
- [ ] 能实现一个 SSE 端点，流式推送文字给前端
- [ ] 对照 bi-buddy 的 `api/` 目录，能理解每个文件的职责

完成后进入 → **[Stage 3: Agent 编排框架](../stage3_agent_framework/README.md)**
