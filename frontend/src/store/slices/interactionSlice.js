import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { createInteraction } from '../../api/client';

const initialState = {
  mode: 'form', // "form" | "chat"
  form: {
    hcpName: '',
    interactionType: 'Meeting',
    date: '',
    time: '',
    attendees: [],
    topicsDiscussed: '',
    materialsShared: [],
    samplesDistributed: [],
    sentiment: 'neutral',
    outcomes: '',
    followUpActions: '',
  },
  aiSuggestedFollowups: [],
  status: 'idle', // idle | saving | saved | error
  error: null,
};

export const submitInteraction = createAsyncThunk(
  'interaction/submit',
  async (_, { getState }) => {
    const { form } = getState().interaction;
    return createInteraction(form);
  }
);

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    setMode(state, action) {
      state.mode = action.payload;
    },
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    addAttendee(state, action) {
      state.form.attendees.push(action.payload);
    },
    addMaterial(state, action) {
      state.form.materialsShared.push(action.payload);
    },
    addSample(state, action) {
      state.form.samplesDistributed.push(action.payload);
    },
    setSuggestedFollowups(state, action) {
      state.aiSuggestedFollowups = action.payload;
    },
    acceptFollowup(state, action) {
      const text = action.payload;
      state.form.followUpActions = state.form.followUpActions
        ? `${state.form.followUpActions}\n- ${text}`
        : `- ${text}`;
      state.aiSuggestedFollowups = state.aiSuggestedFollowups.filter((f) => f !== text);
    },
    hydrateFromAgentDraft(state, action) {
      // Called when the chat agent extracts structured fields from free text,
      // so the form stays in sync no matter which interface the rep used.
      state.form = { ...state.form, ...action.payload };
    },
    resetForm() {
      return initialState;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = 'saving';
        state.error = null;
      })
      .addCase(submitInteraction.fulfilled, (state) => {
        state.status = 'saved';
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = 'error';
        state.error = action.error.message;
      });
  },
});

export const {
  setMode,
  updateField,
  addAttendee,
  addMaterial,
  addSample,
  setSuggestedFollowups,
  acceptFollowup,
  hydrateFromAgentDraft,
  resetForm,
} = interactionSlice.actions;

export default interactionSlice.reducer;
