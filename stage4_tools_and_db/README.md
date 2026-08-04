# Stage 4：Tools 工具层与数据库

> **目标**：掌握 BI Agent 的核心工具实现，包括数据库查询、图表生成和沙箱计算
>
> **预计时间**：1 周

---

## 📖 知识点地图

```
工具层 (Tools)
├── 4.1 数据库查询工具 ⭐
│   ├── list_tables：动态探查数据库表结构
│   ├── get_table_definition：获取字段定义（让 AI 了解表结构）
│   ├── query_database：受控执行 SQL SELECT
│   └── SQL 安全性：防注入、限制操作类型、超时控制
│
├── 4.2 图表生成工具 ⭐
│   ├── ECharts 配置结构（xAxis/yAxis/series）
│   ├── 让 AI 输出符合 ECharts 规范的 JSON
│   ├── 图表类型选择逻辑（趋势→折线图，对比→柱图，占比→饼图）
│   └── render_echarts 工具实现
│
├── 4.3 Cube.js 语义层工具
│   ├── 什么是语义层（Semantic Layer）？
│   ├── 维度（Dimension）vs 度量（Measure）
│   ├── Cube REST API 查询格式
│   └── 为什么要在 SQL 上再加一层？
│
└── 4.4 沙箱计算工具
    ├── 为什么不让 AI 直接执行 Python？（安全风险）
    ├── Excel 公式计算的沙箱实现
    └── 数学计算工具（计算同比/环比/增长率）
```

---

## 🔬 核心概念详解

### 概念一：BI 数据库查询的"三板斧"

BI Agent 查数据库的标准流程（参考 [db_tools.py](../backend/app/agent/tools/db_tools.py)）：

```
步骤 1: list_tables()
→ 返回: ["sales", "users", "products", "orders"]

步骤 2: get_table_definition(table_name="sales")
→ 返回: {
    "columns": [
      {"name": "id", "type": "INT"},
      {"name": "month", "type": "VARCHAR"},
      {"name": "amount", "type": "DECIMAL"},
      ...
    ],
    "sample_data": [...]  ← 几行示例数据帮助 AI 理解数据格式
  }

步骤 3: query_database(sql="SELECT month, SUM(amount) FROM sales GROUP BY month")
→ 返回: {"columns": ["month","sum"], "rows": [...]}
```

---

### 概念二：ECharts 图表生成

让 AI 生成 ECharts 配置 JSON 是 BI Buddy 的核心能力：

```json
{
  "title": {"text": "月度销售趋势"},
  "xAxis": {"type": "category", "data": ["1月", "2月", "3月"]},
  "yAxis": {"type": "value"},
  "series": [{
    "name": "销售额",
    "type": "line",
    "data": [120000, 135000, 158000]
  }],
  "tooltip": {"trigger": "axis"}
}
```

前端收到这个 JSON 后直接传给 ECharts 渲染，无需任何额外处理！

---

### 概念三：语义层（Semantic Layer）的价值

**原始 SQL 的问题**：
```sql
-- "最近30天哪个产品线销售额最高？" 对应的 SQL 非常复杂
SELECT p.category, SUM(o.amount * (1 - d.discount_rate)) as net_sales
FROM orders o
JOIN products p ON o.product_id = p.id
LEFT JOIN discounts d ON o.id = d.order_id
WHERE o.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
GROUP BY p.category
ORDER BY net_sales DESC
```

**语义层的解法**（Cube.js）：
```json
// 业务人员定义的指标：net_sales = amount * (1 - discount_rate)
// 然后 AI 只需要：
{
  "measures": ["Sales.netSales"],
  "dimensions": ["Products.category"],
  "timeDimensions": [{"dimension": "Orders.createdAt", "granularity": "day", "dateRange": "last 30 days"}]
}
```

更安全、更准确、更业务友好！

---

## ⚠️ 常见踩坑记录

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | AI 生成危险 SQL | DELETE/DROP/UPDATE 语句被执行 | 工具里严格校验只允许 SELECT，拦截危险关键字 |
| 2 | 大表全表扫描 | 查询超时或返回数百万行 | 强制加 LIMIT，设置查询超时（timeout） |
| 3 | AI 乱猜列名 | SQL 执行时 column not found | get_table_definition 要返回精确的列名 |
| 4 | ECharts JSON 格式错误 | 前端渲染白屏 | 给 AI 提供 ECharts 配置的示例模板（Few-shot）|
| 5 | MySQL 5.6 不支持 JSON 列 | DDL 执行报语法错误 | 用 LONGTEXT 代替，详见 CLAUDE.md |

---

## 🛠️ 实战练习

1. **[01_db_tools_from_scratch.py](./01_db_tools_from_scratch.py)** — 从零实现数据库三板斧工具
2. **[02_echarts_generator.py](./02_echarts_generator.py)** — 让 AI 生成 ECharts 配置
3. **[03_full_bi_tools_agent.py](./03_full_bi_tools_agent.py)** — 完整 BI 工具集 Agent（查库+生成图表）

---

## ✅ 本阶段完成标准

- [ ] 能实现安全的 `query_database` 工具（只允许 SELECT，有超时保护）
- [ ] 能让 Agent 输出合法的 ECharts JSON 配置
- [ ] 理解语义层解决了什么问题
- [ ] 对照 bi-buddy 的 `tools/` 目录，理解每个工具文件的职责

完成后进入 → **[Stage 5: React 前端开发](../stage5_frontend_react/README.md)**
