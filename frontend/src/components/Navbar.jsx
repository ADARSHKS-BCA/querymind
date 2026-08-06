import React from 'react';
import { Database, FileSpreadsheet, RotateCcw } from 'lucide-react';
import ThemeToggle from './ThemeToggle';

export default function Navbar({ activeSession, onNewSession }) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-slate-800/80 bg-white/80 dark:bg-slate-950/80 backdrop-blur-md transition-colors duration-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Title & Subtitle (Logo icon and LangGraph badge removed cleanly) */}
        <div className="flex items-center space-x-3">
          <div>
            <h1 className="font-bold text-lg tracking-tight text-slate-900 dark:text-white leading-snug">
              DataChat AI
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 font-normal">
              Natural Language SQL Analyst
            </p>
          </div>
        </div>

        {/* Session Badge, New File, & Theme Toggle Switch */}
        <div className="flex items-center space-x-3 sm:space-x-4">
          {activeSession ? (
            <>
              <div className="hidden sm:flex items-center space-x-3 px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs">
                <FileSpreadsheet className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                <span className="font-medium text-slate-800 dark:text-slate-200 truncate max-w-[160px]">
                  {activeSession.file_name}
                </span>
                <span className="text-slate-400 dark:text-slate-500">•</span>
                <span className="text-slate-500 dark:text-slate-400">
                  {activeSession.rows.toLocaleString()} rows
                </span>
              </div>

              <button
                onClick={onNewSession}
                className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 dark:bg-slate-800/80 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white text-xs font-medium border border-slate-200 dark:border-slate-700/60 transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>New File</span>
              </button>
            </>
          ) : (
            <div className="hidden sm:flex items-center space-x-2 text-xs text-slate-500 dark:text-slate-400">
              <Database className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
              <span>SQLite Dynamic DB Engine</span>
            </div>
          )}

          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
