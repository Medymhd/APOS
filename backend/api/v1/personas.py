"""
Persona Management Endpoints
Digital persona configuration and management
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_active_user, get_password_hash, TokenData
from models import ConversationMemory, Persona, PersonaStatus, Platform, Revenue, User, get_db

router = APIRouter()


class PersonaConfig(BaseModel):
    """Configuration for a digital persona"""
    name: str
    description: str
    personality_traits: List[str]
    conversation_style: str
    lora_model: Optional[str] = None
    voice_clone_id: Optional[str] = None
    user_id: Optional[str] = None


class PersonaResponse(BaseModel):
    """Response with persona details"""
    id: str
    name: str
    description: str
    personality_traits: List[str]
    conversation_style: str
    status: str


class PersonaPerformance(BaseModel):
    """Performance metrics for a persona"""
    persona_id: str
    total_revenue: float
    engagement_rate: float
    follower_growth: int
    top_platform: str


class PersonaListResponse(BaseModel):
    personas: List[PersonaResponse]
    total: int


@router.post("/", response_model=PersonaResponse)
async def create_persona(
    config: PersonaConfig,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = await _resolve_user_id(db, config.user_id)
    persona = Persona(
        user_id=user_id,
        name=config.name,
        description=config.description,
        personality_traits=config.personality_traits,
        conversation_style=config.conversation_style,
        lora_model=config.lora_model,
        voice_clone_id=config.voice_clone_id,
        status=PersonaStatus.ACTIVE,
        entity_extra={},
    )
    db.add(persona)
    await db.commit()
    await db.refresh(persona)
    return PersonaResponse(
        id=str(persona.id),
        name=persona.name,
        description=persona.description,
        personality_traits=persona.personality_traits or [],
        conversation_style=persona.conversation_style or "",
        status=persona.status.value,
    )


@router.get("/", response_model=PersonaListResponse)
async def list_personas(
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Persona).order_by(Persona.created_at.desc()))
    personas = result.scalars().all()
    response = [
        PersonaResponse(
            id=str(persona.id),
            name=persona.name,
            description=persona.description or "",
            personality_traits=persona.personality_traits or [],
            conversation_style=persona.conversation_style or "",
            status=persona.status.value if persona.status else PersonaStatus.ACTIVE.value,
        )
        for persona in personas
    ]
    return PersonaListResponse(personas=response, total=len(response))


@router.get("/{persona_id}", response_model=PersonaResponse)
async def get_persona(
    persona_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    return PersonaResponse(
        id=str(persona.id),
        name=persona.name,
        description=persona.description or "",
        personality_traits=persona.personality_traits or [],
        conversation_style=persona.conversation_style or "",
        status=persona.status.value if persona.status else PersonaStatus.ACTIVE.value,
    )


@router.put("/{persona_id}", response_model=PersonaResponse)
async def update_persona(
    persona_id: str,
    config: PersonaConfig,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    if config.user_id:
        persona.user_id = await _resolve_user_id(db, config.user_id)
    persona.name = config.name
    persona.description = config.description
    persona.personality_traits = config.personality_traits
    persona.conversation_style = config.conversation_style
    persona.lora_model = config.lora_model
    persona.voice_clone_id = config.voice_clone_id
    await db.commit()
    await db.refresh(persona)
    return PersonaResponse(
        id=str(persona.id),
        name=persona.name,
        description=persona.description or "",
        personality_traits=persona.personality_traits or [],
        conversation_style=persona.conversation_style or "",
        status=persona.status.value if persona.status else PersonaStatus.ACTIVE.value,
    )


@router.delete("/{persona_id}")
async def delete_persona(
    persona_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    persona.status = PersonaStatus.DELETED
    await db.commit()
    return {"status": "deleted", "persona_id": persona_id}


@router.get("/{persona_id}/performance", response_model=PersonaPerformance)
async def get_persona_performance(
    persona_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    total_revenue = (
        await db.execute(
            select(func.coalesce(func.sum(Revenue.amount), 0.0)).where(Revenue.persona_id == persona.id)
        )
    ).scalar_one()
    platforms_result = await db.execute(select(Platform).where(Platform.persona_id == persona.id))
    platforms = platforms_result.scalars().all()
    top_platform = max(platforms, key=lambda p: p.followers).name if platforms else "unknown"
    follower_growth = sum(platform.followers for platform in platforms) if platforms else 0
    return PersonaPerformance(
        persona_id=str(persona.id),
        total_revenue=float(total_revenue),
        engagement_rate=0.0,
        follower_growth=follower_growth,
        top_platform=top_platform,
    )


@router.post("/{persona_id}/chat")
async def chat_with_persona(
    persona_id: str,
    message: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    memory = ConversationMemory(
        persona_id=persona.id,
        user_id="anonymous",
        messages=[{"role": "user", "content": message}],
        embedding=None,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(memory)
    await db.commit()
    return {
        "response": "Message received",
        "persona_id": persona_id,
    }


async def _get_persona(db: AsyncSession, persona_id: str) -> Persona:
    try:
        persona_uuid = UUID(persona_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid persona_id") from exc
    result = await db.execute(select(Persona).where(Persona.id == persona_uuid))
    persona = result.scalar_one_or_none()
    if not persona:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona not found")
    return persona


async def _resolve_user_id(db: AsyncSession, user_id: Optional[str]):
    if user_id:
        try:
            return UUID(user_id)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user_id") from exc

    result = await db.execute(select(User).order_by(User.created_at.asc()).limit(1))
    user = result.scalar_one_or_none()
    if user:
        return user.id

    system_user = User(
        email="system@local",
        username="system",
        hashed_password=get_password_hash("system"),
        full_name="System User",
        is_active=True,
        is_superuser=True,
    )
    db.add(system_user)
    await db.commit()
    await db.refresh(system_user)
    return system_user.id


from uuid import UUID
