import pytest
import os
from app.buffer import EventBuffer

@pytest.fixture
def test_buffer():
    db_path = "test_buffer.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    buffer = EventBuffer(db_path=db_path, max_size=5)
    yield buffer
    if os.path.exists(db_path):
        os.remove(db_path)

def test_enqueue_dequeue(test_buffer):
    test_buffer.enqueue("evt1", {"data": 1})
    test_buffer.enqueue("evt2", {"data": 2})
    
    assert test_buffer.get_depth() == 2
    
    events = test_buffer.dequeue(batch_size=1)
    assert len(events) == 1
    assert events[0][0] == "evt1"
    
def test_acknowledge(test_buffer):
    test_buffer.enqueue("evt1", {"data": 1})
    test_buffer.acknowledge("evt1")
    assert test_buffer.get_depth() == 0
    
def test_max_size(test_buffer):
    for i in range(10):
        test_buffer.enqueue(f"evt{i}", {"data": i})
        
    assert test_buffer.get_depth() == 5
    
    events = test_buffer.dequeue(batch_size=10)
    assert len(events) == 5
    # The oldest events should have been deleted, so we should get evt5 to evt9
    ids = [e[0] for e in events]
    assert "evt5" in ids
    assert "evt9" in ids
    assert "evt0" not in ids
