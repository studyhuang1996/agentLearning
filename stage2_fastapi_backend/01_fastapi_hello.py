"""
练习 1：第一个 FastAPI 应用 + SSE 流式推送

【学习目标】
- 掌握 FastAPI 路由、Pydantic 模型、async/await
- 实现 SSE 流式推送，与大模型流式输出结合
- 理解 CORS 配置（前端跨域访问的必要配置）

【运行方式】
1. pip install fastapi uvicorn python-dotenv openai
2. python 01_fastapi_hello.py
3. 访问 http://localhost:8001/docs 查看 API 文档（FastAPI 自动生成！）
4. 测试 SSE：curl -N http://localhost:8001/chat/stream?message=你好

【对照项目文件】
- backend/app/main.py        ← 应用入口，包含 CORS 配置
- backend/app/api/           ← 路由定义
"""

import os
import json
import asyncio
from openai import AsyncOpenAI
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import uvicorn

load_dotenv()

# ===================== 创建 FastAPI 应用 =====================
app = FastAPI(
    title="BI Buddy 学习演示",
    description="Stage 2 练习：FastAPI + SSE 流式推送",
    version="0.1.0",
)

# ⭐ CORS 配置 —— 允许前端跨域访问（开发环境）
# 如果不配置这个，前端 React 应用会因为跨域被浏览器拒绝
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # 生产环境请替换成具体域名！
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 使用异步客户端（在 FastAPI 的 async 函数中必须用 Async 版本）
client = AsyncOpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL = os.getenv("MODEL", "qwen-plus")


# ===================== Pydantic 数据模型 =====================
class ChatRequest(BaseModel):
    message: str
    system: str = "你是一个专业的数据分析助手。"


class ChatResponse(BaseModel):
    content: str
    tokens_used: int


# ===================== 普通 API 接口 =====================
@app.get("/health")
async def health_check():
    """健康检查接口（监控系统用）"""
    return {"status": "ok", "service": "bi-buddy-learning"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """普通聊天接口（等待完整响应后返回）"""
    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": request.system},
            {"role": "user", "content": request.message},
        ]
    )
    return ChatResponse(
        content=response.choices[0].message.content,
        tokens_used=response.usage.total_tokens,
    )


# ===================== SSE 流式接口 ⭐ =====================
@app.get("/chat/stream")
async def chat_stream(message: str, system: str = "你是一个数据分析助手。"):
    """
    SSE 流式聊天接口
    
    SSE (Server-Sent Events) 格式：
    - 每条消息格式：data: 内容\n\n
    - 结束信号：data: [DONE]\n\n
    """
    async def event_generator():
        """异步生成器：每产生一个 chunk 就 yield 出去"""
        try:
            stream = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": message},
                ],
                stream=True,
            )
            
            async for chunk in stream:
                choice = chunk.choices[0]
                
                if choice.finish_reason == "stop":
                    # 发送结束信号
                    yield f"data: [DONE]\n\n"
                    break
                
                delta_content = choice.delta.content
                if delta_content:
                    # SSE 格式：每条消息以 "data: " 开头，以 "\n\n" 结尾
                    # 我们用 JSON 格式发送，方便前端解析类型
                    event_data = json.dumps({
                        "type": "text",
                        "content": delta_content,
                    }, ensure_ascii=False)
                    yield f"data: {event_data}\n\n"
        
        except Exception as e:
            # 发送错误消息
            error_data = json.dumps({"type": "error", "message": str(e)})
            yield f"data: {error_data}\n\n"
    
    # StreamingResponse + media_type="text/event-stream" 是 SSE 的标准返回方式
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",   # 告诉 Nginx 不要缓冲（重要！）
        }
    )


# ===================== 演示：模拟 BI 查询的多步骤流式推送 =====================
@app.get("/bi/analyze/stream")
async def bi_analyze_stream(question: str):
    """
    模拟 BI Agent 的多步骤流式推送
    演示不同类型的 SSE 消息：思考步骤、工具调用、最终回答
    """
    async def bi_event_generator():
        # 步骤 1：思考
        yield f"data: {json.dumps({'type': 'thinking', 'content': '正在分析你的问题...'})}\n\n"
        await asyncio.sleep(0.5)
        
        # 步骤 2：工具调用
        yield f"data: {json.dumps({'type': 'tool_call', 'tool': 'list_tables', 'status': 'running'})}\n\n"
        await asyncio.sleep(0.8)
        yield f"data: {json.dumps({'type': 'tool_result', 'tool': 'list_tables', 'result': ['sales', 'users']})}\n\n"
        await asyncio.sleep(0.3)
        
        yield f"data: {json.dumps({'type': 'tool_call', 'tool': 'query_database', 'status': 'running'})}\n\n"
        await asyncio.sleep(1.0)
        yield f"data: {json.dumps({'type': 'tool_result', 'tool': 'query_database', 'result': '查询成功，共 9 行数据'})}\n\n"
        
        # 步骤 3：流式文字回复
        answer = "根据查询结果，上个月总销售额为 **158 万元**，环比增长 12.3%。"
        for char in answer:
            yield f"data: {json.dumps({'type': 'text', 'content': char})}\n\n"
            await asyncio.sleep(0.05)
        
        # 步骤 4：图表数据
        chart_option = {
            "title": {"text": "月度销售趋势"},
            "xAxis": {"data": ["1月", "2月", "3月"]},
            "series": [{"type": "bar", "data": [120000, 135000, 145000]}],
        }
        yield f"data: {json.dumps({'type': 'chart', 'option': chart_option})}\n\n"
        
        yield f"data: [DONE]\n\n"
    
    return StreamingResponse(
        bi_event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ===================== 启动入口 =====================
if __name__ == "__main__":
    print("🚀 启动 BI Buddy 学习演示服务...")
    print("📖 API 文档：http://localhost:8001/docs")
    print("🔍 测试 SSE：curl -N 'http://localhost:8001/chat/stream?message=你好'")
    print("📊 测试 BI 流：curl -N 'http://localhost:8001/bi/analyze/stream?question=分析销售额'")
    uvicorn.run(app, host="0.0.0.0", port=8001, reload=False)
