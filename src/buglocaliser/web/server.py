"""Investigation workspace: real analysis of an uploaded ZIP and a bug report."""
import base64
import binascii
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from buglocaliser.analysis.codemap import build_map, read_zip
from buglocaliser.data.corpus import add_file, is_test
from buglocaliser.parsing.functions import extract_functions
from buglocaliser.ranking.features import bm25, memory
from buglocaliser.retrieval.bm25 import tokenise
from buglocaliser.search import lock
from buglocaliser.web import store

app = FastAPI(title="Bug Localiser")
# Words that say nothing about where a bug is.
STOP = set("a an and are as at be but by can does for from get has have how if in instead into is it its my "
           "no not of on or should show shows so that the then there this to was what when which while who why "
           "with would you your bug error errors fail fails failed issue problem wrong working work".split())
FRAME = re.compile(r'File "([^"]+)", line (\d+)')


class Case(BaseModel):
    zip_base64: str = Field(max_length=28_000_000)
    report: str = Field(min_length=10, max_length=20000)


def match_path(traced: str, files) -> str | None:
    """Find the uploaded file whose path ends most like the traceback's."""
    want = traced.replace("\\", "/").split("/")[::-1]

    def shared(path):
        count = 0
        for a, b in zip(path.split("/")[::-1], want):
            if a != b:
                break
            count += 1
        return count

    scored = sorted(((shared(p), p) for p in files), reverse=True)
    if not scored or not scored[0][0] or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    return scored[0][1]


def investigate(files: dict[str, str], report: str) -> dict:
    codemap = build_map(files)
    ids = {(f["path"], f["line"]): name for name, f in codemap["functions"].items()}
    spans, keys, texts = {}, [], []
    for path, source in files.items():
        if path in codemap["skipped"]:
            continue
        spans[path] = extract_functions(source)
        if not is_test(Path(path)):
            add_file(path, source, keys, texts)

    suspects, seen = [], {}

    def add(path, start, reason, line=None):
        if (path, start) not in seen:
            f = next(s for s in spans[path] if s["start"] == start)
            seen[path, start] = {"id": ids.get((path, start)), "name": f["name"], "path": path,
                                 "start": start, "end": f["end"], "line": line, "reasons": []}
            suspects.append(seen[path, start])
        seen[path, start]["reasons"].append(reason)

    frames = []
    for traced, number in FRAME.findall(report):
        path = match_path(traced, spans)
        if path:
            frames.append((path, int(number)))
    for depth, (path, number) in enumerate(reversed(frames)):
        inside = [f for f in spans[path] if f["start"] <= number <= f["end"]]
        if inside:
            f = min(inside, key=lambda s: s["end"] - s["start"])
            reason = (f"The traceback ends here, line {number}" if depth == 0
                      else f"On the traceback, {depth} step(s) before the end, line {number}")
            add(path, f["start"], reason, number)

    with lock:
        memory.clear()
        meaningful = set(tokenise(report)) - STOP
        found = bm25(" ".join(meaningful), texts)[:10]
        memory.clear()
    for position, (_, i) in enumerate(found, 1):
        shared = sorted(meaningful & set(tokenise(texts[i])), key=len, reverse=True)[:5]
        name = next(s["name"] for s in spans[keys[i][0]] if s["start"] == keys[i][1])
        # One shared word is too weak, unless it is part of the function or file name.
        if len(shared) > 1 or set(shared) & set(tokenise(f"{name} {keys[i][0]}")):
            add(*keys[i], f"Word match #{position}: {', '.join(shared)}")

    links = [{"from": a, "to": b, "line": e["line"], "sure": e["sure"]}
             for (a, b), e in codemap["edges"].items()]
    functions = {n: {"name": f["short"], "path": f["path"], "start": f["line"]}
                 for n, f in codemap["functions"].items()}
    return {"files": files, "suspects": suspects[:15], "links": links, "functions": functions,
            "skipped": codemap["skipped"], "traced": len(frames)}


@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")


@app.post("/api/investigate")
def run(case: Case):
    try:
        files = read_zip(base64.b64decode(case.zip_base64, validate=True))
    except (binascii.Error, ValueError) as error:
        raise HTTPException(400, str(error))
    return investigate(files, case.report)


app.include_router(store.router)
SHOTS = Path(__file__).parents[3] / "docs" / "img"
if SHOTS.is_dir():
    app.mount("/shots", StaticFiles(directory=SHOTS))
FRONTEND = Path(__file__).parents[3] / "frontend" / "out"
if FRONTEND.is_dir():
    app.mount("/app", StaticFiles(directory=FRONTEND, html=True))
