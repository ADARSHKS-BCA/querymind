import React, { useState } from 'react';
import { ChevronDown, ChevronRight, Code2, Copy, Check, RefreshCw } from 'lucide-react';

export default function SqlExpander({ sqlQuery, retryCount = 0 }) {
  const [isOpen, setIsOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  if (!sqlQuery) return null;

  const handleCopy = (e) => {
    e.stopPropagation();
    navigator.clipboard.writeText(sqlQuery);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="mt-3 rounded-xl border border-slate-800 bg-slate-950/60 overflow-hidden text-xs">
      {/* Header button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-4 py-2.5 flex items-center justify-between bg-slate-900/60 hover:bg-slate-900 transition-colors text-slate-300 font-medium"
      >
        <div className="flex items-center space-x-2">
          <Code2 className="w-4 h-4 text-indigo-400" />
          <span>Generated SQL Query</span>
          {retryCount > 0 && (
            <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-400 text-[10px] font-semibold">
              <RefreshCw className="w-3 h-3 animate-spin" />
              <span>{retryCount}x Retry</span>
            </span>
          )}
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={handleCopy}
            className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
            title="Copy SQL"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
          {isOpen ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
        </div>
      </button>

      {/* SQL Content */}
      {isOpen && (
        <div className="p-4 bg-slate-950 border-t border-slate-800/80 font-mono text-slate-200 overflow-x-auto whitespace-pre-wrap leading-relaxed selection:bg-indigo-500 selection:text-white">
          <code className="text-indigo-300">{sqlQuery}</code>
        </div>
      )}
    </div>
  );
}
