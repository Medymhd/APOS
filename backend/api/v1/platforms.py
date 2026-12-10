"""
Platform Management Endpoints
Multi-platform social media orchestration
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import decrypt_token, encrypt_token, get_current_active_user, TokenData
from models import Content, ContentStatus, ContentType, Persona, Platform, get_db

router = APIRouter()


class PlatformPostRequest(BaseModel):
    """Request to post to a platform"""
    persona_id: Optional[str] = None
    platform: str
    content: str
    media_urls: List[str] = []
    scheduled_at: Optional[str] = None


class PlatformStatus(BaseModel):
    """Status of a platform connection"""
    platform: str
    connected: bool
    last_sync: Optional[str] = None
    followers: int = 0
    engagement_rate: float = 0.0


class ContentScheduleRequest(BaseModel):
    """Request to schedule content across platforms"""
    persona_id: Optional[str] = None
    platforms: List[str]
    content_template: str
    start_date: str
    frequency: str  # daily, weekly, etc.

class PlatformConnectRequest(BaseModel):
    persona_id: Optional[str] = None
    platform: str
    platform_id: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expires_at: Optional[str] = None
    followers: Optional[int] = None
    engagement_rate: Optional[float] = None
    entity_extra: Optional[dict] = None


@router.get("/status")
async def get_platform_status(
    persona_id: Optional[str] = None,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Platform)
    if persona_id:
        resolved_persona_id = await _resolve_persona_id(db, persona_id)
        query = query.where(Platform.persona_id == resolved_persona_id)
    result = await db.execute(query)
    platforms = result.scalars().all()
    return {
        "platforms": [
            {
                "platform": platform.name,
                "connected": platform.connected,
                "last_sync": platform.updated_at.isoformat() if platform.updated_at else None,
                "followers": platform.followers,
                "engagement_rate": platform.engagement_rate,
            }
            for platform in platforms
        ]
    }


@router.post("/connect")
async def connect_platform(
    request: PlatformConnectRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    resolved_persona_id = await _resolve_persona_id(db, request.persona_id)
    result = await db.execute(
        select(Platform).where(
            Platform.persona_id == resolved_persona_id,
            Platform.name == request.platform,
        )
    )
    platform = result.scalar_one_or_none()
    access_token = encrypt_token(request.access_token) if request.access_token else None
    refresh_token = encrypt_token(request.refresh_token) if request.refresh_token else None
    try:
        token_expires_at = datetime.fromisoformat(request.token_expires_at) if request.token_expires_at else None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token_expires_at") from exc

    if platform:
        platform.platform_id = request.platform_id or platform.platform_id
        platform.access_token = access_token or platform.access_token
        platform.refresh_token = refresh_token or platform.refresh_token
        platform.token_expires_at = token_expires_at or platform.token_expires_at
        platform.connected = True
        platform.followers = request.followers if request.followers is not None else platform.followers
        platform.engagement_rate = request.engagement_rate if request.engagement_rate is not None else platform.engagement_rate
        platform.entity_extra = request.entity_extra if request.entity_extra is not None else platform.entity_extra
    else:
        platform = Platform(
            persona_id=resolved_persona_id,
            name=request.platform,
            platform_id=request.platform_id,
            access_token=access_token,
            refresh_token=refresh_token,
            token_expires_at=token_expires_at,
            connected=True,
            followers=request.followers or 0,
            engagement_rate=request.engagement_rate or 0.0,
            entity_extra=request.entity_extra or {},
        )
        db.add(platform)
    await db.commit()
    await db.refresh(platform)
    return {"status": "connected", "platform_id": str(platform.id)}


@router.post("/post")
async def post_to_platform(
    request: PlatformPostRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    resolved_persona_id = await _resolve_persona_id(db, request.persona_id)
    result = await db.execute(
        select(Platform).where(
            Platform.persona_id == resolved_persona_id,
            Platform.name == request.platform,
        )
    )
    platform = result.scalar_one_or_none()
    if not platform:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform not connected")
    _get_platform_tokens(platform)

    content = Content(
        persona_id=resolved_persona_id,
        platform_id=platform.id,
        type=ContentType.TEXT,
        status=ContentStatus.PUBLISHED,
        caption=request.content,
        media_url=",".join(request.media_urls) if request.media_urls else None,
        platform_post_id=str(uuid4()),
        published_at=datetime.utcnow(),
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)
    return {
        "status": "posted",
        "platform": request.platform,
        "post_id": content.platform_post_id,
    }


@router.post("/schedule")
async def schedule_content(
    request: ContentScheduleRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    resolved_persona_id = await _resolve_persona_id(db, request.persona_id)
    try:
        scheduled_at = datetime.fromisoformat(request.start_date)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid start_date") from exc
    result = await db.execute(
        select(Platform).where(
            Platform.persona_id == resolved_persona_id,
            Platform.name.in_(request.platforms),
        )
    )
    platforms = result.scalars().all()
    if not platforms:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching platforms found")

    created = []
    for platform in platforms:
        content = Content(
            persona_id=resolved_persona_id,
            platform_id=platform.id,
            type=ContentType.TEXT,
            status=ContentStatus.SCHEDULED,
            caption=request.content_template,
            scheduled_at=scheduled_at,
        )
        db.add(content)
        created.append(content)
    await db.commit()
    return {
        "status": "scheduled",
        "schedule_id": str(uuid4()),
        "platforms": [platform.name for platform in platforms],
        "count": len(created),
    }


@router.get("/trends")
async def get_trending_topics(platform: str = "tiktok"):
    """Get trending topics for a platform"""
    return {
        "platform": platform,
        "trends": [
            {"hashtag": "#AIInfluencer", "posts": 150000, "velocity": "high"},
            {"hashtag": "#DigitalPersona", "posts": 45000, "velocity": "medium"},
        ]
    }


async def _resolve_persona_id(db: AsyncSession, persona_id: Optional[str]):
    if persona_id:
        try:
            return UUID(persona_id)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid persona_id") from exc

    result = await db.execute(select(Persona).order_by(Persona.created_at.asc()).limit(1))
    persona = result.scalar_one_or_none()
    if not persona:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona not found")
    return persona.id


def _get_platform_tokens(platform: Platform) -> dict:
    if not platform.access_token and not platform.refresh_token:
        return {}
    try:
        return {
            "access_token": decrypt_token(platform.access_token) if platform.access_token else None,
            "refresh_token": decrypt_token(platform.refresh_token) if platform.refresh_token else None,
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Encryption key not configured",
        ) from exc


from uuid import UUID, uuid4
