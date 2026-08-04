"""
练习 4：完整的 Tool Calling 循环（多轮工具调用）

【学习目标】
- 理解 Agent 的 ReAct 思考循环
- 实现支持多步工具调用的完整循环
- 理解如何控制循环终止条件

【核心概念：ReAct 循环】

ReAct = Reasoning + Acting

  循环开始
     ↓
  [Reason] 模型思考：我需要什么信息？需要调用工具吗？
     ↓
  [Act] 如果需要 → 调用工具，执行，把结果加入历史
     ↓
  [Observe] 模型观察工具结果，继续思考
     ↓
  [Done?] 如果不需要工具了 → 输出最终答案，循环结束

BI Buddy 里的 Agent 就是这样工作的：
  用户问"销售额怎么样" → 查表结构 → 生成SQL → 查数据库 → 生成ECharts图 → 回答用户
"""

import os
import json
import sqlite3
import tempfile
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)
MODEL = os.getenv("MODEL", "qwen-plus")

# ===================== 准备一个内存 SQLite 数据库（模拟业务数据库）=====================

def setup_mock_database():
    """创建一个内存 SQLite 数据库，包含销售数据"""
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    
    # 创建销售表
    cursor.execute("""
        CREATE TABLE sales (
            id INTEGER PRIMARY KEY,
            month TEXT,
            region TEXT,
            product TEXT,
            amount REAL,
            quantity INTEGER
        )
    """)
    
    # 插入测试数据
    data = [
        (1, "2024-01", "华北", "产品A", 120000, 150),
        (2, "2024-01", "华南", "产品A", 95000, 120),
        (3, "2024-01", "华东", "产品B", 180000, 200),
        (4, "2024-02", "华北", "产品A", 135000, 170),
        (5, "2024-02", "华南", "产品B", 110000, 140),
        (6, "2024-02", "华东", "产品A", 165000, 180),
        (7, "2024-03", "华北", "产品B", 145000, 160),
        (8, "2024-03", "华南", "产品A", 125000, 155),
        (9, "2024-03", "华东", "产品B", 200000, 220),
    ]
    cursor.executemany("INSERT INTO sales VALUES (?,?,?,?,?,?)", data)
    conn.commit()
    return conn

DB_CONN = setup_mock_database()


# ===================== 工具定义 =====================

def list_tables() -> dict:
    """列出数据库中所有表名"""
    cursor = DB_CONN.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    return {"tables": tables}


def get_table_schema(table_name: str) -> dict:
    """获取表的字段定义（让模型知道有哪些字段可以用于 SQL）"""
    cursor = DB_CONN.cursor()
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [
        {"name": row[1], "type": row[2], "not_null": bool(row[3])}
        for row in cursor.fetchall()
    ]
    return {"table": table_name, "columns": columns}


def query_database(sql: str) -> dict:
    """执行 SQL 查询并返回结果"""
    try:
        cursor = DB_CONN.cursor()
        cursor.execute(sql)
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        return {
            "columns": columns,
            "rows": [dict(zip(columns, row)) for row in rows],
            "total_rows": len(rows),
        }
    except Exception as e:
        return {"error": str(e)}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_tables",
            "description": "列出数据库中所有的数据表名称。在不清楚有哪些表时，应该先调用这个工具。",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_table_schema",
            "description": "获取指定数据表的字段结构定义，包括字段名、类型等。在生成 SQL 前应先了解表结构。",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "要查看结构的表名"
                    }
                },
                "required": ["table_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_database",
            "description": "执行 SQL 查询语句并返回结果。仅支持 SELECT 语句。",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "要执行的 SQL SELECT 语句"
                    }
                },
                "required": ["sql"]
            }
        }
    }
]

TOOL_FUNCTIONS = {
    "list_tables": list_tables,
    "get_table_schema": get_table_schema,
    "query_database": query_database,
}


# ===================== ReAct 循环实现 =====================

def run_agent(user_question: str, max_iterations: int = 10):
    """
    完整的 ReAct Agent 循环
    
    参数：
        user_question: 用户的问题
        max_iterations: 最大迭代次数（防止无限循环）
    """
    print(f"\n{'='*60}")
    print(f"用户问题：{user_question}")
    print(f"{'='*60}")
    
    messages = [
        {
            "role": "system",
            "content": """你是一个数据分析助手，可以查询业务数据库来回答用户问题。

工作步骤：
1. 先调用 list_tables 了解有哪些表
2. 调用 get_table_schema 了解表的字段结构  
3. 根据用户问题生成并执行 SQL 查询
4. 基于查询结果给出清晰的分析回答

注意：只能执行 SELECT 查询，不能修改数据。"""
        },
        {"role": "user", "content": user_question}
    ]
    
    for iteration in range(max_iterations):
        print(f"\n[第 {iteration + 1} 轮思考]")
        
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        
        choice = response.choices[0]
        msg = choice.message
        
        if msg.content:
            print(f"  模型思考：{msg.content[:100]}...")
        
        # 判断是否完成
        if choice.finish_reason == "stop":
            print(f"\n✅ Agent 完成分析！")
            print(f"\n最终回答：\n{msg.content}")
            return msg.content
        
        # 处理工具调用
        if choice.finish_reason == "tool_calls" and msg.tool_calls:
            messages.append(msg)  # 把 AI 的意图加入历史
            
            for tool_call in msg.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                
                print(f"  → 调用工具: {tool_name}({json.dumps(tool_args, ensure_ascii=False)})")
                
                func = TOOL_FUNCTIONS.get(tool_name)
                result = func(**tool_args) if func else {"error": "工具不存在"}
                
                # 简化打印结果
                result_preview = json.dumps(result, ensure_ascii=False)[:200]
                print(f"  ← 工具结果: {result_preview}...")
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result, ensure_ascii=False),
                })
    
    print("⚠️  达到最大迭代次数，强制结束")
    return None


# ===================== 运行演示 =====================

run_agent("请帮我分析一下各月份的总销售额趋势")
run_agent("华南区域哪个产品卖得最好？给出销售额排名")

print("\n" + "="*60)
print("🔑 关键理解：")
print("  1. 这个循环就是 bi-buddy 里 Agent 的核心工作原理")
print("  2. list_tables → get_table_schema → query_database 是标准的 BI 查库三步")
print("  3. max_iterations 防止工具调用死循环（生产必须有这个保护！）")
print("  4. 对照 backend/app/agent/chat_model.py 看项目的实现")
