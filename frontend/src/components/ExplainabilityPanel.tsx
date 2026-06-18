import React, { useState } from 'react';
import {
  ResponsiveContainer,
  Area,
  AreaChart,
  Tooltip,
} from 'recharts';
import axios from 'axios';
import { Loader2, Play, AlertTriangle, ChevronDown, ChevronRight, Activity } from 'lucide-react';
import { LatencyPoint, Message } from '../types';

interface ExplainabilityPanelProps {
  latencyHistory: LatencyPoint[];
  selectedMessage?: Message;
  updateMessageSqlRows: (id: string, rows: Record<string, unknown>[]) => void;
}

// ─── Atomic: Sparkline ────────────────────────────────────────────────────────
interface SparklineProps {
  data: LatencyPoint[];
}

const LatencySparkline: React.FC<SparklineProps> = ({ data }) => {
  const avg = data.length > 0 ? Math.round(data.reduce((s, p) => s + p.ms, 0) / data.length) : 0;
  const last = data.length > 0 ? data[data.length - 1] : undefined;

  return (
    <div className="px-4 pt-4 pb-3 border-b border-zinc-800/70 space-y-2">
      {/* Header row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-400 uppercase tracking-wider">
          <Activity size={12} className="text-indigo-400" />
          Kernel Latency
        </div>
        <div className="flex items-center gap-3 text-[11px] tabular-nums">
          {last && (
            <span className="text-emerald-400 bg-emerald-400/10 border border-emerald-400/20 px-1.5 py-0.5 rounded-full">
              Last: {last.ms}ms
            </span>
          )}
          {avg > 0 && (
            <span className="text-zinc-500">
              avg {avg}ms
            </span>
          )}
        </div>
      </div>

      {/* Sparkline chart */}
      <div className="h-20 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-zinc-600 text-xs">
            No latency data yet — send a message to begin
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
              <defs>
                <linearGradient id="latencyGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                </linearGradient>
              </defs>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#09090b',
                  border: '1px solid #27272a',
                  borderRadius: 6,
                  fontSize: 11,
                  padding: '4px 8px',
                }}
                labelFormatter={(_, payload) =>
                  payload?.[0]
                    ? new Date((payload[0].payload as LatencyPoint).ts).toLocaleTimeString()
                    : ''
                }
                formatter={(val: number) => [`${val}ms`, 'Latency']}
                itemStyle={{ color: '#a5b4fc' }}
              />
              <Area
                type="monotone"
                dataKey="ms"
                stroke="#6366f1"
                strokeWidth={1.5}
                fill="url(#latencyGrad)"
                dot={false}
                activeDot={{ r: 3, fill: '#6366f1', stroke: '#18181b', strokeWidth: 2 }}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
};

// ─── Atomic: Confidence Bar ───────────────────────────────────────────────────
const ConfidenceBar: React.FC<{ value: number }> = ({ value }) => {
  const pct = Math.min(100, Math.max(0, Math.round(value * 100)));
  const color =
    pct >= 80 ? 'bg-emerald-500' : pct >= 50 ? 'bg-amber-500' : 'bg-rose-500';

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-zinc-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-[11px] tabular-nums text-zinc-300 w-8 text-right">{pct}%</span>
    </div>
  );
};

// ─── Atomic: Route Badge ──────────────────────────────────────────────────────
const ROUTE_COLORS: Record<string, string> = {
  SQL: 'bg-violet-500/20 text-violet-300 border-violet-500/30',
  RAG: 'bg-sky-500/20 text-sky-300 border-sky-500/30',
  General: 'bg-zinc-700/60 text-zinc-300 border-zinc-600/40',
};

const RouteBadge: React.FC<{ route: string }> = ({ route }) => (
  <span
    className={`text-xs font-medium px-2 py-0.5 rounded-full border ${
      ROUTE_COLORS[route] ?? ROUTE_COLORS['General']
    }`}
  >
    {route}
  </span>
);

// ─── Atomic: SQL Result Mini-Table ────────────────────────────────────────────
const SqlResultTable: React.FC<{ rows: Record<string, unknown>[] }> = ({ rows }) => {
  if (rows.length === 0) {
    return <p className="text-xs text-zinc-500 italic px-1">Query returned 0 rows.</p>;
  }
  const cols = Object.keys(rows[0]);

  return (
    <div className="overflow-x-auto rounded-md border border-zinc-800 mt-2 max-h-40">
      <table className="text-[11px] w-full border-collapse">
        <thead>
          <tr className="bg-zinc-800/80">
            {cols.map((c) => (
              <th key={c} className="px-2 py-1 text-left font-semibold text-zinc-400 whitespace-nowrap border-b border-zinc-700">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className={i % 2 === 0 ? 'bg-zinc-900' : 'bg-zinc-950'}>
              {cols.map((c) => (
                <td key={c} className="px-2 py-1 text-zinc-300 whitespace-nowrap border-b border-zinc-800/50">
                  {String(row[c] ?? '')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

// ─── Atomic: SQL Accordion ────────────────────────────────────────────────────
interface SqlAccordionProps {
  sql: string;
  rows?: Record<string, unknown>[];
  messageId: string;
  updateMessageSqlRows: (id: string, rows: Record<string, unknown>[]) => void;
}

const SqlAccordion: React.FC<SqlAccordionProps> = ({
  sql,
  rows,
  messageId,
  updateMessageSqlRows,
}) => {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runQuery = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setLoading(true);
    setError(null);
    try {
      const res = await axios.post('http://localhost:8000/query', { sql });
      const resultRows: Record<string, unknown>[] = Array.isArray(res.data?.rows)
        ? res.data.rows
        : Array.isArray(res.data)
        ? res.data
        : [];
      updateMessageSqlRows(messageId, resultRows);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? err?.message ?? 'Query failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-lg border border-zinc-800 overflow-hidden">
      {/* Accordion header */}
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center justify-between px-3 py-2 bg-zinc-900 hover:bg-zinc-800/80 transition-colors text-xs font-medium text-zinc-300 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      >
        <div className="flex items-center gap-2">
          {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          <span>Generated SQL</span>
        </div>
        {/* Run Query button */}
        <button
          onClick={runQuery}
          disabled={loading}
          className="flex items-center gap-1.5 px-2 py-1 rounded-md bg-indigo-600/20 border border-indigo-500/30 text-indigo-300 hover:bg-indigo-600/40 hover:text-indigo-200 disabled:opacity-50 transition-colors focus:outline-none focus:ring-1 focus:ring-indigo-500"
        >
          {loading ? (
            <Loader2 size={11} className="animate-spin" />
          ) : (
            <Play size={11} />
          )}
          <span>{loading ? 'Running…' : 'Run Query Inline'}</span>
        </button>
      </button>

      {/* Accordion body */}
      {open && (
        <div className="bg-zinc-950 border-t border-zinc-800 p-3 space-y-3">
          {/* Code block */}
          <pre className="text-[11px] text-emerald-300 font-mono leading-relaxed overflow-x-auto whitespace-pre-wrap break-all">
            <code>{sql}</code>
          </pre>

          {/* Error */}
          {error && (
            <div className="flex items-start gap-1.5 text-rose-400 text-xs bg-rose-500/10 border border-rose-500/20 rounded-md p-2">
              <AlertTriangle size={12} className="shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {/* Result table */}
          {rows !== undefined && <SqlResultTable rows={rows} />}
        </div>
      )}
    </div>
  );
};

// ─── Main Component ───────────────────────────────────────────────────────────
export const ExplainabilityPanel: React.FC<ExplainabilityPanelProps> = ({
  latencyHistory,
  selectedMessage,
  updateMessageSqlRows,
}) => {
  const data = selectedMessage?.explainability;

  return (
    <div className="flex flex-col h-full bg-zinc-950 overflow-hidden">
      {/* Panel title */}
      <div className="px-4 py-3 border-b border-zinc-800 shrink-0">
        <h2 className="text-xs font-bold uppercase tracking-widest text-zinc-500">
          Explainability & Performance
        </h2>
      </div>

      {/* Scrollable body */}
      <div className="flex-1 overflow-y-auto">
        {/* Section A — Latency Sparkline */}
        <LatencySparkline data={latencyHistory} />

        {/* Section B + C — Message-specific panel */}
        {data ? (
          <div className="p-4 space-y-4">
            {/* Route & latency row */}
            <div className="flex items-center justify-between">
              <RouteBadge route={data.routing} />
              {data.execution_time_ms !== undefined && (
                <span className="text-[11px] text-emerald-400 bg-emerald-400/10 border border-emerald-400/20 px-1.5 py-0.5 rounded-full tabular-nums">
                  ⚡ {data.execution_time_ms}ms
                </span>
              )}
            </div>

            {/* Confidence */}
            <div className="space-y-1.5">
              <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                Confidence
              </span>
              <ConfidenceBar value={data.confidence} />
            </div>

            {/* Reasoning */}
            <div className="space-y-1">
              <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                Reasoning
              </span>
              <p className="text-xs text-zinc-400 italic leading-relaxed bg-zinc-900/60 border border-zinc-800/60 rounded-md px-3 py-2">
                {data.reasoning}
              </p>
            </div>

            {/* Section C — SQL Accordion */}
            {data.sql_query && (
              <div className="space-y-1.5">
                <span className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                  Query Details
                </span>
                <SqlAccordion
                  sql={data.sql_query}
                  rows={data.sql_rows}
                  messageId={selectedMessage!.id}
                  updateMessageSqlRows={updateMessageSqlRows}
                />
              </div>
            )}
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center gap-3 py-16 text-center px-6">
            <div className="w-10 h-10 rounded-xl bg-zinc-800/80 flex items-center justify-center text-zinc-600 border border-zinc-700/50">
              <Activity size={18} />
            </div>
            <p className="text-xs text-zinc-600 leading-relaxed">
              Click any Copilot response to inspect its reasoning, confidence, and SQL details here.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
