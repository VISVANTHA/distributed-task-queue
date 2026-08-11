import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_version_config_has_20_branches():
    cfg = json.loads((ROOT / "version_config.json").read_text(encoding="utf-8"))
    assert len(cfg["matrix"]) == 20
    for item in cfg["matrix"]:
        assert item["fe"] != item["be"]
        assert item["branch"] == f"Python_FE{item['fe']}_BE{item['be']}"
