import hashlib


def split_for_repo(repo: str, test_repos: set[str]) -> str:
    """Give every repository exactly one split, the same on every run."""
    name = repo.lower()
    if name in test_repos:
        return "test"
    number = int(hashlib.sha256(name.encode()).hexdigest(), 16)
    return "validation" if number % 5 == 0 else "train"
