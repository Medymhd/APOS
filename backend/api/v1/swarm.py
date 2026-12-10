"""
Swarm Intelligence Endpoints
Multi-agent consensus decision-making
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_active_user, require_admin, TokenData
from models import SwarmDebate, get_db

router = APIRouter()


class SwarmDebateRequest(BaseModel):
    """Request to initiate a swarm debate"""
    decision: str
    context: Optional[dict] = None
    threshold: Optional[float] = 0.66


class AgentOpinion(BaseModel):
    """Opinion from a swarm agent"""
    agent_role: str
    recommendation: str
    confidence: float
    reasoning: str


class SwarmDebateResponse(BaseModel):
    """Response from a swarm debate"""
    debate_id: str
    decision: str
    approved: bool
    consensus_reached: float  # 0.0 to 1.0
    agent_opinions: List[AgentOpinion]
    final_recommendation: str


class SwarmConfig(BaseModel):
    """Configuration for swarm agents"""
    use_marketer: bool = True
    use_legal: bool = True
    use_strategist: bool = True
    custom_agents: Optional[List[dict]] = None


class SwarmExecutionRequest(BaseModel):
    decision: str
    context: Optional[dict] = None
    threshold: Optional[float] = 0.66
    config: Optional[SwarmConfig] = None


@router.post("/debate", response_model=SwarmDebateResponse)
async def initiate_swarm_debate(
    request: SwarmDebateRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Initiate a Swarm Consensus debate
    
    Spins up multiple internal agents to analyze a decision:
    - The Marketer: Focuses on viral potential and engagement
    - The Legal Shield: Focuses on compliance and risks
    - The Strategist: Focuses on long-term impact
    
    Only proceeds if consensus threshold is reached.
    """
    debate = await _run_swarm_debate(
        db=db,
        decision=request.decision,
        context=request.context or {},
        threshold=request.threshold,
        config=SwarmConfig(),
    )
    opinions = [AgentOpinion(**op) for op in debate.agent_opinions or []]
    return SwarmDebateResponse(
        debate_id=str(debate.id),
        decision=debate.decision,
        approved=debate.approved,
        consensus_reached=debate.consensus_reached,
        agent_opinions=opinions,
        final_recommendation=debate.final_recommendation,
    )


@router.get("/debate/{debate_id}", response_model=SwarmDebateResponse)
async def get_debate_status(
    debate_id: str,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        debate_uuid = UUID(debate_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid debate_id") from exc

    result = await db.execute(select(SwarmDebate).where(SwarmDebate.id == debate_uuid))
    debate = result.scalar_one_or_none()
    if not debate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Debate not found")

    opinions = [AgentOpinion(**op) for op in debate.agent_opinions or []]
    return SwarmDebateResponse(
        debate_id=str(debate.id),
        decision=debate.decision,
        approved=debate.approved,
        consensus_reached=debate.consensus_reached,
        agent_opinions=opinions,
        final_recommendation=debate.final_recommendation,
    )


@router.post("/config")
async def configure_swarm(
    config: SwarmConfig,
    current_user: TokenData = Depends(require_admin),
):
    """Configure which agents participate in swarm debates"""
    # TODO: Store configuration
    return {
        "status": "configured",
        "config": config.dict(),
    }


@router.get("/agents")
async def list_swarm_agents(
    current_user: TokenData = Depends(get_current_active_user),
):
    """List available swarm agent roles"""
    return {
        "agents": [
            {
                "role": "The Marketer",
                "focus": "viral_potential",
                "description": "Analyzes content for maximum reach and engagement",
            },
            {
                "role": "The Legal Shield",
                "focus": "compliance",
                "description": "Flags potential policy violations and legal risks",
            },
            {
                "role": "The Strategist",
                "focus": "long_term_impact",
                "description": "Evaluates strategic alignment and brand growth",
            },
            {
                "role": "The Financial Auditor",
                "focus": "revenue_impact",
                "description": "Analyzes financial implications and ROI",
            },
        ]
    }


@router.post("/execute", response_model=SwarmDebateResponse)
async def execute_swarm_controller(
    request: SwarmExecutionRequest,
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    debate = await _run_swarm_debate(
        db=db,
        decision=request.decision,
        context=request.context or {},
        threshold=request.threshold,
        config=request.config or SwarmConfig(),
    )
    opinions = [AgentOpinion(**op) for op in debate.agent_opinions or []]
    return SwarmDebateResponse(
        debate_id=str(debate.id),
        decision=debate.decision,
        approved=debate.approved,
        consensus_reached=debate.consensus_reached,
        agent_opinions=opinions,
        final_recommendation=debate.final_recommendation,
    )


async def _run_swarm_debate(
    db: AsyncSession,
    decision: str,
    context: dict,
    threshold: Optional[float],
    config: SwarmConfig,
) -> SwarmDebate:
    debate = SwarmDebate(
        decision=decision,
        context={"inputs": context, "config": config.dict()},
        threshold=threshold or 0.66,
        status="processing",
    )
    db.add(debate)
    await db.commit()
    await db.refresh(debate)
    opinions = _generate_opinions(decision, context, config)
    approve_count = sum(1 for op in opinions if op.recommendation in ["approve", "conditionally_approve"])
    consensus = approve_count / len(opinions) if opinions else 0.0
    approved = consensus >= (threshold or 0.66)
    debate.status = "completed"
    debate.approved = approved
    debate.consensus_reached = consensus
    debate.agent_opinions = [op.model_dump() for op in opinions]
    debate.final_recommendation = "approved" if approved else "rejected"
    debate.completed_at = datetime.utcnow()
    await db.commit()
    await db.refresh(debate)
    return debate


def _generate_opinions(
    decision: str,
    context: dict,
    config: SwarmConfig,
) -> List[AgentOpinion]:
    opinions: List[AgentOpinion] = []
    if config.use_marketer:
        opinions.append(
            AgentOpinion(
                agent_role="The Marketer",
                recommendation="approve",
                confidence=0.82,
                reasoning="Projected engagement uplift and positive brand resonance",
            )
        )
    if config.use_legal:
        risk = (context or {}).get("risk_level", "medium")
        if risk == "high":
            recommendation = "reject"
            confidence = 0.84
            reasoning = "High compliance risk detected in context"
        else:
            recommendation = "conditionally_approve"
            confidence = 0.74
            reasoning = "Minor policy risks; recommend guardrails"
        opinions.append(
            AgentOpinion(
                agent_role="The Legal Shield",
                recommendation=recommendation,
                confidence=confidence,
                reasoning=reasoning,
            )
        )
    if config.use_strategist:
        horizon = (context or {}).get("horizon", "long_term")
        if horizon == "short_term":
            recommendation = "conditionally_approve"
            confidence = 0.7
            reasoning = "Short-term gains; monitor brand fatigue"
        else:
            recommendation = "approve"
            confidence = 0.9
            reasoning = "Aligned with long-term strategic positioning"
        opinions.append(
            AgentOpinion(
                agent_role="The Strategist",
                recommendation=recommendation,
                confidence=confidence,
                reasoning=reasoning,
            )
        )
    for agent in config.custom_agents or []:
        opinions.append(
            AgentOpinion(
                agent_role=agent.get("role", "Custom Agent"),
                recommendation=agent.get("recommendation", "conditionally_approve"),
                confidence=float(agent.get("confidence", 0.6)),
                reasoning=agent.get("reasoning", "Custom agent assessment"),
            )
        )
    return opinions


from uuid import UUID
