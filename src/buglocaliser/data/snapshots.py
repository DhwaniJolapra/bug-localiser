import subprocess
from pathlib import Path


def get_snapshot(repo_url: str, commit: str, dest: Path) -> Path:
    """Clone a repository if needed and rewind it to one commit."""
    if not dest.exists():
        subprocess.run(
            ["git", "clone", "--filter=blob:none", "--no-checkout", repo_url, str(dest)],
            check=True,
        )
    subprocess.run(
        ["git", "-C", str(dest), "checkout", "--quiet", "--force", "--detach", commit],
        check=True,
    )
    return dest
