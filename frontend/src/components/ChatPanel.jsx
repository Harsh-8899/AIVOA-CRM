import React, { useState, useRef, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { addMessage, setLoading } from '../store/chatSlice';
import { updateFormState } from '../store/formSlice';
import { MessageSquare, Send, Sparkles, AlertCircle, RefreshCw, Wrench, Search, BookOpen, FileEdit, Calendar, CheckCircle } from 'lucide-react';

const API_URL = 'http://localhost:8000';

// Human-readable tool names and icons
const TOOL_LABELS = {
  search_hcp_tool: { label: 'Searched HCP Database', icon: '🔍' },
  list_brochures_tool: { label: 'Listed Product Brochures', icon: '📋' },
  log_interaction_tool: { label: 'Populated Form Fields', icon: '✍️' },
  edit_interaction_tool: { label: 'Updated Form Fields', icon: '✏️' },
  schedule_followup_tool: { label: 'Scheduled Follow-up', icon: '📅' },
  finalize_interaction_tool: { label: 'Finalized & Saved to CRM', icon: '💾' },
};

const ChatPanel = () => {
  const dispatch = useDispatch();
  const { messages, isLoading } = useSelector((state) => state.chat);
  const formState = useSelector((state) => state.form.fields);
  const selectedHcp = useSelector((state) => state.form.selectedHcp);

  const [input, setInput] = useState('');
  const [lastToolCalls, setLastToolCalls] = useState([]);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const handleSendMessage = async (text) => {
    if (!text.trim() || isLoading) return;

    const userMsg = { role: 'user', content: text };
    dispatch(addMessage(userMsg));
    dispatch(setLoading(true));
    setInput('');
    setLastToolCalls([]);

    const chatHistory = [...messages, userMsg].map((msg) => ({
      role: msg.role,
      content: msg.content,
    }));

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: chatHistory,
          form_state: formState,
          selected_hcp: selectedHcp || {},
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server error: ${response.status}`);
      }

      const data = await response.json();

      // Update Redux stores
      dispatch(updateFormState({
        form_state: data.form_state,
        selected_hcp: data.selected_hcp,
      }));

      // Track which tools were called
      if (data.tool_calls_made && data.tool_calls_made.length > 0) {
        setLastToolCalls(data.tool_calls_made);
      }

      dispatch(addMessage({
        role: 'assistant',
        content: data.message,
      }));

    } catch (error) {
      console.error('Error communicating with AI assistant:', error);
      dispatch(addMessage({
        role: 'assistant',
        content: `⚠️ ${error.message || 'Failed to communicate with the server. Please ensure the FastAPI backend is running on port 8000 and your GROQ_API_KEY is configured.'}`,
      }));
    } finally {
      dispatch(setLoading(false));
    }
  };

  const suggestions = [
    { label: '🔍 Search cardiologist', prompt: 'Search for cardiologists in the CRM database.' },
    { label: '📋 Show brochures', prompt: 'What brochures do we have in our product portfolio?' },
    { label: '✍️ Log Dr Patel visit', prompt: 'Log a visit with Dr Michael Patel today. The sentiment was positive. We discussed clinical trial results of CardioVast and I shared the CardioVast 10mg Brochure.' },
    { label: '✏️ Modify sentiment', prompt: 'Actually, change the sentiment to Neutral, update the discussion summary to note he wants patient coupon cards, and add a follow-up for next Monday.' },
    { label: '💾 Finalize interaction', prompt: 'Perfect, please finalize and submit this interaction log.' },
  ];

  return (
    <div className="glass-card">
      <div className="card-header">
        <div className="card-title">
          <MessageSquare size={18} style={{ color: 'var(--color-primary)' }} />
          <span>AI Sales Copilot</span>
        </div>
        {isLoading && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.75rem', color: 'var(--color-primary)' }}>
            <div className="spinner"></div>
            <span>Processing...</span>
          </div>
        )}
      </div>

      <div className="card-body scroller" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
        {/* Messages */}
        <div className="chat-messages" style={{ flex: 1, overflowY: 'auto' }}>
          {messages.map((msg, i) => (
            <div key={i} className={`message-bubble ${msg.role === 'user' ? 'message-user' : 'message-assistant'}`}>
              {msg.content}
            </div>
          ))}

          {/* Tool call badges — show after last response */}
          {lastToolCalls.length > 0 && !isLoading && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginTop: '0.25rem', marginBottom: '0.5rem' }}>
              {lastToolCalls.map((toolName, i) => {
                const info = TOOL_LABELS[toolName] || { label: toolName, icon: '🔧' };
                return (
                  <span key={i} className="tool-status-container" style={{ animation: 'none', opacity: 1 }}>
                    <span>{info.icon}</span>
                    <span>{info.label}</span>
                  </span>
                );
              })}
            </div>
          )}

          {isLoading && (
            <div className="typing-indicator">
              <div className="dot"></div>
              <div className="dot"></div>
              <div className="dot"></div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Suggestions & Input */}
        <div style={{ marginTop: '1rem' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--color-neutral-light)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '0.4rem' }}>
            Quick Actions
          </div>
          <div className="chips-container">
            {suggestions.map((item, idx) => (
              <button
                key={idx}
                disabled={isLoading}
                onClick={() => handleSendMessage(item.prompt)}
                className="suggestion-chip"
              >
                {item.label}
              </button>
            ))}
          </div>

          <form
            onSubmit={(e) => { e.preventDefault(); handleSendMessage(input); }}
            className="chat-input-container"
          >
            <input
              id="chat-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask Copilot to log, update, or search..."
              disabled={isLoading}
              className="chat-input"
              autoComplete="off"
            />
            <button type="submit" disabled={isLoading || !input.trim()} className="send-button">
              <Send size={14} />
              <span>Send</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default ChatPanel;
