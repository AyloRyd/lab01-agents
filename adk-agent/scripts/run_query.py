"""Запуск ADK-агента з термінала з підрахунком викликів LLM та інструментів.

Використовується в експерименті ЛР 1: друкує кожен виклик інструмента, кількість
відповідей моделі (викликів LLM), час і фінальну відповідь; зберігає JSON у runs/.
"""

import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from app.agent import root_agent  # noqa: E402


def run(query: str) -> dict:
    sessions = InMemorySessionService()
    session = sessions.create_session_sync(user_id="student", app_name="app")
    runner = Runner(agent=root_agent, session_service=sessions, app_name="app")
    message = types.Content(role="user", parts=[types.Part.from_text(text=query)])

    started = time.perf_counter()
    llm_calls, tool_calls, answer = 0, [], ""
    for event in runner.run(
        user_id="student", session_id=session.id, new_message=message
    ):
        # Виклик LLM = відповідь моделі: виклик інструмента або текст.
        # Подія з результатом інструмента має того самого автора, але її
        # створює фреймворк, тому не рахується.
        if (
            event.author == root_agent.name
            and event.content
            and not event.get_function_responses()
        ):
            llm_calls += 1
        for call in event.get_function_calls():
            tool_calls.append({"tool": call.name, "args": dict(call.args or {})})
            print(f"TOOL CALL: {call.name} {dict(call.args or {})}")
        for resp in event.get_function_responses():
            print(f"TOOL RESULT: {resp.name} -> {str(resp.response)[:160]}")
        if event.is_final_response() and event.content and event.content.parts:
            answer = "".join(p.text or "" for p in event.content.parts)
    seconds = round(time.perf_counter() - started, 2)
    print(f"\nFINAL ANSWER:\n{answer}")
    print(
        f"\n[adk] LLM calls: {llm_calls}, tool calls: {len(tool_calls)}, time: {seconds} s"
    )
    return {
        "query": query,
        "llm_calls": llm_calls,
        "tool_calls": tool_calls,
        "seconds": seconds,
        "answer": answer,
    }


if __name__ == "__main__":
    result = run(sys.argv[1])
    Path("runs").mkdir(exist_ok=True)
    out = Path("runs") / f"adk_{time.strftime('%Y%m%d_%H%M%S')}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved: {out}")
