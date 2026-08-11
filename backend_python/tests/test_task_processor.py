import pytest

from backend.task_processor import TaskProcessor


def test_computation():
    processor = TaskProcessor()
    result = processor.process("computation", {"value": 10})
    assert result["result"] == 100.0


def test_echo():
    processor = TaskProcessor()
    result = processor.process("echo", {"message": "hi"})
    assert result["echo"]["message"] == "hi"


def test_unknown_type():
    processor = TaskProcessor()
    with pytest.raises(ValueError):
        processor.process("missing", {})


def test_invalid_payload():
    processor = TaskProcessor()
    with pytest.raises(ValueError):
        processor.process("computation", {"value": "not-a-number"})
