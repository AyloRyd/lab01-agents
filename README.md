# lab01-agents

Лабораторна робота № 1 з дисципліни «Штучний інтелект у програмній інженерії» (ХНУРЕ, ПЗПІ-23-2, Малишкін А. С.).

Агент-довідник типів населених пунктів OpenStreetMap (тег `place=*`) для кваліфікаційної роботи Flanr:

- `manual-agent/` — власний цикл Observe, Reason, Validate, Act, Evaluate без фреймворку;
- `adk-agent/` — той самий агент на Google ADK 2.x (Agents CLI);
- `experiment/` — 5 запитів × 3 системи, сирі результати;
- `report/` — звіт (PDF і Typst-джерело), знімки;
- `AGENT-CARD.md` — паспорт агента.

Запуск: `cd manual-agent && uv run python main.py "Порівняй city, town і village"`;
`cd adk-agent && agents-cli playground`. Ключ — у `.env` за зразком `.env.example`.
