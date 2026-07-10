import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { sendChatMessage } from '../../api/client';

const initialState = {
  sessionId: crypto.randomUUID(),
  messages: [
    {
      role: 'assistant',
      text: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.',
    },
  ],
  status: 'idle', // idle | sending | error
};

export const sendMessage = createAsyncThunk(
  'chat/send',
  async (text, { getState }) => {
    const { sessionId } = getState().chat;
    return sendChatMessage(sessionId, text);
  }
);

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    pushUserMessage(state, action) {
      state.messages.push({ role: 'user', text: action.payload });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.status = 'sending';
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'idle';
        state.messages.push({ role: 'assistant', text: action.payload.reply });
      })
      .addCase(sendMessage.rejected, (state) => {
        state.status = 'error';
        state.messages.push({
          role: 'assistant',
          text: "Sorry, I couldn't reach the server. Please try again.",
        });
      });
  },
});

export const { pushUserMessage } = chatSlice.actions;
export default chatSlice.reducer;
