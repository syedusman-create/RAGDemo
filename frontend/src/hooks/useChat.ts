import { useState, useCallback } from 'react';
import axios from 'axios';
import { Message, LatencyPoint } from '../types';

export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [latencyHistory, setLatencyHistory] = useState<LatencyPoint[]>([]);
  const [sessionId, setSessionId] = useState<string>(() => Math.random().toString(36).substring(7));

  const sendMessage = useCallback(async (content: string) => {
    const userMessage: Message = {
      id: Math.random().toString(36).substring(7),
      role: 'user',
      content,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const t0 = performance.now();
      const response = await axios.post('https://chatbot-backend-mcoc.onrender.com/api/chat', { 
        question: content,
        session_id: sessionId
      });
      const elapsed = Math.round(performance.now() - t0);

      const raw = response.data;
      const exp = raw.explainability;

      // Prefer server-reported latency, fall back to client-measured round-trip
      const serverMs: number = raw.execution_time_ms ?? exp?.execution_time_ms ?? elapsed;

      setLatencyHistory((prev) => [
        ...prev,
        { ts: Date.now(), ms: Math.round(serverMs) },
      ]);

      // Map backend ExplainabilityData fields → frontend ExplainabilityData type
      const explainability = exp ? {
        routing: (exp.routing_decision?.split(' ')[0] ?? 'General') as 'SQL' | 'RAG' | 'General',
        confidence: exp.confidence_score ?? 0,
        reasoning: exp.intent_analysis ?? '',
        execution_time_ms: Math.round(serverMs),
        sql_query: exp.sql_generated ?? raw.sql_query ?? undefined,
        sql_rows: raw.sql_result?.rows ?? undefined,
      } : undefined;

      // Build a table visualization if SQL rows are present
      const sqlRows: Record<string, unknown>[] | undefined = raw.sql_result?.rows;
      const sqlCols: string[] | undefined = raw.sql_result?.columns;
      const visualization = sqlRows && sqlRows.length > 0 && sqlCols ? {
        type: 'table' as const,
        data: sqlRows,
        keys: sqlCols,
        xAxisKey: sqlCols[0] ?? 'id',
      } : raw.visualization ?? undefined;

      const assistantMessage: Message = {
        id: Math.random().toString(36).substring(7),
        role: 'assistant',
        content: raw.answer ?? raw.response ?? 'No answer returned.',
        timestamp: new Date(),
        explainability,
        visualization,
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Failed to send message:', error);
      const errorMessage: Message = {
        id: Math.random().toString(36).substring(7),
        role: 'assistant',
        content: 'Error: Failed to fetch response from the server.',
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId]);

  /** Patch sql_rows for a specific message after an inline query run */
  const updateMessageSqlRows = useCallback(
    (id: string, rows: Record<string, unknown>[]) => {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === id && m.explainability
            ? {
                ...m,
                explainability: { ...m.explainability, sql_rows: rows },
              }
            : m
        )
      );
    },
    []
  );

  const resetChat = useCallback(() => {
    setMessages([]);
    setLatencyHistory([]);
    setSessionId(Math.random().toString(36).substring(7));
  }, []);

  return {
    messages,
    sendMessage,
    isLoading,
    latencyHistory,
    updateMessageSqlRows,
    resetChat,
  };
}
