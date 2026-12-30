import subprocess
from pathlib import Path


def ensure_clone(repo_url: str, dest: Path) -> None:
    """Download a project's history once."""
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--filter=blob:none", "--no-checkout", repo_url, str(dest)],
            check=True,
        )


def read_file_at(repo: Path, commit: str, path: str) -> str:
    """Read one file as it was at a given commit."""
    result = subprocess.run(
        ["git", "-C", str(repo), "show", f"{commit}:{path}"],
        check=True,
        capture_output=True,
    )
    return result.stdout.decode("utf-8", errors="replace")