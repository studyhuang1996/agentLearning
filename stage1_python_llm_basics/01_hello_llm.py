"""
练习 1：第一次调用大模型 API

【学习目标】
- 理解 openai SDK 的基本调用方式
- 理解 messages 的结构（system/user/assistant）
- 理解响应的解析方式

【使用前准备】
1. pip install openai python-dotenv
2. 在 learning/ 目录下创建 .env 文件，填入：
   MODEL=qwen-plus  (或其他模型)
   BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1  (阿里云 Qwen)
   API_KEY=你的Key

【注意事项】
- 建议使用国内模型（Qwen / DeepSeek / GLM），避免网络问题
- 也可以使用本地 Ollama 服务（BASE_URL=http://localhost:11434/v1, API_KEY=ollama）
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

# ✅ 从环境变量读取配置，绝对不要把 API Key 硬编码在代码里！
load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

MODEL = os.getenv("MODEL", "qwen-plus")

# ===================== 基础调用 =====================
print("=" * 50)
print("示例 1：最简单的对话调用")
print("=" * 50)

# messages 是一个列表，每个元素是一条消息
# role: system（系统提示） / user（用户输入） / assistant（模型回复）
messages = [
    {
        "role": "system",
        "content": "你是一个专业的数据分析师，擅长解读业务数据。回答简洁专业。"
    },
    {
        "role": "user",
        "content": "什么是同比增长率？请用一句话解释，并给个计算公式"
    }
]

response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
)

# 解析响应结构：response.choices[0].message.content
answer = response.choices[0].message.content
print(f"模型回复：{answer}")
print()

# 打印 Token 使用量（很重要，用于成本控制）
usage = response.usage
print(f"Token 消耗：输入={usage.prompt_tokens}, 输出={usage.completion_tokens}, 合计={usage.total_tokens}")

# ===================== 多轮对话 =====================
print()
print("=" * 50)
print("示例 2：多轮对话（保持上下文）")
print("=" * 50)

conversation_history = [
    {
        "role": "system",
        "content": "你是一个 BI 数据分析助手。"
    }
]

questions = [
    "我们公司上月销售额下降了 20%，可能的原因有哪些？",
    "针对你说的第一个原因，我应该怎么分析？",
]

for question in questions:
    print(f"\n用户：{question}")
    conversation_history.append({"role": "user", "content": question})
    
    response = client.chat.completions.create(
        model=MODEL,
        messages=conversation_history,  # 每次都传完整历史！
    )
    
    reply = response.choices[0].message.content
    print(f"助手：{reply[:200]}...")  # 只打印前200字
    
    # 把模型的回复加入历史，这样下一轮模型才能记住上一轮
    conversation_history.append({"role": "assistant", "content": reply})

print("\n✅ 示例运行完成！")
print("🔑 关键理解：模型本身是无状态的，你需要每次把完整历史传给它")
