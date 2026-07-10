import uuid
import enum
from datetime import datetime

from sqlalchemy import (
    Column, String, Text, DateTime, ForeignKey, Enum, Boolean, Table
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class SentimentEnum(str, enum.Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"


class InteractionTypeEnum(str, enum.Enum):
    meeting = "Meeting"
    call = "Call"
    email = "Email"
    conference = "Conference"
    virtual = "Virtual"


# Many-to-many: interaction <-> attendee (reps/colleagues who joined)
interaction_attendees = Table(
    "interaction_attendees",
    Base.metadata,
    Column("interaction_id", String(36), ForeignKey("interactions.id")),
    Column("user_id", String(36), ForeignKey("users.id")),
)

interaction_materials = Table(
    "interaction_materials",
    Base.metadata,
    Column("interaction_id", String(36), ForeignKey("interactions.id")),
    Column("material_id", String(36), ForeignKey("materials.id")),
)


class HCP(Base):
    __tablename__ = "hcps"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255))
    hospital = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp")


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    role = Column(String(100))  # e.g. "Field Rep", "Manager"


class Material(Base):
    __tablename__ = "materials"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    title = Column(String(255), nullable=False)
    material_type = Column(String(100))  # brochure, PDF, deck, etc.
    url = Column(String(500))


class Sample(Base):
    __tablename__ = "samples"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    product_name = Column(String(255), nullable=False)
    lot_number = Column(String(100))


class InteractionSample(Base):
    __tablename__ = "interaction_samples"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    interaction_id = Column(String(36), ForeignKey("interactions.id"))
    sample_id = Column(String(36), ForeignKey("samples.id"))
    quantity = Column(String(20), default="1")


class Interaction(Base):
    __tablename__ = "interactions"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)
    logged_by = Column(String(36), ForeignKey("users.id"))

    interaction_type = Column(Enum(InteractionTypeEnum), default=InteractionTypeEnum.meeting)
    interaction_date = Column(DateTime, nullable=False)

    topics_discussed = Column(Text)
    outcomes = Column(Text)
    follow_up_actions = Column(Text)
    sentiment = Column(Enum(SentimentEnum), default=SentimentEnum.neutral)

    # raw free-text captured from chat / voice before structuring, kept for audit + re-summarization
    raw_source_text = Column(Text)
    source_channel = Column(String(20), default="form")  # "form" | "chat" | "voice"

    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
    attendees = relationship("User", secondary=interaction_attendees)
    materials = relationship("Material", secondary=interaction_materials)


class AuditLog(Base):
    """Tracks every AI-driven or manual edit to an interaction — required for pharma compliance trails."""
    __tablename__ = "audit_logs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    interaction_id = Column(String(36), ForeignKey("interactions.id"))
    field_changed = Column(String(100))
    old_value = Column(Text)
    new_value = Column(Text)
    changed_by = Column(String(100))  # user id or "ai_agent"
    changed_at = Column(DateTime, default=datetime.utcnow)
