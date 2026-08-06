import React from 'react';
import ReactMarkdown from 'react-markdown';
import { Bot, User, AlertTriangle } from 'lucide-react';
import SqlExpander from './SqlExpander';

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user';
  const isError = message.isError;

  return (
    <div className={`flex w-full space-x-3 sm:space-x-4 animate-slide-up ${isUser ? 'justify-end' : 'justify-start'}`}>
      
      {/* Bot Avatar */}
      {!isUser && (
        <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center text-white shrink-0 shadow-md shadow-indigo-500/20 mt-1">
          <Bot className="w-4 h-4 sm:w-5 sm:h-5" />
        </div>
      )}

      {/* Message Content Container */}
      <div className={`max-w-[85%] sm:max-w-[75%] rounded-2xl p-4 sm:p-5 shadow-sm sm:shadow-md transition-colors ${
        isUser
          ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-tr-xs'
          : isError
          ? 'bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-rose-800 dark:text-rose-200 rounded-tl-xs'
          : 'bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800/80 text-slate-800 dark:text-slate-100 rounded-tl-xs backdrop-blur-md'
      }`}>
        
        {isError && (
          <div className="flex items-center space-x-2 text-rose-600 dark:text-rose-400 font-semibold mb-2 text-xs">
            <AlertTriangle className="w-4 h-4" />
            <span>Execution Blocked / Limit Exceeded</span>
          </div>
        )}

        {/* Markdown Content */}
        <div className={`prose-sm max-w-none text-xs sm:text-sm leading-relaxed ${
          isUser ? 'text-white prose-invert' : 'prose-slate dark:prose-invert text-slate-800 dark:text-slate-100'
        }`}>
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>

        {/* SQL Expander for assistant response */}
        {!isUser && message.sqlQuery && (
          <SqlExpander sqlQuery={message.sqlQuery} retryCount={message.retryCount} />
        )}
      </div>

      {/* User Avatar */}
      {isUser && (
        <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl bg-slate-200 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 flex items-center justify-center text-slate-700 dark:text-slate-300 shrink-0 shadow-sm mt-1">
          <User className="w-4 h-4 sm:w-5 sm:h-5" />
        </div>
      )}
    </div>
  );
}
