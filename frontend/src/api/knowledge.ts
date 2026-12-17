import type { ApiResponse } from "@/types/api";
import type { KnowledgeDocumentItem, RagQueryResult } from "@/types/knowledge";
import request from "@/utils/request";

export const getKnowledgeDocumentsApi = async (): Promise<KnowledgeDocumentItem[]> => {
  const res = await request.get<ApiResponse<KnowledgeDocumentItem[]>>("/knowledge/documents");
  return res.data.data;
};

export const createKnowledgeDocumentApi = async (payload: {
  title: string;
  category: string;
  source: string;
  content: string;
}): Promise<KnowledgeDocumentItem> => {
  const res = await request.post<ApiResponse<KnowledgeDocumentItem>>(
    "/knowledge/documents",
    payload
  );
  return res.data.data;
};

export const queryKnowledgeRagApi = async (
  question: string,
  top_k = 3
): Promise<RagQueryResult> => {
  const res = await request.post<ApiResponse<RagQueryResult>>("/knowledge/query", {
    question,
    top_k,
  });
  return res.data.data;
};
