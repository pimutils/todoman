import pytest
from src.formatter import format_multiple_lists

def test_format_multiple_lists_basic():
    data = {
        "list1": ["a", "b"],
        "list2": ["c", "d"]
    }
    result = format_multiple_lists(data)
    assert "list1" in result
    assert "list2" in result

def test_format_multiple_lists_empty():
    data = {}
    result = format_multiple_lists(data)
    assert result == ""

def test_format_multiple_lists_single():
    data = {"only": ["x"]}
    result = format_multiple_lists(data)
    assert "only" in result
