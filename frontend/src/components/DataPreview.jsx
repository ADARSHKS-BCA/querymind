import React from 'react';
import { Eye, CheckCircle } from 'lucide-react';

export default function DataPreview({ sessionInfo }) {
  if (!sessionInfo || !sessionInfo.preview || sessionInfo.preview.length === 0) {
    return null;
  }

  const columns = sessionInfo.columns || Object.keys(sessionInfo.preview[0]);

  return (
    <div className="w-full space-y-4 animate-slide-up">
      {/* Header Info */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Eye className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">
            Dataset Preview (First 5 Rows)
          </h3>
        </div>
        <div className="flex items-center space-x-2 text-xs text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-900 px-3 py-1 rounded-full border border-slate-200 dark:border-slate-800">
          <CheckCircle className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
          <span>Table: <code className="text-indigo-600 dark:text-indigo-300 font-mono">{sessionInfo.table_name}</code></span>
        </div>
      </div>

      {/* Table Container */}
      <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 backdrop-blur-sm shadow-md dark:shadow-xl transition-colors">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-slate-100 dark:bg-slate-800/80 border-b border-slate-200 dark:border-slate-700/80 text-slate-700 dark:text-slate-300 font-semibold">
              {columns.map((col, idx) => (
                <th key={idx} className="px-4 py-3 whitespace-nowrap font-mono">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60 text-slate-700 dark:text-slate-300">
            {sessionInfo.preview.map((row, rIdx) => (
              <tr key={rIdx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors">
                {columns.map((col, cIdx) => (
                  <td key={cIdx} className="px-4 py-2.5 whitespace-nowrap">
                    {row[col] === null || row[col] === undefined ? (
                      <span className="text-slate-400 dark:text-slate-600 italic">null</span>
                    ) : (
                      String(row[col])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
