import { configureStore, createSlice, createAsyncThunk } from '@reduxjs/toolkit';

// Async Thunks for API calls
export const fetchHcps = createAsyncThunk('hcp/fetchHcps', async () => {
  const res = await fetch('/api/hcps');
  if (!res.ok) throw new Error('Failed to fetch HCPs');
  return await res.json();
});

export const fetchInteractions = createAsyncThunk('interaction/fetchInteractions', async (hcpId) => {
  const url = hcpId ? `/api/interactions?hcp_id=${hcpId}` : '/api/interactions';
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch interactions');
  return await res.json();
});

export const addInteraction = createAsyncThunk('interaction/addInteraction', async (interactionData) => {
  const res = await fetch('/api/interactions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(interactionData),
  });
  if (!res.ok) throw new Error('Failed to create interaction');
  return await res.json();
});

export const updateInteraction = createAsyncThunk('interaction/updateInteraction', async ({ id, data }) => {
  const res = await fetch(`/api/interactions/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error('Failed to update interaction');
  return await res.json();
});

export const deleteInteraction = createAsyncThunk('interaction/deleteInteraction', async (id) => {
  const res = await fetch(`/api/interactions/${id}`, {
    method: 'DELETE',
  });
  if (!res.ok) throw new Error('Failed to delete interaction');
  return id;
});

export const sendChatMessage = createAsyncThunk('chat/sendChatMessage', async ({ message, sessionId }) => {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) throw new Error('Failed to send message');
  return await res.json();
});

// HCP Slice
const hcpSlice = createSlice({
  name: 'hcp',
  initialState: {
    list: [],
    selectedHcpId: null,
    loading: false,
    error: null,
  },
  reducers: {
    selectHcp: (state, action) => {
      state.selectedHcpId = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => { state.loading = true; })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.loading = false;
        state.list = action.payload;
        // Default select the first HCP if not selected
        if (state.selectedHcpId === null && action.payload.length > 0) {
          state.selectedHcpId = action.payload[0].id;
        }
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      });
  },
});

// Interaction Slice
const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    list: [],
    loading: false,
    editingId: null,
    error: null,
  },
  reducers: {
    setEditingId: (state, action) => {
      state.editingId = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => { state.loading = true; })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.loading = false;
        state.list = action.payload;
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.loading = false;
        state.error = action.error.message;
      })
      .addCase(addInteraction.fulfilled, (state, action) => {
        state.list.unshift(action.payload);
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.list.findIndex(item => item.id === action.payload.id);
        if (idx !== -1) {
          state.list[idx] = action.payload;
        }
        state.editingId = null;
      })
      .addCase(deleteInteraction.fulfilled, (state, action) => {
        state.list = state.list.filter(item => item.id !== action.payload);
      })
      // Intercept Chat message tool-calls to automatically update interactions
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        const { draft_interaction } = action.payload;
        if (draft_interaction) {
          if (draft_interaction.is_new) {
            // Avoid duplication
            if (!state.list.some(item => item.id === draft_interaction.id)) {
              state.list.unshift(draft_interaction);
            }
          } else if (draft_interaction.is_edit) {
            const idx = state.list.findIndex(item => item.id === draft_interaction.id);
            if (idx !== -1) {
              state.list[idx] = draft_interaction;
            } else {
              state.list.unshift(draft_interaction);
            }
          }
        }
      });
  },
});

// Chat Slice
const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [
      {
        id: 'initial',
        sender: 'agent',
        text: 'Hello! I am your AI Sales Assistant. You can describe your HCP interaction here conversationally (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") and I will parse and log it for you.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ],
    thinking: false,
    draft: null,
    error: null,
  },
  reducers: {
    addLocalMessage: (state, action) => {
      state.messages.push(action.payload);
    },
    clearDraft: (state) => {
      state.draft = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state) => {
        state.thinking = true;
        state.error = null;
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.thinking = false;
        const { response, tool_calls, draft_interaction } = action.payload;
        state.messages.push({
          id: Date.now().toString(),
          sender: 'agent',
          text: response,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          toolCalls: tool_calls,
        });
        if (draft_interaction) {
          state.draft = draft_interaction;
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.thinking = false;
        state.error = action.error.message;
        state.messages.push({
          id: Date.now().toString(),
          sender: 'system',
          text: `Error: ${action.error.message}. Make sure the backend server is running and your GROQ_API_KEY is configured.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        });
      });
  },
});

export const { selectHcp } = hcpSlice.actions;
export const { setEditingId } = interactionSlice.actions;
export const { addLocalMessage, clearDraft } = chatSlice.actions;

export const store = configureStore({
  reducer: {
    hcp: hcpSlice.reducer,
    interaction: interactionSlice.reducer,
    chat: chatSlice.reducer,
  },
});
