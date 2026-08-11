from pathlib import Path


STATIC = Path(__file__).resolve().parents[1] / "src" / "frontend" / "static"


def test_dashboard_html_exists_and_has_title():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert "Distributed Task Queue Dashboard" in html
    assert "Task Submission" in html
    assert "Worker Status" in html
    assert "Activity Log" in html


def test_dashboard_assets_exist():
    assert (STATIC / "css" / "dashboard.css").exists()
    assert (STATIC / "js" / "dashboard.js").exists()
