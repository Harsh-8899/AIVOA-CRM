import React from 'react';
import { Provider } from 'react-redux';
import { store } from './store';
import FormPanel from './components/FormPanel';
import ChatPanel from './components/ChatPanel';
import { Sparkles, Activity } from 'lucide-react';

function App() {
  return (
    <Provider store={store}>
      <div className="app-container">
        {/* Navigation / Header */}
        <header className="header">
          <div className="brand">
            <div className="brand-logo">A</div>
            <h1 className="brand-title">AIVOA CRM</h1>
            <span className="brand-badge">HCP Module</span>
          </div>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.85rem', color: 'var(--color-neutral-mid)' }}>
            <Activity size={14} className="text-emerald-500" />
            <span style={{ fontWeight: 500 }}>AI Agent: LangGraph Active</span>
          </div>
        </header>

        {/* Dashboard Split Screen Grid */}
        <main className="main-content">
          {/* Left panel - Interaction Form */}
          <FormPanel />
          
          {/* Right panel - AI Sales Copilot Chat */}
          <ChatPanel />
        </main>
      </div>
    </Provider>
  );
}

export default App;
