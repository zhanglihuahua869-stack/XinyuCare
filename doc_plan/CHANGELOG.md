# 版本变更日志 (CHANGELOG)

## v0.3.0 (2026-12-17)

> 关联方案：[04_阶段三_数字疗愈中心与RAG知识库方案](./2026-12-17/04_%E9%98%B6%E6%AE%B5%E4%B8%89_%E6%95%B0%E5%AD%97%E7%96%97%E6%84%88%E4%B8%AD%E5%BF%83%E4%B8%8ERAG%E7%9F%A5%E8%AF%86%E5%BA%93%E6%96%B9%E6%A1%88.md)

### feat: 新增数字疗愈中心与 pgvector 心理知识库 RAG 问答

- **数据库与迁移**：新增模型 [healing.py](../backend/app/models/healing.py)、[knowledge.py](../backend/app/models/knowledge.py) 及迁移脚本 `0003_phase3_healing_rag.py`（建表 `healing_contents`、`healing_logs`、`mood_diaries`、`community_posts`、`community_comments`、`knowledge_documents`、`knowledge_chunks`，并在 PostgreSQL 创建 `pgvector` HNSW 向量索引）。
- **AI 网关与 RAG 服务**：在 [gateway.py](../backend/app/ai/gateway.py) 扩展 `embed_texts` 槽位；在 [rag_service.py](../backend/app/services/rag_service.py) 实现段落切分、确定性向量降级、PostgreSQL `pgvector` 原生余弦检索、默认心理科普种子库及知识问答接口。
- **数字疗愈与树洞安全 (`backend/app/services/healing_service.py`)**：实现体征/评估联动推荐疗愈课程、打卡记录、个人情绪日记 CRUD 隔离，以及树洞匿名动态的危机关键词识别与 24 小时援助热线关怀提示。
- **前端疗愈中心 (`frontend/src/views/HealingCenterView.vue`)**：新增 [BreathingGuideWidget.vue](../frontend/src/components/healing/BreathingGuideWidget.vue)、[MeditationPlayer.vue](../frontend/src/components/healing/MeditationPlayer.vue)、[MoodDiaryPanel.vue](../frontend/src/components/healing/MoodDiaryPanel.vue)、[TreeHoleFeed.vue](../frontend/src/components/healing/TreeHoleFeed.vue)（集成 `DOMPurify` 安全过滤与 `Popconfirm`）及 [KnowledgeRagChat.vue](../frontend/src/components/healing/KnowledgeRagChat.vue)。

## v0.2.0 (2026-12-17)

> 关联方案：[03_阶段二_多模态心理检测与评估中心方案](./2026-12-17/03_%E9%98%B6%E6%AE%B5%E4%BA%8C_%E5%A4%9A%E6%A8%A1%E6%80%81%E5%BF%83%E7%90%86%E6%A3%80%E6%B5%8B%E4%B8%8E%E8%AF%84%E4%BC%B0%E4%B8%AD%E5%BF%83%E6%96%B9%E6%A1%88.md)

### feat: 新增多模态心理检测与评估中心

- **数据库与文件安全**：新增 Alembic 迁移 `0002_phase2_assessments.py`（建表 `scale_records`、`assessments`）；在 `file_validator.py` 实现“扩展名白名单 + MIME + 文件头魔数”三重上传校验。
- **AI 网关扩展 (`backend/app/ai/gateway.py`)**：新增 `vision_json`（图像 Base64 多模态解析）与 `transcribe_audio`（ASR 语音转写）槽位能力，兼容任意 OpenAI 协议中转站及 Mock 降级。
- **多模态评估服务与接口 (`backend/app/services/` & `routers/assessments.py`)**：
  - `scale_service.py`：实现 PHQ-9 / GAD-7 标准化客观计分（含第 9 题自伤风险提示）及共情式 AI 对话填答引导；
  - `multimodal_service.py`：实现面部表情拍照、HTP 房树人绘画、语音倾诉分析；
  - `fusion_service.py`：融合各完成模态与近 7 天手环体征均值，输出 5 维雷达图数据、综合建议及分页评估档案。
- **前端评估中心 (`frontend/src/views/AssessmentCenterView.vue`)**：新增顶部导航 `AppTopNav.vue`，落地量表对话、摄像头/相册表情识别、交互式 HTP 画板、浏览器录音/音频上传与 ECharts 5 维雷达图融合报告组件。

## v0.1.0 (2026-12-17)

> 关联方案：[02_阶段一_工程基建与手环模拟评估闭环方案](./2026-12-17/02_%E9%98%B6%E6%AE%B5%E4%B8%80_%E5%B7%A5%E7%A8%8B%E5%9F%BA%E5%BB%BA%E4%B8%8E%E6%89%8B%E7%8E%AF%E6%A8%A1%E6%8B%9F%E8%AF%84%E4%BC%B0%E9%97%AD%E7%8E%AF%E6%96%B9%E6%A1%88.md)

### feat: 完成阶段一工程基建与手环模拟评估闭环

- **基础设施与数据库**：新增 [docker-compose.yml](../docker-compose.yml)（PostgreSQL 16 + `pgvector`）、[.env.example](../.env.example)、Alembic 初始迁移脚本 `0001_phase1_init.py`（建表 `users`、`patient_profiles`、`wearable_devices`、`wearable_records`），并兼容本地无 Docker 环境临时运行。
- **AI 多槽位网关 (`backend/app/ai/gateway.py`)**：封装通用 OpenAI 协议适配器，支持独立配置 `chat` / `vision` / `asr` / `embedding` 四个槽位，兼容任意官方与中转站，并内置 `AI_MOCK_MODE` 降级开关。
- **认证与手环模拟服务 (`backend/app/routers/` & `services/`)**：
  - 完成 `register` / `login` / `me` 接口及 `bcrypt` + JWT 鉴权；
  - 实现 `wearable_simulator.py` 三套平滑剧本（`normal` / `anxiety` / `insomnia`）生成与真实数据隔离逻辑（`is_mock=true`）；
  - 实现 `wearable_eval_service.py` 结合个人基线生成含 WPA 免责声明的结构化 AI 评估报告。
- **前端界面 (`frontend/src/`)**：基于 Vue 3 + TypeScript + Vite + Tailwind CSS + Element Plus + ECharts 构建 [LoginView.vue](../frontend/src/views/LoginView.vue)（含 `demo / 123456` 一键体验）与 [SmartBandView.vue](../frontend/src/views/SmartBandView.vue)（剧本切换、实时波形、7/30 天趋势图、AI 评估报告及槽位状态抽屉）。
