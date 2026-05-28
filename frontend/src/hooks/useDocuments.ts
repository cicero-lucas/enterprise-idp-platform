import { useQuery, useMutation, useQueryClient } from "react-query";
import axios from "axios";
import { api } from "@/lib/aws-config";
import {
  Document, DocumentListResponse, UploadRequest,
  UploadResponse, ChatRequest, ChatResponse
} from "@/types/document";
import toast from "react-hot-toast";

export const DOCUMENTS_KEY = "documents";

export function useDocuments(filters?: { status?: string; limit?: number }) {
  return useQuery<DocumentListResponse>(
    [DOCUMENTS_KEY, filters],
    async () => {
      const params = new URLSearchParams();
      if (filters?.status) params.set("status", filters.status);
      if (filters?.limit) params.set("limit", String(filters.limit));
      const { data } = await api.get(`/documents?${params}`);
      return data;
    },
    { refetchInterval: 10000, staleTime: 5000 }
  );
}

export function useDocument(id: string) {
  return useQuery<Document>(
    [DOCUMENTS_KEY, id],
    async () => {
      const { data } = await api.get(`/documents/${id}`);
      return data;
    },
    { enabled: !!id, refetchInterval: (data) => data?.status === "PROCESSING" ? 3000 : false }
  );
}

export function useUploadDocument() {
  const queryClient = useQueryClient();

  return useMutation(
    async ({ file, request }: { file: File; request: UploadRequest }) => {
      const { data: uploadData } = await api.post<UploadResponse>("/documents", request);
      await axios.put(uploadData.upload_url, file, {
        headers: { "Content-Type": request.content_type },
      });
      return uploadData;
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(DOCUMENTS_KEY);
        toast.success("Documento enviado! Processamento iniciado.");
      },
      onError: () => toast.error("Erro ao enviar documento"),
    }
  );
}

export function useChatWithDocument(documentId: string) {
  return useMutation(
    async (request: ChatRequest) => {
      const { data } = await api.post<ChatResponse>(`/documents/${documentId}/chat`, request);
      return data;
    },
    {
      onError: () => toast.error("Erro ao processar pergunta"),
    }
  );
}
