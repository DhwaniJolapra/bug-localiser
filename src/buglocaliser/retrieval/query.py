import re


def title(report: str) -> str:
    return report.strip().split("\n")[0]


def without_code(report: str) -> str:
    return re.sub(r"```.*?```", " ", report, flags=re.DOTALL)


def fuse(first: list, second: list, k: int = 60) -> list:
    """Combine two rankings: items high in both rise to the top."""
    scores = {}
    for ranking in (first, second):
        for position, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0) + 1 / (k + position)
    return sorted(scores, key=scores.get, reverse=True)