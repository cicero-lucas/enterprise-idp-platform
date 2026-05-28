"use client";

import { Document } from "@/types/document";
import { FileText, CheckCircle, Clock, AlertCircle } from "lucide-react";

interface Props {
  documents: Document[];
}

export function StatsCards({ documents }: Props) {
  const total = documents.length;
  const completed = documents.filter((d) => d.status === "COMPLETED").length;
  const processing = documents.filter((d) =>
    ["UPLOADED", "PROCESSING", "OCR_COMPLETED", "CLASSIFIED", "EXTRACTED", "VALIDATED"].includes(d.status)
  ).length;
  const failed = documents.filter((d) => d.status === "FAILED").length;

  const completedDocs = documents.filter((d) => d.processing_duration_ms);
  const avgTime = completedDocs.length
    ? Math.round(completedDocs.reduce((s, d) => s + (d.processing_duration_ms ?? 0), 0) / completedDocs.length / 1000)
    : 0;

  const stats = [
    { label: "Total de Documentos", value: total, icon: FileText, color: "text-blue-400", bg: "bg-blue-400/10" },
    { label: "Concluídos", value: completed, icon: CheckCircle, color: "text-green-400", bg: "bg-green-400/10" },
    { label: "Em Processamento", value: processing, icon: Clock, color: "text-yellow-400", bg: "bg-yellow-400/10" },
    { label: "Com Falha", value: failed, icon: AlertCircle, color: "text-red-400", bg: "bg-red-400/10" },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {stats.map((stat) => (
        <div key={stat.label} className="bg-gray-900 rounded-xl p-4 border border-gray-800">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${stat.bg}`}>
              <stat.icon className={`w-5 h-5 ${stat.color}`} />
            </div>
            <div>
              <p className="text-2xl font-bold text-white">{stat.value}</p>
              <p className="text-xs text-gray-400">{stat.label}</p>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
