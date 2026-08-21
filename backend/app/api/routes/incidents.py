"""Incidents API routes — list, detail, update."""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.tables import ComplianceIncident, IncidentAuditLog
from app.models.incident import (
    IncidentListResponse,
    IncidentResponse,
    IncidentUpdateRequest,
)

router = APIRouter()

VALID_STATUSES = {"OPEN", "INVESTIGATING", "REMEDIATED", "FALSE_POSITIVE", "RESOLVED"}
VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
VALID_PILLARS = {"PII_LEAKAGE", "PURPOSE_VIOLATION", "RETENTION_VIOLATION"}


@router.get(
    "/incidents",
    response_model=IncidentListResponse,
    summary="List compliance incidents",
)
async def list_incidents(
    status: Optional[str] = Query(None, description="Filter by status"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    pillar: Optional[str] = Query(None, description="Filter by pillar"),
    source_id: Optional[str] = Query(None, description="Filter by source"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List compliance incidents with filtering and pagination."""
    query = select(ComplianceIncident).order_by(
        ComplianceIncident.created_at.desc()
    )

    # Apply filters
    if status:
        query = query.where(ComplianceIncident.status == status)
    if severity:
        query = query.where(ComplianceIncident.severity == severity)
    if pillar:
        query = query.where(ComplianceIncident.pillar == pillar)
    if source_id:
        query = query.where(ComplianceIncident.source_id == source_id)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginate
    offset = (page - 1) * per_page
    query = query.offset(offset).limit(per_page)
    result = await db.execute(query)
    incidents = result.scalars().all()

    return IncidentListResponse(
        incidents=[
            IncidentResponse(
                id=str(inc.id),
                rule_code=inc.rule.rule_code if inc.rule else None,
                rule_title=inc.rule.title if inc.rule else None,
                event_id=str(inc.event_id),
                source_id=inc.source_id,
                pillar=inc.pillar,
                severity=inc.severity,
                status=inc.status,
                violation_summary=inc.violation_summary,
                pii_types_detected=inc.pii_types_detected or [],
                redacted_snippet=inc.redacted_snippet,
                remediation_advice=inc.remediation_advice,
                created_at=inc.created_at,
                updated_at=inc.updated_at,
            )
            for inc in incidents
        ],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get(
    "/incidents/{incident_id}",
    response_model=IncidentResponse,
    summary="Get incident details",
)
async def get_incident(
    incident_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed information about a specific incident."""
    result = await db.execute(
        select(ComplianceIncident).where(ComplianceIncident.id == incident_id)
    )
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    return IncidentResponse(
        id=str(incident.id),
        rule_code=incident.rule.rule_code if incident.rule else None,
        rule_title=incident.rule.title if incident.rule else None,
        event_id=str(incident.event_id),
        source_id=incident.source_id,
        pillar=incident.pillar,
        severity=incident.severity,
        status=incident.status,
        violation_summary=incident.violation_summary,
        pii_types_detected=incident.pii_types_detected or [],
        redacted_snippet=incident.redacted_snippet,
        remediation_advice=incident.remediation_advice,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )


@router.patch(
    "/incidents/{incident_id}",
    response_model=IncidentResponse,
    summary="Update incident status",
)
async def update_incident(
    incident_id: UUID,
    body: IncidentUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update an incident's status or assignment."""
    result = await db.execute(
        select(ComplianceIncident).where(ComplianceIncident.id == incident_id)
    )
    incident = result.scalar_one_or_none()

    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    # Validate status
    if body.status and body.status not in VALID_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {VALID_STATUSES}",
        )

    # Apply updates
    now = datetime.now(timezone.utc)
    if body.status:
        incident.status = body.status
        if body.status == "RESOLVED":
            incident.resolved_at = now
    if body.assigned_to is not None:
        incident.assigned_to = body.assigned_to

    incident.updated_at = now

    # Create audit log entry
    audit_log = IncidentAuditLog(
        incident_id=incident.id,
        actor_id="api_user",
        action_taken="STATUS_CHANGE" if body.status else "ASSIGNMENT_CHANGE",
        details={
            "new_status": body.status,
            "assigned_to": body.assigned_to,
        },
    )
    db.add(audit_log)

    return IncidentResponse(
        id=str(incident.id),
        rule_code=incident.rule.rule_code if incident.rule else None,
        rule_title=incident.rule.title if incident.rule else None,
        event_id=str(incident.event_id),
        source_id=incident.source_id,
        pillar=incident.pillar,
        severity=incident.severity,
        status=incident.status,
        violation_summary=incident.violation_summary,
        pii_types_detected=incident.pii_types_detected or [],
        redacted_snippet=incident.redacted_snippet,
        remediation_advice=incident.remediation_advice,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )
