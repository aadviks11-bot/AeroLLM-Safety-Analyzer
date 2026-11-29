# AeroLLM: Automated Aviation Safety & Incident Root-Cause Analyzer

AeroLLM is a modular Python pipeline that ingests public NTSB aviation safety records, filters propulsion-related incidents, and transforms unstructured incident narratives into structured engineering fields (`primary_subsystem_failure`, `environmental_factors`, and a concise 2-sentence `root_cause_summary`).

## Why This Matters for GTRI
Aerospace and flight-safety research relies on turning large volumes of unstructured narrative logs into consistent, searchable engineering insights. Automating initial failure-mode triage and environmental context extraction helps engineers spot recurring subsystem patterns faster while keeping human engineering review and schema validation in the loop.

## Pipeline Architecture
- `src/aerollm/ingest.py`: Parses and filters NTSB incident and narrative CSV files using Python's `csv` module, targeting propulsion failure indicators while filtering out non-failure cues (such as ground ramp strikes on parked aircraft), writing to `data/processed/propulsion_incidents.csv`.
- `src/aerollm/analyze.py`: Converts filtered incident records into structured JSON (`data/processed/analysis_sample.json`) in mock mode by default, with optional `--live` OpenAI API integration (`gpt-4o-mini` via `OPENAI_API_KEY` in `.env`) and strict output schema validation.
- `tests/`: Automated `pytest` suite (`test_ingest.py` and `test_analyze.py`) verifying filtering logic, mock/live analysis behavior, and JSON schema structure.

## Setup & Usage
1. Activate virtual environment in PowerShell:
   ```powershell
   .\venv\Scripts\Activate.ps1
   $env:PYTHONPATH = "src"
   ```
2. Ingest propulsion incident records:
   ```powershell
   python -m aerollm.ingest --limit 300
   ```
3. Run analysis in default mock mode (no API key required):
   ```powershell
   python -m aerollm.analyze --limit 5
   ```
4. (Optional) Run analysis in live LLM mode (requires `OPENAI_API_KEY` in `.env`):
   ```powershell
   python -m aerollm.analyze --limit 2 --live --output data\processed\live_sample.json
   ```
5. Run automated tests:
   ```powershell
   python -m pytest
   ```

## Sample Before & After
- **Before (Filtered NTSB Input in `data/processed/propulsion_incidents.csv`):** Event ID `20080116X00063` with weather (`VMC`), daylight (`DAYL`), and narrative text describing powerplant/engine behavior.
- **After (Structured Output in `data/processed/analysis_sample.json`):**
```json
{
  "ev_id": "20080116X00063",
  "primary_subsystem_failure": "Powerplant",
  "environmental_factors": "WX: VMC, Light: DAYL",
  "root_cause_summary": "Incident 20080116X00063 contains narrative text with powerplant indicators. Recorded environmental conditions are wx: vmc, light: dayl.",
  "mode": "mock"
}
```

## Project Caveats & Next Steps
- Keyword filtering catches common propulsion terms and excludes known non-failure cues, though edge cases in raw NTSB narratives can still benefit from LLM verification.
- Default execution runs deterministically in mock mode; `--live` mode enables real LLM root-cause summaries when an API key is configured.
