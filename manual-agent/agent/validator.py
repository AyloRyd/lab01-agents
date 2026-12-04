"""Guardrail: модель пропонує, програма вирішує."""

from .errors import DecisionError

# Білий список дій і обов'язкових аргументів (action space)
ALLOWED_ACTIONS: dict[str, set[str]] = {
    "lookup_place_type": {"name"},
    "list_place_types_by_kind": {"kind"},
    "finish": {"answer"},
}


def validate_decision(decision: dict) -> None:
    """Перевіряє рішення моделі до виконання; у разі порушення піднімає DecisionError."""
    action = decision.get("action")
    if action not in ALLOWED_ACTIONS:
        raise DecisionError(f"unknown action: {action!r}")

    arguments = decision.get("arguments")
    if not isinstance(arguments, dict):
        raise DecisionError("arguments must be a JSON object")

    missing = ALLOWED_ACTIONS[action] - arguments.keys()
    if missing:
        raise DecisionError(f"missing arguments for {action}: {sorted(missing)}")

    extra = arguments.keys() - ALLOWED_ACTIONS[action]
    if extra:
        raise DecisionError(f"unexpected arguments for {action}: {sorted(extra)}")

    for key in ALLOWED_ACTIONS[action]:
        value = arguments[key]
        if not isinstance(value, str) or not value.strip():
            raise DecisionError(f"argument {key!r} must be a non-empty string")
