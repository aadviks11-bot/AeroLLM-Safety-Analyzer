from pathlib import Path
import json
from aerollm.analyze import analyze_incidents


def test_analyze_incidents_writes_structured_json(tmp_path: Path) -> None:
    out_json = tmp_path / "analysis_test.json"
    records = analyze_incidents(
        Path("data/processed/propulsion_incidents.csv"),
        out_json,
        limit=3,
        use_live_api=False,
    )

    assert len(records) == 3
    assert out_json.exists()

    loaded = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(loaded) == 3
    for item in loaded:
        assert {"ev_id", "primary_subsystem_failure", "environmental_factors", "root_cause_summary"}.issubset(item.keys())
