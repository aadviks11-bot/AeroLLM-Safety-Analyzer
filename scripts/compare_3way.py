import csv, json, urllib.request
from pathlib import Path

PROMPT = (
    "You are an aerospace safety engineer. Return ONLY valid JSON with keys: "
    "primary_subsystem_failure (e.g. Powerplant, Fuel System, Flight Controls, Non-Failure), "
    "environmental_factors, and root_cause_summary (2 concise sentences)."
)

def call_ollama(row: dict, model: str = "llama3.2") -> dict:
    payload = json.dumps({
        "model": model,
        "format": "json",
        "stream": False,
        "prompt": (
            f"{PROMPT}\n\nEvent ID: {row['ev_id']}\n"
            f"WX: {row.get('wx_cond_basic', '')} | Light: {row.get('light_cond', '')}\n"
            f"Narrative: {row['narrative'][:1500]}"
        ),
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = json.loads(resp.read().decode("utf-8"))["response"]
        return json.loads(raw)

def main() -> None:
    incidents = list(csv.DictReader(open("data/processed/propulsion_incidents.csv", encoding="utf-8")))[:20]
    mock_by_id = {m["ev_id"]: m for m in json.loads(Path("data/processed/mock_20.json").read_text(encoding="utf-8"))}

    target_ids = {r["ev_id"] for r in incidents}
    truth_by_id = {}
    with open("data/raw/narratives.csv", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r.get("ev_id") in target_ids and r.get("narr_cause"):
                truth_by_id[r["ev_id"]] = r["narr_cause"].strip()

    rows_out, valid_count = [], 0
    for i, inc in enumerate(incidents, 1):
        ev_id = inc["ev_id"]
        print(f"[{i}/20] Analyzing {ev_id} with Ollama...")
        mock = mock_by_id.get(ev_id, {})
        try:
            llm = call_ollama(inc)
            valid_count += 1
        except Exception as e:
            llm = {"primary_subsystem_failure": "ERROR", "root_cause_summary": str(e)}

        rows_out.append({
            "ev_id": ev_id,
            "mock_subsystem": mock.get("primary_subsystem_failure", ""),
            "llm_subsystem": llm.get("primary_subsystem_failure", ""),
            "llm_summary": llm.get("root_cause_summary", ""),
            "ntsb_ground_truth_cause": truth_by_id.get(ev_id, "N/A"),
        })

    out_path = Path("data/processed/three_way_compare.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows_out[0].keys())
        writer.writeheader()
        writer.writerows(rows_out)

    print(f"\nDONE! Saved {out_path} | Valid LLM JSON: {valid_count}/20")

if __name__ == "__main__":
    main()
