import React, { useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { clearUpdatedFields } from '../store/formSlice';
import { Lock, FileText, CheckCircle2, AlertCircle, Sparkles, Building, User, Mail, Phone } from 'lucide-react';

const FormPanel = () => {
  const dispatch = useDispatch();
  const { fields, selectedHcp, updatedFields } = useSelector((state) => state.form);

  // Clear highlight effects after 2 seconds
  useEffect(() => {
    if (updatedFields.length > 0) {
      const timer = setTimeout(() => {
        dispatch(clearUpdatedFields());
      }, 2000);
      return () => clearTimeout(timer);
    }
  }, [updatedFields, dispatch]);

  const isHighlighted = (fieldKey) => {
    return updatedFields.includes(fieldKey) ? 'pulse-highlight' : '';
  };

  return (
    <div className="glass-card">
      <div className="card-header">
        <div className="card-title">
          <FileText size={18} className="text-primary" />
          <span>HCP Interaction Log Form</span>
        </div>
        <span className={`status-pill ${fields.status === 'Completed' ? 'status-completed' : 'status-draft'}`}>
          {fields.status === 'Completed' ? (
            <>
              <CheckCircle2 size={13} />
              <span>Completed & Saved</span>
            </>
          ) : (
            <>
              <Sparkles size={13} />
              <span>Drafting Log</span>
            </>
          )}
        </span>
      </div>

      <div className="card-body scroller">
        {/* Visual Cue Banner */}
        <div className="read-only-banner">
          <Lock size={16} className="text-amber-600" />
          <div>
            <strong>Interactive AI Field Control:</strong> Manual inputs on this form are disabled. Speak with your Copilot assistant on the right to populate, update, and finalize this log.
          </div>
        </div>

        {/* Selected HCP Profile Block */}
        {selectedHcp && (
          <div className="hcp-profile-box">
            <div className="profile-item" style={{ gridColumn: 'span 2' }}>
              <div className="profile-label">Linked HCP Profile</div>
              <div className="profile-val" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', fontSize: '0.9rem', fontWeight: 600 }}>
                <User size={14} className="text-indigo-600" />
                {selectedHcp.name}
              </div>
            </div>
            <div className="profile-item">
              <div className="profile-label">Specialty</div>
              <div className="profile-val">{selectedHcp.specialty}</div>
            </div>
            <div className="profile-item">
              <div className="profile-label">Hospital / Institution</div>
              <div className="profile-val" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                <Building size={12} className="text-slate-400" />
                {selectedHcp.hospital || 'N/A'}
              </div>
            </div>
            <div className="profile-item">
              <div className="profile-label">Contact Email</div>
              <div className="profile-val" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                <Mail size={12} className="text-slate-400" />
                {selectedHcp.email || 'N/A'}
              </div>
            </div>
            <div className="profile-item">
              <div className="profile-label">Office Phone</div>
              <div className="profile-val" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                <Phone size={12} className="text-slate-400" />
                {selectedHcp.phone || 'N/A'}
              </div>
            </div>
          </div>
        )}

        <form onSubmit={(e) => e.preventDefault()}>
          {/* HCP Name */}
          <div className="form-group">
            <label className="form-label">Healthcare Professional (HCP) Name</label>
            <input
              type="text"
              value={fields.hcp_name}
              disabled
              placeholder="e.g., Dr. Michael Patel"
              className={`form-input ${isHighlighted('hcp_name')}`}
            />
          </div>

          {/* Specialty */}
          <div className="form-group">
            <label className="form-label">Specialty</label>
            <input
              type="text"
              value={fields.specialty}
              disabled
              placeholder="Automatically resolved specialty"
              className={`form-input ${isHighlighted('specialty')}`}
            />
          </div>

          {/* Interaction Date */}
          <div className="form-group">
            <label className="form-label">Interaction Date</label>
            <input
              type="date"
              value={fields.date}
              disabled
              className={`form-input ${isHighlighted('date')}`}
            />
          </div>

          {/* Sentiment */}
          <div className="form-group">
            <label className="form-label">Sentiment</label>
            <select
              value={fields.sentiment}
              disabled
              className={`form-select ${isHighlighted('sentiment')}`}
            >
              <option value="Positive">Positive</option>
              <option value="Neutral">Neutral</option>
              <option value="Negative">Negative</option>
            </select>
          </div>

          {/* Key Discussion Summary */}
          <div className="form-group">
            <label className="form-label">Discussion Summary</label>
            <textarea
              value={fields.summary}
              disabled
              placeholder="Describe the topics discussed, physician queries, or products presented..."
              className={`form-textarea ${isHighlighted('summary')}`}
            />
          </div>

          {/* Brochures Shared */}
          <div className="form-group">
            <label className="form-label">Brochures & Clinical Materials Shared</label>
            <div className={`form-input ${isHighlighted('brochures_shared')}`} style={{ minHeight: '42px', height: 'auto', display: 'flex', alignItems: 'center' }}>
              {fields.brochures_shared.length === 0 ? (
                <span className="text-slate-400" style={{ fontSize: '0.85rem' }}>No brochures shared yet</span>
              ) : (
                <div className="badge-container">
                  {fields.brochures_shared.map((brochure, i) => (
                    <span key={i} className="shared-badge">
                      <Sparkles size={11} />
                      {brochure}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Follow-up Scheduled */}
          <div className="form-group" style={{ display: 'grid', gridTemplateColumns: '1fr 1.5fr', gap: '1rem', marginBottom: 0 }}>
            <div>
              <label className="form-label">Follow-up Date</label>
              <input
                type="date"
                value={fields.followup_date || ''}
                disabled
                className={`form-input ${isHighlighted('followup_date')}`}
              />
            </div>
            <div>
              <label className="form-label">Follow-up Action Notes</label>
              <input
                type="text"
                value={fields.followup_notes || ''}
                disabled
                placeholder="e.g., Deliver Clinical study report"
                className={`form-input ${isHighlighted('followup_notes')}`}
              />
            </div>
          </div>
        </form>
      </div>
    </div>
  );
};

export default FormPanel;
