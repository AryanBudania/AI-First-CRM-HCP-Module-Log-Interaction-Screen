import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  updateField,
  acceptFollowup,
  submitInteraction,
} from '../store/slices/interactionSlice';

const SENTIMENTS = [
  { key: 'positive', label: 'Positive' },
  { key: 'neutral', label: 'Neutral' },
  { key: 'negative', label: 'Negative' },
];

export default function InteractionForm() {
  const dispatch = useDispatch();
  const form = useSelector((s) => s.interaction.form);
  const status = useSelector((s) => s.interaction.status);
  const suggestions = useSelector((s) => s.interaction.aiSuggestedFollowups);

  const set = (field) => (e) => dispatch(updateField({ field, value: e.target.value }));

  return (
    <div>
      {status === 'saved' && <div className="status-banner saved">Interaction logged successfully.</div>}
      {status === 'error' && <div className="status-banner error">Something went wrong saving this interaction.</div>}

      <div className="section-title">Interaction Details</div>

      <div className="field-row field-group">
        <div>
          <label>HCP Name</label>
          <input type="text" placeholder="Search or select HCP..." value={form.hcpName} onChange={set('hcpName')} />
        </div>
        <div>
          <label>Interaction Type</label>
          <select value={form.interactionType} onChange={set('interactionType')}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
            <option>Virtual</option>
          </select>
        </div>
      </div>

      <div className="field-row field-group">
        <div>
          <label>Date</label>
          <input type="date" value={form.date} onChange={set('date')} />
        </div>
        <div>
          <label>Time</label>
          <input type="time" value={form.time} onChange={set('time')} />
        </div>
      </div>

      <div className="field-group">
        <label>Attendees</label>
        <input type="text" placeholder="Enter names or search..." value={form.attendees.join(', ')}
          onChange={(e) => dispatch(updateField({ field: 'attendees', value: e.target.value.split(',').map(s => s.trim()) }))} />
      </div>

      <div className="field-group">
        <label>Topics Discussed</label>
        <textarea placeholder="Enter key discussion points..." value={form.topicsDiscussed} onChange={set('topicsDiscussed')} />
      </div>

      <div className="field-group">
        <div className="section-title">Materials Shared / Samples Distributed</div>
        <div className="chip-row">
          <div>
            <strong style={{ fontSize: 13 }}>Materials Shared</strong>
            <div className="muted">{form.materialsShared.length ? form.materialsShared.join(', ') : 'No materials added.'}</div>
          </div>
          <button className="btn-secondary" type="button">Search/Add</button>
        </div>
        <div className="chip-row">
          <div>
            <strong style={{ fontSize: 13 }}>Samples Distributed</strong>
            <div className="muted">{form.samplesDistributed.length ? form.samplesDistributed.join(', ') : 'No samples added.'}</div>
          </div>
          <button className="btn-secondary" type="button">Add Sample</button>
        </div>
      </div>

      <div className="field-group">
        <div className="section-title">Observed/Inferred HCP Sentiment</div>
        <div className="sentiment-row">
          {SENTIMENTS.map((s) => (
            <label key={s.key} className={`sentiment-option ${s.key}`}>
              <input
                type="radio"
                name="sentiment"
                checked={form.sentiment === s.key}
                onChange={() => dispatch(updateField({ field: 'sentiment', value: s.key }))}
              />
              {s.label}
            </label>
          ))}
        </div>
      </div>

      <div className="field-group">
        <label>Outcomes</label>
        <textarea placeholder="Key outcomes or agreements..." value={form.outcomes} onChange={set('outcomes')} />
      </div>

      <div className="field-group">
        <label>Follow-up Actions</label>
        <textarea placeholder="Enter next steps or tasks..." value={form.followUpActions} onChange={set('followUpActions')} />

        {suggestions.length > 0 && (
          <div className="followup-suggestions">
            <strong>AI Suggested Follow-ups</strong>
            <ul>
              {suggestions.map((s) => (
                <li key={s}>
                  {s}
                  <button type="button" onClick={() => dispatch(acceptFollowup(s))}>+ Add</button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <div className="submit-row">
        <button
          className="btn-primary"
          disabled={status === 'saving' || !form.hcpName}
          onClick={() => dispatch(submitInteraction())}
        >
          {status === 'saving' ? 'Saving...' : 'Log Interaction'}
        </button>
      </div>
    </div>
  );
}
