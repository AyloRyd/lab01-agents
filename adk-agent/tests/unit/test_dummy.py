"""Модульні тести інструментів ADK-агента (без звернень до API)."""

from app.agent import root_agent
from app.environment import NOT_FOUND, list_place_types_by_kind, lookup_place_type


def test_lookup_known_place_type() -> None:
    assert lookup_place_type("village").startswith("village:")


def test_lookup_unknown_place_type() -> None:
    assert lookup_place_type("megacity").startswith(NOT_FOUND)


def test_list_settlements() -> None:
    assert "hamlet" in list_place_types_by_kind("settlement")


def test_agent_has_own_tools() -> None:
    names = {getattr(tool, "__name__", "") for tool in root_agent.tools}
    assert {"lookup_place_type", "list_place_types_by_kind"} <= names
