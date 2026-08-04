"""
练习 2：流式输出（Streaming）—— 打字机效果的实现原理

【学习目标】
- 理解 stream=True 参数的作用
- 理解 chunk-based 的响应处理
- 理解 finish_reason 的含义
- 为后面 SSE (Server-Sent Events) 奠定基础

【原理解释】
普通调用：等模型生成完 → 一次性返回全部内容（用户要等很久）
流式调用：模型生成一个 token → 立刻推送给你 → 继续生成（实时看到效果）

这个机制对 BI Agent 非常重要：
- 查询数据库时，用户能实时看到"正在查询..."的状态
- 图表渲染时，用户能看到推导过程而不是干等
"""

import os
import sys
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL = os.getenv("MODEL", "qwen-plus")


def stream_chat(user_message: str, system: str = "你是一个数据分析助手。"):
    """
    流式调用大模型，实时打印输出
    
    返回：完整的回复文本（拼接所有 chunk 得到的）
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_message},
    ]
    
    # stream=True 开启流式模式
    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        stream=True,   # ← 关键参数！
    )
    
    full_response = ""
    print("助手：", end="", flush=True)
    
    for chunk in stream:
        # 每个 chunk 可能包含：
        # 1. 正常的文字 delta → delta.content 有值
        # 2. 结束信号 → finish_reason = "stop"
        # 3. Tool Call 触发 → delta.tool_calls 有值（下一个练习讲）
        
        choice = chunk.choices[0]
        
        if choice.finish_reason is not None:
            # "stop"  = 正常结束
            # "length" = 超过 max_tokens 被截断
            # "tool_calls" = 模型要调用工具
            print(f"\n[结束原因: {choice.finish_reason}]")
            break
        
        delta_content = choice.delta.content
        if delta_content:
            print(delta_content, end="", flush=True)  # flush=True 确保实时输出
            full_response += delta_content
            time.sleep(0.01)  # 模拟打字机视觉效果（实际不需要）
    
    print()  # 换行
    return full_response


# ===================== 演示 =====================
print("=" * 50)
print("流式输出演示")
print("=" * 50)

result = stream_chat(
    "请详细解释 BI 系统中「同比」和「环比」的区别，并举两个业务例子。",
    system="你是一个专业的数据分析师，擅长数据指标解读。"
)

print(f"\n[完整回复长度：{len(result)} 字]")

print()
print("=" * 50)
print("🔑 关键理解：")
print("  - stream=True 后，模型不是一次性返回，而是分 chunk 返回")
print("  - 每个 chunk 里的 delta.content 是新增的文字片段")
print("  - 你需要自己把所有 chunk 拼接成完整回复")
print("  - 后面的 FastAPI SSE 就是把这个 chunk 实时推送给前端")
