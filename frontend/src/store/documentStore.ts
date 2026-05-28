import { create } from "zustand";
import { Document, DocumentStatus } from "@/types/document";

interface DocumentStore {
  documents: Document[];
  selectedDocument: Document | null;
  filters: { status?: DocumentStatus; category?: string; search?: string };
  setDocuments: (docs: Document[]) => void;
  upsertDocument: (doc: Document) => void;
  setSelectedDocument: (doc: Document | null) => void;
  setFilters: (filters: Partial<DocumentStore["filters"]>) => void;
  updateDocumentStatus: (id: string, status: DocumentStatus) => void;
}

export const useDocumentStore = create<DocumentStore>((set) => ({
  documents: [],
  selectedDocument: null,
  filters: {},

  setDocuments: (documents) => set({ documents }),

  upsertDocument: (doc) =>
    set((state) => {
      const idx = state.documents.findIndex((d) => d.id === doc.id);
      if (idx >= 0) {
        const updated = [...state.documents];
        updated[idx] = doc;
        return { documents: updated };
      }
      return { documents: [doc, ...state.documents] };
    }),

  setSelectedDocument: (selectedDocument) => set({ selectedDocument }),

  setFilters: (filters) =>
    set((state) => ({ filters: { ...state.filters, ...filters } })),

  updateDocumentStatus: (id, status) =>
    set((state) => ({
      documents: state.documents.map((d) =>
        d.id === id ? { ...d, status } : d
      ),
    })),
}));
