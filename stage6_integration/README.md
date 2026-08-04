# Stage 6：全栈集成与部署

> **目标**：将前后端集成为完整的 MVP，并完成本地及生产环境部署
>
> **预计时间**：1 周

---

## 📖 知识点地图

```
集成与部署
├── 6.1 前后端联调
│   ├── CORS 配置调试
│   ├── API 请求封装（axios / fetch）
│   ├── 环境变量管理（dev/prod 分开）
│   └── 错误统一处理
│
├── 6.2 数据库迁移（Alembic）
│   ├── 初始化迁移环境
│   ├── 生成迁移脚本（autogenerate）
│   ├── 应用迁移（upgrade head）
│   └── 命名规范（NNN_描述.py）
│
├── 6.3 本地部署
│   ├── 启动脚本（start_service.sh / stop_service.sh）
│   ├── nohup 后台运行
│   ├── 日志查看与管理
│   └── Redis 安装与启动
│
├── 6.4 生产环境部署 ⭐
│   ├── Nginx 反向代理配置
│   ├── SSE 的 Nginx 特殊配置（proxy_buffering off）
│   ├── 前端构建（npm run build）与静态文件部署
│   └── 缓存策略（HTML 不缓存 / assets 长期缓存）
│
└── 6.5 Docker 化部署（可选进阶）
    ├── Dockerfile 编写
    ├── docker-compose 编排前后端
    └── 环境变量注入
```

---

## 🔬 核心概念详解

### 概念一：Alembic 数据库迁移

类比 Git，Alembic 是数据库结构的版本控制系统：

```bash
# 修改了 models.py 后，生成迁移脚本
cd backend
alembic revision --autogenerate -m "add_user_table"

# 把默认哈希 ID 改为项目规范格式
# 原来：abc123def456_add_user_table.py
# 改为：039_add_user_table.py（接续最大号）

# 应用迁移（更新数据库结构）
alembic upgrade head

# 查看迁移历史
alembic history
```

**重要**：bi-buddy 在应用启动时自动执行迁移，参考 `main.py`。

---

### 概念二：Nginx SSE 特殊配置

SSE 是长连接，Nginx 默认会缓冲响应，导致流式数据无法实时到达前端！

```nginx
location ^~ /bi-buddy/api/ {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    
    # ⭐ SSE 关键配置
    proxy_set_header Connection '';    # 不发送 Connection: keep-alive
    proxy_set_header Cache-Control 'no-cache';
    proxy_buffering off;               # 关闭缓冲！立即转发每个 chunk
    
    # 超时设置（SSE 连接可能持续很久）
    proxy_read_timeout 86400s;         # 24小时
}
```

---

### 概念三：前端生产构建策略

```bash
cd frontend
npm run build
# 生成 dist/ 目录：
# dist/index.html         ← SPA 入口，不缓存
# dist/assets/index-abc123.js  ← Hash 文件名，安全长期缓存
# dist/assets/index-abc123.css
```

Hash 文件名的妙处：内容改变 → 文件名改变 → 浏览器自动刷新缓存，内容不变则永久缓存，两全其美。

---

## 🛠️ MVP 集成清单

完成以下步骤即可得到一个可用的 BI Buddy MVP：

### 后端
- [ ] 配置 `.env`（模型 API Key、数据库连接、Redis）
- [ ] 运行 Alembic 迁移：`alembic upgrade head`
- [ ] 启动后端：`uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- [ ] 验证：访问 `http://localhost:8000/health`

### 前端
- [ ] 配置 `VITE_API_BASE_URL=http://localhost:8000`
- [ ] 安装依赖：`npm install`
- [ ] 启动开发服务器：`npm run dev -- --host 0.0.0.0 --port 5173`
- [ ] 验证：访问 `http://localhost:5173`

### 联调
- [ ] 创建一个 BI 专家（在管理后台配置模型 + 数据库连接）
- [ ] 发送一个问题，验证流式回复正常
- [ ] 验证图表渲染正常

---

## ⚠️ 常见踩坑记录

| # | 坑点 | 症状 | 解决方案 |
|---|------|------|----------|
| 1 | 忘记配置 CORS | 前端请求被 CORS 拦截 | 后端 allow_origins 加上前端地址 |
| 2 | SSE 连接被 Nginx 断开 | 30秒后自动断开 | 配置 `proxy_read_timeout 86400s` |
| 3 | 生产构建忘记指定 API 地址 | 前端请求打到错误的地址 | 构建时注入环境变量 |
| 4 | Redis 未启动 | 后端报 ConnectionError | `redis-server` 启动或用 Docker |
| 5 | Alembic 迁移冲突 | 多人开发时版本冲突 | 合并时检查 `down_revision` 是否唯一 |

---

## ✅ 本阶段完成标准

- [ ] 本地环境完整运行，前后端联通
- [ ] 能通过聊天界面向 BI 专家提问并得到图表回复
- [ ] 部署到服务器后，公网可访问
- [ ] 理解 bi-buddy 的 `start_service.sh` 和 Nginx 配置每行的作用

---

## 🎉 恭喜完成全部课程！

你已经掌握了构建智能 BI Agent 系统所需的全部核心技术！

下一步建议：
1. **深入 bi-buddy 源码**：选一个模块（比如 `calc_tools.py` 或 `session_guide_tools.py`），完整读懂它
2. **添加新功能**：尝试给系统加一个新的工具（比如「查昨天 vs 上周同期对比」的快捷工具）
3. **性能优化**：学习如何用 Redis 缓存频繁的数据库查询结果
4. **监控与运维**：学习如何用 Prometheus + Grafana 监控 API 延迟和 Token 消耗
