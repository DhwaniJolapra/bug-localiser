def changed_files(patch: str) -> list[str]:
    """Return the existing files that a patch changes."""
    files = []
    for line in patch.splitlines():
        if line.startswith("diff --git a/"):
            path = line.removeprefix("diff --git a/").split(" b/")[0]
            files.append(path)
        elif line.startswith("new file mode"):
            files.pop()  # a new file cannot be found beforehand
    return files
