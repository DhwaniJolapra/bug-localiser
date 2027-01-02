"""Projects and investigations, saved in SQLite. API under /api/v1."""
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from buglocaliser.analysis.findings import all_findings, library_findings
from buglocaliser.analysis.modules import project_map, readme
from buglocaliser.analysis.dna import project_dna, read_text_files, suggestions
from buglocaliser.analysis.assistant import ask
from buglocaliser.live import download, parse_repo
from buglocaliser.analysis.compare import compare
from buglocaliser.analysis.report import api_reference, checklist, report
from buglocaliser.analysis.plan import prioritise, verdict
from buglocaliser.analysis.codemap import build_map, read_zip

DB = Path("data/app.db")
router = APIRouter(prefix="/api/v1")


def query(sql: str, *args) -> list[dict]:
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE IF NOT EXISTS project(id INTEGER PRIMARY KEY, name TEXT, files INT,"
                   " functions INT, links INT, zip BLOB, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS investigation(id INTEGER PRIMARY KEY, project_id INT"
                   " REFERENCES project ON DELETE CASCADE, report TEXT, suspects TEXT,"
                   " created TEXT DEFAULT CURRENT_TIMESTAMP)")
        db.execute("CREATE TABLE IF NOT EXISTS analysis(project_id INT REFERENCES project ON DELETE CASCADE,"
                   " kind TEXT, result TEXT, PRIMARY KEY(project_id, kind))")
        db.execute("CREATE TABLE IF NOT EXISTS task(id INTEGER PRIMARY KEY, project_id INT"
                   " REFERENCES project ON DELETE CASCADE, title TEXT, location TEXT, status TEXT DEFAULT 'new')")
        cursor = db.execute(sql, args)
        if sql.startswith("INSERT"):
            return [{"id": cursor.lastrowid}]
        return [dict(row) for row in cursor]


@router.get("/summary")
def summary():
    projects = query("SELECT id,name,files,functions,links,created FROM project ORDER BY id DESC")
    found = query("SELECT i.id,i.project_id,p.name project,i.report,i.suspects,i.created"
                  " FROM investigation i JOIN project p ON p.id=i.project_id ORDER BY i.id DESC")
    for item in found:
        item["suspects"] = json.loads(item["suspects"])
    repeats = Counter((i["project"], path) for i in found for path in {s["path"] for s in i["suspects"][:3]})
    hotspots = [{"project": p, "path": f, "count": n} for (p, f), n in repeats.most_common(5) if n > 1]
    return {"projects": projects, "investigations": found, "hotspots": hotspots}


@router.post("/projects")
async def create_project(name: str, request: Request):
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > 20_000_000:
            raise HTTPException(413, "ZIP is over 20 MB")
    return save_project(name, bytes(data))


def save_project(name: str, data: bytes) -> dict:
    try:
        codemap = build_map(read_zip(data))
    except ValueError as error:
        raise HTTPException(400, str(error))
    return query("INSERT INTO project(name,files,functions,links,zip) VALUES(?,?,?,?,?)", name[:80],
                 codemap["files"], len(codemap["functions"]), len(codemap["edges"]), data)[0]


class Link(BaseModel):
    url: str = Field(min_length=3, max_length=300)


@router.post("/projects/github")
def import_github(body: Link):
    """Public repositories only. Downloads the latest code, never runs it."""
    try:
        repo = parse_repo(body.url)
        data = download(repo)
    except ValueError as error:
        raise HTTPException(400, str(error))
    return save_project(repo.split("/")[1], data)


@router.delete("/projects/{project_id}")
def delete_project(project_id: int):
    query("DELETE FROM project WHERE id=?", project_id)
    return {"ok": True}


def analysis(project_id: int, kind: str, build):
    """The shared foundation: each module's result is computed once per project and reused."""
    saved = query("SELECT result FROM analysis WHERE project_id=? AND kind=?", project_id, kind)
    if saved:
        return json.loads(saved[0]["result"])
    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    result = build(rows[0]["zip"])
    query("INSERT OR REPLACE INTO analysis VALUES(?,?,?)", project_id, kind, json.dumps(result))
    return result


@router.get("/projects/{project_id}/dna")
def dna(project_id: int):
    result = analysis(project_id, "dna:1", project_dna)
    return {**result, "suggestions": suggestions(result)}


@router.get("/projects/{project_id}/findings")
def findings(project_id: int):
    found = analysis(project_id, "findings:2", all_findings)
    extra = query("SELECT result FROM analysis WHERE project_id=? AND kind='libraries'", project_id)
    if extra:
        found = found + json.loads(extra[0]["result"])["findings"]
    marks = {r["kind"][5:]: r["result"] for r in
             query("SELECT kind,result FROM analysis WHERE project_id=? AND kind LIKE 'mark:%'", project_id)}
    return {"findings": [{**f, "status": marks.get(f["key"], "open")} for f in found]}


@router.get("/projects/{project_id}/map")
def architecture(project_id: int):
    return analysis(project_id, "map:1", lambda data: project_map(read_zip(data)))


@router.get("/projects/{project_id}/readme")
def readme_draft(project_id: int):
    dna_result = analysis(project_id, "dna:1", project_dna)
    name = query("SELECT name FROM project WHERE id=?", project_id)[0]["name"]
    return {"markdown": readme(name, dna_result)}


@router.get("/projects/{project_id}/files")
def source_files(project_id: int):
    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    return {str(path): text for path, text in read_text_files(rows[0]["zip"]) if text is not None}


class Turn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=8000)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    history: list[Turn] = []


@router.post("/projects/{project_id}/ask")
def ask_project(project_id: int, body: Question):
    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    dna_result = analysis(project_id, "dna:1", project_dna)
    found = analysis(project_id, "findings:2", all_findings)
    facts = {k: dna_result[k] for k in ("languages", "frameworks", "dependencies", "endpoints", "tables")}
    facts["findings"] = [f"{f['kind']} {f['path']}:{f['line']}" for f in found[:20]]
    return ask(read_zip(rows[0]["zip"]), facts, body.question, [t.model_dump() for t in body.history])


@router.post("/projects/{project_id}/version")
async def new_version(project_id: int, request: Request):
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > 20_000_000:
            raise HTTPException(413, "ZIP is over 20 MB")
    try:
        codemap = build_map(read_zip(bytes(data)))
    except ValueError as error:
        raise HTTPException(400, str(error))
    old = analysis(project_id, "findings:2", all_findings)  # also checks the project exists
    query("UPDATE project SET zip=?, files=?, functions=?, links=? WHERE id=?", bytes(data), codemap["files"],
          len(codemap["functions"]), len(codemap["edges"]), project_id)
    query("DELETE FROM analysis WHERE project_id=? AND kind NOT LIKE 'mark:%'", project_id)
    query("INSERT INTO analysis VALUES(?,?,?)", project_id, "previous", json.dumps(old))
    return {"ok": True}


@router.get("/projects/{project_id}/compare")
def compare_versions(project_id: int):
    saved = query("SELECT result FROM analysis WHERE project_id=? AND kind='previous'", project_id)
    if not saved:
        return {"compared": False, "fixed": [], "new": [], "remaining": []}
    current = analysis(project_id, "findings:2", all_findings)
    return {"compared": True, **compare(json.loads(saved[0]["result"]), current)}


@router.get("/projects/{project_id}/report")
def project_report(project_id: int):
    rows = query("SELECT name, zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    dna_result = analysis(project_id, "dna:1", project_dna)
    everything = findings(project_id)["findings"]
    open_items = [f for f in everything if f["status"] in ("open", "working")]
    files = read_zip(rows[0]["zip"])
    plan = prioritise(open_items, files)
    outcome, checks = verdict(plan), checklist(dna_result, open_items)
    looked_up = query("SELECT 1 FROM analysis WHERE project_id=? AND kind='libraries'", project_id)
    skipped = ["Tests were not run.", "Speed and memory were not measured.", "Only Python code was analysed for problems."]
    if not looked_up:
        skipped.append("Libraries were not checked for advisories. Use the button above.")
    changes = compare_versions(project_id)
    closed = prioritise([f for f in everything if f["status"] in ("fixed", "ignored")], files)
    return {"verdict": outcome, "plan": plan, "closed": closed, "checklist": checks, "skipped": skipped,
            "changes": {"compared": changes["compared"], **{k: len(changes[k]) for k in ("fixed", "new", "remaining")}},
            "report": report(rows[0]["name"], outcome, plan, checks, skipped), "api": api_reference(files)}


class Task(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    location: str = Field(default="", max_length=300)


class Move(BaseModel):
    status: str = Field(pattern="^(new|working|fixed)$")


@router.get("/projects/{project_id}/tasks")
def tasks(project_id: int):
    return query("SELECT id,title,location,status FROM task WHERE project_id=? ORDER BY id", project_id)


@router.post("/projects/{project_id}/tasks")
def add_task(project_id: int, body: Task):
    if not query("SELECT 1 FROM project WHERE id=?", project_id):
        raise HTTPException(404, "Project not found")
    same = query("SELECT id FROM task WHERE project_id=? AND title=? AND location=?", project_id, body.title, body.location)
    return same[0] if same else query("INSERT INTO task(project_id,title,location) VALUES(?,?,?)",
                                      project_id, body.title, body.location)[0]


@router.patch("/tasks/{task_id}")
def move_task(task_id: int, body: Move):
    query("UPDATE task SET status=? WHERE id=?", body.status, task_id)
    return {"ok": True}


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    query("DELETE FROM task WHERE id=?", task_id)
    return {"ok": True}


class Mark(BaseModel):
    status: str = Field(pattern="^(open|working|fixed|ignored)$")


@router.put("/projects/{project_id}/findings/{key}")
def mark(project_id: int, key: str, body: Mark):
    query("INSERT OR REPLACE INTO analysis VALUES(?,?,?)", project_id, f"mark:{key[:32]}", body.status)
    return {"ok": True}


@router.post("/projects/{project_id}/libraries")
def libraries(project_id: int):
    try:
        result = analysis(project_id, "libraries", library_findings)
    except OSError:
        raise HTTPException(502, "Could not reach the advisory database. Check your connection.")
    return {"checked": result["checked"], "found": len(result["findings"])}


class Report(BaseModel):
    report: str = Field(min_length=10, max_length=20000)


@router.post("/projects/{project_id}/investigations")
def create_investigation(project_id: int, body: Report):
    from buglocaliser.web.server import investigate

    rows = query("SELECT zip FROM project WHERE id=?", project_id)
    if not rows:
        raise HTTPException(404, "Project not found")
    suspects = investigate(read_zip(rows[0]["zip"]), body.report)["suspects"]
    return query("INSERT INTO investigation(project_id,report,suspects) VALUES(?,?,?)",
                 project_id, body.report, json.dumps(suspects))[0]
