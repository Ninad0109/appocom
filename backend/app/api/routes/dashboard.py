"""Dashboard stats API route."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, and_, case, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.tables import ComplianceIncident, PrivacyEvent
from app.models.dashboard import DashboardStats

router = APIRouter()


@router.get(
    "/dashboard/stats",
    response_model=DashboardStats,
    summary="Get dashboard compliance statistics",
)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """
    Returns aggregate compliance metrics for the dashboard.

    - Compliance score: percentage of events without violations
    - Violation counts by severity, pillar, and PII type
    - Today's activity summary
    """
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Total events
    total_events_result = await db.execute(select(func.count()).select_from(PrivacyEvent))
    total_events = total_events_result.scalar() or 0

    # Events today
    events_today_result = await db.execute(
        select(func.count())
        .select_from(PrivacyEvent)
        .where(PrivacyEvent.created_at >= today_start)
    )
    events_today = events_today_result.scalar() or 0

    # Total violations
    total_violations_result = await db.execute(
        select(func.count()).select_from(ComplianceIncident)
    )
    total_violations = total_violations_result.scalar() or 0

    # Open incidents
    open_incidents_result = await db.execute(
        select(func.count())
        .select_from(ComplianceIncident)
        .where(ComplianceIncident.status == "OPEN")
    )
    open_incidents = open_incidents_result.scalar() or 0

    # Critical incidents
    critical_result = await db.execute(
        select(func.count())
        .select_from(ComplianceIncident)
        .where(
            and_(
                ComplianceIncident.severity == "CRITICAL",
                ComplianceIncident.status.in_(["OPEN", "INVESTIGATING"]),
            )
        )
    )
    critical_incidents = critical_result.scalar() or 0

    # Violations today
    violations_today_result = await db.execute(
        select(func.count())
        .select_from(ComplianceIncident)
        .where(ComplianceIncident.created_at >= today_start)
    )
    violations_today = violations_today_result.scalar() or 0

    # Pillar breakdown
    pillar_result = await db.execute(
        select(ComplianceIncident.pillar, func.count())
        .group_by(ComplianceIncident.pillar)
    )
    pillar_breakdown = {row[0]: row[1] for row in pillar_result.all()}

    # PII type breakdown (unnest the array column)
    pii_result = await db.execute(
        text("""
            SELECT unnest(pii_types_detected) AS pii_type, COUNT(*) AS cnt
            FROM compliance_incidents
            GROUP BY pii_type
            ORDER BY cnt DESC
        """)
    )
    pii_type_breakdown = {row[0]: row[1] for row in pii_result.all()}

    # Compliance Score Calculation:
    # 1. Clean event baseline (0 to 60 points based on clean vs total events)
    # 2. Remediation credit (0 to 40 points based on resolved/remediated vs total violations)
    # 3. Severity deduction for unresolved CRITICAL / HIGH incidents
    if total_events > 0:
        clean_events_result = await db.execute(
            select(func.count())
            .select_from(PrivacyEvent)
            .where(PrivacyEvent.pii_detected == False)  # noqa: E712
        )
        clean_events = clean_events_result.scalar() or 0
        clean_ratio = clean_events / total_events

        # Remediation resolution rate
        if total_violations > 0:
            resolved_result = await db.execute(
                select(func.count())
                .select_from(ComplianceIncident)
                .where(ComplianceIncident.status.in_(["RESOLVED", "REMEDIATED"]))
            )
            resolved_count = resolved_result.scalar() or 0
            remediation_ratio = resolved_count / total_violations
        else:
            remediation_ratio = 1.0

        # Weighted score: 50% clean streams + 50% active remediation
        base_score = (clean_ratio * 50.0) + (remediation_ratio * 50.0)

        # Minor penalty for unaddressed critical/high open incidents
        penalty = min(open_incidents * 2.0 + critical_incidents * 5.0, 30.0)
        compliance_score = max(round(base_score - penalty, 1), 10.0 if total_violations > 0 else 100.0)
    else:
        compliance_score = 100.0

    return DashboardStats(
        compliance_score=compliance_score,
        total_events=total_events,
        total_violations=total_violations,
        open_incidents=open_incidents,
        critical_incidents=critical_incidents,
        pii_type_breakdown=pii_type_breakdown,
        pillar_breakdown=pillar_breakdown,
        violations_today=violations_today,
        events_today=events_today,
    )
