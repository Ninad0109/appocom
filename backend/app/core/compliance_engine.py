"""
Orchestrator that ties together all three pillars.
"""
import json
from datetime import datetime
from typing import Any

from .purpose_engine import PurposeEngine, PurposeViolation
from .retention_auditor import RetentionAuditor, RetentionViolation, ErasureViolation
from .remediation_advisor import get_remediation

class ComplianceEngine:
    """
    Orchestrates compliance evaluation across all pillars.
    """
    def __init__(self, pii_detector_analyzer: Any, purpose_engine: PurposeEngine, retention_auditor: RetentionAuditor):
        self.pii_detector = pii_detector_analyzer
        self.purpose_engine = purpose_engine
        self.retention_auditor = retention_auditor

    def _extract_text(self, payload: Any) -> str:
        """Recursively stringify payload for PII detection."""
        if isinstance(payload, str):
            return payload
        elif isinstance(payload, dict) or isinstance(payload, list):
            try:
                return json.dumps(payload)
            except Exception:
                return str(payload)
        return str(payload)

    async def evaluate(self, event: dict) -> list[dict]:
        """
        Processes an event through all three pillars and returns a list of incidents.
        """
        incidents = []
        source_id = event.get("source_id", "unknown")
        event_type = event.get("event_type")
        payload = event.get("payload", "")
        
        # 1. Extract payload text
        text_payload = self._extract_text(payload)
        
        # 2. Run PII detection
        detected_entities = []
        if hasattr(self.pii_detector, 'analyze'):
            import asyncio
            if asyncio.iscoroutinefunction(self.pii_detector.analyze):
                analyzer_results = await self.pii_detector.analyze(text=text_payload, language="en")
            else:
                analyzer_results = self.pii_detector.analyze(text=text_payload, language="en")
            
            for result in analyzer_results:
                detected_entities.append(getattr(result, 'entity_type', getattr(result, 'type', str(result))))
        
        detected_pii_types = list(set(detected_entities))
        
        if detected_pii_types:
            for pii_type in detected_pii_types:
                remediation = get_remediation(pii_type)
                incidents.append({
                    "rule_code": "PII_001",
                    "source_id": source_id,
                    "pillar": "PII_LEAKAGE",
                    "severity": remediation.get("risk", "HIGH").upper(),
                    "violation_summary": f"Unauthorized {pii_type} detected in payload",
                    "pii_types_detected": [pii_type],
                    "redacted_snippet": None,
                    "remediation_advice": remediation
                })
                
        # 3. Run purpose evaluation
        purpose_id = event.get("purpose_id")
        if event_type not in ["retention_check", "erasure_check"]:
            purpose_violation = self.purpose_engine.evaluate(event, purpose_id, detected_pii_types)
            if purpose_violation:
                remediation = get_remediation("PURPOSE_VIOLATION")
                incidents.append({
                    "rule_code": "PUR_001",
                    "source_id": source_id,
                    "pillar": "PURPOSE_VIOLATION",
                    "severity": purpose_violation.severity,
                    "violation_summary": f"Purpose violation: excess PII collected ({', '.join(purpose_violation.excess_pii)})" if purpose_id else "Undeclared purpose for data collection",
                    "pii_types_detected": list(purpose_violation.excess_pii),
                    "redacted_snippet": None,
                    "remediation_advice": remediation
                })

        # 4. Run retention audit
        if event_type == "retention_check":
            created_at = event.get("record_created_at")
            if created_at and isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at)
                except ValueError:
                    pass
            if isinstance(created_at, datetime):
                retention_violation = self.retention_auditor.audit_retention(
                    record_created_at=created_at,
                    policy_retention_days=event.get("policy_retention_days", 365),
                    record_id=event.get("record_id", "unknown"),
                    data_category=event.get("data_category", "general")
                )
                if retention_violation:
                    remediation = get_remediation("RETENTION_VIOLATION")
                    incidents.append({
                        "rule_code": "RET_001",
                        "source_id": source_id,
                        "pillar": "RETENTION_VIOLATION",
                        "severity": retention_violation.severity,
                        "violation_summary": f"Record retained {retention_violation.overage_days} days beyond policy",
                        "pii_types_detected": [],
                        "redacted_snippet": None,
                        "remediation_advice": remediation
                    })
                    
        # 5. Run erasure audit
        if event_type == "erasure_check":
            requested_at = event.get("requested_at")
            if requested_at and isinstance(requested_at, str):
                try:
                    requested_at = datetime.fromisoformat(requested_at)
                except ValueError:
                    pass
            if isinstance(requested_at, datetime):
                erasure_violations = self.retention_auditor.audit_erasure(
                    principal_id=event.get("principal_id", "unknown"),
                    requested_at=requested_at,
                    storage_locations=event.get("storage_locations", [])
                )
                for ev in erasure_violations:
                    remediation = get_remediation("ERASURE_VIOLATION")
                    incidents.append({
                        "rule_code": "ERA_001",
                        "source_id": source_id,
                        "pillar": "RETENTION_VIOLATION",
                        "severity": "HIGH",
                        "violation_summary": f"Data not erased from {ev.storage_layer} {ev.days_since_request} days after request",
                        "pii_types_detected": [],
                        "redacted_snippet": None,
                        "remediation_advice": remediation
                    })
                    
        return incidents
