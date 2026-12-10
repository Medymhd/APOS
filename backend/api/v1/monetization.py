"""
Monetization Endpoints
Revenue tracking and optimization
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_active_user, TokenData
from models import Revenue, RevenueSource, get_db

router = APIRouter()


class RevenueMetrics(BaseModel):
    """Revenue metrics overview"""
    total_revenue: float
    revenue_by_source: dict
    top_spenders: list
    trend: str  # growing, stable, declining


class OnlyFansMessageRequest(BaseModel):
    """Request to handle an OnlyFans message"""
    user_id: str
    message: str
    user_tier: str  # whale, medium, low


class PPVCreateRequest(BaseModel):
    """Request to create PPV content"""
    title: str
    description: str
    price: float
    media_urls: list


class BrandDealRequest(BaseModel):
    """Request to negotiate a brand deal"""
    brand_name: str
    initial_offer: float
    deliverables: list


@router.get("/revenue", response_model=RevenueMetrics)
async def get_revenue_metrics(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        start_dt = datetime.fromisoformat(start_date) if start_date else None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid start_date") from exc
    try:
        end_dt = datetime.fromisoformat(end_date) if end_date else None
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid end_date") from exc

    base_query = select(Revenue)
    if start_dt:
        base_query = base_query.where(Revenue.timestamp >= start_dt)
    if end_dt:
        base_query = base_query.where(Revenue.timestamp <= end_dt)

    total_query = select(func.coalesce(func.sum(Revenue.amount), 0.0))
    if start_dt:
        total_query = total_query.where(Revenue.timestamp >= start_dt)
    if end_dt:
        total_query = total_query.where(Revenue.timestamp <= end_dt)
    total_revenue = (await db.execute(total_query)).scalar_one()

    by_source_query = select(Revenue.source, func.coalesce(func.sum(Revenue.amount), 0.0)).group_by(Revenue.source)
    if start_dt:
        by_source_query = by_source_query.where(Revenue.timestamp >= start_dt)
    if end_dt:
        by_source_query = by_source_query.where(Revenue.timestamp <= end_dt)
    by_source_result = await db.execute(by_source_query)
    revenue_by_source = {source.value: float(amount) for source, amount in by_source_result.all()}

    top_spenders_query = (
        select(Revenue.user_id, func.coalesce(func.sum(Revenue.amount), 0.0).label("total_spent"))
        .where(Revenue.user_id.isnot(None))
        .group_by(Revenue.user_id)
        .order_by(func.sum(Revenue.amount).desc())
        .limit(5)
    )
    if start_dt:
        top_spenders_query = top_spenders_query.where(Revenue.timestamp >= start_dt)
    if end_dt:
        top_spenders_query = top_spenders_query.where(Revenue.timestamp <= end_dt)
    top_spenders_result = await db.execute(top_spenders_query)
    top_spenders = [
        {"user_id": str(user_id), "total_spent": float(total_spent)}
        for user_id, total_spent in top_spenders_result.all()
    ]

    return RevenueMetrics(
        total_revenue=float(total_revenue),
        revenue_by_source=revenue_by_source,
        top_spenders=top_spenders,
        trend="stable",
    )


@router.post("/onlyfans/message")
async def handle_of_message(
    request: OnlyFansMessageRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    record = Revenue(
        source=RevenueSource.ONLYFANS,
        amount=0.0,
        currency="USD",
        user_id=None,
        platform="onlyfans",
        transaction_id=f"of-msg-{uuid4()}",
        entity_extra={
            "user_id": request.user_id,
            "message": request.message,
            "user_tier": request.user_tier,
        },
        timestamp=datetime.utcnow(),
    )
    db.add(record)
    await db.commit()
    return {
        "status": "responded",
        "user_tier": request.user_tier,
        "response": "Personalized response generated",
    }


@router.post("/ppv/create")
async def create_ppv(
    request: PPVCreateRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ppv_id = f"ppv-{uuid4()}"
    record = Revenue(
        source=RevenueSource.ONLYFANS,
        amount=request.price,
        currency="USD",
        user_id=None,
        platform="onlyfans",
        transaction_id=ppv_id,
        entity_extra={
            "title": request.title,
            "description": request.description,
            "media_urls": request.media_urls,
        },
        timestamp=datetime.utcnow(),
    )
    db.add(record)
    await db.commit()
    return {
        "status": "created",
        "ppv_id": ppv_id,
        "price": request.price,
    }


@router.get("/ppv/performance")
async def get_ppv_performance(
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    total_sales_query = select(func.count(Revenue.id), func.coalesce(func.sum(Revenue.amount), 0.0)).where(
        Revenue.transaction_id.like("ppv-%")
    )
    total_sales, total_revenue = (await db.execute(total_sales_query)).one()

    top_query = (
        select(Revenue.transaction_id, func.count(Revenue.id), func.coalesce(func.sum(Revenue.amount), 0.0))
        .where(Revenue.transaction_id.like("ppv-%"))
        .group_by(Revenue.transaction_id)
        .order_by(func.sum(Revenue.amount).desc())
        .limit(5)
    )
    top_result = await db.execute(top_query)
    top_performing = [
        {"ppv_id": ppv_id, "sales": int(sales), "revenue": float(revenue)}
        for ppv_id, sales, revenue in top_result.all()
    ]

    return {
        "total_ppv_sales": int(total_sales),
        "total_revenue": float(total_revenue),
        "top_performing": top_performing,
    }


@router.post("/brand/negotiate")
async def negotiate_brand_deal(
    request: BrandDealRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    deal_id = f"deal-{uuid4()}"
    suggested_price = request.initial_offer * 1.2
    record = Revenue(
        source=RevenueSource.BRAND_DEAL,
        amount=suggested_price,
        currency="USD",
        user_id=None,
        platform="brand",
        transaction_id=deal_id,
        entity_extra={
            "brand": request.brand_name,
            "deliverables": request.deliverables,
            "status": "negotiating",
        },
        timestamp=datetime.utcnow(),
    )
    db.add(record)
    await db.commit()
    return {
        "status": "negotiating",
        "deal_id": deal_id,
        "brand": request.brand_name,
        "suggested_terms": {
            "price": suggested_price,
            "deliverables": request.deliverables,
        },
    }


@router.get("/brand/deals")
async def list_brand_deals(
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Revenue).where(Revenue.source == RevenueSource.BRAND_DEAL).order_by(Revenue.timestamp.desc()).limit(20)
    )
    deals = []
    for record in result.scalars().all():
        brand = record.entity_extra.get("brand") if record.entity_extra else None
        status_value = record.entity_extra.get("status") if record.entity_extra else None
        deals.append(
            {
                "deal_id": record.transaction_id,
                "brand": brand,
                "value": record.amount,
                "status": status_value or "unknown",
            }
        )
    return {"deals": deals}


@router.get("/whales")
async def get_whale_priority_list(
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    whales_query = (
        select(Revenue.user_id, func.coalesce(func.sum(Revenue.amount), 0.0).label("ltv"), func.max(Revenue.timestamp))
        .where(Revenue.user_id.isnot(None))
        .group_by(Revenue.user_id)
        .order_by(func.sum(Revenue.amount).desc())
        .limit(10)
    )
    result = await db.execute(whales_query)
    whales = [
        {"user_id": str(user_id), "ltv": float(ltv), "last_active": last_active.isoformat() if last_active else None}
        for user_id, ltv, last_active in result.all()
    ]
    return {"whales": whales}


from uuid import uuid4
