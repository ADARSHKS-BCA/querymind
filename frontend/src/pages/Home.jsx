import React from 'react';
import { ArrowRight, Database, ShieldCheck, Zap } from 'lucide-react';
import UploadZone from '../components/UploadZone';
import DataPreview from '../components/DataPreview';

export default function Home({ onUpload, isLoading, error, sessionInfo, onStartChat }) {
  return (
    <div className="max-w-4xl mx-auto px-4 py-8 sm:py-12 space-y-8 animate-fade-in">
      
      {/* Hero Header (Next-Gen Data Intelligence pill badge removed) */}
      <div className="text-center space-y-3">
        <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Chat with your <span className="gradient-text">CSV & Excel</span> files
        </h1>
        <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400 max-w-xl mx-auto leading-relaxed">
          Upload any tabular dataset. Our LangGraph AI pipeline creates a dynamic SQLite database and answers your questions with verified SQL queries.
        </p>
      </div>

      {/* Upload Zone & Actions */}
      <div className="glass-card rounded-3xl p-6 sm:p-8 space-y-8 shadow-xl dark:shadow-2xl transition-colors">
        <UploadZone onUpload={onUpload} isLoading={isLoading} error={error} />

        {/* Data Preview section */}
        {sessionInfo && (
          <div className="space-y-6 pt-4 border-t border-slate-200 dark:border-slate-800">
            <DataPreview sessionInfo={sessionInfo} />

            {/* Ask Questions Button (Rocket emoji removed) */}
            <button
              onClick={onStartChat}
              className="w-full py-4 rounded-xl gradient-btn text-white font-bold text-base shadow-lg shadow-indigo-500/20 hover:shadow-indigo-500/35 flex items-center justify-center space-x-2 transition-all transform hover:-translate-y-0.5"
            >
              <span>Ask Questions</span>
              <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        )}
      </div>

      {/* Value Props Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-2 transition-colors">
          <Database className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200">Dynamic In-Memory SQLite</h4>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">Instant CSV/Excel to SQLite conversion on the fly.</p>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-2 transition-colors">
          <ShieldCheck className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200">Strict SELECT-Only Validation</h4>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">Blocks destructive SQL (DROP, DELETE, UPDATE) automatically.</p>
        </div>

        <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-2 transition-colors">
          <Zap className="w-5 h-5 text-amber-500 dark:text-amber-400" />
          <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200">Self-Correcting 3-Retry Loop</h4>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">LangGraph retries failed queries by feeding errors back to Llama 3.3 70B.</p>
        </div>
      </div>

    </div>
  );
}
