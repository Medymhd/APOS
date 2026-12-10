"""
APOS Database Models
PostgreSQL 17 with pgvector support
"""

import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import Column, String, DateTime, Boolean, Float, Integer, Text, JSON, ForeignKey, Index, Enum as SQLEnum, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, declarative_base
import enum

Base = declarative_base()

# PostgreSQL 18 UUIDv7 for timestamp-ordered IDs
def generate_uuid_v7() -> str:
    """Generate PostgreSQL 18 UUIDv7 for chronological ordering"""
    return str(uuid.uuid7())


class UserRole(enum.Enum):
    """User role enumeration"""
    USER = "user"
    ADMIN = "admin"
    SYSTEM = "system"


class PersonaStatus(enum.Enum):
    """Persona status enumeration"""
    ACTIVE = "active"
    PAUSED = "paused"
    DELETED = "deleted"


class ContentType(enum.Enum):
    """Content type enumeration"""
    IMAGE = "image"
    VIDEO = "video"
    TEXT = "text"
    AUDIO = "audio"


class ContentStatus(enum.Enum):
    """Content status enumeration"""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"


class RevenueSource(enum.Enum):
    """Revenue source enumeration"""
    ONLYFANS = "onlyfans"
    FANVUE = "fanvue"
    AFFILIATE = "affiliate"
    BRAND_DEAL = "brand_deal"
    TIP = "tip"
    OTHER = "other"


class User(Base):
    """User model"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid_v7)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    role = Column(SQLEnum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    personas = relationship("Persona", back_populates="user", cascade="all, delete-orphan")
    revenues = relationship("Revenue", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, username={self.username})>"


class Persona(Base):
    """Digital Persona model"""
    __tablename__ = "personas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid_v7)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    personality_traits = Column(JSONB, default=list)
    conversation_style = Column(String(100))
    lora_model = Column(String(255))
    voice_clone_id = Column(String(100))
    status = Column(SQLEnum(PersonaStatus), default=PersonaStatus.ACTIVE)
    entity_extra = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="personas")
    platforms = relationship("Platform", back_populates="persona", cascade="all, delete-orphan")
    contents = relationship("Content", back_populates="persona", cascade="all, delete-orphan")
    conversations = relationship("ConversationMemory", back_populates="persona", cascade="all, delete-orphan")
    knowledge = relationship("PersonaKnowledge", back_populates="persona", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_persona_user_status', 'user_id', 'status'),
    )

    def __repr__(self):
        return f"<Persona(id={self.id}, name={self.name}, status={self.status})>"


class Platform(Base):
    """Platform connection model"""
    __tablename__ = "platforms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(50), nullable=False)
    platform_id = Column(String(255))  # External platform ID
    connected = Column(Boolean, default=False)
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)
    followers = Column(Integer, default=0)
    engagement_rate = Column(Float, default=0.0)
    entity_extra = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    persona = relationship("Persona", back_populates="platforms")
    contents = relationship("Content", back_populates="platform")

    __table_args__ = (
        Index('idx_platform_persona_name', 'persona_id', 'name'),
    )

    def __repr__(self):
        return f"<Platform(id={self.id}, name={self.name}, connected={self.connected})>"


class Content(Base):
    """Content model"""
    __tablename__ = "contents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="CASCADE"), nullable=False, index=True)
    platform_id = Column(UUID(as_uuid=True), ForeignKey("platforms.id", ondelete="SET NULL"), nullable=True)
    type = Column(SQLEnum(ContentType), default=ContentType.IMAGE)
    status = Column(SQLEnum(ContentStatus), default=ContentStatus.DRAFT)
    media_url = Column(Text)
    media_type = Column(String(50))  # mime type
    caption = Column(Text)
    platform_post_id = Column(String(255))
    scheduled_at = Column(DateTime)
    published_at = Column(DateTime)
    engagement = Column(JSONB, default=dict)
    entity_extra = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    persona = relationship("Persona", back_populates="contents")
    platform = relationship("Platform", back_populates="contents")

    __table_args__ = (
        Index('idx_content_persona_status', 'persona_id', 'status'),
        Index('idx_content_scheduled', 'scheduled_at'),
    )

    def __repr__(self):
        return f"<Content(id={self.id}, type={self.type}, status={self.status})>"


class Revenue(Base):
    """Revenue tracking model"""
    __tablename__ = "revenues"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(SQLEnum(RevenueSource), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="SET NULL"), nullable=True, index=True)
    platform = Column(String(50))
    transaction_id = Column(String(255))
    entity_extra = Column(JSONB, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="revenues")

    __table_args__ = (
        Index('idx_revenue_timestamp', 'timestamp'),
        Index('idx_revenue_source_timestamp', 'source', 'timestamp'),
    )

    def __repr__(self):
        return f"<Revenue(id={self.id}, source={self.source}, amount={self.amount})>"


class ConversationMemory(Base):
    """Conversation memory with vector embeddings"""
    __tablename__ = "conversation_memory"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    messages = Column(JSONB, nullable=False, default=list)
    embedding = Column(JSONB)  # Store as JSON array for compatibility
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    persona = relationship("Persona", back_populates="conversations")

    __table_args__ = (
        Index('idx_conversation_persona_user', 'persona_id', 'user_id'),
    )

    def __repr__(self):
        return f"<ConversationMemory(id={self.id}, persona_id={self.persona_id}, user_id={self.user_id})>"


class PersonaKnowledge(Base):
    """Persona knowledge base for RAG"""
    __tablename__ = "persona_knowledge"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id", ondelete="CASCADE"), nullable=False, index=True)
    knowledge_type = Column(String(50), nullable=False)  # brand_guidelines, style_preferences, etc.
    title = Column(String(255))
    content = Column(Text, nullable=False)
    embedding = Column(JSONB)  # Store as JSON array for compatibility
    entity_extra = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    persona = relationship("Persona", back_populates="knowledge")

    __table_args__ = (
        Index('idx_knowledge_persona_type', 'persona_id', 'knowledge_type'),
    )

    def __repr__(self):
        return f"<PersonaKnowledge(id={self.id}, type={self.knowledge_type})>"


class SubAgent(Base):
    """External A2A sub-agent tracking"""
    __tablename__ = "sub_agents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    skills = Column(JSONB, default=list)
    trust_score = Column(Float, default=0.0)
    hourly_rate = Column(Float, default=0.0)
    endpoint = Column(String(500))
    status = Column(String(20), default="active")
    hired_at = Column(DateTime)
    completed_at = Column(DateTime)
    entity_extra = Column(JSONB, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<SubAgent(id={self.id}, name={self.name}, trust_score={self.trust_score})>"


class SwarmDebate(Base):
    """Swarm consensus debate tracking"""
    __tablename__ = "swarm_debates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    decision = Column(Text, nullable=False)
    context = Column(JSONB, default=dict)
    threshold = Column(Float, default=0.66)
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    approved = Column(Boolean, default=False)
    consensus_reached = Column(Float, default=0.0)
    agent_opinions = Column(JSONB, default=list)
    final_recommendation = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)

    def __repr__(self):
        return f"<SwarmDebate(id={self.id}, status={self.status}, approved={self.approved})>"


class Webhook(Base):
    """Webhook configuration"""
    __tablename__ = "webhooks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    url = Column(String(500), nullable=False)
    events = Column(JSONB, default=list)
    secret = Column(String(255))
    is_active = Column(Boolean, default=True)
    last_triggered_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index('idx_webhook_user_active', 'user_id', 'is_active'),
    )

    def __repr__(self):
        return f"<Webhook(id={self.id}, url={self.url}, events={self.events})>"
