import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  fields: {
    hcp_name: '',
    specialty: '',
    date: '',
    sentiment: 'Neutral',
    summary: '',
    brochures_shared: [],
    followup_date: '',
    followup_notes: '',
    status: 'Draft'
  },
  selectedHcp: null,
  updatedFields: []
};

const formSlice = createSlice({
  name: 'form',
  initialState,
  reducers: {
    updateFormState: (state, action) => {
      const nextFields = action.payload.form_state || {};
      const nextHcp = action.payload.selected_hcp;

      // Identify changed fields to trigger highlight animations
      const changes = [];
      Object.keys(state.fields).forEach((key) => {
        const prev = state.fields[key];
        const next = nextFields[key];

        // Skip if the incoming payload doesn't contain this key
        if (next === undefined) return;

        if (Array.isArray(prev) && Array.isArray(next)) {
          if (JSON.stringify(prev) !== JSON.stringify(next)) {
            changes.push(key);
          }
        } else if (prev !== next) {
          changes.push(key);
        }
      });

      // Merge only defined keys (preserves existing fields if backend omits them)
      state.fields = { ...state.fields, ...nextFields };
      state.updatedFields = changes;

      if (nextHcp && typeof nextHcp === 'object' && Object.keys(nextHcp).length > 0) {
        state.selectedHcp = nextHcp;
      }
    },
    clearUpdatedFields: (state) => {
      state.updatedFields = [];
    },
    clearFormState: (state) => {
      state.fields = { ...initialState.fields, brochures_shared: [] };
      state.selectedHcp = null;
      state.updatedFields = [];
    }
  }
});

export const { updateFormState, clearUpdatedFields, clearFormState } = formSlice.actions;
export default formSlice.reducer;
