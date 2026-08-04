"""
练习 3：Tool Calling 基础 —— 让大模型调用你的函数

【学习目标】
- 理解 tools 参数的 JSON Schema 结构
- 理解模型如何返回 tool_calls
- 理解如何执行函数并把结果传回模型

【核心原理图】

  你          大模型
  |                |
  |─── messages + tools ──>|   (告诉模型有哪些工具可用)
  |                |
  |<── tool_calls ────────|   (模型决定要调用哪个工具，传什么参数)
  |                |
  |  [你执行函数，得到结果]
  |                |
  |─── 结果作为消息传回 ──>|   (把函数执行结果告诉模型)
  |                |
  |<── 最终回复 ───────────|   (模型基于结果生成自然语言回复)
  
关键点：模型自己不能执行函数！它只能"声明"要调用什么，实际执行是你的代码来做的。
"""

import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL = os.getenv("MODEL", "qwen-plus")


# ===================== Step 1：定义你的实际 Python 函数 =====================

def get_weather(city: str, unit: str = "celsius") -> dict:
    """模拟天气查询（实际项目中这里是真实的 API 调用）"""
    mock_data = {
        "北京": {"temp": 28, "condition": "晴天", "humidity": 45},
        "上海": {"temp": 32, "condition": "多云", "humidity": 78},
        "广州": {"temp": 35, "condition": "雷阵雨", "humidity": 90},
    }
    data = mock_data.get(city, {"temp": 25, "condition": "未知", "humidity": 60})
    unit_label = "°C" if unit == "celsius" else "°F"
    temp = data["temp"] if unit == "celsius" else data["temp"] * 9 / 5 + 32
    return {
        "city": city,
        "temperature": f"{temp}{unit_label}",
        "condition": data["condition"],
        "humidity": f"{data['humidity']}%",
    }


def calculate(expression: str) -> dict:
    """执行数学计算"""
    try:
        result = eval(expression)  # 实际项目中不要用 eval，用 ast.literal_eval 或 sympy
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": str(e)}


# ===================== Step 2：告诉模型有哪些工具可用 =====================
# 这里用 JSON Schema 格式描述工具的"说明书"
# 模型读取这个描述来决定何时调用、传什么参数

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",                        # 函数名（必须和 Python 函数名一致）
            "description": "查询指定城市的天气信息",      # 告诉模型这个工具是干什么的（很重要！）
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、广州"
                    },
                    "unit": {
                        "type": "string",
                        "enum": ["celsius", "fahrenheit"],
                        "description": "温度单位，默认 celsius（摄氏度）"
                    }
                },
                "required": ["city"],   # 必填参数
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "执行数学计算，支持加减乘除、括号、幂运算等",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，例如：(100 + 200) * 1.13"
                    }
                },
                "required": ["expression"],
            }
        }
    }
]

# 工具名称 → 实际 Python 函数 的映射表
TOOL_FUNCTIONS = {
    "get_weather": get_weather,
    "calculate": calculate,
}


# ===================== Step 3：实现 Tool Calling 一次循环 =====================

def chat_with_tools(user_message: str):
    """演示单次 Tool Calling 的完整过程"""
    print(f"\n用户：{user_message}")
    print("-" * 40)
    
    messages = [
        {"role": "system", "content": "你是一个助手，可以查天气和做计算。"},
        {"role": "user", "content": user_message},
    ]
    
    # 第一次调用：传入工具定义，看模型是否要调用工具
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",  # auto=让模型自己决定是否调用; required=强制调用; none=不调用
    )
    
    choice = response.choices[0]
    msg = choice.message
    
    # 检查模型是否要调用工具
    if choice.finish_reason == "tool_calls" and msg.tool_calls:
        print(f"[模型决定调用工具]")
        
        # 把模型的回复（包含 tool_calls 意图）加入对话历史
        messages.append(msg)
        
        # 执行每个工具调用
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)  # 字符串 → dict
            
            print(f"  调用工具: {tool_name}({tool_args})")
            
            # 执行实际的 Python 函数
            func = TOOL_FUNCTIONS.get(tool_name)
            if func:
                result = func(**tool_args)
            else:
                result = {"error": f"工具 {tool_name} 不存在"}
            
            print(f"  工具结果: {result}")
            
            # ⭐ 关键：把工具结果作为 tool 角色的消息追加到历史
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,    # 必须和 tool_call.id 对应！
                "content": json.dumps(result, ensure_ascii=False),
            })
        
        # 第二次调用：把工具结果传回，让模型生成最终自然语言回复
        final_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )
        
        final_answer = final_response.choices[0].message.content
        print(f"\n助手最终回复：{final_answer}")
    
    else:
        # 模型直接回答，不需要调用工具
        print(f"助手（直接回复）：{msg.content}")


# ===================== 运行演示 =====================
print("=" * 50)
print("Tool Calling 基础演示")
print("=" * 50)

# 测试：会触发工具调用
chat_with_tools("北京今天天气怎么样？")
chat_with_tools("帮我算一下 (1234 + 5678) * 0.13 是多少？")

# 测试：不触发工具调用
chat_with_tools("你好，请问你能做什么？")

print()
print("=" * 50)
print("🔑 关键理解：")
print("  1. tools 参数是工具的「说明书」，模型通过它学会何时调用")
print("  2. 模型返回 tool_calls 只是「声明」要调用，你得自己执行函数")
print("  3. 工具结果必须用 role='tool' 加 tool_call_id 传回给模型")
print("  4. 这就是 BI Buddy 里 query_database 工具调用的本质！")
