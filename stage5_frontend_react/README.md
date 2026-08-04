# Stage 5：React 前端开发

> **目标**：搭建流式聊天 UI，能实时渲染文字、工具调用状态和 ECharts 图表
>
> **预计时间**：1-2 周

---

## 📖 知识点地图

```
React 前端
├── 5.1 React + TypeScript 基础
│   ├── 组件（Function Component）
│   ├── Props & State (useState)
│   ├── 副作用 (useEffect)
│   ├── 引用 (useRef) ← 滚动、DOM 操作
│   └── 自定义 Hooks (useChat)
│
├── 5.2 Vite 与项目工程化
│   ├── 快速启动：npm create vite@latest
│   ├── 环境变量：VITE_API_BASE_URL
│   └── 构建优化：代码分割、懒加载
│
├── 5.3 SSE 接收与流式渲染 ⭐
│   ├── fetch-event-source 库的使用
│   ├── onmessage 回调处理不同类型消息
│   ├── 消息追加到状态（实现打字机效果）
│   └── 错误处理与断线重连
│
├── 5.4 ECharts 图表渲染 ⭐
│   ├── echarts-for-react 库
│   ├── 动态更新 option 数据
│   └── 响应式自适应宽高
│
└── 5.5 BI 专用 UI 组件
    ├── 聊天气泡（支持 Markdown 渲染）
    ├── 工具调用状态卡片（加载中/完成/失败）
    ├── 图表卡片（ECharts 嵌入聊天流中）
    └── 会话列表侧边栏
```

---

## 🔬 核心概念详解

### 概念一：React 状态与渲染的思维方式

React 最核心的思想：**UI = f(State)**（界面是状态的函数）

```tsx
// 当 messages 状态改变时，React 自动重新渲染界面
const [messages, setMessages] = useState<Message[]>([]);

// 收到 SSE 新 chunk，追加到最后一条消息
const appendChunk = (chunk: string) => {
  setMessages(prev => {
    const last = prev[prev.length - 1];
    return [...prev.slice(0, -1), { ...last, content: last.content + chunk }];
  });
};
```

---

### 概念二：SSE 前端接收（关键代码）

```tsx
import { fetchEventSource } from "@microsoft/fetch-event-source";

const startChat = async (message: string) => {
  await fetchEventSource("/chat/stream", {
    method: "GET",
    
    onmessage(event) {
      if (event.data === "[DONE]") {
        setIsLoading(false);
        return;
      }
      
      const data = JSON.parse(event.data);
      
      switch (data.type) {
        case "text":
          appendChunk(data.content);  // 流式追加文字
          break;
        case "tool_call":
          addToolCallStatus(data.tool, "running");  // 显示工具调用中
          break;
        case "chart":
          addChartMessage(data.option);  // 渲染 ECharts 图表
          break;
      }
    },
    
    onerror(err) {
      console.error("SSE 连接错误:", err);
    }
  });
};
```

---

### 概念三：聊天消息的数据结构设计

```typescript
// 消息类型定义（TypeScript）
type MessageType = "text" | "tool_call" | "chart" | "error";

interface Message {
  id: string;
  role: "user" | "assistant";
  type: MessageType;
  content?: string;        // 文字内容
  toolName?: string;       // 工具名称
  toolStatus?: "running" | "done" | "error";  // 工具状态
  chartOption?: object;    // ECharts 配置
  createdAt: Date;
}
```

---

## ⚠️ 常见踩坑记录

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | SSE 收到消息后状态更新慢 | 打字机效果卡顿 | 用 `useRef` 缓存最新消息，避免 closure 陈旧引用 |
| 2 | ECharts 在暗色主题下字体颜色看不到 | 图表渲染后全是白色文字 | 初始化时设置 `theme: "dark"` 或手动配置颜色 |
| 3 | 聊天界面不自动滚动到底部 | 新消息在视口外，用户看不到 | `useEffect` 监听 messages，用 `ref.scrollIntoView()` |
| 4 | Markdown 渲染 XSS 风险 | 用户或 AI 输出的内容包含 script 标签 | 用 `react-markdown` + `rehype-sanitize` 过滤 |
| 5 | 移动端 ECharts 宽度溢出 | 图表超出屏幕宽度 | 图表容器设 `width: 100%; overflow: hidden` |

---

## 🛠️ 实战练习

1. **创建 React 项目**：`npm create vite@latest bi-chat-demo -- --template react-ts`
2. **[ChatBubble.tsx](./demo/src/components/ChatBubble.tsx)** — 聊天气泡组件
3. **[useSSEChat.ts](./demo/src/hooks/useSSEChat.ts)** — SSE 流式聊天 Hook
4. **[ChartCard.tsx](./demo/src/components/ChartCard.tsx)** — ECharts 图表卡片组件
5. **[ChatPage.tsx](./demo/src/pages/ChatPage.tsx)** — 完整聊天页面

---

## ✅ 本阶段完成标准

- [ ] 能搭建一个 React 项目，包含可用的聊天界面
- [ ] 能通过 SSE 接收后端流式数据，实现打字机效果
- [ ] 能在聊天流中嵌入渲染 ECharts 图表
- [ ] 对照 bi-buddy 的 `frontend/src/pages/` 目录，理解页面结构

完成后进入 → **[Stage 6: 全栈集成与部署](../stage6_integration/README.md)**
