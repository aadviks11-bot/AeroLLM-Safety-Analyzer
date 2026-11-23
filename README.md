# AeroLLM

NTSB aviation safety propulsion incident analyzer in Python.

## Pipeline
- src/aerollm/ingest.py: filters NTSB CSV records via csv module
- src/aerollm/analyze.py: outputs structured JSON (mock mode by default, --live flag ready)
- tests/: pytest suite for ingestion and analysis

## Run
1. $env:PYTHONPATH = "src"
2. python -m aerollm.ingest --limit 300
3. python -m aerollm.analyze --limit 5
4. python -m pytest
