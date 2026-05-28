"use client";

import { Document } from "@/types/document";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { format, subDays, startOfDay } from "date-fns";
import { ptBR } from "date-fns/locale";

interface Props {
  documents: Document[];
}

export function ProcessingChart({ documents }: Props) {
  const last7Days = Array.from({ length: 7 }, (_, i) => {
    const date = startOfDay(subDays(new Date(), 6 - i));
    const dayDocs = documents.filter((d) => {
      const docDate = startOfDay(new Date(d.created_at));
      return docDate.getTime() === date.getTime();
    });
    return {
      date: format(date, "dd/MM", { locale: ptBR }),
      total: dayDocs.length,
      completed: dayDocs.filter((d) => d.status === "COMPLETED").length,
      failed: dayDocs.filter((d) => d.status === "FAILED").length,
    };
  });

  return (
    <div className="bg-gray-900 rounded-xl p-4 border border-gray-800">
      <h3 className="text-sm font-medium text-gray-400 mb-4">Documentos Processados (7 dias)</h3>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={last7Days} barSize={20}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
          <XAxis dataKey="date" tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: "#6b7280", fontSize: 11 }} axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={{ backgroundColor: "#111827", border: "1px solid #374151", borderRadius: "8px" }}
            labelStyle={{ color: "#f9fafb" }}
          />
          <Bar dataKey="completed" name="Concluídos" fill="#22c55e" radius={[4, 4, 0, 0]} />
          <Bar dataKey="failed" name="Falhas" fill="#ef4444" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
