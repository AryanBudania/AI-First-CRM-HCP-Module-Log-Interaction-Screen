from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.database import get_db
from app.agent.graph import build_graph
from app import schemas

router = APIRouter(prefix="/api/chat", tags=["chat"])

# In-memory session store keyed by session_id -> list of LangChain messages.
# Swap for Redis/DB-backed storage in production so history survives restarts
# and works across multiple backend instances.
_SESSIONS: dict[str, list] = {}


@router.post("", response_model=schemas.ChatResponse)
def chat(payload: schemas.ChatMessage, db: Session = Depends(get_db)):
    history = _SESSIONS.setdefault(payload.session_id, [])
    history.append(HumanMessage(content=payload.message))

    graph = build_graph(db)
    result = graph.invoke({"messages": history})

    new_messages = result["messages"]
    _SESSIONS[payload.session_id] = new_messages

    reply_text = ""
    tool_calls_used = []
    for m in reversed(new_messages):
        if isinstance(m, AIMessage) and m.content:
            reply_text = m.content
            break
    for m in new_messages:
        if isinstance(m, ToolMessage):
            tool_calls_used.append(m.name)

    return schemas.ChatResponse(
        reply=reply_text or "Got it.",
        suggested_followups=[],
        interaction_draft=None,
        tool_calls=tool_calls_used,
    )
