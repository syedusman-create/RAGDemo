import React from 'react';
import { Database, FileText, Sparkles, AlertCircle, ArrowRight, Play, Terminal } from 'lucide-react';

interface ShowcasePanelProps {
  onLaunchChat: () => void;
  onSelectQuery: (query: string) => void;
}

export const ShowcasePanel: React.FC<ShowcasePanelProps> = ({ onLaunchChat, onSelectQuery }) => {
  const recommendedQueries = [
    {
      category: 'SQL Analytics',
      icon: <Database className="text-emerald-400" size={16} />,
      badgeColor: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      description: 'Business intelligence and order statistics.',
      queries: [
        'how many products do we have?',
        'which is the most sold product?',
        'which customer has made us the most revenue?',
        'how many customers do we have?',
        'what is our total revenue?'
      ]
    },
    {
      category: 'RAG Knowledge',
      icon: <FileText className="text-sky-400" size={16} />,
      badgeColor: 'bg-sky-500/10 text-sky-400 border-sky-500/20',
      description: 'Semantic searches across company PTO & onboarding docs.',
      queries: [
        'What is GitLab\'s Paid Time Off (PTO) policy?',
        'What is the rule about direct messages (DMs) in Slack communication?',
        'What are the milestones for team member onboarding?',
        'What is the sharing/visibility setting convention for Google Docs?',
        'What is the "No agenda, no attenda" rule for meetings?'
      ]
    },
    {
      category: 'Hybrid Routes',
      icon: <Sparkles className="text-indigo-400" size={16} />,
      badgeColor: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
      description: 'Cross-domain reasoning combining SQL and vector search.',
      queries: [
        'Which product is most sold, and what is the corporate policy regarding Slack communication?',
        'How many sales territories do we have, and what is the policy regarding Google Docs visibility?'
      ]
    }
  ];

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col justify-between relative overflow-hidden">
      {/* Visual background glows */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-indigo-500/10 rounded-full blur-[140px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] bg-emerald-500/5 rounded-full blur-[140px] pointer-events-none" />

      {/* Main Wrapper */}
      <div className="max-w-6xl mx-auto px-6 py-12 md:py-20 w-full space-y-16 relative z-10">
        
        {/* Header Hero Section */}
        <div className="text-center max-w-3xl mx-auto space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-zinc-900 border border-zinc-800 text-[11px] font-semibold text-zinc-400 tracking-wider uppercase">
            <span className="flex h-2 w-2 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
            </span>
            System Showcase MVP
          </div>
          
          <h1 className="text-4xl md:text-6xl font-black tracking-tight text-white leading-tight">
            Hybrid Analytics <br/>
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-purple-400 to-indigo-500">
              &amp; Knowledge Copilot
            </span>
          </h1>
          
          <p className="text-base text-zinc-400 leading-relaxed font-light">
            An intelligent AI assistant designed to traverse relational databases using Postgres SQL and index corporate handbooks using vector search embeddings, bound together with a real-time explainability tracer.
          </p>

          {/* Primary CTA Action */}
          <div className="pt-4 flex justify-center">
            <button
              onClick={onLaunchChat}
              className="px-8 py-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white font-bold text-sm tracking-wide shadow-xl shadow-indigo-600/20 hover:shadow-indigo-500/30 transition-all flex items-center gap-3 group"
            >
              <Play size={16} fill="currentColor" />
              Launch Chat Interface
              <ArrowRight className="group-hover:translate-x-1 transition-transform" size={16} />
            </button>
          </div>
        </div>

        {/* Showcase / Skill Cards Grid */}
        <div className="grid md:grid-cols-3 gap-6">
          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80 hover:border-zinc-700/50 transition-all space-y-4 shadow-xl">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20">
              <Terminal className="text-indigo-400" size={18} />
            </div>
            <h3 className="text-base font-bold text-white">Full-Stack AI Engineering</h3>
            <p className="text-xs text-zinc-400 leading-relaxed">
              Demonstrating robust data pipelines: maps mixed-case tables dynamically, sanitizes raw queries, and safely cleans trace logs to protect LLM context windows.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80 hover:border-zinc-700/50 transition-all space-y-4 shadow-xl">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 flex items-center justify-center border border-emerald-500/20">
              <Database className="text-emerald-400" size={18} />
            </div>
            <h3 className="text-base font-bold text-white">Relational DB Analytics</h3>
            <p className="text-xs text-zinc-400 leading-relaxed">
              Leverages AdventureWorks OLTP data including catalog, orders, and sales territories. Optimized to double-quote case-sensitive PostgreSQL tables.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80 hover:border-zinc-700/50 transition-all space-y-4 shadow-xl">
            <div className="w-10 h-10 rounded-xl bg-sky-500/10 flex items-center justify-center border border-sky-500/20">
              <FileText className="text-sky-400" size={18} />
            </div>
            <h3 className="text-base font-bold text-white">Semantic RAG Engine</h3>
            <p className="text-xs text-zinc-400 leading-relaxed">
              Queries GitLab Handbooks via PGVector cosine similarity, returning grounded citations for time-off, values, and onboarding policies.
            </p>
          </div>
        </div>

        {/* Dataset limitation Warning */}
        <div className="flex gap-4 bg-amber-500/5 border border-amber-500/10 p-5 rounded-2xl text-amber-200/90 text-xs leading-relaxed max-w-4xl mx-auto shadow-inner">
          <AlertCircle className="shrink-0 text-amber-500 mt-0.5" size={18} />
          <div className="space-y-1">
            <strong className="font-bold text-amber-400 text-sm block">System Capability &amp; Limitations Notice:</strong>
            <p>
              This is a sandbox presentation showing off enterprise design patterns. Individual customer names are not included in this dataset as the `Person` table is excluded. To inspect customer transactions, query by `AccountNumber` (e.g. `AW00029818`) or total orders.
            </p>
          </div>
        </div>

        {/* Recommended Queries Grid */}
        <div className="space-y-6 max-w-5xl mx-auto">
          <h3 className="text-xl font-bold text-white text-center">
            🔥 Interactive Demo Sandbox
          </h3>
          <p className="text-xs text-zinc-500 text-center max-w-xl mx-auto leading-normal">
            Click any question card below to launch the copilot interface and execute the query automatically.
          </p>

          <div className="grid md:grid-cols-3 gap-6 pt-4">
            {recommendedQueries.map((group) => (
              <div key={group.category} className="space-y-4 bg-zinc-900/20 border border-zinc-900 p-5 rounded-2xl shadow-lg">
                <div className="flex items-center gap-2">
                  <span className={`p-1.5 rounded-lg border ${group.badgeColor}`}>
                    {group.icon}
                  </span>
                  <span className="text-xs font-bold text-zinc-200">{group.category}</span>
                </div>
                <p className="text-[11px] text-zinc-500 leading-normal">{group.description}</p>
                <div className="space-y-2 pt-2">
                  {group.queries.map((q) => (
                    <button
                      key={q}
                      onClick={() => onSelectQuery(q)}
                      className="w-full text-left p-3 rounded-xl bg-zinc-900/60 hover:bg-zinc-800/80 active:bg-zinc-900 border border-zinc-800/60 hover:border-zinc-700/60 text-xs text-zinc-300 transition-all flex items-start gap-2.5 group"
                    >
                      <ArrowRight className="shrink-0 text-zinc-600 group-hover:text-indigo-400 group-hover:translate-x-0.5 transition-all mt-0.5" size={12} />
                      <span className="leading-normal">{q}</span>
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

      </div>

      {/* Footer Branding */}
      <footer className="w-full border-t border-zinc-900 py-6 text-center text-xs text-zinc-600 relative z-10 bg-zinc-950/80">
        Demo MVP Platform • Showcase of Advanced Agentic Architectures
      </footer>
    </div>
  );
};
