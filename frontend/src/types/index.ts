export interface LatencyPoint {
  ts: number;
  ms: number;
}

export interface ExplainabilityData {
  routing: 'SQL' | 'RAG' | 'General';
  confidence: number;
  reasoning: string;
  execution_time_ms?: number;
  sql_query?: string;
  sql_rows?: Record<string, unknown>[];
}

export interface VisualizationData {
  type: 'bar' | 'line' | 'pie' | 'table';
  data: any[];
  keys: string[];
  xAxisKey: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  explainability?: ExplainabilityData;
  visualization?: VisualizationData;
}
