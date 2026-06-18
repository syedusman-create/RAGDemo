import React, { useRef, useEffect, useState } from 'react';
import { Message } from '../types';
import { MessageBubble } from './MessageBubble';
import { Send, Loader2, Home } from 'lucide-react';

interface ChatInterfaceProps {
  messages: Message[];
  sendMessage: (content: string) => void;
  isLoading: boolean;
  selectedId: string | null;
  onSelectMessage: (id: string) => void;
  onBackToWelcome: () => void;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({
  messages,
  sendMessage,
  isLoading,
  selectedId,
  onSelectMessage,
  onBackToWelcome,
}) => {
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    sendMessage(input.trim());
    setInput('');
  };

  return (
    <div className="flex flex-col h-screen bg-zinc-950">
      {/* Header */}
      <header className="px-5 py-4 border-b border-zinc-800 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <button
            onClick={onBackToWelcome}
            className="px-2.5 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-850 border border-zinc-800 text-xs text-zinc-400 hover:text-zinc-200 transition-colors flex items-center gap-1.5"
            title="Back to Welcome Page"
          >
            <Home size={12} />
            <span>Showcase</span>
          </button>
          <h1 className="text-lg font-bold text-zinc-100 flex items-center gap-2">
            Enterprise Copilot
            <span className="text-xs font-normal text-indigo-400 bg-indigo-400/10 px-2 py-0.5 rounded-full border border-indigo-400/20">
              v1.0
            </span>
          </h1>
        </div>
        <span className="text-[11px] text-zinc-500 tabular-nums">
          {messages.filter((m) => m.role === 'assistant').length} responses
        </span>
      </header>

      {/* Chat History */}
      <div className="flex-1 overflow-y-auto divide-y divide-zinc-900/60">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-8 space-y-4">
            <div className="w-14 h-14 rounded-2xl bg-indigo-500/10 flex items-center justify-center text-2xl border border-indigo-500/20 shadow-lg shadow-indigo-500/5">
              💬
            </div>
            <div className="space-y-2">
              <h3 className="font-semibold text-zinc-200">Chat Session Started</h3>
              <p className="text-sm text-zinc-500 max-w-sm leading-relaxed">
                Type your database analytics query or GitLab handbook search below. Or click "Showcase" to select a query template.
              </p>
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <MessageBubble
              key={msg.id}
              message={msg}
              isSelected={msg.id === selectedId}
              onSelect={onSelectMessage}
            />
          ))
        )}
        {isLoading && (
          <div className="p-4 flex items-center justify-center text-zinc-500 gap-2">
            <Loader2 className="animate-spin" size={15} />
            <span className="text-xs">Copilot is thinking…</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input Form */}
      <footer className="px-4 py-4 border-t border-zinc-800 bg-zinc-950 shrink-0">
        <form onSubmit={handleSubmit} className="relative flex items-center">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask anything…"
            disabled={isLoading}
            className="w-full pl-4 pr-12 py-3 bg-zinc-900 border border-zinc-800 rounded-xl text-zinc-100 placeholder-zinc-500 text-sm focus:outline-none focus:ring-1 focus:ring-indigo-500 focus:border-indigo-500 disabled:opacity-50 transition-colors"
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="absolute right-2 p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 active:bg-indigo-700 text-white disabled:opacity-40 disabled:bg-zinc-800 disabled:text-zinc-500 transition-colors"
          >
            <Send size={15} />
          </button>
        </form>
      </footer>
    </div>
  );
};
