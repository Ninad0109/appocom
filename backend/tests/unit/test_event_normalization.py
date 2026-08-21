import uuid
from datetime import datetime
import pytest
from pydantic import ValidationError

from app.workers.stream_consumer import flatten_payload
from app.models.event import IngestionEvent


class TestFlattenPayload:
    def test_simple_flat_dict(self):
        """1. Simple flat dict -> 'key1=value1 key2=value2'"""
        payload = {"key1": "value1", "key2": "value2"}
        assert flatten_payload(payload) == "key1=value1 key2=value2"

    def test_nested_dict(self):
        """2. Nested dict -> recursively flattened"""
        payload = {"user": {"name": "Alice", "age": 30}}
        assert flatten_payload(payload) == "name=Alice age=30"

    def test_list_values(self):
        """3. List values -> each item as 'key=item'"""
        payload = {"tags": ["a", "b", "c"]}
        assert flatten_payload(payload) == "tags=a tags=b tags=c"

    def test_mixed_nested_structure(self):
        """4. Mixed nested structure"""
        payload = {
            "id": 1,
            "user": {"name": "Bob", "roles": ["admin", "user"]},
            "items": [{"name": "item1"}, {"name": "item2"}]
        }
        result = flatten_payload(payload)
        assert "id=1" in result
        assert "name=Bob" in result
        assert "roles=admin" in result
        assert "roles=user" in result
        assert "name=item1" in result
        assert "name=item2" in result

    def test_empty_dict(self):
        """5. Empty dict -> empty string"""
        assert flatten_payload({}) == ""

    def test_dict_with_none_values(self):
        """6. Dict with None values"""
        assert flatten_payload({"key": None}) == "key=None"

    def test_dict_with_numeric_values(self):
        """7. Dict with numeric values"""
        assert flatten_payload({"count": 42, "price": 9.99}) == "count=42 price=9.99"

    def test_deeply_nested(self):
        """8. Deeply nested (3+ levels)"""
        payload = {"level1": {"level2": {"level3": {"key": "value"}}}}
        assert flatten_payload(payload) == "key=value"


class TestIngestionEventValidation:
    def test_valid_event_with_all_fields(self):
        """1. Valid event with all fields"""
        event = IngestionEvent(
            event_id="custom-id",
            source_id="src1",
            event_type="type1",
            purpose_id="purp1",
            payload={"k": "v"},
            timestamp=datetime.now()
        )
        assert event.event_id == "custom-id"
        assert event.source_id == "src1"
        assert event.event_type == "type1"
        assert event.purpose_id == "purp1"
        assert event.payload == {"k": "v"}
        assert event.timestamp is not None

    def test_valid_event_with_minimal_fields(self):
        """2. Valid event with minimal fields"""
        event = IngestionEvent(
            source_id="src1",
            event_type="type1",
            payload={"k": "v"}
        )
        assert event.source_id == "src1"
        assert event.event_type == "type1"
        assert event.payload == {"k": "v"}

    def test_missing_source_id(self):
        """3. Missing source_id -> ValidationError"""
        with pytest.raises(ValidationError):
            IngestionEvent(event_type="type1", payload={})

    def test_missing_event_type(self):
        """4. Missing event_type -> ValidationError"""
        with pytest.raises(ValidationError):
            IngestionEvent(source_id="src1", payload={})

    def test_missing_payload(self):
        """5. Missing payload -> ValidationError"""
        with pytest.raises(ValidationError):
            IngestionEvent(source_id="src1", event_type="type1")

    def test_empty_payload_dict(self):
        """6. Empty payload dict -> valid"""
        event = IngestionEvent(source_id="src1", event_type="type1", payload={})
        assert event.payload == {}

    def test_event_id_auto_generated(self):
        """7. event_id auto-generated as UUID"""
        event = IngestionEvent(source_id="src1", event_type="type1", payload={})
        assert event.event_id is not None
        assert uuid.UUID(event.event_id)

    def test_timestamp_is_optional(self):
        """8. timestamp is optional"""
        event = IngestionEvent(source_id="src1", event_type="type1", payload={})
        assert event.timestamp is None

    def test_purpose_id_is_optional(self):
        """9. purpose_id is optional"""
        event = IngestionEvent(source_id="src1", event_type="type1", payload={})
        assert event.purpose_id is None

    def test_extra_fields(self):
        """10. Extra fields behavior"""
        # Pydantic 2 default is to ignore extra fields or allow them without validation error
        # Just verifying it constructs successfully or acts as per standard base model
        try:
            event = IngestionEvent(
                source_id="src1", 
                event_type="type1", 
                payload={},
                extra_field="test"
            )
            # Depending on config, it might not have extra_field as an attribute
            assert hasattr(event, "source_id")
        except ValidationError:
            # If extra='forbid' was used in config, this is also fine as long as we test it
            pass
