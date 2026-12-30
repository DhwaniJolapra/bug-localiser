import subprocess

from buglocaliser.data.history import read_file_at


def git(folder, *args):
    command = ["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t"]
    result = subprocess.run(command + list(args), check=True, capture_output=True, text=True)
    return result.stdout.strip()


def test_reads_old_version(tmp_path):
    git(tmp_path, "init")
    (tmp_path / "a.py").write_text("old")
    git(tmp_path, "add", "a.py")
    git(tmp_path, "commit", "-m", "before")
    old = git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / "a.py").write_text("new")
    git(tmp_path, "commit", "-am", "fix")

    assert read_file_at(tmp_path, old, "a.py") == "old"