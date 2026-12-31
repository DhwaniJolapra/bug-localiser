"""Search any public Python project on GitHub. Code is read, never run."""
import io
import re
import urllib.request
import warnings
import zipfile
from pathlib import PurePosixPath
from threading import Lock

import numpy as np

from buglocaliser.data.corpus import is_test
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.ranking.features import bm25, clues, memory

MAX_DOWNLOAD = 40 * 1024 * 1024
MAX_FUNCTIONS = 15000
GITHUB = re.compile(r"^(?:https?://)?(?:www\.)?(?:github\.com/)?([\w-]+)/([\w.-]+?)(?:\.git)?(?:/.*)?$")
lock = Lock()  # the search shares one word memory


def parse_repo(text: str) -> str:
    """Accept 'owner/name' or a GitHub link."""
    match = GITHUB.match(text.strip())
    if not match or match.group(2) in {".", ".."}:
        raise ValueError("Paste a GitHub link such as https://github.com/psf/requests")
    return f"{match.group(1)}/{match.group(2)}"


def download(repo: str) -> bytes:
    url = f"https://codeload.github.com/{repo}/zip/HEAD"
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read(MAX_DOWNLOAD + 1)
    except OSError:
        raise ValueError("Couldn’t download that project. Check the link and that it is public.")
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("That project is too large for this demo (over 40 MB). Try a smaller one.")
    return data


def read_project(data: bytes):
    """Split a project's zip into functions, without unpacking it to disk."""
    keys, texts = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            path = PurePosixPath(*PurePosixPath(info.filename).parts[1:])
            if path.suffix != ".py" or is_test(path) or info.file_size > 1_000_000:
                continue
            source = archive.read(info).decode("utf-8", errors="replace")
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", SyntaxWarning)
                    found = extract_functions(source)
            except (SyntaxError, ValueError, RecursionError):
                continue
            lines = source.split("\n")
            for f in found:
                keys.append((str(path), f["start"]))
                texts.append(f"{path} " + "\n".join(lines[f["start"] - 1 : f["end"]]))
            if len(keys) > MAX_FUNCTIONS:
                raise ValueError("That project has too many functions for this demo. Try a smaller one.")
    if not keys:
        raise ValueError("No Python functions found in that project.")
    return keys, texts


def search(keys, texts, report: str, model, top: int = 10) -> list[dict]:
    with lock:
        memory.clear()
        found = bm25(report, texts)[:100]
        memory.clear()
    if not found:
        return []
    order = np.argsort(-model.predict(clues(report, found, keys, texts)), kind="stable")

    results = []
    for row in order[:top]:
        path, line = keys[found[row][1]]
        code = texts[found[row][1]].removeprefix(f"{path} ")
        name = re.search(r"def\s+(\w+)", code)
        results.append({"name": name.group(1) if name else "?", "path": path,
                        "line": line, "code": code})
    return results
