import React from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { setMode } from '../store/slices/interactionSlice';
import InteractionForm from './InteractionForm';
import ChatLogger from './ChatLogger';
import AssistantPanel from './AssistantPanel';

export default function LogInteractionScreen() {
  const dispatch = useDispatch();
  const mode = useSelector((s) => s.interaction.mode);

  return (
    <>
      <h1 className="screen-title">Log HCP Interaction</h1>

      <div className="layout">
        <div className="card">
          <div className="mode-toggle">
            <button
              className={mode === 'form' ? 'active' : ''}
              onClick={() => dispatch(setMode('form'))}
            >
              Structured Form
            </button>
            <button
              className={mode === 'chat' ? 'active' : ''}
              onClick={() => dispatch(setMode('chat'))}
            >
              Conversational
            </button>
          </div>

          {mode === 'form' ? <InteractionForm /> : <ChatLogger />}
        </div>

        <div className="card">
          <AssistantPanel />
        </div>
      </div>
    </>
  );
}
