from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
from typing import Any
from urllib import error, request

from dotenv import load_dotenv

SYSTEM_PROMPT = (
    "You are an aerospace safety engineer. Analyze the following incident report and output "
    "a JSON object with exact keys: "
    "primary_subsystem_failure (string, e.g. Powerplant, Flight Controls, Avionics, Structural, Undetermined), "
    "environmental_factors (string summarizing weather, lighting, or terrain context), and "
    "root_cause_summary (concise 2-sentence engineering root-cause summary)."
)

REQUIRED_KEYS = {"primary_subsystem_failure", "environmental_factors", "root_cause_summary"}


def classify_mock_incident(row: dict[str, str]) -> dict[str, Any]:
    narrative = (row.get("narrative") or "").strip()
    lower = narrative.lower()
    if any(t in lower for t in ("engine", "propeller", "powerplant", "fuel", "cylinder", "magneto", "carburetor")):
        subsystem = "Powerplant"
    elif any(t in lower for t in ("aileron", "elevator", "rudder", "trim", "flight control")):
        subsystem = "Flight Controls"
    elif any(t in lower for t in ("display", "avionics", "instrument", "gps", "transponder")):
        subsystem = "Avionics"
    else:
        subsystem = "Undetermined"
    wx = (row.get("wx_cond_basic") or "").strip()
    light = (row.get("light_cond") or "").strip()
    env_parts = [p for p in (f"WX: {wx}" if wx else "", f"Light: {light}" if light else "") if p]
    env = ", ".join(env_parts) if env_parts else "Not specified in record"
    ev_id = (row.get("ev_id") or "unknown").strip()
    summary = (
        f"Incident {ev_id} contains narrative text with {subsystem.lower()} indicators. "
        f"Recorded environmental conditions are {env.lower()}."
    )
    return {
        "ev_id": ev_id,
        "primary_subsystem_failure": subsystem,
        "environmental_factors": env,
        "root_cause_summary": summary,
        "mode": "mock",
    }


def validate_schema(payload: dict[str, Any], ev_id: str) -> dict[str, Any]:
    missing = REQUIRED_KEYS - set(payload.keys())
    if missing:
        raise ValueError(f"LLM response for {ev_id} missing keys: {sorted(missing)}")
    return {
        "ev_id": ev_id,
        "primary_subsystem_failure": str(payload["primary_subsystem_failure"]).strip(),
        "environmental_factors": str(payload["environmental_factors"]).strip(),
        "root_cause_summary": str(payload["root_cause_summary"]).strip(),
        "mode": "live",
    }


def classify_live_incident(row: dict[str, str], api_key: str, model: str = "gpt-4o-mini") -> dict[str, Any]:
    ev_id = (row.get("ev_id") or "").strip()
    user_prompt = json.dumps({
        "ev_id": ev_id,
        "wx_cond_basic": (row.get("wx_cond_basic") or "").strip(),
        "light_cond": (row.get("light_cond") or "").strip(),
        "narrative": (row.get("narrative") or "").strip(),
    })
    body = json.dumps({
        "model": model,
        "temperature": 0.1,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }).encode("utf-8")
    req = request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=30) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"OpenAI HTTP {exc.code} for {ev_id}: {detail}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"Network error calling OpenAI for {ev_id}: {exc.reason}") from exc
    content = raw["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    return validate_schema(parsed, ev_id)


def analyze_incidents(
    input_csv: Path,
    output_json: Path,
    limit: int = 10,
    use_live_api: bool = False,
    model: str = "gpt-4o-mini",
) -> list[dict[str, Any]]:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if use_live_api and not api_key:
        raise ValueError("OPENAI_API_KEY is not set in .env. Add your key or run without --live.")
    results: list[dict[str, Any]] = []
    with input_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            record = classify_live_incident(row, api_key, model=model) if use_live_api else classify_mock_incident(row)
            results.append(record)
            if limit > 0 and len(results) >= limit:
                break
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze ingested NTSB narratives into structured JSON.")
    parser.add_argument("--input", type=Path, default=Path("data/processed/propulsion_incidents.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/analysis_sample.json"))
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--model", type=str, default="gpt-4o-mini")
    parser.add_argument("--live", action="store_true", help="Use live LLM API instead of mock analyzer.")
    args = parser.parse_args()
    records = analyze_incidents(args.input, args.output, limit=args.limit, use_live_api=args.live, model=args.model)
    print(f"Analyzed {len(records)} records -> {args.output}")


if __name__ == "__main__":
    main()
