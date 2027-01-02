"""Compare the findings of two versions of a project."""
import re
from collections import defaultdict


def identity(finding: dict) -> tuple:
    """Line numbers move when code is edited, so they are left out."""
    return finding["category"], finding["kind"], finding["path"], re.sub(r"\d+", "", finding["message"])


def compare(old: list[dict], new: list[dict]) -> dict:
    waiting = defaultdict(list)
    for finding in old:
        waiting[identity(finding)].append(finding)
    added, remaining = [], []
    for finding in new:
        matches = waiting[identity(finding)]
        if matches:
            matches.pop()
            remaining.append(finding)
        else:
            added.append(finding)
    return {"fixed": [f for group in waiting.values() for f in group], "new": added, "remaining": remaining}
