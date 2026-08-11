"""Mines this repo's git history with pydriller.

Target language version for the fixture branch is Python 3.10
(see trigger.yaml). The pydriller package itself requires a modern
host Python to execute.

Usage:
    python run_pydriller.py
"""

import json
import os
from collections import defaultdict

from pydriller import Repository

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main(max_commits: int = 200) -> None:
    churn: dict[str, dict[str, int]] = defaultdict(
        lambda: {"commits": 0, "added": 0, "removed": 0}
    )
    commits_seen = 0

    for commit in Repository(ROOT).traverse_commits():
        commits_seen += 1
        for mod in commit.modified_files:
            path = mod.new_path or mod.old_path
            if not path:
                continue
            path = path.replace("\\", "/")
            churn[path]["commits"] += 1
            churn[path]["added"] += mod.added_lines
            churn[path]["removed"] += mod.deleted_lines
        if commits_seen >= max_commits:
            break

    top_churned = sorted(
        churn.items(), key=lambda kv: kv[1]["commits"], reverse=True
    )[:10]
    top_list = []
    for path, stats in top_churned:
        item = {"path": path}
        item.update(stats)
        top_list.append(item)
    summary = {
        "commits_analyzed": commits_seen,
        "files_touched": len(churn),
        "top_churned_files": top_list,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
