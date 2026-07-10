from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class InteractionCreate(BaseModel):
    hcp_name: str
    interaction_type: str = "Meeting"
    interaction_date: datetime
    attendees: List[str] = []
    topics_discussed: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    sentiment: Optional[str] = "neutral"
    materials_shared: List[str] = []
    samples_distributed: List[str] = []
    source_channel: str = "form"


class InteractionUpdate(BaseModel):
    topics_discussed: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    sentiment: Optional[str] = None
    interaction_date: Optional[datetime] = None
    changed_by: str = "user"


class InteractionOut(BaseModel):
    id: str
    hcp_id: str
    interaction_type: str
    interaction_date: datetime
    topics_discussed: Optional[str]
    outcomes: Optional[str]
    follow_up_actions: Optional[str]
    sentiment: str

    class Config:
        from_attributes = True


class ChatMessage(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    suggested_followups: List[str] = []
    interaction_draft: Optional[dict] = None
    tool_calls: List[str] = []
