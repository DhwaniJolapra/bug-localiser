def first_hit(ranked: list, correct: set) -> int | None:
    """Position (1 = top) of the first correct result."""
    for position, item in enumerate(ranked, 1):
        if item in correct:
            return position
    return None


def summarise(positions: list) -> dict:
    total = len(positions)
    result = {
        f"top{k}": sum(p is not None and p <= k for p in positions) / total
        for k in (1, 5, 10)
    }
    result["mrr"] = sum(1 / p for p in positions if p) / total
    return result