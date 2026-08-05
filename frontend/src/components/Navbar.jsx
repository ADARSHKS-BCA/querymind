import React from 'react';
import { Database, FileSpreadsheet, RotateCcw, Sparkles } from 'lucide-react';

export default function Navbar({ activeSession, onNewSession }) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Logo & Title */}
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-bold text-lg tracking-tight text-white">DataChat AI</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 font-medium border border-indigo-500/20">
                LangGraph 2.0
              </span>
            </div>
            <p className="text-xs text-slate-400">Natural Language SQL Analyst</p>
          </div>
        </div>

        {/* Session Badge or Actions */}
        {activeSession ? (
          <div className="flex items-center space-x-4">
            <div className="hidden sm:flex items-center space-x-3 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
              <span className="font-medium text-slate-200 truncate max-w-[160px]">
                {activeSession.file_name}
              </span>
              <span className="text-slate-500">•</span>
              <span className="text-slate-400">
                {activeSession.rows.toLocaleString()} rows
              </span>
            </div>

            <button
              onClick={onNewSession}
              className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-800/80 hover:bg-slate-800 text-slate-300 hover:text-white text-xs font-medium border border-slate-700/60 transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>New File</span>
            </button>
          </div>
        ) : (
          <div className="flex items-center space-x-2 text-xs text-slate-400">
            <Database className="w-4 h-4 text-indigo-400" />
            <span>SQLite Dynamic DB Engine</span>
          </div>
        )}
      </div>
    </header>
  );
}
