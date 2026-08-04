# Stage 3：Agent 编排框架

> **目标**：理解 LangChain/LangGraph 框架，能用它构建可复用、状态完整的 Agent
>
> **预计时间**：1-2 周

---

## 📖 知识点地图

```
Agent 编排
├── 3.1 为什么需要 Agent 框架？
│   ├── 裸调 API 的问题：代码重复、状态管理难
│   ├── LangChain：工具、记忆、链的抽象
│   └── LangGraph：基于图的状态机，处理复杂流程
│
├── 3.2 LangChain 核心概念
│   ├── ChatModel（模型封装）
│   ├── Tool（工具封装）
│   ├── PromptTemplate（提示词模板）
│   └── Memory（对话记忆）
│
├── 3.3 LangGraph 核心概念 ⭐
│   ├── State（状态定义）
│   ├── Node（节点/函数）
│   ├── Edge（边/流转条件）
│   └── Graph（完整图组装）
│
└── 3.4 bi-buddy 的 deepagents 框架
    ├── Agent 初始化与工具注册
    ├── 中间件（Middleware）拦截与日志
    └── 流式输出的集成
```

---

## 🔬 核心概念详解

### 概念一：为什么要用 Agent 框架？

你在 Stage 1 已经实现了 Tool Calling 循环，但有以下问题：
- 每次都要手写循环、消息历史管理、错误处理
- 很难扩展（新增一个工具要改很多地方）
- 没有内置的观察、日志、追踪能力

Agent 框架（LangChain/LangGraph）解决这些问题：
```python
# 没有框架：100 行代码
# 有了框架：
from langchain.agents import create_tool_calling_agent, AgentExecutor

agent = create_tool_calling_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
result = executor.invoke({"input": "查一下销售额"})
```

---

### 概念二：LangGraph 状态机

LangGraph 把 Agent 工作流定义为一个**有向图**：

```
节点 A（调用模型）
    ↓
条件判断：需要工具吗？
    ├── 是 → 节点 B（执行工具）→ 回到 节点 A
    └── 否 → 节点 C（生成最终答案）→ 结束
```

BI Buddy 用这种图来处理复杂的多步数据分析流程：
- 查表结构 → 查数据 → 生成图表 → 汇总回答

---

### 概念三：bi-buddy 的 deepagents

查看项目中的 Agent 实现：
- [backend/app/agent/chat_model.py](../backend/app/agent/chat_model.py) ← Agent 主循环
- [backend/app/agent/deepagent/](../backend/app/agent/deepagent/) ← deepagents 框架集成
- [backend/app/agent/middleware/](../backend/app/agent/middleware/) ← 中间件（日志、Token 计数）

---

## ⚠️ 常见踩坑记录

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | LangChain 版本迭代太快 | 看博客的代码跑不通 | 用 `langchain==0.3.x` 指定版本，看官方文档 |
| 2 | 工具描述写得太模糊 | 模型不知道何时调用工具，随便乱调 | 工具 description 要精确描述用途、输入格式、使用场景 |
| 3 | 工具返回数据太大 | Token 爆炸，Context Window 超限 | 工具结果做截断，返回摘要而非完整数据 |
| 4 | Agent 状态在请求间共享 | 用户 A 的对话污染用户 B | 每次请求创建独立的 Agent 实例 |
| 5 | 工具报错没有优雅处理 | 一个工具报错整个 Agent 崩溃 | 工具内部 try/except，返回友好错误信息 |

---

## 🛠️ 实战练习

1. **[01_langchain_basics.py](./01_langchain_basics.py)** — LangChain 基础概念
2. **[02_langchain_tools.py](./02_langchain_tools.py)** — LangChain 工具封装与注册
3. **[03_langgraph_basic.py](./03_langgraph_basic.py)** — LangGraph 状态图基础
4. **[04_bi_agent_with_framework.py](./04_bi_agent_with_framework.py)** — 用 LangChain 重构 Stage1 的 BI Agent

---

## ✅ 本阶段完成标准

- [ ] 能用 LangChain 的 `@tool` 装饰器定义工具
- [ ] 理解 LangGraph 的 State → Node → Edge 工作原理
- [ ] 读懂 bi-buddy 的 `chat_model.py` 主循环
- [ ] 能解释 deepagents 框架相比裸调 API 的优势

完成后进入 → **[Stage 4: Tools 工具层与数据库](../stage4_tools_and_db/README.md)**
