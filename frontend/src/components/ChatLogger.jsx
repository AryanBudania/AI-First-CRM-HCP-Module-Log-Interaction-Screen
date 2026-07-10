import React, { useState } from 'react';
import { useDispatch } from 'react-redux';
import { pushUserMessage, sendMessage } from '../store/slices/chatSlice';

/**
 * The "conversational" logging mode: a single large text box where a rep
 * dictates or types the whole interaction in natural language. Submitting
 * routes the text to the same AI Assistant / LangGraph agent used in the
 * side panel — this component and AssistantPanel intentionally converge on
 * one chat thread rather than duplicating logic.
 */
export default function ChatLogger() {
  const dispatch = useDispatch();
  const [text, setText] = useState('');

  const handleSubmit = () => {
    if (!text.trim()) return;
    dispatch(pushUserMessage(text));
    dispatch(sendMessage(text));
    setText('');
  };

  return (
    <div>
      <div className="section-title">Describe the Interaction</div>
      <p className="muted" style={{ color: 'var(--color-text-muted)', fontSize: 13, marginTop: -8 }}>
        Type or paste a free-text summary — e.g. "Met Dr. Sharma at City Hospital,
        discussed OncoBoost Phase III data, positive reaction, shared the deck,
        she wants a follow-up in two weeks." The AI Assistant will extract and
        log the structured fields for you.
      </p>
      <textarea
        style={{ minHeight: 160, marginTop: 12 }}
        placeholder="Describe your interaction here..."
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <div className="submit-row">
        <button className="btn-primary" onClick={handleSubmit}>Send to AI Assistant</button>
      </div>
    </div>
  );
}
