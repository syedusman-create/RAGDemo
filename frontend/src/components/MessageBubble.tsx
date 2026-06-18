import React from 'react';
import { Message } from '../types';
import { VisualizationCard } from './VisualizationCard';
import { User, Bot } from 'lucide-react';

interface MessageBubbleProps {
  message: Message;
  isSelected?: boolean;
  onSelect?: (id: string) => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  message,
  isSelected = false,
  onSelect,
}) => {
  const isUser = message.role === 'user';

  return (
    <div
      onClick={() => onSelect?.(message.id)}
      className={[
        'flex gap-4 p-4 cursor-pointer transition-colors duration-150',
        isUser ? 'bg-zinc-950 hover:bg-zinc-900/40' : 'bg-zinc-900/50 hover:bg-zinc-900/70',
        isSelected ? 'ring-1 ring-inset ring-indigo-500/40 bg-indigo-500/5' : '',
      ].join(' ')}
    >
      {/* Avatar */}
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
          isUser ? 'bg-zinc-800 text-zinc-300' : 'bg-indigo-600 text-white'
        }`}
      >
        {isUser ? <User size={15} /> : <Bot size={15} />}
      </div>

      {/* Content */}
      <div className="flex-1 space-y-2 overflow-hidden min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-sm text-zinc-200">
            {isUser ? 'You' : 'Copilot'}
          </span>
          <span className="text-[10px] text-zinc-500 tabular-nums">
            {message.timestamp.toLocaleTimeString()}
          </span>
          {/* Latency badge per bubble */}
          {message.explainability?.execution_time_ms !== undefined && (
            <span className="ml-auto text-[10px] text-emerald-400 bg-emerald-400/10 border border-emerald-400/20 px-1.5 py-0.5 rounded-full tabular-nums">
              {message.explainability.execution_time_ms}ms
            </span>
          )}
        </div>

        <p className="text-zinc-300 text-sm whitespace-pre-wrap leading-relaxed break-words">
          {message.content}
        </p>

        {/* Visualization stays inline per-message */}
        {message.visualization && (
          <VisualizationCard data={message.visualization} />
        )}
      </div>
    </div>
  );
};
