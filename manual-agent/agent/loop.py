"""Оркестрація: цикл Observe -> Reason -> Validate -> Act -> Update -> Evaluate."""

import time
from collections.abc import Callable

from google.genai import errors as genai_errors

from .environment import list_place_types_by_kind, lookup_place_type
from .errors import DecisionError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# Типовий запит типу C потребує трьох lookup і finish (4 кроки); ще 2 кроки
# лишаються на виправлення помилок моделі. Більший ліміт лише витрачає квоту.
MAX_STEPS = 6
# Окремий бюджет звернень до моделі (просунутий крок 18). Тут кожен крок робить
# рівно один виклик, тому ліміт збігається з MAX_STEPS, але змінюється незалежно.
MAX_LLM_CALLS = 6

# Функцію рішень передають параметром: у тестах її замінює сценарій без LLM
DecideFn = Callable[[str, list[str], int, int], dict]


def execute_action(decision: dict, state: AgentState) -> str | None:
    """Dispatcher: перетворює перевірене рішення на виклик Python-функції."""
    action = decision["action"]
    args = decision["arguments"]
    if action == "lookup_place_type":
        state.actions += 1
        return lookup_place_type(args["name"])
    if action == "list_place_types_by_kind":
        state.actions += 1
        return list_place_types_by_kind(args["kind"])
    if action == "finish":
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    raise DecisionError(f"no handler for action {action!r}")


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    print(f"  ACTION:      {record['action']} {record['arguments'] or ''}")
    if record.get("decision_summary"):
        print(f"  DECISION:    {record['decision_summary']}")
    if record["observation"] is not None:
        print(f"  OBSERVATION: {record['observation']}")


def _stop(state: AgentState, reason: str, limit: int) -> None:
    state.finished = True
    state.stop_reason = reason
    state.final_answer = f"Агент зупинився: вичерпано ліміт {reason} ({limit}) без фінальної відповіді."


def run_agent(
    goal: str,
    decide: DecideFn = get_decision,
    max_steps: int = MAX_STEPS,
    max_llm_calls: int = MAX_LLM_CALLS,
    verbose: bool = True,
) -> AgentState:
    state = AgentState(goal=goal)

    while not state.finished:
        # EVALUATE (бюджет): ліміти перевіряють до нового виклику LLM
        if state.step >= max_steps:
            _stop(state, "max_steps", max_steps)
            break
        if state.llm_calls >= max_llm_calls:
            _stop(state, "max_llm_calls", max_llm_calls)
            break

        state.step += 1
        record: dict = {"step": state.step}
        decision: dict | None = None
        started = time.perf_counter()
        try:
            state.llm_calls += 1  # OBSERVE + REASON
            decision = decide(state.goal, state.observations, state.step, max_steps)
            validate_decision(decision)  # VALIDATE
            observation = execute_action(decision, state)  # ACT
            record.update(
                action=decision["action"],
                arguments=decision["arguments"],
                decision_summary=decision.get("decision_summary", ""),
            )
        except genai_errors.APIError as exc:
            # Критична помилка (ключ, квота, мережа): подальші кроки безглузді
            record.update(action="api_error", arguments=None, decision_summary="",
                          observation=f"API ERROR {exc.code}", seconds=round(time.perf_counter() - started, 2))
            state.trace.append(record)
            state.finished = True
            state.stop_reason = "api_error"
            state.final_answer = f"Агент зупинився через помилку API: {exc.code} {exc.status}."
            if verbose:
                print_step(record)
            break
        except DecisionError as exc:
            # Помилка стає спостереженням, і модель отримує шанс виправитися
            observation = f"ERROR: {exc}"
            record.update(action="rejected", arguments=None, decision_summary="", rejected=decision)

        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)  # UPDATE STATE
        if verbose:
            print_step(record)

    return state
