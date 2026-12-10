import pytest
from src.filtering import filter_lists

def test_filter_lists_by_length():
    data = {"a": [1, 2, 3], "b": [4]}
    result = filter_lists(data, min_length=2)
    assert "a" in result
    assert "b" not in result

def test_filter_lists_by_content():
    data = {"a": ["apple", "banana"], "b": ["cherry"]}
    result = filter_lists(data, contains="apple")
    assert "a" in result
    assert "b" not in result
