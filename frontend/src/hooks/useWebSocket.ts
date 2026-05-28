"use client";

import { useEffect, useRef, useCallback } from "react";
import { fetchAuthSession } from "aws-amplify/auth";
import { useDocumentStore } from "@/store/documentStore";
import { DocumentStatus } from "@/types/document";
import toast from "react-hot-toast";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL!;
const RECONNECT_DELAY = 3000;
const MAX_RECONNECT_ATTEMPTS = 5;

export function useWebSocket() {
  const ws = useRef<WebSocket | null>(null);
  const reconnectAttempts = useRef(0);
  const { updateDocumentStatus } = useDocumentStore();

  const connect = useCallback(async () => {
    try {
      const session = await fetchAuthSession();
      const token = session.tokens?.idToken?.toString();
      const url = token ? `${WS_URL}?token=${token}` : WS_URL;

      ws.current = new WebSocket(url);

      ws.current.onopen = () => {
        reconnectAttempts.current = 0;
      };

      ws.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          if (message.event_type === "DOCUMENT_PROCESSED") {
            updateDocumentStatus(message.document_id, "COMPLETED" as DocumentStatus);
            toast.success(`Documento "${message.document_id.slice(0, 8)}..." processado com sucesso`);
          } else if (message.event_type === "DOCUMENT_FAILED") {
            updateDocumentStatus(message.document_id, "FAILED" as DocumentStatus);
            toast.error(`Falha ao processar documento`);
          }
        } catch {
          // Ignore malformed messages
        }
      };

      ws.current.onclose = () => {
        if (reconnectAttempts.current < MAX_RECONNECT_ATTEMPTS) {
          reconnectAttempts.current++;
          setTimeout(connect, RECONNECT_DELAY * reconnectAttempts.current);
        }
      };

      ws.current.onerror = () => {
        ws.current?.close();
      };
    } catch {
      // Auth error, skip WebSocket
    }
  }, [updateDocumentStatus]);

  useEffect(() => {
    connect();
    return () => {
      ws.current?.close();
    };
  }, [connect]);
}
