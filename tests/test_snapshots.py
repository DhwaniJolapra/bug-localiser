import subprocess

from buglocaliser.data.snapshots import get_snapshot


def git(folder, *args):
    command = ["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t"]
    result = subprocess.run(command + list(args), check=True, capture_output=True, text=True)
    return result.stdout.strip()


def test_snapshot_shows_old_code(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init")
    (origin / "a.py").write_text("old")
    git(origin, "add", "a.py")
    git(origin, "commit", "-m", "before")
    old_commit = git(origin, "rev-parse", "HEAD")
    (origin / "a.py").write_text("new")
    git(origin, "commit", "-am", "fix")

    copy = get_snapshot(str(origin), old_commit, tmp_path / "copy")

    assert (copy / "a.py").read_text() == "old"
