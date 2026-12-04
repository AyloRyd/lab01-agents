#!/usr/bin/env bash
# Експеримент ЛР 1: кожен запит на трьох системах. Вивід -- у experiment/raw/.
set -u
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
while IFS=$'\t' read -r type query; do
  echo "== $type: $query"
  (cd manual-agent && uv run python main.py "$query" --mode oneshot) > "experiment/raw/${type}_oneshot.txt" 2>&1
  sleep 10; (cd manual-agent && uv run python main.py "$query") > "experiment/raw/${type}_agent.txt" 2>&1
  sleep 10; (cd adk-agent && uv run python scripts/run_query.py "$query") 2>&1 | grep -v -i warning > "experiment/raw/${type}_adk.txt"
  sleep 15
done < experiment/queries.tsv
