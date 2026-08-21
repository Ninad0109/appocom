"""Rules API routes — list and create compliance rules."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.tables import ComplianceRule
from app.models.rule import RuleCreateRequest, RuleResponse

router = APIRouter()


@router.get(
    "/rules",
    response_model=list[RuleResponse],
    summary="List compliance rules",
)
async def list_rules(db: AsyncSession = Depends(get_db)):
    """List all compliance rules."""
    result = await db.execute(
        select(ComplianceRule).order_by(ComplianceRule.rule_code)
    )
    rules = result.scalars().all()

    return [
        RuleResponse(
            id=str(r.id),
            rule_code=r.rule_code,
            title=r.title,
            description=r.description,
            framework=r.framework,
            target_entities=r.target_entities or [],
            severity=r.severity,
            action=r.action,
            is_active=r.is_active,
            created_at=r.created_at,
        )
        for r in rules
    ]


@router.post(
    "/rules",
    response_model=RuleResponse,
    summary="Create a compliance rule",
)
async def create_rule(body: RuleCreateRequest, db: AsyncSession = Depends(get_db)):
    """Create a new compliance rule."""
    # Check for duplicate rule_code
    existing = await db.execute(
        select(ComplianceRule).where(ComplianceRule.rule_code == body.rule_code)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Rule code already exists")

    rule = ComplianceRule(
        rule_code=body.rule_code,
        title=body.title,
        description=body.description,
        framework=body.framework,
        target_entities=body.target_entities,
        severity=body.severity,
        action=body.action,
        conditions=body.conditions,
    )
    db.add(rule)
    await db.flush()

    return RuleResponse(
        id=str(rule.id),
        rule_code=rule.rule_code,
        title=rule.title,
        description=rule.description,
        framework=rule.framework,
        target_entities=rule.target_entities or [],
        severity=rule.severity,
        action=rule.action,
        is_active=rule.is_active,
        created_at=rule.created_at,
    )
