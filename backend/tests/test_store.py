import json
from pathlib import Path

from app.store import JsonStore


def test_list_workflows_sorts_mixed_timestamp_formats(tmp_path: Path):
    store_path = tmp_path / "flowforge.json"
    store_path.write_text(
        json.dumps(
            {
                "workflows": {
                    "old": {
                        "id": "old",
                        "name": "Old naive timestamp",
                        "nodes": [],
                        "edges": [],
                        "updated_at": "2026-06-05T10:00:00",
                    },
                    "new": {
                        "id": "new",
                        "name": "New aware timestamp",
                        "nodes": [],
                        "edges": [],
                        "updated_at": "2026-06-05T11:00:00Z",
                    },
                },
                "runs": {},
            }
        ),
        encoding="utf-8",
    )

    workflows = JsonStore(store_path).list_workflows()

    assert [workflow.id for workflow in workflows] == ["new", "old"]
