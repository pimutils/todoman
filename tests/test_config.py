import pytest
from src.config import load_config

def test_load_config_multiple_lists():
    config = load_config("test_config.json")
    assert "multiple_lists" in config
    assert isinstance(config["multiple_lists"], list)
