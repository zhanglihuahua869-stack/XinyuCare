<script setup lang="ts">
import { Plus, Search } from "@element-plus/icons-vue";
import { ElMessage, type FormInstance, type FormRules } from "element-plus";
import { onMounted, reactive, ref } from "vue";
import {
  createKnowledgeDocumentApi,
  getKnowledgeDocumentsApi,
  queryKnowledgeRagApi,
} from "@/api/knowledge";
import type { KnowledgeDocumentItem, RagQueryResult } from "@/types/knowledge";

const documents = ref<KnowledgeDocumentItem[]>([]);
const question = ref<string>("焦虑心率加快时怎么做 4-7-8 呼吸？");
const ragResult = ref<RagQueryResult | null>(null);
const querying = ref<boolean>(false);
const loadingDocs = ref<boolean>(false);

const dialogVisible = ref<boolean>(false);
const uploading = ref<boolean>(false);
const docFormRef = ref<FormInstance>();
const docForm = reactive({
  title: "",
  category: "情绪自助",
  source: "内部科普库",
  content: "",
});

const docRules: FormRules = {
  title: [{ required: true, message: "请输入文档标题", trigger: "blur" }],
  category: [{ required: true, message: "请输入分类", trigger: "blur" }],
  content: [
    { required: true, message: "请输入科普内容", trigger: "blur" },
    { min: 20, message: "内容至少 20 个字符以完成切片向量化", trigger: "blur" },
  ],
};

const loadDocuments = async (): Promise<void> => {
  loadingDocs.value = true;
  try {
    documents.value = await getKnowledgeDocumentsApi();
  } finally {
    loadingDocs.value = false;
  }
};

const handleQuery = async (): Promise<void> => {
  if (question.value.trim().length < 2) {
    ElMessage.warning("请输入具体心理科普问题");
    return;
  }
  querying.value = true;
  try {
    ragResult.value = await queryKnowledgeRagApi(question.value.trim(), 3);
  } finally {
    querying.value = false;
  }
};

const handleCreateDoc = async (): Promise<void> => {
  await docFormRef.value?.validate();
  uploading.value = true;
  try {
    await createKnowledgeDocumentApi({ ...docForm });
    dialogVisible.value = false;
    docForm.title = "";
    docForm.content = "";
    ElMessage.success("文档已切片向量化入库");
    await loadDocuments();
  } finally {
    uploading.value = false;
  }
};

onMounted(() => {
  void loadDocuments();
});
</script>

<template>
  <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
    <div class="lg:col-span-8 space-y-4">
      <div class="rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
        <h3 class="text-base font-bold text-slate-900">心理健康科普知识库 RAG 问答</h3>
        <p class="text-xs text-slate-500">基于 PostgreSQL pgvector 向量检索切片，严格附带引用来源与免责提示</p>
        <div class="flex gap-2">
          <el-input v-model="question" placeholder="请输入失眠、焦虑调节或情绪自助相关问题..." @keyup.enter="handleQuery" />
          <el-button type="primary" :icon="Search" :loading="querying" @click="handleQuery">检索问答</el-button>
        </div>

        <div v-if="ragResult" v-loading="querying" class="space-y-3 pt-2">
          <div class="rounded-xl border border-indigo-100 bg-indigo-50/50 p-4 text-sm text-slate-800 whitespace-pre-line leading-relaxed">
            {{ ragResult.answer }}
          </div>

          <div class="space-y-2">
            <div class="text-xs font-semibold text-slate-600">检索命中知识切片出处：</div>
            <div v-for="src in ragResult.sources" :key="`${src.document_id}-${src.excerpt.slice(0, 12)}`" class="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
              <div class="flex items-center justify-between">
                <span class="font-semibold text-slate-800">《{{ src.document_title }}》 · {{ src.category }}</span>
                <el-tag size="small" type="success">相似度 {{ (src.similarity * 100).toFixed(1) }}%</el-tag>
              </div>
              <p class="text-slate-600 leading-relaxed">{{ src.excerpt }}</p>
            </div>
          </div>

          <div class="rounded-xl border border-blue-100 bg-blue-50/70 px-3 py-2 text-xs text-blue-800">
            {{ ragResult.disclaimer }}
          </div>
        </div>
      </div>
    </div>

    <div v-loading="loadingDocs" class="lg:col-span-4 rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-bold text-slate-900">已入库科普文档 ({{ documents.length }})</h3>
        <el-button size="small" :icon="Plus" plain @click="dialogVisible = true">新增文档</el-button>
      </div>
      <div class="space-y-2">
        <div v-for="doc in documents" :key="doc.id" class="rounded-xl border border-slate-200 p-3 text-xs space-y-1">
          <div class="font-semibold text-slate-800">{{ doc.title }}</div>
          <div class="flex items-center justify-between text-slate-500">
            <span>{{ doc.category }}</span>
            <span>{{ doc.chunk_count }} 切片</span>
          </div>
        </div>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" title="新增心理科普知识文档" width="520px" @close="docFormRef?.resetFields()">
      <el-form ref="docFormRef" :model="docForm" :rules="docRules" label-position="top">
        <el-form-item label="文档标题" prop="title">
          <el-input v-model="docForm.title" placeholder="例如：渐进式肌肉放松训练指南" />
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-input v-model="docForm.category" placeholder="如：呼吸与减压 / 睡眠管理" />
        </el-form-item>
        <el-form-item label="正文内容（将自动切片与向量化）" prop="content">
          <el-input v-model="docForm.content" type="textarea" :rows="5" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleCreateDoc">入库并向量化</el-button>
      </template>
    </el-dialog>
  </div>
</template>
