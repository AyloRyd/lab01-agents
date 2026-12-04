"""Компонент прийняття рішень: LLM як політика policy(state) -> action."""

import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .errors import DecisionError

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

AGENT_INSTRUCTION = """
You are the decision component of a small educational AI agent.
The agent answers questions about OpenStreetMap place types (the place=* tag)
for Flanr, an app that imports cities from OpenStreetMap.
You do not chat. On every call you choose exactly one action.

Available actions:
1. lookup_place_type
   Use it when verified information about one place type is needed.
   Arguments: {"name": string}   e.g. "city", "town", "village", "suburb"
2. list_place_types_by_kind
   Use it when the goal asks which place types are separate settlements
   or which are parts of another settlement.
   Arguments: {"kind": "settlement" | "subdivision"}
3. finish
   Use it when the verified observations are enough to reach the goal,
   when the environment reported that the information does not exist,
   or when the goal is a general question that needs no lookup.
   Arguments: {"answer": string}   final answer in Ukrainian

Return valid JSON only:
{"action": "lookup_place_type | list_place_types_by_kind | finish",
 "arguments": {...},
 "decision_summary": "one short sentence: why this action"}

Rules:
- Use only facts from VERIFIED OBSERVATIONS when you describe a place type.
- If an observation starts with NOT_FOUND, say the information is missing; do not invent it.
- If an observation starts with ERROR, fix your previous decision.
- Do not repeat a lookup that is already present in the observations.
- Look up every place type the goal names before you finish.
- decision_summary is one sentence; do not reveal hidden chain-of-thought.
"""

AVAILABLE_ACTIONS = "lookup_place_type, list_place_types_by_kind, finish"

_client: genai.Client | None = None


def get_client() -> genai.Client:
    """Лінива ініціалізація: тести без мережі імпортують модуль без ключа."""
    global _client
    if _client is None:
        # Читає GEMINI_API_KEY з оточення. Повторні спроби з паузою рятують від
        # тимчасових 429/503 безкоштовного рівня.
        _client = genai.Client(
            http_options=types.HttpOptions(
                timeout=60_000,
                retry_options=types.HttpRetryOptions(attempts=5, initial_delay=2.0, max_delay=30.0)
            )
        )
    return _client


def build_observation(goal: str, observations: list[str], step: int, max_steps: int) -> str:
    """OBSERVE: формує те, що бачить модель на поточному кроці."""
    known = "\n".join(f"- {item}" for item in observations) or "None yet."
    return (
        f"GOAL:\n{goal}\n\n"
        f"CURRENT STEP: {step} of {max_steps}\n\n"
        f"VERIFIED OBSERVATIONS:\n{known}\n\n"
        f"AVAILABLE ACTIONS: {AVAILABLE_ACTIONS}\n"
        "Choose the next action."
    )


def parse_decision(text: str | None) -> dict:
    """Перетворює текст відповіді моделі на словник або піднімає DecisionError."""
    try:
        decision = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise DecisionError(f"invalid JSON from model: {exc}") from exc
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")
    return decision


def get_decision(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    """REASON: один виклик LLM повертає одне структуроване рішення."""
    prompt = build_observation(goal, observations, step, max_steps)
    response = get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=AGENT_INSTRUCTION,
            response_mime_type="application/json",
        ),
    )
    return parse_decision(response.text)
