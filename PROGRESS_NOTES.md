# AeroLLM Checkpoint Notes

## Current Status (~2/3 complete)
- Ingestion (src/aerollm/ingest.py): Working with Python csv module; filters NTSB propulsion records into data/processed/propulsion_incidents.csv.
- Analysis (src/aerollm/analyze.py): Working in mock mode and wired with --live + schema validation; outputs data/processed/analysis_sample.json.
- Tests (tests/): Passing via python -m pytest.
- README.md: Updated and verified.

## When I Resume
1. Activate venv and set PYTHONPATH: .\venv\Scripts\Activate.ps1; $env:PYTHONPATH = "src"
2. Run tests: python -m pytest
3. Continue with ingest refinement, --live OpenAI testing (with OPENAI_API_KEY in .env), and GitHub packaging.
