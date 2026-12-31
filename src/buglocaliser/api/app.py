"""Web API: send a bug report, get back ranked functions."""
import json
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from buglocaliser.api import service

app = FastAPI(title="Bug Localiser")
REPOS = Path("data/repos")


class Request(BaseModel):
    # The patterns stop anyone sneaking other paths or Git options in.
    repo: str = Field(pattern=r"^[\w-][\w.-]*/[\w-][\w.-]*$")
    commit: str = Field(pattern=r"^[0-9a-f]{40}$")
    report: str = Field(min_length=10, max_length=20000)
    top: int = Field(default=5, ge=1, le=20)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/example")
def example():
    """A real request you can copy into /localise."""
    with open("data/processed/validation_labelled.jsonl") as file:
        bug = json.loads(file.readline())
    return {"repo": bug["repo"], "commit": bug["base_commit"],
            "report": bug["report"], "top": 5}


@app.post("/localise")
def localise(request: Request):
    folder = REPOS / request.repo.replace("/", "__")
    if not folder.is_dir():
        raise HTTPException(404, "This project has not been downloaded.")
    try:
        results = service.localise(folder, request.commit, request.report, request.top)
    except subprocess.CalledProcessError:
        raise HTTPException(404, "That commit is not available for this project.")
    return {"results": results}
