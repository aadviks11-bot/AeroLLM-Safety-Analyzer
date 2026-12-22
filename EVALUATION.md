# AeroLLM 3-Way Evaluation (`mock` vs. Ollama `llama3.2` vs. NTSB `narr_cause`)

## Setup
- **Sample:** First 20 records from `data/processed/propulsion_incidents.csv`
- **Baseline:** Deterministic rule-based mock mode (`data/processed/mock_20.json`)
- **Local LLM:** Ollama `llama3.2` via `http://localhost:11434/api/generate` (`format: "json"`, narrative truncated to 1,500 chars)
- **Ground Truth:** Official NTSB probable cause (`narr_cause`) joined by `ev_id` from `data/raw/narratives.csv`
- **Raw Output:** `data/processed/three_way_compare.csv`

## Key Findings
- **JSON Syntax Validity:** 20/20 responses parsed as valid JSON with zero timeouts or connection errors.
- **Schema Type Drift:** 1/20 records (`20080130X00124`) returned a JSON list (`['Flight Controls', 'Fuel System']`) instead of a single string for `primary_subsystem_failure`, demonstrating why strict type validation is needed alongside `format: "json"`.
- **Vocabulary Inconsistency:** `llama3.2` used `Engine` (`20080210X00161`) and `Powerplant` (`20080214X00194`) interchangeably when not constrained to a fixed enum.
- **Baseline Rubber-Stamping:** The mock analyzer labeled 20/20 filtered records as `Powerplant` because the upstream ingestion filter already selects propulsion keywords.

## Notable Case Studies
| `ev_id` | Mock | Ollama `llama3.2` | NTSB `narr_cause` (excerpt) | Takeaway |
| :--- | :--- | :--- | :--- | :--- |
| `20080210X00161` | `Powerplant` | `Engine` | Loss of engine power due to improper welding of the crankcase... | Both agree on propulsion; highlights label normalization need (`Engine` vs. `Powerplant`). |
| `20080116X00062` | `Powerplant` | `Flight Controls` | Pilot's failure to maintain sufficient airspeed to avoid a stall... | LLM separated a flight-control/stall event from the propulsion filter; mock missed it. |
| `20080122X00087` | `Powerplant` | `Flight Controls` | Total loss of engine power due to fatigue failure of a third-stage... | LLM misclassified a clear mechanical engine failure—shows small local models still make errors. |
| `20080130X00124` | `Powerplant` | `['Flight Controls', 'Fuel System']` | Failure of both pilots to see and avoid the other airplane. | Midair collision slipped past ingestion filter; LLM returned a list instead of a string. |
| `20080131X00125` | `Powerplant` | `Fuel System` | The probable cause of this accident is undetermined. | LLM over-committed to a subsystem when NTSB concluded the cause was undetermined. |

## Limitations & Next Improvements
1. **Tighter Schema Enforcement:** Restrict `primary_subsystem_failure` to a fixed enum and reject non-string values in validation.
2. **Narrative Truncation:** The evaluation script sent only the first 1,500 characters (`[:1500]`), which can hide root causes appearing later in long reports.
3. **Ingestion Filter Tightening:** Non-propulsion events (e.g., midair collision, stall/airspeed, directional control on landing) still appeared in the 20-record sample and should be covered by additional `pytest` regression tests.
