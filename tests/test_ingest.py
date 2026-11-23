from pathlib import Path
import csv
from aerollm.ingest import ingest_propulsion_data


def test_ingest_propulsion_data_creates_non_empty_csv(tmp_path: Path) -> None:
    out_csv = tmp_path / "propulsion_sample.csv"
    count = ingest_propulsion_data(Path("data/raw"), out_csv, limit=5)

    assert count > 0
    assert out_csv.exists()

    with out_csv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == count
    assert {"ev_id", "narrative"}.issubset(rows[0].keys())
    assert all(row["ev_id"].strip() and row["narrative"].strip() for row in rows)
