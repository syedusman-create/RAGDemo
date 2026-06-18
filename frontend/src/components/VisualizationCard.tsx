import React, { useCallback } from 'react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { Download, Table2 } from 'lucide-react';
import { VisualizationData } from '../types';

interface VisualizationCardProps {
  data: VisualizationData;
}

// ─── Helpers: blob-based file export ─────────────────────────────────────────
function downloadBlob(content: string, filename: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function toCSV(rows: Record<string, unknown>[]): string {
  if (rows.length === 0) return '';
  const cols = Object.keys(rows[0]);
  const escape = (v: unknown) => {
    const s = String(v ?? '');
    return s.includes(',') || s.includes('"') || s.includes('\n')
      ? `"${s.replace(/"/g, '""')}"`
      : s;
  };
  const header = cols.join(',');
  const body = rows.map((r) => cols.map((c) => escape(r[c])).join(',')).join('\n');
  return `${header}\n${body}`;
}

// ─── Atomic: Export Toolbar ───────────────────────────────────────────────────
interface ExportToolbarProps {
  rows: Record<string, unknown>[];
  filename?: string;
}

const ExportToolbar: React.FC<ExportToolbarProps> = ({ rows, filename = 'export' }) => {
  const handleCSV = useCallback(() => {
    downloadBlob(toCSV(rows), `${filename}.csv`, 'text/csv;charset=utf-8;');
  }, [rows, filename]);

  const handleJSON = useCallback(() => {
    downloadBlob(JSON.stringify(rows, null, 2), `${filename}.json`, 'application/json');
  }, [rows, filename]);

  return (
    <div className="flex items-center gap-1 px-3 py-1.5 bg-zinc-900 border-b border-zinc-800 rounded-t-lg">
      <Table2 size={12} className="text-zinc-500 mr-1" />
      <span className="text-[11px] text-zinc-500 font-medium mr-auto">
        {rows.length} row{rows.length !== 1 ? 's' : ''}
      </span>
      <button
        onClick={handleCSV}
        className="flex items-center gap-1 px-2 py-1 text-[11px] font-medium text-indigo-400 hover:text-indigo-300 rounded-md hover:bg-indigo-500/10 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-colors"
      >
        <Download size={11} />
        Export CSV
      </button>
      <span className="text-zinc-700 select-none">|</span>
      <button
        onClick={handleJSON}
        className="flex items-center gap-1 px-2 py-1 text-[11px] font-medium text-indigo-400 hover:text-indigo-300 rounded-md hover:bg-indigo-500/10 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-colors"
      >
        <Download size={11} />
        Export JSON
      </button>
    </div>
  );
};

// ─── Atomic: Data Table ───────────────────────────────────────────────────────
const DataTable: React.FC<{ rows: Record<string, unknown>[] }> = ({ rows }) => {
  if (rows.length === 0) {
    return <p className="text-xs text-zinc-500 italic p-3">No rows to display.</p>;
  }
  const cols = Object.keys(rows[0]);

  return (
    <div className="overflow-x-auto max-h-64">
      <table className="text-xs w-full border-collapse">
        <thead className="sticky top-0">
          <tr className="bg-zinc-800/60">
            {cols.map((c) => (
              <th
                key={c}
                className="px-3 py-2 text-left font-semibold text-zinc-400 whitespace-nowrap border-b border-zinc-700"
              >
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr
              key={i}
              className={`${i % 2 === 0 ? 'bg-zinc-900' : 'bg-zinc-950'} hover:bg-zinc-800/40 transition-colors`}
            >
              {cols.map((c) => (
                <td
                  key={c}
                  className="px-3 py-1.5 text-zinc-300 whitespace-nowrap border-b border-zinc-800/50"
                >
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

// ─── Chart tooltip style ──────────────────────────────────────────────────────
const tooltipStyle = {
  contentStyle: { backgroundColor: '#09090b', borderColor: '#27272a', borderRadius: 6, fontSize: 12 },
  labelStyle: { color: '#a1a1aa' },
  itemStyle: { color: '#a5b4fc' },
};

// ─── Main Component ───────────────────────────────────────────────────────────
export const VisualizationCard: React.FC<VisualizationCardProps> = ({ data }) => {
  const isTable = data.type === 'table';
  const tableRows = isTable ? (data.data as Record<string, unknown>[]) : [];

  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-lg overflow-hidden my-2">
      {/* Table mode — export toolbar */}
      {isTable ? (
        <>
          <ExportToolbar rows={tableRows} filename="query_results" />
          <DataTable rows={tableRows} />
        </>
      ) : (
        <div className="p-4 space-y-3">
          <h4 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">
            Data Visualization
          </h4>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              {data.type === 'line' ? (
                <LineChart data={data.data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                  <XAxis dataKey={data.xAxisKey} stroke="#71717a" fontSize={11} />
                  <YAxis stroke="#71717a" fontSize={11} />
                  <Tooltip {...tooltipStyle} />
                  {data.keys.map((key, i) => (
                    <Line
                      key={key}
                      type="monotone"
                      dataKey={key}
                      stroke={i === 0 ? '#6366f1' : '#3b82f6'}
                      strokeWidth={2}
                      dot={false}
                      activeDot={{ r: 4 }}
                    />
                  ))}
                </LineChart>
              ) : (
                <BarChart data={data.data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                  <XAxis dataKey={data.xAxisKey} stroke="#71717a" fontSize={11} />
                  <YAxis stroke="#71717a" fontSize={11} />
                  <Tooltip {...tooltipStyle} />
                  {data.keys.map((key, i) => (
                    <Bar
                      key={key}
                      dataKey={key}
                      fill={i === 0 ? '#6366f1' : '#3b82f6'}
                      radius={[4, 4, 0, 0]}
                    />
                  ))}
                </BarChart>
              )}
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
