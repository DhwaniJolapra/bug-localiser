import re


def changed_lines(patch: str, path: str) -> set[int]:
    """Line numbers in the OLD file that the patch touched."""
    lines, old, in_file = set(), None, False
    for text in patch.splitlines():
        if text.startswith("diff --git"):
            in_file, old = f" a/{path} " in text, None
        elif in_file and text.startswith("@@"):
            old = int(re.match(r"@@ -(\d+)", text).group(1))
        elif old is not None:
            if text.startswith("-"):
                lines.add(old)
                old += 1
            elif text.startswith("+"):
                if text[1:].strip():  # ignore added blank lines
                    lines.add(old - 1)
            elif text.startswith(" ") or text == "":
                old += 1
    return lines


def faulty_functions(functions: list[dict], lines: set[int]) -> list[str]:
    """The smallest function around each changed line."""
    names = set()
    for line in lines:
        inside = [f for f in functions if f["start"] <= line <= f["end"]]
        if inside:
            names.add(min(inside, key=lambda f: f["end"] - f["start"])["name"])
    return sorted(names)