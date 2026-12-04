import pytest

from agent.errors import DecisionError
from agent.validator import validate_decision


def test_valid_lookup():
    validate_decision({"action": "lookup_place_type", "arguments": {"name": "city"}})


@pytest.mark.parametrize("decision", [
    {"action": "delete_files", "arguments": {}},                        # дії немає у whitelist
    {"action": "lookup_place_type", "arguments": {}},                   # бракує аргументу
    {"action": "lookup_place_type", "arguments": {"name": 42}},         # хибний тип
    {"action": "lookup_place_type", "arguments": {"name": "  "}},       # порожній рядок
    {"action": "lookup_place_type", "arguments": {"name": "a", "x": "b"}},  # зайвий аргумент
    {"action": "finish"},                                               # немає arguments
])
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)
