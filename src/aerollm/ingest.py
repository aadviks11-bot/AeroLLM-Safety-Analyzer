from __future__ import annotations

import argparse
import csv
from pathlib import Path

PROPULSION_FAILURE_PHRASES = (
    "loss of engine power",
    "total loss of power",
    "partial loss of power",
    "engine failure",
    "engine stopped",
    "engine shut down",
    "engine quit",
    "engine rough",
    "rough running",
    "power loss",
    "fuel exhaustion",
    "fuel starvation",
    "cylinder head",
    "magneto",
    "carburetor icing",
    "propeller separation",
    "propeller blade",
)

NON_FAILURE_CUES = (
    "struck and killed by its moving propeller while parked",
    "line technician was struck",
)


def load_narratives_by_ev_id(narratives_path: Path) -> dict[str, dict[str, str]]:
    narratives: dict[str, dict[str, str]] = {}
    with narratives_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ev_id = (row.get("ev_id") or "").strip()
            if not ev_id or ev_id in narratives:
                continue
            narrative_text = " ".join(
                part.strip()
                for part in (
                    row.get("narr_inc") or "",
                    row.get("narr_accp") or "",
                    row.get("narr_cause") or "",
                )
                if part and part.strip()
            )
            if narrative_text:
                narratives[ev_id] = {
                    "aircraft_key": (row.get("Aircraft_Key") or "").strip(),
                    "narrative": narrative_text,
                }
    return narratives


def load_engine_ev_ids(engines_path: Path) -> set[str]:
    ev_ids: set[str] = set()
    if not engines_path.exists():
        return ev_ids
    with engines_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ev_id = (row.get("ev_id") or "").strip()
            if ev_id:
                ev_ids.add(ev_id)
    return ev_ids


def is_propulsion_record(ev_id: str, narrative: str, engine_ev_ids: set[str]) -> bool:
    lower_narr = narrative.lower()
    if any(cue in lower_narr for cue in NON_FAILURE_CUES):
        return False
    return any(phrase in lower_narr for phrase in PROPULSION_FAILURE_PHRASES)


def ingest_propulsion_data(
    raw_dir: Path,
    output_path: Path,
    limit: int = 300,
) -> int:
    events_path = raw_dir / "events.csv"
    narratives_path = raw_dir / "narratives.csv"
    engines_path = raw_dir / "engines.csv"

    narratives_by_ev = load_narratives_by_ev_id(narratives_path)
    engine_ev_ids = load_engine_ev_ids(engines_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "ev_id",
        "ntsb_no",
        "ev_date",
        "ev_year",
        "ev_city",
        "ev_state",
        "ev_country",
        "wx_cond_basic",
        "light_cond",
        "ev_highest_injury",
        "narrative",
    ]

    written = 0
    with events_path.open("r", encoding="utf-8", errors="replace", newline="") as f_in, output_path.open(
        "w", encoding="utf-8", newline=""
    ) as f_out:
        reader = csv.DictReader(f_in)
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            ev_id = (row.get("ev_id") or "").strip()
            narr_info = narratives_by_ev.get(ev_id)
            if not narr_info:
                continue

            narrative = narr_info["narrative"]
            if not is_propulsion_record(ev_id, narrative, engine_ev_ids):
                continue

            writer.writerow(
                {
                    "ev_id": ev_id,
                    "ntsb_no": (row.get("ntsb_no") or "").strip(),
                    "ev_date": (row.get("ev_date") or "").strip(),
                    "ev_year": (row.get("ev_year") or "").strip(),
                    "ev_city": (row.get("ev_city") or "").strip(),
                    "ev_state": (row.get("ev_state") or "").strip(),
                    "ev_country": (row.get("ev_country") or "").strip(),
                    "wx_cond_basic": (row.get("wx_cond_basic") or "").strip(),
                    "light_cond": (row.get("light_cond") or "").strip(),
                    "ev_highest_injury": (row.get("ev_highest_injury") or "").strip(),
                    "narrative": narrative,
                }
            )
            written += 1
            if limit > 0 and written >= limit:
                break

    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest and filter NTSB propulsion incident narratives.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/propulsion_incidents.csv"))
    parser.add_argument("--limit", type=int, default=300)
    args = parser.parse_args()

    count = ingest_propulsion_data(args.raw_dir, args.output, args.limit)
    print(f"Wrote {count} propulsion incident records to {args.output}")


if __name__ == "__main__":
    main()
