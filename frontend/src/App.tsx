import React, { useState } from 'react';
import { useChat } from './hooks/useChat';
import { ChatInterface } from './components/ChatInterface';
import { ExplainabilityPanel } from './components/ExplainabilityPanel';
import { ShowcasePanel } from './components/ShowcasePanel';
import { Message } from './types';

const App: React.FC = () => {
  const { messages, sendMessage, isLoading, latencyHistory, updateMessageSqlRows, resetChat } = useChat();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeView, setActiveView] = useState<'welcome' | 'chat'>('welcome');

  // Auto-select the latest assistant message when a new one arrives
  React.useEffect(() => {
    const last = [...messages].reverse().find((m) => m.role === 'assistant');
    if (last) setSelectedId(last.id);
  }, [messages]);

  const selectedMessage: Message | undefined = messages.find((m) => m.id === selectedId);

  const handleSelectQuery = (query: string) => {
    resetChat();
    setActiveView('chat');
    sendMessage(query);
  };

  if (activeView === 'welcome') {
    return (
      <div className="w-full min-h-screen bg-zinc-950 text-zinc-100 overflow-y-auto">
        <ShowcasePanel
          onLaunchChat={() => {
            resetChat();
            setActiveView('chat');
          }}
          onSelectQuery={handleSelectQuery}
        />
      </div>
    );
  }

  return (
    <div className="w-full min-h-screen bg-zinc-950 text-zinc-100 flex overflow-hidden">
      {/* Left column — 60% */}
      <div className="flex-[3] min-w-0 border-r border-zinc-800/70">
        <ChatInterface
          messages={messages}
          sendMessage={sendMessage}
          isLoading={isLoading}
          selectedId={selectedId}
          onSelectMessage={setSelectedId}
          onBackToWelcome={() => {
            resetChat();
            setActiveView('welcome');
          }}
        />
      </div>

      {/* Right column — 40% */}
      <div className="flex-[2] min-w-0 flex flex-col bg-zinc-950 overflow-hidden">
        <ExplainabilityPanel
          latencyHistory={latencyHistory}
          selectedMessage={selectedMessage}
          updateMessageSqlRows={updateMessageSqlRows}
        />
      </div>
    </div>
  );
};

export default App;
