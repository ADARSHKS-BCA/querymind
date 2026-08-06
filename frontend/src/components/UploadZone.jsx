import React, { useState, useRef } from 'react';
import { UploadCloud, FileSpreadsheet, FileText, AlertCircle, Loader2 } from 'lucide-react';

export default function UploadZone({ onUpload, isLoading, error }) {
  const [isDragOver, setIsDragOver] = useState(false);
  const fileInputRef = useRef(null);

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  };

  const handleFileSelected = (file) => {
    const filename = file.name.toLowerCase();
    if (!filename.endsWith('.csv') && !filename.endsWith('.xlsx') && !filename.endsWith('.xls')) {
      alert('Invalid file format. Please upload a .csv or .xlsx file.');
      return;
    }
    onUpload(file);
  };

  const handleClick = () => {
    fileInputRef.current?.click();
  };

  const handleInputChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileSelected(e.target.files[0]);
    }
  };

  return (
    <div className="w-full">
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleInputChange}
        accept=".csv, .xlsx, .xls"
        className="hidden"
      />

      <div
        onClick={handleClick}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`relative group cursor-pointer rounded-2xl border-2 border-dashed transition-all duration-300 p-8 sm:p-12 text-center flex flex-col items-center justify-center ${
          isDragOver
            ? 'border-indigo-500 bg-indigo-500/10 scale-[1.01]'
            : 'border-slate-300 dark:border-slate-700/70 hover:border-indigo-500/60 bg-slate-50/70 dark:bg-slate-900/50 hover:bg-slate-100 dark:hover:bg-slate-900/80'
        }`}
      >
        {/* Glow backdrop effect */}
        <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-indigo-500/5 via-purple-500/5 to-pink-500/5 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none" />

        {isLoading ? (
          <div className="flex flex-col items-center space-y-4 py-4">
            <div className="w-16 h-16 rounded-full bg-indigo-500/10 flex items-center justify-center border border-indigo-500/20">
              <Loader2 className="w-8 h-8 text-indigo-600 dark:text-indigo-400 animate-spin" />
            </div>
            <div>
              <p className="text-base font-semibold text-slate-800 dark:text-slate-200">Processing Your Dataset...</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Parsing schema & instantiating in-memory SQLite DB</p>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-4 relative z-10">
            <div className="w-16 h-16 rounded-2xl bg-indigo-500/10 dark:bg-gradient-to-tr dark:from-indigo-500/10 dark:to-purple-500/10 border border-indigo-500/20 flex items-center justify-center group-hover:scale-110 transition-transform duration-300 shadow-lg shadow-indigo-500/5">
              <UploadCloud className="w-8 h-8 text-indigo-600 dark:text-indigo-400 group-hover:text-indigo-500 dark:group-hover:text-indigo-300 transition-colors" />
            </div>

            <div>
              <p className="text-lg font-semibold text-slate-800 dark:text-slate-200">
                Drag & Drop your dataset here
              </p>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                or <span className="text-indigo-600 dark:text-indigo-400 font-medium hover:underline">browse files</span> from your computer
              </p>
            </div>

            <div className="flex items-center space-x-3 pt-2">
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-300 shadow-sm">
                <FileText className="w-3.5 h-3.5 text-blue-500 dark:text-blue-400" />
                <span>CSV (*.csv)</span>
              </span>
              <span className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-300 shadow-sm">
                <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-500 dark:text-emerald-400" />
                <span>Excel (*.xlsx, *.xls)</span>
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Error alert */}
      {error && (
        <div className="mt-4 p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-700 dark:text-rose-300 flex items-start space-x-3 text-sm animate-fade-in">
          <AlertCircle className="w-5 h-5 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Upload Failed</p>
            <p className="text-xs text-rose-600/90 dark:text-rose-300/80 mt-0.5">{error}</p>
          </div>
        </div>
      )}
    </div>
  );
}
