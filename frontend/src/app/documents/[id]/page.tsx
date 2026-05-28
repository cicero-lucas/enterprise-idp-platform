"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useDocument, useChatWithDocument } from "@/hooks/useDocuments";
import { ChatMessage } from "@/types/document";
import { ArrowLeft, Send, Loader2, FileText, Brain, Tag, AlertTriangle } from "lucide-react";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: doc, isLoading } = useDocument(id);
  const { mutate: chat, isLoading: isChatting } = useChatWithDocument(id);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [activeTab, setActiveTab] = useState<"overview" | "entities" | "insights" | "chat">("overview");

  const handleChat = () => {
    if (!question.trim()) return;
    const userMsg: ChatMessage = { role: "user", content: question, timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setQuestion("");

    chat(
      { question, history: messages },
      {
        onSuccess: (data) => {
          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: data.answer, timestamp: new Date().toISOString() },
          ]);
        },
      }
    );
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
      </div>
    );
  }

  if (!doc) return null;

  const tabs = [
    { id: "overview", label: "Visão Geral", icon: FileText },
    { id: "entities", label: "Entidades", icon: Tag },
    { id: "insights", label: "Insights IA", icon: Brain },
    { id: "chat", label: "Chat", icon: Send },
  ] as const;

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <div className="max-w-5xl mx-auto px-4 py-8">
        <button onClick={() => router.back()} className="flex items-center gap-2 text-gray-400 hover:text-white mb-6 text-sm">
          <ArrowLeft className="w-4 h-4" /> Voltar
        </button>

        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 mb-6">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-xl font-bold text-white">{doc.file_name}</h1>
              <div className="flex items-center gap-3 mt-2 text-sm text-gray-400">
                <span>{doc.category}</span>
                <span>•</span>
                <span>{doc.file_type}</span>
                <span>•</span>
                <span>{format(new Date(doc.created_at), "dd/MM/yyyy HH:mm", { locale: ptBR })}</span>
                {doc.processing_duration_ms && (
                  <><span>•</span><span>{(doc.processing_duration_ms / 1000).toFixed(1)}s</span></>
                )}
              </div>
            </div>
            <div className="text-right">
              <p className="text-2xl font-bold text-blue-400">{(doc.confidence_score * 100).toFixed(0)}%</p>
              <p className="text-xs text-gray-500">Confiança</p>
            </div>
          </div>
        </div>

        <div className="flex gap-1 mb-6 bg-gray-900 rounded-lg p-1 border border-gray-800">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors flex-1 justify-center ${
                activeTab === tab.id ? "bg-blue-600 text-white" : "text-gray-400 hover:text-white"
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === "overview" && (
          <div className="space-y-4">
            {doc.ai_summary && (
              <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
                <h3 className="text-sm font-medium text-gray-400 mb-2">Resumo Executivo</h3>
                <p className="text-sm text-gray-300 leading-relaxed">{doc.ai_summary}</p>
              </div>
            )}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {[
                { label: "Páginas", value: doc.metadata.page_count },
                { label: "Tamanho", value: `${(doc.metadata.file_size_bytes / 1024).toFixed(0)}KB` },
                { label: "Idioma", value: doc.metadata.language.toUpperCase() },
                { label: "Entidades", value: doc.extracted_entities.length },
              ].map((m) => (
                <div key={m.label} className="bg-gray-900 rounded-lg border border-gray-800 p-3 text-center">
                  <p className="text-lg font-bold text-white">{m.value}</p>
                  <p className="text-xs text-gray-500">{m.label}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "entities" && (
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
            <h3 className="text-sm font-medium text-gray-400 mb-3">Entidades Extraídas ({doc.extracted_entities.length})</h3>
            {doc.extracted_entities.length === 0 ? (
              <p className="text-gray-600 text-sm text-center py-8">Nenhuma entidade extraída</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {doc.extracted_entities.map((entity, i) => (
                  <div key={i} className="bg-gray-800 rounded-lg px-3 py-1.5 text-sm">
                    <span className="text-xs text-blue-400 font-medium">{entity.type}</span>
                    <span className="text-gray-300 ml-2">{entity.value}</span>
                    <span className="text-gray-600 ml-1 text-xs">{(entity.confidence * 100).toFixed(0)}%</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "insights" && doc.ai_insights && (
          <div className="space-y-4">
            {doc.ai_insights.key_points && doc.ai_insights.key_points.length > 0 && (
              <InsightSection title="Pontos Principais" items={doc.ai_insights.key_points} color="blue" />
            )}
            {doc.ai_insights.action_items && doc.ai_insights.action_items.length > 0 && (
              <InsightSection title="Ações Identificadas" items={doc.ai_insights.action_items} color="green" />
            )}
            {doc.ai_insights.risk_indicators && doc.ai_insights.risk_indicators.length > 0 && (
              <InsightSection title="Indicadores de Risco" items={doc.ai_insights.risk_indicators} color="red" icon={AlertTriangle} />
            )}
          </div>
        )}

        {activeTab === "chat" && (
          <div className="bg-gray-900 rounded-xl border border-gray-800 flex flex-col h-[500px]">
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {messages.length === 0 && (
                <div className="text-center py-12 text-gray-600 text-sm">
                  Faça perguntas sobre o documento usando IA generativa
                </div>
              )}
              {messages.map((msg, i) => (
                <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-[80%] rounded-xl px-4 py-2.5 text-sm ${
                    msg.role === "user" ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-300"
                  }`}>
                    {msg.content}
                  </div>
                </div>
              ))}
              {isChatting && (
                <div className="flex justify-start">
                  <div className="bg-gray-800 rounded-xl px-4 py-2.5">
                    <Loader2 className="w-4 h-4 text-gray-400 animate-spin" />
                  </div>
                </div>
              )}
            </div>
            <div className="p-4 border-t border-gray-800 flex gap-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleChat()}
                placeholder="Pergunte sobre o documento..."
                className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
              />
              <button
                onClick={handleChat}
                disabled={!question.trim() || isChatting}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 text-white p-2 rounded-lg transition-colors"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function InsightSection({ title, items, color, icon: Icon }: {
  title: string; items: string[]; color: string; icon?: React.ElementType;
}) {
  const colors: Record<string, string> = {
    blue: "text-blue-400 bg-blue-400/10",
    green: "text-green-400 bg-green-400/10",
    red: "text-red-400 bg-red-400/10",
  };
  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
      <h3 className="text-sm font-medium text-gray-400 mb-3">{title}</h3>
      <ul className="space-y-2">
        {items.map((item, i) => (
          <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
            <span className={`mt-0.5 w-1.5 h-1.5 rounded-full shrink-0 ${colors[color]?.split(" ")[0].replace("text-", "bg-")}`} />
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}
