# APOS Technical Documentation

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [API Endpoints and Schemas](#api-endpoints-and-schemas)
3. [Data Models and Relationships](#data-models-and-relationships)
4. [Authentication and Authorization](#authentication-and-authorization)
5. [Vector Search Implementation](#vector-search-implementation)
6. [Semantic Caching Strategy](#semantic-caching-strategy)
7. [Docker Container Networking](#docker-container-networking)
8. [Deployment Considerations](#deployment-considerations)

---

## Architecture Overview

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           APOS Sovereign System                         │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐              │
│  │   PWA      │    │   Mobile    │    │   Web       │              │
│  │  Dashboard │    │   App       │    │   Client    │              │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘              │
│         │                   │                   │                       │
│         └───────────────────┼───────────────────┘                       │
│                             │                                           │
│                      ┌──────▼──────┐                                    │
│                      │   Nginx     │                                    │
│                      │   Proxy     │                                    │
│                      └──────┬──────┘                                    │
│                             │                                           │
│         ┌───────────────────┼───────────────────┐                       │
│         │                   │                   │                       │
│  ┌──────▼──────┐    ┌──────▼──────┐    ┌──────▼──────┐              │
│  │  FastAPI    │    │   Next.js   │    │  ComfyUI    │              │
│  │  Backend    │    │   PWA       │    │  Worker     │              │
│  │  (Python    │    │  (React)    │    │  (GPU)      │              │
│  │   3.13+)    │    │             │    │             │              │
│  └──────┬──────┘    └─────────────┘    └─────────────┘              │
│         │                                                            │
│  ┌──────▼──────┐    ┌─────────────┐    ┌─────────────┐              │
│  │  PostgreSQL │    │   Redis     │    │  MinIO/S3   │              │
│  │     17      │    │   Stack     │    │  Storage    │              │
│  │ (pgvector)  │    │             │    │             │              │
│  └─────────────┘    └─────────────┘    └─────────────┘              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| Backend | Python | 3.13+ | JIT + Free-threaded AI processing |
| Web Framework | FastAPI | Latest | Async API with Pydantic v2 |
| Database | PostgreSQL | 17 | Vector storage with HNSW |
| Cache | Redis Stack | 7.4 | Semantic caching |
| Frontend | Next.js | 15 | React 19 PWA |
| Container | Docker | 24+ | Orchestration |
| GPU | CUDA | 12+ | ComfyUI image generation |

---

## API Endpoints and Schemas

### Base URL
```
Production: https://api.apos.example.com
Development: http://localhost:8000
```

### Authentication Endpoints

#### POST /api/v1/auth/register
Register a new user.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "secure_password",
  "username": "john_doe",
  "full_name": "John Doe"
}
```

**Response:**
```json
{
  "user_id": "uuid",
  "email": "user@example.com",
  "username": "john_doe",
  "created_at": "2026-01-15T10:30:00Z"
}
```

#### POST /api/v1/auth/login
Authenticate and receive JWT tokens.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "secure_password"
}
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

#### POST /api/v1/auth/refresh
Refresh access token.

**Headers:** `Authorization: Bearer {refresh_token}`

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "expires_in": 86400
}
```

### Persona Endpoints

#### GET /api/v1/personas
List all personas.

**Response:**
```json
{
  "personas": [
    {
      "id": "persona-001",
      "name": "Luna",
      "description": "AI Lifestyle Influencer",
      "status": "active",
      "personality_traits": ["confident", "playful"],
      "conversation_style": "flirty_but_classy",
      "created_at": "2026-01-01T00:00:00Z"
    }
  ],
  "total": 1
}
```

#### POST /api/v1/personas
Create a new persona.

**Request:**
```json
{
  "name": "Luna",
  "description": "AI Lifestyle Influencer",
  "personality_traits": ["confident", "playful", "authentic"],
  "conversation_style": "flirty_but_classy",
  "lora_model": "luna-v1.safetensors",
  "voice_clone_id": "voice-001"
}
```

#### GET /api/v1/personas/{persona_id}
Get persona details.

#### PUT /api/v1/personas/{persona_id}
Update persona.

#### DELETE /api/v1/personas/{persona_id}
Delete persona.

#### GET /api/v1/personas/{persona_id}/performance
Get persona performance metrics.

**Response:**
```json
{
  "persona_id": "persona-001",
  "period": "2026-01-01 to 2026-01-31",
  "metrics": {
    "total_revenue": 15420.50,
    "engagement_rate": 0.12,
    "follower_growth": 2500,
    "content_generated": 150,
    "top_platform": "tiktok"
  }
}
```

### Swarm Intelligence Endpoints

#### POST /api/v1/swarm/debate
Initiate swarm consensus debate.

**Request:**
```json
{
  "decision": "Post controversial content",
  "context": {
    "content_type": "reel",
    "platforms": ["tiktok", "instagram"],
    "estimated_reach": 500000
  },
  "threshold": 0.66
}
```

**Response:**
```json
{
  "debate_id": "debate-001",
  "status": "completed",
  "approved": true,
  "consensus_reached": 0.67,
  "agent_opinions": [
    {
      "agent_role": "The Marketer",
      "recommendation": "approve",
      "confidence": 0.85,
      "reasoning": "High viral potential"
    },
    {
      "agent_role": "The Legal Shield",
      "recommendation": "conditionally_approve",
      "confidence": 0.78,
      "reasoning": "Minor policy concerns"
    },
    {
      "agent_role": "The Strategist",
      "recommendation": "approve",
      "confidence": 0.92,
      "reasoning": "Aligns with brand"
    }
  ],
  "final_recommendation": "approved",
  "created_at": "2026-01-15T10:30:00Z"
}
```

### A2A Protocol Endpoints

#### POST /api/v1/a2a/discover
Discover agents with required skills.

**Request:**
```json
{
  "skill": "legal.audit.compliance",
  "priority": "high",
  "budget": 2.0
}
```

**Response:**
```json
{
  "agents": [
    {
      "agent_id": "legal-agent-001",
      "name": "Legal Compliance Agent",
      "skills": ["legal.audit.compliance", "contract_review"],
      "trust_score": 0.95,
      "hourly_rate": 1.5,
      "availability": "24/7"
    }
  ],
  "count": 1,
  "search_id": "search-001"
}
```

#### POST /api/v1/a2a/hire
Hire an agent for a task.

**Request:**
```json
{
  "agent_id": "legal-agent-001",
  "task_description": "Review content for compliance",
  "budget": 1.5,
  "sample_request": "Review this script for OF compliance"
}
```

### Media Generation Endpoints

#### POST /api/v1/media/generate
Generate media with LoRA consistency.

**Request:**
```json
{
  "prompt": "Beautiful woman in sunset dress",
  "persona_id": "persona-001",
  "style": "portrait",
  "lora_model": "luna-v1",
  "width": 1024,
  "height": 1024,
  "steps": 25
}
```

**Response:**
```json
{
  "media_id": "media-001",
  "status": "completed",
  "provider": "comfyui",
  "url": "https://storage.supabase.co/apos-assets/media-001.png",
  "generation_time": 12.5,
  "seed": 1234567890
}
```

### Monetization Endpoints

#### GET /api/v1/monetization/revenue
Get revenue metrics.

**Query Parameters:**
- `start_date`: Start date (ISO 8601)
- `end_date`: End date (ISO 8601)
- `granularity`: daily, weekly, monthly

**Response:**
```json
{
  "period": {
    "start": "2026-01-01",
    "end": "2026-01-31"
  },
  "total_revenue": 15420.50,
  "revenue_by_source": {
    "onlyfans": 12500.00,
    "affiliates": 2100.00,
    "brand_deals": 820.50
  },
  "revenue_by_platform": {
    "tiktok": 0,
    "instagram": 0,
    "onlyfans": 12500.00
  },
  "top_spenders": [
    {
      "user_id": "user-001",
      "username": "big_spender",
      "total_spent": 2500.00,
      "last_active": "2026-01-14"
    }
  ],
  "trend": "growing",
  "growth_rate": 0.125
}
```

#### POST /api/v1/monetization/ppv/create
Create PPV content.

---

## Data Models and Relationships

### Entity Relationship Diagram

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│    User     │     │   Persona   │     │  Platform   │
├─────────────┤     ├─────────────┤     ├─────────────┤
│ id (PK)     │◄────│ user_id(FK) │     │ id (PK)     │
│ email       │     │ id (PK)     │◄────│ persona_id  │
│ username    │     │ name        │     │ (FK)        │
│ password    │     │ description │     │ name        │
│ created_at  │     │ status      │     │ connected   │
│ updated_at  │     │ lora_model  │     │ followers   │
└─────────────┘     │ voice_id    │     │ created_at  │
                    └─────────────┘     └─────────────┘
                           │                   │
                           │                   │
                    ┌──────▼──────┐     ┌──────▼──────┐
                    │   Content   │     │   Revenue   │
                    ├─────────────┤     ├─────────────┤
                    │ id (PK)     │     │ id (PK)     │
                    │ persona_id  │     │ source      │
                    │ (FK)        │     │ amount      │
                    │ platform_id │     │ currency    │
                    │ (FK)        │     │ user_id     │
                    │ type        │     │ (FK)        │
                    │ status      │     │ timestamp   │
                    │ media_url   │     └─────────────┘
                    │ created_at  │
                    └─────────────┘
                           │
                           │
                    ┌──────▼────── │ Conversation┐
                    │
                    │   Memory    │
                    ├─────────────┤
                    │ id (PK)     │
                    │ persona_id  │
                    │ (FK)        │
                    │ user_id     │
                    │ messages    │
                    │ (JSONB)     │
                    │ embedding   │
                    │ (vector)    │
                    │ created_at  │
                    └─────────────┘
```

### Database Schema (SQLAlchemy Models)

```python
# backend/models/database.py

from sqlalchemy import Column, String, DateTime, Boolean, Float, Integer, Text, JSON, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID, vector
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
import uuid
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    personas = relationship("Persona", back_populates="user")

class Persona(Base):
    __tablename__ = "personas"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    personality_traits = Column(JSON)  # List of traits
    conversation_style = Column(String(50))
    lora_model = Column(String(255))
    voice_clone_id = Column(String(100))
    status = Column(String(20), default="active")  # active, paused, deleted
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="personas")
    contents = relationship("Content", back_populates="persona")
    conversations = relationship("ConversationMemory", back_populates="persona")

class Platform(Base):
    __tablename__ = "platforms"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id"), nullable=False)
    name = Column(String(50), nullable=False)  # tiktok, instagram, onlyfans, etc.
    connected = Column(Boolean, default=False)
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime)
    followers = Column(Integer, default=0)
    engagement_rate = Column(Float, default=0.0)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    contents = relationship("Content", back_populates="platform")

class Content(Base):
    __tablename__ = "contents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id"), nullable=False)
    platform_id = Column(UUID(as_uuid=True), ForeignKey("platforms.id"), nullable=False)
    type = Column(String(20))  # image, video, text
    status = Column(String(20))  # draft, scheduled, published, failed
    media_url = Column(Text)
    caption = Column(Text)
    platform_post_id = Column(String(255))
    scheduled_at = Column(DateTime)
    published_at = Column(DateTime)
    engagement = Column(JSON)  # likes, comments, shares
    created_at = Column(DateTime, default=datetime.utcnow)
    
    persona = relationship("Persona", back_populates="contents")
    platform = relationship("Platform", back_populates="contents")

class Revenue(Base):
    __tablename__ = "revenues"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source = Column(String(50), nullable=False)  # onlyfans, affiliate, brand_deal
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)  # Optional - for OF
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id"), nullable=True)
    platform = Column(String(50))
    transaction_id = Column(String(255))
    metadata = Column(JSON)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_revenue_timestamp', 'timestamp'),
        Index('idx_revenue_source', 'source'),
    )

class ConversationMemory(Base):
    __tablename__ = "conversation_memory"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id"), nullable=False)
    user_id = Column(String(255), nullable=False)  # External user ID (OF user, etc.)
    messages = Column(JSON, nullable=False)  # Array of message objects
    embedding = Column(vector(1536), index=True)  # Vector embedding for semantic search
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    persona = relationship("Persona", back_populates="conversations")
    
    __table_args__ = (
        Index('idx_conversation_persona_user', 'persona_id', 'user_id'),
    )

class PersonaKnowledge(Base):
    __tablename__ = "persona_knowledge"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    persona_id = Column(UUID(as_uuid=True), ForeignKey("personas.id"), nullable=False)
    knowledge_type = Column(String(50))  # brand_guidelines, style_preferences, banned_topics
    content = Column(Text, nullable=False)
    embedding = Column(vector(1536), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_knowledge_persona_type', 'persona_id', 'knowledge_type'),
    )
```

---

## Authentication and Authorization

### JWT Token Flow

```
┌─────────┐                                    ┌─────────┐
│  User   │                                    │   API   │
└────┬────┘                                    └────┬────┘
     │                                               │
     │  1. POST /auth/login                          │
     │  {email, password}                            │
     │──────────────────────────────────────────────►│
     │                                               │
     │  2. Validate credentials                     │
     │  Generate JWT (HS256)                        │
     │◄──────────────────────────────────────────────│
     │  {access_token, refresh_token}               │
     │                                               │
     │  3. GET /api/v1/personas                     │
     │  Authorization: Bearer {access_token}        │
     │──────────────────────────────────────────────►│
     │                                               │
     │  4. Verify token                             │
     │  Check user.is_active                        │
     │  Extract user_id from token                  │
     │◄──────────────────────────────────────────────│
     │  {personas: [...]}                           │
     │                                               │
     │  5. Token expires                             │
     │  POST /auth/refresh                          │
     │  {refresh_token}                             │
     │──────────────────────────────────────────────►│
     │                                               │
     │  6. Generate new tokens                      │
     │◄──────────────────────────────────────────────│
```

### Token Structure

**Access Token (Payload):**
```json
{
  "sub": "user-uuid",
  "email": "user@example.com",
  "username": "john_doe",
  "is_superuser": false,
  "iat": 1705312200,
  "exp": 1705398600,
  "type": "access"
}
```

**Refresh Token (Payload):**
```json
{
  "sub": "user-uuid",
  "iat": 1705312200,
  "exp": 1707990600,
  "type": "refresh"
}
```

### Permission Levels

| Role | Permissions |
|------|-------------|
| User | Read own personas, create content, view own analytics |
| Admin | All user permissions + manage all personas, view all analytics |
| System | Full access including system configuration |

---

## Vector Search Implementation

### pgvector with HNSW Index

PostgreSQL 17 with pgvector provides efficient vector similarity search for:
- Conversation memory semantic search
- Persona knowledge base retrieval
- Content recommendation

### Creating Vector Extensions

```sql
-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Create table with vector column
CREATE TABLE conversation_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    persona_id UUID REFERENCES personas(id),
    user_id VARCHAR(255),
    messages JSONB,
    embedding vector(1536),  -- OpenAI ada-002 dimension
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create HNSW index for fast similarity search
CREATE INDEX ON conversation_memory 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Or use HNSW (available in pgvector 0.5+)
CREATE INDEX ON conversation_memory 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);
```

### Semantic Search Query

```python
# Find similar conversations
async def find_similar_conversations(
    query_embedding: list[float],
    persona_id: str,
    limit: int = 5
):
    query = """
        SELECT id, user_id, messages, 
               1 - (embedding <=> :query_embedding) as similarity
        FROM conversation_memory
        WHERE persona_id = :persona_id
        ORDER BY embedding <=> :query_embedding
        LIMIT :limit
    """
    # Returns conversations sorted by semantic similarity
```

### Embedding Generation

```python
# services/embeddings.py
from openai import AsyncOpenAI
import numpy as np

class EmbeddingService:
    def __init__(self, model: str = "text-embedding-3-small"):
        self.client = AsyncOpenAI()
        self.model = model
        self.dimensions = 1536
    
    async def generate(self, text: str) -> list[float]:
        response = await self.client.embeddings.create(
            model=self.model,
            input=text
        )
        return response.data[0].embedding
    
    async def generate_batch(self, texts: list[str]) -> list[list[float]]:
        # Handle batch embedding with rate limiting
        embeddings = []
        for i in range(0, len(texts), 100):
            batch = texts[i:i+100]
            response = await self.client.embeddings.create(
                model=self.model,
                input=batch
            )
            embeddings.extend([e.embedding for e in response.data])
        return embeddings
```

---

## Semantic Caching Strategy

### Redis Stack for LLM Response Caching

Using Redis Stack (RediSearch) for semantic caching reduces LLM API costs by 70%+.

### Cache Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                    Request Flow                             │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Request                                                    │
│     │                                                       │
│     ▼                                                       │
│  ┌──────────────────────────────────────┐                   │
│  │  Generate Semantic Hash              │                   │
│  │  (truncate(embedding, 8 bytes))     │                   │
│  └──────────────┬───────────────────────┘                   │
│                 │                                            │
│                 ▼                                            │
│  ┌──────────────────────────────────────┐                   │
│  │  Check Redis Cache                   │                   │
│  │  GET cache:sem:{hash}               │                   │
│  └──────────────┬───────────────────────┘                   │
│                 │                                            │
│        ┌────────┴────────┐                                   │
│        │                 │                                   │
│        ▼                 ▼                                   │
│   Cache Hit          Cache Miss                             │
│        │                 │                                   │
│        ▼                 ▼                                   │
│   Return Cached      Call LLM API                            │
│   Response          Generate Response                        │
│                     │                                        │
│                     ▼                                        │
│                  Store in Cache                              │
│                  SET cache:sem:{hash}                        │
│                  EXPIRE 86400 (24h)                          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### Redis Cache Implementation

```python
# services/cache.py
import hashlib
import json
import redis.asyncio as redis
from typing import Optional, Any
import pickle

class SemanticCache:
    def __init__(self, redis_url: str):
        self.redis = redis.from_url(redis_url)
        self.default_ttl = 86400  # 24 hours
    
    def _hash_embedding(self, embedding: list[float]) -> str:
        """Create short hash from embedding for cache key"""
        # Truncate embedding to 8 bytes for efficient hashing
        truncated = bytes([int(x * 255) for x in embedding[:16]])
        return hashlib.sha256(truncated).hexdigest()[:16]
    
    async def get(self, embedding: list[float], prefix: str = "sem") -> Optional[Any]:
        """Get cached response for embedding"""
        cache_key = f"cache:{prefix}:{self._hash_embedding(embedding)}"
        cached = await self.redis.get(cache_key)
        if cached:
            return pickle.loads(cached)
        return None
    
    async def set(
        self, 
        embedding: list[float], 
        value: Any, 
        ttl: int = None,
        prefix: str = "sem"
    ) -> None:
        """Cache response with embedding"""
        cache_key = f"cache:{prefix}:{self._hash_embedding(embedding)}"
        await self.redis.set(
            cache_key, 
            pickle.dumps(value),
            ex=ttl or self.default_ttl
        )
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate all keys matching pattern"""
        keys = []
        async for key in self.redis.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            return await self.redis.delete(*keys)
        return 0
```

---

## Docker Container Networking

### Network Architecture

```
docker-compose.yml creates: apos-network (bridge)

┌─────────────────────────────────────────────────────────────────┐
│                      apos-network                               │
│  172.20.0.0/16                                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐ 172.20.0.2 ┌─────────────┐ 172.20.0.3       │
│  │  apos-api   │─────────────│  apos-pwa  │                   │
│  │  :8000     │             │  :3000     │                   │
│  └──────┬──────┘             └──────┬──────┘                   │
│         │                           │                           │
│         │                           │                           │
│  ┌──────▼──────┐             ┌──────▼──────┐                   │
│  │  postgres   │             │    redis    │                   │
│  │  :5432     │             │   :6379     │                   │
│  └─────────────┘             └─────────────┘                   │
│                                                                 │
│         │                                                        │
│  ┌──────▼──────┐                                               │
│  │   minio     │                                               │
│  │ :9000/:9001 │                                               │
│  └─────────────┘                                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

External Access:
- nginx (host network) → routes to apos-api, apos-pwa
- comfyui (host network) → :8188
```

### Service Communication

| From | To | Connection String |
|------|----|------------------|
| apos-api | postgres | postgresql://user:pass@postgres:5432/apos |
| apos-api | redis | redis://redis:6379/0 |
| apos-api | minio | http://minio:9000 |
| apos-pwa | apos-api | http://apos-api:8000 |
| comfyui | minio | http://minio:9000 |

### DNS Resolution
Docker Compose automatically resolves service names:
- `postgres` resolves to container IP
- `redis` resolves to container IP
- Use container names for inter-container communication

---

## Deployment Considerations

### Production Checklist

#### Security
- [ ] Change all default passwords
- [ ] Use strong JWT secrets (32+ characters)
- [ ] Enable HTTPS with valid certificates
- [ ] Configure firewall rules
- [ ] Enable Docker secret management
- [ ] Set up WAF (Web Application Firewall)
- [ ] Implement rate limiting

#### Performance
- [ ] Configure proper connection pooling
- [ ] Set up Redis cluster for high availability
- [ ] Configure database replication
- [ ] Enable CDN for static assets
- [ ] Set up horizontal scaling with Kubernetes

#### Monitoring
- [ ] Set up logging aggregation (ELK/Loki)
- [ ] Configure metrics (Prometheus/Grafana)
- [ ] Set up alerting (PagerDuty/Slack)
- [ ] Implement health check endpoints

#### Backup
- [ ] Automated database backups
- [ ] Volume snapshots
- [ ] Offsite backup storage
- [ ] Backup restoration testing

### Scaling Strategies

#### Horizontal Scaling (API)
```yaml
# docker-compose.prod.yml
services:
  apos-api:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2'
          memory: 4G
```

#### Database Scaling
- Use read replicas for read-heavy workloads
- Implement connection pooling (PgBouncer)
- Consider sharding for massive scale

#### Cache Scaling
- Redis Cluster for high availability
- Implement cache warming strategies

### Environment-Specific Configurations

#### Development
```yaml
# .env.development
DEBUG=true
LOG_LEVEL=DEBUG
DATABASE_URL=postgresql://...
```

#### Production
```yaml
# .env.production
DEBUG=false
LOG_LEVEL=WARNING
DATABASE_URL=postgresql://...
# Use external managed database
```

---

## API Rate Limiting

### Default Limits
| Endpoint | Limit |
|----------|-------|
| /api/v1/auth/* | 10 req/min |
| /api/v1/a2a/* | 50 req/min |
| /api/v1/media/generate | 20 req/min |
| /api/v1/swarm/debate | 10 req/min |
| Other endpoints | 100 req/min |

### Response Headers
```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1705312200
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad Request - Invalid parameters |
| 401 | Unauthorized - Invalid/missing token |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource doesn't exist |
| 422 | Validation Error - Invalid request body |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error |
| 502 | Bad Gateway - External service error |
| 503 | Service Unavailable - Maintenance/overload |

---

## Webhooks

### Configuring Webhooks

```bash
# Register webhook
curl -X POST https://api.apos.example.com/api/v1/webhooks \
  -H "Authorization: Bearer {token}" \
  -d '{"url": "https://your-server.com/webhook", "events": ["revenue.new", "content.published"]}'
```

### Webhook Events
- `revenue.new` - New revenue event
- `content.published` - Content published
- `content.failed` - Content publication failed
- `swarm.completed` - Swarm debate completed
- `persona.created` - New persona created

---

For more details, see [SETUP_GUIDE.md](SETUP_GUIDE.md) for installation instructions.
