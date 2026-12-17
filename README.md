# 心域智护 XinyuCare

面向心理健康筛查与情绪管理的“多模态 AI 心理检测与可穿戴生理协同平台”（Vue 3 + FastAPI + PostgreSQL/pgvector）。

> 免责声明：本平台所有生理监测提示与 AI 评估报告仅作为健康参考与自我关怀辅助，不构成任何临床医学诊断或治疗依据。

## 技术栈

- **前端**：Vue 3 (`<script setup lang="ts">`) + TypeScript (strict) + Vite + Pinia + Vue Router + Tailwind CSS + Element Plus + ECharts
- **后端**：Python 3.11+ + FastAPI + Pydantic v2 + SQLAlchemy (Async) + Alembic + OpenAI SDK
- **数据库**：PostgreSQL 16 + `pgvector`（本地无容器时可通过 `.env` 临时使用 `sqlite+aiosqlite` 兼容启动）

## 目录结构

```text
XinyuCare/
├── backend/               # FastAPI 后端与 Alembic 迁移
├── frontend/              # Vue 3 + TypeScript 前端
├── doc_plan/              # 总体设计、分阶段方案与 CHANGELOG
├── docker-compose.yml     # PostgreSQL + pgvector 容器编排
└── .env.example           # 环境变量模板（含 AI 4 槽位配置）
```

## 快速开始

### 1. 数据库准备（推荐 Docker）

```bash
docker compose up -d
```

若本机暂未安装 Docker，可直接使用根目录 `.env` 中预置的本地兼容配置跑通测试与演示；装好 Docker 后将 `.env` 中的 `DATABASE_URL` 切换为 PostgreSQL 地址即可。

### 2. 启动后端

```bash
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

默认演示体验账号：`demo` / `123456`（开发环境下首次启动会自动初始化）。

### 3. 启动前端

```bash
cd frontend
npm run dev
```

浏览器访问 `http://localhost:5173`。

## 常用校验命令

```bash
# 后端检查与测试
cd backend
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\pytest.exe -v

# 前端类型检查、Lint 与构建
cd frontend
npm run lint
npm run build
```
