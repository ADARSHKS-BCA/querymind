import React, { useState } from 'react';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Chat from './pages/Chat';
import { uploadFile, sendQuestion, deleteSession } from './services/api';

export default function App() {
  const [currentView, setCurrentView] = useState('home'); // 'home' | 'chat'
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isThinking, setIsThinking] = useState(false);
  const [uploadError, setUploadError] = useState(null);

  // File Upload Handler
  const handleUpload = async (file) => {
    setIsLoading(true);
    setUploadError(null);

    try {
      const data = await uploadFile(file);
      setActiveSession(data);
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Failed to parse file';
      setUploadError(msg);
      setActiveSession(null);
    } finally {
      setIsLoading(false);
    }
  };

  // Start Chat Handler
  const handleStartChat = () => {
    if (activeSession) {
      setCurrentView('chat');
    }
  };

  // Send Question Handler
  const handleSendMessage = async (question) => {
    if (!activeSession) return;

    // Append user message immediately
    const userMessage = { role: 'user', content: question };
    setMessages((prev) => [...prev, userMessage]);
    setIsThinking(true);

    try {
      const response = await sendQuestion(activeSession.session_id, question);

      const botMessage = {
        role: 'assistant',
        content: response.answer,
        sqlQuery: response.sql_query,
        retryCount: response.retry_count,
        isError: response.error === 'BLOCKED' || Boolean(response.error && response.retry_count >= 3),
      };

      setMessages((prev) => [...prev, botMessage]);
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Error executing query';
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `❌ **Error:** ${errorMsg}`,
          isError: true,
        },
      ]);
    } finally {
      setIsThinking(false);
    }
  };

  // New Session / Reset Handler
  const handleNewSession = async () => {
    if (activeSession?.session_id) {
      try {
        await deleteSession(activeSession.session_id);
      } catch (err) {
        console.warn('Error terminating session:', err);
      }
    }

    setActiveSession(null);
    setMessages([]);
    setUploadError(null);
    setCurrentView('home');
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex flex-col font-sans transition-colors duration-200">
      <Navbar activeSession={activeSession} onNewSession={handleNewSession} />

      <main className="flex-1">
        {currentView === 'home' ? (
          <Home
            onUpload={handleUpload}
            isLoading={isLoading}
            error={uploadError}
            sessionInfo={activeSession}
            onStartChat={handleStartChat}
          />
        ) : (
          <Chat
            sessionInfo={activeSession}
            messages={messages}
            onSendMessage={handleSendMessage}
            isThinking={isThinking}
          />
        )}
      </main>
    </div>
  );
}
