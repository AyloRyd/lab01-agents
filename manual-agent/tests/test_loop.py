"""Тести циклу без звернень до API: рішення моделі підміняє сценарій."""

from agent.loop import run_agent


def scripted(decisions):
    queue = iter(decisions)

    def decide(goal, observations, step, max_steps):
        return next(queue)

    return decide


def test_lookup_then_finish():
    decide = scripted([
        {"action": "lookup_place_type", "arguments": {"name": "hamlet"},
         "decision_summary": "Потрібні дані про hamlet."},
        {"action": "finish", "arguments": {"answer": "Hamlet -- невелика громада."},
         "decision_summary": "Даних достатньо."},
    ])
    state = run_agent("Що таке hamlet?", decide=decide, verbose=False)
    assert state.stop_reason == "finish"
    assert state.llm_calls == 2
    assert state.actions == 1
    assert state.observations[0].startswith("hamlet:")


def test_stops_at_max_steps():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_place_type", "arguments": {"name": "city"}}

    state = run_agent("Зациклитися", decide=endless, max_steps=3, verbose=False)
    assert state.stop_reason == "max_steps"
    assert state.step == 3


def test_stops_at_max_llm_calls():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_place_type", "arguments": {"name": "city"}}

    state = run_agent("Зациклитися", decide=endless, max_steps=10, max_llm_calls=2, verbose=False)
    assert state.stop_reason == "max_llm_calls"
    assert state.llm_calls == 2


def test_invalid_action_becomes_observation():
    decide = scripted([
        {"action": "rm_rf", "arguments": {}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run_agent("Тест", decide=decide, verbose=False)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert state.trace[0]["action"] == "rejected"
    assert state.stop_reason == "finish"


def test_second_action_is_dispatched():
    decide = scripted([
        {"action": "list_place_types_by_kind", "arguments": {"kind": "subdivision"}},
        {"action": "finish", "arguments": {"answer": "suburb, quarter, neighbourhood"}},
    ])
    state = run_agent("Які типи є частинами міста?", decide=decide, verbose=False)
    assert state.observations[0].startswith("subdivision:")
