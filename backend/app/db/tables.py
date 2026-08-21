"""DPDP Privacy Sentinel - SQLAlchemy Table Definitions"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class PurposeDeclaration(Base):
    __tablename__ = "purpose_declarations"

    id = Column(String(64), primary_key=True)
    name = Column(String(128), nullable=False)
    description = Column(Text, nullable=False)
    allowed_pii_types = Column(ARRAY(Text), nullable=False, server_default="{}")
    allowed_fields = Column(ARRAY(Text), nullable=False, server_default="{}")
    legal_basis = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class PrivacyEvent(Base):
    __tablename__ = "privacy_events"
    __table_args__ = (
        Index("idx_events_source", "source_id", "created_at"),
        {"implicit_returning": False},  # required for partitioned tables
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(String(64), nullable=False)
    event_type = Column(String(64), nullable=False)
    purpose_id = Column(String(64))
    payload = Column(JSONB, nullable=False)
    payload_text = Column(Text)
    pii_detected = Column(Boolean, default=False)
    pii_entities = Column(JSONB, default=list)
    created_at = Column(
        DateTime(timezone=True),
        primary_key=True,
        default=lambda: datetime.now(timezone.utc),
    )


class ComplianceRule(Base):
    __tablename__ = "compliance_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_code = Column(String(32), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    framework = Column(String(32), nullable=False, default="DPDP_2023")
    target_entities = Column(ARRAY(Text), nullable=False, server_default="{}")
    severity = Column(String(16), nullable=False, default="HIGH")
    action = Column(String(16), nullable=False, default="ALERT")
    conditions = Column(JSONB, nullable=False, server_default="{}")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ComplianceIncident(Base):
    __tablename__ = "compliance_incidents"
    __table_args__ = (
        Index("idx_incidents_status_severity", "status", "severity", "created_at"),
        Index("idx_incidents_pillar", "pillar", "created_at"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id = Column(UUID(as_uuid=True), ForeignKey("compliance_rules.id", ondelete="SET NULL"))
    event_id = Column(UUID(as_uuid=True), nullable=False)
    source_id = Column(String(64), nullable=False)
    pillar = Column(String(32), nullable=False, default="PII_LEAKAGE")
    severity = Column(Enum("LOW", "MEDIUM", "HIGH", "CRITICAL", name="rule_severity", create_type=False), nullable=False, default="HIGH")
    status = Column(Enum("OPEN", "INVESTIGATING", "REMEDIATED", "FALSE_POSITIVE", "RESOLVED", name="incident_status", create_type=False), nullable=False, default="OPEN")
    violation_summary = Column(Text, nullable=False)
    pii_types_detected = Column(ARRAY(Text), nullable=False, server_default="{}")
    redacted_snippet = Column(Text)
    remediation_advice = Column(JSONB)
    assigned_to = Column(String(128))
    resolved_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    rule = relationship("ComplianceRule", lazy="selectin")


class IncidentAuditLog(Base):
    __tablename__ = "incident_audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(
        UUID(as_uuid=True),
        ForeignKey("compliance_incidents.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id = Column(String(128), nullable=False, default="system")
    action_taken = Column(String(64), nullable=False)
    details = Column(JSONB)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class RetentionPolicy(Base):
    __tablename__ = "retention_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    data_category = Column(String(64), nullable=False)
    purpose_id = Column(String(64), ForeignKey("purpose_declarations.id"))
    retention_days = Column(Integer, nullable=False)
    legal_basis = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
