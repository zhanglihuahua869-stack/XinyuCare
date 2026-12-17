# 阶段三开发方案：数字疗愈中心与 RAG 知识库

> 文档编号：04 | 所属总纲：[01_总体需求与架构设计方案](./01_总体需求与架构设计方案.md) | 前置依赖：阶段二完成 | 规划日期：2026-12-17

## 一、背景说明

- **阶段目标**：解决心理健康产品“评估完没有后续抓手”的痛点，建立面向用户日常使用的**数字疗愈、情绪记录、匿名互助与专业心理知识库 RAG 问答**体系。
- **技术亮点**：利用阶段一已部署的 **PostgreSQL `pgvector`** 实现轻量高效的心理健康知识检索增强生成（RAG），无需引入额外中间件；同时根据用户阶段二评估结果智能推荐疗愈课程。

---

## 二、涉及文件清单

### 2.1 后端 (`backend/`)
- `backend/app/models/healing.py` — `HealingContent`（冥想/呼吸课程资源）、`HealingLog`（练习打卡）、`MoodDiary`（情绪日记）、`CommunityPost` / `CommunityComment`（树洞动态与鼓励）
- `backend/app/models/knowledge.py` — `KnowledgeDocument`、`KnowledgeChunk`（含 `pgvector` `Vector` 列存储切片向量）
- `backend/app/schemas/healing.py` / `knowledge.py` — 入参出参校验模型（含敏感词与 HTML 安全清洗）
- `backend/app/services/rag_service.py` — 文档切片（Markdown/TXT）、调用 `EMBEDDING` 槽位向量化入库、余弦相似度检索 + `LLM_CHAT` 问答生成（附引用来源）
- `backend/app/services/recommendation_service.py` — 基于用户最新评估风险与手环压力指数，动态推荐呼吸引导或正念音频
- `backend/app/routers/healing.py` — `/api/healing/*`（课程列表、智能推荐、打卡记录、日记 CRUD、树洞发帖与分页）
- `backend/app/routers/knowledge.py` — `/api/knowledge/*`（知识库问答、文档检索，管理员上传切片接口）

### 2.2 前端 (`frontend/`)
- `frontend/src/types/healing.ts` / `knowledge.ts` — TypeScript 模型定义
- `frontend/src/api/healing.ts` / `knowledge.ts` — API 接口封装
- `frontend/src/views/HealingCenterView.vue` — 数字疗愈中心主页面（4 大 Tab：正念冥想、情绪日记、树洞社区、心理知识问答）
- `frontend/src/components/healing/BreathingGuideWidget.vue` — 4-7-8 / 盒式呼吸动态圆环动画引导组件（纯 CSS/Canvas 高性能流畅动效）
- `frontend/src/components/healing/MeditationPlayer.vue` — 疗愈音频播放器与完成打卡反馈
- `frontend/src/components/healing/MoodDiaryPanel.vue` — 情绪标签 + 图文/语音转写日记时间轴
- `frontend/src/components/healing/TreeHoleFeed.vue` — 树洞匿名社区列表与发帖弹窗（内容安全渲染，禁用未过滤 `v-html`）
- `frontend/src/components/healing/KnowledgeRagChat.vue` — 心理知识库 AI 问答面板（展示参考知识条目出处）

---

## 三、具体改动计划

1. **步骤 1：数据库表与 `pgvector` 向量索引迁移**
   - 编写 Alembic 迁移脚本创建疗愈、日记、树洞与知识库表，为 `knowledge_chunks.embedding` 创建 HNSW 或 IVFFlat 索引。
   - 初始化一批基础冥想/呼吸课程种子数据及权威心理科普基础文档（如正念减压、睡眠卫生、焦虑应对常识）。
2. **步骤 2：RAG 知识库向量化与问答服务**
   - 实现 `rag_service.py`：支持文档按段落重叠切分，调用 `EMBEDDING` 槽位写入向量；问答时先检索 Top-K 片段再拼接上下文提问，返回回答内容及参考来源标题。
   - 在 `AI_MOCK_MODE=true` 下支持基于关键词匹配的本地检索兜底演示。
3. **步骤 3：疗愈、日记与树洞社区后端接口**
   - 实现课程推荐逻辑、情绪日记增删改查（删除需鉴权仅限本人，前端加 `Popconfirm` 二次确认）。
   - 树洞发帖接口增加基础敏感词与极端自伤倾向拦截提示（若检测到高危表达，立即触发温和的心理援助热线卡片提示，并可选同步风险事件）。
4. **步骤 4：前端 4 大子模块开发与移动端适配**
   - 开发交互感强的呼吸动画组件、情绪日记日历/时间轴、树洞流及 RAG 问答界面，严格校验富文本安全（DOMPurify）。

---

## 四、预期风险点

1. **切换不同 `EMBEDDING` 厂商模型导致向量维度不一致**（如 1024 维 vs 1536 维） → 应对：在 `.env` 显式配置 `EMBEDDING_DIM` 并在建表/入库时校验维度匹配，切换维度模型时需执行知识库重建脚本。
2. **树洞社区出现 XSS 注入或极端负面情绪诱导内容** → 应对：前后端全量纯文本转义（前端禁用裸 `v-html`，必要时走 DOMPurify），后端内置危机关键词识别并在前端弹出专业心理援助热线引导。
3. **音频/视频文件体积过大影响首屏加载** → 应对：采用按需懒加载流式播放，不打包进前端构建产物。

---

## 五、验收标准

- [ ] `pgvector` 向量检索在测试知识库中 Top-K 召回准确，问答响应正确附带参考来源
- [ ] 正念呼吸引导动画在手机浏览器运行流畅无卡顿，练习完成后可正常计入打卡统计
- [ ] 情绪日记与树洞列表支持 `page` / `pageSize` 分页及 loading 态，删除操作具备二次确认
- [ ] 危机词发帖测试可正确拦截/弹出心理援助热线提示
- [ ] 更新 `doc_plan/CHANGELOG.md` 发布 `v0.3.0`
