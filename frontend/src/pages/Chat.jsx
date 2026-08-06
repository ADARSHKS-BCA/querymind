import React from 'react';
import ChatWindow from '../components/ChatWindow';
import { Database, FileSpreadsheet, Layers } from 'lucide-react';

export default function Chat({ sessionInfo, messages, onSendMessage, isThinking }) {
  return (
    <div className="flex flex-col h-[calc(100vh-4rem)] bg-slate-50 dark:bg-slate-950 transition-colors">
      
      {/* Top Session Sub-bar */}
      {sessionInfo && (
        <div className="bg-slate-100/90 dark:bg-slate-900/60 border-b border-slate-200 dark:border-slate-800/80 px-4 py-2 flex items-center justify-between text-xs text-slate-600 dark:text-slate-400">
          <div className="flex items-center space-x-3">
            <span className="flex items-center space-x-1.5 text-slate-800 dark:text-slate-200 font-medium">
              <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
              <span>{sessionInfo.file_name}</span>
            </span>
            <span>•</span>
            <span className="flex items-center space-x-1">
              <Database className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
              <span>Table: <code className="text-indigo-600 dark:text-indigo-300 font-mono">{sessionInfo.table_name}</code></span>
            </span>
          </div>

          <div className="flex items-center space-x-2 text-slate-500 dark:text-slate-400">
            <Layers className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
            <span>{sessionInfo.rows.toLocaleString()} rows × {sessionInfo.cols} cols</span>
          </div>
        </div>
      )}

      {/* Main Chat Feed & Bar */}
      <div className="flex-1 overflow-hidden">
        <ChatWindow
          messages={messages}
          onSendMessage={onSendMessage}
          isThinking={isThinking}
        />
      </div>

    </div>
  );
}
