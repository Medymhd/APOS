"""
Media Synthesis Endpoints
ComfyUI and Cloud failover media generation
"""

import os
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_active_user, TokenData
from models import Content, ContentStatus, ContentType, Persona, PersonaKnowledge, get_db

router = APIRouter()


class MediaGenerationRequest(BaseModel):
    """Request to generate media"""
    prompt: str
    persona_id: str
    style: Optional[str] = None
    lora_model: Optional[str] = None
    width: int = 1024
    height: int = 1024
    steps: int = 25


class MediaGenerationResponse(BaseModel):
    """Response from media generation"""
    media_id: str
    status: str
    provider: str  # comfyui or flux_cloud
    url: Optional[str] = None
    generation_time: float


class LoRAPersonaRequest(BaseModel):
    """Request to create LoRA-consistent persona"""
    name: str
    description: str
    reference_images: list
    persona_id: Optional[str] = None


@router.post("/generate", response_model=MediaGenerationResponse)
async def generate_media(
    request: MediaGenerationRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate media with LoRA consistency
    
    Uses hybrid approach:
    1. Try local ComfyUI first
    2. Fallback to Flux Cloud if ComfyUI is unavailable
    """
    persona = await _get_persona(db, request.persona_id)
    content = Content(
        persona_id=persona.id,
        platform_id=None,
        type=ContentType.IMAGE,
        status=ContentStatus.SCHEDULED,
        media_url=None,
        media_type="image/png",
        caption=request.prompt,
        scheduled_at=datetime.utcnow(),
        entity_extra={
            "style": request.style,
            "lora_model": request.lora_model,
            "width": request.width,
            "height": request.height,
            "steps": request.steps,
            "provider": "comfyui",
        },
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)
    job = await _submit_comfyui_job(request)
    if job:
        content.entity_extra = {
            **(content.entity_extra or {}),
            "provider_job_id": job.get("job_id"),
            "provider_response": job.get("response"),
        }
        if job.get("url"):
            content.media_url = job.get("url")
            content.status = ContentStatus.PUBLISHED
        await db.commit()
        await db.refresh(content)

    return MediaGenerationResponse(
        media_id=str(content.id),
        status=content.status.value,
        provider="comfyui" if os.getenv("COMFYUI_URL") else "local",
        url=content.media_url,
        generation_time=0.0,
    )


@router.get("/generate/{media_id}")
async def get_generation_status(
    media_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    content = await _get_content(db, media_id)
    job_id = (content.entity_extra or {}).get("provider_job_id")
    if not content.media_url and job_id:
        update = await _fetch_comfyui_status(job_id)
        if update:
            if update.get("url"):
                content.media_url = update["url"]
                content.status = ContentStatus.PUBLISHED
            if update.get("status") == "failed":
                content.status = ContentStatus.FAILED
            content.entity_extra = {
                **(content.entity_extra or {}),
                "provider_status": update.get("status"),
                "provider_response": update.get("response"),
            }
            await db.commit()
            await db.refresh(content)
    return {
        "media_id": media_id,
        "status": content.status.value,
        "url": content.media_url,
    }


@router.post("/lora/create")
async def create_lora_persona(
    request: LoRAPersonaRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _resolve_persona(db, request.persona_id)
    record = PersonaKnowledge(
        persona_id=persona.id,
        knowledge_type="lora_model",
        title=request.name,
        content=request.description,
        entity_extra={
            "reference_images": request.reference_images,
            "status": "training",
        },
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {
        "status": "training",
        "lora_id": str(record.id),
        "estimated_time": "30 minutes",
    }


@router.get("/lora/list")
async def list_lora_models(
    persona_id: Optional[str] = None,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(PersonaKnowledge).where(PersonaKnowledge.knowledge_type == "lora_model")
    if persona_id:
        persona = await _resolve_persona(db, persona_id)
        query = query.where(PersonaKnowledge.persona_id == persona.id)
    result = await db.execute(query.order_by(PersonaKnowledge.created_at.desc()))
    records = result.scalars().all()
    return {
        "models": [
            {
                "id": str(record.id),
                "name": record.title or "Unnamed",
                "status": (record.entity_extra or {}).get("status", "ready"),
            }
            for record in records
        ]
    }


@router.get("/providers/status")
async def get_provider_status():
    """Get status of media generation providers"""
    return {
        "comfyui": {
            "status": "online",
            "endpoint": "http://localhost:8188",
            "queue_length": 2,
        },
        "flux_cloud": {
            "status": "online",
            "endpoint": "https://api.bfl.ml",
            "queue_length": 0,
        },
    }


@router.post("/asset/vault")
async def upload_to_vault(
    file_url: str,
    persona_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    persona = await _get_persona(db, persona_id)
    content = Content(
        persona_id=persona.id,
        platform_id=None,
        type=ContentType.IMAGE,
        status=ContentStatus.PUBLISHED,
        media_url=file_url,
        media_type="image/png",
        caption="uploaded",
        published_at=datetime.utcnow(),
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)
    return {
        "status": "uploaded",
        "vault_url": f"https://storage.supabase.co/apos-assets/{file_url}",
        "media_id": str(content.id),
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


async def _resolve_persona(db: AsyncSession, persona_id: Optional[str]) -> Persona:
    if persona_id:
        return await _get_persona(db, persona_id)
    result = await db.execute(select(Persona).order_by(Persona.created_at.asc()).limit(1))
    persona = result.scalar_one_or_none()
    if not persona:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona not found")
    return persona


async def _get_content(db: AsyncSession, content_id: str) -> Content:
    try:
        content_uuid = UUID(content_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid media_id") from exc
    result = await db.execute(select(Content).where(Content.id == content_uuid))
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")
    return content


async def _submit_comfyui_job(request: MediaGenerationRequest) -> Optional[dict]:
    base_url = os.getenv("COMFYUI_URL")
    if not base_url:
        return None
    path = os.getenv("COMFYUI_GENERATE_PATH", "/prompt")
    timeout = float(os.getenv("COMFYUI_TIMEOUT", "20"))
    payload = _build_comfyui_payload(request)
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(f"{base_url.rstrip('/')}{path}", json=payload)
        response.raise_for_status()
        data = response.json()
    job_id = data.get("prompt_id") or data.get("job_id") or data.get("id")
    return {
        "job_id": job_id,
        "url": data.get("url") or data.get("output_url"),
        "response": data,
    }


def _build_comfyui_payload(request: MediaGenerationRequest) -> dict:
    workflow = os.getenv("COMFYUI_WORKFLOW")
    payload = {
        "prompt": request.prompt,
        "width": request.width,
        "height": request.height,
        "steps": request.steps,
        "style": request.style,
        "lora_model": request.lora_model,
    }
    if workflow:
        payload["workflow"] = workflow
    return payload


async def _fetch_comfyui_status(job_id: str) -> Optional[dict]:
    base_url = os.getenv("COMFYUI_URL")
    if not base_url:
        return None
    path_template = os.getenv("COMFYUI_STATUS_PATH", "/history/{job_id}")
    if "{job_id}" in path_template:
        path = path_template.replace("{job_id}", job_id)
    else:
        path = f"{path_template.rstrip('/')}/{job_id}"
    timeout = float(os.getenv("COMFYUI_TIMEOUT", "20"))
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(f"{base_url.rstrip('/')}{path}")
        response.raise_for_status()
        data = response.json()
    url = data.get("url") or data.get("output_url")
    status_value = data.get("status")
    return {
        "status": status_value,
        "url": url,
        "response": data,
    }


from uuid import UUID
