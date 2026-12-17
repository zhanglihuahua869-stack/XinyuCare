export interface KnowledgeDocumentItem {
  id: number;
  title: string;
  category: string;
  source: string;
  chunk_count: number;
  created_at: string;
}

export interface RagSourceItem {
  document_id: number;
  document_title: string;
  category: string;
  source: string;
  excerpt: string;
  similarity: number;
}

export interface RagQueryResult {
  answer: string;
  sources: RagSourceItem[];
  model_used: string;
  used_ai_mock_engine: boolean;
  disclaimer: string;
}
