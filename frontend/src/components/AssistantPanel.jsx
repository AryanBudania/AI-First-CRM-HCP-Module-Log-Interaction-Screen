import React, { useRef, useState, useEffect } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { pushUserMessage, sendMessage } from '../store/slices/chatSlice';

export default function AssistantPanel() {
  const dispatch = useDispatch();
  const messages = useSelector((s) => s.chat.messages);
  const status = useSelector((s) => s.chat.status);
  const [input, setInput] = useState('');
  const listRef = useRef(null);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight });
  }, [messages]);

  const handleSend = () => {
    if (!input.trim()) return;
    dispatch(pushUserMessage(input));
    dispatch(sendMessage(input));
    setInput('');
  };

  return (
    <div className="assistant-panel">
      <div className="assistant-header">
        <span className="dot" />
        <div>
          <div className="title">AI Assistant</div>
          <div className="subtitle">Log interaction via chat</div>
        </div>
      </div>

      <div className="assistant-messages" ref={listRef}>
        {messages.map((m, i) => (
          <div key={i} className={`assistant-bubble ${m.role === 'user' ? 'user' : ''}`}>
            {m.text}
          </div>
        ))}
        {status === 'sending' && <div className="assistant-bubble">Thinking...</div>}
      </div>

      <div className="assistant-input-row">
        <input
          type="text"
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
        />
        <button className="btn-primary" onClick={handleSend}>Log</button>
      </div>
    </div>
  );
}
