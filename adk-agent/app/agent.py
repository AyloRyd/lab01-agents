# ruff: noqa
"""ADK-агент ЛР 1: довідник типів населених пунктів OpenStreetMap для Flanr."""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from .environment import list_place_types_by_kind, lookup_place_type

load_dotenv()  # .env потрібен до читання GEMINI_MODEL, хоч би хто імпортував модуль першим

# Модель за методичкою -- gemini-3.8-flash; через .env можна підставити іншу,
# якщо вона тимчасово недоступна (503 high demand).
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

INSTRUCTION = """
ROLE: довідковий агент із типів населених пунктів OpenStreetMap (тег place=*) для
розробників і користувачів Flanr -- застосунку, що імпортує міста з OpenStreetMap.
PURPOSE: відповідати на питання про конкретні значення тегу place і про те, чи
вважає їх Flanr окремим містом, лише на основі перевірених даних, які повертають
інструменти lookup_place_type і list_place_types_by_kind.
LANGUAGE: українська, якщо користувач не попросив іншу мову; значення тегів
(city, town, village...) не перекладай.
BEHAVIOR RULES:
1. Перед відповіддю про конкретний тип місця виклич lookup_place_type для кожного
   згаданого типу окремо.
2. Якщо результат починається з NOT_FOUND, прямо скажи, що перевірених даних
   немає, і не добудовуй відповідь із власних знань.
3. У відповіді про конкретні типи використовуй лише факти з результатів
   інструментів; не додавай чисел, яких там немає.
4. Якщо питають, які типи є окремими поселеннями або частинами міста, виклич
   list_place_types_by_kind з kind="settlement" або kind="subdivision".
5. На загальні питання (що таке OpenStreetMap чи тег узагалі) відповідай коротко
   без інструментів.
6. Не викликай інструмент повторно з тим самим аргументом.
LIMITATIONS: не редагуй дані OpenStreetMap і не виконуй дій, для яких немає
інструментів; не вигадуй джерел; не відповідай на питання поза темою тегу place.
"""

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml.
    name="adk_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=INSTRUCTION,
    tools=[lookup_place_type, list_place_types_by_kind],
)

app = App(
    root_agent=root_agent,
    name="app",  # має збігатися з назвою каталогу агента
)
