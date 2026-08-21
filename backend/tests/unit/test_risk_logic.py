from datetime import datetime, timedelta
import pytest
from app.core.purpose_engine import PurposeEngine
from app.core.retention_auditor import RetentionAuditor
from app.core.remediation_advisor import get_remediation
from app.core.compliance_engine import ComplianceEngine


class TestRiskLogic:
    def test_purpose_engine_severity(self):
        """Purpose engine severity: single excess -> MEDIUM, multiple excess -> HIGH, Aadhaar excess -> HIGH"""
        engine = PurposeEngine(purpose_policies={
            "test_purpose": {"allowed_pii_types": {"IN_PHONE_NUMBER"}}
        })

        # Single excess -> MEDIUM
        violation_single = engine.evaluate({}, "test_purpose", ["IN_PHONE_NUMBER", "IN_PAN"])
        assert violation_single is not None
        assert violation_single.severity == "MEDIUM"

        # Multiple excess -> HIGH
        violation_multiple = engine.evaluate({}, "test_purpose", ["IN_PHONE_NUMBER", "IN_PAN", "EMAIL_ADDRESS"])
        assert violation_multiple is not None
        assert violation_multiple.severity == "HIGH"

        # Aadhaar excess -> HIGH
        violation_aadhaar = engine.evaluate({}, "test_purpose", ["IN_PHONE_NUMBER", "IN_AADHAAR"])
        assert violation_aadhaar is not None
        assert violation_aadhaar.severity == "HIGH"

    def test_retention_auditor_severity(self):
        """Retention auditor severity: overage <=30 days -> MEDIUM, >30 days -> HIGH"""
        auditor = RetentionAuditor()
        now = datetime.now()

        # Overage <= 30 days -> MEDIUM
        created_at_medium = now - timedelta(days=40)
        violation_medium = auditor.audit_retention(created_at_medium, 30, "rec_1", "general")
        assert violation_medium is not None
        assert violation_medium.severity == "MEDIUM"
        assert violation_medium.overage_days == 10

        # Overage > 30 days -> HIGH
        created_at_high = now - timedelta(days=70)
        violation_high = auditor.audit_retention(created_at_high, 30, "rec_2", "general")
        assert violation_high is not None
        assert violation_high.severity == "HIGH"
        assert violation_high.overage_days == 40

    def test_remediation_advisor_risk_levels(self):
        """Remediation advisor risk levels: verify each violation type's risk rating"""
        assert get_remediation("IN_AADHAAR")["risk"] == "High"
        assert get_remediation("IN_PAN")["risk"] == "High"
        assert get_remediation("IN_PHONE_NUMBER")["risk"] == "Medium"
        assert get_remediation("EMAIL_ADDRESS")["risk"] == "Medium"
        assert get_remediation("IN_BANK_ACCOUNT")["risk"] == "High"
        assert get_remediation("IN_IFSC")["risk"] == "Low"
        assert get_remediation("IN_PASSPORT")["risk"] == "High"
        assert get_remediation("PURPOSE_VIOLATION")["risk"] == "High"
        assert get_remediation("RETENTION_VIOLATION")["risk"] == "High"
        assert get_remediation("ERASURE_VIOLATION")["risk"] == "High"
        
        # Unhandled
        assert get_remediation("UNKNOWN_VIOLATION")["risk"] == "Unknown"

    @pytest.mark.asyncio
    async def test_compliance_engine_propagates_severity(self):
        """Test that compliance engine correctly propagates severity from sub-components"""
        
        class MockPIIDetector:
            def analyze(self, text, entities, language, score_threshold):
                class MockResult:
                    def __init__(self):
                        self.entity_type = "IN_AADHAAR"
                        self.start = 0
                        self.end = 12
                        self.score = 0.99
                return [MockResult()] if "mock-aadhaar" in text else []
                
        engine = ComplianceEngine(
            pii_detector_analyzer=MockPIIDetector(),
            purpose_engine=PurposeEngine(purpose_policies={"test_purpose": {"allowed_pii_types": set()}}),
            retention_auditor=RetentionAuditor()
        )
        
        # Test PII leak propagation
        incidents = await engine.evaluate({
            "source_id": "test_src",
            "event_type": "api_call",
            "payload": {"text": "mock-aadhaar"}
        })
        # MockPIIDetector will trigger IN_AADHAAR detection
        pii_incidents = [i for i in incidents if i["pillar"] == "PII_LEAKAGE"]
        assert len(pii_incidents) > 0
        assert pii_incidents[0]["severity"] == "HIGH"
        
        # Test Purpose violation propagation
        purpose_incidents = [i for i in incidents if i["pillar"] == "PURPOSE_VIOLATION"]
        assert len(purpose_incidents) > 0
        assert purpose_incidents[0]["severity"] == "HIGH"  # because Aadhaar excess -> HIGH

        # Test Retention violation propagation
        retention_incidents = await engine.evaluate({
            "source_id": "test_src",
            "event_type": "retention_check",
            "record_created_at": (datetime.now() - timedelta(days=70)).isoformat(),
            "policy_retention_days": 30
        })
        ret_incidents = [i for i in retention_incidents if i["pillar"] == "RETENTION_VIOLATION"]
        assert len(ret_incidents) > 0
        assert ret_incidents[0]["severity"] == "HIGH"

