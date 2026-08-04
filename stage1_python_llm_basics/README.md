# Stage 1：Python + LLM API 基础

> **目标**：能独立调用大模型 API，理解 Prompt、Tool Calling、流式输出的工作机制
>
> **预计时间**：1-2 周（建议每天 1-2 小时）

---

## 📖 知识点地图

```
LLM 调用
├── 1.1 大模型基础概念
│   ├── Token 是什么
│   ├── Prompt / System Message / User Message
│   ├── Temperature & Top-p 参数
│   └── Context Window（上下文窗口限制）
│
├── 1.2 Python 环境与 openai 库
│   ├── 安装 openai / httpx
│   ├── 调用 chat.completions.create()
│   └── 解析响应结构 (choices[0].message)
│
├── 1.3 流式输出 (Stream)
│   ├── stream=True 参数
│   ├── 逐 chunk 打印（实现打字机效果）
│   └── finish_reason 判断结束
│
└── 1.4 Tool Calling（工具调用）⭐ 核心
    ├── tools 参数结构（JSON Schema 格式定义工具）
    ├── 大模型返回 tool_calls 的结构
    ├── 手动执行函数并把结果回传给模型
    └── 完整的 Tool Calling 循环
```

---

## 🔬 核心概念详解

### 概念一：Token 是什么？

大模型不处理「字」，它处理的是「Token」。Token 是文字的最小片段：
- 英文单词 `hello` ≈ 1 个 Token
- 中文 `你好` ≈ 2 个 Token（每个汉字约 1-2 个 Token）
- 一般 1000 个汉字 ≈ 1500-2000 个 Token

**为什么重要？**
- 计费按 Token 数计算（输入 + 输出都算）
- 每个模型有最大 Token 限制（Context Window），超出就会丢失早期的对话内容
- BI Buddy 项目在 `utils/` 里有专门的 Token 计算模块

---

### 概念二：Prompt 三件套

```
System Message  →  给模型设定「人格、角色、行为规范」
User Message    →  用户说的话
Assistant Message → 模型的回复（对话历史）
```

这三类消息组成了「对话上下文」，每次调用 API 都需要把**完整的历史对话**传进去，因为模型本身是「无状态」的。

**BI Buddy 在哪里**：查看 [`backend/app/agent/prompts.py`](../backend/app/agent/prompts.py) 看专家的 System Prompt 是如何设计的。

---

### 概念三：Tool Calling 全流程（⭐ 最重要）

这是 BI Buddy 的核心机制，必须完全掌握！

```
┌─────────────────────────────────────────────────────────────┐
│  用户: "帮我查一下上个月的总销售额"                          │
│                              ↓                              │
│  模型思考: 我需要调用 query_database 工具来查询数据库        │
│                              ↓                              │
│  模型返回: tool_calls = [{                                   │
│    "name": "query_database",                                 │
│    "args": {"sql": "SELECT SUM(amount) FROM orders          │
│              WHERE month = '2024-06'"}                       │
│  }]                                                         │
│                              ↓                              │
│  你的代码: 接到 tool_calls，执行 Python 函数去真实查库       │
│                              ↓                              │
│  把查询结果回传给模型: "销售额为 1,234,567 元"               │
│                              ↓                              │
│  模型最终回复: "上个月总销售额为 **123 万元**，..."          │
└─────────────────────────────────────────────────────────────┘
```

---

## ⚠️ 常见踩坑记录 (PITFALLS)

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | API Key 硬编码 | 代码上传 GitHub 后 Key 泄露 | 始终从环境变量读取，用 `python-dotenv` |
| 2 | 忘记把 Tool 结果回传给模型 | 模型永远在第一步停住，或报错 | Tool Call 后必须追加一条 `role: "tool"` 的 Message |
| 3 | 国内网络问题 | OpenAI API 连不上 | 用 Qwen/DeepSeek 等国产模型或配置代理 |
| 4 | 模型一直乱调工具 | Agent 陷入无限循环调用工具 | 设置 `max_iterations` 上限，检查工具描述是否清晰 |
| 5 | 流式输出 tool_calls 拼接错误 | stream=True 时 tool_calls 需要拼接 delta | 正确累积每个 chunk 的 delta.tool_calls |

---

## 🛠️ 实战练习

按顺序运行以下练习文件：

1. **[01_hello_llm.py](./01_hello_llm.py)** — 第一次调用大模型 API
2. **[02_stream_output.py](./02_stream_output.py)** — 实现打字机效果流式输出
3. **[03_tool_calling_basic.py](./03_tool_calling_basic.py)** — 基础 Tool Calling（让模型调用一个天气函数）
4. **[04_tool_calling_loop.py](./04_tool_calling_loop.py)** — 完整的 Tool Calling 循环（多轮调用）
5. **[05_bi_query_demo.py](./05_bi_query_demo.py)** — BI 场景：让模型生成 SQL 并查询数据库

---

## ✅ 本阶段完成标准

- [ ] 能不看文档，独立写出一个带 Tool Calling 的 Python 脚本
- [ ] 理解为什么 Tool 结果必须作为 Message 传回给模型
- [ ] 能用流式输出实现打字机效果
- [ ] 对照 bi-buddy 的 `chat_model.py`，能读懂 Agent 的主循环逻辑

完成后进入 → **[Stage 2: FastAPI 后端开发](../stage2_fastapi_backend/README.md)**
