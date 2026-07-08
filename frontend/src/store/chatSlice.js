import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  messages: [
    {
      role: 'assistant',
      content: 'Welcome to the HCP Interaction Portal! I am your AI Sales Copilot. I can help you search for HCPs, view product brochures, log new visits, and update interaction forms. Tell me who you met today!'
    }
  ],
  isLoading: false,
  statusLog: [] // For tool execution step logs
};

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    addMessage: (state, action) => {
      state.messages.push(action.payload);
    },
    setLoading: (state, action) => {
      state.isLoading = action.payload;
    },
    addStatusLog: (state, action) => {
      state.statusLog.push(action.payload);
    },
    clearStatusLogs: (state) => {
      state.statusLog = [];
    },
    clearChat: (state) => {
      state.messages = [initialState.messages[0]];
      state.statusLog = [];
    }
  }
});

export const { addMessage, setLoading, addStatusLog, clearStatusLogs, clearChat } = chatSlice.actions;
export default chatSlice.reducer;
