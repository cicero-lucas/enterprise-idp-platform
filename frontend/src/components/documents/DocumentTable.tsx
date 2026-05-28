"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Document, DocumentStatus } from "@/types/document";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Search, Filter, ChevronRight, Loader2 } from "lucide-react";
import clsx from "clsx";

const STATUS_CONFIG: Record<DocumentStatus, { label: string; color: string }> = {
  UPLOADED:      { label: "Enviado",       color: "bg-gray-700 text-gray-300" },
  PROCESSING:    { label: "Processando",   color: "bg-yellow-900/50 text-yellow-400" },
  OCR_COMPLETED: { label: "OCR Concluído", color: "bg-blue-900/50 text-blue-400" },
  CLASSIFIED:    { label: "Classificado",  color: "bg-purple-900/50 text-purple-400" },
  EXTRACTED:     { label: "Extraído",      color: "bg-indigo-900/50 text-indigo-400" },
  VALIDATED:     { label: "Validado",      color: "bg-cyan-900/50 text-cyan-400" },
  ENRICHED:      { label: "Enriquecido",   color: "bg-teal-900/50 text-teal-400" },
  COMPLETED:     { label: "Concluído",     color: "bg-green-900/50 text-green-400" },
  FAILED:        { label: "Falha",         color: "bg-red-900/50 text-red-400" },
};

interface Props {
  documents: Document[];
  isLoading: boolean;
}

export function DocumentTable({ documents, isLoading }: Props) {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("");

  const filtered = documents.filter((d) => {
    const matchSearch = !search || d.file_name.toLowerCase().includes(search.toLowerCase());
    const matchStatus = !statusFilter || d.status === statusFilter;
    return matchSearch && matchStatus;
  });

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800">
      <div className="p-4 border-b border-gray-800 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
          <input
            type="text"
            placeholder="Buscar documentos..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
          />
        </div>
        <div className="relative">
          <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded-lg pl-9 pr-8 py-2 text-sm text-white focus:outline-none focus:border-blue-500 appearance-none"
          >
            <option value="">Todos os status</option>
            {Object.entries(STATUS_CONFIG).map(([k, v]) => (
              <option key={k} value={k}>{v.label}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-gray-800">
              {["Arquivo", "Categoria", "Status", "Confiança", "Data", ""].map((h) => (
                <th key={h} className="text-left text-xs font-medium text-gray-500 px-4 py-3">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              <tr>
                <td colSpan={6} className="text-center py-12">
                  <Loader2 className="w-6 h-6 text-gray-600 animate-spin mx-auto" />
                </td>
              </tr>
            ) : filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-12 text-gray-600 text-sm">
                  Nenhum documento encontrado
                </td>
              </tr>
            ) : (
              filtered.map((doc) => {
                const statusCfg = STATUS_CONFIG[doc.status];
                return (
                  <tr
                    key={doc.id}
                    onClick={() => router.push(`/documents/${doc.id}`)}
                    className="border-b border-gray-800/50 hover:bg-gray-800/50 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3">
                      <p className="text-sm text-white font-medium truncate max-w-[200px]">{doc.file_name}</p>
                      <p className="text-xs text-gray-500">{doc.file_type}</p>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-400">{doc.category}</td>
                    <td className="px-4 py-3">
                      <span className={clsx("text-xs px-2 py-1 rounded-full font-medium", statusCfg.color)}>
                        {statusCfg.label}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-400">
                      {doc.confidence_score ? `${(doc.confidence_score * 100).toFixed(0)}%` : "—"}
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-500">
                      {format(new Date(doc.created_at), "dd/MM/yy HH:mm", { locale: ptBR })}
                    </td>
                    <td className="px-4 py-3">
                      <ChevronRight className="w-4 h-4 text-gray-600" />
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
