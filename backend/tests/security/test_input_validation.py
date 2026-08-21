import pytest
import os
import json
from pathlib import Path
from pydantic import ValidationError
from app.models.event import IngestionEvent
from app.core.pii_detector import create_pii_analyzer, detect_pii

class TestInputValidation:
    
    def test_empty_json(self):
        """Pydantic validation rejects empty JSON"""
        with pytest.raises(ValidationError):
            IngestionEvent.model_validate({})
            
    def test_missing_required_fields(self):
        """Pydantic validation rejects missing required fields"""
        with pytest.raises(ValidationError):
            IngestionEvent.model_validate({"source_id": "test"})

    def test_wrong_types(self):
        """Pydantic validation rejects wrong types (payload as string instead of dict)"""
        with pytest.raises(ValidationError):
            IngestionEvent(
                source_id="test",
                event_type="test",
                payload="not a dict" # type: ignore
            )
            
    def test_very_large_payload(self):
        """Pydantic validation handles large payload?"""
        large_payload = {"key": "x" * (1024 * 1024 + 100)} # > 1MB string
        event = IngestionEvent(source_id="test", event_type="test", payload=large_payload)
        assert len(event.payload["key"]) > 1024 * 1024
        # Note: Pydantic normally doesn't restrict dict string size by default unless specified.

    def test_deeply_nested_payload(self):
        """Nested payload with deeply nested structure"""
        payload = {}
        current = payload
        for _ in range(100):
            current["nested"] = {}
            current = current["nested"]
            
        event = IngestionEvent(source_id="test", event_type="test", payload=payload)
        assert event.payload is not None

class TestPIIDetectorInput:
    @pytest.fixture(scope="class")
    def analyzer(self):
        return create_pii_analyzer()

    def test_very_long_string(self, analyzer):
        """PII detector handles very long string"""
        long_string = "a" * 100000 + " 1234567890 " + "b" * 100000
        results = detect_pii(analyzer, long_string)
        # Should not crash
        assert isinstance(results, list)

    def test_special_regex_chars(self, analyzer):
        """String with special regex characters"""
        text = ".*+?^${}()|[]\\ 1234567890 .*"
        results = detect_pii(analyzer, text)
        assert isinstance(results, list)

    def test_null_bytes(self, analyzer):
        """String with null bytes"""
        text = "hello\x00world\x001234567890"
        results = detect_pii(analyzer, text)
        assert isinstance(results, list)

    def test_unicode_text(self, analyzer):
        """Unicode text"""
        text = "नमस्ते दुनिया 9876543210 🤷‍♂️"
        results = detect_pii(analyzer, text)
        assert isinstance(results, list)

    def test_html_injection(self, analyzer):
        """HTML/script injection in payload"""
        text = "<script>alert('9876543210')</script>"
        results = detect_pii(analyzer, text)
        assert isinstance(results, list)

class TestSecretHandling:
    def test_env_in_gitignore(self):
        """Verify .env is in .gitignore"""
        project_root = Path(__file__).parent.parent.parent.parent
        gitignore_path = project_root / ".gitignore"
        
        if gitignore_path.exists():
            content = gitignore_path.read_text()
            assert ".env" in content.splitlines() or "*.env" in content.splitlines() or ".env*" in content

    def test_no_hardcoded_secrets_in_source_code(self):
        """Verify no hardcoded secrets in source code"""
        # Look in the app/ directory
        app_dir = Path(__file__).parent.parent.parent / "app"
        
        suspicious_patterns = ['password=', 'secret=', 'api_key=']
        
        found_secrets = []
        for py_file in app_dir.rglob("*.py"):
            if "config.py" in py_file.name:
                continue # Ignore config files
                
            content = py_file.read_text().lower()
            for pattern in suspicious_patterns:
                if pattern in content:
                    found_secrets.append(f"{py_file.name}: contains {pattern}")
                    
        assert not found_secrets, f"Hardcoded secrets found: {found_secrets}"
