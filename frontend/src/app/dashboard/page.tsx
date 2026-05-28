"use client";

import { useDocuments } from "@/hooks/useDocuments";
import { useWebSocket } from "@/hooks/useWebSocket";
import { DocumentUploader } from "@/components/documents/DocumentUploader";
import { DocumentTable } from "@/components/documents/DocumentTable";
import { StatsCards } from "@/components/dashboard/StatsCards";
import { ProcessingChart } from "@/components/dashboard/ProcessingChart";
import { useDocumentStore } from "@/store/documentStore";
import { useEffect } from "react";

export default function DashboardPage() {
  const { data, isLoading } = useDocuments({ limit: 50 });
  const { setDocuments } = useDocumentStore();
  useWebSocket();

  useEffect(() => {
    if (data?.items) setDocuments(data.items);
  }, [data, setDocuments]);

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <div className="max-w-7xl mx-auto px-4 py-8 space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Dashboard Operacional</h1>
            <p className="text-gray-400 text-sm mt-1">Processamento Inteligente de Documentos</p>
          </div>
          <DocumentUploader />
        </div>

        <StatsCards documents={data?.items ?? []} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <ProcessingChart documents={data?.items ?? []} />
          </div>
          <div className="bg-gray-900 rounded-xl p-4 border border-gray-800">
            <h3 className="text-sm font-medium text-gray-400 mb-3">Por Categoria</h3>
            <CategoryBreakdown documents={data?.items ?? []} />
          </div>
        </div>

        <DocumentTable documents={data?.items ?? []} isLoading={isLoading} />
      </div>
    </div>
  );
}

function CategoryBreakdown({ documents }: { documents: any[] }) {
  const counts = documents.reduce((acc, doc) => {
    acc[doc.category] = (acc[doc.category] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const total = documents.length || 1;
  const colors: Record<string, string> = {
    INVOICE: "bg-blue-500", CONTRACT: "bg-purple-500", REPORT: "bg-green-500",
    RECEIPT: "bg-yellow-500", FORM: "bg-orange-500", LETTER: "bg-pink-500", OTHER: "bg-gray-500",
  };

  return (
    <div className="space-y-2">
      {Object.entries(counts).map(([cat, count]) => (
        <div key={cat}>
          <div className="flex justify-between text-xs text-gray-400 mb-1">
            <span>{cat}</span>
            <span>{count as number}</span>
          </div>
          <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full ${colors[cat] ?? "bg-gray-500"}`}
              style={{ width: `${((count as number) / total) * 100}%` }}
            />
          </div>
        </div>
      ))}
      {documents.length === 0 && (
        <p className="text-gray-600 text-xs text-center py-4">Nenhum documento</p>
      )}
    </div>
  );
}
